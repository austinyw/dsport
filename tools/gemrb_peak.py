"""Sample how many gemrb.exe processes run (harness-instance-cap): checks paths.GEMRB_SLOTS holds.

usage: gemrb_peak.py [seconds=600] [interval=0.5] [--match TEXT]
  Samples the process list until `seconds` pass, then prints the peak count, its time and a histogram.
  --match TEXT: count only instances whose command line contains TEXT (case-insensitive), e.g. a worktree's
  path, so other sessions' games (and runs that do not take slots yet) are left out.
"""
import collections, subprocess, sys, time

PS = ("Get-CimInstance Win32_Process -Filter \"Name='gemrb.exe'\" | "
      "ForEach-Object { $_.CommandLine }")


def count(match=None):
    if not match:
        out = subprocess.run(['tasklist', '/FI', 'IMAGENAME eq gemrb.exe', '/FO', 'CSV', '/NH'],
                             capture_output=True, text=True).stdout
        return sum(1 for l in out.splitlines() if l.lower().startswith('"gemrb.exe"'))
    out = subprocess.run(['powershell', '-NoProfile', '-Command', PS], capture_output=True, text=True).stdout
    return sum(1 for l in out.splitlines() if match.lower() in l.lower())


def main(argv):
    match = None
    if '--match' in argv:
        i = argv.index('--match')
        match = argv[i + 1]
        argv = argv[:i] + argv[i + 2:]
    secs = float(argv[0]) if argv else 600
    step = float(argv[1]) if len(argv) > 1 else 0.5
    t0, peak, at, hist = time.time(), 0, 0.0, collections.Counter()
    while time.time() - t0 < secs:
        n = count(match)
        hist[n] += 1
        if n > peak:
            peak, at = n, time.time() - t0
        time.sleep(step)
    print(f'peak {peak} gemrb.exe at {at:.0f} s; samples by count: '
          + ', '.join(f'{k}:{v}' for k, v in sorted(hist.items())), flush=True)


if __name__ == '__main__':
    main(sys.argv[1:])
