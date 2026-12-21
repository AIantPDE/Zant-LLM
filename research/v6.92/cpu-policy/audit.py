import sys,json,itertools,platform
from pathlib import Path
root=Path(__file__).resolve().parent
sys.path.insert(0,str(root))
from lab import analyze,record,require
d=json.loads((root/'sample.json').read_text('utf8'))
if len(sys.argv)>1:
    l=json.loads(Path(sys.argv[1]).read_text('utf8'))
    require(type(l)==list and 1<=len(l)<=30,'size')
    prev=''
    for i,v in enumerate(l):
        x=record(v['input'],prev)
        require(x==v,'mismatch '+str(i+1))
        prev=x['hash']
    print('REPLAY MATCH',len(l),prev)
    sys.exit()
count=0
for e in range(3):
    for obs in itertools.product('?01',repeat=4):
        t=dict(d,误报=str(e),来源='\n'.join(line[:-1]+v for line,v in zip(d['来源'].splitlines(),obs)))
        r=analyze(t)
        def pool(o):
            return [i for i,p in enumerate(['0000','1110','1111']) if sum(c!='?' and c!=x for c,x in zip(o,p))<=e]
        keep=pool(obs)
        assert r['保留']==['H'+str(i+1) for i in keep]
        if not keep:continue
        for g in ['确定共同最优','辨清候选']:
            prices=[]
            for mask in itertools.product([0,1],repeat=4):
                if any(m and x!='?' for m,x in zip(mask,obs)):continue
                for branch in itertools.product(*['01' if m else x for x,m in zip(obs,mask)]):
                    h=pool(branch)
                    if len(h)>1 and (g=='辨清候选' or 0 in h):break
                else:prices.append(sum(m*c for m,c in zip(mask,[2,3,4,2])))
            assert (r[g]['费用'] if isinstance(r[g],dict) else None)==min(prices,default=None)
            count+=1
assert analyze(d)['确定共同最优']['费用']==9
assert analyze(d)['各选项仍最优的附加成本上限']['晚班']['H3']==0
shared=dict(d,来源=d['来源'].replace('运输','仓库'))
assert isinstance(analyze(shared)['确定共同最优'],str)
try:analyze(dict(shared,来源=shared['来源'].replace('2|?','2|0').replace('3|?','3|1')))
except ValueError:pass
else:raise AssertionError
print('CPU',platform.platform(),'INPUTS 243 COST COMPARISONS',count,'MATCH / SHARED ROOT / CONFLICT / TIE OK')
