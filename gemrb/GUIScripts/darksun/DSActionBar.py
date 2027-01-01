# Dark Sun port: the action bar (task ui-action-bar; the console's lower button row since ui-hide-and-clay).
#
# Nine sockets with their F key on them (ui_kit DSACT<n>), controls BASE..BASE+8 of the console's button window DSMENU
# (DSMenuButtons); the tenth, pause, is a text button over the log (MSGWIN, DSDialogUI). They act on the first selected
# PC through GemRB's own commands, as the stock ActionsWindow does (target modes, quick slots, SpellCast):
#
#   F1 talk, F2 melee = quick weapon 1, F3 missile = quick weapon 2, F4 guard, F5 special abilities and psionics (a
#   chooser of the PC's innates; a thief's first slot there is the stealth toggle, task thief-stealth-mode),
#   F6-F8 quick spells 1-3, F9 stop, F10 pause
#
# Not the engine's ACTWIN, so ActionsWindow.UpdateActionsWindow never fills it. Quick slots follow the
# selected PC: GUICommonWindows.SelectionChanged (the core calls it by name) is wrapped to refresh the bar.
import GemRB
import GUICommonWindows
import DSUIMix
from GUIDefines import *
from ie_stats import *
from ie_spells import SP_SILENCE
from ie_restype import RES_BAM

BASE = 100                    # the bar's control ids: BASE + i
PAUSE = 9                     # the one button in MSGWIN
SOCK_W, SOCK_H, SOCK_STEP = 38, 62, 42       # ui_kit.ACTION_SIZE
SOCK_X, SOCK_Y = 6, 78        # the first socket's corner in DSMENU
KEY_SINK = 90                 # DSMenuButtons'
# the abilities chooser: a grid of the game's ICONs
BOX_BASE = 120                # the slot box under a labelled button i (DSUIMix.LabelledBox): BOX_BASE + i
ABIL_ALIAS = "DSABIL"
ABIL_ID = DSUIMix.WINDOW_IDS[ABIL_ALIAS]
ICON, GAP, COLS, ROWS = 68, 6, 5, 2
PAD = DSUIMix.RIM
WINDOW_VIEW = 255             # CreateView type of a window (no GUIDefines name)
# what each button does, for its tooltip and the key list (DSHotkeys)
BUTTONS = {
	0: "Talk",
	1: "Attack (melee weapon)",
	2: "Attack (missile weapon)",
	3: "Guard",
	4: "Special abilities and psionics",
	5: "Quick spell 1",
	6: "Quick spell 2",
	7: "Quick spell 3",
	8: "Stop",
	9: "Pause",
}
QSPELLS = (5, 6, 7)
QWEAPONS = (1, 2)
_orig = {}
Tips = {}                     # button -> the tooltip Update gave it (scenario ui_action_bar)


def Button(i):
	"""-> button i of the bar, or None before Open."""
	win = GemRB.GetView("MSGWIN" if i == PAUSE else "DSMENU")
	return win.GetControl(BASE + i) if win else None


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


def Pause(btn=None):
	GemRB.GamePause(2, 0)   # toggle


def Abilities(btn=None):
	"""Open (or close) the chooser of the PC's special abilities and psionics (innate spells), a small
	window above the bar."""
	win = GemRB.GetView(ABIL_ALIAS)
	if win:
		# close it on the next tick, not inside this press: closed from the button's handler, the
		# next attack-mode click on a creature did nothing (scenario ui_action_bar)
		GemRB.SetTimer(CloseAbilities, 1, 0)
		return
	pc = _pc()
	deck = GemRB.GetView("DSMENU")
	if not pc or not deck:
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
	f = deck.GetFrame()
	# Allow an extra row for Pick Lock so thieves retain all nine innate slots.
	n = max(1, len(spells) + 2 * stealth)
	cols, rows = min(COLS, n), (n + COLS - 1) // COLS
	if psp:
		cols = max(cols, 2)   # room for the "PSP cur/max" line
	top = PSP_H if psp else 0
	w = 2 * PAD + cols * ICON + (cols - 1) * GAP
	h = 2 * PAD + top + rows * ICON + (rows - 1) * GAP
	win = GemRB.CreateView(ABIL_ID, WINDOW_VIEW, {'x': f['x'] + f['w'] - w, 'y': f['y'] - h, 'w': w, 'h': h})
	win.AddAlias(ABIL_ALIAS)
	DSUIMix.Frame(win)
	if stealth:
		# first slot: the stealth toggle (button id COLS * ROWS, past the innates' ids)
		b = DSUIMix.LabelledBox(win, COLS * ROWS, BOX_BASE + COLS * ROWS, PAD, PAD + top, ICON, ICON, "STEALTH")
		b.SetTooltip(STEALTH_TIP)
		b.OnPress(lambda btn: Stealth())
		pick = COLS * ROWS + 1
		b = DSUIMix.LabelledBox(win, pick, BOX_BASE + pick, PAD + ICON + GAP, PAD + top, ICON, ICON, "PICK")
		b.SetTooltip("Pick Lock: click a locked door or container")
		b.OnPress(PickLock)
	if psp:
		win.CreateLabel(PSP_ID, PAD, PAD - 4, w - 2 * PAD, PSP_H, "NORMAL", "PSP %d/%d" % psp,
		                IE_FONT_ALIGN_LEFT | IE_FONT_ALIGN_MIDDLE)
	Shown.clear()
	for i, spell in enumerate(spells):
		i += stealth
		slot = i + stealth  # leave the spell control ids unchanged
		x, y = PAD + (slot % COLS) * (ICON + GAP), PAD + top + (slot // COLS) * (ICON + GAP)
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


def PickLock(btn=None):
	GemRB.SetTimer(CloseAbilities, 1, 0)
	pc = _pc()
	if pc and IsThief(pc):
		GemRB.GameControlSetTargetMode(TARGET_MODE_PICK, GA_NO_DEAD | GA_NO_HIDDEN)


def Stealth(pc=None):
	"""Toggle the PC's stealth mode (task thief-stealth-mode), as the stock ActionStealthPressed: GemRB's
	MS_STEALTH runs the Hide action every round (modal.2da, rules.py), and its hidden state is the
	"unaware target" condition of a backstab (Actor::GetBackstabDamage)."""
	from ie_modal import MS_NONE, MS_STEALTH
	GemRB.SetTimer(CloseAbilities, 1, 0)   # not inside the press, see Abilities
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
	GemRB.SetTimer(CloseAbilities, 1, 0)   # not inside the press, see Abilities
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
		tip, enabled = BUTTONS[i], bool(pc)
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
		b = Button(i)
		b.SetTooltip("%s (F%d)" % (tip, i + 1))
		b.SetState(IE_GUI_BUTTON_UNPRESSED if enabled else IE_GUI_BUTTON_DISABLED)
		Tips[i] = tip


def CloseAbilities():
	win = GemRB.GetView(ABIL_ALIAS)
	if win:
		win.Close()


def _selection_changed():
	_orig["SelectionChanged"]()
	CloseAbilities()
	Update()


def _presser(i):
	def press():   # no arguments: GemRB passes a callback only as many as it takes
		DSUIMix.KeyFocus("DSMENU", KEY_SINK)   # the click focused the button: key releases would be lost
		HANDLERS[i](None)
	return press


def Open():
	"""Create the sockets in DSMENU (once); DSDialogUI made the pause button with the log."""
	win = GemRB.GetView("DSMENU")
	if not win:
		return
	for i in range(PAUSE):
		if not win.GetControl(BASE + i):
			b = win.CreateButton(BASE + i, SOCK_X + i * SOCK_STEP, SOCK_Y, SOCK_W, SOCK_H)
			b.SetSprites("DSACT%d" % i, 0, 0, 1, 2, 3)
			b.OnPress(_presser(i))
	Update()


def Install():
	"""Called by DSUIMix.Install (Game.EnterGame), after DSDialogUI.Install and DSMenuButtons."""
	if "SelectionChanged" not in _orig:
		_orig["SelectionChanged"] = GUICommonWindows.SelectionChanged
		GUICommonWindows.SelectionChanged = _selection_changed
	Open()
