import GemRB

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
