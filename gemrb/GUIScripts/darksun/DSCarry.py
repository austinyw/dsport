# Dark Sun port: DS1's carry limit (task ds-carry-refusal).
#
# DSUN.EXE refuses an item move (pick up, give, drag onto a PC) that would take the receiving PC's load above
# their STR max press, with "Too heavy a load to carry" (module 24, DGROUP 0x19b0). It never slows a loaded PC.
# GemRB has no such refusal (GemRB_DropDraggedItem checks distance, exclusion, curses, usability; the weight only
# feeds Actor::GetEncumbranceFactor), and strmod.2da WEIGHT_ALLOWANCE already is the DS1 max press, so
# GemRB.GetMaxEncumbrance(pc) is the limit in lb.
#
# Every inventory move in the shared InventoryCommon goes through GemRB.DragItem and GemRB.DropDraggedItem, so
# Install() wraps both: DragItem records where the dragged item came from (a PC, or the ground / a container),
# and DropDraggedItem refuses a drop onto a different PC (or from the ground) when that PC's IE_ENCUMBRANCE plus
# the item's weight (dscarry.2da, written by tools/items.py: GUIScript cannot read an ITM weight) would pass the
# limit. A refused item stays on the cursor, as a failed GemRB drop does; dropping it on the ground (-2) and moves
# inside one PC's own inventory are never refused.
import GemRB
from ie_stats import IE_ENCUMBRANCE

TABLE = "dscarry"
COLOR = 0xd7d7be

_installed = False
_weights = None      # {item resref: lb}
_message = -1
_source = None       # (pc, from_ground) of the item on the cursor
Refused = []         # [(pc, item resref, load, item weight, limit)] of every refusal this session


def _load():
	global _weights, _message
	if _weights is not None:
		return
	_weights = {}
	t = GemRB.LoadTable(TABLE, True)
	if not t:
		return
	for i in range(t.GetRowCount()):
		row = t.GetRowName(i).upper()
		v = int(t.GetValue(i, 0))
		if row == "MESSAGE":
			_message = v
		else:
			_weights[row] = v


def ItemWeight(item):
	"""Weight in lb of a slot item dict (GetSlotItem), its whole stack."""
	_load()
	res = item["ItemResRef"].upper()
	w = _weights.get(res, 0)
	if w and GemRB.GetItem(res)["MaxStackAmount"] > 1:
		w *= max(1, item["Usages0"])
	return w


def TooHeavy(pc, item):
	"""(load, weight, limit) when giving item to Player<pc> would pass their max press, else None."""
	w = ItemWeight(item)
	if not w:
		return None
	load = GemRB.GetPlayerStat(pc, IE_ENCUMBRANCE)
	limit = GemRB.GetMaxEncumbrance(pc)
	return (load, w, limit) if load + w > limit else None


def _wrap_drag(drag):
	def DragItem(pc, slot, *args):
		dragging = GemRB.IsDraggingItem()
		ret = drag(pc, slot, *args)
		if not dragging and GemRB.IsDraggingItem():
			global _source
			ground = len(args) > 2 and bool(args[2])
			_source = (pc, ground)
		return ret
	return DragItem


def _wrap_drop(drop):
	def DropDraggedItem(pc, slot):
		global _source
		if slot != -2 and GemRB.IsDraggingItem() and _source and (_source[1] or _source[0] != pc):
			item = GemRB.GetSlotItem(0, 0)
			heavy = item and TooHeavy(pc, item)
			if heavy:
				Refused.append((pc, item["ItemResRef"].upper()) + heavy)
				print("[DSCarry] Player%d refuses %s: load %d + %d lb > %d" % ((pc, item["ItemResRef"]) + heavy))
				if _message >= 0:
					GemRB.DisplayString(_message, COLOR)
				return None
		ret = drop(pc, slot)
		if GemRB.IsDraggingItem():
			if slot >= 0:
				_source = (pc, False)   # a swap: the item now on the cursor came out of pc's slot
		else:
			_source = None
		return ret
	return DropDraggedItem


def Install():
	global _installed
	if _installed:
		return
	_installed = True
	_load()
	GemRB.DragItem = _wrap_drag(GemRB.DragItem)
	GemRB.DropDraggedItem = _wrap_drop(GemRB.DropDraggedItem)
