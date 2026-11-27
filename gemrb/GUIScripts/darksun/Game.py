import GemRB

def UseOwnGameCheck():
	"""GUIScripts/Main.py imports the generic GameCheck before GemRB puts GUIScripts/darksun on sys.path, so
	our GameCheck.py (darksun counts as the demo) never loaded. Reload it in place: every module that did
	'import GameCheck' shares the module object and sees our functions."""
	import importlib, os, GameCheck
	if os.path.basename(os.path.dirname(GameCheck.__file__)).lower() != "darksun":
		importlib.reload(GameCheck)

UseOwnGameCheck()

def UseOwnStore():
	"""The engine opens a store with GUISTORE.OpenStoreWindow, and the generic GUISTORE.py shadows a
	darksun copy (same path order as GameCheck). Register DSStore as GUISTORE instead."""
	import sys, DSStore
	sys.modules["GUISTORE"] = DSStore

UseOwnStore()

def EnterGame():
	from GameCheck import MAX_PARTY_SIZE
	GemRB.GameSetPartySize(MAX_PARTY_SIZE)
	GemRB.GameSetProtagonistMode(1)
	# jog by default (user idea .okf/ideas/jog-by-default.md: walking is painfully slow); GameControl reads this when it is created,
	# after EnterGame. Needs RunToPoint in action.ids (tools/gen_ids.py EXTRA_ACTIONS).
	GemRB.SetVar("Always Run", 1)

	import MessageWindow
	MessageWindow.OnLoad()
	GemRB.GamePause (0, 0)

	import DSDialogUI
	DSDialogUI.Install()

	import DSEscGuard
	DSEscGuard.Install()

	if GemRB.GetVar("DSHarness"):
		import DSHarness
		DSHarness.Start()
	elif GemRB.GetVar("DSAutoTest"):
		import DSAutoTest
		DSAutoTest.Start()

def GameExpansion():
	pass
