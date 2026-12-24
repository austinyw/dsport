"""Read many text files in order, a few ahead of the caller on threads.

The first open of a file that was just written waits for the virus scanner on Windows: Stage A's passes over its own
.d files (hundreds of MB) spent 10 to 25 s each in open(), one file at a time (task translator-speed). The wait holds no
GIL, so threads share it out. At most AHEAD files are in memory at once besides the caller's.
"""
import collections
import itertools
from concurrent.futures import ThreadPoolExecutor

THREADS = 8
AHEAD = 12


def read(path, newline=''):
    with open(path, encoding='utf-8', newline=newline) as f:
        return f.read()


def texts(paths, newline=''):
    """(path, its text) for each of `paths`, in order. The caller may rewrite a file once it has been given it."""
    paths = iter(paths)
    with ThreadPoolExecutor(THREADS) as pool:
        waiting = collections.deque((p, pool.submit(read, p, newline)) for p in itertools.islice(paths, AHEAD))
        while waiting:
            p, f = waiting.popleft()
            text = f.result()
            f = None                                       # a done future keeps its text
            for q in itertools.islice(paths, 1):
                waiting.append((q, pool.submit(read, q, newline)))
            yield p, text
