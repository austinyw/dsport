# Feature ideas and wishlist

Add ideas here any time, even while Claude is working. One bullet per idea; a short note is fine.
Claude reads this file at the start of each session and moves accepted items into PLAN.md §7.

Tags (optional): [ui] [rules] [content] [tools] [art] [ds2]

## Ideas
- [tools] Create a harness for calling the game which wraps around the game and provides you what you need to know automatically instead of only depending on log files. This can provide decision tree logic, dialogue choices and outcomes, state outcomes, visual results, etc. In fact, I would prefer these to be written and used to gather data, since these log files can be unwieldy and expensive token-wise to read.
- [tools] Create a debug tool that lets you instantly jump to scenes and decision points to test automatically, which should give you a default party, but can be passed parameter objects that auto-create specific parties or items or quest log, etc to be able to quickly test specific bugs or features
- [rules] Both GemRB and Dark Sun use D&D 2nd edition but they have a fairly different interpretation of rules. Where possible, these ports should use something closer to what Baldur's Gate 1 & 2 do. Dark Sun for example offers no choices in skill points when leveling up.
- [ui] Shops in the ports should use a UI more like Baldur's Gate 2 shops.
- [ui] The UI in general should look like a mix between the original and Baldur's Gate 2. Sidebars, action bar, hotkeys, etc.
- [ui] The Journal should keep track of important decisions and quests as in BG2.
- [rules] Dark Sun setting specific items/races/classes/etc should be ported over as they are. Dark Sun is slightly overtuned in terms of power, but also danger. The end result is that the game should be more deadly for uncareful players than Baldur's Gate
- [ui] There should be a Menu screen on startup that matches the original, though instead of simply text they should be interactible buttons like BG.
- [ui] A normal start and Play route should lead the player into creating all four characters for their party. This is how Icewind Dale does it, whereas BG just has you create a character.
- [art] What are the tools you have to create basic models of art from DS1? Do I need to install tools?
- [ds2] There must be an option to import characters from a completed DS1 game.
- [ui] Esc should pause and open a menu instead of blacking out the screen.

## Accepted (moved to PLAN.md)
- [tools] Game harness with structured results (session 3: `tools/harness.py`, PLAN §7 2b). Ideas items 1-2 stay listed above for their remaining parts.
- [tools] Jump to scenes with preset state (session 3: scenario `start` = area/pos/globals/items/actions; custom parties still open).
- [ui] Esc: the black-screen crash is fixed (DSEscGuard). Esc → pause + menu is still open; DSEscGuard._OnEsc is where it goes.
- [content] Jog by default (session 5): "Always Run" is on at game start (Game.EnterGame) and action.ids has RunToPoint. A walk/jog toggle in the UI is still open (GemRB.GameControlToggleAlwaysRun).

## Rejected / deferred (with reason)
-
