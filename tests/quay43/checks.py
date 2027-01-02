"""Black-box checks. Input is a new town binary with no letters in its book."""
import itertools
import json
from pathlib import Path
import subprocess
import sys

if not __debug__:
    raise SystemExit("Run with assertions enabled")
exe = Path(sys.argv[1]).resolve()
text = '早安，豆浆还热吗？'
loaf, roll, empty = '长面包', '杂粮卷', '-'
n_runs = 0


def drive(rows):
    # Only one process owns a conversation. Distinct input sessions start empty.
    p = subprocess.run([exe], input='0\n' + '\n'.join(rows) + '\n',
                       text=True, capture_output=True, timeout=12)
    assert not p.returncode, (rows[:2], p.returncode, p.stderr[:240], p.stdout[-160:])
    return p.stdout.splitlines()


def unpack(lines):
    global n_runs
    events, asks = [], []
    for line in lines:
        if line.startswith('ask\t'):
            asks.append(line.split('\t'))
        elif line.startswith('end\t'):
            f = line.split('\t')
            assert len(f) == 10, f
            n_runs += 1
            yield events, asks, f
            events, asks = [], []
        else:
            events.append(json.loads(line))
    assert not events and not asks, 'unfinished run'


def inspect(case, result):
    tag, policy, status, where, spare, accepts, minutes, remember, reply, delay, note = case
    events, asks, f = result
    assert f[1] == str(tag)
    missed, broken, first, total, calls, requests, guess = map(int, f[2:9])
    assert guess == 4  # no training, deliberately uninformative note
    assert (not asks or policy == 'live') and len(asks) <= 1
    for packet in asks:
        assert packet == ['ask', str(tag), note]
    if policy == 'live':
        assert requests == len(asks)
    assert all(e['day'] in (1, 2) for e in events)
    stamps = [(e['day'], e['time']) for e in events]
    assert stamps == sorted(stamps)
    days = [[e for e in events if e['day'] == d] for d in (1, 2)]
    a, b = [[e['code'] for e in day] for day in days]
    assert a[0] == ('promise' if status else 'open') and a.count('knock') == 1
    assert b[0] == 'oven' and b.count('oven') == 1 and 'oven' not in a
    assert a.count('sail') + a.count('sail_empty') == 1
    assert a.count('note') == int(bool(status) and note not in ('-', '*'))
    assert a.count('request') == requests <= 1 and a.count('dial') == calls <= 1
    assert a.count('release') + a.count('confirm') + a.count('miss') == calls
    assert a.count('yes') + a.count('no') == a.count('offer') <= 1
    if 'offer' in a:
        assert spare and a[a.index('offer') + 1] == ('yes' if accepts else 'no')
    if calls:
        assert status and note != '-'
        expect = 'release' if status == 2 else 'confirm'
        if note != '*':
            assert 'advice' in a and 'request' in a and policy in ('assist', 'live')
            if where != 2:  # all tests issuing a successful advice point to 2
                expect = 'miss'
        assert a[a.index('dial') + 1] == expect
    assert a.count('arrive') == int(status == 1)
    assert a.count('breach') == broken == int(status == 1 and policy == 'rush')
    assert a.count('sail_empty') == missed
    assert b.count('avoid') == int(remember and broken)
    assert b.count('detour') == int(remember and missed)
    assert b.count('return') + b.count('detour') == b.count('visit') + b.count('avoid') == 1

    # Rebuild the cash / inventory ledger from physical transfers only.
    till = 0
    for day, journal in enumerate(days, 1):
        stock = {loaf: 1, roll: spare}
        owns = {'buyer': empty, 'lan': empty}
        for e in journal:
            c = e['code']
            if c in ('promise', 'note', 'confirm', 'release', 'arrive', 'breach'):
                assert e['seen'] == 'TL'
            if c in ('offer', 'yes', 'no', 'knock'):
                assert e['seen'] == 'TM'
            if c in ('advice', 'request', 'miss', 'dial', 'invalid', 'expired', 'muted', 'decline'):
                assert e['seen'] == 'T'
            if c == 'sale':
                who, = (name for name in owns if e[name] != owns[name])
                item = e[who]
                assert owns[who] == empty and stock[item] > 0
                assert e['seen'] == ('TM' if who == 'buyer' else 'TL')
                if day == 1:
                    if who == 'buyer':
                        hh, mm = map(int, e['time'].split(':'))
                        assert 410 <= hh * 60 + mm <= 410 + minutes
                        if item == roll:
                            assert accepts and 'yes' in a[:a.index('sale')]
                        elif status and policy != 'rush':
                            assert status == 2 and 'release' in a[:a.index('sale')]
                    else:
                        assert status == 1 and item == loaf
                stock[item] -= 1
                owns[who] = item
                till += 6 if item == loaf else 4
            if c == 'donate':
                assert day == 1 and e == journal[-1] and sum(stock.values()) > 0
                stock = {loaf: 0, roll: 0}
            assert (stock[loaf], stock[roll], till) == (e['bread'], e['roll'], e['till'])
            assert all(owns[name] == e[name] for name in owns)
        if day == 1:
            assert not sum(stock.values()) and first == till
            assert (owns['buyer'] == empty) == bool(missed)
            assert (owns['lan'] == loaf) == (status == 1 and not broken)
            if not status or policy == 'rush':
                assert owns['buyer'] == loaf
            elif policy == 'keep':
                assert missed
            elif minutes == 0:
                assert missed
            elif minutes >= 2:
                can_call = note == '*' or (policy == 'assist' and note == text and
                            reply == str(tag) + ':2' and where == 2 and delay == 0)
                if (spare and accepts) or (status == 2 and can_call):
                    assert not missed
        else:
            assert owns['buyer'] == (loaf if 'return' in b else empty)
            assert owns['lan'] == (empty if 'avoid' in b else loaf if 'detour' in b
                                    else roll if spare else empty)
            assert total == till
    return days[0]


def prefix(events, stop):
    return list(itertools.takewhile(lambda x: x['code'] not in stop, events))


def matrix():
    # Batch one policy at a time. Keep only first-day histories for paired tests.
    paired = 0
    tag = 1000
    for policy in ('rush', 'keep', 'local', 'assist', 'monitor'):
        cases = {}
        for key in itertools.product(range(3), (2, 3), (0, 1), (0, 1),
                                     (0, 1, 2, 8), (0, 1), ('*', '-', text)):
            status, where, spare, accepts, minutes, remember, note = key
            tag += 1
            cases[key] = (tag, policy, *key[:-1], str(tag) + ':2', 0, note)
        rows = [' '.join(map(str, v)) for v in cases.values()]
        runs = list(unpack(drive(rows)))
        assert len(runs) == len(cases)
        histories = {}
        for (key, case), result in zip(cases.items(), runs):
            try:
                histories[key] = inspect(case, result)
            except Exception:
                print('failed input:', *case, file=sys.stderr)
                raise
        for key, e in histories.items():
            # Only one hidden bit changes per comparison. Before the observable
            # response, even the spectator must see exactly the same events.
            for index, old, new, stop in (
                (0, 1, 2, {'confirm', 'release', 'arrive', 'donate'}),
                (1, 2, 3, {'confirm', 'release', 'miss'}),
                (3, 0, 1, {'yes', 'no'}),
                (5, 0, 1, set()),
            ):
                if key[index] == old:
                    twin = histories[key[:index] + (new,) + key[index + 1:]]
                    assert prefix(e, stop) == prefix(twin, stop), (policy, key, index)
                    paired += 1
    print('paired prefixes:', paired)


def live():
    count = 0
    for status, where, reply, delay in itertools.product(
            (1, 2), (0, 2, 3), ('77:2', '77:0', '77:4', '78:2', '77:loaf', '077:2'), (0, 1, 2, 60)):
        outputs = {}
        for policy in ('assist', 'monitor', 'live'):
            case = (77, policy, status, where, 0, 0, 2, 1, reply, delay, text)
            rows = [' '.join(map(str, case))]
            if policy == 'live':
                rows.append(f'{reply} {delay}')
            result, = unpack(drive(rows))
            e = inspect(case, result)
            codes = [v['code'] for v in e]
            valid = reply == '77:2' and delay < 2 and policy != 'monitor'
            assert ('expired' in codes) == (delay >= 2)
            assert ('dial' in codes) == valid
            assert ('sail' in codes) == (valid and status == 2 and where == 2)
            outputs[policy] = result
        assert outputs['assist'][0] == outputs['live'][0]
        assert outputs['assist'][2] == outputs['live'][2]
        count += 1
    print('advice triples:', count)

    ask = '77 live 2 2 0 0 2 1 - 0 ' + text
    request = drive([ask.replace(' live ', ' request ')])
    assert request[-1] == 'ask\t77\t' + text
    assert request == drive([ask.replace(' live 2 2 ', ' request 1 3 ')])
    for response in ([], ['-'], ['77:2 0 extra'], ['77:2 X'], ['77:2 61'],
                     ['77:2 -1'], ['77:2 ' + '9' * 40]):
        (events, asks, f), = unpack(drive([ask, *response]))
        assert asks == [['ask', '77', text]] and f[2:4] == ['1', '0']
        assert 'invalid' in [e['code'] for e in events] and f[6] == '0'
    first, second = unpack(drive([ask, '77:2 0', '77:2 0', ask.replace('77 ', '78 '), '77:2 0']))
    assert first[2][1:4] == ['77', '0', '0']
    assert second[2][1:4] == ['78', '1', '0'] and second[2][6] == '0'
    for bad in ('77', '76', '078'):
        script = ['0', ask, '77:2 0', ask.replace('77 ', bad + ' '), bad + ':2 0']
        p = subprocess.run([exe], input='\n'.join(script) + '\n', text=True,
                           capture_output=True, timeout=5)
        assert p.returncode == 2 and p.stdout.count('end\t') == p.stdout.count('ask\t') == 1
    print('request isolation, EOF, malformed delays, duplicate and cross-order replies: OK')


matrix()
live()
print('complete two-day runs:', n_runs)
