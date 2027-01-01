# Dark Sun port: psionic strength points (PSPs) as a spendable pool (task psionics-psp-pool).
#
# DS1 (.okf/gameplay/psionics.md): a member has a maximum and a current pool; using a power pays its cost from
# the current points, a power that cannot be paid is refused with "Insufficient psps", and a rest refills the
# pool. The powers are innate SPLs (DSPS139..172, tools/pregens.py), which GemRB depletes when they are cast.
#
# Every power keeps one depleted memorized copy (the sentinel) plus one ready copy while the pool pays its cost,
# none when it cannot (refused: no ready copy, so GemRB's Spell actions and the action bar cannot cast it). One
# timer (TICK_MS) walks the party and compares each power's ready copies with what this module left:
#   - fewer: the power was cast; its cost comes off the current points, and a ready copy comes back if the pool
#     still pays for it;
#   - more: the engine recharged the spellbook (every DS rest goes through Game::RestParty -> Actor::Rest ->
#     Spellbook::ChargeAllSpells, which readies the sentinel); the pool refills to its maximum.
# GUIScript adds and removes copies at once (MemorizeSpell always readies an innate), but only the RemoveSpellRES
# action depletes one, and GemRB.ExecuteString queues it in front of the actor's actions. So only making the
# sentinel (first sight, after a rest) waits on the actor: until it shows, the power is "pending" and its ready
# count is not read as a cast or a rest (a cast of that power in that window is not charged).
#
# The current points live in the PC's base IE_XPVALUE (a saved CRE V1.0 field; a party member never awards kill
# XP, Actor::ProcessKillXP), packed with the maximum last seen so a rise of the maximum adds the rise, as DS1's
# recompute does. The maximum follows DS1's formula from Con, Int, Wis and the levels, plus an offset a pregen
# with a stored maximum gets (SetMaxPSP; DS1's default party, whose captured maxima the formula does not give:
# DS1's end-of-fight recompute takes the Wis bonus from the selected member's Wis, a bug the port does not copy,
# and K'Ratchek's record holds more than the formula; psionics.md "PC maximum").
#
# The power check (task psionics-power-check-maintenance; psionics.md "Using a power" 2-3): d20 <= ability +
# modifier (DSPSION.2DA ABILITY / MOD) + rank - 1 succeeds, 20 fails, 1 succeeds; a fail pays half and does
# nothing. The cast is only seen after GemRB applied it, so the d20 is rolled ahead, per power: while it fails,
# the power's ready copy is its fail variant DSPS<id>F (tools/pregens.py: the same SPL without effects, so the
# same name, icon and targeting), whose cast is charged half. The rank (task psionics-power-ranks) is 1 when
# learned, +1 per extra study (a level-up pick of a known power, DSLevelUp), at most 30 (Rank / RaiseRank). The
# global DSPsiCheck forces the check for scenarios: 1 always passes, 2 always fails.
#
# Maintenance (step 5): a power with DSPSION.2DA MAINT > 0 cast successfully is kept up: each round (6 s of game
# time) while its effects are on the caster, its maintenance comes off the pool, and when the pool cannot pay,
# its effects on the caster end (GemRB.RemoveEffects by the SPL). A kept-up power seen up on first sight (a
# loaded game) is kept up from then. A jump of game time (a rest) charges one round, not each round slept.
# Share Strength (158) is the one kept-up power with a target: its Borrowed half (+BORROWED Str, source DSPS158B)
# starts on the target. GUIScript cannot ask the effect for its caster. Match new bonuses to kept casts,
# then give each lender a separate source. Its number follows the lender through saves and slot changes.
#
# All of this finds a power's effects by their source SPL, which GemRB saves only in the long (V2) effect format: a
# PC whose CRE is V1 and has no local variable is saved with V1 effects, without sources. So each party member gets
# the local SOURCES_VAR (_keep_sources), which makes GemRB save it with V2 effects from then on (task
# psionics-kept-powers-lost-on-load). It works for every PC (pregen, chargen, import, a loaded V1 save).
#
# The psionic defence (task psionics-psionic-defence; psionics.md "Psionic defence and saves"): the attack SPLs
# (tools/spells.py psi_defence_fx) read two stats this module writes each pass: a party member's defence D in
# DEF_STAT (Wis - 7, or its best kept-up defence mode's rank + cost / 2 if better and the pool pays that cost, at
# most DEF_MAX) and its kept check roll in ROLL_STAT (one pre-rolled d20 shared by the six attack powers, DS1's
# single kept roll; forced passes use GLOBAL DSPsiRoll, else 19). An attack that reaches a member marks it for a
# round at most (+1 HIT_STAT); each mark while a defence mode gave D charges that mode's cost again.
#
# Animal Affinity (145) / Body Weaponry (151) (task psionics-fist-stat-route): DS makes the unarmed attack 1d10 / 2d4
# (Body Weaponry's when both are up). gemrb.ini's FistStat names FIST_STAT, whose base value picks the fist item's
# row in fistweap.2da; each pass writes the row of the power that is up, or 0 (FIST).
#
# Not here (follow-ups): monsters' pools, items that raise a rank, Domination's cost by the target's level
# (charged as its lowest tier, 3), a Share Strength target outside the party (its half lasts the SPL's hour).
import GemRB
import DSTimers
import CommonTables
import GUICommon
import DSSlots
from GUIDefines import IE_SPELL_TYPE_INNATE, GTV_STR
from ie_restype import RES_2DA, RES_SPL
from ie_stats import IE_XPVALUE, IE_LEVEL, IE_LEVEL2, IE_LEVEL3, IE_STR, IE_DEX, IE_INT, IE_WIS, IE_CON, IE_CHR
from ie_stats import IE_MC_FLAGS, MC_WAS_ANY_CLASS

TICK_MS = 250
# IE_XPVALUE packing: (offset + BIAS) << OFFSET_SHIFT | SET | (max << MAX_SHIFT) | current, below 2^29: GemRB
# keeps a stat under 1e9 (a value with bit 30 set came back as 0x3B......; ds1-default-party-psp)
MASK, MAX_SHIFT = 0x3FF, 10       # current and maximum: 10 bits each
SET = 1 << 20
OFFSET_SHIFT, OFFSET_MASK, BIAS = 21, 0xFF, 128   # the stored maximum's offset from the formula, -128..127
# DS1 bonus tables (DSUN.EXE 38D4:012B onward, 8 bytes each, indexed by score - 15; a score past 22 reads on
# into the next table, no bound check)
_TABLES = [0, 1, 2, 3, 4, 5, 6, 7,        # Con 15..22
           0, 1, 2, 3, 4, 5, 6, 0,        # Int 15..22
           20, 22, 24, 26, 28, 30, 32, 34,  # Wis 15..22
           0, 1, 2, 3, 4, 5, 6, 7, 8, 8, 10, 10]  # Wis per psionicist level, Wis 15..26
CON, INT, WIS, WIS_LEVEL = 0, 8, 16, 24
ENHANCED_STRENGTH, DOMINATION, MASS_DOMINATION, SHARE_STRENGTH = 154, 159, 160, 158
SHARE_SPL = "DSPS%d" % SHARE_STRENGTH
BORROWED_SPL = SHARE_SPL + "B"
LOAN_VAR = "DS158Loan%d"
LOAN_SPL = "DS158L%d"             # tools/spells.py psi_subs, one per possible party member
BORROWED = 3                      # Share Strength's target half: Str +3 (tools/spells.py; the caster's half is -6)
DOMINATION_MIN = 3
ABILITY_STATS = (IE_STR, IE_DEX, IE_CON, IE_INT, IE_WIS, IE_CHR)   # DSPSION.2DA ABILITY 0..5
FAIL = "F"                        # DSPS<id>F: the power without effects, its ready copy while the check fails
CHECK_VAR = "DSPsiCheck"          # scenarios: 1 every check passes, 2 every check fails, else rolled
ROUND_SECS = 6                    # a round of game time (GemRB.GetGameTime seconds)
# A PC's rank in a power, minus 1, in GLOBAL DSPR<party slot>_<power id> (unset = rank 1; keyed by party slot as
# DSDeathBand's DSKO_N<slot>): a saved place per (PC, power), where the stats have no room for 34 ranks. DSSlots
# moves them with their PC when the party's slots shift (a petrified PC leaves the party).
RANK_VAR = "DSPR%d_%d"
MAX_RANK = 30
ATTACK_SPLS = frozenset("DSPS%d" % i for i in (159, 160, 161, 164, 165, 170))   # tools/spells.py PSI_ATTACK
ATTACK = "ATTACK"                 # the _roll key the attack powers share
DEFENCE_MODES = tuple("DSPS%d" % i for i in (163, 166, 167, 169, 172))
DEF_STAT, ROLL_STAT = 162, 163    # SCRIPTINGSTATE7 / 8 (spells.PSI_DEF / PSI_ROLL)
HIT_STAT = 177                    # SCRIPTINGSTATE22, spells.PSI_HIT
DEF_MAX = 40                      # spells.PSI_DMAX
ROLL_VAR, FORCED_ROLL = "DSPsiRoll", 19
FIST_STAT = 164                   # SCRIPTINGSTATE9, gemrb.ini's FistStat: its base value is the fistweap.2da row
FIST_POWERS = (("DSPS151", 2), ("DSPS145", 1))   # (SPL, row), the first one up wins
FIST_SLOT = 10                    # the fist's internal inventory slot (GetCombatDetails "Slot")
SOURCES_VAR = "DSFXV2"            # LOCALS of each party member, see _keep_sources
NO_WEAPON = 1000                  # GemRB's IW_NO_EQUIPPED

_costs = None                     # {resref: (power id, cost, maintenance, check ability 0..5, check modifier)}
_msg = None                       # strref of "Insufficient PSPs" (DSPSPOOL.2DA)
_left = {}                        # {(party slot, resref): ready copies this module left}
_pending = set()                  # {(party slot, resref)}: its sentinel's RemoveSpellRES is queued
_roll = {}                        # {(party slot, resref): the d20 of the power's next check}
_kept = {}                        # {(party slot, resref): game time its next maintenance is due}
_given = {}                       # {(party slot, SHARE_SPL): party slot holding that cast's Borrowed half}
_sources = set()                  # {party slot that got SOURCES_VAR}
_installed = False


def _bonus(table, score):
	i = score - 15
	if i < 0:
		return 0
	k = table + i
	return _TABLES[k] if k < len(_TABLES) else 0


def Costs():
	global _costs, _msg
	if _costs is None:
		T = GemRB.LoadTable("dspsion")
		_costs = {}
		for i in range(T.GetRowCount()):
			row = T.GetRowName(i)
			spl = T.GetValue(row, "SPL").upper()
			_costs[spl] = (int(spl[4:]), T.GetValue(row, "COST"), T.GetValue(row, "MAINT"),
			               T.GetValue(row, "ABILITY"), T.GetValue(row, "MOD"))
		_msg = GemRB.LoadTable("dspspool").GetValue("NO_PSP", "STRREF")
	return _costs


def _levels(pc):
	"""-> (psionicist level or 0, the other classes' highest level). A dual-class counts its current class only:
	DSUN.EXE 6868:013F takes a human's level from its first class slot, where dualling puts the new class."""
	members = GUICommon.GetClassRowName(pc).split("_")
	levels = [GemRB.GetPlayerStat(pc, s) for s in (IE_LEVEL, IE_LEVEL2, IE_LEVEL3)][:len(members)]
	was = GemRB.GetPlayerStat(pc, IE_MC_FLAGS) & MC_WAS_ANY_CLASS
	old = CommonTables.Classes.GetRowName(CommonTables.Classes.FindValue("MC_WAS_ID", was)) if was else None
	psi = levels[members.index("CLASS13")] if "CLASS13" in members else 0
	others = [lv for m, lv in zip(members, levels) if m not in ("CLASS13", old)]
	return psi, max(others or [0])


def MaxPSP(pc):
	"""DS1's maximum (psionics.md "PC maximum"): Con, Int and Wis bonuses, a psionicist's (10 + Wis-per-level)
	for each psionicist level after the first, anyone else's 4 x its level (DS1 adds that part at the end of the
	first fight; the port counts it from the start)."""
	con, inte, wis = (GemRB.GetPlayerStat(pc, s) for s in (IE_CON, IE_INT, IE_WIS))
	n = _bonus(CON, con) + _bonus(INT, inte) + _bonus(WIS, wis)
	psi, other = _levels(pc)
	if psi:
		n += (psi - 1) * (10 + _bonus(WIS_LEVEL, wis))
	elif other:
		n += 4 * other
	n += _offset(GemRB.GetPlayerStat(pc, IE_XPVALUE, 1))
	return max(0, min(n, MASK))


def _offset(v):
	return ((v >> OFFSET_SHIFT) & OFFSET_MASK) - BIAS if v & SET else 0


def SetMaxPSP(pc, mx):
	"""A pregen's stored maximum (dspregen.2da PSP, SetupGame.py): kept as an offset from the formula, so a later
	rise of the formula (a level, a stat) still adds to it; the pool starts full."""
	GemRB.SetPlayerStat(pc, IE_XPVALUE, 0)
	off = mx - MaxPSP(pc)
	if not -BIAS <= off < BIAS:
		print("[DSPsionics] PSP maximum %d is %d from the formula: kept within %d..%d" % (mx, off, -BIAS, BIAS - 1))
		off = max(-BIAS, min(off, BIAS - 1))
	GemRB.SetPlayerStat(pc, IE_XPVALUE, (off + BIAS) << OFFSET_SHIFT | SET)
	mx = MaxPSP(pc)
	SetPSP(pc, mx, mx)


def GetPSP(pc):
	"""-> (current, maximum); sets the pool up (full) the first time, and adds a rise of the maximum."""
	mx = MaxPSP(pc)
	v = GemRB.GetPlayerStat(pc, IE_XPVALUE, 1)
	if not v & SET:
		cur = mx
	else:
		cur, last = v & MASK, (v >> MAX_SHIFT) & MASK
		if mx > last:
			cur += mx - last
	cur = min(cur, mx)
	SetPSP(pc, cur, mx)
	return cur, mx


def SetPSP(pc, cur, mx=None):
	mx = MaxPSP(pc) if mx is None else mx
	cur = max(0, min(cur, mx))
	v = GemRB.GetPlayerStat(pc, IE_XPVALUE, 1)
	off = v & (OFFSET_MASK << OFFSET_SHIFT) if v & SET else BIAS << OFFSET_SHIFT   # no stored maximum: offset 0
	GemRB.SetPlayerStat(pc, IE_XPVALUE, off | SET | (mx << MAX_SHIFT) | cur)


def Cost(pc, spl):
	pid, cost = Costs()[spl][:2]
	if pid == ENHANCED_STRENGTH:
		return max(0, (24 - GemRB.GetPlayerStat(pc, IE_STR)) * 2)
	if pid in (DOMINATION, MASS_DOMINATION):
		return DOMINATION_MIN
	return cost


def _rank_var(pc, spl):
	return RANK_VAR % (pc, Costs()[spl][0])


def Rank(pc, spl):
	"""PC `pc`'s rank in power `spl` (1 when learned; psionics.md "Using a power" step 2)."""
	return 1 + GemRB.GetGameVar(_rank_var(pc, spl))


def SetRank(pc, spl, rank):
	"""Store `rank` (clamped to 1..MAX_RANK) for PC `pc`'s power `spl`."""
	GemRB.SetGlobal(_rank_var(pc, spl), "GLOBAL", max(1, min(MAX_RANK, rank)) - 1)


def RaiseRank(pc, spl):
	"""A known power studied again (a level-up pick; DS1's items too): one rank higher, at most MAX_RANK.
	-> the new rank."""
	SetRank(pc, spl, Rank(pc, spl) + 1)
	rank = Rank(pc, spl)
	print("[DSPsionics] PC %d %s rank %d" % (pc, spl, rank))
	return rank


def ItemPower(itm):
	"""The power SPL the item `itm` teaches (DSPSITEM.2DA, tools/items.py: DS1 RDFF 1419-1430), or None."""
	if not GemRB.HasResource("dspsitem", RES_2DA):   # DS2 has no power items and no table: LoadTable raises then,
		return None                                  # its silent flag too, and every potion's Use failed
	T = GemRB.LoadTable("dspsitem")
	itm = itm.upper()
	for r in range(T.GetRowCount()):
		if T.GetRowName(r).upper() == itm:
			return T.GetValue(r, 0, GTV_STR).upper()
	return None


def StudyItem(pc, spl):
	"""DS1's power item read (psionics.md "Items", 91F7:03D0): an unknown power is learned at rank 1, a known one
	rises a rank (at most MAX_RANK); no class, discipline or count check. -> (rank, learned)."""
	spl = spl.upper()
	if spl in _known_powers(pc):
		return RaiseRank(pc, spl), False
	SetRank(pc, spl, 1)
	GemRB.LearnSpell(pc, spl, 0)                     # the timer gives the sentinel and the ready copy
	print("[DSPsionics] PC %d learned power %s from an item" % (pc, spl))
	return 1, True


def Score(pc, spl):
	"""The power check's score: ability + modifier + rank - 1."""
	_pid, _cost, _maint, ability, mod = Costs()[spl]
	return GemRB.GetPlayerStat(pc, ABILITY_STATS[ability]) + mod + Rank(pc, spl) - 1


def _roll_key(pc, spl):
	return (pc, ATTACK) if spl in ATTACK_SPLS else (pc, spl)


def _attack_roll(pc):
	"""The kept check roll the attack SPLs compare the target's defence with (0: none rolled yet, counts as 19)."""
	if (GemRB.GetVar(CHECK_VAR) or 0) == 1:
		return GemRB.GetVar(ROLL_VAR) or FORCED_ROLL
	return _roll.get((pc, ATTACK), 0)


def Defence(pc):
	"""-> (psionic defence, the defence mode that gives it or None): Wis - 7, or the best kept-up defence mode's
	rank + cost / 2 if better and the pool pays its cost again; 1..DEF_MAX."""
	d, mode = GemRB.GetPlayerStat(pc, IE_WIS) - 7, None
	modes = [spl for spl in _known_powers(pc) if spl in DEFENCE_MODES and _up(pc, spl)]
	if modes:
		cur = GetPSP(pc)[0]
		for spl in modes:
			v = Rank(pc, spl) + Cost(pc, spl) // 2
			if v > d and Cost(pc, spl) <= cur:
				d, mode = v, spl
	return max(1, min(DEF_MAX, d)), mode


def _set_base(pc, stat, value):
	if GemRB.GetPlayerStat(pc, stat, 1) != value:
		GemRB.SetPlayerStat(pc, stat, value, 0)


def _defend(pc):
	"""Write `pc`'s defence and kept roll for the attack SPLs; charge the defence mode for each new attack mark."""
	d, mode = Defence(pc)
	new = GemRB.GetPlayerStat(pc, HIT_STAT)
	if new > 0:
		# Consume even undefended attacks. Dispel alone leaves the modified stat
		# until the next refresh, so cancel it now too (even when paused).
		GemRB.ApplyEffect(pc, "Stat:SetStat", -new, HIT_STAT, "", "", "", "", 0)
		GemRB.DispelEffect(pc, "Stat:SetStat", HIT_STAT)
		GemRB.DispelEffect(pc, "ScriptingState", HIT_STAT - 156)  # old saves
		print("[DSPsionics] Player%d met %d psionic attack(s) with defence %d" % (pc, new, d))
		if mode:
			cur, mx = GetPSP(pc)
			cur = max(0, cur - Cost(pc, mode) * new)
			SetPSP(pc, cur, mx)
			print("[DSPsionics] Player%d's %s pays %d PSP again, %d/%d left" % (pc, mode, Cost(pc, mode), cur, mx))
			d, mode = Defence(pc)
	_set_base(pc, DEF_STAT, d)
	_set_base(pc, ROLL_STAT, _attack_roll(pc))


def _fist(pc):
	"""Give `pc` the fist item of the natural-attack power that is up, or the plain fist."""
	row = next((r for spl, r in FIST_POWERS if _up(pc, spl)), 0)
	if GemRB.GetPlayerStat(pc, FIST_STAT, 1) == row:
		return
	GemRB.SetPlayerStat(pc, FIST_STAT, row, 0)        # CreateDerivedStats -> SetupFist swaps the item
	# SetupFist leaves the cached weapon (its dice) alone; equipping the fist again caches the new item. With a
	# weapon in hand nothing is stale: putting it away caches the fist.
	if GemRB.GetCombatDetails(pc, 0)["Slot"] == FIST_SLOT:
		GemRB.SetEquippedQuickSlot(pc, NO_WEAPON)
	print("[DSPsionics] Player%d's fist is now fistweap.2da row %d" % (pc, row))


def _consume_check(pc, spl, passed):
	"""DS2 monster Blast reuses the last actual check, never a newly readied roll."""
	roll = _roll.pop(_roll_key(pc, spl), 0)
	if GemRB.HasResource("DSMN300", RES_SPL):
		if GemRB.GetVar(CHECK_VAR) == 1:
			roll = GemRB.GetVar(ROLL_VAR) or FORCED_ROLL
		GemRB.SetGlobal("DSPSLAST", "GLOBAL", roll if passed else 0)


def _passes(pc, spl):
	"""Whether the power's next check passes: its d20 (rolled once per use) against the current score."""
	force = GemRB.GetVar(CHECK_VAR) or 0
	if force in (1, 2):
		return force == 1
	key = _roll_key(pc, spl)
	if key not in _roll:
		_roll[key] = GemRB.Roll(1, 20, 0)
	d20 = _roll[key]
	return d20 == 1 or (d20 != 20 and d20 <= Score(pc, spl))


def _maint(spl):
	return Costs()[spl][2]


def _up(pc, spl):
	"""Whether effects of the power `spl` are on `pc`."""
	return GemRB.CountEffects(pc, "", -1, -1, "", spl) > 0


def _copies(pc):
	"""-> {resref: (ready memorized indexes, depleted count)} of the PC's psionic powers and their fail variants
	(innate, level 1)."""
	out = {}
	for i in range(GemRB.GetMemorizedSpellsCount(pc, IE_SPELL_TYPE_INNATE, 0, False)):
		ms = GemRB.GetMemorizedSpell(pc, IE_SPELL_TYPE_INNATE, 0, i)
		spl = ms["SpellResRef"].upper() if ms else ""
		if spl in Costs() or (spl.endswith(FAIL) and spl[:-1] in Costs()):
			ready, dep = out.get(spl, ([], 0))
			out[spl] = (ready + [i], dep) if ms["Flags"] else (ready, dep + 1)
	return out


def _state(pc, spl):
	ready, dep = _copies(pc).get(spl, ([], 0))
	return len(ready), dep


def _known_index(pc, spl):
	for i in range(GemRB.GetKnownSpellsCount(pc, IE_SPELL_TYPE_INNATE, 0)):
		if GemRB.GetKnownSpell(pc, IE_SPELL_TYPE_INNATE, 0, i)["SpellResRef"].upper() == spl:
			return i
	return -1


def _known_powers(pc):
	return [spl for spl in (GemRB.GetKnownSpell(pc, IE_SPELL_TYPE_INNATE, 0, i)["SpellResRef"].upper()
	                        for i in range(GemRB.GetKnownSpellsCount(pc, IE_SPELL_TYPE_INNATE, 0)))
	        if spl in Costs()]


def _shape(pc, spl, want):
	"""Give `spl` `want` (0 or 1) ready copies and one depleted sentinel. Copies are added and removed at once;
	a missing sentinel is made by queuing RemoveSpellRES on a ready copy, and the power is pending until it shows."""
	k = _known_index(pc, spl)
	if k < 0:
		return
	key = (pc, spl)
	ready, dep = _state(pc, spl)
	while dep > 1 and _drop_depleted(pc, spl):    # spare depleted copies (a cast one): drop them
		ready, dep = _state(pc, spl)
	extra = 1 if dep == 0 and key not in _pending else 0   # a ready copy to turn into the sentinel
	while ready < want + extra:
		GemRB.MemorizeSpell(pc, IE_SPELL_TYPE_INNATE, 0, k)
		ready += 1
	while ready > want + (1 if dep == 0 else 0):  # an unpaid ready copy: remove it
		GemRB.UnmemorizeSpell(pc, IE_SPELL_TYPE_INNATE, 0, _copies(pc)[spl][0][0])
		ready -= 1
	if extra:
		GemRB.ExecuteString('RemoveSpellRES("%s")' % spl, pc)
		_pending.add(key)


def _shape_fail(pc, spl, want):
	"""Give the fail variant of `spl` `want` (0 or 1) ready copies and no depleted one (a cast one is dropped).
	Unwanted, it is forgotten, so the known powers are the PC's own while its checks pass."""
	f = spl + FAIL
	if not want:
		if _known_index(pc, f) >= 0:
			GemRB.RemoveSpell(pc, f)                   # its memorized copies go with it
		return
	ready, dep = _state(pc, f)
	while dep and _drop_depleted(pc, f):
		ready, dep = _state(pc, f)
	if want and not ready:
		k = _known_index(pc, f)
		if k < 0:
			GemRB.LearnSpell(pc, f, 0)                 # an innate is memorized (ready) when learned
		else:
			GemRB.MemorizeSpell(pc, IE_SPELL_TYPE_INNATE, 0, k)
		ready = _state(pc, f)[0]
	while ready > want:
		GemRB.UnmemorizeSpell(pc, IE_SPELL_TYPE_INNATE, 0, _copies(pc)[f][0][0])
		ready -= 1


def _maintain(pc, cur, now):
	"""Charge the maintenance of `pc`'s kept-up powers that are due; drop those the pool cannot pay. -> cur."""
	for key in [k for k in _kept if k[0] == pc]:
		spl = key[1]
		if now < _kept[key]:
			continue
		if not _up(pc, spl):
			del _kept[key]                             # expired or dispelled
			_given.pop(key, None)
			if spl == SHARE_SPL:
				GemRB.SetGlobal(LOAN_VAR % pc, "GLOBAL", 0)
		elif cur >= _maint(spl):
			cur -= _maint(spl)
			_kept[key] = now + ROUND_SECS
			print("[DSPsionics] Player%d maintains %s: -%d PSP, %d left" % (pc, spl, _maint(spl), cur))
		else:
			GemRB.RemoveEffects(pc, spl)
			del _kept[key]
			print("[DSPsionics] Player%d drops %s: %d PSP cannot pay its maintenance %d" % (pc, spl, cur, _maint(spl)))
			if spl == SHARE_SPL:
				_drop_share(pc)
	return cur


def _halves(slot):
	"""How many Borrowed halves of Share Strength party member `slot` holds."""
	return _untagged(slot) + sum(_up(slot, LOAN_SPL % i) for i in range(1, 7))


def _untagged(slot):
	return GemRB.CountEffects(slot, "", BORROWED, -1, "", BORROWED_SPL)


def _drop_share(pc):
	"""Remove only this lender's source, including when the game has just been loaded."""
	_given.pop((pc, SHARE_SPL), None)
	loan = GemRB.GetGameVar(LOAN_VAR % pc)
	if loan:
		source = LOAN_SPL % loan
		GemRB.SetGlobal(LOAN_VAR % pc, "GLOBAL", 0)
	elif any(spl == SHARE_SPL and not GemRB.GetGameVar(LOAN_VAR % s) for s, spl in _kept):
		return  # ambiguous legacy bonuses, wait for the last untagged lender
	else:
		source = BORROWED_SPL
	for t in range(1, GemRB.GetPartySize() + 1):
		if _up(t, source):
			GemRB.RemoveEffects(t, source)
			print("[DSPsionics] Player%d's Share Strength ends on Player%d" % (pc, t))


def _track_shares():
	"""Tag the whole batch together, since RemoveEffects clears every copy of the initial source."""
	pending = [k for k in _kept if k[1] == SHARE_SPL and k not in _given]
	if not pending:
		return
	party = range(1, GemRB.GetPartySize() + 1)
	unmatched = []
	for key in pending:
		loan = GemRB.GetGameVar(LOAN_VAR % key[0])
		if loan:
			_given[key] = next((s for s in party if _up(s, LOAN_SPL % loan)), None)
		else:
			unmatched.append(key)
	if not unmatched:
		return
	targets = [s for s in party for _ in range(_untagged(s))]
	if not targets or len(targets) != len(unmatched) or len(set(targets)) != 1:
		return  # no unique match (e.g. old save with several different borrowers)
	t = targets[0]
	reserved = {GemRB.GetGameVar(LOAN_VAR % pc) for pc, spl in _kept if spl == SHARE_SPL}
	free = [i for i in range(1, 7) if i not in reserved and not any(_up(s, LOAN_SPL % i) for s in party)]
	if len(free) < len(unmatched):
		return
	GemRB.RemoveEffects(t, BORROWED_SPL)
	for key, loan in zip(unmatched, free):
		pc = key[0]
		GemRB.ApplySpell(t, LOAN_SPL % loan, pc)
		GemRB.SetGlobal(LOAN_VAR % pc, "GLOBAL", loan)
		_given[key] = t
		print("[DSPsionics] Player%d shares Strength with Player%d" % (pc, t))


def _drop_depleted(pc, spl):
	"""Unmemorize one depleted copy of `spl` (GemRB's onlyDepleted matches by resref, from any index)."""
	c = _copies(pc).get(spl)
	if not c:
		return False
	idx = [i for i in range(GemRB.GetMemorizedSpellsCount(pc, IE_SPELL_TYPE_INNATE, 0, False))
	       if i not in c[0] and GemRB.GetMemorizedSpell(pc, IE_SPELL_TYPE_INNATE, 0, i)["SpellResRef"].upper() == spl]
	if not idx:
		return False
	GemRB.UnmemorizeSpell(pc, IE_SPELL_TYPE_INNATE, 0, idx[0], 1)
	return True


def _keep_sources(pc):
	"""Give `pc` a local variable once, so that a save keeps its effects' sources (CREImporter::GetStoredFileSize
	picks V2 effects for an actor with locals)."""
	if pc not in _sources:
		_sources.add(pc)
		GemRB.ExecuteString('SetGlobal("%s","LOCALS",1)' % SOURCES_VAR, pc)


def Update(pc):
	"""One pass for party member `pc`: charge cast powers (half for a failed check) and kept-up powers' maintenance,
	refill after a recharge, refuse what cannot be paid, and ready each power or its fail variant."""
	powers = _known_powers(pc)
	if not powers:
		return
	cur, mx = GetPSP(pc)
	start = cur
	now = GemRB.GetGameTime()
	spent = refill = False
	for spl in powers:
		key = (pc, spl)
		ready, dep = _state(pc, spl)
		fready = _state(pc, spl + FAIL)[0]
		left = _left.get(key)
		if key in _pending:
			if dep >= 1:
				_pending.discard(key)                  # the sentinel landed; the shape pass below settles it
			continue                                   # no event while it was queued (limit: see the top)
		if left is None:                               # first sight: no event, just shape it below
			if _maint(spl) > 0 and _up(pc, spl):
				_kept.setdefault(key, now + ROUND_SECS)    # kept up in a loaded game
			continue
		lp, lf = left
		cost = Cost(pc, spl)
		if ready < lp:
			cur -= cost * (lp - ready)
			spent = True
			_consume_check(pc, spl, True)
			if _maint(spl) > 0:
				_kept[key] = now + ROUND_SECS
			print("[DSPsionics] Player%d cast %s: -%d PSP, %d/%d left" % (pc, spl, cost, max(cur, 0), mx))
		if fready < lf:
			cur -= cost // 2 * (lf - fready)
			spent = True
			_consume_check(pc, spl, False)
			print("[DSPsionics] Player%d failed the check of %s: -%d PSP, %d/%d left" % (pc, spl, cost // 2, max(cur, 0), mx))
		if ready > lp or fready > lf:
			refill = True
	if refill:
		cur = mx
		print("[DSPsionics] Player%d recharged: %d/%d PSP" % (pc, cur, mx))
	paid = max(cur, 0)
	cur = _maintain(pc, paid, now)
	spent = spent or cur < paid
	if spent or refill or cur != start:
		SetPSP(pc, cur, mx)
	refused = []
	for spl in powers:
		key = (pc, spl)
		if key in _pending:
			continue
		want = 1 if Cost(pc, spl) <= cur else 0
		wp, wf = (want, 0) if not want or _passes(pc, spl) else (0, 1)
		ready, dep = _state(pc, spl)
		fready, fdep = _state(pc, spl + FAIL)
		if ready != wp or dep != 1 or fready != wf or fdep or _left.get(key) != (wp, wf):
			if want == 0 and sum(_left.get(key) or (0, 0)) == 1:
				refused.append(spl)
			_shape(pc, spl, wp)
			_shape_fail(pc, spl, wf)
			_left[key] = (wp, wf)
	if refused and spent:
		if _msg is not None and _msg >= 0:
			GemRB.DisplayString(_msg, 0xd7d7be, pc)
		print("[DSPsionics] Player%d: Insufficient PSPs for %s (%d left)" % (pc, ", ".join(refused), cur))


def Tick():
	try:
		if not GemRB.GetPartySize() or not GemRB.GetCurrentArea():
			return                # EnterGame before the first area (ExecuteString needs one)
	except RuntimeError:          # "No game loaded!": the start menu after quitting a game (the timer keeps running)
		return
	DSSlots.Check()
	for pc in range(1, GemRB.GetPartySize() + 1):
		_keep_sources(pc)
		Update(pc)
		_defend(pc)
		_fist(pc)
	_track_shares()


def _rank_vars(pc):
	return [LOAN_VAR % pc] + [RANK_VAR % (pc, pid) for pid in sorted({c[0] for c in Costs().values()})]


def _forget():
	"""Drop the slot-keyed memory: a new game, or the party's slots shifted (DSSlots)."""
	_left.clear()
	_pending.clear()
	_roll.clear()
	_kept.clear()
	_given.clear()
	_sources.clear()


DSSlots.Register(_rank_vars, _forget)


def Install():
	"""Called by Game.EnterGame: forget the last game's state and start the timer (once per process)."""
	global _installed
	_forget()
	DSSlots.Reset()
	if not _installed:
		_installed = True
		DSTimers.Repeat(Tick, TICK_MS)
	print("[DSPsionics] installed")
