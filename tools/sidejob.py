"""Run one function of a build in a process of its own while the build goes on (task translator-failed-tries), or one
function over many inputs in several (spread, task stage-a-serial-steps).

A full Stage A's UI art and audio (30 s and 8 s of DS1) read only the game folders and write files no other phase reads
until late, so they need no turn of their own.
"""
import importlib
from concurrent.futures import ProcessPoolExecutor

import buildslots

WORKERS = 4


def _call(module, name, args):
    return getattr(importlib.import_module(module), name)(*args)


def start(module, name, *args):
    """Start <module>.<name>(*args) in a new process -> wait(), which returns its result or raises its error."""
    ex = ProcessPoolExecutor(1)
    job = ex.submit(_call, module, name, args)
    ex.shutdown(wait=False)                                # the process ends with its job
    return job.result


def spread(work, items, share=None, shared=(), weight=None, workers=None):
    """[work(item)] in the order of `items`, from as many processes as `workers` or this build's pool has, at most
    WORKERS: like Stage B's pool they take no build slot. share(*shared) runs in
    each process first; weight(item): the heaviest start first. In this process when there is one worker or item.
    `work` and `share` must be functions of a module."""
    items = list(items)
    workers = min(WORKERS, workers or buildslots.stage_workers(), len(items))
    if workers < 2:
        if share:
            share(*shared)
        return [work(x) for x in items]
    order = sorted(range(len(items)), key=lambda i: -weight(items[i])) if weight else range(len(items))
    out = [None] * len(items)
    with ProcessPoolExecutor(workers, initializer=share, initargs=shared) as ex:
        for i, got in zip(order, ex.map(work, [items[i] for i in order], chunksize=4 if len(items) > 200 else 1)):
            out[i] = got
    return out
