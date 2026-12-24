"""Closed rational bands in the cash-flow coordinates after eliminating write-offs."""
from fractions import Fraction as F
from functools import lru_cache
from itertools import combinations,product
from economy import num
from lab import require,rows
from frontier import digest

def dot(a,x):return sum(i*j for i,j in zip(a,x))
def fmt(x):return ', '.join(map(str,x))
@lru_cache(2048)
def inverse(a):
    n=len(a)
    m=[list(row)+[F(j==i) for j in range(n)] for i,row in enumerate(a)]
    for i in range(n):
        j=next((j for j in range(i,n) if m[j][i]),None)
        if j is None:return None
        m[i],m[j]=m[j],m[i];p=m[i][i];m[i]=[v/p for v in m[i]]
        for j in range(n):
            if j!=i and m[j][i]:
                m[j]=[v-m[j][i]*u for v,u in zip(m[j],m[i])]
    return tuple(tuple(r[n:]) for r in m)
@lru_cache(4096)
def intersections(basis):
    inv=inverse(tuple(b[0] for b in basis))
    if not inv:return ()
    return tuple(tuple(dot(r,y) for r in inv) for y in product(*(sorted(set(b[1:])) for b in basis)))
def vertices(bands):
    bounds={}
    for a,l,h in bands:
        q=next(t for t in a if t)
        k=tuple(t/q for t in a);l,h=sorted((l/q,h/q))
        if k in bounds:
            low,high=bounds[k];l=max(l,low);h=min(h,high)
        if l>h:return ()
        bounds[k]=(l,h)
    limits=[(k,*v) for k,v in bounds.items()]
    return tuple(sorted({x for basis in combinations(limits,len(limits[0][0])) for x in intersections(basis) if all(l<=dot(a,x)<=h for a,l,h in limits)}))
def run(d,events):
    require(type(d)==dict and set(d)==set('标题 说明 期间 约束 解释 方案 补证 预算'.split()) and all(type(x)==str and 0<len(x.strip())<=1300 for x in d.values()),'请检查八项输入')
    periods=rows(d['期间'],4);n=len(periods)
    require(2<=n<=4,'支持2至4期')
    totals=[];base=[];prev=None
    for i,(k,s,t,u) in enumerate(periods):
        a,b,c=map(num,(s,t,u))
        require(min(a,b,c,a+b-c)>=0 and (prev is None or a==prev),'金额为负或期初与上期期末不一致 '+k)
        prev=c;totals.append(a+b-c)
        base.append((tuple(F(i==j) for j in range(n)),F(0),totals[-1]))
    def vec(s):
        v=tuple(num(z) for z in s.split(','))
        require(len(v)==n,'系数数量应等于期数')
        return v
    def band(v,l,h):
        a=vec(v);l=num(l);h=num(h)
        require(any(a) and l<=h,'约束或解释区间错误')
        return a,l,h
    groups={}
    for key,g,v,l,h in rows(d['约束'],5):groups.setdefault(g,[]).append(band(v,l,h))
    mechanisms={k:band(v,l,h) for k,v,l,h in rows(d['解释'],4)}
    actions={k:(vec(v),num(c)) for k,v,c in rows(d['方案'],3)}
    probes={k:(vec(v),num(t),num(c)) for k,v,t,c in rows(d['补证'],4)}
    require(1<=sum(map(len,groups.values()))<=6 and 1<=len(mechanisms)<=6 and 2<=len(actions)<=5 and 1<=len(probes)<=4,'约束1–6，解释1–6，方案2–5，补证1–4')
    require(not groups.keys()&probes.keys() and all(any(v) and c>=0 for v,t,c in probes.values()),'补证需独立命名、系数非零、费用非负')
    budget=num(d['预算']);require(budget>=0 and type(events)==list and len(events)<=20,'预算或事件数量异常')
    paid=F(0);off=set();used={};ledger=[]
    def active():return base+[row for g in groups if g not in off for row in groups[g]]
    def limits(a,p):
        z=[dot(a,x) for x in p];return min(z),max(z)
    def split(a,t,op,p):
        l,h=limits(a,p)
        return (a,l,min(h,t)) if op=='≤' else (a,max(l,t),h)
    for e in events:
        require(type(e)==list and len(e)==2 and all(type(y)==str for y in e),'无效事件')
        g,op=e
        if op in ('撤回','恢复'):
            require(g in groups and op==('恢复' if g in off else '撤回'),'无效切换')
            if op=='恢复':off.remove(g)
            else:off.add(g)
        else:
            require(g in probes and g not in used and op in ('≤','≥'),'补证无效或重复')
            a,t,c=probes[g];p=vertices(active())
            require(p and paid+c<=budget,'冲突或余额不足')
            # Retain only the new halfspace, never the old evidence-derived bounds.
            lo=sum(min(F(0),v*z) for v,z in zip(a,totals));hi=sum(max(F(0),v*z) for v,z in zip(a,totals))
            l,h=limits(a,p)
            require(l<=t if op=='≤' else h>=t,'该结果不在当前可行域')
            groups[g]=[(a,lo,t) if op=='≤' else (a,t,hi)]
            used[g]=op;paid+=c
        ledger.append([g,op,str(paid),str(budget-paid)])
    def decide(p):
        if not p:return [],None,[]
        losses={x:{k:dot(a,x)+c for k,(a,c) in actions.items()} for x in p}
        table=[];vals={}
        for k in actions:
            gap,x,j=max((m[k]-m[j],x,j) for x,m in losses.items() for j in actions if j!=k)
            vals[k]=max(F(0),gap)
            table.append([k,str(vals[k]),fmt(x) if gap>0 else '—',j if gap>0 else '—',str(-gap)])
        return [k for k,v in vals.items() if v==0],min(vals.values()),table
    def summary(p):
        if not p:return ['冲突','—',[]]
        return ['可行',fmt(limits((1,)*n,p)),decide(p)[0]]
    b=active();p=vertices(b);common,w,table=decide(p)
    result=dict(ledger=ledger,off=sorted(off),paid=str(paid),left=str(budget-paid),common=common,table=table,change=[],vertices=[fmt(x) for x in p],periods=[],tests=[],claims=[],pairs=[],repairs=[])
    for g in groups:
        alt=base+[r for k in groups if (k not in off)!=(k==g) for r in groups[k]]
        result['change'].append([g,'恢复' if g in off else '撤回',*summary(vertices(alt))])
    if not p:
        for size in range(1,len(groups)+1):
            for subset in combinations([g for g in groups if g not in off],size):
                if vertices(base+[r for k in groups if k not in off and k not in subset for r in groups[k]]):result['repairs'].append(list(subset))
            if result['repairs']:break
        return result
    total=limits((1,)*n,p)
    result.update(total=fmt(total),write=fmt([sum(totals)-total[1],sum(totals)-total[0]]),worst=str(w))
    for i,row in enumerate(periods):
        l,h=limits(base[i][0],p);z=totals[i]
        result['periods'].append(row+[str(z),fmt([l,h]),fmt([z-h,z-l])])
    pools={}
    for k,m in mechanisms.items():
        z=vertices(b+[m]);pools[k]=z
        result['claims'].append([k,'排除' if not z else '全域成立' if all(m[1]<=dot(m[0],x)<=m[2] for x in p) else '部分相容',fmt(z[0]) if z else '—'])
    for k,(a,t,c) in probes.items():
        if k in used:continue
        branches=[];worst=F(0)
        for op in ['≤','≥']:
            m=split(a,t,op,p)
            if m[1]>m[2]:continue
            q=vertices(b+[m]);opts,reg,_=decide(q);worst=max(worst,reg)
            branches.append([op,fmt(limits((1,)*n,q)),opts,str(reg)])
        result['tests'].append(dict(key=k,threshold=str(t),cost=str(c),afford=paid+c<=budget,branches=branches,gain=str(w-worst),net=str(w-worst-c)))
    result['tests'].sort(key=lambda z:(not z['afford'],-F(z['net']),z['key']))
    for i,j in combinations([k for k in pools if pools[k]],2):
        disc=[]
        for k,(a,t,c) in probes.items():
            if k in used:continue
            (l,h),(u,v)=limits(a,pools[i]),limits(a,pools[j])
            if h<t<u or v<t<l:disc.append(k)
        result['pairs'].append([i,j,'有重叠' if vertices(b+[mechanisms[i],mechanisms[j]]) else '互斥',disc])
    return result
def snapshot(data,events,parent,prev):
    require(type(parent)==int and -1<=parent<30 and type(prev)==str and len(prev)<=64,'版本错误')
    v=dict(data=data,events=events,parent=parent,previous=prev,result=run(data,events))
    v['sha256']=digest(v)
    return v
