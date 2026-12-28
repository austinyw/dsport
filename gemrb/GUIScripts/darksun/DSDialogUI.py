# Dark Sun port: the message/dialog window in Dark Sun's look (task dialog-window-look).
#
# Dark Sun's dialog window (WIND/BMP 3007) is a full-width stone panel; speaker text and replies are
# orange, the "WHAT DO YOU SAY?" header yellow. GemRB writes the speaker's portrait, words and the
# replies into one TextArea (MsgSys), so we show one panel at the bottom of the screen: the demo's
# message window (GUIW window 0) is laid out again here over DS panel art (tools/dialogui.py writes
# DSP<w>.png / DSPD<w>.png, nine-sliced to the SIZES and WIDTHS below), and grows while a dialog is open.
#
# Continue/end button: GUIWORLD.OpenDialogButton positions the continue window once, in DialogStarted,
# from the message window's frame at that moment; the window grows afterwards, so the button ended up
# off screen. The core calls GUIWORLD.OpenContinueMessageWindow / OpenEndMessageWindow /
# DialogStarted / DialogEnded by name each time, so wrapping them lets us re-anchor every time.
import GemRB
import DSCounts
import GUIWORLD
from GUIDefines import *

_orig = {}

RIM = 24                      # the panel's rim at dialogui.SCALE 3
SIZES = {False: ('DSP', 156), True: ('DSPD', 300)}   # dialog open -> (background prefix, height)
# panel widths built by tools/dialogui.py (WIDTHS): GemRB blits a background unscaled, so the window
# takes the widest panel that fits the screen, centred (task widescreen). 2560 is the cap on purpose:
# on 3440 or 5120 (21:9, 32:9) a full-width panel makes text lines unreadably long (task ultrawide)
WIDTHS = (1024, 1280, 1366, 1600, 1920, 2560)
CONT_H = 50                   # the continue window (GUIW 9): its button is 279x50 at x 200
CONT_BAM, CONT_BTN = 'DSDLGBTN', (196, 44)   # our button art and size (dialogui.CONT_BAM/CONT_BTN)
ORANGE = {'r': 255, 'g': 166, 'b': 0}     # DS speaker text and replies (colors.2da DIALOG too)
YELLOW = {'r': 231, 'g': 235, 'b': 24}    # DS header colour: reply numbers and the hovered reply


def _screen():
	return GemRB.GetSystemVariable(SV_WIDTH), GemRB.GetSystemVariable(SV_HEIGHT)


def _bar():
	"""-> the UI-mix action bar module (DSActionBar, task ui-action-bar), or None without one."""
	try:
		import DSActionBar
	except ImportError:
		return None
	return DSActionBar


def _rims(msg, show):
	"""Show or hide the rim buttons DSUIMix.Frame gave the log (none before it first framed it)."""
	import DSUIMix
	for cid in DSUIMix.FRAME_IDS:
		c = msg.GetControl(cid)
		if c:
			c.SetVisible(show)


def _layout(dialog):
	msg = GemRB.GetView("MSGWIN")
	if not msg:
		return
	sw, sh = _screen()
	bg, h = SIZES[dialog]
	pw = max([x for x in WIDTHS if x <= sw], default=WIDTHS[0])   # below 1024 the panel is clipped
	w = min(pw, sw)
	bar = _bar()
	if bar and not dialog:
		# mockup A: the log and the action bar share a taller bottom panel; no DSP picture has that
		# height, so the panel is the UI-mix stone, which fits any size (DSUIMix.Frame, the same art).
		# The width stays the DSP one: a narrower MSGWIN drew its controls far left of their frames
		h = bar.H
		msg.SetFrame({'x': (sw - w) // 2, 'y': sh - h, 'w': w, 'h': h})
		import DSUIMix
		DSUIMix.Frame(msg)
		_rims(msg, True)
	else:
		msg.SetFrame({'x': (sw - w) // 2, 'y': sh - h, 'w': w, 'h': h})
		msg.SetBackground(bg + str(pw))
		_rims(msg, False)
	uw = w - (bar.Place(msg, dialog) if bar else 0)   # the log's own part, left of the bar
	# right column: the scrollbar only. The demo's pause/map/centre/inventory buttons (controls 2-5) are
	# hidden (mockup A, task ui-log-demo-buttons): the action bar pauses, the menu column opens the map and
	# inventory, and H (DSHotkeys.Center) centres on the party; the log takes their width
	sbx = uw - RIM - 12 - 20
	tah = h - 2 * RIM - (CONT_H if dialog else 0)
	ta = msg.GetControl(0)
	ta.SetFrame({'x': RIM + 12, 'y': RIM, 'w': sbx - RIM - 24, 'h': tah})
	sb = msg.GetControl(1)
	if sb:
		sb.SetFrame({'x': sbx, 'y': RIM, 'w': 20, 'h': tah})
	for cid in (2, 3, 4, 5):
		b = msg.GetControl(cid)
		if b:
			b.SetVisible(False)


def _style():
	ta = GemRB.GetView("MsgSys", 0)
	if ta:
		ta.SetColor(ORANGE, TA_COLOR_OPTIONS)
		ta.SetColor(YELLOW, TA_COLOR_HOVER)
		ta.SetColor(YELLOW, TA_COLOR_SELECTED)   # also the "1. - " reply numbers (TextArea.cpp)


def _place():
	cw = GUIWORLD.ContinueWindow
	msg = GemRB.GetView("MSGWIN")
	if not cw or not msg:
		return
	f = msg.GetFrame()
	cw.SetBackground(None)
	# centre the button (x 200..479 in its window) on the panel, above the bottom rim
	cw.SetPos(f['x'] + f['w'] // 2 - 340, f['y'] + f['h'] - RIM - CONT_H)
	# DS stone button face instead of the demo's art (tools/dialogui.py continue_button); same centre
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


def Relayout():
	"""Lay the message window out again (DSActionBar.Install, once its bar exists)."""
	msg = GemRB.GetView("MSGWIN")
	if msg:
		_layout(msg.GetFrame()['h'] == SIZES[True][1])   # the dialog-open height: keep that layout


PAGE_HOOKS = {
	"OpenContinueMessageWindow": (_place, None),
	"OpenEndMessageWindow": (_place, _front),
}


def Install():
	"""Called by Game.EnterGame after MessageWindow.OnLoad."""
	_layout(False)
	_style()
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
