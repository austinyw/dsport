"""Adapt Codex shell events to the shared dsport command policy."""
import json
import sys

from claude_guard import check_pre, stop_requested


def decision(event):
    command = event['tool_input']['command']
    reason = check_pre(command, stop_requested())
    if reason:
        return {'hookSpecificOutput': {'hookEventName': 'PreToolUse',
                                       'permissionDecision': 'deny',
                                       'permissionDecisionReason': reason}}


if __name__ == '__main__':
    if '--selftest' in sys.argv:
        for cmd in ('cd ..', 'git commit --no-gpg-sign', 'gemrb.exe'):
            assert decision({'tool_input': {'command': cmd}})['hookSpecificOutput']['permissionDecision'] == 'deny'
        assert not decision({'tool_input': {'command': 'git status'}})
    else:
        print(json.dumps(decision(json.load(sys.stdin)) or {}))
