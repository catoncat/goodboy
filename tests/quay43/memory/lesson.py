"""Replay the development diagnostic using the stock Goodboy compiler."""
import itertools
from pathlib import Path
import random
import subprocess
from tempfile import TemporaryDirectory

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
GB = ROOT / 'build' / 'goodboy'


def read_rows(path):
    rows = []
    for line in path.read_text(encoding='utf-8').splitlines():
        _, _, label, message = line.split('\t')
        rows.append((int(label), message))
    return rows


def invoke(binary, rows, messages, *args):
    data = [str(len(rows))]
    for label, note in rows:
        data.extend((str(label), note))
    data.extend(messages)
    return subprocess.check_output(
        [binary, *args], input='\n'.join(data) + '\n', encoding='utf-8', timeout=20
    ).splitlines()


def predict(binary, rows, questions):
    # Scoring labels never enter the ordinary prediction process.
    result = invoke(binary, rows, [note for _, note in questions])
    assert len(result) == len(questions) and set(result) <= set('01234')
    return [int(x) for x in result]


def score(questions, predictions):
    right = sum(k == p for (k, _), p in zip(questions, predictions))
    skipped = predictions.count(4)
    return right, len(questions) - right - skipped, skipped


def changes(before, after):
    return [(i, a, b) for i, (a, b) in enumerate(zip(before, after), 1) if a != b]


def probes():
    # An editorially labelled development stress test, not a blind corpus.
    yes = ('早安，我就在@', '我会留在@', '今晚来@吧', '今天我在@', '今天就在@等',
           '过来@', '@有人', '@这会儿就我', '@灯还亮着', '我在@，多带一只')
    no = ('不要来@', '@不用来', '别去@', '前几天在@，现在早走了', '我在@，千万别来',
          '我在@，别来', '别来@', '@今天不开', '我刚从@回来', '今天不方便去@')
    neither = ('@和#里选一家，我还没想好', '不是@也不是#', '我从@去#还没到', '我不在@，也不在#')
    one = ('别去#，我在@', '我先去#，现在到@了', '@见，#明天再说', '我在@，#不用去了',
           '我在@，不是#', '我改去@，不在#了', '以前我在#，眼下是@')
    names = ('码头', '织坊', '邮局')
    panel = []
    for i, a in enumerate(names, 1):
        panel.extend((i, m.replace('@', a)) for m in yes)
        panel.extend((0, m.replace('@', a)) for m in no)
        for b in names:
            if a == b:
                continue
            panel.extend((0, m.replace('@', a).replace('#', b)) for m in neither)
            panel.extend((i, m.replace('@', a).replace('#', b)) for m in one)
    return panel


def check_renaming(binary, rows, dev, original):
    rng = random.Random(91872)
    alphabet = sorted(set(''.join(s for _, s in rows + dev)))
    for perm in itertools.permutations((1, 2, 3)):
        labels = (0, *perm, 4)
        indices = rng.sample(range(2000), len(alphabet))
        symbols = str.maketrans({a: chr(0x4000 + b) for a, b in zip(alphabet, indices)})

        def rename(samples):
            return [(labels[k], s.translate(symbols)) for k, s in samples]

        got = predict(binary, rename(rows), rename(dev))
        assert got == [labels[p] for p in original]
    print('renaming: 6 permutations x 16 messages passed')
    assert predict(binary, [(1, '甲'), (2, '甲')], [(0, '甲')]) == [4]
    assert predict(binary, [(1, '甲'), (1, '甲')], [(0, '甲')]) == [1]


def replay(folder):
    course = read_rows(HERE.parent / 'course.tsv')
    dev = read_rows(HERE.parent / 'dev.tsv')
    panel = probes()
    assert (len(course), len(dev), len(panel)) == (24, 16, 126)
    print('scores: correct / incorrect / defer')
    for tag, source in [('first', HERE.parent / 'first.boy'),
                        ('route', ROOT / 'examples' / 'route.boy')]:
        binary = folder / tag
        subprocess.run([GB, 'release', binary, source, HERE / 'lesson.boy'],
                       check=True, timeout=60)
        print(tag, 'development', score(dev, predict(binary, course, dev)))
        before = predict(binary, course, panel)
        print(tag, 'stress', score(panel, before))
    for n in (0, 4, 12, 24):
        print('history', n, score(dev, predict(binary, course[:n], dev)))
    loo = [predict(binary, course[:i] + course[i + 1:], [note])[0]
           for i, note in enumerate(course)]
    print('leave one out', score(course, loo))
    original = predict(binary, course, dev)
    check_renaming(binary, course, dev, original)

    failures = [row for row, p in zip(panel, before) if p != 4 and row[0] != p]
    assert failures
    for row, p in zip(panel, before):
        if p != 4 and row[0] != p:
            print('wrong', p, 'expected', *row)
    label, line = failures[0]
    # Only a single confirmed failure crosses this boundary.
    shard, = invoke(binary, course, [str(label), line], 'shard')
    assert shard and shard in line
    print('first correction', line, label, 'shortest cue', shard)
    # Verify the minimum independently through the ordinary prediction CLI.
    attempts = 0
    for size in range(1, len(shard) + 1):
        for start in range(len(line) - size + 1):
            cue = line[start:start + size]
            attempts += 1
            if predict(binary, course + [(label, cue)], [(label, line)]) == [label]:
                assert cue == shard
                break
        else:
            continue
        break
    else:
        raise AssertionError('the proposed correction does not work')
    print('independent substring checks', attempts)
    for name, cue in [('whole', line), ('short', shard), ('drop one', shard[1:])]:
        adjusted = course + [(label, cue)]
        after = predict(binary, adjusted, panel)
        also = predict(binary, adjusted, dev)
        print(name, cue, 'stress', score(panel, after), 'development', score(dev, also))
        print('changed stress rows', changes(before, after))
        print('changed development rows', changes(original, also))


if __name__ == '__main__':
    if not __debug__:
        raise SystemExit('Enable assertions')
    with TemporaryDirectory(prefix='goodboy-route.') as scratch:
        replay(Path(scratch))
