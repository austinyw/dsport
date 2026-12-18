# Dark Sun port: a new game's party (replaces the demo's SetupGame.py; tasks ds1-party-chargen, chargen-hub).
#
# The party is either:
# - a custom party built in DSCharGen (Start.CustomParty: list of draft dicts finalized via DSCharGenRules),
# - one of the pregen parties (DS1: five, DS2: three of its roster; dspregen.2da rows of that PARTY, tools/pregens.py): each member's CRE
#   carries race, class, levels, stats, HP, THAC0, saves, portraits, thief skills and weapon stars; here it
#   joins as Player1-4, gets its stored PSP maximum (PSP column, if any), learns its psionic powers (stub innate SPLs) and, for DS2's preservers, the wizard
#   spellbook its CHARSAVE.GFF stores (DSSP<DS2 id>, after the powers in the PSI columns). Kit abilities
#   (CLABGLAD) are applied by GemRB.CreatePlayer itself when the CRE carries IE_KIT; calling
#   ResolveClassAbilities here would apply them a second time (task dex-ac-table).
# - a DS1 save's party for a DS2 game (Start.ImportSave, DSImportParty.py; task ds2-import-ds1-party),
# - a harness scenario's custom party: a list of member specs in start "party", made into chargen drafts
#   by DSHarness.PartyDrafts and finalized like a custom party, or
# - Party 0, the demo's protagonist alone: harness scenarios with "party": 0 (without "party" they get
#   pregen party 1, DSHarness.ScenarioParty).
import GemRB
import Start
from GUIDefines import *
from ie_stats import IE_STR


def Party():
	if GemRB.GetVar("DSHarness"):
		import DSHarness
		return DSHarness.ScenarioParty()
	return Start.Party


def CreateCustomParty(drafts):
	import DSCharGenRules
	for slot, draft in enumerate(drafts, 1):
		DSCharGenRules.FinalizePC(slot, draft)
	print("[SetupGame] custom party: %d members" % len(drafts))


WEAPON_GUI_SLOTS = (10, 11, 12, 13)   # slottype.2da rows of the four weapon slots (internal slots 35-38)
ACT_WEAPON1 = 16                       # PCStatStruct.h, ie_action.py


def WieldCREWeapons(pc):
	"""Make a pregen fight with the weapons its CRE carries (task ds1-pc-attacks-per-round).

	CreatePlayer leaves a CRE's weapons unwielded: when the PC joins, Actor::CheckWeaponQuickSlot finds the
	quick weapon slots still unset (0xffff) and points all four at the fist, so Actor::SetPersistent skips its
	weapon-slot set-up, and the area entry's EquipItem returns early (the CRE's selected slot 0 is already
	Equipped) without caching the weapon. The PC then attacks with FIST.ITM (no proficiency, so no wspatck
	extra attacks) while GetEquippedQuickSlot still reports weapon slot 1. Point each filled weapon quick slot
	at its slot and equip the first, which caches the weapon (Inventory::SetEquippedSlot)."""
	filled = [i for i, s in enumerate(WEAPON_GUI_SLOTS) if GemRB.GetSlotItem(pc, s)]
	for i in filled:
		GemRB.SetupQuickItemSlot(pc, ACT_WEAPON1 + i, WEAPON_GUI_SLOTS[i], 0)
	if filled:
		GemRB.SetEquippedQuickSlot(pc, filled[0], 0)


def CreateParty(party):
	import DSCharGenRules
	T = GemRB.LoadTable("dspregen")
	slot = 0
	for r in range(T.GetRowCount()):
		if T.GetValue(r, 0) != party:
			continue
		slot += 1
		GemRB.CreatePlayer(T.GetValue(r, 1, GTV_STR), slot | 0x8000)   # exportable
		WieldCREWeapons(slot)
		DSCharGenRules.SetPCVoice(slot)                                   # by the CRE's sex
		pspcol = T.GetColumnIndex("PSP")
		psp = T.GetValue(r, pspcol)
		if psp:                                                           # a stored PSP maximum (DS1's and DS2's default parties)
			import DSPsionics
			DSPsionics.SetMaxPSP(slot, psp)
		for c in range(pspcol + 1, T.GetColumnCount()):
			spl = T.GetValue(r, c, GTV_STR)
			if spl != "*":
				GemRB.LearnSpell(slot, spl, 0)
		import DSSpellbook
		DSSpellbook.SetupSlots(slot)                                      # the classes' memorisation slots
	print("[SetupGame] party %d: %d members" % (party, slot))


def OnLoad():
	if Start.CustomParty:
		CreateCustomParty(Start.CustomParty)
	elif Start.ImportSave:
		import DSImportParty
		print("[SetupGame] DS1 party: %d members" % DSImportParty.Create(Start.ImportSave))
	else:
		party = Party()
		if isinstance(party, list):   # a harness scenario's custom party (DSHarness.PartyDrafts)
			import DSHarness
			CreateCustomParty(DSHarness.PartyDrafts(party))
		elif party:
			CreateParty(party)
		else:
			GemRB.CreatePlayer("protagon", 1 | 0x8000)   # exportable
			GemRB.SetPlayerName(1, Start.Name, 0)
			import DSCharGenRules
			DSCharGenRules.SetPCVoice(1)
			# set strength, so items can be picked up (currently needed for encumbrance labels)
			GemRB.SetPlayerStat(1, IE_STR, 14)

	GemRB.GameSetScreenFlags(GS_PARTYAI, OP_OR)
	GemRB.SetVar("CHAPTER", 1)
	GemRB.EnterGame()
