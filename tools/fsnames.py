"""File names whose case one tool chose and another reads back (linux-build-file-case).

Windows' and macOS' default file systems ignore case, Linux's do not: rules.write writes classes.2da, pregens
reads CLASSES.2DA, and only a Linux build fails. Read such files through ci_path; write a file that may already
exist under another case (the GemRB demo override copied into the game's) through replace_path, so Linux ends up
with one file, not two GemRB picks between.
"""
import os


def ci_path(d, name):
    """d/name as cased on disk, else the joined name. Looked up in the folder listing (exact name first), not by
    os.path.exists: on Windows that finds any case, and the returned name is then the one on disk on every OS
    (casecheck.py's DS_CASE_CHECK=1 counts a name cased otherwise)."""
    p = os.path.join(d, name)
    try:
        names = os.listdir(d)
    except OSError:
        return p
    if name in names:
        return p
    return next((os.path.join(d, f) for f in names if f.lower() == name.lower()), p)


def _same(q, p):
    try:
        return os.path.samefile(q, p)             # os.stat, not os.path.exists: casecheck counts no probe
    except OSError:
        return False


def replace_path(d, name):
    """d/name to write, after removing any file in d whose name differs from it only in case. On a case-insensitive
    file system that file is d/name itself: its path (old case) is returned, so the write replaces it and keeps
    its case, as before."""
    p = os.path.join(d, name)
    for f in os.listdir(d):
        q = os.path.join(d, f)
        if f != name and f.lower() == name.lower():
            if _same(q, p):
                return q
            os.remove(q)
    return p
