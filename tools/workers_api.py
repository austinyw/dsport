"""Run workers.py against an Anthropic Platform API key with a hard cumulative spend cap.

Usage (PowerShell, from main checkout):
  $env:CLAUDE_API_WORKERS_KEY = "sk-ant-..."
  .venv/Scripts/python.exe tools/workers_api.py --total-budget 80 --budget 8 -n 2

All other flags (-n, --model, --budget, --idle-min, --once, --task, --verifier) are passed
straight through to workers.py. Spend is persisted in work/worker-logs/api-spend.json so
restarts do not reset your cumulative total (pass --reset-spend when your credits refresh).
"""
import json
import os
import sys
import threading

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import workers  # noqa: E402

SPEND_FILE = os.path.join(workers.LOGS, 'api-spend.json')
MIN_SESSION_USD = 1.0   # don't start a new session if less than this remains

_budget_lock = threading.Lock()
_total_budget = 0.0
_spent = 0.0
_reserved = 0.0
_api_key = ''
_orig_child_env = workers.child_env
_orig_launch = workers.launch


def _load_spend(path):
    try:
        with open(path, encoding='utf-8') as f:
            return float(json.load(f).get('spent_usd', 0.0))
    except (OSError, ValueError, TypeError):
        return 0.0


def _save_spend(path, amount):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    tmp = path + '.tmp'
    with open(tmp, 'w', encoding='utf-8') as f:
        json.dump({'spent_usd': round(amount, 4)}, f)
    os.replace(tmp, path)


def _stop_all(reason):
    workers.log(f'API-BUDGET STOP: {reason}')
    try:
        with open(workers.STOP, 'a', encoding='utf-8'):
            pass
    except OSError:
        pass


def _api_child_env(role='worker'):
    env = _orig_child_env(role)
    env['ANTHROPIC_API_KEY'] = _api_key
    return env


def _api_launch(claude, prompt, out, cwd, model, budget, disallowed, role='worker', backend='claude'):
    global _spent, _reserved
    with _budget_lock:
        avail = _total_budget - _spent - _reserved
        if avail < MIN_SESSION_USD:
            if _reserved == 0:
                _stop_all(f'spent ${_spent:.2f} / ${_total_budget:.2f} (< ${MIN_SESSION_USD:g} left)')
            with open(out, 'w', encoding='utf-8') as f:
                f.write(json.dumps({'type': 'result', 'is_error': True, 'total_cost_usd': 0,
                                    'result': f'API budget exhausted (${_spent:.2f}/${_total_budget:.2f})'}) + '\n')
            return 1
        effective_budget = min(budget, avail)
        _reserved += effective_budget

    try:
        rc = _orig_launch(claude, prompt, out, cwd, model, effective_budget, disallowed, role=role,
                          backend=backend)
    finally:
        # Read actual spend; if the log has no result event, fail safe by charging effective_budget.
        cost = effective_budget
        credit_err = False
        try:
            res = workers.final_result(out)
            if res.get('total_cost_usd') is not None:
                cost = float(res['total_cost_usd'])
            if 'credit balance is too low' in (res.get('result') or '').lower():
                credit_err = True
        except (OSError, ValueError):
            pass

        with _budget_lock:
            _reserved = max(0.0, _reserved - effective_budget)
            _spent += cost
            _save_spend(SPEND_FILE, _spent)
            left = _total_budget - _spent
            workers.log(f'API spend: +${cost:.2f} -> ${_spent:.2f} / ${_total_budget:.2f} (${left:.2f} left)')
            if credit_err:
                _stop_all('Anthropic API reported credit balance is too low')
            elif left < MIN_SESSION_USD:
                _stop_all(f'reached cap (${_spent:.2f} / ${_total_budget:.2f})')
    return rc


def main(args):
    global _total_budget, _spent, _api_key, SPEND_FILE, MIN_SESSION_USD
    rest = []
    reset_spend = False
    key_file = None

    it = iter(args)
    for a in it:
        if a == '--total-budget':
            _total_budget = float(next(it))
        elif a == '--min-session':
            MIN_SESSION_USD = float(next(it))
        elif a == '--spend-file':
            SPEND_FILE = next(it)
        elif a == '--key-file':
            key_file = next(it)
        elif a == '--reset-spend':
            reset_spend = True
        else:
            rest.append(a)

    if _total_budget <= 0:
        sys.exit('error: --total-budget USD is required (set it ~10-15% below your free credit balance)')

    if key_file:
        with open(key_file, encoding='utf-8') as f:
            _api_key = f.read().strip()
    else:
        _api_key = os.environ.get('CLAUDE_API_WORKERS_KEY', '').strip()
    if not _api_key:
        sys.exit('error: set CLAUDE_API_WORKERS_KEY or pass --key-file PATH (do NOT set ANTHROPIC_API_KEY globally)')

    if reset_spend and os.path.exists(SPEND_FILE):
        os.remove(SPEND_FILE)
    _spent = _load_spend(SPEND_FILE)
    if _total_budget - _spent < MIN_SESSION_USD:
        sys.exit(f'already spent ${_spent:.2f} / ${_total_budget:.2f} (see {SPEND_FILE}; use --reset-spend if credits refreshed)')

    workers.child_env = _api_child_env
    workers.launch = _api_launch
    workers.log(f'API mode enabled: ${_spent:.2f} already spent, cap ${_total_budget:.2f} (${_total_budget - _spent:.2f} left)')
    workers.main(rest)


if __name__ == '__main__':
    main(sys.argv[1:])