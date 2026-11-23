import GemRB

def EnterGame():
	from GameCheck import MAX_PARTY_SIZE
	GemRB.GameSetPartySize(MAX_PARTY_SIZE)
	GemRB.GameSetProtagonistMode(1)

	import MessageWindow
	MessageWindow.OnLoad()
	GemRB.GamePause (0, 0)

	import DSDialogUI
	DSDialogUI.Install()

	import DSEscGuard
	DSEscGuard.Install()

	if GemRB.GetVar("DSAutoTest"):
		import DSAutoTest
		DSAutoTest.Start()

def GameExpansion():
	pass
