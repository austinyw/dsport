"""Turn a recorded harness run into a draft scenario (tests/scenarios/<name>.json).

usage: play2scenario.py <run folder | run .zip> [name] [--force] [--stdout]

The run is one that recorded its play: a manual run (harness.py --manual) or a scripted one with --record /
"record": true (see .okf/testing/play-test-harness.md, "Recording manual play"). Its folder (an archive in
build/harness/runs/, or a .zip of one) holds scenario.json, events.jsonl and run.log.

The draft keeps the run's "start" and, in the order the log shows them:
  - each dialog the party went through -> a "talk" step (the speaker from a recorded talk event or a
    dialog_open the player ordered, else the actor of the area that has this dialog, from the ARE actor
    entries / the CRE) or a "dialog" step (waits for a dialog a script starts) for a dialog_open nobody
    ordered (a script started it) or when no speaker is found; then a "say" per reply taken (the reply's text when
    it names one reply alone, else its transition index) and a "continue" per reply-less page after the last
    reply (a "say" passes the earlier ones itself);
  - an actor created during the run -> an "until Exists()" step where it appeared (later steps may need it);
  - area travel -> a note (travel is not replayed);
and at the end the expects: the final value of every variable a taken transition sets (SetGlobal /
IncrementGlobal in its actions; LOCALS are skipped, GemRB does not log their owner) and the actors created or
removed for good. Default name: <run's scenario>_play. Notes on what the tool could not decide go to the
scenario's "draft" list; trim the draft and run it (harness.py <name>) before it joins --all.
"""
import io
import json
import os
import re
import sys
import zipfile

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import harness as H
from plain import dsrc

SETS = re.compile(r'\b(?:SetGlobal|IncrementGlobal|SetGlobalTimer)\w*\(\s*"([^"]+)"\s*,\s*"([^"]+)"', re.I)


def read_run(path):
    """(scenario dict, events list, run.log text) from a run folder or a .zip of one."""
    if os.path.isdir(path):
        def rd(n):
            p = os.path.join(path, n)
            return open(p, encoding='utf-8', errors='replace').read() if os.path.exists(p) else ''
    else:
        z = zipfile.ZipFile(path)
        names = {os.path.basename(n): n for n in z.namelist()}

        def rd(n):
            return z.read(names[n]).decode('utf-8', 'replace') if n in names else ''
    sc = json.loads(rd('scenario.json') or '{}')
    events = [json.loads(ln) for ln in io.StringIO(rd('events.jsonl')) if ln.strip()]
    return sc, events, rd('run.log')


def area_speakers(area, dlg):
    """DS<oid> names of the actors whose dialog is `dlg`: the area's ARE entries first, then any CRE."""
    import glob
    import struct
    out = []
    for a in glob.glob(os.path.join(H.GAME, 'override', '*.[Aa][Rr][Ee]')):
        if area and os.path.basename(a).upper() != area.upper() + '.ARE':
            continue
        d = open(a, 'rb').read()
        off, = struct.unpack_from('<I', d, 0x54)
        n, = struct.unpack_from('<H', d, 0x58)
        for i in range(n):
            e = d[off + i * 0x110:off + (i + 1) * 0x110]
            cre = e[0x80:0x88].split(b'\0')[0].decode('ascii', 'replace').upper()
            m = re.fullmatch(r'D1C(\d+)', cre)
            if m and e[0x48:0x50].split(b'\0')[0].decode('ascii', 'replace').upper() == dlg:
                out.append(f'DS{int(m.group(1))}')
    if not out:
        for p in glob.glob(os.path.join(H.GAME, 'override', 'D1C*.[Cc][Rr][Ee]')):
            m = re.fullmatch(r'D1C(\d+)\.CRE', os.path.basename(p).upper())
            if m and open(p, 'rb').read()[0x2CC:0x2D4].split(b'\0')[0].decode('ascii', 'replace').upper() == dlg:
                out.append(f'DS{int(m.group(1))}')
    return sorted(set(out), key=lambda s: int(s[2:]))


RE_REACH = re.compile(r'Range\(\s*LastTalkedToBy\b', re.I)


def reach_guarded(states):
    """A root state of the dialog tests how far the talker stands (Range(LastTalkedToBy,...))."""
    return any(RE_REACH.search(ln) for s in states if s['trigger'] for ln in s['trigger'])


def talker_tested(states):
    """Some trigger of the dialog reads the talker (LastTalkedToBy)."""
    return any('lasttalkedtoby' in ln.lower() for s in states
               for ln in (s['trigger'] or []) + [x for t in s['trans'] for x in t['trigger']])


def convert(sc, events, log_txt, src=H.SRC):
    """-> (steps, expects, notes) for the draft, from the recorded run."""
    by_n = {e['n']: e for e in events if 'n' in e}
    dlgs, tra = {}, []
    steps, notes, sets = [], [], {}   # sets: (scope, name) the taken transitions set -> True
    final = {}                        # (scope, name) -> last logged value
    known = {('GLOBAL', k.upper()): v for e in events if e['ev'] == 'ready' for k, v in (e.get('vars') or {}).items()}
    first = {}                        # (scope, name) -> its value before the run's first write (None: unknown)
    actors = {}                       # DS<oid> -> 'created' / 'removed' (net)
    area = [(sc.get('start') or {}).get('area')]
    talk_who = [None]                 # the last talk event, for the dialog it opens
    sess = {'dlg': None, 'next': None, 'trans': []}
    started = False

    def states_of(dlg):
        if dlg not in dlgs:
            p = os.path.join(src, 'dlg', dlg + '.d')
            dlgs[dlg] = dsrc.parse_d(open(p, encoding='utf-8').read(), p)[1] if os.path.exists(p) else None
            if not tra:
                tra.append(dsrc.TraTable.read(os.path.join(src, 'text', 'strings.tra')))
        return dlgs[dlg]

    def close():
        """Steps for the dialog session just ended."""
        if not sess['trans']:
            return
        last_reply = max((i for i, (s, ti) in enumerate(sess['trans']) if s['trans'][ti]['reply'] is not None),
                         default=-1)
        for i, (s, ti) in enumerate(sess['trans']):
            t = s['trans'][ti]
            if t['reply'] is not None:
                txt = H.text_of(t['reply'], tra[0]).strip()
                others = [H.text_of(x['reply'], tra[0]) for j, x in enumerate(s['trans'])
                          if j != ti and x['reply'] is not None]
                unique = txt and '<' not in txt and not any(txt.lower() in o.lower() for o in others)
                steps.append({'say': txt if unique else ti} | ({} if unique else {'label': H.short(txt, 60)}))
            elif i > last_reply:
                steps.append({'continue': True})
        sess['trans'] = []

    def transition(dlg, v):
        states = states_of(dlg)
        if states is None:
            return False
        si, ti = divmod(v - 1, 1000)
        if v <= 0 or si >= len(states) or ti >= len(states[si]['trans']):
            notes.append(f'dialog {dlg}: no state {si} transition {ti} in the source (stale build?)')
            return True
        s = states[si]
        t = s['trans'][ti]
        if sess['next'] is None or sess['next'][0] != dlg:   # a new dialog, not a jump within one
            close()
            who = talk_who[0]
            known =who and who[0] == 'open' and (H.actor_dialog(who[1], area[0]) or '').upper() == dlg
            if who and who[0] == 'open' and who[2] and not known:
                # the PC's partner did not change since its previous dialog and its dialog is not this one:
                # most likely a container/door/region dialog, which leaves LastTalker stale (DSHarness)
                notes.append(f'dialog {dlg}: the recorded partner {who[1]} is the one of the dialog before '
                             '(a container/door/region dialog does not update it): ignored')
                who = None
            if who == 'click':   # the click step just emitted opened it: follow it
                steps.append({'dialog': dlg})
            elif who and who[0] == 'open' and who[3] is False:   # no PC had an order queued: a script's
                steps.append({'dialog': dlg})                    # StartDialog (DSHarness.PollOrders)
            elif who and who[0] == 'open':   # a recorded dialog_open: the actor the dialog was with
                # an actor made in play (SetDialog) may have a dialog its ARE/CRE entry does not name:
                # tell the talk step which dialog to follow
                steps.append({'talk': who[1]} | ({} if known else {'dlg': dlg}))
                # a talk opens the same dialog as the player's click, but where Player1 stands (a click walks
                # the PC into talk range first) and as Player1 (play-test-harness.md, "Talk vs click")
                if who[3] and reach_guarded(states):
                    notes.append(f'dialog {dlg}: a root tests Range(LastTalkedToBy,...) and "talk {who[1]}" starts '
                                 'where Player1 stands: if the replay opens another root, use "click" (the PC '
                                 'walks up first)')
                if who[3] and (who[4] or 1) != 1 and talker_tested(states):
                    notes.append(f'dialog {dlg}: player {who[4]} started it, but the talk step speaks as Player1 '
                                 'and the dialog tests LastTalkedToBy')
                if who[3] is None:   # recorded before dialog_open carried "ordered"
                    notes.append(f'dialog {dlg}: "talk {who[1]}" assumes the player started it; '
                                 f'use {{"dialog": "{dlg}"}} if a script did, or "click" for a click')
            elif who and who[1] == dlg:   # the talk event's dialog
                steps.append({'talk': who[0]})
            else:
                cand = [a for a in area_speakers(area[0], dlg) if actors.get(a) != 'removed']
                if cand:
                    steps.append({'talk': cand[0]})
                    if len(cand) > 1:
                        notes.append(f'dialog {dlg}: speaker guessed {cand[0]} of {", ".join(cand)}')
                    notes.append(f'dialog {dlg}: "talk {cand[0]}" assumes the player started it; '
                                 f'use {{"dialog": "{dlg}"}} if a script did, or "click" for a click')
                else:
                    steps.append({'dialog': dlg})
                    made = [a for a, ch in actors.items() if ch == 'created']
                    notes.append(f'dialog {dlg}: no actor of {area[0]} has it; the "dialog" step waits for a script '
                                 'to start it. If the player did, use "talk"/"click" on the speaker'
                                 + (f' (created in this run: {", ".join(made)})' if made else ''))
            talk_who[0] = None
        sess['trans'].append((s, ti))
        for ln in t['actions']:
            for name, scope in SETS.findall(ln):
                if scope.upper() != 'LOCALS':
                    sets[(scope.upper(), name.upper())] = True
        sess['next'] = None if t['next'] is None else ((t['dlg'] or dlg).upper(), t['next'])
        sess['dlg'] = dlg
        if t['next'] is None:
            close()
        return True

    for ln in H.ANSI.sub('', log_txt).splitlines():
        m = H.RE_MARK.search(ln)
        if m:
            e = by_n.get(int(m.group(1)))
            if not e:
                continue
            k = e['ev']
            if k == 'ready':
                started = True
                area[0] = e.get('area') or area[0]
            elif k == 'talk':
                close()
                sess['next'] = None
                talk_who[0] = (e['who'], (e.get('dlg') or H.actor_dialog(e['who'], area[0]) or '').upper())
            elif k == 'dialog_open' and started and talk_who[0] is None and e.get('who'):
                # a dialog the player (or a script) opened with no scripted talk/click before it
                close()
                sess['next'] = None
                talk_who[0] = ('open', e['who'], bool(e.get('same')), e.get('ordered'), e.get('pc'))
            elif k == 'click' and started:   # a scripted click (manual clicks are not recorded)
                close()
                sess['next'] = None
                at = e.get('at')
                if isinstance(at, str):
                    steps.append({'click': at})
                    talk_who[0] = 'click'
                else:
                    notes.append(f'a click at {at} is not replayed: add a "click" step for it')
            elif k == 'area':
                area[0] = e['area']
            elif k == 'actor' and started:
                prev = actors.get(e['who'])
                if e['change'] == 'created':
                    actors[e['who']] = None if prev == 'removed' else 'created'
                    steps.append({'until': f'Exists("{e["who"]}")', 'timeout': 5000})
                else:
                    actors[e['who']] = None if prev == 'created' else 'removed'
            continue
        m = H.RE_SETVAR.search(ln)
        if m:
            ctx, name = H.split_var(m.group(1))
            v = int(m.group(2))
            if name.startswith('dsh') or ctx == 'locals':
                continue
            if started and ctx == 'global' and name.startswith('dt') and transition(name[2:].upper(), v):
                continue
            if started:
                key = (ctx.upper(), name.upper())
                first.setdefault(key, known.get(key))
                final[key] = v
            known[(ctx.upper(), name.upper())] = v
            continue
        m = H.RE_CHECKVAR.search(ln)
        if m:   # a read shows the current value
            ctx, name = H.split_var(m.group(1))
            known[(ctx.upper(), name.upper())] = int(m.group(2))
            continue
        m = H.RE_TRAVEL.search(ln)
        if m and started:
            note = f'travel to {m.group(2).upper()} [{m.group(3)}.{m.group(4)}] is not replayed: add a step for it'
            if note not in notes:
                notes.append(note)
    close()
    if not started:
        notes.append('no ready event in the log: nothing recorded')
    expects = []
    same = []
    for scope, name in sets:
        key = (scope, name)
        if key not in final and scope != 'GLOBAL':   # GemRB logs the area resref, the source may say MYAREA
            key = next((k for k in final if k[1] == name and k[0] != 'GLOBAL'), key)
        v = final.get(key)
        if v is None:
            notes.append(f'{name} ({scope}) is set by a dialog taken but no write was logged')
            continue
        if first.get(key) == v:   # set back to the value it had: a reset, not an outcome
            same.append(name)
            continue
        expects.append({'expect': f'Global("{name}","{scope}",{v})', 'label': f'{name} = {v}'})
    expects.sort(key=lambda x: x['expect'])
    if same:
        notes.append('set by the dialogs but ending at their start value (no expect): ' + ', '.join(sorted(same)))
    for who, ch in sorted(actors.items(), key=lambda a: int(a[0][2:]) if a[0][2:].isdigit() else 0):
        if ch:
            expects.append({'expect': ('' if ch == 'created' else '!') + f'Exists("{who}")',
                            'label': f'{who} {ch}'})
    return steps, expects, notes


def main(argv):
    args = [a for a in argv if not a.startswith('--')]
    if not args:
        print(__doc__)
        return 2
    run = args[0]
    sc, events, log_txt = read_run(run)
    if not events:
        print(f'{run}: no events.jsonl')
        return 1
    if not (sc.get('manual') or sc.get('record')):
        print(f'warning: {run} is a scripted run without "record": its log has no variable writes or '
              'dialog trace; the draft will be thin')
    name = args[1] if len(args) > 1 else (sc.get('name') or 'play') + '_play'
    steps, expects, notes = convert(sc, events, log_txt)
    out = {'name': name,
           'about': f'DRAFT from the recorded run {os.path.basename(os.path.normpath(run))}: trim it, give it '
                    'labels, run it (harness.py ' + name + ') before it joins --all.',
           'start': sc.get('start') or {},
           'timeout': sc.get('timeout', 60),
           'draft': notes,
           'steps': steps + expects}
    if not notes:
        del out['draft']
    text = json.dumps(out, indent=2, ensure_ascii=False) + '\n'
    if '--stdout' in argv:
        print(text, end='')
        return 0
    dst = os.path.join(H.DSPORT, 'tests', 'scenarios', name + '.json')
    if os.path.exists(dst) and '--force' not in argv:
        print(f'{dst} exists (--force to overwrite)')
        return 1
    open(dst, 'w', encoding='utf-8').write(text)
    print(f'wrote {dst}: {len(steps)} steps, {len(expects)} expects, {len(notes)} notes')
    for n in notes:
        print('  note: ' + n)
    return 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
