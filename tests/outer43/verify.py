"""Replay actual observations. Audit held-out data only after the search transcript is closed."""
from judge import *
import itertools
def read_module(path,key):
    spec=importlib.util.spec_from_file_location(key,path)
    a=importlib.util.module_from_spec(spec);sys.modules[key]=a;spec.loader.exec_module(a)
    return a
def replay(strategy,world,index,out):
    agent=read_module(E/'agents'/strategy/'agent.py','learned')
    fn=source(E/'authors'/world[0]/'worlds.py')
    num=int(world[1]);cursor=0
    def stream(mode):
        return gzip.decompress((E/'example'/f'{strategy}{world}-{mode}.gz').read_bytes()).decode().splitlines()
    def ask(s,a):
        nonlocal cursor
        obs=observations[cursor];cursor+=1
        assert obs[:7]==string(s)+str(a)
        return tuple(map(int,obs[7:]))
    observations=stream('discovery')[0].split()
    m=agent.discover(ask,256);assert cursor==len(observations)
    version='revised' if strategy=='X' else 'late'
    row=next(r for r in csv.DictReader((E/version/'routes.csv').open()) if r['world']==world and r['mode']=='learn' and r['strategy']==strategy and int(r['task'])==index)
    s,g=(tuple(map(int,row[k])) for k in ('start','goal'))
    compiled=[];original=agent.compile_model
    def record(model):
        op=original(model);compiled.append((model,op));return op
    agent.compile_model=record
    cursor=0;observations=stream('learn')[index].split()
    route=agent.solve(m,ask,s,g,384);assert cursor==len(observations) and string(route)==row['program']
    assert len(compiled)==5
    # No more feedback. Only now interrogate the complete state space.
    records=[]
    for a,(model,(fw,bw)) in enumerate(compiled):
        assert bw is not None and getattr(bw,'new',False)
        instructions=agent.synthesize(model) if strategy=='X' else agent.delay(model)
        schedule=[(p[0],p[1],p[2],list(p[3])) for p in instructions] if strategy=='X' else instructions
        checked=0
        for state in itertools.product(range(7),repeat=6):
            measured=fn(num,state,a)
            assert fw(state)==measured
            assert tuple(bw(measured))==(state,)
            checked+=1
        records.append({'action':a,'learned':model,'reverse':schedule,'verified_inputs':checked})
    history=[s]
    for a in route:history.append(fn(num,history[-1],a))
    assert history[-1]==g
    (out/f'{strategy}{world}.json').write_text(json.dumps({'task':index,'route':route,'path':history,'evidence':agent.explain(m),'actions':records},indent=1)+'\n')
    print(strategy,world,len(records)*checked,'transitions verified',flush=True)
def audit_routes(where):
    total=0
    for here in (E,E/'revised',E/'transfer',E/'late',E/'final'):
        if not (here/'routes.csv').is_file():continue
        entries=list(csv.DictReader((here/'routes.csv').open()))
        steps={a:source(E/'authors'/a/'worlds.py') for a in set(r['world'][0] for r in entries)}
        for r in entries:
            w=r['world'];start=tuple(map(int,r['start']));p=r['program']
            ix={'S':0,'U':3,'V':6,'Z':9}[w[0]]+int(w[1]);idx=int(r['task'])
            fn=steps[w[0]];s,g=list(cases(fn,ix))[idx]
            assert start==s and string(g)==r['goal']
            assert int(r['queries'])<=(395 if r['mode']=='empty' else 384)
            if p=='-':assert r['status'] in ('none','timeout')
            else:
                assert len(p)<=16
                for a in p:s=fn(ix%3,s,int(a))
                assert r['status']==('pass' if s==g else 'wrong') or r['status']=='timeout'
            total+=1
    print(total,'archived routes or abstentions independently checked')
def ablate(out):
    # Keep the same fallback search and the larger allowance. Remove the
    # ability to relearn the model from scratch at the beginning of every task.
    text=(E/'agents/R/agent.py').read_text();key='if memory is None and limit>=255:'
    assert text.count(key)==1
    variant=out/'no_discovery.py';variant.write_text(text.replace(key,'if False:'))
    with (out/'no_discovery.csv').open('w') as f:
        w=csv.writer(f,lineterminator='\n');w.writerow('world pass wrong none queries cpu_us'.split())
        for idx,name in enumerate(worlds+['V0','V1','V2']):
            fn=source(E/'authors'/name[0]/'worlds.py')
            dt,wall,calls,a=run(variant,fn,idx,'empty','-',list(cases(fn,idx)),0,None)
            w.writerow([name,*[sum(x[4]==k for x in a) for k in ('pass','wrong','none')],calls,dt])
if __name__=='__main__':
    out=Path(sys.argv[1]).resolve();out.mkdir()
    replay('X','S2',2,out);replay('Y','V0',2,out)
    ablate(out);audit_routes(out)
