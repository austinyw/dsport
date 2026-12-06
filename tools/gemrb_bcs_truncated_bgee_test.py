"""Run a GemRB build on the stock BG:EE install with a cut-off copy of its global script BALDUR.bcs.

usage: gemrb_bcs_truncated_bgee_test.py <gemrb install dir> <out name> [ac | half | none] [<BG:EE dir>]
The shipped BALDUR.bcs is read from the game's BIFFs and cut as a broken download or mod copy
would leave it: `ac` right after the AC line of the first action in the middle response block (no
RE/RS/CR/SC after it), `half` at half the file size (wherever that falls). The cut file goes to a
ModPath folder (a stock cfg key; searched before the game's override), so the game folder is only
read. A new game with IMOEN is entered (as in gemrb_nto_bgee_test.py), which loads BALDUR.bcs.
Before the fix ReadResponse never sees RE at EOF and loops while loading the script; after it the
block is dropped with "Script block truncated" and the game runs.
Output: build/bcstruncbgee/<name>/run.log, plus a summary (alive or exit code, log lines, RAM).
"""
import os
import shutil
import struct
import subprocess
import sys
import time

import harness as H
from paths import CHECKOUT

BGEE = r"C:\Steam\steamapps\common\Baldur's Gate Enhanced Edition"

START = '''import GemRB
def OnLoad():
    GemRB.LoadGame(None)
    GemRB.SetNextScript("TruncSetup")
'''

SETUP = '''import GemRB
def Step1():
    import TextScreen
    TextScreen.EndTextScreen()
    print("TRUNCTEST in game")
def OnLoad():
    GemRB.CreatePlayer("IMOEN", 1 | 0x8000)
    GemRB.EnterGame()
    GemRB.SetTimer(Step1, 3000, 0)
'''


def read_resource(game, name, rtype):
    """Return resource name.rtype from the game's chitin.key / BIFF V1 files."""
    key = open(os.path.join(game, 'chitin.key'), 'rb').read()
    nbif, nres, obif, ores = struct.unpack_from('<4I', key, 8)
    for i in range(nres):
        rname, t, loc = struct.unpack_from('<8sHI', key, ores + 14 * i)
        if t == rtype and rname.rstrip(b'\0').decode().upper() == name.upper():
            break
    else:
        raise KeyError(name)
    _, noff, nlen, _ = struct.unpack_from('<IIHH', key, obif + 12 * (loc >> 20))
    bif = key[noff:noff + nlen].rstrip(b'\0').decode().replace('\\', os.sep)
    data = open(os.path.join(game, bif), 'rb').read()
    assert data[:8] == b'BIFFV1  ', bif
    nfiles, _, ofiles = struct.unpack_from('<3I', data, 8)
    for i in range(nfiles):
        floc, off, size, _ = struct.unpack_from('<4I', data, ofiles + 16 * i)
        if floc & 0x3fff == loc & 0x3fff:
            return data[off:off + size]
    raise KeyError(name)


def cut(bcs, mode):
    if mode == 'none':  # control: the shipped file, unchanged
        return bcs
    if mode == 'half':
        return bcs[:len(bcs) // 2]
    blocks = [i for i in range(len(bcs)) if bcs.startswith(b'CR\n', i) or bcs.startswith(b'CR\r\n', i)]
    start = blocks[len(blocks) // 2]  # an opening CR in the middle of the script
    ac = bcs.index(b'AC', bcs.index(b'RE', bcs.index(b'RS', start)))
    end = bcs.index(b'\n', bcs.index(b'AC', ac + 2)) + 1  # past the action's closing AC line
    return bcs[:end]


def main(install, name, mode='ac', game=BGEE):
    d = os.path.join(CHECKOUT, 'build', 'bcstruncbgee', name)
    shutil.rmtree(d, ignore_errors=True)
    gs = os.path.join(d, 'GUIScripts')
    shutil.copytree(os.path.join(install, 'GUIScripts'), gs)
    for fn, text in (('Start.py', START), ('TruncSetup.py', SETUP)):
        with open(os.path.join(gs, 'bg2', fn), 'w', newline='\n') as f:
            f.write(text)
    os.makedirs(os.path.join(d, 'cache'))
    mod = os.path.join(d, 'mod')
    os.makedirs(mod)
    bcs = read_resource(game, 'BALDUR', 0x3ef)
    short = cut(bcs, mode)
    with open(os.path.join(mod, 'baldur.bcs'), 'wb') as f:
        f.write(short)
    print(f'BALDUR.bcs {len(bcs)} bytes, cut to {len(short)}; ends {short[-40:]!r}')
    cfg = os.path.join(d, 'bgee.cfg')
    with open(cfg, 'w', newline='\n') as f:
        f.write(f'GameType=bgee\nGamePath={game}\nGameLanguagePath=lang\\en_US\nGemRBPath={install}\n'
                f'PluginsPath={install}\\plugins\nGUIScriptsPath={d}\nCachePath={d}\\cache\nSavePath={d}\n'
                f'ModPath={mod}\nWidth=800\nHeight=600\nBpp=32\nFullscreen=0\nSkipIntroVideos=1\n'
                f'AudioDriver=none\n')
    logp = os.path.join(d, 'run.log')
    wait = int(os.environ.get('TRUNC_WAIT', '25'))
    with open(logp, 'w') as log:
        p = H.HiddenProcess([os.path.join(install, 'gemrb.exe'), '-q', '-c', cfg], install, log, 'dstruncbgee')
        time.sleep(wait)
        code = p.poll()
        ram = subprocess.run(['tasklist', '/FI', f'PID eq {p.pid}', '/FO', 'CSV', '/NH'],
                             capture_output=True, text=True).stdout.strip()
        p.kill() if hasattr(p, 'kill') else subprocess.run(['taskkill', '/F', '/PID', str(p.pid)], capture_output=True)
    n = confused = 0
    for line in open(logp, errors='replace'):
        n += 1
        if 'confused' in line.lower():
            confused += 1
            continue
        if any(k in line for k in ('TRUNCTEST', 'truncated', 'baldur', 'BALDUR')):
            print(line.rstrip())
    print(f'log lines {n}, "confused" lines {confused}; process: {ram}')
    print(f'SUMMARY: alive after {wait}s' if code is None else f'SUMMARY: exited with code 0x{code:08x}')


if __name__ == '__main__':
    main(os.path.abspath(sys.argv[1]), *sys.argv[2:])
