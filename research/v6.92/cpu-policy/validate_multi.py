import sys,platform,json,itertools,copy
from pathlib import Path
root=Path(__file__).resolve().parent
sys.path.insert(0,str(root))
from frontier import snapshot,verify,run
if len(sys.argv)>1:
    print('REPLAY MATCH',verify(json.loads(Path(sys.argv[1]).read_text('utf8'))))
    sys.exit()
ds=json.loads((root/'scenarios.json').read_text('utf8'))
print('CPU SYNTHETIC',platform.platform())
def reject(fn):
    try:fn()
    except ValueError:return
    raise AssertionError('unexpected acceptance')
l=json.loads((root/'MULTI_EXAMPLE.json').read_text('utf8'))
assert verify(l)==5
assert l[-1]['result']['pool']==['H2','H3'] and l[-1]['result']['remaining']==3
for k in ['result','events','sha256','parent']:
    bad=copy.deepcopy(l);bad[-1][k]=0 if k=='parent' else []
    reject(lambda:verify(bad))
print('REPLAY 5 / TAMPER 4 OK')
# Independent adversarial worlds, with complete outcomes fixed before each policy.
costs=[2,3,1,4];weights=[2,2,2,1]
domains=['早晚夜','早晚夜','否是','早晚夜']
ideals=['早早否早','晚晚否晚','晚晚是晚','夜夜是夜']
best=[{0},{1},{1,2},{2}]
count=0
for err,fail in itertools.product(range(4),range(3)):
    d=dict(ds[0],容错=str(err),失败=str(fail))
    res=run(d,[])
    worlds=[(h,w) for h,p in enumerate(ideals) for w in itertools.product(*(s+'失' for s in domains)) if w.count('失')<=fail and sum(weights[i] for i in range(4) if w[i]!='失' and w[i]!=p[i])<=err]
    for g in range(2):
        def possible(ws,ids,b):
            pool={h for h,_ in ws}
            if len(pool)<=1 or (not g and set.intersection(*(best[h] for h in pool))):return True
            for j in ids:
                if costs[j]<=b and all(possible([(h,w) for h,w in ws if w[j]==x],ids-{j},b-costs[j]) for x in domains[j]+'失'):return True
            return False
        minimum=next((b for b in range(11) if possible(worlds,set(range(4)),b)),None)
        assert minimum==res['plans'][g]['cost'],(err,fail,g,minimum)
        count+=1
print('MULTIVALUE THRESHOLDS MATCH',count)
r=run(ds[1],[])
assert r['cuts']['纯改答 · 共同最优完全反转']['size']==2
assert r['cuts']['纯撤回 · 共同最优消失']['size']==1
assert not run(ds[2],[])['pool']
assert run(ds[2],[['工厂','撤回']])['pool']==['H1']
reject(lambda:run(ds[0],[['到货登记','晚'],['登记镜像','晚']]))
reject(lambda:run(ds[0],[['到货登记','晚'],['仓库','撤回'],['到货登记','晚']]))
reject(lambda:run(dict(ds[0],预算='1'),[['到货登记','晚']]))
reject(lambda:run(ds[0],[['到货登记','失败'],['发车记录','失败']]))
reject(lambda:run(dict(ds[1],来源=ds[1]['来源'].replace('1|1|中','1|1|高')),[]))
print('REVERSAL / CONFLICT / ROOT / NO REFUND / BUDGET OK')
