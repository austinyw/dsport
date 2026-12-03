# Dark Sun port: the area load screen (task area-load-picture).
#
# GemRB calls StartLoadScreen() and SetLoadScreen() from Game::LoadMap when the party enters an area that
# is not cached yet (a cached area shows nothing, as in GemRB's other games), then reports progress through
# Interface::LoadProgress, which sets the value of the control aliased "LOAD_PROG" (100 = done).
#
# The picture is DS2's region-change screen (BMP 11004 with PAL 1002, confirmed by the user 2026-12-01):
# a clawed hand holding an orb; a progress bar along the bottom fills the orb as it advances. GUIScript can
# neither create a Progressbar nor clip a picture, so tools/loadui.py renders STEPS + 1 whole frames
# (DSLD<k>.png 3x 960x600, DSLD<k>S.png 2x 640x400) and the value change swaps the window background.
# Without a DS2 install there are no frames and nothing is shown (DS1 showed nothing on a region change).
#
# An area loads in well under a second, so the full frame is held HOLD_MS after 100% before closing.
import GemRB
from GUIDefines import *
from ie_restype import RES_PNG

STEPS = 10           # tools/loadui.py STEPS
HOLD_MS = 500        # how long the full bar stays up (the harness raises it to take a screenshot)
SIZES = (("DSLD%d", 960, 600), ("DSLD%dS", 640, 400))
IE_GUI_INVALID = 255  # Control.h: creates a top-level Window in GemRB.CreateView

_state = {"win": None, "fmt": "", "frame": -1, "gen": 0, "shown": 0}


def IsOpen():
	return _state["win"] is not None


def SetLoadScreen():
	return


def StartLoadScreen():
	if _state["win"] is not None:
		EndLoadScreen()
	sw = GemRB.GetSystemVariable(SV_WIDTH)
	sh = GemRB.GetSystemVariable(SV_HEIGHT)
	fmt, pw, ph = SIZES[0] if sw >= SIZES[0][1] and sh >= SIZES[0][2] else SIZES[1]
	if not GemRB.HasResource(fmt % 0, RES_PNG):
		return

	win = GemRB.CreateView(0, IE_GUI_INVALID, {"x": max(0, (sw - pw) // 2), "y": max(0, (sh - ph) // 2),
	                                            "w": pw, "h": ph})
	win.AddAlias("LOADWIN")
	# no STON08*/STON10* frame art in Dark Sun: a bordered window smaller than the screen makes the
	# engine look for it ("Couldn't find 'STON10L'", map-window-ston10l)
	win.SetFlags(WF_BORDERLESS, OP_OR)
	_state["gen"] += 1
	_state["shown"] += 1
	_state.update(win=win, fmt=fmt, frame=-1)
	_ShowFrame(0)

	# Interface::LoadProgress sets this control's value; it only needs to exist, so keep it 1x1
	GemRB.SetVar("Progress", 0)
	bar = win.CreateButton(1, 0, 0, 1, 1)
	bar.AddAlias("LOAD_PROG")
	bar.SetVarAssoc("Progress", 0, 0, 100)
	bar.OnChange(_OnProgress)
	win.ShowModal(MODAL_SHADOW_BLACK)
	print("[LoadScreen] show %s" % (fmt % 0))


def _ShowFrame(k):
	if _state["win"] is None or k == _state["frame"]:
		return
	_state["frame"] = k
	_state["win"].SetBackground(_state["fmt"] % k)


def _OnProgress(*args):
	progress = GemRB.GetVar("Progress") or 0
	_ShowFrame(min(STEPS, max(0, progress * STEPS // 100)))
	if progress >= 100:
		print("[LoadScreen] loaded, hold %d ms" % HOLD_MS)
		gen = _state["gen"]
		GemRB.SetTimer(lambda: _EndIf(gen), HOLD_MS, 0)


def _EndIf(gen):
	# a later load screen has its own timer; this one must not close it
	if gen == _state["gen"]:
		EndLoadScreen()


def EndLoadScreen():
	win = _state["win"]
	if win is None:
		return
	_state["win"] = None
	try:
		win.Close()
	except AttributeError:
		pass
	print("[LoadScreen] close")
