# Dark Sun port: the store window (task store-window).
#
# GemRB opens a store (StartStore) by calling GUISTORE.OpenStoreWindow. The generic GUISTORE.py needs
# BG2's GUISTORE.chu windows and strrefs, which the demo data lacks, so Game.py registers this module
# as GUISTORE. It loads window 0 of our GUISTORE.chu (written by dsport/tools/storeui.py): one BG2-style
# shopping view (store stock left, the selected character's backpack right, buy/sell/done).
#
# Services (task store-service-screens): as BG2, a row of buttons under the window switches between the
# services the STO offers. GemRB digests the STO's type and flags into GetStore()['StoreButtons'] (the
# store's main service first, then the optional ones its flags allow; GUISTORE.py's store_funcs order),
# and the store opens on the first. A store with one service (every DS merchant) shows no row. Buy/sell
# is the shopping view above; each other service draws into the panel through PANELS (a service task
# adds its function there); until then the panel only names the service. Identify (task
# item-identification) instead reuses the backpack list beside a narrowed panel (ViewControls).
#
# Buying and selling go through the engine's store API the way GUISTORE.py does: SHOP_SELECT marks an
# entry, SHOP_BUY / SHOP_SELL moves the selected ones, and the script moves the gold.
import GemRB

from GUIDefines import *
from ie_stats import IE_CHR, IE_INTOXICATION
from ie_slots import SLOT_INVENTORY
from ie_sounds import DEF_SOLD, DEF_DRUNK

ITEM_PC, ITEM_STORE = 0, 1   # IsValidStoreItem's list types (GUISTORE.py's constants)
ROWS = 6                # item rows per list (tools/storeui.py ROWS)
LBL = 0x10000000
BTN_DONE, BTN_BUY, BTN_SELL = 0, 1, 2
LEFT, RIGHT = 10, 20     # first item button id of each list; its label is LBL + id
SB_LEFT, SB_RIGHT = 30, 31
SERVICE, SERVICES = 40, 7  # service buttons (tools/storeui.py SERVICE_ID, SERVICES)
SERVICE_X, SERVICE_Y, SERVICE_W, SERVICE_H = 20, 442, 117, 25   # their row (storeui LEFT_X, SERVICE_Y, BTN_W/H)
SERVICE_ROW, SERVICE_GAP = 601, 4
PANEL = LBL + 0x50         # a service's panel text
# StoreButtons' action ids (GemRB StoreActionType)
BUYSELL, IDENTIFY, STEAL, CURE, DONATE, DRINK, RENT = range(7)
SERVICE_NAMES = {BUYSELL: "Buy & Sell", IDENTIFY: "Identify", STEAL: "Steal", CURE: "Healing",
                 DONATE: "Donate", DRINK: "Drinks", RENT: "Rooms"}
SHORT_NAMES = {BUYSELL: "Trade", IDENTIFY: "Ident"}   # the DS font's widest names, for the narrowed row (6-7)
PANELS = {}                # action -> function(win, store) drawing that service's screen into the panel
FULL_PANEL = (20, 70, 600, 282)   # storeui PANEL: both list panes
LEFT_PANEL = (20, 70, 290, 282)   # the left pane only (identify: the results beside the backpack list)
RIGHT_PANEL = (330, 70, 290, 282)  # the right pane only (drinks: the rumours beside the drink list)
DRUNK = 80                 # IE_INTOXICATION above which the keeper serves no more (GUISTORE.py's limit)
RUMOURS_SHOWN = 3          # the newest rumours the panel keeps
ROOM_NAMES = ("Peasant", "Merchant", "Noble", "Royal")
ROOM_DESCS = (
	"A straw mat in a shared corner. Little more than shade from the sun and a roof for the night.",
	"A clean bunk behind a latched door, with a pitcher of wash water and quiet enough to sleep.",
	"A cool, shaded stone chamber with thick bedding, fresh water and a heavy bolt on the door.",
	"The finest suite in the house: woven rugs, cool stone, spiced water and undisturbed rest.",
)
ROOM_HEAL_FALLBACK = (2, 5, 12, 0)   # restheal.2da fallback (HP healed; 0 = full heal)
REST_CHECKS = 18           # RestChecks::Scattered (2) | RestChecks::NoRepeats (16) (GUISTORE.py)


def ShopControls():
	"""Ids of the buy/sell view's controls (hidden while another service is shown)."""
	ids = [BTN_BUY, BTN_SELL, LBL + 1, LBL + 2, LBL + 0x30, LBL + 0x31, SB_LEFT, SB_RIGHT]
	for side in (LEFT, RIGHT):
		ids += [side + i for i in range(ROWS)] + [LBL + side + i for i in range(ROWS)]
	return ids


def ViewControls(action):
	"""The shopping controls a service shows: buy/sell all of them; identify (task item-identification)
	reuses the backpack list, its name and total labels and the Sell button (as "Identify"), like BG2's
	identify screen (the character's items, a cost, one button, the descriptions beside them)."""
	if action == BUYSELL:
		return ShopControls()
	if action == IDENTIFY:
		return [BTN_SELL, LBL + 2, LBL + 0x31, SB_RIGHT] + [RIGHT + i for i in range(ROWS)] + \
			[LBL + RIGHT + i for i in range(ROWS)]
	if action == DRINK:   # BG2's drinks screen: the drink list left, the rumours right (task tavern-drinks-rumors)
		return [BTN_BUY, LBL + 1, LBL + 0x30, SB_LEFT] + [LEFT + i for i in range(ROWS)] + \
			[LBL + LEFT + i for i in range(ROWS)]
	if action == RENT:    # BG2's rooms screen: the four rooms left, description + Cost + Rent right (task tavern-rooms)
		return [BTN_SELL, LBL + 1, LBL + 0x31] + [LEFT + i for i in range(4)] + [LBL + LEFT + i for i in range(4)]
	if action == CURE:    # BG2's temple screen: the spell list left, its description and the patient right
		return [BTN_BUY, LBL + 1, LBL + 2, LBL + 0x30, SB_LEFT] + [LEFT + i for i in range(ROWS)] + \
			[LBL + LEFT + i for i in range(ROWS)]   # (task temple-services)
	return []

S = {"win": None, "store": None, "pc": 0, "slots": [], "paused": False, "buy": 0, "sell": 0, "view": BUYSELL,
     "drink": -1, "rumours": [], "room": -1, "rented": "", "cure": -1, "cured": ""}


def OpenStoreWindow():
	if S["win"]:
		# opened again while still on screen (a second StartStore): start clean, like a new visit
		for p in range(1, GemRB.GetPartySize() + 1):
			Unselect(p)
		S["win"].Focus()
		SetupServices()
		return
	S["store"] = GemRB.GetStore()
	# pause quietly while shopping, and restore the old state on close
	S["paused"] = not GemRB.GamePause(3, 1)
	if S["paused"]:
		GemRB.GamePause(1, 3)
	GemRB.SetVar("DSStoreLeftTop", 0)
	GemRB.SetVar("DSStoreRightTop", 0)
	# every visit starts with nothing marked, however the last one ended (Done and Esc clear the marks
	# on the way out; this covers any other way of leaving; task store-selection-reset)
	for p in range(1, GemRB.GetPartySize() + 1):
		Unselect(p)

	win = S["win"] = GemRB.LoadWindow(0, "GUISTORE", WINDOW_CENTER)
	win.AddAlias("WIN_STORE")
	b = win.GetControl(BTN_DONE)
	b.SetText("Done")
	b.OnPress(CloseStoreWindow)
	b.MakeEscape()
	b = win.GetControl(BTN_BUY)
	b.SetText("Buy")
	b.OnPress(BuyPressed)
	b = win.GetControl(BTN_SELL)
	b.SetText("Sell")
	b.OnPress(SellPressed)
	win.GetControl(LBL + 1).SetText("Merchant's wares")
	for side in (LEFT, RIGHT):
		for i in range(ROWS):
			b = win.GetControl(side + i)
			b.SetFlags(IE_GUI_BUTTON_PICTURE | IE_GUI_BUTTON_ALIGN_RIGHT | IE_GUI_BUTTON_ALIGN_BOTTOM, OP_OR)
			b.SetFont("NUMBER")
			b.SetValue(i)
			b.OnPress(SelectBuy if side == LEFT else SelectSell)
			b.OnRightPress(InfoBuy if side == LEFT else InfoSell)
	# clicking a portrait switches whose backpack the right list shows
	import GUICommonWindows
	GUICommonWindows.SetSelectionChangeHandler(Update)
	win.Focus()
	SetupServices()
	print("[DSStore] open %s" % S["store"].get("StoreResRef", ""))


def Services():
	"""The store's services in button order (GetStore's StoreButtons, without the empty ones). GemRB keeps
	buy/sell as a plain store's mandatory first service; a store whose flags allow neither buying nor
	selling (Algernon's identify-only ST000078, task identify-algernon-scribe) drops it."""
	acts = [a for a in S["store"]["StoreButtons"] if a is not None]
	if not S["store"].get("StoreFlags", 3) & 3 and len(acts) > 1:
		acts = [a for a in acts if a != BUYSELL]
	return acts


def SetupServices():
	"""Show one service button per service (none for a single-service store) and open the first."""
	win = S["win"]
	S["store"] = GemRB.GetStore()
	acts = Services()
	# up to 5 buttons of full width fill the row (storeui SERVICE_ID..); 6-7 services share it narrower
	w = min(SERVICE_W, (SERVICE_ROW - SERVICE_GAP * (len(acts) - 1)) // max(len(acts), 1))
	for i in range(SERVICES):
		b = win.GetControl(SERVICE + i)
		if len(acts) > 1 and i < len(acts):
			b.SetSize(w, SERVICE_H)
			b.SetPos(SERVICE_X + i * (w + SERVICE_GAP), SERVICE_Y)
			b.SetVisible(True)
			name = SERVICE_NAMES.get(acts[i], "?")
			b.SetText(SHORT_NAMES.get(acts[i], name) if w < SERVICE_W else name)
			b.SetValue(acts[i])
			b.OnPress(lambda btn: ShowService(btn.Value))
		else:
			b.SetVisible(False)
			b.OnPress(None)
	ShowService(acts[0] if acts else BUYSELL, True)


def ShowService(action, fresh=False):
	"""Switch the window to one of the store's services: buy/sell is the shopping view, the others draw
	into the panel (PANELS) or, without a screen yet, name the service there. Clicking the service already
	shown changes nothing (it kept the drink choice and the rumours heard; task store-ui-service-bugs);
	fresh (a store opened) always sets the view up anew."""
	win = S["win"]
	if not win:
		return
	if action == S["view"] and not fresh:
		for i in range(SERVICES):
			b = win.GetControl(SERVICE + i)
			b.SetState(IE_GUI_BUTTON_SELECTED if b.Value == action else IE_GUI_BUTTON_ENABLED)
		return
	if action != S["view"] and S["pc"]:
		Unselect(S["pc"])    # marks belong to the shopping view; leaving it drops them
	S["view"] = action
	shop = action == BUYSELL
	ident = action == IDENTIFY
	drink = action == DRINK
	rent = action == RENT
	cure = action == CURE
	shown = ViewControls(action)
	for cid in ShopControls():
		win.GetControl(cid).SetVisible(cid in shown)
	for i in range(SERVICES):
		b = win.GetControl(SERVICE + i)
		b.SetState(IE_GUI_BUTTON_SELECTED if b.Value == action else IE_GUI_BUTTON_ENABLED)
	b = win.GetControl(BTN_SELL)
	b.SetText("Identify" if ident else "Rent" if rent else "Sell")
	b.OnPress(IdentifyPressed if ident else RentPressed if rent else SellPressed)
	b = win.GetControl(BTN_BUY)
	b.SetText("Drink" if drink else "Heal" if cure else "Buy")
	b.OnPress(DrinkPressed if drink else CurePressed if cure else BuyPressed)
	win.GetControl(LBL + 1).SetText("Drinks" if drink else "Rooms" if rent else "Healing" if cure else "Merchant's wares")
	S["drink"], S["rumours"] = -1, []
	S["room"], S["rented"] = -1, ""
	S["cure"], S["cured"] = -1, ""
	for i in range(ROWS):
		win.GetControl(RIGHT + i).OnPress(SelectIdentify if ident else SelectSell)
		b = win.GetControl(LEFT + i)
		b.OnPress(SelectDrink if drink else SelectRoom if rent else SelectCure if cure else SelectBuy)
		b.OnRightPress(None if (drink or rent or cure) else InfoBuy)
	GemRB.SetVar("DSStoreLeftTop", 0)
	panel = win.GetControl(PANEL)
	x, y, w, h = LEFT_PANEL if ident else RIGHT_PANEL if (drink or rent or cure) else FULL_PANEL
	panel.SetPos(x, y)
	panel.SetSize(w, h)
	panel.SetVisible(not shop)
	panel.SetText("" if shop else SERVICE_NAMES.get(action, "?"))
	if not shop and action in PANELS:
		PANELS[action](win, S["store"])
	Update()


def ShownServices():
	"""Harness: the service row's actions as shown (empty when hidden) and the current one."""
	win = S["win"]
	shown = [win.GetControl(SERVICE + i) for i in range(SERVICES)]
	return [b.Value for b in shown if b.IsVisible()], S["view"]


def CloseStoreWindow():
	win = S["win"]
	if not win:
		return
	CloseInfo()
	pc = S["pc"]
	if pc:
		Unselect(pc)
	S["win"] = None
	win.Close()
	import GUICommonWindows
	GUICommonWindows.SetSelectionChangeHandler(None)
	GemRB.LeaveStore()
	if S["paused"]:
		GemRB.GamePause(0, 3)
	print("[DSStore] closed")


def Update():
	"""Re-read store and backpack (after a trade or a party switch), reset the scrollbars, redraw."""
	win = S["win"]
	if not win:
		return
	pc = GemRB.GameGetSelectedPCSingle()
	if S["pc"] and pc != S["pc"]:
		Unselect(S["pc"])
		GemRB.SetVar("DSStoreRightTop", 0)
	S["pc"] = pc
	S["store"] = GemRB.GetStore()
	S["slots"] = GemRB.GetSlots(pc, SLOT_INVENTORY)
	left = S["store"]["StoreDrinkCount"] if S["view"] == DRINK else \
		S["store"]["StoreCureCount"] if S["view"] == CURE else S["store"]["StoreItemCount"]
	for sb, var, count in ((SB_LEFT, "DSStoreLeftTop", left),
	                       (SB_RIGHT, "DSStoreRightTop", len(S["slots"]))):
		top = max(0, count - ROWS)
		GemRB.SetVar(var, min(GemRB.GetVar(var) or 0, top))
		bar = win.GetControl(sb)
		bar.SetVarAssoc(var, GemRB.GetVar(var), 0, top)
		bar.OnChange(Redraw)
	Redraw()


def Price(item, slot, store_sells):
	"""What the store asks (store_sells) or pays for one entry: GUISTORE.GetRealPrice without
	feats and reputation (DS has neither)."""
	st = S["store"]
	price = item["Price"]
	if item["MaxStackAmount"] > 1:
		price = price * slot["Usages0"]
	elif item["MaxCharge"] > 0:
		price = price * slot["Usages0"] // item["MaxCharge"]
	if store_sells:
		mod = st["SellMarkup"]
		try:   # charisma modifier (chrmodst.2da), the party's best
			cha = max(GemRB.GetPlayerStat(p, IE_CHR) for p in range(1, GemRB.GetPartySize() + 1))
			mod += GemRB.GetAbilityBonus(IE_CHR, cha - 1, 0)
		except Exception:
			pass
	else:
		mod = st["BuyMarkup"]
		count = GemRB.FindStoreItem(slot["ItemResRef"])
		if count:   # depreciation: each copy the store already has lowers the offer, down to 20 %
			mod = max(mod - count * st["Depreciation"], 20)
	eff = price * mod // 100
	if eff == 0 and item["Price"] > 0:
		eff = 1
	return eff


def Redraw():
	win = S["win"]
	if not win:
		return
	pc, st, slots = S["pc"], S["store"], S["slots"]
	name = st.get("StoreName", -1)
	win.GetControl(LBL + 0).SetText(GemRB.GetString(name) if name not in (-1, None) else "Store")
	win.GetControl(LBL + 2).SetText(GemRB.GetPlayerName(pc, 0))
	win.GetControl(LBL + 0x40).SetText("Party gold: %d" % GemRB.GameGetPartyGold())
	if S["view"] == IDENTIFY:
		RedrawIdentify(win, pc, st, slots)
		return
	if S["view"] == DRINK:
		RedrawDrinks(win, st)
		return
	if S["view"] == RENT:
		RedrawRooms(win, st)
		return
	if S["view"] == CURE:
		RedrawCures(win, pc, st)
		return
	if S["view"] != BUYSELL:
		return   # another service's panel is shown: the (hidden) lists stay hidden

	buy = picked = 0
	for i in range(st["StoreItemCount"]):
		if GemRB.IsValidStoreItem(pc, i, ITEM_STORE) & SHOP_SELECT:
			slot = GemRB.GetStoreItem(i)
			buy += max(Price(GemRB.GetItem(slot["ItemResRef"]), slot, True) * slot["Purchased"], slot["Purchased"])
			picked += 1
	sell = 0
	for s in slots:
		if GemRB.IsValidStoreItem(pc, s, ITEM_PC) & SHOP_SELECT:
			slot = GemRB.GetSlotItem(pc, s)
			sell += Price(GemRB.GetItem(slot["ItemResRef"]), slot, False)
	S["buy"], S["sell"] = buy, sell
	win.GetControl(LBL + 0x30).SetText("Cost: %d" % buy)
	win.GetControl(LBL + 0x31).SetText("Value: %d" % sell)
	free = len(GemRB.GetSlots(pc, SLOT_INVENTORY, -1))
	ok = buy and picked <= free and buy <= GemRB.GameGetPartyGold()
	win.GetControl(BTN_BUY).SetState(IE_GUI_BUTTON_ENABLED if ok else IE_GUI_BUTTON_DISABLED)
	win.GetControl(BTN_SELL).SetState(IE_GUI_BUTTON_ENABLED if sell else IE_GUI_BUTTON_DISABLED)

	ltop, rtop = GemRB.GetVar("DSStoreLeftTop") or 0, GemRB.GetVar("DSStoreRightTop") or 0
	for i in range(ROWS):
		j = ltop + i
		SetupRow(win, LEFT + i, GemRB.GetStoreItem(j) if j < st["StoreItemCount"] else None, pc, j, True)
		j = rtop + i
		SetupRow(win, RIGHT + i, GemRB.GetSlotItem(pc, slots[j]) if j < len(slots) else None, pc,
		         slots[j] if j < len(slots) else 0, False)


def SetupRow(win, cid, slot, pc, index, stock):
	btn, lbl = win.GetControl(cid), win.GetControl(LBL + cid)
	# empty rows are hidden (no empty slot frames in the list)
	btn.SetVisible(bool(slot))
	if not slot:
		btn.SetItemIcon("")
		btn.SetText("")
		btn.SetState(IE_GUI_BUTTON_DISABLED)
		lbl.SetText("")
		return
	item = GemRB.GetItem(slot["ItemResRef"])
	btn.SetItemIcon(slot["ItemResRef"], 0)
	btn.SetText(str(slot["Usages0"]) if item["MaxStackAmount"] > 1 else "")
	flags = GemRB.IsValidStoreItem(pc, index, ITEM_STORE if stock else ITEM_PC)
	if flags & SHOP_SELECT:
		state = IE_GUI_BUTTON_SELECTED
	elif flags & (SHOP_BUY if stock else SHOP_SELL):
		state = IE_GUI_BUTTON_ENABLED
	else:
		state = IE_GUI_BUTTON_DISABLED
	btn.SetState(state)
	name = GemRB.GetString(item["ItemName"] if flags & SHOP_ID else item["ItemNameIdentified"])
	text = "%s\n%d gold" % (name, Price(item, slot, stock))
	if stock and slot.get("Amount", -1) != -1:
		text += " (%d left)" % slot["Amount"]
	elif not stock and not flags & SHOP_SELL:
		text = name + "\nnot wanted"
	lbl.SetText(text)


def SelectBuy(btn):
	"""Toggle a stock entry (SHOP_SELECT on an entry flips it)."""
	i = btn.Value + (GemRB.GetVar("DSStoreLeftTop") or 0)
	GemRB.ChangeStoreItem(S["pc"], i, SHOP_BUY | SHOP_SELECT)
	Redraw()


def SelectSell(btn):
	j = btn.Value + (GemRB.GetVar("DSStoreRightTop") or 0)
	if j >= len(S["slots"]):
		return
	s = S["slots"][j]
	if GemRB.IsValidStoreItem(S["pc"], s, ITEM_PC) & SHOP_SELL:
		GemRB.ChangeStoreItem(S["pc"], s, SHOP_SELL | SHOP_SELECT)
		Redraw()


def InfoBuy(btn):
	ItemInfo(btn, True)


def InfoSell(btn):
	ItemInfo(btn, False)


def ItemInfo(btn, stock):
	"""Right-click on a row: the item's description (task store-item-info). Reuses the inventory's item
	info window (GUIINV.chu window 5 through InventoryCommon.UpdateItemDisplay), shown modal above the
	store; its close button returns to the store with the marks unchanged. Display only: in a shop the
	window offers no use/drink/read button, and an unidentified item gets no identify button: on a
	stock entry it would act on the character's own slot of the same number, and on a backpack item it
	would run InventoryCommon's identify, whose window state the store never sets up or redraws (the
	store's identify service is the way; task store-ui-service-bugs)."""
	if stock:
		i = btn.Value + (GemRB.GetVar("DSStoreLeftTop") or 0)
		if i >= S["store"]["StoreItemCount"]:
			return
		slot = GemRB.GetStoreItem(i)
	else:
		j = btn.Value + (GemRB.GetVar("DSStoreRightTop") or 0)
		if j >= len(S["slots"]):
			return
		slot = GemRB.GetSlotItem(S["pc"], S["slots"][j])
	if not slot:
		return
	import InventoryCommon
	win = GemRB.LoadWindow(5, "GUIINV")
	win.AddAlias("WIN_DSITEMINFO")
	# itemtype bits as DisplayItem: 2 = unidentified, 1 = own inventory (adds use buttons; never here)
	InventoryCommon.UpdateItemDisplay(win, slot, 0 if slot["Flags"] & IE_INV_ITEM_IDENTIFIED else 2)
	b = win.GetControl(8)
	b.SetText("")
	b.SetState(IE_GUI_BUTTON_LOCKED)
	b.SetFlags(IE_GUI_BUTTON_NO_IMAGE, OP_SET)
	b.OnPress(None)
	print("[DSStore] info %s" % slot["ItemResRef"])


def CloseInfo():
	"""Close an open item description; True when there was one (Esc closes it before the store)."""
	win = GemRB.GetView("WIN_DSITEMINFO")
	if not win:
		return False
	win.Close()
	return True


def BuyPressed():
	pc = S["pc"]
	Redraw()
	if not S["buy"] or S["buy"] > GemRB.GameGetPartyGold():
		return
	# backwards: a bought-out entry leaves the list and shifts the ones after it
	for i in range(S["store"]["StoreItemCount"] - 1, -1, -1):
		if GemRB.IsValidStoreItem(pc, i, ITEM_STORE) & SHOP_SELECT:
			slot = GemRB.GetStoreItem(i)
			price = max(Price(GemRB.GetItem(slot["ItemResRef"]), slot, True) * slot["Purchased"], slot["Purchased"])
			if GemRB.ChangeStoreItem(pc, i, SHOP_BUY):
				GemRB.GameSetPartyGold(GemRB.GameGetPartyGold() - price)
	print("[DSStore] bought, gold %d" % GemRB.GameGetPartyGold())
	Update()


def SellPressed():
	pc = S["pc"]
	Redraw()
	if not S["sell"]:
		return
	for s in S["slots"]:
		if GemRB.IsValidStoreItem(pc, s, ITEM_PC) & SHOP_SELECT:
			GemRB.ChangeStoreItem(pc, s, SHOP_SELL)
	GemRB.GameSetPartyGold(GemRB.GameGetPartyGold() + S["sell"])
	GemRB.PlaySound(DEF_SOLD)
	print("[DSStore] sold, gold %d" % GemRB.GameGetPartyGold())
	Update()


# ---------------------------------------------------------------- identify (task item-identification)

def IdentifyPicked(pc, slots):
	"""Backpack slots marked for identification (GUISTORE.py: SHOP_ID and SHOP_SELECT)."""
	out = []
	for s in slots:
		f = GemRB.IsValidStoreItem(pc, s, ITEM_PC)
		if f & SHOP_ID and f & SHOP_SELECT:
			out.append(s)
	return out


def IdentifyPanel(win, st):
	win.GetControl(PANEL).SetText("Pick the items to identify.\n%d gold each." % st["IDPrice"])

PANELS[IDENTIFY] = IdentifyPanel


def RedrawIdentify(win, pc, st, slots):
	price = st["IDPrice"]
	cost = price * len(IdentifyPicked(pc, slots))
	win.GetControl(LBL + 0x31).SetText("Cost: %d" % cost)
	ok = cost and cost <= GemRB.GameGetPartyGold()
	win.GetControl(BTN_SELL).SetState(IE_GUI_BUTTON_ENABLED if ok else IE_GUI_BUTTON_DISABLED)
	rtop = GemRB.GetVar("DSStoreRightTop") or 0
	for i in range(ROWS):
		j = rtop + i
		slot = GemRB.GetSlotItem(pc, slots[j]) if j < len(slots) else None
		btn, lbl = win.GetControl(RIGHT + i), win.GetControl(LBL + RIGHT + i)
		btn.SetVisible(bool(slot))
		if not slot:
			btn.SetItemIcon("")
			btn.SetText("")
			btn.SetState(IE_GUI_BUTTON_DISABLED)
			lbl.SetText("")
			continue
		item = GemRB.GetItem(slot["ItemResRef"])
		btn.SetItemIcon(slot["ItemResRef"], 0)
		btn.SetText(str(slot["Usages0"]) if item["MaxStackAmount"] > 1 else "")
		f = GemRB.IsValidStoreItem(pc, slots[j], ITEM_PC)
		if f & SHOP_ID:
			btn.SetState(IE_GUI_BUTTON_SELECTED if f & SHOP_SELECT else IE_GUI_BUTTON_ENABLED)
			lbl.SetText("%s\n%d gold" % (GemRB.GetString(item["ItemName"]), price))
		else:
			btn.SetState(IE_GUI_BUTTON_DISABLED)
			lbl.SetText("%s\nidentified" % GemRB.GetString(item["ItemNameIdentified"]))


def SelectIdentify(btn):
	j = btn.Value + (GemRB.GetVar("DSStoreRightTop") or 0)
	if j >= len(S["slots"]):
		return
	s = S["slots"][j]
	if GemRB.IsValidStoreItem(S["pc"], s, ITEM_PC) & SHOP_ID:
		GemRB.ChangeStoreItem(S["pc"], s, SHOP_ID | SHOP_SELECT)
		Redraw()


def IdentifyPressed():
	"""Pay IDPrice per marked item, identify them (ChangeStoreItem SHOP_ID, as GUISTORE.py) and show
	their real names and descriptions in the panel beside the list."""
	pc = S["pc"]
	picked = IdentifyPicked(pc, S["slots"])
	cost = S["store"]["IDPrice"] * len(picked)
	gold = GemRB.GameGetPartyGold()
	if not picked or cost > gold:
		return
	text = []
	for s in picked:
		GemRB.ChangeStoreItem(pc, s, SHOP_ID | SHOP_SELECT)   # unmark first: SHOP_ID leaves the mark set
		GemRB.ChangeStoreItem(pc, s, SHOP_ID)
		item = GemRB.GetItem(GemRB.GetSlotItem(pc, s)["ItemResRef"])
		text.append(GemRB.GetString(item["ItemNameIdentified"]) + "\n" + GemRB.GetString(item["ItemDescIdentified"]))
	GemRB.GameSetPartyGold(gold - cost)
	S["win"].GetControl(PANEL).SetText("\n\n".join(text))
	print("[DSStore] identified %d, gold %d" % (len(picked), GemRB.GameGetPartyGold()))
	Update()


# ---------------------------------------------------------------- drinks (task tavern-drinks-rumors)
# BG2's drinks screen: pick a drink, pay its price, the selected character drinks it (IE_INTOXICATION rises
# by its strength) and may hear a rumour: GemRB.GetRumour rolls the chance and picks a random true root
# state of the STO's tavern rumour DLG (tools/translate/rumours.py writes both).

def DrinkPanel(win, st):
	win.GetControl(PANEL).SetText("Buy a drink and listen.\nThe stronger the drink, the looser the tongues.")

PANELS[DRINK] = DrinkPanel


def RumourChance(strength):
	"""Percent chance that a drink of this strength brings a rumour: even water buys a word now and then,
	the strong drinks always do (a port choice; BG2 passes the strength itself)."""
	return min(100, 50 + 2 * strength)


def RedrawDrinks(win, st):
	top = GemRB.GetVar("DSStoreLeftTop") or 0
	count = st["StoreDrinkCount"]
	for i in range(ROWS):
		j = top + i
		btn, lbl = win.GetControl(LEFT + i), win.GetControl(LBL + LEFT + i)
		btn.SetItemIcon("")
		btn.SetText("")
		btn.SetVisible(j < count)
		if j >= count:
			lbl.SetText("")
			continue
		d = GemRB.GetStoreDrink(j)
		btn.SetState(IE_GUI_BUTTON_SELECTED if j == S["drink"] else IE_GUI_BUTTON_ENABLED)
		lbl.SetText("%s\n%d gold" % (GemRB.GetString(d["DrinkName"]), d["Price"]))
	price = GemRB.GetStoreDrink(S["drink"])["Price"] if 0 <= S["drink"] < count else 0
	win.GetControl(LBL + 0x30).SetText("Cost: %d" % price)
	ok = 0 <= S["drink"] < count and price <= GemRB.GameGetPartyGold()   # a free drink is still a drink
	win.GetControl(BTN_BUY).SetState(IE_GUI_BUTTON_ENABLED if ok else IE_GUI_BUTTON_DISABLED)


def SelectDrink(btn):
	j = btn.Value + (GemRB.GetVar("DSStoreLeftTop") or 0)
	if j < S["store"]["StoreDrinkCount"]:
		S["drink"] = j
		Redraw()


def ShowRumour(text):
	S["rumours"] = (S["rumours"] + [text])[-RUMOURS_SHOWN:]
	S["win"].GetControl(PANEL).SetText("\n\n".join(S["rumours"]))


def DrinkPressed():
	"""Pay for the selected drink; the selected character drinks it and may hear a rumour."""
	st, j, pc = S["store"], S["drink"], S["pc"]
	if not 0 <= j < st["StoreDrinkCount"]:
		return
	d = GemRB.GetStoreDrink(j)
	gold = GemRB.GameGetPartyGold()
	if d["Price"] > gold:
		return
	intox = GemRB.GetPlayerStat(pc, IE_INTOXICATION)
	if d["Strength"] and intox > DRUNK:
		ShowRumour("%s has had enough. The keeper pours no more." % GemRB.GetPlayerName(pc, 0))
		return
	GemRB.GameSetPartyGold(gold - d["Price"])
	if d["Strength"]:
		GemRB.SetPlayerStat(pc, IE_INTOXICATION, intox + d["Strength"])
	ref = GemRB.GetRumour(RumourChance(d["Strength"]), st["TavernRumour"]) if st["TavernRumour"] else -1
	# no rumour: -1 from the chance roll, 0xFFFFFFFF (ieStrRef -1) when no root state is true
	ShowRumour(GemRB.GetString(ref) if ref not in (-1, 0xFFFFFFFF) else "Nobody has anything new to tell.")
	GemRB.PlaySound(DEF_DRUNK)
	print("[DSStore] drink %d, rumour %s, gold %d" % (j, ref, GemRB.GameGetPartyGold()))
	Update()


# ---------------------------------------------------------------- rooms (task tavern-rooms)
# BG2's rooms screen: four room qualities (Peasant, Merchant, Noble, Royal); unavailable ones are disabled.
# Renting pays the price and rests the party via GemRB.RestParty (healing from restheal.2da: 0 = full heal;
# dream = -1 skips BG2's RESTINN movie while still firing PartyRested so BALDUR.bcs advances the DS clock).

def RoomHeal(index):
	"""HP healed per rest for room quality index (0..3), from restheal.2da (0 = full heal)."""
	try:
		tbl = GemRB.LoadTable("restheal")
		if tbl:
			return tbl.GetValue(index, 0, GTV_INT)
	except Exception:
		pass
	return ROOM_HEAL_FALLBACK[index]


def RentPanel(win, st):
	prices = st.get("StoreRoomPrices") or ()
	S["room"] = next((i for i, p in enumerate(prices[:4]) if p is not None), -1)


PANELS[RENT] = RentPanel


def RedrawRooms(win, st):
	prices = st.get("StoreRoomPrices") or (None, None, None, None)
	for i in range(4):
		btn, lbl = win.GetControl(LEFT + i), win.GetControl(LBL + LEFT + i)
		btn.SetItemIcon("")
		btn.SetText("")
		btn.SetVisible(True)
		p = prices[i] if i < len(prices) else None
		if p is None:
			btn.SetState(IE_GUI_BUTTON_DISABLED)
			lbl.SetText("%s\nnot offered" % ROOM_NAMES[i])
		else:
			btn.SetState(IE_GUI_BUTTON_SELECTED if i == S["room"] else IE_GUI_BUTTON_ENABLED)
			heal = RoomHeal(i)
			bonus = "full heal" if heal == 0 else "+%d HP" % heal
			lbl.SetText("%s\n%d gold (%s)" % (ROOM_NAMES[i], p, bonus))
	r = S["room"]
	avail = 0 <= r < len(prices) and prices[r] is not None
	price = prices[r] if avail else 0
	win.GetControl(LBL + 0x31).SetText("Cost: %d" % price)
	ok = avail and price <= GemRB.GameGetPartyGold()
	win.GetControl(BTN_SELL).SetState(IE_GUI_BUTTON_ENABLED if ok else IE_GUI_BUTTON_DISABLED)
	panel = win.GetControl(PANEL)
	if S["rented"]:
		panel.SetText(S["rented"])
	elif avail:
		heal = RoomHeal(r)
		eff = "Heals the party to full health." if heal == 0 else "Restores %d HP to each party member." % heal
		panel.SetText("%s room\n\n%s\n\n%s\nRest 8 hours, recharge spells." % (ROOM_NAMES[r], ROOM_DESCS[r], eff))
	else:
		panel.SetText("No rooms are offered here.")


def SelectRoom(btn):
	i = btn.Value
	prices = S["store"].get("StoreRoomPrices") or ()
	if 0 <= i < len(prices) and prices[i] is not None:
		S["room"] = i
		S["rented"] = ""
		Redraw()


def RentPressed():
	"""Pay for the selected room and rest the party (RestChecks Scattered|NoRepeats, healing from restheal.2da)."""
	st, r = S["store"], S["room"]
	prices = st.get("StoreRoomPrices") or ()
	if not (0 <= r < len(prices) and prices[r] is not None):
		return
	price = prices[r]
	gold = GemRB.GameGetPartyGold()
	if price > gold:
		return
	heal = RoomHeal(r)
	info = GemRB.RestParty(REST_CHECKS, -1, heal)
	if info.get("Error"):
		err = info.get("ErrorMsg")
		S["rented"] = GemRB.GetString(err) if err else "You cannot rest right now."
		Redraw()
		return
	GemRB.GameSetPartyGold(gold - price)
	S["rented"] = "Rested for 8 hours in a %s room.\n%s" % (
		ROOM_NAMES[r].lower(), "Everyone is fully healed." if heal == 0 else "Recovered up to %d HP." % heal)
	print("[DSStore] rented room %d, heal %d, gold %d" % (r, heal, GemRB.GameGetPartyGold()))
	if info.get("Cutscene"):
		CloseStoreWindow()
	else:
		Update()


# ---------------------------------------------------------------- healing (task temple-services)
# BG2's temple screen: pick a spell from the STO's cures, pay its price, and it is cast on the selected
# character (GemRB.ApplySpell, the character as caster, as GUISTORE.py's BuyHeal for anything but raising).
# The STO's own price is used (no raisdead.2da: DS1 has no raise dead to sell). Name and description come
# from the SPL (GetStoreCure's Description reads speldesc.2da, which the port has not).

def CurePanel(win, st):
	S["cure"] = 0 if st["StoreCureCount"] else -1

PANELS[CURE] = CurePanel


def CureText(res):
	"""The cure spell's name and description from its SPL."""
	spl = GemRB.GetSpell(res)
	return GemRB.GetString(spl["SpellName"]), GemRB.GetString(spl["SpellDesc"])


def RedrawCures(win, pc, st):
	top = GemRB.GetVar("DSStoreLeftTop") or 0
	count = st["StoreCureCount"]
	for i in range(ROWS):
		j = top + i
		btn, lbl = win.GetControl(LEFT + i), win.GetControl(LBL + LEFT + i)
		btn.SetItemIcon("")
		btn.SetText("")
		btn.SetVisible(j < count)
		if j >= count:
			lbl.SetText("")
			continue
		c = GemRB.GetStoreCure(j)
		btn.SetState(IE_GUI_BUTTON_SELECTED if j == S["cure"] else IE_GUI_BUTTON_ENABLED)
		lbl.SetText("%s\n%d gold" % (CureText(c["CureResRef"])[0], c["Price"]))
	j = S["cure"]
	c = GemRB.GetStoreCure(j) if 0 <= j < count else None
	price = c["Price"] if c else 0
	win.GetControl(LBL + 0x30).SetText("Cost: %d" % price)
	ok = c is not None and price <= GemRB.GameGetPartyGold()
	win.GetControl(BTN_BUY).SetState(IE_GUI_BUTTON_ENABLED if ok else IE_GUI_BUTTON_DISABLED)
	panel = win.GetControl(PANEL)
	if S["cured"]:
		panel.SetText(S["cured"])
	elif c:
		name, desc = CureText(c["CureResRef"])
		panel.SetText("%s\n\n%s\n\nCast on %s." % (name, desc, GemRB.GetPlayerName(pc, 0)))
	else:
		panel.SetText("No healing is offered here.")


def SelectCure(btn):
	j = btn.Value + (GemRB.GetVar("DSStoreLeftTop") or 0)
	if j < S["store"]["StoreCureCount"]:
		S["cure"] = j
		S["cured"] = ""
		Redraw()


def CurePressed():
	"""Pay for the selected cure and cast it on the selected character."""
	st, j, pc = S["store"], S["cure"], S["pc"]
	if not 0 <= j < st["StoreCureCount"]:
		return
	c = GemRB.GetStoreCure(j)
	gold = GemRB.GameGetPartyGold()
	if c["Price"] > gold:
		return
	GemRB.GameSetPartyGold(gold - c["Price"])
	GemRB.ApplySpell(pc, c["CureResRef"], pc)
	S["cured"] = "%s is cast on %s." % (CureText(c["CureResRef"])[0], GemRB.GetPlayerName(pc, 0))
	print("[DSStore] cure %s on %d, gold %d" % (c["CureResRef"], pc, GemRB.GameGetPartyGold()))
	Update()


def Unselect(pc):
	"""Drop all selections, so none carries over to another character or the next visit. Covers the
	identify marks too: GemRB 0.9.5's IsValidStoreItem reports SHOP_SELECT on any selected item (even one
	the store does not buy), and ChangeStoreItem with SHOP_SELECT plus SHOP_SELL or SHOP_ID runs the same
	branch, which toggles the backpack item's selected flag (GUIScript.cpp ChangeSelectedStoreItem)."""
	st = GemRB.GetStore()
	if not st:
		return
	for i in range(st["StoreItemCount"] - 1, -1, -1):
		if GemRB.IsValidStoreItem(pc, i, ITEM_STORE) & SHOP_SELECT:
			GemRB.ChangeStoreItem(pc, i, SHOP_BUY | SHOP_SELECT)
	for s in GemRB.GetSlots(pc, SLOT_INVENTORY):
		if GemRB.IsValidStoreItem(pc, s, ITEM_PC) & SHOP_SELECT:
			GemRB.ChangeStoreItem(pc, s, SHOP_SELL | SHOP_SELECT)


# ---------------------------------------------------------------- harness helpers (scenario py steps)

def Find(resref, stock=True):
	"""Row button of an item in the visible part of a list (scrolls it into view), or None."""
	resref = resref.upper()
	if stock:
		ids = [str(GemRB.GetStoreItem(i)["ItemResRef"]).upper() for i in range(S["store"]["StoreItemCount"])]
		var, first = "DSStoreLeftTop", LEFT
	else:
		ids = [str(GemRB.GetSlotItem(S["pc"], s)["ItemResRef"]).upper() for s in S["slots"]]
		var, first = "DSStoreRightTop", RIGHT
	if resref not in ids:
		return None
	j = ids.index(resref)
	top = max(0, j - ROWS + 1) if j >= ROWS else 0
	GemRB.SetVar(var, top)
	Redraw()
	return S["win"].GetControl(first + j - top)


def Selected():
	"""How many stock entries and backpack items are marked for a trade."""
	pc = S["pc"]
	n = sum(1 for i in range(GemRB.GetStore()["StoreItemCount"]) if GemRB.IsValidStoreItem(pc, i, ITEM_STORE) & SHOP_SELECT)
	return n + sum(1 for s in GemRB.GetSlots(pc, SLOT_INVENTORY) if GemRB.IsValidStoreItem(pc, s, ITEM_PC) & SHOP_SELECT)


def HarnessTrade(resref, stock=True):
	"""What a player does: click the item's row, then Buy (stock) or Sell. The harness cannot click
	GUI controls, so it runs the buttons' handlers. Raises when the item is not listed."""
	btn = Find(resref, stock)
	if btn is None:
		raise ValueError("%s not in the %s list" % (resref, "store" if stock else "backpack"))
	(SelectBuy if stock else SelectSell)(btn)
	(BuyPressed if stock else SellPressed)()


def HarnessIdentify(resref):
	"""What a player does on the identify screen: click the item's backpack row, then Identify."""
	ShowService(IDENTIFY)
	btn = Find(resref, False)
	if btn is None:
		raise ValueError("%s not in the backpack list" % resref)
	SelectIdentify(btn)
	IdentifyPressed()


def HarnessDrink(index):
	"""What a player does on the drinks screen: click the drink's row, then Drink. Returns the panel text."""
	if S["view"] != DRINK:
		ShowService(DRINK)
	GemRB.SetVar("DSStoreLeftTop", max(0, index - ROWS + 1))
	Redraw()
	SelectDrink(S["win"].GetControl(LEFT + index - (GemRB.GetVar("DSStoreLeftTop") or 0)))
	DrinkPressed()
	return S["win"].GetControl(PANEL).QueryText()


def HarnessRent(room):
	"""What a player does on the rooms screen: click the room's row, then Rent. Returns the panel text."""
	if S["view"] != RENT:
		ShowService(RENT)
	SelectRoom(S["win"].GetControl(LEFT + room))
	RentPressed()
	return S["win"].GetControl(PANEL).QueryText()


def HarnessCure(index):
	"""What a player does on the healing screen: click the spell's row, then Heal. Returns the panel text."""
	if S["view"] != CURE:
		ShowService(CURE)
	GemRB.SetVar("DSStoreLeftTop", max(0, index - ROWS + 1))
	Redraw()
	SelectCure(S["win"].GetControl(LEFT + index - (GemRB.GetVar("DSStoreLeftTop") or 0)))
	CurePressed()
	return S["win"].GetControl(PANEL).QueryText()


def HarnessInfo(resref, stock=True):
	"""Right-click on the item's row (runs the handler, as HarnessTrade does); returns the info window."""
	btn = Find(resref, stock)
	if btn is None:
		raise ValueError("%s not in the %s list" % (resref, "store" if stock else "backpack"))
	(InfoBuy if stock else InfoSell)(btn)
	return GemRB.GetView("WIN_DSITEMINFO")


