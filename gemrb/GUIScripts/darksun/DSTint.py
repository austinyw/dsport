# Dark Sun port: DS2's palette tints (REQUEST 26, tools/translate/ds2req.py; task gpl-sites-ds2-requests).
#
# DSUN.EXE (file 0x8D95F) adds a little red, green or blue to every palette entry per step, so the whole screen turns that
# colour, and later moves the palette back to the region's, one unit per step (0x8DAEE). GemRB can only fade to black, so
# a window over everything, deaf to the mouse, holds a see-through colour. A script writes a tint into DSTINT0..7
# (colour * 1000 + steps, or 1 to go back); this timer takes them in that order and plays one after the other.
import GemRB
import DSGameTimer
from GUIDefines import *

TICK_MS = 50
WIN_ID = 7340
WINDOW_VIEW = 255           # CreateView type of a window (no GUIDefines name)
SLOTS = 8
BACK = 1
FULL = 64.0                 # units of a VGA palette channel
BACK_UNITS = 1000 / 80.0    # units a second on the way back (speed 1, 80 ms a step)
SCENE = 0.3                 # a typical channel of a DS screen: adding n to it looks like laying 1 over it with alpha n / 0.7
MAX_ALPHA = 0.6             # the engine adds light, so the picture never vanishes under it

_installed = False
_state = {}


def _reset():
	_close()
	_state.update({"now": [0.0, 0.0, 0.0], "queue": [], "area": None})


def _close():
	win = _state.pop("win", None)
	if win:
		try:
			win.Close()
		except RuntimeError:
			pass


def Steps(value):
	"""(units a channel gains, seconds it takes, the channels) of a tint value."""
	colour, b = divmod(value, 1000)
	units = b // 10 * 640 // 100
	units = 64 if units == 57 else units
	speed = max(b % 10, 1)
	turns = -(-units // speed)
	return units, turns * (90 - 10 * speed) / 1000.0, [colour // 100 % 10, colour // 10 % 10, colour % 10]


def _show():
	n = max(_state["now"]) / FULL
	if n <= 0:
		_close()
		return
	if not _state.get("win"):
		size = GemRB.GetSystemVariable(SV_WIDTH), GemRB.GetSystemVariable(SV_HEIGHT)
		win = GemRB.CreateView(WIN_ID, WINDOW_VIEW, {'x': 0, 'y': 0, 'w': size[0], 'h': size[1]})
		win.SetFlags(IE_GUI_VIEW_IGNORE_EVENTS, OP_OR)
		_state["win"] = win
	low = SCENE * 255
	top = max(_state["now"])
	r, g, b = [int(low + (255 - low) * v / top) for v in _state["now"]]
	alpha = min(n / (1 - SCENE), MAX_ALPHA)
	_state["win"].SetBackground({'r': r, 'g': g, 'b': b, 'a': int(alpha * 255)})


def Tick():
	try:
		area = GemRB.GetCurrentArea()
	except RuntimeError:
		return                  # no game loaded
	if area != _state["area"]:      # a new region comes with its own palette
		_reset()
		_state["area"] = area
	for i in range(SLOTS):
		v = GemRB.GetGameVar("DSTINT%d" % i)
		if v:
			GemRB.SetGlobal("DSTINT%d" % i, "GLOBAL", 0)
			_state["queue"].append([v, 0.0])
	if not _state["queue"]:
		return
	job, dt = _state["queue"][0], TICK_MS / 1000.0
	now = _state["now"]
	if job[0] == BACK:
		now[:] = [max(0.0, v - BACK_UNITS * dt) for v in now]
		done = not any(now)
	else:
		units, secs, channels = Steps(job[0])
		left = min(dt, secs - job[1])
		job[1] += dt
		now[:] = [min(FULL - 1, v + units * left / secs) if c else v for v, c in zip(now, channels)]
		done = job[1] >= secs
	if done:
		_state["queue"].pop(0)
		if not any(now):
			print("[DSTint] back to the region's colours")
		else:
			print("[DSTint] tint %d,%d,%d" % tuple(now))
	_show()


def Install():
	global _installed
	_reset()
	if not _installed:
		_installed = True
		DSGameTimer.Install(Tick, TICK_MS)


_state.update({"now": [0.0, 0.0, 0.0], "queue": [], "area": None})
