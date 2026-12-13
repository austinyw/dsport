# Dark Sun port: the character record window of the UI mix (task ui-record-window).
#
# Mockup A, BG2 columns (.okf/ideas/ui-mix.md): a centred DS stone window (DSUIMix.Frame) with the PC's DS1
# stats, in two columns:
#   left   name; race, classes and levels, alignment, XP, HP, AC, THAC0; the six abilities; the five saves
#   right  weapon proficiencies (stars), thief skills (thief classes only), PSPs and the known psionic powers
# and three buttons: Previous and Next PC (they select that PC, as BG2's record follows the selection) and
# Close (also Escape), plus Level Up while the PC can level (DSLevelUp). The demo pack has no GUIREC, so the window is built at runtime, not from a CHU.
#
#   Open(pc=None)   open (or refresh) the record on `pc` (default: the first selected PC); -> the window
#   Toggle()        open, or close when open (the menu button's action; GUICommonWindows.OpenRecordsWindow)
#   Lines(pc)       -> {section: text} the window shows for `pc` (scenarios check these against the CRE)
#
# Values are the modified stats (what the game uses): a pregen without effects shows its CRE's numbers, a
# gladiator's proficiencies include the CLABGLAD star. PSPs come from DSPsionics (DS1's pool, not a CRE field).
import GemRB
import GUICommon
import DSUIMix
from GUIDefines import *
from ie_stats import (IE_HITPOINTS, IE_MAXHITPOINTS, IE_ARMORCLASS, IE_TOHIT, IE_XP, IE_RACE, IE_CLASS,
                      IE_ALIGNMENT, IE_LEVEL, IE_LEVEL2, IE_LEVEL3, IE_STR, IE_STREXTRA, IE_DEX, IE_CON, IE_INT,
                      IE_WIS, IE_CHR, IE_SAVEVSDEATH, IE_SAVEVSWANDS, IE_SAVEVSPOLY, IE_SAVEVSBREATH, IE_SAVEVSSPELL,
                      IE_MC_FLAGS, MC_WAS_ANY_CLASS)

WIN_ID = DSUIMix.WINDOW_IDS["WIN_REC"]
W, H = 960, 640          # the window; smaller screens get it clamped
PAD = 40                 # left margin of the columns
COL_W = 420
TOP = 64
LINE = 22                # NORMAL font line pitch, with room
BTN_W, BTN_H = 130, 40
GOLD = {'r': 255, 'g': 204, 'b': 0, 'a': 255}
YELLOW = {'r': 255, 'g': 230, 'b': 40}
# label control ids (sections) and their places: (id, column, top, lines)
NAME_ID = 1
SECTIONS = (("summary", 10, 0, TOP, 8), ("abilities", 11, 0, TOP + 9 * LINE, 7), ("saves", 12, 0, TOP + 17 * LINE, 6),
            ("profs", 13, 1, TOP, 5), ("skills", 14, 1, TOP + 6 * LINE, 6), ("psionics", 15, 1, TOP + 12 * LINE, 10))
# the psionics label ends above the buttons (H - RIM - BTN_H - 14) and holds a DS2 psionicist's 18 powers (task
# ui-record-window-ds2: Ar'Anda's wrap to six lines); a gladiator's twelve proficiencies take four lines
PREV_ID, NEXT_ID, CLOSE_ID, LEVELUP_ID = 20, 21, 22, 23
ABILITIES = (("Strength", IE_STR), ("Dexterity", IE_DEX), ("Constitution", IE_CON), ("Intelligence", IE_INT),
             ("Wisdom", IE_WIS), ("Charisma", IE_CHR))
# 2e save names, in the CRE's order
SAVES = (("Paralysis, Poison, Death", IE_SAVEVSDEATH), ("Rod, Staff, Wand", IE_SAVEVSWANDS),
         ("Petrification, Polymorph", IE_SAVEVSPOLY), ("Breath Weapon", IE_SAVEVSBREATH), ("Spell", IE_SAVEVSSPELL))

_pc = 1


def _row_by_int(table, col, value):
	for i in range(table.GetRowCount()):
		if table.GetValue(i, table.GetColumnIndex(col), GTV_INT) == value:
			return i
	return None


def _name(table, row, col="NAME_REF"):
	if row is None:
		return "?"
	return GemRB.GetString(table.GetValue(row, table.GetColumnIndex(col), GTV_INT))


def ClassRow(pc):
	"""-> the classes.2da row name of the PC's class (e.g. CLERIC_THIEF), or ''."""
	C = GemRB.LoadTable("classes")
	i = _row_by_int(C, "ID", GemRB.GetPlayerStat(pc, IE_CLASS))
	return C.GetRowName(i) if i is not None else ""


def Classes(pc):
	"""-> [(class name, level)], in the class row's order (IE_LEVEL, IE_LEVEL2, IE_LEVEL3, as chargen sets
	them), except that a dual's old class (MC_WAS_* in IE_MC_FLAGS) comes last: DS1 lists the new class first
	(capture 016, Cermak "Preserver/Gladiator 1/3"; task ds1-dual-class-name-order). A kit (the gladiator) names
	its class, also as a dual's old class (Cermak: Fighter -> Gladiator). A pregen multi-class takes DS1's stored
	order instead (PregenOrder; Cilla "Preserver/Druid/Thief", captures 014/015, task ds1-multi-class-name-order)."""
	C = GemRB.LoadTable("classes")
	row = ClassRow(pc)
	levels = [GemRB.GetPlayerStat(pc, s) for s in (IE_LEVEL, IE_LEVEL2, IE_LEVEL3)]
	members = row.split("_") if row and C.GetValue(row, "MULTI", GTV_INT) else [row]
	was = GemRB.GetPlayerStat(pc, IE_MC_FLAGS) & MC_WAS_ANY_CLASS
	kit = GUICommon.GetKitIndex(pc)
	K = GemRB.LoadTable("kitlist") if kit else None
	krow = K.GetRowName(kit) if K else None
	out, old = [], []
	for k, m in enumerate(members):
		ref = C.GetValue(m, "NAME_REF", GTV_INT) if m else 0
		if K and m and C.GetValue(m, "ID", GTV_INT) == K.GetValue(krow, "CLASS", GTV_INT):
			ref = K.GetValue(krow, "MIXED", GTV_INT)
		entry = (GemRB.GetString(ref) if m else "?", levels[k] if k < 3 else 0)
		(old if was and m and C.GetValue(m, "MC_WAS_ID", GTV_INT) == was else out).append(entry)
	order = PregenOrder(pc)
	if not was and order and sorted(order) == list(range(len(out))):
		out = [out[i] for i in order]
	return out + old


def PregenOrder(pc):
	"""-> a pregen multi-class's level-stat indexes in DS1's class order (dspregen.2da ORDER, tools/pregens.py
	class_order: DS1's record screen lists the class slots as stored, and the row order differs from it), or None.
	A pregen's script name is its CRE (DSPGpm), which its save keeps."""
	cre = GemRB.GetPlayerName(pc, 2).upper()
	if not cre.startswith("DSPG"):
		return None
	T = GemRB.LoadTable("dspregen")
	col = T.GetColumnIndex("ORDER")
	for r in range(T.GetRowCount()):
		if T.GetValue(r, 1, GTV_STR).upper() == cre:
			v = T.GetValue(r, col, GTV_STR)
			return [int(c) for c in v] if v.isdigit() else None
	return None


def Lines(pc):
	"""-> {section: text} of the record for party member `pc`."""
	R, A = GemRB.LoadTable("races"), GemRB.LoadTable("aligns")
	st = lambda s: GemRB.GetPlayerStat(pc, s)
	out = {}
	out["name"] = GemRB.GetPlayerName(pc, 1)
	align = _row_by_int(A, "VALUE", st(IE_ALIGNMENT))
	out["summary"] = "\n".join((
		"Race: " + _name(R, _row_by_int(R, "ID", st(IE_RACE))),
		"Class: " + " / ".join("%s %d" % c for c in Classes(pc)),
		"Alignment: " + _name(A, align),
		"Experience: %d" % st(IE_XP),
		"Hit Points: %d/%d" % (st(IE_HITPOINTS), st(IE_MAXHITPOINTS)),
		"Armor Class: %d" % st(IE_ARMORCLASS),
		"THAC0: %d" % st(IE_TOHIT)))
	ab = []
	for name, s in ABILITIES:
		v = "%d" % st(s)
		if s == IE_STR and st(s) == 18 and st(IE_STREXTRA) > 0:
			v += "/%02d" % (st(IE_STREXTRA) % 100)
		ab.append("%s: %s" % (name, v))
	out["abilities"] = "ABILITIES\n" + "\n".join(ab)
	out["saves"] = "SAVING THROWS\n" + "\n".join("%s: %d" % (n, st(s)) for n, s in SAVES)
	P = GemRB.LoadTable("weapprof")
	profs = []
	for i in range(P.GetRowCount()):
		stars = st(P.GetValue(i, P.GetColumnIndex("ID"), GTV_INT)) & 7
		if stars:
			profs.append("%s %s" % (_name(P, i), "+" * stars))
	out["profs"] = "PROFICIENCIES\n" + (", ".join(profs) if profs else "none")
	row = ClassRow(pc)
	if "THIEF" in row.split("_"):
		S = GemRB.LoadTable("skills")
		sk = ["%s: %d%%" % (_name(S, i, "CAP_REF"), st(S.GetValue(i, S.GetColumnIndex("ID"), GTV_INT)))
		      for i in range(2, S.GetRowCount())]
		out["skills"] = "THIEF SKILLS\n" + "\n".join(sk)
	else:
		out["skills"] = "THIEF SKILLS\nnone"
	import DSPsionics
	cur, mx = DSPsionics.GetPSP(pc)
	powers = [GemRB.GetString(GemRB.GetSpell(spl)["SpellName"]) for spl in DSPsionics._known_powers(pc)]
	out["psionics"] = "PSIONICS\nPSPs: %d/%d\n%s" % (cur, mx, ", ".join(powers) if powers else "no powers")
	return out


def _button(win, cid, x, y, text, action):
	btn = win.CreateButton(cid, x, y, BTN_W, BTN_H)
	btn.SetText(text)   # no IE_GUI_BUTTON_NO_IMAGE: Button::DrawSelf skips the borders then
	btn.SetBorder(0, GOLD, 0, 0, btn.GetInsetFrame(0, 0, 0, 0))
	btn.SetBorder(1, GOLD, 0, 0, btn.GetInsetFrame(1, 1, 1, 1))
	btn.EnableBorder(0, True)
	btn.EnableBorder(1, True)
	btn.OnPress(action)
	return btn


def _step(d):
	n = GemRB.GetPartySize()
	if n < 1:
		return
	pc = (_pc - 1 + d) % n + 1
	GemRB.GameSelectPC(pc, True, SELECT_REPLACE)
	print("[DSRecord] step %+d to PC %d" % (d, pc))
	Open(pc)


def _level_up():
	import DSLevelUp
	DSLevelUp.Open(_pc)


def Close():
	win = GemRB.GetView("WIN_REC")
	if win:
		win.Close()
		print("[DSRecord] closed")


def _create():
	sw, sh = GemRB.GetSystemVariable(SV_WIDTH), GemRB.GetSystemVariable(SV_HEIGHT)
	w, h = min(W, sw), min(H, sh)
	win = GemRB.CreateView(WIN_ID, 255, {'x': (sw - w) // 2, 'y': (sh - h) // 2, 'w': w, 'h': h})
	win.AddAlias("WIN_REC")
	DSUIMix.Frame(win)
	inner = w - DSUIMix.RIM
	col_x = (PAD, inner // 2 + 10)
	cw = min(COL_W, inner // 2 - PAD)
	name = win.CreateLabel(NAME_ID, PAD, 20, inner - 2 * PAD, 34, "NORMAL", "",
	                       IE_FONT_ALIGN_CENTER | IE_FONT_ALIGN_MIDDLE | IE_FONT_SINGLE_LINE)
	name.SetColor(YELLOW)
	for _, cid, col, top, lines in SECTIONS:
		lab = win.CreateLabel(cid, col_x[col], top, cw, lines * LINE, "NORMAL", "",
		                      IE_FONT_ALIGN_LEFT | IE_FONT_ALIGN_TOP)
		lab.SetFlags(IE_GUI_VIEW_IGNORE_EVENTS, OP_OR)
	by = h - DSUIMix.RIM - BTN_H - 14
	_button(win, PREV_ID, PAD, by, "Previous", lambda: _step(-1))
	_button(win, NEXT_ID, PAD + BTN_W + 16, by, "Next", lambda: _step(1))
	close = _button(win, CLOSE_ID, inner - PAD - BTN_W, by, "Close", Close)
	# Level Up (task rules-level-up-all-classes): shown while the PC's XP reaches a new level, as BG2's record
	_button(win, LEVELUP_ID, inner - PAD - 2 * BTN_W - 16, by, "Level Up", _level_up)
	close.MakeEscape()
	# in front it gets the keys: pass the keymap's on (C closes it, task ui-hotkeys)
	import GUICommon
	win.SetEventProxy(GUICommon.GameControl)
	return win


def Open(pc=None):
	"""Open the record on party member `pc` (default: the first selected PC, else 1), or refresh it."""
	global _pc
	if pc is None:
		pc = GemRB.GameGetFirstSelectedPC() or 1
	_pc = pc
	win = GemRB.GetView("WIN_REC") or _create()
	text = Lines(pc)
	win.GetControl(NAME_ID).SetText(text["name"])
	for key, cid, _, _, _ in SECTIONS:
		win.GetControl(cid).SetText(text[key])
	import DSLevelUp
	win.GetControl(LEVELUP_ID).SetVisible(DSLevelUp.CanLevelUp(pc))
	win.Focus()
	print("[DSRecord] record of PC %d (%s)" % (pc, text["name"]))
	return win


def Toggle():
	if GemRB.GetView("WIN_REC"):
		Close()
	else:
		Open()


def Install():
	"""DSUIMix.Install (Game.EnterGame): GUICommonWindows.OpenRecordsWindow opens this window (the menu
	buttons, ui-menu-buttons, call it)."""
	import GUICommonWindows
	GUICommonWindows.OpenRecordsWindow = Toggle
	print("[DSRecord] installed")
