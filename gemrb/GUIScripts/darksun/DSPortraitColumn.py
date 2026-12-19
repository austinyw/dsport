# Dark Sun port: the party portrait column of the UI mix (task ui-portrait-column).
#
# Mockup A, BG2 columns (.okf/ideas/ui-mix.md): a 150 px stone column on the right edge, above the 230 px
# bottom panel, one DS portrait slot per party member: the face in DS1's inventory portrait frame
# (DSUIMix.PORTRAIT_FRAME) and DS1's yellow "HP/max Okay" line under it.
#   click            select that PC (GUICommonWindows.PortraitButtonOnPress: a target mode casts on the PC,
#                    a click on the selected PC centres the view on it)
#   shift/ctrl click add to / take from the selection
#   double click     open the inventory on that PC (BG2)
#   hover            the PC's feet circle flashes on the map
# The selected PCs get a gold rim; the face darkens bottom-up with lost HP (the BG2 blood overlay); a PC who
# can level up (DSLevelUp.CanLevelUp) gets a gold "UP" left of the face's top and "Can level up" in its tooltip.
#
# Hide / show (task portrait-column-hides-area-edge): the view scrolls only 64 px past an area's east edge
# (GameControl::MoveViewportTo), so the column hides an area's last 86 px (edge exits). The V key (keymap.ini
# "Toggle Portrait Column", keymap.2da -> Toggle; V is free in BG2's keymap and in GameControl; a keymap key
# never fires while a text field has the keyboard) and two buttons hide and show it: the ">" button on top of the column's rim hides it, the "<" tab (its own 24 px window PORTTAB at the
# screen's top-right corner) shows it again. See _Place.
#
# The window has the alias PORTWIN, so the engine's portrait refresh (EF_PORTRAIT: HP, states, party
# changes) and GUICommonWindows.SelectionChanged both run PortraitWindow.UpdatePortraitWindow; Install points
# that at Update here (the generic one expects a CHU portrait window, which the demo pack lacks).
import GemRB
import GUICommon
import GUICommonWindows
import DSUIMix
import DSLevelUp
from GUIDefines import *
from ie_stats import (IE_HITPOINTS, IE_MAXHITPOINTS, IE_STATE_ID, STATE_DEAD, STATE_PETRIFIED, STATE_HELPLESS,
                      STATE_PANIC, STATE_POISONED)
from ie_restype import RES_BMP

COL_W = 150            # mockup A: the portrait column's width
BOTTOM = 230           # mockup A: the bottom panel's height (log + action bar), left free
TOP = 16               # first slot's top
FRAME_W, FRAME_H = 96, 94   # DSUPFRM's size, set by Open (DSUIMix.PortraitFrameSize: DS1 96x94, DS2 73x73)
LINE_H = 18            # the HP line under the frame
GAP = 14               # between slots, at most (less when the column is short: 720 px screens)
LABEL_BASE = 200       # HP line label of PC n: LABEL_BASE + n; the portrait button of PC n: n - 1
FRAME_BASE = 100       # the frame over PC n's face: FRAME_BASE + n
LEVEL_BASE = 300       # PC n's level-up mark: LEVEL_BASE + n
LEVEL_MARK = "UP"      # the level-up mark, gold left of the face's top (task levelup-portrait-flag; the DS
LEVEL_W, LEVEL_H = 22, 24   # font's "+" is a 3 px dot, too small for BG2's "+")
SEL_RIMS = (0, 1)      # the selection rim: border k, inset k px
GOLD = {'r': 255, 'g': 204, 'b': 0, 'a': 255}      # the DSI icons' selected rim
YELLOW = {'r': 255, 'g': 230, 'b': 40}             # DS1's HP line (inventory, "54/54 Okay")
GREY = {'r': 150, 'g': 150, 'b': 150}
BLOOD_DARK = {'r': 0x70, 'g': 0, 'b': 0, 'a': 0xff}
BLOOD = {'r': 0xf7, 'g': 0, 'b': 0, 'a': 0xff}
DEAD = {'r': 64, 'g': 64, 'b': 64, 'a': 255}
WIN_ID, TAB_ID = DSUIMix.WINDOW_IDS["PORTWIN"], DSUIMix.WINDOW_IDS["PORTTAB"]
TAB_ALIAS = "PORTTAB"
TAB = DSUIMix.RIM          # the hide button (top of the column's right rim) and the show tab: TAB x TAB
HIDE_BTN = 90              # the column's hide button (PORTWIN)
SHOW_BTN = 0               # the tab's show button (PORTTAB)
KEY_SINK = 91              # PORTWIN's and PORTTAB's key-focus button (_KeySink)
Hidden = False
# STATE_ID bits (ie_stats STATE_*) shown instead of "Okay", first match wins
STATUS = ((STATE_DEAD, "Dead"), (STATE_PETRIFIED, "Stone"), (STATE_HELPLESS, "Helpless"),
          (STATE_PANIC, "Panic"), (STATE_POISONED, "Poisoned"))


LINE_W = COL_W - DSUIMix.RIM - 4   # the HP line's width (x 4 to the right rim)
# DSFONT's glyph widths (Dark Sun FONT 100 at 2x, tools/fonts.py; the only font): 12 px unless listed. GemRB's
# Python cannot measure text, and a single-line label cuts what does not fit at a word (task
# ui-portrait-column-hp-line-width: "165/165 Okay" is 138 px and showed as "165/165").
GLYPH_W, GLYPH_W_DEFAULT = {' ': 8, '!': 8, '$': 14, '*': 8, '+': 8, ',': 8, '.': 8, ':': 8, ';': 8, '?': 10,
                            'I': 8, '^': 14, 'f': 10, 'h': 10, 'i': 4, 'j': 8, 'k': 10, 'l': 4, 'n': 10,
                            'r': 10, 's': 10, 't': 10, 'u': 10, '|': 14}, 12
SHORT = {"Poisoned": "Poison"}   # a status word's short form, for a line that does not fit


def TextWidth(text):
	"""-> text's width in px in the HP line's font (DSFONT)."""
	return sum(GLYPH_W.get(c, GLYPH_W_DEFAULT) for c in text)


def HPLine(hp, hp_max, status, width=LINE_W):
	"""-> the first of "hp/max Status", "hp/max" (Okay only: the yellow colour says it), "hp Status",
	"hp Short" (SHORT), "Status" that fits width px."""
	word = SHORT.get(status, status)
	lines = ["%d/%d %s" % (hp, hp_max, status)]
	if status == "Okay":
		lines.append("%d/%d" % (hp, hp_max))
	lines += ["%d %s" % (hp, status), "%d %s" % (hp, word), word]
	return next((s for s in lines if TextWidth(s) <= width), word)


def Slots():
	"""-> how many portrait slots the column has (the game's party size limit)."""
	from GameCheck import MAX_PARTY_SIZE
	return MAX_PARTY_SIZE


def Face(pc):
	"""-> the PC's face picture (a sprite or resref) for the frame, or "" for none. DS1 small portraits
	(D1Pnnn S) are 32x32, so its 2x picture (D1PnnnM, 64x64, the mockup's) fills the frame's opening;
	DS2's are 72x72 already (portraits.py). Either fits either game's frame: the frame, drawn on top, covers the
	face's outer 4-9 px (DS1's frame opening is 64x64, DS2's 55x57: its own faces overlap it in the original)."""
	port = GemRB.GetPlayerPortrait(pc, 1)
	if not port:
		return ""
	ref = port.get("ResRef", "")
	if ref.upper().startswith("D1P") and ref[-1:].upper() == "S":
		big = ref[:-1] + "M"
		if GemRB.HasResource(big, RES_BMP):
			return big
	return port["Sprite"]


def Status(pc):
	"""-> the word after the HP numbers: the first STATUS state the PC has, Down at 0 HP or less (the DS1
	death band's unconscious, DSDeathBand), else Okay."""
	state = GemRB.GetPlayerStat(pc, IE_STATE_ID)
	for bit, word in STATUS:
		if state & bit:
			return word
	if GemRB.GetPlayerStat(pc, IE_HITPOINTS) < 1:
		return "Down"
	return "Okay"


def Select(btn):
	"""Click: select that PC (GUICommonWindows.PortraitButtonOnPress: a target mode acts on the PC, a click on the
	selected PC centres the view on it)."""
	print("[DSPortraitColumn] press PC %d" % btn.Value)
	GUICommonWindows.PortraitButtonOnPress(btn)
	KeyFocus()


def OpenInventory(btn):
	"""Double click: the inventory on that PC (BG2)."""
	import GUIINV
	print("[DSPortraitColumn] double press PC %d" % btn.Value)
	GemRB.GameSelectPC(btn.Value, True, SELECT_REPLACE)
	KeyFocus()
	GUIINV.OpenInventoryWindow()


def DropItem(btn):
	"""A click with an item on the cursor: give it to that PC (InventoryCommon.OnDropItemToPC, as BG2's
	PortraitWindow does through GUICommonWindows.ButtonDragDestHandler). Without this drop action a GemRB
	button ignores clicks while an item is dragged, so no item could reach another PC (ds-carry-refusal)."""
	import InventoryCommon
	print("[DSPortraitColumn] drop on PC %d" % btn.Value)
	InventoryCommon.OnDropItemToPC(btn.Value)
	KeyFocus()


def _KeySink(win):
	DSUIMix.KeySink(win, KEY_SINK)


def KeyFocus(*args):
	"""Give the key focus back to the column's and the tab's key sinks: a click focuses the clicked button."""
	DSUIMix.KeyFocus("PORTWIN", KEY_SINK)
	DSUIMix.KeyFocus(TAB_ALIAS, KEY_SINK)


def _Leave(*args):
	GemRB.GameControlLocateActor(-1)
	KeyFocus()   # after a shift or ctrl click too


def _Slot(win, i, pitch):
	pc = i + 1
	x = (COL_W - DSUIMix.RIM - FRAME_W) // 2 + DSUIMix.RIM // 2
	y = TOP + i * pitch
	btn = win.CreateButton(i, x, y, FRAME_W, FRAME_H)
	btn.SetFlags(IE_GUI_BUTTON_PICTURE, OP_SET)
	btn.SetVarAssoc("portrait", pc)
	btn.OnPress(Select)
	btn.OnRightPress(Select)
	btn.OnShiftPress(GUICommonWindows.PortraitButtonOnShiftPress)
	btn.SetAction(GUICommonWindows.PortraitButtonOnShiftPress, IE_ACT_MOUSE_PRESS, GEM_MB_ACTION, GEM_MOD_CTRL, 1)
	btn.OnDoublePress(OpenInventory)
	btn.SetAction(DropItem, IE_ACT_DRAG_DROP_DST)
	btn.SetAction(lambda b: GemRB.GameControlLocateActor(b.Value), IE_ACT_MOUSE_ENTER)
	btn.SetAction(_Leave, IE_ACT_MOUSE_LEAVE)
	btn.SetHotKey(chr(ord('0') + pc), 0, True)
	# the frame on top of the face, on its own button that ignores events: as the portrait button's background
	# its transparent opening made View::HitTest miss the button, so clicks on the face went to the window
	rim = win.CreateButton(FRAME_BASE + pc, x, y, FRAME_W, FRAME_H)
	rim.SetFlags(IE_GUI_VIEW_IGNORE_EVENTS, OP_OR)   # not NO_IMAGE: Button::DrawSelf skips borders then
	rim.SetBackground(DSUIMix.PORTRAIT_FRAME)
	for k in SEL_RIMS:   # a 2 px gold rim on the frame's edge
		rim.SetBorder(k, GOLD, 0, 0, rim.GetInsetFrame(k, k, k, k))
	label = win.CreateLabel(LABEL_BASE + pc, 4, y + FRAME_H, LINE_W, LINE_H, "NORMAL", "",
	                        IE_FONT_ALIGN_CENTER | IE_FONT_ALIGN_MIDDLE | IE_FONT_SINGLE_LINE)
	label.SetFlags(IE_GUI_VIEW_IGNORE_EVENTS, OP_OR)
	# the level-up mark, in the free strip left of the frame's top: a label over the face or the frame is
	# never drawn (tried: any size, text or colour, even after the window moved)
	mark = win.CreateLabel(LEVEL_BASE + pc, 2, y + 2, max(LEVEL_W, x - 2), LEVEL_H, "NORMAL", LEVEL_MARK,
	                       IE_FONT_ALIGN_CENTER | IE_FONT_ALIGN_MIDDLE | IE_FONT_SINGLE_LINE)
	mark.SetFlags(IE_GUI_VIEW_IGNORE_EVENTS, OP_OR)
	mark.SetVisible(False)


def Open():
	"""Create the column (once) at the right edge, above the bottom panel; -> the window."""
	win = GemRB.GetView("PORTWIN")
	if win:
		return win
	sw, sh = GemRB.GetSystemVariable(SV_WIDTH), GemRB.GetSystemVariable(SV_HEIGHT)
	h = sh - BOTTOM
	global FRAME_W, FRAME_H
	FRAME_W, FRAME_H = DSUIMix.PortraitFrameSize()
	n = Slots()
	slot = FRAME_H + LINE_H
	gap = min(GAP, (h - DSUIMix.RIM - TOP - n * slot) // max(1, n - 1))
	if gap < 0:
		print("[DSPortraitColumn] %d slots need %d px, the column has %d" % (n, TOP + n * slot, h - DSUIMix.RIM))
	win = GemRB.CreateView(WIN_ID, 255, {'x': sw - COL_W, 'y': 0, 'w': COL_W, 'h': h})
	win.AddAlias("PORTWIN")
	win.AddAlias("HIDE_CUT", 2)
	# the engine disables the NOT_DLG windows while a dialog is open (DialogHandler, ToggleViewsEnabled), as
	# stock MessageWindow does with its portrait window (index 2; the demo's MessageWindow sets none): the slots'
	# 1-6 hotkeys are global and EventMgr runs hotkeys before the reply list's key monitor, so in a dialog a digit
	# up to the party size selected that PC instead of choosing the reply (task dialog-number-keys-unreliable)
	win.AddAlias("NOT_DLG", 2)
	DSUIMix.Frame(win)
	for i in range(n):
		_Slot(win, i, slot + gap)
	# the column is the front window, so WindowManager::GetFocusWindow sends it every key; only GameControl
	# resolves keymap.2da keys (R = Toggle Always Run, walk_jog_toggle), so pass the keys the column does not
	# handle on to it (Window::OnKeyPress -> event proxy), as the stock Container window does
	_ToggleButton(win, COL_W - TAB, HIDE_BTN, False)   # after Frame: on top of its right rim
	win.SetEventProxy(GUICommon.GameControl)
	_KeySink(win)   # and the key releases too
	_Tab(sw)
	_Place(win)
	win.Focus()
	Update()
	return win


def _ToggleButton(win, x, cid, show):
	btn = win.CreateButton(cid, x, 0, TAB, TAB)
	btn.SetFlags(IE_GUI_BUTTON_NO_IMAGE, OP_OR)
	btn.SetText("<" if show else ">")
	btn.SetTooltip("Show portraits (V)" if show else "Hide portraits (V)")
	btn.OnPress(Toggle)
	return btn


def _Tab(sw):
	"""The show tab: a TAB x TAB window at the screen's top-right corner while the column is hidden (24 px of
	the area, less than the 64 px the view scrolls past the edge), off screen while it is shown. It cannot
	stay over the column's rim: a click on a portrait raises the column's window over it."""
	tab = GemRB.CreateView(TAB_ID, 255, {'x': sw, 'y': 0, 'w': TAB, 'h': TAB})
	tab.AddAlias(TAB_ALIAS)
	tab.AddAlias("HIDE_CUT", 5)
	tab.SetFlags(WF_BORDERLESS, OP_OR)
	bg = DSUIMix.Background(TAB, TAB)
	if bg:
		tab.SetBackground(bg)
	_ToggleButton(tab, 0, SHOW_BTN, True)
	tab.SetEventProxy(GUICommon.GameControl)   # in front, it may get the keys: pass keymap keys on
	_KeySink(tab)
	return tab


def _Move(win, x):
	f = win.GetFrame()
	win.SetFrame({'x': x, 'y': f['y'], 'w': f['w'], 'h': f['h']})


def _Place(win):
	"""Column on screen and tab off it, or (Hidden) the column off screen, right of its edge, and the tab in the
	corner. Off screen rather than invisible: HIDE_CUT (cutscenes) makes its windows visible again afterwards,
	and the column's portrait hotkeys 1-6 keep working."""
	sw = GemRB.GetSystemVariable(SV_WIDTH)
	_Move(win, sw if Hidden else sw - COL_W)
	tab = GemRB.GetView(TAB_ALIAS)
	if tab:
		_Move(tab, sw - TAB if Hidden else sw)
		if Hidden:
			tab.Focus()   # in front of anything in the corner
	if not Hidden:
		win.Focus()


def Toggle(*args):
	"""V key (keymap.2da Toggle_Portrait_Column), the column's hide button or the tab: hide or show the column."""
	global Hidden
	win = GemRB.GetView("PORTWIN")
	if not win:
		return
	Hidden = not Hidden
	import DSActionBar
	GemRB.SetTimer(DSActionBar._close_abilities, 1, 0)   # the chooser sits left of the shown column only
	_Place(win)
	KeyFocus()
	print("[DSPortraitColumn] %s" % ("hidden" if Hidden else "shown"))


def Update():
	"""Faces, HP lines, blood overlays and selection rims of every slot (PortraitWindow.UpdatePortraitWindow)."""
	win = GemRB.GetView("PORTWIN")
	if not win:
		return
	party = GemRB.GetPartySize()
	for i in range(Slots()):
		pc = i + 1
		btn, label, rim = win.GetControl(i), win.GetControl(LABEL_BASE + pc), win.GetControl(FRAME_BASE + pc)
		if btn is None:
			continue
		shown = pc <= party
		btn.SetVisible(shown)
		label.SetVisible(shown)
		rim.SetVisible(shown)
		if not shown:
			mark = win.GetControl(LEVEL_BASE + pc)
			if mark:
				mark.SetVisible(False)
			continue
		btn.SetPicture(Face(pc), "NOPORTSM")
		hp, hp_max = GemRB.GetPlayerStat(pc, IE_HITPOINTS), GemRB.GetPlayerStat(pc, IE_MAXHITPOINTS)
		status = Status(pc)
		if status == "Dead":
			btn.SetOverlay(0, DEAD, DEAD)
		else:
			ratio = max(0.0, min(1.0, hp / float(hp_max))) if hp_max > 0 else 0.0
			btn.SetOverlay(ratio, BLOOD_DARK, BLOOD)
		line = HPLine(hp, hp_max, status)
		label.SetText(line)
		label.SetColor(YELLOW if status == "Okay" else GREY)
		can_level = status != "Dead" and DSLevelUp.CanLevelUp(pc)
		mark = win.GetControl(LEVEL_BASE + pc)
		if mark:
			mark.SetColor(GOLD)   # after the text: a colour set before it is lost (the HP line's order too)
			mark.SetVisible(can_level)
		btn.SetTooltip(GemRB.GetPlayerName(pc, 1) + "\n" + line + ("\nCan level up" if can_level else ""))
		for k in SEL_RIMS:
			rim.EnableBorder(k, GemRB.GameIsPCSelected(pc))


def Install():
	"""DSUIMix.Install (Game.EnterGame): open the column and route the engine's portrait refresh to Update."""
	import PortraitWindow
	PortraitWindow.UpdatePortraitWindow = Update
	Open()
	print("[DSPortraitColumn] %d slots, party of %d" % (Slots(), GemRB.GetPartySize()))
