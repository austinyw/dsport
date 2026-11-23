import GemRB
from ie_restype import RES_2DA
from AutodetectCommon import CheckFiles

# the converted Dark Sun game ships this marker table
if CheckFiles ((("dsmarker", "2da", RES_2DA),)):
	GemRB.AddGameTypeHint ("darksun", 120)
