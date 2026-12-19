# Dark Sun port: custom party formation and BG2-style character creation hub (task chargen-hub).
#
# Uses gemrb/override/guicg.chu + cgwin.png (tools/chargenui.py) and DSCharGenRules.py:
#   Window 0 (WIN_PARTY): 4-slot party formation (Create/Edit/Clear per slot, Quick Party, Back, Begin)
#   Window 1 (WIN_HUB):   BG2-style character hub (8 step buttons + Quick Fill, portrait, summary, Accept)
# Subscreens (Gender/Race, Class, Alignment, Abilities, Proficiencies, Thief Skills, Psionics, Portrait/Name)
# plug into STEP_HANDLERS via RegisterStep(key, handler).
import random

import GemRB
from GUIDefines import *

import DSCharGenRules as Rules
import DSTextFit

WIN_PARTY, WIN_HUB, WIN_LIST, WIN_ALLOC, WIN_PORTRAIT = 0, 1, 2, 3, 4
LBL = 0x10000000
PARTY_SLOTS = 4

STEPS = (
	("gender_race", "Gender & Race"),
	("class", "Class"),
	("alignment", "Alignment"),
	("abilities", "Abilities"),
	("proficiencies", "Proficiencies"),
	("thief_skills", "Thief Skills"),
	("psionics", "Psionics"),
	("portrait_name", "Portrait & Name"),
)

# Diverse defaults for Quick Party / Quick Fill (all legal under DS1 2DAs)
QUICK_PRESETS = (
	("HUMAN", "M", "FIGHTER", None, "Aric", "D1P001"),
	("MUL", "M", "FIGHTER", "GLADIATOR", "Korrak", "D1P061"),
	("ELF", "F", "FIGHTER_MAGE_THIEF", None, "Lyris", "D2P054"),
	("THRI_KREEN", "F", "CLASS13", None, "Chikra", "D2P030"),
)

STEP_HANDLERS = {}

S = {
	"slots": [None, None, None, None],
	"win_party": None,
	"win_hub": None,
	"editing": None,
	"draft": None,
	"note": "",
	"on_back": None,
	"on_begin": None,
}


def RegisterStep(key, handler):
	"""Register a subscreen handler(draft, on_done) for a hub step key."""
	STEP_HANDLERS[key] = handler


def _CopyDraft(d):
	if not d:
		return {}
	out = dict(d)
	if "stats" in out and out["stats"] is not None:
		out["stats"] = list(out["stats"])
	if "profs" in out and out["profs"] is not None:
		out["profs"] = dict(out["profs"])
	if "skills" in out and out["skills"] is not None:
		out["skills"] = dict(out["skills"])
	if "psionics" in out and out["psionics"] is not None:
		out["psionics"] = list(out["psionics"])
	return out


def _RaceName(race_row):
	if not race_row:
		return "-"
	for r in Rules.GetRaces():
		if r["row"] == race_row:
			return r["name"]
	return race_row


def _ClassName(race_row, class_row, kit_row):
	if not class_row:
		return "-"
	if race_row:
		singles, multis = Rules.GetClassesForRace(race_row)
		for c in singles + multis:
			if c["row"] == class_row and c["kit_row"] == kit_row:
				return c["name"]
	return kit_row or class_row


def _AlignName(class_row, kit_row, align_val):
	if align_val is None or not class_row:
		return "-"
	for a in Rules.GetAlignmentsForClass(class_row, kit_row):
		if a["value"] == align_val:
			return a["name"]
	return hex(align_val)


def _SetPortrait(btn, port_base, suffix):
	if port_base:
		btn.SetFlags(IE_GUI_BUTTON_PICTURE | IE_GUI_BUTTON_NO_IMAGE, OP_OR)
		btn.SetPicture(port_base + suffix)
		btn.SetState(IE_GUI_BUTTON_LOCKED)
	else:
		btn.SetFlags(IE_GUI_BUTTON_PICTURE | IE_GUI_BUTTON_NO_IMAGE, OP_NAND)
		btn.SetState(IE_GUI_BUTTON_DISABLED)


def InvalidateAfter(draft, step):
	"""BG2-style invalidation when an earlier step changes."""
	if step == "gender_race":
		race = draft.get("race")
		if race:
			singles, multis = Rules.GetClassesForRace(race)
			legal = {(c["row"], c["kit_row"]) for c in singles + multis}
			if (draft.get("class"), draft.get("kit_row")) not in legal:
				for k in ("class", "kit_row", "alignment", "stats", "profs", "skills", "psionics"):
					draft.pop(k, None)
				return
		draft.pop("stats", None)
	elif step == "class":
		for k in ("alignment", "stats", "profs", "skills", "psionics"):
			draft.pop(k, None)


# ------------------------------------------------------------------ Window 0: Party Formation

def OpenPartyFormation(on_back=None, on_begin=None, reset=False):
	if S["win_hub"]:
		S["win_hub"].Close()
		S["win_hub"] = None
	if S["win_party"]:
		S["win_party"].Close()
		S["win_party"] = None
	if reset:
		S["slots"] = [None, None, None, None]
	S["on_back"] = on_back
	S["on_begin"] = on_begin

	win = S["win_party"] = GemRB.LoadWindow(WIN_PARTY, "GUICG", WINDOW_CENTER)
	win.AddAlias("WIN_CG_PARTY")
	win.GetControl(LBL + 0).SetText("Create Custom Party")
	win.GetControl(LBL + 1).SetText("Build 1 to 4 characters, or use Quick Party for a default group.")

	b_back = win.GetControl(0)
	DSTextFit.SetLabel(b_back, "Back")
	b_back.OnPress(PartyBackPressed)
	b_back.MakeEscape()

	b_quick = win.GetControl(2)
	DSTextFit.SetLabel(b_quick, "Quick Party")
	b_quick.OnPress(QuickPartyPressed)

	b_begin = win.GetControl(1)
	DSTextFit.SetLabel(b_begin, "Begin")
	b_begin.OnPress(PartyBeginPressed)

	for i in range(PARTY_SLOTS):
		b_ed = win.GetControl(20 + i)
		b_ed.SetValue(i)
		b_ed.OnPress(EditSlotPressed)
		b_cl = win.GetControl(30 + i)
		DSTextFit.SetLabel(b_cl, "Clear")
		b_cl.SetValue(i)
		b_cl.OnPress(ClearSlotPressed)

	RedrawParty()
	win.Focus()
	print("[DSCharGen] party formation open")


def RedrawParty():
	win = S["win_party"]
	if not win:
		return
	filled = 0
	for i in range(PARTY_SLOTS):
		d = S["slots"][i]
		pbtn = win.GetControl(10 + i)
		lbl = win.GetControl(LBL + 10 + i)
		b_ed = win.GetControl(20 + i)
		b_cl = win.GetControl(30 + i)
		if d:
			filled += 1
			_SetPortrait(pbtn, d.get("portrait"), "S")
			sex = "Male" if d.get("sex") == "M" else "Female"
			rname = _RaceName(d.get("race"))
			cname = _ClassName(d.get("race"), d.get("class"), d.get("kit_row"))
			aname = _AlignName(d.get("class"), d.get("kit_row"), d.get("alignment"))
			st = d.get("stats") or [0] * 6
			lbl.SetText("%s (%s %s)\n%s - %s\nST %d DX %d CN %d IN %d WS %d CH %d" % (
				d.get("name", "?"), sex, rname, cname, aname,
				st[0], st[1], st[2], st[3], st[4], st[5]))
			DSTextFit.SetLabel(b_ed, "Edit")
			b_cl.SetState(IE_GUI_BUTTON_ENABLED)
		else:
			_SetPortrait(pbtn, None, "S")
			lbl.SetText("Slot %d: (Empty)" % (i + 1))
			DSTextFit.SetLabel(b_ed, "Create")
			b_cl.SetState(IE_GUI_BUTTON_DISABLED)
	win.GetControl(1).SetState(IE_GUI_BUTTON_ENABLED if filled > 0 else IE_GUI_BUTTON_DISABLED)


def EditSlotPressed(btn):
	OpenHub(btn.Value)


def ClearSlotPressed(btn):
	S["slots"][btn.Value] = None
	RedrawParty()


def QuickPartyPressed():
	rng = random.Random(101)
	for i in range(PARTY_SLOTS):
		if S["slots"][i] is None:
			race, sex, cls, kit, name, port = QUICK_PRESETS[i % len(QUICK_PRESETS)]
			S["slots"][i] = Rules.MakeDefaultDraft(race, sex, cls, kit, name, port, rng=rng)
	RedrawParty()


def PartyBackPressed():
	win = S["win_party"]
	S["win_party"] = None
	if win:
		win.Close()
	if S["on_back"]:
		S["on_back"]()


def PartyBeginPressed():
	drafts = [_CopyDraft(d) for d in S["slots"] if d]
	if not drafts:
		return
	win = S["win_party"]
	S["win_party"] = None
	if win:
		win.Close()
	if S["on_begin"]:
		S["on_begin"](drafts)


# ------------------------------------------------------------------ Window 1: Character Hub

def OpenHub(slot_index):
	if S["win_party"]:
		S["win_party"].SetVisible(False)
	if S["win_hub"]:
		S["win_hub"].Close()
	S["editing"] = slot_index
	S["draft"] = _CopyDraft(S["slots"][slot_index])
	S["note"] = ""

	win = S["win_hub"] = GemRB.LoadWindow(WIN_HUB, "GUICG", WINDOW_CENTER)
	win.AddAlias("WIN_CG_HUB")
	win.GetControl(LBL + 0).SetText("Character Generation - Slot %d" % (slot_index + 1))

	b_back = win.GetControl(0)
	DSTextFit.SetLabel(b_back, "Back")
	b_back.OnPress(HubBackPressed)
	b_back.MakeEscape()

	b_reset = win.GetControl(2)
	DSTextFit.SetLabel(b_reset, "Start Over")
	b_reset.OnPress(HubStartOverPressed)

	b_accept = win.GetControl(1)
	DSTextFit.SetLabel(b_accept, "Accept")
	b_accept.OnPress(HubAcceptPressed)

	b_quick = win.GetControl(3)
	DSTextFit.SetLabel(b_quick, "Quick Fill")
	b_quick.OnPress(HubQuickFillPressed)

	for i, (key, title) in enumerate(STEPS):
		b = win.GetControl(10 + i)
		DSTextFit.SetLabel(b, title)
		b.SetValue(i)
		b.OnPress(HubStepPressed)

	RedrawHub()
	win.Focus()
	print("[DSCharGen] hub open for slot %d" % (slot_index + 1))


def _StepDone(d, key):
	if key == "gender_race":
		return bool(d.get("race") and d.get("sex"))
	if key == "class":
		return bool(d.get("class"))
	if key == "alignment":
		return d.get("alignment") is not None
	if key == "abilities":
		return len(d.get("stats") or ()) == 6
	if key == "proficiencies":
		if not d.get("class"):
			return False
		pr = Rules.GetProficiencyRules(d["class"], d.get("kit_row"))
		return sum((d.get("profs") or {}).values()) == pr["slots"]
	if key == "thief_skills":
		if not d.get("class"):
			return False
		sr = Rules.GetThiefSkillRules(d["class"])
		return sr["points"] == 0 or sum((d.get("skills") or {}).values()) == sr["points"]
	if key == "psionics":
		if not d.get("class"):
			return False
		return len(d.get("psionics") or ()) == Rules.GetPsionicRules(d["class"])["count"]
	if key == "portrait_name":
		return bool((d.get("name") or "").strip() and d.get("portrait"))
	return False


def _StepEnabled(d, key):
	if key in ("gender_race", "portrait_name"):
		return True
	if key == "class":
		return bool(d.get("race") and d.get("sex"))
	if key == "thief_skills":
		return bool(d.get("class")) and Rules.GetThiefSkillRules(d["class"])["points"] > 0
	return bool(d.get("class"))


def _FormatSummary(d, errs):
	lines = []
	if S["note"]:
		lines.append(S["note"])
		lines.append("")
	stats = d.get("stats")
	if stats and len(stats) == 6:
		lines.append("Abilities: " + "  ".join("%s %d" % (n, v) for n, v in zip(Rules.STATS, stats)))
	else:
		lines.append("Abilities: (not rolled)")
	cls = d.get("class")
	if cls:
		pr = Rules.GetProficiencyRules(cls, d.get("kit_row"))
		wmap = {w["row"]: w["name"] for w in pr["weapons"]}
		profs = d.get("profs") or {}
		if profs:
			lines.append("Proficiencies: " + ", ".join("%s (%d)" % (wmap.get(k, k), v) for k, v in profs.items() if v))
		else:
			lines.append("Proficiencies: 0 / %d slots" % pr["slots"])
		sr = Rules.GetThiefSkillRules(cls)
		if sr["points"] > 0:
			smap = {sk["row"]: sk["name"] for sk in sr["skills"]}
			sks = d.get("skills") or {}
			if sks:
				lines.append("Thief Skills: " + ", ".join("%s %d" % (smap.get(k, k), v) for k, v in sks.items()))
			else:
				lines.append("Thief Skills: 0 / %d points" % sr["points"])
		psi_r = Rules.GetPsionicRules(cls)
		pmap = {p["spl"]: p["name"] for p in psi_r["powers"]}
		psis = d.get("psionics") or []
		if psis:
			lines.append("Psionics: " + ", ".join(pmap.get(s, s) for s in psis))
		else:
			lines.append("Psionics: 0 / %d" % psi_r["count"])
	lines.append("")
	if errs:
		lines.append("Remaining:")
		for e in errs:
			lines.append("  - " + e)
	else:
		lines.append("Character complete. Press Accept to add to party.")
	return "\n".join(lines)


def RedrawHub():
	win = S["win_hub"]
	if not win:
		return
	d = S["draft"]
	for i, (key, title) in enumerate(STEPS):
		b = win.GetControl(10 + i)
		done = _StepDone(d, key)
		DSTextFit.SetLabel(b, ("* " if done else "") + title)
		b.SetState(IE_GUI_BUTTON_ENABLED if _StepEnabled(d, key) else IE_GUI_BUTTON_DISABLED)

	_SetPortrait(win.GetControl(20), d.get("portrait"), "L")
	sex = {"M": "Male", "F": "Female"}.get(d.get("sex"), "-")
	rname = _RaceName(d.get("race"))
	cname = _ClassName(d.get("race"), d.get("class"), d.get("kit_row"))
	aname = _AlignName(d.get("class"), d.get("kit_row"), d.get("alignment"))
	if d.get("class"):
		xp, levels = Rules.GetStartingXPAndLevels(d["class"])
		lv_str = "/".join(str(x) for x in levels) + " (%d XP)" % xp
	else:
		lv_str = "-"
	win.GetControl(LBL + 20).SetText(
		"Name: %s\nGender: %s\nRace: %s\nClass: %s\nAlignment: %s\nLevel: %s" % (
			d.get("name") or "-", sex, rname, cname, aname, lv_str))

	errs = Rules.ValidateDraft(d)
	ta = win.GetControl(30)
	ta.SetText(_FormatSummary(d, errs))
	win.GetControl(1).SetState(IE_GUI_BUTTON_ENABLED if not errs else IE_GUI_BUTTON_DISABLED)


def HubStepPressed(btn):
	key = STEPS[btn.Value][0]
	handler = STEP_HANDLERS[key]   # DSCharGenScreens.Register() wires every step
	S["note"] = ""
	if S["win_hub"]:
		S["win_hub"].SetVisible(False)
	handler(S["draft"], on_done=_SubscreenDone)


def _SubscreenDone(changed=False):
	win = S["win_hub"]
	if win:
		win.SetVisible(True)
		RedrawHub()
		win.Focus()


def HubQuickFillPressed():
	slot = S["editing"] or 0
	race, sex, cls, kit, name, port = QUICK_PRESETS[slot % len(QUICK_PRESETS)]
	d = S["draft"]
	use_race = d.get("race") or race
	use_sex = d.get("sex") if d.get("sex") and Rules.RaceAllowsSex(use_race, d.get("sex")) else sex
	use_cls = d.get("class") or cls
	use_kit = d.get("kit_row") if d.get("class") else kit
	singles, multis = Rules.GetClassesForRace(use_race)
	if not any(c["row"] == use_cls and c["kit_row"] == use_kit for c in singles + multis):
		use_cls, use_kit = singles[0]["row"], singles[0]["kit_row"]
	use_name = (d.get("name") or "").strip() or name
	use_port = d.get("portrait") or port
	filled = Rules.MakeDefaultDraft(use_race, use_sex, use_cls, use_kit, use_name, use_port, rng=random.Random(200 + slot))
	if d.get("alignment") in {a["value"] for a in Rules.GetAlignmentsForClass(use_cls, use_kit) if a["allowed"]}:
		filled["alignment"] = d["alignment"]
	stats = d.get("stats")
	if stats and len(stats) == 6:
		mins, maxs, _ = Rules.GetAbilityBounds(use_race, use_cls, use_kit)
		if all(mins[i] <= stats[i] <= maxs[i] for i in range(6)):
			filled["stats"] = list(stats)
	profs = d.get("profs")
	if profs:
		pr = Rules.GetProficiencyRules(use_cls, use_kit)
		caps = {w["row"]: w["cap"] for w in pr["weapons"]}
		if sum(profs.values()) == pr["slots"] and all(k in caps and 0 <= v <= caps[k] for k, v in profs.items()):
			filled["profs"] = dict(profs)
	skills = d.get("skills")
	if skills:
		sr = Rules.GetThiefSkillRules(use_cls)
		valid_sk = {sk["row"] for sk in sr["skills"]}
		if sr["points"] > 0 and sum(skills.values()) == sr["points"] and all(k in valid_sk and v >= 0 for k, v in skills.items()):
			filled["skills"] = dict(skills)
	psis = d.get("psionics")
	if psis:
		psi_r = Rules.GetPsionicRules(use_cls)
		valid_psi = {p["spl"] for p in psi_r["powers"]}
		if len(psis) == psi_r["count"] and len(set(psis)) == len(psis) and all(s in valid_psi for s in psis):
			filled["psionics"] = list(psis)
	S["draft"] = filled
	S["note"] = ""
	RedrawHub()


def HubStartOverPressed():
	S["draft"] = {}
	S["note"] = ""
	RedrawHub()


def HubBackPressed():
	win = S["win_hub"]
	S["win_hub"] = None
	S["editing"] = None
	S["draft"] = None
	if win:
		win.Close()
	if S["win_party"]:
		S["win_party"].SetVisible(True)
		RedrawParty()
		S["win_party"].Focus()


def HubAcceptPressed():
	if Rules.ValidateDraft(S["draft"]):
		return
	S["slots"][S["editing"]] = _CopyDraft(S["draft"])
	HubBackPressed()


import DSCharGenScreens
DSCharGenScreens.Register()
