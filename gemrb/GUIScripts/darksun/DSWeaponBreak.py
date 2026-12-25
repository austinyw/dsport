# Dark Sun port: weapon breakage on Hard and Hideous (task difficulty-gear-degradation-build).
#
# Rule (DS box set Rules Book p. 51, Revised Campaign Setting p. 54): a successful attack that inflicts maximum
# damage breaks an obsidian, bone, wood (or stone) weapon on a roll of 1 on 1d20. The port applies it on Hard and
# Hideous only ("Difficulty Level" slider 3 and 4), to non-magical melee weapons (tools/items.py breakable()).
#
# GemRB effects cannot see the damage roll. Each breakable weapon's melee header carries one on-hit effect, target
# self: opcode 282 (ScriptingState) SCRIPTINGSTATE10 = 1 for 3 s, source = the weapon (Item::GetEffectBlock applies
# self-target effects of a hit to the wielder; a miss applies none). This timer counts those effects on each PC's
# equipped weapon and off-hand (shield slot) weapon (GemRB.CountEffects); each new one is a hit, which breaks the weapon 1 time in ODDS
# (dsbreak.2da: 20 x sides^dice, the chance of a maximum-damage hit times 1 in 20). A broken weapon becomes the
# game's Broken Weapon (dsbreak.2da BROKEN) in the same slot, and the message log says so (MESSAGE).
import GemRB
from ie_slots import SLOT_SHIELD, SLOT_WEAPON

TICK_MS = 100
TABLE = "dsbreak"
STATE = 9            # SCRIPTINGSTATE10 (tools/items.py BREAK_STATE)
HARD = 3             # "Difficulty Level" slider: 3 Hard, 4 Hideous (tools/difficulty.py LEVELS)
COLOR = 0xd7d7be

_installed = False
_odds = None         # {weapon resref: N}
_broken = ""
_message = -1
_seen = {}           # {pc: {weapon resref in either hand: its hit-effect count at the last tick}}
Hits = {}            # {pc: hits seen with a breakable weapon} (all levels; the scenario reads it)
Broken = []          # [(pc, weapon resref, message text, slot)] of every break this session


def _load():
	global _odds, _broken, _message
	if _odds is not None:
		return
	_odds = {}
	t = GemRB.LoadTable(TABLE, True)
	if not t:
		return
	for i in range(t.GetRowCount()):
		row = t.GetRowName(i).upper()
		v = t.GetValue(i, 0)
		if row == "BROKEN":
			_broken = str(v)
		elif row == "MESSAGE":
			_message = int(v)
		else:
			_odds[row] = int(v)


def Odds(resref):
	"""N of the 1-in-N break chance per hit, or 0 for a weapon that never breaks."""
	_load()
	return _odds.get(resref.upper(), 0)


def Active():
	return GemRB.GetVar("Difficulty Level") >= HARD


def Roll(n):
	"""True 1 time in n (the scenario replaces it)."""
	return GemRB.Roll(1, n, 0) == 1


def Break(pc, slot, resref):
	"""Replace Player<pc>'s weapon in slot with Broken Weapon and log the message."""
	item = GemRB.GetItem(resref)
	name = GemRB.GetString(item["ItemNameIdentified"]) if item else resref
	GemRB.RemoveItem(pc, slot)
	GemRB.CreateItem(pc, _broken, slot)
	GemRB.SetToken("DSBRKPC", GemRB.GetPlayerName(pc, 1))
	GemRB.SetToken("DSBRKITEM", name.lower())
	text = ""
	if _message >= 0:
		GemRB.DisplayString(_message, COLOR)
		text = GemRB.GetString(_message, 16)   # STRING_FLAGS_RESOLVE_TAGS, as the log resolves it
	Broken.append((pc, resref.upper(), text, slot))
	print("[DSWeaponBreak] Player%d: %s -> %s (%s)" % (pc, resref, _broken, text))


def Hands(pc):
	"""{weapon resref: [slots]} of Player<pc>'s breakable weapons: the equipped one and an off-hand one."""
	out = {}
	# GetSlots counts the pack's slots (type -1) in
	off = [s for s in GemRB.GetSlots(pc, SLOT_SHIELD, 1) if GemRB.GetSlotType(s)["Type"] in (SLOT_SHIELD, SLOT_SHIELD | SLOT_WEAPON)]
	for slot in [GemRB.GetEquippedQuickSlot(pc)] + off:
		item = GemRB.GetSlotItem(pc, slot)
		res = item["ItemResRef"].upper() if item else ""
		if res and Odds(res) and slot not in out.get(res, []):
			out.setdefault(res, []).append(slot)
	return out


def Update(pc):
	# The hit effects only name their source weapon, not the hand, so they are counted per resref: two of the
	# same weapon share one count, and a break picks either hand at random (dual-wielders alternate hands).
	hands = Hands(pc)
	last = _seen.get(pc, {})
	seen = {}
	for res, slots in hands.items():
		cnt = GemRB.CountEffects(pc, "ScriptingState", 1, STATE, "", res)
		seen[res] = cnt
		new = cnt - last.get(res, 0)
		if new <= 0:
			continue
		Hits[pc] = Hits.get(pc, 0) + new
		if not Active():
			continue
		n = Odds(res)
		for _ in range(new):
			if Roll(n):
				slot = slots[0] if len(slots) == 1 else slots[GemRB.Roll(1, len(slots), -1)]
				Break(pc, slot, res)
				break
	if seen:
		_seen[pc] = seen
	else:
		_seen.pop(pc, None)


def Tick():
	try:
		n = GemRB.GetPartySize()
		if not n or not GemRB.GetCurrentArea():
			return
	except RuntimeError:          # no game loaded (the start menu after quitting; the timer keeps running)
		return
	for pc in range(1, n + 1):
		Update(pc)


def Install():
	global _installed
	_seen.clear()
	if not _installed:
		_installed = True
		GemRB.SetTimer(Tick, TICK_MS, -1)
