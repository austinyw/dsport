# Dark Sun port: the message log and the dialog window (task dialog-window-look; "Hide & Clay" since ui-hide-and-clay).
#
# GemRB writes the speaker's portrait, words and the replies into the message log's TextArea (MsgSys), so one window
# does both, the demo's message window (GUIW window 0, alias MSGWIN), laid out again here:
#   in play     the middle of the bottom console: a clay well with the log, and over it the text buttons Pause, Rest
#               and Walk/Jog
#   in a dialog a wide panel over the bottom of the screen; the rest of the console and the clock are hidden
#
# Continue/end button: GUIWORLD.OpenDialogButton positions the continue window once, in DialogStarted,
# from the message window's frame at that moment; the window grows afterwards, so the button ended up
# off screen. The core calls GUIWORLD.OpenContinueMessageWindow / OpenEndMessageWindow /
# DialogStarted / DialogEnded by name each time, so wrapping them lets us re-anchor every time.
import GemRB
import DSClock
import DSCounts
import DSPortraitColumn
import DSUIMix
import GUICommon
import GUIWORLD
from GUIDefines import *

_orig = {}

LOG = (DSUIMix.LOG_X, DSUIMix.DECK_X - DSUIMix.LOG_X, DSUIMix.CONSOLE_H)   # x in the console, width, height
DLG_W, DLG_H, DLG_GAP = 1072, 386, 16         # ui_kit.DIALOG, and the gap below it
CONT_H = 50                   # the continue window (GUIW 9): its button is 279x50 at x 200
CONT_BAM, CONT_BTN = 'DSDLGBTN', (196, 44)   # ui_kit's
# the text buttons over the log: (control id, x, text, tooltip). DSActionBar.PAUSE and DSMenuButtons.LOG_BUTTONS know the ids
BTN_BAM, BTN_W, BTN_H, BTN_Y = "DSBTNS", 86, 24, 9
BUTTONS = ((109, 6, "PAUSE", "Pause (Space, F10)"), (141, 98, "REST", "Rest (Z)"), (142, 190, "JOG", ""))
KEY_SINK = 149                # DSUIMix.KeySink
# off screen while a dialog is open; y (negative: from the bottom)
SIDES = (("PORTWIN", -DSUIMix.CONSOLE_H), ("DSMENU", -DSUIMix.CONSOLE_H), ("DSCLOCK", DSClock.MARGIN))
CREAM = {'r': 246, 'g': 236, 'b': 214}    # what is said
REPLY = {'r': 238, 'g': 184, 'b': 102}    # the replies
HOVER = {'r': 255, 'g': 234, 'b': 156}    # the reply under the mouse
NUMBER = {'r': 255, 'g': 224, 'b': 128}   # reply numbers
_open = [False]               # is the window laid out for a dialog


def _screen():
	return GemRB.GetSystemVariable(SV_WIDTH), GemRB.GetSystemVariable(SV_HEIGHT)


def _press(cid):
	import DSActionBar
	import DSMenuButtons
	run = {109: lambda: DSActionBar.Pause(), 141: lambda: DSMenuButtons.Press("rest"), 142: lambda: DSMenuButtons.Handler("run")()}[cid]

	def press():   # no arguments: GemRB passes a callback only as many as it takes
		DSUIMix.KeyFocus("MSGWIN", KEY_SINK)   # the click focused the button: key releases would be lost
		run()
	return press


def _buttons(msg):
	"""The text buttons over the log (made once; hidden while a dialog has the window, their hotkeys with them)."""
	if not msg.GetControl(BUTTONS[0][0]):
		for cid, x, text, tip in BUTTONS:
			b = msg.CreateButton(cid, x, BTN_Y, BTN_W, BTN_H)
			b.SetSprites(BTN_BAM, 0, 0, 1, 2, 3)
			b.SetFont("NORMAL")
			b.SetText(text)
			b.SetTooltip(tip)
			b.OnPress(_press(cid))
		# a click on the log focuses the window: hand the keys on to GameControl, as the rest of the console does
		msg.SetEventProxy(GUICommon.GameControl)
		DSUIMix.KeySink(msg, KEY_SINK)
	for cid, _, _, _ in BUTTONS:
		msg.GetControl(cid).SetVisible(not _open[0])


def _sides(show):
	"""The rest of the console and the day strip: in their places, or below the screen while a dialog is open. Off
	screen rather than invisible: HIDE_CUT makes them visible again when a cutscene ends inside the dialog."""
	sh = _screen()[1]
	for alias, y in SIDES:
		view = GemRB.GetView(alias)
		if not view:
			continue
		if not show or (alias == "PORTWIN" and DSPortraitColumn.Hidden):
			y = sh
		f = view.GetFrame()
		view.SetPos(f['x'], y if y >= 0 else sh + y)


def _layout(dialog):
	msg = GemRB.GetView("MSGWIN")
	if not msg:
		return
	_open[0] = dialog
	sw, sh = _screen()
	msg.SetFlags(WF_BORDERLESS, OP_OR)
	_buttons(msg)
	_sides(not dialog)
	ta, sb = msg.GetControl(0), msg.GetControl(1)
	# the demo's pause/map/centre/inventory buttons: the console has its own (task ui-log-demo-buttons)
	for cid in (2, 3, 4, 5):
		b = msg.GetControl(cid)
		if b:
			b.SetVisible(False)
	if dialog:
		w, h = DLG_W, DLG_H
		frame = {'x': (sw - w) // 2, 'y': sh - h - DLG_GAP, 'w': w, 'h': h}
		text = {'x': 36, 'y': 30, 'w': w - 90, 'h': h - 104}
	else:
		x, w, h = LOG
		frame = {'x': DSUIMix.ConsoleX() + x, 'y': sh - h, 'w': w, 'h': h}
		text = {'x': 14, 'y': 42, 'w': w - 46, 'h': h - 60}
	# the window first: its new size scales the controls in it, so theirs is set after it
	msg.SetFrame(frame)
	ta.SetFrame(text)
	if sb:
		sb.SetFrame({'x': text['x'] + text['w'] + 2, 'y': text['y'], 'w': 20, 'h': text['h']})
	msg.ScrollTo(0, 0)
	msg.SetBackground("DSDLGWIN" if dialog else "DSCONC")


def _style():
	ta = GemRB.GetView("MsgSys", 0)
	if ta:
		ta.SetColor(CREAM, TA_COLOR_NORMAL)
		ta.SetColor(REPLY, TA_COLOR_OPTIONS)
		ta.SetColor(HOVER, TA_COLOR_HOVER)
		ta.SetColor(NUMBER, TA_COLOR_SELECTED)   # also the "1. - " reply numbers (TextArea.cpp)


def _place():
	cw = GUIWORLD.ContinueWindow
	msg = GemRB.GetView("MSGWIN")
	if not cw or not msg:
		return
	f = msg.GetFrame()
	cw.SetBackground(None)
	# centre the button (x 200..479 in its window) on the panel, in the bottom of its well
	cw.SetPos(f['x'] + f['w'] // 2 - 340, f['y'] + f['h'] - 22 - CONT_H)
	# our button face instead of the demo's art; same centre
	btn = cw.GetControl(0)
	if btn:
		w, h = CONT_BTN
		btn.SetSprites(CONT_BAM, 0, 0, 1, 0, 2)
		btn.SetFrame({'x': 340 - w // 2, 'y': (CONT_H - h) // 2, 'w': w, 'h': h})


def _front():
	# the stock OpenEndMessageWindow, unlike OpenContinueMessageWindow, does not focus the continue
	# window, and NextDialogState has just focused MSGWIN: our button sits inside that panel, so the
	# panel covered it and a dialog ending on a text page could not be closed by mouse
	# (task ultrawide-store-missing)
	cw = GUIWORLD.ContinueWindow
	if cw:
		cw.Focus()


# Helper pages (tools/plain/dsrc.py HELPER): the page's own continue condition sets GLOBAL DSPASS as GemRB shows it,
# and one frame later GemRB calls OpenContinueMessageWindow (OpenEndMessageWindow): the page is passed there, by what
# the button's press does. GemRB has reset DialogChoose by then and reads it on the next frame. The mark is taken by
# the call that belongs to its page, and none is left over from before: DialogStarted clears it too.
PASS_LATER = 2                # dsrc.PASS_LATER: something the page waits for takes time (a fade, another's actions)
LATER_MS = 500
passed = []                   # (dialog number, transition) of the pages passed, for DSHarness's dialog model
dialog_no = 0
_waiting = []                 # the dialog number of the page LATER_MS runs for


def _pass():
	passed.append((dialog_no, GemRB.GetVar("DialogOption")))
	del passed[:-200]
	GUIWORLD.CloseContinueWindow()


def _pass_waiting():
	if _waiting and _waiting.pop() == dialog_no and GUIWORLD.ContinueWindow:
		_pass()


def _page(name):
	"""A page with a continue/end button opens: passed when it is a helper page, else the button shows."""
	stock = _wrap(name, *PAGE_HOOKS[name])

	def wrapped():
		mark = GemRB.GetGameVar("DSPASS")
		if not mark:
			stock()
			return
		GemRB.SetGlobal("DSPASS", "GLOBAL", 0)
		if mark == PASS_LATER:
			GUIWORLD.NextDialogState()   # no button to press meanwhile
			_waiting[:] = [dialog_no]
			GemRB.SetTimer(_pass_waiting, LATER_MS, 0)
		else:
			_pass()              # the button stays as the page before left it: no flicker
	return wrapped


def _new_dialog():
	global dialog_no
	dialog_no += 1
	del _waiting[:]
	if GemRB.GetGameVar("DSPASS"):
		GemRB.SetGlobal("DSPASS", "GLOBAL", 0)
	DSCounts.Refresh()


def _wrap(name, before=None, after=None):
	def wrapped():
		if before:
			before()
		_orig[name]()
		if after:
			after()
	return wrapped


def _dialog_started():
	_layout(True)
	_place()


# GemRB runs the last page's actions one tick after the dialog closed (BreakInstants), but a script whose turn comes
# first still finds its test true and Player1 idle, and opened the same dialog again (task ds-script-dialog-reopens).
# So Player1 is busy (ObjectActionListEmpty is false) for the ticks around that. The wait must not be queued by the
# script that starts the dialog: when a script fires twice (party members enter a box one after another), a wait
# between the two starts keeps the second one queued until the player has answered, and the question opens again.
# An order to Player1 on the page ends the wait (ActionOverride drops the action that runs).
HOLD_TICKS = 4


def _dialog_ended():
	_layout(False)
	if GemRB.GetPartySize():
		GemRB.ExecuteString("SmallWait(%d)" % HOLD_TICKS, 1)


PAGE_HOOKS = {
	"OpenContinueMessageWindow": (_place, None),
	"OpenEndMessageWindow": (_place, _front),
}


def Install():
	"""Called by Game.EnterGame after MessageWindow.OnLoad."""
	_layout(False)
	_style()
	ta = GemRB.GetView("MsgSys", 0)
	if ta:
		ta.SetText("")   # the demo's MessageWindow fills the log with its self-test results
	hooks = {
		"DialogStarted": (_new_dialog, _dialog_started),
		"DialogEnded": (None, _dialog_ended),
	}
	for name, (before, after) in hooks.items():
		if name not in _orig:
			_orig[name] = getattr(GUIWORLD, name)
			setattr(GUIWORLD, name, _wrap(name, before, after))
	for name in PAGE_HOOKS:
		if name not in _orig:
			_orig[name] = getattr(GUIWORLD, name)
			setattr(GUIWORLD, name, _page(name))
	if not _no_slide_timer:
		_no_slide_timer.append(1)
		GemRB.SetTimer(_NoSlide, 0, -1)


# New log lines slid up from below the panel (task ds-message-window-slide-in): TextArea::AppendText
# scrolls an AutoScroll text area to its new bottom with a 500 ms ScrollView animation (TextArea.cpp,
# ScrollToY(-bottom, 500)); the originals show a new line in place. ScrollTo already moved the content to
# the bottom and only the drawing is animated (ScrollView::WillDraw), and a ScrollTo without a duration
# cancels the animation, so a relative Scroll by (0, 0) every frame (timers run before the frame is
# drawn) drops it without moving anything: a new line appears in place, at most one frame late. Python
# has no hook on an append (the core writes the log itself), and the flag has no duration setting.
_no_slide_timer = []


def _NoSlide():
	ta = GemRB.GetView("MsgSys", 0)
	if ta:
		ta.Scroll(0, 0, True)
