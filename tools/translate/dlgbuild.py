"""GPL talk handler -> DLG states, by symbolic execution.

Model
- Consecutive PRINT_STRING/PRINT_NEWLINE -> one NPC state (text joined); statements after the text,
  up to the next boundary, become actions on every transition leaving that state.
- MENU -> player replies; entry availability -> transition trigger; entry func is a subroutine that
  returns after the MENU (so the reply's last state carries the menu again: the GPL WHILE/MENU loop).
- Dynamic IF/WHILE/RAND compare -> conditional alternatives. After a text state they become text-less
  'continue' transitions (GemRB picks the highest-index true one, so unconditional ones go first);
  after a player choice they duplicate the reply with mutually exclusive triggers; at the root they
  become ordered root states.
- A static environment (values written earlier on the same path) resolves conditions at translation
  time. This matters because IE runs dialog actions *after* the next state's triggers are evaluated.
- GPL semantics: `IF T` jumps to T when accum == 0; T is often the ELSE opcode itself, and landing there
  means "enter the else body" (Else jumps only when the IF branch ran). RAND n = 0..n inclusive.
  IE RandomNum re-rolls per evaluation, so random switches are expressed by ordering (see branch()).
Untranslatable statements are recorded in `todo` and skipped.
"""
import copy, functools, itertools, os, re, sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import gplir
from translate import core as C
from translate import actions as A
from translate import arith, condstore, ds2req, fans, gamelevel, idvars, loops, onecall, partymenu, patrol, renameloop, stores
from translate import runtime as R
from translate import foldarith
from plain.dsrc import BREAK, HELPER, immediate, portrait_action, portrait_of

END = 'END'
BLANK = '...\0'      # the text of a page whose original prints only blank lines, until build() ends (blank_pages)
# actions no player notices when nothing follows them: a chunk's own locals and the OTHER register
_NO_EFFECT = re.compile(r'SetGlobal\("(?:L\d{3}[FNB]\d\d|DS_OTHER1)"')
_ROLL = re.compile(r'RandomNum\([^)]*\)')
_SETGLOBAL = re.compile(r'(?:SetGlobal|BitGlobal|AddGlobals|Global(?:Sub|BOr|BAnd)Global|GlobalSh[LR])\("([^"]+)"')
_ARITH = re.compile(r'(?:AddGlobals|Global(?:Sub|BOr|BAnd)Global|GlobalSh[LR])\("([^"]+)"')
_COPIED = re.compile(r'(?:AddGlobals\("[^"]+",|Global(?:Sub|BOr|BAnd)Global\("[^"]+","GLOBAL",)"([^"]+)"')   # read


def rolls_shadowed(alts):
    """Does a page's exit with a roll stand before one that may hold with it? branch() leaves the fall-through of a roll
    without the roll's negation: the earlier alternative is meant to win, but GemRB passes a page by its last true exit.
    The fall-through that shares a condition with the roll (`c & RandomNum(4,4)`, then `c`) always won: GPL 49's beam
    never came in a fight (task ds1-organ-cannot-be-played). The caller then puts them in reverse."""
    rolls = [frozenset(_ROLL.findall(C.formula_text(a.cond))) for a in alts]
    return any(r and any(q <= r and b.cond != ('const', True) for q, b in zip(rolls[i + 1:], alts[i + 1:]))
               for i, r in enumerate(rolls))


@functools.lru_cache(maxsize=1 << 16)
def _sets(a):
    """Global targets of one action (cached: run() scans every pending action per call)."""
    return tuple(_SETGLOBAL.findall(a))


def written(actions):
    return frozenset(m for a in actions for m in _sets(a))


def rolled(actions):
    """The globals `actions` roll a random value into (core.rand_global_set); written() leaves them out."""
    return frozenset(a.split('"')[1] for a in actions if a.startswith('SetGlobalRandom("'))


@functools.lru_cache(maxsize=1 << 16)
def arithmetic_target(action):
    match = _ARITH.match(action)
    return match[1] if match else None


def _changes(action):
    """The variables an action may change: all it names, but only the first of an AddGlobals and the like."""
    name = arithmetic_target(action)
    return {name} if name else _names(action)


def arithmetic_writes(actions):
    return frozenset(name for a in actions if (name := arithmetic_target(a)))


_INCREMENT = re.compile(r'IncrementGlobal\("(\w+)","GLOBAL",(-?\d+)\)')
_ADDS = re.compile(r'AddGlobals\("(\w+)","(\w+)"\)')
_QUOTED = re.compile(r'"(\w+)"')
STEP_TMP = 'DSINC'


def _names(action):
    return set(_QUOTED.findall(action)) - {'GLOBAL', 'LOCALS', 'MYAREA'}


_PURE = re.compile(r'(?:SetGlobal(?:Random)?|BitGlobal|AddGlobals|Global(?:Sub|BOr|BAnd)Global|GlobalSh[LR]|SetToken\w*)\(')
_WRITES = re.compile(_SETGLOBAL.pattern.replace('BitGlobal|', 'SetGlobalRandom|BitGlobal|', 1))
_BIT_WRITE = re.compile(r'BitGlobal\("\w+","GLOBAL",(\d+),[234]\)')      # or, and not, xor: only these bits change


def late_writes(actions, text, shown=()):
    """The variables that instant `actions` write too late for the next page, whose conditions are `text` and which
    prints `shown`: one delayed action (IncrementGlobal, DestroyPartyItem) queues the whole list, or what follows its
    BreakInstants(). A bit the page does not test is no such write (DS1 GPL 72 notes the item given in GN052, the page
    tests another bit)."""
    if BREAK in actions:
        actions = actions[actions.index(BREAK) + 1:]
    if immediate(actions):
        return set()
    out = set()
    for a in actions:
        m = _WRITES.match(a)
        if not m or not immediate([a]):
            continue
        v, bits = m[1], _BIT_WRITE.fullmatch(a)
        tests = text.count(f'"{v}"')
        if bits and v not in shown:
            masks = re.findall(rf'BitCheck\("{v}","GLOBAL",(\d+)\)', text)
            if len(masks) == tests and not any(int(k) & int(bits[1]) for k in masks):
                continue
        if tests or v in shown:
            out.add(v)
    return out


_TAKES = re.compile(r'(?:DestroyPartyItem|DestroyItem|TakePartyItem\w*)\("(\w+)"')
_ANY_LEFT = re.compile(r'(?:PartyHasItem\("(\w+)"\)|NumItems(?:Party)?(?:GT)?\("(\w+)",(?:\w+,)?0\))')


def late_takes(actions, text):
    """The items the queued `actions` take while the next page, whose conditions are `text`, asks if any is left:
    Grakar buys the last voucher as the last topic, and his menu came again with only Goodbye on it (DS2 GPL 145@0x0b09).
    A test of another number is about what was just taken and wants the old one: `You have 3 vouchers` or `Here's your
    60$` (Acar, GPL 134@0x0944, `lnum[0] > 1` on the count of before the TAKE). DS1's only such transitions (Notaku, GPL
    159@0x06b5: NUMTONAME(lnum[1]) of another kind than the one sold) never hold, so DS1 is left as it is."""
    if C.GAME != 'ds2':
        return set()
    taken = {m for a in actions for m in _TAKES.findall(a)}
    return taken and taken & {a or b for a, b in _ANY_LEFT.findall(text)}


def counts_first(actions, reads, late=()):
    """A transition's `actions` with its IncrementGlobals of the variables in `reads` done before the next page is
    tested, None when that cannot be. IncrementGlobal cannot be made instant itself: a corpse runs an instant
    override (cull_gate), so v += k becomes SetGlobal(DSINC,k) and AddGlobals(v,DSINC), both in dlginst.ids. With
    other delayed actions in the list, every action on the counter (and on what those use) goes in front of them and
    a BreakInstants() (dsrc.starts_immediate). So do the writes of the variables `late` (late_writes). A value of the
    game's own (DSOV of a runtime call, whose FixEngineRoom() does not name it; a stat, a place) keeps its order: None."""
    used, size = set(reads), -1
    while len(used) != size:                               # `lnum[1] = lnum[2]; lnum[2]++`, a test of lnum[1] (GPL 277)
        size = len(used)
        for a in actions:
            if (m := _ADDS.fullmatch(a)) and m[1] in used:
                used.add(m[2])
    hit = {m[1] for a in actions if (m := _INCREMENT.fullmatch(a)) and m[1] in used} | set(late)
    if not hit:
        return actions
    head, rest = [], actions
    if BREAK in actions:
        head, rest = actions[:actions.index(BREAK)], actions[actions.index(BREAK) + 1:]

    def instant(acts):
        out = []
        for a in acts:
            m = _INCREMENT.fullmatch(a)
            if m and m[1] in hit:
                out += [f'SetGlobal("{STEP_TMP}","GLOBAL",{m[2]})', f'AddGlobals("{m[1]}","{STEP_TMP}")']
            else:
                out.append(a)
        return out
    if immediate(head + instant(rest)):
        return head + instant(rest)
    def named(a):                                          # GetStat("GLOBALDSX0",..) writes DSX0
        return {n.removeprefix('GLOBAL') for n in _names(a)}

    names, size = set(hit), 0
    while len(names) != size:                              # what the moved actions mention moves with them
        size = len(names)
        for a in rest:
            if names & named(a):
                names |= named(a)
    first = instant([a for a in rest if names & named(a)])
    if not immediate(first) or 'DSOV' in names or not all(_PURE.match(a) for a in first):
        return None                                        # a value the engine computes from the game as it is by then
    if names & R.read_names(rest):                         # a call among them reads one: it must see the old value
        return None
    return head + first + [BREAK] + [a for a in rest if not names & named(a)]


def counts_instant(actions):
    """`actions` with every IncrementGlobal in its place written as two instant actions (counts_first), when the list is
    then all instant; else None. For a counter only a runtime call among them reads (`lnum[4] += 2`, then `lnum[6] =
    dexterity - lnum[4]`, a test of lnum[6]: the grappling hook, DS2 GPL 16@0x0827): the order stays, so the call sees
    the new value."""
    if C.GAME != 'ds2' or not R.read_names(actions) & set(pending_steps(actions)):
        return None
    out = []
    for a in actions:
        m = _INCREMENT.fullmatch(a)
        out += [f'SetGlobal("{STEP_TMP}","GLOBAL",{m[2]})', f'AddGlobals("{m[1]}","{STEP_TMP}")'] if m else [a]
    return out if immediate(out) else None


def pending_steps(actions):
    """{variable: sum} of the IncrementGlobals in `actions` that no other write of the variable follows."""
    steps = {}
    for a in actions:
        m = a.startswith('IncrementGlobal(') and _INCREMENT.fullmatch(a)
        if m:
            steps[m[1]] = steps.get(m[1], 0) + int(m[2])
        elif steps:
            for v in _sets(a):
                steps.pop(v, None)
    return steps


_COUNT_LIT = re.compile(r'(Global(?:GT|LT)?\("(\w+)","GLOBAL",)(-?\d+)\)')


def before_steps(f, steps):
    """The condition `f` on counters as they are before their pending `steps`: `v += 1; IF v > 2` becomes a trigger
    on the transition whose actions hold the IncrementGlobal, and GemRB tests it first, so it must ask v > 1."""
    if f[0] == 'lit':
        m = _COUNT_LIT.fullmatch(f[1])
        return ('lit', f'{m[1]}{int(m[3]) - steps[m[2]]})') if m and m[2] in steps else f
    if f[0] == 'not':
        return ('not', before_steps(f[1], steps))
    if f[0] in ('and', 'or'):
        return (f[0], [before_steps(x, steps) for x in f[1]])
    return f


def stale_writes(actions):
    """Variables a transition's `actions` write that the next state's triggers still see with their old value.
    GemRB queues transition actions behind BreakInstants(), so normally every write is stale there; a transition
    of SetGlobals only is compiled with IE_DLG_IMMEDIATE (plain/dsrc.immediate) and they run (dlginst.ids) before
    the next state's triggers are evaluated: nothing is stale. One with an AddGlobals is immediate too, but counts
    as stale here: widen then keeps the known values longer (DS2 GPL 229 forgot which potion it hands over)."""
    if not actions or immediate(actions) and not arithmetic_writes(actions):
        return frozenset()
    return written(actions)
NOOP = {'SHOW_PIC', 'CLEAR_PIC', 'SOURCE_TRACE', 'SOURCE_LINE', 'LOG', 'LOCAL_SUB_TRACE', 'ENDIF',
        'WAIT', 'CONTINUE', 'STRING_END'}
# an exit guard's THEN body ends at the first of these (text, a menu or any control flow): not a guard
GUARD_STOP = {'PRINT_STRING', 'PRINT_NEWLINE', 'PRINT_NUMBER', 'MENU', 'IF', 'WHILE', 'ELSE', 'ENDIF', 'WEND', 'JUMP',
              'CALL_LOCAL', 'CALL_GLOBAL', 'LOCAL_RET', 'END_FUNCTION', 'COMPARE', 'IFCOMPARE', 'ORELSE',
              'CMPEND', 'FIGHT'}
MAX_STEPS = 4000
MAX_STATES = 1500
# DS2, where MAX_ACTIONS bounds the size: with every flag of Acar's menu known (GPL 128@0x0820) S1287AF9 has 4,271 states in
# 20 MB; within 1,500 only a version that assumed the test true fitted, and the talk ended after one page.
MAX_STATES_DS2 = 6000
WIDEN = 3          # variants per location before the static environment is dropped
MAX_RUNS = 100000  # work budget per dialog
MAX_COPIES = 1000000  # alternatives copied from run() memo hits per dialog (memory budget)
# Estimated payload retained by one try. G2090001 can fill the initial allowance
# in nine states. Productive walks (G1200001, G0140001, S12798E1, S25425C5)
# need more space. DS1's GPL 125 packs over a million actions into just
# 53 states, so count progress in completed transitions too.
MEMO_BASE = 256 << 20
MAX_MEMO_BYTES = 2 << 30
MAX_NEST = 1000    # nested run() calls (an unrolled loop that branches each pass): TooDeep, not RecursionError
                   # (DS1's deepest dialog nests 467)
MAX_TRANS = 4096   # transitions of one state (G1570001's biggest has 2032)
# GPL 96's passage prompt: 4184 for the exits of twelve rooms, 3600 of them rooms 8 and 9 (GPL 95@0x0001, seven
# independent bits of gnum[30]); past the limit scripts would run its IFs (collapse)
CHUNK_MAX_TRANS = {96: 4608}
# actions of a whole DS2 dialog (600,000 are about 25 MB of .d text). States alone do not bound it: once GPL 21's tests
# ran in the game instead of failing, GPL 9's dialogs (S009F621) fitted MAX_STATES with 800 copies of the ambush per
# state, 210 MB each. The chunks listed are the ones whose dialogs were larger before that.
MAX_ACTIONS = 600000
CHUNK_MAX_ACTIONS = {16: 1700000, 127: 1200000, 207: 1400000}
MAX_EXCLUSIVE = 256  # alternatives of one reply made exclusive (DlgBuild.exclusive_alts: quadratic formulas)
DOOM_WITNESSES = 8   # random alternatives DialogBuilder.doom follows at a time
# Task dialog-reply-branch-script-trial: the yes/no prompts whose replies run their text-free rest as a dialog call
# (DialogBuilder.reply_tail_call): DS2 caravan from Tyr (3 copies), the underdark exit (13), the tunnel, "<CHARNAME> falls"
REPLY_TAIL_TRIAL = frozenset(
    ['S137850D', 'S137850E', 'S137850F', 'S2383027', 'S0090707']
    + ['S096' + s for s in ('07F2', '10CC', '15B1', '3AA1', '4F8F', '5719', '8F55', 'A235', 'B50B', 'E97F', 'EFF1',
                            'F2DE', 'FA94')]) if os.environ.get('DS_REPLY_TAIL') == '1' else frozenset()  # opt-in: see the task's Result

# Conditions the game computes on a helper page that waits for the actions before them (DialogBuilder.computed): distances
# and lines of sight between two others (task ds2-untranslated-cells-and-distances), and 244@0x0106, the test behind one.
# Each site forks its dialog where one way was assumed, so a site is added only with a look at the sizes (left out for
# that or another reason: 9@0x0331, 11@0x039a, 96@0x05fc, 119@0x0657, task
# ds2-conditions-behind-waiting-actions).
WAIT_FOR = frozenset(('ds2', c, a) for c, sites in {
    29: (0x03A5,), 218: (0x07BA,),
    33: (0x17E2, 0x17FE, 0x181A, 0x1836),
    63: (0x03FF,),
    102: (0x0192,), 109: (0x00FA,),
    21: (0x02FE,), 30: (0x04E9,), 46: (0x00CD,), 47: (0x0010,), 99: (0x0079, 0x00BA), 164: (0x02AD,),
    244: (0x00E4, 0x0106, 0x095A), 297: (0x0045, 0x011B, 0x019E)}.items() for a in sites)
TUNNEL_ROLL = ('ds2', 244, 0x095A)
MAX_WAITS = 40              # such pages in one dialog

# GPL calls that a script runs with everything after them, when no text follows (DialogBuilder.reply_tail_call), whatever
# DS_REPLY_TAIL says: (game, chunk, address). DS2 GPL 218@0x077c takes the party through the volcano temple's door, out or
# in by the side it stands on (@0x07ba `gname[1] > 44`). The door's question is too big a dialog to test a cell as well and
# assumed "out", so nobody got in by it (gpl-sites-ds2-rooms). Dialogs a script starts only: a talk dialog's rest runs in
# its speaker's script, which has no region for the dialogs that rest may start (the guards of GPL 207, 209, 216).
TAIL_CALLS = frozenset({('ds2', 218, 0x077C)})


def _split_pic(actions):
    """(actions without portrait_action, last portrait id or None)."""
    pic, out = None, [a for a in actions if 'DSPIC' not in a]
    if len(out) == len(actions):                           # nearly always; merge_alts asks for every alternative
        return out, None
    out = []
    for a in actions:
        p = _portrait_of(a)
        if p is not None:
            pic = p
        else:
            out.append(a)
    return out, pic


_portrait_of = functools.lru_cache(maxsize=1 << 12)(portrait_of)


def _is_yes_no(e):
    return isinstance(e, tuple) and len(e) >= 2 and e[0] == 'call' and getattr(e[1], 'name', None) == 'ASK_YES_NO'


def has_yes_no(e):
    """Does expression `e` contain an ASK_YES_NO() call?"""
    if _is_yes_no(e):
        return True
    if isinstance(e, (tuple, list)):
        return any(has_yes_no(x) for x in e)
    return False


def subst_yes_no(e, v):
    """`e` with every ASK_YES_NO() call replaced by the number v (1 yes, 0 no)."""
    if _is_yes_no(e):
        return ('num', v)
    if isinstance(e, tuple):
        return tuple(subst_yes_no(x, v) for x in e)
    if isinstance(e, list):
        return [subst_yes_no(x, v) for x in e]
    return e


# Conditions that are always true where no trigger expresses them, (game, chunk, address):
# DS1 GPL 143@0x15dc "is Mirlon more than a cell away from (lnum[0], lnum[1])": each case of COMPARE(gnum[13]) sets the two,
# and then a cell test does it. Only the last case and the path past all cases leave them 0, the map's corner, where he
# never is (task ds1-untranslated-sites-rest)
# DS2 GPL 245@0x06af, `gname[7].22 != 1`: the horn 30054 that was used (GPL 27) is an item, whose record has no status
ALWAYS_TRUE = {('ds1', 143, 0x15dc), ('ds2', 245, 0x06b8)}
# A flag that a search over ranges of item ids set, run by a script after the talk: the page asks for the items itself,
# which the party still has while it is open. DS2 GPL 12: did Kovar find equipment he can take (four calls of 0x065f)?
TOOK_ITEMS = {('ds2', 12, 0x0615): (*range(603, 611), *range(810, 825))}


# Calvin Rodo, yuan-ti GplRepairs.cs, WithoutLegcrusher 1-6 (MIT, tools/vendor/LICENSE.yuan-ti).
WITHOUT_LEGCRUSHER = {
    (136, 0x130): "Legcrusher! ... Legcrusher? Bah! Gladiators, get up here before I come down and drag you up!",
    (141, 0x6b4): "Good thing you got here. With Legcrusher gone, I'd have had to come down and fetch you myself.",
    (141, 0x70b): "I sent Legcrusher after you, and he never came back. I don't suppose you'd know why.",
    (141, 0x766): "So Legcrusher found you. Then why didn't he come back with you?",
    (141, 0xf29): "That was Legcrusher, the monster trainer. Nobody has seen him lately. "
                  "He's not too bright, but he's good with monsters.",
    (139, 0x218): "Kurzak's looking for you. You better go fight before he comes down here himself.",
}


def memo_limit(states, actions):
    return min(MAX_MEMO_BYTES, max(MEMO_BASE, states * (8 << 20), actions * 1024))


class Alt:
    __slots__ = ('cond', 'actions', 'target', 'label')    # label: the player's 'Yes' / 'No', None = goes on

    def __init__(self, cond, actions, target, label=None):
        self.cond, self.actions, self.target, self.label = cond, actions, target, label


class TooBig(Exception):
    pass


class CellsTooBig(Exception):
    """Cell tests read as DSC* globals (core._pos_cmp in dialogs) fork a big dialog at its top, and merge_alts
    then ORs path conditions whose CNF takes minutes (DS2 G2120001, G2090001: over 20 minutes each). The
    driver rebuilds such a dialog with the cell tests left as TODOs (cells = False), as before
    gap-cond-event-cell-dialogs. Not a TooBig: the less path-sensitive retries would hit it again."""


MAX_CELL_TEXT = 20000     # merged condition text with a DSC* global longer than this: CellsTooBig
MAX_CELL_MERGES = 50000   # merges of conditions with a DSC* global per dialog: CellsTooBig
MAX_CELL_CNF = 20000      # core.cnf norm() calls for one such merged condition: CellsTooBig


class TooDeep(TooBig):
    """MAX_NEST: a loop that branches on runtime values each pass. Structural, so the driver's retries with
    less path sensitivity fail the same way (DS2 region 37: 87 dialogs, 5 tries each, none passed)."""


class _NoChoice(Exception):
    """string_switch: the region does more than pick constant reply texts."""


@functools.lru_cache(maxsize=1 << 15)
def _action_facts(actions):
    """What of the pending actions a run() depends on (_memo_run); what else it depends on, `self.exact` says."""
    pics = _pic_facts(actions)
    return (written(actions), arithmetic_writes(actions), frozenset(pending_steps(actions).items()),
            not actions or immediate(actions), pics and pics[1])


@functools.lru_cache(maxsize=1 << 15)
def _pic_facts(actions):
    """_split_pic of a tuple of actions, None when no portrait is among them."""
    out, pic = _split_pic(actions)
    return None if pic is None else (tuple(out), pic)


def _added(alts, actions):
    """[(did a SHOW_PIC drop the pending portrait?, the actions the run added)] of a run()'s `alts`, whose pending
    actions were `actions`; None when one does not start with them (runtime.before_page puts a call among them)."""
    out, n, bare = [], len(actions), None
    for a in alts:
        if a.actions[:n] == actions:
            out.append((False, a.actions[n:]))
            continue
        bare = _split_pic(actions)[0] if bare is None else bare
        if len(bare) == n or a.actions[:len(bare)] != bare:
            return None
        out.append((True, a.actions[len(bare):]))
    return out


def push(stack, frame):
    """Call stack + return address `frame`. A return address already on the stack means recursion (DS menu
    functions call each other back, e.g. 'go back' is a call, not a return): the stack is folded back to
    that frame, so it stays bounded and the states of the recursive menu are shared. Lossy: the inner
    frames' remaining code (normally the caller's menu loop, shown again) is skipped on return."""
    if frame in stack:
        return stack[:stack.index(frame) + 1]
    return stack + (frame,)


def called_chunks(get, chunk):
    """{number: instructions} of GPL chunk `chunk` and every chunk it reaches by CALL_GLOBAL (`get`: number -> chunk)."""
    out, work = {}, [chunk]
    while work:
        c = work.pop()
        if c in out:
            continue
        try:
            out[c] = get(c).ins
        except Exception:                                  # a call into a chunk the game lacks
            continue
        for ins in out[c]:
            if ins.name == 'CALL_GLOBAL':
                tc = C.static(ins.args[1], {}, c)
                if isinstance(tc, int):
                    work.append(tc)
    return out


def _said(parts):
    """The pieces of a random case -> [(None or a condition, text)]: two when one of them is a routine's word
    (one_of_two): the one without a condition first, since the last reply that holds wins (continue_trans)."""
    pick = next((p for p in parts if isinstance(p, tuple)), None)
    if pick is None:
        return [(None, ''.join(parts))]
    return [(f, ''.join(p if isinstance(p, str) else p[k] for p in parts)) for f, k in ((None, 2), (pick[0], 1))]


class DialogBuilder:
    def __init__(self, ctx, name, widen=WIDEN, collapse=False):
        self.ctx, self.name = ctx, name
        self.auto_close = True      # False: an IF that only closes a menu loop is skipped (close_size)
        self.closes = False         # one was kept
        self.ahead = {}             # reads_ahead's results
        self.marks, self.tested = {}, {}    # flag_mark's, only_tested's
        self.entry, self.zeros = None, {}   # a talk handler's (chunk, offset); still_zero's
        self.unmarked = set()       # local flags that get no mark; None: none gets one (driver)
        self.live_marks = False     # drop_changed_marks drops none (driver)
        self.script_tests = set()   # static keys that code run as scripts tests
        self.collapse = collapse    # last-resort retry: text-free IFs are not forked (see _run)
        self.widen_limit = widen    # driver retries a too-big dialog with less path sensitivity
        self.fork_loads, self.saw_loads = True, False    # DS2 story flags loaded from scratch bits (flag_loads)
        self.fork_conds, self.saw_conds = True, False    # IFs that only assign constants (condstore)
        self.states = []            # {'text': str, 'trans': [...]} ; strings converted to strrefs at write time
        self.memo = {}
        self.shop_hours = {}
        self.run_memo = {}          # see _memo_run
        self.memo_bytes = 0
        self.waits = 0              # pages that wait (computed)
        self.exact = set()          # self.depth of runs in progress whose result holds for these pending actions only
        self.todo = []
        self.roots = []             # (cond formula, state)
        self.exits = []             # conds of the handler's paths that end without text (driver.dialog_source)
        self.variants = {}          # (kind, chunk, addr, stack) -> count
        self.variants2 = {}         # same, for the second widening (immediate writes, see widen)
        # True while no widen() call could have changed its environment: then the build is the same at any
        # widen limit, and the driver skips retrying a too-big dialog with a lower one (faster-builds)
        self.widen_moot = True
        self.actions_made = 0       # of the states so far (MAX_ACTIONS)
        self.max_actions = float('inf')
        self.nest = 0               # run() calls in progress (MAX_NEST)
        self.active = set()         # (depth, chunk, addr, stack, env) of the run() calls in progress (see run)
        self.runs = 0
        self.copies = 0
        self.cells = True           # cell tests -> DSC* globals; False after CellsTooBig (the driver's retry)
        self.cell_merges = 0        # MAX_CELL_MERGES
        self.depth = 0              # >0 while building a state's transitions (0 = at the dialog root)
        self.reply_depth = None     # self.depth while run() builds a player reply (menu_trans, yes_no_trans)
        self.script_reads = set()   # static keys read by text-free code run as scripts (call_script)
        self.choices = []           # string_switch: [(cond, text)] lists; env holds ('choice', index)
        self.choice_ids = {}        # repr of a list -> its index (equal switches share one)
        self.pics = {}              # SHOW_PIC PORT id -> times reached, in first-reached order (speaker portrait)
        self.root_pic_conds = []    # [(PORT id, cond)] of first pages with a pre-page SHOW_PIC (driver.root_pics)
        self.passed_break = None    # the PAGE_BREAKS place this walk has just begun at (break_page)
        self.drop_dead = False      # every unread OTHER / GETXY value leaves the environment (live_registers)
        self.dropped = False        # ... and one did: without drop_dead the build may differ
        self.pic_actions = True     # SHOW_PIC -> portrait action (the driver drops them for a too-big dialog)
        self.var_copies = True      # copies between variables run (the driver drops them for a too-big dialog)
        self.vars_copied = False    # one was made
        self.num_vars = set()       # runtime GLOBAL names referenced by PRINT_NUMBER (<VARNAME> tokens)
        self.num_calls = {}         # the ones the game computes as their page opens -> (actions, reads, chunk, ins)
        self.doomed = False         # doom() ended the build
        self.frames = []            # branch() calls in progress in this reply: [condition, side's condition, Alts so far,
                                    # their random ones (doom)]
        self.reply_nest = 0         # self.nest at this reply's start
        self.next_doom = 0          # self.runs before which doom() is not tried again
        self.value_cases = {}       # page_value_set: v -> (u, {u value: v value}, chunk, ins); None: conflicting

    # ---------------------------------------------------------------- helpers
    def chunk(self, num):
        return self.ctx.chunk(num)

    def note(self, chunk, ins, why):
        why = C.why_noted(chunk, ins.addr if ins else -1, why)
        self.todo.append((chunk, ins.addr if ins else -1, C.instr_text(ins) if ins else '', why))

    def flag_loads(self, chunk, ch, k, tgt, env):
        """The IF at ch.ins[k] only loads story flags from a bit of a DS2 scratch field (core.flag_load) ->
        its actions, for a dialog too big when every such IF forks it (driver.build_tries; `saw_loads`: this one
        has some). None: another IF, or forking is still on."""
        sets, seen = {}, 0
        for ins in ch.ins[k + 1:]:
            if ins.name == 'ENDIF' or (ins.name == 'ELSE' and seen):
                break
            if ins.name == 'ELSE':
                seen = 1; continue
            tv = ins.args if ins.name == 'SET' and len(ins.args) == 2 else None
            if tv is None or tv[0][0] != 'var' or tv[0][1] not in ('gflag', 'lflag') or C.unwrap(tv[1])[0] != 'num':
                return None
            sets.setdefault(tv[0], [None, None])[seen] = C.unwrap(tv[1])[1]
        if not sets or any(on is None for on, _ in sets.values()):
            return None
        e2 = dict(env)
        try:
            acts = C.flag_load(env.get('accum', ('num', 0)), [(t, *v) for t, v in sets.items()], e2, chunk)
        except C.Untranslatable:
            return None
        if acts is None:
            return None
        self.saw_loads = True
        if self.fork_loads:
            return None
        env.clear(); env.update(e2)
        return acts

    @staticmethod
    def fz(env):
        env = dict(env)
        env.pop('accum', None); env.pop('accumv', None)
        return frozenset(env.items())

    def live_registers(self, chunk, addr, stack, env):
        """env without core.dead_registers: dead values would split states that differ in nothing the dialog
        uses (Outcast G2010001 went over budget, S184E627 doubled). Without `drop_dead` only gname[8]'s object
        goes: every driver.build_tries build after the first.
        Nor the searches of flags (core.search_flag_set) whose chunk's call has returned: locals are per call, and
        Algernon's four menus (G2110001) multiplied each other's."""
        gone = [x for x in env if type(x) is str and x.startswith('_srch')
                and int(x.rstrip(')').rsplit(',', 1)[1]) not in {chunk, *(f[0] for f in stack)}]
        # the same for the amounts of core.COUNT_AMOUNTS: the ore Acar bought (GPL 130) tripled the rest of his talk
        gone += [x for x in env if isinstance(x, str) and x.startswith('_lin') and len(key := C._COUNT_KEYS[x]) == 3
                 and key[2] not in {chunk, *(f[0] for f in stack)}]
        if gone:
            env = {x: v for x, v in env.items() if x not in gone}
        if self.collapse:
            env = self.live_locals(chunk, addr, stack, env)
        dead = C.dead_registers(self.ctx, chunk, addr, stack, env)
        if dead and not self.drop_dead:
            dead = tuple(k for k in dead if k in C.OTHER_KEYS[:2]) if C.OTHER_KEYS[0] in dead else ()
        elif not self.dropped:
            self.dropped = any(k not in C.OTHER_KEYS[:2] for k in dead)
        return {x: v for x, v in env.items() if x not in dead} if dead else env

    def live_locals(self, chunk, addr, stack, env):
        """env without the GPL locals that no code ahead of (chunk, addr, stack) reads. For the collapsed tries, which
        have no room: Acar (G1280001) got 921 copies of each line after his menu, one per set of flags his questions had
        left, and fitted no try once his Goodbye closed the menu (loop_tests)."""
        have = [k for k in env if isinstance(k, tuple) and len(k) == 3 and k[0] in self.LOCALS]
        if not have:
            return env
        read = set()
        for x, v in env.items():
            if x == 'accum' or isinstance(x, tuple) and x[0] in ('cmp', 'cmpo'):     # tests still to come
                self._reads(v, chunk, read)
                for f in stack:
                    self._reads(v, f[0], read)
        for at in ((chunk, addr), *stack):
            ahead = self.reads_ahead(*at)
            if ahead is None:
                return env
            read |= ahead
        dead = {k for k in have if k not in read}
        dead |= {k for k in env if isinstance(k, str) and k.startswith('_mark') and k[5:] not in map(str, read)}
        dead |= {f'_was{k}' for k in dead if f'_was{k}' in env}
        return {x: v for x, v in env.items() if x not in dead} if dead else env

    LOCALS = ('lflag', 'lnum', 'lbignum', 'lstr')

    def reads_ahead(self, chunk, addr):
        """The variables that code from `addr` to the end of its call can read, calls and menu replies followed (a
        superset: every path, writes on the way ignored); None when it calls code not known here."""
        if (chunk, addr) not in self.ahead:
            out = set()
            for x in self.code_ahead(chunk, addr):
                if x is None:
                    out = None; break
                c, ins = x
                plain = ins.name == 'SET' and isinstance(ins.args[0], tuple) and ins.args[0][0] == 'var'
                self._reads(ins.args[1:] if plain else ins.args, c, out)
                if ins.name == 'MENU' and ins.extra:
                    for text, func, cond in ins.extra['entries']:
                        self._reads((text, cond), c, out)
            self.ahead[chunk, addr] = out
        return self.ahead[chunk, addr]

    def code_ahead(self, chunk, addr, stop=None):
        """(chunk, instruction) for the code that can run from `addr` to the end of its call, calls and menu replies
        followed, each once, and none past the place `stop`; None for a call of code not known here."""
        seen, work = {stop}, [(chunk, addr)]
        while work:
            at = c, a = work.pop()
            if at in seen:
                continue
            seen.add(at)
            ch = self.chunk(c); k = ch.index(a)
            if k is None:
                continue                                   # run() ends there
            ins = ch.ins[k]; n = ins.name; nxt = (c, a + ins.size)
            yield c, ins
            if n in ('EXIT_GPL', 'LOCAL_RET', 'END_FUNCTION', 'FIGHT'):
                continue
            if n in ('ELSE', 'WEND', 'JUMP'):
                work.append((c, gplir.addr_of(ins.args[0]))); continue
            work.append(nxt)
            if n in ('IF', 'WHILE'):
                work.append((c, ch.false_target(ins)))
            elif n in ('IFCOMPARE', 'ORELSE'):
                work.append((c, gplir.addr_of(ins.args[n == 'IFCOMPARE'])))
            elif n == 'CALL_LOCAL':
                work.append((c, gplir.addr_of(ins.args[0])))
            elif n == 'CALL_GLOBAL':
                tc = C.static(ins.args[1], {}, c)
                if not isinstance(tc, int):
                    yield None
                    continue
                work.append((tc, C.call_entry(tc, gplir.addr_of(ins.args[0]))))
            elif n == 'MENU' and ins.extra:
                for text, func, cond in ins.extra['entries']:
                    if (f := gplir.addr_of(func)) is not None:
                        work.append((c, f))

    def still_zero(self, chunk, addr, stack, key):
        """The talk handler's code can't have set the local flag `key` when it comes to (chunk, addr), and it comes
        there once: the place is not ahead of itself. For a flag that widen dropped (GPL 278@0x00d6, after the
        greeting)."""
        if self.entry is None:
            return False
        at = (chunk, addr, stack, key)
        if at not in self.zeros:
            v = ('var', *key[:2]); ch = self.chunk(chunk); ins = ch.ins[ch.index(addr)]
            ahead = ((chunk, addr + ins.size), (chunk, ch.false_target(ins)), *stack)
            self.zeros[at] = not any(x is None or (x[0], x[1].addr) == (chunk, addr)
                                     for f in ahead for x in self.code_ahead(*f)) and all(
                x is not None and not (x[0] == key[2] and x[1].name == 'SET' and x[1].args[0] == v
                                       and C.static(x[1].args[1], {}, key[2]) != 0)
                for x in self.code_ahead(*self.entry, (chunk, addr)))
        return self.zeros[at]

    def widen(self, kind, chunk, addr, stack, env, pending=(), carry=False):
        """Limit path sensitivity: after WIDEN distinct environments at one location, drop the
        environment there (conditions then become runtime Global() checks). Variables written by the
        `pending` actions (on the transition into this state) are kept: GemRB evaluates this state's
        transition triggers before those queued actions run, so a runtime check would see stale values.
        When those actions are SetGlobals only (IE_DLG_IMMEDIATE, stale_writes is empty), the written values
        are kept too for another WIDEN variants (they are known, and keep later IFs static), then dropped as
        well (Outcast G2010001: its menu replies set 10-18 flags each, every combination was a state).
        carry: a root state, whose `pending` actions run on its own exits: what they write is stale there, SetGlobals
        too (G1720001 tested L170F05, set by the talk before, ahead of its reset, and closed after the greeting).
        Only known values are kept for it: a test of an unknown one is assumed true (G1030001 offered every topic,
        Notaku, G1500001, asked about the giant skeleton each time)."""
        loc = (kind, chunk, addr, stack)
        env = {k: v for k, v in env.items() if k != gamelevel.KEY} if gamelevel.KEY in env else env
        env = self.drop_changed_marks(env, pending)
        env = C.drop_moved_counts(self.live_registers(
            chunk, addr, stack, env if isinstance(kind, tuple) else condstore.settle(env)))      # a tuple: a root page,
        # whose triggers are tested before the `pending` actions
        env = C.widen_counts(self.ctx, chunk, addr, stack, env)
        written = {m for a in pending for m in _sets(a)}
        stale = stale_writes(pending)
        unknown = {C.var_name(k[0], k[1], k[2] if len(k) > 2 else chunk) for k, v in env.items()
                   if isinstance(k, tuple) and k[0] != 'cmp' and not isinstance(v, (int, str))
                   and f'_mark{k}' not in env} if carry else ()
        if C.GAME == 'ds2':
            env = C.settled(env, stale | written if carry else stale, chunk)
        env = C.settled_rolls(env, rolled(pending) if carry or not immediate(pending) else (), chunk)
        if carry:
            stale = written.difference(unknown)
        key = (kind, chunk, addr, stack, self.fz(env))
        if key in self.memo:
            return env, key
        if any(n <= len(C.PARTY_SLOTS) for _, n in C.party_slots_of(env)):
            return env, key                  # inside a loop over the party's names (names_members): one pass per
            #                                  slot; without its slot it began again and never ended (GPL 52@0x120f)

        def keep(names):
            # object registers (gname[8]/[12], core.set_register) are kept: no runtime variable holds them
            # so are string_switch choices: no token holds them at runtime
            # and the members of a party menu (partymenu): only the walk knows them
            # and a carried sentence (split_text): it is text, not a variable
            # and the click facts (_click_owner, _click_gname7): fixed for the whole dialog (core.range_formula)
            # and a known routine's result cases (core.known_routine): its variable is never written
            # but not what a masked copy was copied from (core.note_mask): its variable holds the value by then, and
            # each copy known or overwritten doubled the menu states (G1720001 -> TooBig)
            # and an item's total (core.count_var_set) whose variable has no mark to read back
            # and the starting handler's owner (gname[6]/[7], bafbuild.start_dialog): fixed for the dialog
            # so is the mode the handler ran in (_mode, bafbuild.know_mode)
            # so is what the move box that fired answers (bafbuild.box_cells)
            # and the literals a tested string is known not to be (core.string_test_seed)
            # and the search a flag's global may stand for (core.search_flag_set), or the test of an IF (flag_cases)
            out = {k: v for k, v in env.items() if (isinstance(k, str) and
                                                    k.startswith(('_reg', 'prefix', '_click', '_cases',
                                                                  '_owner', '_actor', '_mode', '_srch', '_strt', '_mark', C.BOX_CELLS))) or
                    (isinstance(k, str) and k in C._COUNT_KEYS and
                     (not C.mark_count(k) or C.var_name(*C._COUNT_KEYS[k][:2], (*C._COUNT_KEYS[k], chunk)[2]) in names)) or
                    (isinstance(v, tuple) and v[:1] == ('choice',)) or partymenu.is_marker(v) or isinstance(k, tuple) and
                    (k[0] in ('cmp', 'cmpo') or C.scratch_name(k) in names
                     or (k[0] == 'lstr' and C.string_test_var(k[1], k[2]) in names)
                     or (k[0] == 'f25' and len(k) == 3 and f'F25_{k[1]}_{k[2]}' in names)
                     or (k[0] == 'f86' and C.field86_name(k[1]) in names)
                     or C.var_name(k[0], k[1], k[2] if len(k) > 2 else chunk) in names)}
            for k in [k for k in out if f'_copyu{k}' in env]:      # a copy still pending: what it copies
                out.update({x: env[x] for x in (f'_callv{k}', f'_copyu{k}') if x in env})
            # unknown, but its own global has it (do_set)
            out.update({f'_sum{k}': env[f'_sum{k}'] for k in list(out) if out[k] is C.OPAQUE and f'_sum{k}' in env})
            out.update({k: env[k] for k in flags})
            out.update({f'_was{k}': env[f'_was{k}'] for k in list(out) if f'_was{k}' in env})
            return out
        # the exit flags of the menu loops around it, in the collapsed tries: else every answer page of the loop
        # also has the exits of the code after it (G1280001: 27 MB, 20 s to open)
        flags = [k for k in self.loop_tests(chunk, addr, stack) if isinstance(env.get(k), int)] if self.collapse else ()
        kept = keep(written)
        if len(keep(stale)) != len(env):                   # a subset: dropping would change env
            self.widen_moot = False
        if self.variants.get(loc, 0) >= self.widen_limit:
            # First forget only what is known about scratch fields (F25_<oid>: a runtime test reads them), so that
            # they do not cost the script's own variables (GPL 163@0x027a: a TELEPORT to lnum[0..2]).
            slim = {k: v for k, v in env.items()
                    if not (isinstance(k, tuple) and C.scratch_name(k)) or C.scratch_name(k) in stale}
            if len(slim) != len(env):
                key = (kind, chunk, addr, stack, self.fz(slim))
                loc3 = ('scratch', loc)
                if key in self.memo:
                    return slim, key
                if self.variants2.get(loc3, 0) < self.widen_limit:
                    self.variants2[loc3] = self.variants2.get(loc3, 0) + 1
                    return slim, key
            key = (kind, chunk, addr, stack, self.fz(kept))
            if key in self.memo or len(stale) == len(written):
                return kept, key
            if self.variants2.get(loc, 0) >= self.widen_limit:
                env = keep(stale)
                return env, (kind, chunk, addr, stack, self.fz(env))
            self.variants2[loc] = self.variants2.get(loc, 0) + 1
            return kept, key
        self.variants[loc] = self.variants.get(loc, 0) + 1
        return env, key

    # ---------------------------------------------------------------- main walker
    def run(self, chunk, addr, stack, env, actions):
        """_memo_run with a nesting budget: a loop whose body branches on runtime values recurses once per
        iteration with ever longer actions (DS2 G2560001: 6659 levels, then RecursionError after 2 minutes)."""
        try:
            here = (self.depth, chunk, addr, stack, self.fz(self.live_registers(chunk, addr, stack, env)))
            hash(here)
        except TypeError:
            here = None
        if here is not None and here in self.active:
            # back at a location (same state being built, stack and environment) this nested run already
            # passed: a loop with no text whose body branches on runtime values each pass (DS2 256@0x38d via
            # 245@0x511). Unrolled it never converges. Its text-free IFs fork 2^n each pass (G2560001: 9436
            # transitions of ~40 actions), so first the driver retries with them run by a script (collapse);
            # what still loops is cut like MAX_STEPS does
            if not self.collapse:
                raise TooBig(self.name)
            self.note(chunk, None, f'loop at {addr:#x} branches each pass: ends the dialog')
            return [Alt(('const', True), actions, END)]
        self.nest += 1
        if here is not None:
            self.active.add(here)
        try:
            if self.nest > MAX_NEST:
                raise TooDeep(self.name)
            return self._memo_run(chunk, addr, stack, env, actions)
        finally:
            self.nest -= 1
            self.active.discard(here)

    def _memo_run(self, chunk, addr, stack, env, actions):
        """Execute from (chunk, addr) until a state is produced or the script ends -> list[Alt].
        Below the root it is memoized on (location, stack, environment, variables the pending actions
        write): a returned Alt's actions start with `actions`, so a hit swaps that prefix (many paths
        reach one exit function with the same environment). widen() only looks at the written variables.
        A run that put a call among the pending actions, or could not (`computed`), is reused for the very same
        pending actions only: swapping the prefix would lose or repeat actions (`exact`; _added checks the rest).
        At the root the pending actions are part of the state key (carry), so no memo there."""
        if self.depth == 0:
            return self._run(chunk, addr, stack, env, actions)
        env = self.live_registers(chunk, addr, stack, env)
        try:
            key = (chunk, addr, stack, frozenset(env.items()), _action_facts(tuple(actions)), self.in_reply())
            hash(key)
        except TypeError:
            return self._run(chunk, addr, stack, env, actions)
        same = (key, tuple(actions))
        hit = self.run_memo.get(key)
        if hit is None and (hit := self.run_memo.get(same)) is not None:
            self.exact.add(self.depth)
        if hit is None:
            outer = self.depth in self.exact
            self.exact.discard(self.depth)
            alts = self._run(chunk, addr, stack, env, actions)
            # A miss retains every path, even if no later run copies it. Charge the
            # condition, fixed overhead and action slots (also copied by _added).
            self.memo_bytes += sum(192 + len(C.formula_text(a.cond)) + 16 * len(a.actions) for a in alts)
            if self.memo_bytes > MEMO_BASE and self.memo_bytes > memo_limit(len(self.states), self.actions_made):
                # As with the CNF budget, retry without the cell tests that
                # multiplied these paths before giving up on precise branches.
                if self.cells and C.CELL_TESTS:
                    raise CellsTooBig(self.name)
                raise TooBig(self.name)
            added = None if self.depth in self.exact else _added(alts, list(actions))
            self.run_memo[same if added is None else key] = (alts, added)
            if outer or added is None:
                self.exact.add(self.depth)
            return alts
        alts, added = hit
        self.copies += len(alts)                       # a hit still copies its alternatives (memory)
        if self.copies > MAX_COPIES:
            raise TooBig(self.name)
        if added is None:
            return [Alt(a.cond, list(a.actions), a.target, a.label) for a in alts]
        whole, bare = list(actions), _split_pic(actions)[0]
        return [Alt(a.cond, (bare if dropped else whole) + new, a.target, a.label)
                for a, (dropped, new) in zip(alts, added)]

    def _run(self, chunk, addr, stack, env, actions):
        env = dict(env); actions = list(actions)
        self.runs += 1
        if self.runs > MAX_RUNS and self.runs > MAX_RUNS * (2 if self.widen_limit == 0 and self.both_sides() else 1):
            raise TooBig(self.name)
        steps = 0
        passes = set()                                     # WHILE addresses passed with a constant-true test
        while True:
            steps += 1
            if steps > MAX_STEPS:
                self.note(chunk, None, f'step limit at {addr:#x} (non-dialog loop?)')
                return [Alt(('const', True), actions, END)]
            ch = self.chunk(chunk)
            k = ch.index(addr)
            if k is None:
                self.note(chunk, None, f'jump into the middle of an instruction at {addr:#x}')
                return [Alt(('const', True), actions, END)]
            ins = ch.ins[k]
            nxt = addr + ins.size
            n = ins.name
            if n not in ('IF', 'WHILE'):
                C.HERE[:] = chunk, addr
            root = self.depth == 0                        # no state yet: nothing to attach actions to
            # TALKTO can enter the dialog directly, without a BCS handler to
            # sample combat. Keep a script's answer when it supplied one.
            if '_mode' not in env and (chunk, addr) in C.MODE_REFUSALS[C.GAME] and C.reads_mode(ins):
                calm = ('lit', 'CombatCounter(0)')
                return self.fork(chunk, stack, [
                    (C.negate(calm), addr, {**env, '_mode': 1}, actions),
                    (calm, addr, {**env, '_mode': 0}, actions)])
            if (C.GAME, chunk, addr) == ('ds2', 30, 0x057c):
                # The tunnel's move and the room's 6081 -> 81 mail are still queued.
                # Let D20102 test for her, run her regular GPL 33 and then arm
                # the sight handler (30@0591). Leave the earlier duplicate test alone.
                sight = self.ctx.entity_handler('L', 81, 39, 200, 8, 'CREATE_INLOS_TRIGGER')
                actions = actions + [f'SetGlobal("DSDARIYA","GLOBAL",{sight})']
                addr = 0x059c
                continue
            if (C.GAME, chunk, addr) in C.KNOWN_STRETCHES and C.known_routine(chunk, addr, env):
                addr = C.KNOWN_STRETCHES[C.GAME, chunk, addr]; continue
            if onecall.starts(('GPL ', chunk), addr, self.ctx) and (alts := self.one_call(chunk, addr, stack, env, actions)):
                return alts
            if (forks := A.path_forks(chunk, addr, env)) is not None:      # one path per value of a variable
                ways = []
                for f, t_env in forks:
                    at, end = addr, A.TEXT_LOOPS.get((chunk, addr))
                    if end and (text := self.loop_text(chunk, addr, end, t_env)) is not None:
                        at, t_env = end, {**env, 'prefix': env.get('prefix', ()) + text} if text else env
                    ways.append((f, at, t_env, actions))
                return self.fork(chunk, stack, ways)
            if A.page_break(ins, chunk) and not root:
                if self.passed_break != (chunk, addr):
                    return self.break_page(chunk, addr, stack, env, actions)
                self.passed_break = None
            A.know_bits(ins, env, chunk, stack)
            if (stop := A.script_part(ins, chunk, stack)) is not None:
                written, _, reads = self.silent_body(chunk, addr, stop, stop)
                if written is not None:
                    self.call_script(chunk, k, stop, env, actions, written, reads, seeded=False)
                    addr = stop; continue
            if (ways := fans.step(self, chunk, ins, env, actions)) is not None:      # DS2's ten fans
                if len(ways) > 1:
                    return self.fork(chunk, stack, ways)
                (_, addr, env, actions), = ways; continue
            if self.fork_sets and (way := idvars.pick(ins, env, chunk, ch)) is not None:    # an object id in a variable
                if way[0] == ('num', 1):                   # only one object it can be
                    env = idvars.split(env, way[1]); continue
                alts = self.branch(chunk, addr, addr, stack, idvars.split(env, way[1]), actions, way[0], ins,
                                   else_env=idvars.split(env, way[2]))
                if alts is not None:
                    return alts
            if 'prefix' in env and not self.prefix_flow(ins, env, chunk, stack):
                return self.flush_prefix(chunk, addr, stack, env, actions, root)
            if n == 'PRINT_STRING' and self.control(ins, env, chunk):
                addr = nxt; continue                       # END/CLOSE marker with no text before it
            if n in ('PRINT_STRING', 'PRINT_NEWLINE') or (n == 'PRINT_NUMBER' and self.number_of(ins, env, chunk)[0] is not None):
                cut = self.split_text(chunk, addr, env)
                if cut:                                    # a sentence cut by a switch: carry it into the cases
                    actions.extend(cut[3])                 # the SETs between the pieces
                    env, addr = {**cut[2], 'prefix': env.get('prefix', ()) + cut[0]}, cut[1]; continue
                non_pic, pic = _split_pic(actions) if root else (actions, None)
                before = ([portrait_action(pic)] if pic else []) if root else actions
                target = self.text_state(chunk, addr, stack, env, non_pic, carry=root)
                if C.GAME == 'ds1' and (chunk, addr) in WITHOUT_LEGCRUSHER:
                    # Share the replies, whether this is an opening SAY or Kurzak's menu answer.
                    key = ('without_legcrusher', target)
                    if key not in self.memo:
                        other = self.new_state(key, WITHOUT_LEGCRUSHER[chunk, addr])
                        self.states[other]['trans'] = copy.deepcopy(self.states[target]['trans'])
                        if (chunk, addr) == (136, 0x130):
                            # Drop GO (0161) and CREATE_NOORDERS_TRIGGER (0167) on death.
                            # The music and the arena counter belong to both calls.
                            orders = ('SetGlobal("OR326",', 'ActionOverride("DS326",', 'SetGlobal("TN326",')
                            for trans in self.states[other]['trans']:
                                trans['actions'] = [a for a in trans['actions'] if not a.startswith(orders)]
                    dead = ('lit', 'Dead("DS326")')
                    return [Alt(dead, before[:], self.memo[key]), Alt(('not', dead), before, target)]
                return [Alt(('const', True), before, target)]
            if n == 'MENU':
                non_pic, pic = _split_pic(actions) if root else (actions, None)
                if root and condstore.untold(ins, env, chunk, arithmetic_writes(non_pic)):
                    key = ('sum', chunk, addr, stack, self.fz(env), tuple(non_pic))
                    if key not in self.memo:               # its replies ask for what these actions compute
                        idx = self.new_state(key, HELPER)
                        self.depth += 1
                        try:
                            self.states[idx]['trans'] = self.continue_trans([Alt(('const', True), non_pic, self.menu_state(
                                chunk, addr, stack, env, None, [], non_pic))])
                        finally:
                            self.depth -= 1
                    return [Alt(('const', True), [portrait_action(pic)] if pic else [], self.memo[key])]
                return [Alt(('const', True), ([portrait_action(pic)] if pic else []) if root else actions,
                            self.menu_state(chunk, addr, stack, env, None, [], non_pic, carry=root))]
            if n in NOOP:
                self.show_pic(ins, env, chunk, actions); addr = nxt; continue
            if n == 'ACCUM' and (pay := self.pay_at_most(ch, k)):
                var, addr = pay                            # take min(gold, var): one negative money action
                actions.extend(A._money_computed(('bin', (var, '*', ('num', -1))), chunk))
                env.pop(C.var_key(var, chunk), None); continue
            if n == 'ACCUM':
                if (C.GAME, chunk) == ('ds1', 137) and addr in (0x0f4c, 0x0f6d):
                    ways = C.alarm_sight(ch, k, env, lambda e, test: self.cond_of(e, env, chunk, test, actions=actions))
                    return self.merge_alts([
                        Alt(C.simplify(('and', [f, a.cond])), a.actions, a.target, a.label)
                        for target, found, f in ways for a in self.run(chunk, target, stack, found, actions)])
                if chunk == 137 and addr == 0x10b0 and '_alarm_other' in env:
                    env['accum'] = ('num', int(env.pop('_alarm_other') == 37))
                    env.pop('accumv', None); addr = nxt; continue
                e, acts, whys = A.accum_effects(ins.args[0], env, chunk, self.ctx)
                actions.extend(acts)
                for why in whys:
                    self.note(chunk, ins, why)
                env['accum'] = e; env.pop('accumv', None)
                addr = nxt; continue
            if n in ('IF', 'WHILE') and has_yes_no(env.get('accum')) and not root and not self.in_reply():
                # the question was printed on the page run() goes on from, with a call or an IF in between
                # (GPL 120@0x0df9 "Do you want to leave the sewers?"): the answers are that page's replies
                return [Alt(t['cond'], t['actions'], t['next'], t['text'])
                        for t in self.yes_no_trans(chunk, addr, stack, env, actions)]
            if n in ('IF', 'WHILE'):
                tgt = ch.false_target(ins)
                if n == 'IF' and (new := self.cull_gate(chunk, ch, k, tgt, env, actions)) is not None:
                    actions = new; addr = tgt; continue
                if n == 'WHILE' and (got := A.near_cull(env.get('accum', ('num', 0)), ch.ins[k + 1:k + 3], env, chunk,
                                                        self.ctx)) is not None:
                    actions.extend(got); addr = tgt; continue
                if n == 'WHILE' and (got := loops.step(ch, k, env, chunk, self.ctx, None)) is not None:
                    actions.extend(got[0]); addr = got[1]; continue
                if n == 'WHILE' and (got := renameloop.translate(ch, k, env, chunk, self.ctx)) is not None:
                    actions.extend(got); addr = tgt; continue
                if n == 'WHILE' and (got := loops.rise(ch, k, env, chunk, self.ctx)) is not None:
                    actions.extend(got); addr = tgt; continue
                if n == 'WHILE' and (got := loops.reroll(ch, k, env, chunk, self.ctx, None)) is not None:
                    actions.extend(got[0]); addr = got[1]; continue
                if n == 'WHILE' and (got := A.away_loop(ch, k, env, chunk, self.ctx)) is not None:
                    actions.extend(got); addr = tgt; continue
                if n == 'IF':
                    env['accum'], nxt = C.others_chain(env.get('accum', ('num', 0)), ch, k, tgt, env)
                f = self.cond_of(env.get('accum', ('num', 0)), env, chunk, ins, quiet=True, actions=actions)
                if n == 'IF' and f[0] != 'const' and C.GAME == 'ds2':
                    acts = self.flag_loads(chunk, ch, k, tgt, env)
                    if acts is not None:
                        end = gplir.addr_of(ins.args[0])
                        j = ch.index(end)
                        if ch.ins[j].name == 'ELSE':
                            end = gplir.addr_of(ch.ins[j].args[0])
                        actions.extend(acts); addr = end; continue
                hit = partymenu.hit_loop(ch, k) if n == 'WHILE' and f == ('const', True) else None
                if hit:                                   # the first member it finds, or none
                    return self.fork(chunk, stack, [
                        (g, hit[-1], e, actions + acts) for g, e, acts in partymenu.hit_ways(hit, env, chunk)])
                menu = partymenu.step(ch, k, env, chunk, self.ctx) if n == 'WHILE' and f == ('const', True) else None
                if menu:                                  # DS2's "Who will drink?": the loops of a party menu
                    actions.extend(menu[0]); addr = menu[1]
                    continue
                if n == 'WHILE' and f == ('const', True):
                    wend = ch.ins[ch.index(tgt) - 1]
                    if wend.name == 'WEND' and loops.cell_loop(ch, gplir.addr_of(wend.args[0]), wend.addr, env, chunk):
                        # cells and doors, every counter known: all in this response. A script it called started
                        # without the counters and did the first cell only (GPL 187@0x04f9, 188@0x07cb, 323@0x0293)
                        addr = nxt; continue
                if n == 'WHILE' and f == ('const', True):
                    # a GETPARTY name loop: a pass per slot; a loop with constant bounds (`WHILE lnum[2] <=
                    # gnum[60]`: GPL 163@0x0d4b clears rubble row by row): a pass per value of its counter
                    pk = (chunk, addr, stack, C.party_slots_of(env),
                          C.static_test_vars(env.get('accum', ('num', 0)), env, chunk))
                    if pk in passes:
                        # still true after a pass that changed nothing it reads: the test is one we can't
                        # evaluate (GPL 14@0x06f8 ends when the body renames OTHER). One pass, not one per
                        # step up to MAX_STEPS with the body's actions each time.
                        self.note(chunk, ins, 'loop condition assumed true: one pass')
                        addr = tgt; continue
                    passes.add(pk)
                if n == 'WHILE' and f != ('const', False):
                    written, forks, reads = self.silent_body(chunk, nxt, addr, tgt)
                    if written is not None and (forks or f[0] != 'const'):
                        if (acts := condstore.region(self, chunk, addr, tgt, env, actions)) is not None:
                            actions.extend(acts); addr = tgt; continue    # it only assigns: done before the next page
                        # a dynamic loop with no text (random loot, merchant stock, walking NPCs): unrolling
                        # it forks every pass; a script runs it (bafbuild, from the dialog's host scripts)
                        self.call_script(chunk, k, tgt, env, actions, written, reads)
                        addr = tgt; continue
                register_if = n == 'IF' and addr in condstore.REGISTER_IFS.get((C.GAME, chunk), ())
                if n == 'IF' and not register_if and f[0] != 'const' and (end := condstore.silent(self, chunk, k, tgt)):
                    if self.collapse or not self.fork_conds:
                        acts = condstore.region(self, chunk, addr, end, env, actions)
                        if acts is not None:                # an IF that only assigns constants: no fork
                            actions.extend(acts); addr = end; continue
                    else:
                        self.saw_conds = True
                called = n == 'IF' and addr in condstore.CALLED_IFS.get((C.GAME, chunk), ())
                forked = register_if or (n == 'IF' and addr in condstore.FORKED_IFS.get((C.GAME, chunk), ()))
                if (C.GAME, chunk, addr) == ('ds2', 210, 0x0a3c) and self.name in ('G2070469', 'G2090001'):
                    forked = True  # the speaker's script lacks the region for Prosser's CLONE
                if (self.collapse or called) and not forked and n == 'IF' and f[0] != 'const':
                    written, _, reads = self.silent_body(chunk, nxt, tgt, tgt)
                    flags = self.loop_tests(chunk, addr, stack) if written else set()
                    if written and written <= flags and not self.auto_close:
                        self.note(chunk, ins, 'the menu stays open when no reply is left (dialog too big)')
                        addr = tgt; continue
                    self.closes = self.closes or bool(written and written & flags)
                    if written is not None and not written & flags:
                        # last resort (driver): independent text-free IFs after a text (guards turn hostile if
                        # present) fork 2^n transitions; a script runs the IF instead
                        acts = condstore.call_if(self, chunk, k, tgt, env, actions, written, reads)
                        if acts is not None:                # ... or only its body, the test done here
                            actions.extend(acts); addr = tgt; continue
                        if self.collapse:
                            cases = self.flag_cases(chunk, addr, stack, nxt, tgt, f, env, actions)
                            self.call_script(chunk, k, tgt, env, actions, written, reads)
                            for key, x in cases.items():
                                self.flag_mark(key, x, env, actions)
                            addr = tgt; continue
                if n == 'IF' and f[0] != 'const':
                    sw = self.string_switch(chunk, k, stack, env)
                    if sw:                                 # menu reply texts picked by a switch: no fork
                        end, vals = sw
                        env.update(vals); addr = end; continue
                guard = n == 'IF' and self.exit_guard(chunk, nxt)
                alts = self.branch(chunk, nxt, tgt, stack, env, actions, env.get('accum', ('num', 0)), ins,
                                   guard=guard)
                if alts is not None:
                    return alts
                f = self.cond_of(env.get('accum', ('num', 0)), env, chunk, ins, guard=guard, quiet=True, actions=actions)
                addr = nxt if f[1] else tgt; continue
            if n in ('ELSE', 'WEND', 'JUMP'):
                addr = gplir.addr_of(ins.args[0]); continue
            if n == 'CALL_LOCAL':
                if renameloop.chain_first(chunk, addr) or C.known_routine(chunk, gplir.addr_of(ins.args[0]), env):
                    addr = nxt; continue
                stack = push(stack, (chunk, nxt)); addr = gplir.addr_of(ins.args[0]); continue
            if n == 'CALL_GLOBAL':
                tchunk = C.static(ins.args[1], env, chunk)
                if not isinstance(tchunk, int):
                    self.note(chunk, ins, 'computed global call'); addr = nxt; continue
                got = A.cull_routine(tchunk, gplir.addr_of(ins.args[0]), env, chunk, self.ctx)
                if got is not None:                       # the cull loop (actions.cull_routine)
                    actions.extend(got[0])
                    if got[1]:
                        self.note(chunk, ins, got[1])
                    addr = nxt; continue
                if C.known_routine(tchunk, gplir.addr_of(ins.args[0]), env):
                    addr = nxt; continue
                if (C.GAME, tchunk, gplir.addr_of(ins.args[0])) in TAIL_CALLS and not root and self.name in self.ctx.dialog_hosts:
                    alts = self.reply_tail_call(chunk, addr, stack, env, actions, False)
                    if alts is not None:
                        return alts
                stack = push(stack, (chunk, nxt)); chunk = tchunk
                addr = C.call_entry(tchunk, gplir.addr_of(ins.args[0])); continue
            if n in ('LOCAL_RET', 'END_FUNCTION'):
                if not stack:
                    return [Alt(('const', True), actions, END)]
                (chunk, addr), stack = stack[-1], stack[:-1]; continue
            if n == 'EXIT_GPL':
                return [Alt(('const', True), actions, END)]
            if (C.GAME, chunk, addr) == ('ds2', 272, 0x00a2):
                # GETXY(gname[6]) is symbolic. Resume the pending death in the
                # area script, which knows the corpse's name (instances).
                return [Alt(('const', True), actions + ['SetGlobal("DSMINERWAIT","GLOBAL",0)'], END)]
            if n == 'SHOP':
                # the store opens when the dialog ends (BG2 store dialogs end on StartStore); the DS lines
                # after SHOP (a remark on what was bought) would run before any trade, so they are dropped
                oid = stores.merchant(ins.args[0], self.ctx, self.name, env)
                acts, why = stores.open_shop(oid, self.ctx)
                if why:
                    self.note(chunk, ins, why); addr = nxt; continue
                after = ch.ins[k + 1] if k + 1 < len(ch.ins) else None
                if C.GAME == 'ds2' and after is not None and after.name == 'TELEPORT' and after.args[0] == ins.args[0]:
                    # the merchant made for this trade (GPL 148, 157, 158) goes away again; the STO needs no actor
                    away, why = A.map_action(after, env, chunk, self.ctx)
                    if why:
                        self.note(chunk, after, why)
                    actions = actions + away
                from translate import fields
                closed = stores.closed_hours(oid)
                if closed != ('const', False):
                    self.shop_hours[acts[0]] = closed
                return [Alt(('const', True), actions + fields.after_shop(ins, chunk, self.ctx) + acts, END)]
            if n == 'COMPARE':
                sw = self.string_switch(chunk, k, stack, env)
                if sw:                                     # menu reply texts picked by a switch: no fork
                    end, vals = sw
                    env.update(vals); addr = end; continue
                rolled = self.rolled_text(chunk, k, env) if self.collapse or A.rolled_page(ins, chunk) else None
                if rolled:
                    return self.roll_page(chunk, ins, rolled, stack, env, actions)
                if (ways := A.falls(ins, env, chunk)) is not None:
                    return self.fork(chunk, stack, [(f, addr, {**env, **known}, actions) for f, known in ways]) or \
                        [Alt(('const', True), actions, END)]
                C.open_switch(env, len(stack))
                env[('cmp', len(stack))] = (ins.args[0], False)
                addr = nxt; continue
            if n == 'IFCOMPARE':
                key = ('cmp', len(stack))
                cexpr, matched = env.get(key, (('num', 0), False))
                nxt_case = gplir.addr_of(ins.args[1])
                if matched:
                    addr = nxt_case; continue
                test = C.case_test(cexpr, ins.args[0], env, chunk)
                env2 = dict(env); env2[key] = (cexpr, True)
                if self.collapse and (C.GAME, chunk, ins.addr) != TUNNEL_ROLL and self.has_random(
                        self.cond_of(test, env, chunk, ins, quiet=True)):
                    # last resort (driver): a random switch takes its first case (no player-visible choice)
                    self.note(chunk, ins, 'random switch fixed to its first case (dialog too big)')
                    env = env2; addr = nxt; continue
                alts = self.branch(chunk, nxt, nxt_case, stack, env2, actions, test, ins, else_env=env)
                if alts is not None:
                    return alts
                f = self.cond_of(test, env, chunk, ins, actions=actions)
                if f[1]:
                    env = env2; addr = nxt
                else:
                    addr = nxt_case
                continue
            if n == 'ORELSE':
                if env.get(('cmp', len(stack)), (None, False))[1]:
                    addr = gplir.addr_of(ins.args[0]); continue
                addr = nxt; continue
            if n == 'CMPEND':
                C.close_switch(env, len(stack)); addr = nxt; continue
            if n == 'SET':
                alts = self.set_forks(ins, env, chunk)
                if alts:                                   # SEARCH / RAND: one alternative per value
                    C.clobber_registers(ins.args[1], env)
                    key, name = C.var_key(ins.args[0], chunk), C.var_name(ins.args[0][1], ins.args[0][2], chunk)
                    C.forget(env, key); C.forget_copies(env, key)
                    return self.fork(chunk, stack, [
                        (f, nxt, {**env, key: v, **gamelevel.known(ins.args[1], env, i)},
                         actions + [f'SetGlobal("{name}","GLOBAL",{v})']) for i, (f, v) in enumerate(alts)])
                if (cases := C.count_copy_cases(ins, env, chunk)) is not None:
                    return self.count_copy(ins, cases, chunk, nxt, stack, env, actions)
                self.do_set(ins, env, actions, chunk); addr = nxt; continue
            if n in ('BYTE+=', 'WORD+=', 'LONG+=', 'BYTE-=', 'WORD-=', 'LONG-='):
                alts = self.addsub_forks(ins, env, chunk)
                if alts:                                   # static int += / -= small RAND: split to keep value exact
                    C.clobber_registers(ins.args[1], env)
                    sign = 1 if n.endswith('+=') else -1
                    key, name = C.var_key(ins.args[0], chunk), C.var_name(ins.args[0][1], ins.args[0][2], chunk)
                    cur = env[key]
                    C.forget(env, key); C.forget_copies(env, key)
                    ways = []
                    for f, dv in alts:
                        delta = sign * dv
                        act = [f'SetGlobal("{name}","GLOBAL",{cur + delta})'] if delta else []
                        ways.append((f, nxt, {**env, key: cur + delta}, actions + act))
                    return self.fork(chunk, stack, ways)
            if (cs := A.cull_subtract(ins, env, chunk)) is not None:
                # `gnum[95] -= gnum[62]` after a cull (GPL 193@0x0722, 195@0x06e4): one decrement per standing copy
                new = A.cull_overrides(actions, *cs) if cs[1] else actions
                if new is not None:
                    actions = new
                    if cs[1]:
                        env.pop(C.var_key(ins.args[0], chunk), None)
                    addr = nxt; continue
            # everything else: action mapping
            acts, why = A.map_action(ins, env, chunk, self.ctx)
            actions.extend(acts)
            if why:
                self.note(chunk, ins, why)
            if n == 'FIGHT':
                # DS FIGHT exits the GPL script to start combat (no EXIT_GPL follows it, so the next byte is
                # often another handler, e.g. DS2 GPL 324@0x08d4 -> fight-over handler @0x08d5)
                return [Alt(('const', True), actions, END)]
            if n == 'REQUEST' and C.static(ins.args[0], env, chunk) == 14 and not why:
                # ARENA_BOUT: DS goes on after the fight, a dialog can't wait. It ends here; the script that
                # started it runs again once the bout is over (actions.arena_bout, bafbuild.bout_blocks)
                return [Alt(('const', True), actions, END)]
            if acts and A.ends_handler(ins, env, chunk, self.ctx):
                return [Alt(('const', True), actions, END)]
            addr = nxt

    @staticmethod
    def pay_at_most(ch, k):
        """`IF gname[10] < v: v = gname[10]; v *= -1; CHANGE_MONEY(v)` from instruction k (DS1 GPL 24@0x0cc2,
        the caravan fine): the party pays v, or all its money if it has less. GemRB's gold change on a negative
        amount stops at 0 (actions._money_computed), so this is the money action of -v alone, with no money
        test (task gap-cond-money-computed). Returns (v, address after CHANGE_MONEY) or None. The mirror of v
        keeps its old value instead of -min(gold, v): no site reads it afterwards."""
        g10 = ('var', 'gname', 10)
        seq = ch.ins[k:k + 6]
        if len(seq) < 6 or [i.name for i in seq][1:4] != ['IF', 'SET', 'ENDIF']:
            return None
        acc, _, st, _, mul, cm = seq
        c = acc.args[0] if acc.args else None
        if not (isinstance(c, tuple) and c[0] == 'bin' and c[1][:2] == (g10, '<')):
            return None
        v = c[1][2]
        if not (v[:1] == ('var',) and st.args == [v, g10] and mul.name in ('BYTE*=', 'WORD*=', 'LONG*=')
                and mul.args == [v, ('num', -1)] and cm.name == 'CHANGE_MONEY' and cm.args == [v]):
            return None
        return v, cm.addr + cm.size

    WRITES = {'SET', 'STRING_COPY', 'BYTE_INC', 'WORD_INC', 'LONG_INC', 'BYTE_DEC', 'WORD_DEC', 'LONG_DEC',
              'BYTE+=', 'WORD+=', 'LONG+=', 'BYTE-=', 'WORD-=', 'LONG-='}

    def call_script(self, chunk, k, stop, env, actions, written, reads, seeded=True):
        """Text-free code at instruction k of `chunk` (a WHILE or IF; from the ACCUM before it, where a loop's
        back edge goes) up to `stop`: the dialog sets the call variable and a script runs it (driver.dialog_call).
        What it writes is unknown to the rest of the dialog. The script starts from the static values it reads
        that it doesn't write; `seeded` False: it reads them from their globals, one script for every path here
        (actions.SCRIPT_PARTS; else each combination of values is a script of its own)."""
        ch = self.chunk(chunk)
        entry = ch.ins[k].addr
        if k > 0 and ch.ins[k - 1].name == 'ACCUM':
            entry = ch.ins[k - 1].addr
            if C.GAME == 'ds2' and (got := onecall.compute(chunk, entry, stop, env, actions, self.ctx)) is not None:
                actions[:] = got[0]                    # it only finds something out: done before the next page
                loops._computed(env, got[1], None)
                return
            reads = reads | set()
            self._reads(ch.ins[k - 1].args, chunk, reads)
        self.script_reads |= reads
        part = [i for i in ch.ins if entry <= i.addr < stop]
        calls = any(i.name in ('CALL_LOCAL', 'CALL_GLOBAL') for i in part)
        tested = set()
        for i in part:
            if i.name == 'ACCUM':
                self._reads(i.args, chunk, tested)
        self.script_tests |= {v for v in reads if calls or v not in written or v in tested}
        seed = {v: env[v] for v in sorted(reads - written, key=repr) if v in env and isinstance(env[v], (int, str))
                and f'_srch{v}' not in env} if seeded else {}
        party = f'_reg{C.REG_OTHER}_party'
        seed.update(self.search_seed(env, reads))
        if C.var_key(C.OBJECT_COUNTER, None) in reads:
            seed.update(C.object_counter(env))
        if env.get(party) and C.var_key(('var', 'gname', C.REG_OTHER), chunk) in reads:
            seed[party] = True      # gname[8] is GETPARTY's member in the call too (GPL 99@0x0979's loop body)
        if seeded:
            seed.update(self.cell_seed(env, chunk, entry, stop=stop))
        var, scope = self.ctx.dialog_call(self.name, chunk, entry, stop, seed)
        actions.append(f'SetGlobal("{var}","{scope}",1)')
        for v in sorted(written - loops.looked_up(chunk), key=repr):       # env's order: not Python's hash seed's
            was = env.get(v) if v[0] == 'lflag' and self.collapse else None
            C.forget(env, v)
            env.pop(f'_sum{v}', None)
            env[v] = C.OPAQUE
            env.pop(f'_mark{v}', None)
            if type(was) is int:
                env[f'_was{v}'] = was                      # offered()

    def flag_cases(self, chunk, addr, stack, start, end, f, env, actions):
        """{key: ((value, formula), ..)} for the local flags that the text-free THEN body start..end of an IF on `f`
        sets to a constant. A script runs that IF (collapse), and scripts stand still while the dialog is open, so the
        flag's global would not tell till the talk is over. `actions` put a mark there instead (flag_mark): while it
        is there, a test of the flag is a test of `f` (core.marked_flag_formula), and a later SET just replaces it.
        `IF gflag[625] == 1 lflag[3] = 1` (GPL 278@0x00d6) offers the reply about the murders. IFs in the body count
        too (flag_paths). Only for tests on variables that `actions`, on the way to the next state, leave alone (widen
        checks the later ones)."""
        names = C.formula_globals(f)
        if self.unmarked is None or names is None or any(names & _changes(a) for a in actions):
            return {}
        ch = self.chunk(chunk); vals = {}; now = C.frozen(f)
        if any(ins.name == 'IF' and start <= ins.addr < end for ins in ch.ins):
            return self.flag_paths(chunk, addr, stack, start, end, f, env, actions)
        for ins in ch.ins[ch.index(start):]:
            if ins.addr >= end:
                break
            if ins.name in ('IF', 'WHILE', 'IFCOMPARE', 'ELSE', 'JUMP', 'ORELSE', 'CALL_LOCAL', 'CALL_GLOBAL'):
                return {}
            if ins.name == 'SET' and ins.args[0][:2] == ('var', 'lflag') and self.only_tested(chunk, ins.args[0]) \
                    and (key := C.var_key(ins.args[0], chunk)) not in self.unmarked:
                vals[key] = C.static(ins.args[1], {}, chunk)
        out = {}
        for key, v in vals.items():
            old = env.get(key)
            if type(old) is int:
                was = ((old, C.frozen(('const', True))),)
            elif old is C.OPAQUE and f'_mark{key}' in env:
                was = env[f'_mark{key}'][1]
            elif old is None and f'_mark{key}' in env and all(g == now for x, g in env[f'_mark{key}'][1] if x) \
                    and not any(ins.name == 'SET' and ins.args[0] == ('var', *key[:2]) and not start <= ins.addr < end
                                and C.static(ins.args[1], {}, chunk) for ins in ch.ins):
                # the same IF again, in a menu loop (GPL 286@0x007e): before it the flag was still marked, or 0
                was = ((0, C.frozen(('const', True))),)
            elif old is None and f'_mark{key}' not in env and self.still_zero(chunk, addr, stack, key):
                was = ((0, C.frozen(('const', True))),)
            else:
                continue
            out[key] = ((v, now), *((x, C.frozen(C.simplify(('and', [('not', f), C.thawed(g)])))) for x, g in was))
        return out

    def flag_paths(self, chunk, addr, stack, start, end, f, env, actions):
        """flag_cases for a body with IFs of its own: each path's test and the flags it sets (Acar, G1280001: `IF
        gnum[78] > 0`, then gflag 330 chooses between `lflag[7]` and `lflag[8]`, GPL 128@0x0541). {} for a body that
        does more than test and set."""
        ch = self.chunk(chunk); paths = []; todos = len(self.todo)
        work = [(start, f, dict(env), {})]
        try:
            while work:
                a, cond, e, sets = work.pop()
                k = ch.index(a)
                if k is None or a > end or len(paths) + len(work) > 8:
                    return {}
                if a == end:
                    paths.append((cond, sets)); continue
                ins = ch.ins[k]; n = ins.name; nxt = a + ins.size
                if n == 'ACCUM':
                    e['accum'] = ins.args[0]
                elif n == 'ELSE':
                    nxt = gplir.addr_of(ins.args[0])
                elif n == 'IF':
                    g = C.formula(e.get('accum', ('num', 0)), e, chunk)
                    if g is None:
                        return {}
                    work.append((ch.false_target(ins),
                                 C.simplify(('and', [cond, ('not', g)])), dict(e), dict(sets)))
                    cond = C.simplify(('and', [cond, g]))
                elif n == 'SET':
                    if ins.args[0][:2] == ('var', 'lflag') and self.only_tested(chunk, ins.args[0]):
                        sets[C.var_key(ins.args[0], chunk)] = C.static(ins.args[1], {}, chunk)
                    else:
                        self.do_set(ins, e, [], chunk)
                elif n not in ('ENDIF', 'CLEAR_LOS'):
                    return {}
                if cond != ('const', False):
                    work.append((nxt, cond, e, sets))
        except C.Untranslatable:
            return {}
        finally:
            del self.todo[todos:]
        out = {}
        for key in dict.fromkeys(k for _, sets in paths for k in sets):     # not a set: its order is the marks' numbers
            hits = [(sets[key], cond) for cond, sets in paths if key in sets]
            old = env.get(key); names = C.formula_globals(('or', [g for _, g in hits]))
            if type(old) is int:
                was = ((old, C.frozen(('const', True))),)
            elif old is C.OPAQUE and f'_mark{key}' in env:
                was = env[f'_mark{key}'][1]
            elif old is None and f'_mark{key}' not in env and self.still_zero(chunk, addr, stack, key):
                was = ((0, C.frozen(('const', True))),)
            else:
                continue
            if key in self.unmarked or names is None or any(names & _changes(a) for a in actions):
                continue
            rest = ('not', ('or', [g for _, g in hits]))
            out[key] = (*((v, C.frozen(g)) for v, g in hits),
                        *((x, C.frozen(C.simplify(('and', [rest, C.thawed(g)])))) for x, g in was))
        return out

    @staticmethod
    def offered(env):
        """env for a menu's entries: a flag that only a script sets (call_script, no mark) has the value it had before,
        for scripts stand still while the dialog is open. Read from its global as soon as widen forgets it; until then
        (its reset is still pending) it would be assumed true: Acar (G1280001) offered every topic."""
        was = {k: env[f'_was{k}'] for k, v in env.items() if v is C.OPAQUE and f'_was{k}' in env}
        return {**env, **was} if was else env

    def marks_read(self):
        """The marked flags that a script this dialog calls tests: it would take the mark for a set flag."""
        return {k for k, _ in self.marks} & self.script_tests

    def flag_mark(self, key, cases, env, actions):
        if len({v for v, _ in cases}) == 1:                                  # it had that value already
            mark = env[key] = cases[0][0]
        else:
            mark = self.marks.setdefault((key, cases), len(self.marks) + 2)      # a flag is 0 or 1
            env[f'_mark{key}'] = (mark, cases)
        env.pop(f'_was{key}', None)
        actions.append(f'SetGlobal("{C.var_name(*key)}","GLOBAL",{mark})')

    def only_tested(self, chunk, v):
        """The code of `chunk` only tests its local flag `v` (IF, WHILE, menu entries) and sets it to constants."""
        if (chunk, v) not in self.tested:
            self.tested[chunk, v] = all(
                ins.name == 'ACCUM' or repr(v) not in repr(ins.args) or
                ins.name == 'SET' and ins.args[0] == v and type(C.static(ins.args[1], {}, chunk)) is int
                for ins in self.chunk(chunk).ins)
        return self.tested[chunk, v]

    def drop_changed_marks(self, env, pending):
        """env without the flag_cases whose test the `pending` actions change: such a flag is no longer what the test
        says now. While its mark is there it counts as set (assumed true). One set to a constant since has none.
        live_marks: a dialog too big for that (Acar, G1280001: a copy of his answers per set of dropped marks) keeps
        them, and the replies follow the test as it is now."""
        if self.live_marks:
            return env
        known = {f'_mark{k}' for k, v in env.items() if type(v) is int}
        marks = [k for k in env if isinstance(k, str) and k.startswith('_mark') and k not in known]
        if not marks:
            return env
        names = {n for a in pending for n in _changes(a)}
        gone = {k for k in marks if any(C.formula_globals(C.thawed(f)) & names for _, f in env[k][1])}
        return {k: v for k, v in env.items() if k not in gone} if gone else env

    @staticmethod
    def search_seed(env, reads):
        """Seed entry of a called script that reads flags standing for a search (core.search_flag_set): their
        chunks, whose marks its hosts resolve first (bafbuild.search_mark_blocks). Such flags' known values are no
        seed: the globals hold them, and each combination would be a script of its own."""
        chunks = tuple(sorted({v[2] for v in reads if f'_srch{v}' in env}))
        return {'_marks': chunks} if chunks else {}

    def cell_seed(self, env, chunk, addr, stack=(), stop=None):
        """Seed entries of a called script (GPL `(chunk, addr)` to `stop`, or returning through `stack`) that reads
        gname[1]/[2] before a GETXY of its own: whose cell the dialog's last GETXY left there (dialog-call-cell-object).
        {} for the party's: every unit starts with Player1's cell (bafbuild.build_units), and a LastTrigger is not
        carried for the reason in bafbuild.cell_object. An object that only the dialog can name (the nearest of its
        kind; Myself, the narrator's helper in a dialog a script starts) is unknown to the script, which then leaves a
        TODO instead of testing Player1."""
        who = env.get('getxy') or env.get('_reg_getxy')
        if who in C.PARTY_CELL or who == 'LastTrigger' or not ('getxy' in env or '_reg_getxy' in env):
            return {}
        if not C.reads_cell_from(self.ctx, chunk, addr, stack, stop):
            return {}
        if who is None or not (re.fullmatch(r'"DS\d+"|Player[1-6]', who)
                               or who == 'Myself' and self.name not in self.ctx.dialog_hosts):
            return {'getxy': None, '_reg_getxy': None, C.CELL_OF: -1}
        near = env.get('getxy_near') or env.get('_reg_getxy_near')
        oid = env.get('getxy_oid') or env.get('_reg_getxy_oid')
        out = {'getxy': who, 'getxy_oid': oid, 'getxy_near': near}
        return {**out, **{f'_reg_{k}': v for k, v in out.items()}}

    def loop_tests(self, chunk, addr, stack):
        """The variables that the tests of the WHILE loops around `addr`, and around the calls it runs in, read. An
        IF that writes one (a menu's exit flag: `lflag[5] = 1` once no reply is left, GPL 170@0x029f; in a routine
        the loop calls, 128@0x0837) is not collapsed: with the flag unknown the loop would always go round again, and
        Matthias' talk by click (G1720001) had no way out."""
        out = set()
        for c, a in ((chunk, addr), *stack):
            ch = self.chunk(c)
            for test, loop in zip(ch.ins, ch.ins[1:]):
                if loop.addr >= a:
                    break
                if loop.name == 'WHILE' and test.name == 'ACCUM' and ch.false_target(loop) > a:
                    self._reads(test.args, c, out)
        return out

    def close_size(self):
        """The triggers this dialog's transitions take (their CNF's literals; infinite when one is too big for CNF)
        if menus in it close by themselves (loop_tests), else 0. Every answer page of such a menu tests that no
        other reply is left, and has the whole way out of the dialog: Acar (G1280001) took 20 s to open."""
        size = 0
        for t in (t for s in self.states for t in s['trans'] if self.closes):
            try:
                size += sum(map(len, C.cnf(t['cond'])))
            except C.Untranslatable:
                return float('inf')
        return size

    @staticmethod
    def _reads(x, c, out):
        if isinstance(x, tuple):
            if len(x) == 3 and x[0] == 'var' and isinstance(x[1], str) and isinstance(x[2], int):
                out.add(C.var_key(x, c))
            for y in x:
                DialogBuilder._reads(y, c, out)
        elif isinstance(x, list):
            for y in x:
                DialogBuilder._reads(y, c, out)

    def party_name_tokens(self):
        """A state that prints a GETPARTY loop member's name (<DSPCNAMEn>, core.print_text): every transition
        into it first sets the token to PlayerN's name (SetTokenObject, instant: before the text expands)."""
        tok = re.compile(r'<' + C.PARTY_NAME_TOKEN + r'(\d)>')
        need = [sorted(set(tok.findall(' '.join([s['text']] + [t.get('text') or '' for t in s['trans']]))))
                for s in self.states]
        for s in self.states:
            for t in s['trans']:
                dst = t['next']
                if isinstance(dst, int) and need[dst]:
                    # first, and before a BreakInstants() when the rest is delayed: compiled IE_DLG_IMMEDIATE
                    # (dsrc.starts_immediate), so the token is set before the next page's text expands
                    toks = [f'SetTokenObject("{C.PARTY_NAME_TOKEN}{n}",Player{n})' for n in need[dst]]
                    rest = [a for a in t['actions'] if a not in toks]
                    if rest and rest[0] == BREAK:
                        rest = rest[1:]
                    t['actions'] = toks + ([BREAK] if rest and not immediate(rest) else []) + rest

    def names_members(self, chunk, ins):
        """Is `ins` (it = GETPARTY(it)) the head of a loop whose body, up to its WEND, prints the member's
        name (`PRINT_STRING(.., obj_special(0x28).19)`)?"""
        ch = self.chunk(chunk)
        k = next((i for i, x in enumerate(ch.ins) if x is ins), None)
        if k is None:
            return False
        # Inspect the whole loop. GPL 99 also prints names but needs the
        # normal party-wide lowering for its chandelier condition removals.
        prints_name = False
        for x in ch.ins[k + 1:k + 40]:
            if x.name == 'WEND':
                return prints_name
            if x.name not in ('ACCUM', 'IF', 'ELSE', 'ENDIF', 'PRINT_STRING', 'PRINT_NEWLINE', 'SET'):
                return False                 # (GPL 52@0x120f, the journal's list, has a newline after each name)
            if x.name == 'PRINT_STRING' and any(
                    a[0] == 'field' and a[1] == ('special', 0x20 + C.REG_OTHER) and C.fpath(a) == (C.PLAYER_NAME_FIELD,)
                    for a in map(C.unwrap, x.args)):
                prints_name = True
        return False

    def silent_body(self, chunk, start, head, exit_addr):
        """Walk a WHILE body from `start` (back edges to `head`, exits to `exit_addr`), following calls.
        Returns (static-environment keys it may write, branches or draws RAND?, keys it reads); written None if
        it can show text, a menu, ask yes/no, return or leave the loop any other way."""
        written, seen, work, forks, reads = set(), set(), [(chunk, start, 0)], False, set()
        while work:
            c, a, depth = work.pop()
            if (c, a, depth > 0) in seen:
                continue
            seen.add((c, a, depth > 0))
            if len(seen) > 5000:
                return None, forks, reads
            if depth == 0 and c == chunk and a in (head, exit_addr):
                continue
            ch = self.chunk(c); k = ch.index(a)
            if k is None:
                return None, forks, reads
            ins = ch.ins[k]; n = ins.name; nxt = a + ins.size; txt = C.instr_text(ins)
            forks = forks or 'RAND(' in txt or n in ('IF', 'WHILE', 'IFCOMPARE')
            if n == 'PRINT_STRING' and self.control(ins, {}, c):
                work.append((c, nxt, depth)); continue
            if n in ('PRINT_STRING', 'PRINT_NEWLINE', 'PRINT_NUMBER', 'MENU', 'EXIT_GPL', 'FIGHT') or 'ASK_YES_NO' in txt:
                return None, forks, reads
            if n in ('LOCAL_RET', 'END_FUNCTION'):
                if depth == 0:
                    return None, forks, reads
                continue                                   # callee returns: its caller's walk continues
            self._reads(ins.args, c, reads)
            if n in self.WRITES and ins.args and isinstance(ins.args[0], tuple) and ins.args[0][0] == 'var':
                written.add(C.var_key(ins.args[0], c))
            if n in ('IF', 'WHILE', 'IFCOMPARE'):
                t = ch.false_target(ins) if n != 'IFCOMPARE' else gplir.addr_of(ins.args[1])
                work += [(c, nxt, depth), (c, t, depth)]
                continue
            if n in ('ELSE', 'WEND', 'JUMP'):
                work.append((c, gplir.addr_of(ins.args[0]), depth)); continue
            if n == 'ORELSE':
                work += [(c, nxt, depth), (c, gplir.addr_of(ins.args[0]), depth)]; continue
            if n in ('CALL_LOCAL', 'CALL_GLOBAL'):
                tc = c if n == 'CALL_LOCAL' else C.static(ins.args[1], {}, c)
                if not isinstance(tc, int) or depth > 8:
                    return None, forks, reads
                work += [(tc, gplir.addr_of(ins.args[0]), depth + 1), (c, nxt, depth)]
                continue
            work.append((c, nxt, depth))
        return written, forks, reads

    def cull_gate(self, chunk, ch, k, tgt, env, actions):
        """IF (ch.ins[k]) on a cull count being nonzero whose body only sets variables to constants and subtracts
        the count (GPL 114@0x0a76 `if (gnum[62] != 0) { gnum[85] -= gnum[62]; gflag[429] = 1 }`): the culled
        copies that stand here run the body (A.cull_overrides), no fork. -> the new action list, None: another IF.
        Updates env (the set variables become runtime globals)."""
        who = A.cull_present_test(env.get('accum', ('num', 0)), env, chunk)
        if not who:
            return None
        acts, runtime = [], []
        for ins in ch.ins[k + 1:]:
            if ins.addr >= tgt:
                break
            tv = ins.args[0] if ins.args else None
            if ins.name == 'SET' and tv[0] == 'var' and tv[1] == 'gflag' and (name := C.var_name(tv[1], tv[2], chunk)) \
                    and C.static(ins.args[1], env, chunk) == 1:
                # `gflag[n] = 1`: IncrementGlobal, not SetGlobal: the port's dlginst.ids makes SetGlobal
                # instant, and a corpse runs an instant override; a non-instant one is looked up again among the
                # living (CheckDeadException). The flag ends at the number of standing copies, which a flag read
                # (`gflag[n]`, `== 0`: Global(..,0)) takes as set. GF429's reads are all such (GPL 114)
                acts.append(f'IncrementGlobal("{name}","GLOBAL",1)'); runtime.append(C.var_key(tv, chunk)); continue
            cs = A.cull_subtract(ins, env, chunk)
            if cs is None or cs[0] != who:
                return None
            acts += cs[1]
            if cs[1]:
                runtime.append(C.var_key(tv, chunk))
        new = A.cull_overrides(actions, who, acts) if acts else actions
        if new is None:
            return None
        for key in runtime:
            env.pop(key, None); env.pop(f'_cases{key}', None)
        env.pop('accum', None)
        return new

    def cond_of(self, e, env, chunk, ins, guard=False, quiet=False, actions=()):
        """`actions`: what the transition the condition goes on does before it (before_steps). An untranslatable condition is assumed true, except an early-out guard (`IF c EXIT_GPL`, e.g.
        out of range or the target is dead): assuming that true would drop the whole handler."""
        took = TOOK_ITEMS.get((C.GAME, chunk, ins.addr))
        if (C.GAME, chunk, ins.addr) == ('ds2', 29, 0x0479):
            return ('lit', 'GlobalLT("DSPTARX","GLOBAL",21)')
        if took:
            return C.simplify(('or', [('lit', f'PartyHasItem("{C.item_res(o)}")') for o in took if C.item_res(o)]))
        try:
            f = C.simplify(C.formula(e, env, chunk))
            steps = f[0] != 'const' and pending_steps(actions)
            return C.simplify(before_steps(f, steps)) if steps else f
        except C.Untranslatable as ex:
            if C.GAME == 'ds2' and self.name in ('G2070469', 'G2090001'):
                # Only the x <= 44 arm of 218@07ba calls 210@0402. No party
                # movement intervenes before the second check (x < 45).
                if (chunk, ins.addr) == (210, 0x0445):
                    return ('const', True)
                if (chunk, ins.addr) == (210, 0x0a3c):
                    return ('lit', 'Global("GF459","GLOBAL",0)')
            if (C.GAME, chunk, ins.addr) in ALWAYS_TRUE:
                return ('const', True)
            if not quiet:
                self.note(chunk, ins, f'condition: {ex}; assumed {"false (exit guard)" if guard else "true"}')
            return ('const', not guard)

    def travel_after_stage(self, alt, travel):
        """Dariya's stage helper sets up her menu. Its instant writes must also precede the fade.
        The same helper may be entered without travelling, so give the tunnel its own exits."""
        dst = alt.target
        if not isinstance(dst, int) or self.states[dst]['text'] != HELPER:
            return Alt(alt.cond, alt.actions + [BREAK] + travel, dst, alt.label)
        key = ('travel', dst, tuple(travel))
        idx = self.memo.get(key)
        if idx is None:
            idx = self.new_state(key, HELPER)
            self.states[idx]['trans'] = [dict(t, actions=t['actions'] + [BREAK] + travel)
                                         for t in self.states[dst]['trans']]
        return Alt(alt.cond, alt.actions, idx, alt.label)

    def computed(self, chunk, then_addr, else_addr, stack, env, actions, cond_e, ins, else_env):
        """A condition no trigger expresses, computed at run time (translate/runtime.py): the call goes into the
        transition's actions, and a page of its own (dsrc.HELPER) tests the result, as after an arithmetic write
        (`branch`). None: a trigger does it, or it can't be computed."""
        # Collapsed tries can express the first case as RandomNum(8,1).
        # That would roll independently of GN124 and collapse the next case.
        # Compute the comparison against the saved roll even in those tries.
        if (C.GAME, chunk, ins.addr) == ('ds2', 29, 0x0479):
            return None
        if not (self.collapse and (C.GAME, chunk, ins.addr) == TUNNEL_ROLL):
            try:
                C.formula(cond_e, env, chunk)
                return None
            except C.Untranslatable:
                pass
        got = R.test(cond_e, env, chunk, ins.addr, self.ctx, self.chunk(chunk).ins)
        acts = None if got is None else R.before_page(actions, got[0], got[2])
        if got is not None and acts is None and (first := counts_first(actions, got[2])) is not None:
            acts = R.before_page(first, got[0], got[2])    # `lnum[4] += 2` ahead of the test (GPL 210@0x06d6)
        if got is not None and acts is None and (first := counts_instant(actions)) is not None:
            acts = R.before_page(first, got[0], got[2])
        if got is not None and immediate(got[0]) and (acts is None or acts[:len(actions)] != actions):
            self.exact.add(self.depth)                     # what became of the call depends on every pending action
        waits = acts is None and got is not None and (C.GAME, chunk, ins.addr) in WAIT_FOR and immediate(got[0])
        if acts is None and not waits:
            return None
        # A journey can outlast the helper's timer. Roll and compare before it starts.
        early_roll = False
        if waits and (C.GAME, chunk, ins.addr) == TUNNEL_ROLL:
            first = counts_first(actions, got[2], got[2])
            if first is not None:
                acts = R.before_page(first, got[0], got[2])
                waits = acts is None
                early_roll = not waits
        # Dariya restores four bits from the same copy. Keep the journey pending
        # until all four comparisons have run, so none queues behind the fade.
        travel = []
        if chunk == 33 and (C.GAME, chunk, ins.addr) in WAIT_FOR and got is not None:
            first = counts_first(actions, got[2], got[2] | {'GF095', 'GF096', 'GF100'})
            if first and BREAK in first:
                head = first[:first.index(BREAK)]
                if immediate(head + got[0]):
                    travel = first[len(head) + 1:]
                    acts, waits = head + got[0], False
                    self.exact.add(self.depth)
        key = ('computed', chunk, ins.addr, stack, self.fz(env), self.in_reply(), tuple(travel), early_roll)
        idx = self.memo.get(key)
        if idx is None:
            idx = self.new_state(key, HELPER)
            self.depth += 1
            try:
                f = got[1]
                t_env = dict(env); e_env = dict(else_env if else_env is not None else env)
                if early_roll:
                    # The later cases can test the roll itself on this page.
                    e_env.pop(('gnum', 124), None)
                    C.forget(e_env, ('gnum', 124))
                C.learn_region(cond_e, t_env, True); C.learn_region(cond_e, e_env, False)
                # The last branch writes GF101 and the conversation stage. Commit
                # those instant writes before starting the trip to the next page.
                finish = travel and ins.addr == 0x1836
                alts = [Alt(C.simplify(('and', [g, a.cond])), a.actions, a.target, a.label)
                        for g, at, en in ((C.negate(f), else_addr, e_env), (f, then_addr, t_env))
                        for a in self.run(chunk, at, stack, en, [] if finish else travel)]
                if finish:
                    alts = [self.travel_after_stage(a, travel) for a in alts]
                self.states[idx]['trans'] = self.capped(self.continue_trans(alts))
            finally:
                self.depth -= 1
        if waits:
            # the actions before it take time or change what the call reads (GPL 297@0x0045: the office door opens, then
            # GET_LOS looks through it): a helper page passes once they are done, and the call runs on the way out of it
            key = ('waits',) + key
            first = self.memo.get(key)
            if first is None:
                self.waits += 1
                if self.waits > MAX_WAITS and not self.collapse:
                    raise TooBig(self.name)                # each page keeps the sizes down that would say so (S2383027)
                first = self.new_state(key, HELPER)
                self.states[first]['trans'] = self.continue_trans([Alt(('const', True), got[0], idx)])
            return [Alt(('const', True), list(actions), first)]
        return [Alt(('const', True), acts, idx)]

    def exit_guard(self, chunk, then_addr):
        """True if the THEN body at then_addr runs straight into EXIT_GPL: no text, no control flow."""
        ch = self.chunk(chunk); k = ch.index(then_addr)
        while k is not None and k < len(ch.ins):
            n = ch.ins[k].name
            if n == 'EXIT_GPL':
                return True
            if n in GUARD_STOP:
                return False
            k += 1
        return False

    def branch(self, chunk, then_addr, else_addr, stack, env, actions, cond_e, ins, else_env=None, guard=False):
        """Dynamic condition -> alternatives; None if statically decided."""
        alts = self.computed(chunk, then_addr, else_addr, stack, env, actions, cond_e, ins, else_env)
        if alts is not None:
            return alts
        f = self.cond_of(cond_e, env, chunk, ins, guard=guard, actions=actions)
        if f[0] == 'const':
            return None
        # GPL 159@0131 and @0182 test the new total in the same run. A trigger
        # on the adding transition would test the old total. Resume the IF
        # after the write, keeping the queued action order intact.
        # 218@097a can mark Prosser gone on the way in. Let those writes
        # finish before asking whether to create him in the temple.
        prosser = actions and (C.GAME, chunk, ins.addr) == ('ds2', 210, 0x0a3c) and self.name in ('G2070469', 'G2090001')
        if prosser or any(f'"{name}"' in C.formula_text(f) for name in arithmetic_writes(actions) - condstore.marked(env, chunk)):
            key = ('sum', chunk, ins.addr, stack, self.fz(env), self.in_reply())
            idx = self.memo.get(key)
            if idx is None:
                idx = self.new_state(key, HELPER)
                self.depth += 1
                try:
                    alts = self.branch(chunk, then_addr, else_addr, stack, env, [], cond_e, ins,
                                       else_env=else_env, guard=guard)
                    self.states[idx]['trans'] = self.capped(self.continue_trans(alts))
                finally:
                    self.depth -= 1
            return [Alt(('const', True), actions, idx)]
        t_env = dict(env); e_env = dict(else_env if else_env is not None else env)
        self.refine(cond_e, t_env, chunk)
        C.refine_other1(cond_e, t_env, True); C.refine_other1(cond_e, e_env, False)
        C.learn_region(cond_e, t_env, True); C.learn_region(cond_e, e_env, False)
        out = []
        frame = [f, f, out, None]
        self.frames.append(frame)
        try:
            return self._branch_alts(frame, chunk, then_addr, else_addr, stack, t_env, e_env, actions)
        finally:
            self.frames.pop()

    def fork(self, chunk, stack, ways):
        """The alternatives of several `ways` [(condition, address, env, actions)] on from here, one after the other
        and never merged. Each has its frame, so that doom() sees through a RAND or SEARCH that is stored first (the
        caravan's prompts S1374413, S1370D42, S137BCF5: 60 s a try, all of them too big; translator-speed)."""
        out = []
        frame = [None, None, out, None]
        self.frames.append(frame)
        try:
            for f, at, env, actions in ways:
                frame[0] = frame[1] = f
                frame[3] = frame[3] or None                # none among the ways so far: look again
                for a in self.run(chunk, at, stack, env, actions):
                    out.append(Alt(C.simplify(('and', [f, a.cond])), a.actions, a.target, a.label))
        finally:
            self.frames.pop()
        return out

    def _branch_alts(self, frame, chunk, then_addr, else_addr, stack, t_env, e_env, actions):
        """branch(): both sides' alternatives."""
        f, _, out, _ = frame
        for a in self.run(chunk, then_addr, stack, t_env, actions):
            out.append(Alt(C.simplify(('and', [f, a.cond])), a.actions, a.target, a.label))
        if not self.collapse and self.runs >= self.next_doom and self.doom():    # collapsed, the last tries: in full,
            self.doomed = True                                                   # the TOO BIG line has their sizes
            raise TooBig(self.name)
        # RandomNum re-rolls per evaluation, so a random switch is expressed by ordering:
        # cases carry RandomNum(n,k) only, the fall-through gets no condition (lowest priority).
        nf = frame[1] = ('const', True) if self.is_random(f) else C.negate(f)
        for a in self.run(chunk, else_addr, stack, e_env, actions):
            out.append(Alt(C.simplify(('and', [nf, a.cond])), a.actions, a.target, a.label))
        return out if self.has_random(f) else self.merge_alts(out)

    def doom(self):
        """Is this player reply certain to end in exclusive_alts' TooBig (task ds2-s137dd86-failed-tries: S137DD86's
        Yes makes 80,736 alternatives, most of the time after the 256 it may have)? Alternatives already made count
        when no branch in progress can still merge them: merge_alts leaves a list with a RandomNum in it alone. So
        a few alternatives with a RandomNum (`ws`) are followed out through the conditions the branches will add to it.
        The try then ends at once: nothing it registered on the Ctx stays (driver._start_try). The driver picks the
        next try from what this one met up to here. Not with cell tests met (the full walk may end in CellsTooBig) or
        core.COMPLEMENT in use (simplify results then depend on when they were made)."""
        if not self.in_reply() or self.nest - self.reply_nest != len(self.frames) or C.CELL_TESTS or C.COMPLEMENT:
            return False
        total = sum(len(frame[2]) for frame in self.frames)
        if total <= MAX_EXCLUSIVE:
            return False
        total, ws = 0, []
        for frame in reversed(self.frames):
            f, side, out, found = frame
            ws = [w for w in (C.simplify(('and', [side, w])) for w in ws) if 'RandomNum(' in C.formula_text(w)]
            total += len(out)
            if found is None and out:                      # full: the first side's, until the second one returns
                frame[3] = found = list(itertools.islice(
                    (a.cond for a in out if 'RandomNum(' in C.formula_text(a.cond)), DOOM_WITNESSES))
            ws = (ws + (found or []))[:DOOM_WITNESSES]
            if not ws and not self.has_random(f):
                total = 0                                  # this branch may merge all of them: count from the next
        if not ws or total <= MAX_EXCLUSIVE:
            self.next_doom = self.runs + 20 + self.runs // 20
            return False
        return True

    def merge_alts(self, alts):
        """Paths are not joined after an IF (in any mode), so a chain of guards (`IF in area { IF in area ..`,
        DS2 245@0x6c2) hands the code after it one copy per way out, and the next chain multiplies them
        (G2540001: 1066 transitions in one state). Alternatives with the same actions and target become one
        with the OR of their conditions (they are mutually exclusive, so order doesn't matter; not with
        RandomNum, whose fall-through relies on order) as long as that stays a small CNF; alternatives whose
        condition contradicts itself (`!A & !B & (A | B)`) are dropped."""
        texts = [C.formula_text(a.cond) for a in alts]
        if any('RandomNum(' in t for t in texts):          # has_random
            return alts
        out, at = [], {}
        for a, t in zip(alts, texts):
            if self.budgeted(t, lambda: C.unsat(a.cond, t)):
                continue
            acts, whole = a.actions, tuple(a.actions)
            pics = _pic_facts(whole)
            if pics is not None:
                whole = pics[0] if a.target == END else (*pics[0], portrait_action(pics[1]))
                acts = list(whole)
            key = (whole, a.target, a.label)
            i = at.get(key)
            if i is not None:
                f = C.simplify(('or', [out[i].cond, a.cond]))
                if self.budgeted(C.formula_text(f), lambda: C.cnf_ok(f), merge=True):
                    out[i] = Alt(f, acts, a.target, a.label)
                    continue
            at[key] = len(out)
            out.append(Alt(a.cond, acts, a.target, a.label) if acts is not a.actions else a)
        return out

    def budgeted(self, text, check, merge=False):
        """check(), a CNF test of a condition; when it holds a dialog cell global (DSC*), within the cell
        budgets (MAX_CELL_*), else CellsTooBig: the driver rebuilds the dialog without cell globals."""
        if not C.DIALOG_CELLS or '"DSC' not in text:
            return check()
        if merge:
            self.cell_merges += 1
        if len(text) > MAX_CELL_TEXT or self.cell_merges > MAX_CELL_MERGES:
            raise CellsTooBig(self.name)
        C.CNF_WORK[:] = [0, MAX_CELL_CNF]
        try:
            return check()
        except C.CnfBudget:
            raise CellsTooBig(self.name) from None
        finally:
            C.CNF_WORK[:] = [0, None]

    @staticmethod
    def is_random(f):
        return f[0] == 'lit' and f[1].startswith('RandomNum(')

    @staticmethod
    def has_random(f):
        return 'RandomNum(' in repr(f)

    @staticmethod
    def refine(e, env, chunk):
        """In the true branch of `var == c`, remember var = c."""
        e = C.solve_linear(e, env, chunk)
        if e[0] == 'bin' and len(e[1]) == 3 and e[1][1] == '==':
            l, _, r = e[1]
            if l[0] == 'var' and r[0] == 'num' and l[1] != 'gname':
                env[C.var_key(l, chunk)] = r[1]

    # ---------------------------------------------------------------- menu texts picked by a switch
    MAX_CHOICE_PATHS = 64
    SW_FLOW = {'IF', 'ELSE', 'ENDIF', 'COMPARE', 'IFCOMPARE', 'ORELSE', 'CMPEND', 'STRING_COPY', 'ACCUM'}

    def string_switch(self, chunk, k, stack, env):
        """A dynamic IF or COMPARE whose region (up to its ENDIF / CMPEND) only copies constant strings into
        lstr variables that this chunk shows only as MENU reply texts, and that runs straight on to that MENU
        (GPL 157@0x03d8: lstr[0..2] from switches on gnum[57], gnum[13], gnum[3]). Forking it made every
        transition into the menu split 5 x 6 x 4 ways (G1570001: states with 2,032 transitions). Instead each
        lstr gets a choice ('choice', i), self.choices[i] = [(cond, text)], and menu_trans splits the reply
        into one reply per text, its cond added to the trigger. -> (end address, {key: value}) or None."""
        ch = self.chunk(chunk); ins = ch.ins[k]
        if ins.name == 'IF':
            a = gplir.addr_of(ins.args[0]); j = ch.index(a)
            if j is None:
                return None
            end = gplir.addr_of(ch.ins[j].args[0]) if ch.ins[j].name == 'ELSE' else a
        else:                                              # COMPARE: up to after its CMPEND
            depth, j = 0, k
            while j < len(ch.ins):
                nm = ch.ins[j].name
                depth += nm == 'COMPARE'
                depth -= nm == 'CMPEND'
                if depth == 0:
                    break
                j += 1
            if j >= len(ch.ins):
                return None
            end = ch.ins[j].addr + ch.ins[j].size
        if ch.index(end) is None or not self.feeds_menu(chunk, end, stack):
            return None
        try:
            paths = self._choice_paths(chunk, ins.addr, end, dict(env), {}, ('const', True), len(stack))
        except _NoChoice:
            return None
        keys = dict.fromkeys(key for _, w in paths for key in w)            # not a set: its order numbers the choices
        if not keys or len(paths) < 2:
            return None
        for key in keys:
            if key[0] != 'lstr' or not self.menu_only(chunk, key[1]):
                return None
        vals = {}
        for key in keys:
            cur = env.get(key)
            opts = []
            for cond, w in paths:
                text = w.get(key, cur)
                if isinstance(text, tuple) and text and text[0] == 'choice':
                    return None                            # a choice over a choice: not supported
                if text is not None and not isinstance(text, str):
                    return None
                opts.append((cond, text))                  # None: left unset (the entry's own cond excludes it)
            r = repr(opts)
            if r not in self.choice_ids:
                self.choice_ids[r] = len(self.choices); self.choices.append(opts)
            vals[key] = ('choice', self.choice_ids[r])
        return end, vals

    def _choice_paths(self, chunk, addr, end, env, writes, cond, level):
        """Paths of a string_switch region -> [(cond, {lstr key: text})]; raises _NoChoice on anything else."""
        ch = self.chunk(chunk)
        while addr != end:
            k = ch.index(addr)
            if k is None:
                raise _NoChoice
            ins = ch.ins[k]; n = ins.name; nxt = addr + ins.size
            if n in NOOP:
                addr = nxt; continue
            if n not in self.SW_FLOW:
                raise _NoChoice
            if n == 'ACCUM':
                if "('call'" in repr(ins.args):
                    raise _NoChoice
                env['accum'] = ins.args[0]; env.pop('accumv', None); addr = nxt; continue
            if n == 'STRING_COPY':
                dst, src = ins.args
                if dst[0] != 'var' or dst[1] != 'lstr' or src[0] != 'str':
                    raise _NoChoice
                writes = dict(writes); writes[C.var_key(dst, chunk)] = src[1]; addr = nxt; continue
            if n in ('ELSE', 'JUMP'):
                addr = gplir.addr_of(ins.args[0]); continue
            if n == 'COMPARE':
                C.open_switch(env, level); env[('cmp', level)] = (ins.args[0], False); addr = nxt; continue
            if n == 'ORELSE':
                addr = gplir.addr_of(ins.args[0]) if env.get(('cmp', level), (None, False))[1] else nxt
                continue
            if n == 'CMPEND':
                C.close_switch(env, level); addr = nxt; continue
            if n == 'IF':
                test, t_addr, f_addr = env.get('accum', ('num', 0)), nxt, ch.false_target(ins)
                t_env, f_env = dict(env), dict(env)
            else:                                          # IFCOMPARE
                cexpr, matched = env.get(('cmp', level), (('num', 0), False))
                if matched:
                    addr = gplir.addr_of(ins.args[1]); continue
                test = C.case_test(cexpr, ins.args[0], env, chunk)
                t_addr, f_addr = nxt, gplir.addr_of(ins.args[1])
                t_env, f_env = dict(env), dict(env); t_env[('cmp', level)] = (cexpr, True)
            f = self.cond_of(test, env, chunk, ins, quiet=True)
            if f[0] == 'const':
                env = t_env if f[1] else f_env; addr = t_addr if f[1] else f_addr; continue
            self.refine(test, t_env, chunk)
            out = []
            for g, e, a in ((f, t_env, t_addr), (C.negate(f), f_env, f_addr)):
                c = C.simplify(('and', [cond, g]))
                if c != ('const', False):
                    out += self._choice_paths(chunk, a, end, e, writes, c, level)
            if len(out) > self.MAX_CHOICE_PATHS:
                raise _NoChoice
            return out
        return [(cond, writes)]

    def feeds_menu(self, chunk, addr, stack):
        """From (chunk, addr), only string-switch code (no writes to anything a trigger reads) and returns
        lead to a MENU: the choice's conditions still hold when the menu is shown."""
        for _ in range(400):
            ch = self.chunk(chunk); k = ch.index(addr)
            if k is None:
                return False
            ins = ch.ins[k]; n = ins.name
            if n == 'MENU':
                return True
            if n == 'LOCAL_RET':
                if not stack:
                    return False
                (chunk, addr), stack = stack[-1], stack[:-1]; continue
            if n == 'STRING_COPY' and ins.args[0][:2] != ('var', 'lstr'):
                return False
            if n not in NOOP and (n not in self.SW_FLOW or (n == 'ACCUM' and "('call'" in repr(ins.args))):
                return False
            addr += ins.size                               # linear: bodies hold only switch code too
        return False

    def menu_only(self, chunk, idx):
        """lstr[idx] of `chunk` is read nowhere but as a MENU reply text (so no token is needed)."""
        memo = self.__dict__.setdefault('_menu_only', {})
        if (chunk, idx) not in memo:
            var = repr(('var', 'lstr', idx))
            ok = True
            for ins in self.chunk(chunk).ins:
                if ins.name == 'STRING_COPY' and ins.args[0] == ('var', 'lstr', idx):
                    ok = ok and var not in repr(ins.args[1:])
                elif ins.name == 'MENU':
                    ok = ok and var not in repr(ins.args) and all(
                        var not in repr(c) and var not in repr(f) for _, f, c in ins.extra['entries'])
                elif var in repr(ins.args):
                    ok = False
            memo[(chunk, idx)] = ok
        return memo[(chunk, idx)]

    fork_sets = True     # driver's last retry for a too-big dialog turns it off

    def page_value_set(self, ins, env, chunk):
        """`SET(v, arithmetic of u)` inside a page's text, u unknown on the path but holding one of a few
        constants (core.VAR_VALUES): GPL 229@0x14e2 `lbignum[1] = lbignum[0] * 5` between the PRINTs of the
        batch question (task ds2-batch-quoted-total). Its actions would run on the page's exits, after the
        text showed <v>, so it is recorded instead: build() splits every transition into a page that prints
        <v> by u's value, each copy setting v first. True: recorded (v's token prints on this page)."""
        tgt, val = ins.args
        if tgt[0] != 'var' or tgt[1] not in ('gnum', 'gbignum', 'lnum', 'lbignum'):
            return False
        name = C.var_name(tgt[1], tgt[2], chunk)
        vs = {C.var_key(v, chunk): v for v in C._vars_in(val)}
        if not name or len(vs) != 1 or C.unwrap(val)[0] != 'bin':
            return False
        ch = self.chunk(chunk); k = ch.index(ins.addr + ins.size)
        while k is not None and k < len(ch.ins) and ch.ins[k].name in ('PRINT_STRING', 'PRINT_NEWLINE'):
            k += 1                                         # only a value the page goes on to print
        nx = ch.ins[k] if k is not None and k < len(ch.ins) else None
        if nx is None or nx.name != 'PRINT_NUMBER' or C.unwrap(nx.args[-1]) != tgt:
            return False
        (k, u), = vs.items()
        vals = C.VAR_VALUES.get(k)
        if k in env or not vals or len(vals) > C.MAX_VAR_VALUES:
            return False                                   # a path value, or no small constant set
        uname = C.var_name(u[1], u[2], chunk)
        cases = {}
        for x in sorted(vals):
            c = C.static(val, {**env, k: x}, chunk)
            if not isinstance(c, int) or isinstance(c, bool):
                return False
            cases[x] = c
        old = self.value_cases.get(name, (uname, cases))
        self.value_cases[name] = (uname, cases, chunk, ins) if old and old[:2] == (uname, cases) else None
        if self.value_cases[name] is None:                 # two different formulas for one variable
            self.note(chunk, ins, 'assignment not expressible')
        key = C.var_key(tgt, chunk)
        C.forget(env, key)
        env.pop(f'_cases{key}', None)
        env[key] = C.OPAQUE                                # PRINT_NUMBER: the <v> token
        return True

    def split_value_cases(self, t, v):
        """Transition t into a page printing <v> (page_value_set) -> one copy per value of u, setting v from
        it, plus a fallback for a value outside the set; None: t itself writes u (its trigger would read the
        value before)."""
        uname, cases = self.value_cases[v][:2]
        if any(f'"{uname}"' in a for a in t['actions']):
            return None
        out = []
        for x, c in cases.items():
            g = ('lit', f'Global("{uname}","GLOBAL",{x})')
            out.append(dict(t, cond=C.simplify(('and', [t['cond'], g])),
                            actions=[f'SetGlobal("{v}","GLOBAL",{c})'] + t['actions']))
        rest = [('not', ('lit', f'Global("{uname}","GLOBAL",{x})')) for x in cases]
        out.append(dict(t, cond=C.simplify(('and', [t['cond']] + rest))))
        return out

    def count_copy(self, ins, cases, chunk, nxt, stack, env, actions):
        """`SET v = u`, u an item total (core.count_copy_cases): one exit per count, which stores it in both globals.
        The exits lead to the same pages: from here on v and u are runtime values (their globals)."""
        v, u = ins.args[0], C.unwrap(ins.args[1])
        for x in (v, u):
            key = C.var_key(x, chunk)
            C.forget_copies(env, key)
            for k in (key, *(f'{p}{key}' for p in ('_count', '_counted', '_cases', '_callv', '_copyu', '_randx'))):
                env.pop(k, None)
        names = [C.var_name(x[1], x[2], chunk) for x in (u, v)]
        stores = lambda n: [f'SetGlobal("{x}","GLOBAL",{n})' for x in names]
        i, first = len(actions), stores(cases[0][1])
        exits = self.run(chunk, nxt, stack, env, actions + first)
        return [Alt(C.simplify(('and', [f, a.cond])), a.actions[:i] + stores(n) + a.actions[i + len(first):], a.target,
                    a.label)
                for f, n in cases for a in exits]

    def set_forks(self, ins, env, chunk):
        """SET of a variable to SEARCH / a small RAND -> [(formula, value)] (core.set_alternatives), else None.
        The last RAND case is the unconditioned fall-through, like a random switch's."""
        tgt, val = ins.args
        if (vf := A.value_forks(ins, env, chunk)) is not None:
            return vf
        if not self.fork_sets or tgt[0] != 'var' or tgt[1] == 'gname' or not C.var_name(tgt[1], tgt[2], chunk):
            return None
        ch = self.chunk(chunk); k = ch.index(ins.addr + ins.size)
        nx = ch.ins[k] if k is not None else None   # DS2 `lnum = RAND(6) + 29; REQUEST 39, .., lnum` (GPL 313)
        line = nx is not None and nx.name == 'REQUEST' and len(nx.args) > 3 and \
            C.unwrap(nx.args[0]) == ('num', 39) and C.unwrap(nx.args[3]) == tgt
        try:
            return C.toggle_alternatives(tgt, val, env, chunk) or C.set_alternatives(
                val, env, chunk, last_true=True, fork=C.RAND_SWITCH_FORK if line else C.RAND_FORK)
        except C.Untranslatable:
            return None

    def addsub_forks(self, ins, env, chunk):
        """+= / -= by a small RAND on a variable whose current value is a static int -> [(formula, delta)],
        so subsequent bounds checks (GPL 2@0x1923 lnum[14] > 20) still fold instead of assuming true.
        Runtime/OPAQUE targets use actions._addsub (SetGlobalRandom + AddGlobals) without forking."""
        tgt, val = ins.args
        if (not self.fork_sets or tgt[0] != 'var' or tgt[1] == 'gname'
                or not C.var_name(tgt[1], tgt[2], chunk)
                or not isinstance(env.get(C.var_key(tgt, chunk)), int)):
            return None
        return C.rand_alternatives(val, env, chunk, last_true=True)

    def do_set(self, ins, env, actions, chunk):
        """SET (_do_set). A target left unknown whose own global one of the actions wrote (a masked value, a field's
        bits, a sum) gets the mark `_sum` (core.forget_bits): from the next page on tests read the global, and a
        computed expression may at once (runtime.held). Without such a write a mark of an earlier value goes."""
        tgt, val = ins.args
        if tgt[:2] == ('var', 'lflag') and env.get(f'_cases{C.var_key(tgt, chunk)}') in C.CARRIED and C.static(val, env, chunk) == 0:
            return                                         # the fruit is given away: the flag asks the party's packs
        key = C.var_key(tgt, chunk) if tgt[0] == 'var' and tgt[1] in condstore.NUMBERS else None
        # DS2: a copy still pending (core.copy_set) is in v's global too, as in core.settled: GPL 118@0x006a copies
        # Gilad's memory, 0x044a sets a bit of it, and a store of it back was lost
        n, held = len(actions), key is not None and (env.get(key) is not C.OPAQUE or f'_sum{key}' in env
                                                     or C.GAME == 'ds2' and f'_copyu{key}' in env)
        self._do_set(ins, env, actions, chunk)
        if key is None or env.get(key) is not C.OPAQUE or not C.MORE_VALUES:
            return
        name = C.var_name(tgt[1], tgt[2], chunk)
        wrote = any(a.split('"')[1:2] == [name] for a in actions[n:])
        own = any(C.var_key(v, chunk) == key for v in C._vars_in(val))      # v = v | k: only as good as v was
        if not wrote or own and not held:
            env.pop(f'_sum{key}', None)
        elif not any(f'_{p}{key}' in env for p in ('sum', 'randx', 'copyu', 'clock', 'srch', 'save', 'lin', 'count')):
            env[f'_sum{key}'] = True

    def _do_set(self, ins, env, actions, chunk):
        tgt, val = ins.args
        ds2req.robbery_amount(val, env, chunk)
        if partymenu.copy(tgt, val, env, chunk):
            return
        val = C.known_objects(val, env, chunk)
        amount = C.amount_form(val, env, chunk) if tgt[0] == 'var' else None
        # `lnum[1] = REQUEST(49, gname[7], 25, lnum[1])`: the store reads the old lnum[1]
        sc = A.set_call(val, env, chunk, self.ctx) if A.stores_field(val, env, chunk) else None
        C.call_var_set(tgt, val, env, chunk)
        sc = sc or A.set_call(val, env, chunk, self.ctx)
        if sc:                                        # v = CLONE(..): make the copy, v = "made"
            v, acts, why = sc
            actions.extend(acts)
            if why:
                self.note(chunk, ins, why)
            name = C.var_name(tgt[1], tgt[2], chunk) if tgt[0] == 'var' else None
            if name and v is not None:
                actions.append(f'SetGlobal("{name}","GLOBAL",{v})'); env[C.var_key(tgt, chunk)] = v
            elif tgt[0] == 'var':
                env[C.var_key(tgt, chunk)] = C.OPAQUE
            return
        C.clobber_registers(val, env)
        v = C.static(val, env, chunk)
        uv = C.unwrap(val)
        if tgt[0] == 'var' and uv[0] == 'call' and uv[1].name == 'GETPARTY':
            # it = GETPARTY(it), a loop over the party: what the body does to its member (gname[8]) goes to
            # Player1-4 at once (core.party_member_reg), so the first call yields a member and the next one the
            # end (9999). Before, the loop's `it != 9999` was assumed true: GPL 99's release page (S099D858)
            # looped on itself for ever, waiting for a flag only its host script (frozen by the dialog) sets
            key = C.var_key(tgt, chunk)
            done = f'_getparty_{key}'
            if self.names_members(chunk, ins):
                # a loop that prints its member's name (GPL 26@0x00dc, Larissa's "your companions..."): one pass
                # per slot, gname[8] = PlayerN (core.PARTY_SLOTS), its name a token SetTokenObject fills
                # (party_name_tokens); DSUN.EXE's GETPARTY yields only members, so a slot test of the body also
                # needs Exists (core.field_formula, `_reg8_slot`), then the end (9999)
                n = env.get(f'{C.PARTY_SLOT_KEY}{key}', 0) + 1
                env[f'{C.PARTY_SLOT_KEY}{key}'] = n
                if n <= len(C.PARTY_SLOTS):
                    env[key] = n
                    C.set_register(env, C.REG_OTHER, f'Player{C.PARTY_SLOTS[n - 1]}')
                    env[f'_reg{C.REG_OTHER}_slot'] = True
                    return
                C.set_register(env, C.REG_OTHER, None)
                v = 9999
            elif env.get(done):
                v = 9999
            else:
                env[done] = True; env[key] = C.OPAQUE; return
        if tgt[0] == 'var':
            name = C.var_name(tgt[1], tgt[2], chunk)
            key = C.var_key(tgt, chunk)
            env.pop(f'_cases{key}', None)             # a known routine's result is overwritten
            if A.keep_view(tgt, C.unwrap(val), env, chunk, self.ctx):
                env[key] = C.OPAQUE; return
            try:
                if name and C.count_var_set(tgt, val, env, chunk):
                    if C.count_calls(key, chunk):
                        actions.append(f'SetGlobal("{name}","GLOBAL",1)')     # its mark
                    return                           # v = an item's total: tests of v test the total
            except C.Untranslatable as e:
                env[key] = C.OPAQUE
                self.note(chunk, ins, str(e)); return
            acts = C.amount_set(tgt, amount, env, chunk)
            if acts is not None:                      # v = price * an item's total (core.COUNT_AMOUNTS)
                actions.extend(acts); return
            acts = A.mask_step(ins, env, chunk)
            if acts is not None:                      # GPL 170's relic masks
                actions.extend(acts); return
            if name and isinstance(v, int):
                actions.append(f'SetGlobal("{name}","GLOBAL",{v})'); env[key] = v
                actions.extend(C.clock_zero(name, v, env, key, self.ctx.clock)); return
            if name and C.name_value(v) is not None:  # NAMETONUM(name): the id, and the object for later uses
                actions.append(f'SetGlobal("{name}","GLOBAL",{C.name_value(v)})'); env[key] = v; return
            a = C.rand_global_set(name, val, env, chunk, key)
            if a is not None:                         # a RAND too wide to split on: a random value, in its global
                actions.append(a); return
            if C.save_set(tgt, val, env, chunk):      # v = a saving throw: its test reads the stat
                return
            acts = C.clock_set(tgt, val, env, chunk, self.ctx.clock)
            if acts is not None:                      # v = the time: its timers (core.CLOCK)
                actions.extend(acts); return
            acts = C.bit_set_actions(tgt, val, env, chunk, C.OPAQUE)
            if acts is None:                          # v = obj.25 [& k], v = <a copy of it> & k (DS2 scratch bits)
                acts = C.scratch_read_actions(tgt, val, env, chunk, C.OPAQUE)
            if acts is None:                          # v = w & k, v = v | w: computed in the globals
                acts = C.masked_set_actions(tgt, val, env, chunk, C.OPAQUE)
            if acts is not None:                      # v = v | k, v = v &~ k: BitGlobal
                actions.extend(acts); return
            acts = C.field86_read_actions(tgt, val, env, chunk)
            if acts is not None:                      # v = obj.86: copy charges global
                actions.extend(acts); return
            acts = (C.flag_copy_actions(tgt, val, env, chunk)
                    or C.flag_sum_set(tgt, val, env, chunk) or C.flag_sum_actions(tgt, val, env, chunk, C.OPAQUE)
                    or C.flag_sum_store(tgt, val, env, chunk))
            if acts is not None:                      # v = a loaded flag, a count of flags, flags packed
                actions.extend(acts); return
            acts = A.runtime_copy(ins, env, chunk)
            if acts is not None:                      # v = u * k at run time (GPL 229 order)
                actions.extend(acts); return
            acts = C.copy_set(tgt, val, env, chunk, C.OPAQUE, self.ctx.times) if self.var_copies else None
            self.vars_copied |= acts is not None
            if acts is None:
                acts = C.search_flag_set(tgt, val, env, chunk)
            if acts is not None:                      # v = u at run time; flag = SEARCH, not forked on
                actions.extend(acts); return
            acts = condstore.flag_assign(self, tgt, val, env, chunk, actions)
            if acts is None:
                acts = arith.store(tgt, val, env, chunk, self.ctx, None)
            if acts is not None:                      # flag = 1 - flag (GPL 102@0x000d); v = u * 5 + w
                actions.extend(acts); return
            if not C.call_var_only_tested(tgt, env, chunk, self.chunk(chunk).ins):
                acts = R.assign(tgt, val, env, chunk, self.ctx, None)
                if acts is not None:                  # v = <engine values>: computed by Python in the game
                    actions.extend(acts); return
            env[key] = C.OPAQUE                       # later conditions on it are untranslatable
            if tgt[1] in ('gstr', 'lstr') and isinstance(v, str):
                env[key] = v; return
        acts = C.scratch_set_actions(tgt, val, env, chunk, C.OPAQUE)
        if acts is not None:
            actions.extend(acts); return
        acts = C.charged_copy_actions(tgt, val, env, chunk, C.OPAQUE)
        if acts is not None:                          # the cup out of the font has the font's counter
            actions.extend(acts); return
        acts = C.field86_set_actions(tgt, val, env, chunk, C.OPAQUE)
        if acts is not None:
            actions.extend(acts); return
        group = renameloop.orders(ins, chunk, self.ctx)
        if group is not None:                         # the loop behind it renames the speaker too
            actions.extend(group); return
        r = A.rename_actions(tgt, val, env, chunk)  # obj.72 = name(-N): the object is renamed
        if r is not None:
            actions.extend(r[0])
            if r[1]:
                self.note(chunk, ins, r[1])
            return
        r = (A.mind_actions(tgt, val, env, chunk)    # obj.75 = v: the AI disposition
             or A.allegiance_field_actions(tgt, val, env, chunk, self.ctx))    # obj.74 = a: the allegiance
        if r is not None and r[1]:                    # of an object only the game knows (byid)
            r = A.map_action(gplir.Instr(ins.addr, ins.op, 'SETRECORD', [tgt, val], ins.extra), env, chunk, self.ctx)
        if r is not None:
            actions.extend(r[0])
            if r[1]:
                self.note(chunk, ins, r[1])
            return
        from translate import fields
        acts = fields.write(tgt, val, env, chunk, self.ctx, C.OPAQUE)
        if acts is not None:                          # a field of an object, or a value, only the game knows
            actions.extend(acts); return
        if patrol.gone_set(tgt, chunk):               # read by the presence test alone (patrol.gone_formula)
            return
        if not C.call_var_only_tested(tgt, env, chunk, self.chunk(chunk).ins):
            self.note(chunk, ins, C.self_set_reason(tgt, val) or C.search_set_reason(val, env, chunk)
                      or fields.why_not(tgt, val, env, chunk))

    # ---------------------------------------------------------------- states
    def both_sides(self):
        """Double limits: the dialog has both sides of a party or speaker cell test (no third creature's)."""
        return self.cells is True and bool(C.CELL_TESTS) and 'far' not in C.CELL_TESTS

    def new_state(self, key, text):
        if len(self.states) >= (MAX_STATES_DS2 if C.GAME == 'ds2' else MAX_STATES) * (2 if self.both_sides() else 1):
            raise TooBig(self.name)
        s = {'text': text, 'trans': []}
        self.states.append(s)
        idx = len(self.states) - 1
        self.memo[key] = idx
        return idx

    @staticmethod
    def control(ins, env, chunk):
        """DS text-window control strings (gstr[2] = "END": wait for a key / page break, gstr[3] = "CLOSE":
        close the window) are printed like text, and so is DS2's "BOOK" (the text that follows goes on the paper
        note sheet: a window switch, no word to read). Returns 'END'/'CLOSE'/'BOOK' or None."""
        v = C.static(ins.args[1] if len(ins.args) > 1 else ins.args[0], env, chunk)
        return v if v in C.TEXT_CONTROLS else None

    def show_pic(self, ins, env, chunk, actions):
        """SHOW_PIC id: DS shows PORT chunk `id` in the dialog window's face slot (dialog print command 1,
        opends asset-bindings §3). CLEAR_PIC empties that slot until the next SHOW_PIC. GemRB draws the
        owner's own portrait: the action changes it on the way to the next page, and translate/dlgportraits.py
        drops the changes that change nothing once each speaker's own portrait is known."""
        if ins.name == 'CLEAR_PIC':
            v = 0
            # Include even clear-only dialogs in the portrait pass (a script can supply
            # their opening face). Give 0 no votes for the speaker's own portrait.
            self.pics.setdefault(0, 0)
        elif ins.name == 'SHOW_PIC':
            v = C.static(ins.args[0], env, chunk)
            if not isinstance(v, int) or v <= 0:
                return
            self.pics[v] = self.pics.get(v, 0) + 1
        else:
            return
        if self.pic_actions:
            actions[:] = [a for a in actions if portrait_of(a) is None]
            actions.append(portrait_action(v))

    def text_of(self, e, env, chunk):
        """One PRINT_STRING piece, unstripped: DS appends pieces to one buffer (yuan-ti: a bounded strcat,
        no separator), so 'Do not worry, ' + name + '. Your turn' joins as written."""
        return C.print_text(e, env, chunk)

    def number_of(self, ins, env, chunk):
        """One PRINT_NUMBER piece -> (text, token_var_or_None), or (None, None) when untranslatable."""
        e = C.unwrap(ins.args[1] if len(ins.args) > 1 else ins.args[0])
        if e[0] == 'var' and (row := C.amount_var(e, env, chunk)):
            return f'<{row}>', row
        money = e[:3] == ('var', 'gname', C.REG_MONEY)
        if money or e[0] == 'var' and e[1] != 'gname' and f'_count{C.var_key(e, chunk)}' in env:
            name = 'DSPNMONEY' if money else f'DSPN{C.var_name(e[1], e[2], chunk)}'
            if self.page_call(name, e, env, chunk, ins):
                return f'<{name}>', name
        if e[0] == 'var' and e[1] != 'gname' and any(f'{p}{C.var_key(e, chunk)}' in env for p in ('_count', '_lin')):
            self.note(chunk, ins, C.COUNT_AMOUNT)          # the token shows the unwritten global
        return C.print_number(e, env, chunk)

    def page_call(self, name, e, env, chunk, ins):
        """The global `name` = the value of `e` as the page that prints it opens (build()) -> can the game compute it?"""
        got = R.store(name, e, env, chunk, self.ctx)
        if got is None or self.num_calls.get(name, got)[:2] != got:
            return False
        self.num_calls[name] = (*got, chunk, ins)
        return True

    def page_number_set(self, ins, env, chunk, post):
        """`v = <what the game computes>` inside a page's text that goes on to print v (GPL 71@0x0755, 123@0x040d): done on
        the way in, as page_value_set. True: recorded."""
        tgt, val = ins.args
        if post or tgt[0] != 'var' or tgt[1] not in ('gnum', 'gbignum', 'lnum', 'lbignum') \
                or C.static(val, env, chunk) is not None:
            return False
        ch = self.chunk(chunk); k = ch.index(ins.addr + ins.size)
        while k is not None and k < len(ch.ins) and ch.ins[k].name in ('PRINT_STRING', 'PRINT_NEWLINE'):
            k += 1
        nx = ch.ins[k] if k is not None and k < len(ch.ins) else None
        name = C.var_name(tgt[1], tgt[2], chunk)
        if nx is None or nx.name != 'PRINT_NUMBER' or C.unwrap(nx.args[-1]) != tgt or not name \
                or not self.page_call(name, val, env, chunk, ins):
            return False
        key = C.var_key(tgt, chunk)
        for k in (key, f'_cases{key}', f'_count{key}', f'_lin{key}'):
            env.pop(k, None)
        return True

    # ---------------------------------------------------------------- a sentence cut by a switch
    # The halfling's insult (gpl031@0x0254) prints "... too much to expect of a", then a COMPARE on the
    # speaker's race whose cases print " human", " dwarf", ..., then ".". One page per piece read as a
    # sentence cut over three pages. Text that ends mid-sentence right before a switch is carried in the
    # environment ('prefix', a tuple of pieces) through the fork, and each case's text state starts with it:
    # one page per path. Anything but text and control flow on the way (an action, a menu, the end) first
    # shows the carried text as its own page (flush_prefix), as before.
    SPLIT_AT = {'IF', 'IFCOMPARE', 'COMPARE', 'ORELSE', 'CMPEND'}
    SENTENCE_END = tuple('.!?:;"\')]*-\n') + ('...',)
    # no-ops a carried sentence passes: the ENDIF an IF without ELSE jumps to (G0760063's STR roll prints
    # "<CHARNAME> yanks at the chains", IF fail: ... EXIT_GPL, ENDIF, ", snapping them like twigs.")
    PREFIX_NOOP = {'ENDIF', 'SOURCE_TRACE', 'SOURCE_LINE', 'LOG', 'LOCAL_SUB_TRACE'}

    def quiet_set(self, ins, env, chunk):
        """A SET a carried sentence may pass: a named variable = a static number, so do_set writes one
        SetGlobal (IE_DLG_IMMEDIATE on the transition into the merged page) and keeps the value in the
        environment, where the switch reads it statically, never as a stale runtime Global() trigger."""
        tgt, val = ins.args
        return (tgt[0] == 'var' and bool(C.var_name(tgt[1], tgt[2], chunk)) and C.unwrap(val)[0] != 'call'
                and not self.set_forks(ins, env, chunk) and isinstance(C.static(val, env, chunk), int))

    def split_text(self, chunk, addr, env):
        """Text pieces from `addr` (PRINT_STRING / PRINT_NEWLINE, forward ELSE/JUMP) -> (pieces, address where
        they end, environment there, actions of the quiet SETs passed) when they stop at a switch (maybe after
        the effect-free ACCUM of its test) with the sentence (carried prefix + pieces) unfinished; else None.
        run() goes on from that address, so a SET passed here runs here (GPL 170@0x0cc1: Matthias' farewell sets
        the menu's exit flag between the name and ' -- and don't forget,')."""
        lines, acc, end, env, actions = [], env.get('accum'), None, dict(env), []
        while True:
            ch = self.chunk(chunk); k = ch.index(addr)
            if k is None:
                return None
            ins = ch.ins[k]; n = ins.name
            if end is not None and n != 'ACCUM':           # after an ACCUM: only the switch itself
                break
            if n == 'PRINT_STRING':
                if self.control(ins, env, chunk):
                    return None
                lines.append(self.text_of(ins.args[1] if len(ins.args) > 1 else ins.args[0], env, chunk))
            elif n == 'PRINT_NEWLINE':
                lines.append('\n')
            elif n == 'PRINT_NUMBER':
                t, tok = self.number_of(ins, env, chunk)
                if t is None:
                    break
                if tok:
                    self.num_vars.add(tok)
                lines.append(t)
            elif n == 'ACCUM':                             # the test of an IF (G0310001's CHA roll): no effects
                acc, acts, _ = A.accum_effects(ins.args[0], env, chunk, self.ctx)
                if acts:
                    return None
                end = addr if end is None else end
            elif n in ('ELSE', 'JUMP') and gplir.addr_of(ins.args[0]) > addr:
                addr = gplir.addr_of(ins.args[0]); continue
            elif n == 'SET' and self.quiet_set(ins, env, chunk):
                self.do_set(ins, env, actions, chunk)
            elif n not in self.PREFIX_NOOP:
                break
            addr += ins.size
        if n not in self.SPLIT_AT or n == 'IF' and (self.collapse or has_yes_no(acc)):
            return None
        text = ''.join(env.get('prefix', ()) + tuple(lines))
        if not text.strip() or text.rstrip(' ').endswith(self.SENTENCE_END):
            return None
        return tuple(lines), addr if end is None else end, env, actions

    def loop_text(self, chunk, addr, end, env):
        """The text pieces printed from `addr` to `end` (actions.TEXT_LOOPS), every test known from `env`; None: a
        statement that is not text, a counter or a decided test."""
        env, lines, cmp = dict(env), [], None
        for _ in range(MAX_STEPS):
            if addr == end:
                return tuple(lines)
            ch = self.chunk(chunk); k = ch.index(addr)
            if k is None:
                return None
            ins = ch.ins[k]; n = ins.name; addr += ins.size
            if n == 'PRINT_STRING' and not self.control(ins, env, chunk):
                lines.append(self.text_of(ins.args[1] if len(ins.args) > 1 else ins.args[0], env, chunk))
            elif n == 'PRINT_NEWLINE':
                lines.append('\n')
            elif n in ('SET', 'WORD_INC') and ins.args[0][0] == 'var':
                v = C.static(ins.args[0] if n == 'WORD_INC' else ins.args[1], env, chunk)
                if not isinstance(v, int):
                    return None
                env[C.var_key(ins.args[0], chunk)] = v + (n == 'WORD_INC')
            elif n == 'ACCUM':
                env['accum'] = ins.args[0]
            elif n == 'COMPARE':
                cmp = ins.args[0]
            elif n in ('IF', 'WHILE', 'IFCOMPARE'):
                test = ('bin', (cmp, '==', ins.args[0])) if n == 'IFCOMPARE' else env['accum']
                v = C.static(test, env, chunk)
                if not isinstance(v, int):
                    return None
                if not v:
                    addr = gplir.addr_of(ins.args[-1]) if n == 'IFCOMPARE' else ch.false_target(ins)
            elif n in ('ELSE', 'WEND', 'JUMP'):
                addr = gplir.addr_of(ins.args[0])
            elif n not in ('ENDIF', 'CMPEND'):
                return None
        return None

    def prefix_flow(self, ins, env, chunk, stack):
        """May run() go on past `ins` with a carried prefix? Text and flow that has no effect: yes."""
        n = ins.name
        if n == 'PRINT_STRING':
            return not self.control(ins, env, chunk)
        if n == 'PRINT_NUMBER':
            return self.number_of(ins, env, chunk)[0] is not None
        if n in ('LOCAL_RET', 'END_FUNCTION'):
            return bool(stack)
        if n == 'IF':
            return not self.collapse and not has_yes_no(env.get('accum'))
        if n == 'ACCUM':
            return not A.accum_effects(ins.args[0], env, chunk, self.ctx)[1]
        if n in ('ELSE', 'JUMP'):                          # not a loop's back edge: the prefix would grow each pass
            return gplir.addr_of(ins.args[0]) > ins.addr
        if n == 'SET':
            return self.quiet_set(ins, env, chunk)
        return n in self.PREFIX_NOOP or n in ('PRINT_NEWLINE', 'IFCOMPARE', 'COMPARE', 'ORELSE', 'CMPEND',
                                              'CALL_LOCAL', 'CALL_GLOBAL')

    def rolled_text(self, chunk, k, env):
        """`COMPARE(RAND(n))` at instruction k whose cases print constant text (GPL 209@0x00a5, a guard's three
        greetings), call a routine that prints one of two words (9@0x112e: `his` or `her`) or set a flag to a number
        (209@0x0e73) -> (address after its CMPEND, [(case value, None or a condition, text, {flag: number})]), else
        None."""
        ch = self.chunk(chunk)
        if not C.has_call(ch.ins[k].args[0], lambda c: getattr(c, 'name', None) == 'RAND'):
            return None
        cases, i = [], k + 1
        while i < len(ch.ins):
            ins = ch.ins[i]
            if ins.name == 'IFCOMPARE':
                cases.append((ins.args[0], [], {}))
            elif ins.name == 'CMPEND':
                return (ins.addr + ins.size, [(v, f, t, sets) for v, parts, sets in cases for f, t in _said(parts)]) \
                    if cases else None
            elif not cases:
                return None
            elif ins.name == 'PRINT_NEWLINE':
                cases[-1][1].append('\n')
            elif ins.name == 'CALL_LOCAL' and (words := self.one_of_two(chunk, gplir.addr_of(ins.args[0]), env)) \
                    and not any(isinstance(t, tuple) for t in cases[-1][1]):
                cases[-1][1].append(words)
            elif ins.name == 'SET' and ins.args[0][:2] == ('var', 'lflag') and ins.args[1][0] == 'num':
                cases[-1][2][ins.args[0]] = ins.args[1][1]
            elif ins.name == 'PRINT_STRING' and not self.control(ins, env, chunk):
                text = C.static(ins.args[1] if len(ins.args) > 1 else ins.args[0], env, chunk)
                if not isinstance(text, str):
                    return None
                cases[-1][1].append(text)
            else:
                return None
            i += 1
        return None

    def one_of_two(self, chunk, addr, env):
        """The routine at `addr` only prints one constant word or another -> (condition, word, word), else None."""
        ch = self.chunk(chunk)
        k = ch.index(addr)
        body = ch.ins[k:k + 7] if k is not None else []
        if [i.name for i in body] != ['ACCUM', 'IF', 'PRINT_STRING', 'ELSE', 'PRINT_STRING', 'ENDIF', 'LOCAL_RET']:
            return None
        words = [C.static(body[j].args[-1], env, chunk) for j in (2, 4)]
        try:
            f = C.simplify(C.formula(body[0].args[0], env, chunk))
        except C.Untranslatable:
            return None
        return (f, *words) if all(isinstance(w, str) and w not in C.TEXT_CONTROLS for w in words) else None

    def one_call(self, chunk, addr, stack, env, actions):
        """A stretch with loops that the game runs in one Python call (translate/onecall.py): the call goes into the
        transition's actions, and a page of its own (dsrc.HELPER) goes on behind it. When the pending actions move or
        change things, no page can follow the call: one whose results nobody reads (onecall.UNREAD) runs in its turn
        behind them, as the loot of the ghost that has just risen and turned on the party. None: the walk takes it."""
        env = dict(env)
        got = onecall.translate(('GPL ', chunk), addr, env, self.ctx)
        if got is None:
            return None
        acts = R.before_page(actions, got[0], {'@'} | R.read_names(got[0]))
        if acts is None and (C.GAME, chunk, addr) not in onecall.UNREAD:
            return None
        for where, i, why in got[1]:
            self.note(where, i, why)
        self.exact.add(self.depth)                         # the call may stand among the pending actions
        if acts is None:
            return self.run(chunk, got[2], stack, env, actions + got[0])
        key = ('one call', chunk, addr, stack, self.fz(env))
        idx = self.memo.get(key)
        if idx is None:
            idx = self.new_state(key, HELPER)
            self.depth += 1
            try:
                self.states[idx]['trans'] = self.capped(self.continue_trans(self.run(chunk, got[2], stack, env, [])))
            finally:
                self.depth -= 1
        return [Alt(('const', True), acts, idx)]

    def break_page(self, chunk, addr, stack, env, actions):
        """The walk goes on at `addr` from a page of its own (dsrc.HELPER): actions.PAGE_BREAKS. Of the variables the code
        ahead reads it knows this chunk's locals, gnum[13] (the room) and what `actions` may still have to write; the rest
        is read in the game. So the paths to a room share the page, and WIDEN does not count them. gname[8] and GETXY's
        cell go too: only REQUESTs that do not use them name them. Only the innermost caller does anything after a fall
        (9@0x0328); the others end the script."""
        stale = stale_writes(actions)
        ahead = [self.reads_ahead(*at) for at in ((chunk, addr), *stack[-1:])]
        read = None if None in ahead else set().union(*ahead)
        calls = {(), (chunk,), *((c,) for c, _ in stack[-1:])}          # whose locals are still in use
        known = {k for k in env if isinstance(k, tuple) and (
            k[0] in ('cmp', 'cmpo') or k[2:] in calls and (read is None or k in read or C.scratch_name(k)) and (
                k == ('gnum', 13) or k[0][0] == 'l' and k[2:] == (chunk,) or C.scratch_name(k) in stale or
                C.var_name(k[0], k[1], k[2] if len(k) > 2 else chunk) in stale))}
        names = [str(k) for k in known]                    # an entry `_sum(..)`, `_mask(..)` is about a variable
        env = {k: v for k, v in env.items() if k in known or isinstance(k, str) and k != 'accum' and
               k not in C.OTHER_KEYS + C.GETXY_KEYS and ('(' not in k or any(k.endswith(x) for x in names))}
        limit, self.widen_limit = self.widen_limit, MAX_NEST
        env, key = self.widen('break', chunk, addr, stack, env, actions)
        self.widen_limit = limit
        idx = self.memo.get(key)
        if idx is None:
            idx = self.new_state(key, HELPER)
            self.depth += 1
            try:
                self.passed_break = chunk, addr
                self.states[idx]['trans'] = self.capped(self.continue_trans(self.run(chunk, addr, stack, env, [])))
            finally:
                self.depth -= 1
        return [Alt(('const', True), actions, idx)]

    def roll_page(self, chunk, ins, rolled, stack, env, actions):
        """rolled_text in a dialog too big to fork at every roll: a page of its own (dsrc.HELPER) puts the text of the
        case it rolls into a token, and every case goes on the same way, with the token as the text."""
        end, cases = rolled
        tok = f'DSR{chunk}_{ins.addr:X}'
        key = ('roll', chunk, ins.addr, stack, self.fz(env))
        idx = self.memo.get(key)
        if idx is None:
            idx = self.new_state(key, HELPER)
            self.depth += 1
            try:
                after, flags = dict(env), {t: None for _v, _f, _t, sets in cases for t in sets}
                for t in flags:                            # one way on for all cases: tests read the flag's global
                    k = C.var_key(t, chunk)
                    flags[t] = env.get(k)
                    C.forget(after, k); C.forget_copies(after, k); after.pop(k, None)
                alts = self.run(chunk, end, stack, {**after, 'prefix': env.get('prefix', ()) + (f'<{tok}>',)}, [])
                if len(alts) != 1 or alts[0].actions or alts[0].cond != ('const', True):
                    on = self.new_state(('rolled',) + key, HELPER)
                    self.states[on]['trans'] = self.capped(self.continue_trans(alts))
                    alts = [Alt(('const', True), [], on)]
                out, last = [], max(i for i, c in enumerate(cases) if c[1] is None)     # what is left when no case holds
                for i, (v, also, text, sets) in enumerate(cases):
                    f = self.cond_of(('bin', (ins.args[0], '==', v)), env, chunk, ins, quiet=True)
                    f = C.simplify(('and', [f, also])) if also else f
                    acts = [f'SetGlobal("{C.var_name(t[1], t[2], chunk)}","GLOBAL",{sets.get(t, was)})'
                            for t, was in flags.items() if isinstance(sets.get(t, was), int)]
                    out.append(Alt(('const', True) if i == last else f,
                                   acts + [f'SetToken("{tok}",{self.ctx.string_ref(text or " ")})'], alts[0].target))
                self.states[idx]['trans'] = self.capped(self.continue_trans(out, last_wins=True))
            finally:
                self.depth -= 1
        return [Alt(('const', True), actions, idx)]

    def flush_prefix(self, chunk, addr, stack, env, actions, root):
        """The carried text as its own page, going on from `addr` (where it was cut short)."""
        env = dict(env); pre = env.pop('prefix')
        non_pic, pic = _split_pic(actions) if root else (actions, None)
        key = ('P', pre, tuple(non_pic) if root else (), chunk, addr, stack, self.fz(env))
        idx = self.memo.get(key)
        if idx is None:
            idx = self.new_state(key, C.join_text(list(pre)) or HELPER)
            self.depth += 1
            try:
                self.states[idx]['trans'] = self.capped(self.continue_trans(
                    self.run(chunk, addr, stack, env, list(non_pic) if root else [])))
            finally:
                self.depth -= 1
        return [Alt(('const', True), ([portrait_action(pic)] if pic else []) if root else actions, idx)]

    def text_state(self, chunk, addr, stack, env, pending=(), carry=False):
        """carry: a root state (no incoming transition): the pending pre-actions become this state's
        post-actions, so following states still treat them as not yet executed."""
        env, key = self.widen(('T', tuple(pending)) if carry else 'T', chunk, addr, stack, env, pending, carry)
        if key in self.memo:
            return self.memo[key]
        idx = self.new_state(key, '')
        self.depth += 1
        try:
            return self._text_state(idx, chunk, addr, stack, env, list(pending) if carry else [])
        finally:
            self.depth -= 1

    def _text_state(self, idx, chunk, addr, stack, env, post):
        env = dict(env); lines = list(env.pop('prefix', ()))   # a sentence carried through a switch
        while True:                                       # collect text + trailing silent statements
            ch = self.chunk(chunk); k = ch.index(addr)
            if k is None or A.path_forks(chunk, addr, env) is not None:    # run() splits the transitions there
                break
            ins = ch.ins[k]; nxt = addr + ins.size; n = ins.name
            if self.fork_sets and idvars.pick(ins, env, chunk, ch) is not None:
                break                                      # splits the transitions: run() takes it from here
            ctl = self.control(ins, env, chunk) if n == 'PRINT_STRING' else None
            if ctl in ('CLOSE', 'BOOK'):
                addr = nxt; continue
            if ctl == 'END':                               # page break: this state ends, the rest continues
                addr = nxt; break
            if n == 'PRINT_STRING':
                lines.append(self.text_of(ins.args[1] if len(ins.args) > 1 else ins.args[0], env, chunk)); addr = nxt; continue
            if n == 'PRINT_NEWLINE':
                lines.append('\n'); addr = nxt; continue
            if n == 'PRINT_NUMBER':
                t, tok = self.number_of(ins, env, chunk)
                if t is not None:
                    if tok:
                        self.num_vars.add(tok)
                    lines.append(t); addr = nxt; continue
            if n in NOOP:
                self.show_pic(ins, env, chunk, post); addr = nxt; continue
            if n == 'SET':
                if self.yes_no_set(ins):
                    break                                  # the prompt: Yes / No replies (below)
                if self.set_forks(ins, env, chunk):
                    break                                  # splits the transitions: run() takes it from here
                if lines and self.page_value_set(ins, env, chunk):
                    addr = nxt; continue                   # build() sets it on the way in
                if lines and self.page_number_set(ins, env, chunk, post):
                    addr = nxt; continue
                self.do_set(ins, env, post, chunk); addr = nxt; continue
            if n in ('BYTE+=', 'WORD+=', 'LONG+=', 'BYTE-=', 'WORD-=', 'LONG-=') and self.addsub_forks(ins, env, chunk):
                break                                      # splits the transitions: run() takes it from here
            if n == 'ACCUM' and self.pay_at_most(ch, k):
                break                                      # run() turns it into one money action
            if n == 'ACCUM':
                e, acts, whys = A.accum_effects(ins.args[0], env, chunk, self.ctx)
                post.extend(acts)
                for why in whys:
                    self.note(chunk, ins, why)
                env['accum'] = e; addr = nxt; continue
            if n in ('ELSE', 'JUMP') and gplir.addr_of(ins.args[0]) > addr:
                # straight-line flow (end of a then-branch): keep collecting, so a prompt printed in a
                # branch still gets the ASK_YES_NO / MENU that follows the IF
                addr = gplir.addr_of(ins.args[0]); continue
            if n in ('CALL_LOCAL', 'CALL_GLOBAL', 'LOCAL_RET', 'END_FUNCTION', 'ELSE', 'WEND', 'JUMP', 'IF',
                     'WHILE', 'COMPARE', 'IFCOMPARE', 'ORELSE', 'CMPEND', 'EXIT_GPL', 'FIGHT', 'MENU', 'SHOP'):
                break
            acts, why = A.map_action(ins, env, chunk, self.ctx)
            post.extend(acts)
            if why:
                self.note(chunk, ins, why)
            if acts and A.ends_handler(ins, env, chunk, self.ctx):
                self.states[idx]['text'] = C.join_text(lines) or BLANK
                self.states[idx]['trans'] = self.capped(self.continue_trans([Alt(('const', True), post, END)]))
                return idx
            addr = nxt
        self.states[idx]['text'] = C.join_text(lines) or BLANK
        ch = self.chunk(chunk); k = ch.index(addr)
        if k is not None and ch.ins[k].name == 'MENU':
            self.states[idx]['trans'] = self.capped(self.menu_trans(chunk, addr, stack, env, post))
        elif k is not None and ch.ins[k].name in ('IF', 'WHILE') and has_yes_no(env.get('accum')):
            self.states[idx]['trans'] = self.capped(self.yes_no_trans(chunk, addr, stack, env, post))
        elif k is not None and self.yes_no_set(ch.ins[k]):
            self.states[idx]['trans'] = self.capped(self.yes_no_trans(chunk, addr, stack, env, post, set_ins=ch.ins[k]))
        else:
            # trial: the text-free rest after the last text ("<CHARNAME> falls headlong into the pit!", S0090707)
            alts = self.reply_tail_call(chunk, addr, stack, env, post, False) \
                if self.name in REPLY_TAIL_TRIAL and k is not None else None
            self.states[idx]['trans'] = self.capped(self.continue_trans(
                alts if alts is not None else self.run(chunk, addr, stack, env, post)))
        return idx

    def menu_state(self, chunk, addr, stack, env, _title, post, pending=(), carry=False):
        stack = self.fold_menu(chunk, addr, stack)
        env, key = self.widen(('M', tuple(pending)) if carry else 'M', chunk, addr, stack, env, pending, carry)
        if key in self.memo:
            return self.memo[key]
        ins = self.chunk(chunk).ins[self.chunk(chunk).index(addr)]
        idx = self.new_state(key, self.text_of(ins.args[0], env, chunk).strip())
        self.depth += 1
        try:
            self.states[idx]['trans'] = self.capped(self.menu_trans(
                chunk, addr, stack, env, list(pending) + list(post) if carry else post))
        finally:
            self.depth -= 1
        return idx

    def fold_menu(self, chunk, addr, stack):
        """A MENU whose own return frame (the address after it) is on the stack runs inside a recursive call
        of its own loop (Outcast G2010001: the silk-armor menu @0x1fba, whose replies call back into the
        function that shows it). Its replies fold to that frame anyway (push), so share the outer instance's
        states: the stack below that frame. Same loss as push: the inner frames' remaining code is skipped
        when the loop ends."""
        ch = self.chunk(chunk); frame = (chunk, addr + ch.ins[ch.index(addr)].size)
        return stack[:stack.index(frame)] if frame in stack else stack

    def menu_trans(self, chunk, addr, stack, env, post):
        stack = self.fold_menu(chunk, addr, stack)
        ch = self.chunk(chunk); ins = ch.ins[ch.index(addr)]
        after = addr + ins.size
        out = []
        # the replies run without the string_switch choices: they only pick this menu's texts, and kept on
        # they would split every later state (the loop sets them again before it shows the menu again)
        renv = {k: v for k, v in env.items() if not (isinstance(v, tuple) and v[:1] == ('choice',))}
        for text, func, cond in ins.extra['entries']:
            f = self.cond_of(cond, self.offered(env), chunk, ins, actions=post)
            if f == ('const', False):
                continue
            v = env.get(C.var_key(text, chunk)) if text[0] == 'var' and text[1] == 'lstr' else None
            if isinstance(v, tuple) and v[:1] == ('choice',):  # string_switch: one reply per text
                tok = '<' + C.token_name('lstr', text[2], chunk) + '>'
                labels = [(C.simplify(('and', [f, c])), (t if t is not None else tok).strip())
                          for c, t in self.choices[v[1]]]
                labels = [(c, t) for c, t in labels if c != ('const', False)]
            else:
                labels = [(f, self.text_of(text, env, chunk).strip())]
            if not labels:
                continue
            fa = gplir.addr_of(func)
            alts = self.reply_run(chunk, fa, push(stack, (chunk, after)), renv, post)
            if len(alts) > 1 and any(self.has_random(a.cond) for a in alts):
                alts = self.exclusive_alts(alts)
            for lf, label in labels:
                for a in alts:
                    g = C.simplify(('and', [lf, a.cond]))
                    if g == ('const', False):
                        continue
                    out.append({'text': label, 'cond': g, 'actions': a.actions, 'next': a.target})
        return self.capped(out)

    def exclusive_alts(self, alts):
        """A player reply whose outcome forks on RandomNum: one reply per case, all with the same text.
        GemRB rolls RandomNumValue once per script pass and GetDialogOptions tests all of a state's reply
        triggers in one go, so RandomNum(n,k) reads the same roll in every reply: exactly one case shows.
        The click runs the chosen transition without testing again. branch() expresses the switch by
        order (an earlier alternative wins, the fall-through has no condition), and every reply is shown,
        so each alternative gets the negation of the earlier random ones. Past MAX_TRANS alternatives those
        formulas explode (the S143 travel menu took 16 GB once BitCheck made its gnum[23] tests translatable):
        TooBig first, so the driver retries without forks."""
        if len(alts) > MAX_EXCLUSIVE:
            raise TooBig(self.name)
        out, prev = [], []
        for a in alts:
            g = C.simplify(('and', [a.cond] + [C.negate(p) for p in prev]))
            if self.has_random(a.cond):
                prev.append(a.cond)
            if g != ('const', False):
                out.append(Alt(g, a.actions, a.target, a.label))
        return out

    def capped(self, trans):
        """A state's transitions, at most max_trans (a reply forking on many runtime conditions, e.g. 15
        PartyHasItem checks in S211067A, is 2^15 transitions: too big, the driver retries without forks)."""
        if len(trans) > self.max_trans:
            raise TooBig(self.name)
        self.actions_made += sum(foldarith.size(t['actions']) for t in trans)
        if self.actions_made > self.max_actions:
            raise TooBig(self.name)
        return trans

    @staticmethod
    def yes_no_set(ins):
        """SET(var, ASK_YES_NO()): a prompt whose answer is stored and tested later (DS2's usual form)."""
        return ins.name == 'SET' and ins.args[0][0] == 'var' and has_yes_no(ins.args[1])

    def yes_no_trans(self, chunk, addr, stack, env, post, set_ins=None):
        """ASK_YES_NO (DS1's yes/no prompt after a text) -> 'Yes' / 'No' replies; each runs on with the
        call replaced by 1 / 0 in the pending condition. With `set_ins` (SET(var, ASK_YES_NO()) at `addr`,
        ds2-ask-yes-no-assigned) each reply does that SET with 1 / 0 and runs on after it."""
        out = []
        for label, v in (('Yes', 1), ('No', 0)):
            e, p, at = dict(env), list(post), addr
            if set_ins is None:
                e['accum'] = subst_yes_no(env['accum'], v)
            else:
                sub = copy.copy(set_ins)
                sub.args = (set_ins.args[0], subst_yes_no(set_ins.args[1], v))
                self.do_set(sub, e, p, chunk)
                at = addr + set_ins.size
            alts = self.reply_tail_call(chunk, at, stack, e, p, set_ins is None) \
                if self.name in REPLY_TAIL_TRIAL else None
            if alts is None:
                alts = self.reply_run(chunk, at, stack, e, p)
            if len(alts) > 1 and any(self.has_random(a.cond) for a in alts):
                alts = self.exclusive_alts(alts)
            for a in alts:
                if a.cond == ('const', False):
                    continue
                out.append({'text': label, 'cond': a.cond, 'actions': a.actions, 'next': a.target})
        return self.capped(out)

    def reply_tail_call(self, chunk, at, stack, env, post, accum_if):
        """Task dialog-reply-branch-script-trial: a yes/no reply whose whole rest of the handler (from `at`, returning
        through the dialog's GPL calls `stack`) shows no text but branches on runtime state is one transition per
        branch combination (DS2 caravan S137850D: 3,425). Instead the reply sets one dialog-call variable and the
        dialog's host script runs that rest (driver.dialog_call with stop ('tail', stack); bafbuild writes runs
        of independent IFs as Continue() side blocks). The script starts from the static values the rest reads and
        does not write (the answer among them). `accum_if`: `at` is the IF testing ASK_YES_NO in the accumulator;
        it must fold to a constant here. Returns [Alt] or None (normal transitions)."""
        if accum_if:
            ch = self.chunk(chunk); k = ch.index(at)
            if k is None or ch.ins[k].name != 'IF':
                return None
            f = self.cond_of(env.get('accum', ('num', 0)), env, chunk, ch.ins[k], quiet=True)
            if f[0] != 'const':
                return None
            at = at + ch.ins[k].size if f[1] else ch.false_target(ch.ins[k])
        written, forks, reads = self.tail_body(chunk, at, stack)
        if written is None or not forks:
            return None
        self.script_reads |= reads
        seed = {v: env[v] for v in sorted(reads - written, key=repr) if v in env and isinstance(env[v], (int, str))
                and f'_srch{v}' not in env}
        party = f'_reg{C.REG_OTHER}_party'
        seed.update(self.search_seed(env, reads))
        if C.var_key(C.OBJECT_COUNTER, None) in reads:
            seed.update(C.object_counter(env))
        if env.get(party) and C.var_key(('var', 'gname', C.REG_OTHER), chunk) in reads:
            seed[party] = True
        seed.update(self.cell_seed(env, chunk, at, stack))
        var, scope = self.ctx.dialog_call(self.name, chunk, at, ('tail', tuple(stack)), seed)
        return [Alt(('const', True), list(post) + [f'SetGlobal("{var}","{scope}",1)'], END)]

    def tail_body(self, chunk, start, stack):
        """silent_body for the rest of a handler: walk from `start` to EXIT_GPL or the return out of the dialog's
        outermost GPL call (`stack` [(chunk, return address)], innermost last). Returns (keys it may write, does it
        branch?, keys it reads); written None if it can show text, a menu or ask yes/no before its first branch
        (the reply would close the dialog and the script open one again at once) or fight or shop. Text behind a
        branch (the caravan's copy-protection question, GPL 331, when gnum[29] != 7) is a dialog the script starts."""
        written, seen, forks, reads = set(), set(), False, set()
        work = [(chunk, start, 0, len(stack), False)]    # call depth inside the walk, dialog frames left, branched
        while work:
            c, a, depth, left, br = work.pop()
            if (c, a, depth > 0, left, br) in seen:
                continue
            seen.add((c, a, depth > 0, left, br))
            if len(seen) > 5000:
                return None, forks, reads
            ch = self.chunk(c); k = ch.index(a)
            if k is None:
                return None, forks, reads
            ins = ch.ins[k]; n = ins.name; nxt = a + ins.size; txt = C.instr_text(ins)
            forks = forks or 'RAND(' in txt or n in ('IF', 'WHILE', 'IFCOMPARE')
            if n == 'PRINT_STRING' and self.control(ins, {}, c):
                work.append((c, nxt, depth, left, br)); continue
            if n in ('FIGHT', 'SHOP') or not br and (
                    n in ('PRINT_STRING', 'PRINT_NEWLINE', 'PRINT_NUMBER', 'MENU') or 'ASK_YES_NO' in txt):
                return None, forks, reads
            if n == 'EXIT_GPL':
                continue
            if n in ('LOCAL_RET', 'END_FUNCTION'):
                if depth == 0 and left:                    # back into the dialog's caller
                    rc, ra = stack[left - 1]
                    work.append((rc, ra, 0, left - 1, br))
                continue
            self._reads(ins.args, c, reads)
            if n in self.WRITES and ins.args and isinstance(ins.args[0], tuple) and ins.args[0][0] == 'var':
                written.add(C.var_key(ins.args[0], c))
            if n in ('IF', 'WHILE', 'IFCOMPARE'):
                t = ch.false_target(ins) if n != 'IFCOMPARE' else gplir.addr_of(ins.args[1])
                work += [(c, nxt, depth, left, True), (c, t, depth, left, True)]
                continue
            if n in ('ELSE', 'WEND', 'JUMP'):
                work.append((c, gplir.addr_of(ins.args[0]), depth, left, br)); continue
            if n == 'ORELSE':
                work += [(c, nxt, depth, left, True), (c, gplir.addr_of(ins.args[0]), depth, left, True)]; continue
            if n in ('CALL_LOCAL', 'CALL_GLOBAL'):
                tc = c if n == 'CALL_LOCAL' else C.static(ins.args[1], {}, c)
                if not isinstance(tc, int) or depth > 8:
                    return None, forks, reads
                work += [(tc, gplir.addr_of(ins.args[0]) if n == 'CALL_LOCAL' else C.call_entry(tc, gplir.addr_of(ins.args[0])),
                          depth + 1, left, br), (c, nxt, depth, left, br)]
                continue
            work.append((c, nxt, depth, left, br))
        return written, forks, reads

    def in_reply(self):
        """Does run() build a player reply's transitions (not a state reached from one)?"""
        return self.reply_depth == self.depth

    def reply_run(self, *args):
        """run() for a player reply: a random fork there cannot carry a cut sentence (see _run's IF)."""
        saved = self.reply_depth, self.reply_nest, self.frames
        self.reply_depth, self.reply_nest, self.frames = self.depth, self.nest, []
        try:
            return self.run(*args)
        finally:
            self.reply_depth, self.reply_nest, self.frames = saved

    @staticmethod
    def continue_trans(alts, last_wins=False):
        """The exits of a page that passes by itself. `alts` come from run(), where the earlier of two that hold wins;
        last_wins: they already stand in GemRB's order (roll_page: _said puts `her wrist` behind `his`)."""
        alts = [a for a in alts if a.cond != ('const', False)]
        if not last_wins and rolls_shadowed(alts):
            alts.reverse()
        alts.sort(key=lambda a: a.cond != ('const', True))      # unconditional first (lowest priority)
        return [{'text': a.label, 'cond': a.cond, 'actions': a.actions, 'next': a.target} for a in alts]

    # ---------------------------------------------------------------- entry
    def fresh_locals(self, chunk):
        """GPL locals (lflag/lnum/lbignum) are per-call stack state, not save state: a talk handler starts
        with them at 0. They are GLOBALs here (core.var_name), so a handler run before (another object
        sharing the chunk, e.g. tied prisoner 318 -> freed 319) would leave stale values. Returns the static
        environment (all the chunk's locals 0) and the actions that reset them at runtime.
        The chunks the handler calls (CALL_GLOBAL, transitively) start a new GPL call too, so their locals
        start at 0 as well (task ds2-talk-locals-persist: Alhena's G0560001 runs GPL 54's menu, whose exit
        flag L054F10 = 1 from the first Goodbye ended every later talk at s0)."""
        keys, chunks = set(), called_chunks(self.chunk, chunk)
        for c, ins_list in chunks.items():
            for ins in ins_list:
                self._reads(ins.args, c, keys)
        keys = sorted(k for k in keys if len(k) == 3 and k[0] in ('lflag', 'lnum', 'lbignum') and k[2] in chunks)
        return {k: 0 for k in keys}, [f'SetGlobal("{C.var_name(*k)}","GLOBAL",0)' for k in keys]

    def keep_read_resets(self, chunk, resets):
        """Drop the entry resets (fresh_locals) of locals nothing reads at runtime: no trigger of this dialog
        and no script it calls. The resets lead the actions of the root states' transitions."""
        names = {_SETGLOBAL.match(a).group(1) for a in resets}
        used = set(re.findall(r'"(L\d{3}[FNB]\d\d)"', repr([self.roots] + [
            [t['cond'] for t in s['trans']] for s in self.states]))) & names
        used |= {m for s in self.states for t in s['trans'] for a in t['actions'] if arithmetic_target(a)
                 for m in re.findall(r'"(\w+)"', a)[1:]} & names          # AddGlobals(v, local)
        used |= (self.num_vars | {C.var_name(*k) for k in self.script_reads if len(k) == 3}) & names
        used |= {v for s in self.states for t in s['trans'] for a in t['actions'] for v in _COPIED.findall(a)} & names
        # a sum the dialog adds to and pays: one skull paid the last talk's sale too (GPL 150@0x18a2, `lbignum[0] += 1000`)
        acts = '\n'.join(a for s in self.states for t in s['trans'] for a in t['actions'] if 'Global("L' in a)
        if C.GAME == 'ds2':                      # (DS1's one such local, GPL 65's, is set to 0 before each use)
            used |= {v for v in names if f'GivePartyGoldGlobal("{v}"' in acts and f'IncrementGlobal("{v}"' in acts}
        used |= R.read_names(a for s in self.states for t in s['trans'] for a in t['actions']) & names
        keep = [a for a in resets if _SETGLOBAL.match(a).group(1) in used]
        for s in self.states:
            for t in s['trans']:
                if t['actions'][:len(resets)] == resets:
                    t['actions'] = keep + t['actions'][len(resets):]

    def drop_dead_copies(self):
        """Drop the copies into locals (core.copy_set) that nothing reads at runtime, as keep_read_resets does for
        resets: the tests mostly read the copied variable itself (DS2 GPL 156 wrote `lnum[1] = gnum[88]` 4784 times)."""
        acts = [t['actions'] for s in self.states for t in s['trans']]
        read = set(re.findall(r'"(\w+)"', repr([self.roots] + [[t['cond'] for t in s['trans']] for s in self.states])))
        read |= {m for x in acts for a in x if not a.startswith('SetGlobal(')
                 for m in re.findall(r'"(\w+)"', a)[1 if a.startswith('AddGlobals(') else 0:]}
        read |= self.num_vars | {C.var_name(*k) for k in self.script_reads if len(k) == 3}
        read |= R.read_names(a for x in acts for a in x)
        for x in acts:
            i = 0
            while i + 1 < len(x):
                m = re.match(r'AddGlobals\("(L\w+)"', x[i + 1])
                if m and m[1] not in read and re.match(rf'SetGlobal\("{m[1]}","GLOBAL",-?\d+\)$', x[i]):
                    del x[i:i + 2]
                    if x[i:i + 2] == [y for y in x[i:i + 2] if '"DSRND"' in y and
                                      y.startswith(('SetGlobalRandom(', f'AddGlobals("{m[1]}",'))]:
                        del x[i:i + 2]            # `v = u + RAND(m)`: its roll
                else:
                    i += 1

    def early_writes(self):
        """No page may test (or print) a variable before the write in the transition into it has run (counts_first): DS1
        GPL 93's menu offers a reply once two questions are asked, and offered it a page late; GPL 8's wardrobe asked
        what was found before it was rolled, so it always held the butterfly (late_writes). What cannot run early gets
        a page in between (separate_arithmetic_reads)."""
        reads = {}
        for state in self.states:
            for t in state['trans']:
                dst, acts = t['next'], t['actions']
                if not isinstance(dst, int) or not acts or immediate(acts):
                    continue
                if dst not in reads:
                    reads[dst] = self.reads_of(dst)
                text, names, shown = reads[dst]
                # a sum the page tests gets the page in between anyway: it waits for the rest too (Notaku's sold items)
                late = () if arithmetic_writes(acts) & names else late_writes(acts, text, shown)
                acts = counts_first(acts, names | shown, late)
                if acts is not None:
                    t['actions'] = acts

    def reads_of(self, dst):
        """(the conditions of state `dst` as text, the variables they name, the variables it prints)"""
        s = self.states[dst]
        text = ' '.join(C.formula_text(u['cond']) for u in s['trans'])
        return text, _names(text), {v for v in self.num_vars if f'<{v}>' in s['text']}

    def separate_arithmetic_reads(self):
        """A runtime sum cannot be carried through widening as a known value.
        Give the queued actions a choice boundary before a dependent menu (Notaku,
        GPL 159), and before one that asks if an item they take is left (late_takes). Share the continue state across
        edges entering the same menu."""
        self.early_writes()
        bridges = {}
        reads = {}
        for state in self.states[:]:
            for t in state['trans']:
                dst = t['next']
                if not isinstance(dst, int):
                    continue
                acts = t['actions']
                if BREAK in acts:                               # what is before it runs before the menu is tested
                    acts = acts[acts.index(BREAK) + 1:]
                elif immediate(acts):
                    continue
                targets = arithmetic_writes(acts) | {m[1] for a in acts if (m := _INCREMENT.fullmatch(a))}
                if not targets and not any(_WRITES.match(a) or _TAKES.search(a) for a in acts):
                    continue
                if dst not in reads:
                    reads[dst] = self.reads_of(dst)
                text, names, shown = reads[dst]
                if targets.isdisjoint(names) and not late_writes(t['actions'], text, shown) and not late_takes(acts, text):
                    continue
                if dst not in bridges:
                    idx = self.new_state(('arithmetic', 0, dst, ()), HELPER)
                    self.states[idx]['trans'] = self.continue_trans([Alt(('const', True), [], dst)])
                    bridges[dst] = idx
                t['next'] = bridges[dst]

    def blank_pages(self):
        """A page of blank lines only (GPL 187@0x0787, two PRINT_NEWLINEs before a COMPARE) passes by itself, as in DS, where
        no page breaks there; one with replies stays, with "..."."""
        for s in self.states:
            if s['text'] == BLANK:
                s['text'] = '...' if any(t['text'] is not None for t in s['trans']) else HELPER

    @staticmethod
    def tests_what_it_writes(acts, state):
        """Do the transitions of `state` test a variable that `acts` compute? The first page of a dialog has no transition
        into it, so what comes before it is put on its own transitions, whose tests run first (Dariya, DS2 GPL 33:
        gnum[14] was tested before it was taken out of gnum[40], so she always met the party as strangers)."""
        writes = arithmetic_writes(acts) | {m[1] for a in acts if (m := _INCREMENT.fullmatch(a))}
        return bool(writes) and not writes.isdisjoint(_QUOTED.findall(
            ' '.join(C.formula_text(t['cond']) for t in state['trans'])))

    def silent_page(self, alt, n):
        """A talk's or a click's path that ends without text but does something (`alt`; its first `n` actions are
        resets): a dialog can't start without a page, so it gets a helper page, which passes by itself. Else the click
        did nothing: looking at the rock 6541 wakes the Earth Drake without a word (DS2 GPL 16@0x02b7). Talks: task
        dialog-silent-root-actions."""
        if alt.target != END or alt.cond == ('const', False) or \
                all(_NO_EFFECT.match(a) for a in _split_pic(alt.actions)[0][n:]):
            return alt
        key = ('silent', 0, tuple(alt.actions), ())
        if key not in self.memo:
            self.states[self.new_state(key, HELPER)]['trans'] = self.continue_trans(
                [Alt(('const', True), list(alt.actions), END)])
        return Alt(alt.cond, [], self.memo[key])

    def build(self, chunk, addr, stack=(), fresh=False, seed=None):
        """stack: GPL calls the entry point is inside [(chunk, return address)], for dialogs started from
        the middle of a script (the text returns into the caller). fresh: a talk handler (a new GPL call):
        its chunk's locals start at 0 (fresh_locals). seed: static values the starting script set."""
        env, resets = self.fresh_locals(chunk) if fresh and not stack else ({}, [])
        if C.GAME == 'ds2' and chunk == patrol.TALK_131:
            # its gnum[31] / gnum[12] in the ATTACK handler it calls (core.static); widen keeps `_owner...` keys
            env = {**env, '_owner_group': tuple(patrol.group_ids(C.GAME, ('GPL ', patrol.ATTACKED), 131).items())}
        if fresh and (self.cells or (C.GAME, chunk, addr) == ('ds2', 209, 1)):
            # The guard's collapsed talk still needs the event cell for runtime.test at 018c.
            # a talk handler starts like any handler: gname[1]/[2] hold the talker's cell (bafbuild.build_units;
            # gap-cond-event-cell-dialogs). The party moves as one: Player1 stands in.
            env['getxy'] = env['_reg_getxy'] = 'Player1'
        if fresh:
            env['_actor'] = 'pc'                           # gname[6] is the party member who talks (core.actor_formula)
            if self.ctx.clicks.get(self.name) and C.reads_reg_from(
                    self.ctx, chunk, addr, 'actor_read', hit=C.reads_actor):
                # a creature's LOOK or USE handler: gname[6] is who looked or used, as in the scripts of these
                # (bafbuild.build_units), never the creature. In a talk it stays the speaker
                C.set_register(env, 6, 'Player1')
        env.update(seed or {})
        self.entry = (chunk, addr) if fresh and not stack and not seed else None
        self.max_trans = CHUNK_MAX_TRANS.get(chunk, MAX_TRANS)
        if C.GAME == 'ds2':
            self.max_actions = CHUNK_MAX_ACTIONS.get(chunk, MAX_ACTIONS)
            if self.name == 'S02765C8':
                # Ptar's field 25 branches push this caller past 600k. The next try
                # assumes the tests of GF095 and GN003 at 46@0181 and @01e0.
                self.max_actions = 1000000
        if self.drop_dead:
            env = self.live_registers(chunk, addr, tuple(stack), env)
        C.DIALOG_CELLS = self.cells                        # cell tests -> DSC* globals (core._pos_cmp)
        C.REGION_IN_DIALOGS = (C.GAME, self.name) not in C.NO_REGION_TESTS
        C.DIALOG_DOOR = self.ctx.door                      # door state tests (core.bitsnoop_formula)
        C.DIALOG_ACTOR = self.ctx.placed_actor             # core.dialog_door
        C.DIALOG_ENTRY = (chunk, addr) if fresh and not stack else None
        try:
            alts = self.run(chunk, addr, tuple(stack), env, list(resets))
        finally:
            C.DIALOG_CELLS = None
            C.DIALOG_DOOR = C.DIALOG_ACTOR = C.DIALOG_ENTRY = None
        if not any(isinstance(a.target, int) for a in alts):
            return False                                   # no text at all: belongs in BCS
        if fresh:
            alts = [self.silent_page(a, len(resets)) for a in alts]
        # group alternatives by (target, pre-actions); OR their conditions; clone states that need pre-actions
        self.exits = [a.cond for a in alts if a.target == END and a.cond != ('const', False)]
        groups, root_pic_groups = {}, {}
        for a in alts:
            if a.cond == ('const', False) or a.target == END:
                continue
            acts, pic = _split_pic(a.actions)
            if pic:
                root_pic_groups.setdefault((a.target, tuple(acts), pic), []).append(a.cond)
            k = (a.target, tuple(acts))
            groups.setdefault(k, []).append(a.cond)
        for (_, _, pic), cs in root_pic_groups.items():
            self.root_pic_conds.append((pic, C.simplify(('or', cs)) if len(cs) > 1 else cs[0]))
        for (tgt, acts), cs in groups.items():
            cond = C.simplify(('or', cs)) if len(cs) > 1 else cs[0]
            if acts:                                       # actions before the first line: clone, push onto exits
                src = self.states[tgt]
                if self.tests_what_it_writes(acts, src):   # its replies ask for the sums: a page before it does them
                    clone = {'text': HELPER, 'trans': self.continue_trans([Alt(('const', True), list(acts), tgt)])}
                else:
                    clone = {'text': src['text'],
                             'trans': [dict(t, actions=list(acts) + t['actions']) for t in src['trans']]}
                self.states.append(clone)
                tgt = len(self.states) - 1
            self.roots.append((cond, tgt))
        # conditional roots first, unconditional (default) last
        self.roots.sort(key=lambda r: r[0] == ('const', True))
        if self.num_vars:
            need = [[v for v in sorted(self.num_vars) if f'<{v}>' in s['text']] for s in self.states]
            for s in self.states:
                trans = []
                for t in s['trans']:
                    dst = t['next']
                    if isinstance(dst, int) and need[dst]:
                        for v in need[dst]:
                            if v in self.num_calls:
                                call, reads, *site = self.num_calls[v]
                                acts = R.before_page(t['actions'], call, reads)
                                if acts is None:
                                    self.note(*site, 'number the game computes after an action that waits')
                                else:
                                    t['actions'] = acts
                            act = f'SetTokenGlobal("{v}","GLOBAL","{v}")'
                            if act not in t['actions']:
                                t['actions'].append(act)
                        split = [v for v in need[dst] if self.value_cases.get(v)]
                        copies = self.split_value_cases(t, split[0]) if len(split) == 1 else None
                        if split and copies is None:
                            for v in split:
                                self.note(*self.value_cases[v][2:], 'assignment not expressible')
                        if copies:
                            trans.extend(copies); continue
                    trans.append(t)
                s['trans'] = trans
            for v in sorted({v for _, dst in self.roots for v in need[dst] if v in self.num_calls}):
                self.note(*self.num_calls[v][2:], 'number the game computes, on the first page')
        self.party_name_tokens()
        if resets:
            self.drop_dead_copies()
            self.keep_read_resets(chunk, resets)
        stores.limit_hours(self)
        stores.scribe_replies(self)                        # Algernon's identify reply (task identify-algernon-scribe)
        self.separate_arithmetic_reads()
        self.blank_pages()
        return True
