"""Quest journal: key DS1 flag writes add a GemRB journal entry, as BG2 does (task journal-quest-tracking).

DS1 has no journal. The text below is new content, not DS1's; it goes into strings.tra like any
translated string. GemRB's global script (bafbuild.REST_SCRIPT, BALDUR.BCS) runs every AI update, so one
block per entry there watches the flag, wherever it is set (a dialog, an area script, a handler):

    IF Global(<var>,"GLOBAL",<value>)  !Global(<seen>,"GLOBAL",1)
    THEN AddJournalEntry(<strref>,<section>)  SetGlobal(<seen>,"GLOBAL",1)  Continue()

Game::AddJournalEntry ignores an entry already in that section, but the seen flag keeps the block from
firing every update. Sections (Game.h JournalSection): 0 main, 1 quest (unsolved), 2 done (solved).
An entry with `solves` also moves the earlier entry (key) to the done section (SetQuestDone).

Flag meanings come from the translated dialogs (work/ds1/src/dlg/*.d): check the text around the
SetGlobal before adding an entry."""

SECTIONS = {'main': 0, 'quest': 1, 'done': 2}

# key: stable id (the seen flag is JQ<key>); var/value: the DS flag write that adds the entry
ENTRIES = [
    {'key': 'GEM1', 'var': 'GF028', 'value': 1, 'section': 'quest',
     # G00503A3 (arena prisoner 318, region 2A) s13/s19: "Where is the gem?" -> @13
     'text': 'The Hidden Gem\n\nSemyon, a prisoner tied up in the arena, says a gem is hidden in one of the '
             'grain pots: in the kitchen, in the storage room, or near the fountain.'},
]


def seen_var(e):
    return f'JQ{e["key"]}'


def blocks(ctx, entries=ENTRIES):
    """BAF text of the journal blocks for the global script; registers each text in ctx.tra
    (call before strings.tra is written)."""
    by_key = {e['key']: e for e in entries}
    out = [f'// Quest journal: {len(entries)} entries (translate/journal.py)\n']
    for e in entries:
        acts = [f'AddJournalEntry({ctx.string_ref(e["text"])},{SECTIONS[e["section"]]})']
        if e.get('solves'):
            acts.append(f'SetQuestDone({ctx.string_ref(by_key[e["solves"]]["text"])})')
        acts += [f'SetGlobal("{seen_var(e)}","GLOBAL",1)', 'Continue()']
        out.append(f'IF\n  Global("{e["var"]}","GLOBAL",{e["value"]})\n  !Global("{seen_var(e)}","GLOBAL",1)\n'
                   f'THEN\n  RESPONSE #100\n' + ''.join(f'    {a}\n' for a in acts) + 'END\n')
    return '\n'.join(out)
