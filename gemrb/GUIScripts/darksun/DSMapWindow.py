# Dark Sun port: the area map window in a DS stone frame (task ui-map-window, UI mix mockup A).
#
# The demo's GUIMA opens GUIMAP window 0 (800x600): a title label (0), a WMAP toggle (1), the map
# (control 4, replaced by an IE_GUI_MAP, 672x582) and a Close button (3), in the demo's grey art. This
# module lays the same window out again in DS1's stone panel (DSUIMix.Frame): the title on top, the map
# under it at its full 672x582 (areasrc.fit_minimap writes every minimap to fit exactly that size, so
# the control keeps it) and a Close button in the dialog window's stone button art (DSDLGBTN,
# dialogui.py) below. The window is 712 px tall so it fits a 720 px screen, and is centred on the play
# area left of the portrait column. The party markers and map notes are the engine's own (MapControl).
# Dark Sun has no world map, so the WMAP toggle is hidden. Travel to a known exit is not offered:
# GemRB's area map control has no travel (a double click closes the map, as in the demo).
#
# A window is a ScrollView: shrinking it below the union of its controls' frames scrolls its content
# by the shrink (ScrollView::ContentView::SizeChanged), which drew every control ~54 px left of its
# frame. So the controls are laid out first, then the window is resized and scrolled back to 0,0.
#
# GUIMA.OpenMapWindow and ToggleMapWindow are CreateTopWinLoader closures bound to GUIMA.InitMapWindow at
# import, so they are built again here around our InitMapWindow, and the message window's map button
# (MSGWIN control 3, bound in MessageWindow.OnLoad before Install runs) is pointed at the new loader.
import GemRB
import GUICommonWindows
import GUIMA
import DSUIMix
from GUIDefines import *
from ie_restype import RES_BAM

MAP_W, MAP_H = 672, 582          # areasrc.fit_minimap's target: GUIMAP control 4
PAD = 4                          # inside the rim
TITLE_H = 24
BTN_BAM, BTN_W, BTN_H = "DSDLGBTN", 196, 44   # dialogui.CONT_BAM / CONT_BTN
GAP = 6
RIM = DSUIMix.RIM
WIN_W = 2 * (RIM + PAD) + MAP_W                                     # 728
WIN_H = RIM + PAD + TITLE_H + MAP_H + GAP + BTN_H + PAD + RIM       # 712: fits 720 px screens
COL_W = 150                      # DSPortraitColumn.COL_W: the map is centred left of the column
YELLOW = {'r': 231, 'g': 235, 'b': 24}     # DS header colour (DSDialogUI.YELLOW)

_orig_init = GUIMA.InitMapWindow


def Layout(win):
	"""Lay `win` (GUIMAP 0, after GUIMA's init) out in the DS frame."""
	x0, y = RIM + PAD, RIM + PAD
	label = win.GetControl(0)
	if label:
		label.SetFrame({'x': x0, 'y': y, 'w': MAP_W, 'h': TITLE_H})
		label.SetText("Area Map")
		label.SetColor(YELLOW)
	for cid in (1, 2):   # the WMAP toggle and the world map's placeholder (no world map in Dark Sun)
		wmap = win.GetControl(cid)
		if not wmap:
			continue
		wmap.SetFrame({'x': x0, 'y': y, 'w': 1, 'h': 1})   # inside the window: hidden views count too
		if hasattr(wmap, 'SetText'):
			wmap.SetText("")
		wmap.SetVisible(False)
		wmap.SetDisabled(True)
	y += TITLE_H
	if GUIMA.AreaMapControl:
		GUIMA.AreaMapControl.SetFrame({'x': x0, 'y': y, 'w': MAP_W, 'h': MAP_H})
	y += MAP_H + GAP
	close = win.GetControl(3)
	if close:
		close.SetFrame({'x': (WIN_W - BTN_W) // 2, 'y': y, 'w': BTN_W, 'h': BTN_H})
		if GemRB.HasResource(BTN_BAM, RES_BAM):
			close.SetSprites(BTN_BAM, 0, 0, 1, 0, 2)
		close.SetText("Close")
	sw, sh = GemRB.GetSystemVariable(SV_WIDTH), GemRB.GetSystemVariable(SV_HEIGHT)
	area_w = sw - COL_W if sw - COL_W >= WIN_W else sw
	win.SetFrame({'x': max(0, (area_w - WIN_W) // 2), 'y': max(0, (sh - WIN_H) // 2), 'w': WIN_W, 'h': WIN_H})
	ok = DSUIMix.Frame(win)
	win.ScrollTo(0, 0)
	print("[DSMapWindow] area map %dx%d in a %dx%d DS frame" % (MAP_W, MAP_H, WIN_W, WIN_H))
	return ok


def InitMapWindow(win, WorldMap=False):
	_orig_init(win, False)   # Dark Sun has no world map: always the area map
	Layout(win)


def Install():
	"""Called by DSUIMix.Install (Game.EnterGame)."""
	GUIMA.InitMapWindow = InitMapWindow
	GUIMA.ToggleMapWindow = GUICommonWindows.CreateTopWinLoader(0, "GUIMAP", GUICommonWindows.ToggleWindow,
	                                                            InitMapWindow)
	GUIMA.OpenMapWindow = GUICommonWindows.CreateTopWinLoader(0, "GUIMAP", GUICommonWindows.OpenWindowOnce,
	                                                          InitMapWindow)
	msg = GemRB.GetView("MSGWIN")
	btn = msg.GetControl(3) if msg else None
	if btn:
		btn.OnPress(GUIMA.OpenMapWindow)
