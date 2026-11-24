# Update Log

## 2026-11-23

- **Creation**: [Dark Sun port to GemRB](/project/darksun-port-project.md), opens the project scope: port DS1 and DS2 to GemRB because the original SSI engine is not compatible with it (from session: "Porting Dark Sun to GemRB"). Sources: `session-a8a6b7a9-76f6-4076-859e-9e21fd04e81d.jsonl-6`
- **Creation**: [Combat model](/decisions/combat-model.md), records the user's choice of real-time-with-pause combat and stubbed magic so the port can move before the real systems exist. Sources: `session-a8a6b7a9-76f6-4076-859e-9e21fd04e81d.jsonl-221`
- **Creation**: [Play-test harness](/testing/play-test-harness.md), gives the port an automated way to check translated behavior in the running engine instead of human play and log reading. Sources: `session-a8a6b7a9-76f6-4076-859e-9e21fd04e81d.jsonl-1435`
- **Creation**: [GPL script translation](/translation/gpl-script-translation.md), carries the user's choice to translate GPL scripts to native BCS/DLG so the output stays hand-editable. Sources: `session-a8a6b7a9-76f6-4076-859e-9e21fd04e81d.jsonl-1733`
- **Creation**: [Dialog translation](/translation/dialog-translation.md), records the dialog half of the GPL translation chosen by the user (GPL talk handlers to GemRB DLG). Sources: `session-a8a6b7a9-76f6-4076-859e-9e21fd04e81d.jsonl-1733`
- **Creation**: [Plaintext sources pipeline](/pipeline/plaintext-sources-pipeline.md), formalizes the extract-then-compile route the user asked for, so every generated text is editable plaintext and a game owner can rebuild from their own copy. Sources: `session-a8a6b7a9-76f6-4076-859e-9e21fd04e81d.jsonl-2565`
- **Creation**: [Project planning docs](/project/project-planning-docs.md), gives each session a written state to resume from (plan, ideas file, reference notes), since context is lost between sessions. Sources: `session-a8a6b7a9-76f6-4076-859e-9e21fd04e81d.jsonl-2565`
- **Creation**: [GemRB custom GameType](/engine/gemrb-custom-gametype.md), gives GemRB a game type it can load by name for the port, instead of patching the engine. Sources: `git-36a672af2973a26915368f1971f0ea82423d4fef`
- **Creation**: [Area conversion](/conversion/area-conversion.md), area load-time behavior has to move into area scripts and regions, since GemRB has no region MAS chunk. Sources: `git-36a672af2973a26915368f1971f0ea82423d4fef`
- **Creation**: [Actor conversion](/conversion/actor-conversion.md), actors must exist as GemRB creatures before areas and scripts can place or create them. Sources: `git-36a672af2973a26915368f1971f0ea82423d4fef`
- **Creation**: [Infinity Engine binary formats](/conversion/ie-binary-formats.md), the build needs native IE file writers so GemRB can load converted Dark Sun data. Sources: `git-36a672af2973a26915368f1971f0ea82423d4fef`
- **Creation**: [GFF container format](/conversion/gff-container-format.md), the Dark Sun data is stored in GFF, so every conversion starts from a reader for it. Sources: `git-36a672af2973a26915368f1971f0ea82423d4fef`
- **Creation**: [GemRB id tables](/engine/gemrb-id-tables.md), the engine resolves names and actions through these tables, and the demo defaults were too small for translated scripts. Sources: `git-36a672af2973a26915368f1971f0ea82423d4fef`
- **Creation**: [TRA string tables](/pipeline/tra-string-tables.md), keeps all translated text as an editable plaintext table that is mapped to TLK strrefs at build time. Sources: `git-cdefbc4c26f72646f66298e615b08122996bfce6`
- **Creation**: [Dialog verification tools](/testing/dialog-verification-tools.md), lets dialog refactors and translator changes be verified mechanically. Sources: `git-cdefbc4c26f72646f66298e615b08122996bfce6`
- **Creation**: [Dialog continue window](/engine/dialog-continue-window.md), the stock continue button was off screen at the target resolution, so each open must be re-anchored. Sources: `git-3f8fc60839623bd540c175062f83baf27e7c63e2`
- **Creation**: [Dialog evaluation order](/engine/dialog-evaluation-order.md), explains why pending writes must survive widening and why a stale-read linter exists. Sources: `git-5d916e75809e63a942dc104bab36cdd7ab36e68f`
- **Creation**: [Dialog path tracing](/testing/dialog-path-tracing.md), lets a user's play-test show which dialog branches were taken, since the log only holds variable writes. Sources: `git-df9ac586bc25f6ecca5b6e53d6a2dde0809cae95`
- **Creation**: [Esc guard](/engine/esc-guard.md), stops the crash the user hit when pressing Esc during play. Sources: `git-b46b2d5cb305b941a6084e5bb65e59fa6d906347`
- **Creation**: [Prisoner freeing](/gameplay/prisoner-freeing.md), first end-to-end scenario: a real quest sequence used to prove translated dialogs and scripts work in the engine. Sources: `git-e12aaa1b63942bd753783414ed1ffeb8124188c3`
- **Creation**: [BAF compiler](/pipeline/baf-compiler.md), the translator emits plaintext BAF, so a compiler to GemRB's binary BCS is needed (the user asked for it as the next task). Sources: `git-fde24901bd74374c685fedaae87362e1698071c3`
- **Creation**: [GemRB script execution](/engine/gemrb-script-execution.md), the generated scripts only behave if their structure respects these engine semantics. Sources: `git-3f87f93a6ec0df06bc6b53aee94492e68d0b2a44`

## 2026-11-24

- **Creation**: [Object triggers](/translation/object-triggers.md), DS scripts register triggers at run time; GemRB needs them re-expressed as globals, regions and dispatch scripts. Sources: `git-c4180e82e4d6d14f89b3f18a337b137081109b88`
- **Creation**: [Arena opening](/gameplay/arena-opening.md), the first scripted multi-stage scene, used to prove script-started dialogs and area scripts together. Sources: `git-063e0df07b1d35ca783acaad92e75817828b5b41`
- **Creation**: [Script resumable handlers](/translation/script-resumable-handlers.md), long GPL handlers exceed what one GemRB block pass can do, so they must resume from saved state. Sources: `git-063e0df07b1d35ca783acaad92e75817828b5b41`
- **Creation**: [Party position checks](/translation/party-position-checks.md), GemRB has no cell-position test, so DS position conditions become rectangle checks on a known object. Sources: `git-fa22e60f895f403270db61a4e5cccd0b94f53281`
- **Creation**: [New game start](/gameplay/new-game-start.md), the new game must start inside the arena pen for the opening scene to trigger correctly. Sources: `git-fa22e60f895f403270db61a4e5cccd0b94f53281`
- **Creation**: [Click interaction model](/decisions/click-interaction-model.md), records the user's chosen interaction model so USE/LOOK/TALK all work under GemRB's single click. Sources: `git-b2d90a8571082e81dd9874820cad78d59b14f9af`
- **Creation**: [Allegiance and hostility](/gameplay/allegiance-hostility.md), the translator left these actions as TODOs; they are mapped to the GemRB actions that do the same job. Sources: `git-841ddc15a907cf6cb32c00f4fc173ba775c5c456`
- **Creation**: [Movement run mode](/gameplay/movement-run-mode.md), walking was too slow for play, so jog is the default. Sources: `git-841ddc15a907cf6cb32c00f4fc173ba775c5c456`
- **Creation**: [Storage region teleports](/translation/storage-region-teleports.md), safely removes objects the original game parked in storage, cutting teleport TODOs. Sources: `git-7db525ea6010c1b3bdfe8126aded98f52b4ab5ad`
- **Creation**: [Creature dialogue](/gameplay/creature-dialogue.md), a click on a creature must run its USE/LOOK handler, and GemRB only exposes one click that starts a dialog. Sources: `git-6afee7b2250c8266b2fab070780236fca2cd3374`
- **Creation**: [Item conversion](/conversion/item-conversion.md), opens the items stage: BG2 quests gate replies on holding an item, so USEWITH is routed through dialogue. Sources: `session-24741933-6db6-4803-9c9f-581007d2c142.jsonl-4954`
- **Backfill**: reconstructed from 38 live events (51 extracted) by okf-backfill/0.12.0
