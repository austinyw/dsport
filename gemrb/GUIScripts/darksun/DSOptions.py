# Dark Sun port: the display options (task options-menu-display), shown by DSPauseMenu's Options view.
#
# GemRB 0.9.5 reads the logical Width/Height and Fullscreen only from the cfg it was started with
# (-c <cfg>): Width/Height cannot change while it runs, and cfg Fullscreen=1 forces fullscreen at start
# whatever the gem-*.ini "Full Screen" variable says (Interface::Init), so GemRB.SaveConfig cannot store
# "windowed". These settings are therefore written into that cfg: fullscreen applies at once
# (GemRB.SetFullScreen) and is stored, the interface scale (the logical height, width = height x the
# desktop's aspect as tools/resolution.py picks it) is stored and applies at the next start.
# The cfg: the harness run's harness.cfg, else build/darksun-<game>.cfg beside the game folder
# (tools/paths.py Layout.cfg). GemRB has no fullscreen getter and Ctrl+F flips the "Full Screen" variable
# from whatever it holds, so Sync() sets that variable from the cfg once at start (Start.OnLoad).
import os
import re

import GemRB
from GUIDefines import SV_WIDTH, SV_HEIGHT, SV_GAMEPATH, SELECT_QUIET

HEIGHTS = (720, 768, 900, 1080, 1440)   # the choices, capped at the desktop height
MIN_W, MAX_W = 1024, 5120               # tools/resolution.py
_synced = [False]


def CfgPath():
	"""The cfg GemRB was started with, or None when it cannot be found."""
	if GemRB.GetVar("DSHarness"):
		import DSHarness
		p = os.path.join(DSHarness.DIR, "harness.cfg")
	else:
		game = os.path.normpath(GemRB.GetSystemVariable(SV_GAMEPATH))
		p = os.path.join(os.path.dirname(game), "darksun-%s.cfg" % os.path.basename(game))
	return p if os.path.isfile(p) else None


def ReadCfg(path=None):
	"""{lower-case key: value} of the cfg (empty when there is none)."""
	path = path or CfgPath()
	vals = {}
	if path:
		for line in open(path, encoding="utf-8", errors="replace").read().splitlines():
			m = re.match(r"\s*([^#=\s][^=]*?)\s*=\s*(.*?)\s*$", line)
			if m:
				vals[m.group(1).lower()] = m.group(2)
	return vals


def WriteCfg(changes, path=None):
	"""Set the keys in `changes` ({key: value}) in the cfg, keeping every other line. False if no cfg."""
	path = path or CfgPath()
	if not path:
		return False
	lines = open(path, encoding="utf-8", errors="replace").read().splitlines()
	left = dict(changes)
	out = []
	for line in lines:
		m = re.match(r"\s*([^#=\s][^=]*?)\s*=", line)
		key = next((k for k in left if m and m.group(1).lower() == k.lower()), None)
		if key is not None:
			out.append("%s=%s" % (key, left.pop(key)))
		else:
			out.append(line)
	out += ["%s=%s" % kv for kv in left.items()]
	with open(path, "w", encoding="utf-8") as f:
		f.write("\n".join(out) + "\n")
	print("[DSOptions] %s: %s" % (path, ", ".join("%s=%s" % kv for kv in changes.items())))
	return True


def _int(v, default=0):
	try:
		return int(v)
	except (TypeError, ValueError):
		return default


def Sync():
	"""Once per run: the "Full Screen" variable from the cfg's Fullscreen (the state GemRB started in)."""
	if _synced[0]:
		return
	_synced[0] = True
	GemRB.SetVar("Full Screen", 1 if _int(ReadCfg().get("fullscreen")) else 0)


def IsFullScreen():
	Sync()
	return bool(GemRB.GetVar("Full Screen"))


def SetFullScreen(on):
	"""Switch now and store it in the cfg. Returns whether it was stored."""
	Sync()
	on = 1 if on else 0
	GemRB.SetFullScreen(on)
	GemRB.SetVar("Full Screen", on)
	return WriteCfg({"Fullscreen": on})


# Difficulty (task difficulty-settings): the DS levels on GemRB's options slider ("Difficulty Level" 0-4,
# difflvls.2da column = slider + 1; tools/difficulty.py LEVELS: slider 0 is Story, 1 Easy).
# GemRB.SetVar applies it at once (it calls UpdateActorConfig, which re-reads the slider). It is stored in
# the cfg, not by GemRB.SaveConfig: that writes gem-darksun.ini into the game folder, which every harness
# run shares and which would shadow the build's darksun.ini from then on; a cfg key has priority over the
# game ini at start (Interface::InitializeVarsWithINI skips variables the cfg already set).
DIFFICULTIES = (("Story", 0), ("Easy", 1), ("Balanced", 2), ("Hard", 3), ("Hideous", 4))

# The sound each level plays on a change (task difficulty-voice-cues), as the originals do: DSUN.EXE plays
# BVOC <table[level]> (Easy..Hideous) from its options panel when sound effects are on. The tables are DGROUP
# words right after the EASY/BALANCED/HARD/HIDEOUS name pointers: DS1 0x2341 (read at file 0x7f870),
# DS2 0x26C9 (file 0x8b6bc). The build writes BVOC n as D1S<nnn> / D2S<nnn> (music.sound_effects); each
# game is its own install, so the first prefix present picks the game. Story (no original level) plays Easy's.
DIFFICULTY_SOUNDS = (("D2S", (205, 143, 231, 24)), ("D1S", (79, 76, 75, 9)))


def DifficultySound(index):
	"""-> the sound resref of DIFFICULTIES row index for this game, or None without the BVOC sounds."""
	from ie_restype import RES_WAV
	for prefix, ids in DIFFICULTY_SOUNDS:
		ref = "%s%03d" % (prefix, ids[max(DIFFICULTIES[index][1] - 1, 0)])
		if GemRB.HasResource(ref, RES_WAV, 1):
			return ref
	return None


def DifficultyIndex():
	"""The DIFFICULTIES row of the current slider."""
	slider = _int(GemRB.GetVar("Difficulty Level"), 2)
	return max(i for i, (_, s) in enumerate(DIFFICULTIES) if s <= max(slider, 0))


def DifficultyName():
	return DIFFICULTIES[DifficultyIndex()][0]


def NextDifficulty():
	"""Switch to the next level (wrapping) now and store it. Returns whether it was stored."""
	index = (DifficultyIndex() + 1) % len(DIFFICULTIES)
	name, slider = DIFFICULTIES[index]
	GemRB.SetVar("Difficulty Level", slider)
	sound = DifficultySound(index)
	if sound:
		GemRB.PlaySound(sound)
	print("[DSOptions] difficulty %s (slider %d, sound %s)" % (name, slider, sound))
	return WriteCfg({"Difficulty Level": slider})


# Volumes (task options-sound-volume-rows): GemRB's "Volume SFX" and "Volume Music" (0-100), stepped
# 0/25/50/75/100 and stored in the cfg like the difficulty (a cfg key wins over the game ini at start).
# SFX applies at once (AudioSettings reads "Volume SFX" for every sound it plays); the playing music
# needs GemRB.UpdateVolume(1) (GEM_SND_VOL_MUSIC), as GUIOPT's music slider does.
# DS1 has one sound control, so the Sound row also sets "Volume Ambients" and "Volume Voices" (task
# options-sound-row-ambients); the playing ambients need GemRB.UpdateVolume(2) (GEM_SND_VOL_AMBIENTS).
VOLUMES = (0, 25, 50, 75, 100)
VOLUME_VARS = ("Volume SFX", "Volume Music")
SOUND_LINKED = ("Volume Ambients", "Volume Voices")


def Volume(var):
	return _int(GemRB.GetVar(var), 100)


def NextVolume(var):
	"""Step `var` to the next of VOLUMES (wrapping; a value between steps goes up to the next), apply and
	store it. Returns whether it was stored."""
	cur = Volume(var)
	vol = next((v for v in VOLUMES if v > cur), VOLUMES[0])
	names = (var,) + (SOUND_LINKED if var == "Volume SFX" else ())
	for name in names:
		GemRB.SetVar(name, vol)
	if var == "Volume Music":
		GemRB.UpdateVolume(1)
	elif var == "Volume SFX":
		GemRB.UpdateVolume(2)
	print("[DSOptions] %s %d" % ("/".join(names), vol))
	return WriteCfg({name: vol for name in names})


# Group infravision (task options-group-infravision): GemRB's "Infravision" variable, BG2's option. Outdoors at
# night warm-blooded actors are drawn red while the party has infravision: 0 (the port's default, set in
# darksun.ini; GemRB's defaults.ini says 1) = every selected character has it (racefeat.2da or STATE_INFRA),
# 1 = any living party member in the area does. Stored in the cfg like the difficulty; GemRB loads the cfg's
# keys into its variables at every start.
def GroupInfravision():
	return bool(_int(GemRB.GetVar("Infravision")))


def _RefreshInfravision():
	"""Make GemRB work out the party's infravision again (Game::Infravision). It does so only when the
	selection, the area or a state changes, so flip one character's selection and back. An unselected one
	first: that keeps the order of the selected ones."""
	pcs = range(1, GemRB.GetPartySize() + 1)
	for pc in sorted(pcs, key=lambda i: (bool(GemRB.GameIsPCSelected(i)), -i)):
		was = bool(GemRB.GameIsPCSelected(pc))
		GemRB.GameSelectPC(pc, not was, SELECT_QUIET)
		if bool(GemRB.GameIsPCSelected(pc)) != was:   # a dead one cannot be selected: try the next
			GemRB.GameSelectPC(pc, was, SELECT_QUIET)
			return


def SetGroupInfravision(on):
	"""Switch now and store it in the cfg. Returns whether it was stored."""
	on = 1 if on else 0
	GemRB.SetVar("Infravision", on)
	_RefreshInfravision()
	print("[DSOptions] group infravision %d" % on)
	return WriteCfg({"Infravision": on})


def DesktopSize():
	"""The primary desktop (w, h) in physical pixels, or None (as tools/resolution.py desktop_size, but
	by GetDeviceCaps DESKTOPHORZRES/DESKTOPVERTRES: SetProcessDPIAware would change GemRB's own window)."""
	try:
		import ctypes
		u, g = ctypes.windll.user32, ctypes.windll.gdi32
		dc = u.GetDC(None)
		try:
			w, h = g.GetDeviceCaps(dc, 118), g.GetDeviceCaps(dc, 117)
		finally:
			u.ReleaseDC(None, dc)
		return (w, h) if w > 0 and h > 0 else None
	except Exception:   # no ctypes or not Windows
		return None


def _Aspect():
	d = DesktopSize()
	if d:
		return d[0] / d[1]
	return GemRB.GetSystemVariable(SV_WIDTH) / GemRB.GetSystemVariable(SV_HEIGHT)


def Heights():
	"""The interface scale choices: HEIGHTS up to the desktop height, plus the stored height."""
	d = DesktopSize()
	hs = [h for h in HEIGHTS if not d or h <= d[1]] or [min(HEIGHTS)]
	cur = StoredHeight()
	if cur and cur not in hs:
		hs = sorted(hs + [cur])
	return hs


def StoredHeight():
	"""The height the next start uses (the cfg's), else the running one."""
	return _int(ReadCfg().get("height")) or GemRB.GetSystemVariable(SV_HEIGHT)


def WidthFor(h):
	w = int(round(h * _Aspect() / 2)) * 2
	return max(MIN_W, min(MAX_W, w))


def SetHeight(h):
	"""Store Height h (Width at the desktop aspect) for the next start. Returns whether it was stored."""
	return WriteCfg({"Width": WidthFor(h), "Height": h})


def NextHeight():
	"""Store the next height of Heights() (wrapping) and return it, or None when it cannot be stored."""
	hs = Heights()
	cur = StoredHeight()
	h = hs[(hs.index(cur) + 1) % len(hs)] if cur in hs else hs[0]
	return h if SetHeight(h) else None
