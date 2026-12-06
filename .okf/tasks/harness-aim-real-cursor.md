---
type: task
title: 'Harness: map clicks failed on main for ~40 min (aim: view, SDL mouse garbage off the corner); cause unknown'
description: 'On 2026-12-05 ~14:30-15:10 every aimed map click missed on main too; SDL''s hidden-desktop mouse garbage sat 390 px off the centre. It cleared by itself. Find what makes the garbage move, or make clicks independent of it.'
status: draft
task_state: needs-user
priority: 3
size: M
depends_on: []
touches: [tools/harness.py]
tags: [harness, flaky]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-05T15:40:00Z
---

# Harness: map clicks failed on main for ~40 min; cause unknown

**Opened (agent, 2026-12-05):** found while merging pc-voice-female-import and ds2-request-codes-real-scenario.

## What happened
- About 14:30-15:10 on 2026-12-05, 19 DS1 and 5 DS2 map-click scenarios failed with "dialog did not start", on main too (`click_look`, `ds2_travel`), though main's 12:39 baseline passed them and nothing relevant changed. `start_menu` (a GUI press) passed.
- Failing `click` events: `aim: view`, `raw: [2622, 3549]` for `est: [3012, 3939]` (the game's mouse point 390 px up-left of the centre, the same in three runs). Passing runs: `aim: mouse`, `raw == est`.
- **Not the user's cursor** (first guess, disproved): a pass with the cursor at (0, 0) at ~15:30 looked like proof, but at 16:30 main passed with the cursor back at the same (3934, 748) that failed. Whatever moved SDL's garbage cleared by itself.
- `tools/sdl_hidden_probe.py` with the shipped SDL2.dll: GetCursorPos fails on the hidden desktop (err 5) and SDL's WM_MOUSELEAVE motion uses an uninitialised POINT (the probe's window: bottom-right corner). In GemRB that leftover normally lands on the centre (harmless), sometimes on the top left (`aim: topleft` copes); in that window it sat elsewhere and `aim: view` missed.

## Ideas (untested)
- `post_click` holds map clicks 100 ms between down and up (`hold` 0.1), so the leave's garbage motion can land between them and the up goes to the garbage point; GUI presses already use `hold: 0` for that reason. A no-hold map click passed once, but the failure could not be reproduced then, so it proves nothing.
- Log, on every `fail` of a click step, the SDL mouse point before and after the click, so the next occurrence says whether aim or the click itself missed.

**Result (2026-12-06):** the click missed because SDL's leave garbage sat off the click point, not because of the 100 ms hold. Aim's `leave` offset now shifts the window. `harness_aim_garbage` forces the garbage and passes, and the driver logs any misplaced window. The real cause is still unconfirmed, because the failure has not come back.

## Findings and fix (agent, 2026-12-06)
- The 2026-12-05 events (`build/harness/runs/20261205-150954-click_look`, `...160801-click_look`, main checkout): `aim: view`, `est` exact (`dx 0`), `raw` = est - (390, 390), `moved 1`. The aim was right. The click itself missed.
- **Scenario `harness_aim_garbage`** with new key `"mouse_garbage": [dx, dy]`: the driver places the window that far off, so SDL's leave lands off the posted point. First tried posting a move to the garbage point instead. The next real leave put the mouse back on the centre (`aim: mouse`, raw == est). That shows the leave lands on the client point at screen (0, 0), the point `center_on_cursor` puts there.
- With `[-390, -300]` and no fix: the same event shape as 2026-12-05 (`aim: view`, raw 390 px left of est, moved 1, "dialog did not start"). It failed with the 100 ms hold **and** with no hold, so the hold idea is wrong. The leave after the click's own moves comes before GameControl's per-frame pick.
- **Fix:** when Aim uses `view`, its `click` event carries `leave` (garbage minus view centre, game px, only inside the window). `place` in `tools/harness.py` shifts the window by it, so the leave lands on the click point. `harness_aim_garbage` then passes (`leave: [-390, -300]`). `harness_aim_topleft` and `click_look` still pass.
- **Logging:** `center_on_cursor` returns where the point ended up. The driver adds a note `driver: <ev> window placed with the leave point at screen [x, y], not [0, 0]` when Windows placed the window elsewhere than asked. That note would show whether the next occurrence is a window placement problem.
- ~~Not covered: `[-390, -390]`~~ now covered, see "After verifier fail 1".

- Suites on baa67751: DS1 `--all` 137/137 (cinematic_screen passed on rerun). DS2 `--all --ds2` 18/20 (ds2_allegiance, ds2_faction_staged and ds2_intr_first_visit passed on rerun). `ds2_death_give` and `ds2_journal_end` hang after `LeaveAreaLUA` to D2RG44 in main's own baseline too (no click involved): [ds2-d2rg44-load-hang](/tasks/ds2-d2rg44-load-hang.md). `--prove harness_aim_garbage`: OK.

## After verifier fail 1 (agent, 2026-12-06)
- **The real offset `[-390, -390]`:** the real run (`20261205-150954-click_look`, cfg 1280x720) had the game mouse at area y 3549. The view's top is at 3579, so the garbage was 30 px above the client area, unclamped, and the view did not scroll (moved 1). Aim's `leave` limit was half a window, which dropped it. Now the limit is **one window size**, so off-window leave points get the shift. Anything farther is a view that edge-scrolled to the area edge (the simulated `-3939`).
- **Scenario `harness_aim_garbage_offwindow`:** `mouse_garbage [-390, -390]`. In the simulation SDL clamps the leave to the top edge, and `GameControl::OnGlobalMouseMove` edge-scrolls (mouse outside `frame` shrunk by `EdgeScrollOffset`), which the real event did not. So the scenario sets cfg `EdgeScrollOffset: -100` to reproduce the no-scroll state. Results:
  - with the fix: PASS, click event `leave [-390, -360]` (the y is clamped), run `20261206-055038`.
  - with the old half-window limit: FAIL "dialog did not start", no `leave`, the same shape as 2026-12-05.
  - `harness_aim_garbage` ([-390, -300]): still PASS.
- The cause of the no-clamp/no-scroll difference is narrowed to that question in [harness-aim-offwindow-garbage](/tasks/harness-aim-offwindow-garbage.md), proposed. It no longer asks for clicks to survive the offset (done here).
- **Open for the user (why needs-user):** "explained from logged data" cannot be met until the failure comes back, and it has not since 2026-12-05. The logging is in place: the driver note, and the click event's `raw` / `leave`. **Question:** may the first "Done when" item read "a change keeps map clicks working through the forced garbage, in and off the window, and the next occurrence is logged (watched in harness-aim-offwindow-garbage)"? Then this task can close as done. Otherwise it stays open until a real occurrence is logged.

## Done when
- The next occurrence is explained from logged data, and a change (with a scenario that forces that garbage, like `harness_aim_topleft` does for the top left) keeps map clicks working through it.

## Verifier

### Verifier fail 1 (2026-12-06)

Reasons: The "Done when" requires map clicks to keep working through the 2026-12-05 garbage, which was raw = est − (390, 390), but Aim in `DSHarness.py` only adds `leave` when `abs(lv[1]) * 2 < h`; with the 720 px window that drops the 390 px offset, so the actual failing clicks would not get the shift, and the only offset tested is `[-390, -300]`. Make the fix handle the real `[-390, -390]` case (or find out why the real event wasn't clamped and simulate that), with `harness_aim_garbage` or a second scenario passing at that offset, instead of moving that requirement into `harness-aim-offwindow-garbage`. Also, "explained from logged data" is not met: no new occurrence has been logged. Either keep the task open until the new note logging catches one, or get the user to agree to change that "Done when" line.

- check-done-when: fail - My runs show `harness_aim_garbage` passes with the fix (`leave [-390, -300]`) and fails with the shift turned off, but the fix skips offsets past half the 720 px window, so the real 2026-12-05 offset `[-390, -390]` would get no shift, and no new occurrence has been explained from logged data.
- check-scenarios: pass - `harness_aim_garbage` uses a posted click on the statue and waits for the game's own `S067E77F` dialog; its expects read `TK2014`, which D1RG03's init sets, and turning the shift off made it fail.
- check-loosened: pass - `git diff main...HEAD -- tests/` only adds `tests/scenarios/harness_aim_garbage.json`; no existing expect, wait or timeout changed.
- check-todo-delta: n/a - This is a harness task, not a translator task.
- check-followups: fail - `harness-aim-offwindow-garbage` asks for the 2026-12-05 offset `[-390, -390]` to pass, which is the garbage this task's "Done when" requires map clicks to survive; `ds2-d2rg44-load-hang` is real new scope.
