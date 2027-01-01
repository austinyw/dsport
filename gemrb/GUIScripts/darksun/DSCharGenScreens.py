# Dark Sun port: character creation subscreens (tasks chargen-race-class, chargen-abilities-skills, chargen-psionics-portrait).
#
# Registers all 8 subscreens on DSCharGen's hub, reading all rules from DSCharGenRules (native 2DAs):
#   WIN_LIST:     Gender & Race, Class / Kit / Multi-class, Alignment, Psionics
#   WIN_ALLOC:    Abilities, Weapon Proficiencies, Thief Skills
#   WIN_PORTRAIT: Portrait (DS1 / DS2 sets) & Name
import GemRB
from GUIDefines import *

import DSCharGen
import DSCharGenRules as Rules
import DSTextFit

LBL = DSCharGen.LBL
LIST_ROWS = 10
ALLOC_ROWS = 8
SCROLL_VAR = "DSCGListTop"
ALLOC_SCROLL_VAR = "DSCGAllocTop"
THIEF_STEP = 5

ABILITY_DESC = {
	"STR": "Governs melee attack and damage bonuses, carrying capacity, and forcing doors.",
	"DEX": "Governs Armor Class, ranged attack bonus, initiative, and thief skill bonuses.",
	"CON": "Governs hit point roll floor (CON 20+) and dwarven/mul saving throw bonuses.",
	"INT": "Governs Preserver spellcasting, maximum spell level, and bonus proficiencies.",
	"WIS": "Governs Cleric/Druid bonus spells, Psionicist power, and saving throws vs. mental effects.",
	"CHR": "Governs NPC reactions, loyalty, and leadership.",
}

# Short button labels so long skill names fit on one line inside WIN_ALLOC's 180px row buttons
THIEF_SHORT_LABELS = {
	"FIND_TRAPS": "Find Traps",
	"HIDE_IN_SHADOWS": "Hide Shadows",
}

PSI_FILTERS = (
	(None, "All"),
	("PSYCHOKINESIS", "Psychokin."),
	("PSYCHOMETABOLISM", "Psychomet."),
	("TELEPATHY", "Telepathy"),
)

PORTRAIT_SERIES = (
	(None, "All"),
	("DS1", "DS1"),
	("DS2", "DS2"),
)

# Active list-picker state (also inspectable by harness scenarios)
L = {
	"win": None,
	"mode": None,       # "gender_race" | "class" | "alignment" | "psionics"
	"draft": None,
	"on_done": None,
	"sex": None,        # gender_race: "M" | "F"
	"race": None,       # gender_race: race row
	"cls_tab": "single",  # class: "single" | "multi"
	"cls_row": None,    # class: class row
	"kit_row": None,    # class: kit row or None
	"align": None,      # alignment: int value
	"psi_disc": None,   # psionics: None (All) | discipline key
	"psi_sel": [],      # psionics: chosen SPL resrefs (1 wild talent or 3 psionicist powers)
	"psi_count": 1,     # psionics: required selection count
	"psi_focus": None,  # psionics: SPL shown in right-hand description
	"items": [],        # current list rows: [{"label", "enabled", "selected", "data", ...}]
}

# Active points-allocator state (also inspectable by harness scenarios)
A = {
	"win": None,
	"mode": None,       # "abilities" | "proficiencies" | "thief_skills"
	"draft": None,
	"on_done": None,
	"items": [],        # [{"key", "label", "val", "min", "max", "desc", ...}]
	"sel": 0,           # selected row index for right-hand description
	"pool": 0,          # unallocated points / slots remaining
	"total": 0,         # total points / slots
	"stored": None,     # abilities only: (list_of_vals, pool)
}

# Active portrait & name picker state (also inspectable by harness scenarios)
P = {
	"win": None,
	"draft": None,
	"on_done": None,
	"series": None,     # None (All) | "DS1" | "DS2"
	"portraits": [],    # portrait base names for current filter
	"index": 0,         # current index in portraits
	"counts": {},       # total counts for All / DS1 / DS2
	"voices": (),       # Rules.PC_VOICE_SETS for the draft's sex, the default first
	"voice": 0,         # index of the chosen voice set in voices
}

# Clip played by the voice row's Play button: command 1, present in male001 (d, f-k)
VOICE_SAMPLE = "i"


def Register():
	DSCharGen.RegisterStep("gender_race", OpenGenderRace)
	DSCharGen.RegisterStep("class", OpenClass)
	DSCharGen.RegisterStep("alignment", OpenAlignment)
	DSCharGen.RegisterStep("abilities", OpenAbilities)
	DSCharGen.RegisterStep("proficiencies", OpenProficiencies)
	DSCharGen.RegisterStep("thief_skills", OpenThiefSkills)
	DSCharGen.RegisterStep("psionics", OpenPsionics)
	DSCharGen.RegisterStep("portrait_name", OpenPortraitName)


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
	DSTextFit.SetLabel(b_back, "Back")
	b_back.OnPress(BackPressed)
	b_back.MakeEscape()

	b_done = win.GetControl(1)
	DSTextFit.SetLabel(b_done, "Done")
	b_done.OnPress(DonePressed)

	for i in range(4):
		fb = win.GetControl(40 + i)
		if i < len(filters):
			text, cb = filters[i]
			fb.SetVisible(True)
			DSTextFit.SetLabel(fb, text)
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
			DSTextFit.SetLabel(b, it["label"], it["selected"])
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
	elif mode == "psionics":
		spl = it["data"]["spl"]
		L["psi_focus"] = spl
		if spl in L["psi_sel"]:
			L["psi_sel"].remove(spl)
		elif L["psi_count"] == 1:
			L["psi_sel"] = [spl]
		elif len(L["psi_sel"]) < L["psi_count"]:
			L["psi_sel"].append(spl)
		_RedrawPsionics()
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
		if sex != old_sex:
			draft.pop("voice", None)   # the voice sets differ per sex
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
	elif mode == "psionics":
		if len(L["psi_sel"]) != L["psi_count"]:
			return
		chosen = list(L["psi_sel"])
		if list(draft.get("psionics") or []) != chosen:
			draft["psionics"] = chosen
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
		DSTextFit.SetLabel(fb, label, sex == code)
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
	DSTextFit.SetLabel(b_s, "Single (%d)" % len(singles), L["cls_tab"] == "single")
	b_s.SetState(IE_GUI_BUTTON_SELECTED if L["cls_tab"] == "single" else IE_GUI_BUTTON_ENABLED)

	b_m = win.GetControl(41)
	DSTextFit.SetLabel(b_m, "Multi (%d)" % len(multis), L["cls_tab"] == "multi")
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


# ------------------------------------------------------------------ Points Allocator base (WIN_ALLOC)

def _CloseAlloc():
	win = A["win"]
	A["win"] = None
	A["mode"] = None
	if win:
		win.Close()


def _OpenAllocBase(mode, title, draft, on_done, actions):
	"""Open guicg.chu WIN_ALLOC with up to 3 bottom action buttons (IDs 2, 3, 4)."""
	_CloseAlloc()
	A["mode"] = mode
	A["draft"] = draft
	A["on_done"] = on_done
	A["sel"] = 0

	win = A["win"] = GemRB.LoadWindow(DSCharGen.WIN_ALLOC, "GUICG", WINDOW_CENTER)
	win.AddAlias("WIN_CG_ALLOC")
	win.GetControl(LBL + 0).SetText(title)

	b_back = win.GetControl(0)
	DSTextFit.SetLabel(b_back, "Back")
	b_back.OnPress(AllocBackPressed)
	b_back.MakeEscape()

	b_done = win.GetControl(1)
	DSTextFit.SetLabel(b_done, "Done")
	b_done.OnPress(AllocDonePressed)

	for i in range(3):
		ab = win.GetControl(2 + i)
		if i < len(actions):
			text, cb = actions[i]
			ab.SetVisible(True)
			DSTextFit.SetLabel(ab, text)
			ab.OnPress(cb)
		else:
			ab.SetVisible(False)

	for i in range(ALLOC_ROWS):
		rb = win.GetControl(10 + i)
		rb.SetValue(i)
		rb.OnPress(_AllocRowPressed)
		mb = win.GetControl(20 + i)
		mb.SetValue(i)
		mb.OnPress(_AllocMinusPressed)
		pb = win.GetControl(30 + i)
		pb.SetValue(i)
		pb.OnPress(_AllocPlusPressed)

	GemRB.SetVar(ALLOC_SCROLL_VAR, 0)
	sb = win.GetControl(40)
	sb.SetVarAssoc(ALLOC_SCROLL_VAR, 0, 0, 0)
	sb.OnChange(RedrawAllocRows)
	return win


def _SyncAllocScroll():
	win = A["win"]
	if not win:
		return
	max_top = max(0, len(A["items"]) - ALLOC_ROWS)
	cur = GemRB.GetVar(ALLOC_SCROLL_VAR) or 0
	top = max(0, min(cur, max_top))
	GemRB.SetVar(ALLOC_SCROLL_VAR, top)
	sb = win.GetControl(40)
	sb.SetVarAssoc(ALLOC_SCROLL_VAR, top, 0, max_top)
	sb.SetVisible(max_top > 0)


def _CanDec(it):
	return it["val"] > it["min"]


def _CanInc(it):
	if A["pool"] <= 0:
		return False
	if it["max"] is not None and it["val"] >= it["max"]:
		return False
	return True


def RedrawAllocRows():
	win = A["win"]
	if not win:
		return
	items = A["items"]
	top = GemRB.GetVar(ALLOC_SCROLL_VAR) or 0
	for i in range(ALLOC_ROWS):
		idx = top + i
		rb = win.GetControl(10 + i)
		vl = win.GetControl(LBL + 10 + i)
		mb = win.GetControl(20 + i)
		pb = win.GetControl(30 + i)
		if idx < len(items):
			it = items[idx]
			sel = (idx == A["sel"])
			rb.SetVisible(True)
			DSTextFit.SetLabel(rb, it["label"], sel)
			rb.SetState(IE_GUI_BUTTON_SELECTED if sel else IE_GUI_BUTTON_ENABLED)
			vl.SetVisible(True)
			vl.SetText(it["val_text"])
			mb.SetVisible(True)
			mb.SetState(IE_GUI_BUTTON_ENABLED if _CanDec(it) else IE_GUI_BUTTON_DISABLED)
			pb.SetVisible(True)
			pb.SetState(IE_GUI_BUTTON_ENABLED if _CanInc(it) else IE_GUI_BUTTON_DISABLED)
		else:
			rb.SetVisible(False)
			vl.SetText("")
			vl.SetVisible(False)
			mb.SetVisible(False)
			pb.SetVisible(False)


def _AllocRowPressed(btn):
	top = GemRB.GetVar(ALLOC_SCROLL_VAR) or 0
	SelectAllocRow(top + btn.Value)


def _AllocMinusPressed(btn):
	top = GemRB.GetVar(ALLOC_SCROLL_VAR) or 0
	step = THIEF_STEP if A["mode"] == "thief_skills" else 1
	AdjustAlloc(top + btn.Value, -step)


def _AllocPlusPressed(btn):
	top = GemRB.GetVar(ALLOC_SCROLL_VAR) or 0
	step = THIEF_STEP if A["mode"] == "thief_skills" else 1
	AdjustAlloc(top + btn.Value, step)


def SelectAllocRow(idx):
	"""Select allocator row at absolute index idx to show its description."""
	if not (0 <= idx < len(A["items"])):
		return False
	A["sel"] = idx
	_RedrawAlloc()
	return True


def AdjustAlloc(idx, delta):
	"""Adjust allocator row at absolute index idx by delta (clamped to bounds and pool)."""
	if not (0 <= idx < len(A["items"])) or not delta:
		return False
	it = A["items"][idx]
	A["sel"] = idx
	if delta > 0:
		room = A["pool"]
		if it["max"] is not None:
			room = min(room, it["max"] - it["val"])
		take = min(delta, room)
		if take <= 0:
			return False
		it["val"] += take
		A["pool"] -= take
	else:
		give = min(-delta, it["val"] - it["min"])
		if give <= 0:
			return False
		it["val"] -= give
		A["pool"] += give
	_RedrawAlloc()
	return True


def _RedrawAlloc():
	mode = A["mode"]
	if mode == "abilities":
		_RedrawAbilities()
	elif mode == "proficiencies":
		_RedrawProficiencies()
	elif mode == "thief_skills":
		_RedrawThiefSkills()
	elif mode in ("powers", "spells"):
		if mode == "spells":
			A["draft"]["update_limits"](A["items"])
		_RedrawPowers()


def AllocBackPressed():
	cb = A["on_done"]
	_CloseAlloc()
	if cb:
		cb(changed=False)


def AllocDonePressed():
	mode = A["mode"]
	draft = A["draft"]
	if A["pool"] != 0:
		return
	changed = False
	if mode == "abilities":
		vals = [it["val"] for it in A["items"]]
		if draft.get("stats") != vals:
			draft["stats"] = vals
			changed = True
	elif mode == "proficiencies":
		profs = {it["key"]: it["val"] for it in A["items"] if it["val"] > 0}
		if (draft.get("profs") or {}) != profs:
			draft["profs"] = profs
			changed = True
	elif mode == "thief_skills":
		skills = {it["key"]: it["val"] for it in A["items"]}
		if (draft.get("skills") or {}) != skills:
			draft["skills"] = skills
			changed = True
	elif mode in ("powers", "spells"):
		picks = [it["key"] for it in A["items"] if it["val"] > it["min"]]
		if (draft.get(mode) or []) != picks:
			draft[mode] = picks
			changed = True
	cb = A["on_done"]
	_CloseAlloc()
	if cb:
		cb(changed=changed)


def ResetAlloc():
	"""Clear all allocated points back into the pool (proficiencies / thief skills / level-up powers)."""
	if A["mode"] not in ("proficiencies", "thief_skills", "powers", "spells"):
		return
	for it in A["items"]:
		it["val"] = it["min"]   # a level-up's rows start at the PC's current values
	A["pool"] = A["total"]
	_RedrawAlloc()


def OpenLevelUpAlloc(mode, title, draft, items, total, pool, on_done):
	"""The allocator for a level-up (DSLevelUp): `items` start at the PC's values (`min`), `total` new points,
	`pool` of them still free. Done stores the rows into draft["profs"] / draft["skills"] as in chargen, or for
	mode "powers" the picked rows' keys (val above min) into draft["powers"]."""
	A["items"] = items
	A["total"] = total
	A["pool"] = pool
	A["stored"] = None
	win = _OpenAllocBase(mode, title, draft, on_done, [("Reset", ResetAlloc)])
	_RedrawAlloc()
	win.Focus()
	print("[DSCharGen] level-up %s open (%d of %d free)" % (mode, pool, total))
	return win


def _RedrawPowers():
	"""Level-up psionic power picks (DSLevelUp.OpenPowers): a row is one power, valued by rank (0 = not known)."""
	win = A["win"]
	if not win:
		return
	for it in A["items"]:
		it["val_text"] = ("Rank %d" % it["val"]) if it["min"] else ("New" if it["val"] else "")
	_SyncAllocScroll()
	RedrawAllocRows()
	win.GetControl(LBL + 1).SetText("Picks left: %d / %d" % (A["pool"], A["total"]))
	win.GetControl(LBL + 2).SetText("New level: %s" % "/".join(str(x) for x in A["draft"].get("levels") or ()))
	it = A["items"][A["sel"]]
	win.GetControl(50).SetText("%s (%s)\n\n%s" % (it["label"], Rules.DISCIPLINE_NAMES.get(it.get("discipline"), it.get("discipline", "")), it["desc"]))
	win.GetControl(1).SetState(IE_GUI_BUTTON_ENABLED if A["pool"] == 0 else IE_GUI_BUTTON_DISABLED)


# ------------------------------------------------------------------ 4. Abilities

def OpenAbilities(draft, on_done=None):
	race = draft.get("race")
	cls = draft.get("class")
	if not (race and cls):
		if on_done:
			on_done(changed=False)
		return
	kit = draft.get("kit_row")
	mins, maxs, mods = Rules.GetAbilityBounds(race, cls, kit)
	ab_tbl = GemRB.LoadTable("ability")
	cr_tbl = GemRB.LoadTable("abclasrq")
	req_row = kit or cls

	cur = draft.get("stats")
	if cur and len(cur) == 6 and all(mins[i] <= cur[i] <= maxs[i] for i in range(6)):
		vals = list(cur)
	else:
		vals, _ = Rules.RollAbilities(race, cls, kit)

	items = []
	for i, s in enumerate(Rules.STATS):
		name = GemRB.GetString(ab_tbl.GetValue(ab_tbl.GetRowName(i), "NAME_REF", GTV_INT))
		cmin = cr_tbl.GetValue(req_row, "MIN_" + s, GTV_INT)
		items.append({
			"key": s,
			"label": name,
			"val": vals[i],
			"min": mins[i],
			"max": maxs[i],
			"mod": mods[i],
			"cmin": cmin,
			"val_text": str(vals[i]),
		})

	A["items"] = items
	A["pool"] = 0
	A["total"] = sum(vals)
	A["stored"] = None

	win = _OpenAllocBase("abilities", "Abilities", draft, on_done, [
		("Reroll", lambda: RerollAbilities()),   # bound directly, GemRB passes the button as rng
		("Store", StoreAbilities),
		("Recall", RecallAbilities),
	])
	_RedrawAbilities()
	win.Focus()
	print("[DSCharGen] abilities open (total %d)" % A["total"])


def RerollAbilities(rng=None):
	"""Roll fresh DS1 abilities (best of 4 x 4d4+4 + racial mod) and clear pool."""
	if A["mode"] != "abilities":
		return
	draft = A["draft"]
	vals, total = Rules.RollAbilities(draft["race"], draft["class"], draft.get("kit_row"), rng=rng)
	for it, v in zip(A["items"], vals):
		it["val"] = v
	A["pool"] = 0
	A["total"] = total
	_RedrawAbilities()


def StoreAbilities():
	"""Store the current ability scores and unallocated pool for later recall."""
	if A["mode"] != "abilities":
		return
	A["stored"] = ([it["val"] for it in A["items"]], A["pool"])
	_RedrawAbilities()


def RecallAbilities():
	"""Restore the previously stored ability scores and pool."""
	if A["mode"] != "abilities" or A["stored"] is None:
		return
	vals, pool = A["stored"]
	for it, v in zip(A["items"], vals):
		it["val"] = v
	A["pool"] = pool
	A["total"] = sum(vals) + pool
	_RedrawAbilities()


def _RedrawAbilities():
	win = A["win"]
	if not win:
		return
	for it in A["items"]:
		it["val_text"] = str(it["val"])
	_SyncAllocScroll()
	RedrawAllocRows()

	A["total"] = sum(it["val"] for it in A["items"]) + A["pool"]
	win.GetControl(LBL + 1).SetText("Pool: %d  -  Total Roll: %d" % (A["pool"], A["total"]))
	if A["stored"] is not None:
		svals, spool = A["stored"]
		win.GetControl(LBL + 2).SetText("Stored Roll: %d" % (sum(svals) + spool))
		win.GetControl(4).SetState(IE_GUI_BUTTON_ENABLED)
	else:
		win.GetControl(LBL + 2).SetText("No Roll Stored")
		win.GetControl(4).SetState(IE_GUI_BUTTON_DISABLED)

	it = A["items"][A["sel"]]
	mod_str = "%+d" % it["mod"] if it["mod"] else "0"
	lines = [
		"%s (%s): %d" % (it["label"], it["key"], it["val"]),
		"",
		ABILITY_DESC.get(it["key"], ""),
		"",
		"Allowed range: %d - %d" % (it["min"], it["max"]),
		"Racial modifier: %s" % mod_str,
		"Class minimum: %d" % it["cmin"],
		"",
		"Dark Sun roll: best of 4 x (4d4 + 4) + racial mod, floored at class minimum.",
		"Use - / + to redistribute points, or Reroll / Store / Recall below.",
	]
	win.GetControl(50).SetText("\n".join(lines))
	win.GetControl(1).SetState(IE_GUI_BUTTON_ENABLED if A["pool"] == 0 else IE_GUI_BUTTON_DISABLED)


# ------------------------------------------------------------------ 5. Weapon Proficiencies

def OpenProficiencies(draft, on_done=None):
	cls = draft.get("class")
	if not cls:
		if on_done:
			on_done(changed=False)
		return
	kit = draft.get("kit_row")
	_, levels = Rules.GetStartingXPAndLevels(cls)
	pr = Rules.GetProficiencyRules(cls, kit, levels)
	slots = pr["slots"]
	existing = draft.get("profs") or {}

	# Load existing proficiencies if still valid for this class/kit
	caps = {w["row"]: w["cap"] for w in pr["weapons"]}
	use_existing = (
		sum(existing.values()) <= slots
		and all(k in caps and 0 <= v <= caps[k] for k, v in existing.items())
	)

	items = []
	for w in pr["weapons"]:
		val = existing.get(w["row"], 0) if use_existing else 0
		items.append({
			"key": w["row"],
			"label": w["name"],
			"val": val,
			"min": 0,
			"max": w["cap"],
			"desc": w["desc"],
			"stat": w["stat"],
			"val_text": "%d / %d" % (val, w["cap"]),
		})

	A["items"] = items
	A["total"] = slots
	A["pool"] = slots - sum(it["val"] for it in items)
	A["stored"] = None

	win = _OpenAllocBase("proficiencies", "Weapon Proficiencies", draft, on_done, [
		("Reset", ResetAlloc),
	])
	_RedrawProficiencies()
	win.Focus()
	print("[DSCharGen] proficiencies open (%d slots)" % slots)


def _RedrawProficiencies():
	win = A["win"]
	if not win:
		return
	for it in A["items"]:
		it["val_text"] = "%d / %d" % (it["val"], it["max"])
	_SyncAllocScroll()
	RedrawAllocRows()

	draft = A["draft"]
	levels = draft.get("levels") or Rules.GetStartingXPAndLevels(draft["class"])[1]
	lv_str = "/".join(str(x) for x in levels)
	win.GetControl(LBL + 1).SetText("Slots left: %d / %d" % (A["pool"], A["total"]))
	win.GetControl(LBL + 2).SetText("%s level: %s" % ("New" if draft.get("levelup") else "Starting", lv_str))

	it = A["items"][A["sel"]]
	lines = [
		"%s  (%d / %d stars)" % (it["label"], it["val"], it["max"]),
		"",
		it["desc"],
		"",
	]
	if it["max"] == 0:
		lines.append("Not available to this class.")
	else:
		lines.append("Starting cap for this class: %d star%s." % (it["max"], "" if it["max"] == 1 else "s"))
	if draft.get("kit_row") == "GLADIATOR":
		lines.append("Gladiator kit: automatically proficient (1 star) in all weapons; stars here add specialization.")
	win.GetControl(50).SetText("\n".join(lines))
	win.GetControl(1).SetState(IE_GUI_BUTTON_ENABLED if A["pool"] == 0 else IE_GUI_BUTTON_DISABLED)


# ------------------------------------------------------------------ 6. Thief Skills

def _ThiefBonuses(draft, srow):
	"""Return (racial_bonus, dex_bonus, dex_val_or_None) from skillrac.2da and skilldex.2da."""
	race_row = draft.get("race")
	rac = GemRB.LoadTable("skillrac").GetValue(race_row, srow, GTV_INT) if race_row else 0
	stats = draft.get("stats")
	if stats and len(stats) == 6:
		dex = stats[1]
		dkey = str(max(0, min(25, dex)))
		dbon = GemRB.LoadTable("skilldex").GetValue(dkey, srow, GTV_INT)
		return rac, dbon, dex
	return rac, 0, None


def OpenThiefSkills(draft, on_done=None):
	cls = draft.get("class")
	if not cls:
		if on_done:
			on_done(changed=False)
		return
	_, levels = Rules.GetStartingXPAndLevels(cls)
	sr = Rules.GetThiefSkillRules(cls, levels)
	if sr["points"] <= 0:
		if on_done:
			on_done(changed=False)
		return
	points = sr["points"]
	existing = draft.get("skills") or {}
	valid_keys = {sk["row"] for sk in sr["skills"]}
	use_existing = (
		sum(existing.values()) <= points
		and all(k in valid_keys and v >= 0 for k, v in existing.items())
	)

	items = []
	for sk in sr["skills"]:
		val = existing.get(sk["row"], 0) if use_existing else 0
		items.append({
			"key": sk["row"],
			"label": THIEF_SHORT_LABELS.get(sk["row"], sk["name"]),
			"full_name": sk["name"],
			"val": val,
			"min": 0,
			"max": None,   # no per-skill cap: BG2 model (see character-rules)
			"desc": sk["desc"],
			"stat": sk["stat"],
			"val_text": "0%",
		})

	A["items"] = items
	A["total"] = points
	A["pool"] = points - sum(it["val"] for it in items)
	A["stored"] = None

	win = _OpenAllocBase("thief_skills", "Thief Skills", draft, on_done, [
		("Reset", ResetAlloc),
	])
	_RedrawThiefSkills()
	win.Focus()
	print("[DSCharGen] thief_skills open (%d points)" % points)


def _RedrawThiefSkills():
	win = A["win"]
	if not win:
		return
	draft = A["draft"]
	dex_val = None
	for it in A["items"]:
		rac, dbon, dex_val = _ThiefBonuses(draft, it["key"])
		it["rac_bonus"] = rac
		it["dex_bonus"] = dbon
		it["effective"] = max(0, it["val"] + rac + dbon)
		it["val_text"] = "%d%%" % it["effective"]
	_SyncAllocScroll()
	RedrawAllocRows()

	rname = DSCharGen._RaceName(draft.get("race"))
	win.GetControl(LBL + 1).SetText("Points left: %d / %d" % (A["pool"], A["total"]))
	if dex_val is not None:
		win.GetControl(LBL + 2).SetText("%s / DEX %d" % (rname, dex_val))
	else:
		win.GetControl(LBL + 2).SetText("%s / DEX not rolled" % rname)

	it = A["items"][A["sel"]]
	dex_str = "%+d%% (DEX %d)" % (it["dex_bonus"], dex_val) if dex_val is not None else "n/a (roll Abilities)"
	lines = [
		"%s: %d%%" % (it["full_name"], it["effective"]),
		"",
		it["desc"],
		"",
		"Allocated: %d%%" % it["val"],
		"Racial (%s): %+d%%" % (rname, it["rac_bonus"]),
		"Dexterity: %s" % dex_str,
		"",
		"Each +/- adjusts by %d points. Bonuses from race and DEX are applied automatically by the engine." % THIEF_STEP,
	]
	win.GetControl(50).SetText("\n".join(lines))
	win.GetControl(1).SetState(IE_GUI_BUTTON_ENABLED if A["pool"] == 0 else IE_GUI_BUTTON_DISABLED)


# ------------------------------------------------------------------ 7. Psionics (WIN_LIST)

def OpenPsionics(draft, on_done=None):
	cls = draft.get("class")
	if not cls:
		if on_done:
			on_done(changed=False)
		return
	psi_r = Rules.GetPsionicRules(cls)
	valid_spls = {p["spl"] for p in psi_r["powers"]}
	sel = []
	for s in (draft.get("psionics") or []):
		if s in valid_spls and s not in sel and len(sel) < psi_r["count"]:
			sel.append(s)

	L["psi_disc"] = None
	L["psi_sel"] = sel
	L["psi_count"] = psi_r["count"]
	L["psi_focus"] = sel[0] if sel else None

	title = "Psionics" if psi_r["is_psionicist"] else "Psionic Wild Talent"
	win = _OpenBase("psionics", title, draft, on_done, [
		(label, _PsiFilterPressed) for _, label in PSI_FILTERS
	])
	_RedrawPsionics()
	win.Focus()
	print("[DSCharGen] psionics open (need %d)" % psi_r["count"])


def _PsiFilterPressed(btn):
	SetPsionicDiscipline(PSI_FILTERS[btn.Value][0])


def SetPsionicDiscipline(disc):
	"""Filter the psionics list by discipline (None for All, or a key from Rules.DISCIPLINES)."""
	if L["mode"] != "psionics":
		return
	if disc is not None and disc not in Rules.DISCIPLINES:
		return
	L["psi_disc"] = disc
	GemRB.SetVar(SCROLL_VAR, 0)
	_RedrawPsionics()


def _RedrawPsionics():
	win = L["win"]
	if not win:
		return
	draft = L["draft"]
	psi_r = Rules.GetPsionicRules(draft["class"])
	powers = psi_r["powers"]
	by_spl = {p["spl"]: p for p in powers}

	for i, (disc_key, label) in enumerate(PSI_FILTERS):
		fb = win.GetControl(40 + i)
		active = (L["psi_disc"] == disc_key)
		DSTextFit.SetLabel(fb, label, active)
		fb.SetState(IE_GUI_BUTTON_SELECTED if active else IE_GUI_BUTTON_ENABLED)

	shown = [p for p in powers if L["psi_disc"] is None or p["discipline"] == L["psi_disc"]]
	items = []
	for p in shown:
		items.append({
			"label": p["name"],
			"enabled": True,
			"selected": p["spl"] in L["psi_sel"],
			"data": p,
		})
	L["items"] = items
	_SyncScroll()
	RedrawRows()

	role = "Psionicist" if psi_r["is_psionicist"] else "Wild Talent"
	win.GetControl(LBL + 1).SetText("Selected: %d / %d (%s)" % (len(L["psi_sel"]), L["psi_count"], role))

	lines = []
	focus = by_spl.get(L["psi_focus"])
	if focus:
		dname = Rules.DISCIPLINE_NAMES.get(focus["discipline"], focus["discipline"])
		lines.append("%s (%s)" % (focus["name"], dname))
		lines.append("")
		if focus["desc"]:
			lines.append(focus["desc"])
	else:
		if psi_r["is_psionicist"]:
			lines.append("Psionicists begin with 3 psionic powers across any disciplines.")
		else:
			lines.append("Every Dark Sun character begins with 1 psionic wild talent.")
		lines.append("Use the discipline filters above to browse powers.")

	if L["psi_count"] > 1 and len(L["psi_sel"]) >= L["psi_count"]:
		lines.append("")
		lines.append("Maximum powers selected. Click a selected power to deselect it.")

	lines.append("")
	if L["psi_sel"]:
		lines.append("Chosen powers:")
		for spl in L["psi_sel"]:
			p = by_spl.get(spl)
			if p:
				dname = Rules.DISCIPLINE_NAMES.get(p["discipline"], p["discipline"])
				lines.append("  - %s (%s)" % (p["name"], dname))
	else:
		lines.append("Chosen powers: (none)")

	win.GetControl(20).SetText("\n".join(lines))
	can_done = (len(L["psi_sel"]) == L["psi_count"])
	win.GetControl(1).SetState(IE_GUI_BUTTON_ENABLED if can_done else IE_GUI_BUTTON_DISABLED)


# ------------------------------------------------------------------ 8. Portrait & Name (WIN_PORTRAIT)

def _ClosePortrait():
	win = P["win"]
	P["win"] = None
	if win:
		win.Close()


def OpenPortraitName(draft, on_done=None):
	_ClosePortrait()
	P["draft"] = draft
	P["on_done"] = on_done

	all_p = Rules.GetPortraits(None)
	ds1_p = Rules.GetPortraits("DS1")
	ds2_p = Rules.GetPortraits("DS2")
	P["counts"] = {None: len(all_p), "DS1": len(ds1_p), "DS2": len(ds2_p)}
	P["series"] = None
	P["portraits"] = all_p
	cur_port = draft.get("portrait")
	P["index"] = all_p.index(cur_port) if cur_port in all_p else 0
	P["voices"] = Rules.PC_VOICE_SETS.get(1 if draft.get("sex") == "M" else 2, ())
	cur_voice = draft.get("voice")
	P["voice"] = P["voices"].index(cur_voice) if cur_voice in P["voices"] else 0

	win = P["win"] = GemRB.LoadWindow(DSCharGen.WIN_PORTRAIT, "GUICG", WINDOW_CENTER)
	win.AddAlias("WIN_CG_PORTRAIT")
	win.GetControl(LBL + 0).SetText("Portrait & Name")
	win.GetControl(LBL + 2).SetText("Name:")

	b_back = win.GetControl(0)
	DSTextFit.SetLabel(b_back, "Back")
	b_back.OnPress(PortraitBackPressed)
	b_back.MakeEscape()

	b_done = win.GetControl(1)
	DSTextFit.SetLabel(b_done, "Done")
	b_done.OnPress(PortraitDonePressed)

	for i, (_, label) in enumerate(PORTRAIT_SERIES):
		fb = win.GetControl(10 + i)
		DSTextFit.SetLabel(fb, label)
		fb.SetValue(i)
		fb.OnPress(_PortraitFilterPressed)

	b_prev = win.GetControl(13)
	DSTextFit.SetLabel(b_prev, "Prev")
	b_prev.OnPress(PrevPortrait)

	b_next = win.GetControl(14)
	DSTextFit.SetLabel(b_next, "Next")
	b_next.OnPress(NextPortrait)

	win.GetControl(LBL + 3).SetText("Voice:")
	b_voice = win.GetControl(15)
	b_voice.OnPress(NextVoice)
	b_play = win.GetControl(16)
	DSTextFit.SetLabel(b_play, "Play")
	b_play.OnPress(PlayVoiceSample)

	ed = win.GetControl(30)
	ed.SetText(draft.get("name") or "")
	ed.OnChange(_PortraitNameChanged)

	_RedrawPortrait()
	win.Focus()
	ed.Focus()
	print("[DSCharGen] portrait_name open (%d portraits)" % len(all_p))


def _PortraitFilterPressed(btn):
	SetPortraitSeries(PORTRAIT_SERIES[btn.Value][0])


def SetPortraitSeries(series):
	"""Switch portrait set filter (None for All, 'DS1', or 'DS2')."""
	if not P["win"] or series not in (None, "DS1", "DS2"):
		return
	cur_base = P["portraits"][P["index"]] if P["portraits"] else None
	P["series"] = series
	P["portraits"] = Rules.GetPortraits(series)
	if cur_base in P["portraits"]:
		P["index"] = P["portraits"].index(cur_base)
	else:
		P["index"] = 0
	_RedrawPortrait()


def PrevPortrait():
	if not P["win"] or not P["portraits"]:
		return
	P["index"] = (P["index"] - 1) % len(P["portraits"])
	_RedrawPortrait()


def NextPortrait():
	if not P["win"] or not P["portraits"]:
		return
	P["index"] = (P["index"] + 1) % len(P["portraits"])
	_RedrawPortrait()


def _PortraitNameChanged():
	_RedrawPortrait()


def SelectVoice(voice):
	"""Choose a voice set of the draft's sex (e.g. 'female2'; callable from harness) and play its sample."""
	if not P["win"] or voice not in P["voices"]:
		return False
	P["voice"] = P["voices"].index(voice)
	_RedrawPortrait()
	PlayVoiceSample()
	return True


def NextVoice():
	if not P["win"] or not P["voices"]:
		return
	SelectVoice(P["voices"][(P["voice"] + 1) % len(P["voices"])])


def PlayVoiceSample():
	if P["voices"]:
		GemRB.PlaySound(P["voices"][P["voice"]] + VOICE_SAMPLE)


def _RedrawPortrait():
	win = P["win"]
	if not win:
		return
	for i, (skey, label) in enumerate(PORTRAIT_SERIES):
		fb = win.GetControl(10 + i)
		active = (P["series"] == skey)
		cnt = P["counts"].get(skey, 0)
		DSTextFit.SetLabel(fb, "%s (%d)" % (label, cnt), active)
		fb.SetState(IE_GUI_BUTTON_SELECTED if active else IE_GUI_BUTTON_ENABLED)

	ports = P["portraits"]
	if ports:
		base = ports[P["index"]]
		DSCharGen._SetPortrait(win.GetControl(20), base, "L")
		src = "Dark Sun 1" if base.startswith("D1P") else "Dark Sun 2"
		win.GetControl(LBL + 1).SetText("%s  (%d / %d) - %s" % (base, P["index"] + 1, len(ports), src))
	else:
		DSCharGen._SetPortrait(win.GetControl(20), None, "L")
		win.GetControl(LBL + 1).SetText("No portraits available")

	voices = P["voices"]
	b_voice = win.GetControl(15)
	DSTextFit.SetLabel(b_voice, voices[P["voice"]] if voices else "-")
	b_voice.SetState(IE_GUI_BUTTON_ENABLED if len(voices) > 1 else IE_GUI_BUTTON_DISABLED)
	win.GetControl(16).SetState(IE_GUI_BUTTON_ENABLED if voices else IE_GUI_BUTTON_DISABLED)

	name = (win.GetControl(30).QueryText() or "").strip()
	can_done = bool(name and ports)
	win.GetControl(1).SetState(IE_GUI_BUTTON_ENABLED if can_done else IE_GUI_BUTTON_DISABLED)


def PortraitBackPressed():
	cb = P["on_done"]
	_ClosePortrait()
	if cb:
		cb(changed=False)


def PortraitDonePressed():
	win = P["win"]
	if not win or not P["portraits"]:
		return
	name = (win.GetControl(30).QueryText() or "").strip()
	if not name:
		return
	port = P["portraits"][P["index"]]
	draft = P["draft"]
	voice = P["voices"][P["voice"]] if P["voices"] else None
	changed = (draft.get("name") != name or draft.get("portrait") != port or draft.get("voice") != voice)
	draft["name"] = name
	draft["portrait"] = port
	if voice:
		draft["voice"] = voice
	cb = P["on_done"]
	_ClosePortrait()
	if cb:
		cb(changed=changed)
