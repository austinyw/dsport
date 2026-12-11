"""Label harness crashes that fall beside a machine-wide low-memory event (harness-crash-low-memory-label).

A scenario that ends `no done event (crash? exit code 3221226505)` with no FATAL line most likely died of commit
exhaustion (pitfalls.md): Windows logs System event 2004 from Microsoft-Windows-Resource-Exhaustion-Detector
("low virtual memory condition") within seconds of it. harness.py appends note() to such a run's `end:`;
receipt.py carries it into work/flaky.log as `low-commit`, and `receipt.py --flaky` leaves those lines out.

    python tools/lowmem.py              print the 2004 events of the last 10 minutes
    python tools/lowmem.py --selftest   parse and flaky.log checks (no event log needed)
"""
import datetime
import os
import re
import subprocess
import sys

PROVIDER = 'Microsoft-Windows-Resource-Exhaustion-Detector'
WINDOW_MS = 120000   # the run just ended; the event falls within seconds of the crash
TAG = 'low commit'
RE_TIME = re.compile(r"<EventID[^>]*>2004</EventID>.*?SystemTime=['\"]([0-9T:.\-]+)Z?['\"]", re.S)


def parse(xml):
    """Local datetimes of the 2004 events in wevtutil /f:xml output, newest first as wevtutil /rd:true gives."""
    out = []
    for m in RE_TIME.finditer(xml):
        s = m.group(1)[:26]   # 7 fraction digits: datetime takes 6
        try:
            t = datetime.datetime.strptime(s, '%Y-%m-%dT%H:%M:%S.%f' if '.' in s else '%Y-%m-%dT%H:%M:%S')
        except ValueError:
            continue
        out.append(t.replace(tzinfo=datetime.timezone.utc).astimezone().replace(tzinfo=None))
    return out


def query(window_ms=WINDOW_MS):
    """wevtutil XML of the System log's 2004 events of the last `window_ms`; '' when it cannot run."""
    q = (f"*[System[Provider[@Name='{PROVIDER}'] and (EventID=2004) "
         f"and TimeCreated[timediff(@SystemTime) <= {int(window_ms)}]]]")
    try:
        r = subprocess.run(['wevtutil', 'qe', 'System', f'/q:{q}', '/f:xml', '/rd:true', '/c:5'],
                           capture_output=True, text=True, timeout=20, errors='replace')
    except (OSError, subprocess.SubprocessError):
        return ''
    return r.stdout if r.returncode == 0 else ''


def note(xml=None):
    """'; low commit (event 2004 at HH:MM:SS)' for the newest recent event 2004, else ''."""
    times = parse(query() if xml is None else xml)
    return f'; {TAG} (event 2004 at {times[0]:%H:%M:%S})' if times else ''


def flaky_tag(end):
    """The flaky.log fields for a first run's `end:` text: 'exit=N', 'low-commit', both or ''."""
    bits = []
    m = re.search(r'exit code (-?\d+)', end or '')
    if m:
        bits.append(f'exit={m.group(1)}')
    if TAG in (end or ''):
        bits.append('low-commit')
    return ' '.join(bits)


def selftest():
    import json
    import tempfile
    import receipt
    fails = []

    def expect(name, got, want):
        if got != want:
            fails.append(f'{name}: got {got!r}, want {want!r}')

    ev = ("<Event xmlns='http://schemas.microsoft.com/win/2004/08/events/event'><System>"
          f"<Provider Name='{PROVIDER}'/>"
          "<EventID>2004</EventID><Version>0</Version><Level>2</Level>"
          "<TimeCreated SystemTime='{t}'/></System></Event>")
    utc = datetime.datetime(2026, 12, 11, 8, 49, 57, tzinfo=datetime.timezone.utc)
    local = utc.astimezone().strftime('%H:%M:%S')
    xml = ev.replace('{t}', '2026-12-11T08:49:57.1234567Z') + ev.replace('{t}', '2026-12-11T08:48:00.000000000Z')
    expect('parse two events', len(parse(xml)), 2)
    expect('note uses the newest', note(xml), f'; low commit (event 2004 at {local})')
    expect('no event, no note', note(''), '')
    expect('other event ids ignored', note(xml.replace('>2004<', '>2005<')), '')
    expect('no fraction', parse(ev.replace('{t}', '2026-12-11T08:49:57Z'))[0].strftime('%H:%M:%S'), local)
    end = 'no done event (crash? exit code 3221226505)' + note(xml)
    expect('tag crash + low commit', flaky_tag(end), 'exit=3221226505 low-commit')
    expect('tag plain crash', flaky_tag('no done event (crash? exit code 3)'), 'exit=3')
    expect('tag clean end', flaky_tag('steps done'), '')

    # receipt.log_flaky writes the tag; report_flaky leaves low-commit lines out of the counts
    out = tempfile.mkdtemp(prefix='lowmem-')
    try:
        with open(receipt.receipt_file('ds2', out), 'w', encoding='utf-8') as f:
            json.dump({'flaky': ['sc_a', 'sc_b'], 'flaky_why': {'sc_a': flaky_tag(end)}}, f)
        log = os.path.join(out, 'flaky.log')
        receipt.log_flaky('slug', out, ['ds2'], log)
        lines = open(log, encoding='utf-8').read().splitlines()
        expect('log line with tag', lines[0].split()[2:], ['slug', 'ds2', 'sc_a', 'exit=3221226505', 'low-commit'])
        expect('log line without tag', lines[1].split()[2:], ['slug', 'ds2', 'sc_b'])
        counts = receipt.flaky_counts(log, days=0)
        expect('low-commit flake not counted', counts, ({'sc_b': 1}, {'sc_b': 'ds2'}, 1))
    finally:
        import shutil
        shutil.rmtree(out, ignore_errors=True)
    print('lowmem selftest: ' + ('OK' if not fails else f'{len(fails)} FAILED\n' + '\n'.join(fails)))
    return 1 if fails else 0


if __name__ == '__main__':
    if sys.argv[1:] == ['--selftest']:
        sys.exit(selftest())
    if sys.argv[1:]:
        sys.exit(__doc__)
    for t in parse(query(600000)):
        print(f'event 2004 at {t:%Y-%m-%d %H:%M:%S}')
