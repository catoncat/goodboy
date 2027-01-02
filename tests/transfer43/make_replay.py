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
<html lang="en">
<head>
<meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>14 moves in the dark · Goodboy</title>
<style>
:root{color-scheme:dark;--bg:#0c171c;--panel:#112127;--line:#2b4146;--paper:#eff6f1;--soft:#abc0c1;--teal:#80edcd;--gold:#ffc076;--mono:ui-monospace,"SFMono-Regular",Consolas,monospace}
*{box-sizing:border-box}html{background:var(--bg)}body{margin:0;color:var(--paper);font-family:-apple-system,BlinkMacSystemFont,"Segoe UI",Arial,sans-serif;background:radial-gradient(ellipse at 18% 20%,#1933395e,transparent 58%);font-size:15px;line-height:1.65;min-height:100vh}main{max-width:1112px;margin:auto;padding:24px 40px 32px}header,.row,.controls,.legend,.meta{display:flex;align-items:center}header{justify-content:space-between;padding-bottom:15px;border-bottom:1px solid var(--line);color:var(--soft);font-size:13px}.brand{display:flex;align-items:center;gap:11px;color:var(--paper);font-size:16px;font-weight:650;letter-spacing:.03em}.brand svg{color:var(--teal)}.tag{color:var(--soft);font-weight:400;font-size:13px;letter-spacing:.08em}.intro{margin:25px 0 22px;display:flex;align-items:baseline;gap:26px;justify-content:space-between}h1,h2,p,figure{margin:0}h1{font-size:clamp(30px,3.55vw,44px);letter-spacing:-.04em;line-height:1.25;font-weight:700}h1 b{color:var(--teal);font-family:var(--mono);font-weight:600}p{color:var(--soft)}.intro p{flex:1;max-width:510px;font-size:15px}.desktop{display:grid;grid-template-columns:minmax(0,1.08fr) minmax(0,1fr);gap:clamp(30px,4.8vw,62px);align-items:start}.map-shell{background:#0d1c20;border:1px solid #3b5256;border-radius:19px;padding:9px;box-shadow:0 20px 55px #050c0e52}.map{width:100%;height:auto;display:block;font-family:var(--mono)}.legend{gap:20px;justify-content:center;flex-wrap:wrap;margin-top:14px;font-size:13px;color:var(--soft)}.legend span{display:flex;gap:7px;align-items:center}.legend i{width:10px;height:10px;display:inline-block;border-radius:50%;background:var(--teal)}.legend i.goal{border-radius:3px;border:2px solid var(--gold);background:#66482b;width:13px;height:13px}.legend i.stack{font:700 11px/19px var(--mono);width:19px;height:19px;color:#0d2726;font-style:normal;text-align:center}
.side{padding-top:4px;min-width:0}.meta{justify-content:space-between;font-size:14px;color:var(--soft)}.row{justify-content:space-between;gap:12px}.meta b{font:500 14px var(--mono);color:var(--paper)}#left{font:600 clamp(36px,4vw,50px)/1 var(--mono);color:var(--teal);letter-spacing:-.04em}.counter{display:flex;align-items:baseline;gap:10px}.status{margin:10px 0 12px}.step{color:var(--gold);font-size:19px;font-weight:600}.description{min-height:3.4em;color:#c1d3d3;font-size:15px}.route{display:grid;grid-template-columns:repeat(14,1fr);gap:3px;margin:15px 0 9px}button{font:inherit;color:inherit;border:1px solid var(--line);background:var(--panel);border-radius:9px;cursor:pointer;touch-action:manipulation;transition:background .12s}button:hover:enabled{background:#244048}.route button{font:600 19px/34px var(--mono);height:35px;border-radius:5px;padding:0;min-width:0;color:#a9bfc1}.route button.past{background:#20413f;color:var(--teal);border-color:#315b56}.route button.active{color:#092c25;background:var(--teal);border-color:var(--teal)}button:focus-visible,input:focus-visible{outline:3px solid var(--gold);outline-offset:3px}button:disabled{opacity:.35;cursor:default}.scrub{width:100%;margin:1px 0 0;accent-color:var(--teal);height:24px;cursor:ew-resize}.controls{gap:8px;margin-top:7px}.controls button{display:flex;align-items:center;justify-content:center;gap:6px;flex:1;min-height:43px;font-size:14px;white-space:nowrap}.controls button svg{width:16px;height:16px}#play{flex:1.12;background:var(--teal);color:#0e2e2a;font-weight:650;border:none}#play:hover{background:#a0ffde}#reset{flex:0 0 45px}#reset svg{width:19px;height:19px}.bench{border-top:1px solid var(--line);margin-top:27px;padding-top:18px}.bench h2{font-size:17px;font-weight:600}.bench .muted{font-size:13px;color:var(--soft)}.bench .row{margin-bottom:8px}.results{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:10px}.results div{background:var(--panel);padding:12px 15px;border-radius:11px}.results small{display:block;color:var(--soft);font-size:13px}.results strong{font:600 24px/1.5 var(--mono)}.results .first strong{font-family:inherit;font-size:clamp(16px,1.9vw,20px);line-height:1.8;font-weight:550}.results div:last-child{background:#15352f;color:var(--teal)}.bench p{margin-top:10px;font-size:13px;line-height:1.8}.foot{margin-top:27px;padding-top:17px;border-top:1px solid var(--line);font-size:13px}.foot b{font-weight:600;color:var(--paper)}footer{font-size:12px;color:#829d9f;margin-top:14px;display:flex;gap:12px;align-items:baseline;justify-content:space-between}footer a{color:#94b7b7;text-underline-offset:3px}.marker{transition:transform .34s cubic-bezier(.22,.7,.32,1)}#counts text{font:700 19px var(--mono);fill:#0b2d26;stroke:none;text-anchor:middle}#counts{pointer-events:none}.noanim .marker{transition:none}
@media(max-width:900px){main{padding:20px 24px 32px}.intro{display:block;margin:20px 0}.intro p{margin-top:10px;max-width:none}.desktop{grid-template-columns:repeat(2,minmax(0,1fr));gap:24px}.description{font-size:14px}.controls button{font-size:13px;gap:4px}.controls{gap:5px}.bench{margin-top:17px;padding-top:14px}.controls button svg{display:none}#reset svg{display:block}#reset{flex-basis:40px}.results div{padding:10px}.route button{font-size:16px}.legend{gap:13px}.legend span{gap:5px}.bench .row{flex-wrap:wrap;gap:4px}}
@media(max-width:720px){main{max-width:550px;padding:15px 18px 26px}.desktop{grid-template-columns:1fr;gap:20px}.intro{margin:18px 0 17px}.intro p{font-size:14px;line-height:1.65}.tag{display:none}.brand{font-size:15px}.brand svg{width:22px}.map-shell{padding:6px;border-radius:15px}.legend{gap:16px;font-size:12px;margin-top:10px}.side{padding:0}.meta{font-size:13px}.status{margin:7px 0 9px}.description{min-height:0}.route{margin:12px 0 5px}.controls button svg{display:block}.controls button{font-size:14px}.bench{margin-top:22px;padding-top:18px}.bench p{font-size:14px}.results div{padding:12px}.foot{margin-top:20px}footer{display:block}.map{max-height:48vh}.legend i.stack{line-height:17px;width:17px;height:17px}.step{font-size:17px}}
@media(max-width:380px){main{padding-left:13px;padding-right:13px}.controls button svg{display:none}#reset svg{display:block}.legend{gap:8px}.route{gap:2px}.route button{font-size:15px}.bench h2{font-size:16px}.brand{gap:6px}.intro h1{font-size:28px}}
@media(prefers-reduced-motion:reduce){*{transition:none!important}}
.modes{display:flex;gap:4px;padding:4px;border:1px solid var(--line);border-radius:12px;margin-bottom:15px}
.modes button{flex:1;line-height:1.35;min-height:42px;padding:7px 4px;border:none;color:var(--soft);background:none;font-size:14px}
.modes button[aria-pressed=true]{background:#24443f;color:var(--teal);font-weight:650}
.bench h2{font-size:16px}.description{min-height:6.6em}
@media(max-width:400px){.modes button,.bench .muted{font-size:12px}.bench h2{font-size:14px}}
@media(max-width:900px){.description{min-height:8.25em}.results{font-size:13px}}
@media(max-width:720px){.description{min-height:0}.results .first strong{line-height:1.3;display:block;padding:6px 0}}
@media(max-width:480px){.controls button{padding:3px;font-size:13px}.controls button svg{display:none}#reset svg{display:block}.legend{gap:10px}.status .step{font-size:16px}}
</style>
</head>
<body>
<main>
<header><div class="brand"><svg width="26" height="26" viewBox="0 0 28 28" fill="none" stroke="currentColor" stroke-linecap="round" stroke-linejoin="round" stroke-width="2.2" aria-hidden="true"><path d="M6 14 2 11 4 4l7 3h6l7-3 2 7-4 3v3q0 7-8 7t-8-7Z"/><path d="M10 13v1m8-1v1m-6 3 2 1 2-1m-2 1v2"/></svg>Goodboy <span class="tag">/ Offline lab</span></div><span>Map 9 · Cave 3</span></header>
<div class="intro"><h1><b>14</b> moves in the dark</h1><p>The starting cell is unknown. You can move left, right or down. A wall keeps you in place. Can one sequence of moves take every possible start to the same cave?</p></div>
<div class="desktop">
<figure>
<div class="map-shell"><svg class="map" viewBox="0 0 512 512" aria-labelledby="mapTitle mapInfo" role="img"><title id="mapTitle">Route to cave 3</title><desc id="mapInfo">One route from 16 possible starts.</desc><defs><radialGradient id="light"><stop stop-color="#75fbd6" stop-opacity=".23"/><stop offset="1" stop-color="#80edcd" stop-opacity="0"/></radialGradient></defs>
__LAND__
<g id="tokens"></g><g id="counts"></g><circle id="focus" r="19" fill="none" stroke="#fff" stroke-dasharray="4 3" stroke-width="2.5"/></svg></div>
<figcaption class="legend"><span><i></i>Position</span><span><i class="stack">6</i>Merged starts</span><span><i class="goal"></i>Target</span></figcaption>
</figure>
<section class="side" aria-label="Route controls">
<div class="modes" role="group" aria-label="Compare the first route proposed by each search"><button id="prior">Trained · 14 moves</button><button id="cold">Cold · 9 moves</button></div>
<div class="meta"><span>Possible positions</span><b id="phase">00 / 14</b></div>
<div class="row status"><div class="counter"><span id="left">16</span></div><span class="step" id="action">Start</span></div>
<p class="description" id="explain" aria-live="polite"></p>
<div class="route" id="route" aria-label="Select a move to jump to that step"></div>
<input type="range" class="scrub" id="scrub" min="0" max="14" value="0" step="1" aria-label="Moves completed">
<div class="controls">
<button id="reset" aria-label="Reset to start" title="Reset to start"><svg fill="none" viewBox="0 0 24 24" stroke="currentColor" stroke-width="1.9" aria-hidden="true"><path d="M4 10a8.3 8.3 0 1 1 .9 6M4 4v6h6" stroke-linejoin="round" stroke-linecap="round"/></svg></button>
<button id="back"><svg viewBox="0 0 16 16" fill="currentColor" aria-hidden="true"><path d="M2 2h1.8v12H2zm12 0L5 8l9 6z"/></svg>Back</button><button id="play"><svg viewBox="0 0 16 16" fill="currentColor" aria-hidden="true"><path id="symbol" d="M3 2v12l11-6z"/></svg><span id="playtext">Play</span></button>
<button id="forward">Next<svg viewBox="0 0 16 16" fill="currentColor" aria-hidden="true"><path d="M12.2 2H14v12h-1.8zM2 2l9 6-9 6z"/></svg></button>
</div>
<section class="bench"><div class="row"><h2>Search cost</h2><span class="muted">Limit of 50,000 lookups</span></div>
<div class="results"><div class="first"><small>Cold start</small><strong>No solution yet</strong><small>49,997 lookups</small></div><div><small>After 100 tasks</small><strong>335</strong> lookups<small>Shortest route found</small></div></div>
<p>With a higher limit, cold search found the same 14 moves in 135,289 lookups. Training on just 10 tasks already gave 335 lookups. These counts exclude training.</p></section>
</section>
</div>
<p class="foot"><b>Experience changes which start is tried first.</b> Both routes were reconstructed independently from search traces and replayed from every start. Cell numbering also affects search order. On relabeling 9 of the same map, cold search needed just 278 lookups. The trained solver still used 335.</p>
<footer><span>Goodboy / Experiment 1.9.3 · Offline</span><span>Map from <a href="https://github.com/google/coding-competitions-archive/tree/87385db7dbd81b281225412b8ad496334536d016/codejam/2012/round_2/descending_in_the_dark" target="_blank" rel="noopener">Google Code Jam 2012 · Descending in the Dark</a></span></footer>
</main>
<script>
'use strict';
const {grid,target,plans}=__DATA__;
let {frames,word}=plans[0], mode=0, buttons=[];
const $=id=>document.getElementById(id), ns='http://www.w3.org/2000/svg';
const set=(id,s)=>$(id).textContent=s, arrows={a:'←',b:'→',c:'↓'}, names={a:'Left',b:'Right',c:'Down'};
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
  buttons=Array.from(word,(c,i)=>{let b=document.createElement('button');b.textContent=arrows[c];b.type='button';b.title='Move '+(i+1)+' · '+names[c];b.setAttribute('aria-label',b.title);b.onclick=()=>jump(i+1);$('route').appendChild(b);return b;});
  render(0,false);
}
const learnedNotes=[
'The trained solver tries a constrained start first. The circled cell has walls to its right and below. Will its shortest route work for the other 15 starts?',
'The leftmost dots in two rows hit walls. Their neighbors move into those cells and merge with them.',
'Continue left. Each number counts how many starting positions now lead to that cell.',
'Once two paths meet, the same moves keep them together for the rest of the route.',
'The two rows converge separately. Walls hold the leading dots in place while the rest catch up.',
'After 5 moves left, 6 starts share the left edge of each row. The other 4 dots have stayed in place.',
'The first downward move sends the groups on the left lower. Two starts on the lower right now share the target.',
'A wall stops the lower group on the left, letting the dots above catch up.',
'Only two positions remain. The left corner holds 14 starts. The other 2 are already at the target.',
'Move right. The wall to the right of the target keeps the first arrivals in place.',
'Passing another cave does not stop the route. Every dot still follows the same instructions.',
'The group on the left keeps moving right. The two possible positions are getting closer.',
'The group of 14 is now above the shaft leading to cave 3.',
'Move down one cell. The wall below the target holds the early arrivals in place.',
'All 16 starting positions lead to cave 3. The route works without ever locating the starting cell.'];
const coldNotes=[
'The cold solver tries the first cell in index order, circled at the upper left. Its first route is designed for that start alone. Follow the other dots to see where it fails.',
'Move down. The upper-left dot descends the shaft while a wall blocks the upper-right dot.',
'Move down again. Dots from different starts meet at the walls.',
'The dot from the upper left reaches the corner. Three dots remain at the top.',
'Turn right. The group in the corner enters the horizontal passage.',
'Two starting positions now coincide in the upper right. Another pair merges in the right passage.',
'Continue right. There are still 9 possible positions.',
'Four starts now share the cell above the target. Three are already inside the cave.',
'Move down. A group in the upper right is trapped and cannot follow.',
'The upper-left start succeeds, but only 7 of 16 reach the target. The other 9 miss it. Compare the trained route.'];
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
  set('action',n===0?'Start':n===word.length?(mode?'7 of 16 arrived':'All at cave 3'):arrows[word[n-1]]+'  '+names[word[n-1]]);
  set('explain',notes[n]);set('mapInfo','Move '+n+' of '+word.length+'. Possible positions remaining: '+groups.size+'. '+notes[n]);
  $('scrub').value=n;$('scrub').setAttribute('aria-valuetext',n+' of '+word.length+' moves');
  $('back').disabled=n===0;$('forward').disabled=n===word.length;$('reset').disabled=n===0&&!timer;
  buttons.forEach((b,i)=>{b.className=i<n-1?'past':i===n-1?'active':'';b.setAttribute('aria-pressed',String(i===n-1));});
  sync();
}
function sync(){
  set('playtext',timer?'Pause':frame===word.length?'Replay':frame?'Resume':'Play');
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
