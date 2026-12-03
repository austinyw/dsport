"""Run GemRB's demo with NextTriggerObject in dialog state triggers; print the trigger debug lines.

usage: gemrb_next_trigger_object_text_test.py <install dir> <out name>
The area script starts NTODLG.dlg (StartDialogOverride, area -> Player1) once. Its state triggers,
evaluated in this order by Dialog::FindFirstState:
  0: Range(Player1,1)                           control, evaluated with the dialog owner as Sender
  1: NextTriggerObject("NoSuchObj") True()      false: the object is missing
  2: Range(Player1,1) NextTriggerObject(Player1) trailing NextTriggerObject: a load warning,
                                                then dropped; Range keeps the owner as Sender
  3: NextTriggerObject(Player1) Range(Player1,1) evaluated with Player1 as Sender, so true
Without text-trigger NextTriggerObject support, NextTriggerObject is an unhandled trigger and
Range in state 3 keeps the owner as Sender.
Output: build/ntotexttest/<name>/run.log
"""
import os
import shutil
import struct
import subprocess
import sys
import time

import harness as H
from paths import CHECKOUT
from gemrb_next_trigger_object_test import OBJ0, P1, tr, block

STATE_TRIGGERS = [
    'Range(Player1,1)\r\n',
    'NextTriggerObject("NoSuchObj")\r\nTrue()\r\n',
    'Range(Player1,1)\r\nNextTriggerObject(Player1)\r\n',
    'NextTriggerObject(Player1)\r\nRange(Player1,1)\r\n',
]


def make_dlg():
    """One state per trigger (strref 9), each with one final transition and no text."""
    n = len(STATE_TRIGGERS)
    o_st = 0x34
    o_tr = o_st + 16 * n
    o_stt = o_tr + 32 * n
    o_txt = o_stt + 8 * n
    hdr = b'DLG V1.0' + struct.pack('<11I', n, o_st, n, o_tr, o_stt, n, o_txt, 0, o_txt, 0, 0)
    states = b''.join(struct.pack('<Iiii', 9, i, 1, i) for i in range(n))
    trans = b''.join(struct.pack('<5I8sI', 8, 0xffffffff, 0, 0, 0, b'', 0) for _ in range(n))
    table, text = b'', b''
    for t in STATE_TRIGGERS:
        t = t.encode()
        table += struct.pack('<2I', o_txt + len(text), len(t))
        text += t
    return hdr + states + trans + table + text


def main(install, name):
    d = os.path.join(CHECKOUT, 'build', 'ntotexttest', name)
    shutil.rmtree(d, ignore_errors=True)
    shutil.copytree(os.path.join(install, 'demo'), os.path.join(d, 'demo'))
    os.makedirs(os.path.join(d, 'cache'))
    ov = os.path.join(d, 'demo', 'override')
    with open(os.path.join(ov, 'trigger.ids'), 'a', newline='\n') as f:
        f.write('0x4024 Range(O:Object*,I:Range*)\n')
    with open(os.path.join(ov, 'action.ids'), 'a', newline='\n') as f:
        f.write('395 StartDialogOverride(S:DialogFile*,O:Target*)\n')
    with open(os.path.join(ov, 'ntodlg.dlg'), 'wb') as f:
        f.write(make_dlg())
    bcs = open(os.path.join(ov, 'ar0100.bcs'), newline='').read().rstrip()
    assert bcs.endswith('SC')
    start = f'AC\n395OB\n{OBJ0}OB\nOB\n{P1}OB\nOB\n{OBJ0}OB\n0 0 0 0 0"NTODLG" "" AC\n'
    with open(os.path.join(ov, 'ar0100.bcs'), 'w', newline='\n') as f:
        f.write(bcs[:-2] + block(9, tr('16419 0 0 0 0 "" ""'), start) + 'SC\n')
    cfg = os.path.join(d, 'demo.cfg')
    with open(cfg, 'w', newline='\n') as f:
        f.write(f'GameType=demo\nGamePath={d}\\demo\nGemRBPath={install}\nPluginsPath={install}\\plugins\n'
                f'CachePath={d}\\cache\nSavePath={d}\nWidth=800\nHeight=600\nBpp=32\nFullscreen=0\n'
                f'SkipIntroVideos=1\nAudioDriver=none\nDebugMode=24\n')
    logp = os.path.join(d, 'run.log')
    with open(logp, 'w') as log:
        p = H.HiddenProcess([os.path.join(install, 'gemrb.exe'), '-q', '-c', cfg], install, log, 'dsntotexttest')
        time.sleep(15)
        p.kill() if hasattr(p, 'kill') else subprocess.run(['taskkill', '/F', '/PID', str(p.pid)], capture_output=True)
    keys = ('range(', 'condition ends', 'true(', 'nexttriggerobject', 'startdialog', 'unhandled', 'ntodlg', 'dialog')
    seen = {}
    for line in open(logp, errors='replace'):
        if any(k in line.lower() for k in keys):
            seen[line.rstrip()] = seen.get(line.rstrip(), 0) + 1
    print('\n'.join(f'{n}x {line}' for line, n in seen.items()))


if __name__ == '__main__':
    main(os.path.abspath(sys.argv[1]), sys.argv[2])
