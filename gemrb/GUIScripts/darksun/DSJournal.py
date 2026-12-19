# Dark Sun port: the journal window of the UI mix (task ui-journal-window, mockup A).
#
# BG2's journal (GUIScripts/bg2/GUIJRNL.py) in a DS stone frame: the same sections (quests, done quests,
# journal, user notes) as tabs, the entries of the chosen one in a text area, each as its title (gold),
# the day it was written and its text. Dark Sun has no GUIJRNL.chu, so the window is built here and
# dressed by DSUIMix.Frame; the tabs and the close button use BTNHOR, as DSPauseMenu does.
#
# Opened by the menu button column's journal button (DSMenuButtons -> DSJournal.Toggle) and by the
# J key (override/keymap.ini + keymap.2da -> DSHotkeys.Journal, which presses that button). Esc or
# Close shuts it.
# DS has no chapters: every chapter's entries are listed, newest first.
import GemRB
from GUIDefines import *
import DSButtonFit
import DSUIMix

WIN_ID = DSUIMix.WINDOW_IDS["WIN_JRNL"]
WIN_W, WIN_H = 760, 560          # at most; smaller on a small screen
TAB_W, TAB_H, TAB_GAP = 156, 24, 4
TEXT_ID, TITLE_ID, CLOSE_ID = 1, 2, 3
TAB_BASE = 10                    # the tab buttons: TAB_BASE + index in SECTIONS
VAR = "DSJournalSection"
# (tab text, Game.h JournalSection values shown): Main 0, Unsolved 1, Solved 2, User 3 (UserBit 4: a user
# note loaded from a save)
SECTIONS = (("Quests", (1,)), ("Done quests", (2,)), ("Journal", (0,)), ("Notes", (3, 4)))
TITLE_COLOR = "e8c060"
DATE_COLOR = "b0a080"
TEXT_COLOR = {'r': 0xe0, 'g': 0xd8, 'b': 0xc0, 'a': 255}
TICKS_PER_HOUR = 4500            # Time.hour_size: 300 s of 15 ticks (GemRB hardcodes both)
CHAPTERS = 256                   # an entry's chapter is the CHAPTER global when it was added

TAB_COLOR = {'r': 0xe0, 'g': 0xd8, 'b': 0xc0, 'a': 255}
TAB_OPEN_COLOR = {'r': 255, 'g': 204, 'b': 0, 'a': 255}   # DSPortraitColumn.GOLD
TAB_OPEN_RIM = TAB_OPEN_COLOR
TAB_CURL = 24                    # BTNHOR's left curl hangs past the face: the rim starts right of it

_state = {"paused": False, "tab": None}


def Entries(section):
	"""The journal entries of tab `section` (an index in SECTIONS), every chapter, newest first."""
	want = SECTIONS[section][1]
	out = []
	for ch in range(CHAPTERS):
		for i in range(GemRB.GetJournalSize(ch)):
			e = GemRB.GetJournalEntry(ch, i)
			if e and e["Section"] in want:
				out.append(e)
	out.sort(key=lambda e: e["GameTime"], reverse=True)
	return out


def When(ticks):
	hours = ticks // TICKS_PER_HOUR
	return "Day %d, hour %d" % (hours // 24 + 1, hours % 24)


def EntryText(e):
	"""An entry as BG2 shows it: its first line as the title, the date, then the rest."""
	parts = (GemRB.GetString(e["Text"]) or "").split("\n", 1)
	# the title's line break inside its span: GemMarkup drops a text node that is only "\n" between tags
	text = "[color=%s]%s\n[/color][color=%s]%s[/color]\n" % (TITLE_COLOR, parts[0].strip(), DATE_COLOR, When(e["GameTime"]))
	if len(parts) > 1 and parts[1].strip():
		text += parts[1].strip() + "\n"
	return text


def Section():
	s = GemRB.GetVar(VAR) or 0
	return s if 0 <= s < len(SECTIONS) else 0


def MarkTab(win, s):
	"""BTNHOR's pressed frame looks like its up frame, so the open tab gets the portrait column's selection
	look: gold text and a 2 px gold rim (on the face, clear of the left curl); the others plain."""
	for i in range(len(SECTIONS)):
		b = win.GetControl(TAB_BASE + i)
		on = i == s
		b.SetColor(TAB_OPEN_COLOR if on else TAB_COLOR)
		for k in (0, 1):
			b.SetBorder(k, TAB_OPEN_RIM, on, 0, b.GetInsetFrame(TAB_CURL + k, k, k, k))
	_state["tab"] = s


def Update():
	win = GemRB.GetView("WIN_JRNL")
	if not win:
		return
	s = Section()
	MarkTab(win, s)
	ta = win.GetControl(TEXT_ID)
	ta.Clear()
	entries = Entries(s)
	if entries:
		ta.SetText("\n".join(EntryText(e) for e in entries))
	else:
		ta.SetText("No entries.")
	print("[DSJournal] %s: %d entries" % (SECTIONS[s][0], len(entries)))


def Open():
	if GemRB.GetView("WIN_JRNL"):
		return
	sw, sh = GemRB.GetSystemVariable(SV_WIDTH), GemRB.GetSystemVariable(SV_HEIGHT)
	w, h = min(WIN_W, sw - 40), min(WIN_H, sh - 40)
	# pause quietly while it is open, as the pause menu does; Close restores the old state
	_state["paused"] = not GemRB.GamePause(3, 1)
	if _state["paused"]:
		GemRB.GamePause(1, 3)
	win = GemRB.CreateView(WIN_ID, 255, {'x': (sw - w) // 2, 'y': (sh - h) // 2, 'w': w, 'h': h})
	win.AddAlias("WIN_JRNL")
	s = Section()                # before the tabs: binding each one writes the var
	DSUIMix.Frame(win)
	pad = 24
	inner = w - pad - DSUIMix.RIM
	win.CreateLabel(TITLE_ID, pad, 16, inner, 30, "NORMAL", "Journal", IE_FONT_ALIGN_CENTER | IE_FONT_ALIGN_MIDDLE)
	n = len(SECTIONS)
	tab_w = min(TAB_W, (inner - (n - 1) * TAB_GAP) // n)
	x0 = pad + (inner - n * tab_w - (n - 1) * TAB_GAP) // 2
	for i, (name, _) in enumerate(SECTIONS):
		b = win.CreateButton(TAB_BASE + i, x0 + i * (tab_w + TAB_GAP), 52, tab_w, TAB_H)
		DSButtonFit.SetSprites(b, 0, 0, 1, 1, 2)
		b.SetFont("NORMAL")
		b.SetText(name)
		b.SetFlags(IE_GUI_BUTTON_RADIOBUTTON, OP_OR)
		b.SetVarAssoc(VAR, i)
		b.OnPress(Update)
	top = 52 + TAB_H + 12
	close_y = h - DSUIMix.RIM - TAB_H - 10
	ta = DSUIMix.TextArea(win, TEXT_ID, pad + 6, top, inner - 12, close_y - top - 10)
	# a script-made TextArea's markup parser has no context until SetColor (TextArea.cpp:404-429; the
	# CHU loader sets colours): without it the first [color] tag asserts in GemMarkup.cpp:151
	ta.SetColor(TEXT_COLOR, TA_COLOR_NORMAL)
	win.SetEventProxy(ta)        # the mouse wheel scrolls the entries anywhere on the window (as GUIJRNL)
	b = win.CreateButton(CLOSE_ID, (w - DSUIMix.RIM - TAB_W) // 2, close_y, TAB_W, TAB_H)
	DSButtonFit.SetSprites(b, 0, 0, 1, 0, 2)
	b.SetFont("NORMAL")
	b.SetText("Close")
	b.OnPress(Close)
	b.MakeEscape(True)
	# binding a radio button writes its value to the var (Button::GetDictOp is SET) and refreshes the
	# group: bind the open tab again, last, as BG2's GUIJRNL binds Quests last
	win.GetControl(TAB_BASE + s).SetVarAssoc(VAR, s)
	win.ShowModal(MODAL_SHADOW_GRAY)
	Update()
	print("[DSJournal] open")


def Close():
	win = GemRB.GetView("WIN_JRNL")
	if win:
		win.Close()
	if _state["paused"]:
		GemRB.GamePause(0, 3)
		_state["paused"] = False
	print("[DSJournal] closed")


def ToggleJournalWindow():
	if GemRB.GetView("WIN_JRNL"):
		Close()
	else:
		Open()


Toggle = ToggleJournalWindow   # the menu column's journal button (DSMenuButtons) calls DSJournal.Toggle


def Install():
	"""DSUIMix.Install (Game.EnterGame): start on the quests tab; the J key opens the window (keymap)."""
	GemRB.SetVar(VAR, 0)
