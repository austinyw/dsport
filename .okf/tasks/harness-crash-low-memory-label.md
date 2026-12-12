---
type: task
title: 'Label harness crashes that coincide with a low-memory event'
description: 'When gemrb.exe exits without a done event, check the System log for a Resource-Exhaustion-Detector 2004 event within 60 s and add "low commit" to the report and flaky.log.'
status: draft
task_state: done
verify_none: tooling only (harness end label, receipt/flaky.log tags); covered by tools/lowmem.py --selftest, no scenario changes
parent: ds2-windowed-c0000409-parallel-crash
priority: 4
size: S
depends_on: []
touches: [tools/harness.py, tools/session.py]
tags: [harness, flaky, memory]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-11T11:40:00Z
---

# Label low-memory harness crashes

**Opened (agent, 2026-12-11):** from [ds2-windowed-c0000409-parallel-crash](/tasks/ds2-windowed-c0000409-parallel-crash.md).

## Context
- 0xC0000409 crashes with no FATAL line looked like scenario bugs. They turned out to fall within seconds of System event 2004 (low virtual memory), and WER wrote no dump for them. `work/flaky.log` lines (`date time slug game scenario`) carry no exit code or reason, so earlier flakes could not be classified.

## Approach
1. In `harness.py`, at the `no done event (crash? exit code N)` branch (about line 1228): query `Get-WinEvent`/`wevtutil qe System /q:"*[System[Provider[@Name='Microsoft-Windows-Resource-Exhaustion-Detector'] and TimeCreated[timediff(@SystemTime) <= 120000]]]"` and, if it matches, append `; low commit (event 2004 at HH:MM:SS)` to `end`.
2. Add the exit code and that note to the `flaky.log` line that `session.py`/`receipt.py` writes.
3. Optional: do not count such a run as a flake of the scenario.

## Justification
A suite of about 190 scenarios per game runs many times a day. Labelling these crashes saves each worker from investigating them as scenario bugs (this task took a whole session to name the cause).

## Done when
A run that crashes during an event 2004 shows the label in `report.txt` and `flaky.log`; a selftest or unit check covers the parse.

## Result
Done (2026-12-11). New `tools/lowmem.py`: queries `wevtutil qe System` for Resource-Exhaustion-Detector event 2004 in the last 120 s and parses its XML. `harness.py` appends `; low commit (event 2004 at HH:MM:SS)` to a `no done event (crash? exit code N)` end; the suite records each failed first run's tag (`exit=N`, `low-commit`) in the receipt's `flaky_why`, and `receipt.log_flaky` writes them after the scenario in `work/flaky.log`. `receipt.py --flaky` (new `flaky_counts`) leaves `low-commit` flakes out of the counts and prints how many. Evidence: `lowmem.py --selftest` OK (parse, note, tags, flaky.log line, counts); a live query found today's 2004 events at 07:56:24, 08:22:18, 08:29:13, 08:49:57 and 12:00:31 (08:49:57 matches the pitfall entry).
