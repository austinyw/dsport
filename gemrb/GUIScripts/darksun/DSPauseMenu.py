# Dark Sun port: the Esc pause menu (opened by DSEscGuard._OnEsc).
#
# Placeholder look: the demo's small three-button window (GUIINV window 9: a text area and three
# BTNHOR buttons) shown modal over the paused game. Esc or "Resume" closes it and unpauses
# (only if the menu paused the game). The views share four buttons (the CHU's three moved up a row and a
# fourth made like them), control 0 always the Esc one; a view with fewer hides the rest:
#   main: Resume / Save game / Options / Quit      quit: Back / Main menu / Exit game
#   options: Back / Mode: full|window / Scale: <height>  (DSOptions; task options-menu-display)
#            / Easy|Balanced|Hard|Hideous game  (the difficulty; task difficulty-settings; "Game: Balanced"
#            is too wide for the button and wraps)
# "Save game" opens the save-name window (dssave.chu window 0, made by tools/savenameui.py: GemRB's
# GUIScripts cannot create a TextEdit) over the menu, its field filled with "Save N" (the first unused
# N). Save stores the game under the typed name, overwriting the save of that name if there is one (the
# hint line says so), and returns to the menu; the start menu's LOAD SAVED GAME lists it. "Main menu"
# ends the game and goes to Start; "Exit game" quits GemRB.
import GemRB
from GUIDefines import *

LABEL_ID = 0x10000001
BTN4_ID = 4                                                # the fourth button, made by Open()
BUTTONS = (0, 1, 2, BTN4_ID)                               # top to bottom
LBL_SAVE_TITLE, LBL_SAVE_HINT = 0x10000000, 0x10000001   # dssave.chu labels
NAME_ID = 30                                               # dssave.chu name TextEdit
_state = {"win": None, "paused": False, "preview": None, "namewin": None}


def IsOpen():
	return _state["win"] is not None


def IsNaming():
	return _state["namewin"] is not None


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
	# (two lines: the Options view's hint wraps)
	win.GetControl(3).SetVisible(False)
	win.CreateLabel(LABEL_ID, 20, 26, 163, 66, "NORMAL", "", IE_FONT_ALIGN_CENTER | IE_FONT_ALIGN_MIDDLE)
	# the three CHU buttons (y 130/160/190) move up one row and a fourth, made like them, takes y 190
	btn = win.CreateButton(BTN4_ID, 0, 190, 156, 24)
	btn.SetSprites("BTNHOR", 0, 0, 1, 0, 2)
	btn.SetFont("NORMAL")
	for i, cid in enumerate(BUTTONS):
		btn = win.GetControl(cid)
		btn.SetPos((203 - 156) // 2, 100 + 30 * i)
	win.GetControl(0).MakeEscape(True)
	_state["win"] = win
	ShowMain()
	win.ShowModal(MODAL_SHADOW_GRAY)
	print("[DSPauseMenu] open")


def _ShowView(title, buttons):
	# short labels: the Dark Sun font (DSFONT, 2x) is ~12 px a letter and the BTNHOR buttons 156 px wide
	win = _state["win"]
	win.GetControl(LABEL_ID).SetText(title)
	for i, cid in enumerate(BUTTONS):
		btn = win.GetControl(cid)
		btn.SetVisible(i < len(buttons))
		if i < len(buttons):
			text, fn = buttons[i]
			btn.SetText(text.upper())   # the CHU buttons capitalise (their flag), the made one does not
			btn.OnPress(fn)


def ShowMain(title="Game paused"):
	_ShowView(title, (("Resume", Close), ("Save game", OpenSaveName), ("Options", lambda: ShowOptions()), ("Quit", ShowQuit)))


def ShowOptions(title=None):
	"""Display options (DSOptions): fullscreen switches at once, the interface scale (the logical height)
	applies at the next start. Both are stored in the cfg."""
	import DSOptions
	h = DSOptions.StoredHeight()
	if title is None:
		title = "Display\nSmaller scale, bigger interface"
		if h != GemRB.GetSystemVariable(SV_HEIGHT):
			title = "Display\nScale %d at next start" % h
	_ShowView(title, (("Back", lambda: ShowMain()), ("Mode: " + ("full" if DSOptions.IsFullScreen() else "window"), ToggleFullScreen),
	                  ("Scale: %d" % h, NextScale), (DSOptions.DifficultyName() + " game", NextDifficulty)))


def NextDifficulty():
	"""Next difficulty level: applies at once, stored in the cfg (DSOptions.NextDifficulty)."""
	import DSOptions
	ok = DSOptions.NextDifficulty()
	ShowOptions("Difficulty: %s" % DSOptions.DifficultyName() if ok else "Difficulty\nCannot store settings")


def ToggleFullScreen():
	import DSOptions
	ok = DSOptions.SetFullScreen(not DSOptions.IsFullScreen())
	ShowOptions(None if ok else "Display\nCannot store settings")


def NextScale():
	import DSOptions
	ok = DSOptions.NextHeight() is not None
	ShowOptions(None if ok else "Display\nCannot store settings")


def ShowQuit():
	_ShowView("Quit the game?", (("Back", lambda: ShowMain()), ("Main menu", QuitToMenu), ("Exit game", ExitGame)))


def NextSaveName():
	used = {g.GetName() for g in GemRB.GetSaveGames()}
	n = 1
	while "Save %d" % n in used:
		n += 1
	return "Save %d" % n


def _CleanName(name):
	return (name or "").replace("/", "|").strip()   # no path separators in a save name (GUISAVE)


def _FindSave(name):
	for g in GemRB.GetSaveGames():
		if g.GetName() == name:
			return g
	return None


def OpenSaveName():
	"""Open the save-name window over the menu, the field filled with NextSaveName()."""
	if not _state["win"] or _state["namewin"]:
		return
	import GUICommon
	GUICommon.SetSaveDir()
	win = GemRB.LoadWindow(0, "DSSAVE", WINDOW_CENTER)
	win.AddAlias("DSSAVENAME")
	_state["namewin"] = win
	win.GetControl(LBL_SAVE_TITLE).SetText("Name the save")
	cancel = win.GetControl(0)
	cancel.SetText("Cancel")
	cancel.OnPress(lambda: CloseSaveName())
	cancel.MakeEscape(True)
	ok = win.GetControl(1)
	ok.SetText("Save")
	ok.OnPress(lambda: SaveGame())
	ok.MakeDefault(True)
	ed = win.GetControl(NAME_ID)
	ed.SetText(NextSaveName())
	ed.OnChange(_NameChanged)
	_NameChanged()
	win.ShowModal(MODAL_SHADOW_NONE)
	win.Focus()
	ed.Focus()
	print("[DSPauseMenu] save name open")


def _NameChanged():
	win = _state["namewin"]
	if not win:
		return
	name = _CleanName(win.GetControl(NAME_ID).QueryText())
	hint = "Type a name" if not name else ("Overwrites that save" if _FindSave(name) else "New save")
	win.GetControl(LBL_SAVE_HINT).SetText(hint)
	win.GetControl(1).SetState(IE_GUI_BUTTON_ENABLED if name else IE_GUI_BUTTON_DISABLED)


def CloseSaveName():
	win = _state["namewin"]
	if not win:
		return
	_state["namewin"] = None
	win.Close()
	print("[DSPauseMenu] save name closed")
	if _state["win"]:
		_state["win"].Focus()


def SaveGame(name=None):
	"""Save as GUISAVE.ConfirmedSaveGame does: under the typed name (or `name`), into the slot of the
	save already called that, else a new one. Closes the save-name window and shows the result."""
	import GUICommon
	GUICommon.SetSaveDir()
	win = _state["namewin"]
	if name is None:
		name = win.GetControl(NAME_ID).QueryText() if win else NextSaveName()
	name = _CleanName(name)
	if not name:
		return
	CloseSaveName()
	slot = _FindSave(name)
	try:   # GemRB master needs a preview (none: null dereference); 0.9.5 takes no preview argument
		err = GemRB.SaveGame(slot, name, -1, _state["preview"] or GemRB.GetGamePreview())
	except TypeError:
		err = GemRB.SaveGame(slot, name)
	print("[DSPauseMenu] save %r (%s): %s" % (name, "overwrite" if slot else "new", err))
	_state["last_save"] = None if err else name
	if _state["win"]:
		ShowMain(("Saved: " + name) if not err else "Cannot save now")


def Close():
	win = _state["win"]
	if not win:
		return
	CloseSaveName()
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
