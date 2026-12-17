# Dark Sun port: a DS2 new game with the party of a DS1 save (task ds2-import-ds1-party).
#
# DS2 ships CHARTRAN.EXE for this; what it carries over (character-rules.md "DS1 party import"), and the port:
#   kept as they are: stats, race, classes, levels, XP, HP (current too), THAC0, saves, psionic powers and ranks
#       (no level cap: DS1's cap is below DS2's); in the port also proficiency stars, thief skills, face, voice
#   spells: the DS2 spell of the same name (dsd1spel.2da, tools/ds1import.py); one DS2 lacks is dropped
#   items: the DS2 object ITEMS.BIN names (dsd1item.2da); any other becomes its DS1 value in money
#   DS1's party gold does not come along; DS2's own start gold stays
#
# The save is read from DS1's game, whose folders the DS2 cfg names (build_game.write_cfgs: DS1SavePath,
# DS1GamePath). Each member's CRE (embedded in the save's darksun.gam) is rewritten as a clean CRE, like a pregen's:
# only the proficiency effects stay (CreatePlayer applies the kit's CLAB effects again), no spells (learned below).
# It goes through GemRB's cache folder, a live resource source, for CreatePlayer.
import os
import re
import struct
import GemRB
from GUIDefines import *
from ie_stats import IE_SEX

CRE_HEADER = 0x2D4
PC_SIZE = 0x160                    # a GAM V2.x party record
FX_PROFICIENCY = 233
SLOTS = 38                         # item slot words before the selected weapon and its header
WEAPON_WORD = 9
CRE_NAME = "DSIMP%d"               # the CRE and script name of slot n (not DSPGpm: DSRecord.PregenOrder)


def _cfg(key):
	import DSOptions
	return DSOptions.ReadCfg().get(key.lower(), "")


def _str(b):
	return b.split(b"\0")[0].decode("latin1")


def _resref(name):
	return name.encode("latin1")[:8].ljust(8, b"\0")


def _file(folder, name):
	"""Path of file `name` in `folder` in any case (Linux), or None."""
	try:
		return next((os.path.join(folder, f) for f in os.listdir(folder) if f.lower() == name.lower()), None)
	except OSError:
		return None


def Saves():
	"""-> [(save name, GAM path)] of DS1's saves, newest first."""
	root = os.path.join(_cfg("DS1SavePath"), "save") if _cfg("DS1SavePath") else ""
	out = []
	if not os.path.isdir(root):
		return out
	for d in os.listdir(root):
		m = re.match(r"(\d+)-(.+)$", d)
		gam = m and _file(os.path.join(root, d), "darksun.gam")
		if gam:
			out.append((os.path.getmtime(gam), int(m.group(1)), m.group(2), gam))
	return [(name, gam) for _t, _n, name, gam in sorted(out, reverse=True)]


def Members(gam):
	"""-> the party of a save's GAM: [{name, voice, cre}] in party order. [] when it cannot be read."""
	try:
		with open(gam, "rb") as f:
			d = f.read()
		if d[:6] != b"GAMEV2":
			raise ValueError("not a GAM V2.x")
		off, count = struct.unpack_from("<II", d, 0x20)
		out = []
		for i in range(count):
			r = d[off + i * PC_SIZE:off + (i + 1) * PC_SIZE]
			order, = struct.unpack_from("<H", r, 2)
			pos, size = struct.unpack_from("<II", r, 4)
			cre = d[pos:pos + size]
			if cre[:8] != b"CRE V1.0" or len(cre) != size:
				raise ValueError("party member %d has no CRE V1.0" % i)
			out.append((order, {"name": _str(r[0xC0:0xE0]), "voice": _str(r[0x158:0x160]), "cre": cre}))
		return [m for _o, m in sorted(out, key=lambda x: x[0])]
	except (OSError, ValueError, struct.error) as e:
		print("[DSImportParty] cannot read %s: %s" % (gam, e))
		return []


def Describe(member):
	"""-> the party picker's line for a member: name, class and levels."""
	cre = member["cre"]
	T = GemRB.LoadTable("classes")             # CommonTables is not loaded on the start menu
	row = T.GetRowName(T.FindValue("ID", cre[0x273]))
	if struct.unpack_from("<I", cre, 0x244)[0] and row == "FIGHTER":
		name = "Gladiator"         # the only kit the port has
	else:
		name = GemRB.GetString(T.GetValue(row, "NAME_REF", GTV_INT))
	levels = [str(x) for x in cre[0x234:0x237] if x]
	return "%s, %s %s" % (member["name"], name, "/".join(levels))


def _table(name):
	"""-> {row name: first column} of a conversion table."""
	T = GemRB.LoadTable(name)
	return {T.GetRowName(i).upper(): T.GetValue(i, 0, GTV_STR).upper() for i in range(T.GetRowCount())}


def _values():
	"""-> {DS1 item: its DS1 value} from the DS1 game's dsitems.2da (tools/items.py)."""
	path = _file(os.path.join(_cfg("DS1GamePath"), "override"), "dsitems.2da") if _cfg("DS1GamePath") else None
	if not path:
		print("[DSImportParty] no DS1 dsitems.2da: items DS2 does not know bring no money")
		return {}
	with open(path, encoding="latin1") as f:
		lines = [l.split() for l in f.read().splitlines()[2:]]
	col = lines[0].index("VALUE") + 1
	return {l[0].upper(): int(l[col]) for l in lines[1:] if len(l) > col}


def Convert(cre, slot, itemmap, values, portraits):
	"""-> (the member's CRE for DS2, [known spell resrefs of DS1], money for the items DS2 does not know)."""
	ks, kn, _mi, _mn, _ms, _msn, sl, it, itn, ef, efn = struct.unpack_from("<11I", cre, 0x2A0)
	known = [_str(cre[ks + 12 * k:ks + 12 * k + 8]).upper() for k in range(kn)]
	b = bytearray(cre[:CRE_HEADER])
	struct.pack_into("<I", b, 0x20, 0)                          # no state (dead, poisoned...) comes along
	struct.pack_into("<H", b, 0x24, max(1, struct.unpack_from("<H", b, 0x24)[0]))
	struct.pack_into("<ii", b, 0x08, -1, -1)                    # DS1 strrefs: SetPlayerName names the PC
	struct.pack_into("<100i", b, 0xA4, *[-1] * 100)             # so are the sound lines (SetPCVoice)
	b[0x280:0x2A0] = (CRE_NAME % slot).encode("ascii").ljust(32, b"\0")
	b[0x2CC:0x2D4] = bytes(8)                                   # dialog
	face = _str(b[0x3C:0x44]).upper()
	if face[:-1] not in portraits:                              # a build without DS1's faces
		sex = b[0x275]
		T = GemRB.LoadTable("pictures")
		same = [p for p in portraits if T.GetValue(p, "GENDER", GTV_INT) == sex] or list(portraits)
		if same:
			b[0x34:0x3C], b[0x3C:0x44] = _resref(same[0] + "S"), _resref(same[0] + "L")

	slots = list(struct.unpack_from("<%dh" % SLOTS, cre, sl))
	items, money = [], 0
	for w, k in enumerate(slots):
		slots[w] = -1
		if not 0 <= k < itn:
			continue
		rec = cre[it + 20 * k:it + 20 * k + 20]
		res = _str(rec[:8]).upper()
		if res in itemmap:
			slots[w] = len(items)
			items.append(_resref(itemmap[res]) + rec[8:])
		else:
			money += values.get(res, 0)
	size = 264 if b[0x33] else 48                               # EFF V2 or V1 blocks
	effects = []
	for k in range(efn):
		e = cre[ef + size * k:ef + size * (k + 1)]
		if struct.unpack_from("<I" if size == 264 else "<H", e, 8 if size == 264 else 0)[0] == FX_PROFICIENCY:
			effects.append(e)

	end = CRE_HEADER
	for_slots = struct.pack("<%dh" % SLOTS, *slots)
	for_slots += struct.pack("<hh", *((0, 0) if slots[WEAPON_WORD] >= 0 else (1000, 0)))   # 1000 = the fist
	at_items = end + len(for_slots)
	at_effects = at_items + 20 * len(items)
	struct.pack_into("<11I", b, 0x2A0, end, 0, end, 0, end, 0, end, at_items, len(items), at_effects, len(effects))
	return bytes(b) + for_slots + b"".join(items) + b"".join(effects), known, money


def _ranks(gam):
	"""-> {DSPR<slot>_<power>: rank - 1}: the power ranks among the save's globals (DSPsionics.RANK_VAR)."""
	with open(gam, "rb") as f:
		d = f.read()
	off, count = struct.unpack_from("<II", d, 0x38)
	out = {}
	for i in range(count):
		v = d[off + 84 * i:off + 84 * (i + 1)]
		name = _str(v[:32]).upper()
		if re.match(r"DSPR\d_\d+$", name):
			out[name] = struct.unpack_from("<i", v, 0x28)[0]
	return out


def Create(gam):
	"""Make the save's party the new game's party (SetupGame.py). -> the number of members (0: unreadable save)."""
	import DSCharGenRules
	import DSSpellbook
	import SetupGame
	members = Members(gam)[:4]
	if not members:
		return 0
	cache = _cfg("CachePath")
	itemmap, spellmap, values = _table("dsd1item"), _table("dsd1spel"), _values()
	portraits = DSCharGenRules.GetPortraits()
	total = 0
	for slot, m in enumerate(members, 1):
		cre, known, money = Convert(m["cre"], slot, itemmap, values, portraits)
		path = os.path.join(cache, (CRE_NAME % slot).lower() + ".cre")
		with open(path, "wb") as f:
			f.write(cre)
		GemRB.CreatePlayer(CRE_NAME % slot, slot | 0x8000)   # exportable
		os.remove(path)
		GemRB.SetPlayerName(slot, m["name"], 0)
		SetupGame.WieldCREWeapons(slot)
		DSCharGenRules.SetPCVoice(slot, m["voice"])
		lost = []
		for spl in known:
			new = spl if spl.startswith("DSPS") else spellmap.get(spl)   # a power has DS1's id in both games
			if not new or GemRB.LearnSpell(slot, new, 0):        # nonzero: not learned (no such SPL in this build)
				lost.append(spl)
		DSSpellbook.SetupSlots(slot)
		total += money
		print("[DSImportParty] %d %s: %d spells and powers (without %s), %d for unknown items" % (
			slot, m["name"], len(known) - len(lost), lost, money))
	for var, rank in _ranks(gam).items():
		GemRB.SetGlobal(var, "GLOBAL", rank)
	if total:
		GemRB.GameSetPartyGold(GemRB.GameGetPartyGold() + total)
	return len(members)
