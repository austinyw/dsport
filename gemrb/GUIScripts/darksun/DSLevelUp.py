# Dark Sun port: level-up (task rules-level-up-all-classes).
#
# BG2's way (port decision "Level-up": a button and a screen), built at runtime: the demo pack has no GUIREC
# window 3 that the shared LevelUp.py loads. The record window (DSRecord) shows a Level Up button when the PC's
# XP reaches a new level; it opens a DS stone window with the gains, and buttons for the new proficiency slots
# and thief points (chargen's allocator, DSCharGenScreens.OpenLevelUpAlloc). Done applies everything.
#
# Psionic powers (task levelup-training-powers-spells): DS1's Training box gives one pick per psionicist level
# (psionics.md "Level-up": WIND 17501 "PICK A PSIONIC POWER", a new power of any discipline or a known one a rank
# higher). A pick is a new power or a known one's rank + 1 (DSPsionics.RaiseRank; the Powers button, the same
# allocator, one pick per power a level-up), at most as many picks as rows that can take one. DS1 gives no spell picks to take over: the port keeps BG2's spellbook (a preserver
# learns from scrolls, a priest knows every spell of its levels; ds-spell-known-casts rejected).
#
# The numbers come from the port's tables by the rules pregens.py writes them with (character-rules: best member
# THAC0 and saves at its level, racial saves at CON), not through the shared LevelUp.py's LUCommon calls: a dual's
# old class stays inactive and gives no HP until the new class passes it (as BG2), and the HP roll happens once,
# when the window opens, so the window shows what Done applies.
#
#   Members(pc)   -> [{row, stat, level, active}]: the classes in the class row's order (IE_LEVEL..3)
#   Plan(pc)      -> the gains, or None when no class levels (HP rolled here, once)
#   CanLevelUp(pc)
#   Commit(pc, plan, profs=None, skills=None, powers=None)   apply a plan (scenarios call it with the picks)
#   Open(pc) / Close()
import GemRB
import GUICommon
import DSUIMix
from GUIDefines import *
from ie_stats import (IE_LEVEL, IE_LEVEL2, IE_LEVEL3, IE_CLASS, IE_XP, IE_MC_FLAGS, IE_RACE, IE_CON, IE_DEX,
                      IE_STR, IE_INT, IE_WIS, IE_CHR, IE_TOHIT, IE_LORE, IE_MAXHITPOINTS, IE_HITPOINTS, IE_SAVEVSDEATH,
                      MC_WAS_ANY_CLASS)

WIN_ID = DSUIMix.WINDOW_IDS["WIN_LVLUP"]
W, H = 680, 520
PAD = 30
BTN_W, BTN_H = 130, 40
TITLE_ID, NEWS_ID = 1, 2
PROFS_ID, SKILLS_ID, DONE_ID, CANCEL_ID, POWERS_ID = 20, 21, 22, 23, 24
ELEMENT_ID = 25
SPELLS_ID = 26
PSIONICIST = "CLASS13"   # the psionicist's class row (character-rules: the spare slot CLASS13)
YELLOW = {'r': 255, 'g': 230, 'b': 40}
LEVEL_STATS = (IE_LEVEL, IE_LEVEL2, IE_LEVEL3)
SAVE_NAMES = ("Paralysis, Poison, Death", "Rod, Staff, Wand", "Petrification, Polymorph", "Breath Weapon", "Spell")

S = {"pc": 0, "plan": None, "profs": None, "skills": None, "powers": None}


def _T(name):
	return GemRB.LoadTable(name)


def ClassRow(pc):
	import DSRecord
	return DSRecord.ClassRow(pc)


def Members(pc):
	"""-> [{row, stat, level, active}] in the class row's order. A dual's old class (MC_WAS_* in IE_MC_FLAGS)
	is inactive: it does not level, and the new class gets all the XP."""
	C = _T("classes")
	row = ClassRow(pc)
	if not row:
		return []
	names = row.split("_") if C.GetValue(row, "MULTI", GTV_INT) else [row]
	was = GemRB.GetPlayerStat(pc, IE_MC_FLAGS) & MC_WAS_ANY_CLASS
	out = []
	for k, m in enumerate(names[:3]):
		old = bool(was) and C.GetValue(m, "MC_WAS_ID", GTV_INT) == was
		out.append({"row": m, "stat": LEVEL_STATS[k], "level": GemRB.GetPlayerStat(pc, LEVEL_STATS[k]),
		            "active": not old})
	return out


def LevelForXP(row, xp):
	"""-> the level `xp` gives class `row` (xplevel.2da: its columns end at the level cap)."""
	X = _T("xplevel")
	lv = 1
	for i in range(1, X.GetColumnCount()):
		if xp >= X.GetValue(row, str(i + 1), GTV_INT):
			lv = i + 1
	return lv


def NewLevels(pc, members=None):
	"""-> [new level] per member: XP split evenly over a multi's members; a dual's new class takes it all."""
	members = members or Members(pc)
	active = [m for m in members if m["active"]]
	share = GemRB.GetPlayerStat(pc, IE_XP) // max(1, len(active))
	return [max(m["level"], LevelForXP(m["row"], share)) if m["active"] else m["level"] for m in members]


def CanLevelUp(pc):
	try:
		members = Members(pc)
		return any(n > m["level"] for m, n in zip(members, NewLevels(pc, members)))
	except Exception as e:   # never break the caller's window over a PC without a DS class
		print("[DSLevelUp] CanLevelUp(%d): %s" % (pc, e))
		return False


def _hp_gain(pc, members, levels):
	"""Rolled hit points, per class and level, as LUCommon.SetupHP at a rolling slider (DSCharGenRules): the
	class's HP table row (level-1) dice + bonus, the CON minimum roll, a multi's roll divided by its member
	count (at least 1). A dual gains HP only for new-class levels above the old class's level."""
	C = _T("classes")
	minroll = _T("hpconbon").GetValue(GemRB.GetPlayerStat(pc, IE_CON) - 1, 2)
	active = [m for m in members if m["active"]]
	div = float(len(active))
	floor = max([m["level"] for m in members if not m["active"]] or [0])
	total = 0
	for m, new in zip(members, levels):
		if not m["active"]:
			continue
		T = _T(C.GetValue(m["row"], "HP", GTV_STR))
		for lv in range(max(m["level"], floor), new):
			lv = min(lv, T.GetRowCount() - 1)
			sides, rolls, bonus = (T.GetValue(lv, i, GTV_INT) for i in range(3))
			if rolls:
				roll = GemRB.Roll(rolls, sides, bonus)
				if minroll > 1 and roll - bonus < minroll < sides:
					roll = minroll + bonus
			else:
				roll = bonus
			total += max(1, int(roll / div + 0.5))
	return total


def Thac0(members, levels):
	"""-> the best THAC0.2DA value over the classes at their levels (a dual's old class included)."""
	T = _T("thac0")
	return min(T.GetValue(m["row"], str(min(lv, T.GetColumnCount() )), GTV_INT) for m, lv in zip(members, levels)
	           if lv > 0)


def Saves(pc, members, levels):
	"""-> the five saves: the best class SAVE table value at its level (column level-1), minus the race's
	SAVE table at CON (as pregens.py writes them)."""
	C, R = _T("classes"), _T("races")
	out = []
	tables = [(_T(C.GetValue(m["row"], "SAVE", GTV_STR)), lv) for m, lv in zip(members, levels) if lv > 0]
	race = R.GetRowName(R.FindValue("ID", GemRB.GetPlayerStat(pc, IE_RACE)))
	rs = R.GetValue(race, "SAVE", GTV_STR)
	RT = _T(rs) if rs not in ("*", "-1", "0") else None
	con = GemRB.GetPlayerStat(pc, IE_CON, 1) - 1
	for row in range(5):
		v = min(t.GetValue(row, min(lv, t.GetColumnCount()) - 1, GTV_INT) for t, lv in tables)
		if RT:
			v -= RT.GetValue(row, min(con, RT.GetColumnCount() - 1), GTV_INT)
		out.append(v)
	return out


def ProfSlots(row, levels):
	P = _T("profs")
	return P.GetValue(row, "FIRST_LEVEL", GTV_INT) + (max(levels) - 1) // max(1, P.GetValue(row, "RATE", GTV_INT))


def ThiefPoints(row, members, old, new):
	"""-> skills.2da RATE points per new thief level."""
	for m, a, b in zip(members, old, new):
		if m["row"] == "THIEF" and m["active"]:
			S_ = _T("skills")
			col = row if S_.GetColumnIndex(row) is not None else "THIEF"
			return S_.GetValue("RATE", col, GTV_INT) * (b - a)
	return 0


def Powers(pc):
	"""-> [{spl, name, discipline, desc, known}] every psionic power of dspsion.2da, in its order."""
	from GUIDefines import IE_SPELL_TYPE_INNATE
	known = {GemRB.GetKnownSpell(pc, IE_SPELL_TYPE_INNATE, 0, i)["SpellResRef"].upper()
	         for i in range(GemRB.GetKnownSpellsCount(pc, IE_SPELL_TYPE_INNATE, 0))}
	T = _T("dspsion")
	out = []
	for i in range(T.GetRowCount()):
		row = T.GetRowName(i)
		spl = T.GetValue(row, "SPL", GTV_STR).upper()
		out.append({"spl": spl, "name": GemRB.GetString(T.GetValue(row, "NAME_REF", GTV_INT)),
		            "discipline": T.GetValue(row, "DISCIPLINE", GTV_STR),
		            "desc": GemRB.GetString(T.GetValue(row, "DESC_REF", GTV_INT)), "known": spl in known})
	return out


def PowerPicks(pc, members, old, new):
	"""DS1's Training: one psionic power pick per psionicist level gained, at most the rows that can take one (a
	new power, or a known one below DSPsionics.MAX_RANK)."""
	gained = sum(b - a for m, a, b in zip(members, old, new) if m["row"] == PSIONICIST)
	return min(gained, len([it for it in PowerItems(pc) if it["max"] > it["min"]])) if gained else 0


def _wizard_plan(pc, members, new):
	"""DS2 grants one unknown spell per new preserver high (DSUN.EXE 0x957b8)."""
	from ie_restype import RES_2DA
	for m, level in zip(members, new):
		if m["row"] != "MAGE" or level <= m["level"] or not GemRB.HasResource("dswizard", RES_2DA):
			continue
		import DSSpellbook
		high = max(m["level"], GemRB.GetPlayerStat(pc, m["stat"], 1), GemRB.GetGameVar("DSWIZ%d" % pc))
		known = {ref.upper() for lv in range(9) for ref in DSSpellbook.Known(pc, IE_SPELL_TYPE_WIZARD, lv)}
		book = _T("dswizard")
		choices = {book.GetRowName(i).upper(): book.GetValue(i, 0, GTV_INT)
		           for i in range(book.GetRowCount()) if book.GetRowName(i).upper() not in known}
		limits = []
		for n in range(high + 1, level + 1):
			# 0x97e9c: odd levels above 9 open a slot before the picker opens the page.
			page = (n + 1) // 2 if n < 10 else n // 2
			if sum(lv <= page for lv in choices.values()) > len(limits):
				limits.append(page)
		return max(high, level), limits, {ref: lv for ref, lv in choices.items() if limits and lv <= limits[-1]}
	return 0, [], {}


def _fits(pages, limits):
	# Assign the highest spells to the latest gains, even when selected first.
	return len(pages) <= len(limits) and all(
		page <= limit for page, limit in zip(sorted(pages, reverse=True), reversed(limits)))


def Plan(pc):
	"""-> {'members', 'old', 'new', 'hp', 'thac0', 'saves', 'profs', 'skills', 'lore', 'powers'} or None (nothing
	to gain)."""
	members = Members(pc)
	new = NewLevels(pc, members)
	old = [m["level"] for m in members]
	if new == old:
		return None
	row = ClassRow(pc)
	act_old = [m["level"] for m in members if m["active"]]
	act_new = [n for m, n in zip(members, new) if m["active"]]
	plan = {"members": members, "old": old, "new": new, "hp": _hp_gain(pc, members, new),
	        "thac0": min(GemRB.GetPlayerStat(pc, IE_TOHIT, 1), Thac0(members, new)),
	        "saves": [min(GemRB.GetPlayerStat(pc, IE_SAVEVSDEATH + i, 1), v) for i, v in enumerate(Saves(pc, members, new))],
	        "profs": max(0, ProfSlots(row, act_new) - ProfSlots(row, act_old)),
	        "skills": ThiefPoints(row, members, old, new),
	        # lore.2da RATE per gained level of each class (party-lore-rule; LUCommon.SetupLore's rule)
	        "lore": sum(_T("lore").GetValue(m["row"], "RATE", GTV_INT) * (b - a) for m, a, b in zip(members, old, new)),
	        "powers": PowerPicks(pc, members, old, new)}
	import DSSpellbook
	pages = DSSpellbook.PriestPages(pc, members, new)
	plan["pages"] = pages
	plan["high"], plan["limits"], plan["wizard"] = _wizard_plan(pc, members, new)
	plan["spells"] = len(plan["limits"])
	plan["element"] = next(iter(pages)) if len(pages) == 1 else None
	print("[DSLevelUp] plan PC %d %s: levels %s -> %s, HP +%d, THAC0 %d, saves %s, prof slots +%d, thief points +%d, "
	      "power picks +%d" % (pc, row, old, new, plan["hp"], plan["thac0"], plan["saves"], plan["profs"],
	                           plan["skills"], plan["powers"]))
	return plan


def Commit(pc, plan, profs=None, skills=None, powers=None, spells=None):
	"""Apply `plan`: levels, max and current HP, THAC0, lore, saves, the picked proficiency stars ({weapprof row:
	stars}), thief skill values ({skills row: base value}) and psionic powers ([SPL]; learned as chargen teaches
	them, DSPsionics readies them on first sight), then the classes' spell slots."""
	if plan["pages"] and not plan["element"]:
		raise ValueError("Choose a priest element before Training")
	spells = spells or []
	if (len(spells) != plan["spells"] or len(set(spells)) != len(spells)
	        or not _fits([plan["wizard"].get(ref, 99) for ref in spells], plan["limits"])):
		raise ValueError("Choose one available spell per preserver level")
	for m, n in zip(plan["members"], plan["new"]):
		GemRB.SetPlayerStat(pc, m["stat"], n)
	GemRB.SetPlayerStat(pc, IE_MAXHITPOINTS, GemRB.GetPlayerStat(pc, IE_MAXHITPOINTS, 1) + plan["hp"])
	GemRB.SetPlayerStat(pc, IE_HITPOINTS, GemRB.GetPlayerStat(pc, IE_HITPOINTS, 1) + plan["hp"])
	GemRB.SetPlayerStat(pc, IE_TOHIT, plan["thac0"])
	GemRB.SetPlayerStat(pc, IE_LORE, GemRB.GetPlayerStat(pc, IE_LORE, 1) + plan["lore"])
	for i, v in enumerate(plan["saves"]):
		GemRB.SetPlayerStat(pc, IE_SAVEVSDEATH + i, v)
	W_ = _T("weapprof")
	for wrow, stars in (profs or {}).items():
		stat = W_.GetValue(wrow, "ID", GTV_INT)
		if stars > GemRB.GetPlayerStat(pc, stat) & 7:
			GemRB.ApplyEffect(pc, "Proficiency", stars, stat)
	S_ = _T("skills")
	for srow, val in (skills or {}).items():
		GemRB.SetPlayerStat(pc, S_.GetValue(srow, "ID", GTV_INT), val)
	known = {p["spl"] for p in Powers(pc) if p["known"]}
	for spl in (powers or [])[:plan["powers"]]:
		if spl.upper() in known:   # a known power studied again: a rank higher
			import DSPsionics
			DSPsionics.RaiseRank(pc, spl.upper())
			continue
		GemRB.LearnSpell(pc, spl, 0)
		print("[DSLevelUp] PC %d learned power %s" % (pc, spl))
	import DSSpellbook
	DSSpellbook.SetupSlots(pc)
	if plan["high"]:
		GemRB.SetGlobal("DSWIZ%d" % pc, "GLOBAL", plan["high"])
		for ref in spells:
			GemRB.LearnSpell(pc, ref, 0)
	DSSpellbook.LearnPriestPages(pc, plan["pages"], plan["element"])
	print("[DSLevelUp] PC %d now %s" % (pc, [GemRB.GetPlayerStat(pc, s) for s in LEVEL_STATS]))


# ------------------------------------------------------------------ allocator drafts

def _screens():
	"""DSCharGenScreens, imported through DSCharGen as chargen does (a direct first import is circular)."""
	import DSCharGen, DSCharGenScreens
	return DSCharGenScreens


def _draft(pc):
	st = lambda s: GemRB.GetPlayerStat(pc, s, 1)
	R = _T("races")
	return {"class": ClassRow(pc), "race": R.GetRowName(R.FindValue("ID", st(IE_RACE))), "levelup": True,
	        "levels": S["plan"]["new"],
	        # chargen's order (DSCharGenScreens._ThiefBonuses reads DEX at index 1)
	        "stats": [st(IE_STR), st(IE_DEX), st(IE_CON), st(IE_INT), st(IE_WIS), st(IE_CHR)]}


def ProfItems(pc):
	"""Allocator rows: every weapon, from the current stars (min) up to profsmax OTHER_LEVELS and the class's
	weapprof cap."""
	row = ClassRow(pc)
	W_, PM = _T("weapprof"), _T("profsmax")
	kit = GUICommon.GetKitIndex(pc)
	# a gladiator's column (kitlist ROWNAME), only while it is a single-class one: a dual from gladiator keeps the kit
	K = _T("kitlist")
	prow = K.GetValue(kit, K.GetColumnIndex("ROWNAME"), GTV_STR) if kit and "_" not in row else row
	most = PM.GetValue(row, "OTHER_LEVELS", GTV_INT)
	items = []
	for i in range(W_.GetRowCount()):
		wrow = W_.GetRowName(i)
		stat = W_.GetValue(wrow, "ID", GTV_INT)
		cur = (S["profs"] or {}).get(wrow, GemRB.GetPlayerStat(pc, stat) & 7)
		have = GemRB.GetPlayerStat(pc, stat) & 7
		cap = max(have, min(most, W_.GetValue(wrow, prow, GTV_INT)))
		items.append({"key": wrow, "label": GemRB.GetString(W_.GetValue(wrow, "NAME_REF", GTV_INT)), "val": cur,
		              "min": have, "max": cap, "desc": GemRB.GetString(W_.GetValue(wrow, "DESC_REF", GTV_INT)),
		              "stat": stat, "val_text": ""})
	return items


def SkillItems(pc):
	Scr = _screens()
	S_ = _T("skills")
	items = []
	for i in range(2, S_.GetRowCount()):
		srow = S_.GetRowName(i)
		stat = S_.GetValue(srow, "ID", GTV_INT)
		have = GemRB.GetPlayerStat(pc, stat, 1)
		name = GemRB.GetString(S_.GetValue(srow, "CAP_REF", GTV_INT))
		items.append({"key": srow, "label": Scr.THIEF_SHORT_LABELS.get(srow, name), "full_name": name,
		              "val": (S["skills"] or {}).get(srow, have), "min": have, "max": None,
		              "desc": GemRB.GetString(S_.GetValue(srow, "DESC_REF", GTV_INT)), "stat": stat, "val_text": ""})
	return items


def OpenProfs():
	Scr = _screens()
	pc, plan = S["pc"], S["plan"]
	draft = _draft(pc)
	items = ProfItems(pc)
	pool = plan["profs"] - sum(it["val"] - it["min"] for it in items)

	def done(changed=False):
		if "profs" in draft:
			S["profs"] = draft["profs"]
		_Refresh()
	Scr.OpenLevelUpAlloc("proficiencies", "Weapon Proficiencies", draft, items, plan["profs"], pool, done)


def OpenSkills():
	Scr = _screens()
	pc, plan = S["pc"], S["plan"]
	draft = _draft(pc)
	items = SkillItems(pc)
	pool = plan["skills"] - sum(it["val"] - it["min"] for it in items)

	def done(changed=False):
		if "skills" in draft:
			S["skills"] = draft["skills"]
		_Refresh()
	Scr.OpenLevelUpAlloc("thief_skills", "Thief Skills", draft, items, plan["skills"], pool, done)


def PowerItems(pc):
	"""Allocator rows: every psionic power, valued by rank; a known one from its rank (min) to a rank higher (below
	DSPsionics.MAX_RANK), a new one 0..1. One pick per row a level-up."""
	import DSPsionics
	got = S["powers"] or []
	items = []
	for p in Powers(pc):
		have = DSPsionics.Rank(pc, p["spl"]) if p["known"] else 0
		items.append({"key": p["spl"], "label": p["name"], "val": have + (p["spl"] in got), "min": have,
		              "max": min(have + 1, DSPsionics.MAX_RANK), "desc": p["desc"], "discipline": p["discipline"],
		              "stat": 0, "val_text": ""})
	return items


def OpenPowers():
	Scr = _screens()
	pc, plan = S["pc"], S["plan"]
	draft = _draft(pc)
	items = PowerItems(pc)
	pool = plan["powers"] - sum(it["val"] - it["min"] for it in items)

	def done(changed=False):
		if "powers" in draft:
			S["powers"] = draft["powers"]
		_Refresh()
	Scr.OpenLevelUpAlloc("powers", "Psionic Powers", draft, items, plan["powers"], pool, done)


def OpenSpells():
	import DSSpellbook
	plan = S["plan"]
	draft = _draft(S["pc"])
	items = []
	for ref, page in plan["wizard"].items():
		spell = GemRB.GetSpell(ref, 1)
		items.append({"key": ref, "label": "%d. %s" % (page, DSSpellbook._name(ref)),
		              "page": page, "val": int(ref in S["spells"]), "min": 0, "max": 1,
		              "desc": GemRB.GetString(spell["SpellDesc"]), "discipline": "Preserver"})

	def update_limits(rows):
		pages = [it["page"] for it in rows if it["val"]]
		for it in rows:
			it["max"] = int(it["val"] or _fits(pages + [it["page"]], plan["limits"]))

	def done(changed=False):
		if changed:
			S["spells"] = draft["spells"]
		_Refresh()

	draft["update_limits"] = update_limits
	_screens().OpenLevelUpAlloc("spells", "Preserver Spells", draft, items, plan["spells"],
	                            plan["spells"] - len(S["spells"]), done)


# ------------------------------------------------------------------ window

def _spent(kind):
	plan = S["plan"]
	if not plan[kind]:
		return True
	if kind in ("powers", "spells"):
		return len(S[kind] or []) == plan[kind]
	items = (ProfItems if kind == "profs" else SkillItems)(S["pc"])
	got = S[kind] or {}
	return sum(max(0, got.get(it["key"], it["min"]) - it["min"]) for it in items) == plan[kind]


def News(pc, plan):
	import DSRecord
	names = [n for n, _ in DSRecord.Classes(pc)]
	lines = []
	for name, m, a, b in zip(names, plan["members"], plan["old"], plan["new"]):
		if b > a:
			lines.append("%s: level %d -> %d" % (name, a, b))
		elif not m["active"]:
			lines.append("%s %d (inactive)" % (name, a))
	lines += ["", "Hit Points: +%d" % plan["hp"], "THAC0: %d" % plan["thac0"], "",
	          "SAVING THROWS"] + ["%s: %d" % (n, v) for n, v in zip(SAVE_NAMES, plan["saves"])]
	if plan["profs"]:
		lines += ["", "Proficiency slots to assign: %d" % plan["profs"]]
	if plan["skills"]:
		lines += ["Thief skill points to assign: %d" % plan["skills"]]
	if plan["powers"]:
		lines += ["Psionic powers to pick: %d" % plan["powers"]]
	return "\n".join(lines)


def CycleElement():
	plan = S["plan"]
	choices = list(plan["pages"])
	old = plan["element"]
	plan["element"] = choices[(choices.index(old) + 1) % len(choices)] if old else choices[0]
	_Refresh()


def _Refresh():
	win = GemRB.GetView("WIN_LVLUP")
	if not win:
		return
	plan = S["plan"]
	win.GetControl(PROFS_ID).SetVisible(bool(plan["profs"]))
	win.GetControl(SKILLS_ID).SetVisible(bool(plan["skills"]))
	win.GetControl(POWERS_ID).SetVisible(bool(plan["powers"]))
	ok = _spent("profs") and _spent("skills") and _spent("powers") and _spent("spells")
	if plan["spells"]:
		win.GetControl(SPELLS_ID).SetText("Spells %d/%d" % (len(S["spells"]), plan["spells"]))
	if len(plan["pages"]) > 1:
		import DSSpellbook
		win.GetControl(ELEMENT_ID).SetText(DSSpellbook.ELEMENTS.get(plan["element"], "Pick element"))
		ok = ok and bool(plan["element"])
	win.GetControl(DONE_ID).SetState(IE_GUI_BUTTON_ENABLED if ok else IE_GUI_BUTTON_DISABLED)
	win.Focus()


def _button(win, cid, x, y, text, action):
	import DSRecord   # the record's gold-framed text button, same size
	return DSRecord._button(win, cid, x, y, text, action)


def _create():
	sw, sh = GemRB.GetSystemVariable(SV_WIDTH), GemRB.GetSystemVariable(SV_HEIGHT)
	w, h = min(W, sw), min(H, sh)
	win = GemRB.CreateView(WIN_ID, 255, DSUIMix.Above(w, h))
	win.AddAlias("WIN_LVLUP")
	DSUIMix.Frame(win)
	inner = w - DSUIMix.RIM
	title = win.CreateLabel(TITLE_ID, PAD, 20, inner - 2 * PAD, 34, "NORMAL", "",
	                        IE_FONT_ALIGN_CENTER | IE_FONT_ALIGN_MIDDLE | IE_FONT_SINGLE_LINE)
	title.SetColor(YELLOW)
	by = h - DSUIMix.RIM - BTN_H - 14
	news = win.CreateLabel(NEWS_ID, PAD, 64, inner - 2 * PAD, by - 74, "NORMAL", "", IE_FONT_ALIGN_LEFT | IE_FONT_ALIGN_TOP)
	news.SetFlags(IE_GUI_VIEW_IGNORE_EVENTS, OP_OR)
	step = (inner - 2 * PAD - BTN_W) // 3
	# Powers sits top right, beside the gains' short lines: the bottom row already holds four buttons at this width
	_button(win, POWERS_ID, inner - PAD - BTN_W, 64, "Powers", OpenPowers)
	if S["plan"]["spells"]:
		_button(win, SPELLS_ID, inner - PAD - BTN_W, 160, "Spells", OpenSpells)
	if len(S["plan"]["pages"]) > 1:
		_button(win, ELEMENT_ID, inner - PAD - BTN_W, 112, "Pick element", CycleElement)
	_button(win, PROFS_ID, PAD, by, "Proficiencies", OpenProfs)
	_button(win, SKILLS_ID, PAD + step, by, "Thief Skills", OpenSkills)
	_button(win, DONE_ID, PAD + 2 * step, by, "Done", Done)
	_button(win, CANCEL_ID, PAD + 3 * step, by, "Cancel", Close).MakeEscape()
	return win


def Open(pc=None):
	"""Open the level-up window on `pc` (default: the first selected PC); -> the window, or None when the PC
	cannot level."""
	if pc is None:
		pc = GemRB.GameGetFirstSelectedPC() or 1
	plan = Plan(pc)
	if not plan:
		print("[DSLevelUp] PC %d cannot level" % pc)
		return None
	S.update(pc=pc, plan=plan, profs=None, skills=None, powers=None, spells=[])
	win = GemRB.GetView("WIN_LVLUP") or _create()
	win.GetControl(TITLE_ID).SetText("Level Up: " + GemRB.GetPlayerName(pc, 1))
	win.GetControl(NEWS_ID).SetText(News(pc, plan))
	_Refresh()
	print("[DSLevelUp] opened on PC %d" % pc)
	return win


def Close():
	win = GemRB.GetView("WIN_LVLUP")
	if win:
		win.Close()
		print("[DSLevelUp] closed")
	S["plan"] = None


def Done():
	if S["plan"] and S["plan"]["pages"] and not S["plan"]["element"]:
		return
	if not S["plan"] or not (_spent("profs") and _spent("skills") and _spent("powers") and _spent("spells")):
		return
	pc = S["pc"]
	Commit(pc, S["plan"], S["profs"], S["skills"], S["powers"], S["spells"])
	Close()
	import DSRecord
	if GemRB.GetView("WIN_REC"):
		DSRecord.Open(pc)


def Install():
	"""DSUIMix.Install: the shared LUCommon.CanLevelUp (PortraitWindow, GUIREC) answers as this window does
	(the shared one raised on actors without a class row: the harness's CanLevelUp traceback filter)."""
	import LUCommon
	LUCommon.CanLevelUp = CanLevelUp
	print("[DSLevelUp] installed")
