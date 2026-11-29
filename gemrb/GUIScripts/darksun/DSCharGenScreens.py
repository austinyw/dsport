# Dark Sun port: character creation subscreens (task chargen-race-class).
#
# Registers the Gender & Race, Class / Kit / Multi-class, and Alignment subscreens on DSCharGen's hub,
# reusing guicg.chu Window 2 (WIN_LIST) and reading all rules from DSCharGenRules (native 2DAs).
import GemRB
from GUIDefines import *

import DSCharGen
import DSCharGenRules as Rules

LBL = DSCharGen.LBL
LIST_ROWS = 10
SCROLL_VAR = "DSCGListTop"

# Active list-picker state (also inspectable by harness scenarios)
L = {
	"win": None,
	"mode": None,       # "gender_race" | "class" | "alignment"
	"draft": None,
	"on_done": None,
	"sex": None,        # gender_race: "M" | "F"
	"race": None,       # gender_race: race row
	"cls_tab": "single",  # class: "single" | "multi"
	"cls_row": None,    # class: class row
	"kit_row": None,    # class: kit row or None
	"align": None,      # alignment: int value
	"items": [],        # current list rows: [{"label", "enabled", "selected", "data", ...}]
}


def Register():
	DSCharGen.RegisterStep("gender_race", OpenGenderRace)
	DSCharGen.RegisterStep("class", OpenClass)
	DSCharGen.RegisterStep("alignment", OpenAlignment)


def _ClosePicker():
	win = L["win"]
	L["win"] = None
	L["mode"] = None
	if win:
		win.Close()


def _OpenBase(mode, title, draft, on_done, filters):
	"""Open guicg.chu WIN_LIST with up to 4 top filter buttons."""
	_ClosePicker()
	L["mode"] = mode
	L["draft"] = draft
	L["on_done"] = on_done

	win = L["win"] = GemRB.LoadWindow(DSCharGen.WIN_LIST, "GUICG", WINDOW_CENTER)
	win.AddAlias("WIN_CG_LIST")
	win.GetControl(LBL + 0).SetText(title)

	b_back = win.GetControl(0)
	b_back.SetText("Back")
	b_back.OnPress(BackPressed)
	b_back.MakeEscape()

	b_done = win.GetControl(1)
	b_done.SetText("Done")
	b_done.OnPress(DonePressed)

	for i in range(4):
		fb = win.GetControl(40 + i)
		if i < len(filters):
			text, cb = filters[i]
			fb.SetVisible(True)
			fb.SetText(text)
			fb.SetValue(i)
			fb.OnPress(cb)
		else:
			fb.SetVisible(False)

	for i in range(LIST_ROWS):
		rb = win.GetControl(10 + i)
		rb.SetValue(i)
		rb.OnPress(RowPressed)

	GemRB.SetVar(SCROLL_VAR, 0)
	sb = win.GetControl(30)
	sb.SetVarAssoc(SCROLL_VAR, 0, 0, 0)
	sb.OnChange(RedrawRows)
	return win


def _SyncScroll():
	win = L["win"]
	if not win:
		return
	max_top = max(0, len(L["items"]) - LIST_ROWS)
	cur = GemRB.GetVar(SCROLL_VAR) or 0
	top = max(0, min(cur, max_top))
	GemRB.SetVar(SCROLL_VAR, top)
	sb = win.GetControl(30)
	sb.SetVarAssoc(SCROLL_VAR, top, 0, max_top)
	sb.SetVisible(max_top > 0)


def RedrawRows():
	win = L["win"]
	if not win:
		return
	items = L["items"]
	top = GemRB.GetVar(SCROLL_VAR) or 0
	for i in range(LIST_ROWS):
		idx = top + i
		b = win.GetControl(10 + i)
		if idx < len(items):
			it = items[idx]
			b.SetVisible(True)
			prefix = "> " if it["selected"] else ""
			b.SetText(prefix + it["label"])
			if not it["enabled"]:
				b.SetState(IE_GUI_BUTTON_DISABLED)
			elif it["selected"]:
				b.SetState(IE_GUI_BUTTON_SELECTED)
			else:
				b.SetState(IE_GUI_BUTTON_ENABLED)
		else:
			b.SetVisible(False)


def RowPressed(btn):
	top = GemRB.GetVar(SCROLL_VAR) or 0
	SelectIndex(top + btn.Value)


def SelectIndex(idx):
	"""Select item at absolute index in L['items'] (callable from UI or harness)."""
	if not (0 <= idx < len(L["items"])):
		return False
	it = L["items"][idx]
	if not it["enabled"]:
		return False
	mode = L["mode"]
	if mode == "gender_race":
		L["race"] = it["data"]["row"]
		_RedrawGenderRace()
	elif mode == "class":
		L["cls_row"] = it["data"]["row"]
		L["kit_row"] = it["data"]["kit_row"]
		_RedrawClass()
	elif mode == "alignment":
		L["align"] = it["data"]["value"]
		_RedrawAlignment()
	return True


def BackPressed():
	cb = L["on_done"]
	_ClosePicker()
	if cb:
		cb(changed=False)


def DonePressed():
	mode = L["mode"]
	draft = L["draft"]
	changed = False
	if mode == "gender_race":
		race, sex = L["race"], L["sex"]
		if not (race and sex and Rules.RaceAllowsSex(race, sex)):
			return
		old_race, old_sex = draft.get("race"), draft.get("sex")
		draft["sex"] = sex
		draft["race"] = race
		if race != old_race:
			DSCharGen.InvalidateAfter(draft, "gender_race")
			changed = True
		elif sex != old_sex:
			changed = True
	elif mode == "class":
		if not L["cls_row"]:
			return
		old_cls, old_kit = draft.get("class"), draft.get("kit_row")
		if (L["cls_row"], L["kit_row"]) != (old_cls, old_kit):
			draft["class"] = L["cls_row"]
			draft["kit_row"] = L["kit_row"]
			DSCharGen.InvalidateAfter(draft, "class")
			changed = True
	elif mode == "alignment":
		if L["align"] is None:
			return
		allowed = {a["value"] for a in Rules.GetAlignmentsForClass(draft["class"], draft.get("kit_row")) if a["allowed"]}
		if L["align"] not in allowed:
			return
		if draft.get("alignment") != L["align"]:
			draft["alignment"] = L["align"]
			changed = True
	cb = L["on_done"]
	_ClosePicker()
	if cb:
		cb(changed=changed)


# ------------------------------------------------------------------ 1. Gender & Race

def OpenGenderRace(draft, on_done=None):
	L["sex"] = draft.get("sex") or "M"
	L["race"] = draft.get("race")
	if L["race"] and not Rules.RaceAllowsSex(L["race"], L["sex"]):
		L["race"] = None
	win = _OpenBase("gender_race", "Gender & Race", draft, on_done, [
		("Male", _GenderFilterPressed),
		("Female", _GenderFilterPressed),
	])
	_RedrawGenderRace()
	win.Focus()
	print("[DSCharGen] gender_race open")


def _GenderFilterPressed(btn):
	SetGender("M" if btn.Value == 0 else "F")


def SetGender(sex):
	"""Switch gender ('M'|'F') on the Gender & Race screen; clears race if disallowed for that sex."""
	if L["mode"] != "gender_race" or sex not in ("M", "F"):
		return
	L["sex"] = sex
	if L["race"] and not Rules.RaceAllowsSex(L["race"], sex):
		L["race"] = None
	_RedrawGenderRace()


def _RaceModSummary(race_row):
	ad = GemRB.LoadTable("abracead")
	parts = []
	for s in Rules.STATS:
		v = ad.GetValue(race_row, "MOD_" + s, GTV_INT)
		if v:
			parts.append("%+d %s" % (v, s))
	return ", ".join(parts) if parts else "None"


def _RedrawGenderRace():
	win = L["win"]
	if not win:
		return
	sex = L["sex"]
	for i, (code, label) in enumerate((("M", "Male"), ("F", "Female"))):
		fb = win.GetControl(40 + i)
		fb.SetText(("* " if sex == code else "") + label)
		fb.SetState(IE_GUI_BUTTON_SELECTED if sex == code else IE_GUI_BUTTON_ENABLED)

	races = Rules.GetRaces(sex)
	items = []
	sel_entry = None
	for r in races:
		sel = (r["row"] == L["race"]) and r["allowed"]
		if sel:
			sel_entry = r
		lbl = r["name"]
		if not r["allowed"]:
			lbl += " (M)" if r["sexes"] == "M" else " (F)"
		items.append({
			"label": lbl,
			"enabled": r["allowed"],
			"selected": sel,
			"data": r,
		})
	L["items"] = items
	_SyncScroll()
	RedrawRows()

	sex_word = "Male" if sex == "M" else "Female"
	if sel_entry:
		win.GetControl(LBL + 1).SetText("%s %s" % (sex_word, sel_entry["name"]))
		sex_note = "Male only" if sel_entry["sexes"] == "M" else (
			"Female only" if sel_entry["sexes"] == "F" else "Male or Female")
		lines = [
			sel_entry["desc"],
			"",
			"Ability modifiers: " + _RaceModSummary(sel_entry["row"]),
			"Allowed gender: " + sex_note,
		]
		if sel_entry["can_dual"]:
			lines.append("Classes: Single classes (may dual-class).")
		else:
			lines.append("Classes: Single and multi-class combinations.")
		win.GetControl(20).SetText("\n".join(lines))
	else:
		win.GetControl(LBL + 1).SetText("Gender: " + sex_word)
		win.GetControl(20).SetText(
			"Choose a gender above and select a race from the list.\n\n"
			"In Dark Sun, Muls are male only and Thri-Kreen are female only.")

	can_done = bool(sel_entry)
	win.GetControl(1).SetState(IE_GUI_BUTTON_ENABLED if can_done else IE_GUI_BUTTON_DISABLED)


# ------------------------------------------------------------------ 2. Class / Kit / Multi-class

def OpenClass(draft, on_done=None):
	race = draft.get("race")
	if not race:
		if on_done:
			on_done(changed=False)
		return
	singles, multis = Rules.GetClassesForRace(race)
	L["cls_row"] = draft.get("class")
	L["kit_row"] = draft.get("kit_row")
	if any(c["row"] == L["cls_row"] and c["kit_row"] == L["kit_row"] for c in multis):
		L["cls_tab"] = "multi"
	else:
		L["cls_tab"] = "single"
	win = _OpenBase("class", "Class", draft, on_done, [
		("Single Class", _ClassTabPressed),
		("Multi-Class", _ClassTabPressed),
	])
	_RedrawClass()
	win.Focus()
	print("[DSCharGen] class open for %s" % race)


def _ClassTabPressed(btn):
	SetClassTab("single" if btn.Value == 0 else "multi")


def SetClassTab(tab):
	"""Switch between 'single' and 'multi' class lists (resets scroll to 0)."""
	if L["mode"] != "class" or tab not in ("single", "multi"):
		return
	race = L["draft"]["race"]
	_, multis = Rules.GetClassesForRace(race)
	if tab == "multi" and not multis:
		return
	L["cls_tab"] = tab
	GemRB.SetVar(SCROLL_VAR, 0)
	_RedrawClass()


def _RedrawClass():
	win = L["win"]
	if not win:
		return
	race = L["draft"]["race"]
	singles, multis = Rules.GetClassesForRace(race)
	if L["cls_tab"] == "multi" and not multis:
		L["cls_tab"] = "single"

	b_s = win.GetControl(40)
	b_s.SetText(("* " if L["cls_tab"] == "single" else "") + "Single (%d)" % len(singles))
	b_s.SetState(IE_GUI_BUTTON_SELECTED if L["cls_tab"] == "single" else IE_GUI_BUTTON_ENABLED)

	b_m = win.GetControl(41)
	b_m.SetText(("* " if L["cls_tab"] == "multi" else "") + "Multi (%d)" % len(multis))
	if not multis:
		b_m.SetState(IE_GUI_BUTTON_DISABLED)
	elif L["cls_tab"] == "multi":
		b_m.SetState(IE_GUI_BUTTON_SELECTED)
	else:
		b_m.SetState(IE_GUI_BUTTON_ENABLED)

	pool = singles if L["cls_tab"] == "single" else multis
	items = []
	sel_entry = None
	for c in pool:
		sel = (c["row"] == L["cls_row"] and c["kit_row"] == L["kit_row"])
		items.append({
			"label": c["name"],
			"enabled": True,
			"selected": sel,
			"data": c,
		})
	for c in singles + multis:
		if c["row"] == L["cls_row"] and c["kit_row"] == L["kit_row"]:
			sel_entry = c
			break
	L["items"] = items
	_SyncScroll()
	RedrawRows()

	if sel_entry:
		win.GetControl(LBL + 1).SetText(sel_entry["name"])
		xp, levels = Rules.GetStartingXPAndLevels(sel_entry["row"])
		mins, maxs, _ = Rules.GetAbilityBounds(race, sel_entry["row"], sel_entry["kit_row"])
		min_str = ", ".join("%s %d" % (s, v) for s, v in zip(Rules.STATS, mins))
		lines = [
			sel_entry["desc"],
			"",
			"Starting level: %s (%d XP)" % ("/".join(str(x) for x in levels), xp),
			"Ability minimums: " + min_str,
		]
		if sel_entry["kit_row"] == "GLADIATOR":
			lines.append("Kit bonus: proficient in every weapon (Fighter kit).")
		win.GetControl(20).SetText("\n".join(lines))
	else:
		win.GetControl(LBL + 1).SetText("Select a Class")
		note = "Humans may choose single classes only." if not multis else (
			"Use Single Class / Multi-Class above to browse combinations allowed for this race.")
		win.GetControl(20).SetText(note)

	win.GetControl(1).SetState(IE_GUI_BUTTON_ENABLED if sel_entry else IE_GUI_BUTTON_DISABLED)


# ------------------------------------------------------------------ 3. Alignment

def OpenAlignment(draft, on_done=None):
	if not draft.get("class"):
		if on_done:
			on_done(changed=False)
		return
	allowed = {a["value"] for a in Rules.GetAlignmentsForClass(draft["class"], draft.get("kit_row")) if a["allowed"]}
	cur = draft.get("alignment")
	L["align"] = cur if cur in allowed else None
	win = _OpenBase("alignment", "Alignment", draft, on_done, [])
	_RedrawAlignment()
	win.Focus()
	print("[DSCharGen] alignment open for %s" % (draft.get("kit_row") or draft["class"]))


def _RedrawAlignment():
	win = L["win"]
	if not win:
		return
	draft = L["draft"]
	aligns = Rules.GetAlignmentsForClass(draft["class"], draft.get("kit_row"))
	items = []
	sel_entry = None
	for a in aligns:
		sel = (a["value"] == L["align"]) and a["allowed"]
		if sel:
			sel_entry = a
		items.append({
			"label": a["name"],
			"enabled": a["allowed"],
			"selected": sel,
			"data": a,
		})
	L["items"] = items
	_SyncScroll()
	RedrawRows()

	if sel_entry:
		win.GetControl(LBL + 1).SetText(sel_entry["name"])
		win.GetControl(20).SetText(sel_entry["desc"])
	else:
		cname = DSCharGen._ClassName(draft.get("race"), draft["class"], draft.get("kit_row"))
		win.GetControl(LBL + 1).SetText("Select Alignment")
		allowed_names = [a["name"] for a in aligns if a["allowed"]]
		if len(allowed_names) == 1:
			win.GetControl(20).SetText("%s must be %s." % (cname, allowed_names[0]))
		else:
			win.GetControl(20).SetText("Choose an alignment for your %s." % cname)

	win.GetControl(1).SetState(IE_GUI_BUTTON_ENABLED if sel_entry else IE_GUI_BUTTON_DISABLED)
