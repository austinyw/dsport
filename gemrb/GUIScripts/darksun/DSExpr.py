# Dark Sun port: GPL expressions computed at run time (task gpl-runtime-expressions).
#
# GemRB's scripts cannot put an engine value (a cell, a distance, an ability score, a product) into a variable. The
# translator (tools/translate/runtime.py) writes such an expression as text into the TLK and emits
#   SaveObjectLocation("GLOBALDSX0","",<object>) one per object whose place the expression reads (preset to -1)
#   GetStat("GLOBALDSX1",<object>,<stat>)       one per stat it reads (0 when the object is not there)
#   SetToken("DSOP",@text)  SetGlobal("EnginInMaze","GLOBAL",1)  FixEngineRoom()
# FixEngineRoom is the one stock action that calls Python (Maze.CustomizeArea), at once. The value goes into the
# global DSOV; the script copies it from there. A failed expression gives 0 and one [DSExpr] line in the log.
#
# Copies that share a name are taken one by one: each is renamed once its place is read, and gets the name back after
# the call (runtime._Encoder.copies).
#
# Text form: name(arg,...), integers and bare words. No '<' (a token in TLK text).
import random

import GemRB
from GUIDefines import GTV_STR

RESULT = "DSOV"
ABSENT = 999          # DS's RANGE to an object that is not in the region
CELL = 16             # original pixels per DS cell


class ExprError(Exception):
	pass


# ---------------------------------------------------------------- text -> tree

def Parse(text):
	tree, end = _node(text, 0)
	if end != len(text):
		raise ExprError("text after the expression: " + text[end:])
	return tree


def _node(s, i):
	j = i
	while j < len(s) and s[j] not in "(),":
		j += 1
	word = s[i:j]
	if not word:
		raise ExprError("empty word at %d in %s" % (i, s))
	if j < len(s) and s[j] == "(":
		args, j = [], j + 1
		while s[j:j + 1] != ")":
			arg, j = _node(s, j)
			args.append(arg)
			if s[j:j + 1] == ",":
				j += 1
			elif s[j:j + 1] != ")":
				raise ExprError("no closing bracket in " + s)
		return (word, args), j + 1
	try:
		return int(word), j
	except ValueError:
		return word, j


# ---------------------------------------------------------------- the engine

def Signed(v):
	v &= 0xFFFFFFFF
	return v - (1 << 32) if v & 0x80000000 else v


def Global(name):
	return Signed(GemRB.GetGameVar(name))


def _point(k):
	"""Area pixels of captured object k, None when it was not there (the preset -1 stands)."""
	v = GemRB.GetGameVar("DSX%d" % k) & 0xFFFFFFFF
	return None if v == 0xFFFFFFFF else (v & 0xFFFF, v >> 16)


_table = {}           # of the party's area: s_<area>.2da (tools/cellmap.py)
_place = []           # [_where()] of the expression now being evaluated


def _where():
	"""(the party's area, is it the engine's current one). While the party arrives somewhere, the new area's script runs
	with the area it left still the current one: that one's cells would be wrong (ds1_teleport_computed_cell)."""
	if not _place:
		area = GemRB.GetCurrentArea()
		here = GemRB.EvaluateString('AreaCheckObject("%s",Player1)' % area, True)
		if not here:
			t = GemRB.LoadTable("s_areas", True, True)
			for r in range(t.GetRowCount() if t else 0):
				name = t.GetRowName(r)
				if GemRB.EvaluateString('AreaCheckObject("%s",Player1)' % name, True):
					area = name
					break
		_place.append((area.lower(), bool(here)))
	return _place[0]


def _row(name):
	"""Row `name` of the cell table of the party's area, "" when it has none."""
	area = _where()[0]
	if _table.get("area") != area:
		_table.clear()
		_table["area"] = area
		t = GemRB.LoadTable("s_" + area, True, True)
		if t:
			for r in range(t.GetRowCount()):
				_table[t.GetRowName(r).upper()] = t.GetValue(r, 0, GTV_STR)
	return _table.get(name, "")


def _cells(row):
	return [tuple(int(v) for v in c.split(".")) for c in _row(row).split(",") if c]


def _in_cells(p, x0, y0, scale, iso_height=None):
	"""Area pixels -> DS cell. The table goes first: the expression has the area it was translated for, while a dialog
	can run in others and a sub-area has its own corner."""
	if iso_height is not None:
		# areaproj.Proj.from_px for the Queen's fixed area, before the flat AT override.
		diff = p[0] - iso_height * scale
		total = 2 * p[1]
		return ((total + diff) // (2 * scale) + x0) // CELL, ((total - diff) // (2 * scale) + y0) // CELL
	at = _row("AT")
	if at:
		x0, y0, scale = (int(v) for v in at.split("."))
	return (p[0] // scale + x0) // CELL, (p[1] // scale + y0) // CELL


def _cell(k, x0, y0, scale):
	p = _point(k)
	return None if p is None else _in_cells(p, x0, y0, scale)


def _there(name):
	"""The actor `name` is in the area: not dead, and not hidden in storage (a TELEPORT to region 255). While the party
	arrives, a name can't be looked up from here (it would be sought in the area left): its captured place stands."""
	if not _where()[1]:
		return True
	return GemRB.EvaluateString('InMyArea("%s")' % name, True) \
		and not GemRB.EvaluateString('StateCheck("%s",2048)' % name, True) \
		and GemRB.EvaluateString('IsActive("%s")' % name, True)


def _objects(e, *geometry):
	"""[(cell, area pixels)] of the objects in of(...): <slot> (a creature that is there), o(<slot>,<name>) (one that may
	be dead, hidden or away), e(<oid>) (scenery: every place the region has it), n(<id>) (the object with a computed
	id), c(of(..),of(..)) (the match of the second that is nearest to the first)."""
	out = []
	for x in e[1]:
		if isinstance(x, tuple) and x[0] == "n":
			out += _by_id(Eval(x[1][0]), *geometry)
			continue
		if isinstance(x, tuple) and x[0] == "c":
			near, all_ = _objects(x[1][0], *geometry), _objects(x[1][1], *geometry)
			if near and all_:
				out.append(min(all_, key=lambda o: _distance(near[0][0], o[0])))
			continue
		if isinstance(x, tuple) and x[0] == "e":
			out += [(c, None) for c in _cells("O%d" % x[1][0])]
			continue
		k, name = x[1] if isinstance(x, tuple) else (x, None)
		p = _point(k)
		if p is not None and (name is None or _there(name)):
			out.append((_in_cells(p, *geometry), p))
	return out


def _within(name, x, y, feet):
	return GemRB.EvaluateString("NearLocation(%s,[%d.%d],%d)" % (name, x, y, feet), True)


def _edge(inside, lo, hi):
	"""The last step from lo (inside) towards hi (outside) that is still inside."""
	while abs(hi - lo) > 1:
		mid = (lo + hi) // 2
		if inside(mid):
			lo = mid
		else:
			hi = mid
	return lo


def _locate(name):
	"""Area pixels of the actor `name`, None when no such actor is there. No Python function tells them, but NearLocation
	(Triggers.cpp) is true in an ellipse round the actor, whose chords have their middle at its x and at its y."""
	x, y, far = 1, 1, 2048
	if not _within(name, x, y, far):
		return None
	feet = _edge(lambda r: _within(name, x, y, r), far, -1) + 8
	reach = 40 * feet + 400                # a foot is at most 16 pixels, the actor's circle a few more
	x = (_edge(lambda v: _within(name, v, y, feet), x, x - reach) + _edge(lambda v: _within(name, v, y, feet), x, x + reach)) // 2
	y = (_edge(lambda v: _within(name, x, v, feet), y, y - reach) + _edge(lambda v: _within(name, x, v, feet), y, y + reach)) // 2
	return x, y


def MetalPiles():
	"""DS1 wand Use. Check live heap names in increasing DS cell distance, once per use."""
	table = GemRB.LoadTable("dsmetal", True, True)
	if not table:
		return
	pending = {}
	for i in range(3):
		key = "MWPILE%d" % (i + 1)
		GemRB.SetGlobal(key, "GLOBAL", 0)
		pending[key] = table.GetValue(i, 0, GTV_STR).split(",")
	del _place[:]
	at = _row("AT")
	p = _locate("Player1")
	if not at or not p:
		return
	x0, y0, scale = map(int, at.split("."))
	cx, cy = _in_cells(p, x0, y0, scale)

	def squares(cell, origin, size):
		# Heap names use 16x12 squares. Attribute each square to the DS cell of its centre.
		start = (cell * CELL - origin) * scale
		first = (start + size // 2 - 1) // size
		stop = (start + CELL * scale + size // 2 - 1) // size
		return range(max(0, first), stop)

	for r in range(3, table.GetRowCount()):
		dx, dy = map(int, table.GetRowName(r).split("."))
		for x in squares(cx + dx, x0, 16):
			for y in squares(cy + dy, y0, 12):
				heap = '"heap_%d.%d"' % (x, y)
				if not _is("Exists(%s)" % heap):
					continue
				for key, items in list(pending.items()):
					if any(_is('Contains("%s",%s)' % (item, heap)) for item in items):
						GemRB.SetGlobal(key, "GLOBAL", int(table.GetValue(r, 0)))
						del pending[key]
				if not pending:
					return


def _by_id(oid, *geometry):
	"""... of the object whose id was computed: the party member, every placed copy (actors.instance_name: DS<oid>,
	DS<oid>_2, ...) or the scenery. Copies that scripts made share DS<oid>: the newest of them. DS has a region on one map,
	so those in another room of it count too, at their place, until they die or a script calls them away."""
	if oid <= 0:
		return []
	away = []
	if oid > PC:
		names = ["Player%d" % (oid - PC)]
	else:
		cells = _cells("O%d" % oid)
		if cells:
			return [(c, None) for c in cells]
		away = _away(oid)
		if not _where()[1]:
			if away:
				return [(c, None) for _name, c in away]
			raise ExprError("object %d while the party arrives" % oid)
		names = ["DS%d" % oid] + ["DS%d_%d" % (oid, k) for k in range(2, COPIES + 1)]
	out, here = [], set()
	for name in names:
		if oid > PC or _there(name):
			p = _locate(name if oid > PC else '"%s"' % name)
			if p is not None:
				out.append((_in_cells(p, *geometry), p))
				here.add(name)
	return out + [(c, None) for name, c in away if name not in here]


def _away(oid):
	"""[(name, cell)] of the creatures `oid` that stand in another room of the region (the table's A rows): not the dead,
	nor those a script elsewhere removed or moved (DSK<region>_<name>, tools/submap_rooms.py)."""
	region, out = _where()[0], []
	region = (region[4:6] if region[2:4] == "rg" else region[2:4]).upper()
	for c in _row("A%d" % oid).split(","):
		name, x, y = c.split(".") if c else ("", 0, 0)
		if name and Global("SPRITE_IS_DEAD" + name) <= 0 and Global("DSK%s_%s" % (region, name)) <= 0:
			out.append((name, (int(x), int(y))))
	return out


COPIES = 16            # placed copies of one creature that _by_id looks for


def _pairs(a, b, same, *geometry):
	"""The source (the first match of `a`) and `b`'s matches other than it, as DSUN.EXE's queries take them (1A0A).
	same: `a` may be one of the objects in `b`, under another name: the one at its very place is it."""
	a, b = _objects(a, *geometry), _objects(b, *geometry)
	if not a:
		return None, []
	if same:
		b = [o for o in b if not _same_place(a[0], o)]
	return a[0][0], [c for c, _p in b]


def _same_place(a, b):
	"""One place read twice: a captured one and one that _locate worked out can differ by a pixel or two, less than two
	creatures can."""
	(cell, p), (cell2, q) = a, b
	if p is None or q is None:
		return p is q and cell == cell2
	return max(abs(p[0] - q[0]), abs(p[1] - q[1])) <= 3


def _isqrt_up(n):
	"""DSUN.EXE 0898:000C: the smallest d with d * d >= n."""
	d = int(n ** 0.5)
	while d * d < n:
		d += 1
	while d and (d - 1) * (d - 1) >= n:
		d -= 1
	return d


# ---------------------------------------------------------------- evaluation

def _div(a, b):
	return int(a / b) if b else 0          # as core._ARITH: toward zero, x / 0 = 0


BINARY = {
	"add": lambda a, b: a + b, "sub": lambda a, b: a - b, "mul": lambda a, b: a * b, "div": _div,
	"and": lambda a, b: a & b, "or": lambda a, b: a | b, "clr": lambda a, b: a & ~b,
	"eq": lambda a, b: int(a == b), "ne": lambda a, b: int(a != b), "gt": lambda a, b: int(a > b),
	"lt": lambda a, b: int(a < b), "ge": lambda a, b: int(a >= b), "le": lambda a, b: int(a <= b),
	"land": lambda a, b: int(bool(a) and bool(b)), "lor": lambda a, b: int(bool(a) or bool(b))}


def Eval(e):
	if isinstance(e, int):
		return e
	if not isinstance(e, tuple):
		raise ExprError("bare word " + str(e))
	op, args = e
	if op in BINARY:                       # both sides run, as in the GPL machine (a RAND or call on the right too)
		a = Eval(args[0])
		return BINARY[op](a, Eval(args[1]))
	f = FUNCS.get(op)
	if f is None:
		raise ExprError("unknown function " + op)
	return f(*args)


def _cellx(k, x0, y0, scale):
	c = _cell(k, x0, y0, scale)
	return 0 if c is None else c[0]


def _celly(k, x0, y0, scale):
	c = _cell(k, x0, y0, scale)
	return 0 if c is None else c[1]


def _nx(e, *geometry):
	"""Cell of the first object of of(...); 0 when it is not there (as _cellx)."""
	at = _objects(e, *geometry)
	return at[0][0][0] if at else 0


def _ny(e, *geometry):
	at = _objects(e, *geometry)
	return at[0][0][1] if at else 0


def _range(j, k, x0, y0, scale):
	a, b = _cell(j, x0, y0, scale), _cell(k, x0, y0, scale)
	if a is None or b is None:
		return ABSENT
	return _isqrt_up((a[0] - b[0]) ** 2 + (a[1] - b[1]) ** 2)


def _distance(a, b):
	return _isqrt_up((a[0] - b[0]) ** 2 + (a[1] - b[1]) ** 2)


def _near(*args):
	"""RANGE(a, b): the distance to the nearest match of b, 999 without one."""
	a, bs = _pairs(*args)
	return min((_distance(a, b) for b in bs), default=ABSENT)


def _grate(source, oid, *geometry):
	"""GPL 15: select the grate within RANGE < 3 before the movement handler resumes."""
	walker = _objects(source, *geometry)
	if not walker:
		return ABSENT
	# Cellmap and bafbuild.own_count_blocks both number copies in ETAB order.
	distance, copy = min(((_distance(walker[0][0], cell), i)
		for i, cell in enumerate(_cells("O%d" % oid))), default=(ABSENT, -1))
	if distance < 3:
		whose, flags = "C7_%d" % oid, "F7_%d" % oid
		old = GemRB.GetGameVar(whose)
		if old and old != copy + 1:
			# Save even a change made since the last info point script pass.
			GemRB.SetGlobal("%s_%d" % (flags, old - 1), "GLOBAL", GemRB.GetGameVar(flags))
			GemRB.SetGlobal(flags, "GLOBAL", GemRB.GetGameVar("%s_%d" % (flags, copy)))
		# As on first LOOK, keep any initial flags until there is an owner.
		GemRB.SetGlobal(whose, "GLOBAL", copy + 1)
	return distance


def _blocked():
	"""The cells that block sight now: GMAP 0x80, and the shut doors."""
	out = set()
	for y in range(98):
		bits = int(_row("R%02d" % y) or "0", 16)
		out.update((x, y) for x in range(128) if bits >> (127 - x) & 1)
	for name in _table:
		if name[:2] == "DR" or name[:1] == "C" and name != "CROP":
			if not GemRB.EvaluateString('OpenState("%s",TRUE)' % name, True):
				out.update(_cells(name))
	return out


def _clear(a, b, blocked):
	"""No blocked cell on the line between two cells, the ends left out (0898:0142, as Bresenham's)."""
	(x, y), (x1, y1) = a, b
	dx, dy = abs(x1 - x), -abs(y1 - y)
	sx, sy = (1 if x < x1 else -1), (1 if y < y1 else -1)
	err = dx + dy
	while (x, y) != b:
		e2 = 2 * err
		if e2 >= dy:
			err += dy
			x += sx
		if e2 <= dx:
			err += dx
			y += sy
		if (x, y) != b and (x, y) in blocked:
			return False
	return True


def _los(r, *args):
	"""GET_LOS(a, b, r): a match of b in clear sight within r cells."""
	a, bs = _pairs(*args)
	r = Eval(r)
	bs = [b for b in bs if _distance(a, b) <= r]
	if not bs:
		return 0
	blocked = _blocked()
	return int(any(_clear(a, b, blocked) for b in bs))


def _seek(r, me, x0, y0, scale, *oids):
	"""The place (packed as _spot) of the first of the scenery `oids` in clear sight within r cells of `me`; 0: none."""
	me, blocked = _objects(me, x0, y0, scale), _blocked()
	for oid in oids if me else ():
		cells = _cells("O%d" % oid)
		if cells and _distance(me[0][0], cells[0]) <= r and _clear(me[0][0], cells[0], blocked):
			return _spot(oid)
	return 0


def _graze(me, x0, y0, scale, *oids):
	"""GPL 45@0x0554: the first of the scenery `oids` within less than 2 cells of `me` -> its id + PC per copy (region
	Obj<id>_<copy>; a picked one is switched off). None: 0, and `me` walks to the nearest of them (DSWX, DSWY)."""
	GemRB.SetGlobal("DSWX", "GLOBAL", 0)
	GemRB.SetGlobal("DSWY", "GLOBAL", 0)
	me, best = _objects(me, x0, y0, scale), None
	for oid in oids if me and _where()[1] else ():
		left = [(_distance(me[0][0], c), k, c) for k, c in enumerate(_cells("O%d" % oid))
			if GemRB.EvaluateString('IsActive("Obj%d_%d")' % (oid, k), True)]
		if not left:
			continue
		near = min(left)
		if near[0] < 2:
			return oid + PC * near[1]
		if best is None or near[0] < best[0]:
			best = near
	if best:
		x0, y0, scale = (int(v) for v in _row("AT").split("."))
		GemRB.SetGlobal("DSWX", "GLOBAL", max(0, (best[2][0] * CELL + CELL // 2 - x0) * scale))
		GemRB.SetGlobal("DSWY", "GLOBAL", max(0, (best[2][1] * CELL + CELL // 2 - y0) * scale))
	return 0


def _rise(oid, r, me, *geometry):
	"""The places of scenery `oid` within less than r cells of `me`: Run gives the actions once for each, its point for
	[@] (translate/loops.py rise). -> how many"""
	me = _objects(me, *geometry)
	if me and _where()[1] and _cells("O%d" % oid):
		x0, y0, scale = (int(v) for v in _row("AT").split("."))
		for x, y in _cells("O%d" % oid):
			if _distance(me[0][0], (x, y)) < r:
				_each_names.append("[%d.%d]" % ((x * CELL + CELL // 2 - x0) * scale, (y * CELL + CELL // 2 - y0) * scale))
	return len(_each_names)


_each_names = []      # the copies _each found
_given_back = []      # the names its copies wear for the time of the call


def _names_back():
	return ['SetScriptName("%s","%s")' % (n, n.split("_")[0]) for n in _given_back]


def _each(cond, r, me, copies, same, *geometry):
	"""The living `copies` (each an o(<slot>,<name>)) within less than r cells of `me`, when `cond` holds: Run gives each of
	them the actions, its name for [@] (translate/renameloop.py). same: `me` is one of them, left out. -> how many
	Copies made by scripts share a name and wear DS<oid>_P<n> until the orders are given (runtime._Encoder.copies)."""
	_given_back.extend(n for n in (c[1][1] for c in copies[1]) if "_P" in n)
	me = _objects(me, *geometry)
	if not me or not Eval(cond):
		return 0
	for c in copies[1]:
		at = _objects(("of", [c]), *geometry)
		if at and _distance(me[0][0], at[0][0]) < r and not (same and at[0] == me[0]):
			_each_names.append(c[1][1])
	return len(_each_names)


def _chain(cond, r, me, copies, same, *geometry):
	"""_each, but from copy to copy: those within r cells of `me`, and those within r cells of one already found."""
	_given_back.extend(n for n in (c[1][1] for c in copies[1]) if "_P" in n)
	found = [o[0] for o in _objects(me, *geometry)]
	if not found or not Eval(cond):
		return 0
	left = [(c[1][1], at[0][0]) for c in copies[1] for at in [_objects(("of", [c]), *geometry)] if at]
	while found:
		here = found.pop()
		for name, cell in [x for x in left if _distance(here, x[1]) < r]:
			left.remove((name, cell))
			found.append(cell)
			_each_names.append(name)
	return len(_each_names)


def _spiders(r, queen, copies, *geometry):
	"""GPL 203 seeds gname[8] with the closest 147, then measures from the previous pick."""
	start = _objects(queen, *geometry)
	left = [(c[1][1], at[0][0]) for c in copies[1] for at in [_objects(("of", [c]), *geometry)]
			if at and not _is('CheckStat("%s",53,179)' % c[1][1])]
	if not start or not left:
		return 0
	here = min(left, key=lambda x: _distance(start[0][0], x[1]))[1]
	while left:
		name, cell = min(left, key=lambda x: _distance(here, x[1]))
		left.remove((name, cell))
		group = 1 if _distance(here, cell) < r else 2
		_queue.extend(a.replace("[@]", '"%s"' % name) for a in _groups[group])
		here = cell
	_queue.extend(_groups[3])  # shared order and trigger registrations, once after the initial flight
	return 0


def _recruit(old, new, r, me, copies, *geometry):
	"""GPL 324 measures every GET_LOS from the caller. The final orders also address earlier converts."""
	_given_back.extend(c[1][1] for c in copies[1] if "_P" in c[1][1])
	start = _objects(me, *geometry)
	if not start:
		return 0
	origin, blocked = start[0][0], _blocked()
	for c in copies[1]:
		name = c[1][1]
		at = _objects(("of", [c]), *geometry)
		if not at:
			continue
		cell = at[0][0]
		if _is('CheckStat("%s",%d,179)' % (name, new)) or (
				_is('CheckStat("%s",%d,179)' % (name, old)) and
				_distance(origin, cell) <= r and _clear(origin, cell, blocked)):
			_each_names.append(name)
	return len(_each_names)


def _alarm(r, me, copies, *geometry):
	"""The living `copies` (as in _each, by id) that the alarm of `me` reaches: the nearest of the first id within less
	than r cells of `me`, the next one within r cells of that one, and so on; then the next id, from the last one
	reached (translate/renameloop.py ALARMS). One that is hostile already passes nothing on. -> how many"""
	_given_back.extend(n for n in (c[1][1] for c in copies[1]) if "_P" in n)
	at, by_id = _objects(me, *geometry), {}
	if not at:
		return 0
	start = at = at[0]
	for c in copies[1]:
		name = c[1][1]
		there = _objects(("of", [c]), *geometry)
		if there and there[0] != start and not _is('Allegiance("%s",ENEMY)' % name):
			by_id.setdefault(int(name[2:].split("_")[0]), []).append((there[0], name))
	for oid in sorted(by_id):
		left = by_id[oid]
		while left:
			near = min(left, key=lambda c: _distance(at[0], c[0][0]))
			if _distance(at[0], near[0][0]) >= r:
				break
			left.remove(near)
			at = near[0]
			_each_names.append(near[1])
	return len(_each_names)


def _called(oid, copies):
	"""The living `copies` (as in _each) that wear the id now: Run gives each of them the actions. -> how many"""
	_given_back.extend(c[1][1] for c in copies[1] if "_P" in c[1][1])
	_each_names.extend(c[1][1] for c in copies[1] if _there(c[1][1]) and _is('CheckStat("%s",%d,179)' % (c[1][1], Eval(oid))))
	return len(_each_names)


def _reroll(v, x, n):
	"""GPL `WHILE v == x: v = RAND(n)`: v, or one of the other numbers 0..n when v is x."""
	v, x, n = Eval(v), Eval(x), Eval(n)
	if v != x:
		return v
	if not 0 <= x <= n:
		return FUNCS["rand"](n)
	r = FUNCS["rand"](n - 1)
	return r + (r >= x)


def _id(k):
	"""The DS object id that GetStat(<object>,179) put into DSX<k> (tools/objid.py); 0 is no converted creature."""
	v = GemRB.GetGameVar("DSX%d" % k)
	if not v:
		raise ExprError("no object, or one without an id")
	return v


def _px(x, y, x0, y0, x1, y1, scale):
	"""Area pixels of the middle of DS cell (x, y), as the translator's Ctx.point."""
	ox = min(max(Eval(x) * CELL + CELL // 2, x0), x1 - 1)
	oy = min(max(Eval(y) * CELL + CELL // 2, y0), y1 - 1)
	if _row("CROP") == "%d.%d.%d.%d" % (x0, y0, x1, y1):          # this region: a sub-area has its own corner
		x0, y0, scale = (int(v) for v in _row("AT").split("."))
	return (ox - x0) * scale, (oy - y0) * scale


def _pt(*args):
	"""... packed as SaveObjectLocation and MoveToSavedLocation do."""
	px, py = _px(*args)
	return py << 16 | px


def _spot(oid):
	"""... of the place where the region has scenery object `oid`, packed the same way."""
	cells, at = _cells("O%d" % oid), _row("AT")
	if not cells or not at:
		raise ExprError("no object %d here" % oid)
	x0, y0, scale = (int(v) for v in at.split("."))
	(x, y), half = cells[0], CELL // 2
	return max(0, (y * CELL + half - y0) * scale) << 16 | max(0, (x * CELL + half - x0) * scale)


def _feet(k):
	"""... of the place of captured object k."""
	p = _point(k)
	if p is None:
		raise ExprError("no one stands there")
	return p[1] << 16 | p[0]


def _laid(oid, k):
	"""... where the items of the clicked copy of object `oid` lie: LP_<oid>, set by the click that started the dialog
	(translate/bafbuild.searched_copies); of captured object k when no click did."""
	return Global("LP_%d" % oid) or _feet(k)


def _tp(*args):
	"""... packed as CreateCreatureAtLocation reads it: x in the high half."""
	px, py = _px(*args)
	return px << 16 | py


def _code(v, *geometry):
	"""The point of DS2's cell code x * 1000 + y; -1 (no action) for none."""
	v = Eval(v)
	return _pt(v // 1000, v % 1000, *geometry) if v > 0 else -1


PICKED = "DSMONR"      # the creature DS1's REQUEST(8) picked last (DSUN.EXE 4FAA:00B0)


def _party_strength():
	"""DSUN.EXE 87B3:0E96: per member the highest class level, plus one for each class past the first."""
	total = 0
	for pc in range(1, GemRB.GetPartySize() + 1):
		levels = [v for v in (GemRB.GetPlayerStat(pc, s) for s in (34, 68, 69)) if v > 0]    # IE_LEVEL, 2, 3
		if levels:
			total += max(levels) + len(levels) - 1
	return total


RANGER = 12             # class.ids


def _track():
	"""The tracking score of the party's best ranger (core.track_roll): Wisdom, plus 1 above level 2, 5 and 8."""
	best = 0
	for pc in range(1, GemRB.GetPartySize() + 1):
		name = "Player%d" % pc
		if _is_class(name, RANGER, 0):
			best = max(best, GemRB.GetPlayerStat(pc, 39) + sum(1 for v in (2, 5, 8) if _is_class(name, RANGER, v)))
	return best


def _monster(*row):
	"""DS1 REQUEST(8, who, 0, b), 87B3:0CB4: of three random filled slots {creature, strength} the one whose strength is
	nearest the party's."""
	slots = [(o, s) for o, s in list(zip(row[::2], row[1::2]))[:-1] if o]
	if not slots:
		return 0
	party, pick, nearest = _party_strength(), 0, 999
	for _ in range(3):
		oid, strength = random.choice(slots)
		if abs(strength - party) < nearest:
			pick, nearest = oid, abs(strength - party)
	GemRB.SetGlobal(PICKED, "GLOBAL", pick)
	return pick


def _monsters(*row):
	"""... REQUEST(8, who, 1, b): how many of it, 2 * party / strength, 1 to 6. The EXE takes the strength of the slot
	after the creature's (its search has gone one on, 87B3:0D3F); where that is 0 it would divide by zero, and the
	creature's own is used."""
	slots = list(zip(row[::2], row[1::2]))
	oid = Global(PICKED)
	for i, (o, strength) in enumerate(slots[:-1]):
		if o and o == oid:
			strength = slots[i + 1][1] or strength
			return min(max(2 * _party_strength() // strength, 1), 6) if strength > 0 else 1
	return 0


def _view(oid):
	"""Move the view to creature or object `oid` (DS VIEW_CELL at the cell of OTHER1); 0: none, the view stays."""
	oid = Eval(oid)
	if oid > 0:
		GemRB.GameControlLocateActor(-1)       # else it acts through the creature under the mouse
		GemRB.ExecuteString('MoveViewObject("DS%d",0)' % oid, 0)
	return oid


# ---------------------------------------------------------------- objects, their fields and items (translate/fields.py)
# An object is a number (its DS id; PC + n for party member n), or, to act on, a bare word: Player1, DS67_3, party.

ID_STAT = 179         # tools/objid.py
PC = 100000
ALL = 32767           # GPL's count for "every one"
SPLIT25 = {172: (2, 4, 8)}         # DS2 creatures whose field 25 is one global per bit (core.FIELD25_CHUNKS)
_queue = []           # actions of the expression now being evaluated


def _pcs():
	"""Mark the party members, so that GetStat(<object>,179) tells which one an object is. A companion made from a DS
	creature keeps its own id."""
	for n in range(1, GemRB.GetPartySize() + 1):
		if not 0 < GemRB.GetPlayerStat(n, ID_STAT) < PC:
			GemRB.SetPlayerStat(n, ID_STAT, PC + n)
	return 0


def _names(who):
	"""The IE texts of an object argument."""
	if who == "me":
		return ["Player%d" % _me[0]]
	if who == "party":
		return ["Player%d" % n for n in range(1, GemRB.GetPartySize() + 1)]
	if isinstance(who, str):
		return [who if who.startswith("Player") else '"%s"' % who]
	v = Eval(who)
	return ["Player%d" % (v - PC) if v > PC else '"DS%d"' % v]


_me = [0]             # the party member whom the test of party(...) or name(...) is asked for


def _passing(test):
	"""The party members for whom `test` holds, in order (translate/loops.py: DS's GETPARTY loops)."""
	try:
		for _me[0] in range(1, GemRB.GetPartySize() + 1):
			if Eval(test):
				yield _me[0]
	finally:
		_me[0] = 0


def _member(at=None):
	"""GETPARTY(at): the next member after slot `at` (9999: the first one) becomes `me`. -> his slot, 9999 after the last
	one. Without `at`: the id of the member the walk is at."""
	if at is None:
		return PC + _me[0]
	at = Eval(at)
	n = 1 if at == 9999 else at + 1
	if n > GemRB.GetPartySize():
		return 9999
	_me[0] = n
	return n


def _total(value):
	"""The sum of `value` over the party members."""
	n = 0
	for _me[0] in range(1, GemRB.GetPartySize() + 1):
		n += Eval(value)
	_me[0] = 0
	return n


def _first_name(token, test):
	"""The text token gets the name of the first member for whom `test` holds. -> 1, or 0 for none"""
	for pc in _passing(test):
		GemRB.SetToken(token, GemRB.GetPlayerName(pc, 0))
		return 1
	return 0


def _my_cell(axis, *geometry):
	"""The member's cell, x or y."""
	at = _by_id(PC + _me[0], *geometry)
	if not at:
		raise ExprError("no place of party member %d" % _me[0])
	return at[0][0][axis]


def _is(trigger):
	return bool(GemRB.EvaluateString(trigger, True))


def _field_name(f, oid):
	return "F%d_%d" % (f, oid)


def _field(f, oid):
	"""Scratch field f of object oid (core.scratch_var)."""
	oid = Eval(oid)
	v = Global(_field_name(f, oid))
	if f == 25:
		for b in SPLIT25.get(oid, ()):
			v |= b if Global("F25_%d_%d" % (oid, b)) else 0
	return v


def _put(f, oid, v):
	oid, v = Eval(oid), Eval(v)
	if f in (25, 33):
		v &= 255                       # these are bytes
	GemRB.SetGlobal(_field_name(f, oid), "GLOBAL", v + 1 if f == 3 else v)     # 3: see _worth
	if f == 25:
		for b in SPLIT25.get(oid, ()):
			GemRB.SetGlobal("F25_%d_%d" % (oid, b), "GLOBAL", int(bool(v & b)))
	return v


def _face(who, iso=False):
	"""DS facing (0-7 clockwise from north) of an object, as core.ds2_facing_of."""
	name = _names(who)[0]
	for o in range(16):
		if _is("IsRotation(%s,%d)" % (name, o)):
			if iso:
				# Invert areaproj.vec on each IE heading (X,Y), then round
				# (X + 2Y, 2Y - X) to the nearest clockwise DS octant.
				return (3, 3, 4, 4, 5, 6, 6, 7, 7, 7, 0, 0, 1, 2, 2, 3)[o]
			d = (o - 8) % 16
			lo, hi = d // 2, (d // 2 + 1) % 8
			return lo if d % 2 == 0 or lo % 2 == 0 else hi
	raise ExprError("no one to read the facing of: " + name)


def _turn(who, d):
	d = Eval(d)
	for name in _names(who):
		_queue.append("ActionOverride(%s,Face(%d))" % (name, (8 + 2 * (d & 7)) % 16))
	return d


def _intr(n):
	"""DS2 REQUEST 39. Only lines 1-38 have a page for installs without CD speech."""
	from ie_restype import RES_WAV
	n = Eval(n)
	if 1 <= n <= 38 and not GemRB.HasResource("INTR%d" % n, RES_WAV, 1):
		_queue.append('TextScreen("D2PAGE%d")' % n)
	elif 0 < n < 50:
		_queue.append('PlaySoundNotRanged("INTR%d")' % n)
	return n


def _pick(v, *pairs):
	"""pick(value, key, result, ..., otherwise)"""
	v = Eval(v)
	for i in range(0, len(pairs) - 1, 2):
		if pairs[i] == v:
			return pairs[i + 1]
	return pairs[-1]


def _item(oid):
	res = "DI%05d" % Eval(oid)
	if not GemRB.HasResource(res, RES_ITM):
		raise ExprError("no item " + res)
	return res


RES_ITM = 0x3ed


def _count(res, name):
	n = 0
	while n < 250 and _is('NumItemsGT("%s",%s,%d)' % (res, name, n)):
		n += 1
	return n


def _has(item, who):
	"""How many of an item the object(s) carry."""
	res = _item(item)
	return sum(_count(res, name) for name in _names(who))


def _give(n, item, who):
	"""New items for an object; what does not fit falls at its feet. -> how many"""
	n, res, names = Eval(n), _item(item), _names(who)
	_queue.extend(['GiveItemCreate("%s",%s,0,0,0)' % (res, names[0])] * n)
	return n


def _take(n, item, who):
	"""Items an object (or the party) loses for good. -> how many it had of them, at most n"""
	left, res = Eval(n), _item(item)
	first = left
	for name in _names(who):
		k = min(left, _count(res, name))
		_queue.extend(['ActionOverride(%s,DestroyItem("%s"))' % (name, res)] * k)
		left -= k
	return first - left


def _worn(item, who):
	res = _item(item)
	return int(any(_is('HasItemEquiped("%s",%s)' % (res, name)) for name in _names(who)))


def _items(who, amount):
	"""How many things the party member(s) carry; `amount`: a stack counts each of its pieces."""
	n = 0
	for name in _names(who):
		if not name.startswith("Player"):
			raise ExprError("everything that %s carries" % name)
		pc = int(name[6:])
		for slot in GemRB.GetSlots(pc, 0, 1):
			it = GemRB.GetSlotItem(pc, slot)
			if it and it["ItemResRef"].upper().startswith("DI"):
				stack = amount and GemRB.GetItem(it["ItemResRef"])["MaxStackAmount"] > 1
				n += max(1, it["Usages0"]) if stack else 1
	return n


def _stock(oid):
	"""How many things are left in the store of merchant oid (tools/translate/stores.py)."""
	GemRB.LoadRighthandStore("ST%06d" % Eval(oid))
	n = GemRB.GetStore(1)["StoreItemCount"]
	GemRB.CloseRighthandStore()
	return n


def _goods(oid):
	"""[(resref, how many)] of the store of merchant oid."""
	GemRB.LoadRighthandStore("ST%06d" % oid)
	out = []
	for i in range(GemRB.GetStore(1)["StoreItemCount"]):
		it = GemRB.GetStoreItem(i, 1)
		out.append((it["ItemResRef"].upper(), max(1, it["Amount"])))
	GemRB.CloseRighthandStore()
	return out


def _sold(oid, item):
	"""How many of an item merchant oid has."""
	res = "DI%05d" % Eval(item)
	return sum(n for r, n in _goods(Eval(oid)) if r == res)


_thing = [None]       # the (resref, worn) that thing(...) is asked for


def _things(who, *steps):
	"""The statements once for each thing of a party member, or of a merchant (his number)."""
	if isinstance(who, int):
		have = [(r, 0) for r, n in _goods(who) for _ in range(n)]
	else:
		have = []
		for name in _names(who):
			if not name.startswith("Player"):
				raise ExprError("everything that %s carries" % name)
			for slot in GemRB.GetSlots(int(name[6:]), 0, 1):
				it = GemRB.GetSlotItem(int(name[6:]), slot)
				if it:
					have.append((it["ItemResRef"].upper(), int(GemRB.GetSlotType(slot)["Type"] != -1)))
	try:
		for _thing[0] in have:
			if _thing[0][0].startswith("DI"):
				_do(*steps)
	finally:
		_thing[0] = None
	return len(have)


def _of_thing(f):
	res, worn = _thing[0]
	if f == 0:
		return int(res[2:])
	return worn if f == 10 else GemRB.GetItem(res)["Price"] or 9999      # 3: its value; 9999, no price, is 0 in the ITM


def _skill(stat, enough, situation):
	"""Does a thief of the party pass the skill check: the skill and the situation reach `enough`?"""
	need = Eval(enough) - Eval(situation)
	return int(any(GemRB.GetPlayerStat(n, stat) >= need and _is("LevelInClassGT(Player%d,0,4)" % n)
		for n in range(1, GemRB.GetPartySize() + 1)))


def _state(stunned):
	"""DS's status field of the member the walk is at, as core.status_formula: 1 on his feet, 2 stunned, 3 down or dead."""
	if GemRB.GetPlayerStat(_me[0], 0) < 1:
		return 3
	return 2 if _is("StateCheck(Player%d,%d)" % (_me[0], stunned)) else 1


def _side(mark, ea):
	"""DS2's allegiance number: the creature's mark (SPECIFIC, core.ds2_specific), else what its side tells."""
	mark, ea = Eval(mark), Eval(ea)
	if ea >= 200:                          # EVILCUTOFF; an attacked bystander has no mark
		return mark if mark >= 7 else 7
	return mark if 2 <= mark <= 11 else 0 if 0 < ea <= 30 else 1


def _award(xp):
	"""Everyone in the party gets `xp` experience (AWARD(32766, xp))."""
	xp = Eval(xp)
	for n in range(1, GemRB.GetPartySize() + 1):
		GemRB.ExecuteString("AddXPObject(Player%d,%d)" % (n, xp), n)
	return xp


def _strip(who, to):
	"""Everything an object carries: gone, or with `to`."""
	for name in _names(who):
		if to == "none":
			_queue.append("ActionOverride(%s,DestroyAllEquipment())" % name)
		else:
			_queue.append("ActionOverride(%s,TakeCreatureItems(%s,0))" % (_names(to)[0], name))
	return 1


def _let(name, v):
	v = Eval(v)
	GemRB.SetGlobal(name, "GLOBAL", v)
	return v


def _ranged(res):
	return GemRB.GetItem(res)["Type"] in (15, 18, 24, 27)          # items.py: BOW, SLING, DART, XBOW


def _in_hand(who, hand):
	"""The resref of the thing in a hand of party member `who`: 10 the left, 3 the right, 2 his missile weapon (DS's
	slots), or None. The port keeps melee and missile weapons in the same slots, the one in use first."""
	from ie_slots import SLOT_SHIELD, SLOT_WEAPON
	pc = _pc(who)
	# GetSlots counts the pack's slots (type -1) in, and the left hand (weapon or shield) as a weapon slot
	slots = [s for s in GemRB.GetSlots(pc, 0, 1) if GemRB.GetSlotType(s)["Type"] in
		((SLOT_SHIELD, SLOT_SHIELD | SLOT_WEAPON) if hand == 10 else (SLOT_WEAPON,))]
	used = GemRB.GetEquippedQuickSlot(pc)
	for slot in sorted(slots, key=lambda s: s != used):
		it = GemRB.GetSlotItem(pc, slot)
		if it and it["ItemResRef"].upper().startswith("DI") and (hand == 10 or _ranged(it["ItemResRef"]) == (hand == 2)):
			return it["ItemResRef"]
	return None


def _dup(who, hand):
	"""One more of the thing in a hand (_in_hand). -> 1, or 0 for nothing"""
	res = _in_hand(who, hand)
	if res:
		_queue.append('GiveItemCreate("%s",Player%d,0,0,0)' % (res, _pc(who)))
	return int(bool(res))


def _hold(who, hand):
	"""The DS id of the thing in a hand (_in_hand), 0 for nothing."""
	res = _in_hand(who, hand)
	return int(res[2:]) if res else 0


def _snap(who, hand):
	"""The weapon in a hand breaks: it becomes DS1's Broken Weapon 13000 in the pack. -> 1, or 0 for nothing"""
	res = _in_hand(who, hand)
	if res:
		_queue.append('ActionOverride(Player%d,DestroyItem("%s"))' % (_pc(who), res))
		_queue.append('GiveItemCreate("DI13000",Player%d,0,0,0)' % _pc(who))
	return int(bool(res))


def _drop(item, who):
	"""One item laid at the feet of whoever of `who` has it. -> 1, or 0 when nobody has"""
	res = _item(item)
	for name in _names(who):
		if _is('HasItem("%s",%s)' % (res, name)):
			_queue.append('ActionOverride(%s,DropItem("%s",[-1.-1]))' % (name, res))
			return 1
	return 0


def _damage(who, n):
	n = Eval(n)
	if n > 0:
		for name in _names(who):
			_queue.append("Kill(%s)" % name if n >= 1000 else "ApplyDamage(%s,%d,0)" % (name, n))
	return n


def _stat(who, stat, v):
	v = Eval(v)
	for name in _names(who):
		_queue.append("ChangeStat(%s,%d,%d,FALSE)" % (name, stat, v))
	return v


def _pc(who):
	name = _names(who)[0]
	if not name.startswith("Player"):
		raise ExprError("psionic points of " + name)
	return int(name[6:])


def _maxpsp(who):
	import DSPsionics
	return DSPsionics.MaxPSP(_pc(who))


def _psps(who):
	import DSPsionics
	return DSPsionics.GetPSP(_pc(who))[0]


def _psp(who, v):
	import DSPsionics
	v = Eval(v)
	DSPsionics.SetPSP(_pc(who), v)
	return v


# classes.ids -> the DS class code of the sheet (1-4 cleric, 5-8 druid, 9 fighter, 10 gladiator, 11 preserver, 12
# psionicist, 13-16 ranger, 17 thief; base codes before DS2 priest elements) and its class bits (as
# core.CLASS_BIT_IDS: a gladiator is a fighter with a kit, so both have both bits)
CLASSES = {3: (1, 0x00F), 11: (5, 0x010), 2: (9, 0x060), 1: (11, 0x080), 22: (12, 0x100), 12: (13, 0x200), 4: (17, 0x400)}


def _ds2_player(name):
	from ie_restype import RES_2DA
	return name.startswith("Player") and name[6:].isdigit() and GemRB.HasResource("dselem", RES_2DA)


def _is_class(name, cid, level):
	"""Has the creature more than `level` levels in the class?"""
	# GameSwapPCs changes InParty. PlayerNFill follows that slot like GetPlayerStat
	# and DSSlots, whereas PlayerN still checks the original actor.
	if _ds2_player(name):
		name += "Fill"
	return _is("LevelInClassGT(%s,%d,%d)" % (name, level, cid))


def _class_bits(who):
	"""One bit per class the creature has; `party`: that any member has."""
	names = _names(who)
	return sum(bits for cid, (_code, bits) in CLASSES.items() if any(_is_class(n, cid, 0) for n in names))


def _class_code(who, k, *levels):
	"""The code of class k (0-2) of the sheet, the one whose level is levels[k]; 0: none. Two classes of the same level
	may change places: whoever reads the level beside the code gets the same number."""
	name, levels = _names(who)[0], [Eval(v) for v in levels]
	left = [cid for cid in CLASSES if _is_class(name, cid, 0)]
	element = 0
	if (3 in left or 11 in left or RANGER in left) and _ds2_player(name):
		import DSSpellbook, DSSlots
		pc = int(name[6:])
		DSSlots.Check()
		element = DSSpellbook.PriestElement(pc)
		if element and len(left) > 1:
			# Break level ties in level-stat order (Thy'rokh is fighter 6, druid 6).
			import DSLevelUp
			table = GemRB.LoadTable("classes")
			order = [table.GetValue(m["row"], "ID") for m in DSLevelUp.Members(pc)]
			left.sort(key=lambda c: order.index(c) if c in order else len(order))
	for i, level in enumerate(levels[:k + 1]):
		cid = next((c for c in left if level and _is_class(name, c, level - 1) and not _is_class(name, c, level)), None)
		if i == k:
			if element and cid in (3, 11, RANGER):
				return CLASSES[cid][0] + element.bit_length() - 1
			return CLASSES[cid][0] if cid else 0
		if cid:
			left.remove(cid)
	return 0


def _worth(oid, base):
	"""An item's value: the record's until a script writes the field (put(3,...))."""
	v = Global(_field_name(3, oid))
	return v - 1 if v else base


def _level():
	"""DS2's difficulty 0..3 (translate/gamelevel.py): the options' slider has Story below it."""
	return min(3, max(0, (GemRB.GetVar("Difficulty Level") or 0) - 1))


def _make(n, cre, *at):
	"""n new creatures at a cell, at once: the script's next action may name them. -> n"""
	n, (x, y) = max(0, Eval(n)), _px(*at)
	if not (isinstance(cre, str) and cre.startswith("D")):            # an id the game computed
		cre = "D1C%05d" % _some(cre)
	if _where()[1]:
		for _ in range(n):
			GemRB.CreateCreature(0, cre, x, y)
	else:                                  # the party is still arriving: the module would use the area it leaves
		_queue.extend(['CreateCreature("%s",[%d.%d],0)' % (cre, x, y)] * n)
	return n


def _stand(cre, at):
	"""Creature `cre` at a point that a script saved, at once (translate/runtime.stand)."""
	v = Eval(at)
	GemRB.CreateCreature(0, "D1C%05d" % cre, v & 0xFFFF, v >> 16)
	return 1


def _number(who):
	"""How many living creatures of the party's area match the object specifier `who`."""
	n = 0
	while n < 400 and _is("NumCreatureGT(%s,%d)" % (who, n)):
		n += 1
	return n


def _creatures(mask):
	"""DS2's creature count (runtime.population): those whose allegiance number has a bit of `mask`. The party is no
	part of it. 2..11 are marked in SPECIFIC; 1, the bystanders, are the neutrals without a mark. A creature's GENERAL
	is 1, 4 or 255 (tools/actors.py cre_general); 0 is scenery one can talk to and the port's own helpers."""
	mask, n = Eval(mask), 0
	for g in (1, 4, 255):
		n += sum(_number("[0.%d.0.0.%d]" % (g, a)) for a in range(2, 12) if a & mask)
		if mask & 1:
			n += _number("[NEUTRAL.%d]" % g) - sum(_number("[NEUTRAL.%d.0.0.%d]" % (g, a)) for a in range(2, 12))
	return n


_STEPS = {            # the engine's variable actions (translate/foldarith.py), on 32-bit values
	"s": lambda v, k: k, "r": lambda v, k: v >> k if k < 32 else 0,
	"a": lambda v, w: v + w, "d": lambda v, w: v - w, "n": lambda v, w: v & w, "o": lambda v, w: v | w,
}
_BITS = {             # BitGlobal's modes
	0: lambda v, k: k, 1: lambda v, k: v & k, 2: lambda v, k: v | k, 3: lambda v, k: v ^ k, 4: lambda v, k: v & ~k,
}


def _seq(*steps):
	"""Variable actions one after the other; the result of the call before stays."""
	now, written = {}, set()

	def read(name):
		if name not in now:
			now[name] = GemRB.GetGameVar(name) & 0xFFFFFFFF
		return now[name]
	for op, (name, w, *mode) in steps:
		w = (w if isinstance(w, int) else read(w)) & 0xFFFFFFFF
		do = _BITS[mode[0]] if mode else _STEPS[op]
		now[name] = do(0 if op == "s" else read(name), w) & 0xFFFFFFFF
		written.add(name)
	for name in sorted(written):
		GemRB.SetGlobal(name, "GLOBAL", Signed(now[name]))
	return read(RESULT)


def _some(v):
	"""An object id that must name one."""
	v = Eval(v)
	if not v:
		raise ExprError("no object")
	return v


def _order(oid, action, kind=0):
	"""Have the area order object oid; READORDERS then gives `kind` (core.ORDER_KIND)."""
	if kind:
		GemRB.SetGlobal("OR%d" % oid, "GLOBAL", kind)
	if action:
		_queue.append('ActionOverride("DS%d",%s)' % (oid, action))
	return oid


def _go(oid, *at):
	return _order(_some(oid), "MoveToPoint([%d.%d])" % _px(*at), 15)


def _jump(oid, area, *at):
	oid = _some(oid)
	_queue.extend(['Activate("DS%d")' % oid, 'MoveGlobal("%s","DS%d",[%d.%d])' % ((area, oid) + _px(*at))])
	return oid


def _gone(oid, *back):
	"""Object oid leaves for DS's storage (region 255); `back`: those that come out again are only hidden."""
	oid = _some(oid)
	for a in ("MakeGlobal()", "Deactivate(Myself)") if oid in back else ("DestroySelf()",):
		_order(oid, a)
	return oid


# ---------------------------------------------------------------- statements (translate/onecall.py)

MOST_ROUNDS = 2000    # of one loop
_groups = {}          # number of `#<number>` -> the actions behind it


def _do(*steps):
	for s in steps:
		Eval(s)
	return 0


def _when(test, *steps):
	return _do(*steps) if Eval(test) else 0


def _loop(test, *steps):
	for _ in range(MOST_ROUNDS):
		if not Eval(test):
			return 0
		_do(*steps)
	raise ExprError("a loop without an end")


def _grouped(actions):
	"""The actions behind each `#<number>`."""
	out, mine = {}, []
	for a in actions:
		if a[0] == "#":
			mine = out.setdefault(int(a[1:]), [])
		else:
			mine.append(a)
	return out


def _acts(k, oid):
	"""Object oid gets the actions of group k. Variables change at once, as a later test may read them."""
	oid = Eval(oid)
	if not _where()[1]:
		raise ExprError("orders for %d while the party arrives" % oid)
	for a in _groups.get(k * PC + oid, ()):
		if a.startswith('SetGlobal("'):
			name, scope, v = a[10:-1].replace('"', "").split(",")
			GemRB.SetGlobal(name, scope, int(v))
		else:
			_queue.append(a)
	return oid


def _clone(n, k, oid, *at):
	"""n new creatures oid at a cell. Copies share a name, which finds the newest: each gets its orders before the next."""
	n, oid, (x, y) = Eval(n), Eval(oid), _px(*at)
	for _ in range(n):
		_queue.append('CreateCreature("D1C%05d",[%d.%d],0)' % (oid, x, y))
		_acts(k, oid)
	return n


def _lay(k, item, who, slot, *creatures):
	"""A new item for object `who`. One of `creatures` takes it. Anything else has no pack: group k's actions for the item
	lay it where the object is: a body that a TRANSFORM made, the copy that was clicked, the region's only one; else at
	the feet of captured object `slot`."""
	oid, item = _some(who), Eval(item)
	if oid in creatures and _there("DS%d" % oid):
		_queue.append('GiveItemCreate("DI%05d","DS%d",0,0,0)' % (item, oid))
		return 1
	at = _locate('"DS%d"' % oid)
	if at:
		# a step from the body, towards who opened it: a click on the very spot talks to the body, not to the pile
		feet = _feet(slot)
		x, y = ((f > p) - (f < p) for f, p in zip((feet & 0xFFFF, feet >> 16), at))
		v = at[1] + 40 * y << 16 | at[0] + 40 * x
	else:
		v = Global("LP_%d" % oid) or (_spot(oid) if len(_cells("O%d" % oid)) == 1 else _feet(slot))
	place = "[%d.%d]" % (v & 0xFFFF, v >> 16)
	_queue.extend(a.replace("[@]", place) for a in _groups.get(k * PC + item, ()))
	return 1


def _walk(point):
	"""The point the calling creature walks to (translate/runtime.walk_self)."""
	v = Eval(point)
	GemRB.SetGlobal("DSWX", "GLOBAL", v & 0xFFFF)
	GemRB.SetGlobal("DSWY", "GLOBAL", v >> 16)
	return v


FUNCS = {
	"recruit": _recruit,
	"party": lambda test: sum(1 for _ in _passing(test)), "name": _first_name, "total": _total, "member": _member,
	"mx": lambda *g: _my_cell(0, *g), "my": lambda *g: _my_cell(1, *g),
	"mst": lambda stat: GemRB.GetPlayerStat(_me[0], stat),
	"spiders": _spiders,
	"do": _do, "when": _when, "loop": _loop, "acts": _acts, "clone": _clone, "lay": _lay, "stand": _stand,
	"walk": _walk, "go": _go, "jump": _jump, "gone": _gone,
	"gave": lambda oid, kind: _order(_some(oid), None, kind),
	"view": _view,
	"g": Global,
	"id": _id,
	"pcs": _pcs, "f": _field, "put": _put, "face": _face, "turn": _turn, "pick": _pick,
	"walkface": lambda who: _face(who, True),
	"has": _has, "worn": _worn, "items": _items, "sold": _sold, "things": _things, "thing": _of_thing, "award": _award, "skill": _skill, "side": _side, "state": _state, "stock": _stock, "strip": _strip, "let": _let,
	"dup": _dup, "give": _give, "take": _take, "drop": _drop, "dmg": _damage, "hold": _hold, "snap": _snap,
	"stat": _stat, "psp": _psp, "psps": _psps, "maxpsp": _maxpsp, "worth": _worth, "some": _some,
	"spot": _spot, "feet": _feet, "laid": _laid, "intr": _intr, "cls": _class_code, "clsbits": _class_bits,
	"track": _track, "monster": _monster, "monsters": _monsters,
	"order": lambda oid: Global("OR%d" % Eval(oid)),           # READORDERS of the object with this id (core.order_var)
	"under": lambda spl: int(GemRB.CountEffects(1, "", -1, -1, "", spl) > 0),              # is Player1 under this spell?
	"same": lambda a, b: int((GemRB.GetToken(a) or "") == (GemRB.GetToken(b) or "")),      # STRING_COMPARE of two string tokens
	"not": lambda a: int(not Eval(a)),
	"pt": _pt, "tp": _tp, "code": _code,
	"if": lambda c, a, b: Eval(a) if Eval(c) else Eval(b),
	"rand": lambda n: random.randint(0, max(0, Eval(n))),      # GPL RAND n: 0..n inclusive
	"seq": _seq, "level": _level, "make": _make, "count": _creatures,
	"money": lambda: GemRB.GameGetPartyGold(),
	"grate": _grate,
	"cx": _cellx, "cy": _celly, "nx": _nx, "ny": _ny, "range": _range, "near": _near, "los": _los, "seek": _seek, "graze": _graze, "each": _each, "chain": _chain, "called": _called, "alarm": _alarm, "rise": _rise, "reroll": _reroll,
}


def _orders(value, actions):
	"""Have the area run `actions` with the point `value` for their [@]."""
	if value == -1:
		return
	# DS2 Fireball orders need both the saved launch cell and the destination.
	if actions and "[@DSMISSS]" in actions[0]:
		source = Global("DSMISSS")
		if source == -1:
			return
		origin = "[%d.%d]" % (source & 0xFFFF, (source >> 16) & 0xFFFF)
		actions[0] = actions[0].replace("[@DSMISSS]", origin)
	value &= 0xFFFFFFFF
	at = "[%d.%d]" % (value & 0xFFFF, value >> 16)
	_execute([a.replace("[@]", at) for a in actions])


def _execute(actions):
	GemRB.GameControlLocateActor(-1)       # else ExecuteString acts through the creature under the mouse
	for a in reversed(actions):            # each goes in front of the queue
		GemRB.ExecuteString(a)


def _case(oid, actions):
	"""`<id>|#<id>|action|...|#<id>|...`: run the actions written for the object `oid` (translate/byid.py). An object
	without a case has nothing to do there or is not in this region. The translator lists the creatures a region places
	and those the code names: one that a script of another chunk made is missed, and the log says so."""
	mine, on, found = [], False, False
	for a in actions:
		if a[0] == "#":
			on = int(a[1:]) == oid
			found = found or on
		elif on:
			mine.append(a)
	if not found and 0 < oid <= PC and _there("DS%d" % oid):
		print("[DSExpr] no orders written for object %d" % oid)
	if mine and not _where()[1]:
		raise ExprError("orders for %d while the party arrives" % oid)
	later = []
	for a in mine:
		if a.startswith('SetGlobal("'):    # at once: the next test may read it
			name, scope, v = a[10:-1].replace('"', "").split(",")
			GemRB.SetGlobal(name, scope, int(v))
		else:
			later.append(a)
	if later:
		_execute(later)


def Run(text):
	"""`expression` or `expression|action|...`: the value goes to DSOV, the actions run at the point it gives.
	`expression|#<id>|action|...`: the actions of the object whose id the value is.
	`do(...)|#<number>|action|...`: statements, which name the actions they give (_acts)."""
	del _queue[:], _place[:], _each_names[:], _given_back[:]
	try:
		text, *actions = text.split("|")
		_groups.clear()
		if text.startswith("do("):
			_groups.update(_grouped(actions))
			actions = []
		value = Eval(Parse(text))
		if _queue:
			_execute(_queue)
		if text.startswith("rise("):
			_execute([a.replace("[@]", at) for at in _each_names for a in actions])
		elif text.startswith(("each(", "chain(", "called(", "alarm(", "recruit(")):
			_execute([a.replace("[@]", '"%s"' % name) for name in _each_names for a in actions] + _names_back())
		elif actions and actions[0][0] == "#":
			_case(value, actions)
		elif actions:
			_orders(value, actions)
	except Exception as e:                 # never into the engine: the caller is an action
		print("[DSExpr] error: %s in %s" % (e, text))
		value = 0
		if _given_back:
			_execute(_names_back())
	GemRB.SetGlobal(RESULT, "GLOBAL", Signed(int(value)))
	return value


def StoreClosed():
	"""DSStore, when a store closes: what the merchant's script does then (translate/fields.py after_shop)."""
	text = GemRB.GetToken("DSCLOSE")
	if text:
		GemRB.SetToken("DSCLOSE", "")
		Run(text)


def Call():
	"""Maze.CustomizeArea: the expression waits in the token DSOP."""
	text = GemRB.GetToken("DSOP")
	if not text:
		print("[DSExpr] error: no expression")
		return
	Run(text)
