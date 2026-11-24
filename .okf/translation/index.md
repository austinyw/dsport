# Translation

* [Dialog translation](dialog-translation.md) - Turning GPL talk handlers and script-started dialogs into DLG state machines through plaintext .d sources.
* [GPL script translation](gpl-script-translation.md) - Translating Dark Sun GPL/MAS scripts into GemRB BCS (via BAF) and DLG (via .d) with symbolic execution.
* [GPL semantics](gpl-semantics.md) - Hard-won rules about GPL control flow, randomness and path explosion that the translator must respect.
* [Object triggers](object-triggers.md) - How GPL CREATE_*_TRIGGER registrations and their handlers run in GemRB.
* [Party position checks](party-position-checks.md) - GETXY and GETPARTY position tests translated into object-rectangle checks.
* [Script resumable handlers](script-resumable-handlers.md) - Long translated handlers are cut into resumable units tracked by P state globals.
* [Storage region teleports](storage-region-teleports.md) - TELEPORT into DS region 255 (storage) becomes DestroySelf when the object never returns.
* [Translator internals](translator-internals.md) - How the GPL translator turns talk handlers, MAS inits and trigger handlers into .d/.baf: symbolic execution, variables, guards, units, limits and current numbers.
