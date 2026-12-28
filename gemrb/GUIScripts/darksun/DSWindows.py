# Dark Sun port: one window at a time, and Esc closes the one in front (task ui-hide-and-clay, from Game 3's G3Windows).
#
# The console's menu buttons stay live while a window is open. Without this the journal, record, spellbook and inventory
# piled up, and Esc, which DSEscGuard gets before any window does, opened the game menu on top of them.
import GemRB


def _module(name, fn="Close"):
	return lambda: getattr(__import__(name), fn)()


def _top():
	import GUICommonWindows
	GUICommonWindows.CloseTopWindow()


def _abilities():
	# on the next tick: closed inside a button's press, the next attack click did nothing (DSActionBar.Abilities)
	import DSActionBar
	GemRB.SetTimer(DSActionBar.CloseAbilities, 1, 0)


# in front first: (window alias, the menu buttons (DSMenuButtons) that toggle it, how to close it)
WINDOWS = (
	("DSKEYS", (), _module("DSHotkeys", "CloseList")),
	("WIN_NOTE", (), _module("DSNote")),
	("DSABIL", ("psionics",), _abilities),
	("WIN_LVLUP", (), _module("DSLevelUp")),
	("WIN_JRNL", ("journal",), _module("DSJournal")),
	("WIN_REC", ("record",), _module("DSRecord")),
	("WIN_SPELLBOOK", ("spells",), _module("DSSpellbook")),
	("WIN_TOP", ("inventory", "map"), _top),
)


def CloseTop():
	"""Close the window in front; -> False when none is open."""
	for alias, _, close in WINDOWS:
		if GemRB.GetView(alias):
			close()
			return True
	return False


def CloseOthers(key=None):
	"""Before menu button `key` opens (or closes) its own window: close the others."""
	for alias, keys, close in WINDOWS:
		if key not in keys and GemRB.GetView(alias):
			close()
