"""Record what a GemRB build plays in a stone-room area of the stock BG2:EE install, to hear whether
the area reverb is applied (upstream-mapreverb-profile-gaps).

usage: gemrb_reverb_bg2ee_test.py <gemrb install dir> <out name> [<area> [<game dir> [<GameType>]]]
GameType defaults to bg2ee; bgee also works (GemRB runs both on GUIScripts/bg2), e.g. BG:EE's AR0111
(bg1/reverbs.2da profile 5, DUNGEON; upstream-mapreverb-bgee-table).
The game folder is only read. GemRB's unhardcoded bg2ee/reverbs.2da gives AR1008 profile 10
(Med_Stone_Rm, environment STONEROOM in reverb.2da). A GUIScripts copy with its own bg2/Start.py
starts a new game with IMOEN as Player1, moves her to the area, then has her PlaySound a short
sound three times, 4 s apart. Music and ambient volume are 0 and footsteps off, so only that sound is heard.
OpenAL Soft's wave writer (ALSOFT_CONF, drivers=wave) records the mix.
Output: build/reverbbg2ee/<name>/run.log and out.wav; prints the test's log lines and, per sound end,
the time its level takes to fall from -30 to -60 dBFS (longer with reverb).
"""
import os
import shutil
import struct
import sys
import time
import wave

import harness as H
from paths import CHECKOUT

BG2EE = r"E:\SteamLibrary\steamapps\common\Baldur's Gate II Enhanced Edition"
SOUND = 'GAM_09'

START = '''import GemRB
def OnLoad():
    GemRB.SetVar("Volume Music", 0)
    GemRB.SetVar("Volume Ambients", 0)
    GemRB.SetVar("Footsteps", 0)
    GemRB.LoadGame(None)
    GemRB.SetNextScript("RevSetup")
'''

SETUP = '''import GemRB
def Log(msg):
    print("REVTEST " + msg)
n = 0
def Play():
    global n
    n += 1
    GemRB.ExecuteString('PlaySound("%(sound)s")', 1)
    Log("play %%d" %% n)
    if n < 3:
        GemRB.SetTimer(Play, 4000, 0)
def Step2():
    GemRB.GameSelectPC(1, 1)
    GemRB.MoveToArea("%(area)s")
    Log("in area")
    GemRB.SetTimer(Play, 4000, 0)
def Step1():
    import TextScreen
    TextScreen.EndTextScreen()
    GemRB.ExecuteString('LeaveAreaLUA("%(area)s","",[700.500],0)', 1)
    GemRB.SetTimer(Step2, 3000, 0)
def OnLoad():
    GemRB.CreatePlayer("IMOEN", 1 | 0x8000)
    GemRB.EnterGame()
    GemRB.SetTimer(Step1, 3000, 0)
'''

KEYS = ('REVTEST', '[OpenAL', 'PlaySound', 'Python/ERROR')


def decays(path, step=0.02):
    """Per loud peak (above -30 dBFS and the loudest within 0.5 s): its level and the time until the
    20 ms RMS envelope falls 40 dB below it (None if another sound starts first or the file ends)."""
    import math
    with wave.open(path) as w:
        rate, ch = w.getframerate(), w.getnchannels()
        raw = w.readframes(w.getnframes())
    s = struct.unpack('<%dh' % (len(raw) // 2), raw)
    n = int(rate * step) * ch
    env = []
    for i in range(0, len(s) - n, n):
        v = math.sqrt(sum(x * x for x in s[i:i + n]) / n) / 32768
        env.append(20 * math.log10(v) if v > 0 else -120.0)
    out = []
    for j in range(1, len(env)):
        if env[j] < -60 <= env[j - 1]:
            loud = [k for k in range(max(0, j - int(3 / step)), j) if env[k] >= -30]
            if loud:
                out.append((loud[-1] * step, (j - loud[-1]) * step))
    return out


def main(install, name, area='AR1008', game=BG2EE, gametype='bg2ee'):
    d = os.path.join(CHECKOUT, 'build', 'reverbbg2ee', name)
    shutil.rmtree(d, ignore_errors=True)
    gs = os.path.join(d, 'GUIScripts')
    shutil.copytree(os.path.join(install, 'GUIScripts'), gs)
    for fn, text in (('Start.py', START), ('RevSetup.py', SETUP % {'area': area, 'sound': SOUND})):
        with open(os.path.join(gs, 'bg2', fn), 'w', newline='\n') as f:
            f.write(text)
    os.makedirs(os.path.join(d, 'cache'))
    wav = os.path.join(d, 'out.wav')
    conf = os.path.join(d, 'alsoft.ini')
    with open(conf, 'w', newline='\n') as f:
        f.write('[general]\ndrivers=wave\nchannels=stereo\nsample-type=int16\n'
                '[wave]\nfile=%s\n' % wav.replace('\\', '/'))
    cfg = os.path.join(d, 'bg2ee.cfg')
    with open(cfg, 'w', newline='\n') as f:
        f.write(f'GameType={gametype}\nGamePath={game}\nGameLanguagePath=lang\\en_US\nGemRBPath={install}\n'
                f'PluginsPath={install}\\plugins\nGUIScriptsPath={d}\nCachePath={d}\\cache\nSavePath={d}\n'
                f'Width=800\nHeight=600\nBpp=32\nFullscreen=0\nSkipIntroVideos=1\nAudioDriver=openal\n')
    env = dict(os.environ, ALSOFT_CONF=conf)
    logp = os.path.join(d, 'run.log')
    with open(logp, 'w') as log:
        p = H.HiddenProcess([os.path.join(install, 'gemrb.exe'), '-c', cfg], install, log, 'dsrevbg2ee', env)
        time.sleep(int(os.environ.get('REV_WAIT', '25')))
        p.kill()
    for line in open(logp, errors='replace'):
        if any(k in line for k in KEYS):
            print(line.rstrip())
    for t, dt in decays(wav):
        print('sound ending at %6.2fs: -30 to -60 dBFS in %.2fs' % (t, dt))


if __name__ == '__main__':
    main(os.path.abspath(sys.argv[1]), sys.argv[2], *sys.argv[3:])
