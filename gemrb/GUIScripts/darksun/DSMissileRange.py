# Dark Sun port: the 2e rules' -2 to hit at medium range (task ds1-missile-range-cells; tools/missilerange.py has the
# rule and the ranges).
#
# GemRB's to-hit knows no distance. The global script notes in DSFAR<n> how far off Player<n>'s target is: 0 no target,
# 1 within 10 yards, 2 beyond. dsrange.2da lists the weapons that can shoot at medium range within sight, with their
# short range: 10 yards (daggers, darts, nets) or 0 (the staff sling has none, so every shot of it is a medium one).
# As DSRearAttack.py, this timer only reads and applies or removes an effect, so no order of the player is lost.
import GemRB
import DSGameTimer

TICK_MS = 500
SOURCE = "DSRANGE"
PENALTY = -2
FX_PERM_UNSAVED = 8         # as DSRearAttack.py: a save keeps no copy without its source
STYLE_MASK, STYLE_RANGED = 15, 2    # GetCombatDetails "Flags": WEAPON_STYLEMASK, WEAPON_RANGED
DAGGER = "DI30005"         # DS1 only, IT1R 84
DAGGER_SOURCE = "DSDAGAPR"

_installed = False
_has = set()        # PCs carrying the penalty
_short = {}         # weapon resref -> short range in yards


def _load():
	_short.clear()
	table = GemRB.LoadTable("dsrange", True)
	if table:
		for i in range(table.GetRowCount()):
			_short[table.GetRowName(i).upper()] = int(table.GetValue(i, 0))


def Medium(pc):
	"""True when Player<pc> shoots or throws at a target beyond its weapon's short range."""
	far = GemRB.GetGameVar("DSFAR%d" % pc)
	if not far:
		return False
	item = GemRB.GetSlotItem(pc, GemRB.GetEquippedQuickSlot(pc))
	short = _short.get(item["ItemResRef"].upper()) if item else None
	if short is None or (short and far < 2):
		return False
	# a dagger with a throwing header may be in melee use
	return GemRB.GetCombatDetails(pc, 0)["Flags"] & STYLE_MASK == STYLE_RANGED


def _set(pc, on):
	# remove first: after a party reorder the slot's actor may already carry it (the effect follows the actor)
	GemRB.RemoveEffects(pc, SOURCE)
	if on:
		GemRB.ApplyEffect(pc, "ToHitModifier", PENALTY, 0, "", "", "", SOURCE, FX_PERM_UNSAVED)
		_has.add(pc)
	else:
		_has.discard(pc)


def _dagger_rate(pc):
	# An equipped effect would also set melee APR. Check the actor's own effect
	# after party reorders and loads. Ship 0.9.6 still floors actual swings at 1.
	item = GemRB.GetSlotItem(pc, GemRB.GetEquippedQuickSlot(pc))
	throwing = (item and item["ItemResRef"].upper() == DAGGER and
	            GemRB.GetCombatDetails(pc, 0)["Flags"] & STYLE_MASK == STYLE_RANGED)
	applied = GemRB.CountEffects(pc, "AttacksPerRoundModifier", 6, 1, "", DAGGER_SOURCE)
	if throwing and not applied:
		# Set one half attack (CRE code 6), as in DSUN's missile mode.
		GemRB.ApplyEffect(pc, "AttacksPerRoundModifier", 6, 1, "", "", "", DAGGER_SOURCE, FX_PERM_UNSAVED)
	elif applied and not throwing:
		GemRB.RemoveEffects(pc, DAGGER_SOURCE)


def Tick():
	try:
		n = GemRB.GetPartySize()
		for pc in list(_has):
			if pc > n:
				_has.discard(pc)
		for pc in range(1, n + 1):
			if DAGGER in _short:
				_dagger_rate(pc)
			on = Medium(pc)
			if on != (pc in _has):
				_set(pc, on)
	except RuntimeError:
		return          # no game or area loaded


def Install():
	global _installed
	_has.clear()        # timing 8 is not saved: the next tick puts it where it belongs
	_load()
	if not _installed:
		_installed = True
		DSGameTimer.Install(Tick, TICK_MS)
