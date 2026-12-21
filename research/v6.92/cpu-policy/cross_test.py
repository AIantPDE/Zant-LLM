import sys,json,platform,random,itertools
from fractions import Fraction as F
from pathlib import Path
root=Path(__file__).resolve().parent
sys.path.insert(0,str(root))
from cross import run,snapshot,digest,require
def verify(l):
    require(type(l)==list and 1<=len(l)<=30,'无效版本数')
    for i,v in enumerate(l):
        j=v['parent'];d=v['data'];e=v['events']
        require(type(j)==int and -1<=j<i,'父快照无效')
        if j==-1:require(e==[],'独立起点含事件')
        else:require(d==l[j]['data'] and e[:-1]==l[j]['events'] and len(e)==len(l[j]['events'])+1,'分支不符')
        require(digest(v)==digest(snapshot(d,e,j,l[j]['sha256'] if j>=0 else '')),'复算不符 '+str(i+1))
    print('CROSS REPLAY MATCH',len(l))
if len(sys.argv)>1:
    verify(json.loads(Path(sys.argv[1]).read_text('utf8')))
    sys.exit()
print('SYNTHETIC ONLY',platform.platform())
from cross import vertices
ds=json.loads((root/'cross.json').read_text('utf8'))
l=json.loads((root/'CROSS_SAMPLE.json').read_text('utf8'))
verify(l)
def deny(fn):
    try:fn()
    except ValueError:return
    raise AssertionError('unexpected acceptance')
a=run(ds[0],[])
assert a['total']=='54, 56' and a['write']=='24, 26' and a['tests'][0]['net']=='30'
assert a['tests'][0]['branches']==[['≤','54, 56',['后期复核'],'0'],['≥','54, 56',['前期复核'],'0']]
assert l[3]['result']['left']=='3' and l[3]['result']['vertices']==a['vertices']
assert len(run(ds[1],[])['repairs'])==3 and run(ds[2],[])['total']=='40, 48'
deny(lambda:run(ds[0],[['首期阈值','≥'],['首期阈值','撤回'],['首期阈值','≤']]))
deny(lambda:run(dict(ds[0],预算='1'),[['首期阈值','≤']]))
deny(lambda:run(dict(ds[0],期间=ds[0]['期间'].replace('90|15','89|15')),[]))
l[2]['parent']=1
deny(lambda:verify(l))
# Independent exhaustive integer worlds for interval-sum matrices.
rng=random.Random(692)
for n in [2,3,4]:
    for _ in range(30):
        bands=[(tuple(F(i==j) for j in range(n)),F(0),F(4)) for i in range(n)]
        for j in range(3):
            low=rng.randrange(n);high=rng.randrange(low,n)
            b=rng.randrange(10)
            bands.append((tuple(F(low<=k<=high) for k in range(n)),F(b),F(b+rng.randrange(5))))
        pts=vertices(bands)
        grid=[x for x in itertools.product(range(5),repeat=n) if all(l<=sum(int(t)*v for t,v in zip(a,x))<=h for a,l,h in bands[n:])]
        assert bool(pts)==bool(grid)
        for j in range(4):
            z=[rng.randint(-3,3) for i in range(n)]
            def f(p):return sum(u*v for u,v in zip(z,p))
            if pts:assert max(map(f,pts))==max(map(f,grid))
v=vertices([((F(2),F(1)),F(1),F(1)),((F(1),F(-1)),F(0),F(0))])
assert v==((F(1,3),F(1,3)),)
print('90 GRID CASES / FRACTION / BRANCH / NO REFUND / CONFLICT / TAMPER OK')
