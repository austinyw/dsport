# Dark Sun port: cinematic picture screens triggered by IE TextScreen() (task cinematic-requests).
#
# REQUEST(6, who, n) translates to TextScreen("DSCIN<n>"), which pauses the game and sets EF_TEXTSCREEN;
# GemRB then calls TextScreen.StartTextScreen().
#   DSCIN200: ruined temple (CMAT/CPAL 200, GPL 177) — 320x200, 3x = 960x600 (2x DSC200S = 640x400)
#   DSCIN300: Kraxis (CMAT/CPAL 300, GPL 62)         — 318x198, 3x = 954x594 (2x DSC300S = 636x396)
#   DSCIN100: ending (GPL 62)                        — placeholder victory panel until EndCredits exists
#
# Shown modal over pure black, auto-dismissing after 14 s (~1000 VGA retraces in DSUN.EXE), or sooner on
# click / Esc / Enter. Closing unpauses the game so the calling script continues.
import GemRB
from GUIDefines import *

HOLD_MS = 14000
IE_GUI_INVALID = 255  # Control.h: creates a top-level Window in GemRB.CreateView
PICTURES = {
	"DSCIN200": ((960, 600), ("DSC200S", 640, 400)),
	"DSCIN300": ((954, 594), ("DSC300S", 636, 396)),
}

_state = {"win": None, "name": ""}


def IsOpen():
	return _state["win"] is not None


def StartTextScreen():
	if _state["win"] is not None:
		EndTextScreen()
	name = (GemRB.GetGameString(STR_TEXTSCREEN) or "").upper()
	if not name:
		GemRB.GamePause(0, 3)
		return

	GemRB.GamePause(1, 3)
	gamewin = GemRB.GetView("GAMEWIN")
	if gamewin:
		gamewin.SetDisabled(True)

	sw = GemRB.GetSystemVariable(SV_WIDTH)
	sh = GemRB.GetSystemVariable(SV_HEIGHT)

	if name in PICTURES:
		(w3, h3), (small_res, w2, h2) = PICTURES[name]
		if sw >= w3 and sh >= h3:
			res, pw, ph = name, w3, h3
		else:
			res, pw, ph = small_res, w2, h2
		x = max(0, (sw - pw) // 2)
		y = max(0, (sh - ph) // 2)
		win = GemRB.CreateView(0, IE_GUI_INVALID, {"x": x, "y": y, "w": pw, "h": ph})
		win.AddAlias("DSCINE")
		win.OnClose(_OnClose)
		win.SetBackground(res)
		btn = win.CreateButton(0, 0, 0, pw, ph)
		btn.OnPress(EndTextScreen)
		btn.MakeEscape(True)
		btn.MakeDefault(True)
		_state["win"] = win
		_state["name"] = name
		win.ShowModal(MODAL_SHADOW_BLACK)
		GemRB.SetTimer(EndTextScreen, HOLD_MS, 0)
		print("[TextScreen] show %s (%s %dx%d)" % (name, res, pw, ph))
		return

	# DSCIN100 (ending) or any other table name: centred text panel with dismiss button
	pw, ph = min(640, sw), min(240, sh)
	x, y = max(0, (sw - pw) // 2), max(0, (sh - ph) // 2)
	win = GemRB.CreateView(0, IE_GUI_INVALID, {"x": x, "y": y, "w": pw, "h": ph})
	win.AddAlias("DSCINE")
	win.OnClose(_OnClose)
	msg = ("Victory! You have defeated Tectuktitlay's army and completed Dark Sun: Shattered Lands."
	       if name == "DSCIN100" else name)
	win.CreateLabel(0x10000001, 24, 32, pw - 48, ph - 104, "NORMAL", msg,
	                IE_FONT_ALIGN_CENTER | IE_FONT_ALIGN_MIDDLE)
	btn = win.CreateButton(0, (pw - 180) // 2, ph - 56, 180, 36)
	btn.SetText("Continue")
	btn.OnPress(EndTextScreen)
	btn.MakeEscape(True)
	btn.MakeDefault(True)
	_state["win"] = win
	_state["name"] = name
	win.ShowModal(MODAL_SHADOW_BLACK)
	print("[TextScreen] show %s (panel)" % name)


def _OnClose():
	if _state["win"] is None:
		return
	name = _state["name"]
	_state["win"] = None
	_state["name"] = ""
	gamewin = GemRB.GetView("GAMEWIN")
	if gamewin:
		gamewin.SetDisabled(False)
	GemRB.GamePause(0, 3)
	print("[TextScreen] close %s" % name)


def EndTextScreen():
	win = _state["win"]
	if win is None:
		return
	try:
		win.Close()
	except AttributeError:
		pass
	_OnClose()
