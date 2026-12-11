# Dark Sun port: party to-hit by difficulty level (task difficulty-player-accuracy; tools/difficulty.py has the table).
#
# Easy gives every party member +1 to hit, Hard and Hideous -1 (difflvls.2da row DSPARTY, column = the
# "Difficulty Level" slider + 1). Monsters get theirs from their race-slot script DSDIFF; a script response on a
# PC would cancel the player's orders (tools/rearattack.py), so this timer applies a ToHitModifier effect
# (source DSDIFP, timing 9) instead, and follows the slider, party changes and loaded games.
import GemRB

TICK_MS = 500
SOURCE = "DSDIFP"
ROW = "DSPARTY"
FX_PERM_AFTER_BONUSES = 9

_installed = False
_has = {}           # PC slot -> the bonus it carries
_table = None


def Bonus():
	"""The party to-hit bonus of the current slider (0 when the table has no DSPARTY row)."""
	global _table
	if _table is None:
		_table = GemRB.LoadTable("difflvls")
	if not _table:
		return 0
	row = _table.GetRowIndex(ROW)
	if row is None:
		return 0
	try:
		slider = int(GemRB.GetVar("Difficulty Level"))
	except (TypeError, ValueError):
		slider = 2
	return _table.GetValue(row, min(max(slider, 0), 4) + 1)


def _set(pc, bonus):
	# remove first: a saved game or a party reorder may have left one on this actor
	GemRB.RemoveEffects(pc, SOURCE)
	if bonus:
		GemRB.ApplyEffect(pc, "ToHitModifier", bonus, 0, "", "", "", SOURCE, FX_PERM_AFTER_BONUSES)
	_has[pc] = bonus


def Tick():
	try:
		n = GemRB.GetPartySize()
		if not n:
			return
		for pc in list(_has):
			if pc > n:
				del _has[pc]
		bonus = Bonus()
		for pc in range(1, n + 1):
			if _has.get(pc) != bonus:
				_set(pc, bonus)
	except RuntimeError:
		return          # no game loaded


def Install():
	global _installed
	# a saved game keeps the effect (timing 9): forget what we applied, the next tick re-applies per slot
	_has.clear()
	if not _installed:
		_installed = True
		GemRB.SetTimer(Tick, TICK_MS, -1)
