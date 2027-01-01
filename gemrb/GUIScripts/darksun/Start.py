# Dark Sun port: the start menu (replaces the demo's Start.py).
#
# DS1's main menu (task startup-menu): the title card with START GAME / CREATE CHARACTERS / LOAD SAVED GAME /
# EXIT TO DOS as stone buttons carrying the original lettering (start.chu, art by tools/startui.py).
# "Start game" turns the window into the party picker (task ds1-party-chargen): the name and the four
# members of one pre-generated party (dsparty.2da / dspregen.2da, tools/pregens.py) under the title card,
# "Next" (party) cycles through the six (it opens on party 6, DS1's own default party: task
# ds1-default-party-new-game-pick; the five made-up ones stay selectable), "Begin" starts the game with that party (SetupGame.py reads
# Start.Party), "Back" returns to the menu. "Create characters" opens DSCharGen (task chargen-hub;
# SetupGame.py reads Start.CustomParty). "Load saved game" (enabled when GemRB has saves) turns the picker into
# a load view, one save at a time (task start-menu-load-game). "Options" (a text button beside the stone ones:
# DS1's menu has none) turns it into the display options, the same settings as the Esc menu's Options view
# (DSOptions; task options-menu-start-screen): Mode switches fullscreen, Scale steps the stored height.
#
# Before the first menu the intro movie plays (DSINTRO: CINE.GFF ACF 1-8, tools/acf2mve.py; task ds1-intro-playback),
# once per program run, any key ends it; not with SkipIntroVideos. DS2's is D2FLI1 (1.FLI with CD track 37, its voice;
# tools/fli2mve.py), as DSUN.EXE plays it at startup; a new game then shows no other cinematic
# (task ds2-new-game-movies-only-intro). A DS2 without 1.FLI shows the logos and three captioned stills there instead,
# as DSUN.EXE does (D2STL1, tools/cinematics.py; task ds2-intro-stills-use).
# In DS2 "Next" (party) goes on from the pre-made parties to the parties of DS1's saves, newest first (DS2's
# CHARTRAN.EXE; DSImportParty, task ds2-import-ds1-party); SetupGame.py reads Start.ImportSave.
import GemRB
from GUIDefines import *
from ie_restype import RES_2DA, RES_MVE

Name = "Jora the Seeker"   # the demo protagonist's name (harness scenarios with "party": 0, SetupGame.py)
Party = 6                  # the chosen pregen party (dsparty.2da row); 6 = DS1's default party, shown first
CustomParty = None         # list of DSCharGenRules draft dicts when starting a custom party
ImportSave = None          # GAM path of the DS1 save whose party starts a DS2 game (DSImportParty)

START_ID, QUIT_ID, LOAD_ID, CUSTOM_ID, OPTIONS_ID = 0, 1, 2, 5, 8   # the DS1 menu (start.chu) + Options
NEXT_ID, BEGIN_ID, BACK_ID = 4, 6, 7                     # the party picker
MENU_IDS, PICKER_IDS = (START_ID, CUSTOM_ID, LOAD_ID, QUIT_ID, OPTIONS_ID), (NEXT_ID, BEGIN_ID, BACK_ID)
TITLE_ID, LINE_ID = 0x10000010, 0x10000011
INTRO_MOVIES = ("DSINTRO", "D2FLI1")   # the startup movie: DS1's, DS2's (the first one installed)
INTRO_STILLS = "D2STL1"                # DS2 without its movie
_win = {}


def OnLoad():
	import DSGameTimer
	DSGameTimer.active = False
	import DSOptions
	DSOptions.Sync()   # the "Full Screen" variable from the cfg, before any Ctrl+F flips it
	menu_harness = False
	if GemRB.GetVar("DSHarness"):
		import DSHarness
		menu_harness = DSHarness.HasMenuSteps()
	# shortcircuiting support for easier development (and non-menu harness scenarios)
	if GemRB.GetVar("SkipIntroVideos") and not menu_harness:
		save = None
		if GemRB.GetVar("DSHarness"):
			import DSHarness
			save = DSHarness.ScenarioSave()   # a scenario's start "save" (task harness-start-from-save)
		if save:
			GemRB.LoadGame(save)
			GemRB.EnterGame()
		else:
			NewGame()
		return

	win = LoadStartWindow()
	win.GetControl(START_ID).OnPress(ShowParties)
	win.GetControl(CUSTOM_ID).OnPress(OpenCustomParty)
	win.GetControl(LOAD_ID).OnPress(ShowSaves)
	win.GetControl(QUIT_ID).OnPress(lambda: GemRB.Quit())
	for cid in PICKER_IDS + (OPTIONS_ID,):
		win.GetControl(cid).SetFont("NORMAL")
	win.GetControl(OPTIONS_ID).SetText("Options")
	win.GetControl(OPTIONS_ID).OnPress(lambda: ShowOptions())
	win.GetControl(BACK_ID).SetText("Back")
	win.GetControl(BACK_ID).OnPress(ShowMenu)
	ShowMenu()
	if GemRB.GetVar("DSOpenLoad"):   # the death screen's "Load game" (DSDeathScreen)
		GemRB.SetVar("DSOpenLoad", 0)
		if GemRB.GetSaveGames():
			ShowSaves()
	if menu_harness:   # its timer waits for the movie; StartMenu first, since it empties the events file
		import DSHarness
		DSHarness.StartMenu()
	PlayIntro(menu_harness, lambda: GemRB.LoadMusicPL("theme.mus"))


def PlayIntro(menu_harness, done=lambda: None):
	"""The intro over the menu window, then done(). A movie blocks until it ends; the stills close by themselves."""
	if not _ShowIntro(menu_harness, done):
		done()


def _ShowIntro(menu_harness, done):
	"""True if stills are open, which call done() when they close."""
	skip = GemRB.GetVar("SkipIntroVideos")
	if menu_harness:   # the test cfg always sets SkipIntroVideos: the scenario asks for the intro (start.pre_globals)
		import DSHarness
		skip = not DSHarness.WantsIntro()
	if skip:
		return False
	import TextScreen
	for name in INTRO_MOVIES:
		if GemRB.HasResource(name, RES_MVE) and not (menu_harness and DSHarness.LacksMovie(name)):
			TextScreen.PlayMovie(name, 0)
			return False
	if GemRB.GetVar(INTRO_STILLS) or not GemRB.HasResource(INTRO_STILLS, RES_2DA):
		return False
	GemRB.SetVar(INTRO_STILLS, 1)   # once per program run, as the movie
	return TextScreen.ShowStills(INTRO_STILLS, done)


def LoadStartWindow():
	win = _win["w"] = GemRB.LoadWindow(0, "START", WINDOW_CENTER)
	win.AddAlias("WIN_START")                # harness "press" steps find the window by this name
	# smaller than the screen: without the flag WindowManager draws a STON10* stone frame around it,
	# art Dark Sun lacks ("Couldn't find 'STON10L'"; save-ston10l-warning)
	win.SetFlags(WF_BORDERLESS, OP_OR)
	return win


def _show(ids, visible):
	win = _win["w"]
	for cid in ids:
		win.GetControl(cid).SetVisible(visible)


def ShowMenu():
	_show(PICKER_IDS + (TITLE_ID,) + tuple(LINE_ID + i for i in range(4)), False)
	_show(MENU_IDS, True)
	win = _win["w"]
	win.GetControl(QUIT_ID).MakeEscape()
	win.GetControl(LOAD_ID).SetState(IE_GUI_BUTTON_ENABLED if GemRB.GetSaveGames() else IE_GUI_BUTTON_DISABLED)


def _ShowPicker(next_text, next_handler, begin_text, begin_handler):
	"""The party picker and the load view share the picker controls: title, four lines, Next/Begin/Back."""
	win = _win["w"]
	_show(MENU_IDS, False)
	_show(PICKER_IDS + (TITLE_ID,) + tuple(LINE_ID + i for i in range(4)), True)
	for cid, text, handler in ((NEXT_ID, next_text, next_handler), (BEGIN_ID, begin_text, begin_handler)):
		win.GetControl(cid).SetText(text)
		win.GetControl(cid).OnPress(handler)
	win.GetControl(BACK_ID).MakeEscape()


# ---------------------------------------------------------------- display options
# The picker as the Esc menu's Options view (DSPauseMenu.ShowOptions): Next = Mode, Begin = Scale, Back. The
# values go on the lines, not the buttons: "Mode: window" does not fit the picker's 117 px stone button.
def ShowOptions(note=None):
	import DSOptions
	h = DSOptions.StoredHeight()
	if note is None:
		note = "Smaller scale, bigger interface"
		if h != GemRB.GetSystemVariable(SV_HEIGHT):
			note = "Scale %d at next start" % h
	_ShowPicker("Mode", ToggleFullScreen, "Scale", NextScale)
	win = _win["w"]
	win.GetControl(TITLE_ID).SetText("Display")
	lines = ["Mode: " + ("full screen" if DSOptions.IsFullScreen() else "window"), "Scale: %d" % h, "", note]
	for i in range(4):
		win.GetControl(LINE_ID + i).SetText(lines[i])


def ToggleFullScreen():
	import DSOptions
	ok = DSOptions.SetFullScreen(not DSOptions.IsFullScreen())
	ShowOptions(None if ok else "Cannot store settings")


def NextScale():
	import DSOptions
	ok = DSOptions.NextHeight() is not None
	ShowOptions(None if ok else "Cannot store settings")


# the picker's parties: the rows of dsparty.2da, then (DS2) one per DS1 save that holds a readable party
Imports = []               # [(save name, GAM path, members)]
ImportIdx = None           # the Imports entry shown, None = the pregen party Party


def ShowParties():
	global Party, Imports, ImportIdx
	import DSImportParty
	Party = min(Party, GemRB.LoadTable("dsparty").GetRowCount())   # DS2 has one party, its default party
	Imports = [(n, g, m) for n, g in DSImportParty.Saves() for m in [DSImportParty.Members(g)] if m]
	ImportIdx = None
	_ShowPicker("Next", NextParty, "Begin", BeginPregen)
	ShowParty()


# ---------------------------------------------------------------- load saved game
# GemRB's own saves (GemRB.GetSaveGames, newest first as GUILOAD.py lists them reversed), one at a time in
# the picker: "Next save" cycles, "Load" loads it as GUILOAD.LoadGamePress does (LoadGame + EnterGame;
# SetupGame.py does not run, Game.EnterGame does).
Saves = []
SaveIdx = 0


def ShowSaves():
	global Saves, SaveIdx
	Saves = list(reversed(GemRB.GetSaveGames()))
	SaveIdx = 0
	if not Saves:
		return
	_ShowPicker("Next save", NextSave, "Load", LoadSave)
	ShowSave()


def NextSave():
	global SaveIdx
	SaveIdx = (SaveIdx + 1) % len(Saves)
	ShowSave()


def ShowSave():
	win, save = _win["w"], Saves[SaveIdx]
	win.GetControl(TITLE_ID).SetText("%d. %s" % (SaveIdx + 1, save.GetName()))
	# no GetGameDate(): GemRB builds it from IE strrefs our dialog.tlk lacks (a blank line and a tlk seek error)
	lines = ["", "Saved %s" % save.GetDate(), "", "%d of %d saved games" % (SaveIdx + 1, len(Saves))]
	for i in range(4):
		win.GetControl(LINE_ID + i).SetText(lines[i])


def LoadSave():
	save = Saves[SaveIdx]
	win = _win.pop("w", None)
	if win:
		win.Close()
	GemRB.LoadGame(save)
	GemRB.EnterGame()


def NextParty():
	global Party, ImportIdx
	count = GemRB.LoadTable("dsparty").GetRowCount()
	if ImportIdx is not None and ImportIdx + 1 < len(Imports):
		ImportIdx += 1
	elif ImportIdx is None and Party == count and Imports:
		ImportIdx = 0
	else:
		ImportIdx = None
		Party = Party % count + 1
	ShowParty()


def ShowParty():
	win = _win["w"]
	if ImportIdx is not None:
		import DSImportParty
		name, _gam, members = Imports[ImportIdx]
		win.GetControl(TITLE_ID).SetText("Dark Sun 1: %s" % name)
		for i in range(4):
			win.GetControl(LINE_ID + i).SetText(DSImportParty.Describe(members[i]) if i < len(members) else "")
		return
	parties, members = GemRB.LoadTable("dsparty"), GemRB.LoadTable("dspregen")
	win.GetControl(TITLE_ID).SetText("%d. %s" % (Party, GemRB.GetString(parties.GetValue(str(Party), "NAME_REF"))))
	lines = [GemRB.GetString(members.GetValue(r, 2)) for r in range(members.GetRowCount())
	         if members.GetValue(r, 0) == Party]
	for i in range(4):
		win.GetControl(LINE_ID + i).SetText(lines[i] if i < len(lines) else "")


def BeginPregen():
	global CustomParty, ImportSave
	CustomParty = None
	ImportSave = None if ImportIdx is None else Imports[ImportIdx][1]
	NewGame()


def OpenCustomParty():
	import DSCharGen
	win = _win.get("w")
	if win:
		win.SetVisible(False)
	DSCharGen.OpenPartyFormation(on_back=ReturnFromCharGen, on_begin=BeginCustomParty)


def ReturnFromCharGen():
	win = _win.get("w")
	if win:
		win.SetVisible(True)
		win.Focus()


def BeginCustomParty(drafts):
	global CustomParty, ImportSave
	CustomParty = list(drafts)
	ImportSave = None
	win = _win.pop("w", None)
	if win:
		win.Close()
	NewGame()


def NewGame():
	GemRB.LoadGame(None)
	# this is needed, so the game loop runs and the load happens
	# before other code (eg. CreatePlayer) depending on it is run
	GemRB.SetNextScript("SetupGame")
