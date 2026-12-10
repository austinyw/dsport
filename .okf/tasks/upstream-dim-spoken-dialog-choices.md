---
type: task
title: 'Dim dialog choices already picked (GemRB issue #1245)'
description: 'Implement gemrb/gemrb#1245 upstream: SelectOption gets its own colour, DialogHandler remembers chosen transition strrefs per dialog for the session and dims them, behind a new GUIEnhancements bit (128); branch, verification on stock games, and PR drafts.'
status: draft
task_state: open
priority: 4
size: M
depends_on: []
touches: [.okf/tasks/upstream-dim-spoken-dialog-choices.md]
tags: [gemrb, upstream, dialog, claude-only]
reads: [.okf/reference/gemrb-upstream-mrs.md]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-08T12:00:00Z
---

# Dim dialog choices already picked (GemRB issue #1245)

**Decision (user, 2026-12-08):** take this upstream for the port's sake. Low priority. The port does not need it to
work. It helps players in Dark Sun's "ask another question" dialog loops. Once a GemRB release has it, we turn it on
by adding the bit to the `GUIEnhancements` value `build_game.write_cfgs` writes (31 today).
**Update (user, 2026-12-10):** raised to P4, a feature the user wants. Track choices for the session only: saving
them (as game variables or a save-folder file) was weighed and dropped.
**Opt-in (user, 2026-12-10):** lynx's comment means it must be a player *option*, not a universal change, because
players complain when GemRB differs from the original. So: off by default (do not add the bit to the
`InterfaceConfig.h` default or to `unhardcoded/shared/defaults.ini`), turned on by the checkbox or the cfg. Say so
in the PR. If a maintainer asks for it on by default, that is their call. The port turns it on in our own cfg.

## Goal
With the new `GUIEnhancements` bit set, a dialog choice the player already picked in this session shows in a dimmed
colour the next time the same dialog offers it. With the bit clear, nothing changes. The bit is clear by default:
a player opts in from the GUI enhancements options window or the cfg.

## Context
Issue: https://github.com/gemrb/gemrb/issues/1245 (lynxlynxlynx, 2021, open, no PR). Maintainer comments:
- bradallred: `SelectOption` "needs to be expanded to have at least one `Color`". All options share one colour
  today. That would also let the console history colour failed commands (#842).
- lynxlynxlynx: keep it behind a `GUIEnhancements` bit, because players complain when GemRB differs from the
  original game with no way to turn it off. Remember choices per dialog file, so a reply shared with other
  dialogs is not miscoloured, and only for the session (nothing saved).

Code (GemRB master 2ef491df3, 2026-12-06):
- `core/GUI/TextArea.h:21`: `using SelectOption = std::pair<int, String>;`. Make it a struct with a colour that may
  be left empty. Update the code that builds these lists: `core/DialogHandler.cpp` (`GetDialogOptions`, ~:195),
  `core/GUI/Console.cpp:50`, `plugins/GUIScript/GUIScript.cpp:4661` and `:4719`.
- `core/GUI/TextArea.cpp`, `SpanSelector`: the constructor draws every `OptSpan` with `colors[COLOR_OPTIONS]` (~:35).
  The deselect and hover code resets a span to `COLOR_OPTIONS` (~:141). Both need the option's own colour, or a
  dimmed option goes back to normal after a hover.
- `core/DialogHandler.cpp`, `DialogChooseTransition` (~:259): record `tr->textStrRef` for the open dialog's
  resref (a member map, resref -> set of strrefs). `GetDialogOptions` dims an option whose strref is in the
  set. `DialogHandler` belongs to `GameControl` (`GameControl.cpp:113`), so the map lasts for the session
  without being saved. Keying on strref also covers the copies of one node the DS translator makes.
- The bit: 1-64 are taken (`GUIScripts/GUIDefines.py:325-331`), so add `GE_DIM_SPOKEN_CHOICES = 128` and the C++
  test on `core->config.GUIEnhancements`. Add a checkbox in `GUIScripts/GUIOPTExtra.py`
  (`OpenGUIEnhancementsWindow`). Slot `'8'`/`'8t'` exists for all games except PST, where `'8'` is `None`:
  leave PST without a checkbox (cfg only) or create the control, whichever a maintainer would accept.
- Dim colour: the issue suggests DIALOGPARTY at half alpha. A new `GUIColors` entry is cleaner, so each game
  can set its own. Pick one and say why in the PR.
- Search the open upstream PRs for overlap first (`SelectOption`, dialog colour, #842).

Follow "Everything verified for real" in [GemRB upstream MR conventions](/reference/gemrb-upstream-mrs.md): on stock
BG2 (and one EE game), a real dialog loop (pick a choice, come back to the node) shows the choice dimmed with the
bit set, and unchanged with it clear. Check that hovering and the selected option do not lose the dim, and that the
console history still works.

## Done when
A signed commit on its own `pr-` branch from current upstream master, verified as above (screenshots before and
after), reviewed with `/code-review medium`, with the PR draft (`Fixes #1245`) in `D:\Downloads\gemrb\pr-text`.
Then [upstream-dim-spoken-dialog-choices-submit](/tasks/upstream-dim-spoken-dialog-choices-submit.md) takes it.
