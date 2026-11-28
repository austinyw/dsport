---
type: task
title: 'Scenario runs without sound (-q)'
description: 'harness.py starts GemRB with -q so test runs make no sound (4 instances at once with -j4).'
status: draft
task_state: done
priority: 1
size: S
depends_on: []
touches: [tools/harness.py]
tags: [harness, audio]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-11-27T16:30:00Z
---

# Scenario runs without sound (-q)

## Goal
Every GemRB instance the harness starts runs without audio (`gemrb -q`), sequential and `--all -j N`.

Result: `-q` added to the one argv both launch paths use; `--all -j6` 42/42 (pickup_pile flaky, passed on rerun).

## Context
- `tools/harness.py` builds the command line in `run()` (`argv = [gemrb.exe, '-c', cfg]`) and in the hidden-desktop CreateProcess path; both need the flag.
- GemRB manpage: https://gemrb.org/Manpage.html (`-q` disables audio). Check whether the cfg key `AudioDriver = none` does the same, and use whichever also stops music.
- Normal play (`darksun-ds1.cfg`) keeps sound; only test runs change.

## Approach
1. Add `-q` to both launch paths; run one scenario and confirm in run.log that the null audio driver is used.
2. Make sure nothing in DSHarness or a scenario depends on sound timing (VOC lengths, PlaySound waits).

## Done when
A full `harness.py --all` is silent and still 41/41.

## Depends on
- Nothing.
