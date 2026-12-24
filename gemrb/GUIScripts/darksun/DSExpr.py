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


def _pixels(x, y, x0, y0, scale):
	"""The middle of DS cell (x, y) in area pixels, as driver.Ctx.point."""
	return tuple(max(0, Eval(c) * CELL + CELL // 2 - c0) * scale for c, c0 in ((x, x0), (y, y0)))


def _point_value(x, y, x0, y0, scale):
	"""A cell as CreateCreatureAtLocation reads it: x in the high word (SaveObjectLocation writes it in the low one)."""
	px, py = _pixels(x, y, x0, y0, scale)
	return px << 16 | py


def _effect(name, x, y, x0, y0, scale):
	GemRB.ExecuteString('CreateVisualEffect("%s",[%d.%d])' % ((name,) + _pixels(x, y, x0, y0, scale)), 0)
	return 1


def _view(oid):
	"""Move the view to creature or object `oid` (DS VIEW_CELL at the cell of OTHER1); 0: none, the view stays."""
	oid = Eval(oid)
	if oid > 0:
		GemRB.ExecuteString('MoveViewObject("DS%d",0)' % oid, 0)
	return oid


FUNCS = {
	"pt": _point_value, "fx": _effect, "view": _view,
	"g": Global,
	"not": lambda a: int(not Eval(a)),
	"if": lambda c, a, b: Eval(a) if Eval(c) else Eval(b),
	"rand": lambda n: random.randint(0, max(0, Eval(n))),      # GPL RAND n: 0..n inclusive
	"money": lambda: GemRB.GameGetPartyGold(),
	"cx": _cellx, "cy": _celly, "range": _range,
}


def Run(text):
	try:
		value = Eval(Parse(text))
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
