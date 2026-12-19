---
type: task
title: 'Linux: the install fails at pregens opening CLASSES.2DA (file names are case-sensitive)'
description: 'On Linux the DS1 install got through Stage A and then stopped: "No such file or directory: .../build/ds1/override/CLASSES.2DA". rules.write writes classes.2da, pregens.Rules opens CLASSES.2DA; Windows ignores the case, Linux does not. Fix it and find every other case mismatch by building both games on a case-sensitive file system.'
status: draft
task_state: open
priority: 1
size: M
depends_on: []
touches: [tools/pregens.py, tools/build_game.py, tools/build_ds2.py]
tags: [installer, linux]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-19T04:30:00Z
---

# Linux: the install fails at pregens opening CLASSES.2DA

**User report (2026-12-19):** the Linux check from `work/linux-checks/2-launchers.txt` (`install.py --game ds1 ... --shortcut`, GemRB master built on the Linux box) ran a long time, then "after the install had basically completed" quit with `No such file or directory: /path/stuff/dsport/build/ds1/override/CLASSES.2DA`.

**Cause (checked 2026-12-19):** `tools/rules.py` stores its tables as `out['CLASSES.2DA']` and `build_game.py:548` writes them lowercased (`classes.2da` is what `build/ds1/override` holds). `tools/pregens.py:110` opens `os.path.join(ovr, n + '.2DA')` for CLASSES, CLSKILLS, XPLEVEL, THAC0, RACES, PROFS, PROFSMAX, WEAPPROF, SKILLS, HPCONBON, ABCLASRQ, LORE, and `:119` does the same for any other table (`name.upper() + '.2DA'`). Windows' file system ignores case, so no build here ever failed. It is the first Stage B step to read a table back (`stores-pregens-spells`), so other mismatches may wait behind it.

## Do
- pregens: open tables case-insensitively (look the name up in the folder listing), or open the lowercase name the build writes. Prefer one helper the build tools share, as other readers may do the same.
- Find every other mismatch: run a full DS1 and DS2 build (Stage A + B, `install.py`) in WSL Ubuntu on its ext4 file system (`~/`, not `/mnt/d`, which is case-insensitive), with GemRB from `gemrb_fetch`/a master build there. Fix each failure the same way; also grep the build tools for reads whose case differs from the write.
- Duplicate files differing only in case (`fist.itm` vs `FIST.ITM` in pregens.py:506, `DSBASE.CRE`, the demo override's names) are harmless on Windows but two files on Linux: list any the Linux build writes, and check GemRB loads the intended one.
- No visible game launch; the WSL check ends when both installs finish and a headless harness scenario per game starts the game (if the harness runs in WSL; otherwise say so).

## Done when
- `install.py` finishes for DS1 and DS2 in WSL on ext4, log in the Result; the list of case fixes made.
- Windows build output unchanged (`work/<game>/src` and `build/<game>` hashed before/after, or only the renamed files differ, named).
- Then rebuild `work/linux-checks/dsport.bundle` (`git bundle create work/linux-checks/dsport.bundle HEAD main`) and tell the user to re-run step 2 on the Linux box with `--stage b` added (Stage A's output there is kept and still valid), which saves the long Stage A.
