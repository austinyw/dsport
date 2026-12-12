# Dark Sun port: the party death screen (task ds-party-death-screen).
#
# When the whole party is dead (Game.EnterGame sets protagonist mode 2: DS1 and DS2 have no protagonist,
# any of the four PCs can lead and die), GemRB's Game::UpdateScripts calls GUIWORLD.DeathWindow, which hides
# the game GUI and runs GUIWORLD.DeathWindowEnd 10 ticks later. The stock DeathWindowEnd plays "deathand"
# (missing here) and loads window 17 of the game's window pack, which the port has not: "win cannot be null"
# left the game paused with no window (a soft lock). Install() points GUIWORLD.DeathWindowEnd at Open(): the
# pause menu's window (DSPauseMenu.MakeWindow) shown modal over the paused game, with
#   Load game (when there are saves): back to the start menu's load view (Start.py, DSOpenLoad)
#   Main menu: back to the start menu        Exit game: quit GemRB
import GemRB
from GUIDefines import *

TITLE = "Your party has perished."
_state = {"win": None}


def Install():
	import GUIWORLD
	GUIWORLD.DeathWindowEnd = Open


def IsOpen():
	return _state["win"] is not None


STATE_NOSAVE = 0xfc0   # ie_stats.h _DEAD_STATES: what Game::EveryoneDead counts as dead in mode 2


def PartyDead():
	"""Every PC dead (mode 2's game over), also in the 10 ticks before the death screen opens."""
	from ie_stats import IE_STATE_ID
	n = GemRB.GetPartySize()
	return all(GemRB.GetPlayerStat(pc, IE_STATE_ID) & STATE_NOSAVE for pc in range(1, n + 1))


def Open():
	if _state["win"]:
		return
	import DSPauseMenu
	DSPauseMenu.Close()   # an Esc in the 10 ticks before this opened the menu: the death screen replaces it
	GemRB.GamePause(1, 3)
	win = _state["win"] = DSPauseMenu.MakeWindow("DSDEATH")
	buttons = [("Main menu", QuitToMenu), ("Exit game", ExitGame)]
	if GemRB.GetSaveGames():
		buttons.insert(0, ("Load game", LoadGame))
	DSPauseMenu.SetView(win, TITLE, buttons)
	win.ShowModal(MODAL_SHADOW_GRAY)
	print("[DSDeathScreen] open")


def _Close():
	win = _state["win"]
	_state["win"] = None
	if win:
		win.Close()


def LoadGame():
	GemRB.SetVar("DSOpenLoad", 1)   # Start.OnLoad opens its load view
	QuitToMenu()


def QuitToMenu():
	_Close()
	if GemRB.GetVar("DSHarness"):
		import DSHarness
		DSHarness.QuittingToMenu()
	GemRB.QuitGame()
	GemRB.SetNextScript("Start")


def ExitGame():
	_Close()
	GemRB.QuitGame()
	GemRB.Quit()
