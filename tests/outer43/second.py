from pathlib import Path
import measure,transport,sys,csv,importlib.util
from judge import E,T
def evaluate(root,label,fun,versions,seed0):
    root.mkdir()
    with (root/'scores.csv').open('w') as f:
        writer=csv.writer(f,lineterminator='\n')
        writer.writerow('world version seed covered states buttons queries held pass wrong none arbitrary cpu_us'.split())
        for i in range(3):
            table=fun(i)
            for v in versions:
                measure.discover=original if v<3 else transport.discover
                allrows=[]
                for j in range(40):
                    seed=seed0+1000*i+j
                    row,info=measure.check(table,seed,v)
                    if j==0:(root/f'{i}-{v}.json').write_text(measure.json.dumps(info,indent=1)+'\n')
                    allrows.append(row);writer.writerow((i,v,seed,*row))
                print(label,i,v,[sum(a) for a in zip(*allrows)][3:],flush=True)
original=measure.discover
if __name__=='__main__':
    name=sys.argv[2]
    spec=importlib.util.spec_from_file_location('novel',E/'authors'/name/'worlds.py')
    mod=importlib.util.module_from_spec(spec);spec.loader.exec_module(mod)
    evaluate(Path(sys.argv[1]).resolve(),name,mod.world,(3,) if name=='W' else (1,2,3),798456 if name=='W' else 5169823)
