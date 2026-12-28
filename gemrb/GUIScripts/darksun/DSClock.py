# Dark Sun port: the day and hour in a small hide strip at the top right (task ui-hide-and-clay; Game 3's top strip
# without its water). Off during a conversation and in cutscenes, like the console.
import GemRB
import GUICommon
import DSUIMix
from GUIDefines import *

ALIAS = "DSCLOCK"
WIN_ID = DSUIMix.WINDOW_IDS[ALIAS]
W, H = DSUIMix.CLOCK_W, 34      # ui_kit.CLOCK
MARGIN = 10
LABEL, KEY_SINK = 1, 9
TICKS_PER_HOUR = 4500           # DSJournal's
TICK_MS = 500
# first hour of each part of the day; 21-23 is night as well
PARTS = ((0, "night"), (5, "dawn"), (7, "morning"), (12, "midday"), (14, "afternoon"), (18, "dusk"), (21, "night"))
COLOR = {'r': 232, 'g': 220, 'b': 196, 'a': 255}
_state = {"text": None, "timer": False}


def Text(ticks):
	hours = ticks // TICKS_PER_HOUR
	return "Day %d, %s" % (hours // 24 + 1, [name for h, name in PARTS if h <= hours % 24][-1])


def Open():
	win = GemRB.GetView(ALIAS)
	if win:
		return win
	sw = GemRB.GetSystemVariable(SV_WIDTH)
	win = GemRB.CreateView(WIN_ID, 255, {'x': sw - W - MARGIN, 'y': MARGIN, 'w': W, 'h': H})
	win.AddAlias(ALIAS)
	win.AddAlias("HIDE_CUT", 5)
	win.AddAlias("NOT_DLG", 5)
	win.SetFlags(WF_BORDERLESS, OP_OR)
	win.SetBackground("DSCLOCK")
	label = win.CreateLabel(LABEL, 8, 6, W - 16, 22, "NORMAL", "", IE_FONT_ALIGN_CENTER | IE_FONT_ALIGN_MIDDLE)
	label.SetColor(COLOR)
	label.SetFlags(IE_GUI_VIEW_IGNORE_EVENTS, OP_OR)
	win.SetEventProxy(GUICommon.GameControl)   # a click on the strip gives it the keyboard: hand the keys on
	DSUIMix.KeySink(win, KEY_SINK)
	_state["text"] = None
	return win


def Update():
	win = GemRB.GetView(ALIAS)
	if not win:
		return
	text = Text(GemRB.GetGameTime())
	if text != _state["text"]:
		win.GetControl(LABEL).SetText(text)
		_state["text"] = text


def Install():
	"""DSUIMix.Install (Game.EnterGame)."""
	Open()
	Update()
	if not _state["timer"]:
		_state["timer"] = True
		GemRB.SetTimer(Update, TICK_MS, -1)
