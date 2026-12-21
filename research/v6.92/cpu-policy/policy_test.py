import sys,json,platform,random,itertools
from fractions import Fraction as F
from pathlib import Path
root=Path(__file__).resolve().parent
sys.path.insert(0,str(root))
from policy import run,snapshot,digest,require
def verify(l):
    require(type(l)==list and 1<=len(l)<=30,'无效版本数')
    for i,v in enumerate(l):
        j=v['parent'];d=v['data'];e=v['events']
        require(type(j)==int and -1<=j<i,'父快照无效')
        if j==-1:require(e==[],'独立起点含事件')
        else:require(d==l[j]['data'] and e[:-1]==l[j]['events'] and len(e)==len(l[j]['events'])+1,'分支不符')
        require(digest(v)==digest(snapshot(d,e,j,l[j]['sha256'] if j>=0 else '')),'复算不符 '+str(i+1))
    print('POLICY REPLAY MATCH',len(l))
if len(sys.argv)>1:
    verify(json.loads(Path(sys.argv[1]).read_text('utf8')))
    sys.exit()
print('SYNTHETIC ONLY',platform.platform())
from functools import lru_cache
ds=json.loads((root/'policy.json').read_text('utf8'))
l=json.loads((root/'POLICY_SAMPLE.json').read_text('utf8'))
verify(l)
def deny(fn):
    try:fn()
    except ValueError:return
    raise AssertionError('expected rejection')
assert l[4]['result']['common']==['后期复核'] and not l[5]['result']['common']
assert l[4]['result']['left']==l[5]['result']['left']=='0'
assert run(ds[4],[])['certain']==['前期集中']
assert run(ds[2],[])['plans'][1]['value']=='2'
assert run(ds[3],[])['plans'][1]['value'] is None
deny(lambda:run(ds[0],[['首期登记','≤'],['登记抄件','≥']]))
deny(lambda:run(ds[0],[['流水摘录','失败'],['独立复核','失败']]))
deny(lambda:run(ds[1],l[4]['events']))
l[4]['result']['left']='1';deny(lambda:verify(l))
# Both extreme periods attain regret 32. At the shared threshold every action ties.
# Independent oracle enumerates full report vectors BEFORE choosing a test.
fees=[2,3,3,4];count=0
for e,f in itertools.product(range(2),range(2)):
    worlds=tuple((truth,rep) for truth in (0,1) for rep in itertools.product(range(3),repeat=4)
        if rep.count(2)<=f and rep.count(1-truth)<=e)
    @lru_cache(None)
    def oracle(ws,ids,b):
        if len({x for x,_ in ws})<2:return 0
        best=32
        for j in ids:
            if fees[j]>b:continue
            worst=max(oracle(tuple((x,r) for x,r in ws if r[j]==v),tuple(i for i in ids if i!=j),b-fees[j]) for v in range(3))
            best=min(best,fees[j]+worst)
        return best
    for b in [0,2,3,5,7,8,9,11,12]:
        r=run(dict(ds[0],误报=str(e),失败=str(f),预算=str(b)),[])
        expected=oracle(worlds,tuple(range(4)),b)
        assert expected==int(r['plans'][0]['value']),(e,f,b,expected)
        assert r['plans'][1]['covered']==(expected<32)
        count+=1
print('ORACLE MATCH',count,'/ SHARED ROOT / FAILURE / NO REFUND / BUDGET / TAMPER OK')
