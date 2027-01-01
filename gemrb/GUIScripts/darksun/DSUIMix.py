# Dark Sun port: the shared hooks of the in-game interface (task art-ui-panels; the "Hide & Clay" look of ui-hide-and-clay).
#
# One console along the bottom of the screen, three windows side by side: the portraits (DSPortraitColumn), the message
# log (DSDialogUI) and the menu and action buttons (DSMenuButtons, DSActionBar); a day strip at the top right (DSClock).
# The journal, map, record and spellbook open above it (.okf/ideas/ui-mix.md). tools/ui_kit.py writes the art, tools/
# uimixui.py the game's ICONs as buttons (Stage A); this module puts them on windows:
#
#   Frame(win)          dress a window of any size in the hide panel
#   Above(w, h)         where a w x h window goes: over the area, clear of the console if it fits
#   Icon(btn, icon)     give a button DS ICON `icon` (DSI<icon>.bam: up, pressed, selected, disabled)
#   HasIcon(icon)       whether the game has that icon (DS2 lacks some of DS1's action icons)
#   Install()           called once by Game.EnterGame: runs Install() of each UI module that exists
#
# Each UI task adds its own DS<name>.py with an Install() and needs no edit to Game.py or build_game.py.
#
# GemRB 0.9.5 can neither scale nor tile a picture: a view's background is blitted at its top-left and
# clipped to the view (View::DrawBackground, View::Draw). So a panel of any size is the window's
# background (the panel without its right and bottom rims, BG_SIZES big, cut by the window's edge) plus
# three buttons whose own backgrounds are the right rim, the bottom rim and the bottom-right corner,
# each starting at its top-left, so the tiles line up with the background's. The buttons ignore events
# (clicks go through to what is under them) and are created when Frame is called: call it before
# adding the window's own controls, or keep controls clear of the right and bottom RIM px.
import GemRB
from GUIDefines import *
from ie_restype import RES_BAM, RES_PNG

RIM = 24                      # ui_kit.RIM: the panel's edge pieces
# ui_kit.BG_SIZES, in the same order: the background DSUS<k> is the smallest that covers the window
BG_SIZES = ((400, 400), (1024, 768), (1600, 1200))
PREFIX = "DSUS"
CONSOLE_W, CONSOLE_H = 1280, 156   # ui_kit.CONSOLE, CON_H; on a wider screen the area shows on both sides
LOG_X, DECK_X = 400, 886           # where the log and the buttons start in the console (ui_kit.CON_PARTS)
CLOCK_W = 200
FRAME_IDS = (9000, 9001, 9002)  # the right rim, bottom rim and corner buttons
# The window IDs of the runtime-built DS windows, all in one place: GemRB registers a window's ID once
# (ScriptEngine::RegisterScriptingRef), so a second window with an ID that is up fails to open
# (task ui-window-id-clash-79: DSRecord, DSSpellbook and DSABIL all used 79). 0 is LoadScreen, 61 TextScreen,
# 77 ui_mix_art's test window. Take a new window's ID from here and add it.
WINDOW_IDS = {
	"PORTWIN": 78,          # DSPortraitColumn
	"WIN_REC": 79,          # DSRecord
	"DSMENU": 80,           # DSMenuButtons
	"DSCLOCK": 81,          # DSClock
	"DSABIL": 82,           # DSActionBar's abilities chooser
	"WIN_SPELLBOOK": 83,    # DSSpellbook
	"DSKEYS": 84,           # DSHotkeys' key list
	"WIN_JRNL": 85,         # DSJournal
	"WIN_LVLUP": 86,        # DSLevelUp
	"WIN_NOTE": 87,         # DSNote
	"WIN_ELEMENT": 88,      # DSSpellbook, DS2
}
SLOT_BOX = 11100                 # DS1's empty slot box ICON (LabelledBox)
PORTRAIT_FRAME, FRAME_SIZE = "DSUPFRM", 72     # ui_kit.FRAME


def ConsoleX():
	"""-> the console's left edge: centred on a wider screen."""
	return max(0, (GemRB.GetSystemVariable(SV_WIDTH) - CONSOLE_W) // 2)


def Above(w, h):
	"""-> {x, y, w, h} of a w x h window: centred over the area above the console; one too tall for that goes to the left
	of the console's buttons, so that they stay in reach."""
	sw, sh = GemRB.GetSystemVariable(SV_WIDTH), GemRB.GetSystemVariable(SV_HEIGHT)
	room = sh - CONSOLE_H
	if h <= room:
		return {'x': max(0, (sw - w) // 2), 'y': (room - h) // 2, 'w': w, 'h': h}
	return {'x': ConsoleX() + max(0, (DECK_X - w) // 2), 'y': max(0, min((sh - h) // 2, room - h)), 'w': w, 'h': h}


# the UI-mix modules (one per UI task); Install() runs those present, in this order
UI_MODULES = ("DSClock", "DSPortraitColumn", "DSMenuButtons", "DSActionBar", "DSJournal", "DSMapWindow", "DSRecord",
              "DSLevelUp", "DSSpellbook", "DSHotkeys", "DSLoot", "DSItemInfo", "DSNote")
# DSHotkeys after DSActionBar: it binds the bar's F keys; DSNote after DSItemInfo: both wrap
# InventoryCommon.UpdateItemDisplay, the paper first


def Background(w, h):
	"""-> the background resref for a w x h window (the smallest BG_SIZES picture that covers it: a
	background is a decoded sprite of its full size), or None when the art is missing or too small."""
	fits = [(bw * bh, k) for k, (bw, bh) in enumerate(BG_SIZES) if bw >= w and bh >= h]
	if not fits:
		return None
	ref = "%s%d" % (PREFIX, min(fits)[1])
	return ref if GemRB.HasResource(ref, RES_PNG) else None


def _part(win, cid, frame, pic):
	"""The frame button `cid` at `frame`, its background `pic`: created once, moved on a later call."""
	btn = win.GetControl(cid)
	if btn is None:
		btn = win.CreateButton(cid, frame["x"], frame["y"], frame["w"], frame["h"])
		btn.SetFlags(IE_GUI_BUTTON_NO_IMAGE, OP_OR)
		btn.SetFlags(IE_GUI_VIEW_IGNORE_EVENTS, OP_OR)
	else:
		btn.SetFrame(frame)
	btn.SetBackground(pic)
	return btn


def Frame(win):
	"""Dress `win` (any size) in the hide panel; call again after resizing it. -> False when the
	art is missing (the window then keeps its old background)."""
	f = win.GetFrame()
	w, h = f["w"], f["h"]
	bg = Background(w, h)
	if bg is None or w < 2 * RIM or h < 2 * RIM:
		print("[DSUIMix] no frame for %dx%d" % (w, h))
		return False
	win.SetBackground(bg)
	win.SetFlags(WF_BORDERLESS, OP_OR)   # no STON10* frame art in Dark Sun (map-window-ston10l)
	parts = ((PREFIX + "RR", {"x": w - RIM, "y": 0, "w": RIM, "h": h - RIM}),
	         (PREFIX + "RB", {"x": 0, "y": h - RIM, "w": w - RIM, "h": RIM}),
	         (PREFIX + "CBR", {"x": w - RIM, "y": h - RIM, "w": RIM, "h": RIM}))
	for cid, (pic, frame) in zip(FRAME_IDS, parts):
		_part(win, cid, frame, pic)
	return True


def HasIcon(icon):
	return GemRB.HasResource("DSI%d" % icon, RES_BAM)


def Icon(btn, icon):
	"""Give `btn` DS ICON `icon` (frames 0 up, 1 pressed, 2 selected, 3 disabled). -> False if missing."""
	if not HasIcon(icon):
		print("[DSUIMix] no icon DSI%d" % icon)
		return False
	btn.SetSprites("DSI%d" % icon, 0, 0, 1, 2, 3)
	return True


def LabelledBox(win, cid, box_cid, x, y, w, h, label):
	"""DS1's empty slot box (ICON 11100) with `label`, as button `cid` of `win`. -> that button.
	The box is hollow, and Button::HitTest misses a click on a transparent pixel of a picture-less button's
	up frame, so the box goes on an event-ignoring button `box_cid` under a picture-less one that takes
	the clicks anywhere on its face. Move, hide or disable both (`box_cid` draws the disabled frame)."""
	box = win.CreateButton(box_cid, x, y, w, h)
	box.SetFlags(IE_GUI_VIEW_IGNORE_EVENTS, OP_OR)
	Icon(box, SLOT_BOX)
	btn = win.CreateButton(cid, x, y, w, h)
	btn.SetFlags(IE_GUI_BUTTON_NO_IMAGE, OP_OR)
	btn.SetText(label)
	return btn


def KeySink(win, cid):
	"""For an always-open window in front that passes keys on to GameControl (SetEventProxy): a 0x0 button `cid`
	that holds the window's key focus and passes every key, down and up, to GameControl. The window's own event
	proxy forwards only key presses (Window::OnKeyPress); a release goes to the focused view, then to
	Window::OnKeyRelease, which drops it. So an arrow key scrolled the view for good: GameControl kept
	scrollKeysActive, and while it is set OnGlobalMouseMove ignores the mouse (screenMousePos frozen), so a
	drag-select box stayed where the button went down (drag-select-box-frozen). A view with a proxy hands
	both on (View::KeyPress / KeyRelease). A click focuses the clicked button: call KeyFocus after one."""
	import GUICommon
	sink = win.CreateButton(cid, 0, 0, 0, 0)
	sink.SetFlags(IE_GUI_BUTTON_NO_IMAGE, OP_OR)
	sink.SetEventProxy(GUICommon.GameControl)
	sink.Focus()
	return sink


def KeyFocus(alias, cid):
	"""Give window `alias`'s key focus back to its KeySink `cid`."""
	win = GemRB.GetView(alias)
	sink = win and win.GetControl(cid)
	if sink:
		sink.Focus()


SCROLLBAR = ("DSSCRL", [0, 1, 2, 3, 5, 4])  # ui_kit's scrollbar BAM: up, up pressed, down, down pressed, trough, slider
SCROLLBAR_ID = 9100  # its id in the generic 'control' group (Main.py's SBGLOB took -1: a second -1 is a null ref)


def TextArea(win, cid, x, y, w, h, font="NORMAL"):
	"""A text area of `win` whose scrollbar (shown only while the text is longer than the area) is the
	port's own (DSSCRL) rather than the demo's SCRLBAR1. -> the text area.
	A script-made TextArea's ScrollView clones the scrollbar aliased SBGLOB (Main.py; ScrollView::SetVScroll)
	when it is built, and Python cannot attach a scrollbar later (TextArea::SetScrollbar is CHU-only). So
	SBGLOB points at a DS template while the area is built, then back at the demo's (both keep a second
	alias, DSSBDEMO / DSSBGLOB, so either can be re-aliased)."""
	demo = GemRB.GetView("DSSBDEMO") or GemRB.GetView("SBGLOB")
	ds = GemRB.GetView("DSSBGLOB")
	if not ds and GemRB.HasResource(SCROLLBAR[0], RES_BAM):
		ds = GemRB.CreateView(SCROLLBAR_ID, IE_GUI_SCROLLBAR, {'x': 0, 'y': 0, 'w': 20, 'h': 0}, SCROLLBAR)
		ds.AddAlias("DSSBGLOB")
	if not ds:
		print("[DSUIMix] no scrollbar %s" % SCROLLBAR[0])
	if ds and demo and not GemRB.GetView("DSSBDEMO"):
		demo.AddAlias("DSSBDEMO")
	if ds:
		ds.AddAlias("SBGLOB", 0, True)
	ta = win.CreateTextArea(cid, x, y, w, h, font)
	if ds and demo:
		GemRB.GetView("DSSBDEMO").AddAlias("SBGLOB", 0, True)
	return ta


def Install():
	"""Called by Game.EnterGame: Install() of each UI module in UI_MODULES that exists. A module that is
	there but fails to import or install raises, so a broken UI shows up in the log and the tests."""
	import importlib, importlib.util
	done = []
	for name in UI_MODULES:
		if importlib.util.find_spec(name) is None:
			continue
		importlib.import_module(name).Install()
		done.append(name)
	print("[DSUIMix] installed: %s" % (", ".join(done) or "no UI modules yet"))
