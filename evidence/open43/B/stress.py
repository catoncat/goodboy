"""Run from the directory containing outputs/."""
import random, time, resource
start=time.perf_counter()
import policy
print('wall import seconds',round(time.perf_counter()-start,5))
rng=random.Random(37165)
def suite():
    for a in range(4):
        yield bytes([a])*256
    for i in range(20):
        u=rng.randrange(256);v=rng.randrange(256)
        yield bytes((x==u)+2*(x==v) for x in range(256))
        yield bytes((x&i).bit_count()%2 for x in range(256))
        yield bytes((x*37+u>>3)%4 for x in range(256))
        yield bytes((int((x&u).bit_count()>2)+int((x&v).bit_count()==2))%4 for x in range(256))
        yield bytes(rng.randrange(4) for _ in range(256))
        yield bytes(int((x&u)==u)|2*int((x&v)==0) for x in range(256))
def trial(truth):
    seen=set();events=[];stages=[24,48,96]
    def ask(x):
        assert len(seen)<stages[0] and type(x) is int and x in range(256) and x not in seen
        seen.add(x);events.append(x)
        return truth[x]
    def emit(t,u,n):
        assert len(seen)==stages.pop(0)
        assert type(t) is bytes and len(t)==256 and max(t)<=3 and all(t[x]==truth[x] for x in seen)
        assert type(u) is bool and type(n) is str and 0<len(n)<=180
        events.append((t,u,n))
        return object()
    policy.learn(ask,emit)
    assert not stages and len(seen)==96
    return events
times=[]
for truth in suite():
    for repeat in range(2):
        start=time.process_time();events=trial(truth);times.append(time.process_time()-start)
        if repeat:assert events==prev
        prev=events
print('passed runs',len(times),'mean/max ms',round(1000*sum(times)/len(times),3),round(1000*max(times),3),'CPU s',round(sum(times),3),'peak RSS',resource.getrusage(resource.RUSAGE_SELF).ru_maxrss)
