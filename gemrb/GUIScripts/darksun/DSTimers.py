"""Real-time gameplay callbacks survive QuitGame and the next EnterGame."""
import GemRB


def Repeat(callback, milliseconds):
	# QuitGame deletes GC but only hides GAMEWIN. Probing the game logs a Runtime Error
	# even if the callback catches the Python exception.
	def while_playing():
		if GemRB.GetView("GC"):
			callback()

	GemRB.SetTimer(while_playing, milliseconds, -1)
