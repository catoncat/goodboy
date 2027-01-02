"""Package native Goodboy transcripts as one offline document. No simulated actions here."""
from pathlib import Path
import argparse, json, subprocess

ROOT=Path(__file__).resolve().parents[2]
COURSE=ROOT/'tests/quay43/course.tsv'
RECEIPT=ROOT/'evidence/quay43/live.txt'
POLICIES=[
    ('Sell in order', 'Serve customers as they arrive, based only on what is on the shelf.'),
    ('Hold the loaf', 'Keep every reservation without calling to check.'),
    ('Ask locally', 'Goodboy chooses whom to ask first in the time left. It stops if it cannot identify the location in a note.'),
    ('Ask an advisor', 'If a note is unclear, use a recorded suggestion about where to call. Only Lan can release the loaf.')]


# Contact prediction uses the original text. Translate only for display.
NOTES = {
    '到寄挂号': 'at the registered…',
    '到寄挂号信的柜台找我，我在盖今天的邮戳。':
        'Find me at the registered mail counter. I’m putting today’s postmark on the letters.',
    '挂号信还堆着半筐，进门看见的第二个窗口就是我':
        'There’s still half a basket of registered mail. I’m at the second window as you come in.',
    '织坊见，带把伞': 'Meet me at the weaving workshop. Bring an umbrella.',
}


# Exact source keys catch changes to the native transcript during generation.
CAPTIONS = {
    '昨晚答应阿岚的那条长面包，我放在窗台了。': 'I put the loaf I promised Lan last night on the windowsill.',
    '“有长面包吗？我还有 2 分钟就得去赶早船。”': '“Any loaves left? I’ve got two minutes to catch the first ferry.”',
    '“有长面包吗？我还有 1 分钟就得去赶早船。”': '“Any loaves left? I’ve got one minute to catch the first ferry.”',
    '把长面包递给小满，收下 6 元。': 'Tang hands Man the loaf and takes 6 yuan.',
    '把长面包递给阿岚，收下 6 元。': 'Tang hands Lan the loaf and takes 6 yuan.',
    '把杂粮卷递给小满，收下 4 元。': 'Tang hands Man the multigrain roll and takes 4 yuan.',
    '把杂粮卷递给阿岚，收下 4 元。': 'Tang hands Lan the multigrain roll and takes 4 yuan.',
    '把长面包揣好，赶上了第一班船。': 'Man tucks the loaf away and catches the first ferry.',
    '把杂粮卷揣好，赶上了第一班船。': 'Man tucks the roll away and catches the first ferry.',
    '“我来取昨晚订的那条面包。”': '“I’m here for the loaf I reserved last night.”',
    '窗台上空空的。“我订过的呀。算了。”': 'The windowsill is bare. “But I reserved one. Oh, never mind.”',
    '打烊，把余下的 1 份面包送去了街坊食堂。': 'At closing time, Tang takes the last item on the shelf to the community kitchen.',
    '第二炉出炉了。今天不接预订，来一个招呼一个。': 'The second batch is out of the oven. No reservations today. First come, first served.',
    '昨天赶上了船，今天还在这里买。': 'I made the ferry yesterday. I’ll buy breakfast here again.',
    '昨天约好的那条面包没拿到。今天托邻居去街另一头买。': 'I never got my loaf yesterday. Today I asked a neighbor to pick one up at the other end of the street.',
    '“这条答应给人留了。今天没法卖给你。”': '“I promised to hold this one for someone. I can’t sell it to you today.”',
    '渡轮离岸。口袋里的钱还在，早餐没着落。': 'The ferry pulls away. Man still has the money, but no breakfast.',
    '昨天空着手跑回码头。今天提前出门，改去船边的摊子。': 'Yesterday I ran back to the pier empty-handed. Today I’ll leave early and try the stall by the ferry.',
    '今天没预订，来问问架上还有什么。': 'I didn’t reserve anything today. I’ll see what’s left on the shelf.',
    '“刚出炉的杂粮卷也能带上船，四块。换这个行吗？”': '“This multigrain roll is fresh out of the oven. You can take it on board for four yuan. Would that work?”',
    '“行，正好我也想尝尝。”': '“Sure, I’ve been wanting to try one.”',
    '“得带给我奶奶，她咬不动籽。”': '“It’s for my grandmother. She can’t chew the seeds.”',
    '拨通阿岚的直线，想确认阿岚还要不要这条面包。': 'Tang calls Lan directly to ask whether she still wants the loaf.',
    '拨通邮局，想确认阿岚还要不要这条面包。': 'Tang calls the post office to ask whether Lan still wants the loaf.',
    '拨通织坊，想确认阿岚还要不要这条面包。': 'Tang calls the weaving workshop to ask whether Lan still wants the loaf.',
    '“我会来取。说好给我的，别卖掉呀。”': '“I’ll come by for it. You promised to save it for me. Please don’t sell it!”',
    '架子空了。阿岚看了看价签，转身出门。': 'The shelf is empty. Lan glances at the price tag and walks out.',
    '“来不及问清楚了。我得先守着这份预订。”': '“There’s no time to check. I’ll have to hold the loaf.”',
    '没读懂联络地点，只把便条交给顾问。顾问不能替阿岚解约。': 'Unsure where to call, Tang shares only the note with the advisor. The advisor cannot cancel Lan’s reservation.',
    '顾问建议试试邮局。还得问本人。': 'The advisor suggests the post office. Tang still needs to ask Lan.',
    '“今天不用给我留了。你卖给别人吧。”': '“I won’t need the loaf today. Go ahead and sell it.”',
    '等到出发时间。迟来的建议作废。': 'Time to leave. The advice arrived too late to use.',
    '上船前，先顺路进店看看。': 'I’ll stop by the bakery on my way to the ferry.',
    '翻过预订簿，今天没有人订面包。': 'Tang checks the book. No one has reserved a loaf today.',
    **{f'给阿棠留了一张便条。“{note}”': f'Lan leaves Tang a note. “{text}”' for note, text in NOTES.items()},
}
NAMES = {'阿棠': 'Tang', '小满': 'Man', '阿岚': 'Lan'}
GOODS = {'-': '-', '杂粮卷': 'Multigrain roll', '长面包': 'Loaf'}
OUTCOMES = {
    '小满买到了杂粮卷': 'Man bought a multigrain roll.',
    '小满买到了长面包': 'Man bought a loaf.',
    '小满没买到早餐': 'Man left without breakfast.',
    '阿岚如约拿到了长面包': 'Lan collected her reserved loaf.',
    '阿岚的预订落空了': 'Lan’s reserved loaf was gone.',
}


def english_run(run):
    sentences = run['summary'].rstrip('。').split('。')
    amount = int(sentences.pop().removeprefix('两天店里共收 ').removesuffix(' 元'))
    summary = 'Day 1 — ' + ' '.join(OUTCOMES[s] for s in sentences)
    summary += f' Total sales over both days came to {amount} yuan.'
    events = [dict(e, actor=NAMES[e['actor']], text=CAPTIONS[e['text']],
                   buyer=GOODS[e['buyer']], lan=GOODS[e['lan']]) for e in run['events']]
    return dict(run, events=events, summary=summary)


def fixtures():
    raw=RECEIPT.read_text().splitlines()
    _,tag,note=next(t for t in raw if t.startswith('ask\t')).split('\t')
    _,answer,latency=next(t for t in raw if t.startswith('reply\t')).split('\t')
    assert tag=='41' and answer.startswith('41:')
    # Use the same visible note and address advice, vary the private answer
    # or available time. The display never receives the hidden initial fields.
    return [
        ('First ferry','Lan reserved the last loaf. There’s also a multigrain roll on the counter.','1 1 1 1 2 1 - 0 *'),
        ('A handful of seeds','Same bread, same ferry. Only Man’s answer about the roll changes.','1 1 1 0 2 1 - 0 *'),
        ('A note by the window','One loaf and an unfamiliar note. Try “Ask an advisor”.',f'2 3 0 0 2 1 {answer} {latency} {note}'),
        ('The same note','Everything looks the same in the bakery. This time Lan has changed her mind.',f'1 3 0 0 2 1 {answer} {latency} {note}'),
        ('An earlier departure','Man has just one minute. Even after finding out where to call, Tang still needs Lan’s reply.',f'2 3 0 0 1 1 {answer} {latency} {note}'),
        ('A familiar route','A new note uses a familiar turn of phrase.','2 2 0 0 2 1 - 0 织坊见，带把伞'),
        ('A fresh start','Start as in “First ferry”. On day two, the customers have forgotten the previous morning.','1 1 1 1 2 0 - 0 *'),
        ('An ordinary morning','The reservation book is empty today.','0 0 0 0 2 1 - 0 -')]
def simulate(app,rows,history):
    data='\n'.join([str(len(history)),*history,*rows])+'\n'
    lines=subprocess.check_output([app],input=data,text=True,timeout=30).splitlines()
    runs=[]; events=[]
    for line in lines:
        if line.startswith('end\t'):
            fields=line.split('\t')
            assert fields[1]==rows[len(runs)].split()[0] and len(fields)==10
            runs.append((dict(events=events,summary=fields[-1]),list(map(int,fields[2:-1]))))
            events=[]
        elif line.startswith('learn\t'):
            assert runs and runs[-1][0]['events'][-1]['day']==2
            runs[-1][0]['learned']=line.split('\t')[-1]
        elif line.startswith('{'):
            events.append(json.loads(line))
        else: raise ValueError('unexpected output')
    assert len(runs)==len(rows) and not events
    return runs
def bundle(app):
    scenes=[]
    for title,detail,params in fixtures():
        rows=[f'41 {policy} {params}' for policy in ('rush','keep','local','assist')]
        runs=simulate(app,rows,COURSE.read_text().splitlines())
        scenes.append(dict(title=title,detail=detail,runs=[r[0] for r in runs]))
    live=[json.loads(x) for x in RECEIPT.read_text().splitlines() if x.startswith('{')]
    assert scenes[2]['runs'][3]['events']==live
    later=(ROOT/'tests/quay43/later.tsv').read_text().splitlines()[0].split('\t')
    runs=[]; options=[]
    for title,mode,reached,hint in [
        ('No record','assist',True,'The advisor helped Tang reach Lan last time. Tang kept no record of where to call.'),
        ('Short phrase','short',True,'Tang saved only a fragment of the note, “{}”.'),
        ('Full note','grow',True,'Tang kept the verified location and the whole note. “{}”'),
        ('Failed call','grow',False,'The advisor suggested the wrong place. Tang could not verify it and saved nothing.')]:
        warm=fixtures()[2][2]
        if not reached: warm=warm.replace('41:3','41:2')
        a,b=simulate(app,[f'41 {mode} {warm}',f'42 local 2 {later[2]} 0 0 2 1 - 0 {later[3]}'],
                     COURSE.read_text().splitlines())
        assert b[1][5]==0
        runs.append(b[0])
        if '{}' in hint: hint=hint.format(NOTES[a[0]['learned']])
        options.append(dict(name=title,hint=hint))
    scenes.append(dict(title='A second letter',detail='Lan mentions registered mail again, in different words. The advisor is offline in all four runs. Compare what Tang remembers from the first call.',runs=runs,policies=options))
    return dict(scenes=scenes,policies=[dict(name=a,hint=b) for a,b in POLICIES])
if __name__=='__main__':
    ap=argparse.ArgumentParser()
    ap.add_argument('app',type=Path)
    ap.add_argument('output',type=Path)
    ap.add_argument('--json',action='store_true')
    ap.add_argument('--template',type=Path,default=Path(__file__).with_name('index.html'))
    args=ap.parse_args()
    replay=bundle(args.app.resolve())
    if not args.json:
        for scene in replay['scenes']:
            scene['runs']=[english_run(r) for r in scene['runs']]
    data=json.dumps(replay,ensure_ascii=False,separators=(',',':')).replace('<',r'\u003c')
    if not args.json:
        template=args.template.read_text()
        assert template.count('__QUAY_DATA__')==1
        data=template.replace('__QUAY_DATA__',data)
    args.output.write_text(data)
