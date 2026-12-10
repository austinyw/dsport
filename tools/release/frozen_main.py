r"""Entry point of the frozen installer (tools/release/freeze_installer.py builds it into install.exe).

The exe carries Python, numpy and Pillow, not dsport's tools: those stay as .py sources in <release>/tools/ beside
it, with gemrb/ (and patches/ if any), so CHECKOUT (paths.py: the folder above tools/) is the release folder and
every tool finds its data there as in a checkout. The tools must stay sources because the build reads them
(build_game._rules_data scans tools/*.py) and starts them as scripts.

  install.exe [install.py options]   runs <release>/tools/install.py
  install.exe <script.py> [args]     runs that script: install.py starts dump_records.py with sys.executable,
                                     which is this exe once frozen
The worker processes of build_game's ProcessPoolExecutor also start this exe (multiprocessing's spawn);
freeze_support() hands them to multiprocessing before anything else runs.
"""
import multiprocessing, os, runpy, sys


def main():
    multiprocessing.freeze_support()
    args = sys.argv[1:]
    if args and args[0].lower().endswith('.py'):
        script = os.path.abspath(args[0])
        rest = args[1:]
    else:
        script = os.path.join(os.path.dirname(os.path.abspath(sys.executable)), 'tools', 'install.py')
        rest = args
    if not os.path.isfile(script):
        sys.exit(f'{script} not found: install.exe must stay in the release folder, beside tools/ and gemrb/')
    sys.argv = [script, *rest]
    sys.path.insert(0, os.path.dirname(script))
    runpy.run_path(script, run_name='__main__')


if __name__ == '__main__':
    main()
