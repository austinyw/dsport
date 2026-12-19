# Dark Sun port: option-box labels that fit on one line (task ds-menu-option-text-fit).
#
# GemRB's Button centres its text in the control and, for a one-line label, first trims 5 px off every
# side (Button::DrawLabel, ExpandAllSides(-5)); a label wider than that wraps, and the second line falls
# outside the 32 px box. And the box people see is not the control: BTNHOR (the demo's 279x50 button) has
# a curl on each side of its plank, so a label centred on the control sits left of the plank's centre
# (12 px on a 160 px button) and a long one runs onto the curls. SetLabel instead places the label on the
# plank: it measures the text (GemRB's Python API cannot, so WIDTHS holds DSFONT's glyph advances:
# tools/fonts.py, FONT 100 at SCALE 2, identical in DS1 and DS2, glyphs drawn with no extra spacing) and
# left-aligns it at an anchor offset that centres it (Button::DrawLabel's IE_GUI_BUTTON_ANCHOR branch:
# the label rect starts Anchor.x into the control, no 5 px trim). Selection is gold text, not the "> "
# prefix that made long labels overflow.
import GemRB
from GUIDefines import IE_GUI_BUTTON_ALIGN_LEFT, IE_GUI_BUTTON_ALIGN_ANCHOR, OP_OR

# DSFONT.bam frame width of characters 0-127 (cycle c = character c+1); 1 = no glyph
WIDTHS = (b'\x00' + b'\x01' * 31
	+ b'\x08\x08\x0c\x0c\x0e\x0c\x0c\x0c\x0c\x0c\x08\x08\x08\x0c\x08\x0c'   # space ! " # $ % & ' ( ) * + , - . /
	+ b'\x0c\x0c\x0c\x0c\x0c\x0c\x0c\x0c\x0c\x0c\x08\x08\x0c\x0c\x0c\x0a'   # 0-9 : ; < = > ?
	+ b'\x0c\x0c\x0c\x0c\x0c\x0c\x0c\x0c\x0c\x08\x0c\x0c\x0c\x0c\x0c\x0c'   # @ A-O
	+ b'\x0c\x0c\x0c\x0c\x0c\x0c\x0c\x0c\x0c\x0c\x0c\x0c\x0c\x0c\x0e\x0c'   # P-Z [ \ ] ^ _
	+ b'\x0c\x0c\x0c\x0c\x0c\x0c\x0a\x0c\x0a\x04\x08\x0a\x04\x0c\x0a\x0c'   # ` a-o
	+ b'\x0c\x0c\x0a\x0a\x0a\x0a\x0c\x0c\x0c\x0c\x0c\x0c\x0e\x0c\x0c\x0c')  # p-z { | } ~ DEL
WIDE = 12          # characters past 127 (CP437 accents; the games' own text is 7-bit)
MARGIN = 5         # Button::DrawLabel trims this off each side of a one-line centred label
# x range of BTNHOR's plank in its art (opaque full height from x 25; the right curl starts at 254). A
# control narrower than 254 crops the plank at its right edge
BTNHOR_FACE = (25, 254)
PAD = 3            # clear space kept between a label and the plank's ends

GOLD = {'r': 255, 'g': 204, 'b': 0, 'a': 255}    # DSPortraitColumn.GOLD, DSJournal's open tab
WHITE = {'r': 255, 'g': 255, 'b': 255, 'a': 255}  # GemRB's Button default text colour

# Shortenings tried in order on a label too wide for its box (multi-class names; the CHU buttons capitalise
# their text, GemRB's UPPER_BUTTON_TEXT, and a capital is 12 px); the full name stays in the picker's heading
ABBREV = (
	("Psionicist", "Psion"),
	("Preserver", "Pres."),
	("Fighter", "Ftr."),
	("Cleric", "Clr."),
	("Ranger", "Rgr."),
	("Druid", "Drd."),
	("Invisibility", "Invis."),   # psionic power Superior Invisibility
)

# label -> text shown, for every label that had to be shortened (read by the menu_label_fit scenario)
SHORTENED = {}


def Width(text):
	return sum(WIDTHS[o] if o < 128 else WIDE for o in (ord(ch) for ch in text))


def Face(btn, face=BTNHOR_FACE):
	"""(x, width) of the plank of btn, in control coordinates; face None: the whole control."""
	w = btn.GetFrame()["w"]
	if not face:
		return 0, w
	return face[0], min(face[1], w) - face[0]


def Room(btn, face=BTNHOR_FACE):
	"""Pixels a one-line label may take in btn (on its plank, or on the control less GemRB's margins)."""
	if not face:
		return btn.GetFrame()["w"] - 2 * MARGIN
	return Face(btn, face)[1] - 2 * PAD


def _Shown(btn, text):
	"""text as btn draws it (a CHU button capitalises it)."""
	btn.SetText(text)
	return btn.QueryText() or ""


def Fit(btn, text, face=BTNHOR_FACE):
	"""text, shortened by ABBREV and as a last resort cut with "..", so btn draws it on one line."""
	room = Room(btn, face)
	if Width(_Shown(btn, text)) <= room:
		return text
	short = text
	for full, abbr in ABBREV:
		short = short.replace(full, abbr)
		if Width(_Shown(btn, short)) <= room:
			return short
	while short and Width(_Shown(btn, short + "..")) > room:
		short = short[:-1]
	return short + ".."


def _Key(btn):
	"""btn's window and control ID."""
	win = btn.Window
	return (getattr(win, "SCRIPT_GROUP", None), getattr(win, "ID", None), btn.ControlID)


# (window, control ID) -> {"anchor": x, "color": GOLD/WHITE} of each label SetLabel placed (GemRB's Python
# API cannot read a button's anchor or colour back; LabelCentre and the label sweep read them here)
PLACED = {}


def SetLabel(btn, text, selected=False, face=BTNHOR_FACE):
	"""Set btn's label on one line (shortened if needed), centred on its plank (face None: on the
	control); selected labels are gold."""
	shown = Fit(btn, text, face)
	if shown != text:
		SHORTENED[text] = shown
	btn.SetText(shown)
	x, w = Face(btn, face)
	anchor = x + max(0, (w - Width(btn.QueryText() or "")) // 2)
	btn.SetFlags(IE_GUI_BUTTON_ALIGN_LEFT | IE_GUI_BUTTON_ALIGN_ANCHOR, OP_OR)
	btn.SetAnchor(anchor, 0)
	color = GOLD if selected else WHITE
	btn.SetColor(color)
	PLACED[_Key(btn)] = {"anchor": anchor, "color": color}
	return shown


def Placed(btn):
	"""What SetLabel recorded for btn, or None."""
	return PLACED.get(_Key(btn))


def LabelCentre(btn):
	"""x of the centre of btn's one-line label in control coordinates, as Button::DrawLabel places it: from
	the anchor if the button has IE_GUI_BUTTON_ALIGN_ANCHOR (a window loaded anew has not), else centred on
	the control."""
	rec = Placed(btn)
	if btn.Flags & IE_GUI_BUTTON_ALIGN_ANCHOR and rec:
		return rec["anchor"] + Width(btn.QueryText() or "") / 2.0
	return btn.GetFrame()["w"] / 2.0


def Offcentre(win, ids=range(200), face=BTNHOR_FACE, tolerance=2):
	"""[(control ID, text, label centre, plank centre)] for each visible text button of win whose label's
	centre is more than tolerance px from its plank's (face None: the control's) centre."""
	from GUIClasses import GButton
	from GUIDefines import IE_GUI_VIEW_INVISIBLE
	out = []
	for cid in ids:
		c = win.GetControl(cid)
		if not c or not isinstance(c, GButton) or c.Flags & IE_GUI_VIEW_INVISIBLE or not c.QueryText():
			continue
		x, w = Face(c, face)
		got, want = LabelCentre(c), x + w / 2.0
		if abs(got - want) > tolerance:
			out.append((cid, c.QueryText(), got, want))
	return out


def Misfits(win, ids=range(200), face=BTNHOR_FACE):
	"""[(control ID, text, width, room)] for each visible button of win whose label would not fit on one
	line on its plank (face None: in the control; checked by the menu_label_fit scenarios over every menu
	and chargen window)."""
	from GUIClasses import GButton
	from GUIDefines import IE_GUI_VIEW_INVISIBLE
	out = []
	for cid in ids:
		c = win.GetControl(cid)
		if not c or not isinstance(c, GButton) or c.Flags & IE_GUI_VIEW_INVISIBLE:
			continue
		text = c.QueryText() or ""
		if text and ("\n" in text or Width(text) > Room(c, face)):
			out.append((cid, text, Width(text), Room(c, face)))
	return out
