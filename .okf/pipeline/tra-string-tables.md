---
type: architecture
title: "TRA string tables"
description: "The strings.tra @id table that maps translated text to TLK strrefs."
status: draft
tags: [strings, tra, tlk]
generated:
  by: okf-backfill/0.12.0
  at: 2026-11-24T08:00:00Z
sources:
  - id: git-cdefbc4c26f72646f66298e615b08122996bfce6
    resource: git:cdefbc4c26f72646f66298e615b08122996bfce6
    last_modified: 2026-11-23T18:40:13Z
  - id: git-c4180e82e4d6d14f89b3f18a337b137081109b88
    resource: git:c4180e82e4d6d14f89b3f18a337b137081109b88
    last_modified: 2026-11-24T01:07:46Z
---

# TRA string tables

- Dialog and script text is held as `@id = ~text~` entries in `work/ds1/src/text/strings.tra` (`dsrc.TraTable` reads and writes it); translators emit `@id` references via `ctx.string_ref`, and `baf.py` resolves `@id` integer arguments through it.
- `build_game.py` writes `strings.tra` after all stage A translators and appends the strings to the TLK.
- Besides dialogs and scripts, area sources (door locked text) and `creatures/names.yaml` (CRE names) refer to it by `"@id"`; Stage B resolves every `@id` with one `tra_ref(i) = strref(tra.text[i])`, which appends a text to the TLK once and reuses an equal demo string. Item and rule-table strings still go to the TLK directly (`strref(text)`) during Stage B.
- `dialog.tlk` is padded to 9400 entries: the demo UI requests strref 9371, past the TLK end, and GemRB does not bounds-check strrefs, so string text could be read as an entry header. Entries 9371/9372 get "End dialog"/"Continue" (the dialog button labels, [Dialog continue window](/engine/dialog-continue-window.md)).
