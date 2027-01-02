"""The child sees only an agent module, snapshot and query/reply protocol."""
import sys, os, time, pickle, importlib.util, resource, json
from pathlib import Path
resource.setrlimit(resource.RLIMIT_CPU,(3,4))
mode,path,state=sys.argv[1:]
spec=importlib.util.spec_from_file_location('agent',path)
a=importlib.util.module_from_spec(spec);sys.modules['agent']=a;spec.loader.exec_module(a)
def stamp():return round(time.process_time()*1e6)
def probe(s,k):
    global budget
    if not (isinstance(s,tuple) and len(s)==6 and all(type(x) is int and 0<=x<7 for x in s)
            and type(k) is int and 0<=k<5 and budget>0):raise ValueError('invalid probe')
    budget-=1
    print('?' + ''.join(map(str,s))+str(k),flush=True)
    return tuple(map(int,input()))
if mode=='discover':
    budget=256
    m=a.discover(probe,budget)
    data=pickle.dumps(m,protocol=5)
    if len(data)>131072:raise ValueError('capacity')
    Path(state).write_bytes(data)
    t=stamp()
    print('!'+json.dumps([t,str(a.explain(m))[:3000]],ensure_ascii=True),flush=True)
else:
    data=Path(state).read_bytes() if mode!='empty' else pickle.dumps(None)
    for row in sys.stdin:
        start,goal=row.split()
        budget=395 if mode=='empty' else 384
        route=a.solve(pickle.loads(data),probe,tuple(map(int,start)),tuple(map(int,goal)),budget)
        if route is not None and (not isinstance(route,(list,tuple)) or len(route)>16 or
            any(type(k) is not int or k<0 or k>=5 for k in route)):raise ValueError('invalid action list')
        print('!'+json.dumps([stamp(),route]),flush=True)
