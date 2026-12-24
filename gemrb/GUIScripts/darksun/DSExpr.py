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
# Text form: name(arg,...), integers and bare words. No '<' (a token in TLK text).
import random

import GemRB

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


def _cell(k, x0, y0, scale):
	p = _point(k)
	if p is None:
		return None
	return (p[0] // scale + x0) // CELL, (p[1] // scale + y0) // CELL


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


def _range(j, k, x0, y0, scale):
	a, b = _cell(j, x0, y0, scale), _cell(k, x0, y0, scale)
	if a is None or b is None:
		return ABSENT
	return _isqrt_up((a[0] - b[0]) ** 2 + (a[1] - b[1]) ** 2)


def _px(x, y, x0, y0, x1, y1, scale):
	"""Area pixels of the middle of DS cell (x, y), as the translator's Ctx.point."""
	ox = min(max(Eval(x) * CELL + CELL // 2, x0), x1 - 1)
	oy = min(max(Eval(y) * CELL + CELL // 2, y0), y1 - 1)
	return (ox - x0) * scale, (oy - y0) * scale


def _pt(*args):
	"""... packed as SaveObjectLocation and MoveToSavedLocation do."""
	px, py = _px(*args)
	return py << 16 | px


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


FUNCS = {
	"g": Global, "monster": _monster, "monsters": _monsters,
	"order": lambda oid: Global("OR%d" % Eval(oid)),           # READORDERS of the object with this id (core.order_var)
	"not": lambda a: int(not Eval(a)),
	"pt": _pt, "tp": _tp, "code": _code,
	"if": lambda c, a, b: Eval(a) if Eval(c) else Eval(b),
	"rand": lambda n: random.randint(0, max(0, Eval(n))),      # GPL RAND n: 0..n inclusive
	"money": lambda: GemRB.GameGetPartyGold(),
	"cx": _cellx, "cy": _celly, "range": _range,
}


def _orders(value, actions):
	"""Have the area run `actions` with the point `value` for their [@]."""
	if value == -1:
		return
	value &= 0xFFFFFFFF
	at = "[%d.%d]" % (value & 0xFFFF, value >> 16)
	GemRB.GameControlLocateActor(-1)       # else ExecuteString acts through the creature under the mouse
	for a in reversed(actions):            # each goes in front of the queue
		GemRB.ExecuteString(a.replace("[@]", at))


def Run(text):
	"""`expression` or `expression|action|...`: the value goes to DSOV, the actions run at the point it gives."""
	try:
		text, *actions = text.split("|")
		value = Eval(Parse(text))
		if actions:
			_orders(value, actions)
	except Exception as e:                 # never into the engine: the caller is an action
		print("[DSExpr] error: %s in %s" % (e, text))
		value = 0
	GemRB.SetGlobal(RESULT, "GLOBAL", Signed(int(value)))
	return value


def Call():
	"""Maze.CustomizeArea: the expression waits in the token DSOP."""
	text = GemRB.GetToken("DSOP")
	if not text:
		print("[DSExpr] error: no expression")
		return
	Run(text)
