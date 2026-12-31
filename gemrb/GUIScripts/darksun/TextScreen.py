# Dark Sun port: cinematic picture screens triggered by IE TextScreen() (task cinematic-requests).
#
# REQUEST(6, who, n) translates to TextScreen("DSCIN<n>"), which pauses the game and sets EF_TEXTSCREEN;
# GemRB then calls TextScreen.StartTextScreen().
#   DSCIN200: ruined temple (CMAT/CPAL 200, GPL 177) — 320x200, 3x = 960x600 (2x DSC200S = 640x400)
#   DSCIN300: Kraxis (CMAT/CPAL 300, GPL 62)         — 318x198, 3x = 954x594 (2x DSC300S = 636x396)
#   DSCIN100: ending (GPL 62)                        — DSENDING and DSCREDIT
#   D2STL<n>, D2CREDIT (DS2, tasks ds2-intro-cinematic, ds2-intro-stills-use): sequences, one 2DA row per picture
#     (tools/cinematics.ds2); each picture holds for its HOLD ms or until click / Enter, Esc ends the whole
#     sequence. D2STL<n>, the captioned (voiceless) story stills, stand in for cinematic n only when the player's
#     DS2 has no n.FLI, as in DSUN.EXE: 1 at startup (Start.PlayIntro -> ShowStills), 2-5 from the scripts, which
#     then say TextScreen("D2STL<n>") where they would say StartMovie("D2FLI<n>") (translate/actions.py).
#   DSDECREE (DS1, tasks ds1-decree-scroll, ds1-intro-playback): a movie, King Tectuktitlay's decree and the gate to
#     the arena (CINE.GFF ACF 9-10, tools/acf2mve.py), played once on a new game by the start area's script
#     (build_game.new_game_decree); any key ends it. Skipped under SkipIntroVideos (the test cfg) unless the game
#     global DSSHOWINTRO is set.
#
# Shown modal over pure black, auto-dismissing after 14 s (~1000 VGA retraces in DSUN.EXE), or sooner on
# click / Esc / Enter. Closing unpauses the game so the calling script continues.
import time

import GemRB
from GUIDefines import *

HOLD_MS = 14000
IE_GUI_INVALID = 255  # Control.h: creates a top-level Window in GemRB.CreateView
WIN_ID = 61           # not LoadScreen's 0: a new game's intro opens while the load screen is still up
PICTURES = {
	"DSCIN200": ((960, 600), ("DSC200S", 640, 400)),
	"DSCIN300": ((954, 594), ("DSC300S", 636, 396)),
}

SHOW_INTRO_VAR = "DSSHOWINTRO"  # game global: play the decree even with SkipIntroVideos (harness scenarios)

_state = {"win": None, "name": "", "frames": [], "i": 0, "gen": 0, "done": None}


# The won ending's credits (DS2 REQUEST(19, .., 0, 1), ds2-ending-cinematic): never skipped as an intro, and the
# game ends when they close (the translated block would otherwise show them again on its next tick).
ENDINGS = ("D2CREDIT",)

# The stills of a missing DS2 cinematic, never skipped in play either: they stand where StartMovie() would.
STILLS = ("D2STL1", "D2STL2", "D2STL3", "D2STL4", "D2STL5")


# Movies (movies/<name>.mve) shown through TextScreen() and not StartMovie(), which would ignore SkipIntroVideos.
MOVIES = ("DSDECREE",)


def _Skipped(name):
	"""Intros (not the pictures, stills and endings of the game's own scripts) are left out under SkipIntroVideos."""
	if name in PICTURES or name in ENDINGS or name in STILLS or not GemRB.GetVar("SkipIntroVideos") or GemRB.GetGameVar(SHOW_INTRO_VAR):
		return False
	print("[TextScreen] skip %s (SkipIntroVideos)" % name)
	return True


def PlayMovie(name, again=1):
	"""Play movies/<name>.mve; returns when it has ended or a key was pressed. again=0: only the first time since
	GemRB started (GemRB sets the variable <name> after a movie it found)."""
	if not again and GemRB.GetVar(name):
		return
	if GemRB.GetVar("DSHarness"):
		import DSHarness
		DSHarness.MovieStarts(name)
	print("[TextScreen] movie %s" % name)
	start = time.time()   # the time tells a key press from the film's own end (ds1_intro, ds1_decree)
	GemRB.PlayMovie(name, again)
	print("[TextScreen] movie %s ended after %d s" % (name, time.time() - start))


def _Frames(name):
	"""The pictures of TextScreen(name): one of PICTURES, or the rows of the 2DA <name> (a sequence such as
	DS2's D2STL<n>/D2CREDIT, tools/cinematics.ds2: BIG W H SMALL W2 H2 HOLD). [] for a text panel."""
	if name in PICTURES:
		(w3, h3), (small, w2, h2) = PICTURES[name]
		return [(name, w3, h3, small, w2, h2, HOLD_MS)]
	tab = GemRB.LoadTable(name, True, True)
	if not tab or tab.GetColumnCount() != 7:
		return []
	return [tuple(tab.GetValue(r, c, GTV_STR if c in (0, 3) else GTV_INT) for c in range(7))
	        for r in range(tab.GetRowCount())]


def _ShowFrame():
	"""Show frame i of the current sequence, held for its HOLD ms or until a click. The first frame opens the
	modal window; later ones resize it and swap its background (closing and reopening a window per frame
	raced with GemRB's deferred window close)."""
	big, w3, h3, small, w2, h2, hold = _state["frames"][_state["i"]]
	sw = GemRB.GetSystemVariable(SV_WIDTH)
	sh = GemRB.GetSystemVariable(SV_HEIGHT)
	if sw >= w3 and sh >= h3:
		res, pw, ph = big, w3, h3
	else:
		res, pw, ph = small, w2, h2
	frame = {"x": max(0, (sw - pw) // 2), "y": max(0, (sh - ph) // 2), "w": pw, "h": ph}
	win = _state["win"]
	if win is None:
		win = GemRB.CreateView(WIN_ID, IE_GUI_INVALID, frame)
		win.AddAlias("DSCINE")
		win.OnClose(_OnClose)
		btn = win.CreateButton(0, 0, 0, pw, ph)   # click / Enter: next picture (the last one ends the screen)
		btn.OnPress(_Next)
		btn.MakeDefault(True)
		skip = win.CreateButton(1, 0, 0, 1, 1)    # Esc: end the whole screen
		skip.OnPress(EndTextScreen)
		skip.MakeEscape(True)
		_state["win"] = win
		_state["btn"] = btn
		win.SetBackground(res)
		win.ShowModal(MODAL_SHADOW_BLACK)
	else:
		win.SetFrame(frame)
		_state["btn"].SetFrame({"x": 0, "y": 0, "w": pw, "h": ph})
		win.SetBackground(res)
	_state["gen"] += 1
	gen = _state["gen"]
	GemRB.SetTimer(lambda: _Timeout(gen), hold, 0)
	n = len(_state["frames"])
	print("[TextScreen] show %s (%s %dx%d%s)" % (_state["name"], res, pw, ph,
	      " frame %d/%d" % (_state["i"] + 1, n) if n > 1 else ""))


def _Timeout(gen):
	if gen == _state["gen"] and _state["win"] is not None:   # not a timer of an earlier frame or screen
		_Next()


def _Next():
	if _state["win"] is None:
		return
	_state["i"] += 1
	if _state["i"] < len(_state["frames"]):
		_ShowFrame()
	else:
		EndTextScreen()


def IsOpen():
	return _state["win"] is not None


def ShowStills(name, done):
	"""The picture sequence <name> outside a game (the start menu), then done(); False if there is none."""
	frames = _Frames(name)
	if not frames or _state["win"] is not None:
		return False
	_state.update(name=name, frames=frames, i=0, done=done)
	try:
		_ShowFrame()
	except Exception as e:     # the menu is up behind it: go on there
		print("[TextScreen] cannot show %s: %r" % (name, e))
		_state["win"] = True
		_OnClose()
	return True


def StartTextScreen():
	if _state["win"] is not None:
		EndTextScreen()
	name = (GemRB.GetGameString(STR_TEXTSCREEN) or "").upper()
	if not name:
		GemRB.GamePause(0, 3)
		return

	if name in MOVIES or name == "DSCIN100":
		if name == "DSCIN100" or not _Skipped(name):
			# GAMEWIN's pause hotkey otherwise intercepts Esc before the movie.
			gamewin = GemRB.GetView("GAMEWIN")
			if gamewin:
				gamewin.SetDisabled(True)
			try:
				if name == "DSCIN100":
					PlayMovie("DSENDING")
					PlayMovie("DSCREDIT")
					# GPL 62 handler 4 still owes the party its victory dialog and rewards.
				else:
					PlayMovie(name)
			finally:
				if gamewin:
					gamewin.SetDisabled(False)
		GemRB.GamePause(0, 3)
		return

	GemRB.GamePause(1, 3)
	gamewin = GemRB.GetView("GAMEWIN")
	if gamewin:
		gamewin.SetDisabled(True)

	sw = GemRB.GetSystemVariable(SV_WIDTH)
	sh = GemRB.GetSystemVariable(SV_HEIGHT)

	frames = _Frames(name)
	if frames:
		if _Skipped(name):
			GemRB.GamePause(0, 3)
			if gamewin:
				gamewin.SetDisabled(False)
			return
		_state["name"] = name
		_state["frames"] = frames
		_state["i"] = 0
		try:
			_ShowFrame()
		except Exception as e:     # never leave the game paused behind a screen that did not open
			print("[TextScreen] cannot show %s: %r" % (name, e))
			_state["win"] = True
			_OnClose()
		return

	# Unknown table name: centred text panel with dismiss button
	pw, ph = min(640, sw), min(240, sh)
	x, y = max(0, (sw - pw) // 2), max(0, (sh - ph) // 2)
	win = GemRB.CreateView(WIN_ID, IE_GUI_INVALID, {"x": x, "y": y, "w": pw, "h": ph})
	win.AddAlias("DSCINE")
	win.OnClose(_OnClose)
	win.CreateLabel(0x10000001, 24, 32, pw - 48, ph - 104, "NORMAL", name,
	                IE_FONT_ALIGN_CENTER | IE_FONT_ALIGN_MIDDLE)
	btn = win.CreateButton(0, (pw - 180) // 2, ph - 56, 180, 36)
	btn.SetText("Continue")
	btn.OnPress(EndTextScreen)
	btn.MakeEscape(True)
	btn.MakeDefault(True)
	_state["win"] = win
	_state["name"] = name
	win.ShowModal(MODAL_SHADOW_BLACK)
	print("[TextScreen] show %s (panel)" % name)


def _OnClose():
	if _state["win"] is None:
		return
	name = _state["name"]
	_state["win"] = None
	_state["name"] = ""
	_state["frames"] = []
	_state["gen"] += 1
	done, _state["done"] = _state["done"], None
	if done:                       # ShowStills: no game is loaded, so nothing to unpause
		print("[TextScreen] close %s" % name)
		done()
		return
	gamewin = GemRB.GetView("GAMEWIN")
	if gamewin:
		gamewin.SetDisabled(False)
	GemRB.GamePause(0, 3)
	print("[TextScreen] close %s" % name)
	if name in ENDINGS:            # the won GAME_OVER: the game ends, back to the start menu (as DSPauseMenu.QuitToMenu)
		if GemRB.GetVar("DSHarness"):
			import DSHarness
			DSHarness.QuittingToMenu()
		GemRB.QuitGame()
		GemRB.SetNextScript("Start")


def EndTextScreen():
	win = _state["win"]
	if win is None:
		return
	try:
		win.Close()
	except AttributeError:
		pass
	_OnClose()
