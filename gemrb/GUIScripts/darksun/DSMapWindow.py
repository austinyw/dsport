# Dark Sun port: the area map window in a DS stone frame (task ui-map-window, UI mix mockup A).
#
# The demo's GUIMA opens GUIMAP window 0 (800x600): a title label (0), a WMAP toggle (1), the map
# (control 4, replaced by an IE_GUI_MAP, 672x582) and a Close button (3), in the demo's grey art. This
# module lays the same window out again in DS1's stone panel (DSUIMix.Frame): the title on top, the map
# under it at its full 672x582 (areasrc.fit_minimap writes every minimap to fit exactly that size, so
# the control keeps it) and a Close button in the dialog window's stone button art (DSDLGBTN,
# dialogui.py) below. The window is 712 px tall so it fits a 720 px screen, and is centred on the play
# area left of the portrait column. The party markers and map notes are the engine's own (MapControl).
# Dark Sun has no world map, so the WMAP toggle is hidden. In DS1 click to walk within this area.
#
# A window is a ScrollView: shrinking it below the union of its controls' frames scrolls its content
# by the shrink (ScrollView::ContentView::SizeChanged), which drew every control ~54 px left of its
# frame. So the controls are laid out first, then the window is resized and scrolled back to 0,0.
#
# GUIMA.OpenMapWindow and ToggleMapWindow are CreateTopWinLoader closures bound to GUIMA.InitMapWindow at
# import, so they are built again here around our InitMapWindow. The menu column's map button (DSMENU 0)
# and M look ToggleMapWindow up at press time; the demo's MSGWIN map button is hidden (ui-log-demo-buttons).
import GemRB
import GUICommonWindows
import GUIMA
import DSUIMix
from GUIDefines import *
from ie_restype import RES_BAM
from ie_stats import IE_STATE_ID, STATE_DEAD, STATE_HELPLESS, STATE_PANIC, STATE_PETRIFIED

MAP_W, MAP_H = 672, 582          # areasrc.fit_minimap's target: GUIMAP control 4
PAD = 4                          # inside the rim
TITLE_H = 24
BTN_BAM, BTN_W, BTN_H = "DSDLGBTN", 196, 44   # dialogui.CONT_BAM / CONT_BTN
GAP = 6
RIM = DSUIMix.RIM
WIN_W = 2 * (RIM + PAD) + MAP_W                                     # 728
WIN_H = RIM + PAD + TITLE_H + MAP_H + GAP + BTN_H + PAD + RIM       # 712: fits 720 px screens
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
	win.SetFrame(DSUIMix.Above(WIN_W, WIN_H))
	ok = DSUIMix.Frame(win)
	win.ScrollTo(0, 0)
	print("[DSMapWindow] area map %dx%d in a %dx%d DS frame" % (MAP_W, MAP_H, WIN_W, WIN_H))
	return ok


def WalkHere():
	area = GemRB.GetCurrentArea().upper()
	table = GemRB.LoadTable("s_" + area, True, True)
	if not table or table.GetRowIndex("MAPSIZE") < 0:
		return
	w, h = map(int, table.GetValue("MAPSIZE", "VALUE", GTV_STR).split("."))
	x, y = GemRB.GetVar("MapControlX"), GemRB.GetVar("MapControlY")
	if not (0 <= x < w and 0 <= y < h):
		return
	GUIMA.CloseMapWindow()
	for pc in range(1, GemRB.GetPartySize() + 1):
		if GemRB.GetPlayerStat(pc, IE_STATE_ID) & (STATE_DEAD | STATE_HELPLESS | STATE_PANIC | STATE_PETRIFIED):
			continue
		if GemRB.EvaluateString('AreaCheckObject("%s",Player%d)' % (area, pc), True):
			GemRB.ClearActions(pc)
			GemRB.ExecuteString("MoveToPoint([%d.%d])" % (x, y), pc)


def InitMapWindow(win, WorldMap=False):
	_orig_init(win, False)   # Dark Sun has no world map: always the area map
	Layout(win)
	if GemRB.GetCurrentArea().upper().startswith("D1"):
		# REVEAL publishes the actual click in area pixels. Only a separate
		# RevealArea call would uncover fog. Leave exit handling to the walk.
		GUIMA.AreaMapControl.SetVarAssoc("DSMapMode", IE_GUI_MAP_REVEAL_MAP)
		GUIMA.AreaMapControl.OnPress(WalkHere)
		win.GetControl(0).SetText("Area Map - Click to walk")


def Install():
	"""Called by DSUIMix.Install (Game.EnterGame)."""
	GUIMA.InitMapWindow = InitMapWindow
	GUIMA.ToggleMapWindow = GUICommonWindows.CreateTopWinLoader(0, "GUIMAP", GUICommonWindows.ToggleWindow,
	                                                            InitMapWindow)
	GUIMA.OpenMapWindow = GUICommonWindows.CreateTopWinLoader(0, "GUIMAP", GUICommonWindows.OpenWindowOnce,
	                                                          InitMapWindow)
