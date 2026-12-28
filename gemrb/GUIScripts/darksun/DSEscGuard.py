# Dark Sun port: keep Esc from hiding the game window (GemRB b33f0e7 crash).
#
# When Esc reaches the focused GAMEWIN without a view consuming it, Window::OnKeyPress (or the
# WindowManager's "force close disabled window" path) calls Close() on it, which hides it.
# WindowManager::NextEventWindow still falls back to gameWin for mouse events, so the next mouse
# move asserts in Window.cpp:565 (target->IsVisible()) and the game aborts (seen twice in play
# tests, both right after Esc).
#
# Global button hotkeys are checked before any window sees the key. A zero-size button inside
# GAMEWIN only receives events while GAMEWIN is enabled, so:
#  - no top window open: the guard eats Esc and does what GameControl does (cancel target mode);
#  - a top window (inventory, map) is open: CreateTopWinLoader has disabled GAMEWIN, the guard
#    declines, and Esc reaches the top window, which closes as usual.
#
# Install() must run after the engine adds GameControl to GAMEWIN (that happens after
# Game.EnterGame returns): a window focuses the first focusable subview added to it, and the
# guard button must not take key focus from GameControl. So EnterGame schedules it on a timer.
import GemRB
import GUICommon
from GUIDefines import *

GUARD_ID = 99
_state = {"button": False, "pending": False}


def _OnEsc():
	# Esc first cancels a target mode (as GameControl does); otherwise it pauses and opens the menu
	if GemRB.GameControlGetTargetMode() != TARGET_MODE_NONE:
		print("[DSEscGuard] Esc caught: target mode cancelled")
		GemRB.GameControlSetTargetMode(TARGET_MODE_NONE)
		return
	# the store window does not disable GAMEWIN either, so its Done button never got the Esc and the
	# pause menu opened over the store: Esc leaves the store, like Done (task store-selection-reset)
	import sys
	store = sys.modules.get("GUISTORE")
	if store and getattr(store, "S", {}).get("win"):
		# an item description over the store goes first (task store-item-info)
		if store.CloseInfo():
			print("[DSEscGuard] Esc caught: close the item description")
			return
		print("[DSEscGuard] Esc caught: close the store")
		store.CloseStoreWindow()
		return
	# the modal menu does not disable GAMEWIN's hotkeys, so this guard also gets the Esc that closes it
	import DSDeathScreen
	if DSDeathScreen.IsOpen() or DSDeathScreen.PartyDead():
		# no pause menu over a dead party: its Save reaches 0.9.5's CanSave, which crashes on GetPC(0, true)
		print("[DSEscGuard] Esc caught: party dead, death screen stays")
		return
	import DSPauseMenu
	if DSPauseMenu.IsNaming():
		print("[DSEscGuard] Esc caught: close the save-name window")
		DSPauseMenu.CloseSaveName()
		return
	import DSOptionsPanel
	if DSOptionsPanel.IsOpen():
		print("[DSEscGuard] Esc caught: options panel back to the pause menu")
		DSOptionsPanel.Close()
		return
	if DSPauseMenu.IsOpen():
		print("[DSEscGuard] Esc caught: close the pause menu")
		DSPauseMenu.Close()
		return
	import DSWindows
	if DSWindows.CloseTop():
		print("[DSEscGuard] Esc caught: close the window in front")
		return
	print("[DSEscGuard] Esc caught: pause menu")
	DSPauseMenu.Open()


def _TryInstall():
	if not _state["pending"]:
		return
	gamewin = GemRB.GetView("GAMEWIN")
	try:
		GUICommon.GameControl.GetFrame()  # raises until GameControl is in GAMEWIN
	except RuntimeError:
		return
	if not gamewin:
		return
	if not _state["button"]:
		btn = gamewin.CreateButton(GUARD_ID, 0, 0, 0, 0)
		btn.OnPress(_OnEsc)
		btn.MakeEscape(True)
		_state["button"] = True
		print("[DSEscGuard] installed")
	# GAMEWIN outlives GameControl (it is rebuilt on every load), and a window refocuses its
	# remaining controls when the focused one is removed: give key focus back to GameControl.
	GUICommon.GameControl.Focus()
	_state["pending"] = False


def Install():
	"""Call from Game.EnterGame. Retries every 100 ms for up to 5 s until GameControl exists."""
	_state["pending"] = True
	GemRB.SetTimer(_TryInstall, 100, 50)
