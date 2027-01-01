# Dark Sun port: the spellbook window of the UI mix (task ui-spellbook-windows).
#
# Mockup A, BG2 columns (.okf/ideas/ui-mix.md): BG2's memorisation (kept by the user, 2026-12-06,
# ds-spell-known-casts) in one DS stone window with two books, Preserver (wizard) and Priest (cleric, druid,
# ranger). For the selected PC and one spell level at a time:
#   top row      the memorised copies (DS icons, the empty slot box for a free slot, one per slot the PC has at that level); a copy not yet
#                ready (memorised since the last rest) shows its icon's dimmed frame; click = unmemorise it, right click = info
#   bottom grid  the known spells; click = memorise into a free slot, right click = info
#   1-9          the spell level; Preserver / Priest switch the book; Done (or Esc) closes
# Memorising puts in a copy that is ready after the next rest (GemRB's MemorizeSpell, as BG2).
#
# The window has the alias WIN_SPELLBOOK. Install puts this module into sys.modules as GUIMG and GUIPR, so
# whatever opens BG2's mage or priest book (OpenMageWindow, OpenPriestWindow, the generic action bar's spell
# button) gets this window: the generic GUIMG/GUIPR need BG2's CHU windows, which the port has not.
# While it is open, clicking a portrait switches the PC (GUICommonWindows' selection change handler).
import sys
import GemRB
import GUICommonWindows
import DSUIMix
from GUIDefines import *
from GUIDefines import IE_SPELL_TYPE_PRIEST, IE_SPELL_TYPE_WIZARD

WIN_W, WIN_H = 700, 650
MARGIN = 28
SLOT_W = 68                           # a DSI icon (uimixui): frames up 0, pressed 1, selected 2, disabled 3
EMPTY_ICON = 11100                    # DS1's empty slot box (the frame of the action icons)
SPELL_ICON = 21000 - 1                # spell SPIN id n has ICON 21000 + n - 1 in DS1 and DS2 (ds1-default-party-powers-spells, ds2-spellbook-icons)
BTN, BTN_W, BTN_H = "DSSTBTN", 117, 25   # storeui.BTN: frames up 0, pressed 1, disabled 2
LEVEL_W = 38                          # a level button (DSSTBTN narrowed)
COLS = 9                              # slots per row
SLOT_PITCH = 70
MEM_ROWS, KNOWN_ROWS = 2, 3
MEM_BASE, KNOWN_BASE, LEVEL_BASE = 100, 200, 300   # control ids: + index
BTN_DONE, BTN_WIZARD, BTN_PRIEST = 1, 2, 3
LBL_TITLE, LBL_MEM, LBL_KNOWN, LBL_INFO = 10, 11, 12, 13
BOOKS = ((IE_SPELL_TYPE_WIZARD, "Preserver"), (IE_SPELL_TYPE_PRIEST, "Priest"))
LEVELS = 9
TITLE = {'r': 231, 'g': 235, 'b': 24}     # storeui.TITLE, DS yellow
TEXT = {'r': 255, 'g': 166, 'b': 0}       # storeui.TEXT, DS orange
ALIAS = "WIN_SPELLBOOK"

S = {"type": IE_SPELL_TYPE_WIZARD, "level": 0, "info": ""}


def PC():
	return GemRB.GameGetSelectedPCSingle() or GemRB.GameGetFirstSelectedPC() or 1


def ClassSlots(pc):
	"""-> {(type, level): n}: the base spell slots of the PC's classes and levels (clskills.2da MAGESPELL /
	CLERICSPELL / DRUIDSPELL -> MXSPL*.2da, rows by class level); per level the largest count of its classes."""
	import GUICommon
	from ie_stats import ISMAGE, ISCLERIC, ISDRUID, ISRANGER
	row = GUICommon.GetClassRowName(pc)
	clskills = GemRB.LoadTable("clskills")
	want = {}
	for spelltype, col, isclass in ((IE_SPELL_TYPE_WIZARD, "MAGESPELL", ISMAGE),
	                                (IE_SPELL_TYPE_PRIEST, "CLERICSPELL", ISCLERIC),
	                                (IE_SPELL_TYPE_PRIEST, "CLERICSPELL", ISRANGER),
	                                (IE_SPELL_TYPE_PRIEST, "DRUIDSPELL", ISDRUID)):
		table = clskills.GetValue(row, col, GTV_STR) if row else "*"
		level = GemRB.GetPlayerLevel(pc, isclass)
		if not table or table == "*" or level < 1:
			continue
		mx = GemRB.LoadTable(table)
		if not mx:
			continue
		r = min(level, mx.GetRowCount())
		for i in range(min(LEVELS, mx.GetColumnCount())):
			n = mx.GetValue(str(r), str(i + 1), GTV_INT)
			want[(spelltype, i)] = max(want.get((spelltype, i), 0), n)
	return want


def SetupSlots(pc):
	"""Give the PC the base spell slots of ClassSlots, as BG2's chargen and level-up do from their GUIScripts:
	neither DS chargen, the pregens nor a level-up set any, so a preserver had no wizard slot. A count already
	higher (scripted) is kept. -> {(type, level): n} of the counts it raised."""
	raised = {}
	for (spelltype, i), n in ClassSlots(pc).items():
		if n > GemRB.GetMemorizableSpellsCount(pc, spelltype, i, 0):
			GemRB.SetMemorizableSpellsCount(pc, n, spelltype, i)
			raised[(spelltype, i)] = n
	return raised


# DS2 CHARSAVE.GFF class bytes at +27..29 -> dselem.2da by saved script name.
import DSSlots
ELEMENTS = {1: "Air", 2: "Earth", 4: "Fire", 8: "Water"}
_ELEMENT_VAR = "DSPEL%d"
DSSlots.Register(lambda pc: [_ELEMENT_VAR % pc])


def PriestElement(pc):
	"""Saved choice (including earlier Training), or the shipped affiliation."""
	from ie_restype import RES_2DA
	if not GemRB.HasResource("dselem", RES_2DA):
		return 0
	bit = GemRB.GetGameVar(_ELEMENT_VAR % pc)
	if bit in ELEMENTS:
		return bit
	tab = GemRB.LoadTable("dselem")
	row = tab.GetRowIndex(GemRB.GetPlayerName(pc, 2).upper())
	return tab.GetValue(row, 0, GTV_INT) if row is not None and row >= 0 else 0


def ChooseElements():
	"""Last step of new party creation, also for imported parties and older saves."""
	from ie_restype import RES_2DA
	if not GemRB.HasResource("dselem", RES_2DA):
		return
	import DSLevelUp, DSRecord
	def initialize(pc, bit):
		# Save even a ranger's choice before the first slot opens. Treat every
		# current page as newly opened, keeping known spells on import/reload.
		GemRB.SetGlobal(_ELEMENT_VAR % pc, "GLOBAL", bit)
		members = DSLevelUp.Members(pc)
		pages = PriestPages(pc, [dict(m, level=0) for m in members], [m["level"] for m in members])
		LearnPriestPages(pc, pages, bit)

	pending = []
	for pc in range(1, GemRB.GetPartySize() + 1):
		if not any(m["row"] in ("CLERIC", "DRUID", "RANGER") for m in DSLevelUp.Members(pc)):
			continue
		bit = PriestElement(pc)
		if bit:
			initialize(pc, bit)
		else:
			pending.append(pc)
	if not pending:
		return

	def prompt():
		pc = pending[0]
		title.SetText("Choose an element for %d. %s" % (pc, GemRB.GetPlayerName(pc, 0)))

	def choose(value):
		initialize(pending.pop(0), value)
		if pending:
			prompt()
		else:
			win.Close()

	win = GemRB.CreateView(DSUIMix.WINDOW_IDS["WIN_ELEMENT"], 255, DSUIMix.Above(430, 176))
	win.AddAlias("WIN_ELEMENT")
	DSUIMix.Frame(win)
	title = win.CreateLabel(0, 16, 18, 374, 36, "NORMAL", "", IE_FONT_ALIGN_CENTER | IE_FONT_ALIGN_MIDDLE)
	prompt()
	for i, (value, name) in enumerate(ELEMENTS.items()):
		DSRecord._button(win, value, 38 + 174 * (i % 2), 64 + 40 * (i // 2), name,
		                 lambda *args, v=value: choose(v))
	win.ShowModal(MODAL_SHADOW_GRAY)


def PriestPages(pc, members, levels):
	"""Return the newly available spells by possible element, in SPIN order."""
	from ie_restype import RES_2DA
	if not GemRB.HasResource("dspriest", RES_2DA):
		return {}
	tables = {"CLERIC": "mxsplprs", "DRUID": "mxspldru", "RANGER": "mxsplran"}
	opened = {}
	for member, level in zip(members, levels):
		row, old = member["row"], member["level"]
		if row not in tables or level <= old:
			continue
		mx = GemRB.LoadTable(tables[row])
		for i in range(mx.GetColumnCount()):
			if mx.GetValue(level - 1, i, GTV_INT) > 0 and (not old or mx.GetValue(old - 1, i, GTV_INT) <= 0):
				opened[i] = opened.get(i, 0) | (0x30 if row == "DRUID" else 0x10)
	if opened:
		book = GemRB.LoadTable("dspriest")
		spells = [(book.GetRowName(i).upper(), book.GetValue(i, 0, GTV_INT) - 1, book.GetValue(i, 1, GTV_INT))
		          for i in range(book.GetRowCount())]
		known = {ref.upper() for lv in range(7) for ref in Known(pc, IE_SPELL_TYPE_PRIEST, lv)}
		pages = {lv for ref, lv, sphere in spells if ref in known}
		common = max(opened.values())
		def differences(mask):
			return sum((ref in known) != bool(sphere & mask) for ref, lv, sphere in spells if lv in pages)
		bit = PriestElement(pc)
		if bit in ELEMENTS:
			choices = [bit]
		else:
			scores = {b: differences(common | b) for b in ELEMENTS}
			choices = [b for b in scores if scores[b] == min(scores.values())]
		return {b: [ref for ref, lv, sphere in spells
		            if lv in opened and sphere & (opened[lv] | b) and ref not in known]
		        for b in choices}
	return {}


def LearnPriestPages(pc, pages, element):
	if pages:
		GemRB.SetGlobal(_ELEMENT_VAR % pc, "GLOBAL", element)
		for ref in pages[element]:
			GemRB.LearnSpell(pc, ref, 0)


def SetupPartySlots():
	"""SetupSlots for every party member: at Game.EnterGame (a save from before the slots were set) and before a GUI
	rest (DSMenuButtons, DSStore), so a level raised outside DSLevelUp (whose Done sets them: a script, the console) has its
	slots when the rest refills the memorised copies (task pc-spell-slots-chargen-levelup)."""
	for pc in range(1, GemRB.GetPartySize() + 1):
		raised = SetupSlots(pc)
		if raised:
			print("[DSSpellbook] PC %d slots %s" % (pc, sorted(raised.items())))


def Slots(pc, spelltype, level):
	"""-> the PC's slots of that book and level with the Wisdom bonus, 0 when its classes give none there:
	a CRE built before pc-spell-slots-chargen-levelup has the demo protagon.cre's priest slot of level 1, which
	no class of a fighter grants (pregens.clear_slots now clears it)."""
	if ClassSlots(pc).get((spelltype, level), 0) < 1:
		return 0
	return GemRB.GetMemorizableSpellsCount(pc, spelltype, level, 1)


def HasBook(pc, spelltype):
	"""-> whether the PC has slots or known spells of that book at any level."""
	return any(Slots(pc, spelltype, lv) > 0 or GemRB.GetKnownSpellsCount(pc, spelltype, lv) > 0
	           for lv in range(LEVELS))


def Known(pc, spelltype, level):
	"""-> the resrefs of the PC's known spells of that book and level, in book order."""
	return [GemRB.GetKnownSpell(pc, spelltype, level, i)["SpellResRef"]
	        for i in range(GemRB.GetKnownSpellsCount(pc, spelltype, level))]


def Memorised(pc, spelltype, level):
	"""-> [(resref, ready)] of the PC's memorised copies of that book and level."""
	out = []
	for i in range(GemRB.GetMemorizedSpellsCount(pc, spelltype, level, False)):
		ms = GemRB.GetMemorizedSpell(pc, spelltype, level, i)
		out.append((ms["SpellResRef"], bool(ms["Flags"])))
	return out


def _label(win, cid, x, y, w, h, color, align=IE_FONT_ALIGN_LEFT | IE_FONT_ALIGN_MIDDLE | IE_FONT_SINGLE_LINE):
	label = win.CreateLabel(cid, x, y, w, h, "NORMAL", "", align)
	label.SetColor(color)
	label.SetFlags(IE_GUI_VIEW_IGNORE_EVENTS, OP_OR)
	return label


def _text_button(win, cid, x, y, w, text, fn):
	btn = win.CreateButton(cid, x, y, w, BTN_H)
	btn.SetSprites(BTN, 0, 0, 1, 1, 2)   # selected (the book or level shown) = the pressed frame
	btn.SetText(text)
	btn.OnPress(fn)
	return btn


def _slot(win, cid, x, y, press, info):
	btn = win.CreateButton(cid, x, y, SLOT_W, SLOT_W)
	btn.SetValue(cid)
	btn.OnPress(press)
	btn.OnRightPress(info)
	return btn


def SpellIcon(ref):
	"""-> the DSI icon of spell `ref` (DSSP<SPIN id>), or None when the game has none (DSUIMix.HasIcon)."""
	r = ref.upper()
	if r.startswith("DSSP") and r[4:].isdigit():
		icon = SPELL_ICON + int(r[4:])
		if DSUIMix.HasIcon(icon):
			return icon
	return None


def _show(btn, ref, ready=True):
	"""Put spell `ref` on slot `btn` ("" = an empty slot): its DS icon, else the empty slot box with the spell's
	own SPL icon in it; a copy not ready yet shows the icon's disabled frame (it stays clickable)."""
	icon = SpellIcon(ref) if ref else None
	bam = "DSI%d" % (icon or EMPTY_ICON)
	up = 0 if ready else 3
	btn.SetSprites(bam, 0, up, 1, 2, 3)
	btn.SetFlags(IE_GUI_BUTTON_PICTURE, OP_NAND)
	if ref and icon is None:
		try:
			btn.SetSpellIcon(ref, 0)
			btn.SetFlags(IE_GUI_BUTTON_PICTURE, OP_OR)
		except RuntimeError:
			print("[DSSpellbook] no icon for %s" % ref)


def Open(spelltype=None):
	"""Open the window (or bring it up) on book `spelltype` (None: the one shown last, else the PC's)."""
	win = GemRB.GetView(ALIAS)
	if not win:
		win = GemRB.CreateView(DSUIMix.WINDOW_IDS[ALIAS], 255, DSUIMix.Above(WIN_W, WIN_H))
		win.AddAlias(ALIAS)
		DSUIMix.Frame(win)
		_label(win, LBL_TITLE, MARGIN, 20, WIN_W - 2 * MARGIN, 26, TITLE,
		       IE_FONT_ALIGN_CENTER | IE_FONT_ALIGN_MIDDLE | IE_FONT_SINGLE_LINE)
		_text_button(win, BTN_WIZARD, MARGIN, 54, BTN_W, BOOKS[0][1], lambda *a: ShowBook(IE_SPELL_TYPE_WIZARD))
		_text_button(win, BTN_PRIEST, MARGIN + BTN_W + 6, 54, BTN_W, BOOKS[1][1], lambda *a: ShowBook(IE_SPELL_TYPE_PRIEST))
		for lv in range(LEVELS):
			b = _text_button(win, LEVEL_BASE + lv, WIN_W - MARGIN - DSUIMix.RIM - (LEVELS - lv) * (LEVEL_W + 2), 54,
			                 LEVEL_W, str(lv + 1), ShowLevel)
			b.SetValue(lv)
		_label(win, LBL_MEM, MARGIN, 88, WIN_W - 2 * MARGIN, 22, TEXT)
		for i in range(MEM_ROWS * COLS):
			_slot(win, MEM_BASE + i, MARGIN + (i % COLS) * SLOT_PITCH, 110 + (i // COLS) * SLOT_PITCH, Unmemorise, Info)
		_label(win, LBL_KNOWN, MARGIN, 254, WIN_W - 2 * MARGIN, 22, TEXT)
		for i in range(KNOWN_ROWS * COLS):
			_slot(win, KNOWN_BASE + i, MARGIN + (i % COLS) * SLOT_PITCH, 276 + (i // COLS) * SLOT_PITCH, Memorise, Info)
		_label(win, LBL_INFO, MARGIN, 490, WIN_W - 2 * MARGIN - DSUIMix.RIM, 88, TEXT,
		       IE_FONT_ALIGN_LEFT | IE_FONT_ALIGN_TOP)
		done = _text_button(win, BTN_DONE, (WIN_W - BTN_W) // 2, WIN_H - DSUIMix.RIM - BTN_H - 12, BTN_W, "Done", Close)
		done.MakeEscape()
		win.SetAction(_Closed, ACTION_WINDOW_CLOSED)
		# in front it gets the keys: pass the keymap's on (W / P switch the book, task ui-hotkeys)
		import GUICommon
		win.SetEventProxy(GUICommon.GameControl)
		GUICommonWindows.SetSelectionChangeHandler(Update)
	pc = PC()
	SetupSlots(pc)
	if spelltype is None and not HasBook(pc, S["type"]):
		spelltype = next((t for t, _ in BOOKS if HasBook(pc, t)), S["type"])
	if spelltype is not None:
		S["type"], S["level"] = spelltype, 0
	S["info"] = ""
	win.Focus()
	Update()
	print("[DSSpellbook] open %s book of PC %d" % (dict(BOOKS)[S["type"]], pc))
	return win


def Close(*args):
	win = GemRB.GetView(ALIAS)
	if win:
		win.Close()


def Toggle(*args):
	"""The menu column's spells button (DSMenuButtons): open the window, or close it when open."""
	if GemRB.GetView(ALIAS):
		Close()
	else:
		Open()


def _Closed(win=None):
	GUICommonWindows.SetSelectionChangeHandler(None)


def ShowBook(spelltype):
	S["type"], S["level"], S["info"] = spelltype, 0, ""
	Update()


def ShowLevel(btn):
	S["level"], S["info"] = btn.Value, ""
	Update()


def Memorise(btn):
	"""A known spell: memorise a copy into a free slot of its level (ready after the next rest)."""
	pc, t, lv = PC(), S["type"], S["level"]
	index = btn.Value - KNOWN_BASE
	if len(Memorised(pc, t, lv)) >= Slots(pc, t, lv):
		S["info"] = "No free slot at this level: unmemorise a spell first."
	elif GemRB.MemorizeSpell(pc, t, lv, index):
		ref = Known(pc, t, lv)[index]
		S["info"] = "%s memorised: ready after the next rest." % _name(ref)
		print("[DSSpellbook] PC %d memorised %s" % (pc, ref))
	Update()


def Unmemorise(btn):
	"""A memorised copy: take it out of its slot."""
	pc, t, lv = PC(), S["type"], S["level"]
	index = btn.Value - MEM_BASE
	mem = Memorised(pc, t, lv)
	if index < len(mem) and GemRB.UnmemorizeSpell(pc, t, lv, index):
		S["info"] = "%s unmemorised." % _name(mem[index][0])
		print("[DSSpellbook] PC %d unmemorised %s" % (pc, mem[index][0]))
	Update()


def Info(btn):
	"""Right click on a slot: the spell's name and description in the info box."""
	pc, t, lv = PC(), S["type"], S["level"]
	if btn.Value >= KNOWN_BASE:
		refs = Known(pc, t, lv)
		i = btn.Value - KNOWN_BASE
	else:
		refs = [r for r, _ in Memorised(pc, t, lv)]
		i = btn.Value - MEM_BASE
	if i < len(refs):
		spell = GemRB.GetSpell(refs[i])
		desc = GemRB.GetString(spell["SpellDesc"]) if spell.get("SpellDesc", -1) not in (-1, 0) else ""
		name = _name(refs[i])
		S["info"] = desc if desc.startswith(name) else name + ("\n" + desc if desc else "")
	Update()


def _name(ref):
	spell = GemRB.GetSpell(ref, 1)
	name = GemRB.GetString(spell["SpellName"]) if spell and spell.get("SpellName", -1) not in (-1, 0) else ""
	return name or ref.upper()


def Update():
	"""Title, book and level buttons, memorised slots, known spells and the info box for the selected PC."""
	win = GemRB.GetView(ALIAS)
	if not win:
		return
	pc, t, lv = PC(), S["type"], S["level"]
	book = dict(BOOKS)[t]
	win.GetControl(LBL_TITLE).SetText("%s - %s spells, level %d" % (GemRB.GetPlayerName(pc, 1), book, lv + 1))
	for cid, (bt, _) in zip((BTN_WIZARD, BTN_PRIEST), BOOKS):
		b = win.GetControl(cid)
		b.SetState(IE_GUI_BUTTON_SELECTED if bt == t else
		           (IE_GUI_BUTTON_UNPRESSED if HasBook(pc, bt) else IE_GUI_BUTTON_DISABLED))
	for i in range(LEVELS):
		b = win.GetControl(LEVEL_BASE + i)
		has = Slots(pc, t, i) > 0 or GemRB.GetKnownSpellsCount(pc, t, i) > 0
		b.SetState(IE_GUI_BUTTON_SELECTED if i == lv else (IE_GUI_BUTTON_UNPRESSED if has else IE_GUI_BUTTON_DISABLED))
	slots = Slots(pc, t, lv)
	mem = Memorised(pc, t, lv)
	ready = sum(1 for _, r in mem if r)
	win.GetControl(LBL_MEM).SetText("Memorised: %d of %d slots, %d ready" % (len(mem), slots, ready))
	for i in range(MEM_ROWS * COLS):
		b = win.GetControl(MEM_BASE + i)
		b.SetVisible(i < max(slots, len(mem)))
		if i < len(mem):
			ref, ok = mem[i]
			_show(b, ref, ok)
			b.SetTooltip(_name(ref) + ("" if ok else " (ready after resting)"))
		else:
			_show(b, "")
			b.SetTooltip("")
	known = Known(pc, t, lv)
	win.GetControl(LBL_KNOWN).SetText("Known spells: %d (click to memorise)" % len(known) if known
	                                  else "No known %s spells of level %d." % (book.lower(), lv + 1))
	for i in range(KNOWN_ROWS * COLS):
		b = win.GetControl(KNOWN_BASE + i)
		b.SetVisible(i < len(known))
		if i < len(known):
			_show(b, known[i])
			b.SetTooltip(_name(known[i]))
	if len(known) > KNOWN_ROWS * COLS:
		print("[DSSpellbook] %d known spells, %d shown" % (len(known), KNOWN_ROWS * COLS))
	win.GetControl(LBL_INFO).SetText(S["info"])


# the names the generic GUIScripts and the engine use for BG2's books
def OpenMageWindow(*args):
	Open(IE_SPELL_TYPE_WIZARD)


def OpenPriestWindow(*args):
	Open(IE_SPELL_TYPE_PRIEST)


def OpenSpellBookWindow(*args):
	Open()


def Install():
	"""DSUIMix.Install (Game.EnterGame): this module answers for GUIMG and GUIPR."""
	sys.modules["GUIMG"] = sys.modules[__name__]
	sys.modules["GUIPR"] = sys.modules[__name__]
	SetupPartySlots()
	print("[DSSpellbook] installed as GUIMG and GUIPR")
