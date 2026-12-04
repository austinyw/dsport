"""Name-wide actions on objects placed more than once.

DS addresses objects by name: an action on name(-248) acts on every object called 248 (eight cultists
in region 02). The port gives each placement in an area its own script name (actors.instance_name:
DS248, DS248_2, ...; ARE flag AF_NAME_OVERRIDE), and this pass, run on the Stage A sources before they
are compiled, repeats every action whose first argument is "DS<oid>" once per instance. Copies that
name an instance an area does not have do nothing there.

Only action lines are touched (BAF: between RESPONSE and END; dialogs: inside DO ~...~). Triggers on
an object keep the first instance.

A ChangeEnemyAlly that repeats the last one on its object in the same action list, with only comments,
SetGlobal and ChangeEnemyAlly on other objects between (all instant, none changes that object's EA), is
dropped with its copies: the translator unrolls DS loops that set the same allegiance again (DS2 creature
scripts DS433/434/465/467: ~69,000 such lines, ~250,000 copies). A per-placement script cannot replace the
copies: GemRB hibernates actors out of sight with no actions, so their scripts would not run (the
hostile_turn scenario's far guards stay neutral), and it has no action that reaches every actor of a name.
"""
import glob, os, re

FIRST_ARG = re.compile(r'^(\s*\w+\()"DS(\d+)"(.*)$')
ALLEGIANCE = re.compile(r'^ChangeEnemyAlly\("(DS\d+)",\d+\)$')
KEEPS_EA = re.compile(r'^(//|SetGlobal\()')        # lines between two ChangeEnemyAlly that change no EA
ALLEGIANCE = re.compile(r'^ChangeEnemyAlly\("(DS\d+)",\d+\)$')
KEEPS_EA = re.compile(r'^(//|SetGlobal\()')        # lines between two ChangeEnemyAlly that change no EA


def expand_line(line, counts):
    m = FIRST_ARG.match(line)
    if not m or int(m.group(2)) not in counts:
        return [line]
    oid = int(m.group(2))
    return [line] + [f'{m.group(1)}"DS{oid}_{k}"{m.group(3)}' for k in range(2, counts[oid] + 1)]


def repeated_allegiance(s, last):
    """True when action `s` (stripped) repeats the ChangeEnemyAlly `last` holds for its object; updates
    `last` ({script name: its last ChangeEnemyAlly line}, cleared by any line that may change an EA)."""
    m = ALLEGIANCE.match(s)
    if m:
        if last.get(m.group(1)) == s:
            return True
        last[m.group(1)] = s
    elif not KEEPS_EA.match(s):
        last.clear()
    return False


def expand_text(text, counts, kind):
    out, in_act, last = [], False, {}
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
            elif in_act and s.startswith('~'):
                in_act = False
            elif in_act:
                if not repeated_allegiance(s, last):
                    out.extend(expand_line(line, counts))
                continue
        out.append(line)
    return '\n'.join(out)


def _expand_chunk(args):
    """Top-level worker for expand_sources: rewrite a chunk of .baf or .d files in place."""
    paths, counts, kind = args
    added = 0
    for p in paths:
        with open(p, encoding='utf-8') as f:
            t = f.read()
        n = expand_text(t, counts, kind)
        if n != t:
            added += n.count('\n') - t.count('\n')
            with open(p, 'w', encoding='utf-8', newline='\n') as f:
                f.write(n)
    return added


def expand_sources(src, counts, pool=None):
    """Rewrite <src>/baf/*.baf and <src>/dlg/*.d in place -> number of lines added (less those dropped)."""
    added = 0
    for kind, pat in (('baf', 'baf/*.baf'), ('d', 'dlg/*.d')):
        paths = sorted(glob.glob(os.path.join(src, pat)))
        if pool is None or len(paths) < 16:
            added += _expand_chunk((paths, counts, kind))
        else:
            step = max(1, (len(paths) + 31) // 32)
            chunks = [(paths[i:i + step], counts, kind) for i in range(0, len(paths), step)]
            added += sum(pool.map(_expand_chunk, chunks))
    return added
