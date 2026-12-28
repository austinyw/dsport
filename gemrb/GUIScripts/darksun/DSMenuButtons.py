# Dark Sun port: the menu buttons (task ui-menu-buttons; the console's upper button row since ui-hide-and-clay).
#
# The right third of the bottom console, window DSMENU: seven icons with their key on them (ui_kit DSMN<key>), in BG2's
# order: map, journal, inventory, record, spells, psionics (DSActionBar.Abilities, the chooser of the PC's powers and
# special abilities) and the game menu (DSPauseMenu: save, load, options, quit). The action bar's sockets are the row
# below (DSActionBar). Rest and walk/jog are text buttons over the log (DSDialogUI); their functions are here.
#
# A handler is looked up when the button is pressed, so a window module added later needs no edit here.
import importlib
import importlib.util
import GemRB
import GUICommon
import DSUIMix
from GUIDefines import *

WIN_ID = DSUIMix.WINDOW_IDS["DSMENU"]
ALIAS = "DSMENU"
W = DSUIMix.CONSOLE_W - DSUIMix.DECK_X       # 394
ICON, STEP = 48, 55    # ui_kit.MENU_SIZE
X0, Y0 = 7, 14
REST_CHECKS = 15       # the stock GUI rest's RestChecks (GUICommonWindows.RealRestPress; Area 1, Scattered 2)
KEY_SINK = 90          # DSUIMix.KeySink
# (key, picture, tooltip, (module, function))
BUTTONS = (
	("map", "DSMNMAP", "Area map (M)", ("GUIMA", "ToggleMapWindow")),
	("journal", "DSMNJRN", "Journal (J)", ("DSJournal", "Toggle")),
	("inventory", "DSMNINV", "Inventory (I)", ("GUIINV", "ToggleInventoryWindow")),
	("record", "DSMNREC", "Character record (C)", ("DSRecord", "Toggle")),
	("spells", "DSMNSPL", "Spellbook (W, P)", ("DSSpellbook", "Toggle")),
	("psionics", "DSMNPSI", "Psionics and special abilities (S)", ("DSActionBar", "Abilities")),
	("options", "DSMNOPT", "Game menu: save, load, options, quit (O)", ("DSMenuButtons", "ToggleGameMenu")),
)
# the text buttons over the log: key -> (control id in MSGWIN, (module, function))
LOG_BUTTONS = {"rest": (141, ("DSMenuButtons", "Rest")), "run": (142, ("Game", "ToggleAlwaysRun"))}
# the run button's label and tooltip by the "Always Run" var (task walk-jog-button): it shows the mode in use
RUN_TEXT = {0: ("WALK", "Walking: click to jog (R)"), 1: ("JOG", "Jogging: click to walk (R)")}
KEYS = [b[0] for b in BUTTONS]


def Button(key):
	"""-> the button `key` (a BUTTONS or LOG_BUTTONS key), or None before Open."""
	win = GemRB.GetView("MSGWIN" if key in LOG_BUTTONS else ALIAS)
	return win.GetControl(LOG_BUTTONS[key][0] if key in LOG_BUTTONS else KEYS.index(key)) if win else None


def Handler(key):
	"""-> the function button `key` runs, or None while its window module is missing."""
	mod, fn = LOG_BUTTONS[key][1] if key in LOG_BUTTONS else BUTTONS[KEYS.index(key)][3]
	if importlib.util.find_spec(mod) is None:
		return None
	return getattr(importlib.import_module(mod), fn, None)


def Rest():
	"""The rest button: GemRB.RestParty with the stock GUI rest's checks (area, scattered party). Not the stock
	GUICommonWindows.RestPress: its GemRB.RunRestScripts asserts on BG2's pdialog.2da, which Dark Sun lacks,
	and crashed the game (0.9.5 GUIScript.cpp, RunRestScripts). No movie (-1, as DSStore's inn rest);
	hp 0 heals fully, as GemRB's GUI rest. DS1 areas refuse it outside fire rings (rest-fire-rings-healing)."""
	import DSDeathScreen
	if DSDeathScreen.PartyDead():
		return   # the 10 ticks before the death screen: 0.9.5's CanPartyRest asserts on GetPC(0, true) (gemrb-facts)
	import GUICommonWindows
	GUICommonWindows.CloseTopWindow()
	import DSSpellbook
	DSSpellbook.SetupPartySlots()   # a level raised since the last call gets its slots before the rest refills them
	info = GemRB.RestParty(REST_CHECKS, -1, 0)
	if info["Error"]:
		GemRB.DisplayString(info["ErrorMsg"], ColorRed)
	print("[DSMenuButtons] rest: %s" % ("refused" if info["Error"] else "rested"))


def ToggleGameMenu():
	import DSPauseMenu
	if DSPauseMenu.IsOpen():
		DSPauseMenu.Close()
	else:
		DSPauseMenu.Open()


def Press(key):
	fn = Handler(key)
	print("[DSMenuButtons] press %s" % key)
	# the press focused the console; CreateTopWinLoader leaves an open WIN_TOP (map, inventory) alone
	# unless it has the focus, so the button could neither close it nor replace it: give it back first
	top = GemRB.GetView("WIN_TOP")
	if top:
		top.Focus()
	import DSWindows
	DSWindows.CloseOthers(key)
	if fn:
		fn()


def _presser(key):
	def press():   # no arguments: GemRB passes a callback only as many as it takes
		DSUIMix.KeyFocus(ALIAS, KEY_SINK)   # the click focused the button: key releases would be lost
		Press(key)
	return press


def Open():
	"""Create the window (once) at the console's right end; -> the window."""
	win = GemRB.GetView(ALIAS)
	if win:
		return win
	h = DSUIMix.CONSOLE_H
	win = GemRB.CreateView(WIN_ID, 255, {'x': DSUIMix.ConsoleX() + DSUIMix.DECK_X,
	                                     'y': GemRB.GetSystemVariable(SV_HEIGHT) - h, 'w': W, 'h': h})
	win.AddAlias(ALIAS)
	win.AddAlias("HIDE_CUT", 4)
	# DialogHandler disables the NOT_DLG windows while a dialog is open (ToggleViewsEnabled), as stock MessageWindow does
	# with its options window (index 1; the demo's MessageWindow sets none): a click here opened the inventory, map or
	# game menu mid-conversation (task dialog-ui-windows-not-dlg). DSDialogUI hides the window too
	win.AddAlias("NOT_DLG", 1)
	win.SetFlags(WF_BORDERLESS, OP_OR)
	win.SetBackground("DSCONR")
	for i, (key, bam, tip, _) in enumerate(BUTTONS):
		btn = win.CreateButton(i, X0 + i * STEP, Y0, ICON, ICON)
		btn.SetSprites(bam, 0, 0, 1, 2, 3)
		btn.SetTooltip(tip)
		btn.OnPress(_presser(key))
	# a click on the window focuses it, and then it gets every key: pass the ones it does not use on to
	# GameControl (keymap.2da), as DSPortraitColumn does
	win.SetEventProxy(GUICommon.GameControl)
	DSUIMix.KeySink(win, KEY_SINK)   # and the key releases too (arrow keys, drag-select-box-frozen)
	Update()
	print("[DSMenuButtons] %d buttons" % len(BUTTONS))
	return win


def Update():
	"""Disable the buttons whose window module is missing."""
	for key in KEYS:
		btn = Button(key)
		if btn:
			btn.SetState(IE_GUI_BUTTON_UNPRESSED if Handler(key) else IE_GUI_BUTTON_DISABLED)
	UpdateRun()


def UpdateRun():
	"""Show walk or jog on the run button (Game.ToggleAlwaysRun calls it after each change)."""
	btn = Button("run")
	if btn:
		text, tip = RUN_TEXT[1 if GemRB.GetVar("Always Run") else 0]
		btn.SetText(text)
		btn.SetTooltip(tip)


def Install():
	"""DSUIMix.Install (Game.EnterGame)."""
	Open()
