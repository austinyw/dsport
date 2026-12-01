# Dark Sun port: the start menu (replaces the demo's Start.py).
#
# "New game" turns the start window into the party picker (task ds1-party-chargen): the title and the four
# members of one pre-generated party (dsparty.2da / dspregen.2da, tools/pregens.py), "Next party" cycles
# through the five, "Begin" starts the game with that party (SetupGame.py reads Start.Party), and
# "Custom party" opens DSCharGen (task chargen-hub; SetupGame.py reads Start.CustomParty).
# Placeholder look: the demo's START window, its BTNHOR buttons and the NORMAL font.
import GemRB
from GUIDefines import *

Name = "Jora the Seeker"   # the demo protagonist's name (harness scenarios without a "party", SetupGame.py)
Party = 1                  # the chosen pregen party (dsparty.2da row)
CustomParty = None         # list of DSCharGenRules draft dicts when starting a custom party

NEXT_ID, CUSTOM_ID, TITLE_ID, LINE_ID = 4, 5, 0x10000010, 0x10000011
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

	win = _win["w"] = GemRB.LoadWindow(0, "START")
	win.AddAlias("WIN_START")                # harness "press" steps find the window by this name
	win.GetControl(3).SetVisible(False)      # the demo's name field: names come with the pregens
	new, quit = win.GetControl(0), win.GetControl(1)
	new.SetText("New game")
	new.OnPress(ShowParties)
	quit.SetText("Quit")
	quit.OnPress(lambda: GemRB.Quit())
	quit.MakeEscape()
	win.GetControl(0x10000002).SetText(GemRB.Version)
	GemRB.LoadMusicPL("theme.mus")
	if menu_harness:
		import DSHarness
		DSHarness.StartMenu()


def ShowParties():
	win = _win["w"]
	win.GetControl(0x10000002).SetVisible(False)
	win.CreateLabel(TITLE_ID, 20, 30, 760, 30, "NORMAL", "", IE_FONT_ALIGN_CENTER | IE_FONT_SINGLE_LINE)
	for i in range(4):
		win.CreateLabel(LINE_ID + i, 20, 80 + 34 * i, 760, 30, "NORMAL", "", IE_FONT_ALIGN_CENTER | IE_FONT_SINGLE_LINE)
	nxt = win.CreateButton(NEXT_ID, 260, 240, 279, 50)
	nxt.SetSprites("BTNHOR", 0, 0, 1, 2, 3)
	nxt.SetFont("NORMAL")
	nxt.SetText("Next party")
	nxt.OnPress(NextParty)
	custom = win.CreateButton(CUSTOM_ID, 260, 420, 279, 50)
	custom.SetSprites("BTNHOR", 0, 0, 1, 2, 3)
	custom.SetFont("NORMAL")
	custom.SetText("Custom party")
	custom.OnPress(OpenCustomParty)
	begin = win.GetControl(0)
	begin.SetText("Begin")
	begin.OnPress(BeginPregen)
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
