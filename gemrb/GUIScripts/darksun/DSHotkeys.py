# Dark Sun port: BG2's default keys for the UI mix's windows and actions (task ui-hotkeys).
#
# Letter keys go through GemRB's KeyMap: override/keymap.ini binds a key to a row name, override/keymap.2da
# maps that row to a function here, and GameControl runs it (only while the game view, or a window that
# proxies its keys to it, has the key focus: a keymap key never fires in a text field). BG2's keys where
# they are free: I inventory, J journal, M map, W preserver (wizard) spells, P priest spells, O options,
# Z rest. R is walk/jog in this port (task walk-jog-toggle), so the character record is C; psionics and
# special abilities (no BG2 key) are S; K shows the list of keys; V hides the portrait column; H centres
# the view on the party (the demo's "C" button, hidden in task ui-log-demo-buttons).
# F1-F10 press the action bar's buttons in order (BG2's "Button 1-10"): KeyMap ignores F keys, so they
# are global hotkeys of DSActionBar's buttons. Space (pause), Esc, Tab and 1-6 are the engine's own.
# The list (KEY_LIST) is shown by K and by the options panel's "Keys" row.
import importlib
import importlib.util
import GemRB
import DSUIMix
from GUIDefines import *

WIN_ID = DSUIMix.WINDOW_IDS["DSKEYS"]
ALIAS = "DSKEYS"
YELLOW = {'r': 255, 'g': 230, 'b': 40}
TEXT = {'r': 255, 'g': 166, 'b': 0}
LINE, PAD, KEY_W, NAME_W = 22, 32, 84, 320
BTN_W, BTN_H = 130, 40
F_KEY = 0x8F           # GemRB's F1..F12 key codes are F_KEY + 1..12 (DSHarness's F11/F12 too)

# keymap.2da row (keymap.ini name with "_" for " ") -> (key, list text, function here)
KEYMAP = (
	("Inventory", "I", "Inventory"),
	("Character_Record", "C", "Character record"),
	("Journal", "J", "Journal"),
	("Map", "M", "Area map"),
	("Wizard_Spells", "W", "Preserver spells"),
	("Priest_Spells", "P", "Priest spells"),
	("Special_Abilities", "S", "Psionics and special abilities"),
	("Options", "O", "Game menu and options"),
	("Rest", "Z", "Rest"),
	("Key_List", "K", "This list of keys"),
	("Toggle_Always_Run", "R", "Walk / jog"),
	("Toggle_Portrait_Column", "V", "Hide / show the portraits"),
	("Center_Party", "H", "Centre on the party"),
)
ENGINE_KEYS = (("Space", "Pause"), ("1-6", "Select a character"), ("Esc", "Close, cancel, game menu"))


def BarKeys():
	"""-> [(key, text)] of the action bar's F keys (DSActionBar's tooltips, without the PC's slot names)."""
	import DSActionBar
	return [("F%d" % (i + 1), DSActionBar.BUTTONS[i]) for i in sorted(DSActionBar.BUTTONS)]


def KeyList():
	"""-> [(key, text)]: every key of the game, as the list window shows it."""
	return [(k, t) for _, k, t in KEYMAP] + list(ENGINE_KEYS) + BarKeys()


def _menu(key):
	import DSMenuButtons
	DSMenuButtons.Press(key)


# the keymap.2da functions (GameControl calls them with no arguments)
def Inventory():
	_menu("inventory")


def Record():
	_menu("record")


def Journal():
	_menu("journal")


def Map():
	_menu("map")


def Center():
	"""H: centre the view on the party (the demo's MSGWIN "C" button, MessageWindow.OnLoad)."""
	GemRB.GameControlSetScreenFlags(SF_CENTERONACTOR, OP_OR)


def Abilities():
	_menu("psionics")


def GameMenu():
	_menu("options")


def Rest():
	_menu("rest")


def _book(spelltype):
	"""W / P: open the spellbook on that book, or close it when it already shows that book."""
	if importlib.util.find_spec("DSSpellbook") is None:
		return
	import DSSpellbook
	import DSWindows
	DSWindows.CloseOthers("spells")
	if GemRB.GetView(DSSpellbook.ALIAS) and DSSpellbook.S["type"] == spelltype:
		DSSpellbook.Close()
	else:
		DSSpellbook.Open(spelltype)


def Preserver():
	_book(IE_SPELL_TYPE_WIZARD)


def Priest():
	_book(IE_SPELL_TYPE_PRIEST)


def _label(win, cid, x, y, w, h, color, text):
	lab = win.CreateLabel(cid, x, y, w, h, "NORMAL", text, IE_FONT_ALIGN_LEFT | IE_FONT_ALIGN_TOP)   # one entry per line: keep each text short
	lab.SetColor(color)
	lab.SetFlags(IE_GUI_VIEW_IGNORE_EVENTS, OP_OR)
	return lab


def ShowList():
	"""K, the options panel's Keys row: a modal stone window listing every key in two columns; Close, Esc
	or K closes it."""
	if GemRB.GetView(ALIAS):
		CloseList()
		return
	keys = KeyList()
	rows = (len(keys) + 1) // 2
	sw, sh = GemRB.GetSystemVariable(SV_WIDTH), GemRB.GetSystemVariable(SV_HEIGHT)
	col_w = KEY_W + NAME_W
	w = min(sw, 2 * PAD + 2 * col_w + PAD + DSUIMix.RIM)
	h = min(sh, 60 + rows * LINE + 20 + BTN_H + 16 + DSUIMix.RIM)
	win = GemRB.CreateView(WIN_ID, 255, {'x': (sw - w) // 2, 'y': (sh - h) // 2, 'w': w, 'h': h})
	win.AddAlias(ALIAS)
	DSUIMix.Frame(win)
	title = win.CreateLabel(1, PAD, 18, w - 2 * PAD - DSUIMix.RIM, 30, "NORMAL", "KEYS",
	                        IE_FONT_ALIGN_CENTER | IE_FONT_ALIGN_MIDDLE | IE_FONT_SINGLE_LINE)
	title.SetColor(YELLOW)
	for c in range(2):
		part = keys[c * rows:(c + 1) * rows]
		x = PAD + c * (col_w + PAD)
		_label(win, 10 + 2 * c, x, 60, KEY_W, rows * LINE, YELLOW, "\n".join(k for k, _ in part))
		_label(win, 11 + 2 * c, x + KEY_W, 60, NAME_W, rows * LINE, TEXT, "\n".join(t for _, t in part))
	close = win.CreateButton(2, (w - DSUIMix.RIM - BTN_W) // 2, h - DSUIMix.RIM - BTN_H - 12, BTN_W, BTN_H)
	close.SetText("Close")
	gold = {'r': 255, 'g': 204, 'b': 0, 'a': 255}
	close.SetBorder(0, gold, 0, 0, close.GetInsetFrame(0, 0, 0, 0))
	close.EnableBorder(0, True)
	close.OnPress(CloseList)
	close.MakeEscape()
	win.ShowModal(MODAL_SHADOW_NONE)
	win.Focus()
	# K closes the list too: a window hotkey (the keymap only runs from GameControl) on a second, empty
	# button, since a button has one hotkey and Close's is Esc
	k = win.CreateButton(3, 0, 0, 1, 1)
	k.SetFlags(IE_GUI_BUTTON_NO_IMAGE, OP_OR)
	k.OnPress(CloseList)
	k.SetHotKey('k', 0, False)
	# no return value: as a keymap callback, GemRB logs "Unhandled return type" for anything but None
	print("[DSHotkeys] key list: %d keys" % len(keys))


def CloseList():
	win = GemRB.GetView(ALIAS)
	if win:
		win.Close()
		print("[DSHotkeys] key list closed")


def BindBar():
	"""F1-F10: global hotkeys of the action bar's buttons (a hidden or disabled button ignores its key)."""
	import DSActionBar
	n = 0
	for i in sorted(DSActionBar.BUTTONS):
		b = DSActionBar.Button(i)
		if b:
			b.SetHotKey(chr(F_KEY + i + 1), 0, True)
			n += 1
	return n


def ProxyTopWindows():
	"""Give every WIN_TOP window (GUIMA's map, GUIINV's inventory) GameControl as its event proxy, so the
	keymap keys work while one is in front (task hotkeys-in-stock-windows). CreateTopWinLoader's closures
	look SetTopWindow up in GUICommonWindows when they run, so wrapping it reaches the loaders built at
	import too. The window's own hotkeys, Esc and a focused text field still take a key first
	(Window::OnKeyPress passes only what is left to the proxy); a disabled GAMEWIN does not stop it."""
	import GUICommon
	import GUICommonWindows
	orig = GUICommonWindows.SetTopWindow
	if getattr(orig, "ds_proxy", False):
		return   # EnterGame runs Install again on every load
	def SetTopWindow(window, selectionHandler=None):
		orig(window, selectionHandler)
		if window and GUICommon.GameControl:
			window.SetEventProxy(GUICommon.GameControl)
	SetTopWindow.ds_proxy = True
	GUICommonWindows.SetTopWindow = SetTopWindow


def Install():
	"""DSUIMix.Install (Game.EnterGame), after DSActionBar.Install: bind the bar's F keys."""
	ProxyTopWindows()
	print("[DSHotkeys] F1-F%d on the action bar; %d keymap keys" % (BindBar(), len(KEYMAP)))
