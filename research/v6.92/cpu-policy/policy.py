from cross import vertices,dot,fmt,num,F,lru_cache,product,require,rows,digest
from lab import number
def run(d,events):
    require(type(d)==dict and set(d)==set('标题 说明 期间 约束 解释 方案 补证 预算 误报 失败'.split()) and all(type(x)==str and 0<len(x.strip())<=1300 for x in d.values()),'请检查八项输入')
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
    require(1<=sum(map(len,groups.values()))<=6 and 1<=len(mechanisms)<=6 and 2<=len(actions)<=5,'约束1–6，解释1–6，方案2–5')
    probes={};roots={};raw=rows(d['补证'],5)
    require(1<=len(raw)<=8,'补证1–8行')
    for key,r,v,t,c in raw:
        a=vec(v);t=num(t);c=num(c)
        require(any(a) and c>=0 and r not in groups and roots.setdefault(r,(a,t))==(a,t),'同根必须同问题，且不得与起始证据组重名')
        probes[key]=(r,c)
    require(len(roots)<=4,'最多四个待查根')
    ids=tuple(roots)
    cheap={r:min(((c,k) for k,(g,c) in probes.items() if r==g),key=lambda pair:pair[0]) for r in roots}
    e=number(d['误报'],2);fail=number(d['失败'],2)
    b=num(d['预算']);initial=b
    require(b>=0 and type(events)==list and len(events)<=16,'预算或事件数错误')
    bands=base+[m for g in groups.values() for m in g]
    orig=vertices(bands)
    require(orig,'起始条件冲突，请先在跨期单步版核对来源')
    cells={}
    for signs in product('≤≥',repeat=len(ids)):
        extra=[]
        for r,x in zip(ids,signs):
            a,t=roots[r];z=[dot(a,p) for p in orig]
            lo,hi=min(z),max(z)
            if x=='≤':hi=min(t,hi)
            else:lo=max(t,lo)
            if lo>hi:break
            if not all(lo<=y<=hi for y in z):extra.append((a,lo,hi))
        else:
            pts=vertices(bands+extra) if extra else orig
            if not pts:continue
            claims=set()
            for k,(a,l,h) in mechanisms.items():
                values=[dot(a,p) for p in pts]
                if min(values)<=h and max(values)>=l:claims.add(k)
            cells[signs]=(pts,claims)
    @lru_cache(None)
    def assess(pool):
        pts=sorted({p for s,m in pool for p in cells[s][0]})
        claims=[k for k in mechanisms if any(k in cells[s][1] for s,m in pool)]
        certain=[]
        if len(claims)==1:
            a,l,h=mechanisms[claims[0]]
            if all(l<=dot(a,p)<=h for p in pts):certain=claims
        losses={p:{k:dot(a,p)+c for k,(a,c) in actions.items()} for p in pts}
        table=[];reg={}
        for k in actions:
            gap,z,j=max((y[k]-y[j],z,j) for z,y in losses.items() for j in actions if j!=k)
            reg[k]=max(F(0),gap)
            table.append([k,str(reg[k]),fmt(z) if gap>0 else '—',j if gap>0 else '—',str(-gap)])
        return dict(common=[k for k,v in reg.items() if not v],claims=claims,certain=certain,table=table,worst=min(reg.values()),points=pts)
    def update(pool,r,x):
        j=ids.index(r)
        return tuple((s,m-int(x!=s[j])) for s,m in pool if m or x==s[j])
    def rebuild():
        pool=tuple((s,e) for s in cells)
        for r,x in seen.items():
            if r not in off:pool=update(pool,r,x)
        return pool
    seen={};off=set();used=set();ledger=[];pool=rebuild()
    for pair in events:
        require(type(pair)==list and len(pair)==2 and all(type(v)==str for v in pair),'事件格式错误')
        key,x=pair
        if x in ('撤回','恢复'):
            require(key in seen and x==('恢复' if key in off else '撤回'),'重复操作或根不可用')
            if x=='撤回':off.add(key)
            else:off.remove(key)
            r=key;c=F(0)
        else:
            require(key in probes and x in ('≤','≥','失败') and pool,'无效回答或冲突未处理')
            r,c=probes[key]
            require(r not in used and b>=c,'同一根已用尽或预算不足')
            b-=c;used.add(r)
            if x=='失败':
                require(fail>0,'失败超出声明');fail-=1
            else:seen[r]=x
        pool=rebuild()
        ledger.append([key,r,x,str(c),str(b)])
    out=dict(ledger=ledger,left=str(b),paid=str(initial-b),fail=fail,off=sorted(off),seen=seen,change=[],common=[],choices=[],plans=[],claims=[],certain=[],table=[],intervals=[],worlds=[])
    for r in seen:
        off.symmetric_difference_update({r});q=rebuild()
        out['change'].append([r,'恢复' if r not in off else '撤回',assess(q)['common'] if q else ['冲突'],assess(q)['claims'] if q else []])
        off.symmetric_difference_update({r})
    if not pool:return out
    now=assess(pool)
    out.update({k:now[k] for k in ['common','claims','certain','table']})
    out['worst']=str(now['worst'])
    out['rootOrder']=ids
    for s,m in pool:
        out['worlds'].append([' '.join(s),e-m,sorted(cells[s][1]),[fmt(p) for p in cells[s][0]]])
    for i in range(n+1):
        spans=[]
        for s,m in pool:
            values=[p[i] if i<n else sum(p) for p in cells[s][0]]
            spans.append((min(values),max(values)))
        parts=[]
        for l,h in sorted(spans):
            if parts and l<=parts[-1][1]:parts[-1][1]=max(h,parts[-1][1])
            else:parts.append([l,h])
        z=totals[i] if i<n else sum(totals)
        out['intervals'].append([periods[i][0] if i<n else '合计',str(z),' ∪ '.join('['+fmt(v)+']' for v in parts),' ∪ '.join('['+fmt([z-h,z-l])+']' for l,h in reversed(parts))])
    available=tuple(r for r in ids if r not in used)
    def branch(s,r,f):
        for x in '≤≥':
            t=update(s,r,x)
            if t:yield x,t,f
        if f:yield '失败',s,f-1
    @lru_cache(None)
    def solve(s,a,f,budget,goal):
        y=assess(s)
        if goal=='损失':
            best=(y['worst'],None,[])
        else:best=(None,None,[])
        if (goal=='解释' and y['certain']) or (goal!='解释' and y['common']):return F(0),None,[]
        for r in a:
            c,k=cheap[r]
            if goal=='损失' and c>budget:continue
            paths=[];values=[]
            for x,t,left in branch(s,r,f):
                v,nextk,_=solve(t,tuple(j for j in a if j!=r),left,budget-c if goal=='损失' else F(0),goal)
                if v is None:break
                values.append(v)
                paths.append([x,assess(t)['common'],assess(t)['claims'],str(v),nextk or '停止'])
            else:
                cost=c+max(values)
                if best[0] is None or cost<best[0]:best=cost,k,paths
        return best
    for g in ('损失','行动','解释'):
        v,k,paths=solve(pool,available,fail,b if g=='损失' else F(0),g)
        out['plans'].append(dict(goal=g,value=str(v) if v is not None else None,first=k,paths=paths,covered=v is not None and v<=b if g!='损失' else True))
    out['gain']=str(now['worst']-F(out['plans'][0]['value']))
    for k,(r,c) in probes.items():
        if r in available:
            a,t=roots[r]
            out['choices'].append([k,r,fmt(a),str(t),str(c),b>=c])
    return out
def snapshot(data,events,parent,prev):
    require(type(parent)==int and -1<=parent<30 and type(prev)==str and len(prev)<=64,'版本错误')
    v=dict(data=data,events=events,parent=parent,previous=prev,result=run(data,events))
    v['sha256']=digest(v)
    return v
