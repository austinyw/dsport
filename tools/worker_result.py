"""The final report of a worker or verifier session: its JSON Schema, and the checks workers.py makes before it
acts on one (worker-structured-results).

`claude -p --json-schema` and `codex exec --output-schema` make the session answer with an object of SCHEMAS[role].
A report without one (Gemini, an old log, a session that only wrote its closing lines) is read from its
`key: value` lines instead. Both go through the same checks: read() returns string fields and the list of errors,
and a caller must not act on a report with errors.

  worker_result.py --selftest
"""
import json
import re
import sys

OUTCOMES = ('done', 'needs-user', 'failed', 'parked', 'no-task', 'infra-error')
VERIFY_CHECKS = ('check-done-when', 'check-scenarios', 'check-behavior', 'check-loosened', 'check-todo-delta',
                 'check-followups')
WORKER_KEYS = ('slug', 'outcome', 'why', 'proposed', 'consulted')
VERIFIER_KEYS = VERIFY_CHECKS + ('verdict', 'reasons')
SLUG = re.compile(r'[a-z0-9][a-z0-9._-]*', re.I)
NO_SLUG = ('', 'none', 'n/a', '-')


def _object(props):
    """An object schema with every property required and no other allowed (what Codex's strict mode asks for)."""
    return {'type': 'object', 'properties': props, 'required': list(props), 'additionalProperties': False}


def _text(description, *enum):
    return {'type': 'string', 'description': description, **({'enum': list(enum)} if enum else {})}


def _list(description):
    return {'type': 'array', 'items': {'type': 'string'}, 'description': description}


def _check(name):
    status = ('pass', 'fail') if name == 'check-done-when' else ('pass', 'fail', 'n/a')
    return _object({'status': _text('the result of this check', *status),
                    'evidence': _text('one sentence of evidence you produced yourself')})


SCHEMAS = {
    'worker': _object({
        'slug': _text('the task you claimed, or none'),
        'outcome': _text('how the task ended', *OUTCOMES),
        'why': _text('one sentence'),
        'proposed': _list('slugs of the new task files; empty when none'),
        'consulted': _list('doc paths and kb.py queries you used; empty when none'),
    }),
    'verifier': _object({
        **{k: _check(k) for k in VERIFY_CHECKS},
        'verdict': _text('pass only when no check failed', 'pass', 'fail'),
        'reasons': _text('on fail, what the author must fix, as one paragraph; on pass none'),
    }),
}
TYPES = {'object': dict, 'array': list, 'string': str}


def schema_errors(value, schema, where='result'):
    """What is wrong with VALUE against SCHEMA (the JSON Schema subset used in SCHEMAS), as a list of messages."""
    if not isinstance(value, TYPES[schema['type']]):
        return [f'{where} is not of type {schema["type"]}']
    if 'enum' in schema and value not in schema['enum']:
        return [f'{where} is {value!r}, not one of {", ".join(schema["enum"])}']
    errors = []
    if schema['type'] == 'object':
        props = schema['properties']
        errors += [f'{where} has no {k}' for k in schema['required'] if k not in value]
        errors += [f'{where} has an unknown key {k}' for k in value if k not in props]
        for k in props:
            if k in value:
                errors += schema_errors(value[k], props[k], k)
    elif schema['type'] == 'array':
        for i, item in enumerate(value):
            errors += schema_errors(item, schema['items'], f'{where}[{i}]')
    return errors


def fields_of(text, keys):
    """The `key: value` lines of a session's closing text whose key is in KEYS (the last one wins)."""
    out = {}
    for line in text:
        k, sep, v = line.strip().partition(':')
        if sep and k.strip().lower() in keys:
            out[k.strip().lower()] = v.strip()
    return out


def is_no_task(text, fields):
    """Whether a session's closing text says it claimed nothing: `outcome: NO TASK`, `slug: none`, or (no summary
    fields) a bare `NO TASK` line. Never the words anywhere in the text: a task about NO-TASK sessions says them in
    its own result (workers-claim-race, 2026-12-12: its DONE was logged NO-TASK and never verified or merged)."""
    outcome = fields.get('outcome', '').strip('` ').upper().replace('-', ' ')
    if outcome == 'NO TASK':
        return True
    if 'slug' in fields:
        return fields['slug'].strip('` ').lower() in NO_SLUG and outcome in ('', 'FAILED', 'PARKED')
    return any(line.strip().strip('`*').upper().startswith('NO TASK') for line in text)


def structured(res):
    """The report object of a final_result dict: `structured_output` (Claude), or a result text that is one JSON
    object (Codex). None when the session wrote text."""
    if res.get('structured_output') is not None:
        return res['structured_output']
    text = (res.get('result') or '').strip()
    if text.startswith('{'):
        try:
            return json.loads(text)
        except ValueError:
            pass
    return None


def _flat(value):
    if isinstance(value, list):
        return ', '.join(str(v) for v in value) or 'none'
    if isinstance(value, dict):
        return f'{value.get("status", "")} - {value.get("evidence", "")}'
    return ' '.join(str(value).split())


def read(res, role='worker', task=None):
    """(fields, errors) of a final_result dict: its report as one-line strings by key, and why it must not be
    acted on ([] when it is sound; no fields at all means the session gave no report). TASK: the one slug this
    worker was told to do. A verifier's missing checks in a text report are left to workers.require_checks."""
    keys = WORKER_KEYS if role == 'worker' else VERIFIER_KEYS
    obj = structured(res)
    if obj is not None:
        errors = schema_errors(obj, SCHEMAS[role])
        fields = {k: _flat(obj[k]) for k in keys if k in obj} if isinstance(obj, dict) else {}
    else:
        errors = []
        text = (res.get('result') or '').strip().splitlines()
        fields = fields_of(text, keys)
        if role == 'worker':
            if is_no_task(text, fields):
                fields.update(slug='none', outcome='no-task')
            elif 'outcome' in fields:
                fields['outcome'] = re.sub(r'[ _]', '-', fields['outcome'].strip('`*. ').lower())
            if not {'slug', 'outcome'} & set(fields):
                return {}, ['no report']
            errors += [f'result has no {k}' for k in ('slug', 'outcome') if k not in fields]
            if 'outcome' in fields and fields['outcome'] not in OUTCOMES:
                errors.append(f'outcome is {fields["outcome"]!r}, not one of {", ".join(OUTCOMES)}')
        else:
            if 'verdict' in fields:
                fields['verdict'] = fields['verdict'].strip('`*. ').lower()
            if fields.get('verdict') not in ('pass', 'fail'):
                errors.append('no verdict')
    if role == 'worker' and 'slug' in fields:
        slug = fields['slug'] = fields['slug'].strip('` ')
        if is_no_task([], fields):
            fields['outcome'] = 'no-task'       # claimed nothing: not a failed task
        elif fields.get('outcome') != 'infra-error':
            if slug.lower() in NO_SLUG or not SLUG.fullmatch(slug):
                errors.append(f'slug {slug!r} is not a task slug')
            elif task and slug != task:
                errors.append(f'slug is {slug}, but this worker was started for {task}')
    return fields, errors


def selftest():
    good = {'slug': 'a-task', 'outcome': 'done', 'why': 'It\nworks.', 'proposed': [], 'consulted': ['a.md', 'kb.py x']}
    want = {'slug': 'a-task', 'outcome': 'done', 'why': 'It works.', 'proposed': 'none', 'consulted': 'a.md, kb.py x'}
    assert read({'structured_output': good, 'result': 'outcome: failed'}) == (want, [])
    assert read({'result': json.dumps(good)}, task='a-task') == (want, [])          # Codex
    for change, word in (({'outcome': 'DONE'}, 'outcome is'), ({'outcome': 'finished'}, 'outcome is'),
                         ({'why': None}, 'why is not'), ({'proposed': 'none'}, 'proposed is not'),
                         ({'consulted': [1]}, 'consulted[0]'), ({'extra': 'x'}, 'unknown key extra'),
                         ({'slug': 'none'}, 'not a task slug'), ({'slug': '../main'}, 'not a task slug'),
                         ({'slug': 'a b'}, 'not a task slug')):
        errors = read({'structured_output': {**good, **change}})[1]
        assert len(errors) == 1 and word in errors[0], (change, errors)
    for key in good:
        errors = read({'structured_output': {k: v for k, v in good.items() if k != key}})[1]
        assert errors == [f'result has no {key}'], errors
    assert read({'structured_output': []})[1] and read({'structured_output': 'done'})[1]
    assert 'started for b' in read({'structured_output': good}, task='b')[1][0]
    none = {**good, 'slug': 'none', 'outcome': 'no-task'}
    assert read({'structured_output': none}, task='b')[1] == []
    fields, errors = read({'structured_output': {**none, 'outcome': 'failed'}})
    assert fields['outcome'] == 'no-task' and not errors
    assert read({'structured_output': {**none, 'outcome': 'infra-error'}})[1] == []
    # closing lines, when a session gave no object
    fields, errors = read({'result': 'All good.\nslug: `a-task`\noutcome: Needs-User\nwhy: ask'})
    assert fields == {'slug': 'a-task', 'outcome': 'needs-user', 'why': 'ask'} and not errors, (fields, errors)
    assert read({'result': 'NO TASK\nwhy: held'})[0]['outcome'] == 'no-task'
    assert read({'result': 'I am done.'}) == ({}, ['no report']) and read({}) == ({}, ['no report'])
    assert read({'result': 'slug: a-task'})[1] == ['result has no outcome']
    assert read({'result': 'slug: a-task\noutcome: done, mostly'})[1]
    # the closing texts of 2026-12-12 (summary.log): w3's DONE named NO TASK in its why
    for text, none_claimed in (
            (['slug: workers-claim-race', 'outcome: done', 'why: ... NO-TASK says outcome NO TASK, never failed'], False),
            (['slug: none', 'outcome: failed', 'why: No free ready task was available to claim'], True),
            (['slug: none', 'outcome: NO TASK', 'why: session.py start reported no free ready task'], True),
            (['NO TASK', 'why: every ready task is held'], True),
            (['slug: none', 'outcome: parked', 'why: NO TASK, every ready task is already held'], True),
            (['slug: x', 'outcome: NO-TASK'], True),
            (['slug: `ds2-start-menu-music`', 'outcome: done'], False),
            (['I fixed the NO TASK label.'], False)):
        assert is_no_task(text, fields_of(text, WORKER_KEYS)) is none_claimed, text
        assert (read({'result': '\n'.join(text)})[0].get('outcome') == 'no-task') is none_claimed, text
    # the verifier's report
    check = {'status': 'pass', 'evidence': 'ran it'}
    report = {**{k: check for k in VERIFY_CHECKS}, 'verdict': 'pass', 'reasons': 'none'}
    fields, errors = read({'structured_output': report}, 'verifier')
    assert not errors and fields['check-loosened'] == 'pass - ran it' and fields['verdict'] == 'pass'
    for change in ({'verdict': 'maybe'}, {'check-done-when': {'status': 'n/a', 'evidence': ''}},
                   {'check-loosened': 'pass'}, {'check-loosened': {'status': 'pass'}}):
        assert len(read({'structured_output': {**report, **change}}, 'verifier')[1]) == 1, change
    fields, errors = read({'result': 'Ran it.\ncheck-done-when: fail - x\nVerdict: FAIL\nreasons: r'}, 'verifier')
    assert not errors and fields['verdict'] == 'fail' and fields['check-done-when'] == 'fail - x'
    assert read({'result': 'out of turns'}, 'verifier') == ({}, ['no verdict'])
    print('worker_result.py selftest: ok')


if __name__ == '__main__':
    selftest() if sys.argv[1:] == ['--selftest'] else sys.exit(__doc__)
