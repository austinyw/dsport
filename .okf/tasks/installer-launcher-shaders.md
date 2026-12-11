---
type: task
title: 'Installer: launcher folder needs Shaders/ so released GemRB 0.9.5 starts with the GL driver'
description: 'The .lnk starts released 0.9.5 in the cfg folder (cross-drive cache fix); 0.9.5 opens Shaders/*.glsl relative to the cwd, so a real GL launch likely aborts "Cannot initialize shaders".'
status: draft
task_state: proposed
priority: 2
size: S
parent: harness-released-gemrb-cwd
depends_on: []
touches: [tools/install.py, tools/shortcut.py]
tags: [installer]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-11T17:20:00Z
---

# Installer: launcher folder needs Shaders/

**Why**: [harness-released-gemrb-cwd](/tasks/harness-released-gemrb-cwd.md) started released 0.9.5 (per-user, C:) from the harness run folder on D:. It got past the cache, then aborted: `[SDL 2 GL Driver/ERROR]: RGBA shader setup failed: GLSLProgram error: Can't open file: Shaders/SDLTextureV.glsl`, `[Main/FATAL]: ... Cannot initialize shaders.` In v0.9.5, `GLSLProgram::TryPath` tries the cwd, then `GemDataPath()` (`DATA_DIR`), then `BinaryPath()` = `config.AbsoluteGemRBPath`. `LoadFromArgs` only puts argv[0]'s folder into `settings`, never into the config, so it is empty. The release's `Shaders/` is found only from GemRB's own folder. The installer's .lnk starts in the cfg's folder (installer-player-defaults' cross-drive cache fix). Its check ran with `SDL_VIDEODRIVER=dummy`, which stops before the shaders, so a real launch with the GL driver probably aborts the same way. Copying GemRB's `Shaders/` (2 files) into the run folder made `start_menu` pass on 0.9.5.

## Do
- Make the launcher's start folder hold `Shaders/`: copy GemRB's `Shaders/` beside the cfg at install time (and again when `--gemrb` changes), or start in GemRB's folder only when it is on the cache's drive.
- Check upstream master: is `AbsoluteGemRBPath` set in the config there? If a later release fixes it, note the minimum version.
- Prove with the .lnk's exact command line (lnkprobe-style, no visible window) on the hidden desktop or a GL-capable hidden run: it gets past "Cannot initialize shaders". The real visible launch stays with the user ([installer-launchers-real-check](/tasks/installer-launchers-real-check.md)).

## Done when
The installer's launcher starts released 0.9.5 with the GL driver past shader setup when GemRB and the game are on different drives.
