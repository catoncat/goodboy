import time,sys,resource
t=time.process_time()
import policy
print('Python',sys.version.split()[0],sys.platform,'import CPU ms',round((time.process_time()-t)*1000,3))
from trials import trial,cases,Random
def check(target):
    events=[]
    def invoke(ask,emit):
        def q(x):
            events.append(x)
            return ask(x)
        def e(tab,use,note):
            events.append((tab,use,note))
            emit(tab,use,note)
        policy.learn(q,e)
    trial(invoke,target)
    return events
tests=[t for _,t in cases(827)]
r=Random(624)
tests.extend(bytes(r.randrange(4) for _ in range(256)) for i in range(12))
tests.extend(bytes(int(i==x) for x in range(256)) for i in policy.START[:4])
tests.extend(bytes(r.randrange(4) if r.randrange(14)==0 else 0 for _ in range(256)) for i in range(8))
t=time.process_time()
a=[check(x) for x in tests]
assert a==[check(x) for x in reversed(tests)][::-1]
print('repeat, reverse order and protocol PASS',len(tests)*2,'runs. CPU ms/run',round(500*(time.process_time()-t)/len(tests),3))
print('RSS high water MiB',round(resource.getrusage(resource.RUSAGE_SELF).ru_maxrss/(1048576 if sys.platform=='darwin' else 1024),2))
