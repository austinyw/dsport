# Dark Sun port: the action bar of the UI mix (task ui-action-bar).
#
# Mockup A, BG2 columns (.okf/ideas/ui-mix.md "Layout mockups"): the message log and a 2 x 5 bar of DS1
# action ICONs share the bottom stone panel, the bar at its right end. The bar's buttons are controls of
# the message window (MSGWIN, ids BASE..BASE+9) and DSDialogUI lays them out with the log (Place): a
# window of their own would sit under MSGWIN whenever the log got the focus, and a narrower MSGWIN drew
# its controls far from their frames in GemRB 0.9.5. The buttons act on the first selected PC through
# GemRB's own commands, as the stock ActionsWindow does (target modes, quick slots, SpellCast):
#
#   row 1: talk (10111), melee = quick weapon 1 (6003), missile = quick weapon 2 (6005),
#          guard (10112), special abilities and psionics (3047: a chooser of the PC's innates; a thief's
#          first slot there is the stealth toggle, task thief-stealth-mode)
#   row 2: quick spells 1-3 (3044-3046), stop (6001), pause (6010)
#
# Not the engine's ACTWIN, so ActionsWindow.UpdateActionsWindow never fills it. Quick slots follow the
# selected PC: GUICommonWindows.SelectionChanged (the core calls it by name) is wrapped to refresh the
# bar. DS2 lacks the 6001/6003/6005/6010 ICONs: a missing icon falls back to the empty slot box (11100)
# with a short label, on two buttons (DSUIMix.LabelledBox): a click on the hollow box itself was lost.
import GemRB
import GUICommonWindows
import DSUIMix
from GUIDefines import *
from ie_stats import *
from ie_spells import SP_SILENCE
from ie_restype import RES_BAM

BASE = 100                    # the bar's control ids in MSGWIN
BOX_BASE = 120                # the slot box under a labelled button i (DSUIMix.LabelledBox): BOX_BASE + i
ABIL_ALIAS = "DSABIL"
ABIL_ID = DSUIMix.WINDOW_IDS[ABIL_ALIAS]
ICON, GAP, COLS, ROWS = 68, 6, 5, 2
PAD = DSUIMix.RIM
W = COLS * ICON + (COLS - 1) * GAP + PAD          # 364: the grid plus the panel's right rim
H = 2 * PAD + ROWS * ICON + (ROWS - 1) * GAP      # 190: the bottom panel's height while the bar shows
SLOT_BOX = DSUIMix.SLOT_BOX
WINDOW_VIEW = 255             # CreateView type of a window (no GUIDefines name)
# grid position -> (icon, fallback label, tooltip), row by row
BUTTONS = {
	0: (10111, "TALK", "Talk"),
	1: (6003, "MELEE", "Attack (melee weapon)"),
	2: (6005, "MISSL", "Attack (missile weapon)"),
	3: (10112, "GUARD", "Guard"),
	4: (3047, "ABIL", "Special abilities and psionics"),
	5: (3044, "SP 1", "Quick spell 1"),
	6: (3045, "SP 2", "Quick spell 2"),
	7: (3046, "SP 3", "Quick spell 3"),
	8: (6001, "STOP", "Stop"),
	9: (6010, "PAUSE", "Pause"),
}
QSPELLS = (5, 6, 7)
QWEAPONS = (1, 2)
_orig = {}
Tips = {}                     # grid position -> the tooltip Update gave it (scenario ui_action_bar)


def Button(i):
	"""-> the bar's button at grid position i, or None before Open."""
	msg = GemRB.GetView("MSGWIN")
	return msg.GetControl(BASE + i) if msg else None


def _views(msg, i):
	"""-> the button at grid position i, and the slot box under it when it is a labelled box."""
	box = msg.GetControl(BOX_BASE + i)
	return (msg.GetControl(BASE + i),) + ((box,) if box else ())


def _pc():
	return GemRB.GameGetFirstSelectedActor()


def Talk(btn=None):
	GemRB.GameControlSetTargetMode(TARGET_MODE_TALK, GA_NO_DEAD | GA_NO_ENEMY | GA_NO_HIDDEN)


def Guard(btn=None):
	GemRB.GameControlSetTargetMode(TARGET_MODE_DEFEND, GA_NO_SELF | GA_NO_ENEMY | GA_NO_HIDDEN)


def Weapon(which):
	"""Arm quick weapon `which` (0 melee, 1 missile) and pick a target to attack, as the stock
	ActionQWeaponPressed: the quick slot is equipped first when it is not the one in use."""
	pc = _pc()
	if not pc:
		return
	stats = GemRB.GetPCStats(pc)
	if stats and stats["QuickWeaponSlots"][which] not in (0xffff, -1) and GemRB.GetEquippedQuickSlot(pc, 1) != which:
		GemRB.SetEquippedQuickSlot(pc, which, -1)
	GemRB.GameControlSetTargetMode(TARGET_MODE_ATTACK, GA_NO_DEAD | GA_NO_SELF | GA_NO_HIDDEN)
	import DSJog
	DSJog.Tick()   # attackers walk: jogging into reach drops the attack (a quick click beats the next timer tick)
	Update()


def QuickSpell(which):
	pc = _pc()
	if not pc:
		return
	ref = GemRB.GetPCStats(pc)["QuickSpells"][which]
	if ref and GemRB.CheckSpecialSpell(pc, ref) & SP_SILENCE:
		# DS2's refusal (DSUN.EXE file 0x5A182); the engine would spend the memorized spell on nothing
		msg = GemRB.LoadTable("dspspool").GetValue("NO_CAST", "STRREF")
		if msg >= 0:
			GemRB.DisplayString(msg, 0xd7d7be, pc)
		return
	GemRB.SpellCast(pc, -2, which)


def Stop(btn=None):
	GemRB.GameControlSetTargetMode(TARGET_MODE_NONE)
	for pc in GemRB.GetSelectedActors():
		GemRB.ClearActions(pc)
	import DSAttackRepeat
	for pc in range(1, GemRB.GetPartySize() + 1):
		if GemRB.GameIsPCSelected(pc):
			DSAttackRepeat.Forget(pc)


def Pause(btn=None):
	GemRB.GamePause(2, 0)   # toggle


def Abilities(btn=None):
	"""Open (or close) the chooser of the PC's special abilities and psionics (innate spells), a small
	stone window above the bar."""
	win = GemRB.GetView(ABIL_ALIAS)
	if win:
		# close it on the next tick, not inside this press: closed from the button's handler, the
		# next attack-mode click on a creature did nothing (scenario ui_action_bar)
		GemRB.SetTimer(_close_abilities, 1, 0)
		return
	pc = _pc()
	msg = GemRB.GetView("MSGWIN")
	if not pc or not msg:
		return
	import Spellbook
	GemRB.SpellCast(pc, -1, 0)   # reinit the GUI spell list, as the stock action bar does
	stealth = IsThief(pc)
	# a fixed order: GemRB 0.9.6 sorts by memorized slot, and a power paid for again takes the last slot
	spells = sorted(Spellbook.GetUsableMemorizedSpells(pc, IE_SPELL_TYPE_INNATE),
	                key=lambda spell: spell['SpellResRef'].upper())
	# known psionic powers without a ready copy (the pool cannot pay them, DSPsionics): shown disabled
	psp, unpaid = _psionics(pc, spells)
	spells = (spells + unpaid)[:COLS * ROWS - stealth]
	if not spells and not stealth:
		print("[DSActionBar] no special abilities")
	f = msg.GetFrame()
	n = max(1, len(spells) + stealth)
	cols, rows = min(COLS, n), (n + COLS - 1) // COLS
	if psp:
		cols = max(cols, 2)   # room for the "PSP cur/max" line
	top = PSP_H if psp else 0
	w = 2 * PAD + cols * ICON + (cols - 1) * GAP
	h = 2 * PAD + top + rows * ICON + (rows - 1) * GAP
	right = f['x'] + f['w']
	col = GemRB.GetView("PORTWIN")
	if col and not (col.Flags & IE_GUI_VIEW_INVISIBLE):
		c = col.GetFrame()
		if c['x'] < right and c['y'] + c['h'] > f['y'] - h:
			# left of the portrait column: over it, the column hid all but the icons' bottom rows (psionic-power-icons),
			# and it is the front window (DSPortraitColumn._Place focuses it), so a click on a chooser button under it
			# went to the column (task thief-stealth-mode, verifier fail 1)
			right = c['x']
	win = GemRB.CreateView(ABIL_ID, WINDOW_VIEW, {'x': right - w, 'y': f['y'] - h, 'w': w, 'h': h})
	win.AddAlias(ABIL_ALIAS)
	DSUIMix.Frame(win)
	if stealth:
		# first slot: the stealth toggle (button id COLS * ROWS, past the innates' ids)
		b = DSUIMix.LabelledBox(win, COLS * ROWS, BOX_BASE + COLS * ROWS, PAD, PAD, ICON, ICON, "STEALTH")
		b.SetTooltip(STEALTH_TIP)
		b.OnPress(lambda btn: Stealth())
	if psp:
		win.CreateLabel(PSP_ID, PAD, PAD - 4, w - 2 * PAD, PSP_H, "NORMAL", "PSP %d/%d" % psp,
		                IE_FONT_ALIGN_LEFT | IE_FONT_ALIGN_MIDDLE)
	Shown.clear()
	for i, spell in enumerate(spells):
		i += stealth
		x, y = PAD + (i % COLS) * (ICON + GAP), PAD + top + (i // COLS) * (ICON + GAP)
		name = GemRB.GetString(spell['SpellName'])
		icon = spell.get('SpellbookIcon')
		if icon and GemRB.HasResource(icon, RES_BAM):
			b = win.CreateButton(i, x, y, ICON, ICON)
			b.SetSpellIcon(spell['SpellResRef'], 1)
		else:
			# an innate without an icon BAM (the psionic powers have theirs, tools/pregens.py psi_icon):
			# the slot box with its name
			b = DSUIMix.LabelledBox(win, i, BOX_BASE + i, x, y, ICON, ICON, name[:8])
		cost = spell.get('PSP')
		tip = name
		if cost is not None:
			# the cost in the icon's bottom right corner and in the tooltip
			b.SetText(str(cost))
			b.SetFlags(IE_GUI_BUTTON_ALIGN_RIGHT | IE_GUI_BUTTON_ALIGN_BOTTOM, OP_OR)
			tip = "%s: %d PSP" % (name, cost)
			if spell.get('Unpaid'):
				tip += " (Insufficient PSPs: %d left)" % psp[0]
		b.SetTooltip(tip)
		Shown[i] = (spell['SpellResRef'].upper(), cost, not spell.get('Unpaid'), tip)
		if spell.get('Unpaid'):
			for v in (b, win.GetControl(BOX_BASE + i)):
				if v:
					v.SetState(IE_GUI_BUTTON_DISABLED)
		else:
			b.OnPress(lambda btn, idx=spell['SpellIndex']: _cast(idx))


PSP_ID = 40                   # the chooser's "PSP cur/max" label
PSP_H = 30                    # its strip above the icons
Shown = {}                    # chooser button id -> (resref, PSP cost or None, usable, tooltip) (scenario psionics_use_ui)


def _psionics(pc, spells):
	"""-> ((current, max) PSPs or None when the PC knows no psionic power, [the known powers without a ready copy as
	spell dicts marked 'Unpaid']). Puts each psionic power's cost into its dict of `spells` as 'PSP'."""
	import DSPsionics
	costs = DSPsionics.Costs()
	known = DSPsionics._known_powers(pc)
	if not known:
		return None, []
	psp = DSPsionics.GetPSP(pc)
	ready = set()
	for s in spells:
		ref = s['SpellResRef'].upper()
		base = ref[:-1] if ref.endswith(DSPsionics.FAIL) and ref[:-1] in costs else ref   # the check's fail copy
		if base in costs:
			s['PSP'] = DSPsionics.Cost(pc, base)
			ready.add(base)
	unpaid = []
	for ref in known:
		if ref in ready:
			continue
		info = GemRB.GetSpell(ref, 1)
		if info:
			unpaid.append({'SpellResRef': ref, 'SpellName': info['SpellName'], 'SpellbookIcon': info['SpellbookIcon'],
			               'SpellIndex': -1, 'PSP': DSPsionics.Cost(pc, ref), 'Unpaid': True})
	return psp, unpaid


LastStealth = None            # (PC, its modal state just after the last Stealth press) (scenario thief_stealth_backstab)
STEALTH_TIP ="Stealth (Hide in Shadows and Move Silently): a hidden thief's attack from behind is a backstab"


def IsThief(pc):
	"""-> 1 when party member pc has thief levels (single, multi or dual class), else 0. The thief skill
	stats alone don't tell: every actor gets the DEX and race bonuses (.okf/decisions/skill-checks.md)."""
	return int(bool(GemRB.EvaluateString("LevelInClassGT(Player%d,0,4)" % pc)))


def Stealth(pc=None):
	"""Toggle the PC's stealth mode (task thief-stealth-mode), as the stock ActionStealthPressed: GemRB's
	MS_STEALTH runs the Hide action every round (modal.2da, rules.py), and its hidden state is the
	"unaware target" condition of a backstab (Actor::GetBackstabDamage)."""
	from ie_modal import MS_NONE, MS_STEALTH
	GemRB.SetTimer(_close_abilities, 1, 0)   # not inside the press, see Abilities
	pc = pc or _pc()
	if pc and IsThief(pc):
		# the engine's SetModal does not toggle: a second press leaves stealth
		GemRB.SetModalState(pc, MS_NONE if GemRB.GetModalState(pc) == MS_STEALTH else MS_STEALTH)
	if pc:
		global LastStealth
		LastStealth = (pc, GemRB.GetModalState(pc))
		print("[DSActionBar] stealth: PC %d modal state %d, state 0x%x, disabled buttons 0x%x" % (pc, LastStealth[1],
		      GemRB.GetPlayerStat(pc, IE_STATE_ID), GemRB.GetPlayerStat(pc, IE_DISABLEDBUTTON)))


def _cast(index):
	"""Cast the innate of SpellIndex `index` (type * 1000 + spell info index, Spellbook's encoding)."""
	GemRB.SetTimer(_close_abilities, 1, 0)   # not inside the press, see Abilities
	pc = _pc()
	if pc:
		GemRB.SpellCast(pc, index // 1000, index % 1000)


HANDLERS = {
	0: Talk, 1: lambda btn: Weapon(0), 2: lambda btn: Weapon(1), 3: Guard, 4: Abilities,
	5: lambda btn: QuickSpell(0), 6: lambda btn: QuickSpell(1), 7: lambda btn: QuickSpell(2),
	8: Stop, 9: Pause,
}


def ItemName(slot_item):
	"""-> the shown name of an inventory slot item (identified name, else the plain one, else resref)."""
	info = GemRB.GetItem(slot_item["ItemResRef"])
	for key in ("ItemNameIdentified", "ItemName"):
		if info and info[key] not in (-1, 0xffffffff):
			name = GemRB.GetString(info[key])
			if name:
				return name
	return slot_item["ItemResRef"]


def Update():
	"""Refresh the bar for the selected PC: tooltips name its quick weapons and spells; an empty quick
	spell or missile slot is disabled."""
	if not Button(0):
		return
	pc = _pc()
	stats = GemRB.GetPCStats(pc) if pc else None
	for i in BUTTONS:
		tip, enabled = BUTTONS[i][2], bool(pc)
		if stats and i in QSPELLS:
			ref = stats["QuickSpells"][QSPELLS.index(i)]
			spell = GemRB.GetSpell(ref) if ref else None
			enabled = bool(spell)
			if spell:
				tip = "%s: %s" % (tip, GemRB.GetString(spell['SpellName']))
		elif stats and i in QWEAPONS:
			slot = stats["QuickWeaponSlots"][QWEAPONS.index(i)]
			item = GemRB.GetSlotItem(pc, slot, 1) if slot not in (0xffff, -1) else None
			if item:
				tip = "%s: %s" % (tip, ItemName(item))
			elif i == 2:
				enabled = False   # no missile weapon in quick slot 2
		Button(i).SetTooltip(tip)
		for b in _views(GemRB.GetView("MSGWIN"), i):
			b.SetState(IE_GUI_BUTTON_UNPRESSED if enabled else IE_GUI_BUTTON_DISABLED)
		Tips[i] = tip


def Place(msg, dialog):
	"""Lay the bar out at the right end of MSGWIN (DSDialogUI._layout, after it sized the window);
	hidden while a dialog has the panel. -> the width the log's own controls keep clear of (0: none)."""
	if dialog:
		_close_abilities()
	if not msg.GetControl(BASE):
		return 0
	f = msg.GetFrame()
	x0 = f['w'] - W
	for i in BUTTONS:
		frame = {'x': x0 + (i % COLS) * (ICON + GAP), 'y': PAD + (i // COLS) * (ICON + GAP), 'w': ICON, 'h': ICON}
		for b in _views(msg, i):
			b.SetFrame(frame)
			b.SetVisible(not dialog)
	return 0 if dialog else W + GAP


def _close_abilities():
	win = GemRB.GetView(ABIL_ALIAS)
	if win:
		win.Close()


def _selection_changed():
	_orig["SelectionChanged"]()
	_close_abilities()
	Update()


def Open():
	"""Create the bar's buttons in MSGWIN (once) and lay the bottom panel out again."""
	msg = GemRB.GetView("MSGWIN")
	if not msg:
		return
	if not msg.GetControl(BASE):
		for i, (icon, label, tip) in BUTTONS.items():
			if DSUIMix.HasIcon(icon):
				b = msg.CreateButton(BASE + i, 0, 0, ICON, ICON)
				DSUIMix.Icon(b, icon)
			else:
				# DS2: the labelled slot box, on two buttons so a click on its hollow centre counts
				b = DSUIMix.LabelledBox(msg, BASE + i, BOX_BASE + i, 0, 0, ICON, ICON, label)
			b.OnPress(HANDLERS[i])
	import DSDialogUI
	DSDialogUI.Relayout()
	Update()


def Install():
	"""Called by DSUIMix.Install (Game.EnterGame), after DSDialogUI.Install."""
	if "SelectionChanged" not in _orig:
		_orig["SelectionChanged"] = GUICommonWindows.SelectionChanged
		GUICommonWindows.SelectionChanged = _selection_changed
	Open()
