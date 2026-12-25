"""Run one function of a build in a process of its own while the build goes on (task translator-failed-tries).

A full Stage A's UI art and audio (30 s and 8 s of DS1) read only the game folders and write files no other phase reads
until late, so they need no turn of their own.
"""
import importlib
from concurrent.futures import ProcessPoolExecutor


def _call(module, name, args):
    return getattr(importlib.import_module(module), name)(*args)


def start(module, name, *args):
    """Start <module>.<name>(*args) in a new process -> wait(), which returns its result or raises its error."""
    ex = ProcessPoolExecutor(1)
    job = ex.submit(_call, module, name, args)
    ex.shutdown(wait=False)                                # the process ends with its job
    return job.result
