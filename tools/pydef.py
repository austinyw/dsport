r"""Read a Python file by definition instead of whole (token-usage-review, 2026-12-03).

Whole reads of the translator modules (dlgbuild.py, bafbuild.py, core.py: 1.5-5 k tokens a read) were the most
carried Read in worker sessions; most needed one or two functions.

usage: pydef.py FILE                 outline: every class/def with its line range and size, one line each
       pydef.py FILE NAME [NAME ...] those definitions with line numbers (NAME: func, Class or Class.method;
                                     a NAME matching several defs prints them all)
       pydef.py FILE --grep TEXT     the defs whose body contains TEXT (outline lines only)
"""
import ast, sys


def defs(tree):
    """(qualified name, node) for every def/class, outermost first."""
    out = []

    def walk(node, prefix):
        for n in ast.iter_child_nodes(node):
            if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
                q = prefix + n.name
                out.append((q, n))
                walk(n, q + '.')
            elif isinstance(n, (ast.If, ast.Try, ast.With)):   # defs under `if __name__`, try/except imports
                walk(n, prefix)
    walk(tree, '')
    return out


def span(n):
    start = min([d.lineno for d in getattr(n, 'decorator_list', [])] + [n.lineno])
    return start, n.end_lineno


def main(argv):
    if not argv:
        sys.exit(__doc__)
    path, rest = argv[0], argv[1:]
    src = open(path, encoding='utf-8').read()
    lines = src.splitlines()
    ds = defs(ast.parse(src, path))
    if not rest or rest[0] == '--grep':
        needle = rest[1] if len(rest) > 1 else None
        print(f'{path}: {len(lines)} lines, {len(src) // 4} tokens')
        for q, n in ds:
            a, b = span(n)
            if needle and needle not in '\n'.join(lines[a - 1:b]):
                continue
            kind = 'class' if isinstance(n, ast.ClassDef) else 'def'
            print(f'{a:5}-{b:<5} {(b - a + 1):4}  {"  " * q.count(".")}{kind} {q.split(".")[-1]}')
        return
    for name in rest:
        hits = [(q, n) for q, n in ds if q == name or q.endswith('.' + name)]
        if not hits:
            print(f'# {name}: not found')
        for q, n in hits:
            a, b = span(n)
            print(f'# {q}  ({path}:{a}-{b})')
            for i in range(a, b + 1):
                print(f'{i:5}\t{lines[i - 1]}')


if __name__ == '__main__':
    main(sys.argv[1:])
