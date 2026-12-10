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
# with a stored maximum gets (SetMaxPSP; DS1's default party, whose captured maxima the formula does not give).
#
# Not here (follow-ups): the power check (a failed check pays half), maintenance of kept-up powers, the
# psionic defence, monsters' pools, Domination's cost by the target's level (charged as its lowest tier, 3).
import GemRB
import GUICommon
from GUIDefines import IE_SPELL_TYPE_INNATE
from ie_stats import IE_XPVALUE, IE_LEVEL, IE_LEVEL2, IE_LEVEL3, IE_STR, IE_INT, IE_WIS, IE_CON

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
ENHANCED_STRENGTH, DOMINATION, MASS_DOMINATION = 154, 159, 160
DOMINATION_MIN = 3

_costs = None                     # {resref: (power id, cost, maintenance)}
_msg = None                       # strref of "Insufficient PSPs" (DSPSPOOL.2DA)
_left = {}                        # {(party slot, resref): ready copies this module left}
_pending = set()                  # {(party slot, resref)}: its sentinel's RemoveSpellRES is queued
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
			_costs[spl] = (int(spl[4:]), T.GetValue(row, "COST"), T.GetValue(row, "MAINT"))
		_msg = GemRB.LoadTable("dspspool").GetValue("NO_PSP", "STRREF")
	return _costs


def _levels(pc):
	"""-> (psionicist level or 0, the other classes' highest level)."""
	members = GUICommon.GetClassRowName(pc).split("_")
	levels = [GemRB.GetPlayerStat(pc, s) for s in (IE_LEVEL, IE_LEVEL2, IE_LEVEL3)][:len(members)]
	psi = levels[members.index("CLASS13")] if "CLASS13" in members else 0
	others = [lv for m, lv in zip(members, levels) if m != "CLASS13"]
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
	pid, cost, _maint = Costs()[spl]
	if pid == ENHANCED_STRENGTH:
		return max(0, (24 - GemRB.GetPlayerStat(pc, IE_STR)) * 2)
	if pid in (DOMINATION, MASS_DOMINATION):
		return DOMINATION_MIN
	return cost


def _copies(pc):
	"""-> {resref: (ready memorized indexes, depleted count)} of the PC's psionic powers (innate, level 1)."""
	out = {}
	for i in range(GemRB.GetMemorizedSpellsCount(pc, IE_SPELL_TYPE_INNATE, 0, False)):
		ms = GemRB.GetMemorizedSpell(pc, IE_SPELL_TYPE_INNATE, 0, i)
		spl = ms["SpellResRef"].upper() if ms else ""
		if spl in Costs():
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
	_left[key] = want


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


def Update(pc):
	"""One pass for party member `pc`: charge cast powers, refill after a recharge, refuse what cannot be paid."""
	powers = _known_powers(pc)
	if not powers:
		return
	cur, mx = GetPSP(pc)
	spent = refill = False
	for spl in powers:
		key = (pc, spl)
		ready, dep = _state(pc, spl)
		left = _left.get(key)
		if key in _pending:
			if dep >= 1:
				_pending.discard(key)                  # the sentinel landed; the shape pass below settles it
			continue                                   # no event while it was queued (limit: see the top)
		if left is None:
			continue                                   # first sight: no event, just shape it below
		if ready < left:
			cur -= Cost(pc, spl) * (left - ready)
			spent = True
			print("[DSPsionics] Player%d cast %s: -%d PSP, %d/%d left" % (pc, spl, Cost(pc, spl), max(cur, 0), mx))
		elif ready > left:
			refill = True
	if refill:
		cur = mx
		print("[DSPsionics] Player%d recharged: %d/%d PSP" % (pc, cur, mx))
	cur = max(cur, 0)
	if spent or refill:
		SetPSP(pc, cur, mx)
	refused = []
	for spl in powers:
		key = (pc, spl)
		if key in _pending:
			continue
		want = 1 if Cost(pc, spl) <= cur else 0
		ready, dep = _state(pc, spl)
		if ready != want or dep != 1 or _left.get(key) != want:
			if want == 0 and _left.get(key) == 1:
				refused.append(spl)
			_shape(pc, spl, want)
	if refused and spent:
		if _msg is not None and _msg >= 0:
			GemRB.DisplayString(_msg, 0xd7d7be, pc)
		print("[DSPsionics] Player%d: Insufficient PSPs for %s (%d left)" % (pc, ", ".join(refused), cur))


def Tick():
	if not GemRB.GetPartySize() or not GemRB.GetCurrentArea():
		return                    # the start menu, or EnterGame before the first area (ExecuteString needs one)
	for pc in range(1, GemRB.GetPartySize() + 1):
		Update(pc)


def Install():
	"""Called by Game.EnterGame: forget the last game's state and start the timer (once per process)."""
	global _installed
	_left.clear()
	_pending.clear()
	if not _installed:
		_installed = True
		GemRB.SetTimer(Tick, TICK_MS)
	print("[DSPsionics] installed")
