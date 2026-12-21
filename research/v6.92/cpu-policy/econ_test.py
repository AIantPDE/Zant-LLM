import sys,json,platform,random,itertools
from fractions import Fraction as F
from pathlib import Path
root=Path(__file__).resolve().parent
sys.path.insert(0,str(root))
from economy import run,clip,snapshot,digest,require
def verify(l):
    require(type(l)==list and 1<=len(l)<=30,'无效版本数')
    for i,v in enumerate(l):
        j=v['parent'];d=v['data'];e=v['events']
        require(type(j)==int and -1<=j<i,'父快照无效')
        if j==-1:require(e==[],'独立起点含事件')
        else:require(d==l[j]['data'] and e[:-1]==l[j]['events'] and len(e)==len(l[j]['events'])+1,'分支不符')
        require(digest(v)==digest(snapshot(d,e,j,l[j]['sha256'] if j>=0 else '')),'复算不符 '+str(i+1))
    print('ECON REPLAY MATCH',len(l))
if len(sys.argv)>1:
    verify(json.loads(Path(sys.argv[1]).read_text('utf8')))
    sys.exit()
print('SYNTHETIC ONLY',platform.platform())
l=json.loads((root/'ECON_SAMPLE.json').read_text('utf8'));verify(l)
l[0]['result']['bounds']=[]
try:verify(l)
except ValueError:pass
else:raise AssertionError
ds=json.loads((root/'economic.json').read_text('utf8'))
a,b,c=[run(d,[]) for d in ds]
assert a['bounds']==['37/2, 22','8, 23/2'] and a['common']==['查流水']
assert not run(ds[0],[['银行','撤回']])['common']
assert b['robust']==['并查'] and not b['common']
assert len(c['repairs'])==3 and len(c['conflicts'])==1
assert run(ds[2],[['银行','撤回']])['bounds']==['15, 17','13, 15']
rng=random.Random(692)
box=[(F(x),F(y)) for x,y in [(0,0),(10,0),(10,10),(0,10)]]
for _ in range(300):
    bands=[(rng.randint(-3,3),rng.randint(-3,3),rng.randint(-10,30)) for i in range(6)]
    lines=bands+[(1,0,10),(-1,0,0),(0,1,10),(0,-1,0)]
    vertices=set()
    for (a,b,c),(u,v,w) in itertools.combinations(lines,2):
        det=a*v-b*u
        if not det:continue
        x,y=F(c*v-b*w,det),F(a*w-c*u,det)
        if all(i*x+j*y<=k for i,j,k in lines):vertices.add((x,y))
    assert set(clip(box,bands))==vertices
print('VERTEX ENUMERATION MATCH 300 / BOUNDS / REGRET / CONFLICT / TAMPER OK')
