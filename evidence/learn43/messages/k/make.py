"""Tiny experiments. No tasks, input points, labels or searcher here."""
import random,struct
from pathlib import Path
r=random.Random(775083)
cards=[]
def factory():
 ops=['+','-','*','m','n','a']
 for op in ops:
  yield op
 for op in ops:
  for op2 in ops:
   for link in (0,1,2):yield op+op2+str(link)
def f(o,a,b):return {'+':a+b,'-':a-b,'*':a*b,'m':max(a,b),'n':min(a,b),'a':abs(a)}[o]
def play(s,a,b):
 if len(s)==1:return f(s,a,b)
 inner=f(s[1],a,b)
 return f(s[0],inner,[a,b,inner][int(s[2])])
# Select interventions with information flowing in both directions.
base=[(a,b) for a in range(-4,5) for b in range(-4,5)]
seen=set()
for s in factory():
 v=[play(s,a,b) for a,b in base]
 t=tuple(play(s,b,a) for a,b in base)
 if tuple(v) in seen or len(set(v))<9:continue
 if min(len(set(v[i::9])) for i in [2,6])<3 or min(len(set(v[i:i+9])) for i in [18,54])<3:continue
 if max(map(abs,v))>120:continue
 seen.add(tuple(v));seen.add(t)
 chart=[(a,b,play(s,a,b)) for a,b in r.sample(base,32)]
 cards.append(chart)
def encode(c):return b''.join(struct.pack('bbb',*row) for g in c for row in g)
raw=encode(cards)
Path('bytes.bin').write_bytes(raw)
Path('empty.bin').write_bytes(b'')
Path('random.bin').write_bytes(encode([[(r.randint(-4,4),r.randint(-4,4),r.randint(-16,16)) for row in g] for g in cards]))
# Independent rearrangement destroys the correspondence, preserves every marginal.
for g in cards:
 z=[t[2] for t in g];r.shuffle(z)
 g[:]=[(a,b,c) for (a,b,_),c in zip(g,z)]
Path('shuffle.bin').write_bytes(encode(cards))
print(len(cards),len(raw))
