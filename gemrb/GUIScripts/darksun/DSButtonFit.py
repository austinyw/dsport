# Dark Sun port: BTNHOR fitted to a script-made button (task ds-menu-option-box-borders).
#
# GemRB draws a button's BAM frame from its top-left corner, clipped to the button: the demo's 279x50 BTNHOR
# lost its right and bottom edges on every smaller button. The build (tools/btnfit.py) writes BH<www><hh>, BTNHOR
# cut to that size with all four edges, for each CHU button size and btnfit.RUNTIME_SIZES, and points the CHU
# buttons at them; SetSprites does the same for a button made at run time, BTNHOR when the build made no BAM
# of its size.
import GemRB
from ie_restype import RES_BAM


def Name(w, h):
	return "BH%03d%02d" % (w, h)


def SetSprites(btn, cycle, up, down, sel, dis):
	f = btn.GetFrame()
	bam = Name(f["w"], f["h"])
	btn.SetSprites(bam if GemRB.HasResource(bam, RES_BAM) else "BTNHOR", cycle, up, down, sel, dis)
	return bam
