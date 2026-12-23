# Dark Sun port: the options panel (task options-menu-ds-panel), opened by the Esc menu's Options.
#
# DS1's options panel in the port's stone: dsopts.chu window 0 (tools/optionsui.py; background DSOPTWIN,
# Stage A). One row per setting, a name on the left and its value button on the right; the caption strip
# under the rows takes the hints. Rows without a setting stay hidden. Rows (DSOptions, stored in the cfg):
#   row 0  Display mode: FULL | WINDOW   (switches at once)
#   row 1  Interface scale: <height>     (the logical height, applies at the next start)
#   row 2  Difficulty: STORY | EASY | BALANCED | HARD | HIDEOUS  (applies at once; difficulty-settings, -story-mode)
#   row 3  Sound volume: 0-100           (Volume SFX, steps of 25, applies at once; options-sound-volume-rows)
#   row 4  Music volume: 0-100           (Volume Music, likewise)
#   row 5  Group infravision: ON | OFF   (Infravision, applies at once; options-group-infravision)
#   row 6  Keys: LIST                    (the list of keys, DSHotkeys.ShowList; task ui-hotkeys)
# Back (or Esc) closes the panel and returns to the Esc menu's main view.
import GemRB
from GUIDefines import *

TITLE_ID, CAPTION_ID = 0x10000000, 0x10000001
NAME_ID = 0x10000010              # + row
ROWS = 7                         # optionsui.ROWS
BACK_ID = 20                      # optionsui.BACK_ID
MODE_ROW, SCALE_ROW, DIFF_ROW, SFX_ROW, MUSIC_ROW, INFRA_ROW = 0, 1, 2, 3, 4, 5
KEYS_ROW = ROWS - 1               # the list of keys (DSHotkeys.ShowList, task ui-hotkeys)
_state = {"win": None, "on_close": None}


def IsOpen():
	return _state["win"] is not None


def Open(on_close=None):
	"""Open the panel modal; `on_close` runs after Back closes it."""
	if _state["win"]:
		return
	win = GemRB.LoadWindow(0, "DSOPTS", WINDOW_CENTER)
	# no AddAlias("DSOPTS"): LoadWindow already registers the window as ("DSOPTS", 0), and AddAlias of a
	# taken group/id fails ("ref cannot be null"); GemRB.GetView("DSOPTS") finds it
	_state["win"], _state["on_close"] = win, on_close
	win.GetControl(TITLE_ID).SetText("OPTIONS")
	rows = {MODE_ROW: ("Display mode", ToggleFullScreen), SCALE_ROW: ("Interface scale", NextScale),
	        DIFF_ROW: ("Difficulty", NextDifficulty), SFX_ROW: ("Sound volume", NextSoundVolume),
	        MUSIC_ROW: ("Music volume", NextMusicVolume),
	        INFRA_ROW: ("Group infravision", ToggleInfravision), KEYS_ROW:("Keys", ShowKeys)}
	for i in range(ROWS):
		name, fn = rows.get(i, (None, None))
		win.GetControl(NAME_ID + i).SetVisible(name is not None)
		btn = win.GetControl(i)
		btn.SetVisible(name is not None)
		if name:
			win.GetControl(NAME_ID + i).SetText(name)
			btn.OnPress(fn)
	win.GetControl(KEYS_ROW).SetText("LIST")
	back = win.GetControl(BACK_ID)
	back.SetText("BACK")
	back.OnPress(lambda: Close())
	back.MakeEscape(True)
	Update()
	win.ShowModal(MODAL_SHADOW_NONE)
	win.Focus()
	print("[DSOptionsPanel] open")


def Update(caption=None):
	"""Show the display rows' values and the caption (a hint, or what applies at the next start)."""
	import DSOptions
	win = _state["win"]
	if not win:
		return
	h = DSOptions.StoredHeight()
	win.GetControl(MODE_ROW).SetText("FULL" if DSOptions.IsFullScreen() else "WINDOW")
	win.GetControl(SCALE_ROW).SetText(str(h))
	win.GetControl(DIFF_ROW).SetText(DSOptions.DifficultyName().upper())
	win.GetControl(SFX_ROW).SetText(str(DSOptions.Volume("Volume SFX")))
	win.GetControl(MUSIC_ROW).SetText(str(DSOptions.Volume("Volume Music")))
	win.GetControl(INFRA_ROW).SetText("ON" if DSOptions.GroupInfravision() else "OFF")
	if caption is None:
		caption = "Smaller scale, bigger interface"
		if h != GemRB.GetSystemVariable(SV_HEIGHT):
			caption = "Scale %d at next start" % h
	win.GetControl(CAPTION_ID).SetText(caption)


def ShowKeys():
	import DSHotkeys
	DSHotkeys.ShowList()


def ToggleFullScreen():
	import DSOptions
	ok = DSOptions.SetFullScreen(not DSOptions.IsFullScreen())
	Update(None if ok else "Cannot store settings")


def NextScale():
	import DSOptions
	ok = DSOptions.NextHeight() is not None
	Update(None if ok else "Cannot store settings")


def NextDifficulty():
	"""Next difficulty level: applies at once, stored in the cfg (DSOptions.NextDifficulty)."""
	import DSOptions
	ok = DSOptions.NextDifficulty()
	Update("Difficulty: %s" % DSOptions.DifficultyName() if ok else "Cannot store settings")


def _NextVolume(var, label):
	import DSOptions
	ok = DSOptions.NextVolume(var)
	Update("%s: %d" % (label, DSOptions.Volume(var)) if ok else "Cannot store settings")


def NextSoundVolume():
	_NextVolume("Volume SFX", "Sound volume")


def NextMusicVolume():
	_NextVolume("Volume Music", "Music volume")


def ToggleInfravision():
	"""Group infravision on or off: applies at once, stored in the cfg (DSOptions.SetGroupInfravision)."""
	import DSOptions
	on = not DSOptions.GroupInfravision()
	ok = DSOptions.SetGroupInfravision(on)
	hint = "Night vision if anyone has it" if on else "Night vision if all selected have it"
	Update(hint if ok else "Cannot store settings")


def Close():
	win = _state["win"]
	if not win:
		return
	on_close = _state["on_close"]
	_state["win"] = _state["on_close"] = None
	win.Close()
	print("[DSOptionsPanel] closed")
	if on_close:
		on_close()
