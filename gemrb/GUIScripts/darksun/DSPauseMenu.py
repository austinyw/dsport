# Dark Sun port: the Esc pause menu (opened by DSEscGuard._OnEsc).
#
# Placeholder look: the demo's small three-button window (GUIINV window 9: a text area and three
# BTNHOR buttons) shown modal over the paused game. Esc or "Resume" closes it and unpauses
# (only if the menu paused the game). Two views share the three buttons, control 0 always the Esc one:
#   main: Resume / Save game / Quit      quit: Back / Main menu / Exit game
# "Save game" saves under a generated name ("Save N", the first unused N: GemRB's GUIScripts cannot
# create a TextEdit and no Dark Sun window we use has one) and keeps the menu open; the start menu's
# LOAD SAVED GAME lists it. "Main menu" ends the game and goes to Start; "Exit game" quits GemRB.
import GemRB
from GUIDefines import *

LABEL_ID = 0x10000001
_state = {"win": None, "paused": False, "preview": None}


def IsOpen():
	return _state["win"] is not None


def Open():
	if _state["win"]:
		return
	# pause quietly (no "paused" message); remember whether we did, so Close() restores the old state
	_state["paused"] = not GemRB.GamePause(3, 1)
	if _state["paused"]:
		GemRB.GamePause(1, 3)
	# the save preview, taken before the menu covers the game (GUISAVE takes it before its window)
	_state["preview"] = GemRB.GetGamePreview()
	win = GemRB.LoadWindow(9, "GUIINV", WINDOW_CENTER)
	win.AddAlias("DSPAUSE")
	# the window is 278 px wide but its background (COLORWIN) only 203, drawn at its left edge: move the
	# window so the image is centred, and the controls onto the image. Keep the size: a GemRB window is a
	# ScrollView, and SetSize below its controls' extent (the text area ends at x 254) scrolls them all left
	x, y = win.GetPos()
	win.SetPos(x + (278 - 203) // 2, y)
	# the CHU text area draws from the window's left edge whatever its frame: a centred label instead
	win.GetControl(3).SetVisible(False)
	win.CreateLabel(LABEL_ID, 20, 50, 163, 24, "NORMAL", "",
	                IE_FONT_ALIGN_CENTER | IE_FONT_ALIGN_MIDDLE | IE_FONT_SINGLE_LINE)
	for cid in range(3):
		btn = win.GetControl(cid)
		bx, by = btn.GetPos()
		btn.SetPos((203 - 156) // 2, by)
	win.GetControl(0).MakeEscape(True)
	_state["win"] = win
	ShowMain()
	win.ShowModal(MODAL_SHADOW_GRAY)
	print("[DSPauseMenu] open")


def _ShowView(title, buttons):
	# short labels: the Dark Sun font (DSFONT, 2x) is ~12 px a letter and the BTNHOR buttons 156 px wide
	win = _state["win"]
	win.GetControl(LABEL_ID).SetText(title)
	for cid, (text, fn) in enumerate(buttons):
		btn = win.GetControl(cid)
		btn.SetText(text)
		btn.OnPress(fn)


def ShowMain(title="Game paused"):
	_ShowView(title, (("Resume", Close), ("Save game", SaveGame), ("Quit", ShowQuit)))


def ShowQuit():
	_ShowView("Quit the game?", (("Back", ShowMain), ("Main menu", QuitToMenu), ("Exit game", ExitGame)))


def NextSaveName():
	used = {g.GetName() for g in GemRB.GetSaveGames()}
	n = 1
	while "Save %d" % n in used:
		n += 1
	return "Save %d" % n


def SaveGame():
	"""Save as GUISAVE.ConfirmedSaveGame does, into a new slot under NextSaveName()."""
	import GUICommon
	GUICommon.SetSaveDir()
	name = NextSaveName()
	try:   # GemRB master needs a preview (none: null dereference); 0.9.5 takes no preview argument
		err = GemRB.SaveGame(None, name, -1, _state["preview"] or GemRB.GetGamePreview())
	except TypeError:
		err = GemRB.SaveGame(None, name)
	print("[DSPauseMenu] save %r: %s" % (name, err))
	_state["last_save"] = None if err else name
	ShowMain(("Saved: " + name) if not err else "Cannot save now")


def Close():
	win = _state["win"]
	if not win:
		return
	_state["win"] = _state["preview"] = None
	win.Close()
	if _state["paused"]:
		GemRB.GamePause(0, 3)
	print("[DSPauseMenu] closed")


def QuitToMenu():
	Close()
	if GemRB.GetVar("DSHarness"):
		import DSHarness
		DSHarness.QuittingToMenu()   # a scenario continues with its return_steps on the start menu
	GemRB.QuitGame()
	GemRB.SetNextScript("Start")


def ExitGame():
	Close()
	GemRB.QuitGame()
	GemRB.Quit()
