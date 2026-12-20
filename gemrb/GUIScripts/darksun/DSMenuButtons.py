# Dark Sun port: the menu button column of the UI mix (task ui-menu-buttons).
#
# Mockup A, BG2 columns (.okf/ideas/ui-mix.md "Layout mockups"): a 120 px stone column on the left edge,
# above the bottom panel (log + action bar), with one DS1 ICON button per game window, in BG2's order:
#
#   map (10105)        GUIMA.ToggleMapWindow (DSMapWindow's DS layout)
#   journal (11105)    DSJournal.Toggle (task ui-journal-window)
#   inventory (11102)  GUIINV.ToggleInventoryWindow
#   record (10100)     DSRecord.Toggle (also GUICommonWindows.OpenRecordsWindow)
#   spells (11103)     DSSpellbook.Toggle (task ui-spellbook-windows)
#   psionics (11104)   DSActionBar.Abilities: the chooser of the PC's psionic powers and special abilities
#   options (10103)    the game menu (DSPauseMenu: save, load, options, quit), as BG2's options button
#   rest (11100)       Rest: GemRB.RestParty with the engine's area and enemy checks; DS1 has no rest ICON,
#                      so it is the empty slot box with a "REST" label, as DSActionBar's fallback
#   run (11100)        Game.ToggleAlwaysRun, as the R key (task walk-jog-button): the slot box labelled with
#                      the mode in use, JOG or WALK (UpdateRun); usable while a window has the keyboard
#
# A handler is looked up when the button is pressed, so a window module added later (DSJournal,
# DSSpellbook) needs no edit here; until it exists its button is disabled (Update). On a screen too short
# for 8 rows (720 px: 490 px above the bottom panel) the column takes two buttons per row.
import importlib
import importlib.util
import GemRB
import GUICommon
import DSUIMix
from GUIDefines import *

WIN_ID = DSUIMix.WINDOW_IDS["DSMENU"]
ALIAS = "DSMENU"
COL_W = 120            # mockup A: the menu column's width (one button per row)
BOTTOM = 230           # DSPortraitColumn.BOTTOM: the bottom panel's height, left free
TOP = 16               # first button's top
ICON, GAP = 68, 6      # DSActionBar's icon size and gap (uimixui.BTN)
SLOT_BOX = DSUIMix.SLOT_BOX
REST_CHECKS = 15       # the stock GUI rest's RestChecks (GUICommonWindows.RealRestPress; Area 1, Scattered 2)
KEY_SINK = 90          # DSUIMix.KeySink
BOX_BASE = 20         # the slot box under button i (a labelled button): BOX_BASE + i
# (key, icon, label for a missing icon, tooltip, (module, function))
BUTTONS = (
	("map", 10105, "MAP", "Area map", ("GUIMA", "ToggleMapWindow")),
	("journal", 11105, "JRNL", "Journal", ("DSJournal", "Toggle")),
	("inventory", 11102, "INV", "Inventory", ("GUIINV", "ToggleInventoryWindow")),
	("record", 10100, "REC", "Character record", ("DSRecord", "Toggle")),
	("spells", 11103, "SPELL", "Spellbook", ("DSSpellbook", "Toggle")),
	("psionics", 11104, "PSI", "Psionics and special abilities", ("DSActionBar", "Abilities")),
	("options", 10103, "OPT", "Game menu: save, load, options, quit", ("DSMenuButtons", "ToggleGameMenu")),
	("rest", SLOT_BOX, "REST", "Rest", ("DSMenuButtons", "Rest")),
	("run", SLOT_BOX, "JOG", "Walk or jog (R)", ("Game", "ToggleAlwaysRun")),
)
# the run button's label and tooltip by the "Always Run" var (task walk-jog-button): it shows the mode in use
RUN_TEXT = {0: ("WALK", "Walking: click to jog (R)"), 1: ("JOG", "Jogging: click to walk (R)")}
KEYS = [b[0] for b in BUTTONS]


def Button(key):
	"""-> the column's button `key` (a BUTTONS key), or None before Open."""
	win = GemRB.GetView(ALIAS)
	return win.GetControl(KEYS.index(key)) if win else None


def Handler(key):
	"""-> the function button `key` runs, or None while its window module is missing."""
	mod, fn = BUTTONS[KEYS.index(key)][4]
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
	# the press focused this column; CreateTopWinLoader leaves an open WIN_TOP (map, inventory) alone
	# unless it has the focus, so the button could neither close it nor replace it: give it back first
	top = GemRB.GetView("WIN_TOP")
	if top:
		top.Focus()
	if fn:
		fn()


def _presser(key):
	def press():   # no arguments: GemRB passes a callback only as many as it takes
		DSUIMix.KeyFocus(ALIAS, KEY_SINK)   # the click focused the button: key releases would be lost
		Press(key)
	return press


def Layout(sh):
	"""-> (columns, window width) for a screen `sh` px tall: one button per row when all the rows fit."""
	h = sh - BOTTOM - TOP - DSUIMix.RIM
	n = len(BUTTONS)
	if n * ICON + (n - 1) * GAP <= h:
		return 1, COL_W
	return 2, 2 * ICON + GAP + 2 * (DSUIMix.RIM // 2) + DSUIMix.RIM


def Open():
	"""Create the column (once) at the left edge, above the bottom panel; -> the window."""
	win = GemRB.GetView(ALIAS)
	if win:
		return win
	sh = GemRB.GetSystemVariable(SV_HEIGHT)
	cols, w = Layout(sh)
	win = GemRB.CreateView(WIN_ID, 255, {'x': 0, 'y': 0, 'w': w, 'h': sh - BOTTOM})
	win.AddAlias(ALIAS)
	win.AddAlias("HIDE_CUT", 4)
	# DialogHandler disables the NOT_DLG windows while a dialog is open (ToggleViewsEnabled), as stock
	# MessageWindow does with its options window (index 1; the demo's MessageWindow sets none): the column sits
	# left of the dialog panel, and a click on it opened the inventory, map or game menu mid-conversation (task
	# dialog-ui-windows-not-dlg). The action bar needs no alias: its buttons live in MSGWIN, which holds the
	# dialog, and DSActionBar.Place hides them for a dialog, so their F1-F10 hotkeys do nothing
	# (View::IsReceivingEvents)
	win.AddAlias("NOT_DLG", 1)
	DSUIMix.Frame(win)
	x0 = (w - DSUIMix.RIM - (cols * ICON + (cols - 1) * GAP)) // 2 + DSUIMix.RIM // 2
	for i, (key, icon, label, tip, _) in enumerate(BUTTONS):
		x = x0 + (i % cols) * (ICON + GAP)
		y = TOP + (i // cols) * (ICON + GAP)
		if icon == SLOT_BOX or not DSUIMix.HasIcon(icon):
			btn = DSUIMix.LabelledBox(win, i, BOX_BASE + i, x, y, ICON, ICON, label)   # a hollow box: see there
		else:
			btn = win.CreateButton(i, x, y, ICON, ICON)
			DSUIMix.Icon(btn, icon)
		btn.SetTooltip(tip)
		btn.OnPress(_presser(key))
	# a click on the column focuses it, and then it gets every key: pass the ones it does not use on to
	# GameControl (keymap.2da), as DSPortraitColumn does
	win.SetEventProxy(GUICommon.GameControl)
	DSUIMix.KeySink(win, KEY_SINK)   # and the key releases too (arrow keys, drag-select-box-frozen)
	Update()
	print("[DSMenuButtons] %d buttons in %d column(s), %dx%d" % (len(BUTTONS), cols, w, sh - BOTTOM))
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
