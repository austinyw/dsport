# Dark Sun port: dialog continue/end button placement.
#
# GUIWORLD.OpenDialogButton positions the continue window once, in DialogStarted, from the message
# window's frame at that moment. With our 1024x768 layout the message window is resized for dialog
# afterwards, so the continue window ended up at y=768 (off screen): the dialog seemed stuck.
# The core calls GUIWORLD.OpenContinueMessageWindow / OpenEndMessageWindow by name each time a
# button is needed, so wrapping them lets us re-anchor the window to the message window's
# bottom edge every time.
import GemRB
import GUIWORLD

_orig = {}


def _place():
	cw = GUIWORLD.ContinueWindow
	msg = GemRB.GetView("MSGWIN")
	if not cw or not msg:
		return
	f = msg.GetFrame()
	h = cw.GetFrame()['h']
	cw.SetPos(f['x'], f['y'] + f['h'] - h)


def _wrap(name):
	def wrapped():
		_place()
		_orig[name]()
	return wrapped


def Install():
	for name in ("OpenContinueMessageWindow", "OpenEndMessageWindow"):
		if name not in _orig:
			_orig[name] = getattr(GUIWORLD, name)
			setattr(GUIWORLD, name, _wrap(name))
