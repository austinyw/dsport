# Dark Sun port: in-game half of the test harness (driver: dsport/tools/harness.py).
#
# Enabled by DSHarness=1 in the cfg. Reads scenario.json from $DS_HARNESS_DIR, default
# <OUT>/harness/current (this file runs from <OUT>/gui/GUIScripts/darksun, OUT = dsport/build by default, tools/paths.py)
# (written by the driver, with dialog tables resolved from the .d sources), sets up the start
# state, runs the steps one at a time and appends JSON events to events.jsonl next to it.
# Then quits cleanly (which also flushes GemRB.log).
#
# Steps (one dict each; the first key names it):
#   {"move": [x, y]}                 party walks there
#   {"jump": [x, y]}                 party teleports there (same area)
#   {"click": [x, y] | "DS318"}      left click on that area point (view centred there; camera
#                                    stops following the party), e.g. an info point; or on a
#                                    creature (its feet: GemRB hit-tests the selection circle),
#                                    aimed at its screen position (Aim); "center": false keeps the view.
#                                    A point on bare ground (no region, container or door) that is
#                                    impassable or out of the party's sight (maybe unexplored) fails:
#                                    GemRB drops such a click; "unseen": true allows an explored point
#                                    out of sight
#   {"do": "IE action", "who": 1}    run an action as party member `who` (default 1; 0 = the area)
#                                    who 0 clears the hovered actor first (GemRB runs slot 0 on the
#                                    hover object); after a click or hover it also rests the mouse left
#                                    of the area, so no door, container or info point takes it (OffArea)
#   {"key": "esc"}                   the driver posts a key press to the game window
#   {"talk": "DS318", "dlg": "G..."} the actor starts its dialog with Player1 ("pc": N: with PlayerN)
#   {"say": "text" | 3}              choose a reply by text substring or transition index
#   {"continue": true}               press continue/end on a page without replies
#   {"continue": "mouse"}            the same by a real left click on the continue/end button
#   {"continue_shown": "shotname"}   expect: the continue/end button is drawn (two shots, with it and with its
#                                    window moved off screen, differ inside the button's frame)
#   {"no_reply": "text"}             expect: no offered reply contains the text (auto-continues first)
#   {"expect": "<trigger>", "label": "..."}   evaluate a trigger, record pass/fail
#   {"view": [x, y], "label": "..."} expect: the view is centred on that area point (ViewAt; "not": true =
#                                    it is not); turn SF_CENTERONACTOR off first, or the view follows the party
#   {"shot": "name"}                 ask the driver for a screenshot
#   {"shot_pixels": "name", "rgb": [r, g, b], "tol": 8, "rect": [x, y, w, h], "min": n, "max": n}
#                                    expect: count the pixels of an earlier shot near a colour
#   {"wait": ms}                     do nothing for a while
#   {"until": "<trigger>", "timeout": ms}     wait until a trigger (or a list of lines, as in expect) is true
#   {"py": "code", "retry": ms}      run Python; "retry" reruns it each tick while it raises, up to ms
#   {"press": ["DSPAUSE", "Save game"]}   press a button of an in-game window (see Press); pressing
#                                   the pause menu's Main menu acts as a "to_menu" step
# Pages without replies are passed automatically when the next step is a "say" (auto_continue).
# menu_steps (Start / CharGen screens, before the game) take "py", "shot", "wait", "key" and:
#   {"press": ["WIN_CG_HUB", 10]}    press a button (by ID, or by button text) through GemRB's events, see Press
#   {"type": "Kai"}                  the driver types text into the focused control
# "The driver posts / types": on a window-free run (scenario "input": "game") DSHarness pushes those SDL
# events itself instead (see "in-game input" below).
import json
import os
import re
import time

import GemRB

TICK = 250
# MenuTick runs on one repeating timer. It used to re-arm itself with GemRB.SetTimer(MenuTick, TICK, 1), but
# SetTimer(f, ms, n) fires n + 1 times (Timer::Update counts repeats down to 0, then fires once more), so
# every tick started two: the ticks doubled and GemRB stalled about 8 s into the menus (frames seconds
# apart, posted input handled late). Re-arming with n = 0 is no cure either: it adds a timer to
# Interface::timers (a deque) while GemRB iterates it, and the chain once stopped.
_menu_timer = []
_game_timer = []   # the same for Tick: a loaded game calls Start() again (to_menu, return_steps)
_here = os.path.dirname(os.path.abspath(__file__))
# the driver passes each run's own folder (parallel runs, harness.py --all); default: <OUT>/harness/current
DIR = os.environ.get("DS_HARNESS_DIR") or os.path.normpath(os.path.join(_here, "..", "..", "..", "harness", "current"))

S = {}  # run state


def Emit(ev, **kw):
	kw["ev"] = ev
	kw["t"] = int((time.time() - S["t0"]) * 1000)
	if ev in ("click", "hover"):   # the mouse may now rest on a door, container or info point (DoOnArea)
		S["mouse_moved"] = True
	if Recording():   # a marker in GemRB.log: harness.py play_log puts the event among the log's lines
		S["evn"] = kw["n"] = S.get("evn", 0) + 1
		GemRB.Log(3, "DSHarness", "ev %d %s" % (kw["n"], ev))   # 3: LOG_MESSAGE
	with open(os.path.join(DIR, "events.jsonl"), "a", encoding="utf-8") as f:
		f.write(json.dumps(kw, ensure_ascii=False) + "\n")
	if ev in DRIVER_EVENTS and InGameInput():
		_InputQueue(kw)


# ---------------------------------------------------------------- in-game input

# Events the driver (tools/harness.py) carries out. With the scenario's "input": "game" (harness.py sets it for
# a run on SDL's dummy video driver, task harness-input-in-game) DSHarness does it itself: it pushes the SDL
# events a real mouse or keyboard would make (SDL_PushEvent through ctypes on the SDL2.dll GemRB loaded), so
# they go through GemRB's own event path (SDLVideoDriver::ProcessEvent -> EventMgr) with no window at all,
# and writes driver.ack. The positions are exact: no WM_MOUSELEAVE garbage as on the hidden desktop.
DRIVER_EVENTS = ("click", "hover", "key", "type", "shot")
_SDL_KEYS = {   # name -> (SDL_Keycode, SDL_Scancode)
	"esc": (27, 41), "space": (32, 44), "enter": (13, 40), "tab": (9, 43), "r": (114, 21), "v": (118, 25), "j": (106, 13),
	"f11": (0x40000044, 68), "f12": (0x40000045, 69), "ctrl": (0x400000E0, 224),
	# arrow keys: GameControl's key scrolling (drag-select-box-frozen)
	"right": (0x4000004F, 79), "left": (0x40000050, 80), "down": (0x40000051, 81), "up": (0x40000052, 82)}
_SDL_KEYS.update({chr(c): (c, 4 + c - 97) for c in range(97, 123)})                  # a-z (task ui-hotkeys)
_SDL_KEYS.update({"f%d" % n: (0x40000039 + n, 57 + n) for n in range(1, 11)})       # F1-F10
_SDL_KEYS.update({str(n): (48 + n, 29 + n) for n in range(1, 10)})                  # top-row 1-9
_SDL_KEYS.update({"kp%d" % n: (0x40000058 + n, 88 + n) for n in range(1, 10)})     # keypad 1-9 (NumLock held)
KMOD_LCTRL = 0x40
KMOD_NUM = 0x1000   # SDLVideoDriver::ProcessEvent maps keypad digits to 1-9 only with NumLock on
_inq = []          # [due time, action, arg] in order; one at a time
_in_timer = []     # one repeating per-frame timer for the whole run
_sdl = []          # (SDL2 CDLL, ctypes module)


def InGameInput():
	return S.get("sc", {}).get("input") == "game"


def _Sdl():
	if not _sdl:
		import sys
		d = S["sc"].get("ctypes_dir")   # a CPython 3.10 DLLs folder: GemRB's python310 ships no _ctypes
		if d and d not in sys.path:
			sys.path.append(d)
		import ctypes
		lib = ctypes.CDLL("SDL2.dll")   # the copy GemRB has loaded (same module handle)
		lib.SDL_PushEvent.argtypes = [ctypes.c_void_p]
		lib.SDL_SetModState.argtypes = [ctypes.c_int]
		_sdl.append((lib, ctypes))
	return _sdl[0]


def _Push(kind, a=None):
	"""Push one SDL2 event (x64 SDL_Event layouts, 56-byte union)."""
	import struct
	lib, ctypes = _Sdl()
	if kind == "move":
		raw = struct.pack("<IIIIIiiii", 0x400, 0, 0, 0, 0, a[0], a[1], 0, 0)
	elif kind in ("down", "up"):   # a: (x, y, button) 1 left, 3 right
		raw = struct.pack("<IIIIBBBBii", 0x401 if kind == "down" else 0x402, 0, 0, 0, a[2],
		                  1 if kind == "down" else 0, 1, 0, a[0], a[1])
	elif kind in ("kdown", "kup"):   # a: key name
		sym, scan = _SDL_KEYS[a]
		raw = struct.pack("<IIIBBBBiiHI", 0x300 if kind == "kdown" else 0x301, 0, 0,
		                  1 if kind == "kdown" else 0, 0, 0, 0, scan, sym, 0, 0)
	elif kind == "wheel":   # a: notches, + away from the user (GameControl: zoom in, 5 % a step)
		raw = struct.pack("<IIIIiiI", 0x403, 0, 0, 0, 0, a, 0)
	elif kind == "mod":
		lib.SDL_SetModState(a)
		return
	else:   # text: SDL_TEXTINPUT, up to 31 UTF-8 bytes
		raw = struct.pack("<III", 0x303, 0, 0) + a.encode("utf-8")[:31].ljust(32, b"\0")
	buf = ctypes.create_string_buffer(raw.ljust(56, b"\0"), 56)
	if lib.SDL_PushEvent(buf) != 1:
		Emit("note", msg="in-game input: SDL_PushEvent refused %s" % kind)


def _Shot(name):
	"""Write the last presented frame to <run>/shots/<name>.bgra (two little-endian int32 w, h, then
	B G R A rows top-down: PrintWindow's layout); harness.py turns it into the PNG. Timers run at the
	start of a frame, after SwapBuffers presented the previous one with the window as render target."""
	import struct
	lib, ctypes = _Sdl()
	vp = ctypes.c_void_p
	lib.SDL_GetWindowFromID.restype = vp
	lib.SDL_GetRenderer.restype = vp
	lib.SDL_GetRenderer.argtypes = [vp]
	lib.SDL_GetRenderTarget.restype = vp
	lib.SDL_GetRenderTarget.argtypes = [vp]
	lib.SDL_SetRenderTarget.argtypes = [vp, vp]
	lib.SDL_GetRendererOutputSize.argtypes = [vp, vp, vp]
	lib.SDL_RenderReadPixels.argtypes = [vp, vp, ctypes.c_uint32, vp, ctypes.c_int]
	ren = None
	for i in range(1, 11):
		win = lib.SDL_GetWindowFromID(i)
		ren = win and lib.SDL_GetRenderer(win)
		if ren:
			break
	if not ren:
		Emit("note", msg="shot %s: no SDL renderer" % name)
		return
	w, h = ctypes.c_int(), ctypes.c_int()
	lib.SDL_GetRendererOutputSize(ren, ctypes.byref(w), ctypes.byref(h))
	w, h = w.value, h.value
	buf = ctypes.create_string_buffer(w * h * 4)
	old = lib.SDL_GetRenderTarget(ren)
	if old:
		lib.SDL_SetRenderTarget(ren, None)
	r = lib.SDL_RenderReadPixels(ren, None, 0x16362004, buf, w * 4)   # SDL_PIXELFORMAT_ARGB8888
	if old:
		lib.SDL_SetRenderTarget(ren, old)
	if r != 0:
		Emit("note", msg="shot %s: SDL_RenderReadPixels failed" % name)
		return
	d = os.path.join(DIR, "shots")
	if not os.path.isdir(d):
		os.makedirs(d)
	p = os.path.join(d, name + ".bgra")
	with open(p + ".tmp", "wb") as f:
		f.write(struct.pack("<ii", w, h))
		f.write(buf.raw)
	os.replace(p + ".tmp", p)


def _KeyActs(name, t):
	"""Actions for a key press at t ("ctrl+x": left Ctrl held around it; GemRB reads SDL_GetModState)."""
	acts = []
	if name.startswith("kp"):
		return [(t, "mod", KMOD_NUM), (t, "kdown", name), (t + 0.1, "kup", name), (t + 0.15, "mod", 0)]
	if name.startswith("ctrl+"):
		acts += [(t, "mod", KMOD_LCTRL), (t, "kdown", "ctrl")]
		name = name[5:]
	acts += [(t, "kdown", name), (t + 0.1, "kup", name)]
	if len(acts) > 2:
		acts += [(t + 0.15, "kup", "ctrl"), (t + 0.3, "mod", 0)]
	return acts


def _InputQueue(ev):
	"""Plan an emitted driver event as timed SDL pushes, with the driver's delays, after the ones queued."""
	from GUIDefines import SV_WIDTH, SV_HEIGHT
	t = max(time.time(), _inq[-1][0] if _inq else 0) + ev.get("delay", 0) / 1000.0
	w, h = GemRB.GetSystemVariable(SV_WIDTH), GemRB.GetSystemVariable(SV_HEIGHT)
	# event offsets are in game pixels from the window centre (the driver scales them to its client size)
	p = (w // 2 + ev.get("dx", 0), h // 2 + ev.get("dy", 0))
	acts = []
	k = ev["ev"]
	if k == "hover":
		acts = [(t, "move", p)]
	elif k == "click":
		btn = 3 if ev.get("right") else 1
		# a frame between the move and the button: GameControl picks the object under the mouse per frame
		hold = ev.get("hold", 0.1)
		acts = [(t, "move", p), (t + 0.3, "move", p)]
		if ev.get("pos") and "aim" in ev:
			# an aimed map click: check the point again just before the press (_OnTarget), and release on the next
			# frame, since a view that moves under a held button cannot be corrected (a mouse move then drags)
			acts.append((t + 0.3, "aim", {"pos": tuple(ev["pos"]), "p": p, "size": (w, h)}))
			hold = 0
		acts += [(t + 0.3, "down", p + (btn,)), (t + 0.3 + hold, "up", p + (btn,))]
		# a double press ("clicks": 2): further down/up pairs at the same point, well inside GemRB's
		# double-click delay (EventMgr counts repeats itself: same button, radius, DCDelay)
		for _ in range(ev.get("clicks", 1) - 1):
			acts += [(acts[-1][0] + 0.05, "down", p + (btn,)), (acts[-1][0] + 0.1, "up", p + (btn,))]
		if ev.get("then"):
			acts += _KeyActs(ev["then"], acts[-1][0] + 0.05)
	elif k == "key":
		acts = _KeyActs(ev["key"], t)
		if ev.get("then"):
			acts += _KeyActs(ev["then"], acts[-1][0] + 0.05)
	elif k == "type":
		acts = [(t + 0.05 * i, "text", ch) for i, ch in enumerate(ev["text"])]
	elif k == "shot":   # read from GemRB's renderer here: a dummy run has no window for the driver
		acts = [(t, "shot", ev["name"])]
	with open(os.path.join(DIR, "events.jsonl"), encoding="utf-8") as f:
		n = sum(1 for _ in f)
	_inq.extend(acts or [(t, "none", None)])
	_inq.append((_inq[-1][0], "ack", n))
	if not _in_timer:
		_in_timer.append(1)
		GemRB.SetTimer(_InputTick, 0, -1)


def QueueRaw(acts):
	"""For py steps (in-game input only): queue raw SDL pushes after the ones already queued. acts: a list of
	(delay_ms after the previous act, kind, arg) with _Push's kinds (move (x, y), down/up (x, y, button),
	kdown/kup key name, wheel notches) plus "shot" (name), in window pixels: a press, moves and a release make a mouse drag
	(drag-select-box-frozen). Returns the seconds until the last act runs."""
	t = max(time.time(), _inq[-1][0] if _inq else 0)
	for d, kind, a in acts:
		t += d / 1000.0
		_inq.append((t, kind, tuple(a) if isinstance(a, list) else a))
	if not _in_timer:
		_in_timer.append(1)
		GemRB.SetTimer(_InputTick, 0, -1)
	return t - time.time()


AIM_HOLD_SLACK = 2     # game pixels a press may be off its area point
AIM_CORRECT_TIME = 3   # seconds to get the mouse back on the point after the view moved


def _OnTarget(tgt, due, now):
	"""Before the press of an aimed click: is the mouse still on its area point? The game can scroll the view after
	Aim read it (D2RG32's area init runs MoveViewObject(Player1) seconds after the arrival), and the press then hit
	whatever had scrolled under the mouse, the exit beside the point (harness-ground-click-in-game-input). Or it
	scrolled before, and Aim took the true mouse point for garbage and aimed from a wrong estimate. In both cases
	move the mouse to where the point is now, shift the rest of the click with it and look again next frame."""
	info = GemRB.GetAreaInfo()
	dx, dy = tgt["pos"][0] - info["PositionX"], tgt["pos"][1] - info["PositionY"]
	if abs(dx) <= AIM_HOLD_SLACK and abs(dy) <= AIM_HOLD_SLACK:
		if "by" in tgt:   # absent when the point was only off the screen for a moment
			# GameControl::OnMouseOver finds the creature under the mouse only on a mouse move, and at the point of the
			# move before it: after the one correcting move it still has the old one, so a click on a creature did
			# nothing (click-dialog-gname6-player). Move twice, as a click does
			_Push("move", tgt["p"])
			Emit("note", msg="click: the view moved after the aim; mouse corrected by %s" % (tgt["by"],))
		S["pressed_at"] = [info["PositionX"], info["PositionY"]]   # for a py step's assert
		return True
	tgt.setdefault("since", now)
	x, y = tgt["p"][0] + dx, tgt["p"][1] + dy
	w, h = tgt["size"]
	on_screen = 0 <= x < w and 0 <= y < h
	end = next(i for i, act in enumerate(_inq) if act[1] == "ack")
	if now - tgt["since"] > AIM_CORRECT_TIME:
		msg = "click: the mouse does not reach the target (the view moved after the aim)"
		if InDialog():   # GameControl ignores mouse moves then
			msg = "click: a dialog is open already, so the click cannot reach the map (an earlier step or a greeting opened it)"
		Emit("fail", step=S.get("step"), msg=msg,
		     pos=list(tgt["pos"]), mouse=[info["PositionX"], info["PositionY"]])
		del _inq[:end]   # no press at all; the ack still goes out
		return True
	if on_screen:
		tgt["p"] = (x, y)
		tgt["by"] = [tgt.get("by", [0, 0])[0] + dx, tgt.get("by", [0, 0])[1] + dy]
		_inq[:end] = [(at, k, (x, y) + a[2:] if k in ("move", "down", "up") else a) for at, k, a in _inq[:end]]
		_Push("move", (x, y))
	late = now - due
	_inq[:] = [(at + late, k, a) for at, k, a in _inq]
	_inq.insert(0, (now, "aim", tgt))
	return False


def _InputTick():
	"""Per frame: run the queued pushes that are due, in order. GemRB polls SDL's queue at the end of a frame."""
	now = time.time()
	try:
		while _inq and _inq[0][0] <= now:
			due, kind, a = _inq.pop(0)
			if kind == "ack":   # as the driver does: events.jsonl lines handled so far
				tmp = os.path.join(DIR, "driver.ack.tmp")
				with open(tmp, "w", encoding="ascii") as f:
					f.write(str(a))
				os.replace(tmp, os.path.join(DIR, "driver.ack"))
			elif kind == "aim":
				if not _OnTarget(a, due, now):
					break
			elif kind == "shot":
				_Shot(a)
			elif kind != "none":
				_Push(kind, a)
				if kind == "down":   # down and up never in one frame: GemRB would see no press
					break
				if kind == "move" and _inq and _inq[0][1] == "aim":
					# GemRB takes the move at the end of this frame. After a slow frame both are due at once, and
					# _OnTarget would read the old mouse point and "correct" from it (baseline-regression-2026-12-25-4)
					break
	except Exception as e:
		del _inq[:]
		Emit("error", where="harness_input", msg=repr(e))


def ScenarioParty():
	"""SetupGame.py asks before the game starts: the scenario's start "party" (1-5, a pregen party,
	tools/pregens.py), a list of member specs (a custom party, see PartyDrafts), or 0 for the demo's
	protagonist alone. The default is pregen party 1 (task scenarios-on-pregens), so dialogs that test
	Race/Class/Gender and party counts see a party the game makes."""
	try:
		with open(os.path.join(DIR, "scenario.json"), encoding="utf-8") as f:
			party = json.load(f).get("start", {}).get("party", DEFAULT_PARTY)
		return party if isinstance(party, list) else int(party)
	except Exception as e:
		print("[DSHarness] cannot read scenario party: %r" % (e,))
		return DEFAULT_PARTY


DEFAULT_PARTY = 1   # "Slaves of the Pens" (Torvak, Seline, Navo, Kitik)


def ScenarioSave():
	"""Start.py asks before a new game: the scenario's start "save" as a GemRB save object (tools/harness.py
	copied it into the run's saves), or None for a new game. Matched by name, the newest first."""
	try:
		with open(os.path.join(DIR, "scenario.json"), encoding="utf-8") as f:
			name = json.load(f).get("start", {}).get("save")
	except Exception as e:
		print("[DSHarness] cannot read scenario save: %r" % (e,))
		return None
	if not name:
		return None
	import GUICommon
	GUICommon.SetSaveDir()
	for g in reversed(GemRB.GetSaveGames()):
		if g.GetName().lower() == name.lower():
			return g
	print("[DSHarness] start save %r not found" % name)
	return None


def SaveAs(name):
	"""Save the game under `name`, replacing an older save of that name. GemRB master's
	GemRB.SaveGame(save, name) without a preview dereferences a null preview (0xC0000005), so pass
	GetGamePreview() as its 4th argument; 0.9.5 takes no preview (TypeError, nothing saved yet)."""
	import GUICommon
	GUICommon.SetSaveDir()
	for g in GemRB.GetSaveGames():
		if g.GetName() == name:
			GemRB.DeleteSaveGame(g)
	try:
		return GemRB.SaveGame(None, name, -1, GemRB.GetGamePreview())
	except TypeError:
		return GemRB.SaveGame(None, name)


STAT_KEYS = ("STR", "DEX", "CON", "INT", "WIS", "CHA")


def PartyDrafts(specs):
	"""A custom party (task harness-custom-party): each spec {"race", "class", "kit", "sex", "name",
	"portrait", "alignment", "stats", "profs", "skills", "psionics", "items"} becomes a chargen draft
	(DSCharGenRules.MakeDefaultDraft, abilities rolled from a fixed seed per slot so runs repeat), with the
	given fields replacing the defaults. "stats" is a list of 6 (STR..CHA) or a dict by STAT_KEYS name
	({"CHA": 16}). SetupGame.py finalizes the drafts as Player1-N like a party built on the chargen screens
	(DSCharGenRules.FinalizePC raises on an illegal one); "items" are created in Setup()."""
	import random
	import DSCharGenRules as R
	drafts = []
	for slot, m in enumerate(specs, 1):
		d = R.MakeDefaultDraft(m.get("race", "HUMAN"), m.get("sex"), m.get("class", "FIGHTER"), m.get("kit"),
			m.get("name", "PC%d" % slot), m.get("portrait"), rng=random.Random(slot))
		for k in ("alignment", "profs", "skills", "psionics"):
			if k in m:
				d[k] = m[k]
		stats = m.get("stats")
		if isinstance(stats, dict):
			for k, v in stats.items():
				d["stats"][STAT_KEYS.index(k.upper())] = int(v)
		elif stats:
			d["stats"] = [int(v) for v in stats]
		drafts.append(d)
	return drafts


def QuittingToMenu():
	"""The game quits to the start menu (a "to_menu" step, or the pause menu's Main menu pressed by a
	"press" step): Start.py then runs the scenario's return_steps (StartMenu), and entering a game again
	continues with the step after the current one (Start)."""
	if not S.get("in_game"):
		return
	Emit("to_menu", step=S["step"])
	S.update(resume_step=S["step"], phase="to_menu", in_game=False)


def HasMenuSteps():
	"""Start.py asks before SkipIntroVideos: does the scenario drive Start/CharGen menu_steps first (or
	return_steps, after a "to_menu" step quit the game)?"""
	if S.get("phase") == "to_menu":
		return True
	try:
		with open(os.path.join(DIR, "scenario.json"), encoding="utf-8") as f:
			return bool(json.load(f).get("menu_steps"))
	except Exception:
		return False


def WantsIntro():
	"""Start.py: does the scenario play the start menu's intro movie (pre_globals DSSHOWINTRO, as TextScreen.py's)?
	No game is loaded at the menu, so the scenario file is asked."""
	return S.get("phase") == "menu" and bool(S["sc"].get("start", {}).get("pre_globals", {}).get("DSSHOWINTRO"))


def LacksMovie(name):
	"""Start.py: does the scenario play a game built from a DS2 without this FLI (start.no_movies: [name, ..])?"""
	return name in S.get("sc", {}).get("start", {}).get("no_movies", [])


def MovieStarts(name):
	"""TextScreen.PlayMovie: a movie blocks the game, our timer too, so the scenario's "movies": {name: [{"shot": ..},
	{"key": ..}]} go to the driver beforehand; each waits its "delay" ms after the one before (harness.py runs such a scenario with window input)."""
	for ev in S.get("sc", {}).get("movies", {}).get(name, []):
		kind = "shot" if "shot" in ev else "key"
		Emit(kind, delay=ev.get("delay", 300), **({"name": ev["shot"]} if kind == "shot" else {"key": ev["key"]}))


def StartMenu():
	"""Run scenario menu_steps on the Start / CharGen screens before Game.EnterGame(). Back on the start
	menu after a "to_menu" step: run the scenario's return_steps instead (e.g. load the save); the in-game
	steps resume after the to_menu step once a game is entered again (Start)."""
	if S.get("phase") == "to_menu":
		S.pop("sentinel_btn", None)  # QuitGame destroyed the pressed window and its button
		S.update(menu_key="return_steps", in_game=False, menu_idx=-1, wait_until=0, phase="menu",
		         press_wait=None, ack_need=0)
		Emit("menu", steps="return_steps")
		_MenuTimer()
		return
	S.clear()
	S["t0"] = time.time()
	try:
		with open(os.path.join(DIR, "scenario.json"), encoding="utf-8") as f:
			S["sc"] = json.load(f)
	except Exception as e:
		print("[DSHarness] cannot read scenario: %r" % (e,))
		return
	S.update(menu_started=True, in_game=False, menu_idx=-1, wait_until=0, phase="menu")
	open(os.path.join(DIR, "events.jsonl"), "w").close()
	Emit("start", name=S["sc"].get("name"))
	SpreadRandom()
	_MenuTimer()


def _MenuTimer():
	if not _menu_timer:   # one repeating timer for the whole run; MenuTick returns at once in the game
		_menu_timer.append(1)
		GemRB.SetTimer(MenuTick, TICK)


def MenuTick():
	try:
		_MenuTick()
	except Exception as e:
		import traceback
		Emit("error", where="harness_menu", msg=repr(e), tb=traceback.format_exc()[-600:])
		Finish("harness error")


def _MenuTick():
	if S.get("in_game") or S.get("phase") == "done":
		return
	now = time.time()
	if not S["sc"].get("manual") and now - S["t0"] > S["sc"].get("timeout", 120):
		Finish("timeout")
		return
	if S.get("phase") != "menu" or now < S["wait_until"]:
		return   # "to_menu": the game is quitting, Start.py has not called StartMenu yet
	if S.get("ack_need"):   # a driver step: its "time" counts from when the driver has done it
		if _DriverAck() < S["ack_need"] and now < S["ack_deadline"]:
			return
		S["ack_need"] = 0
		S["wait_until"] = now + S["ack_time"]
		return
	if S.get("press_wait"):   # a press: wait until GemRB has dispatched the key (see Press)
		_PressWaitDone(now)
		return
	steps = S["sc"].get(S.get("menu_key", "menu_steps"), [])
	S["menu_idx"] += 1
	if S["menu_idx"] >= len(steps):
		return   # menu_steps done; wait for Game.EnterGame() -> Start(), keeping timeout active
	st = steps[S["menu_idx"]]
	k = next(iter(st))
	if k == "py":
		try:
			exec(st["py"], {"GemRB": GemRB, "__name__": "dsharness_menu_py"})
			Emit("py", code=st["py"][:120])
		except Exception as e:
			import traceback
			where = " / ".join("%s:%d" % (f.filename.split("/")[-1].split("\\")[-1], f.lineno)
			                   for f in traceback.extract_tb(e.__traceback__)[1:])
			Emit("fail", step=S["menu_idx"], msg="menu py: %s: %s (at %s)" % (type(e).__name__, e, where))
		S["wait_until"] = now + st.get("time", 600) / 1000.0
	elif k == "shot":
		Emit("shot", name=st["shot"])
		_AwaitDriver(now, 200)
	elif k == "wait":
		S["wait_until"] = now + st["wait"] / 1000.0
	elif k == "key":
		Emit("key", key=st["key"], delay=st.get("delay", 300))
		_AwaitDriver(now, st.get("time", 1000))
	elif k == "press":
		err = Press(st["press"], st.get("mouse", S["sc"].get("press_mouse", True)), st.get("right", False), st.get("double", False))
		if err:
			Emit("fail", step=S["menu_idx"], msg="press %s: %s" % (st["press"], err))
			Finish("press failed")
			return
		S["press_wait"] = (S.get("sentinel", 0) + 1, st["press"][0], now + 15, st.get("time", 300))
	elif k == "type":
		Emit("type", text=st["type"], delay=st.get("delay", 200))
		_AwaitDriver(now, st.get("time", 300))
	else:
		Emit("fail", step=S["menu_idx"], msg="unknown menu step " + k)


def _PressWaitDone(now):
	"""After a press step (menu or in-game): True once GemRB has handled the press, shown by the F11
	sentinel (see Press) or by the pressed window hidden or closed, or after 15 s; then the step's time
	("ms") starts. The driver takes about 0.5 s to post a press click, more behind a screenshot, so the
	time cannot count from when the press is emitted."""
	need, alias, deadline, ms = S["press_wait"]
	win = GemRB.GetView(alias)
	gone = not win or (win.Flags & 0x40000000)   # IE_GUI_VIEW_INVISIBLE: the press hid or closed it
	if S.get("sentinel", 0) < need and not gone and now < deadline:
		return False
	S["press_wait"] = None
	S["wait_until"] = now + ms / 1000.0
	_DropSentinel()
	return True


def _AwaitDriver(now, ms):
	"""After a menu step the driver carries out (shot, key, press, type): wait until the driver has handled
	every event written so far (tools/harness.py writes driver.ack), then ms more for the game to react.
	The driver can lag a second or more behind (a screenshot), and a step that checks a window the last
	press opened must not run before that press. Gives up waiting after 15 s."""
	with open(os.path.join(DIR, "events.jsonl"), encoding="utf-8") as f:
		S["ack_need"] = sum(1 for _ in f)
	S.update(ack_deadline=now + 15, ack_time=ms / 1000.0, wait_until=0)


def _DriverAck():
	try:
		with open(os.path.join(DIR, "driver.ack"), encoding="ascii") as f:
			return int(f.read() or 0)
	except (OSError, ValueError):
		return 0


_PRESS_IDS = range(100)  # control IDs searched for a press by text (GUICG.CHU buttons stay below 100)


def _ButtonText(c):
	"""A button's text without the "* " (done chargen step) marker (and the old "> " selected-row one)."""
	t = (c.QueryText() or "").strip()
	while t[:2] in ("> ", "* "):
		t = t[2:]
	return t


def Press(target, mouse=False, right=False, double=False):
	"""Menu step {"press": [window alias, control ID | button text]}: bind F12 as the button's window
	hotkey and have the driver press F12, so GemRB's own key dispatch runs the button's action (the
	OnPress binding); GemRB ignores it unless the window has the key focus and the button is visible and
	enabled. Returns an error string (step fails) when the window or control is missing, hidden or disabled,
	or not a button; a text must match exactly one visible button (case-insensitive, markers ignored).
	mouse: the driver posts a real left click at the button's centre instead (window frame + CHU frame),
	so GemRB's hit test decides what gets it: a button outside its window, zero size or covered by another
	control fails (the first two here, a covered one by what the wrong control does). F11, the sentinel,
	follows the click, which is posted with no hold between down and up ("hold": 0: a held button can
	get SDL's garbage leave motion before the up, and the press is lost; task harness-lost-click-after-save).
	A mouse press may also click a TextEdit, to give it the key focus before a "type"
	(clicking a button takes the focus from it, as for a player). Posted clicks once seemed lost in the
	menus; the cause was the doubled MenuTick timer (task chargen-press-mouse-click). The step's default
	is mouse; "mouse": false keeps the F12 path.
	right ("right": true on the step): a right click instead (a mouse press only), for a button's
	OnRightPress, e.g. a store row's item info (store-harness-helpers).
	double ("double": true on the step): two clicks back to back (a mouse press only), so GemRB's EventMgr counts a
	double click and GemRB runs the button's OnDoublePress (a portrait opens the inventory, ui-portrait-column)."""
	from GUIDefines import IE_GUI_VIEW_INVISIBLE, IE_GUI_VIEW_DISABLED
	from GUIClasses import GButton, GTextEdit
	alias, which = target
	if (right or double) and not mouse:
		return "a right or double press needs the mouse path (drop \"mouse\": false)"
	win = GemRB.GetView(alias)
	if not win:
		return "no window " + alias
	if win.Flags & IE_GUI_VIEW_INVISIBLE:
		return "window %s is hidden" % alias
	if isinstance(which, int):
		ctrl = win.GetControl(which)
		if not ctrl:
			return "no control %d in %s" % (which, alias)
	else:
		want = which.lower()
		hits = []
		for cid in _PRESS_IDS:
			c = win.GetControl(cid)
			if c and isinstance(c, GButton) and not (c.Flags & IE_GUI_VIEW_INVISIBLE) and _ButtonText(c).lower() == want:
				hits.append(c)
		if len(hits) != 1:
			return "%d visible buttons say %r" % (len(hits), which)
		ctrl = hits[0]
	if ctrl.Flags & IE_GUI_VIEW_INVISIBLE:
		return "control is hidden"
	if ctrl.Flags & IE_GUI_VIEW_DISABLED:
		return "control is disabled"
	if not isinstance(ctrl, GButton) and not (mouse and isinstance(ctrl, GTextEdit)):
		return "control is not a button" + (" or text edit" if mouse else "")
	if mouse:
		from GUIDefines import SV_WIDTH, SV_HEIGHT
		f, b = win.GetFrame(), ctrl.GetFrame()
		sw, sh = GemRB.GetSystemVariable(SV_WIDTH), GemRB.GetSystemVariable(SV_HEIGHT)
		if b["w"] <= 0 or b["h"] <= 0:
			return "button has zero size %dx%d" % (b["w"], b["h"])
		if b["x"] < 0 or b["y"] < 0 or b["x"] + b["w"] > f["w"] or b["y"] + b["h"] > f["h"]:
			return "button frame %s lies outside its window (%dx%d)" % (
				[b["x"], b["y"], b["w"], b["h"]], f["w"], f["h"])
		x, y = f["x"] + b["x"] + b["w"] // 2, f["y"] + b["y"] + b["h"] // 2
		if not (0 <= x < sw and 0 <= y < sh):
			return "button centre (%d,%d) is off the screen" % (x, y)
		_Sentinel(win)
		Emit("click", at="%s/%s" % (alias, which), dx=x - sw // 2, dy=y - sh // 2, w=sw, delay=100, then="f11", hold=0,
		     win=[f["x"], f["y"], f["w"], f["h"]], right=bool(right), clicks=2 if double else 1)
		return None
	# GEM_FUNCTIONX(12): window hotkeys run before the focused control (a TextEdit) sees the key; binding
	# it again in the same window replaces the old one, stale ones in other windows never get the key
	ctrl.SetHotKey(chr(0x8F + 12), 0, False)
	win.Focus()   # keys go to the focused window only; a mouse click would focus the window it hits
	_Sentinel(win)
	Emit("key", key="f12", then="f11", at="%s/%s" % (alias, which), delay=100)
	return None


_SENTINEL_ID = 9999


def _Sentinel(win):
	"""GemRB can take a second or more to dispatch a posted key (seen after a CharGen window opens), so a
	fixed delay after a press is not enough. The driver posts F11 right after F12; F11 is a global hotkey
	on an empty 1x1 button in the pressed window, and GemRB dispatches keys in order: once it has fired,
	the press has been handled. (When the press hides or closes the window, the sentinel cannot fire;
	_PressWaitDone then takes the hidden window as the sign.)
	Each press gets a new sentinel, deleted once the press is done (_DropSentinel): GemRB's
	EventMgr::UnRegisterHotKeyCallback matches callbacks with FunctionTargetsEqual, which is true for any
	two method callbacks, so deleting any sentinel button unbinds every global F11 hotkey. A sentinel left
	in a closed window (DSSAVENAME after Save) is deleted when GemRB next makes a window, i.e. inside the
	next press that opens one, before its F11 arrives; that press then waited the full 15 s."""
	_DropSentinel()
	old = win.GetControl(_SENTINEL_ID)   # left over (a press that failed before its wait)
	if old:
		GemRB.RemoveView(old, True)
	s = win.CreateButton(_SENTINEL_ID, 0, 0, 1, 1)
	s.OnPress(_SentinelPressed)
	s.SetHotKey(chr(0x8F + 11), 0, True)
	S["sentinel_btn"] = s   # kept: once the press has closed its window, GetControl no longer finds it


def _DropSentinel():
	"""Delete the last press's sentinel button (also in a closed window GemRB has not deleted yet), see
	_Sentinel."""
	s = S.pop("sentinel_btn", None)
	if not s:
		return
	try:
		GemRB.RemoveView(s, True)
	except AttributeError:   # "Invalid view": deleted with its window already (a press that quit the game)
		pass


def _SentinelPressed(*_):
	S["sentinel"] = S.get("sentinel", 0) + 1


def Start():
	if S.get("resume_step") is not None:
		S.pop("sentinel_btn", None)  # EnterGame destroyed the load window and its button
		# a game entered from the return_steps (a loaded save): continue the in-game steps after to_menu,
		# without the scenario's start setup (pre_globals, travel, items) that would overwrite the save
		S.update(in_game=True, step=S.pop("resume_step"), phase="resume", wait_until=0)
		return
	was_menu = bool(S.get("menu_started"))
	prev_t0 = S.get("t0")
	S.clear()
	S["t0"] = prev_t0 if (was_menu and prev_t0) else time.time()
	S["in_game"] = True
	try:
		with open(os.path.join(DIR, "scenario.json"), encoding="utf-8") as f:
			S["sc"] = json.load(f)
	except Exception as e:
		print("[DSHarness] cannot read scenario: %r" % (e,))
		return
	S.update(step=-1, phase="setup", wait_until=0, dlg=None, state=None, vars={}, deadline=None)
	# pre_globals: set before any game script runs (e.g. DS_AREA=1042 skips the start area's init,
	# TN2059=0 keeps the arena stage machine and its opening dialog quiet)
	for name, val in S["sc"].get("start", {}).get("pre_globals", {}).items():
		GemRB.SetGlobal(name, "GLOBAL", int(val))
	PinRandom()
	if not was_menu:
		open(os.path.join(DIR, "events.jsonl"), "w").close()
		Emit("start", name=S["sc"].get("name"))
	SpreadRandom()
	if not _game_timer:
		_game_timer.append(1)
		GemRB.SetTimer(Tick, TICK, -1)
		GemRB.SetTimer(PollOrders, ORDER_TICK, -1)
		HookDialogStarted()


# ---------------------------------------------------------------- clicks

AIM_VAR = "DSHCLK"  # the clicked creature's Pos, (y << 16) | x (SaveObjectLocation)
AIM_MIN_TICKS = 60  # an aim gives up only after its wall-time deadline AND this many aim ticks: under -j8 load
                    # one pickup_pile run gave up 5.6 s after the hover (2.4 s alone), just as the view arrived
AIM_STILL_TICKS = 3  # consecutive Ticks with the view unmoved before a click is aimed (one can be a stalled frame)


AIM_EST_TOL = 128  # game pixels: a mouse point farther than this from the view estimate is SDL's garbage
_aim_off = [0, 0]  # the last good mouse point minus the estimate, away from the bottom edge
AIM_TEST_INSET = 16  # aim_hover "topleft": game pixels in from the corner (no edge scroll)
_aim_mwinh = [0]   # the message window height the bottom clamp adds, learnt from a good point there (DS2: 156)


def AimExpired(a, now):
	return now > a["deadline"] and a.get("n", 0) >= AIM_MIN_TICKS


def _ctrunc(a, b):
	return int(a / b)   # C++ integer division (towards zero)


def ViewCentre(x, y, w, h, mwinh=0):
	"""The view centre MoveViewPoint / MoveViewObject leave once centred on (x, y): GameControl::MoveViewportTo's
	clamp (64 px past the left and right edges, 50 + the message window height mwinh past the bottom), from the
	area size harness.py passes (area_sizes). Returns (cx, cy, bottom): bottom 2 when the bottom clamp moved cy (1: the map is shorter than the view),
	which then grows with mwinh (unknown to GUIScript). None when the area's size is not known."""
	size = S["sc"].get("area_sizes", {}).get(str(GemRB.GetAreaInfo()["CurrentArea"]).upper())
	if not size:
		return None
	mw, mh = size
	ox, oy = x - w // 2, y - h // 2
	if w >= mw + 64:
		ox = _ctrunc(mw - w, 2)
	elif ox + w >= mw + 64:
		ox = mw - w + 64
	elif ox < -64:
		ox = -64
	bottom = False
	if h >= mh + mwinh + 50:
		oy, bottom = _ctrunc(mh - h, 2) + 50, 1
	elif oy + h >= mh + mwinh + 50:
		oy, bottom = mh - h + mwinh + 50, 2
	elif oy < 0:
		oy = 0
	return ox + w // 2, oy + h // 2, bottom


def AimHover():
	"""The aim's hover: the mouse on the window centre. A scenario's "aim_hover": "topleft" rests it on the
	client's top left instead, where SDL's WM_MOUSELEAVE garbage mostly puts it (tests Aim's fallback). It stays
	AIM_TEST_INSET game pixels in: a mouse resting on the very corner edge-scrolls the view to the map's corner."""
	if S["sc"].get("aim_hover") == "topleft":
		from GUIDefines import SV_WIDTH, SV_HEIGHT
		w, h = GemRB.GetSystemVariable(SV_WIDTH), GemRB.GetSystemVariable(SV_HEIGHT)
		Emit("hover", dx=AIM_TEST_INSET - w // 2, dy=AIM_TEST_INSET - h // 2, w=w, delay=300)
	else:
		Emit("hover", delay=300)


def Aim(cur, now):
	"""Blocking part of a creature click: once its Pos is known and the view has stood still for
	AIM_STILL_TICKS ticks (the mouse rests on the window centre, so the area point under it only moves with the view), post the
	click at centre + (Pos - that point). The driver scales by its client width over the game width."""
	from GUIDefines import SV_WIDTH, SV_HEIGHT
	a = S["aim"]
	pt = a.get("pt")   # an area point click: its point; a creature click: its saved Pos
	pos = (pt[1] << 16) | pt[0] if pt else GemRB.GetGameVar(AIM_VAR)
	info = GemRB.GetAreaInfo()
	m = (info["PositionX"], info["PositionY"])
	still, a["m"] = m == a.get("m"), m
	a["n"] = a.get("n", 0) + 1
	a["moved"] = a.get("moved", 0) + (not still)
	# one still tick is not enough: a stalled frame (250 ms+ under load) leaves the view where it was for one
	# Tick while it is still scrolling, and the click then lands short (dx 234, dy 234: aim-still-several-ticks)
	a["run"] = a.get("run", 0) + 1 if still else 0
	still = a["run"] >= AIM_STILL_TICKS
	if pos and still and now < a.get("settle", 0):
		# give MoveViewPoint / MoveViewObject time to run (actions, late under load: talk-click-serf-flaky):
		# the point near the centre (within a quarter screen); after "settle" any still view will do (a
		# point by the area's edge cannot be centred)
		still = (abs((pos & 0xFFFF) - m[0]) * 4 < GemRB.GetSystemVariable(SV_WIDTH)
		         and abs((pos >> 16) - m[1]) * 4 < GemRB.GetSystemVariable(SV_HEIGHT))
	if not (pos and still):
		if AimExpired(a, now):
			del S["aim"]
			msg = "click: cannot aim at the target"
			if not pos and InDialog():
				# a dialog freezes scripts, so the area never runs SaveObjectLocation (harness-click-aim-jasmine:
				# an earlier do of ActionOverride(X,StartDialogNoSet(Player1)) had opened X's dialog)
				msg += ": a dialog is open (an earlier step started it?), so SaveObjectLocation never ran"
			Emit("fail", step=S["step"], msg=msg, who=cur["click"], pos=pos, mouse=m,
			     ticks=a["n"], moved=a["moved"])
		return
	del S["aim"]
	x, y = pos & 0xFFFF, pos >> 16
	# GameControl drops a hovered non-party actor where the party's fog of war hides the point, so the click
	# would be a ground click in the dark: "dialog did not start" (harness-click-unseen-target). Both forms
	# false: a game whose trigger.ids lacks PCCanSeePoint (an older build, --prove's base): no check
	seen = "PCCanSeePoint([%d.%d])" % (x, y)
	if not pt and not GemRB.EvaluateString(seen, True) and GemRB.EvaluateString("!" + seen, True):
		Emit("fail", step=S["step"], who=cur["click"], pos=[x, y],
		     msg="click: target not in sight (the party cannot see %s at [%d.%d]; GemRB ignores a hovered actor in "
		         "the fog of war): move the party where it can see the target first, or use talk" % (cur["click"], x, y))
		return
	if pt:
		# GameControl turns the cursor on unexplored ground (Map::GetCursor INVALID) or on impassable bare ground
		# into BLOCKED and drops the click (saneCursor), with no sign in the report (harness-ground-click-blocked).
		# GUIScript cannot read the explored bitmap, so an unexplored point is caught as one out of the party's
		# sight; "unseen": true on the step allows an explored point out of sight. harness.py's ground_clicks
		# lists the points on bare ground (no region, container or door box) and the impassable ones
		area = GemRB.GetAreaInfo()["CurrentArea"].upper()
		ground = S["sc"].get("ground", {})
		if [x, y] in ground.get("blocked", {}).get(area, []):
			Emit("fail", step=S["step"], pos=[x, y], area=area,
			     msg="click: [%d.%d] in %s is impassable bare ground (search map; no door, container or region there): "
			         "GemRB shows the BLOCKED cursor and drops the click; click a passable point" % (x, y, area))
			return
		if not cur.get("unseen") and [x, y] in ground.get("bare", {}).get(area, []) and not GemRB.EvaluateString(seen, True) and GemRB.EvaluateString("!" + seen, True):
			Emit("fail", step=S["step"], pos=[x, y], area=area,
			     msg="click: [%d.%d] is out of the party's sight: on unexplored (black) ground GemRB shows the BLOCKED "
			         "cursor and drops the click; move the party closer first, or set \"unseen\": true on the step "
			         "when that ground is explored" % (x, y))
			return
	w, h =GemRB.GetSystemVariable(SV_WIDTH), GemRB.GetSystemVariable(SV_HEIGHT)
	# the mouse point is the area point under SDL's mouse, which a WM_MOUSELEAVE on the hidden desktop moves to
	# garbage after every posted move (harness-aim-view-position): once a centred view has settled, a point far
	# from where the view must be is that garbage, so aim from the estimate instead
	est = ViewCentre(x, y, w, h, _aim_mwinh[0]) if "settle" in a else None
	used = "mouse"
	if est:
		est, bottom = est[:2], est[2]
		a["raw"] = m

		def near(p):
			# by the bottom edge the clamp also allows the message window's height, which GUIScript cannot read:
			# the view centre is anywhere from the estimate down to the target (ds2_intr_first_visit: 156 px lower)
			return abs(p[0] - est[0]) <= AIM_EST_TOL and (abs(p[1] - est[1]) <= AIM_EST_TOL
			                                               or (bottom and est[1] <= p[1] <= y + AIM_EST_TOL))

		def learn(p):
			off = (p[0] - est[0], p[1] - est[1])
			if bottom == 2:
				_aim_mwinh[0] = max(0, _aim_mwinh[0] + off[1])
			if bottom:
				off = (off[0], _aim_off[1])
			_aim_off[:] = off

		# the garbage is mostly the client's top left: then the mouse point is the view's origin, and half the
		# window on is the centre, exact even when the centring offsets for the message window (usewith_object:
		# 103 px lower than the target, so a click on the bare estimate missed)
		inset = AIM_TEST_INSET if S["sc"].get("aim_hover") == "topleft" else 0
		tl = (m[0] - inset + w // 2, m[1] - inset + h // 2)
		# step key "aim": "view" treats every mouse point as garbage (harness_aim_view): in-game input has none,
		# so without it the settle wait and the estimate's edge clamps never run
		forced = cur.get("aim") == "view"
		if forced and now >= a["settle"]:
			m, used = (est[0] + _aim_off[0], est[1] + _aim_off[1]), "view"
		elif forced:
			S["aim"] = a
			return
		elif near(m):
			learn(m)
		elif now >= a["settle"] and near(tl):
			m, used = tl, "topleft"
			learn(m)
		elif now >= a["settle"]:
			m, used = (est[0] + _aim_off[0], est[1] + _aim_off[1]), "view"
		else:                                  # the view may still be on its way: aim again next tick
			S["aim"] = a
			return
	dx, dy = x - m[0], y - m[1]
	if abs(dx) * 2 >= w or abs(dy) * 2 >= h:
		if not AimExpired(a, now):         # the view may still be on its way: aim again next tick
			S["aim"] = a
			return
		Emit("fail", step=S["step"], msg="click: the target is off screen", who=cur["click"], pos=[x, y], mouse=m,
		     ticks=a["n"], moved=a["moved"], aim=used, est=est, raw=a.get("raw"))
		return
	# the leave's garbage sat this far from the hovered centre: the driver moves the window by it, so the leave
	# that follows the click's own moves lands on the click point (harness-aim-real-cursor)
	# Off the window is fine (2026-12-05: 30 px above its top, raw = est - 390 in a 720 px window, no scroll):
	# up to one window size. Farther is a view that edge-scrolled to the area's edge, not a leave point.
	lv = [a["raw"][0] - m[0], a["raw"][1] - m[1]] if used == "view" and cur.get("aim") != "view" else [0, 0]
	extra = {"leave": lv} if any(lv) and abs(lv[0]) < w and abs(lv[1]) < h else {}
	if cur.get("double"):
		extra["clicks"] = 2
	# GemRB acts on clicks for the selected party members only
	Emit("click", at=cur["click"], pos=[x, y], dx=dx, dy=dy, w=w, delay=100, selected=GemRB.GetSelectedSize(),
	     ticks=a["n"], moved=a["moved"], aim=used, est=est, raw=a.get("raw"), **extra)
	S.setdefault("aims", []).append(used)   # a py step can assert the path each click took (harness_aim_view)
	S["wait_until"] = now + cur.get("time", 2000) / 1000.0
	if cur.get("recenter", True):
		# A short step time can expire during the driver's hover. Moving the view then
		# changes the object under the mouse before GameControl handles mouse-up.
		with open(os.path.join(DIR, "events.jsonl"), encoding="utf-8") as f:
			S["recenter"] = (sum(1 for _ in f), now + 15)


def ViewAt(cur, now):
	"""Blocking part of a "view" step: is the view centred on the step's point (after GameControl's edge
	clamp, ViewCentre)? GUIScript cannot read the viewport, so read it as Aim does: the mouse rests on the
	window centre (AimHover), and GetAreaInfo gives the area point under it, or, when SDL's WM_MOUSELEAVE
	garbage put the mouse on the client's top left, the view origin (+ half the window = the centre). Passes
	once either reading is within AIM_EST_TOL of the estimate ("not": true, once neither is); retries every
	tick until "timeout" ms, then records the expect as failed."""
	from GUIDefines import SV_WIDTH, SV_HEIGHT
	a = S["view"]
	info = GemRB.GetAreaInfo()
	m = (info["PositionX"], info["PositionY"])
	w, h = GemRB.GetSystemVariable(SV_WIDTH), GemRB.GetSystemVariable(SV_HEIGHT)
	x, y = cur["view"]
	est = ViewCentre(x, y, w, h, _aim_mwinh[0]) or (x, y, 0)
	bottom = est[2]

	def near(p):   # by the bottom edge the message window's height also moves the centre down (see Aim)
		return abs(p[0] - est[0]) <= AIM_EST_TOL and (abs(p[1] - est[1]) <= AIM_EST_TOL
		                                               or (bottom and est[1] <= p[1] <= y + AIM_EST_TOL))

	# judge a view that stands still only: EndDialog pans back at DIALOG_MOVE_SPEED, and a reading taken on the
	# way came within 127 px of the target (ds2_request_codes)
	a["run"] = a.get("run", 0) + 1 if m == a.get("m") else 0
	a["m"] = m
	tl = (m[0] + w // 2, m[1] + h // 2)
	on = near(m) or near(tl)
	want = not cur.get("not")
	if (on != want or a["run"] < AIM_STILL_TICKS - 1) and now <= a["deadline"]:
		return
	del S["view"]
	Emit("expect", label=cur.get("label", "view %s [%d.%d]" % ("not on" if not want else "on", x, y)),
	     ok=on == want, mouse=m, est=list(est[:2]), still=a["run"])


OFF_AREA_X = 8   # game pixels from the window's left edge: left of the area once the view is at its west edge


def OffArea(now):
	"""Start a "do" with who 0 after a harness mouse event. ExecuteString with slot 0 runs on GameControl's
	hover object: the actor under the mouse, else the door, container or info point under it (overMe, picked
	every frame from the mouse and the view). Only the area as fallback when there is none, and GUIScript
	cannot clear overMe. So scroll the view to the area's west edge (GameControl lets it go to x -64) and
	rest the mouse on the window's left edge: the area point under it has x < 0, where nothing lies.
	DoOnArea runs the action once GetAreaInfo shows that point, then puts the view and the mouse back."""
	from GUIDefines import SF_CENTERONACTOR, OP_NAND, SV_WIDTH, SV_HEIGHT
	info = GemRB.GetAreaInfo()
	back = (info["PositionX"], info["PositionY"])
	GemRB.GameControlSetScreenFlags(SF_CENTERONACTOR, OP_NAND)
	S.pop("recenter", None)
	GemRB.ExecuteString("MoveViewPoint([0.%d],0)" % max(back[1], 0), 1)
	w = GemRB.GetSystemVariable(SV_WIDTH)
	Emit("hover", dx=OFF_AREA_X - w // 2, dy=0, w=w, delay=100)
	cur = S["sc"]["steps"][S["step"]]
	S["off_area"] = {"deadline": now + cur.get("aim_timeout", 5000) / 1000.0, "back": back}
	S["wait_until"] = now + 0.5


def DoOnArea(cur, now):
	"""Blocking part of OffArea: wait until the mouse points left of the area, then run the action there."""
	a = S["off_area"]
	info = GemRB.GetAreaInfo()
	m = (info["PositionX"], info["PositionY"])
	if m[0] >= 0:
		if now > a["deadline"]:
			del S["off_area"]
			Emit("fail", step=S["step"], msg="do: cannot move the mouse off the area's objects", mouse=m)
		return
	del S["off_area"]
	GemRB.GameControlLocateActor(-1)
	GemRB.ExecuteString(cur["do"], 0)
	Emit("do", action=cur["do"], mouse=m)
	back = a["back"]
	if back[0] >= 0:   # the view and the mouse as they were (the mouse on the window centre)
		GemRB.ExecuteString("MoveViewPoint([%d.%d],0)" % back, 1)
	Emit("hover", delay=100)
	S["wait_until"] = now + cur.get("time", 500) / 1000.0


# ---------------------------------------------------------------- triggers

RAND_PIN = "DSRAND"  # tools/plain/dsrc.py pin_random
_RANDOMNUM = re.compile(r"^\s*(!?)\s*RandomNum(LT|GT)?\(\s*\d+\s*,\s*(\d+)\s*\)\s*$", re.I)
_RANGE = re.compile(r"\bRange\(\s*([^,()]+?)\s*,\s*\d+\s*\)", re.I)
_LOCALS = re.compile(r'(!?)\s*Global(GT|LT)?\(\s*"([^"]+)"\s*,\s*"LOCALS"\s*,\s*(-?\d+)\s*\)', re.I)
_actor_ids = {}  # script name (lower case) -> global ID, found by SpeakerID
_last_probed = [10000]  # the highest actor id SpeakerID has seen


def SpeakerID(name):
	"""The global ID of the actor with this script name, or None. No GUIScript API looks an actor up by
	script name, but GetPlayerName(id, 2) gives the script name of any actor id: IDs count up from 10001
	(Scriptable.cpp), so probe them and cache every actor found. A miss raises (and logs "Runtime Error:"):
	a door, container or region id, or a freed one. IDs only count up, so a later scan resumes after the
	highest actor id seen."""
	key = name.lower()
	gid = _actor_ids.pop(key, None)
	try:
		if gid and GemRB.GetPlayerName(gid, 2).lower() == key:
			_actor_ids[key] = gid
			return gid
	except RuntimeError:
		pass  # gone: the scan may find it again under a new id
	misses = 0
	for gid in range(_last_probed[0] + 1, 200000):
		try:
			found = GemRB.GetPlayerName(gid, 2).lower()
		except RuntimeError:
			misses += 1
			if misses > 3000:  # past the last scriptable made so far
				break
			continue
		misses = 0
		_last_probed[0] = gid
		_actor_ids.setdefault(found, gid)
		if found == key:
			return gid
	return None


def SpeakerLocal(var):
	"""The speaker's LOCALS variable: CheckVar reads the GameControl's last actor (the one under the mouse),
	which GameControlLocateActor sets; it is cleared again afterwards. None when the speaker is not found."""
	gid = SpeakerID(S["speaker"])
	if gid is None:
		return None
	GemRB.GameControlLocateActor(gid)
	try:
		return GemRB.CheckVar(var, "LOCALS")
	finally:
		GemRB.GameControlLocateActor(-1)


def _speaker_locals(m):
	val = SpeakerLocal(m.group(3))
	if val is None:
		return m.group(0)  # unknown speaker: leave it to the area context, as before
	want, op = int(m.group(4)), (m.group(2) or "").upper()
	hit = val > want if op == "GT" else val < want if op == "LT" else val == want
	return "True()" if hit != bool(m.group(1)) else "False()"


def _speaker_range(m):
	"""True() for a Range() of a talk, but False() about a named creature that is not in the area (gone, or in
	another one), as GameScript::Range answers. The speaker is always there."""
	ob = m.group(1)
	if ob.startswith('"') and ob.strip('"').lower() != S["speaker"].lower() \
	   and not GemRB.EvaluateString("InMyArea(%s)" % ob, True):
		return "False()"
	return "True()"


_rng_spread = []   # once per process: GemRB's RNG is seeded once, from time()


def SpreadRandom():
	"""GemRB seeds its RNG from time() (core/RNG.cpp) and takes no seed, so runs started in the same second
	roll the same dice. The driver writes a per-run rng_seed; skipping rng_seed % 4096 rolls here moves each
	run to a different point of the stream. Runs differ, but a seed cannot replay a run (the time part
	still varies): see the upstream-rng-seed task."""
	seed = S["sc"].get("rng_seed")
	if _rng_spread or seed is None:
		return
	_rng_spread.append(1)
	skip = int(seed) % 4096
	for _ in range(skip):
		GemRB.Roll(1, 100, 0)
	Emit("rng", seed=int(seed), skipped=skip)


def PinRandom():
	"""Traced builds compile a dialog RandomNum(n,k) as (DSRAND = k) or (DSRAND = 0 and RandomNum(n,k)).
	The scenario's "random" (default 1; 0 = really random) sets DSRAND, so the engine takes the same
	random root and reply branch that Eval predicts instead of rolling separately."""
	S["pin"] = int(S["sc"].get("random", 1))
	GemRB.SetGlobal(RAND_PIN, "GLOBAL", S["pin"])
	# DSPsionics' power check (a fail readies a power's fail variant and pays half): the scenario's "psi_check"
	# (default 1 = every check passes; 2 = every check fails; 0 = rolled) keeps casts and spellbooks fixed
	GemRB.SetVar("DSPsiCheck", int(S["sc"].get("psi_check", 1)))
	# the monsters' check (DSCOMBAT draw + the DSPI init script's check blocks, tools/dscombat.py) reads GLOBAL DSPSFORCE
	GemRB.SetGlobal("DSPSFORCE", "GLOBAL", int(S["sc"].get("psi_check", 1)))


def SplitTriggers(line):
	"""The triggers of one line, cut at each outermost closing bracket as GemRB's dialog importer does
	(DLGImporter.cpp GetStrings). EvaluateString reads only a line's first trigger."""
	out, level, quoted, start = [], 0, False, 0
	for i, c in enumerate(line):
		if c == '"':
			quoted = not quoted
		elif c == "(" and not quoted:
			level += 1
		elif c == ")" and not quoted and level:
			level -= 1
			if not level:
				out.append(line[start:i + 1].strip())
				start = i + 1
	rest = line[start:].strip()
	return out + [rest] if rest else out


def Eval(lines):
	"""AND of IE triggers (one or more per line), with OR(n) groups; evaluated in the area script context. GemRB
	runs dialog triggers on the speaker, so Myself becomes the speaker's script name (last talk/click target)."""
	lines = [t for ln in lines for t in SplitTriggers(ln)]
	if S.get("speaker"):
		lines = [re.sub(r"\bMyself\b", '"%s"' % S["speaker"], ln, flags=re.I) for ln in lines]
		# The talk sets the speaker's LastTalkedToBy to Player1 (BeginDialog swaps to the protagonist), but in
		# the area context a bare LastTalkedToBy is nobody (Gender(...) false). LastTalkedToBy(<object>)
		# resolves in any context, so leave it (it used to become Player1(<object>)).
		lines = [re.sub(r"\bLastTalkedToBy(\(\))?(?!\s*\()", "Player1", ln, flags=re.I) for ln in lines]
		# Range() measures from the trigger's owner (the speaker), which EvaluateString can't be (area
		# context only; NextTriggerObject works in compiled scripts only). Assume every range holds, as the
		# talker is beside the speaker (core.range_formula assumes the same); only a named creature that is not
		# in the area is out of range (_speaker_range). For replies Options checks the actual menu instead.
		lines = [_RANGE.sub(_speaker_range, ln) for ln in lines]
		# Global(..,"LOCALS",..) reads the trigger owner's (the speaker's) variables, but the area's here:
		# read the speaker's and put in the result.
		lines = [_LOCALS.sub(_speaker_locals, ln) for ln in lines]
	if S.get("pin"):  # the engine sees the pinned outcome (PinRandom)
		# RandomNumLT/GT(n,j) is `roll % n < / > j - 1`; pinned, roll % n is DSRAND - 1 (dsrc.pin_random)
		lines = [_RANDOMNUM.sub(lambda m: '%sGlobal%s("%s","GLOBAL",%s)' % (m.group(1), (m.group(2) or "").upper(),
		         RAND_PIN, m.group(3)), ln) for ln in lines]
	i = 0
	while i < len(lines):
		ln = lines[i].strip()
		if ln.upper().startswith("OR("):
			n = int(ln[3:ln.index(")")])
			group = lines[i + 1:i + 1 + n]
			if not any(GemRB.EvaluateString(g, True) for g in group):
				return False
			i += 1 + n
			continue
		if ln and not GemRB.EvaluateString(ln, True):
			return False
		i += 1
	return True


# ---------------------------------------------------------------- variables

# Object rectangles in expects and untils (tasks rect-checks-in-area-scripts, windowed-until-rect): GemRB's text parser (EvaluateString) never
# reads an object's [l.t.r.b] (only the BCS parser does), so Exists(Player1[rect]) there is true anywhere.
# A step holding one probes each object's Pos (an until again on every poll, UntilHolds) with SaveObjectLocation on the area (as the click aim does)
# and puts True()/False() in its place: the box test of IsInObjectRect, Region::PointInside (left/top in,
# right/bottom out). Only named objects (PlayerN, "DS<oid>", ...) have one Pos: an IDS object ([ANYONE],
# [PC]) fails the step, never passes silently; so does a box in another trigger or an empty one (RectProblem).
_RECT_EXISTS = re.compile(r'Exists\(\s*([A-Za-z_]\w*|"[^"]+"|\[[^\]]*\])\s*\[(-?\d+)\.(-?\d+)\.(-?\d+)\.(-?\d+)\]\s*\)', re.I)
_RECT_ANY = re.compile(r'["\w\])]\s*\[-?\d+\.-?\d+\.-?\d+\.-?\d+\]')   # any object's box, as lib_ticks.RECT
RECT_AGAIN = 0.7       # seconds before an unanswered probe is asked again
RECT_VAR = "DSHRECT"   # + index: the probed object's Pos, (y << 16) | x


def RectObjects(lines):
	"""The objects whose rectangle an expect or until tests, in first-use order."""
	objs = []
	for ln in lines:
		for m in _RECT_EXISTS.finditer(ln):
			if m.group(1) not in objs:
				objs.append(m.group(1))
	return objs


def RectProblem(lines):
	"""Why an object rectangle in these lines cannot be checked here, or None."""
	ids = [ob for ob in RectObjects(lines) if ob.startswith("[")]
	if ids:
		return "an object rectangle on an IDS object (%s) cannot be checked here (no single Pos); name the actor" % (
			", ".join(ids))
	for ln in lines:
		if _RECT_ANY.search(_RECT_EXISTS.sub("", ln)):
			return "an object rectangle outside Exists(<named object>[l.t.r.b]) cannot be checked here: %s" % ln
		for m in _RECT_EXISTS.finditer(ln):
			l, t, r, b = (int(m.group(i)) for i in range(2, 6))
			if l >= r or t >= b:
				return "empty object rectangle: %s" % ln
	return None


def RectAsk(probe):
	"""Queue the SaveObjectLocation of each (object, variable) of `probe` on the area."""
	GemRB.GameControlLocateActor(-1)   # slot 0 is the hovered object first, the area only when none
	for ob, var in probe:
		if not ob.startswith("["):
			GemRB.ExecuteString('SaveObjectLocation("GLOBAL%s","",%s)' % (var, ob), 0)


def RectProbe(objs):
	"""Queue a SaveObjectLocation per object on the area; returns {object: variable}."""
	probe = {}
	for i, ob in enumerate(objs):
		var = "%s%d" % (RECT_VAR, i)
		probe[ob] = var
		GemRB.SetGlobal(var, "GLOBAL", 0)
	RectAsk(probe.items())
	return probe


def RectUnanswered(probe):
	"""Probed objects that exist but gave no Pos (a dialog froze the area, or the name is not an actor's)."""
	return [ob for ob, var in probe.items()
	        if not GemRB.GetGameVar(var) and GemRB.EvaluateString("Exists(%s)" % ob, True)]


def RectLines(lines, probe):
	"""The expect lines with each Exists(<object>[rect]) replaced by True()/False() from the probed Pos."""
	def sub(m):
		v = GemRB.GetGameVar(probe[m.group(1)])
		if not v:
			return "False()"           # no answer and (RectUnanswered) no such object in the area
		x, y = v & 0xFFFF, v >> 16
		l, t, r, b = (int(m.group(i)) for i in range(2, 6))
		return "True()" if l <= x < r and t <= y < b else "False()"
	return [_RECT_EXISTS.sub(sub, ln) for ln in lines]


def UntilHolds(lines, now):
	"""One poll of an until. With object rectangles it holds only on answered probes, and a false answer starts
	the next probe, so the box is tested against where the object stands now."""
	objs = RectObjects(lines)
	if not objs:
		return Eval(lines)
	rp = S.get("until_probe")
	if rp and not RectUnanswered(rp["vars"]):
		if Eval(RectLines(lines, rp["vars"])):
			return True
		rp = None
	if rp is None:
		S["until_probe"] = {"vars": RectProbe(objs), "at": now, "again": now + RECT_AGAIN}
	elif now > rp["again"]:   # a block that ran on the area cleared its queue, the probe too: ask again
		RectAsk((ob, v) for ob, v in rp["vars"].items() if not GemRB.GetGameVar(v))
		rp["again"] = now + RECT_AGAIN
	return False


def Snapshot():
	return {v: GemRB.GetGameVar(v) for v in S["sc"].get("watch", [])}


def VarDiff():
	now = Snapshot()
	diff = {k: [S["vars"].get(k), v] for k, v in now.items() if S["vars"].get(k) != v}
	S["vars"] = now
	return diff


# ---------------------------------------------------------------- journal

# Game.h JournalSection: Main, Unsolved, Solved, User
JOURNAL_SECTIONS = {"main": 0, "quest": 1, "done": 2, "user": 3}


def JournalEntries():
	"""Every journal entry as [strref, section name, chapter, text]. An entry's chapter is the CHAPTER global
	when it was added, so all chapters are read."""
	names = {v: k for k, v in JOURNAL_SECTIONS.items()}
	out = []
	for ch in range(256):
		for i in range(GemRB.GetJournalSize(ch)):
			e = GemRB.GetJournalEntry(ch, i)
			out.append([e["Text"], names.get(e["Section"], e["Section"]), ch, GemRB.GetString(e["Text"])])
	return out


def JournalHas(want, section=None):
	"""(found, entries): an entry whose strref is want (an int) or whose text contains want (any case),
	in the named section if one is given."""
	entries = JournalEntries()
	if section is not None and section not in JOURNAL_SECTIONS:
		raise ValueError("journal section %r: one of %s" % (section, ", ".join(JOURNAL_SECTIONS)))
	hit = any((section is None or e[1] == section) and
	          (e[0] == want if isinstance(want, int) else want.lower() in (e[3] or "").lower())
	          for e in entries)
	return hit, [[e[0], e[1], e[2], short(e[3])] for e in entries]


def short(s, n=60):
	s = (s or "").replace("\n", " ")
	return s if len(s) <= n else s[:n - 3] + "..."


# ---------------------------------------------------------------- combat tracking

def TrackCombat(init=False):
	"""Poll party HP/deaths (and optional watch_actors deaths) and emit hp/death events on change."""
	from ie_stats import IE_HITPOINTS, IE_MAXHITPOINTS, IE_STATE_ID
	STATE_DEAD = 0x800
	prev = S.setdefault("hp", {})
	for pc in range(1, GemRB.GetPartySize() + 1):
		name = GemRB.GetPlayerName(pc, 0)
		hp = GemRB.GetPlayerStat(pc, IE_HITPOINTS)
		max_hp = GemRB.GetPlayerStat(pc, IE_MAXHITPOINTS)
		dead = bool(GemRB.GetPlayerStat(pc, IE_STATE_ID) & STATE_DEAD)
		if not init and pc in prev:
			_, old_hp, _, old_dead = prev[pc]
			if hp != old_hp:
				Emit("hp", pc=pc, who=name, old=old_hp, hp=hp, max=max_hp, delta=hp - old_hp)
			if dead and not old_dead:
				Emit("death", pc=pc, who=name)
		prev[pc] = (name, hp, max_hp, dead)
	dprev = S.setdefault("dead_actors", {})
	for actor in S["sc"].get("watch_actors", []):
		dead = bool(GemRB.EvaluateString('Dead("%s")' % actor, True))
		if not init and dead and not dprev.get(actor):
			Emit("death", who=actor)
		dprev[actor] = dead


# ---------------------------------------------------------------- manual play

def Recording():
	"""harness.py --manual, or --record / "record": true for a scripted run (which tests this recording)."""
	sc = S.get("sc", {})
	return bool(sc.get("manual") or sc.get("record"))


SWEEP = 48   # actor names checked per tick: the build's ~360 DS<oid> names take about 2 s


def TrackPlay():
	"""Manual runs: emit area changes and actors created or removed (CLONE/TRANSFORM, DestroySelf...).
	GemRB's Python API lists no area actors, so a slice of the build's DS<oid> names (scenario
	actor_names) is checked with Exists() each tick. A name's first check in an area only records it.
	Dialog pages and variable writes come from GemRB.log instead (harness.py play_log)."""
	area = GemRB.GetAreaInfo()["CurrentArea"].upper()
	if area != S.get("area"):
		if S.get("area") is not None:
			Emit("area", area=area)
		S["area"], S["present"] = area, {}
	names = S["sc"].get("actor_names", [])
	if not names:
		return
	i = S.get("sweep", 0) % len(names)
	S["sweep"] = i + SWEEP
	present = S["present"]
	for name in names[i:i + SWEEP]:
		now = bool(GemRB.EvaluateString('Exists("%s")' % name, True))
		if name in present and present[name] != now:
			Emit("actor", who=name, change="created" if now else "removed", area=area)
		present[name] = now


def HookDialogStarted():
	"""Wrap GUIWORLD.DialogStarted, which GemRB runs once per dialog (Interface::HandleGUIBehaviour, on the
	DialogChoose -1 that BeginDialog sets), also for a dialog that starts as the previous one ends."""
	import GUIWORLD
	orig = GUIWORLD.DialogStarted
	if getattr(orig, "ds_harness", False):
		return

	def DialogStarted():
		HelperRoot()
		orig()
		import DSDialogUI
		# harness.py step_dialogs: the last .dlg GemRB's log opened before this line is this dialog
		GemRB.Log(3, "DSHarness", "dialog %d" % DSDialogUI.dialog_no)
		if Recording():
			TrackDialogOpen()
	DialogStarted.ds_harness = True
	GUIWORLD.DialogStarted = DialogStarted


def HelperRoot():
	"""A dialog starts: is its first page a helper page (IsHelper)? The engine passes it before the next Tick, and what
	it did may have changed the root conditions, so they are asked now, right after the engine asked them."""
	S["helper_roots"] = {}
	steps, i = S["sc"].get("steps", []), S.get("step", -1)
	cur = steps[i] if 0 <= i < len(steps) else {}
	if S.get("talk_wait"):
		# The numbered log marker is written after this callback. Keep roots by candidate.
		for name in DialogNames(cur):
			d = Dlg(name)
			if d and any(d["states"][lb].get("helper") for lb in d["roots"]):
				lb = Root(d)
				if IsHelper(name, lb):
					S["helper_roots"][name] = lb


def TrackDialogOpen():
	"""When a dialog starts, emit "dialog_open" with the actor it is with, so play2scenario can talk
	to the right one (manual runs record no talk/click). GemRB's Python API does not name the dialog's
	target, but InitDialog sets the speaker's LastTalker to the target: the speaker is the PlayerN with
	IsGabber(PlayerN) (BeginDialog makes the party member the speaker), and the target the DS<oid> name X
	with Name("X",LastTalkedToBy(PlayerN)). who is None when no PC speaks or the target has no known name.
	InitDialog only sets LastTalker for an actor target: a container, door or region dialog leaves the
	PC's previous partner there. same=True says who is that PC's partner at its previous dialog_open too,
	so it may be stale (play2scenario drops it when who's dialog is not the one that ran). ordered: see
	PollOrders. Runs from GUIWORLD.DialogStarted (HookDialogStarted): watching the dialog window from Tick
	missed a dialog started as the previous one ended (the window stays up), and the window opens only
	after the view pans to the speaker, up to ~1.5 s after the dialog starts.
	Costs at most one check per known name, once per dialog."""
	names, present = S.get("sc", {}).get("actor_names", []), S.get("present", {})
	pc = next((i for i in range(1, 7) if GemRB.EvaluateString("IsGabber(Player%d)" % i, True)), None)
	who = None
	if pc:
		who = next((n for n in names if present.get(n) is not False
		            and GemRB.EvaluateString('Name("%s",LastTalkedToBy(Player%d))' % (n, pc), True)), None)
	last = S.setdefault("last_talker", {})
	same = bool(who) and last.get(pc) == who
	if pc:
		last[pc] = who
	busy = S.get("orders", {})
	frames = S.get("frame", 0) - busy[pc][0] if pc in busy else None
	ago = round(time.time() - busy[pc][1], 2) if pc in busy else None
	ordered = frames is not None and frames <= ORDER_KEEP
	S["orders"] = {}   # a dialog a script starts right after this one ends was not ordered
	S["old_orders"] = set(range(1, 7))   # nor by the order that led to this one (PollOrders)
	Emit("dialog_open", who=who, pc=pc, area=S.get("area"), same=same, ordered=ordered, busy=ago,
	     frames=frames)


ORDER_TICK = 0     # ms: every frame. Not 1: Timer::NextFireDate sets fireDate = now + interval after the
                   # call, and the next frame compares it with a time read just after this frame's timers,
                   # so a 1 ms timer can skip a frame and miss a talk's 1-2 busy frames
ORDER_KEEP = 15    # frames: a PC busy this recently before its dialog started ordered it. Frames, not
                   # seconds: under load (harness --all -j4) the few frames between a talk's release and
                   # DialogStarted (0.08 s alone) passed 0.5 s (record-dialog-starts-parallel-flake)


def PollOrders():
	"""Recording: when each PC last had an action queued (not ObjectActionListEmpty), outside dialogs.
	A player's talk queues NIDSpecial1 on the PC (GameControl::TryToTalk; the PC walks to the target, then
	BeginDialog starts the dialog and releases the action), a script's StartDialog/StartDialogNoSet queues
	on the NPC, so TrackDialogOpen reports "ordered" when the speaking PC was busy within ORDER_KEEP
	("frames": how many frames ago, a few for a talk; "busy": the same in seconds). Every frame, not on Tick: GemRB runs the timers
	at the start of a frame and handles input at its end, so a click's (or a harness step's) action is
	seen here before the next GameLoop runs it, while a talk to an adjacent actor runs within one game
	update, which Tick's 250 ms misses. A PC still walking on the player's order when a script starts a
	dialog, or ordered within ORDER_KEEP before it, reads as ordered too. A PC counts again only once it was
	idle after the last dialog: in GemRB 0.9.6 the order that led to that dialog is still queued in the first
	frame after it (record_dialog_starts)."""
	S["frame"] = S.get("frame", 0) + 1
	if not Recording() or InDialog():
		return
	busy, mark = S.setdefault("orders", {}), (S["frame"], time.time())
	old = S.setdefault("old_orders", set())
	for i in range(1, GemRB.GetPartySize() + 1):
		if GemRB.EvaluateString("ObjectActionListEmpty(Player%d)" % i, True):
			old.discard(i)
		elif i not in old:
			busy[i] = mark


# ---------------------------------------------------------------- dialog model

def InDialog():
	import GUIWORLD
	return getattr(GUIWORLD, "ContinueWindow", None) is not None


def StoreItems():
	"""ITM resrefs of the open store's stock in store order, or None when no store is open."""
	try:
		st = GemRB.GetStore()
	except Exception:
		return None
	if not st:
		return None
	out = []
	for i in range(st["StoreItemCount"]):
		it = GemRB.GetStoreItem(i)
		out.append(str(it.get("ItemResRef", "")).upper() if it else "")
	return out


def Dlg(name):
	return S["sc"]["dialogs"].get(name.upper()) if name else None


def OfferedReplies(trans):
	"""Ask the dialog TextArea which transition indices it accepts. Binding a value calls
	TextArea::UpdateState, which fires Select only for a listed option. Intercept that
	event while probing or the first hit would immediately advance the conversation."""
	ta = GemRB.GetView("MsgSys", 0)
	offered = set()  # one binding can send Select more than once

	def selected():
		offered.add(GemRB.GetVar("DSHReply"))

	ta.OnSelect(selected)
	try:
		for i, t in enumerate(trans):
			if t["reply"] is not None:
				ta.SetVarAssoc("DSHReply", i)
	finally:
		ta.SetVarAssoc("DSHReply", -1)  # clear the highlight
		ta.SetVarAssoc("", -1)
		# Keep real key and mouse choices working until the next page installs its own handler.
		ta.OnSelect(lambda ctrl: GemRB.SetVar("DialogChoose", ctrl.Value))
	return sorted(offered)


def Options(dname, label):
	"""Mirror DialogHandler GetDialogOptions: walk transitions from the last; collect true ones
	with replies until the first true reply-less one (continue/end), which hides the rest."""
	st = Dlg(dname)["states"][label]
	if any(_RANGE.search(line) for t in st["trans"] if t["reply"] is not None for line in t["trigger"]):
		opts = OfferedReplies(st["trans"])
		# GetDialogOptions also records a reply-less transition in DialogOption when present.
		cont = GemRB.GetVar("DialogOption")
		if cont is None or not 0 <= cont < len(st["trans"]) or st["trans"][cont]["reply"] is not None:
			cont = None
		return opts, cont
	opts, cont = [], None
	for i in range(len(st["trans"]) - 1, -1, -1):
		t = st["trans"][i]
		if t["trigger"] and not Eval(t["trigger"]):
			continue
		if t["reply"] is None:
			cont = i
			break
		opts.append(i)
	opts.reverse()
	return opts, cont


def DialogNames(cur):
	return [n.upper() for n in [cur.get("dlg"), *cur.get("or", ())] if n]


def OpenDialogName(no):
	"""Use check_step_dialogs' resource and marker pair before indexing any replies.
	The DT trace can arrive a choice later, after two identical openings diverge."""
	sc = S["sc"]
	with open(os.path.join(DIR, "run.log"), encoding="utf-8", errors="replace") as f:
		log = re.sub(sc["ansi_pattern"], "", f.read())
	last = None
	for resource, marker in re.findall(sc["dialog_pattern"], log, re.I):
		if resource:
			last = resource.upper()
		elif int(marker) == no:
			return last
	return None


def Root(d):
	return next((lb for lb in d["roots"] if Eval(d["states"][lb]["trigger"])), None)


def IsHelper(dname, label):
	"""A page DSDialogUI passes by itself (tools/plain/dsrc.py HELPER)?"""
	d = Dlg(dname)
	return bool(d and label and d["states"][label].get("helper"))


def PassHelpers():
	"""Follow the engine over the helper pages it passed, by the transitions DSDialogUI took. False: still on one."""
	import DSDialogUI
	while IsHelper(S["dlg"], S["state"]):
		while DSDialogUI.passed and DSDialogUI.passed[0][0] < S.get("dialog_no", 0):
			del DSDialogUI.passed[0]     # an earlier dialog's
		if not DSDialogUI.passed or DSDialogUI.passed[0][0] != S.get("dialog_no"):
			return False
		ti = DSDialogUI.passed.pop(0)[1]
		dlg, label = S["dlg"], S["state"]
		d = Dlg(dlg)
		t = d["states"][label]["trans"][ti]
		S["seq"] = S.get("seq", 0) + 1
		S.setdefault("unverified", []).append((S["seq"], dlg, d["order"].index(label) * 1000 + ti + 1))
		Emit("passed", seq=S["seq"], dlg=dlg, state=label, trans=ti, end=t["next"] is None)
		if t["next"] is None:
			S["dlg"], S["state"] = None, None
		else:
			S["dlg"], S["state"] = (t.get("dlg") or dlg).upper(), t["next"]
	return True


def ShowState():
	d = Dlg(S["dlg"])
	if d is None:
		Emit("dialog_unknown", dlg=S["dlg"])
		S["state"] = None
		return
	st = d["states"][S["state"]]
	opts, cont = Options(S["dlg"], S["state"])
	S["opts"], S["cont"] = opts, cont
	Emit("npc", dlg=S["dlg"], state=S["state"], text=st["text"],
	     options=[[i, st["trans"][i]["reply"]] for i in opts],
	     cont=None if cont is None else [cont, "end" if st["trans"][cont]["next"] is None else "continue"])


def Choose(ti):
	d = Dlg(S["dlg"])
	t = d["states"][S["state"]]["trans"][ti]
	# clear the trace variable, so only this choice's own write can match in CheckEffects: a value
	# left by an earlier run of the same transition would pass even when the engine opened another
	# dialog. Flush first: a queued transition whose write already landed is matched before the reset,
	# and one still queued writes after it (its actions run with this choice).
	CheckEffects()
	GemRB.SetGlobal("DT" + S["dlg"], "GLOBAL", 0)
	GemRB.SetVar("DialogChoose", ti)
	S["pending"] = (S["dlg"], S["state"], ti)
	if t["next"] is None:
		S["dlg"], S["state"] = None, None
	else:
		S["dlg"] = (t.get("dlg") or S["dlg"]).upper()
		S["state"] = t["next"]


def AfterChoose():
	"""The engine consumed a choice. Its actions are queued on the speaker and only run when the
	next transition is chosen or the dialog ends, so the variable changes are reported later by
	CheckEffects, once the trace variable DT<dlg> shows this transition ran."""
	dlg, label, ti = S.pop("pending")
	d = Dlg(dlg)
	tr = d["states"][label]["trans"][ti]
	S["seq"] = S.get("seq", 0) + 1
	S.setdefault("unverified", []).append((S["seq"], dlg, d["order"].index(label) * 1000 + ti + 1))
	Emit("chose", seq=S["seq"], dlg=dlg, state=label, trans=ti, reply=tr["reply"], end=tr["next"] is None)


def CheckEffects(final=False):
	q = S.get("unverified", [])
	if not q:
		return
	# the newest queued transition the trace variable shows; actions run in order, so every
	# earlier one has run too (ending a dialog flushes the last two in the same tick)
	hit = None
	for j, (seq, dlg, want) in enumerate(q):
		if GemRB.GetGameVar("DT" + dlg) == want:
			hit = j
	if hit is None:
		if final:
			for seq, dlg, want in q:
				Emit("effects", seq=seq, vars=VarDiff(), trace_ok=False)
			del q[:]
		return
	for seq, dlg, want in q[:hit]:
		Emit("effects", seq=seq, vars={}, trace_ok=True, merged_into=q[hit][0])
	Emit("effects", seq=q[hit][0], vars=VarDiff(), trace_ok=True)
	del q[:hit + 1]


# ---------------------------------------------------------------- setup

POS_VAR = "DSHPOS"     # Player1's Pos after the start move, (y << 16) | x (SaveObjectLocation)
START_POS_SLACK = 32   # px: placement snaps to the 16x12 searchmap; more than this means start.pos was moved


def StartPosMoved(pos, at, late=False):
	"""Emit a fail and return True when the engine placed Player1 more than START_POS_SLACK from start.pos."""
	if not (pos and at and max(abs(at[0] - pos[0]), abs(at[1] - pos[1])) > START_POS_SLACK):
		return False
	Emit("fail", step=-1, msg="start.pos %s is not a free walkable point: the engine placed Player1 at %s%s"
	     % (list(pos), at, " (read late: the probe had no answer during the start setup)" if late else ""),
	     pos=list(pos), at=at)
	return True


def CheckStartPos(final=False):
	"""The start.pos check for a probe that got no answer during the setup (S["pos_late"]): Player1's queued
	SaveObjectLocation runs once the start dialog closes. Never answered by the end: warn, the check did not run."""
	pos = S.get("pos_late")
	if not pos:
		return False
	at = GemRB.GetGameVar(POS_VAR)
	if not at:
		if final:
			del S["pos_late"]
			Emit("warn", msg="start.pos %s was not checked: the position probe never ran (a dialog opened during"
			     " the start setup and Player1's queue was cleared or never ran again)" % pos)
		return False
	del S["pos_late"]
	at = [at & 0xFFFF, at >> 16]
	S["start_at"] = at
	Emit("start_pos", pos=pos, at=at)
	return StartPosMoved(pos, at, late=True)


def Setup():
	sc = S["sc"]
	st = sc.get("start", {})
	info = GemRB.GetAreaInfo()
	area = st.get("area")
	pos = st.get("pos")
	if not S.get("moved") and (pos or (area and info["CurrentArea"].upper() != area.upper())):
		S["moved"] = True
		if pos:
			# travel straight to the point, also within the same area: MoveToArea keeps the old area's
			# coordinates, and JumpToPoint from the DS1 start (the arena pen) is lost
			dest = area or info["CurrentArea"]
			for pc in range(1, GemRB.GetPartySize() + 1):
				GemRB.ExecuteString('LeaveAreaLUA("%s","",[%d.%d],0)' % (dest, pos[0], pos[1]), pc)
		else:
			GemRB.MoveToArea(area)
		S["wait_until"] = time.time() + 1.5
		return False
	if "start_at" not in S:
		# where Player1 really stands: LeaveAreaLUA places with jump=true, and Actor::SetPosition then runs
		# Map::AdjustPosition, which moves an actor off an unwalkable or occupied point to the nearest free
		# one (it can be hundreds of px away). GUIScript has no actor position, so read it by script.
		S["start_at"] = None
		S["probe_until"] = time.time() + 3.0
		GemRB.SetGlobal(POS_VAR, "GLOBAL", 0)
		GemRB.ExecuteString('SaveObjectLocation("GLOBAL%s","",Player1)' % POS_VAR, 1)
		return False
	at = GemRB.GetGameVar(POS_VAR)
	if not at and time.time() < S.get("probe_until", 0):
		return False   # the queued action runs on Player1's next script round
	at = [at & 0xFFFF, at >> 16] if at else None
	S["start_at"] = at
	if pos and not at:
		# no answer: a dialog opened during the setup (e.g. Player1 was placed in a trigger box) holds Player1's
		# queue. The probe stays queued and runs once the dialog closes; CheckStartPos reads it then.
		S["pos_late"] = list(pos)
	if StartPosMoved(pos, at):
		Finish("start.pos")
		return False
	for name, val in st.get("globals", {}).items():
		GemRB.SetGlobal(name, "GLOBAL", int(val))
	PinRandom()  # again: starting the game may have reset the globals
	for item in st.get("items", []):
		GemRB.ExecuteString('CreateItem("%s",1,0,0)' % item, 1)
	party = st.get("party")
	for pc, m in enumerate(party if isinstance(party, list) else [], 1):
		for item in m.get("items", []):
			GemRB.ExecuteString('CreateItem("%s",1,0,0)' % item, pc)
	for a in st.get("actions", []):
		GemRB.ExecuteString(a, 1)
	from GUIDefines import SF_CENTERONACTOR, OP_OR
	GemRB.GameControlSetScreenFlags(SF_CENTERONACTOR, OP_OR)
	S["vars"] = Snapshot()
	TrackCombat(init=True)
	info = GemRB.GetAreaInfo()
	Emit("ready", area=info["CurrentArea"], pos=pos, at=S["start_at"], party=GemRB.GetPartySize(), vars=S["vars"])
	if InDialog():
		# start.globals come ~1.5 s after the arrival, too late for the area's first rounds: e.g. a "pos" start
		# in D1RG1F lands within range of DS73, whose look trigger opens a dialog, and no script or "do" step
		# runs until it closes (task d1rg1f-frozen-start). Globals that keep it quiet belong in pre_globals.
		Emit("note", msg="a dialog opened during the start setup: scripts and do steps wait until it closes"
		     " (continue it, or keep it quiet with start.pre_globals)")
	return True


# ---------------------------------------------------------------- main loop

def Finish(reason):
	if S.get("phase") == "done":
		return
	S["phase"] = "done"
	if S.get("in_game") and S.get("hp") is not None:
		try:
			TrackCombat()
		except Exception:
			pass
	CheckEffects(final=True)
	CheckStartPos(final=True)
	Emit("done", reason=reason)
	if not S["sc"].get("manual"):   # manual mode: the user closes the game, never the harness
		GemRB.Quit()


def Inspect():
	"""Sample before dispatch, including ticks spent waiting for input or a reply."""
	if S.get("phase") != "run" or not S.get("in_game"):
		return
	from ie_stats import IE_HITPOINTS
	i = S["step"]
	steps = S["sc"]["steps"]
	step = steps[i] if 0 <= i < len(steps) else {}
	dialog = InDialog()
	info = GemRB.GetAreaInfo()
	sample = dict(step=i, action=next(iter(step), None), click=step.get("click"),
	              area=info["CurrentArea"], mouse=[info["PositionX"], info["PositionY"]],
	              selected=GemRB.GetSelectedSize(),
	              dialog_open=dialog, dlg=S.get("dlg") if dialog else None,
	              state=S.get("state") if dialog else None,
	              options=S.get("opts") if dialog else None,
	              party=[dict(pc=p, name=GemRB.GetPlayerName(p, 0), hp=GemRB.GetPlayerStat(p, IE_HITPOINTS))
	                     for p in range(1, GemRB.GetPartySize() + 1)])
	if sample != S.get("inspection") or time.monotonic() >= S.get("inspect_due", 0):
		Emit("inspect", **sample)
		S.update(inspection=sample, inspect_due=time.monotonic() + 1)


def Tick():
	if S.get("sc", {}).get("_inspect"):
		try:
			Inspect()
		except Exception:
			pass  # an unavailable view during travel must never abort a step
	try:
		_Tick()
	except Exception as e:
		import traceback
		Emit("error", where="harness", msg=repr(e), tb=traceback.format_exc()[-600:])
		Finish("harness error")


def _Tick():
	if S.get("phase") == "done" or not S.get("in_game"):
		return   # back on the start menu (to_menu): MenuTick runs the return_steps
	now = time.time()
	manual = S["sc"].get("manual")   # harness.py --manual: no steps, no timeout; the user plays until closing
	if not manual and now - S["t0"] > S["sc"].get("timeout", 120):
		Finish("timeout")
		return
	if now < S["wait_until"]:
		return
	if S.get("press_wait"):   # an in-game press: its time counts from when GemRB has handled it
		_PressWaitDone(now)
		return
	try:
		GemRB.GetAreaInfo()
	except Exception:
		return  # still loading
	if S["phase"] == "resume":
		S["vars"] = Snapshot()
		TrackCombat(init=True)
		Emit("ready", area=GemRB.GetAreaInfo()["CurrentArea"], pos="loaded", party=GemRB.GetPartySize(),
		     vars=S["vars"])
		S["phase"] = "run"
		S["wait_until"] = now + 1.0
		return
	if S["phase"] == "setup":
		if Setup():
			S["phase"] = "run"
			S["wait_until"] = now + 1.0
		return
	CheckEffects()
	if CheckStartPos():
		Finish("start.pos")
		return
	TrackCombat()
	if manual:   # hand the game to the user: keep recording hp/deaths, run no steps
		if S["phase"] != "manual":
			S["phase"] = "manual"
			Emit("manual", msg="steps skipped; the game stays open until the user closes it")
		TrackPlay()
		return
	if Recording():
		TrackPlay()

	if "pending" in S:
		if GemRB.GetVar("DialogChoose") not in (-3, 0xFFFFFFFD, None):
			return  # engine has not consumed the choice yet
		AfterChoose()
		if S["dlg"]:
			S["page_wait"] = now + 3.0
	if "page_wait" in S and IsHelper(S["dlg"], S["state"]):
		if not PassHelpers():
			if now > S["page_wait"]:
				del S["page_wait"]
				Emit("fail", step=S["step"], msg="the helper page was not passed", dlg=S["dlg"], state=S["state"])
				# ShowState never ran for this page. Further choices would use missing or stale transitions.
				Finish("helper page timeout")
			return
		S["page_wait"] = now + 3.0
		if not S["dlg"]:
			del S["page_wait"]
			return
	if "page_wait" in S:
		if GemRB.GetVar("DialogChoose") not in (-3, 0xFFFFFFFD, None):
			return   # a helper page's own choice: its next page is not open yet
		# the choice leads to another page: under load the window can take more than a tick to show it
		# (seen with parallel runs: the next "say" then failed with "not in a known dialog state")
		if InDialog():
			del S["page_wait"]
			ShowState()
		elif now > S["page_wait"]:
			del S["page_wait"]
		return

	if S.get("recenter"):
		need, deadline = S["recenter"]
		if _DriverAck() < need:
			if now < deadline:
				return
			Emit("fail", step=S["step"], msg="click: driver did not acknowledge mouse-up")
		del S["recenter"]
		from GUIDefines import SF_CENTERONACTOR, OP_OR
		GemRB.GameControlSetScreenFlags(SF_CENTERONACTOR, OP_OR)

	steps = S["sc"].get("steps", [])
	cur = steps[S["step"]] if 0 <= S["step"] < len(steps) else None

	# blocking steps: talk (until dialog shows), until
	if cur and ("talk" in cur or "dialog" in cur) and S.get("talk_wait"):
		if S.get("prev_open"):  # the previous dialog is still open: wait for it to close first
			if not InDialog():
				S["prev_open"] = False
		elif InDialog():
			import DSDialogUI
			no = DSDialogUI.dialog_no
			names = DialogNames(cur)
			name = OpenDialogName(no) if cur.get("or") else cur.get("dlg")
			if not name and cur.get("or") and now < S["deadline"]:
				return  # the marker hasn't reached the run log yet
			S["talk_wait"] = False
			Emit("step_dialog", step=S["step"], no=no, want=names)
			d = Dlg(name) if name and name.upper() in names else None
			if not d:
				S["dlg"], S["state"] = None, None
				Emit("dialog_unknown", dlg=name)
			else:
				S["dlg"] = name.upper()
				S["dialog_no"] = no
				S["state"] = S.get("helper_roots", {}).get(S["dlg"]) or Root(d)
				if IsHelper(S["dlg"], S["state"]):
					S["page_wait"] = now + 3.0
				else:
					ShowState()
			return
		if now > S["deadline"]:
			if S.pop("prev_open", None):
				Emit("fail", step=S["step"], msg="previous dialog still open", dlg=S["dlg"])
			else:
				# the view and the selection at give-up: a centred click that started nothing (aim-still-several-ticks)
				info = GemRB.GetAreaInfo()
				Emit("fail", step=S["step"], msg="dialog did not start", selected=GemRB.GetSelectedSize(),
				     view=[info["PositionX"], info["PositionY"]])
			S["talk_wait"] = False
		return
	if cur and "until" in cur and S.get("until_wait"):
		u = cur["until"]
		if UntilHolds(u if isinstance(u, list) else [u], now):  # a list = trigger lines, like "expect" (OR(n) groups)
			S["until_wait"] = False
			Emit("until", step=S["step"], ok=True)
		elif now > S["deadline"]:
			S["until_wait"] = False
			rp = S.get("until_probe")   # the last probe may just have been asked: 2 s without an answer is lost
			lost = RectUnanswered(rp["vars"]) if rp and now - rp["at"] > 2 else []
			if lost:
				Emit("note", step=S["step"], msg="until: no position for %s at the end (a dialog open? the area runs"
				     " the SaveObjectLocation probe only outside dialogs)" % ", ".join(lost))
			Emit("until", step=S["step"], ok=False, cond=cur["until"])
		else:
			return

	if cur and "click" in cur and "aim" in S:
		Aim(cur, now)
		return
	if cur and "do" in cur and "off_area" in S:
		DoOnArea(cur, now)
		return
	if cur and "view" in cur and "view" in S:
		ViewAt(cur, now)
		return

	S["step"] += 1
	if S["step"] >= len(steps):
		if InDialog():
			Emit("note", msg="steps finished while still in dialog")
		Finish("steps done")
		return
	st = steps[S["step"]]
	k = next(iter(st))

	if k in ("say", "continue", "no_reply"):
		if not InDialog() or S["state"] is None:
			Emit("fail", step=S["step"], msg="not in a known dialog state", want=st[k])
			return
		# auto-continue through reply-less pages before a "say" / "no_reply"
		if k != "continue" and not S["opts"] and S["cont"] is not None and S["sc"].get("auto_continue", True):
			Emit("auto_continue", dlg=S["dlg"], state=S["state"])
			S["step"] -= 1  # retry this step after the page turns
			Choose(S["cont"])
			return
		if k == "continue":
			if S["cont"] is None:
				Emit("fail", step=S["step"], msg="no continue/end on this page")
				return
			if st["continue"] == "mouse":   # a real left click on the button, as a player does it
				import GUIWORLD
				from GUIDefines import SV_WIDTH, SV_HEIGHT
				cw = GUIWORLD.ContinueWindow
				if not cw:
					Emit("fail", step=S["step"], msg="continue: no continue window")
					return
				f, b = cw.GetFrame(), cw.GetControl(0).GetFrame()
				sw, sh = GemRB.GetSystemVariable(SV_WIDTH), GemRB.GetSystemVariable(SV_HEIGHT)
				Emit("click", at="continue button", dx=f["x"] + b["x"] + b["w"] // 2 - sw // 2,
				     dy=f["y"] + b["y"] + b["h"] // 2 - sh // 2, w=sw, delay=300)
				return
			Choose(S["cont"])
			return
		d = Dlg(S["dlg"])["states"][S["state"]]
		if k == "no_reply":  # an expect: no offered reply contains this text (the page stays open)
			offered = [d["trans"][i]["reply"] or "" for i in S["opts"]]
			bad = [r for r in offered if st["no_reply"].lower() in r.lower()]
			Emit("expect", label=st.get("label", "no reply '%s'" % st["no_reply"]), ok=not bad)
			return
		want = st["say"]
		if isinstance(want, int):
			pick = want if want in S["opts"] else None
		else:
			pick = next((i for i in S["opts"] if want.lower() in (d["trans"][i]["reply"] or "").lower()), None)
		if pick is None:
			Emit("fail", step=S["step"], msg="reply not available", want=want,
			     available=[d["trans"][i]["reply"] for i in S["opts"]])
			return
		Choose(pick)
		return
	if k in ("store", "buy"):
		items = StoreItems()
		if k == "store":  # expect: a store is open (StartStore), stocking that item if one is named
			want = st["store"]
			ok = items is not None and (want is True or want.upper() in items)
			Emit("expect", label=st.get("label", "store open" + ("" if want is True else " with " + want)),
			     ok=ok, stock=items)
			return
		res = st["buy"].upper()
		if not items or res not in items:
			Emit("fail", step=S["step"], msg="item not in the open store", want=res, stock=items)
			return
		pc, i = st.get("who", 1), items.index(res)
		GemRB.ChangeStoreItem(pc, i, 0x20001)  # SHOP_BUY|SHOP_SELECT, then SHOP_BUY: GUISTORE's BuyPressed
		GemRB.ChangeStoreItem(pc, i, 1)
		Emit("buy", item=res, who=pc, gold=GemRB.GameGetPartyGold())
		return
	if k == "talk":
		S["speaker"] = st["talk"]
		# BeginDialog swaps a party target in as the speaker, so PlayerN becomes the talker (LastTalkedToBy)
		pc = int(st.get("pc", 1))
		GemRB.ExecuteString('ActionOverride("%s",StartDialogNoSet(Player%d))' % (st["talk"], pc), 1)
		S["talk_wait"], S["prev_open"] = True, InDialog() and S["dlg"] is not None
		S["deadline"] = now + st.get("timeout", 8000) / 1000.0
		Emit("talk", who=st["talk"], dlg=st.get("dlg"), pc=pc)
		return
	if k == "dialog":  # a dialog a script starts (no talk): wait for it, then follow it like a talk
		st["dlg"] = st["dialog"]
		if "speaker" in st:
			S["speaker"] = st["speaker"]
		S["talk_wait"], S["prev_open"] = True, InDialog() and S["dlg"] is not None
		S["deadline"] = now + st.get("timeout", 10000) / 1000.0
		Emit("wait_dialog", dlg=st["dialog"])
		return
	if k == "move":
		for pc in range(1, GemRB.GetPartySize() + 1):
			GemRB.ExecuteString("MoveToPoint([%d.%d])" % tuple(st["move"]), pc)
		Emit("move", to=st["move"])
		S["wait_until"] = now + st.get("time", 3000) / 1000.0
		return
	if k == "jump":
		for pc in range(1, GemRB.GetPartySize() + 1):
			GemRB.ExecuteString("JumpToPoint([%d.%d])" % tuple(st["jump"]), pc)
		Emit("jump", to=st["jump"])
		return
	if k == "click":  # left click on an area point: centre the view there, the driver posts the click
		from GUIDefines import SF_CENTERONACTOR, OP_NAND
		GemRB.GameControlSetScreenFlags(SF_CENTERONACTOR, OP_NAND)
		if isinstance(st["click"], str):          # a creature by script name: its actual position (feet circle)
			# the window centre is not always on it (EndDialog pans the view back after a dialog; the
			# centring offsets for the message window), so aim: read its Pos and where the mouse, resting
			# on the window centre, points in the area; the click goes to centre + (Pos - that point)
			S["speaker"] = st["click"]
			GemRB.SetGlobal(AIM_VAR, "GLOBAL", 0)
			# slot 0 (the area, after dropping any hovered actor): Player1's queue waits behind an
			# unfinished walk from an earlier move step (aim-creature-click-player1-queue)
			GemRB.GameControlLocateActor(-1)
			if st.get("center", True):         # false: click him where he is on screen, as a player would
				GemRB.ExecuteString('MoveViewObject("%s",0)' % st["click"], 0)
			# SaveObjectLocation has no merged strings: the engine names the variable by its first string alone
			GemRB.ExecuteString('SaveObjectLocation("GLOBAL%s","","%s")' % (AIM_VAR, st["click"]), 0)
			S["aim"] = {"deadline": now + st.get("aim_timeout", 5000) / 1000.0}
			if st.get("center", True):
				S["aim"]["settle"] = now + 3.0
			AimHover()                            # driver: rest the mouse on the window centre
			S["wait_until"] = now + 1.0            # then the aim (a blocking step, above) posts the click
			return
		# an area point: aimed the same way. MoveViewPoint is an action that may run late under load, and a
		# blind click on the window centre then misses (pickup_pile clicked beside the pile, pickup-pile-flaky)
		# slot 0: the area (or what the mouse hovers), not Player1, whose queue holds the action behind a walk
		# left from an earlier move step (yes_no_exit: the view never moved, aim-still-several-ticks)
		GemRB.ExecuteString("MoveViewPoint([%d.%d],0)" % tuple(st["click"]), 0)
		S["aim"] = {"deadline": now + st.get("aim_timeout", 5000) / 1000.0, "pt": tuple(st["click"]),
		            "settle": now + 3.0}
		AimHover()
		S["wait_until"] = now + 1.0
		return
	if k == "key":  # a key press posted to the window by the driver (e.g. "esc")
		Emit("key", key=st["key"], delay=st.get("delay", 300))
		S["wait_until"] = now + st.get("time", 1000) / 1000.0
		return
	if k == "type":  # text typed by the driver into the focused control (a TextEdit: press it first)
		Emit("type", text=st["type"], delay=st.get("delay", 200))
		S["wait_until"] = now + st.get("time", 1500) / 1000.0
		return
	if k == "do":
		who = st.get("who", 1)
		if who == 0 and S.get("mouse_moved"):
			OffArea(now)   # the mouse may rest on a door: move it off the area first (DoOnArea runs the action)
			return
		if who == 0:
			# ExecuteString with slot 0 runs on GameControl's hover object and falls back to the area only
			# when nothing is hovered: drop the hovered actor first
			GemRB.GameControlLocateActor(-1)
		GemRB.ExecuteString(st["do"], who)
		Emit("do", action=st["do"])
		S["wait_until"] = now + st.get("time", 500) / 1000.0
		return
	if k == "py":  # run Python in the GUIScripts context (open a window, equip into a slot, ...)
		try:
			exec(st["py"], {"GemRB": GemRB, "__name__": "dsharness_py"})
			Emit("py", code=st["py"][:120])
			S.pop("py_deadline", None)
		except Exception as e:
			# "retry": ms reruns the code every tick while it raises (e.g. a container not open yet)
			if st.get("retry"):
				dl = S.setdefault("py_deadline", now + st["retry"] / 1000.0)
				if now < dl:
					S["step"] -= 1   # come back to this step on the next tick
					S["wait_until"] = now + TICK / 1000.0
					return
				S.pop("py_deadline", None)
			import traceback
			where = " / ".join("%s:%d" % (f.filename.split("/")[-1].split("\\")[-1], f.lineno)
			                   for f in traceback.extract_tb(e.__traceback__)[1:])
			Emit("fail", step=S["step"], msg="py: %s: %s (at %s)" % (type(e).__name__, e, where))
		S["wait_until"] = now + st.get("time", 800) / 1000.0
		return
	if k == "view":  # expect: the view is centred on an area point (ViewAt); the step moves nothing
		AimHover()
		S["view"] = {"deadline": now + st.get("timeout", 3000) / 1000.0}
		S["wait_until"] = now + 0.5
		return
	if k == "expect":
		lines = [st["expect"]] if isinstance(st["expect"], str) else st["expect"]
		objs = RectObjects(lines)
		why = RectProblem(lines)
		if why:
			Emit("fail", step=S["step"], msg="expect: " + why)
			return
		if objs:
			rp = S.get("rect_probe")
			if rp is None:
				# the area runs the probes on its next script round (a dialog freezes it: no answer)
				S["rect_probe"] = {"vars": RectProbe(objs), "deadline": now + st.get("timeout", 8000) / 1000.0,
				                   "again": now + RECT_AGAIN}
				S["step"] -= 1
				S["wait_until"] = now + TICK / 1000.0
				return
			if not all(GemRB.GetGameVar(v) for v in rp["vars"].values()) and now < rp["deadline"]:
				if now > rp["again"]:   # a block that ran on the area cleared its queue, the probe too: ask again
					RectAsk((ob, v) for ob, v in rp["vars"].items() if not GemRB.GetGameVar(v))
					rp["again"] = now + RECT_AGAIN
				S["step"] -= 1
				S["wait_until"] = now + TICK / 1000.0
				return
			del S["rect_probe"]
			lost = RectUnanswered(rp["vars"])
			if lost:
				Emit("fail", step=S["step"], msg="expect: no position for %s (a dialog open? the area runs the"
				     " SaveObjectLocation probe only outside dialogs)" % ", ".join(lost))
				return
			lines = RectLines(lines, rp["vars"])
		ok = Eval(lines)
		Emit("expect", label=st.get("label", st["expect"]), ok=bool(ok))
		return
	if k == "journal":  # expect: a journal entry (strref, or a text fragment), optionally in a section
		ok, entries = JournalHas(st["journal"], st.get("section"))
		if st.get("absent"):
			ok = not ok
		label = st.get("label") or "journal %s%s %s" % ("lacks" if st.get("absent") else "has",
		                                                  " " + st["section"] if st.get("section") else "",
		                                                  json.dumps(st["journal"]))
		Emit("expect", label=label, ok=ok, journal=entries)
		return
	if k == "combat":
		Emit("combat_expect", spec=st["combat"], label=st.get("label") or ("combat " + json.dumps(st["combat"])))
		return
	if k == "log":
		Emit("log_expect", pat=st["log"], label=st.get("label") or ("log " + st["log"]))
		return
	if k == "no_log":  # the regex must not match anywhere in run.log (checked once the run ends)
		Emit("log_expect", pat=st["no_log"], absent=True, label=st.get("label") or ("no log " + st["no_log"]))
		return
	if k == "shot":
		Emit("shot", name=st["shot"])
		S["wait_until"] = now + 0.8
		return
	if k == "shot_pixels":  # expect: how many pixels of an earlier shot are near a colour (harness.py counts)
		from GUIDefines import SV_WIDTH
		Emit("shot_pixels", a=st["shot_pixels"], rgb=st["rgb"], tol=st.get("tol", 8), rect=st.get("rect"),
		     min=st.get("min"), max=st.get("max"), w=GemRB.GetSystemVariable(SV_WIDTH),
		     label=st.get("label") or "shot %s: pixels near %s" % (st["shot_pixels"], st["rgb"]))
		return
	if k == "wait":
		S["wait_until"] = now + st["wait"] / 1000.0
		return
	if k == "to_menu":
		# quit to the start menu as GUISAVE's quit does; Start.py then runs the scenario's return_steps
		# (StartMenu), and entering a game again continues with the step after this one (Start)
		QuittingToMenu()
		GemRB.QuitGame()
		GemRB.SetNextScript("Start")
		return
	if k == "press":
		# press a button of an in-game window (e.g. ["DSPAUSE", "Save game"]), as the menu step does; a
		# press that quits to the start menu (the pause menu's Main menu) acts as a "to_menu" step
		err = Press(st["press"], st.get("mouse", S["sc"].get("press_mouse", True)), st.get("right", False), st.get("double", False))
		if err:
			Emit("fail", step=S["step"], msg="press %s: %s" % (st["press"], err))
			Finish("press failed")
			return
		S["press_wait"] = (S.get("sentinel", 0) + 1, st["press"][0], now + 15, st.get("time", 1000))
		return
	if k == "continue_shown":
		# expect: the continue/end button is drawn (not covered by the dialog panel). Two shots, with the
		# button and with it hidden, must differ inside the button's frame; the driver compares them.
		import GUIWORLD
		from GUIDefines import SV_WIDTH
		cw = GUIWORLD.ContinueWindow
		btn = cw.GetControl(0) if cw else None
		if not btn:
			Emit("fail", step=S["step"], msg="continue_shown: no continue window")
			return
		ph = S.get("cs_phase", 0)
		name = st["continue_shown"]
		if ph == 0:
			Emit("shot", name=name)
		elif ph == 1:   # move the window off screen (Button.SetVisible(False) leaves the old picture drawn)
			S["cs_pos"] = cw.GetFrame()
			cw.SetPos(-4000, -4000)
		elif ph == 2:
			Emit("shot", name=name + "_hidden")
		else:
			f, b = S.pop("cs_pos"), btn.GetFrame()
			cw.SetPos(f["x"], f["y"])
			Emit("shots_differ", a=name, b=name + "_hidden", w=GemRB.GetSystemVariable(SV_WIDTH),
			     rect=[f["x"] + b["x"], f["y"] + b["y"], b["w"], b["h"]],
			     label=st.get("label", "continue/end button is visible"))
			S.pop("cs_phase", None)
			return
		S["cs_phase"] = ph + 1
		S["step"] -= 1   # come back for the next phase
		S["wait_until"] = now + 0.8
		return
	if k == "until":
		why = RectProblem([st["until"]] if isinstance(st["until"], str) else st["until"])
		if why:
			Emit("fail", step=S["step"], msg="until: " + why)
			return
		S.pop("until_probe", None)
		S["until_wait"] = True
		S["deadline"] = now + st.get("timeout", 10000) / 1000.0
		return
	Emit("fail", step=S["step"], msg="unknown step " + k)


# ---------------------------------------------------------------- option-box label sweep
# Scenarios menu_label_fit / ds2_menu_label_fit (task ds-menu-option-text-fit): open every view of the start
# menu, character creation (each race of each sex, every class row selected, the later steps of a draft per
# race) and the pause menu, and collect each button label that would not fit on one line (DSTextFit.Misfits),
# whose centre is off its plank's centre (DSTextFit.Offcentre), or whose list row is not gold exactly when
# selected.
LABEL_SWEEP = {"bad": [], "offcentre": [], "colour": [], "views": 0}
# windows whose buttons are not BTNHOR: the start menu's stones and the options panel's nine-sliced
# DSDLGBTN stones are symmetric, so their labels are measured and centred on the whole control
WHOLE_FACE = ("WIN_START", "DSOPTS")


def _ButtonFace():
	"""Check all frames of the built game's BTNHOR against the layout assumption."""
	import struct, DSTextFit
	gui = os.path.abspath(os.path.join(_here, "..", ".."))
	game = "ds2" if os.path.basename(gui).endswith("-ds2") else "ds1"
	with open(os.path.join(gui, "..", game, "override", "btnhor.bam"), "rb") as art:
		data = art.read()
	assert data[:8] == b"BAM V1  "
	count, offset = struct.unpack_from("<H2xI", data, 8)
	widths = {struct.unpack_from("<H", data, offset + 12 * i)[0] for i in range(count)}
	assert widths == {DSTextFit.BTNHOR_FACE[1]}, widths
	return (0, widths.pop())


def _LabelCheck(alias, where):
	"""Every text button of these windows is BTNHOR, measured on its plank, but WHOLE_FACE's stones."""
	import DSTextFit
	win = GemRB.GetView(alias)
	assert win, "no window %s (%s)" % (alias, where)
	if not LABEL_SWEEP["views"]:
		LABEL_SWEEP["face"] = _ButtonFace()
	face = None if alias in WHOLE_FACE else LABEL_SWEEP["face"]
	for m in DSTextFit.Misfits(win, face=face):
		LABEL_SWEEP["bad"].append((where,) + m)
	for m in DSTextFit.Offcentre(win, face=face):
		LABEL_SWEEP["offcentre"].append((where,) + m)
	LABEL_SWEEP["views"] += 1


def _RowColours(where):
	"""Each shown list row gold exactly when its item is selected (DSTextFit.SetLabel's colour)."""
	import DSTextFit, DSCharGenScreens as Sc
	win, items = Sc.L["win"], Sc.L["items"]
	top = GemRB.GetVar(Sc.SCROLL_VAR) or 0
	for r in range(Sc.LIST_ROWS):
		if top + r >= len(items):
			break
		rec = DSTextFit.Placed(win.GetControl(10 + r))
		want = DSTextFit.GOLD if items[top + r]["selected"] else DSTextFit.WHITE
		if not rec or rec["color"] != want:
			LABEL_SWEEP["colour"].append((where, items[top + r]["label"], rec and rec["color"]))


def _LabelPages(where, var, rows, n, redraw, alias):
	for top in range(0, max(1, n), rows):
		GemRB.SetVar(var, min(top, max(0, n - rows)))
		redraw()
		_LabelCheck(alias, where)


def LabelSweepStart():
	import Start
	Start.ShowMenu()
	_LabelCheck("WIN_START", "start menu")
	Start.ShowOptions()
	_LabelCheck("WIN_START", "start options")
	Start.ShowParties()
	_LabelCheck("WIN_START", "start parties")
	Start.ShowMenu()


def _LabelListRows(where):
	"""Every row of the open list picker selected in turn, its page shown."""
	import DSCharGenScreens as Sc
	n = len(Sc.L["items"])
	for i in range(n):
		if Sc.L["items"][i]["enabled"]:
			Sc.SelectIndex(i)
		GemRB.SetVar(Sc.SCROLL_VAR, min(i, max(0, n - Sc.LIST_ROWS)))
		Sc.RedrawRows()
		_LabelCheck("WIN_CG_LIST", "%s: %s" % (where, Sc.L["items"][i]["label"]))
		_RowColours("%s: %s" % (where, Sc.L["items"][i]["label"]))


def _LabelLaterSteps(where):
	"""Quick-fill the draft, then every enabled step after Class, each page of its rows."""
	import DSCharGen as CG, DSCharGenScreens as Sc
	CG.HubQuickFillPressed()
	_LabelCheck("WIN_CG_HUB", where + " hub")
	d = CG.S["draft"]
	for key in ("alignment", "abilities", "proficiencies", "thief_skills", "psionics", "portrait_name"):
		if not CG._StepEnabled(d, key):
			continue
		CG.STEP_HANDLERS[key](d, CG._SubscreenDone)
		w = "%s %s" % (where, key)
		if key in ("abilities", "proficiencies", "thief_skills"):
			_LabelPages(w, Sc.ALLOC_SCROLL_VAR, Sc.ALLOC_ROWS, len(Sc.A["items"]), Sc.RedrawAllocRows, "WIN_CG_ALLOC")
			Sc.AllocBackPressed()
		elif key == "portrait_name":
			for skey, _ in Sc.PORTRAIT_SERIES:
				Sc.SetPortraitSeries(skey)
				_LabelCheck("WIN_CG_PORTRAIT", w)
			Sc.PortraitBackPressed()
		else:
			if key == "psionics":
				for disc, _ in Sc.PSI_FILTERS:
					Sc.SetPsionicDiscipline(disc)
					_LabelPages(w, Sc.SCROLL_VAR, Sc.LIST_ROWS, len(Sc.L["items"]), Sc.RedrawRows, "WIN_CG_LIST")
			else:
				_LabelListRows(w)
			Sc.BackPressed()


def LabelSweepChargen():
	import Start, DSCharGen as CG, DSCharGenScreens as Sc
	Start.ShowParties()
	Start.OpenCustomParty()
	_LabelCheck("WIN_CG_PARTY", "party")
	CG.OpenHub(0)
	_LabelCheck("WIN_CG_HUB", "hub")
	done = CG._SubscreenDone
	for sex in ("M", "F"):
		CG.STEP_HANDLERS["gender_race"](CG.S["draft"], done)
		Sc.SetGender(sex)
		races = [it["data"]["row"] for it in Sc.L["items"] if it["enabled"]]
		Sc.BackPressed()
		for race in races:
			CG.STEP_HANDLERS["gender_race"](CG.S["draft"], done)
			Sc.SetGender(sex)
			rows = [it["data"]["row"] for it in Sc.L["items"]]
			Sc.SelectIndex(rows.index(race))
			_LabelListRows("gender/race %s" % sex)
			Sc.SelectIndex(rows.index(race))
			Sc.DonePressed()
			CG.STEP_HANDLERS["class"](CG.S["draft"], done)
			longest = None
			for tab in ("single", "multi"):
				Sc.SetClassTab(tab)
				if Sc.L["cls_tab"] != tab:
					continue
				_LabelListRows("class %s %s %s" % (sex, race, tab))
				for i, it in enumerate(Sc.L["items"]):
					if not longest or len(it["label"]) > len(longest[1]):
						longest = (tab, it["label"], i)
			Sc.SetClassTab(longest[0])
			Sc.SelectIndex(longest[2])
			Sc.DonePressed()
			_LabelLaterSteps("%s %s %s" % (sex, race, longest[1]))
	return LABEL_SWEEP


def LabelSweepPause():
	import DSPauseMenu, DSOptionsPanel
	DSPauseMenu.Open()
	_LabelCheck("DSPAUSE", "pause menu")
	DSPauseMenu.ShowQuit()
	_LabelCheck("DSPAUSE", "pause quit")
	DSPauseMenu.ShowMain()
	DSPauseMenu.ShowOptions()
	_LabelCheck("DSOPTS", "options panel")
	DSOptionsPanel.Close()
	DSPauseMenu.OpenSaveName()
	_LabelCheck("DSSAVENAME", "save name")
	DSPauseMenu.CloseSaveName()
	DSPauseMenu.Close()


def LabelSweepResult():
	"""Asserts nothing misfit; prints what was checked and every label DSTextFit had to shorten."""
	import DSTextFit
	print("[DSHarness] label sweep: %d views, shortened %s" % (LABEL_SWEEP["views"], sorted(DSTextFit.SHORTENED.items())))
	assert not LABEL_SWEEP["bad"], "labels that do not fit: %s" % LABEL_SWEEP["bad"][:20]
	assert not LABEL_SWEEP["offcentre"], "labels off their plank's centre: %s" % LABEL_SWEEP["offcentre"][:20]
	assert not LABEL_SWEEP["colour"], "list rows not gold exactly when selected: %s" % LABEL_SWEEP["colour"][:20]
	assert LABEL_SWEEP["views"] > 100, "only %d views checked" % LABEL_SWEEP["views"]
