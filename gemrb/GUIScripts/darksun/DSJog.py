# Dark Sun port: jog is faster than walk (task jog-faster-than-walk, user answers 2026-12-20).
#
# GemRB 0.9.5 moves a non-ini game at 1500 / IE_MOVEMENTRATE whether Always Run (jog) is on or not; jog only
# swapped the stance. While jog is on and the party is out of combat, this timer gives every party member a
# movement-rate effect (opcode 126 MovementRateModifier, percentage mode, source DSJOG) of JOG_PERCENT: rate 9
# -> 13, 7 -> 10 px per tick (measured on D1RG03). Walk, or combat (the CombatCounter that DPLAYER2/3 and
# DSCOMBAT gate on, read as CombatCounterGT(0)), takes it away. NPC script runs (RunToPoint, RunAwayFrom) get
# nothing: only party slots are touched. The effect has timing 9 like DSDiffParty's, so a save keeps it; every
# change removes the party's opcode-126 percent effects first and Install forgets what it applied, so a loaded
# game never stacks it. The walk cycle is not re-strided for the faster move (follow-up jog-stride-match).
#
# Combat turns the mode itself off (task jog-off-in-combat, user 2026-12-24): move orders walk, the button says WALK,
# and jog comes back after the fight if it was on before. R or the button in combat only flips what comes back.
# An earlier RunToPoint or a double click can still request RUN on each step. Correct it before drawing.
#
# A PC sent to attack walks (task attack-neutral-large-creature-stalls): GemRB 0.9.5 stops a walker 6 steps before
# an actor in its way and drops the Attack if that is short of weapon range. 6 jog steps (60 px) stop it at up to
# 76 px from the target, melee reaches about 60, so attacks on neutrals (no combat yet) never came to a swing.
# Python cannot see a PC's action, but it sees the attack cursor: the selected PCs lose the bonus while the player
# aims and until their orders are done. Not needed on GemRB with upstream 8ce3f77e1 (after 0.9.5).
import GemRB
import DSGameTimer
from GUIDefines import TARGET_MODE_ATTACK

JOG_PERCENT = 150          # jog speed in percent of walk (user: about 1.5x)
TICK_MS = 500
SOURCE = "DSJOG"
MOD_PERCENT = 2
FX_PERM_AFTER_BONUSES = 9

_installed = False
_pending = False    # one post-movement event outstanding, including while paused
_resume = None      # in combat: is jog turned on again after it? None: out of combat
_has = {}           # PC slot -> the percent it carries (0: none)
_attackers = set()  # PC slots aimed at a target (attack cursor) and not idle since


def InCombat():
	return bool(GemRB.EvaluateString("CombatCounterGT(0)", True))


def _set_mode(run):
	"""Set jog (1) or walk (0): GameControl's flag, the var and the run button."""
	if bool(GemRB.GetVar("Always Run")) == bool(run):
		return
	GemRB.GameControlToggleAlwaysRun()
	print("[DSJog] Always Run %d (combat %s)" % (run, "over" if run else "on"))
	import DSMenuButtons
	DSMenuButtons.UpdateRun()


def _walk_stance():
	for pc in range(1, GemRB.GetPartySize() + 1):
		if GemRB.EvaluateString("AnimState(Player%d,15)" % pc, True):
			GemRB.ApplyEffect(pc, "AnimationStateChange", 0, 10)


def _after_step():
	global _pending
	_pending = False
	if _resume is not None:
		_walk_stance()


def _arm_walk():
	# Game::UpdateScripts calls the event after all maps step, then clears its single slot.
	# Re-arm from the frame timer, never from the event itself. A kept death event has priority.
	global _pending
	if _resume is not None and not _pending:
		_pending = True
		GemRB.SetTimedEvent(_after_step, 0)


def _combat_mode():
	"""The party walks in combat; after it, jog comes back if it was on before (or R asked for it meanwhile)."""
	global _resume
	if InCombat():
		if _resume is None:
			_resume = bool(GemRB.GetVar("Always Run"))
			_walk_stance()
			_arm_walk()
		_set_mode(0)
	elif _resume is not None:
		if _resume:
			_set_mode(1)
		_resume = None


def ToggleInCombat():
	"""R or the run button in combat: the party keeps walking, the press flips what comes back after the fight.
	-> True: jog comes back, False: walk stays, None: no combat, nothing done."""
	global _resume
	_combat_mode()   # a press can beat the timer at either end of a fight
	if _resume is not None:
		_resume = not _resume
	return _resume


def Wanted():
	"""The bonus the party should carry now: JOG_PERCENT while jogging (never in combat: _combat_mode), else 0."""
	return JOG_PERCENT if GemRB.GetVar("Always Run") else 0


def _attacking(pc):
	"""Is the player aiming pc at a target, or has pc been busy ever since? Another order given meanwhile (a move
	after the attack) is walked too, until pc is idle."""
	if GemRB.GameControlGetTargetMode() == TARGET_MODE_ATTACK and GemRB.GameIsPCSelected(pc):
		_attackers.add(pc)
	elif pc in _attackers and GemRB.EvaluateString("ObjectActionListEmpty(Player%d)" % pc, True):
		_attackers.discard(pc)
	return pc in _attackers


def _set(pc, pct):
	# by opcode and mode, not RemoveEffects(pc, SOURCE): a v1 CRE in a save keeps the effect but not its source
	# resref, so after a load the source match missed it and the bonus stacked (jog_speed: 2 per PC). Opcode 126
	# is ours alone: the port's slows and Cannot Move use 176 (tools/spells.py), no item carries 126.
	GemRB.DispelEffect(pc, "MovementRateModifier", MOD_PERCENT)
	if pct:
		GemRB.ApplyEffect(pc, "MovementRateModifier", pct, MOD_PERCENT, "", "", "", SOURCE, FX_PERM_AFTER_BONUSES)
	_has[pc] = pct


def Tick():
	try:
		n = GemRB.GetPartySize()
		if not n:
			return
		for pc in list(_has):
			if pc > n:
				del _has[pc]
		_combat_mode()
		want = Wanted()
		for pc in range(1, n + 1):
			pct = 0 if _attacking(pc) else want
			if _has.get(pc) != pct:
				_set(pc, pct)
	except RuntimeError:
		return          # no game or area loaded (EvaluateString's GET_GAME)


def Install():
	global _installed, _resume, _pending
	_pending = False
	_resume = None      # EnterGame has just turned jog on; a game loaded in combat walks from the next tick
	# a saved game keeps the effect (timing 9): forget what we applied, the next tick removes and re-applies per slot
	_has.clear()
	_attackers.clear()
	if not _installed:
		_installed = True
		DSGameTimer.Install(Tick, TICK_MS)
		GemRB.SetTimer(_arm_walk, 0, -1)
