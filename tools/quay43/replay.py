"""Package native Goodboy transcripts as one offline document. No simulated actions here."""
from pathlib import Path
import argparse, json, subprocess

ROOT=Path(__file__).resolve().parents[2]
COURSE=ROOT/'tests/quay43/course.tsv'
RECEIPT=ROOT/'evidence/quay43/live.txt'
POLICIES=[
    ('见客就卖','只看货架和排队顺序。'),
    ('保守留货','有过预订就留着，不再打听。'),
    ('自己问','Goodboy 按预算决定先问谁，读不懂就停。'),
    ('请教顾问','遇到读不懂的便条才使用实录建议，交易仍需本人同意。')]
def fixtures():
    raw=RECEIPT.read_text().splitlines()
    _,tag,note=next(t for t in raw if t.startswith('ask\t')).split('\t')
    _,answer,latency=next(t for t in raw if t.startswith('reply\t')).split('\t')
    assert tag=='41' and answer.startswith('41:')
    # Use the same visible note and address advice, vary the private answer
    # or available time. The display never receives the hidden initial fields.
    return [
        ('第一班船','阿岚订了最后一条长面包。柜台另有一只杂粮卷。','1 1 1 1 2 1 - 0 *'),
        ('一把小麦籽','同一炉面包，同一班渡轮。只换小满对杂粮卷的回答。','1 1 1 0 2 1 - 0 *'),
        ('窗边的便条','只有一条长面包，一张新便条。试试切到「请教顾问」。',f'2 3 0 0 2 1 {answer} {latency} {note}'),
        ('同一张便条','店里看见的东西完全一样。这一次，阿岚的心意变了。',f'1 3 0 0 2 1 {answer} {latency} {note}'),
        ('早开一分钟','只给小满留一分钟。问到联络地点还需要本人答复。',f'2 3 0 0 1 1 {answer} {latency} {note}'),
        ('熟悉的路','换成一条从未见过、却有熟悉说法的便条。','2 2 0 0 2 1 - 0 织坊见，带把伞'),
        ('如果忘记','和第一班船同样的开局，第二天不记得昨早的经历。','1 1 1 1 2 0 - 0 *'),
        ('平常的清晨','翻开预订簿，今天没有人订面包。','0 0 0 0 2 1 - 0 -')]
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
    for title,mode,hint in [
        ('不留记录','assist','上次顾问帮忙找到了人，之后没记下去处。'),
        ('只存短句','short','程序压缩上次的便条，记住了「{}」。'),
        ('记下整封','grow','上次接通本人，记住了「{}」和联系地点。'),
        ('没有接通','grow','上次顾问给错了地点。没能核实的建议不记入课本。')]:
        warm=fixtures()[2][2]
        if title=='没有接通': warm=warm.replace('41:3','41:2')
        a,b=simulate(app,[f'41 {mode} {warm}',f'42 local 2 {later[2]} 0 0 2 1 - 0 {later[3]}'],
                     COURSE.read_text().splitlines())
        assert b[1][5]==0
        runs.append(b[0])
        options.append(dict(name=title,hint=hint.format(a[0].get('learned',''))))
    scenes.append(dict(title='第二封信',detail='上次阿岚提到寄挂号信。这一次她换了说法。四条路线都已断开顾问，只改变店主留下的经验。',runs=runs,policies=options))
    return dict(scenes=scenes,policies=[dict(name=a,hint=b) for a,b in POLICIES])
if __name__=='__main__':
    ap=argparse.ArgumentParser()
    ap.add_argument('app',type=Path)
    ap.add_argument('output',type=Path)
    ap.add_argument('--json',action='store_true')
    ap.add_argument('--template',type=Path,default=Path(__file__).with_name('index.html'))
    args=ap.parse_args()
    data=json.dumps(bundle(args.app.resolve()),ensure_ascii=False,separators=(',',':')).replace('<',r'\u003c')
    if not args.json:
        template=args.template.read_text()
        assert template.count('__QUAY_DATA__')==1
        data=template.replace('__QUAY_DATA__',data)
    args.output.write_text(data)
