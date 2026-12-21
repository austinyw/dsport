"""Generate darksun action.ids / trigger.ids from the IESDP source (ref/iesdp), BG2 numbering.

BG2 numbering keeps NearInfinity/WeiDU decompiles familiar. GemRB binds actions/triggers by *name*,
so any BG2 action GemRB implements works; the ids just define names, signatures and BCS opcode numbers.
Usage: gen_ids.py <out_dir>   (writes into dsport/gemrb/override normally)
"""
import glob, os, re, sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import paths
REF = os.path.join(paths.REF, 'iesdp')


def parse_yml(path):
    """Tiny parser for the IESDP action yml subset we need (top-level keys + params list)."""
    d, params, cur = {}, [], None
    for line in open(path, encoding='utf-8'):
        if line.startswith('desc:'):
            break
        m = re.match(r'^(\w+):\s*(.*)$', line)
        if m:
            d[m.group(1)] = m.group(2).strip()
            continue
        m = re.match(r'^\s+-\s+name:\s*(.*)$', line)
        if m:
            cur = {'name': m.group(1).strip()}; params.append(cur); continue
        m = re.match(r'^\s+(type|ids):\s*(.*)$', line)
        if m and cur is not None:
            v = m.group(2).strip().strip("'\"")
            if m.group(1) == 'type' and v == '0':
                v = 'o'          # IESDP typo: 148.yml (BashDoor) has type '0' for its Object
            cur[m.group(1)] = v
    d['params'] = params
    return d


def actions():
    out = {}
    for p in glob.glob(os.path.join(REF, '_data', 'actions', '*.yml')):
        d = parse_yml(p)
        if d.get('bg2', '0') in ('0', '') or 'n' not in d or 'name' not in d:
            continue
        sig = ','.join(f"{q.get('type', 'i').upper()}:{q['name'].replace(' ', '')}*{q.get('ids', '')}"
                       for q in d['params'])
        out[(int(d['n']), d['name'])] = f"{d['n']} {d['name']}({sig})"
    for n, line in EXTRA_ACTIONS.items():
        out[(n, line.split('(')[0])] = f'{n} {line}'
    return [out[k] for k in sorted(out)]


# GemRB actions outside the BG2 set that we need. Numbers from 400 up: BG2 ends at 351 and GemRB's own
# unhardcoded/shared/gemact.ids (merged in by the engine) uses 392-399; a shared number makes one action run
# as the other.
# RunToPoint: GameControl moves with it when running (AlwaysRun / double click); without it GemRB logs
# "Invalid scripting action: 'runtopoint([0.0])'" and can't run.
# SetDialogueRange (IWD): an actor's extra talk range (GemRB adds it to the 40 px a click-talk needs); not
# used yet, kept for tuning talk distance at our 3x scale.
# DestroyPartyItem (BG1/IWD): GPL TAKE from the party to nowhere; All=0 destroys one item, 1 every match.
# SetGlobalRandom (IWD2 signature): GPL v = RAND(m) too wide to split on; GemRB stores RandomNumValue % (Max-Min+1)
# + Min (Actions.cpp SetGlobalRandom, third int 0). With a third int it stores Roll(Min dice, Max sides, Plus) instead:
# DSCOMBAT rolls each spell's weight with it (tools/dscombat.py), since RandomNumValue is one value per script pass.
# SetGlobalTimerRandom (IWD2/BGEE): GPL clock variable += RAND(m) (e.g. GPL 55@0x0617 LONG+=(gbignum[4], RAND(5))).
# ForceAIScript (BG1/IWD): GPL obj.75 = v (the DS mind) swaps the object's default AI script (actions.mind_actions);
# it takes its target itself, so no ActionOverride clears the target's queue (a GOXY right after keeps running).
# SetAreaScript (BGEE 352): sets a script slot of the sender's area (GemRB Actions.cpp: Map::SetScript); anyone can
# run it, e.g. a harness `do` step clearing an area script. Without the line it failed to parse silently.
# StopMoving (GemRB, BGEE): clears the actor's walk path. ClearActions (and so every new script response) keeps
# the path, and SpellRES waits while InMove() (SpellCore "finish approach"): DSCOMBAT stops first
# (spellres-bout-stuck).
EXTRA_ACTIONS = {400: 'RunToPoint(P:Point*)', 401: 'SetDialogueRange(I:Range*)',
                 402: 'DestroyPartyItem(S:ResRef*,I:All*Boolean)',
                 403: 'SetGlobalRandom(S:Name*,S:Area*,I:Min*,I:Max*,I:Plus*)',
                 404: 'SetGlobalTimerRandom(S:Name*,S:Area*,I:Min*,I:Max*)',
                 405: 'ForceAIScript(S:ScriptFile*,O:Target*,I:Level*)',
                 406: 'SetAreaScript(S:Script*,I:Level*)', 407: 'StopMoving()',
                 408: 'PlaySoundNotRanged(S:Sound*)',
                 # GemRB BitGlobal (Actions.cpp, HandleBitMod): Mode 2 = OR, 4 = NAND (globals.h BitOp).
                 # GPL `v = v | k` / `v = v &~ k` (C.bit_set_actions; DS2 gate flags like gnum[84])
                 409: 'BitGlobal(S:Name*,S:Area*,I:Value*,I:Mode*)',
                 # GemRB Deactivate (BG2 147; Actions.cpp: Scriptable::Hide): a TELEPORT to storage region 255
                 # of an object that comes back later (actions.map_action TELEPORT; Activate shows it again)
                 410: 'Deactivate(O:Object*)',
                 # GemRB GiveObjectGoldGlobal (IWD2; Actions.cpp): adds a variable's value to an actor's gold.
                 # CHANGE_MONEY(var) funds the sender first, since GivePartyGoldGlobal run by an actor gives
                 # at most that actor's gold (actions._money_computed)
                 411: 'GiveObjectGoldGlobal(S:Name*,S:Area*,O:Object*)',
                 # GemRB GlobalSubGlobal (IWD2 merged strings; Actions.cpp): Name -= Name2. GPL `v -= w`
                 # with both variables (actions._addsub; AddGlobals does `+=`)
                 412: 'GlobalSubGlobal(S:Name*,S:Area*,S:Name2*,S:Area2*)',
                 # GemRB ChangeStat (IWD; Actions.cpp): sets (Add 0) or adds to (Add 1) an actor's base stat; it
                 # takes its target itself. GPL REQUEST 5 on an actor adds -0x8000 to its animation id (stat 205):
                 # GemRB masks the id to 16 bits, so that flips to its toggled picture and back (actions.py)
                 413: 'ChangeStat(O:Object*,I:Stat*Stats,I:Value*,I:Add*Boolean)',
                 # ApplySpell by resref under an id of its own (160 holds BG2's ApplySpell(O,I) and ApplySpellRES):
                 # it is in instant.ids, so a dialog's portrait switch (plain/dsrc.portrait_action) runs before the
                 # next page shows, while ApplySpellRES stays a queued action everywhere. GemRB looks a name up
                 # from the end of the table, so "ApplySpell(" finds this line.
                 414: 'ApplySpell(S:RES*,O:Target*)',
                 # GemRB SetRegularNameStrRef (IWD2; Actions.cpp SetRegularName): the short name, which GemRB
                 # prints before a dialog line while TalkCount is 0 (Actor::GetDefaultName); 288 SetName sets the
                 # long one. Both are in instant.ids: a dialog page whose face is not its owner's gets that face's
                 # name, or none (translate/dlgportraits.py, task dialog-second-speaker-name)
                 415: 'SetRegularNameStrRef(O:Object*,I:STRREF*)',
                 # GemRB SetScriptName (Actions.cpp): renames the target. Map::GetActor(name) returns the most
                 # recently created actor of that name, so right after a create it renames the new copy
                 # (instances.name_created_copies; task ds2-createcreature-copy-names)
                 416: 'SetScriptName(O:Object*,S:ScriptName*)',
                 # GemRB SetItemFlags (BGEE; Actions.cpp): sets (Set 1) or clears an inventory item's CRE flags on
                 # the object (none: the sender). DSCOMBAT marks the Hideous fruit undroppable (dscombat.FRUIT)
                 417: 'SetItemFlags(O:Object*,S:Item*,I:Flags*,I:Set*Boolean)'}


def triggers():
    html = open(os.path.join(REF, 'scripting', 'triggers', 'bg2triggers.htm'), encoding='utf-8').read()
    seen, out = set(), []
    for m in re.finditer(r'(0x[0-9A-Fa-f]{4}) ([A-Za-z]+\([^)]*\))', html):
        line = f'{m.group(1).upper().replace("0X", "0x")} {m.group(2)}'
        if line not in seen:
            seen.add(line); out.append(line)
    return out + EXTRA_TRIGGERS


# GemRB triggers (GameScript.cpp, bound by name) that BG2's list lacks. GemRB merges
# unhardcoded/shared/gemtrig.ids over trigger.ids, so every code here must either be free there or carry the
# same trigger: HPLost* take gemtrig's 0x4117-0x4119 (0x40E0 is its NextTriggerObject, which shadowed HPLost).
EXTRA_TRIGGERS = [
    # gemtrig's own code (EE 0x4100 also works since GemRB #2616, on ship-install): the next trigger runs with
    # this object as its Sender. DSCOMBAT tests who stands near its target with it (creature-spell-area-score)
    '0x40E0 NextTriggerObject(O:Object*)',
    '0x4117 HPLost(O:Object*,I:Hit Points*)',
    '0x4118 HPLostGT(O:Object*,I:Hit Points*)',
    '0x4119 HPLostLT(O:Object*,I:Hit Points*)',
    # IWD2's (0x40E9-0x40EB there); GemRB evaluates them for BG2-style classes too (class.ids from tools/rules.py)
    '0x40E3 LevelInClass(O:Object*,I:Level,I:Class*Class)',
    '0x40E4 LevelInClassGT(O:Object*,I:Level,I:Class*Class)',
    '0x40E5 LevelInClassLT(O:Object*,I:Level,I:Class*Class)',
    # IWD2's/BG1's (GemRB: variable & Value != 0; merges Name+Area like Global): bafbuild.ArmSets' atom bits
    '0x40E6 BitCheck(S:Name*,S:Area*,I:Value*)',
    # IWD2's (GemRB ForceMarkedSpell_Trigger: sets the sender's LastMarkedSpell, always true). DSCOMBAT puts
    # ForceMarkedSpell(1) before each HaveSpellRES: GemRB's HaveSpell returns false for a resref while
    # LastMarkedSpell is 0, before it looks at the resref (creature-spell-ai)
    '0x40E7 ForceMarkedSpell(I:Spell*Spell)',
    # PST's (GemRB IsRotation: the actor's orientation == the value, 0 south ... 8 north, clockwise via west).
    # No DS script tests facing; scenarios read a translated Face(n) with it (ds2_request_facing)
    '0x40E8 IsRotation(O:Object*,I:Value*)',
    # IWD2's (GemRB IsPlayerNumber: the object is party member n, matched as PlayerN is). DSRearAttack.py asks
    # "is my target's target me?" with it, Sender-free, from GemRB.EvaluateString (combat-flank-backstab)
    '0x40E9 IsPlayerNumber(O:Object*,I:Value*)',
    # PST's (0x407D there; GemRB PCCanSeePoint: the area's fog-of-war IsVisible at the point, the test GameControl
    # makes before it lets the mouse hover a non-party actor). DSHarness asks it before an aimed creature click,
    # to fail with "target not in sight" rather than "dialog did not start" (harness-click-unseen-target)
    '0x40EA PCCanSeePoint(P:Point*)',
    # DSCOMBAT's enemy tactics (difficulty-smarter-enemies-more-build): AnimState(O,2) is true during a casting time
    # (tactics 7 and 12), IsWeaponRanged(Myself) for archers (tactic 11); GemRB maps both by name
    '0x40EB AnimState(O:Object*,I:State*)',
    '0x40EC IsWeaponRanged(O:Object*)',
]


def objects():
    """Object functions (LastTrigger, LastTalkedToBy, Player1, ...). GemRB binds them by name; the demo's
    object.ids only has Myself, so BCS filters and dialog text using any other one fail to resolve."""
    html = open(os.path.join(REF, 'files', 'ids', 'bg2', 'object.htm'), encoding='utf-8').read()
    text = re.sub(r'<[^>]*>', ' ', html)
    seen, out = set(), []
    for m in re.finditer(r'^\s*(\d+)\s+([A-Za-z][A-Za-z0-9]*)\s*$', text, re.M):
        if m.group(1) not in seen:
            seen.add(m.group(1)); out.append(f'{m.group(1)} {m.group(2)}')
    return out


def saved_triggers():
    """svtriobj.ids: triggers that store their object as the sender's LastTrigger (GemRB TF_SAVED, set when the
    trigger is sent: Scriptable::AddTrigger). Without the file no trigger does, so a region's Entered([ANYONE])
    leaves LastTrigger empty. Only BG2's event triggers (codes below 0x4000): its condition triggers (Exists,
    See, HP, ...) would also overwrite LastTrigger while a translated handler's conditions run."""
    html = open(os.path.join(REF, 'files', 'ids', 'bg2', 'svtriobj.htm'), encoding='utf-8').read()
    text = re.sub(r'<[^>]*>', ' ', html)
    seen, out = set(), []
    for m in re.finditer(r'(0x[0-9A-Fa-f]{4}) ([A-Za-z]+\([^)]*\))', text):
        if int(m.group(1), 16) < 0x4000 and m.group(1).lower() not in seen:
            seen.add(m.group(1).lower()); out.append(f'{m.group(1).lower()} {m.group(2)}')
    return out


if __name__ == '__main__':
    dst = sys.argv[1]
    a, t, o = actions(), triggers(), objects()
    s = saved_triggers()
    open(os.path.join(dst, 'svtriobj.ids'), 'w', newline='\r\n').write('\n'.join(s) + '\n')
    open(os.path.join(dst, 'action.ids'), 'w', newline='\r\n').write('\n'.join(a) + '\n')
    open(os.path.join(dst, 'trigger.ids'), 'w', newline='\r\n').write('\n'.join(t) + '\n')
    open(os.path.join(dst, 'object.ids'), 'w', newline='\r\n').write('\n'.join(o) + '\n')   # no header, like demo's
    print(len(a), 'actions,', len(t), 'triggers,', len(o), 'objects')
