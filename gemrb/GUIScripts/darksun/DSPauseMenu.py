# Dark Sun port: the Esc pause menu (opened by DSEscGuard._OnEsc).
#
# Placeholder look: the demo's small three-button window (GUIINV window 9: a text area and three
# BTNHOR buttons) shown modal over the paused game. Esc or "Resume" closes it and unpauses
# (only if the menu paused the game). The views share four buttons (the CHU's three moved up a row and a
# fourth made like them), control 0 always the Esc one; a view with fewer hides the rest:
#   main: Resume / Save game / Options / Quit      quit: Back / Main menu / Exit game
# "Options" hides the menu and opens the options panel (DSOptionsPanel, dsopts.chu; task
# options-menu-ds-panel); its Back shows the main view again.
# "Save game" opens the save-name window (dssave.chu window 0, made by tools/savenameui.py: GemRB's
# GUIScripts cannot create a TextEdit) over the menu, its field filled with "Save N" (the first unused
# N). Save stores the game under the typed name, overwriting the save of that name if there is one (the
# hint line says so), and returns to the menu; the start menu's LOAD SAVED GAME lists it. "Main menu"
# ends the game and goes to Start; "Exit game" quits GemRB.
import GemRB
import DSTextFit
from GUIDefines import *
import DSButtonFit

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
	win = MakeWindow("DSPAUSE")
	win.GetControl(0).MakeEscape(True)
	_state["win"] = win
	ShowMain()
	win.ShowModal(MODAL_SHADOW_GRAY)
	print("[DSPauseMenu] open")


def MakeWindow(alias):
	"""The menu window (title label, four buttons), unshown; also the party death screen's (DSDeathScreen)."""
	win = GemRB.LoadWindow(9, "GUIINV", WINDOW_CENTER)
	win.AddAlias(alias)
	win.SetBackground("DSPAUWIN")   # COLORWIN is made for GUIINV window 3 and 27 px taller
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
	DSButtonFit.SetSprites(btn, 0, 0, 1, 0, 3)   # BTNHOR at 156x24, as the CHU's three (btnfit.py)
	btn.SetFont("NORMAL")
	for i, cid in enumerate(BUTTONS):
		btn = win.GetControl(cid)
		btn.SetPos((203 - 156) // 2, 100 + 30 * i)
	return win


def _ShowView(title, buttons):
	SetView(_state["win"], title, buttons)


def SetView(win, title, buttons):
	"""Title and (text, handler) buttons, top to bottom; the unused buttons hidden."""
	# short labels: the Dark Sun font (DSFONT, 2x) is ~12 px a letter and the BTNHOR plank 125 px wide here
	import DSTextFit
	win.GetControl(LABEL_ID).SetText(title)
	for i, cid in enumerate(BUTTONS):
		btn = win.GetControl(cid)
		btn.SetVisible(i < len(buttons))
		if i < len(buttons):
			text, fn = buttons[i]
			# the CHU buttons capitalise (their flag), the made one does not; on the plank (DSTextFit)
			DSTextFit.SetLabel(btn, text.upper())
			btn.OnPress(fn)


def ShowMain(title="Game paused"):
	_ShowView(title, (("Resume", Close), ("Save game", OpenSaveName), ("Options", ShowOptions), ("Quit", ShowQuit)))


def ShowOptions():
	"""Open the options panel (DSOptionsPanel) in place of the menu; its Back shows the menu again."""
	import DSOptionsPanel
	win = _state["win"]
	win.SetVisible(False)
	DSOptionsPanel.Open(_OptionsClosed)


def _OptionsClosed():
	win = _state["win"]
	if win:
		win.SetVisible(True)
		ShowMain()
		win.Focus()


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


def OpenSaveName(*, ending=False):
	"""After DS2 victory the save dialog stands alone, with no pause menu to resume from."""
	if (not ending and not _state["win"]) or _state["namewin"]:
		return
	if ending:
		GemRB.GamePause(1, 3)
	import GUICommon
	GUICommon.SetSaveDir()
	win = GemRB.LoadWindow(0, "DSSAVE", WINDOW_CENTER)
	win.AddAlias("DSSAVENAME")
	_state["namewin"] = win
	win.GetControl(LBL_SAVE_TITLE).SetText("Name the save")
	cancel = win.GetControl(0)
	DSTextFit.SetLabel(cancel, "Cancel")
	cancel.OnPress(lambda: CloseSaveName())
	cancel.MakeEscape(True)
	ok = win.GetControl(1)
	DSTextFit.SetLabel(ok, "Save")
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


def CloseSaveName(saving=False):
	win = _state["namewin"]
	if not win:
		return
	_state["namewin"] = None
	win.Close()
	print("[DSPauseMenu] save name closed")
	if _state["win"]:
		_state["win"].Focus()
	elif not saving:  # Cancel or Esc on the standalone victory dialog
		QuitToMenu()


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
	ending = win is not None and not _state["win"]
	CloseSaveName(saving=True)
	slot = _FindSave(name)
	try:   # GemRB master needs a preview (none: null dereference); 0.9.5 takes no preview argument
		err = GemRB.SaveGame(slot, name, -1, _state["preview"] or GemRB.GetGamePreview())
	except TypeError:
		err = GemRB.SaveGame(slot, name)
	print("[DSPauseMenu] save %r (%s): %s" % (name, "overwrite" if slot else "new", err))
	_state["last_save"] = None if err else name
	if ending:
		QuitToMenu()
		return
	if _state["win"]:
		ShowMain(("Saved: " + name) if not err else "Cannot save now")


def Close():
	win = _state["win"]
	if not win:
		return
	CloseSaveName()
	_state["win"] = _state["preview"] = None
	import DSOptionsPanel
	DSOptionsPanel.Close()   # its callback finds no menu window: nothing to show again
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
