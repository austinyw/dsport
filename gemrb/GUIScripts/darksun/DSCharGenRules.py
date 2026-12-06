# Dark Sun port: pure-2DA character creation rules and PC finalizer (task chargen-tables).
#
# All DS1 chargen screens (DSCharGen.py / DSCharGenScreens.py) and SetupGame.py read rules from the native
# 2DAs written by tools/rules.py and tools/pregens.py through this module:
#   races.2da       8 DS1 races, SEXES (mul male-only, thri-kreen female-only), CANDUAL, SAVE
#   classes.2da     single classes + multi-class combos, race legality columns, MULTI bitmask, ID
#   kitlist.2da     gladiator kit (fighter kit, UNUSABLE/IE_KIT 0x40000, CLABGLAD); kitless PCs get IE_KIT 0
#   aligns.2da      9 alignments (NAME_REF, DESC_REF, VALUE, COLNAME, USABILITY)
#   alignmnt.2da    class alignment legality (druids True Neutral; all other DS1 classes any)
#   abracerq/abracead/abclasrq.2da   ability roll bounds (DS1: best of 4 x 4d4+4 + racial mod)
#   clskills/xplevel.2da             starting XP and levels (single level 3; multi 2/2 or 2/2/3)
#   profs/profsmax/weapprof.2da      starting proficiency slots and star caps
#   skills.2da                       thief skill points (40 + 25 * (thief_level - 1)) and stat IDs
#   dspsion.2da                      all 34 DS1 psionic powers (DSPS139..172) across 3 disciplines
#   pictures.2da                     DS1 (D1P*) and DS2 (D2P*) portrait sets
#
# Also patches GUICommon.IsDualClassed so its multi-class bit scan reaches CLASS13 (psionicist, ID 22, bit 21)
# instead of stopping at bit 15.
import random

import GemRB
import CommonTables
import GUICommon
import LUCommon
from GUIDefines import GTV_INT, GTV_STR
from ie_restype import RES_BMP, RES_SPL
from ie_stats import (
	IE_ALIGNMENT, IE_ANIMATION_ID, IE_CHR, IE_CLASS, IE_CON, IE_DEX, IE_EA, IE_HITPOINTS, IE_INT, IE_KIT,
	IE_LEVEL, IE_LEVEL2, IE_LEVEL3, IE_LORE, IE_MAXHITPOINTS, IE_MC_FLAGS, IE_NUMBEROFATTACKS,
	IE_RACE, IE_SEX, IE_STR, IE_STREXTRA, IE_TOHIT, IE_WIS, IE_XP,
	MC_WAS_ANY_CLASS,
)

STATS = ("STR", "DEX", "CON", "INT", "WIS", "CHR")
STAT_IDS = (IE_STR, IE_DEX, IE_CON, IE_INT, IE_WIS, IE_CHR)
DISCIPLINES = ("PSYCHOKINESIS", "PSYCHOMETABOLISM", "TELEPATHY")
DISCIPLINE_NAMES = {
	"PSYCHOKINESIS": "Psychokinesis",
	"PSYCHOMETABOLISM": "Psychometabolism",
	"TELEPATHY": "Telepathy",
}

_patched_guicommon = False


def _IsDualClassedDS(actor, verbose):
	"""Drop-in replacement for GUICommon.IsDualClassed whose multi-bit scan covers all class IDs
	(including Dark Sun's psionicist CLASS13, ID 22, bit 21; stock GemRB stops at bit 15)."""
	Multi = GUICommon.HasMultiClassBits(actor)
	if Multi == 0:
		return (0, -1, -1)

	DualedFrom = GemRB.GetPlayerStat(actor, IE_MC_FLAGS) & MC_WAS_ANY_CLASS
	if DualedFrom == 0:
		return (0, -1, -1)

	if not verbose:
		return (1, -1, -1)

	KitIndex = GUICommon.GetKitIndex(actor)
	if KitIndex:
		KittedClass = CommonTables.KitList.GetValue(KitIndex, 7)
		KittedClassIndex = CommonTables.Classes.FindValue("ID", KittedClass)
	else:
		KittedClassIndex = 0

	FirstClassIndex = CommonTables.Classes.FindValue("MC_WAS_ID", DualedFrom)

	SecondClassIndex = None
	i = 1
	while (1 << (i - 1)) <= Multi:
		Mask = 1 << (i - 1)
		if Multi & Mask:
			ClassIndex = CommonTables.Classes.FindValue("ID", i)
			if ClassIndex is not None and ClassIndex != FirstClassIndex:
				SecondClassIndex = ClassIndex
				break
		i += 1
	if SecondClassIndex is None:
		return (0, -1, -1)

	if KittedClassIndex == FirstClassIndex and KitIndex:
		return (1, KitIndex, SecondClassIndex)
	elif KittedClassIndex == SecondClassIndex:
		return (3, FirstClassIndex, KitIndex)
	else:
		return (2, FirstClassIndex, SecondClassIndex)


def _IsDualClassedDetailedDS(actor, verbose=True):
	"""GemRB master's GUICommon.IsDualClassedDetailed (6-tuple of row names) with the same unbounded
	multi-bit scan. Master split the 0.9.5 IsDualClassed(actor, verbose) into IsDualClassed(actor) -> bool,
	which calls this through the module global, and IsDualClassedDetailed(actor, verbose=True)."""
	NotDual = (0, -1, -1, -1, -1, -1)
	Multi = GUICommon.HasMultiClassBits(actor)
	if Multi == 0:
		return NotDual

	DualedFrom = GemRB.GetPlayerStat(actor, IE_MC_FLAGS) & MC_WAS_ANY_CLASS
	if DualedFrom == 0:
		return NotDual

	if not verbose:
		return (1, -1, -1, -1, -1, -1)

	KitIndex = GUICommon.GetKitIndex(actor)
	if KitIndex:
		KitName = GUICommon.GetKitRowName(actor, True, KitIndex)
		KittedClass = CommonTables.KitList.GetValue(str(KitIndex), "CLASS", GTV_STR)
		KittedClassIndex = CommonTables.ClassText.FindValue("CLASSID", KittedClass)
		KittedClassName = CommonTables.ClassText.GetRowName(KittedClassIndex)
	else:
		KittedClassName = ""
		KitName = ""

	FirstClassIndex = CommonTables.Classes.FindValue("MC_WAS_ID", DualedFrom)
	FirstClassName = CommonTables.Classes.GetRowName(FirstClassIndex)

	SecondClassName = None
	i = 1
	while (1 << (i - 1)) <= Multi:
		if Multi & (1 << (i - 1)):
			ClassIndex = CommonTables.ClassText.FindValue("CLASSID", i)
			if ClassIndex is not None and ClassIndex >= 0:
				ClassName = CommonTables.ClassText.GetRowName(ClassIndex)
				if ClassName != FirstClassName:
					SecondClassName = ClassName
					break
		i += 1
	if SecondClassName is None:
		return NotDual

	if KittedClassName == FirstClassName and KitIndex:
		status = 1
	elif KittedClassName == SecondClassName:
		status = 3
	else:
		status = 2
	return (status, FirstClassName, SecondClassName, KitName, None, str(KitIndex))


def PatchGUICommon():
	"""Install the unbounded multi-bit scan on GUICommon's dual-class check (idempotent). GemRB master
	has IsDualClassedDetailed(actor, verbose=True) and a one-argument IsDualClassed that calls it; 0.9.5
	has only IsDualClassed(actor, verbose). Patch whichever API the deployed common modules have."""
	global _patched_guicommon
	if _patched_guicommon:
		return
	CommonTables.Load()
	if hasattr(GUICommon, "IsDualClassedDetailed"):
		GUICommon.IsDualClassedDetailed = _IsDualClassedDetailedDS
	else:
		GUICommon.IsDualClassed = _IsDualClassedDS
	_patched_guicommon = True
	PatchSetupHP()


# LUCommon.SetupHP rolls HP only at slider >= 3 ("Difficulty Level"; below it gives every die its maximum).
# The port starts at slider 2 (CORE = DS Balanced, tools/difficulty.py), and DS rolls HP at every level, so
# SetupHP runs as if at slider 3 (task difficulty-default-level). "Maximum HP" still gives the maximum. The
# engine reads the dictionary value only when the options change (Actor UpdateActorConfig), so the brief
# swap inside this synchronous call does not change the game's difficulty.
HP_ROLL_SLIDER = 3


def _SetupHPDS(*args, **kwargs):
	slider = GemRB.GetVar("Difficulty Level") or 0
	if slider >= HP_ROLL_SLIDER:
		return _SetupHPShared(*args, **kwargs)
	GemRB.SetVar("Difficulty Level", HP_ROLL_SLIDER)
	try:
		return _SetupHPShared(*args, **kwargs)
	finally:
		GemRB.SetVar("Difficulty Level", slider)


_SetupHPShared = None


def PatchSetupHP():
	"""Make LUCommon.SetupHP (chargen here, level-up in the shared LevelUp.py) roll at any slider."""
	global _SetupHPShared
	if _SetupHPShared is None:
		_SetupHPShared = LUCommon.SetupHP
		LUCommon.SetupHP = _SetupHPDS


PatchGUICommon()


# ------------------------------------------------------------------ table queries

def _T(name):
	return GemRB.LoadTable(name)


def GetRaces(sex=None):
	"""Return DS1 races from races.2da. If sex ('M'|'F') is given, include 'allowed' bool."""
	T = _T("races")
	out = []
	for i in range(T.GetRowCount()):
		row = T.GetRowName(i)
		sexes = T.GetValue(row, "SEXES", GTV_STR)
		entry = {
			"row": row,
			"id": T.GetValue(row, "ID", GTV_INT),
			"name": GemRB.GetString(T.GetValue(row, "NAME_REF", GTV_INT)),
			"desc": GemRB.GetString(T.GetValue(row, "DESC_REF", GTV_INT)),
			"sexes": sexes,
			"can_dual": bool(T.GetValue(row, "CANDUAL", GTV_INT)),
		}
		if sex is not None:
			entry["allowed"] = sex in sexes
		out.append(entry)
	return out


def RaceAllowsSex(race_row, sex):
	sexes = _T("races").GetValue(race_row, "SEXES", GTV_STR)
	return sex in sexes


def DefaultSexForRace(race_row, preferred="M"):
	sexes = _T("races").GetValue(race_row, "SEXES", GTV_STR)
	if preferred in sexes:
		return preferred
	return sexes[0] if sexes else "M"


def GetClassesForRace(race_row):
	"""Return (singles, multis) allowed for race_row from classes.2da + kitlist.2da.
	Gladiator appears in singles alongside Fighter (kit 0x40000, kit_row 'GLADIATOR')."""
	C = _T("classes")
	K = _T("kitlist")
	singles, multis = [], []
	kits_by_class = {}
	for i in range(1, K.GetRowCount()):
		krow = K.GetValue(i, 0, GTV_STR)
		cid = K.GetValue(i, 7, GTV_INT)
		if krow and krow != "*" and cid:
			kits_by_class.setdefault(cid, []).append({
				"kit_row": krow,
				"kit": K.GetValue(i, 6, GTV_INT),
				"name": GemRB.GetString(K.GetValue(i, 2, GTV_INT)),
				"desc": GemRB.GetString(K.GetValue(i, 3, GTV_INT)),
			})
	for i in range(C.GetRowCount()):
		row = C.GetRowName(i)
		if C.GetValue(row, race_row, GTV_INT) != 1:
			continue
		cid = C.GetValue(row, "ID", GTV_INT)
		multi = C.GetValue(row, "MULTI", GTV_INT)
		entry = {
			"row": row,
			"id": cid,
			"kit": 0,
			"kit_row": None,
			"name": GemRB.GetString(C.GetValue(row, "NAME_REF", GTV_INT)),
			"desc": GemRB.GetString(C.GetValue(row, "DESC_REF", GTV_INT)),
			"multi": multi,
		}
		if multi:
			multis.append(entry)
		else:
			singles.append(entry)
			for k in kits_by_class.get(cid, ()):
				singles.append({
					"row": row,
					"id": cid,
					"kit": k["kit"],
					"kit_row": k["kit_row"],
					"name": k["name"],
					"desc": k["desc"],
					"multi": 0,
				})
	return singles, multis


def GetAlignmentsForClass(class_row, kit_row=None):
	"""Return all 9 alignments from aligns.2da with 'allowed' flag from alignmnt.2da."""
	A = _T("aligns")
	M = _T("alignmnt")
	check_row = kit_row or class_row
	out = []
	for i in range(A.GetRowCount()):
		row = A.GetRowName(i)
		col = A.GetValue(i, 4, GTV_STR)
		out.append({
			"row": row,
			"col": col,
			"name": GemRB.GetString(A.GetValue(i, 0, GTV_INT)),
			"desc": GemRB.GetString(A.GetValue(i, 1, GTV_INT)),
			"value": A.GetValue(i, 3, GTV_INT),
			"allowed": bool(M.GetValue(check_row, col, GTV_INT)),
		})
	return out


def GetAbilityBounds(race_row, class_row, kit_row=None):
	"""Return (mins, maxs, mods) for STR..CHR from abracerq, abracead, and abclasrq."""
	RQ = _T("abracerq")
	AD = _T("abracead")
	CR = _T("abclasrq")
	req_row = kit_row or class_row
	mins, maxs, mods = [], [], []
	for s in STATS:
		mod = AD.GetValue(race_row, "MOD_" + s, GTV_INT)
		rmin = RQ.GetValue(race_row, "MIN_" + s, GTV_INT) + mod
		rmax = RQ.GetValue(race_row, "MAX_" + s, GTV_INT) + mod
		cmin = CR.GetValue(req_row, "MIN_" + s, GTV_INT)
		mins.append(max(rmin, cmin))
		maxs.append(rmax)
		mods.append(mod)
	return tuple(mins), tuple(maxs), tuple(mods)


def RollAbilities(race_row, class_row, kit_row=None, rng=None):
	"""DS1 ability roll: best of 4 attempts of (4d4 + 4) + racial mod, clamped to [min, max].
	Returns (stats_list, total)."""
	r = rng or random
	mins, maxs, mods = GetAbilityBounds(race_row, class_row, kit_row)
	vals = []
	for i in range(6):
		raw = max(sum(r.randint(1, 4) for _ in range(4)) + 4 for _ in range(4))
		vals.append(max(mins[i], min(maxs[i], raw + mods[i])))
	return vals, sum(vals)


def GetStartingXPAndLevels(class_row):
	"""Return (xp, levels) for DS1 creation from clskills.2da STARTXP and xplevel.2da."""
	xp = _T("clskills").GetValue(class_row, "STARTXP", GTV_INT)
	X = _T("xplevel")
	members = class_row.split("_")
	share = xp // len(members)
	ncols = X.GetColumnCount()
	levels = []
	for m in members:
		lv = 1
		for c in range(ncols):
			if X.GetValue(m, str(c + 1), GTV_INT) <= share:
				lv = c + 1
		levels.append(lv)
	return xp, levels


def GetProficiencyRules(class_row, kit_row=None, levels=None):
	"""Return {'slots': int, 'weapons': [{row, stat, name, desc, cap}, ...]}."""
	if levels is None:
		_, levels = GetStartingXPAndLevels(class_row)
	P = _T("profs")
	PM = _T("profsmax")
	W = _T("weapprof")
	prow = kit_row or class_row
	first = P.GetValue(class_row, "FIRST_LEVEL", GTV_INT)
	rate = max(1, P.GetValue(class_row, "RATE", GTV_INT))
	slots = first + (max(levels) - 1) // rate
	max_start = PM.GetValue(class_row, "FIRST_LEVEL", GTV_INT)
	weapons = []
	for i in range(W.GetRowCount()):
		wrow = W.GetRowName(i)
		cap = min(max_start, W.GetValue(wrow, prow, GTV_INT))
		weapons.append({
			"row": wrow,
			"stat": W.GetValue(wrow, "ID", GTV_INT),
			"name": GemRB.GetString(W.GetValue(wrow, "NAME_REF", GTV_INT)),
			"desc": GemRB.GetString(W.GetValue(wrow, "DESC_REF", GTV_INT)),
			"cap": cap,
		})
	return {"slots": slots, "weapons": weapons}


def GetThiefSkillRules(class_row, levels=None):
	"""Return {'points': int, 'skills': [{row, stat, name, desc}, ...]} for thief classes."""
	members = class_row.split("_")
	if "THIEF" not in members:
		return {"points": 0, "skills": []}
	if levels is None:
		_, levels = GetStartingXPAndLevels(class_row)
	S = _T("skills")
	col = class_row if S.GetColumnIndex(class_row) is not None else "THIEF"
	thief_lv = levels[members.index("THIEF")]
	points = S.GetValue("FIRST_LEVEL", col, GTV_INT) + S.GetValue("RATE", col, GTV_INT) * (thief_lv - 1)
	skills = []
	for i in range(2, S.GetRowCount()):
		srow = S.GetRowName(i)
		skills.append({
			"row": srow,
			"stat": S.GetValue(srow, "ID", GTV_INT),
			"name": GemRB.GetString(S.GetValue(srow, "CAP_REF", GTV_INT)),
			"desc": GemRB.GetString(S.GetValue(srow, "DESC_REF", GTV_INT)),
		})
	return {"points": points, "skills": skills}


def GetPsionicRules(class_row):
	"""Return {'count': 1|3, 'is_psionicist': bool, 'disciplines': ..., 'powers': [...]}."""
	is_psi = "CLASS13" in class_row.split("_")
	T = _T("dspsion")
	powers = []
	for i in range(T.GetRowCount()):
		row = T.GetRowName(i)
		powers.append({
			"row": row,
			"spl": T.GetValue(row, "SPL", GTV_STR),
			"name": GemRB.GetString(T.GetValue(row, "NAME_REF", GTV_INT)),
			"discipline": T.GetValue(row, "DISCIPLINE", GTV_STR),
			"desc": GemRB.GetString(T.GetValue(row, "DESC_REF", GTV_INT)),
		})
	return {
		"count": 3 if is_psi else 1,
		"is_psionicist": is_psi,
		"disciplines": list(DISCIPLINES),
		"powers": powers,
	}


def GetPortraits(series=None):
	"""Return portrait base names from pictures.2da, optionally filtered to 'DS1' or 'DS2'."""
	T = _T("pictures")
	prefix = "D1P" if series == "DS1" else ("D2P" if series == "DS2" else "")
	out = []
	for i in range(T.GetRowCount()):
		base = T.GetRowName(i)
		if not prefix or base.startswith(prefix):
			out.append(base)
	return out


# ------------------------------------------------------------------ draft & finalize

def MakeDefaultDraft(race_row="HUMAN", sex=None, class_row="FIGHTER", kit_row=None, name="Hero",
                     portrait=None, rng=None):
	"""Build a complete legal character draft dict (useful for defaults and tests)."""
	sex = DefaultSexForRace(race_row, sex or "M")
	aligns = [a for a in GetAlignmentsForClass(class_row, kit_row) if a["allowed"]]
	align_val = next((a["value"] for a in aligns if a["row"] == "TRUE_NEUTRAL"), aligns[0]["value"])
	stats, _ = RollAbilities(race_row, class_row, kit_row, rng=rng)
	_, levels = GetStartingXPAndLevels(class_row)
	pr = GetProficiencyRules(class_row, kit_row, levels)
	profs = {}
	rem = pr["slots"]
	for w in pr["weapons"]:
		if rem <= 0:
			break
		if w["cap"] > 0:
			take = min(rem, w["cap"])
			profs[w["row"]] = take
			rem -= take
	sr = GetThiefSkillRules(class_row, levels)
	skills = {}
	if sr["points"] and sr["skills"]:
		base = sr["points"] // len(sr["skills"])
		extra = sr["points"] - base * len(sr["skills"])
		for idx, sk in enumerate(sr["skills"]):
			skills[sk["row"]] = base + (extra if idx == 0 else 0)
	psi_r = GetPsionicRules(class_row)
	psionics = [p["spl"] for p in psi_r["powers"][:psi_r["count"]]]
	if not portrait:
		ports = GetPortraits("DS1") or GetPortraits()
		portrait = ports[0]
	return {
		"name": name,
		"sex": sex,
		"race": race_row,
		"class": class_row,
		"kit_row": kit_row,
		"alignment": align_val,
		"stats": list(stats),
		"profs": profs,
		"skills": skills,
		"psionics": psionics,
		"portrait": portrait,
	}


def ValidateDraft(draft):
	"""Check a character draft against the native 2DAs; return list of error strings ([] = valid)."""
	errs = []
	name = (draft.get("name") or "").strip()
	if not name:
		errs.append("name is empty")
	race_row = draft.get("race")
	R = _T("races")
	if not race_row or R.GetRowIndex(race_row) is None:
		return errs + ["unknown race: %r" % (race_row,)]
	sex = draft.get("sex")
	if not sex or not RaceAllowsSex(race_row, sex):
		errs.append("%s cannot be sex %r" % (race_row, sex))
	class_row = draft.get("class")
	kit_row = draft.get("kit_row")
	singles, multis = GetClassesForRace(race_row)
	legal = [c for c in singles + multis if c["row"] == class_row and c["kit_row"] == kit_row]
	if not legal:
		return errs + ["%s cannot be %s (kit=%r)" % (race_row, class_row, kit_row)]
	align_val = draft.get("alignment")
	allowed_aligns = {a["value"] for a in GetAlignmentsForClass(class_row, kit_row) if a["allowed"]}
	if align_val not in allowed_aligns:
		errs.append("alignment 0x%x not allowed for %s" % (align_val or 0, kit_row or class_row))
	stats = draft.get("stats") or []
	if len(stats) != 6:
		errs.append("need 6 ability scores")
	else:
		mins, maxs, _ = GetAbilityBounds(race_row, class_row, kit_row)
		for i, s in enumerate(STATS):
			if not (mins[i] <= stats[i] <= maxs[i]):
				errs.append("%s %d outside [%d, %d]" % (s, stats[i], mins[i], maxs[i]))
	_, levels = GetStartingXPAndLevels(class_row)
	pr = GetProficiencyRules(class_row, kit_row, levels)
	caps = {w["row"]: w["cap"] for w in pr["weapons"]}
	profs = draft.get("profs") or {}
	if sum(profs.values()) != pr["slots"]:
		errs.append("proficiencies: %d stars for %d slots" % (sum(profs.values()), pr["slots"]))
	for wrow, n in profs.items():
		if wrow not in caps or not (0 <= n <= caps[wrow]):
			errs.append("proficiency %s=%r exceeds cap %r" % (wrow, n, caps.get(wrow)))
	sr = GetThiefSkillRules(class_row, levels)
	skills = draft.get("skills") or {}
	valid_sk = {sk["row"] for sk in sr["skills"]}
	if sr["points"] == 0:
		if any(v for v in skills.values()):
			errs.append("thief skills given to non-thief")
	else:
		if sum(skills.values()) != sr["points"]:
			errs.append("thief skills: %d points for %d" % (sum(skills.values()), sr["points"]))
		for srow, v in skills.items():
			if srow not in valid_sk or v < 0:
				errs.append("invalid thief skill %s=%r" % (srow, v))
	psi_r = GetPsionicRules(class_row)
	valid_psi = {p["spl"] for p in psi_r["powers"]}
	psis = list(draft.get("psionics") or [])
	if len(psis) != psi_r["count"] or len(set(psis)) != len(psis):
		errs.append("psionics: need %d distinct powers, got %r" % (psi_r["count"], psis))
	for spl in psis:
		if spl not in valid_psi or not GemRB.HasResource(spl, RES_SPL):
			errs.append("unknown psionic SPL %r" % (spl,))
	port = draft.get("portrait") or ""
	if not port or not GemRB.HasResource(port + "L", RES_BMP) or not GemRB.HasResource(port + "S", RES_BMP):
		errs.append("missing portrait %r" % (port,))
	voice = draft.get("voice")   # optional: one of PC_VOICE_SETS for the sex; none = the sex's default
	if voice and voice not in PC_VOICE_SETS.get(1 if sex == "M" else 2, ()):
		errs.append("voice %r is not a set for sex %r" % (voice, sex))
	return errs


# IE_SEX -> the voice sets a PC of that sex may have, the default first. DS1/DS2 ship no PC barks: men get the
# demo's male001, women the three sets build_game.install_voices builds from Cici Fyre's CC0 pack (task pc-voice-female-import).
PC_VOICE_SETS = {1: ("male001",), 2: ("female1", "female2", "female3")}
PC_VOICES = {sex: sets[0] for sex, sets in PC_VOICE_SETS.items()}   # IE_SEX -> default voice set


def SetPCVoice(slot, voice=None):
	"""Gives the PC in slot a voice set: voice when it is one of PC_VOICE_SETS for its IE_SEX, else the
	default for that sex (none when there is no set for that sex)."""
	sex = GemRB.GetPlayerStat(slot, IE_SEX)
	if voice not in PC_VOICE_SETS.get(sex, ()):
		voice = PC_VOICES.get(sex)
	if voice:
		GemRB.SetPlayerSound(slot, voice)


def FinalizePC(slot, draft):
	"""Instantiate a validated character draft into empty party slot (1..4) in GemRB."""
	PatchGUICommon()
	errs = ValidateDraft(draft)
	if errs:
		raise ValueError("invalid character draft: " + "; ".join(errs))

	race_row = draft["race"]
	class_row = draft["class"]
	kit_row = draft.get("kit_row")
	singles, multis = GetClassesForRace(race_row)
	cls_info = next(c for c in singles + multis if c["row"] == class_row and c["kit_row"] == kit_row)
	race_id = _T("races").GetValue(race_row, "ID", GTV_INT)
	xp, levels = GetStartingXPAndLevels(class_row)

	GemRB.CreatePlayer("dsbase", slot | 0x8000)   # clean empty template, exportable
	GemRB.SetPlayerName(slot, draft["name"].strip(), 0)
	GemRB.SetPlayerStat(slot, IE_EA, 2)
	GemRB.SetPlayerStat(slot, IE_SEX, 1 if draft["sex"] == "M" else 2)
	SetPCVoice(slot, draft.get("voice"))
	GemRB.SetPlayerStat(slot, IE_RACE, race_id)
	# the DS1 party figure for race and sex (races.2da ANIM_M / ANIM_F, rules.pc_anim_id)
	anim = _T("races").GetValue(race_row, "ANIM_" + draft["sex"], GTV_INT)
	GemRB.SetPlayerStat(slot, IE_ANIMATION_ID, anim)
	GemRB.SetPlayerStat(slot, IE_CLASS, cls_info["id"])
	GemRB.SetPlayerStat(slot, IE_KIT, cls_info["kit"])      # 0 for kitless, 0x40000 for Gladiator
	GemRB.SetPlayerStat(slot, IE_ALIGNMENT, draft["alignment"])
	GemRB.SetPlayerStat(slot, IE_MC_FLAGS, 0)
	GemRB.SetPlayerStat(slot, IE_NUMBEROFATTACKS, 2)        # 1 attack/round base

	for sid, val in zip(STAT_IDS, draft["stats"]):
		GemRB.SetPlayerStat(slot, sid, val)
	GemRB.SetPlayerStat(slot, IE_STREXTRA, 0)

	GemRB.SetPlayerStat(slot, IE_XP, xp)
	GemRB.SetPlayerStat(slot, IE_LEVEL, levels[0])
	GemRB.SetPlayerStat(slot, IE_LEVEL2, levels[1] if len(levels) > 1 else 0)
	GemRB.SetPlayerStat(slot, IE_LEVEL3, levels[2] if len(levels) > 2 else 0)

	# native GemRB progression: saves, THAC0, HP ("Difficulty Level", read by SetupHP,
	# comes from GemRB's unhardcoded/shared/defaults.ini or the player's darksun.ini)
	GemRB.SetPlayerStat(slot, IE_TOHIT, 20)
	GemRB.SetPlayerStat(slot, IE_MAXHITPOINTS, 0)
	GemRB.SetPlayerStat(slot, IE_HITPOINTS, 0)
	GemRB.SetPlayerStat(slot, IE_LORE, 0)
	LUCommon.SetupSavingThrows(slot)
	LUCommon.SetupThaco(slot)
	LUCommon.SetupLore(slot)
	LUCommon.SetupHP(slot)

	# thief skills (native skills.2da IDs)
	sr = GetThiefSkillRules(class_row, levels)
	skills = draft.get("skills") or {}
	for sk in sr["skills"]:
		GemRB.SetPlayerStat(slot, sk["stat"], skills.get(sk["row"], 0))

	# weapon proficiency stars (opcode 233 effects, matching pregens.py and CLABGLAD)
	pr = GetProficiencyRules(class_row, kit_row, levels)
	stat_by_row = {w["row"]: w["stat"] for w in pr["weapons"]}
	for wrow, stars in (draft.get("profs") or {}).items():
		if stars > 0:
			GemRB.ApplyEffect(slot, "Proficiency", stars, stat_by_row[wrow])

	# kit / class abilities (gladiator CLABGLAD -> DSGLADPF 1 star in every weapon)
	GUICommon.ResolveClassAbilities(slot, class_row)

	# psionic powers (stubbed innate SPLs DSPS139..172)
	for spl in draft["psionics"]:
		GemRB.LearnSpell(slot, spl, 0)

	# portraits (Large, Small) + action bar init; AVPREFIX.2DA avBase=0 preserves CRE animation
	port = draft["portrait"]
	GemRB.FillPlayerInfo(slot, port + "L", port + "S")
	return slot
