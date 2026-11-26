"""Name-wide actions on objects placed more than once.

DS addresses objects by name: an action on name(-248) acts on every object called 248 (eight cultists
in region 02). The port gives each placement in an area its own script name (actors.instance_name:
DS248, DS248_2, ...; ARE flag AF_NAME_OVERRIDE), and this pass, run on the Stage A sources before they
are compiled, repeats every action whose first argument is "DS<oid>" once per instance. Copies that
name an instance an area does not have do nothing there.

Only action lines are touched (BAF: between RESPONSE and END; dialogs: inside DO ~...~). Triggers on
an object keep the first instance.
"""
import glob, os, re

FIRST_ARG = re.compile(r'^(\s*\w+\()"DS(\d+)"(.*)$')


def expand_line(line, counts):
    m = FIRST_ARG.match(line)
    if not m or int(m.group(2)) not in counts:
        return [line]
    oid = int(m.group(2))
    return [line] + [f'{m.group(1)}"DS{oid}_{k}"{m.group(3)}' for k in range(2, counts[oid] + 1)]


def expand_text(text, counts, kind):
    out, in_act = [], False
    for line in text.split('\n'):
        s = line.strip()
        if kind == 'baf':
            if s.startswith('RESPONSE #'):
                in_act = True
            elif s == 'END':
                in_act = False
            elif in_act and not s.startswith('//'):
                out.extend(expand_line(line, counts)); continue
        else:
            if not in_act and 'DO ~' in line and not re.search(r'DO ~.*~', line):
                in_act = True
            elif in_act and s.startswith('~'):
                in_act = False
            elif in_act:
                out.extend(expand_line(line, counts)); continue
        out.append(line)
    return '\n'.join(out)


def expand_sources(src, counts):
    """Rewrite <src>/baf/*.baf and <src>/dlg/*.d in place -> number of lines added."""
    added = 0
    for kind, pat in (('baf', 'baf/*.baf'), ('d', 'dlg/*.d')):
        for p in glob.glob(os.path.join(src, pat)):
            with open(p, encoding='utf-8') as f:
                t = f.read()
            n = expand_text(t, counts, kind)
            if n != t:
                added += n.count('\n') - t.count('\n')
                with open(p, 'w', encoding='utf-8', newline='\n') as f:
                    f.write(n)
    return added
