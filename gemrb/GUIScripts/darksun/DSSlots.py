# Dark Sun port: keep per-slot GLOBALs with their PC when party slots shift (task psionics-rank-slot-shift).
#
# Some saved places are keyed by party slot: DSPsionics' ranks DSPR<slot>_<power> and DSDeathBand's DSKO_N<slot>.
# A PC leaving the party shifts the later members down a slot (GemRB's Game::LeaveParty; the port's Prismatic
# Spray and Prismatic Wall petrify with opcode 134, whose fx_set_petrified_state runs LeaveParty for good), so
# those members would read the slot's old values. Check(), run at the start of both modules' timers, compares
# each slot's actor (names, base sex and race) with the last tick's; on a change every registered family of
# GLOBALs is rewritten so each value stays with its PC (a slot with no matching old PC gets 0), and each module's
# hook forgets its slot-keyed memory (as after loading a game).
import GemRB
from ie_stats import IE_SEX, IE_RACE

_roster = None     # [identity of slot 1, 2, ...] at the last Check, None until the first after Reset
_families = []     # [callable(slot) -> GLOBAL names kept with the slot's PC]
_hooks = []        # [callable() run after a shift]


def Register(names, hook=None):
	"""names(slot) -> the GLOBAL names to move with the slot's PC; hook() runs after each shift."""
	if names not in _families:
		_families.append(names)
	if hook and hook not in _hooks:
		_hooks.append(hook)


def Reset():
	"""A game was entered: the next Check takes the party as it is."""
	global _roster
	_roster = None


def _identity(pc):
	return (GemRB.GetPlayerName(pc, 2), GemRB.GetPlayerName(pc, 0),
		GemRB.GetPlayerStat(pc, IE_SEX, 1), GemRB.GetPlayerStat(pc, IE_RACE, 1))


def Check(entering=False):
	"""-> True when the party's slots changed and the registered GLOBALs were moved."""
	global _roster
	now = [_identity(pc) for pc in range(1, GemRB.GetPartySize() + 1)]
	# DS2 can reload multiple custom PCs with identical names, sex and race.
	# Within each such group number them in internal party order, which
	# GameSwapPCs leaves intact. InPartySlot must never exceed size - 1.
	if len(set(now)) < len(now):
		from ie_restype import RES_2DA
		if GemRB.HasResource("dselem", RES_2DA):
			if entering:
				# EvaluateString is unsafe during load. Take this snapshot on the first timer tick.
				return False
			for ident in set(now):
				group = [i for i, who in enumerate(now) if who == ident]
				if len(group) > 1:
					def internal(i):
						return next((k for k in range(len(now)) if GemRB.EvaluateString(
							"InPartySlot(Player%dFill,%d)" % (i + 1, k), True)), i)
					for rank, i in enumerate(sorted(group, key=internal)):
						if rank:
							now[i] = ident + (rank,)
	old = _roster
	_roster = now
	if old is None or now == old:
		return False
	src = {}
	used = set()
	for j, ident in enumerate(now, 1):
		for i, o in enumerate(old, 1):
			if i not in used and o == ident:
				used.add(i)
				src[j] = i
				break
	slots = range(1, max(len(old), len(now)) + 1)
	for names in _families:
		values = {j: [GemRB.GetGameVar(v) for v in names(src[j])] for j in src}
		for j in slots:
			for k, v in enumerate(names(j)):
				val = values[j][k] if j in values else 0
				if val != GemRB.GetGameVar(v):     # unset reads 0: don't add a 0 for every power
					GemRB.SetGlobal(v, "GLOBAL", val)
	print("[DSSlots] party slots changed: %s" % ", ".join("%d<-%s" % (j, src.get(j, "-")) for j in slots))
	for hook in _hooks:
		hook()
	return True
