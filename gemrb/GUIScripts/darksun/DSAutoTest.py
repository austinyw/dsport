# Dark Sun port: scripted smoke test, enabled by DSAutoTest=1 in the cfg.
# Logs area info, walks the party through a scripted route, then quits cleanly (flushes the log).
import GemRB

Step = [0]
# jump to region 0x29 near its east exit, then walk into the exit (leads back to the arena D1RG2A)
Jump = None
Points = [(2100, 1060), 'ActionOverride("DS318",StartDialogNoSet(Player1))', None, 'ProbeDialog',
          'PressContinue', None, 'ProbeDialog', 'PressContinue', None, 'ProbeDialog']

def Log(msg):
	print("[DSAutoTest] " + msg)

def ProbeDialog():
	"""Log the dialog UI state: continue/end window, its button, the message text tail."""
	import GUIWORLD
	cw = getattr(GUIWORLD, "ContinueWindow", None)
	Log("probe: ContinueWindow=%r" % (cw,))
	if cw:
		b = cw.GetControl(0)
		Log("probe: button visible=%r frame=%r window frame=%r" % (b.IsVisible(), b.GetFrame(), cw.GetFrame()))
	msg = GemRB.GetView("MSGWIN")
	if msg:
		Log("probe: MSGWIN frame=%r" % (msg.GetFrame(),))
	mta = GemRB.GetView("MTA")
	if mta:
		t = mta.QueryText()
		Log("probe: MTA tail=%r" % (t[-300:],))
	Log("probe: DialogOption=%r DialogChoose=%r" % (GemRB.GetVar("DialogOption"), GemRB.GetVar("DialogChoose")))

def PressContinue():
	"""Press the continue/end button the way a click would."""
	import GUIWORLD
	Log("press continue")
	GUIWORLD.CloseContinueWindow()

def Start():
	GemRB.SetTimer(Tick, 3000, 20)

def Tick():
	i = Step[0]
	Step[0] += 1
	try:
		info = GemRB.GetAreaInfo()
		Log("tick %d area %s view %d,%d" % (i, info["CurrentArea"], info["PositionX"], info["PositionY"]))
		from GUIDefines import SF_CENTERONACTOR, OP_OR
		GemRB.GameControlSetScreenFlags(SF_CENTERONACTOR, OP_OR)
		if i == 0 and Jump:  # optional area jump
			Log("jump to %s %d,%d" % Jump)
			GemRB.ExecuteString('LeaveArea("%s",[%d.%d],0)' % Jump, 1)
			return
		if not Jump:
			i += 1
		if i <= len(Points):
			if Points[i - 1] is None:
				return
			fn = globals().get(Points[i - 1]) if isinstance(Points[i - 1], str) else None
			if callable(fn):  # a step naming a function in this module (ProbeDialog, PressContinue)
				fn()
				return
			if isinstance(Points[i - 1], str):
				Log("player action: " + Points[i - 1])
				GemRB.ExecuteString(Points[i - 1], 1)
				return
			x, y = Points[i - 1]
			Log("move party to %d,%d" % (x, y))
			for pc in range(1, GemRB.GetPartySize() + 1):
				GemRB.ExecuteString("MoveToPoint([%d.%d])" % (x, y), pc)
			return
	except Exception as e:
		Log("error: %r" % (e,))
		if i <= len(Points):
			return
	Log("done, quitting")
	GemRB.Quit()
