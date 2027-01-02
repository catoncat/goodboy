"""Exercise the process boundary using a fake CLI in an isolated PATH."""
import json
import os
from pathlib import Path
import shlex
import subprocess
import sys
import tempfile

GOOD = '11:1\n44:2'
CASES = [
    ('user_message', GOOD, 'ok'),
    ('reasoning', '44:2\n11:0', 'ok'),
    ('error', '44:2\n11:0', 'ok'),
    ('bad_route', '11:4\n44:0', 'invalid_reply'),
    ('duplicate', '11:1\n11:2', 'invalid_reply'),
    ('missing', '11:0', 'invalid_reply'),
    ('wrong_id', '11:0\n45:2', 'invalid_reply'),
    ('mismatch', GOOD, 'invalid_reply'),
    ('command_execution', GOOD, 'unexpected_event'),
    ('mcp_tool_call', GOOD, 'unexpected_event'),
    ('weird', GOOD, 'unexpected_event'),
    ('unknown_top', GOOD, 'unexpected_event'),
    ('empty_item', GOOD, 'unexpected_event'),
    ('missing_item', GOOD, 'unexpected_event'),
    ('null_item', GOOD, 'unexpected_event'),
    ('list_item', GOOD, 'unexpected_event'),
    ('misplaced_item', GOOD, 'unexpected_event'),
    ('missing_text', GOOD, 'unexpected_event'),
    ('incomplete', GOOD, 'incomplete_turn'),
    ('failed', GOOD, 'incomplete_turn'),
    ('timeout', '', 'timeout'),
]

def stream(what, reply):
    data = [{'type':'thread.started'}, {'type':'turn.started'}]
    if what in ('user_message','reasoning','error','command_execution','mcp_tool_call','weird'):
        field = 'message' if what == 'error' else 'text'
        data.append({'type':'item.completed','item':{'type':what,'id':'i0',field:'test'}})
    elif what == 'unknown_top':
        data.append({'type':'business.as.usual'})
    elif what == 'missing_item':
        data.append({'type':'item.completed'})
    elif what in ('empty_item','null_item','list_item','missing_text'):
        item = {'empty_item':{},'null_item':None,'list_item':[],
                'missing_text':{'type':'agent_message','id':'i0'}}[what]
        data.append({'type':'item.completed','item':item})
    text = '11:0\n44:1' if what == 'mismatch' else reply
    data.append({'type':'item.completed','item':{'type':'agent_message','id':'i1','text':text}})
    if what == 'failed':
        data.append({'type':'turn.failed'})
    elif what != 'incomplete':
        data.append({'type':'turn.completed'})
    if what == 'misplaced_item':
        data[-1]['item'] = {}
    return '\n'.join(map(json.dumps,data))

def main():
    if not __debug__:
        raise SystemExit('enable assertions')
    bridge = Path(__file__).with_name('advise.py')
    with tempfile.TemporaryDirectory() as td:
        src = Path(td)/'codex'
        for what, reply, status in CASES:
            src.write_text(
                '#!/bin/sh\nset -eu\nwhile [ "$1" != "-o" ]; do shift; done\nshift\n'
                + ('/bin/sleep 3\n' if what=='timeout' else '')
                + "printf '%s\\n' " + shlex.quote(stream(what,reply)) + '\n'
                + "printf '%s\\n' " + shlex.quote(reply) + ' > "$1"\n')
            src.chmod(0o755)
            timeout = '1' if what == 'timeout' else '10'
            p = subprocess.run([sys.executable,'-B',str(bridge),'--live','--timeout',timeout],
                env=dict(os.environ,PATH=td),input='ask\t11\t用例\nask\t44\t用例\n',
                text=True,capture_output=True,check=True,timeout=15)
            audit = json.loads(p.stderr)
            assert audit['status'] == status, (what,audit)
            if status == 'ok':
                assert p.stdout == '\n'.join(sorted(reply.splitlines()))+'\n'
            else:
                assert p.stdout == '11:4\n44:4\n'
    print('fake transport:',len(CASES),'cases ok')

if __name__=='__main__':
    main()
