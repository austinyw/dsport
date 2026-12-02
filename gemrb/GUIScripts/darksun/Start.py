# Dark Sun port: the start menu (replaces the demo's Start.py).
#
# DS1's main menu (task startup-menu): the title card with START GAME / CREATE CHARACTERS / LOAD SAVED GAME /
# EXIT TO DOS as stone buttons carrying the original lettering (start.chu, art by tools/startui.py).
# "Start game" turns the window into the party picker (task ds1-party-chargen): the name and the four
# members of one pre-generated party (dsparty.2da / dspregen.2da, tools/pregens.py) under the title card,
# "Next party" cycles through the five, "Begin" starts the game with that party (SetupGame.py reads
# Start.Party), "Back" returns to the menu. "Create characters" opens DSCharGen (task chargen-hub;
# SetupGame.py reads Start.CustomParty). "Load saved game" stays disabled until there is a load screen.
import GemRB
from GUIDefines import *

Name = "Jora the Seeker"   # the demo protagonist's name (harness scenarios without a "party", SetupGame.py)
Party = 1                  # the chosen pregen party (dsparty.2da row)
CustomParty = None         # list of DSCharGenRules draft dicts when starting a custom party

START_ID, QUIT_ID, LOAD_ID, CUSTOM_ID = 0, 1, 2, 5       # the DS1 menu (start.chu)
NEXT_ID, BEGIN_ID, BACK_ID = 4, 6, 7                     # the party picker
MENU_IDS, PICKER_IDS = (START_ID, CUSTOM_ID, LOAD_ID, QUIT_ID), (NEXT_ID, BEGIN_ID, BACK_ID)
TITLE_ID, LINE_ID = 0x10000010, 0x10000011
_win = {}


def OnLoad():
	menu_harness = False
	if GemRB.GetVar("DSHarness"):
		import DSHarness
		menu_harness = DSHarness.HasMenuSteps()
	# shortcircuiting support for easier development (and non-menu harness scenarios)
	if GemRB.GetVar("SkipIntroVideos") and not menu_harness:
		NewGame()
		return

	win = LoadStartWindow()
	win.GetControl(START_ID).OnPress(ShowParties)
	win.GetControl(CUSTOM_ID).OnPress(OpenCustomParty)
	win.GetControl(LOAD_ID).SetState(IE_GUI_BUTTON_DISABLED)
	win.GetControl(QUIT_ID).OnPress(lambda: GemRB.Quit())
	for cid, text, handler in ((NEXT_ID, "Next party", NextParty), (BEGIN_ID, "Begin", BeginPregen),
	                           (BACK_ID, "Back", ShowMenu)):
		btn = win.GetControl(cid)
		btn.SetFont("NORMAL")
		btn.SetText(text)
		btn.OnPress(handler)
	ShowMenu()
	GemRB.LoadMusicPL("theme.mus")
	if menu_harness:
		import DSHarness
		DSHarness.StartMenu()


def LoadStartWindow():
	win = _win["w"] = GemRB.LoadWindow(0, "START", WINDOW_CENTER)
	win.AddAlias("WIN_START")                # harness "press" steps find the window by this name
	return win


def _show(ids, visible):
	win = _win["w"]
	for cid in ids:
		win.GetControl(cid).SetVisible(visible)


def ShowMenu():
	_show(PICKER_IDS + (TITLE_ID,) + tuple(LINE_ID + i for i in range(4)), False)
	_show(MENU_IDS, True)
	_win["w"].GetControl(QUIT_ID).MakeEscape()


def ShowParties():
	_show(MENU_IDS, False)
	_show(PICKER_IDS + (TITLE_ID,) + tuple(LINE_ID + i for i in range(4)), True)
	_win["w"].GetControl(BACK_ID).MakeEscape()
	ShowParty()


def NextParty():
	global Party
	Party = Party % GemRB.LoadTable("dsparty").GetRowCount() + 1
	ShowParty()


def ShowParty():
	win = _win["w"]
	parties, members = GemRB.LoadTable("dsparty"), GemRB.LoadTable("dspregen")
	win.GetControl(TITLE_ID).SetText("%d. %s" % (Party, GemRB.GetString(parties.GetValue(str(Party), "NAME_REF"))))
	lines = [GemRB.GetString(members.GetValue(r, 2)) for r in range(members.GetRowCount())
	         if members.GetValue(r, 0) == Party]
	for i in range(4):
		win.GetControl(LINE_ID + i).SetText(lines[i] if i < len(lines) else "")


def BeginPregen():
	global CustomParty
	CustomParty = None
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
	global CustomParty
	CustomParty = list(drafts)
	win = _win.pop("w", None)
	if win:
		win.Close()
	NewGame()


def NewGame():
	GemRB.LoadGame(None)
	# this is needed, so the game loop runs and the load happens
	# before other code (eg. CreatePlayer) depending on it is run
	GemRB.SetNextScript("SetupGame")
