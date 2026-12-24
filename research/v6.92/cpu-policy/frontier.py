"""Finite-pool, CPU-only research. No access to project or model assets."""
import json, hashlib, itertools
from functools import lru_cache
from lab import rows,number,require

def digest(v):
    return hashlib.sha256(json.dumps(v,ensure_ascii=False,sort_keys=True,separators=(',',':')).encode()).hexdigest()
def split(x,sep=','):
    v=[s.strip() for s in x.split(sep)]
    require(all(v) and max(map(len,v))<=32,'空项或名称过长')
    return v

def run(d,events):
    require(type(d)==dict and set(d)==set('标题 前提 方案 变量 候选 来源 容错 失败 预算'.split()) and all(type(x)==str and 0<len(x.strip())<=1200 for x in d.values()),'请完整填写九项输入')
    require(type(events)==list and len(events)<=10,'事件超限')
    actions=split(d['方案'],'|')
    require(2<=len(actions)<=6 and len(set(actions))==len(actions),'需要2–6个不同方案')
    variables={k:split(v) for k,v in rows(d['变量'],2)}
    require(1<=len(variables)<=5 and all(2<=len(v)==len(set(v))<=3 and not set(v)&{'?','失败','撤回'} for v in variables.values()),'变量1–5项，各含2–3种不同值，禁用 ?、失败、撤回')
    H=rows(d['候选'],4);S=rows(d['来源'],6)
    require(2<=len(H)<=12 and 1<=len(S)<=10,'候选2–12行，来源1–10行')
    pred={};loss={};names={}
    for k,n,v,a in H:
        p=split(v);scores=[number(s) for s in split(a)]
        require(len(p)==len(variables) and all(x in dom for x,dom in zip(p,variables.values())) and len(scores)==len(actions),'预测值或损失列有误 '+k)
        pred[k]=dict(zip(variables,p));loss[k]=scores;names[k]=n
    roots={};obs={};sites={}
    for key,r,v,c,w,x in S:
        require(v in variables and (x=='?' or x in variables[v]),'来源变量或回答不合法 '+key)
        weight=number(w,9)
        require(weight and roots.setdefault(r,(v,weight))==(v,weight),'同一根需同变量同权重，权重1–9')
        if x!='?':require(obs.setdefault(r,x)==x,'同根副本冲突，整批拒绝 '+r)
        sites[key]=(r,number(c))
    require(len(roots)<=5,'最多5个不同来源根')
    tolerance=number(d['容错'],9);f=number(d['失败'],2);b=number(d['预算'])
    start=b;used=set(obs);ledger=[];timeline=[]
    opt={k:{a for a,l in zip(actions,y) if l==min(y)} for k,y in loss.items()}
    def states(o,t):
        return tuple((k,t-sum(roots[r][1] for r,x in o.items() if pred[k][roots[r][0]]!=x)) for k in pred)
    def common(pool):
        return [a for a in actions if all(a in opt[k] for k in pool)] if pool else []
    def summary(o,t):
        pool=[k for k,m in states(o,t) if m>=0]
        return [pool,common(pool)]
    timeline.append(['起点',*summary(obs,tolerance),b])
    for event in events:
        require(type(event)==list and len(event)==2 and all(type(v)==str for v in event),'事件格式错误')
        key,x=event
        if x=='撤回':
            require(key in obs,'仅可撤回有效根')
            r=key;c=0;del obs[r]
        else:
            require(key in sites,'未知来源')
            r,c=sites[key]
            require(summary(obs,tolerance)[0] and r not in used and c<=b,'无相容候选、已用根或预算不足')
            if x=='失败':
                require(f>0,'失败次数超出声明');f-=1
            else:
                require(x in variables[roots[r][0]],'回答不在声明值域')
                obs[r]=x
            b-=c;used.add(r)
        ledger.append([key,r,x,c,b]);timeline.append([key+' → '+x,*summary(obs,tolerance),b])
    pool,com=summary(obs,tolerance)
    state=tuple((k,m) for k,m in states(obs,tolerance) if m>=0)
    ids=tuple(r for r in roots if r not in used)
    cheap={r:min((c,k) for k,(root,c) in sites.items() if root==r) for r in ids}
    def solve(action):
        @lru_cache(None)
        def visit(s,available,left):
            if (common([k for k,_ in s]) if action else len(s)==1):return (0,None,[])
            best=None
            for r in available:
                v,w=roots[r];fee,site=cheap[r];branches=[]
                for x in variables[v]+(['失败'] if left else []):
                    nxt=tuple((k,m-(w if x!='失败' and pred[k][v]!=x else 0)) for k,m in s)
                    nxt=tuple((k,m) for k,m in nxt if m>=0)
                    if not nxt:continue
                    cost,q,_=visit(nxt,tuple(t for t in available if t!=r),left-int(x=='失败'))
                    if cost is None:break
                    keys=[k for k,_ in nxt]
                    branches.append([x,keys,common(keys),cost,q or '已达标'])
                else:
                    total=fee+max(z[3] for z in branches)
                    if best is None or total<best[0]:best=(total,site,branches)
            return best or (None,None,[])
        return visit(state,ids,f) if state else (None,None,[])
    plans=[]
    for goal in (True,False):
        cost,q,br=solve(goal)
        plans.append(dict(cost=cost,first=q,branches=br,covered=cost is not None and cost<=b))
    # Enumerate every joint deletion and substituted answer on observed roots.
    cuts={}
    for n in range(1,len(obs)+1):
        for subset in itertools.combinations(obs,n):
            for vals in itertools.product(*[['撤回']+[x for x in variables[roots[r][0]] if x!=obs[r]] for r in subset]):
                other=obs.copy()
                for r,x in zip(subset,vals):
                    if x=='撤回':del other[r]
                    else:other[r]=x
                p,a=summary(other,tolerance)
                if not pool and p:tag='恢复相容'
                elif pool and not p:tag='造成冲突'
                elif com and a and not set(com)&set(a):tag='共同最优完全反转'
                elif com and not a:tag='共同最优消失'
                elif not com and a:tag='出现共同最优'
                elif com!=a:tag='共同最优部分变化'
                elif pool!=p:tag='仅候选变化'
                else:continue
                kind='纯撤回' if all(x=='撤回' for x in vals) else '纯改答' if '撤回' not in vals else '混合'
                group=cuts.setdefault(kind+' · '+tag,dict(size=n,count=0,examples=[]))
                if group['size']==n:
                    group['count']+=1
                    if len(group['examples'])<4:group['examples'].append([list(zip(subset,vals)),p,a])
    evidence=[[k,names[k],[r for r,x in obs.items() if pred[k][roots[r][0]]!=x],tolerance-m,k in pool,[a for a in actions if a in opt[k]]] for k,m in states(obs,tolerance)]
    scores=[]
    if pool:
        for j,a in enumerate(actions):
            regrets=[loss[k][j]-min(loss[k]) for k in pool]
            margins=[min(loss[k][:j]+loss[k][j+1:])-loss[k][j] for k in pool]
            scores.append([a,regrets,max(regrets),margins,min(margins)])
    return dict(pool=pool,common=com,plans=plans,cuts=cuts,evidence=evidence,scores=scores,obs=obs,ledger=ledger,timeline=timeline,
        tolerance=[[t,*summary(obs,t)] for t in range(10)],remaining=b,paid=start-b,fail=f,
        choices=[[key,r,roots[r][0],variables[roots[r][0]],c] for key,(r,c) in sites.items() if r in ids])
def record(d,events):
    res=run(d,events)
    return dict(data=d,events=events,result=res,sha256=digest([d,events,res]))

def snapshot(data,events,parent,prev):
    require(type(parent)==int and -1<=parent<30 and isinstance(prev,str) and len(prev)<=64,'版本参数错误')
    v=dict(data=data,events=events,parent=parent,previous=prev,result=run(data,events))
    v['sha256']=digest(v)
    return v
def verify(l):
    require(type(l)==list and 1<=len(l)<=30,'历史长度错误')
    checked=[]
    for x in l:
        j=x['parent'];e=x['events'];d=x['data']
        require(type(j)==int and -1<=j<len(checked),'父版本错误')
        if j==-1:require(e==[],'起点含事件')
        else:require(d==checked[j]['data'] and e[:-1]==checked[j]['events'] and len(e)==len(checked[j]['events'])+1,'事件链错误')
        y=snapshot(d,e,j,'' if j==-1 else checked[j]['sha256'])
        require(digest(x)==digest(y),'复算不符 '+str(len(checked)+1))
        checked.append(y)
    return len(checked)
