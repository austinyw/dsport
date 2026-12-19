"""File names whose case one tool chose and another reads back (linux-build-file-case).

Windows' and macOS' default file systems ignore case, Linux's do not: rules.write writes classes.2da, pregens
reads CLASSES.2DA, and only a Linux build fails. Read such files through ci_path; write a file that may already
exist under another case (the GemRB demo override copied into the game's) through replace_path, so Linux ends up
with one file, not two GemRB picks between.
"""
import os


def ci_path(d, name):
    """d/name as cased on disk, else the joined name (exact match first: on Windows that is every match)."""
    p = os.path.join(d, name)
    if os.path.exists(p):
        return p
    try:
        return next((os.path.join(d, f) for f in os.listdir(d) if f.lower() == name.lower()), p)
    except OSError:
        return p


def replace_path(d, name):
    """d/name to write, after removing any file in d whose name differs from it only in case (on a case-insensitive
    file system there is none: the write replaces the file and keeps its old case, as before)."""
    p = os.path.join(d, name)
    for f in os.listdir(d):
        q = os.path.join(d, f)
        if f != name and f.lower() == name.lower() and not (os.path.exists(p) and os.path.samefile(q, p)):
            os.remove(q)
    return p
