import sys,json,itertools,platform
from pathlib import Path
root=Path(__file__).resolve().parent
sys.path.insert(0,str(root))
from lab import live,record
base=json.loads((root/'sample.json').read_text('utf8'))
def case(events,e=0,f=1,b=9):
    return dict(base,轨迹=json.dumps(events,ensure_ascii=False,separators=(',',':')),误报=str(e),失败上限=str(f),预算=str(b))
events=[[0,'失败'],[1,'1'],[3,'0'],[3,'撤回']]
chain=[]
for i in range(5):
    chain.append(record(case(events[:i]),chain[-1]['hash'] if i else ''))
    s=chain[-1]['result']
    assert s['会话']['余额']==[9,7,4,2,2][i]
    assert len(s['保留'])==[3,3,2,1,2][i]
    print(i,s['保留'],s['共同最优'],s['会话']['余额'])
assert chain[0]['result']['动态']['辨识']['费用'] is None
assert chain[0]['result']['动态']['行动']['费用']==5
assert live(case([[0,'0'],[1,'1']]))['保留']==[]
assert live(case([[0,'0'],[1,'1'],[0,'撤回']]))['保留']==['H2','H3']
for seq in ([[0,'失败'],[0,'0']],[[0,'失败'],[1,'失败']],[[0,'撤回']],[[0,'0'],[0,'撤回'],[0,'1']]):
    try:live(case(seq))
    except ValueError:pass
    else:raise AssertionError(seq)
# Independent budget feasibility via explicit worlds, error locations and failed roots.
count=0
for e,f in itertools.product(range(3),repeat=2):
    worlds=set()
    for i,s in enumerate(['0000','1110','1111']):
        for values in itertools.product('01x',repeat=4):
            if values.count('x')<=f and sum(v!='x' and v!=y for v,y in zip(values,s))<=e:worlds.add((i,values))
    actual=live(case([],e,f))['动态']
    for g in actual:
        def possible(w,ids,b):
            pool={i for i,_ in w}
            if len(pool)<=1 or (g=='行动' and 0 not in pool):return True
            for j in ids:
                c=[2,3,4,2][j]
                if b>=c and all(possible([(i,s) for i,s in w if s[j]==v],ids-{j},b-c) for v in '01x'):return True
            return False
        threshold=next((b for b in range(12) if possible(worlds,set(range(4)),b)),None)
        assert threshold==actual[g]['费用']
        count+=1
print(platform.system(),'ADAPTIVE MATCH',count,'CONFLICT UNDO NO_REFUND OK')
if '--example' in sys.argv:print(json.dumps(chain,ensure_ascii=False))
