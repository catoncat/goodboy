"""Build the offline aperture replay, using only the frozen archive."""
import csv,json,sys
from pathlib import Path
if not __debug__: raise SystemExit('enable assertions')
root,out=map(Path,sys.argv[1:])
src=root/'tests/invariant43/finalC'
log=root/'evidence/invariant43/rebuild/final/trials.csv'
lines=lambda file:(src/file).read_text().splitlines()
raw,pairs,answers=map(lines,('cases.txt','pairs.txt','answers.txt'))
assert len(raw)==len(pairs)==len(answers)
with log.open() as f:
    rows={(int(r['id']),int(r['cap']),r['name'],r['input']):r for r in csv.DictReader(f) if r['group']=='finalC'}
def decode(line):
    n,m,*values=map(int,line.split())
    assert len(values)==(m+1)*n
    return n,[values[i*n:i*n+n] for i in range(m)],values[-n:]
def project(case):
    # Recover the two coordinate systems from the tables, with no calibration hints.
    n,a,x=decode(raw[case-1]); k,b,y=decode(pairs[case-1]); w=answers[case-1]
    assert len(a)==len(b) and len(set(y))==1
    def product(ls,rs,u,v):
        return all(0<=ls[i]<u and u<=ls[u+j]<u+v and
                   ls[i]*v+ls[u+j]-u==rs[i*v+j] for i in range(u) for j in range(v))
    u,v=next((i,n-i) for i in range(1,n) if i*(n-i)==k and
             all(product(left,right,i,n-i) for left,right in zip(a+[x],b+[y])))
    if w!='-':
        for t,table,goal in [(n,a,x),(k,b,y)]:
            states=list(range(t))
            for letter in w: states=[table[ord(letter)-97][j] for j in states]
            assert states==goal
    return dict(u=u,v=v,steps=b,goal=y[0],word=w)
def trial(i,cap,policy,variant):
    r=rows[i,cap,policy,variant]
    assert r['target']==answers[i-1] and r['answer'] in ('?',answers[i-1])
    assert 0<=int(r['reads'])<=cap
    return dict(code=int(r['chosen']),ok=r['answer']!='?',cost=int(r['reads']))
caps=sorted({k[1] for k in rows})
allcases={}; totals={}
options=[('r3','fixed'),('r3','edit'),('old','edit')]
for i in range(1,len(pairs)+1):
    data=project(i)
    data['trials']={}
    for cap in caps:
        test=[trial(i,cap,*key) for key in options]
        assert test[0]['code']==trial(i,cap,'r3','orig')['code']
        data['trials'][cap]=test
        summary=totals.setdefault(cap,[0]*3)
        for j,t in enumerate(test): summary[j]+=t['ok']
    if i in (18,19,20):
        assert data['word'] not in ('-','?','_')
        allcases[i]=data
payload={'cases':allcases,'caps':caps,'totals':totals,'count':len(pairs)}
html=r'''<!doctype html>
<html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>Goodboy · One sequence for every start</title>
<style>
*{box-sizing:border-box}body{margin:0;background:#f5f3ec;color:#142e32;font:16px/1.6 -apple-system,BlinkMacSystemFont,"Segoe UI",Arial,sans-serif}main{max-width:1020px;padding:26px 32px 40px;margin:auto}header,nav,.line,.buttons{display:flex;align-items:center;gap:8px;flex-wrap:wrap}header,.line{justify-content:space-between}header{font-size:13px;letter-spacing:.09em;border-bottom:1px solid #bccbc5;padding-bottom:12px}header strong{font:700 21px Georgia;letter-spacing:-.6px}h1{font-size:clamp(30px,4.1vw,48px);letter-spacing:-.04em;line-height:1.16;margin:23px 0 10px}p{margin:8px 0 14px}h2{font-size:20px;margin:0 0 9px}.grid{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:18px;margin-top:16px}section{background:#fffef9;border-radius:20px;padding:23px;border:1px solid #e3e3d9}.map{background:#102e32;color:#f8f5ec;border:none}button,select{font:inherit;font-size:14px;font-weight:600;cursor:pointer;color:inherit;padding:8px 14px;border:1px solid #c8d5ce;border-radius:10px;background:transparent}button[aria-pressed=true]{background:#165f53;color:white;border-color:#165f53}button:hover{border-color:#189780}button:disabled{opacity:.48;cursor:default}button:focus-visible,select:focus-visible{outline:3px solid #ec983b;outline-offset:2px}small,.note,details{color:#506567;font-size:14px}.map small{color:#bcddd4}.map button{border-color:#507174}.map .accent{background:#a4f0cb;color:#113d39;border-color:#a4f0cb}.board{margin:15px auto;display:grid;grid-auto-rows:1fr;gap:4px;max-width:300px;width:100%;aspect-ratio:1}.cell{position:relative;font:600 14px/1 monospace;border-radius:7px;background:#214247;display:grid;place-items:center}.cell.on{background:#a3edd0;color:#143a39}.cell.goal{outline:3px solid #ffa957;outline-offset:-2px}.cell.goal.on{background:#ffba79}.big{font-size:24px;font-weight:700}.steps{font:600 20px/1.6 monospace;text-align:center;color:#9ab8b4;letter-spacing:.25em}.steps span{color:#aff3cf}.buttons{justify-content:center;margin-top:10px}.metric{width:100%;display:block;border:1px solid #d2ded6;margin:9px 0 0;padding:12px;text-align:left;font-weight:400;font-size:15px}.metric[aria-pressed=true]{background:#e3f3e9;color:#143e38;border:1.5px solid #267367}.track{display:block;background:#d7e4df;height:6px;border-radius:6px;margin-top:10px}.bar{display:block;height:100%;border-radius:6px;background:#287969}.warn{color:#a84522}.bar.warn{background:#ce6331}.explain{border-left:3px solid #db8845;padding-left:12px;font-size:15px;margin:16px 0}.foot{border-top:1px solid #d4ddd5;padding-top:12px;margin-top:14px}details{margin-top:16px;overflow-wrap:anywhere}summary{cursor:pointer;font-weight:600}code{font-size:13px}select{padding:6px} @media(max-width:730px){main{padding:16px 12px}section{padding:17px}.grid{grid-template-columns:minmax(0,1fr);gap:12px}.board{max-width:270px}.buttons{gap:5px}button{padding:8px 11px}.cell{font-size:12px}h1{margin-top:19px}.metric{font-size:14px}}
section,.metric{min-width:0}.metric .line{row-gap:3px}.steps{overflow-wrap:anywhere}.explain{overflow-wrap:anywhere}
@media(max-width:440px){header{letter-spacing:.03em;font-size:12px}nav button{padding:6px 9px;font-size:13px}.buttons button{padding:7px 8px;font-size:13px}.buttons{gap:4px}.steps{font-size:18px;letter-spacing:.18em}.map h2{font-size:17px}.line{row-gap:3px}.metric{padding:9px 10px}}
</style>
<main>
<header><strong>Goodboy</strong><span>Offline lab / Two-axis aperture</span></header>
<h1>One sequence for every start</h1>
<p>After a power cut, the two shutters can stop anywhere. Can a single sequence of button presses set the aperture correctly from every starting position, without observing either shutter?</p>
<nav aria-label="Cases"><button id="c19">19 · A change helps</button><button id="c18">18 · A higher cost</button><button id="c20">20 · Another case</button></nav>
<div class="grid">
<section class="map"><div class="line"><h2><span id="remain" class="big"></span> <span id="unit">positions</span> left</h2><small id="step"></small></div>
<small id="legend"></small>
<div class="board" id="board" role="img"></div>
<div class="steps" id="steps"></div>
<div class="buttons"><button id="reset">Reset</button><button id="prev">Back</button><button id="next" class="accent">Next</button><button id="last">Finish</button></div>
<p id="result" role="status"></p>
<small>The replay uses the verified solution. Each cell is a pair of shutter positions. Mechanical stops can make different starting positions converge.</small></section>
<section><div class="line"><h2>Search cost</h2>
<select id="budget" aria-label="Lookup limit"></select></div>
<div class="note">Compare three strategies on the same combined display. Select a row to inspect its result.</div>
<div id="methods"></div>
<p class="explain" id="why" aria-live="polite"></p>
<p class="note">Each lookup reads one entry in a button’s transition table. A search can run out of budget even when a solution exists. Increase the limit to see the full cost.</p>
<div class="foot"><b id="overview"></b><p id="score"></p><div class="note">The earlier fixed strategy can also succeed. Choosing again can help or add work.</div></div></section></div>
<details><summary>How the replay was verified</summary><p>Goodboy trained r3 on an earlier course and tested it on independently designed devices. It first chose a strategy with each axis labeled separately. After combining the axes into a single display, the solver either kept that choice or chose again. The strategy IDs identify different search orders and procedures.</p>
<p>The page generator checked that every button and target agreed across representations and replayed each known solution from every start. This page computes positions from embedded transition tables. Lookup counts come from the frozen run. The browser does not measure search time.</p>
<code>tests/invariant43/finalC/{cases,pairs,answers}.txt<br>evidence/invariant43/rebuild/final/trials.csv</code></details></main>
<script>
const DATA=__DATA__, $=id=>document.getElementById(id), fmt=n=>n.toLocaleString('en-US');
let choice=19, step=0, method=1, cap=DATA.caps[0];
const names=['Keep choice','Choose again','Fixed strategy'];
function draw(){
 const d=DATA.cases[choice], n=d.u*d.v, s=d.word;
 let a=Array.from({length:n},(_,i)=>i);
 for(let i=0;i<step;i++)a=a.map(x=>d.steps[s.charCodeAt(i)-97][x]);
 const sizes=Array(n).fill(0);a.forEach(x=>sizes[x]++);
 const remain=sizes.filter(Boolean).length;
 $('remain').textContent=remain;$('unit').textContent=remain===1?'position':'positions';
 $('step').textContent='Step '+step+' of '+s.length;
 $('legend').textContent='Orange marks the target. Each number counts the starts that now share a position.';
 const board=$('board');board.style.gridTemplateColumns='repeat('+d.v+',1fr)';
 board.innerHTML=sizes.map((v,i)=>'<div class="cell '+(v?'on ':'')+(i===d.goal?'goal':'')+'">'+(v||'')+'</div>').join('');
 board.setAttribute('aria-label',remain+' possible '+(remain===1?'position':'positions')+'. '+sizes[d.goal]+' of '+n+' starts at the target.');
 $('steps').innerHTML='<span>'+s.slice(0,step)+'</span>'+s.slice(step);
 $('next').textContent=step===s.length?'Done':'Press '+s[step]+' →';
 $('prev').disabled=$('reset').disabled=!step;$('last').disabled=$('next').disabled=step===s.length;
 $('result').textContent=step===s.length?'All '+n+' starts reached the target.':sizes[d.goal]+' of '+n+' starts are at the target.';
}
function stats(){
 const d=DATA.cases[choice], t=d.trials[cap], top=Math.max(...t.map(r=>r.cost));
 const cur=t[method],a=t[0],b=t[1],delta=b.cost-a.cost;
 t.forEach((r,i)=>{
   const el=$('m'+i);el.setAttribute('aria-pressed',String(i===method));
   el.innerHTML='<span class="line"><b>'+names[i]+' · '+r.code+'</b><span class="'+(r.ok?'':'warn')+'">'+fmt(r.cost)+' reads · '+(r.ok?'Solved':'Limit')+'</span></span><span class="track"><span class="bar '+(r.ok?'':'warn')+'" style="width:'+100*r.cost/top+'%"></span></span>';
 });
 let why=method===0?'The solver keeps the strategy chosen for separately labeled axes.':method===2?'The earlier strategy always uses the same search order.':!a.ok&&b.ok?'Choosing again found a solution within the limit.':a.ok&&b.ok?'Both solved the task. Choosing again took '+fmt(Math.abs(delta))+(delta>0?' more':' fewer')+' lookups.':'The two strategies had different outcomes.';
 $('why').textContent=why+(cur.ok?' The sequence was '+d.word+'.':' This search did not find the verified sequence shown on the board.');
 $('overview').textContent='All '+DATA.count+' aperture tasks · Combined display';
 const [f,r,p]=DATA.totals[cap];$('score').textContent='Keeping the original choice solved '+f+' tasks. Choosing again solved '+r+'. The fixed strategy solved '+p+'.';
}
function select(i){choice=i;step=0;method=1;[19,18,20].forEach(j=>$('c'+j).setAttribute('aria-pressed',String(i===j)));draw();stats()}
DATA.caps.forEach(v=>{const o=document.createElement('option');o.value=v;o.textContent='Limit '+fmt(v);$('budget').appendChild(o)});
$('budget').onchange=e=>{cap=Number(e.target.value);stats()};
names.forEach((name,i)=>{let el=document.createElement('button');el.className='metric';el.id='m'+i;el.onclick=()=>{method=i;stats()};$('methods').appendChild(el)});
[19,18,20].forEach(i=>$('c'+i).onclick=()=>select(i));
$('next').onclick=()=>{step++;draw()};$('prev').onclick=()=>{step--;draw()};$('last').onclick=()=>{step=DATA.cases[choice].word.length;draw()};$('reset').onclick=()=>{step=0;draw()};
select(19);
</script></html>'''
out.mkdir(parents=True,exist_ok=True)
(out/'replay.html').write_text(html.replace('__DATA__',json.dumps(payload,separators=(',',':'))))
print(len(pairs),'verified products',totals)
