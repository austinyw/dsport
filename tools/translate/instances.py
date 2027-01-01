"""Name-wide actions on objects placed more than once.

DS addresses objects by name: an action on name(-248) acts on every object called 248 (eight cultists
in region 02). The port gives each placement in an area its own script name (actors.instance_name:
DS248, DS248_2, ...; ARE flag AF_NAME_OVERRIDE), and this pass, run on the Stage A sources before they
are compiled, repeats every action whose first argument is "DS<oid>" once per instance. Copies that
name an instance an area does not have do nothing there.

Only action lines are touched (BAF: between RESPONSE and END; dialogs: inside DO ~...~). Triggers on
an object keep the first instance, except a dialog's identity test of its speaker (mark_speakers).

Two size reductions keep DS2 scripts from blowing up (ds2-instance-expansion-size,
ds2-temple-creature-script-size):
1. A ChangeEnemyAlly, ChangeSpecifics or SetGlobal that repeats the last one on its target/variable in
   the same action list, with only comments, SetGlobal, ChangeEnemyAlly and ChangeSpecifics between
   (all instant, none changes another target's EA/Specifics/var), is dropped before expansion.
2. In .baf files, repeated instant actions (especially expanded multi-instance ChangeEnemyAlly,
   ChangeSpecifics, ActionOverride Attack/DestroySelf, OpenDoor, CloseDoor and non-resume SetGlobal)
   across safe blocks (no Die(), no Continue(), no non-instant actions) are factored into BitCheck
   atom blocks at the top of the script (as bafbuild.ArmSets), so each multi-instance expansion is
   emitted once instead of inlined across thousands of unrolled branch blocks.
"""
import collections, glob, math, os, re, zlib

import doors
from translate import core, ds2req

FIRST_ARG = re.compile(r'^(\s*\w+\()"DS(\d+)"(.*)$')
DEDUP_ACT = re.compile(r'^(ChangeEnemyAlly|ChangeSpecifics|SetGlobal)\(("[^"]+")')
KEEPS_STATE = re.compile(r'^(//|SetGlobal\(|ChangeEnemyAlly\(|ChangeSpecifics\()')

# Actions that finish within the tick they are queued in (same set as bafbuild.ONE_TICK, plus
# ChangeSpecifics and MoveViewObject): a BitCheck helper block on the next tick interrupts nothing.
ONE_TICK = {
    'SetGlobal', 'IncrementGlobal', 'SetGlobalTimer', 'SetGlobalRandom', 'SetGlobalTimerRandom',
    'AddGlobals', 'GlobalSubGlobal', 'GlobalBOrGlobal', 'GlobalBAndGlobal', 'GlobalShL', 'GlobalShR', 'ActionOverride', 'CreateCreature', 'CreateCreatureObjectOffset', 'ChangeEnemyAlly',
    'ChangeSpecifics', 'MoveViewObject', 'PlaySound', 'PlaySong', 'SetToken', 'SetTokenGlobal',
    'CreateVisualEffect', 'CreateVisualEffectObject', 'OpenDoor', 'CloseDoor', 'Lock', 'Unlock',
    'SetScriptName',
}
DEFER_DIRECT = re.compile(r'^(ChangeEnemyAlly|ChangeSpecifics|OpenDoor|CloseDoor)\(')
DEFER_OVERRIDE = re.compile(r'^ActionOverride\("DS\d+",(?:Attack|DestroySelf)\(')
DEFER_GLOBAL = re.compile(r'^SetGlobal\("([^"]+)","GLOBAL",')
FRESH_GROUP = re.compile(r'^SetGlobal\("(?:(?:AL|FS)\d+","GLOBAL",0\)|DSPATROL")')
VAR_NAME = re.compile(r'"([^"]+)"')
ATOM_BITS = 31
MAX_ATOM_VARS = 4


CULLED = '@cull'                # = core.CULLED: the destroy of a cull, expanded by reach_culled_copies


# a speaker's own cell mark (bafbuild.cell_blocks): each copy has a block of its own
OWN_CELL = re.compile(r'^\s*ActionOverride\("DS\d+",SetGlobal\("DSCM')
# the two lines of a rename that every copy takes (actions.rename_actions, core.RENAMED_COPIES)
RENAME_COPIES = [(new, re.compile(rf'^(\s*(?:SetScriptName\(|ForceAIScript\("DS{new}",)"DS{old})("(?:,"DS{new})?)(.*)$'))
                 for new, old in core.RENAMED_COPIES.items()]


def _group_target(line):
    # DS1 GPL 203@01a4 walks the remaining 147s. The loop's side change
    # already expands by first argument. Its id stamp takes the target second.
    if core.GAME == 'ds1' and 'ApplySpellRES("DSI00053","DS147")' in line:
        return re.match(r'^(\s*ApplySpellRES\("DSI00053",)"DS(147)"(.*)$', line)
    return FIRST_ARG.match(line)


def expand_line(line, counts):
    if line.endswith((CULLED, ' // range target', ' // current copy')) or OWN_CELL.match(line):
        return [line]
    for new, pat in RENAME_COPIES:
        if m := pat.match(line):        # copy k of the old id becomes copy k of the new one
            a, b, c = m.groups()
            return [line] + [f'{a}_{k}{b}{f"_{k}" if "," in b else ""}{c}' for k in range(2, counts.get(new, 1) + 1)]
    m = _group_target(line)
    if not m or int(m.group(2)) not in counts or m.group(1).strip() == 'SetScriptName(':
        return [line]
    oid = int(m.group(2))
    return [line] + [f'{m.group(1)}"DS{oid}_{k}"{m.group(3)}' for k in range(2, counts[oid] + 1)]


OVERRIDE_TARGET = re.compile(r'^\s*ActionOverride\(("[^"]+"),DestroySelf\(\)\)\s*$')
PLAIN_WRITE = re.compile(r'^\s*(?:Set|Increment)Global\("[^"]*","\w+",-?\d+\)\s*$')


DRAXAN_ATTACK = re.compile(r'^\s*ActionOverride\(("DS212(?:_\d+)?"),Attack\(Player1\)\)$')


def _guarded_runs(lines, stem=None):
    """Split an atom's expanded lines into (extra conditions, lines) blocks. An atom made only of
    ActionOverride("X",DestroySelf()) lines (storage TELEPORT cleanups, one per copy an encounter may have
    created: `ActionOverride("DS433",DestroySelf())`) gets one block per target, guarded by Exists(X): the
    lookup GameScript::ExecuteAction makes first for an override (GetScriptableFromObject, no filter; only a
    dead match is looked up again without the dead, for actions a corpse may not run). An absent target is
    then skipped quietly instead of logging "ActionOverride failed" (DS2 D2RG01's arrival logged 17 on a
    first visit). Destroy-only: Exists is tested when the pass reads the block, before earlier blocks'
    queued actions run, so an atom with any action that could create or move a target stays one unguarded block.
    A write of a variable can't: it gets a block without the guard. One reset of a local beside D2RG01's 17 cleanups
    took the guards of all of them, and their orders to the rooms (DSK01_DS433) went out whether the target was
    there or not."""
    who = [OVERRIDE_TARGET.match(x) for x in lines]
    # D2RG43's TN3259 creates one to five Draxans before scheduling the shared
    # attack for the next pass. Only guard their orders, leaving the interleaved
    # globals and faction changes in place. Don't test same-pass creates here.
    if stem == 'D2RG43' and any(DRAXAN_ATTACK.match(x) for x in lines):
        who = [DRAXAN_ATTACK.match(x) for x in lines]
    elif not any(who) or not all(m or PLAIN_WRITE.match(x) for x, m in zip(lines, who)):
        return [([], lines)]
    runs = []
    for line, m in zip(lines, who):
        name = m and m.group(1)
        if runs and runs[-1][0] == name:
            runs[-1][1].append(line)
        else:
            runs.append((name, [line]))
    return [([f'  Exists({n})'] if n else [], body) for n, body in runs]


def _expand_weight(line, counts):
    m = _group_target(line)
    return counts[int(m.group(2))] if m and int(m.group(2)) in counts else 1


def repeated_allegiance(s, last):
    """True when action `s` (stripped) repeats the ChangeEnemyAlly, ChangeSpecifics or SetGlobal `last`
    holds for its target/variable; updates `last` (cleared by any line that may alter state)."""
    m = DEDUP_ACT.match(s)
    if m:
        key = (m.group(1), m.group(2))
        if last.get(key) == s:
            return True
        last[key] = s
    elif not KEEPS_STATE.match(s):
        last.clear()
    return False


READ_VAR = re.compile(r'(?:\b\w*Global\w*\(|\bBitCheck\w*\(|(?<="GLOBAL",))"([^"]+)"')   # both of GlobalBAndGlobal
READ_OBJ = re.compile(r'\b(Allegiance|Specifics)\(("?)(\w+)\2,')
WRITE_KIND = {'SetGlobal': 'var', 'ChangeEnemyAlly': 'Allegiance', 'ChangeSpecifics': 'Specifics'}


def _guard_reads(trig_lines, stem):
    """What a block's condition reads: ('var', name) for a variable, ('Allegiance'|'Specifics', name) for
    an object's allegiance or specifics (`Myself` is the creature's own name), ('obj', name) for any other
    quoted name (a door's state)."""
    reads = set()
    me = stem.upper() if re.match(r'^DS\d+$', stem, re.I) else None
    for t in trig_lines:
        reads.update(('var', v) for v in READ_VAR.findall(t))
        for kind, _, obj in READ_OBJ.findall(t):
            reads.add((kind, me if obj == 'Myself' and me else obj))
        reads.update(('obj', v) for v in VAR_NAME.findall(t))
    return reads


def _is_deferrable(s, multi_vars, has_dialog=False, reads=()):
    if reads and (m := FIRST_ARG.match(s)) and ('gone', int(m.group(2))) in reads:
        return False                # the block renames that object after its orders (visit_copies)
    if s.endswith(CULLED):          # its place among the block's CreateCreature actions counts
        return False
    # A write to something the block's own condition reads stays inline: deferred to an atom it can
    # be queued behind an earlier atom's non-instant action (DestroySelf, Attack) and land a pass
    # late, so the block matches again and repeats its inline actions (task
    # instances-atoms-queued-guard-writes).
    if reads and (DEFER_DIRECT.match(s) or DEFER_GLOBAL.match(s)):
        m = VAR_NAME.search(s)
        if m and (WRITE_KIND.get(s.split('(')[0], 'obj'), m.group(1)) in reads:
            return False
    if DEFER_DIRECT.match(s):
        if has_dialog and s.startswith(('OpenDoor(', 'CloseDoor(')):
            return False
        return True
    if DEFER_OVERRIDE.match(s):
        if has_dialog and 'DestroySelf(' in s:
            return False
        return True
    if has_dialog:
        return False
    m = DEFER_GLOBAL.match(s)
    if m:
        v = m.group(1)
        # a new road group's state (patrol.fresh_group) must be written before its CreateCreature, not a pass later
        if FRESH_GROUP.match(s):
            return False
        # DS_OTHER1 (the OTHER register, core.OTHER1_GLOBAL) stays with its SET_OTHER: deferred behind
        # an OpenDoor in GPL 56's door handler (DS25), its atom pass left the follower idle after the
        # door opened (scenario follow_opens_door)
        if not v.startswith(('PA', 'PW', 'IX', 'AS')) and v != 'DS_OTHER1' and v not in multi_vars:
            return True
    return False


# area scripts whose init is one pass (bafbuild.ONE_PASS)
ONE_PASS_AREAS = {'D2RG01', 'D2RG32', 'D2RG36', 'D2RG3B', 'D2RG3D', 'D2RG3E'}
INIT_BLOCK = re.compile(r'^IF\n(?:  (?!Global\("PD).*\n)*  Global\("P(D[12]RG\w\w)","GLOBAL",(\d+)\)\n(?:  .*\n)*THEN\n  RESPONSE #100\n((?:    .*\n)*?)END$', re.M)
REMOVAL = re.compile(r'\s*ActionOverride\("DS\d+",DestroySelf\(\)\)$')
FADE_IN = re.compile(r'\s*(?:MoveViewObject|FadeFromColor)\(')


def _removals_apart(part, counts, stem):
    """A block of a one-pass init -> the same block with its removals of creatures in blocks of their own, each under
    Exists(target) as an atom's (_guarded_runs): the init's last block fades in, so no atom takes them, and an atom would
    run a pass after the fade. All blocks have the same triggers and run in the same pass, where the FadeToColor at the
    init's start (behind a cut: bafbuild.queue_holds) holds every write until its end. Order: what the block did before, the removals, the fade and the end."""
    if part[0] != 'block' or not any(re.match(rf'  Global\("P{stem}","GLOBAL",\d+\)$', t) for t in part[1]) or not any(map(REMOVAL.match, part[3])):
        return [part]
    _, trig, resp, acts, end = part
    go_on = '    Continue()'
    gone = [a for a in acts if REMOVAL.match(a)]
    rest = [a for a in acts if a not in gone and a != go_on]
    at = next((i for i, a in enumerate(rest) if FADE_IN.match(a)), len(rest))
    out = [('block', trig, resp, rest[:at] + [go_on], end)] if at else []
    for guard, body in _guarded_runs([x for a in gone for x in expand_line(a, counts)]):
        out += [('raw', ['']), ('block', trig[:-1] + guard + trig[-1:], resp, body + [go_on], end)]
    if rest[at:] or go_on not in acts:
        out += [('raw', ['']), ('block', trig, resp, rest[at:], end)]
    return out


def _impossible_hunt(part):
    """GPL 245 forks again on status and presence after earlier tests of the
    same actors. Reject a response only if every alternative of a clause is
    negated by a mandatory test in this very block, before any actions run."""
    if part[0] != 'block' or not any(',Attack(Player1))' in a for a in part[3]):
        return False
    tests = iter(line.strip() for line in part[1][1:-1])  # between IF and THEN
    required, clauses = set(), []
    for test in tests:
        if test.startswith('OR('):
            clause = [next(tests, '') for _ in range(int(test[3:-1]))]
            if any(t.startswith('NextTriggerObject(') for t in clause):
                return False
            clauses.append(clause)
        elif test.startswith('NextTriggerObject('):
            next(tests, None)  # its Range is evaluated on another actor
        elif test.lstrip('!').startswith(('HPLT(', 'StateCheck(', 'InMyArea(', 'Global(')):
            required.add(test)
    opposite = {t[1:] if t.startswith('!') else '!' + t for t in required}
    return bool(required & opposite) or any(opposite.issuperset(c) for c in clauses)


_FLAG_RESET_PAIR = re.compile(
    r'(?m)^    SetGlobal\("(L\d{3}F\d{2})","GLOBAL",0\)\n(?=    SetGlobal\("\1","GLOBAL",1\)$)')


def _tyr_followers(part):
    """The Tyr init, move trigger and patrol leaders can issue FOLLOW before
    GPL 305 creates DS365's group. Their tests are stable across Continue.
    Keep the globals unconditional and leave stops after same-pass creates
    inline, since Exists would run before the queued creates."""
    if part[0] != 'block':
        yield part
        return
    kind, trig, resp, acts, end = part
    if '  Global("GF690","GLOBAL",0)' not in trig or any('CreateCreature("D1C00514"' in a for a in acts):
        yield part
        return
    remaining = []
    for line in acts:
        m = re.fullmatch(r'\s*ActionOverride\("(DS514|DS504|DS509)",StopMoving\(\)\)', line)
        if m:
            guarded = trig[:-1] + [f'  Exists("{m.group(1)}")', trig[-1]]
            yield kind, guarded, resp, [line, '    Continue()'], end
        else:
            remaining.append(line)
    yield kind, trig, resp, remaining, end


def _factor_baf(text, counts, stem):
    """Factor repeated instant actions in a BAF script into top-of-script BitCheck atom blocks,
    expanding multi-instance actions only once per atom (or inline in unfactored/unsafe blocks)."""
    # Split into header/inter-block lines and IF...END blocks.
    parts = []          # ('raw', [lines]) or ('block', pre_lines, trig_lines, resp_header, act_lines)
    raw = []
    state = 'raw'       # 'raw' | 'trig' | 'act'
    trig, resp_hdr, acts = [], '', []
    for line in text.split('\n'):
        s = line.strip()
        if state == 'raw':
            if s == 'IF':
                if raw:
                    parts.append(('raw', raw))
                    raw = []
                trig = [line]
                state = 'trig'
            else:
                raw.append(line)
        elif state == 'trig':
            if s.startswith('RESPONSE #'):
                resp_hdr = line
                acts = []
                state = 'act'
            else:
                trig.append(line)
        else:
            if s == 'END':
                parts.append(('block', trig, resp_hdr, acts, line))
                state = 'raw'
            else:
                acts.append(line)
    if raw:
        parts.append(('raw', raw))
    if state != 'raw':
        # Unclosed block (should not happen); fall back to simple expansion.
        return None
    if core.GAME == 'ds2' and stem in ('DS433', 'DS434', 'DS465', 'DS467'):
        parts = [p for p in parts if not _impossible_hunt(p)]
    if stem in ONE_PASS_AREAS:
        parts = [q for part in parts for q in _removals_apart(part, counts, stem)]
    if core.GAME == 'ds2' and stem in ('D2RG34', 'D2RG3400', 'DS365', 'DS366', 'DS496', 'DS501', 'DS502', 'DS503'):
        parts = [q for part in parts for q in _tyr_followers(part)]
    if stem == 'D2RG01':
        # GPL 48 also stores a returning encounter copy. After the DestroySelf
        # removals split off, its two orders share a Continue block of their own.
        storage = ['    ActionOverride("DS133",MakeGlobal())',
                   '    ActionOverride("DS133",Deactivate(Myself))', '    Continue()']
        for i, part in enumerate(parts):
            if part[0] == 'block' and part[3] == storage:
                kind, trig, resp, acts, end = part
                parts[i] = (kind, trig[:-1] + ['  Exists("DS133")'] + trig[-1:], resp, acts, end)

    # Deduplicate each block's action list and collect deferrable actions across safe blocks.
    block_info = {}     # part_idx -> (safe, deduped_lines, multi_vars)
    occ = collections.defaultdict(set)
    for idx, part in enumerate(parts):
        if part[0] != 'block':
            continue
        _, btrig, _, bacts, _ = part
        deduped, last = [], {}
        for line in bacts:
            s = line.strip()
            if s.startswith('//'):
                deduped.append(line)
                continue
            if not repeated_allegiance(s, last):
                deduped.append(line)
        real = [l.strip() for l in deduped if l.strip() and not l.strip().startswith('//')]
        has_die = any('Die()' in t for t in btrig)
        has_dialog = any('StartDialog' in a or 'Dialogue(' in a for a in real)
        # a block of a unit that keeps one pass together (bafbuild.idle_lead): what its Continue() blocks queued
        # may still run on the next tick, and an atom block would stop it
        one_pass = any('"DSIDLE"' in t for t in btrig)
        safe = not has_die and not one_pass and all(a.split('(')[0] in ONE_TICK for a in real)
        # Skip factoring any variable referenced more than once in this block's actions
        # (e.g. written twice with different values, or modified by IncrementGlobal).
        var_counts = collections.Counter()
        for a in real:
            if a.startswith(('SetGlobal(', 'IncrementGlobal(', 'AddGlobals(', 'GlobalSubGlobal(', 'BitGlobal(',
                             'GlobalBOrGlobal(', 'GlobalBAndGlobal(', 'GlobalShL(', 'GlobalShR(')):
                m = VAR_NAME.search(a)
                if m:
                    var_counts[m.group(1)] += 1
        multi_vars = {v for v, c in var_counts.items() if c > 1}
        reads = _guard_reads(btrig, stem)
        reads.update(('gone', int(m.group(1))) for m in map(GONE_LINE.match, real) if m)
        block_info[idx] = (safe, deduped, multi_vars, has_dialog, reads)
        if safe:
            seen_in_block = set()
            for a in real:
                if a not in seen_in_block and _is_deferrable(a, multi_vars, has_dialog, reads):
                    seen_in_block.add(a)
                    occ[a].add(idx)

    # Group actions that appear in the exact same set of safe blocks into atoms.
    atoms = collections.defaultdict(list)
    for a, ps in occ.items():
        if len(ps) >= 3:
            atoms[frozenset(ps)].append(a)
    gain = {}
    for ps, arms in atoms.items():
        w = sum(_expand_weight(a, counts) for a in arms)
        g = w * (len(ps) - 1) - (w + 7)
        if g > 12:
            gain[ps] = g
    kept = sorted(gain, key=lambda ps: -gain[ps])[:ATOM_BITS * MAX_ATOM_VARS]
    if not kept:
        # No profitable atoms: just emit deduplicated + expanded blocks.
        out = []
        for idx, part in enumerate(parts):
            if part[0] == 'raw':
                out.extend(part[1])
            else:
                _, btrig, rhdr, _, end_line = part
                deduped = block_info[idx][1]
                out.extend(btrig)
                out.append(rhdr)
                for line in deduped:
                    s = line.strip()
                    if s and not s.startswith('//'):
                        out.extend(expand_line(line, counts))
                    else:
                        out.append(line)
                out.append(end_line)
        return '\n'.join(out)

    kept.sort(key=lambda ps: min(ps))
    is_creature = bool(re.match(r'^DS\d+$', stem, re.I))
    scope = 'LOCALS' if is_creature else 'MYAREA'
    var_prefix = 'IX' if is_creature else f'IX{stem}_'
    atom_slot = {}      # ps -> (var_idx, bit)
    for i, ps in enumerate(kept):
        atom_slot[ps] = (i // ATOM_BITS, 1 << (i % ATOM_BITS))
    n_vars = (len(kept) + ATOM_BITS - 1) // ATOM_BITS
    factored_map = {}   # action_str -> ps
    for ps in kept:
        for a in atoms[ps]:
            factored_map[a] = ps

    # Build top-of-script BitCheck helper blocks.
    helpers = [f'// shared instant/expanded action atoms ({len(kept)} atoms, {n_vars} var(s), instances.py)']
    for ps in kept:
        vi, bit = atom_slot[ps]
        vname = f'{var_prefix}{vi}'
        check = f'  BitCheck("{vname}","{scope}",{bit})'
        lines = [exp for a in atoms[ps] for exp in expand_line('    ' + a, counts)]
        for guard, body in _guarded_runs(lines, stem):
            helpers += ['', 'IF', check] + guard + ['THEN', '  RESPONSE #100'] + body + ['    Continue()', 'END']
    for vi in range(n_vars):
        vname = f'{var_prefix}{vi}'
        helpers += ['', 'IF', f'  !Global("{vname}","{scope}",0)', 'THEN', '  RESPONSE #100',
                    f'    SetGlobal("{vname}","{scope}",0)', '    Continue()', 'END']
    helpers.append('')

    # Emit script: leading comments stay at the very top, then helpers, then blocks.
    out = []
    inserted = False
    for idx, part in enumerate(parts):
        if part[0] == 'raw':
            out.extend(part[1])
            continue
        if not inserted:
            out.extend(helpers)
            inserted = True
        _, btrig, rhdr, _, end_line = part
        safe, deduped, multi_vars, has_dialog, reads = block_info[idx]
        out.extend(btrig)
        out.append(rhdr)
        if not safe:
            for line in deduped:
                s = line.strip()
                if s and not s.startswith('//'):
                    out.extend(expand_line(line, counts))
                else:
                    out.append(line)
        else:
            masks = collections.defaultdict(int)
            for line in deduped:
                s = line.strip()
                if not s or s.startswith('//'):
                    out.append(line)
                    continue
                ps = factored_map.get(s)
                if ps is not None and idx in ps and _is_deferrable(s, multi_vars, has_dialog, reads):
                    vi, bit = atom_slot[ps]
                    masks[vi] |= bit
                    continue
                out.extend(expand_line(line, counts))
            for vi in sorted(masks):
                out.append(f'    SetGlobal("{var_prefix}{vi}","{scope}",{masks[vi]})')
        out.append(end_line)
    text = '\n'.join(out)
    # DS2 camp fight-over: factoring out the attack makes two writes adjacent
    # after bafbuild.drop_dead_sets. Keep both until the atom masks are fixed.
    return _FLAG_RESET_PAIR.sub('', text) if core.GAME == 'ds2' else text


SELF_CREATE = re.compile(r'^(\s*)ActionOverride\("DS(\d+)",(CreateCreatureObjectOffset\("D1C(\d{5})",Myself,\[0\.0\]\))\)$')
OVERRIDE_ON = re.compile(r'^\s*ActionOverride\("DS(\d+)",(?:CreateCreatureObjectOffset|DestroySelf)\(')


def self_create_first(text, counts, stem):
    """A TRANSFORM of the script's own object (actions.py: ActionOverride on the sender, which GemRB appends to
    the sender's own queue, behind the rest of the response) -> the plain CreateCreatureObjectOffset, so the new
    creature exists for the response's later actions on it (GPL 97 in DS280.baf: ChangeEnemyAlly/ChangeSpecifics
    on DS224; task transform-queue-order). Only when the object is placed once (sender_copy_first does
    a multiply placed one, after its overrides are repeated for the other instances) and the new name is not itself replaced or removed
    in that response (DS365 -> 366 while 366 -> 501: a later ActionOverride("DS366",DestroySelf()) must still find
    the old 366, not the new one) or the sender's own name (DS139 -> 139)."""
    m = re.fullmatch(r'DS(\d+)', stem or '', re.I)
    if not m or int(m.group(1)) in counts or 'CreateCreatureObjectOffset("D1C' not in text:
        return text
    own = int(m.group(1))
    lines = text.split('\n')
    start = None
    for i, line in enumerate(lines):
        s = line.strip()
        if s.startswith('RESPONSE #'):
            start = i + 1
        elif s == 'END' and start is not None:
            resp = range(start, i)
            touched = {int(o.group(1)) for j in resp for o in [OVERRIDE_ON.match(lines[j])] if o}
            for j in resp:
                c = SELF_CREATE.match(lines[j])
                if c and int(c.group(2)) == own and int(c.group(4)) not in touched | {own}:
                    lines[j] = c.group(1) + c.group(3)
            start = None
    return '\n'.join(lines)


def sender_copy_first(text, counts, stem):
    """self_create_first for an object placed more than once, run on the expanded text: every copy shares the
    script, so the copy that runs the response is known only by its name. The creates leave the response for one
    Continue() block per copy above it, guarded with the same condition + Name("DS<n>_<k>",Myself): that copy's own
    create is the plain action (first in its queue, the response's actions follow behind it), the other copies get
    their ActionOverride as before. Done only when the response acts on the new creature after the create (DS1
    DS67/DS68 -> 138: ActionOverride("DS138",Attack(Player1)); task transform-queue-order-multi) and does not
    name it before."""
    m = re.fullmatch(r'DS(\d+)', stem or '', re.I)
    if not m or int(m.group(1)) not in counts or 'CreateCreatureObjectOffset("D1C' not in text:
        return text
    own = int(m.group(1))
    names = [f'DS{own}'] + [f'DS{own}_{k}' for k in range(2, counts[own] + 1)]
    lines, out, i = text.split('\n'), [], 0
    while i < len(lines):
        if lines[i].strip() != 'IF':
            out.append(lines[i]); i += 1
            continue
        end = next(j for j in range(i, len(lines)) if lines[j].strip() == 'END')
        block, i = lines[i:end + 1], end + 1
        out += _sender_copy_blocks(block, own, names) or block
    return '\n'.join(out)


def _sender_copy_blocks(block, own, names):
    """The blocks that replace one IF..END `block` (sender_copy_first), or None to keep it."""
    resp = [j for j, line in enumerate(block) if line.strip().startswith('RESPONSE #')]
    if len(resp) != 1:
        return None
    first = next((j for j in range(resp[0], len(block)) for c in [SELF_CREATE.match(block[j])]
                  if c and int(c.group(2)) == own), None)
    if first is None:
        return None
    c = SELF_CREATE.match(block[first])
    new, create = f'"DS{int(c.group(4))}"', c.group(3)
    moved = [f'{c.group(1)}ActionOverride("{n}",{create})' for n in names]
    after = first + len(names)
    touched = {int(o.group(1)) for line in block[resp[0]:] for o in [OVERRIDE_ON.match(line)] if o}
    if block[first:after] != moved or int(c.group(4)) in touched | {own} or \
            any(new in line for line in block[resp[0]:first]) or not any(new in line for line in block[after:]):
        return None
    out = []
    for n, line in zip(names, moved):
        out += block[:resp[0] - 1] + [f'  Name("{n}",Myself)'] + block[resp[0] - 1:resp[0] + 1]
        out += [c.group(1) + create] + [x for x in moved if x != line] + [c.group(1) + 'Continue()', 'END', '']
    return out + block[:first] + block[after:]


GONE_LINE = re.compile(r'SetScriptName\("DS(\d+)","DS\1_GONE"\)')


LOOP_BLOCK = re.compile(r'^IF\n(.*?)^THEN\n *RESPONSE #100\n(.*?)^END', re.S | re.M)
RESUME_LOOP = re.compile(r'SetGlobal\("(P\w+)","(GLOBAL|LOCALS|MYAREA)",(\d+)\)  // resume: loop')


def replace_loops(text):
    """{oid: [(head, rest, action lines)]} of the loops in BAF `text` that replace every object `oid` one after
    another (GPL 119@0x0ff2: WHILE RANGE(gname[5], NUMTONAME(lnum[0])) != 999: TRANSFORM ..): the blocks that test
    InMyArea("DS<oid>"), destroy it and resume the loop. head: the triggers before that test, rest: from it on."""
    out = collections.defaultdict(list)
    for cond, resp in LOOP_BLOCK.findall(text) if '// resume: loop' in text else ():
        if 'DestroySelf()' not in resp or not RESUME_LOOP.search(resp):
            continue
        lines = [x.strip() for x in cond.splitlines()]
        for i, x in enumerate(lines):
            m = re.fullmatch(r'InMyArea\("DS(\d+)"\)', x)
            if m and f'ActionOverride("DS{m.group(1)}",DestroySelf())' in resp and \
                    not lines[i - 1].startswith('OR('):
                out[int(m.group(1))].append((tuple(lines[:i]), tuple(lines[i:]), [r.strip() for r in resp.splitlines()]))
    return dict(out)


AWAY_GUARD = re.compile(r'!Name\("DS\d+_AWAY",Myself\)(?:\s+!Global\("TNOWN","LOCALS",\d+\))+')  # core.away_guard


def visit_copies(text, loops, names):
    """BAF `text` of a creature with replace_loops `loops`, made to take every copy of the object, one per pass, as
    DS does. The translated loop leaves after one pass (the walk knows the object as gone, env['_gone']), and it
    looks for the name DS<oid> only. So:
    - a pass renames its object to DS<oid>_GONE after the orders to it: the next one can't find it again while
      it still walks;
    - at the resume point the pass leaves to, the pass repeats while a living DS<oid> is there;
    - before both, a corpse named DS<oid> gives up the name (it hides living copies), and when no DS<oid> is left
      the next living DS<oid>_<k> (placed, or renamed by name_created_copies; k up to names(oid)) takes it.
    These blocks go to the top, before the resume points' own."""
    out = []
    away = sorted(set(AWAY_GUARD.findall(text)))         # not for the copy sent away under another name

    def block(cond, acts):
        out.extend(['IF', *(f'  {c}' for c in cond), 'THEN', '  RESPONSE #100', *(f'    {a}' for a in acts), 'END', ''])

    def heads(hs):              # those that differ in the resume point only, as one
        at = collections.defaultdict(list)
        for h in dict.fromkeys(hs):
            at[h[1:]].append(h[0])
        for rest, first in at.items():
            yield ([f'OR({len(first)})'] if len(first) > 1 else []) + first + list(rest)

    for oid, blocks in sorted(loops.items()):
        me = f'DS{oid}'
        gone = f'SetScriptName("{me}","{me}_GONE")'
        kill = f'ActionOverride("{me}",DestroySelf())'
        text = re.sub(rf'^( *){re.escape(kill)}$', lambda m: f'{m.group(0)}\n{m.group(1)}{gone}', text, flags=re.M)
        passes = collections.defaultdict(list)          # the resume point a pass leaves to -> (rest, actions) per head
        for _, rest, acts in blocks:
            passes[next(m.groups() for m in map(RESUME_LOOP.match, acts) if m)].append((rest, acts))
        again = [(f'Global("{v}","{scope}",{n})', 'ActionListEmpty()', *away) for v, scope, n in passes]
        for head in heads([h for h, _, _ in blocks] + again):
            block(head + [f'InMyArea("{me}")', f'StateCheck("{me}",2048)'], [gone])
            for k in range(2, names(oid) + 1):
                n = _name(oid, k)
                block(head + [f'!InMyArea("{me}")', f'InMyArea("{n}")', f'!StateCheck("{n}",2048)'],
                      [f'SetScriptName("{n}","{me}")', 'Continue()'])
        for head in heads(again):
            for same in passes.values():
                # one block per roll, also when the rolls leave to one resume point: their common actions alone lost the
                # clone of the Skull Temple's fall (GPL 119@0x1038), and a missed roll left the loop with Tari standing
                rolls = collections.defaultdict(list)
                for rest, acts in same:
                    rolls[tuple(x for x in rest if x.lstrip('!').startswith('RandomNum'))].append((rest, acts))
                for _, alike in sorted(rolls.items(), key=lambda r: -sum(not x.startswith('!') for x in r[0])):
                    rest, acts = alike[0]
                    # not what one head's actions alone do (the counts of the object before); the last block of a random
                    # choice is its else (two rolls could miss both, and the resume point would go on)
                    acts = [x for x in acts if all(x in other for _, other in alike)]
                    block(head + [x for x in rest if not x.startswith('!RandomNum')],
                          [y for x in acts for y in ((x, gone) if x == kill else (x,))])
    i = text.index('IF\n') if text.startswith('IF\n') else text.index('\nIF\n') + 1
    return text[:i] + '// the loops below take every copy of their object (instances.visit_copies)\n' + \
        '\n'.join(out) + '\n' + text[i:]


PLAIN_CREATE = re.compile(r'^(\s*)CreateCreature(?:ObjectOffset|ImpassableAllowOverlap)?\("D1C(\d{5})"')


def _name(oid, k):
    return f'DS{oid}' if k == 1 else f'DS{oid}_{k}'      # = actors.instance_name


def _baf_lists(text):
    """The action lists (stripped lines between RESPONSE and END) of BAF `text`."""
    lists, acts = [], None
    for line in text.split('\n'):
        s = line.strip()
        if s.startswith('RESPONSE #'):
            acts = []
            lists.append(acts)
        elif s == 'END':
            acts = None
        elif acts is not None:
            acts.append(s)
    return lists


def created_copies(text):
    """{oid: most plain creates of D1C<oid> in one action list of BAF `text`}."""
    most = collections.Counter()
    for acts in _baf_lists(text):
        for oid, c in collections.Counter(int(m.group(2)) for m in map(PLAIN_CREATE.match, acts) if m).items():
            most[oid] = max(most[oid], c)
    return most


def ordered_oids(text):
    """Objects an action of BAF `text` names as its first argument ("DS<oid>"), renames left out."""
    return {int(f.group(2)) for acts in _baf_lists(text) for s in acts
            if (f := FIRST_ARG.match(s)) and f.group(1).strip() != 'SetScriptName('}


TRIGGER_OBJ = re.compile(r'"DS(\d+)"')


PASS_BLOCKS = re.compile(r'^// resume point [^\n]*' + re.escape(core.OBJECT_PASS) + r'\n(?:(?!// ).*\n?)*', re.M)
IS_HERE = re.compile(r'^  InMyArea\("DS(\d+)"\)\n  !StateCheck\("DS\1",2048\)\n(?:  IsActive\("DS\1"\)\n)?', re.M)
NOT_HERE = re.compile(r'^  OR\([23]\)\n  !InMyArea\("DS(\d+)"\)\n  StateCheck\("DS\1",2048\)\n'
                      r'(?:  !IsActive\("DS\1"\)\n)?', re.M)


def pass_copies(text, names):
    """BAF `text` with the tests of its object loop passes (core.OBJECT_PASS: `RANGE(gname[5], NUMTONAME(gnum[34])) <
    999`) made to see every copy of the object, as DS's do: one is here when DS<oid> or a copy DS<oid>_<k>, k up to
    names(oid), is. "None is here" repeats its triggers for each name; "one is here" is a block per name, each
    after the test that the names before it are not here, so that one block runs. The passes are no reason
    then to leave the created copies without names of their own (trigger_oids, renamed_oids)."""
    def test(m, name, here):                          # the triggers of match `m` for another name, or their opposite
        t = m.group(0).replace(f'"DS{m.group(1)}"', f'"{name}"')
        if here:
            return t
        lines = [x.strip() for x in t.splitlines()]
        return f'  OR({len(lines)})\n' + ''.join(f'  {x[1:] if x[0] == "!" else "!" + x}\n' for x in lines)

    def block(m):
        cond, rest = m.group(1), m.group(2)
        cond = NOT_HERE.sub(lambda t: ''.join(t.group(0).replace(f'"DS{t.group(1)}"', f'"{_name(int(t.group(1)), k)}"')
                                              for k in range(1, names(int(t.group(1))) + 1)), cond)
        out = ['']
        at = 0
        for t in IS_HERE.finditer(cond):
            oid = int(t.group(1))
            alts = [''.join(test(t, _name(oid, j), False) for j in range(1, k)) + test(t, _name(oid, k), True)
                    for k in range(1, names(oid) + 1)]
            out = [o + cond[at:t.start()] + x for o in out for x in alts]
            at = t.end()
        return '\n'.join(f'IF\n{o}{cond[at:]}THEN\n{rest}END\n' for o in out)
    return PASS_BLOCKS.sub(lambda p: re.sub(r'^IF\n(.*?)^THEN\n(.*?)^END\n', block, p.group(0), flags=re.S | re.M), text)


def trigger_oids(text):
    """Objects a trigger (IF ... THEN) of BAF `text` names ("DS<oid>"), but for the passes of an object loop, which
    see the copies too (pass_copies)."""
    if core.OBJECT_PASS in text:
        text = PASS_BLOCKS.sub(lambda p: NOT_HERE.sub('', IS_HERE.sub('', p.group(0))), text)
    out, cond = set(), False
    for line in text.split('\n'):
        s = line.strip()
        if s == 'IF':
            cond = True
        elif s == 'THEN':
            cond = False
        elif cond:
            out.update(int(o) for o in TRIGGER_OBJ.findall(s))
    return out


HERE_TEST = re.compile(r'^(?:InMyArea|IsActive|Exists)\("DS(\d+)"\)$|^!StateCheck\("DS(\d+)",2048\)$')


def here_only(text):
    """Objects the triggers of BAF `text` ask one thing only: is it here and alive."""
    here, other, cond = set(), set(), False
    for line in text.split('\n'):
        s = line.strip()
        if s in ('IF', 'THEN'):
            cond = s == 'IF'
        elif cond and (m := HERE_TEST.match(s)):
            here.add(int(m[1] or m[2]))
        elif cond:
            other.update(int(o) for o in TRIGGER_OBJ.findall(s))
    return here - other


def _ordered_after(acts, oid):
    """True if a line after the list's first create of `oid` has "DS<oid>" as its first argument."""
    first = next(i for i, s in enumerate(acts) if (m := PLAIN_CREATE.match(s)) and int(m.group(2)) == oid)
    numbered = f'ActionOverride("DS{oid}_'          # the copies by their numbers (renameloop.WHOLE)
    return any((f := FIRST_ARG.match(s)) and int(f.group(2)) == oid and f.group(1).strip() != 'SetScriptName('
               or s.strip().startswith(numbered) for s in acts[first + 1:])


def renamed_oids(text, tested=frozenset()):
    """Objects whose created copies BAF `text` renames: created more than once in one action list, and ordered
    after the creates in that list (D2RG43's elementals) or, if no trigger tests the object (`tested`), in any
    list of the script (D2RG33's camp slavers 205, created in one block and ordered to attack in others). DS2's still
    objects (doors.SLEEPERS) always: a dialog's TRANSFORM wakes them all (region 32's two statues 6540, GPL
    139@0x0354; task ds2-sleeping-objects-other-regions)."""
    still = set().union(*doors.SLEEPERS.values()) if core.GAME == 'ds2' else set()
    anywhere, out = (ordered_oids(text) - tested) | still, set()
    # GPL 142 creates the three reinforcements, but GPL 133 in the area
    # script is what orders them individually after combat.
    if core.GAME == 'ds2' and 'D2RG3204:' in text and 204 not in tested:
        anywhere.add(204)
    for acts in _baf_lists(text):
        n = collections.Counter(int(m.group(2)) for m in map(PLAIN_CREATE.match, acts) if m)
        out |= {oid for oid, c in n.items() if c > 1 and (oid in anywhere or _ordered_after(acts, oid))}
    for lists in _one_pass_lists(text):
        n = set()
        for acts in lists:
            made = collections.Counter(int(m.group(2)) for m in map(PLAIN_CREATE.match, acts) if m)
            n |= {oid for oid, c in made.items() if c > 1}
        out |= {oid for oid in n if _ordered_after([a for acts in lists for a in acts], oid)}
    return out


def _one_pass_lists(text):
    """The action lists of each unit of a one-pass init (ONE_PASS_AREAS), which run in one pass: the creates of an IF
    stand in a block of their own, the orders behind its ENDIF in a later one (GPL 244@0x020d: five Yuan-ti 461)."""
    units = collections.defaultdict(list)
    for m in INIT_BLOCK.finditer(text):
        if m[1] in ONE_PASS_AREAS:
            units[m[1], m[2]].append(m[3].split('\n'))
    return units.values()


def copies_made(text, tested=frozenset()):
    """{oid: copies BAF `text` renames (most in one list), 0 if it creates the oid without renaming}."""
    renamed = renamed_oids(text, tested)
    return {oid: (c if oid in renamed else 0) for oid, c in created_copies(text).items()}


def area_facts(src, areas):
    """{area: (formerly blocked by triggers, most copies made)}. Creature scripts can run in any area.
    Compare the old naming rule with unrestricted naming here, before action expansion and submap splitting."""
    per_area, other = collections.defaultdict(list), set()
    for p in glob.glob(os.path.join(src, 'baf', '*.baf')):
        stem = os.path.splitext(os.path.basename(p))[0].upper()
        with open(p, encoding='utf-8') as f:
            text = f.read()
        area = stem if stem in areas else stem[:-2] if stem[:-2] in areas else None
        if area:
            per_area[area].append(text)
        else:
            other |= trigger_oids(text) - set(replace_loops(text)) - here_only(text)
    out = {}
    for area in areas:
        tested = frozenset(other.union(*(trigger_oids(x) for x in per_area[area])))
        made, blocked = {}, set()
        for x in per_area[area]:
            copies = copies_made(x)
            if tested.intersection(copies):
                blocked.update({o for o, n in copies.items() if n and o in tested} - renamed_oids(x, tested))
            for oid, c in copies.items():
                made[oid] = max(made.get(oid, 0), c)
        if blocked:
            print(f'  created copies tested in {area}: {sorted(blocked)}')
        out[area] = (blocked, made)
    return out


def local_counts(counts, placed, made):
    """The instance counts for an area's scripts (placed: the area's placements, made: area_facts): an object
    they create has the area's placements plus its renamed copies, not the game-wide count, so their orders
    name only actors that exist there. D2RG33's camp creates one slaver 201 and three 205; the game-wide counts
    (2 and 3, from other areas) made orders to DS201_2, which D2RG33 never has (task ds2-rg33-camp-copy-orders)."""
    out = dict(counts)
    for oid, c in made.items():
        n = placed.get(oid, 0) + c
        if n > 1:
            out[oid] = n
        else:
            out.pop(oid, None)
    return out


def name_created_copies(text, counts, kind, placed=None, tested=frozenset()):
    """An action list that creates the same CRE more than once (D2RG43's init: three D1C00428) gets one script
    name per copy, as placements do: every created copy is named DS<oid> by its CRE, and GemRB's object lookup
    by name reaches one actor only, so the original's one order to all of object 428 reached one copy. Right
    after its create, copy k is renamed to the next instance name after the `placed` placements of the script's
    area (SetScriptName("DS<oid>",...): Map::GetActor returns the most recently created actor of a name, the new
    copy). The instance expansion then repeats each order for all names, with `counts` from local_counts. Which
    oids are renamed: renamed_oids (ordered after the creates in the list, or anywhere in the script).
    copy_tests extends their triggers and forward_copy_deaths forwards their deaths.
    Creates inside an ActionOverride run on another queue, after the list, and are left alone (tasks
    ds2-createcreature-copy-names, ds2-rg33-camp-copy-orders)."""
    if kind != 'baf' or placed is None or 'CreateCreature' not in text:
        # a dialog's area (its placements) is unknown: a name could clash with a placed copy
        return DO_LIST.sub(_immune_reply, text) if ds2req.DEF17 in text else text
    ordered = renamed_oids(text, tested)
    lines, out, acts = text.split('\n'), [], None
    for line in lines:
        s = line.strip()
        if acts is None:
            out.append(line)
            if s.startswith('RESPONSE #'):
                acts = []
            continue
        if s == 'END':
            out += _name_copies(acts, counts, placed, ordered) + [line]
            acts = None
        else:
            acts.append(line)
    if acts is not None:
        out += acts
    return '\n'.join(out)


def _name_copies(acts, counts, placed, ordered):
    n = collections.Counter(int(m.group(2)) for m in map(PLAIN_CREATE.match, acts) if m)
    # only copies the script orders: a copy nobody addresses keeps the shared name (D2RG4502's umber hulks 404)
    multi = {oid for oid, c in n.items() if c > 1 and oid in ordered}
    acts = _immune_copies(acts, {oid for oid, c in n.items() if c > 1} - multi)
    if not multi:
        return acts
    made, out = collections.Counter(), []
    for line in acts:
        out.append(line)
        c = PLAIN_CREATE.match(line)
        if c and int(c.group(2)) in multi:
            oid = int(c.group(2))
            made[oid] += 1
            k = placed.get(oid, 0) + made[oid]
            if k > 1:
                out.append(f'{c.group(1)}SetScriptName("DS{oid}","{_name(oid, k)}")')
            continue
        f = FIRST_ARG.match(line)
        if f and made[int(f.group(2))] and f.group(1).strip() != 'SetScriptName(':
            oid = int(f.group(2))
            out += [f'{f.group(1)}"{_name(oid, j)}"{f.group(3)}'
                    for j in range(counts.get(oid, 1) + 1, placed.get(oid, 0) + made[oid] + 1)]
    return out


DO_LIST = re.compile(r'(?<= DO ~\n)(.*?)(?=\n\s*~)', re.S)       # the actions of one dialog reply


def _immune_reply(m):
    """_immune_copies for the creates of a reply (GPL 189: the guards 249 and 250, three each)."""
    acts = m[1].split('\n')
    n = collections.Counter(int(c.group(2)) for c in map(PLAIN_CREATE.match, acts) if c)
    return '\n'.join(_immune_copies(acts, {oid for oid, c in n.items() if c > 1}))


def _immune_copies(acts, oids):
    """Defense code 17 (ds2req.DEF17) is a field of the record all copies of an object share. The copies of `oids`,
    created in the list `acts`, keep one script name, which finds the newest one: each gets the spell at its create."""
    line_of = lambda oid: f'ActionOverride("DS{oid}",ApplySpellRES("{ds2req.DEF17}",Myself))'
    oids = {oid for oid in oids if any(a.strip() == line_of(oid) for a in acts)}
    out = []
    for line in acts:
        c = PLAIN_CREATE.match(line)
        if c and int(c.group(2)) in oids:
            out += [line, c.group(1) + line_of(int(c.group(2)))]
        elif not any(line.strip() == line_of(oid) for oid in oids):
            out.append(line)
    return out


def area_placements(src):
    """{area script name: {oid: placements}} from <src>/areas/*.yaml (the actors list)."""
    out = {}
    for p in glob.glob(os.path.join(src, 'areas', '*.yaml')):
        with open(p, encoding='utf-8') as f:
            t = f.read()
        sec = t.split('\nactors:', 1)[1].split('\nregions:', 1)[0] if '\nactors:' in t else ''
        s = re.search(r'^script: "(\w+)"', t, re.M)          # DS2: D24300.yaml holds area script D2RG43
        out[(s.group(1) if s else os.path.splitext(os.path.basename(p))[0]).upper()] = collections.Counter(
            int(m) for m in re.findall(r'^\s*- \{"oid": (\d+)', sec, re.M))
    return out


def script_area(stem, areas):
    """The area whose own (D2RG43) or region (D2RG4305) script `stem` is, or None."""
    s = stem.upper()
    return areas.get(s) if s in areas else areas.get(s[:-2]) if len(s) > 2 else None


WALKER_PART = re.compile(r'^(?=// DS\d+ (?:enters|steps in)$)', re.M)


def walker_copies(text, stem, placed, made):
    """A move box's creature script (bafbuild.creature_script; task move-box-creature-walkers) names each creature
    by its first copy. -> (the script with the parts of a creature that has more copies in this area once per
    copy, {its creatures}): the copy that stepped in is known, so the orders are its own and are not expanded.
    A creature with several copies registers no handler: T<letter><oid> and OR<oid> are shared, so one guard at the
    box would send every guard away (task gap-trigger-one-copy)."""
    head, *parts = WALKER_PART.split(text)
    out, walkers = [head], set()
    for part in parts:
        oid = int(re.match(r'// DS(\d+)', part)[1])
        walkers.add(oid)
        n = placed.get(oid, 0) + made.get(oid, 0)
        if n > 1:
            part = re.sub(rf'^( *)(SetGlobal\("(?:T[A-Z]|OR){oid}",.*)$', r'\1// not for one copy: \2', part, flags=re.M)
        out.append(part)
        for k in range(2, n + 1):
            p = part.replace(f'"DS{oid}"', f'"DS{oid}_{k}"').replace(f'"MB{oid}"', f'"MB{oid}_{k}"')
            p = p.replace(f'// DS{oid} ', f'// DS{oid}_{k} ', 1)
            out.append(re.sub(rf'"(P{stem}_{oid})(?=["_])', rf'"\1_{k}', p))
    return ''.join(x if x.endswith('\n') else x + '\n' for x in out), walkers


def hitter_copies(text, counts):
    """Remember which corpse handed off the resume point. A location alone cannot target
    GetStat, ForceAIScript or Attack. lostpass also translates Name for its stand-in."""
    def expand(m):
        block = m[0]
        mark = re.search(r'(Note|Dying)Hitter\((\d+),(\w+)\)', block)
        if not mark:
            return block
        mode, oid, pc = mark.groups()
        count = counts.get(int(oid), 1)
        if count == 1:
            return block.replace(f'    {mark[0]}\n', '') if mode == 'Note' else block.replace(mark[0], f'LastHitter("DS{oid}")')
        out = []
        for k in range(1, count + 1):
            name = f'"{_name(oid, k)}"'
            which = f'Global("{pc}K","GLOBAL",{k})'
            guard, value = (f'Name({name},Myself)', 'Set' + which) if mode == 'Note' else (which, f'LastHitter({name})')
            out.append(block.replace('IF\n', f'IF\n  {guard}\n', 1).replace(mark[0], value))
        return '\n\n'.join(out)

    return LOOP_BLOCK.sub(expand, text)


def _grate_attack(text, actor):
    """GPL 313@0988. Only the attacked grate can resume the roll. On death
    its area inherits that copy's pending work, including its picture target.
    lostpass converts the dying actor's Name test to the corpse index."""
    def split(m):
        block = m[0]
        if '"PA5870_1' not in block and '"F7_5870"' not in block:
            return block
        blocks = []
        for k in range(1, 8):  # six placements plus GPL 313's replacement for 5869
            name = _name(5870, k)
            copy = block.replace('PA5870_1', f'PA5870_1C{k}').replace('F7_5870', 'F7_' + name[2:])
            if actor:
                copy = copy.replace('IF\n', f'IF\n  Name("{name}",Myself)\n', 1)
            else:
                # Already targeted, like the RANGE in GPL 319 (expand_line).
                copy = copy.replace('ChangeStat("DS5870",205,-32768,1)',
                                    f'ChangeStat("{name}",205,-32768,1) // range target')
            blocks.append(copy)
        return '\n\n'.join(blocks)
    return LOOP_BLOCK.sub(split, text)


def expand_text(text, counts, kind, stem='', placed=None, facts=None, names=None):
    """facts: the script's area's (blocked, made) from area_facts; without them this text's own. names: oid -> the
    most instance names an area has of it, for visit_copies (None: not in this game)."""
    if core.GAME == 'ds2' and stem == 'DS204' and kind == 'baf':
        # Handler numbers differ on partial builds. GPL 133's death path
        # still orders the whole group, but combat survivors start separately.
        walk = re.search(r'handler (\d+) of object 204: GPL 147@0x01ae', text)
        gone = re.search(r'handler (\d+) of object 204: GPL 23@0x002f', text)
        if walk and gone:
            start = f'Global("TN204","GLOBAL",{walk[1]})'
            end = f'Global("TN204","GLOBAL",{gone[1]})'
            text = text.replace(f'  {start}\n',
                                f'  OR(2)\n  {start}\n  Global("TN204","LOCALS",{walk[1]})\n'
                                f'  !Global("TN204","LOCALS",{gone[1]})\n')
            text = text.replace(end, f'Global("TN204","LOCALS",{gone[1]})')
    if core.GAME == 'ds2' and kind == 'baf' and stem in ('DS5870', 'D2RG34', 'D23401'):
        text = _grate_attack(text, stem == 'DS5870')
    if kind == 'baf' and placed is not None:
        _, made = facts or (frozenset(), copies_made(text))
        here = local_counts(counts, placed, made)
        if WALKER_PART.search(text):
            text, walkers = walker_copies(text, stem, placed, made)
            here = {o: c for o, c in here.items() if o not in walkers}
    else:
        here = counts
        loops = replace_loops(text) if kind == 'baf' and names else {}
        if loops:
            text = visit_copies(text, loops, names)
            here = {o: c for o, c in counts.items() if o not in loops}      # its orders are to the copy at hand
    if 'DyingHitter(' in text or 'NoteHitter(' in text:
        text = hitter_copies(text, counts)
    text = name_created_copies(text, here, kind, placed)
    text = _expand_text(text, here, kind, stem)
    return sender_copy_first(ring_walks(text), counts, stem) if kind == 'baf' else text


MADE_BY_PARTY = re.compile(r'^\s*CreateCreatureObjectOffset\("D[12]C0*(\d+)",Player1,\[(-?\d+)\.(-?\d+)\]\)$')
NAMED = re.compile(r'^\s*SetScriptName\("DS(\d+)","(DS\d+_\d+)"\)$')
TO_PARTY = re.compile(r'^(\s*ActionOverride\("(DS\d+(?:_\d+)?)",)MoveToObject\(Player1\)\)$')
RING = [(round(112 * math.cos(i * math.pi / 8)), round(84 * math.sin(i * math.pi / 8))) for i in range(16)]


def ring_walks(text):
    """An action list that makes creatures around Player1, sends them to him and starts a script dialog (GPL 171's
    ambush, D1RG14: eleven) sends each to its own spot of a ring around him, the free one nearest to its side. The
    walks begin when the dialog ends, with its invisible narrator still beside Player1: the path search of
    MoveToObject must end on Player1's own spot, finds no way, and every walk ended at once (task
    ds1-orders-lost-at-creation). MoveToObjectFollow does bring them, but the crowd closes the last steps to each
    other and every search then goes over the whole map (about a second a tick; with the ring 2 ms)."""
    if 'StartDialogOverride(' not in text or 'MoveToObject(Player1)' not in text:
        return text
    lines, start = text.split('\n'), None
    for i, line in enumerate(lines):
        if line.strip().startswith('RESPONSE #'):
            start = i + 1
        elif line == 'END' and start is not None:
            if any('StartDialogOverride(' in x for x in lines[start:i]):
                lines[start:i] = _ring_list(lines[start:i])
            start = None
    return '\n'.join(lines)


def _ring_list(acts):
    side, first, last, free, out = {}, {}, None, list(RING), []      # first: where the copy that keeps DS<oid> was made
    for line in acts:
        if m := MADE_BY_PARTY.match(line):
            last = f'DS{m.group(1)}'
            side[last] = int(m.group(2)), int(m.group(3))
            first.setdefault(last, side[last])
        elif (m := NAMED.match(line)) and last == f'DS{m.group(1)}':
            side[m.group(2)], side[last] = side[last], first[last]
        elif (m := TO_PARTY.match(line)) and any(side.get(m.group(2), ())) and free:
            x, y = side[m.group(2)]
            d = math.hypot(x / 112, y / 84)
            spot = min(free, key=lambda p: math.hypot(p[0] - x / d, p[1] - y / d))
            free.remove(spot)
            line = f'{m.group(1)}MoveToObjectOffset(Player1,[{spot[0]}.{spot[1]}]))'
        out.append(line)
    return out


def _expand_text(text, counts, kind, stem):
    if kind == 'baf':
        text = self_create_first(text, counts, stem)
        factored = _factor_baf(text, counts, stem)
        if factored is not None:
            return factored
    out, in_act, last = [], False, {}
    pending = set()
    for line in text.split('\n'):
        s = line.strip()
        if kind == 'baf':
            if s.startswith('RESPONSE #'):
                in_act = True; last.clear()
            elif s == 'END':
                in_act = False
            elif in_act and not s.startswith('//'):
                if not repeated_allegiance(s, last):
                    out.extend(expand_line(line, counts))
                continue
        else:
            if not in_act and 'DO ~' in line and not re.search(r'DO ~.*~', line):
                in_act = True; last.clear()
                pending.clear()
            elif in_act and s.startswith('~'):
                in_act = False
            elif in_act:
                # A dialog queues TRANSFORM on each old actor. Give those actors a
                # turn before looking up a replacement (G0590001). A direct create
                # would spawn extra copies at the speaker for absent instances.
                if pending and (target := FIRST_ARG.match(s)) and int(target[2]) in pending:
                    out.append(line[:len(line) - len(line.lstrip())] + 'SmallWait(2)')
                    pending.clear()
                    last.clear()
                if (create := SELF_CREATE.match(s)) and int(create[2]) != int(create[4]):
                    pending.add(int(create[4]))
                if not repeated_allegiance(s, last):
                    out.extend(expand_line(line, counts))
                continue
        out.append(line)
    return '\n'.join(out)


CULL_LINE = re.compile(r'^(\s*)ActionOverride\("DS(\d+)",DestroySelf\(\)\)' + CULLED + '$')
CULL_ACT = re.compile(r'^(\s*)ActionOverride\("DS(\d+)",(IncrementGlobal\(.*\))\)$')
CULL_ARG = 'SetGlobal("GN004","GLOBAL",'        # gnum[4], the argument of the cull routine GPL 74@0x016a
CREATE_TOKEN = re.compile(rb'CreateCreature\w*\("D1C(\d{5})"|RESPONSE #|DO ~')
MAX_SHARED = 16         # copies sharing one name a cull reaches, half of DS's creature cap (GPL 191-200: 30 to 33)
MAX_INLINE = 100000     # lines a dialog may grow by; above, its culls are finished by the area script


def _scan_culls(path):
    """(culled oids, {oid: most creates of it in one action list}) of a source file."""
    with open(path, 'rb') as f:
        b = f.read()
    culled = {int(o) for o in re.findall(rb'"DS(\d+)",DestroySelf\(\)\)' + CULLED.encode(), b)}
    most, here = collections.Counter(), collections.Counter()
    for m in CREATE_TOKEN.finditer(b):
        if m.group(1) is None:
            here.clear()
        else:
            o = int(m.group(1))
            here[o] += 1
            most[o] = max(most[o], here[o])
    return culled, most


def by_size(paths, chunks=64):
    """`paths` in lists of about equal bytes, the largest first: by count alone DS1's four dialogs of 90 MB came into
    neighbouring lists and one worker held up the others (stage-a-serial-steps)."""
    size = {p: os.path.getsize(p) for p in paths}
    full, out, n = sum(size.values()) / chunks, [[]], 0
    for p in sorted(paths, key=lambda p: (-size[p], p)):
        if out[-1] and n + size[p] > full:
            out.append([]); n = 0
        out[-1].append(p); n += size[p]
    return out


def _scan_chunk(paths):
    return [_scan_culls(p) for p in paths]


def cull_facts(paths, areas, facts, pool=None):
    """{culled oid: (names, shared)}: names, the most instance names (DS<oid>, DS<oid>_2, ..) an area has, placed
    or renamed (name_created_copies); shared, how many copies may share the name DS<oid> beside the one a lookup
    finds: the creates of every file (the most in one action list each), up to MAX_SHARED."""
    if pool:
        scans = [x for got in pool.map(_scan_chunk, by_size(paths)) for x in got]
    else:
        scans = [_scan_culls(p) for p in paths]
    out = {}
    for oid in sorted(set().union(*(c for c, _ in scans))):
        names = max((n[oid] + facts[a][1].get(oid, 0) for a, n in areas.items()), default=1)
        out[oid] = (max(1, names), min(MAX_SHARED, sum(m[oid] for _, m in scans)))
    return out


def _peel(oid, copies, acts=()):
    """Actions that destroy up to `copies` actors named DS<oid>, each after running `acts`: the newest is renamed
    (SetScriptName, at once) and addressed by its new name, then the next one answers to DS<oid>. A name of its
    own per copy: an override on a corpse goes to a living actor of the same name (CheckDeadException), so on
    DS<oid> itself the copy behind a corpse would run `acts` twice. And of its own per object: the copies of the
    object culled just before still stand, and where they are newer they would take this one's destroy."""
    return [x for k in range(1, copies + 1) for x in (
        f'SetScriptName("DS{oid}","DS{oid}_CULL{k}")',
        *(f'ActionOverride("DS{oid}_CULL{k}",{a})' for a in (*acts, 'DestroySelf()')))]


def reach_culled_copies(text, counts, culls, kind):
    """The culls of `text` (lines marked CULLED) made to reach every copy of their object, as DS's cull loop does
    -> (text, sweeps). A name reaches one actor, the newest, so the destroy is repeated on every instance name
    and on each of the copies that share the name DS<oid> (_peel). What a copy runs before its destroy
    (actions.cull_overrides: the counts) is repeated with it.
    A dialog that would grow by over MAX_INLINE lines (G1200001: the cull ends each of 45,000 paths) destroys
    the placed copies only and leaves the rest to the area script (sweep_blocks): it sets DSCULL to the number
    (_sweep_id) of what to finish, the pairs (oid, copies its list creates after the cull). sweeps: those sets."""
    if CULLED not in text:
        return text, set()
    lines = text.split('\n')
    todo = collections.Counter(int(m.group(2)) for m in map(CULL_LINE.match, lines) if m)
    sweep = kind == 'd' and sum(n * 2 * culls[o][1] for o, n in todo.items()) > MAX_INLINE
    out, sweeps, acts = [], set(), None
    for line in lines:
        s = line.strip()
        if acts is None:
            out.append(line)
            if s.startswith('RESPONSE #') if kind == 'baf' else 'DO ~' in line and not re.search(r'DO ~.*~', line):
                acts = []
        elif s == 'END' if kind == 'baf' else s.startswith('~'):
            out += _reach_list(acts, counts, culls, sweep, sweeps) + [line]
            acts = None
        else:
            acts.append(line)
    out += acts or []
    return '\n'.join(x[:-len(CULLED)] if x.endswith(CULLED) else x for x in out), sweeps


def _reach_list(acts, counts, culls, sweep, sweeps):
    culled = {int(m.group(2)) for m in map(CULL_LINE.match, acts) if m}
    if not culled:
        return acts
    creates = [(i, int(m.group(2))) for i, m in enumerate(map(PLAIN_CREATE.match, acts)) if m]
    args = [i for i, a in enumerate(acts) if a.strip().startswith(CULL_ARG)]
    drop = set(args[:-1]) if sweep and sum('"GN004"' in a for a in acts) == len(args) else ()   # overwritten
    runs, done, out, left = collections.defaultdict(list), {}, [], set()
    for i, line in enumerate(acts):
        if i in drop:
            continue
        out.append(line)
        a = CULL_ACT.match(line)
        if a and int(a.group(2)) in culled:
            oid = int(a.group(2))
            runs[oid].append(a.group(3))
            if not sweep and culls[oid][1]:
                out.pop()                       # _peel has it
            out += [f'{a.group(1)}ActionOverride("{_name(oid, k)}",{a.group(3)})'
                    for k in range(counts.get(oid, 1) + 1, culls[oid][0] + 1)]
            continue
        m = CULL_LINE.match(line)
        if not m:
            continue
        pad, oid = m.group(1), int(m.group(2))
        names, shared = culls[oid]
        after = [j for j, o in creates if o == oid and j > i]
        before = [j for j, o in creates if o == oid and j < i]
        if done.get(oid, -2) >= max(before, default=-1):         # culled already, no new copy since
            out.pop()
            continue
        done[oid] = i
        if not sweep and shared:
            out[-1:] = [pad + x for x in _peel(oid, shared + 1, runs[oid])]
        placed = counts.get(oid, 1)
        out += [f'{pad}ActionOverride("{_name(oid, k)}",DestroySelf())'
                for k in range(2, (placed if sweep else max(placed, names)) + 1)]
        if sweep:
            if shared or names > placed:
                left.add((oid, len(after)))
    if left:
        sweeps.add(frozenset(left))
        out.append(f'{pad}SetGlobal("DSCULL","GLOBAL",{_sweep_id(left)})')
    return out


def _sweep_id(left):
    """The DSCULL value of a set of (oid, copies created after) pairs: a hash, as each dialog is expanded alone."""
    return zlib.crc32(repr(sorted(left)).encode()) % 0x7fffffff + 1


def sweep_blocks(sweeps, culls, placed, made, counts):
    """BAF blocks for an area's own script that finish a dialog's cull (reach_culled_copies): the renamed copies
    of the area, then those that share the name DS<oid>. The `new` newest copies were created after the cull in
    the dialog's list: they are renamed aside first and get the name back. At the top of the script, so
    before a handler of the area creates new copies. The last block ends the pass: a culled copy raises its flag
    (GF429) on its own next turn, which comes after the area's, and a respawn handler that reads it in this pass
    would take it as 0 and drop the respawn (scenario cull_flag_before_respawn)."""
    out, flags = [], collections.defaultdict(set)
    for left in sweeps:
        for pair in left:
            flags[pair].add(_sweep_id(left))

    def is_set(ids):
        return ([f'OR({len(ids)})'] if len(ids) > 1 else []) + [f'Global("DSCULL","GLOBAL",{i})' for i in sorted(ids)]

    def block(cond, acts, more=True):
        out.extend(['IF', *(f'  {c}' for c in cond), 'THEN', '  RESPONSE #100', *(f'    {a}' for a in acts),
                    *(['    Continue()'] if more else []), 'END', ''])
    for oid in sorted({o for o, _ in flags}):
        me, keep = f'DS{oid}', f'DS{oid}_KEEP'
        for k in range(counts.get(oid, 1) + 1, placed.get(oid, 0) + made.get(oid, 0) + 1):
            block(is_set(set().union(*(i for (o, _), i in flags.items() if o == oid))) + [f'Exists("{_name(oid, k)}")'],
                  [f'ActionOverride("{_name(oid, k)}",DestroySelf())'])
        for new in sorted(n for o, n in flags if o == oid):
            block(is_set(flags[oid, new]) + [f'Exists("{me}")'],
                  [f'SetScriptName("{me}","{keep}")'] * new
                  + _peel(oid, culls[oid][1])
                  + [f'SetScriptName("{keep}","{me}")'] * new)
    block(['!Global("DSCULL","GLOBAL",0)'], ['SetGlobal("DSCULL","GLOBAL",0)'], more=False)
    return out


def add_sweeps(src, areas, facts, counts, culls, sweeps):
    """Prepend sweep_blocks to every area's own script (which area a dialog runs in is not known here; a flag set
    in one must not wait for another) -> lines added."""
    added = 0
    for area, placed in areas.items() if sweeps else ():
        p = os.path.join(src, 'baf', f'{area}.baf')
        if not os.path.exists(p):
            continue
        with open(p, encoding='utf-8') as f:
            t = f.read()
        blocks = sweep_blocks(sweeps, culls, placed, facts[area][1], counts)
        with open(p, 'w', encoding='utf-8', newline='\n') as f:
            f.write('\n'.join(blocks) + '\n' + t)
        added += len(blocks)
    return added


SPEAKER_NAME = re.compile(r'\bName\("DS(\d+)",Myself\)')
ID_VAR = 'DSOID'                # LOCALS of a creature: the DS object id it is a placement of (id_block)
SPEAKER_ID = re.compile(rf'\bGlobal\("{ID_VAR}","LOCALS",(\d+)\)')


def mark_speakers(text, oids):
    """Dialog `text` with the speaker's identity test Name("DS<oid>",Myself), true for the first placement only,
    turned into a test of the mark that every placement's script sets (id_block), for the objects `oids`; and the
    objects whose mark it reads (also from an earlier pass: a partial Stage A keeps other regions' dialogs). One
    trigger for one trigger: an OR over the names (49 copies of DS1 object 2006) would multiply the big dialogs."""
    text = SPEAKER_NAME.sub(lambda m: f'Global("{ID_VAR}","LOCALS",{m.group(1)})' if int(m.group(1)) in oids
                            else m.group(0), text)
    return text, {int(o) for o in SPEAKER_ID.findall(text)}


def markable(src, counts):
    """The objects of `counts` whose placements all run <src>/baf/DS<oid>.baf, which can set the mark. Not the ones
    a script renames to another object (core.RENAMED_IDS, RENAMED_COPIES): their name is their identity."""
    fixed = core.renamed_ids() | set(core.RENAMED_FROM if core.GAME == 'ds1' else core.renamed_copies().values())
    return frozenset(o for o in counts if o not in fixed and os.path.exists(os.path.join(src, 'baf', f'DS{o}.baf')))


def id_block(oid):
    """BAF block of creature oid's script: every copy notes once which object it is. It is the script's first block,
    so the mark is there from the copy's first script pass, also in a game saved before the mark existed."""
    return (f'// every placement of object {oid} knows its id: dialogs test it (instances.mark_speakers)\n'
            f'IF\n  !Global("{ID_VAR}","LOCALS",{oid})\nTHEN\n  RESPONSE #100\n'
            f'    SetGlobal("{ID_VAR}","LOCALS",{oid})\n    Continue()\nEND\n\n')


def add_id_blocks(src, oids):
    """Prepend id_block to the script of each object whose mark a dialog reads -> lines added."""
    added = 0
    for oid in sorted(oids):
        p = os.path.join(src, 'baf', f'DS{oid}.baf')
        if not os.path.exists(p):
            continue                        # a dialog kept from another build, its creature not in this one
        with open(p, encoding='utf-8') as f:
            t = f.read()
        if f'SetGlobal("{ID_VAR}",' in t:
            continue                        # marked already (a rerun on the same sources)
        block = id_block(oid)
        with open(p, 'w', encoding='utf-8', newline='\n') as f:
            f.write(block + t)
        added += block.count('\n')
    return added


def copy_tests(text, copies):
    """Extend tests on newly numbered objects. A BAF condition is a conjunction of OR clauses.
    Keep tests of the same actor together, even when distributed over several clauses."""
    def variants(cond, acts, oid):
        obj = f'"DS{oid}"'
        names = [f'"{_name(oid, k)}"' for k in range(1, copies[oid] + 1)]
        follow = f'MoveToObjectFollow({obj})'
        # GPL 133@0047 changes the id without changing the script name.
        # Include that change in both the witness and its complement, so
        # the next pass can find a different survivor or leave the loop.
        draxan = core.GAME == 'ds2' and oid == 204 and 'Global("PU2975_' in cond
        if draxan:
            import objid
            converted = f'CheckStat({obj},205,{objid.STAT})'
        lines = iter(cond.splitlines())
        clauses, tests, required = [], [], set()
        # Mark only the predicates that need the same witness. In a mixed condition an
        # independently expanded OR or negative clause must retain every name.
        target = '"@copy@"'
        simple = ('Exists(', 'Name(', 'AttackedBy(')
        if f'See({obj})' not in cond:
            simple += ('Range(',)
        for line in lines:
            m = re.fullmatch(r'\s*OR\((\d+)\)', line)
            group = [next(lines) for _ in range(int(m[1]))] if m else [line]
            hits = [x.strip() for x in group if obj in x]
            if not hits:
                clauses.append(group)
                continue
            # None matches: require the entire negative alternative for every copy.
            if all(x.startswith(('!', 'StateCheck(')) and not x.startswith('!StateCheck(') for x in hits):
                if draxan and f'!IsActive({obj})' in hits:
                    group.append('  ' + converted)
                for name in names:
                    clauses.append([x.replace(obj, name) for x in group])
            elif all(x.startswith(simple) for x in hits):
                clauses.append([x.replace(obj, name) for x in group for name in (names if obj in x else [obj])])
            else:
                if draxan and f'IsActive({obj})' in hits:
                    clauses.append(['  !' + converted.replace(obj, target)])
                    hits.append('!' + converted)
                tests.extend(x for x in hits if x not in tests)
                if not m:
                    required.update(hits)
                clauses.append([x.replace(obj, target) for x in group])
        body = ''.join((f'  OR({len(c)})\n' if len(c) > 1 else '') + '\n'.join(c) + '\n' for c in clauses)
        if not tests:
            yield body, acts
            return
        if follow in acts:
            tests.append(f'!StateCheck({obj},2048)')
            required.add(tests[-1])
            body += f'  !StateCheck({target},2048)\n'
        # Select the first matching actor. Leave the final alternative unguarded so a disjunction
        # with another condition can still succeed when no copy exists.
        prior = ''
        for name in names:
            guard = '' if name == names[-1] else ''.join(
                f'  {t.replace(obj, name)}\n' for t in tests if t not in required)
            # The follower and location lookup take this one target. Orders to the group
            # keep the base name for expand_line, including orders in another block.
            actions = acts.replace(follow, follow.replace(obj, name) + ' // range target')
            if draxan:
                actions = actions.replace(f'ApplySpellRES("DSI00205",{obj})', f'ApplySpellRES("DSI00205",{name})')
                actions = re.sub(r'SetGlobal\("TN204","GLOBAL",(\d+)\)',
                                 rf'ActionOverride({name},SetGlobal("TN204","LOCALS",\1)) // range target', actions)
            actions = actions.replace(f',"",{obj})', f',"",{name})')
            yield prior + guard + body.replace(target, name), actions
            prior += (f'  OR({len(tests)})\n' if len(tests) > 1 else '') + ''.join(
                '  ' + (t[1:] if t.startswith('!') else '!' + t).replace(obj, name) + '\n' for t in tests)

    def block(m):
        cond, acts = m.groups()
        ids = sorted({int(o) for o in TRIGGER_OBJ.findall(cond)} & copies.keys())
        if not ids:
            return m[0]
        blocks = [(cond, acts)]
        for oid in ids:
            blocks = [v for c, a in blocks for v in variants(c, a, oid)]
        return '\n'.join(f'IF\n{c}THEN\n{a}END\n' for c, a in blocks)
    return re.sub(r'^IF\n(.*?)^THEN\n(.*?)^END\n', block, text, flags=re.S | re.M)


def drummer_speaker_creates(text):
    """Run the speaker's TRANSFORM inline in G0590001's attack response. Its own override
    would queue behind the whole response, including the orders for DS248.
    Match exact placements after mark_speakers has generalized id tests.
    """
    create = re.compile(r'ActionOverride\("(DS32[2-5](?:_\d+)?)",'
                        r'(CreateCreatureObjectOffset\("D1C00248",Myself,\[0\.0\]\))\)')

    def split(match):
        conditions, actions = match.groups()
        # Only s1 orders an attack. The surrender response (s6) also waits
        # for replacements but sends them to their saved locations.
        if 'SmallWait(2)' not in actions or 'ActionOverride("DS248",Attack(Player1))' not in actions:
            return match[0]
        variants, excluded = [], []
        for m in create.finditer(actions):
            test = f'Name("{m[1]}",Myself)'
            # Leave the other overrides intact. Only present actors create.
            direct = actions.replace(m[0], m[2])
            variants.append(f'  IF ~{test}\n{conditions}~ THEN DO ~{direct}~ EXIT')
            excluded.append('!' + test)
        if not variants:
            return match[0]
        # A speaker outside this set still runs the original response.
        guard = '\n'.join(excluded)
        variants.append(f'  IF ~{guard}\n{conditions}~ THEN DO ~{actions}~ EXIT')
        return '\n'.join(variants)

    return re.sub(r'^  IF ~([^~]*)~ THEN DO ~([^~]*)~ EXIT', split, text, flags=re.M)


def _expand_chunk(args):
    """Top-level worker for expand_sources: rewrite a chunk of .baf or .d files in place -> (lines added, the
    copy counts and near culls read (COUNT_READ), sweeps, objects whose mark the dialogs read, (area,
    object) created in the area's script or moved to it (COMES))."""
    paths, counts, kind, areas, facts, culls, marks = args
    added, reads, sweeps, marked, come = 0, set(), set(), set(), set()

    def names(oid):
        return max((n[oid] + facts[a][1].get(oid, 0) for a, n in areas.items()), default=1)
    shared = {o: names(o) for o in set().union(*(b for b, _ in facts.values()))}
    creature_counts = dict(counts)
    for o, n in shared.items():
        creature_counts[o] = max(n, counts.get(o, 1))
    for p in paths:
        with open(p, encoding='utf-8') as f:
            t = f.read()
        stem = os.path.splitext(os.path.basename(p))[0]
        scope = script_area(stem, facts) if kind == 'baf' else None
        active = shared
        if scope is not None:
            placed = script_area(stem, areas)
            active = {o: placed[o] + scope[1][o] for o in scope[0]}
        original = t
        if kind == 'baf' and active:
            parts, start = [], 0
            for m in PASS_BLOCKS.finditer(t):
                parts.extend((copy_tests(t[start:m.start()], active), m[0]))
                start = m.end()
            t = ''.join(parts) + copy_tests(t[start:], active)
        orders = creature_counts if scope is None and kind == 'baf' else counts
        n = expand_text(pass_copies(t, names) if core.OBJECT_PASS in t else t, orders, kind, stem=stem,
                        placed=script_area(stem, areas) if kind == 'baf' else None,
                        facts=scope, names=names)
        if CULLED in n:
            here = counts
            if kind == 'baf' and script_area(stem, areas) is not None:
                here = local_counts(counts, script_area(stem, areas), script_area(stem, facts)[1])
            n, more = reach_culled_copies(n, here, culls, kind)
            sweeps |= more
        if kind == 'd':
            n, ids = mark_speakers(n, marks)
            if core.GAME == 'ds1' and stem == 'G0590001':
                n = drummer_speaker_creates(n)
            marked |= ids
            if stem == 'G2160001' and 'D1RG0E' in areas:
                # Keep the positive placement test for dlgportraits. A guide
                # still occupies a 129 slot but answers as 141 until he returns.
                import objid
                mark = 'Global("DSOID","LOCALS",129)'
                current = f'CheckStat(Myself,129,{objid.STAT})'
                n = n.replace('!' + mark, '!' + current).replace(mark, mark + '\n    ' + current)
                n = n.replace('Name("DS141",Myself)', f'CheckStat(Myself,141,{objid.STAT})')
        if kind == 'baf' and 'SetGlobalTimer("DSNC' in n:
            n = hold_order(n)
        if n != original:
            added += n.count('\n') - original.count('\n')
            with open(p, 'w', encoding='utf-8', newline='\n') as f:
                f.write(n)
        reads.update(COUNT_READ.findall(n))
        come.update((to.upper(), int(b)) if b else (script_area(stem, {x: x for x in areas}) if kind == 'baf' else None,
                                                    int(a)) for a, to, b in COMES.findall(n))
    return added, reads, sweeps, marked, come


# what makes a creature's script keep a living-copy count (core.others_formula, alive_var) or a near-cull range
# (actions.near_cull: DSNC<object>_<range in search-map units>_<the object it is measured to>), in scripts and dialogs
COUNT_READ = re.compile(r'GlobalGT\("(DSAL\d+)","MYAREA"|SetGlobalTimer\("(DSNC\d+_\d+_\d+)"')
COMES = re.compile(r'CreateCreature\w*\("D1C(\d{5})"|MoveGlobal\w*\("(\w+)","DS(\d+)')
COUNT_HELD = re.compile(r'^// (?:RANGE mirror|alive-copy count): (\w+) \(MYAREA\)', re.M)
COUNT_MARK = '// copy counts and near culls (instances.count_blocks)'


CULL_BLOCK = re.compile(r'^IF\n((?:(?!THEN\n).*\n)*)THEN\n(?:(?!END\n).*\n)*?.*SetGlobalTimer\("(DSNC\w+)"', re.M)


def hold_order(text):
    """A handler that gives a near-cull order (actions.near_cull) does not start (its PA.. stage is 0) while an
    order stands. In DS a handler and its pages end before the next one runs; here the pages of the first (DS2
    GPL 245@0x0596: the prisoners escape, 10000 xp) are still queued when a second attacked guard runs the same
    code, so the player got them twice. No game time passes in a dialog, so the order outlasts the pages."""
    return CULL_BLOCK.sub(lambda m: m[0] if not re.search(r'^  Global\("PA\w+","GLOBAL",0\)$', m[1], re.M)
                          else f'IF\n  !GlobalTimerNotExpired("{m[2]}","GLOBAL")\n' + m[0][3:], text)


def cull_blocks(var, held):
    """BAF of near cull `var` (actions.near_cull) in the culled object's script: a copy notes in its LOCALS
    whether the other object is in range; while the order (the timer) stands, a copy that had it in range leaves
    the area counts `held` it is in (DestroySelf runs no Die() pass) and destroys itself. The leaving blocks come
    first: the order's code may have removed the other object already. SetGlobal is instant (instant.ids)."""
    _x, r, other = re.fullmatch(r'DSNC(\d+)_(\d+)_(\d+)', var).groups()
    order = f'IF\n  GlobalTimerNotExpired("{var}","GLOBAL")\n  Global("{var}","LOCALS",1)\n  !Die()\n'
    here = f'  Range("DS{other}",{r})\n  !StateCheck("DS{other}",2048)\n'
    away = f'  OR(2)\n    !Range("DS{other}",{r})\n    StateCheck("DS{other}",2048)\n'
    return (f'// near cull {var}: copies with object {other} within {r} leave\n' + ''.join(
        f'{order}  Global("{v}","LOCALS",1)\nTHEN\n  RESPONSE #100\n    SetGlobal("{v}","LOCALS",0)\n'
        f'    IncrementGlobal("{v}","MYAREA",-1)\n    Continue()\nEND\n\n' for v in held)
        + f'{order}THEN\n  RESPONSE #100\n    DestroySelf()\nEND\n\n' + ''.join(
        f'IF\n  !Die()\n{when}  Global("{var}","LOCALS",{1 - v})\nTHEN\n  RESPONSE #100\n'
        f'    SetGlobal("{var}","LOCALS",{v})\n    Continue()\nEND\n\n' for when, v in ((here, 1), (away, 0))))


def alive_blocks(ctx, oid):
    """Blocks of creature oid's CRE script that keep its MYAREA alive-copy count (DSAL<oid>).
    Each living copy adds 1 once (LOCALS 0 -> 1) and subtracts 1 on Die() (LOCALS 1 -> 0). A Die()
    pass that GemRB drops is given back (lostpass.py).
    Continue() on both so neither holds off allegiance_blocks, mirror_blocks, or DSCOMBAT."""
    v = core.alive_var(oid)
    return (f'\n// alive-copy count: {v} (MYAREA) = living copies of object {oid} in this area\n'
            f'IF\n  Die()\n  Global("{v}","LOCALS",1)\nTHEN\n  RESPONSE #100\n'
            f'    SetGlobal("{v}","LOCALS",0)\n    IncrementGlobal("{v}","MYAREA",-1)\n    Continue()\nEND\n\n'
            f'IF\n  !Die()\n  Global("{v}","LOCALS",0)\nTHEN\n  RESPONSE #100\n'
            f'    SetGlobal("{v}","LOCALS",1)\n    IncrementGlobal("{v}","MYAREA",1)\n    Continue()\nEND\n')


def count_blocks(src, reads):
    """Put the blocks behind `reads` (COUNT_READ matches in the scripts and dialogs) at the top of each counted
    or culled object's script -> lines added. On the finished sources, not in the translator: dialogs are built
    in other processes or come from the cache, and their text says what they read."""
    want = collections.defaultdict(set)
    for v in {a or c for a, c in reads}:
        want[int(re.match(r'DS(?:AL|NC)(\d+)', v)[1])].add(v)
    added = 0
    for oid, vs in sorted(want.items()):
        p = os.path.join(src, 'baf', f'DS{oid}.baf')
        t = open(p, encoding='utf-8').read() if os.path.exists(p) else ''
        if COUNT_MARK in t:
            continue                        # done already (a rerun on the same sources)
        held = COUNT_HELD.findall(t)
        alive = f'DSAL{oid}'
        new = alive in vs and alive not in held
        out = COUNT_MARK + '\n' + ''.join(cull_blocks(v, held + [alive] * new) for v in sorted(vs) if v != alive)
        if new:
            out += alive_blocks(None, oid)
        with open(p, 'w', encoding='utf-8', newline='\n') as f:
            f.write(out + '\n' + t)
        added += out.count('\n') + 1
    return added


def expand_sources(src, counts, pool=None, areas=None, made=None):
    """Rewrite <src>/baf/*.baf and <src>/dlg/*.d in place -> number of lines added (less those dropped).
    `areas`: the built area objects (their script name and placements); without them <src>/areas/*.yaml.
    `made`: a set that gets (area or None, oid) of each creature that a script or dialog creates or moves in."""
    if areas is not None:
        areas = {(a.script or a.name).upper(): collections.Counter(oid for oid, *_ in a.placements) for a in areas}
    else:
        areas = area_placements(src)
    facts = area_facts(src, areas)
    files = {'baf': sorted(glob.glob(os.path.join(src, 'baf/*.baf'))), 'd': sorted(glob.glob(os.path.join(src, 'dlg/*.d')))}
    culls = cull_facts(files['baf'] + files['d'], areas, facts, pool)
    marks = markable(src, counts)
    done = []
    for kind, paths in files.items():
        if pool is None or len(paths) < 16:
            done.append(_expand_chunk((paths, counts, kind, areas, facts, culls, marks)))
        else:
            done += pool.map(_expand_chunk, [(ps, counts, kind, areas, facts, culls, marks) for ps in by_size(paths)])
    reads = set().union(*(r for _, r, *_ in done))
    added = sum(n for n, *_ in done) + count_blocks(src, reads)
    if made is not None:
        made.update(*(c for *_, c in done))
    added += forward_copy_deaths(src, areas)
    added += add_id_blocks(src, set().union(*(m for *_, m, _ in done)))    # last: id_block is a script's first block
    return added + add_sweeps(src, areas, facts, counts, culls, set().union(*(s for _, _, s, *_ in done)))


# a created copy's instance name (DS428 -> DS428_2), or a placed copy's new id (DS369_2 -> DS363_2: expand_line)
RENAMED = re.compile(r'SetScriptName\("DS\d+(?:_\d+)?","(DS(\d+)_\d+)"\)')


DROP_DEATH = re.compile(r'GlobalsGT\("SPRITE_IS_DEADDS(\d+)","(DH\d+_\d+_\1)"\)')
# Item proxies and GPL 80's Body (GETXY(gname[6])). Other creature spawns can be enemies.
DEATH_DROP = re.compile(r'CreateCreatureObjectOffset\("D1(?:I\d+|C05152)","DS(\d+)",\[')


def copy_death_actions(text, names):
    """Give a renamed creature its own 2976 corpse action and inactive sync.
    Credit shared DH counters when forwarding so the base does not repeat the action."""
    copies = collections.defaultdict(list)
    for oid, name in sorted(names):
        copies[oid].append(name)
    credit = collections.defaultdict(list)
    for block in LOOP_BLOCK.finditer(text):
        guard, actions = block.groups()
        match = DROP_DEATH.search(guard)
        if not match or 'Global("TU2976"' not in guard:
            continue
        oid, dh = int(match[1]), match[2]
        # GPL 322@0085 GETXY(gname[6]), GOXY(..., name(-501)): only this
        # walk is known to target the corpse rather than a fixed object.
        corpse_walk = dh == 'DH322_1_367' and 'ActionOverride("DS501",MoveToObject("DS367"))' in actions
        miner = dh == 'DH272_37_264' and 'CreateCreatureObjectOffset("D1C00526","DS264",' in actions
        if not miner and not corpse_walk and match[1] not in DEATH_DROP.findall(actions):
            continue
        if oid not in copies or 'SetGlobal("PU2976_' in actions:
            continue
        credit[oid].append(dh)
    if not credit:
        return text, credit

    def duplicate(block):
        match = DROP_DEATH.search(block[1])
        if not match or match[2] not in credit.get(int(match[1]), ()):
            return block[0]
        oid, dh = int(match[1]), match[2]
        base = f'DS{oid}'
        original = block[0]
        if dh == 'DH272_37_264':
            # GPL 272@0032 saves the dead miner's position before the first
            # narration. Leave DH pending until its dialog releases the common
            # CLONE/HUNT tail (@00a2), so both paths use the same corpse.
            if 'SetGlobal("GF620","GLOBAL",1)' in original:
                original = original.replace(f'IncrementGlobal("{dh}","GLOBAL",1)',
                                            'SetGlobal("DSMINERWAIT","GLOBAL",1)')
            elif '!Global("GF620","GLOBAL",0)' in original:
                # lostpass may have temporarily named this corpse DSLOST.
                # Wait for its stand-in to restore the name before using it.
                original = original.replace('\nTHEN', '\n  Global("DSMINERWAIT","GLOBAL",0)'
                                            '\n  Global("DSLOST","MYAREA",0)\nTHEN')
        blocks = [original]
        for name in copies[oid]:
            suffix = name[len(base):]
            copy = original.replace(f'{base}"', f'{name}"').replace(f'{dh}"', f'{dh}{suffix}"')
            blocks.append(re.sub(rf'("PU2976_\d+_{oid})"', rf'\1{suffix}"', copy))
        return '\n\n'.join(blocks)

    return LOOP_BLOCK.sub(duplicate, text), credit


def death_forward_blocks(names, credit):
    """BAF blocks that add each death of a renamed created copy (SPRITE_IS_DEADDS428_2) to its object's death
    variable (SPRITE_IS_DEADDS428), which death handlers, Dead("DS428") and bout counts read: as DS2 counts by
    object id. DSDF<name> counts the deaths already forwarded. Continue(): the blocks after still run."""
    out = []
    for oid, name in sorted(names):
        dv, seen = f'SPRITE_IS_DEAD{name}', f'DSDF{name[2:]}'
        out += ['IF', f'  GlobalsGT("{dv}","{seen}")', 'THEN', '  RESPONSE #100',
                f'    IncrementGlobal("{seen}","GLOBAL",1)', f'    IncrementGlobal("SPRITE_IS_DEADDS{oid}","GLOBAL",1)',
                *(f'    IncrementGlobal("{dh}","GLOBAL",1)' for dh in credit.get(oid, ())),
                '    Continue()', 'END', '']
    return out


def forward_copy_deaths(src, areas):
    """Prepend death_forward_blocks to each area's own script for the copies its scripts rename -> lines added."""
    per_area = collections.defaultdict(set)
    for p in glob.glob(os.path.join(src, 'baf', '*.baf')):
        stem = os.path.splitext(os.path.basename(p))[0].upper()
        area = stem if stem in areas else stem[:-2] if stem[:-2] in areas else None
        if area:
            with open(p, encoding='utf-8') as f:
                per_area[area] |= {(int(o), n) for n, o in RENAMED.findall(f.read())}
    added = 0
    for area, names in per_area.items():
        p = os.path.join(src, 'baf', f'{area}.baf')
        if not names or not os.path.exists(p):
            continue
        with open(p, encoding='utf-8') as f:
            t = f.read()
        if '"DSDF' in t:
            continue                        # forwarded already (a rerun on the same sources)
        credit = {}
        if core.GAME == 'ds2' and 'GlobalsGT("SPRITE_IS_DEADDS' in t and '"TU2976"' in t:
            before = t.count('\n')
            t, credit = copy_death_actions(t, names)
            added += t.count('\n') - before
        blocks = death_forward_blocks(names, credit)
        with open(p, 'w', encoding='utf-8', newline='\n') as f:
            f.write('\n'.join(blocks) + '\n' + t)
        added += len(blocks)
    return added
