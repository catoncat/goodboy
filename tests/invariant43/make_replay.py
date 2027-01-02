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
<html lang="zh-CN"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>Goodboy · 一串按键，所有起点</title>
<style>
*{box-sizing:border-box}body{margin:0;background:#f5f3ec;color:#142e32;font:16px/1.6 -apple-system,"PingFang SC","Microsoft Yahei",sans-serif}main{max-width:1020px;padding:26px 32px 40px;margin:auto}header,nav,.line,.buttons{display:flex;align-items:center;gap:8px;flex-wrap:wrap}header,.line{justify-content:space-between}header{font-size:13px;letter-spacing:.09em;border-bottom:1px solid #bccbc5;padding-bottom:12px}header strong{font:700 21px Georgia;letter-spacing:-.6px}h1{font-size:clamp(30px,4.1vw,48px);letter-spacing:-.04em;line-height:1.16;margin:23px 0 10px}p{margin:8px 0 14px}h2{font-size:20px;margin:0 0 9px}.grid{display:grid;grid-template-columns:1fr 1fr;gap:18px;margin-top:16px}section{background:#fffef9;border-radius:20px;padding:23px;border:1px solid #e3e3d9}.map{background:#102e32;color:#f8f5ec;border:none}button,select{font:inherit;font-size:14px;font-weight:600;cursor:pointer;color:inherit;padding:8px 14px;border:1px solid #c8d5ce;border-radius:10px;background:transparent}button[aria-pressed=true]{background:#165f53;color:white;border-color:#165f53}button:hover{border-color:#189780}button:disabled{opacity:.48;cursor:default}button:focus-visible,select:focus-visible{outline:3px solid #ec983b;outline-offset:2px}small,.note,details{color:#506567;font-size:14px}.map small{color:#bcddd4}.map button{border-color:#507174}.map .accent{background:#a4f0cb;color:#113d39;border-color:#a4f0cb}.board{margin:15px auto;display:grid;grid-auto-rows:1fr;gap:4px;max-width:300px;width:100%;aspect-ratio:1}.cell{position:relative;font:600 14px/1 monospace;border-radius:7px;background:#214247;display:grid;place-items:center}.cell.on{background:#a3edd0;color:#143a39}.cell.goal{outline:3px solid #ffa957;outline-offset:-2px}.cell.goal.on{background:#ffba79}.big{font-size:24px;font-weight:700}.steps{font:600 20px/1.6 monospace;text-align:center;color:#9ab8b4;letter-spacing:.25em}.steps span{color:#aff3cf}.buttons{justify-content:center;margin-top:10px}.metric{width:100%;display:block;border:1px solid #d2ded6;margin:9px 0 0;padding:12px;text-align:left;font-weight:400;font-size:15px}.metric[aria-pressed=true]{background:#e3f3e9;color:#143e38;border:1.5px solid #267367}.track{display:block;background:#d7e4df;height:6px;border-radius:6px;margin-top:10px}.bar{display:block;height:100%;border-radius:6px;background:#287969}.warn{color:#a84522}.bar.warn{background:#ce6331}.explain{border-left:3px solid #db8845;padding-left:12px;font-size:15px;margin:16px 0}.foot{border-top:1px solid #d4ddd5;padding-top:12px;margin-top:14px}details{margin-top:16px;overflow-wrap:anywhere}summary{cursor:pointer;font-weight:600}code{font-size:13px}select{padding:6px} @media(max-width:730px){main{padding:16px 12px}section{padding:17px}.grid{grid-template-columns:1fr;gap:12px}.board{max-width:270px}.buttons{gap:5px}button{padding:8px 11px}.cell{font-size:12px}h1{margin-top:19px}.metric{font-size:14px}}
</style>
<main>
<header><strong>Goodboy</strong><span>离线实验　/　双轴光阑</span></header>
<h1>一串按键，所有起点</h1>
<p>断电后，两片遮光板停在哪里都可能。能否闭着眼按同一串按钮，让每一种初始位置都到达指定的开口？</p>
<nav aria-label="示例"><button id="c19">19 · 换法救回</button><button id="c18">18 · 反而更贵</button><button id="c20">20 · 再试一题</button></nav>
<div class="grid">
<section class="map"><div class="line"><h2>还有 <span id="remain" class="big"></span> 种位置</h2><small id="step"></small></div>
<small id="legend"></small>
<div class="board" id="board" role="img"></div>
<div class="steps" id="steps"></div>
<div class="buttons"><button id="reset">复位</button><button id="prev">上一步</button><button id="next" class="accent">下一步</button><button id="last">到终点</button></div>
<p id="result" role="status"></p>
<small>上图按裁判确认的答案演算。每格是一种双轴位置。越过机械限位时，多个起点会合到一起。</small></section>
<section><div class="line"><h2>找出按键要花多少功夫？</h2>
<select id="budget" aria-label="查询上限"></select></div>
<div class="note">同一张合并读数盘，比较三种搜索选择。点选下方策略查看记录。</div>
<div id="methods"></div>
<p class="explain" id="why" aria-live="polite"></p>
<p class="note">每查一次按钮作用表记一格。超限只表示这次没有找到答案。切换预算可以查看完整开销。</p>
<div class="foot"><b id="overview"></b><p id="score"></p><div class="note">旧策略也能成功。这个实验展示换法的得失，不能据此断定重学一定更好。</div></div></section></div>
<details><summary>这些数字从哪里来？</summary><p>Goodboy 在旧课程上学得 r3。这里用另一位作者写的设备复验。双轴各自编号时，程序先选一种搜索策略。把两轴合成一个读数盘后，分别强制沿用和允许重选。策略编号指不同的尝试顺序与处理方式。</p>
<p>生成页面时，程序逐项核对了每个按键和目标在两种表示中完全对应，且把有解题的裁判答案从所有起点重新执行。页面用内嵌的真实按钮表逐步计算位置。搜索费用来自冻结的程序运行记录，未在浏览器中重新计时。</p>
<code>tests/invariant43/finalC/{cases,pairs,answers}.txt<br>evidence/invariant43/rebuild/final/trials.csv</code></details></main>
<script>
const DATA=__DATA__, $=id=>document.getElementById(id), fmt=n=>n.toLocaleString('en-US');
let choice=19, step=0, method=1, cap=DATA.caps[0];
const names=['沿用原选择','允许重新选','旧固定策略'];
function draw(){
 const d=DATA.cases[choice], n=d.u*d.v, s=d.word;
 let a=Array.from({length:n},(_,i)=>i);
 for(let i=0;i<step;i++)a=a.map(x=>d.steps[s.charCodeAt(i)-97][x]);
 const sizes=Array(n).fill(0);a.forEach(x=>sizes[x]++);
 const remain=sizes.filter(Boolean).length;
 $('remain').textContent=remain;$('step').textContent='第 '+step+' / '+s.length+' 步';
 $('legend').textContent='橙框是目标。格内数字表示合到这里的起点数。';
 const board=$('board');board.style.gridTemplateColumns='repeat('+d.v+',1fr)';
 board.innerHTML=sizes.map((v,i)=>'<div class="cell '+(v?'on ':'')+(i===d.goal?'goal':'')+'">'+(v||'')+'</div>').join('');
 board.setAttribute('aria-label',remain+' 种位置，已有 '+sizes[d.goal]+' 个起点到达目标');
 $('steps').innerHTML='<span>'+s.slice(0,step)+'</span>'+s.slice(step);
 $('next').textContent=step===s.length?'已完成':'按 '+s[step]+' →';
 $('prev').disabled=$('reset').disabled=!step;$('last').disabled=$('next').disabled=step===s.length;
 $('result').textContent=step===s.length?'所有 '+n+' 个起点都到达了目标。':'当前有 '+sizes[d.goal]+' / '+n+' 个起点落在目标格。';
}
function stats(){
 const d=DATA.cases[choice], t=d.trials[cap], top=Math.max(...t.map(r=>r.cost));
 const cur=t[method],a=t[0],b=t[1],delta=b.cost-a.cost;
 t.forEach((r,i)=>{
   const el=$('m'+i);el.setAttribute('aria-pressed',String(i===method));
   el.innerHTML='<span class="line"><b>'+names[i]+' · '+r.code+'</b><span class="'+(r.ok?'':'warn')+'">'+fmt(r.cost)+' 格 · '+(r.ok?'找到':'超限')+'</span></span><span class="track"><span class="bar '+(r.ok?'':'warn')+'" style="width:'+100*r.cost/top+'%"></span></span>';
 });
 let why=method===0?'沿用双轴分开写时选中的策略。':method===2?'沿用更早学到的固定顺序，不根据题面重新选。':!a.ok&&b.ok?'这次换法救回了一道题。':a.ok&&b.ok?'同样找到答案，换法'+(delta>0?'多查':'少查')+'了 '+fmt(Math.abs(delta))+' 格。':'两种方法的完成情况不同。';
 $('why').textContent=why+(cur.ok?' 找到的按键为 '+d.word+'。':' 位置图展示裁判的答案，这次搜索未能交出它。');
 $('overview').textContent='全部 '+DATA.count+' 道光阑题 · 合并读数盘';
 const [f,r,p]=DATA.totals[cap];$('score').textContent='沿用答对 '+f+' 题，重选答对 '+r+' 题，旧固定策略答对 '+p+' 题。';
}
function select(i){choice=i;step=0;method=1;[19,18,20].forEach(j=>$('c'+j).setAttribute('aria-pressed',String(i===j)));draw();stats()}
DATA.caps.forEach(v=>{const o=document.createElement('option');o.value=v;o.textContent='上限 '+fmt(v);$('budget').appendChild(o)});
$('budget').onchange=e=>{cap=Number(e.target.value);stats()};
names.forEach((name,i)=>{let el=document.createElement('button');el.className='metric';el.id='m'+i;el.onclick=()=>{method=i;stats()};$('methods').appendChild(el)});
[19,18,20].forEach(i=>$('c'+i).onclick=()=>select(i));
$('next').onclick=()=>{step++;draw()};$('prev').onclick=()=>{step--;draw()};$('last').onclick=()=>{step=DATA.cases[choice].word.length;draw()};$('reset').onclick=()=>{step=0;draw()};
select(19);
</script></html>'''
out.mkdir(parents=True,exist_ok=True)
(out/'replay.html').write_text(html.replace('__DATA__',json.dumps(payload,separators=(',',':'))))
print(len(pairs),'verified products',totals)
