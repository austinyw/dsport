"""Checks for GemRB upstream PR branches (/reference/gemrb-upstream-mrs.md, "SonarCloud").

  upstream_check.py lint <gemrb worktree> [--base REF]
      Before handing a pr-<slug> branch over: flag added C/C++ lines that SonarCloud's quality gate
      rejects on new code (manual memory management, NULL, constant macros). Diffs the merge base of REF
      (default upstream/master) and HEAD against the working tree, so uncommitted changes count too.
      Also flags a stale base: REF changed files the branch changes after the branch forked (SonarCloud
      then counts their old lines as new code). Exit 1 when something is flagged.
  upstream_check.py sonar <PR number>
      After the PR is open: SonarCloud's quality gate and open issues for gemrb/gemrb#<PR>
      (public API, no login). Exit 1 when the gate fails or issues are open.
  upstream_check.py --selftest
"""
import json, re, subprocess, sys, urllib.request

SONAR = 'https://sonarcloud.io/api'
PROJECT = 'gemrb_gemrb'
CXX = ('.c', '.cc', '.cpp', '.cxx', '.h', '.hh', '.hpp', '.hxx', '.inl')

# (rule, pattern, advice): what SonarCloud flagged on gemrb PRs; extend when it flags something new.
RULES = [
    ('cpp:S1231', re.compile(r'\b(?:std::)?(malloc|calloc|realloc|free)\s*\('),
     'C allocation: use a container, std::make_unique, or an owner that manages the memory'),
    ('cpp:S5025', re.compile(r'(?<![\w.>:])new\s+[A-Za-z_:][\w:<>, ]*\s*[({\[]'),
     'raw new: use std::make_unique / std::make_shared'),
    ('cpp:S5025', re.compile(r'(?<![\w.>:])delete(\s*\[\s*\])?\s+[A-Za-z_(*]'),
     'raw delete: hold the object in a std::unique_ptr'),
    ('cpp:S4962', re.compile(r'\bNULL\b'), 'use nullptr'),
    # an object-like macro with a value (not a function-like macro or an include guard); #2616
    ('cpp:S5028', re.compile(r'^\s*#\s*define\s+\w+\s+\S'),
     'constant macro: use constexpr, or an enum when it joins a group of flags'),
]


def strip_comment(code):
    """The code part of one line: drops // comments and string literals (rough, good enough for a lint)."""
    code = re.sub(r'"(?:\\.|[^"\\])*"', '""', code)
    return code.split('//', 1)[0]


def lint_diff(diff):
    """[(file, line, rule, advice, text)] for added lines of a unified diff (git diff -U0)."""
    hits, path, lineno = [], None, 0
    for raw in diff.splitlines():
        if raw.startswith('+++ '):
            path = raw[6:] if raw.startswith('+++ b/') else None
        elif raw.startswith('@@'):
            m = re.search(r'\+(\d+)', raw)
            lineno = int(m.group(1)) if m else 0
        elif raw.startswith('+') and path and path.lower().endswith(CXX):
            code = strip_comment(raw[1:])
            if not code.lstrip().startswith(('*', '/*')):
                for rule, pat, advice in RULES:
                    if pat.search(code):
                        hits.append((path, lineno, rule, advice, raw[1:].strip()))
            lineno += 1
        elif not raw.startswith('-'):
            lineno += 1 if raw.startswith(' ') else 0
    return hits


def cmd_lint(worktree, base):
    # from the merge base, so upstream commits the branch is not rebased onto yet do not count
    fork = subprocess.run(['git', '-C', worktree, 'merge-base', base, 'HEAD'], capture_output=True, text=True,
                          check=True).stdout.strip()
    diff = subprocess.run(['git', '-C', worktree, 'diff', '-U0', fork], capture_output=True, text=True,
                          encoding='utf-8', errors='replace', check=True).stdout
    hits = lint_diff(diff)
    for path, line, rule, advice, text in hits:
        print(f'{path}:{line}: {rule} {advice}\n    {text}')
    print(f'{len(hits)} finding(s) in lines added since {base}')
    stale = stale_files(worktree, base, fork)
    if stale:
        # SonarCloud then counts the old lines of these files as the PR's new code (#2614, #2616, #2620)
        print(f'stale base: {base} changed {", ".join(stale)} since the branch forked; rebase onto {base} first')
    return 1 if hits or stale else 0


def stale_files(worktree, base, fork):
    """Files the branch changes that `base` also changed after the branch's merge base: rebase first."""
    def names(*rev):
        out = subprocess.run(['git', '-C', worktree, 'diff', '--name-only', *rev], capture_output=True, text=True,
                             check=True).stdout
        return set(out.split())
    return sorted(names(fork, 'HEAD') & names(fork, base))


def get(url):
    with urllib.request.urlopen(url, timeout=30) as r:
        return json.load(r)


def cmd_sonar(pr):
    gate = get(f'{SONAR}/qualitygates/project_status?projectKey={PROJECT}&pullRequest={pr}')['projectStatus']
    print(f'quality gate: {gate["status"]}')
    for c in gate.get('conditions', []):
        if c['status'] != 'OK':
            print(f'  {c["metricKey"]}: {c.get("actualValue")} (needs {c.get("comparator")} {c.get("errorThreshold")})')
    issues = get(f'{SONAR}/issues/search?componentKeys={PROJECT}&pullRequest={pr}&resolved=false&ps=500')
    for i in issues['issues']:
        path = i['component'].split(':', 1)[-1]
        print(f'{path}:{i.get("line", "?")}: {i["rule"]} {i["severity"]}: {i["message"]}')
    hot = get(f'{SONAR}/hotspots/search?projectKey={PROJECT}&pullRequest={pr}&status=TO_REVIEW')
    for h in hot.get('hotspots', []):
        print(f'hotspot {h["component"].split(":", 1)[-1]}:{h.get("line", "?")}: {h["message"]}')
    print(f'{issues["total"]} open issue(s), {len(hot.get("hotspots", []))} hotspot(s) to review')
    print(f'https://sonarcloud.io/summary/new_code?id={PROJECT}&pullRequest={pr}')
    return 0 if gate['status'] == 'OK' and not issues['total'] else 1


def selftest():
    diff = '\n'.join([
        '+++ b/gemrb/core/A.cpp', '@@ -10,0 +11,9 @@',
        '+\tvoid* d = malloc(size);', '+\tfree(d);', '+\tauto s = new MemoryStream(n, d, size);',
        '+\tdelete s;', '+\treturn NULL;', '+\t// malloc(1) in a comment', '+\tauto p = std::make_unique<Foo>(1);',
        '+\tLog(ERROR, "x", "new data(free)");', '+\tbool renew(int x);',
        '+++ b/gemrb/core/A.h', '@@ -1,0 +1,4 @@',
        '+#define TF_NEXT_OBJECT  32 // flag', '+#define A_H', '+#define MAX(a, b) ((a) > (b) ? (a) : (b))',
        '+\tTF_NEXT_OBJECT = 32',
        '+++ b/README.md', '@@ -1,0 +1 @@', '+malloc(1)',
    ])
    got = [(p, l, r) for p, l, r, _, _ in lint_diff(diff)]
    want = [('gemrb/core/A.cpp', 11, 'cpp:S1231'), ('gemrb/core/A.cpp', 12, 'cpp:S1231'),
            ('gemrb/core/A.cpp', 13, 'cpp:S5025'), ('gemrb/core/A.cpp', 14, 'cpp:S5025'),
            ('gemrb/core/A.cpp', 15, 'cpp:S4962'), ('gemrb/core/A.h', 1, 'cpp:S5028')]
    assert got == want, got
    print('selftest ok')
    return 0


def main(argv):
    if argv[:1] == ['--selftest']:
        return selftest()
    if len(argv) >= 2 and argv[0] == 'lint':
        base = argv[argv.index('--base') + 1] if '--base' in argv else 'upstream/master'
        return cmd_lint(argv[1], base)
    if len(argv) == 2 and argv[0] == 'sonar':
        return cmd_sonar(argv[1])
    print(__doc__)
    return 2


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
