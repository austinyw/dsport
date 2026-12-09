# Dark Sun port: rear-attack stand-in for the party (task combat-flank-backstab; tools/rearattack.py has the rule).
#
# A PC whose target is attacking someone else gets +2 to hit. The 2e rear attack needs facing, which stock GemRB's
# to-hit ignores; "busy with someone else" stands in for "behind" (user, 2026-12-08).
#
# Monsters and allies get the same bonus from the first block of DSDIFF (their race-slot script). PCs get it here
# instead: a script block that matches while a PC is busy calls Stop() (core/GameScript/GameScript.cpp:1919) and
# would drop the player's attack order. This timer only evaluates triggers (Sender-free, in the area's context)
# and applies or removes an effect.
import GemRB

TICK_MS = 500
SOURCE = "DSREAR"
BONUS = 2
FX_PERM_AFTER_BONUSES = 9
STATE_DEAD = 0x800
STAT_DISABLEBACKSTAB = 175

_installed = False
_has = set()        # PCs carrying the bonus


def Busy(pc):
	"""True when Player<pc>'s target T lives, can be backstabbed, and is attacking a living X that is not the PC."""
	t = "LastTargetedBy(Player%d)" % pc
	x = "LastTargetedBy(%s)" % t
	tests = ("Exists(%s)" % t, "!StateCheck(%s,%d)" % (t, STATE_DEAD),
		"!CheckStatGT(%s,0,%d)" % (t, STAT_DISABLEBACKSTAB),
		"Exists(%s)" % x, "!StateCheck(%s,%d)" % (x, STATE_DEAD),
		"!IsPlayerNumber(%s,%d)" % (x, pc))
	for s in tests:
		if not GemRB.EvaluateString(s, True):
			return False
	return True


def _set(pc, on):
	# remove first: after a party reorder the slot's actor may already carry it (the effect follows the actor)
	GemRB.RemoveEffects(pc, SOURCE)
	if on:
		GemRB.ApplyEffect(pc, "ToHitModifier", BONUS, 0, "", "", "", SOURCE, FX_PERM_AFTER_BONUSES)
		_has.add(pc)
	else:
		_has.discard(pc)


def Tick():
	try:
		n = GemRB.GetPartySize()
		if not n:
			return
		for pc in list(_has):
			if pc > n:
				_has.discard(pc)
		for pc in range(1, n + 1):
			on = Busy(pc)
			if on != (pc in _has):
				_set(pc, on)
	except RuntimeError:
		return          # no game or area loaded (EvaluateString's GET_GAME)


def Install():
	global _installed
	# a saved game keeps the effect (timing 9): start clean, the next tick puts it back where it belongs
	_has.clear()
	try:
		n = GemRB.GetPartySize()
	except Exception:
		n = 0
	for pc in range(1, n + 1):
		GemRB.RemoveEffects(pc, SOURCE)
	if not _installed:
		_installed = True
		GemRB.SetTimer(Tick, TICK_MS, -1)
