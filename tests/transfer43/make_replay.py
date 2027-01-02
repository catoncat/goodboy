"""Build an offline, self-contained replay from the original map and actual predictions."""
import csv
import json
from collections import Counter, deque
from pathlib import Path
import sys

if len(sys.argv) != 3 or not __debug__:
    raise SystemExit("python3 -B make_replay.py ROOT OUT")
root, out = map(lambda arg: Path(arg).resolve(), sys.argv[1:])
out.mkdir(parents=True, exist_ok=True)
lines = iter((root/'tests/transfer43/google/1.in').read_text().splitlines())
assert int(next(lines)) >= 9
for _ in range(9):
    h, w = map(int, next(lines).split())
    grid = [next(lines) for _ in range(h)]
assert h == w == 8 and all(len(line)==w for line in grid)
with (root/'evidence/transfer43/predictions.csv').open() as f:
    rows = {(int(r['rename']), int(r['budget']), int(r['learned'])): r
            for r in csv.DictReader(f) if r['case']=='1.9.3'}
cold = rows[0, 50_000, 0]
warm = rows[0, 50_000, 100]
wide = rows[0, 2_000_000, 0]
word = warm['word']
assert cold['word']=='?' and wide['word']==word==rows[0, 50_000, 10]['word']
assert (warm['reads'], wide['reads']) == ('335', '135289')
assert word == 'aaaaacccbbbbcc'
board = ''.join(grid)
target = board.index('3')
def move(p, c):
    end = p + {'a':-1,'b':1,'c':w}[c]
    return end if board[end]!='#' else p

# Explore from every start separately without consulting the target's official count.
def can_finish(p):
    seen = {p}
    q = deque([p])
    while q:
        v = q.popleft()
        if v==target:
            return True
        for c in 'abc':
            z = move(v,c)
            if z not in seen:
                seen.add(z)
                q.append(z)
    return False
origins = [i for i,x in enumerate(board) if x!='#' and can_finish(i)]
frames = [origins]
for c in word:
    frames.append([move(s,c) for s in frames[-1]])
assert len(origins)==16 and set(frames[-1])=={target}
assert list(map(lambda f:len(set(f)),frames))==[16,14,12,10,8,6,4,3,2,2,2,2,2,2,1]
assert Counter(frames[8])=={33:14,53:2}
assert rows[9,50_000,0]['reads']=='278' and rows[9,50_000,100]['reads']=='335'
assert rows[9,50_000,0]['word']==rows[9,50_000,100]['word']==word
assert rows[0,50_000,10]['reads']==warm['reads']
assert (cold['reads'],warm['trials'],wide['trials'])==('49997','54','25236')
assert len(rows)==40
trace = (root/'evidence/transfer43/trace.txt').read_text()
first = next(line.split()[0] for line in trace.splitlines()
             if ' fails from ' in line and not line.lstrip().startswith('_'))
assert first == 'cccbbbbcc' and f'{word} passes all 16 starts' in trace
attempt = [origins]
for c in first:
    attempt.append([move(s,c) for s in attempt[-1]])
assert attempt[-1][0] == target and attempt[-1][1] != target
assert attempt[-1].count(target) == 7
data = json.dumps(dict(grid=grid, target=target,
                       plans=[dict(frames=frames,word=word,start=14),
                              dict(frames=attempt,word=first,start=9)]),separators=(',',':'))

# A drawn rock texture. Its irregular cuts mark walls, not additional movement rules.
land = []
for p, cell in enumerate(board):
    x,y = p%8*64,p//8*64
    if cell == '#':
        k=(p*17+p//8*3)%4
        color=['#213239','#24373f','#263940','#25363c'][k]
        corner=5+(p*13%9)
        land.append(f'<g transform="translate({x} {y})"><path d="M2 9 L{corner} 2H56L62 8V53L54 62H7L2 56Z" fill="{color}"/><path d="M2 9 L{corner} 2H56L62 8 M5 55L10 59H52" fill="none" stroke="#99b4b6" stroke-opacity=".14" stroke-width="1.5"/>')
        points=['M3 31L15 20L28 22L38 11M15 20L12 9','M60 39L44 36L36 46L32 60M44 36L49 26','M25 4L27 19L17 26L6 25M27 19L37 23','M6 54L21 44L25 33L39 29L47 18M21 44L35 50'][k]
        land.append(f'<path d="{points}" stroke="#0f2027" opacity=".5" fill="none" stroke-width="1.4"/><path d="M14 {39-k}l5-2m24-17l3-3" stroke="#9dbdbd" opacity=".18" stroke-width="2" stroke-linecap="round"/></g>')
    else:
        land.append(f'<rect x="{x+1}" y="{y+1}" width="62" height="62" rx="7" fill="#13262c" stroke="#31454b" stroke-width="1.3"/>')
        if cell.isdigit() and cell!='3':
            land.append(f'<text x="{x+9}" y="{y+17}" fill="#9cb2b4" font-size="14" font-weight="600">{cell}</text>')
        if cell=='3':
            land.append(f'<g transform="translate({x} {y})"><rect x="2" y="2" width="60" height="60" rx="8" stroke="#ffbf68" stroke-width="2.5" fill="#5c3c1f"/><path d="M9 55V31a23 23 0 0 1 46 0v24" fill="#432e1e" stroke="#a57a4a" stroke-width="2"/><path d="M74 16l-9 16 9 16H112V16Z" fill="#ffc076"/><text x="90" y="39" fill="#2a241d" font-size="22" text-anchor="middle" font-weight="800">3</text></g>')
# Put the target's marker over the rock to its right.
flag = next(i for i, line in enumerate(land) if 'l-9 16' in line)
land.append(land.pop(flag))
html = r'''<!doctype html>
<html lang="zh-CN">
<head>
<meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>黑暗里的 14 步 · Goodboy</title>
<style>
:root{color-scheme:dark;--bg:#0c171c;--panel:#112127;--line:#2b4146;--paper:#eff6f1;--soft:#abc0c1;--teal:#80edcd;--gold:#ffc076;--mono:ui-monospace,"SFMono-Regular",Consolas,monospace}
*{box-sizing:border-box}html{background:var(--bg)}body{margin:0;color:var(--paper);font-family:-apple-system,BlinkMacSystemFont,"PingFang SC","Microsoft YaHei",sans-serif;background:radial-gradient(ellipse at 18% 20%,#1933395e,transparent 58%);font-size:15px;line-height:1.65;min-height:100vh}main{max-width:1112px;margin:auto;padding:24px 40px 32px}header,.row,.controls,.legend,.meta{display:flex;align-items:center}header{justify-content:space-between;padding-bottom:15px;border-bottom:1px solid var(--line);color:var(--soft);font-size:13px}.brand{display:flex;align-items:center;gap:11px;color:var(--paper);font-size:16px;font-weight:650;letter-spacing:.03em}.brand svg{color:var(--teal)}.tag{color:var(--soft);font-weight:400;font-size:13px;letter-spacing:.08em}.intro{margin:25px 0 22px;display:flex;align-items:baseline;gap:26px;justify-content:space-between}h1,h2,p,figure{margin:0}h1{font-size:clamp(30px,3.55vw,44px);letter-spacing:-.04em;line-height:1.25;font-weight:700}h1 b{color:var(--teal);font-family:var(--mono);font-weight:600}p{color:var(--soft)}.intro p{max-width:510px;font-size:15px}.desktop{display:grid;grid-template-columns:1.08fr 1fr;gap:clamp(30px,4.8vw,62px);align-items:start}.map-shell{background:#0d1c20;border:1px solid #3b5256;border-radius:19px;padding:9px;box-shadow:0 20px 55px #050c0e52}.map{width:100%;height:auto;display:block;font-family:var(--mono)}.legend{gap:20px;justify-content:center;flex-wrap:wrap;margin-top:14px;font-size:13px;color:var(--soft)}.legend span{display:flex;gap:7px;align-items:center}.legend i{width:10px;height:10px;display:inline-block;border-radius:50%;background:var(--teal)}.legend i.goal{border-radius:3px;border:2px solid var(--gold);background:#66482b;width:13px;height:13px}.legend i.stack{font:700 11px/19px var(--mono);width:19px;height:19px;color:#0d2726;font-style:normal;text-align:center}
.side{padding-top:4px;min-width:0}.meta{justify-content:space-between;font-size:14px;color:var(--soft)}.row{justify-content:space-between;gap:12px}.meta b{font:500 14px var(--mono);color:var(--paper)}#left{font:600 clamp(36px,4vw,50px)/1 var(--mono);color:var(--teal);letter-spacing:-.04em}.counter{display:flex;align-items:baseline;gap:10px}.status{margin:10px 0 12px}.step{color:var(--gold);font-size:19px;font-weight:600}.description{min-height:3.4em;color:#c1d3d3;font-size:15px}.route{display:grid;grid-template-columns:repeat(14,1fr);gap:3px;margin:15px 0 9px}button{font:inherit;color:inherit;border:1px solid var(--line);background:var(--panel);border-radius:9px;cursor:pointer;touch-action:manipulation;transition:background .12s}button:hover:enabled{background:#244048}.route button{font:600 19px/34px var(--mono);height:35px;border-radius:5px;padding:0;min-width:0;color:#a9bfc1}.route button.past{background:#20413f;color:var(--teal);border-color:#315b56}.route button.active{color:#092c25;background:var(--teal);border-color:var(--teal)}button:focus-visible,input:focus-visible{outline:3px solid var(--gold);outline-offset:3px}button:disabled{opacity:.35;cursor:default}.scrub{width:100%;margin:1px 0 0;accent-color:var(--teal);height:24px;cursor:ew-resize}.controls{gap:8px;margin-top:7px}.controls button{display:flex;align-items:center;justify-content:center;gap:6px;flex:1;min-height:43px;font-size:14px;white-space:nowrap}.controls button svg{width:16px;height:16px}#play{flex:1.12;background:var(--teal);color:#0e2e2a;font-weight:650;border:none}#play:hover{background:#a0ffde}#reset{flex:0 0 45px}#reset svg{width:19px;height:19px}.bench{border-top:1px solid var(--line);margin-top:27px;padding-top:18px}.bench h2{font-size:17px;font-weight:600}.bench .muted{font-size:13px;color:var(--soft)}.bench .row{margin-bottom:8px}.results{display:grid;grid-template-columns:1fr 1fr;gap:10px}.results div{background:var(--panel);padding:12px 15px;border-radius:11px}.results small{display:block;color:var(--soft);font-size:13px}.results strong{font:600 24px/1.5 var(--mono)}.results .first strong{font-family:inherit;font-size:21px;line-height:36px;font-weight:550}.results div:last-child{background:#15352f;color:var(--teal)}.bench p{margin-top:10px;font-size:13px;line-height:1.8}.foot{margin-top:27px;padding-top:17px;border-top:1px solid var(--line);font-size:13px}.foot b{font-weight:600;color:var(--paper)}footer{font-size:12px;color:#829d9f;margin-top:14px;display:flex;gap:12px;align-items:baseline;justify-content:space-between}footer a{color:#94b7b7;text-underline-offset:3px}.marker{transition:transform .34s cubic-bezier(.22,.7,.32,1)}#counts text{font:700 19px var(--mono);fill:#0b2d26;stroke:none;text-anchor:middle}#counts{pointer-events:none}.noanim .marker{transition:none}
@media(max-width:900px){main{padding:20px 24px 32px}.intro{display:block;margin:20px 0}.intro p{margin-top:10px;max-width:none}.desktop{grid-template-columns:1fr 1fr;gap:24px}.description{font-size:14px}.controls button{font-size:13px;gap:4px}.controls{gap:5px}.bench{margin-top:17px;padding-top:14px}.controls button svg{display:none}#reset svg{display:block}#reset{flex-basis:40px}.results div{padding:10px}.route button{font-size:16px}.legend{gap:13px}.legend span{gap:5px}.bench .row{flex-wrap:wrap;gap:4px}}
@media(max-width:720px){main{max-width:550px;padding:15px 18px 26px}.desktop{grid-template-columns:1fr;gap:20px}.intro{margin:18px 0 17px}.intro p{font-size:14px;line-height:1.65}.tag{display:none}.brand{font-size:15px}.brand svg{width:22px}.map-shell{padding:6px;border-radius:15px}.legend{gap:16px;font-size:12px;margin-top:10px}.side{padding:0}.meta{font-size:13px}.status{margin:7px 0 9px}.description{min-height:0}.route{margin:12px 0 5px}.controls button svg{display:block}.controls button{font-size:14px}.bench{margin-top:22px;padding-top:18px}.bench p{font-size:14px}.results div{padding:12px}.foot{margin-top:20px}footer{display:block}.map{max-height:48vh}.legend i.stack{line-height:17px;width:17px;height:17px}.step{font-size:17px}}
@media(max-width:380px){main{padding-left:13px;padding-right:13px}.controls button svg{display:none}#reset svg{display:block}.legend{gap:8px}.route{gap:2px}.route button{font-size:15px}.bench h2{font-size:16px}.brand{gap:6px}.intro h1{font-size:28px}}
@media(prefers-reduced-motion:reduce){*{transition:none!important}}
.modes{display:flex;gap:4px;padding:4px;border:1px solid var(--line);border-radius:12px;margin-bottom:15px}
.modes button{flex:1;padding:7px 4px;border:none;color:var(--soft);background:none;font-size:14px}
.modes button[aria-pressed=true]{background:#24443f;color:var(--teal);font-weight:650}
.bench h2{font-size:16px}.description{min-height:3.5em}
@media(max-width:400px){.modes button,.bench .muted{font-size:12px}.bench h2{font-size:14px}}
</style>
</head>
<body>
<main>
<header><div class="brand"><svg width="26" height="26" viewBox="0 0 28 28" fill="none" stroke="currentColor" stroke-linecap="round" stroke-linejoin="round" stroke-width="2.2" aria-hidden="true"><path d="M6 14 2 11 4 4l7 3h6l7-3 2 7-4 3v3q0 7-8 7t-8-7Z"/><path d="M10 13v1m8-1v1m-6 3 2 1 2-1m-2 1v2"/></svg>Goodboy <span class="tag">/　离线实验室</span></div><span>第 9 张地图　·　3 号洞</span></header>
<div class="intro"><h1>黑暗里的 <b>14</b> 步</h1><p>你不知道自己站在哪儿，也看不到四周。只能向左、向右或向下走，撞墙就停在原地。怎样从所有可能的起点抵达同一个洞口？</p></div>
<div class="desktop">
<figure>
<div class="map-shell"><svg class="map" viewBox="0 0 512 512" aria-labelledby="mapTitle mapInfo" role="img"><title id="mapTitle">3 号洞路线回放</title><desc id="mapInfo">16 个可能起点，执行同一条路线。</desc><defs><radialGradient id="light"><stop stop-color="#75fbd6" stop-opacity=".23"/><stop offset="1" stop-color="#80edcd" stop-opacity="0"/></radialGradient></defs>
__LAND__
<g id="tokens"></g><g id="counts"></g><circle id="focus" r="19" fill="none" stroke="#fff" stroke-dasharray="4 3" stroke-width="2.5"/></svg></div>
<figcaption class="legend"><span><i></i>可能位置</span><span><i class="stack">6</i>合并的起点数</span><span><i class="goal"></i>目标洞口</span></figcaption>
</figure>
<section class="side" aria-label="路线控制">
<div class="modes" role="group" aria-label="对比两种搜索的第一条候选路线"><button id="prior">学后首条路线 · 14 步</button><button id="cold">从零首条路线 · 9 步</button></div>
<div class="meta"><span>当前可能的位置</span><b id="phase">00 / 14</b></div>
<div class="row status"><div class="counter"><span id="left">16</span><span>个</span></div><span class="step" id="action">出发前</span></div>
<p class="description" id="explain" aria-live="polite"></p>
<div class="route" id="route" aria-label="点击箭头跳到对应步骤"></div>
<input type="range" class="scrub" id="scrub" min="0" max="14" value="0" step="1" aria-label="已走步数">
<div class="controls">
<button id="reset" aria-label="回到起点" title="回到起点"><svg fill="none" viewBox="0 0 24 24" stroke="currentColor" stroke-width="1.9" aria-hidden="true"><path d="M4 10a8.3 8.3 0 1 1 .9 6M4 4v6h6" stroke-linejoin="round" stroke-linecap="round"/></svg></button>
<button id="back"><svg viewBox="0 0 16 16" fill="currentColor" aria-hidden="true"><path d="M2 2h1.8v12H2zm12 0L5 8l9 6z"/></svg>上一步</button><button id="play"><svg viewBox="0 0 16 16" fill="currentColor" aria-hidden="true"><path id="symbol" d="M3 2v12l11-6z"/></svg><span id="playtext">播放</span></button>
<button id="forward">下一步<svg viewBox="0 0 16 16" fill="currentColor" aria-hidden="true"><path d="M12.2 2H14v12h-1.8zM2 2l9 6-9 6z"/></svg></button>
</div>
<section class="bench"><div class="row"><h2>找到路线要查多少次表？</h2><span class="muted">上限为 5 万次查表</span></div>
<div class="results"><div class="first"><small>从零开始</small><strong>未找到</strong><small>已查表 49,997 次</small></div><div><small>练过 100 题</small><strong>335</strong> 次<small>查表后找到最短路线</small></div></div>
<p>放宽限制后，从零开始也找到了同样的 14 步，用了 135,289 次查表。练过 10 题时就已达到 335 次。这里统计的是解题时查表的次数，未计练习成本。</p></section>
</section>
</div>
<p class="foot"><b>经验改变了先试哪个起点。</b> 两条路线来自对实际搜索记录的独立重建。回放把它们用在所有起点上，方便看出谁会掉队。仅仅换掉格子编号也会影响搜索顺序。第 9 次重新编号后，同一张地图上，从零开始只需 278 次查表，学过的程序仍需 335 次。</p>
<footer><span>Goodboy　/　实验 1.9.3　·　无需联网</span><span>地图来自 <a href="https://github.com/google/coding-competitions-archive/tree/87385db7dbd81b281225412b8ad496334536d016/codejam/2012/round_2/descending_in_the_dark" target="_blank" rel="noopener">Google Code Jam 2012 · Descending in the Dark</a></span></footer>
</main>
<script>
'use strict';
const {grid,target,plans}=__DATA__;
let {frames,word}=plans[0], mode=0, buttons=[];
const $=id=>document.getElementById(id), ns='http://www.w3.org/2000/svg';
const set=(id,s)=>$(id).textContent=s, arrows={a:'←',b:'→',c:'↓'}, names={a:'向左',b:'向右',c:'向下'};
const middle=n=>[64*(n%8)+32,64*Math.floor(n/8)+32];
const make=(parent,tag,attrs)=>{let el=document.createElementNS(ns,tag);for(const k in attrs) el.setAttribute(k,attrs[k]);parent.appendChild(el);return el};
const tokens=frames[0].map((n,i)=>{let g=make($('tokens'),'g',{'class':'marker'});make(g,'circle',{r:37,fill:'url(#light)'});make(g,'circle',{r:10,fill:'#80edcd',stroke:'#0d302b','stroke-width':2});return g;});
function choose(index){
  pause();mode=index;
  ({frames,word}=plans[index]);
  $('route').replaceChildren();
  $('route').style.gridTemplateColumns='repeat('+word.length+',1fr)';
  $('scrub').max=word.length;
  ['prior','cold'].forEach((id,i)=>$(id).setAttribute('aria-pressed',String(i===index)));
  buttons=Array.from(word,(c,i)=>{let b=document.createElement('button');b.textContent=arrows[c];b.type='button';b.title='第 '+(i+1)+' 步，'+names[c];b.setAttribute('aria-label',b.title);b.onclick=()=>jump(i+1);$('route').appendChild(b);return b;});
  render(0,false);
}
const learnedNotes=[
'学过的程序先试难移动的格子。白圈里的起点向右和向下都撞墙。只为它找到的最短路，能带上其余 15 个起点吗？',
'两排最靠左的光点撞到墙，留在原地。右边的光点跟上来，分别与它们合并。',
'继续向左。光点上的数字表示有多少个起点在走完这几步后，会落在这里。',
'同一格上的光点从此会一起走，再也不会分开。',
'两排光点正在分别靠拢。墙挡住了先到的光点，后面的光点便能追上来。',
'连续向左 5 步，两排各有 6 个起点汇到最左边。还有 4 个光点在原处。',
'第一次向下，左边的几组光点跟着移动。右下的两个起点已一起抵达洞口。',
'左侧靠下的一组被墙挡住，等到了上面移动过来的光点。',
'现在只剩两种可能。14 个起点汇到了左侧转角，其余 2 个已在洞口。',
'开始往右走。洞口右边有墙，已经到达的那组会留在原地。',
'经过另一处洞口也不会自动停下。所有光点还要继续执行相同的指令。',
'左侧一组继续向右。可能位置依旧是两个，距离却越来越近。',
'14 个起点对应的光点已到达竖井上方，正好对准 3 号洞。',
'再向下一格。洞口下面的墙让先到的那组继续留在原地。',
'16 个起点全都到了 3 号洞。即使一直不知道自己从哪里出发，也能保证到达。'];
const coldNotes=[
'从零开始先试编号最靠前的起点，也就是左上方的白圈。第一条路线只为它设计。一起走一遍，看看其他光点会停在哪里。',
'先向下。左上角的光点沿着竖井下行，右上角的光点却被墙拦住。',
'再往下走一步。不同起点的光点陆续在墙边汇合。',
'左上角出发的光点已经到达转角。顶上还有 3 个光点。',
'向右走。转角处的一组光点走上横向通道。',
'右上角和右侧通道里，都有两种起点的光点合并了。',
'继续往右。现在还有 9 种可能的位置。',
'4 个起点对应的光点来到洞口上方。另有 3 个光点已经在洞口。',
'再往下走。右上方有一组光点被困住，无法跟上。',
'从左上角出发能到达，但总共只有 7 个起点成功。其余 9 个都失败了。试试学后的路线。'];
let frame=0,timer=null,pending=null;
const reduced=window.matchMedia('(prefers-reduced-motion: reduce)');
function render(n,animate){
  frame=n;
  clearTimeout(pending);
  const current=frames[n], groups=new Map();
  const notes=mode?coldNotes:learnedNotes;
  const [fx,fy]=middle(plans[mode].start);
  $('focus').setAttribute('cx',fx);$('focus').setAttribute('cy',fy);
  $('focus').style.display=n?'none':'';
  current.forEach((p,i)=>{if(!groups.has(p))groups.set(p,[]);groups.get(p).push(i);});
  $('tokens').classList.toggle('noanim',!animate);
  tokens.forEach((g,i)=>{const [x,y]=middle(current[i]);g.style.transform='translate('+x+'px,'+y+'px)';});
  $('counts').replaceChildren();
  const counts=()=>groups.forEach((who,p)=>{
    if(who.length<=1)return;
    let [x,y]=middle(p);
    let g=make($('counts'),'g',{transform:'translate('+x+' '+y+')'});
    make(g,'circle',{r:19,fill:'#80edcd',stroke:'#0d302b','stroke-width':2});
    make(g,'text',{x:0,y:6}).textContent=who.length;
  });
  if(animate&&!reduced.matches)pending=setTimeout(counts,290);else counts();
  set('phase',String(n).padStart(2,'0')+' / '+word.length);set('left',groups.size);
  set('action',n===0?'出发前':n===word.length?(mode?'仅 7 个起点成功':'已抵达 3 号洞'):arrows[word[n-1]]+'  '+names[word[n-1]]);
  set('explain',notes[n]);set('mapInfo','已走 '+n+' 步，剩余 '+groups.size+' 个位置。'+notes[n]);
  $('scrub').value=n;$('scrub').setAttribute('aria-valuetext','已走 '+n+' 步');
  $('back').disabled=n===0;$('forward').disabled=n===word.length;$('reset').disabled=n===0&&!timer;
  buttons.forEach((b,i)=>{b.className=i<n-1?'past':i===n-1?'active':'';b.setAttribute('aria-pressed',String(i===n-1));});
  sync();
}
function sync(){
  set('playtext',timer?'暂停':frame===word.length?'重播':frame?'继续':'播放');
  $('symbol').setAttribute('d',timer?'M3 2h3v12H3zM10 2h3v12h-3z':'M3 2v12l11-6z');
}
function pause(){clearInterval(timer);timer=null;sync();}
function jump(n,anim=false){pause();render(Math.max(0,Math.min(word.length,n)),anim);}
function play(){
  if(timer){pause();return;}
  if(frame===word.length)render(0,false);
  timer=setInterval(()=>{render(frame+1,true);if(frame===word.length)pause();},1280);
  sync();$('reset').disabled=false;
}
$('scrub').oninput=e=>jump(Number(e.target.value));$('reset').onclick=()=>jump(0);
$('back').onclick=()=>jump(frame-1,true);$('forward').onclick=()=>jump(frame+1,true);$('play').onclick=play;
document.addEventListener('keydown',e=>{
 if(e.altKey||e.metaKey||e.ctrlKey||e.target.tagName==='INPUT')return;
 if(e.key==='ArrowLeft'||e.key==='ArrowRight'){e.preventDefault();jump(frame+(e.key==='ArrowLeft'?-1:1),true);}
 if(e.code==='Space'&&e.target.tagName!=='BUTTON'){e.preventDefault();play();}
});
document.addEventListener('visibilitychange',()=>{if(document.hidden)pause()});
$('cold').onclick=()=>choose(1);$('prior').onclick=()=>choose(0);choose(0);
</script>
</body>
</html>
'''.replace('__DATA__',data).replace('__LAND__','\n'.join(land))
assert '__DATA__' not in html and '__LAND__' not in html
(out/'replay.html').write_text(html)
print('16 starts, verified 14 moves, all at cave 3. Output bytes',len(html.encode()))
