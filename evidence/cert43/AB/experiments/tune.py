from ab import *
s=open('experiments/v3.py').read()
s=s.replace('if i<12 or max(votes)==i:', 'if i==12: sparse=max(votes)==12\n        if i<12 or max(votes)==i:')
s=s.replace('for a in pool:', '''must=0
            if i>=16:
                bits=live
                while bits:
                    b=bits&-bits;bits-=b
                    m=M4[b.bit_length()-1]
                    if 16-len({z&m for z in xs})>=24-i:must|=b
            for a in pool:''')
s=s.replace('if score>best:', '''if must:
                    score+=0.65*n*(must&~(h0[a]|h1[a]|h2[a]|h3[a])).bit_count()
                if score>best:''')
s=s.replace('if len(tri)==1:', '''if len(tri)>1:
                    pools=[_triple(m,xs,24-i) for m in tri]
                    cover=[0]*256
                    for choices in pools:
                        for a in choices:cover[a]+=1
                if len(tri)==1:''')
s=s.replace('pool=None','pool=None;cover=None').replace('if score>best:', '''if cover:
                    score+=0.16*n*n*cover[a]/len(tri)
                if score>best:''')
for w,h in [(.25,.37),(.32,.42),(.20,.30),(.29,.32)]:
    test(str((w,h)),s.replace('0.25 if i<17 else 0.37',f'{w} if i<17 else {h}'),90,2002)
test('reference',open('experiments/v3.py').read(),90,2002)
