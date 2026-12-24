# Dark Sun port: item totals as numbers (task ds2-item-total-amounts).
#
# DS2 buyers count an item (SEARCH of the party's total), print price * count, take all of it and pay. No GemRB
# action reads an item count into a variable, so as a dialog opens (GUIWORLD.DialogStarted, which the core calls before
# it tests the first page's replies) this sets one global per row of dscount.2da (tools/translate/core.py
# COUNT_AMOUNTS) to MULT * (the party's total of ITEMS) + ADD, at most MAX. The dialog's texts and payments read these globals.
# They keep the amount of the moment the dialog opened, as the GPL variable does after the items are gone.
import GemRB

TABLE = "dscount"
MAX = 65535          # a stack's count is 16 bits

_rows = None         # [(global, mult, add, cap or None, [item resref])]


def _load():
	global _rows
	if _rows is None:
		_rows = []
		t = GemRB.LoadTable(TABLE, True)
		for i in range(t.GetRowCount() if t else 0):
			mult, add, cap, items = (str(t.GetValue(i, c)) for c in range(4))
			_rows.append((t.GetRowName(i), int(mult), int(add), None if cap == "-" else int(cap), items.split(",")))
	return _rows


def Total(res):
	"""How many of an item the party carries, as the trigger NumItemsParty counts them (stacks and bags too)."""
	more = lambda n: GemRB.EvaluateString('NumItemsPartyGT("%s",%d)' % (res, n), True)
	if not more(0):
		return 0
	hi = 1
	while hi < MAX and more(hi):
		hi *= 2
	lo = hi // 2                 # the total is above lo (or 1) and at most hi
	while hi - lo > 1:
		mid = (lo + hi) // 2
		if more(mid):
			lo = mid
		else:
			hi = mid
	return hi


def Refresh():
	totals = {}
	for name, mult, add, cap, items in _load():
		for res in items:
			if res not in totals:
				totals[res] = Total(res)
		n = mult * sum(totals[res] for res in items) + add
		if cap is not None:
			n = min(n, cap)
		GemRB.SetGlobal(name, "GLOBAL", n)
		GemRB.SetToken(name, str(n))
