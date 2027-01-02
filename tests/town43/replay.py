"""Replay the four submitted edits from a clean build. Never contact a model."""
from town import *
def replay(folder):
    out={}
    with tempfile.TemporaryDirectory() as tmp:
        tmp=Path(tmp)
        orig=tmp/'old'
        run([G,'release',orig,MAIN,OLD])
        assert enact(orig,H+'!?')==enact(orig,H2+'!?')==play('old',H+'!?')
        for key in KEYS:
            record=json.loads((E/'variants'/f'{key}.json').read_text())
            path=E/'variants'/f'{key}.boy'
            assert path.read_text()==wrap(key,record['body'])
            app=tmp/key
            if key.endswith('min'):
                public=ROOT/'examples'/('town_grace.boy' if key[0]=='a' else 'town_scale.boy')
                assert path.read_bytes()==public.read_bytes()
            data=out[key]={}
            data.update(samples_ms=[])
            for rep in range(6):
                t=time.perf_counter_ns()
                _,explain=run([G,'release',app,'--explain',MAIN,path])
                built=time.perf_counter_ns()
                got=enact(app,H+'!?')
                effective=time.perf_counter_ns()
                assert got==record['out']==play(key[0],H+'!?')
                assert explain==record['trace']
                if rep:data['samples_ms'].append([(built-t)/1e6,(effective-built)/1e6,(effective-t)/1e6])
            data['medians_ms']=list(map(median,zip(*data['samples_ms'])))
            data.update(verify(key,app))
            data['other_history']=enact(app,H2+'!?')
            assert data['other_history']!=got
            if key=='a_body':
                assert enact(app,H+'!')==(E/'pending.txt').read_text()
                answer=(E/'vote.txt').read_text().strip()
                assert answer in ('+','-')
                assert enact(app,H+'!'+answer+'?')==(E/'acted.txt').read_text()
            print(key,data['changed_rows'],'/',data['input_rows'],data['journals'],'journals, median ms',data['medians_ms'],flush=True)
    if folder:Path(folder).write_text(json.dumps(out,indent=2)+'\n')
    for rule in ['grace','scale','old']:
        for vote in '+-':
            game,_=run(['sh',ROOT/'tools/town.sh'],rule+'\n'+vote+'\n')
            assert game=='Before closing\n'+play({'grace':'a','scale':'b','old':'old'}[rule],H+'!'+vote+'?')
    for bad in ['books 30 0 0 10 10 10','']:
        p=sp.run(['sh',ROOT/'tools/town.sh',bad],text=True,input='grace\n+\n',capture_output=True,timeout=5)
        assert p.returncode==2 and 'Need original' in p.stderr
    print('6 live rule changes and 2 incomplete journal controls passed.')
if __name__=='__main__':
    if not __debug__:raise SystemExit('Use Python with assertions enabled')
    replay(sys.argv[1] if len(sys.argv)>1 else None)
