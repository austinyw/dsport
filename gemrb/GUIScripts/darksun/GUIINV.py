# GemRB - Infinity Engine Emulator
# Copyright (C) 2020 The GemRB Project
#
# This program is free software; you can redistribute it and/or
# modify it under the terms of the GNU General Public License
# as published by the Free Software Foundation; either version 2
# of the License, or (at your option) any later version.
#
# This program is distributed in the hope that it will be useful,
# but WITHOUT ANY WARRANTY; without even the implied warranty of
# MERCHANTABILITY or FITNESS FOR A PARTICULAR PURPOSE. See the
# GNU General Public License for more details.
#
# You should have received a copy of the GNU General Public License
# along with this program; if not, write to the Free Software
# Foundation, Inc., 51 Franklin Street, Fifth Floor, Boston, MA 02110-1301, USA.
#


# GUIINV.py - scripts to control inventory windows from GUIINV winpack

###################################################

import GemRB
import GUICommon
import GUICommonWindows
import InventoryCommon
import PaperDoll
from GUIDefines import *
from ie_stats import *
from ie_slots import *
from ie_spells import *
from ie_restype import RES_BAM, RES_PNG, RES_SPL

InventoryWindow = None
PaperDoll.StanceAnim = "G1" # actors.pc_figures writes G1/G2, no demo WK

# ground slots are transposed with one outlier, so map them to something normal
# 68 71 -> 68 69
# 69 72 -> 70 71
# 70 81 -> 72 81
# the original seems to have stored the order in the Cycle field (0-5)
HorizontalSlots = { 68: 68,  69: 70, 70: 72, 71: 69, 72: 71, 81: 81 }

def InitInventoryWindow (Window):
	global InventoryWindow

	Window.AddAlias("WIN_INV")
	InventoryWindow = Window
	# above the console; on a 720 px screen it covers the console's top 36 px, down to the message log, which goes on
	# showing refusals ("Too heavy a load to carry")
	import DSUIMix
	frame = Window.GetFrame()
	Window.SetFrame(DSUIMix.Above(frame['w'], frame['h']))

	#ground items scrollbar
	ScrollBar = Window.GetControl (66)
	ScrollBar.OnChange (RefreshInventoryWindow)

	# Ground Items (6)
	for cid in HorizontalSlots:
		Button = Window.GetControl (cid)
		Button.OnMouseEnter (InventoryCommon.MouseEnterGround)
		Button.OnMouseLeave (InventoryCommon.MouseLeaveGround)
		Button.SetFont ("NUMBER")

	Button = Window.GetControl (81)
	Button.SetTooltip (83)
	Button.SetVarAssoc ("ItemButton", 6 + 81)
	Button.SetFont ("NUMBER")
	Button.SetFlags (IE_GUI_BUTTON_ALIGN_RIGHT | IE_GUI_BUTTON_ALIGN_BOTTOM | IE_GUI_BUTTON_PICTURE, OP_OR)

	#major & minor clothing color
	Button = Window.GetControl (62)
	Button.SetFlags (IE_GUI_BUTTON_PICTURE,OP_OR)
	Button.OnPress (lambda: PaperDoll.SelectPickerColor (IE_MAJOR_COLOR))
	Button.SetTooltip ("Major color")

	Button = Window.GetControl (63)
	Button.SetFlags (IE_GUI_BUTTON_PICTURE,OP_OR)
	Button.OnPress (lambda: PaperDoll.SelectPickerColor (IE_MINOR_COLOR))
	Button.SetTooltip ("Minor color")

	#hair & skin color
	Button = Window.GetControl (82)
	Button.SetFlags (IE_GUI_BUTTON_PICTURE,OP_OR)
	Button.OnPress (lambda: PaperDoll.SelectPickerColor (IE_HAIR_COLOR))
	Button.SetTooltip ("Hair color")

	Button = Window.GetControl (83)
	Button.SetFlags (IE_GUI_BUTTON_PICTURE,OP_OR)
	Button.OnPress (lambda: PaperDoll.SelectPickerColor (IE_SKIN_COLOR))
	Button.SetTooltip ("Skin color")

	# paperdoll
	Button = Window.GetControl (50)
	Button.SetState (IE_GUI_BUTTON_LOCKED)
	Button.SetFlags (IE_GUI_BUTTON_NO_IMAGE | IE_GUI_BUTTON_PICTURE, OP_SET)
	Button.SetAction (InventoryCommon.OnAutoEquip, IE_ACT_DRAG_DROP_DST)

	# portrait
	Button = Window.GetControl (84)
	Button.SetState (IE_GUI_BUTTON_LOCKED)
	Button.SetFlags (IE_GUI_BUTTON_NO_IMAGE | IE_GUI_BUTTON_PICTURE, OP_SET)
	Button.OnPress (GUICommonWindows.CloseTopWindow)
	Button.SetHotKey ('i')

	# eXit
	Button = Window.GetControl (200)
	Button.SetText ("X")
	Button.OnPress (GUICommonWindows.CloseTopWindow)

	# armor class
	Label = Window.GetControl (0x10000038)
	Label.SetTooltip ("Armor class")

	# hp current
	Label = Window.GetControl (0x10000039)
	Label.SetTooltip ("Hitpoints")

	# hp max
	Label = Window.GetControl (0x1000003a)
	Label.SetTooltip ("Max hitpoints")

	# info label, game paused, etc
	# GemRB 0.9.6's InventoryCommon clears MsgSys 1 on every drag; hidden, so messages still go to the log (MsgSys 0)
	Label = Window.GetControl (0x1000003f)
	Label.AddAlias ("MsgSys", 1)
	Label.SetVisible (False)

	CreateLegsSlot (Window)
	SetPaperSheet (Window)

	SlotCount = GemRB.GetSlotType (-1)["Count"]
	for slot in range (SlotCount):
		SlotType = GemRB.GetSlotType (slot+1)
		Button = Window.GetControl (SlotType["ID"])
		if SlotType["ID"] and Button:
			Button.OnMouseEnter (InventoryCommon.MouseEnterSlot)
			Button.OnMouseLeave (InventoryCommon.MouseLeaveSlot)
			Button.SetVarAssoc ("ItemButton", slot+1)
			Button.SetFont ("NUMBER")

	GemRB.SetVar ("TopIndex", 0)

	for i in range (0, 3, 2):
		Button = Window.GetControl (109+i)
		Button.OnPress (ChangeWeaponPressed)
		Button.SetVarAssoc("Equipped", i // 2)
		Button.SetFlags (IE_GUI_BUTTON_RADIOBUTTON, OP_OR)

# DS2 draws the inventory figure on a cream paper sheet (captures 011-015, .okf/reference/ds2-captures.md).
# The build writes DSINVPAP, a paper sheet assembled from the DSPAP pieces the size of the dark square the demo
# window draws round the paper doll (tools/dialogui.py INV_PAPER_FRAME). The paper doll button (control 50,
# 126x160 inside that square) is grown to the square and gets the sheet as its background, drawn under the
# doll animation (still centred). Called after CreateLegsSlot, which places the legs slot by the stock frame.
PAPER_BG = "DSINVPAP"
PAPER_FRAME = {'x': 305, 'y': 71, 'w': 188, 'h': 199}   # dialogui.INV_PAPER_FRAME
PaperSheet = None    # the background set, for the scenarios

def SetPaperSheet (Window):
	global PaperSheet
	if not GemRB.HasResource (PAPER_BG, RES_PNG):
		return
	f = Window.GetFrame ()
	if (f["w"], f["h"]) != (800, 600):     # the demo window the frame was measured on
		return
	Button = Window.GetControl (50)
	Button.SetFrame (PAPER_FRAME)
	Button.SetBackground (PAPER_BG)
	# CreateButton puts the legs slot at the back of the window (View::AddSubviewInFrontOfView with no sibling),
	# so the grown sheet would hide it: move the paper doll to the back instead, behind every other control
	Window.AddSubview (Button)
	PaperSheet = PAPER_BG

LEGS_SLOT_ID = 120 # slottype.2da row 14 (the unused 4th quiver slot), type bit 16 = LEGS (itemtype.2da)

def CreateLegsSlot (Window):
	"""Keep the legs slot at the lower right of the stock frame, clear of tall figures' feet."""
	if Window.GetControl (LEGS_SLOT_ID):
		return
	f = Window.GetControl (25).GetFrame ()       # boots: slot size
	d = Window.GetControl (50).GetFrame ()       # paperdoll
	Button = Window.CreateButton (LEGS_SLOT_ID, d["x"] + d["w"] - f["w"], d["y"] + d["h"] - f["h"] - 6, f["w"], f["h"])
	Button.SetFlags (IE_GUI_BUTTON_PICTURE | IE_GUI_BUTTON_ALIGN_RIGHT | IE_GUI_BUTTON_ALIGN_BOTTOM, OP_OR)
	Button.SetTooltip ("Legs")

def ChangeWeaponPressed ():
	pc = GemRB.GameGetSelectedPCSingle ()
	Equipped = GemRB.GetVar ("Equipped")
	GemRB.SetEquippedQuickSlot (pc, Equipped, -1)
	return

#complete update
def UpdateInventoryWindow (Window):
	Window.OnClose(InventoryCommon.InventoryClosed)
	pc = GemRB.GameGetSelectedPCSingle ()
	Container = GemRB.GetContainer (pc, 1)
	ScrollBar = Window.GetControl (66)
	Count = Container['ItemCount']
	# account for two columns
	ScrollBar.SetVarAssoc ("TopIndex", max(0, (Count - 6 + 1) // 2))
	Equipped = GemRB.GetEquippedQuickSlot (pc, 1)
	GemRB.SetVar ("Equipped", Equipped)
	for i in range (0, 3, 2):
		Button = Window.GetControl (109+i)
		Button.SetVarAssoc("Equipped", i // 2)
	RefreshInventoryWindow ()
	# populate inventory slot controls
	SlotCount = GemRB.GetSlotType (-1)["Count"]
	for i in range (SlotCount):
		InventoryCommon.UpdateSlot (pc, i)
	return

ToggleInventoryWindow = GUICommonWindows.CreateTopWinLoader(2, "GUIINV", GUICommonWindows.ToggleWindow, InitInventoryWindow, UpdateInventoryWindow)
OpenInventoryWindow = GUICommonWindows.CreateTopWinLoader(2, "GUIINV", GUICommonWindows.OpenWindowOnce, InitInventoryWindow, UpdateInventoryWindow)

def RefreshInventoryWindow ():
	Window = InventoryWindow

	pc = GemRB.GameGetSelectedPCSingle ()

	# name
	Label = Window.GetControl (0x10000032)
	Label.SetText (GemRB.GetPlayerName (pc, 0))

	# paperdoll
	Button = Window.GetControl (50)

	Button.SetFlags (IE_GUI_BUTTON_CENTER_PICTURES, OP_OR)
	pdoll = PaperDoll.GetActorPaperDoll (pc)
	# sprites.creature_bam: nine walk cycles then south stand. Keep the
	# figure's own palette (these aren't recolourable demo avatars).
	if GemRB.HasResource (pdoll, RES_BAM):
		Button.SetBAM (pdoll, 9, 0, -1)
	else:
		Button.SetPicture ("")

	# portrait
	Button = Window.GetControl (84)
	# NOTE: use FillPlayerInfo or code to switch pics iff the party will grow
	#Button.SetPicture (GemRB.GetPlayerPortrait (pc,0))
	Button.SetPicture ("portr1L")

	# encumbrance
	# GemRB master moved SetEncumbranceLabels from GUICommon (0.9.5) to InventoryCommon
	SetEncumbrance = getattr (InventoryCommon, "SetEncumbranceLabels", None) or GUICommon.SetEncumbranceLabels
	SetEncumbrance (Window, 0x10000042, None, pc)

	# armor class
	ac = GemRB.GetPlayerStat (pc, IE_ARMORCLASS)
	Label = Window.GetControl (0x10000038)
	Label.SetText (str (ac))

	# hp current
	hp = GemRB.GetPlayerStat (pc, IE_HITPOINTS)
	Label = Window.GetControl (0x10000039)
	Label.SetText (str (hp))

	# hp max
	hpmax = GemRB.GetPlayerStat (pc, IE_MAXHITPOINTS)
	Label = Window.GetControl (0x1000003a)
	Label.SetText (str (hpmax))

	# party gold
	Label = Window.GetControl (0x10000040)
	Label.SetText (str (GemRB.GameGetPartyGold ()))

	Button = Window.GetControl (62)
	Color = GemRB.GetPlayerStat (pc, IE_MAJOR_COLOR, 1) & 0xFF
	Button.SetBAM ("COLGRAD", 0, 0, Color)

	Button = Window.GetControl (63)
	Color = GemRB.GetPlayerStat (pc, IE_MINOR_COLOR, 1) & 0xFF
	Button.SetBAM ("COLGRAD", 0, 0, Color)

	Button = Window.GetControl (82)
	Color = GemRB.GetPlayerStat (pc, IE_HAIR_COLOR, 1) & 0xFF
	Button.SetBAM ("COLGRAD", 0, 0, Color)

	Button = Window.GetControl (83)
	Color = GemRB.GetPlayerStat (pc, IE_SKIN_COLOR, 1) & 0xFF
	Button.SetBAM ("COLGRAD", 0, 0, Color)

	# update ground inventory slots
	TopIndex = GemRB.GetVar ("TopIndex") * 2
	for (i, cid) in enumerate(HorizontalSlots):
		Button = Window.GetControl (cid)
		# use a different item, so the order is LTR
		i = min(5, HorizontalSlots[cid] - 68)
		slotID = i + TopIndex

		if GemRB.IsDraggingItem ()==1:
			Button.SetState (IE_GUI_BUTTON_FAKEPRESSED)
		else:
			Button.SetState (IE_GUI_BUTTON_ENABLED)
		Button.SetAction (InventoryCommon.OnDragItemGround, IE_ACT_DRAG_DROP_DST)

		Slot = GemRB.GetContainerItem (pc, slotID)
		if Slot == None:
			Button.OnPress (None)
			Button.OnRightPress (None)
			Button.OnShiftPress (None)
			Button.OnDoublePress (None)
		else:
			Button.SetValue (slotID)
			Button.OnPress (InventoryCommon.OnDragItemGround)
			Button.OnRightPress (InventoryCommon.OpenGroundItemInfoWindow)
			Button.OnShiftPress (InventoryCommon.OpenGroundItemAmountWindow)
			Button.OnDoublePress (InventoryCommon.OpenGroundItemAmountWindow)

		InventoryCommon.UpdateInventorySlot (pc, Button, Slot, "ground")

	#if actor is uncontrollable, make this grayed
	GUICommon.AdjustWindowVisibility (Window, pc, False)
	return

# Dark Sun scroll learning messages (task ds1-scroll-preserver-only): InventoryCommon.ReadItemWindow and
# OpenErrorWindow hardcode BG2 strrefs (10830/10831/11973, past DS1's ~9400-string dialog.tlk) and missing
# BG2 sounds (GAM_44/EFF_M10). Patch them with plain DS text on GUIINV window 7.
_DS_ERR_TEXT = {
	10830: "Spell learned and added to your spellbook.",
	10831: "You cannot learn this spell.",
}


def _OpenErrorWindow (msg):
	Window = GemRB.LoadWindow (7, "GUIINV")
	Window.AddAlias ("WIN_INVERR")
	Button = Window.GetControl (0)
	Button.SetText ("Done")
	Button.OnPress (lambda: Window.Close ())
	Button.MakeDefault ()
	Button.MakeEscape (True)
	TextArea = Window.GetControl (3)
	text = _DS_ERR_TEXT.get (msg, msg) if isinstance (msg, int) else msg
	TextArea.SetText (text)
	Window.ShowModal (MODAL_SHADOW_GRAY)
	return Window


def _ReadItemWindow (item, pc):
	import Spellbook
	ret = Spellbook.CannotLearnSlotSpell (item, pc)
	if ret == LSR_KNOWN:
		_OpenErrorWindow ("You already know this spell.")
		return
	if ret:
		_OpenErrorWindow ("You cannot learn this spell.")
		return
	ret = Spellbook.LearnFromScroll (pc, item["Slot"])
	if ret == LSR_OK:
		_OpenErrorWindow ("Spell learned and added to your spellbook.")
	else:
		_OpenErrorWindow ("You failed to learn this spell.")


# Dark Sun inventory Use (task gap-area-object-triggers): an item that a GPL USE handler waits for (the rope,
# Tynan's heart, ...) has an itemdial.2da row whose DIALOG is the area variable IU<oid> (bafbuild.write_item_uses),
# so its info window shows [Use]. Using it sets that variable in the user's area; the area script runs the handler
# if one is registered there, else clears it. The inventory closes so the handler's text shows.
# It is set directly, not by a SetGlobal action of the user: ExecuteString queues that behind the user's current
# action, and an Attack does not end by itself, so a use in melee was lost (task ds2-item-use-lost-in-fight).
_dialog_item_window = InventoryCommon.DialogItemWindow


def _DialogItemWindow (slot_item, pc):
	var = GemRB.GetItem (slot_item["ItemResRef"])["Dialog"]
	if not var.upper ().startswith ("IU"):
		_dialog_item_window (slot_item, pc)
		return
	if var.upper () == "IU30120":
		import DSExpr
		DSExpr.MetalPiles ()
	GemRB.SetGlobal (var, GemRB.GetCurrentArea (), 1)
	win = GemRB.GetView ("WIN_INV")
	if win:
		win.Close ()


# Dark Sun power items (task psionics-power-items; psionics.md "Items"): DS1's RDFF 1419-1430 are potion-typed
# ITMs (tools/items.py), so the info window offers Use. Using one teaches its power at rank 1, or raises a known
# one a rank (DSPsionics.StudyItem), and the item is used up; any other potion is drunk as usual.
_consume_item = InventoryCommon.ConsumeItem


def _ConsumeItem (item, pc):
	import DSPsionics
	spl = DSPsionics.ItemPower (item["ItemResRef"])
	if not spl:
		_consume_item (item, pc)
		return
	rank, learned = DSPsionics.StudyItem (pc, spl)
	GemRB.RemoveItem (pc, item["Slot"], 1)
	name = GemRB.GetString (GemRB.GetSpell (spl)["SpellName"])
	if learned:
		_OpenErrorWindow ("Psionic power learned: %s." % name)
	else:
		_OpenErrorWindow ("%s is now rank %d." % (name, rank))
	import DSSpellbook
	DSSpellbook.SetupSlots (pc)


# Dark Sun charged items (task charged-magic-items; DS1 91F7:03D0): Use on a wand, rod, one-use scroll or charged weapon
# casts its spell, at a target picked with the spell pointer unless it is on the user, and takes a charge.
# dscharge.2da (tools/items.py) names the header that casts and KEEP, the charges it cannot use (a weapon's last: GemRB
# refills a header at 0 when a save loads). The action bar has no quick items, so this button is the way to use them.
_update_item_display = InventoryCommon.UpdateItemDisplay


def ChargedUse (slotItem):
	"""-> (header, casts left) of a charged item, or None."""
	T = GemRB.LoadTable ("dscharge", True)
	row = T.GetRowIndex (slotItem["ItemResRef"].upper ()) if T else -1
	if row in (-1, None):
		return None
	header = T.GetValue (row, 0, GTV_INT)
	return header, slotItem["Usages%d" % header] - T.GetValue (row, 1, GTV_INT)


_aiming = {}


def _CheckCharge (pc, pending):
	if _aiming.get (pc) is not pending:
		return
	slot, res = pending
	# The caster effect arrives when the spell fires, even if the victim
	# saves. Wait through pause, approach and casting, or stop on cancel.
	if not GemRB.CountEffects (pc, "ScriptingState", 1, 11, "", res):
		if GemRB.GameControlGetTargetMode () == TARGET_MODE_CAST or not GemRB.EvaluateString ("ObjectActionListEmpty(Player%d)" % pc, True):
			GemRB.SetTimer (lambda: _CheckCharge (pc, pending), 50, 0)
		else:
			del _aiming[pc]
		return
	del _aiming[pc]
	GemRB.RemoveEffects (pc, res)
	item = GemRB.GetSlotItem (pc, slot)
	if not item or item["ItemResRef"] != res:
		return
	if item["Usages0"] <= 1:
		GemRB.RemoveItem (pc, slot)
	else:
		GemRB.CreateItem (pc, res, slot, item["Usages0"] - 1, item["Usages1"], item["Usages2"])
		GemRB.ChangeItemFlag (pc, slot, item["Flags"], OP_SET)


def _UseCharge (slotItem, pc, header):
	win = GemRB.GetView ("WIN_INV")
	if win:
		win.Close ()
	GemRB.GameSelectPC (pc, True, SELECT_REPLACE)   # the click on the target casts for the selected PC
	slot = slotItem["Slot"]
	res = slotItem["ItemResRef"]
	if header == 0 and GemRB.HasResource (res, RES_SPL, 1):
		pending = _aiming[pc] = (slot, res)
		GemRB.SpellCast (pc, -3, 0, res)
		GemRB.SpellCast (pc, -1, 0)
		_CheckCharge (pc, pending)
	else:
		GemRB.UseItem (pc, slot, header, -1)


def _UpdateItemDisplay (Window, slotItem, itemtype):
	_update_item_display (Window, slotItem, itemtype)
	use = ChargedUse (slotItem)
	if not use:
		return
	header, left = use
	Window.GetControl (5).Append ("\n\nCharges left: %d" % left)
	# not on the ground; a quest item's own USE goes first, as in DS
	if left <= 0 or not itemtype & 1 or GemRB.GetItem (slotItem["ItemResRef"])["Dialog"] not in ("", "*"):
		return
	pc = GemRB.GameGetSelectedPCSingle ()
	Button = Window.GetControl (9)
	Button.SetFlags (IE_GUI_BUTTON_PICTURE, OP_SET)
	Button.SetState (IE_GUI_BUTTON_ENABLED)
	Button.SetText (105)   # Use
	Button.OnPress (InventoryCommon.ItemPress (_UseCharge, slotItem, pc, header))


if not getattr (InventoryCommon, "_ds_patched", False):
	InventoryCommon.UpdateItemDisplay = _UpdateItemDisplay
	InventoryCommon.ConsumeItem = _ConsumeItem
	InventoryCommon.OpenErrorWindow = _OpenErrorWindow
	InventoryCommon.ReadItemWindow = _ReadItemWindow
	InventoryCommon.DialogItemWindow = _DialogItemWindow
	InventoryCommon._ds_patched = True

###################################################
# End of file GUIINV.py
