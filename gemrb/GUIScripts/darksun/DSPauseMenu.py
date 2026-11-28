# Dark Sun port: the Esc pause menu (opened by DSEscGuard._OnEsc).
#
# Placeholder look: the demo's small three-button window (GUIINV window 9: a text area and three
# BTNHOR buttons) shown modal over the paused game. Esc or "Resume" closes it and unpauses
# (only if the menu paused the game); "Quit to main menu" ends the game and goes to Start;
# "Exit game" quits GemRB. Save/load entries come with the start menu (task startup-menu).
import GemRB
from GUIDefines import *

_state = {"win": None, "paused": False}


def IsOpen():
	return _state["win"] is not None


def Open():
	if _state["win"]:
		return
	# pause quietly (no "paused" message); remember whether we did, so Close() restores the old state
	_state["paused"] = not GemRB.GamePause(3, 1)
	if _state["paused"]:
		GemRB.GamePause(1, 3)
	win = GemRB.LoadWindow(9, "GUIINV", WINDOW_CENTER)
	win.AddAlias("DSPAUSE")
	# the window is 278 px wide but its background (COLORWIN) only 203: shrink it, keep it centred,
	# and move the controls onto the image
	x, y = win.GetPos()
	win.SetSize(203, 238)
	win.SetPos(x + (278 - 203) // 2, y)
	# the CHU text area draws from the window's left edge whatever its frame: a centred label instead
	win.GetControl(3).SetVisible(False)
	win.CreateLabel(0x10000001, 20, 50, 163, 24, "NORMAL", "Game paused",
	                IE_FONT_ALIGN_CENTER | IE_FONT_ALIGN_MIDDLE | IE_FONT_SINGLE_LINE)
	# short labels: the Dark Sun font (DSFONT, 2x) is ~12 px a letter and the BTNHOR buttons 156 px wide
	for cid, (text, fn) in enumerate((("Resume", Close), ("Main menu", QuitToMenu),
	                                  ("Exit game", ExitGame))):
		btn = win.GetControl(cid)
		bx, by = btn.GetPos()
		btn.SetPos((203 - 156) // 2, by)
		btn.SetText(text)
		btn.OnPress(fn)
	win.GetControl(0).MakeEscape(True)
	_state["win"] = win
	win.ShowModal(MODAL_SHADOW_GRAY)
	print("[DSPauseMenu] open")


def Close():
	win = _state["win"]
	if not win:
		return
	_state["win"] = None
	win.Close()
	if _state["paused"]:
		GemRB.GamePause(0, 3)
	print("[DSPauseMenu] closed")


def QuitToMenu():
	Close()
	GemRB.QuitGame()
	GemRB.SetNextScript("Start")


def ExitGame():
	Close()
	GemRB.QuitGame()
	GemRB.Quit()
