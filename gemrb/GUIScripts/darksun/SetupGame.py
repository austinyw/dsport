# Dark Sun port: a new game's party (replaces the demo's SetupGame.py; tasks ds1-party-chargen, chargen-hub).
#
# The party is either:
# - a custom party built in DSCharGen (Start.CustomParty: list of draft dicts finalized via DSCharGenRules),
# - one of the pregen parties (DS1: five, DS2: three of its roster; dspregen.2da rows of that PARTY, tools/pregens.py): each member's CRE
#   carries race, class, levels, stats, HP, THAC0, saves, portraits, thief skills and weapon stars; here it
#   joins as Player1-4, learns its psionic powers (stub innate SPLs) and, for DS2's preservers, the wizard
#   spellbook its CHARSAVE.GFF stores (DSSP<DS2 id>, after the powers in the PSI columns) and, for a kit (gladiator), gets
#   the kit's abilities (CLABGLAD via GUICommon.ResolveClassAbilities, as BG2 chargen does),
# - a harness scenario's custom party: a list of member specs in start "party", made into chargen drafts
#   by DSHarness.PartyDrafts and finalized like a custom party, or
# - Party 0, the demo's protagonist alone: harness scenarios with "party": 0 (without "party" they get
#   pregen party 1, DSHarness.ScenarioParty).
import GemRB
import Start
from GUIDefines import *
from ie_stats import IE_STR, IE_KIT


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


def CreateParty(party):
	import GUICommon
	import DSCharGenRules
	T = GemRB.LoadTable("dspregen")
	slot = 0
	for r in range(T.GetRowCount()):
		if T.GetValue(r, 0) != party:
			continue
		slot += 1
		GemRB.CreatePlayer(T.GetValue(r, 1, GTV_STR), slot | 0x8000)   # exportable
		DSCharGenRules.SetPCVoice(slot)                                   # by the CRE's sex
		for c in range(3, T.GetColumnCount()):
			spl = T.GetValue(r, c, GTV_STR)
			if spl != "*":
				GemRB.LearnSpell(slot, spl, 0)
		if GemRB.GetPlayerStat(slot, IE_KIT):
			GUICommon.ResolveClassAbilities(slot, GUICommon.GetClassRowName(slot))
	print("[SetupGame] party %d: %d members" % (party, slot))


def OnLoad():
	if Start.CustomParty:
		CreateCustomParty(Start.CustomParty)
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
