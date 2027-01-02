"""Independent inspector. Only compares tests, never used to learn or to execute a method."""
if not __debug__:
    raise RuntimeError('run without Python -O')

from collections import deque
from functools import lru_cache
from pathlib import Path
from itertools import permutations
import subprocess
import sys
D = Path(sys.argv[1])


def labels(style):
    if style.startswith('perm'):
        return tuple('do pad-'+str(53+style[4:].index(c)) for c in '23')
    if style == 'swap':
        return ('do glyph-18', 'do glyph-19')
    return ('do turn', 'do pawl')


def transition(n, state, action, style):
    a,b = state
    roof = (1 << n) - 1
    if action == 'T':
        return ((a << 1) & roof) | (a >> (n-1)), (b >> 1) | ((b & 1) << (n-1))
    def press(x):
        return x & (roof >> 1) | x >> (n-1)
    return press(a), (b if style == 'fault' else press(b))


def play(n, word, style):
    # Deliberately replay each world without bit sets.
    for face in range(n):
        for direction in (-1,1):
            pos = face
            for symbol in word:
                if symbol == 'T':
                    pos = (pos + direction) % n
                elif pos == n-1 and (style != 'fault' or direction==1):
                    pos = 0
            assert pos == int(style=='shift'), (word,face,direction,pos)


@lru_cache(None)
def oracle(n, style):
    """BFS with exact visited sets and two batched bitwise transitions.

    At a tight deadline (checked separately), the shortest word in action-ID
    order is the canonical zero-observation answer, including all suffixes.
    """
    root = ((1<<n)-1,)*2
    todo, seen = deque([(root,'')]), {root}
    expanded = pairs = charges = 0
    while todo:
        state, word = todo.popleft()
        if state == ((2,2) if style=="shift" else (1,1)):
            return word, expanded, pairs, charges
        expanded += 1
        for action in ('PT' if style=='swap' else 'TP'):
            pairs += 1
            charges += sum(bin(mask).count('1') for mask in state)
            after = transition(n,state,action,style)
            if after not in seen:
                seen.add(after)
                todo.append((after,word+action))
    raise AssertionError('no silent plan')


def reverse(n,style):
    """Strong hand-written control. Backward search on two bit-set preimages."""
    mask=(1<<n)-1
    dest=(2,2) if style=='shift' else (1,1)
    current={dest:''}
    seen={dest}
    order='PT' if style=='swap' else 'TP'
    arcs=0
    def undo_press(x):
        return x & (mask>>1) | (x&1)<<(n-1)
    while current:
        if (mask,mask) in current:
            return ''.join(order[int(c)] for c in current[mask,mask]),arcs
        nxt={}
        for (a,b),code in current.items():
            pre={
              'T':(a>>1 | (a&1)<<(n-1), (b<<1)&mask | b>>(n-1)),
              'P':(undo_press(a),undo_press(b))
            }
            for priority,symbol in enumerate(order):
                pair=pre[symbol]
                arcs+=1
                if pair in seen or 0 in pair:
                    continue
                candidate=str(priority)+code
                if pair not in nxt or candidate<nxt[pair]:
                    nxt[pair]=candidate
        seen.update(nxt)
        current=nxt
    raise AssertionError('unexpectedly impossible')


def output(n,limit,style,mode):
    command = [D/('hand' if mode=='hand' else 'try'), str(n),str(limit),style,mode]
    p = subprocess.run(command, text=True, capture_output=True, timeout=5)
    lines = p.stdout.splitlines()
    _,maps,_,probes,_,steps=lines[0].split()
    if p.returncode==4:
        assert lines[1:]==['abstain']
        return None, int(probes),int(steps)
    assert p.returncode == 0 and lines[1]=='witness 0' and lines[-1]=='done', (p.returncode,lines)
    word = ''.join('TP'[labels(style).index(line)] for line in lines[2:-1])
    assert len(word)<=limit
    play(n,word,style)
    return word,int(probes),int(steps)


def reference(n,limit,style):
    p = subprocess.run([D/'synth', str(n),str(limit),style],text=True,capture_output=True,timeout=8)
    if p.returncode == 4:
        assert not p.stdout
        return 'unknown'
    assert p.returncode == 0 and 'Worst observations 0,' in p.stdout, (p.returncode,p.stdout[:80])
    word=''.join('TP'[labels(style).index(line.strip()[7:-3])] for line in p.stdout.splitlines() if 'print("do ' in line)
    assert word == oracle(n,style)[0]
    return 'ok'


def main():
    print('case stock BFSexpanded BFSarcs BFSpoints reverseArcs learnedArcs learnedSteps copy first repaired hand')
    for style,first in [('normal',5),('swap',6)]:
        for n in range(first,9):
            word,counts,arcs,steps = oracle(n,style)
            # Use the oracle to learn the new shortest deadline, then compare
            # the candidate. The transfer algorithm sees only a bound.
            limit=len(word)
            by_preimage,reverse_arcs=reverse(n,style)
            assert by_preimage==word
            stock = reference(n,limit,style)
            copy,_,_=output(n,limit,style,'copy')
            frozen,_,_=output(n,limit,style,'first')
            final,probes,visits=output(n,limit,style,'learned')
            assert copy is None and frozen is not None and final==word
            assert output(n,limit,style,'hand')==(final,probes,visits)
            assert (frozen==word)==(style=='normal')
            print(style,n,stock,counts,arcs,steps,reverse_arcs,probes,visits,'miss', 'exact' if frozen==word else 'tie_error','exact','equal')
    for order in permutations('0123'):
        key=''.join(order)
        which='normal' if key.index('2')<key.index('3') else 'swap'
        best=oracle(8,which)[0]
        learned=output(8,63,'perm'+key,'learned')
        assert learned[0]==best
        assert output(8,63,'perm'+key,'hand')==learned
    print('8 faces / all 24 action permutations, renamed labels, reversed worlds: exact')
    for style,limit in [('normal',62),('fault',63),('shift',64)]:
        word,probes,steps=output(8,limit,style,'learned')
        assert word is None
        assert output(8,limit,style,'hand')==(word,probes,steps)
        if style=='shift':
            valid=oracle(8,'shift')[0]
            assert len(valid)==64 and reverse(8,'shift')[0]==valid
            play(8,valid,style)
        print('n=8',style,limit,'abstain',probes,steps)
    short=output(4,8,'normal','learned')
    assert short[0] is None
    fallback=subprocess.run([D/'synth','4','8','normal'],capture_output=True,text=True,check=True)
    assert 'Worst observations 2,' in fallback.stdout
    print('4 faces / 8 ticks: abstain, stock solver recovers 2-question plan')
    # A successful replay is not a certificate of the default tie-break.
    # With one tick of slack, turn on the full initial set is a self-loop and
    # lower-numbered than pawl, so the existing rule would prefer it.
    tied,_,_=output(7,49,'normal','learned')
    earlier='T'+tied
    assert len(earlier)==49 and tied.startswith('P')
    play(7,earlier,'normal')
    print('counterexample: normal 7, deadline 49, valid 0-question witness is noncanonical')
    print('All checks passed')


if __name__=='__main__':
    main()
