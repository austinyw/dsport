# Dark Sun port: DS1 death / unconscious band (task death-unconscious-band).
#
# DS1 rules (manual p15, opends combat-flow.md section 7):
#   - 0 to -9 HP: unconscious (helpless, skips turns, lies down); healing above 0 HP wakes the PC.
#   - -10 HP or less (including a single hit of HP + 10 or more): dead.
#   - Bleed: an unconscious PC loses 1 HP per round (6 s of game time) until healed or dead at -10 HP,
#     matching AD&D 2e dying rules and preventing softlock if all PCs are knocked out.
#
# GemRB's pcf_hitpoint kills any actor at HP <= 0 unless IE_MINHITPOINTS >= 1. Each living PC keeps
# IE_MINHITPOINTS = 1 and runs gemrb/baf/DSDEATH<pc>.baf (tools/dsdeath.py) on SCR_OVERRIDE (slot 0, which
# still runs when CS_PARTY_AI is off; falls back to SCR_RACE if another script holds slot 0): whenever a hit
# clamps HP to 1 (HP(Myself,1) + TookDamage()), DSDEATH<pc> records actor->LastDamage into
# GLOBAL DS_LD<pc> and increments DS_LH<pc>. This module's timer reads DS_LH<pc>/DS_LD<pc>:
#   - net_hp = prev_hp - dmg: <= -10 kills (clears IE_MINHITPOINTS, applies Death);
#     <= 0 knocks out (State:Helpless param2=1 timing=8 source="DSKO", stores ko = 1 - net_hp in DSKO_N<pc>).
#     GemRB refuses to save while a PC is helpless (CanSave, SaveGameIterator.cpp:469). Timing 8 keeps the effect
#     out of a save anyway: a save drops an effect's source, so RemoveEffects could not end a saved copy.
#   - While unconscious (DSKO_N<pc> in 1..10, virtual HP = 1 - ko):
#     * healing raises HP above 1 -> net_hp = (1 - ko) + (cur_hp - 1); >= 1 wakes up (RemoveEffects "DSKO",
#       sets HP = net_hp), <= 0 updates DSKO_N<pc> and resets HP to 1.
#     * every 6 s of game time (one round) without healing, ko increments by 1; ko >= 11 (-10 HP) kills.
#   - GemRB runs no script of a STATE_HELPLESS actor, so hits on an unconscious PC reach DS_LH<pc>/DS_LD<pc> another
#     way: the spell DSKOW<pc> on the PC flags each hit and the global script reads its damage (tools/dsdeath.py).
#     They lower the virtual HP at once: 1 - ko - dmg <= -10 kills. They don't restart the bleed's round.
#   - Direct Kill() / fx_death bypasses IE_MINHITPOINTS and still kills immediately (ds2_pc_death).
import GemRB
import DSGameTimer
import DSSlots
from ie_stats import IE_HITPOINTS, IE_MINHITPOINTS, IE_STATE_ID, STATE_DEAD, STATE_HELPLESS

TICK_MS = 100
SCR_OVERRIDE = 0
SCR_RACE = 5
FX_PERM_UNSAVED = 8
FX_PERM = 1
BLEED_SECONDS = 6  # 1 round; GemRB.GetGameTime() returns seconds (GameTime / ticks per second, GUIScript.cpp:4778)
KO_SOURCE = "DSKO"
WATCH = "DSKOW%d"  # spell and effect source: watches an unconscious PC for hits
SLOTS = range(1, 7)

_installed = False
_prev_hp = {}       # {pc: last seen HP while awake}
_last_seq = {}      # {pc: last processed DS_LH<pc>}
_hit_down = set()   # PCs hit while unconscious
_bleed_at = {}      # {pc: GameTime of last bleed/knockout}


def _ko_var(pc):
	return "DSKO_N%d" % pc


def _unwatch(pc):
	for n in SLOTS:          # any slot's: the PC may have changed slots while down
		GemRB.RemoveEffects(pc, WATCH % n)
	GemRB.SetGlobal("DSKOH%d" % pc, "GLOBAL", 0)


def _watch(pc):
	_unwatch(pc)
	GemRB.ApplySpell(pc, WATCH % pc, pc)


def _kill_pc(pc):
	_unwatch(pc)
	GemRB.RemoveEffects(pc, KO_SOURCE)
	GemRB.SetGlobal(_ko_var(pc), "GLOBAL", 0)
	GemRB.SetPlayerStat(pc, IE_MINHITPOINTS, 0)
	GemRB.ApplyEffect(pc, "Death", 0, 4, "", "", "", "", FX_PERM)
	_bleed_at.pop(pc, None)


def _knock_out(pc, net_hp, now):
	ko = 1 - net_hp  # 1 = 0 HP, 10 = -9 HP
	GemRB.SetGlobal(_ko_var(pc), "GLOBAL", ko)
	GemRB.ApplyEffect(pc, "State:Helpless", 0, 1, "", "", "", KO_SOURCE, FX_PERM_UNSAVED)
	_watch(pc)
	_hit_down.discard(pc)
	_bleed_at[pc] = now


def _wake_up(pc, net_hp):
	_unwatch(pc)
	if net_hp == 1 and pc in _hit_down:
		# DSDEATH<pc> would take a hit from while the PC was down for a new one: have it drop those first
		GemRB.SetGlobal("DS_WK%d" % pc, "GLOBAL", 1)
	GemRB.RemoveEffects(pc, KO_SOURCE)
	GemRB.SetGlobal(_ko_var(pc), "GLOBAL", 0)
	GemRB.SetPlayerStat(pc, IE_HITPOINTS, net_hp)
	_prev_hp[pc] = net_hp
	_bleed_at.pop(pc, None)
	_hit_down.discard(pc)


def Tick(entering=False):
	try:
		n = GemRB.GetPartySize()
	except Exception:
		return
	if not n:
		return
	DSSlots.Check(entering)  # a PC left (petrified): DSKO_N<slot> moves with its PC, the memory below restarts
	now = GemRB.GetGameTime()
	for pc in range(1, n + 1):
		state = GemRB.GetPlayerStat(pc, IE_STATE_ID)
		if state & STATE_DEAD:
			if GemRB.GetGameVar(_ko_var(pc)):
				GemRB.SetGlobal(_ko_var(pc), "GLOBAL", 0)
				_unwatch(pc)   # killed while down by something else (Kill(), a death effect)
			_bleed_at.pop(pc, None)
			_prev_hp.pop(pc, None)
			continue

		if GemRB.GetPlayerStat(pc, IE_MINHITPOINTS) != 1:
			GemRB.SetPlayerStat(pc, IE_MINHITPOINTS, 1)
		# the script follows its actor, the variables follow the slot: re-check after a party reorder.
		# Keep DSDEATH on SCR_OVERRIDE (slot 0) so it still runs with CS_PARTY_AI off (Scriptable.cpp:323);
		# if another script (e.g. a scenario probe) holds slot 0, leave it alone and fall back to SCR_RACE.
		want = "DSDEATH%d" % pc
		ovr = (GemRB.GetPlayerScript(pc, SCR_OVERRIDE) or "").upper()
		race = (GemRB.GetPlayerScript(pc, SCR_RACE) or "").upper()
		if ovr in ("", "NONE") or ovr.startswith("DSDEATH"):
			if ovr != want:
				GemRB.SetPlayerScript(pc, want, SCR_OVERRIDE)
			if race.startswith("DSDEATH"):
				GemRB.SetPlayerScript(pc, "", SCR_RACE)
		else:
			if race != want:
				GemRB.SetPlayerScript(pc, want, SCR_RACE)

		cur_hp = GemRB.GetPlayerStat(pc, IE_HITPOINTS)
		ko = GemRB.GetGameVar(_ko_var(pc))
		seq = GemRB.GetGameVar("DS_LH%d" % pc)

		if pc not in _last_seq:
			_last_seq[pc] = seq
			_prev_hp[pc] = cur_hp
			if ko and not (state & STATE_HELPLESS):
				GemRB.ApplyEffect(pc, "State:Helpless", 0, 1, "", "", "", KO_SOURCE, FX_PERM_UNSAVED)
			if ko:
				_watch(pc)       # a save from before DSKOW, or the PC changed slots
			if ko and pc not in _bleed_at:
				_bleed_at[pc] = now
			continue

		if seq != _last_seq[pc]:
			_last_seq[pc] = seq
			dmg = GemRB.GetGameVar("DS_LD%d" % pc)
			if ko == 0:
				net_hp = _prev_hp.get(pc, cur_hp) - dmg
			else:
				net_hp = (1 - ko) - dmg
			if net_hp <= -10:
				_kill_pc(pc)
			elif ko:
				_hit_down.add(pc)
				GemRB.SetGlobal(_ko_var(pc), "GLOBAL", 1 - net_hp)
			elif net_hp <= 0:
				_knock_out(pc, net_hp, now)
			else:
				_prev_hp[pc] = cur_hp
			continue

		if ko > 0:
			if cur_hp > 1:
				healed = cur_hp - 1
				net_hp = (1 - ko) + healed
				if net_hp >= 1:
					_wake_up(pc, net_hp)
				else:
					GemRB.SetGlobal(_ko_var(pc), "GLOBAL", 1 - net_hp)
					GemRB.SetPlayerStat(pc, IE_HITPOINTS, 1)
					_bleed_at[pc] = now
			else:
				last_b = _bleed_at.get(pc, now)
				if now >= last_b + BLEED_SECONDS:
					rounds = (now - last_b) // BLEED_SECONDS
					ko += rounds
					_bleed_at[pc] = last_b + rounds * BLEED_SECONDS
					if ko >= 11:
						_kill_pc(pc)
					else:
						GemRB.SetGlobal(_ko_var(pc), "GLOBAL", ko)
		elif cur_hp > 1:
			# keep the last pre-clamp HP while waiting for DSDEATH.baf to post DS_LH<pc>
			_prev_hp[pc] = cur_hp
			if GemRB.GetGameVar("DS_WK%d" % pc):
				GemRB.SetGlobal("DS_WK%d" % pc, "GLOBAL", 0)


def _forget():
	_prev_hp.clear()
	_last_seq.clear()
	_bleed_at.clear()
	_hit_down.clear()


DSSlots.Register(lambda pc: [_ko_var(pc)], _forget)


def Install():
	global _installed
	_forget()
	DSSlots.Reset()
	Tick(entering=True)
	if not _installed:
		_installed = True
		DSGameTimer.Install(Tick, TICK_MS)
