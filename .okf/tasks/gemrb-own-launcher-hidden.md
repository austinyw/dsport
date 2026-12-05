---
type: task
title: 'Rule: own GemRB launchers use harness.HiddenProcess'
description: 'A worker''s probe script (upstream-mapreverb-profile-gaps, build/reverbprobe.py) started gemrb.exe with subprocess.Popen and its window appeared on the user''s screen. The no-window rule now names HiddenProcess for own launchers.'
status: draft
task_state: done
priority: 2
size: XS
depends_on: []
touches: [AGENTS.md, .okf/project/working-rules.md]
tags: [harness, workflow]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-05T06:50:00Z
---

# Own GemRB launchers use harness.HiddenProcess

## What happened (2026-12-05 ~01:46)
The user saw a GemRB window. Process list: `gemrb.exe -c ...\upstream-mapreverb-profile-gaps\build\rp\probe.cfg`, parent `build/reverbprobe.py`, a worker's own probe that starts GemRB with `subprocess.Popen`, not on the harness's hidden desktop. AGENTS.md and working-rules.md only said "the harness runs GemRB on a hidden desktop".

## Done
Both rules now say: a script of your own that starts `gemrb.exe` uses `harness.HiddenProcess(cmd, cwd, log, '<desktop name>')` (as `tools/gemrb_bcs_trigger_id_test.py` does), never `subprocess.Popen`.

## Done when
`grep -n HiddenProcess AGENTS.md .okf/project/working-rules.md` finds both lines.
