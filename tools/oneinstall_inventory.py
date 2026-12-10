"""Inventory for one shared DS1+DS2 install (task game-select-one-install).

Compares two built game folders (default: main's build/ds1 and build/ds2) and
their GUIScripts folders, and reports for each subfolder which file names are
only in one game, in both and identical (by content hash), or in both and
different (a clash that needs a namespace or a per-game choice).

    python tools/oneinstall_inventory.py [--ds1 DIR] [--ds2 DIR] [--list-clashes EXT,...]

Read-only: it writes nothing.
"""
from __future__ import annotations

import argparse
import hashlib
from collections import Counter
from pathlib import Path

import paths


def _index(folder: Path) -> dict[str, Path]:
    """Lower-cased relative path -> file (GemRB resource lookup ignores case)."""
    if not folder.is_dir():
        return {}
    return {p.relative_to(folder).as_posix().lower(): p for p in folder.rglob("*") if p.is_file()}


def _hash(p: Path) -> str:
    return hashlib.sha1(p.read_bytes()).hexdigest()


def compare(a: Path, b: Path) -> dict[str, list[str]]:
    ia, ib = _index(a), _index(b)
    both = sorted(ia.keys() & ib.keys())
    same, diff = [], []
    for n in both:
        pa, pb = ia[n], ib[n]
        (same if pa.stat().st_size == pb.stat().st_size and _hash(pa) == _hash(pb) else diff).append(n)
    return {
        "only1": sorted(ia.keys() - ib.keys()),
        "only2": sorted(ib.keys() - ia.keys()),
        "same": same,
        "diff": diff,
    }


def _ext_counts(names: list[str]) -> str:
    c = Counter(Path(n).suffix.lstrip(".").upper() or "-" for n in names)
    return " ".join(f"{k} {v}" for k, v in c.most_common())


def main() -> int:
    main_out = Path(paths.MAIN) / "build"
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--ds1", type=Path, default=main_out / "ds1")
    ap.add_argument("--ds2", type=Path, default=main_out / "ds2")
    ap.add_argument("--gui1", type=Path, default=main_out / "gui")
    ap.add_argument("--gui2", type=Path, default=main_out / "gui-ds2")
    ap.add_argument("--list-clashes", default="", help="comma list of extensions whose clashing names to print")
    args = ap.parse_args()
    show = {e.strip().upper() for e in args.list_clashes.split(",") if e.strip()}

    pairs = [(sub, args.ds1 / sub, args.ds2 / sub) for sub in ("override", "data", "music", "sounds")]
    pairs.append(("GUIScripts", args.gui1, args.gui2))
    for name in ("dialog.tlk", "chitin.key", "darksun.ini"):
        f1, f2 = args.ds1 / name, args.ds2 / name
        if f1.is_file() and f2.is_file():
            eq = f1.stat().st_size == f2.stat().st_size and _hash(f1) == _hash(f2)
            print(f"{name}: ds1 {f1.stat().st_size} B, ds2 {f2.stat().st_size} B, {'identical' if eq else 'different'}")
    for sub, a, b in pairs:
        r = compare(a, b)
        print(f"\n== {sub}: ds1-only {len(r['only1'])}, ds2-only {len(r['only2'])}, "
              f"shared identical {len(r['same'])}, shared DIFFERENT {len(r['diff'])}")
        if r["same"]:
            print(f"   identical: {_ext_counts(r['same'])}")
        if r["diff"]:
            print(f"   different: {_ext_counts(r['diff'])}")
        for n in r["diff"]:
            if Path(n).suffix.lstrip(".").upper() in show:
                print(f"     {n}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
