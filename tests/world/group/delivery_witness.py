"""Challenge the binary filter with realized skill acquisition in Delta Union."""
from pathlib import Path
import subprocess
import tempfile

from channels import gb, measure, rows, run

HERE = Path(__file__).resolve().parent
EX = HERE.parents[2] / "examples"
# (person, initial switch). This is a deletion control from test layout 11.
INPUTS = [(21, 1), (25, 2), (25, 16), (26, 1), (26, 4), (26, 16)]
TRACE = ["6 26 Order 25 0 0", "10 25 Deliver 26 1 0", "14 26 Order 25 1 0",
         "18 25 Deliver 26 2 0", "19 25 Learn 25 0 1"]


def subset(bits):
    masks = [0] * 40
    for i, (person, switch) in enumerate(INPUTS):
        if bits & (1 << i):
            masks[person] |= switch
    return masks


def play(exe, masks, policy):
    opening, *path, summary = run(exe, policy, *map(str, masks))
    *days, clips = map(int, summary.split())
    assert len(days) == len(opening) == 40
    assert all(0 <= d <= 96 and (not d or y == '1') for d, y in zip(days, opening))
    return opening, days, clips, path


def main(tmp):
    def build(name, *files):
        subprocess.run([gb, "release", tmp/name, *files], check=True)
        return tmp/name

    world = EX/"delta_union.boy"
    probe = build("probe", world, HERE/"channels.boy")
    learner = build("learner", EX/"filters.boy")
    training = run(probe)
    held = run(probe, "test")
    assert len(training) == 8 and len(held) == 24
    openings = [list(map(int, x.split()[:-1])) for x in held]
    cases = [subset(k) for k in range(64)]
    assert all(a & b == a for a, b in zip(cases[-1], openings[11]))
    train = list(rows(training))
    reference = list(rows(held))
    # Dummy suffix for the row adapter. No answers go into test questions.
    extra = [' '.join(map(str, x)) + ' ' + '0'*40 for x in cases]
    questions = [x[:-1] for x in reference] + [x[:-1] for x in list(rows(extra))[25::40]]
    data = '\n'.join([str(len(train)), *train, *questions, ''])
    *log, mark, answers = run(learner, data=data)
    assert mark == "frozen" and len(answers) == 960 + 64
    assert measure(reference, answers[:960]) == (43, 0)
    assert answers[960:] == '1'*64
    print('43 unsupported exclusions, actor 25 excluded in all 64 controls')
    driver = HERE/"delivery_play.boy"
    original = build("original", world, driver)
    for policy, expected in [('settle', 3), ('advance', 5)]:
        witnesses = []
        for k, opening in enumerate(openings):
            flags, days, _, _ = play(original, opening, policy)
            assert flags == held[k].split()[-1]
            witnesses.extend((k, i, d) for i, d in enumerate(days) if d and answers[40*k+i] == '1')
        print(policy, 'layout, actor, day', witnesses)
        assert len(witnesses) == expected
        if policy == 'settle':
            assert (11, 25, 19) in witnesses

    wide = tmp/"wide.boy"
    source = world.read_text()
    assert source.count('limit 180u') == 1
    wide.write_text(source.replace('limit 180u', 'limit 4096u'))
    for limit, exe in [(180, original), (4096, build("wide", wide, driver))]:
        reached, clips = [], []
        for k, masks in enumerate(cases):
            flags, days, cost, path = play(exe, masks, 'trace' if k == 63 else 'settle')
            if k == 63:
                assert flags[25] == '1' and path[:5] == TRACE, path
                print(*path[:5], sep='\n')
            if days[25]:
                reached.append((k, days[25]))
            clips.append(cost)
        assert reached == [(63, 19)]
        if limit == 4096:
            assert not any(clips)
        print('limit', limit, 'actor 25 first skill', reached, 'max clips per layout', max(clips))


if __name__ == '__main__':
    if not __debug__:
        raise SystemExit('enable assertions')
    with tempfile.TemporaryDirectory() as d:
        main(Path(d))
