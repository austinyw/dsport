# Dark Sun port: a click with the attack cursor on the picture of a door whose DS object has an attack handler
# (task door-picture-attack-click).
#
# GemRB answers that click with BashDoor (GameControl::HandleDoor), which only tries the lock and gives the door no
# trigger when it fails: the texts of the DS handler ("You hurt your shoulder") never opened. Those doors' leaves are
# invisible actors DS<oid> on either side of the door (tools/actors.py door_host_spots); here BashDoor is replaced by an
# attack on the one nearer to the PC. d_hosts.2da (written by door_hosts there) has these doors per area.
#
# Tick finds the PCs that got an order while the player aimed. A click on a door leaves the attack cursor
# up for one more frame (EF_RESETTARGET), so a PC that is busy with the cursor still up was sent to a door, or its AI
# script gave it something to do. Its order waits for a moment and the next frame tells which: the cursor is gone after a
# click. That is in time for a PC beside the door: this runs before the game's next step, which would bash it.
#
# The replacement stands in the PC's own queue, in front of the BashDoor, so another order given in the same pause
# clears it. The leaf's actor carries it out: only somebody else can clear a PC's queue and then add to it.
import GemRB
import DSGameTimer
from GUIDefines import GTV_INT, GTV_STR, TARGET_MODE_ATTACK

HOLD_TICKS = 4      # the held order, until the next frame
SWAP_TICKS = 15     # BashDoor waits for the leaf's actor to clear it away

_installed = False
_idle = set()       # selected PCs idle in the last frame with the attack cursor up
_held = {}          # PC slot -> leaves [oid] of the door it was sent to


def _under_mouse():
	"""The leaves [oid] of the door under the mouse, [] when it is none with an attack handler."""
	table = GemRB.LoadTable("d_hosts", True, True)
	if not table:
		return []
	info = GemRB.GetAreaInfo()
	x, y = info["PositionX"], info["PositionY"]
	area = GemRB.GetCurrentArea().upper()
	for r in range(table.GetRowCount()):
		if table.GetValue(r, 0, GTV_STR).upper() != area:
			continue
		is_open = GemRB.EvaluateString('OpenState("%s",TRUE)' % table.GetValue(r, 1, GTV_STR), True)
		x0, y0, x1, y1 = (table.GetValue(r, c, GTV_INT) for c in (range(2, 6) if is_open else range(6, 10)))
		if x0 <= x < x1 and y0 <= y < y1:
			leaves = [int(o) for o in table.GetValue(r, 10, GTV_STR).split(".")]
			return [o for o in leaves if GemRB.GetGameVar("TA%d" % o)]     # TA<oid>: its attack handler (bafbuild)
	return []


def _nearest(pc, leaves):
	"""The leaf whose actor is nearest to the PC, None when they are all gone (the door is smashed)."""
	import DSExpr
	me = DSExpr._locate("Player%d" % pc)
	spots = {o: DSExpr._locate('"DS%d"' % o) for o in leaves}
	far = {o: (p[0] - me[0]) ** 2 + (p[1] - me[1]) ** 2 for o, p in spots.items() if p and me}
	return min(far, key=far.get, default=None)


def Hold(pc):
	"""pc got an order while the attack cursor is up: hold it if the mouse is on a door with a handler."""
	leaves = _under_mouse()
	if leaves:
		_held[pc] = leaves
		GemRB.ExecuteString("SmallWait(%d)" % HOLD_TICKS, pc)


def Release(clicked):
	"""The frame after Hold. clicked: the attack cursor is gone, so the orders were clicks on the door."""
	for pc, leaves in sorted(_held.items()):
		if clicked:
			_swap(pc, leaves)
	_held.clear()


def Clicked(pc):
	"""pc was sent somewhere by a click that is not on a creature, seen with the cursor already gone."""
	leaves = _under_mouse()
	if leaves:
		_swap(pc, leaves)


def _swap(pc, leaves):
	oid = _nearest(pc, leaves)
	if oid is None:
		return
	# each goes in front of the last one: clear, attack, wait, BashDoor
	GemRB.ExecuteString("SmallWait(%d)" % SWAP_TICKS, pc)
	GemRB.ExecuteString('ActionOverride("DS%d",ForceAttack(Player%d,Myself))' % (oid, pc), pc)
	GemRB.ExecuteString('ActionOverride("DS%d",ClearActions(Player%d))' % (oid, pc), pc)
	print("[DSDoorAttack] Player%d attacks the door's leaf DS%d" % (pc, oid))


def Clear():
	_idle.clear()
	_held.clear()


def _is_idle(pc):
	return GemRB.EvaluateString("ObjectActionListEmpty(Player%d)" % pc, True)


def _over_actor():
	"""A creature overlapping the door takes the click. Its LOCALS are separate from the area's."""
	GemRB.SetGlobal("DSHOVER", "LOCALS", 1)
	none = GemRB.EvaluateString('Global("DSHOVER","LOCALS",1)', True)
	GemRB.SetGlobal("DSHOVER", "LOCALS", 0)
	return not none


def Tick():
	"""Check every frame while the mouse is still on the clicked target."""
	try:
		aiming = GemRB.GameControlGetTargetMode() == TARGET_MODE_ATTACK
		Release(not aiming)
		if aiming:
			selected = [pc for pc in range(1, GemRB.GetPartySize() + 1) if GemRB.GameIsPCSelected(pc)]
			idle = {pc for pc in selected if _is_idle(pc)}
			for pc in selected:
				if pc in _idle and pc not in idle:
					Hold(pc)
			_idle.clear()
			_idle.update(idle)
		elif _idle:
			sent = [pc for pc in sorted(_idle) if not _is_idle(pc)]
			_idle.clear()
			if sent and not _over_actor():
				for pc in sent:
					Clicked(pc)
	except RuntimeError:
		Clear()      # no game or area loaded, or the PC left


def Install():
	global _installed
	Clear()
	if not _installed:
		_installed = True
		DSGameTimer.Install(Tick, 0)
