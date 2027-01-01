import GemRB

def UseOwnGameCheck():
	"""GUIScripts/Main.py imports the generic GameCheck before GemRB puts GUIScripts/darksun on sys.path, so
	our GameCheck.py (darksun counts as the demo) never loaded. Reload it in place: every module that did
	'import GameCheck' shares the module object and sees our functions."""
	import importlib, os, GameCheck
	if os.path.basename(os.path.dirname(GameCheck.__file__)).lower() != "darksun":
		importlib.reload(GameCheck)

UseOwnGameCheck()

def UseOwnStore():
	"""The engine opens a store with GUISTORE.OpenStoreWindow, and the generic GUISTORE.py shadows a
	darksun copy (same path order as GameCheck). Register DSStore as GUISTORE instead."""
	import sys, DSStore
	sys.modules["GUISTORE"] = DSStore

UseOwnStore()

def UseDSSetupHP():
	"""Make LUCommon.SetupHP roll HP at every difficulty slider, for level-up too (DSCharGenRules)."""
	import DSCharGenRules
	DSCharGenRules.PatchSetupHP()

UseDSSetupHP()

# DS talks from a distance (a talk handler refuses only beyond its RANGE guard, e.g. 7 cells for the serfs
# in D1RG26's crop rows, who stand up to ~312 px inside blocked ground). A click-talk starts once the PC is
# within 40 px + its IE_DIALOGRANGE (GSUtils BeginDialog, edge to edge), so the PC can talk from the field's
# edge. Talker-side Range guards use 4 search cells per DS cell (core.range_formula), giving a 7-cell guard
# Range(LastTalkedToBy,28) = (28+1)*12 = 348 px vertical reach; TALK_RANGE = 275 (315 px edge-to-edge, <=347
# center-to-center) reaches DS66_10 (~294-312 px) while staying inside the vertical guard. v1 CREs do not
# store the stat, so it is set on every EnterGame (new and loaded games). Tasks talk-unreachable-npc,
# talk-range-far-serf.
TALK_RANGE = 275

def SetTalkRange():
	from ie_stats import IE_DIALOGRANGE
	for pc in range(1, GemRB.GetPartySize() + 1):
		GemRB.SetPlayerStat(pc, IE_DIALOGRANGE, TALK_RANGE)

def EnterGame():
	import DSGameTimer
	DSGameTimer.active = True
	from GameCheck import MAX_PARTY_SIZE
	GemRB.GameSetPartySize(MAX_PARTY_SIZE)
	# game over only when the whole party is dead (mode 2): DS1 and DS2 have no protagonist, the player picks
	# any PC as leader (manuals, "Choose party leader") and a dead PC is raised (CON caps raises); mode 1
	# ended the game on Player1's death alone (task ds-party-death-screen)
	GemRB.GameSetProtagonistMode(2)
	# jog by default (user idea .okf/ideas/jog-by-default.md: walking is painfully slow). Interface::LoadGame creates the
	# GameControl (whose constructor copies "Always Run" into its own AlwaysRun flag) *before* it calls EnterGame, so a
	# SetVar here alone changes nothing; the fresh GameControl holds the var's value, and toggling flips both to jog.
	# Needs RunToPoint in action.ids (tools/gen_ids.py EXTRA_ACTIONS). The R key toggles back (ToggleAlwaysRun below).
	if not GemRB.GetVar("Always Run"):
		GemRB.GameControlToggleAlwaysRun()
	SetTalkRange()

	import MessageWindow
	MessageWindow.OnLoad()
	GemRB.GamePause (0, 0)

	import DSDialogUI
	DSDialogUI.Install()

	import DSEscGuard
	DSEscGuard.Install()

	# the party death screen (GUIWORLD.DeathWindowEnd; the stock one needs a window 17 the port has not)
	import DSDeathScreen
	DSDeathScreen.Install()

	# the UI-mix windows (task art-ui-panels): each UI module that exists installs itself
	import DSUIMix
	DSUIMix.Install()

	# psionic strength points: cost, refusal and the rest refill of the innate psionic powers
	import DSPsionics
	DSPsionics.Install()

	# DS1 death / unconscious band: 0 to -9 HP unconscious (bleeds 1 HP/round), -10 HP dead
	import DSDeathBand
	DSDeathBand.Install()

	# rear-attack stand-in: +2 to hit for a PC whose target is attacking someone else (combat-flank-backstab)
	import DSRearAttack
	DSRearAttack.Install()

	# -2 to hit at medium range, for the weapons whose short range ends within sight (ds1-missile-range-cells)
	import DSMissileRange
	DSMissileRange.Install()

	# party to-hit by difficulty level: Easy +1, Hard and Hideous -1 (difficulty-player-accuracy)
	import DSDiffParty
	DSDiffParty.Install()

	# weapon breakage on Hard and Hideous: wood, bone, stone and obsidian melee weapons (difficulty-gear-degradation-build)
	import DSWeaponBreak
	DSWeaponBreak.Install()

	# DS1 carry limit: a move that would take a PC's load above their STR max press is refused (ds-carry-refusal)
	import DSCarry
	DSCarry.Install()

	# jog is faster than walk out of combat: a movement-rate bonus on the party (jog-faster-than-walk)
	import DSJog
	DSJog.Install()

	# Route attack clicks on door pictures to their leaf actors.
	import DSDoorAttack
	DSDoorAttack.Install()

	# DS2's palette tints: the whole screen turns red or blue (gpl-sites-ds2-requests)
	import DSTint
	DSTint.Install()
	import DSSpellbook
	DSSpellbook.ChooseElements()

	if GemRB.GetVar("DSHarness"):
		import DSHarness
		DSHarness.Start()
	elif GemRB.GetVar("DSAutoTest"):
		import DSAutoTest
		DSAutoTest.Start()

def ToggleAlwaysRun():
	# walk/jog toggle on the R key: override/keymap.ini binds "Toggle Always Run" to r, override/keymap.2da maps it
	# here (GemRB's KeyMap runs it from GameControl, so only while the area view has the keyboard); the menu
	# column's run button calls it too (task walk-jog-button). Says the new mode in the log and on the button.
	# In combat the party always walks: the press sets the mode for after the fight (task jog-off-in-combat).
	import DSJog
	after = DSJog.ToggleInCombat()
	if after is None:
		GemRB.GameControlToggleAlwaysRun()
		running = GemRB.GetVar("Always Run")
		text = "Jogging" if running else "Walking"
		print("[Game] Always Run %d" % running)
	else:
		text = "Jogging after combat" if after else "Walking after combat"
		print("[Game] %s" % text)
	# GemRB.DisplayString takes a strref only, so the line goes straight into the message log (MsgSys)
	log = GemRB.GetView("MsgSys", 0)
	if log:
		log.Append("\n" + text)   # the core's lines start with the newline too
	DSJog.Tick()   # the speed follows at once, not on the next timer tick
	import DSMenuButtons
	DSMenuButtons.UpdateRun()

def GameExpansion():
	pass
