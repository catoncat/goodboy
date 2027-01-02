"""Run with python3 -B stress.py policy. Single-point corruptions are deliberately adversarial."""
import check,random,time
r=random.Random(903)
allq=[]
for i in range(96):
    coeff=r.randrange(1,256)
    f=bytearray((x&coeff).bit_count()%2 for x in range(256))
    f[r.randrange(256)]=2
    allq.append(check.test(f))
for j in range(3):
    print((24,48,96)[j],sum(q[j][0] for q,m in allq),round(100*sum(q[j][1] for q,m in allq)/len(allq),2),sum(q[j][2] for q,m in allq),sum(q[j][2]<0 for q,m in allq))
for name,t in check.cases(2027):
    a,m=check.test(t)
    check.test(bytes([0]*256))
    b,m=check.test(t)
    assert a==b
print('repeat after intervening task OK. process CPU',time.process_time())
