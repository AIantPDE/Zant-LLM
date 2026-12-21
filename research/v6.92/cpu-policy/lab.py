import itertools,json,hashlib,re
def require(ok,msg):
    if not ok:raise ValueError(msg)
def number(x,maxi=9999):
    require(re.fullmatch('[0-9]{1,4}',x) and int(x)<=maxi,'整数超范围 '+x)
    return int(x)
def rows(text,n):
    out=[]
    for line in text.splitlines():
        if not line.strip():continue
        a=[v.strip() for v in line.split('|')]
        require(len(a)==n and all(a) and a[0] not in [r[0] for r in out],'列数、空值或重复编号错误 '+line)
        out.append(a)
    return out
def calc(d):
    require(set(d)==set('标题 前提 观察 选项 候选 来源 误报 预算'.split()) and all(type(v)==str and 0<len(v.strip())<=2000 for v in d.values()),'请完整填写全部栏目')
    a=[s.strip() for s in d['选项'].split('|')]
    require(2<=len(a)<=6 and all(a) and len(set(a))==len(a),'需要 2 至 6 个不同选项')
    p=rows(d['来源'],4);h=rows(d['候选'],4)
    require(1<=len(p)<=8 and 2<=len(h)<=12,'需要 1–8 条来源、2–12 个候选')
    b=number(d['预算']);e=number(d['误报'],2)
    costs=[];seen={}
    for k,r,c,x in p:
        require(x in ['0','1','?','撤'],'回答限 0、1、? 或撤')
        costs.append(number(c))
        if x in '01':
            require(seen.setdefault(r,x)==x,'同一根来源回答冲突，请先核对 '+r)
    scores={};bad={};bits={};labels={}
    for k,name,s,v in h:
        require(len(s)==len(p) and set(s)<=set('01'),'预测位须与来源行逐一对应 '+k)
        bits[k]=s;labels[k]=name
        scores[k]=[number(t.strip()) for t in v.split(',')]
        require(len(scores[k])==len(a),'损失数须等于选项数 '+k)
        pred={}
        for i,(_,r,_,_) in enumerate(p):
            require(pred.setdefault(r,s[i])==s[i],'同根副本预测不一致 '+k)
        bad[k]=sorted(r for r in seen if pred[r]!=seen[r])
    keep=[k for k in bits if len(bad[k])<=e]
    result={'保留':keep,'逐候选不符根':bad,'解释':labels,'状态':'无相容候选，暂停判断','共同最优':None}
    if not keep:return result
    opt={k:[t for t,v in zip(a,scores[k]) if v==min(scores[k])] for k in keep}
    common=[t for t in a if all(t in opt[k] for k in keep)]
    regret={t:{k:scores[k][i]-min(scores[k]) for k in keep} for i,t in enumerate(a)}
    worst={t:max(v.values()) for t,v in regret.items()}
    result.update(状态='池内唯一' if len(keep)==1 else '多个相容候选',逐候选最优=opt,共同最优=common,逐项遗憾=regret,最大遗憾=worst,最小最大遗憾选项=[t for t in a if worst[t]==min(worst.values())])
    # Uniform surcharge on one option, exact tie boundaries in each retained world.
    result['各选项仍最优的附加成本上限']={t:{k:min(scores[k][:i]+scores[k][i+1:])-scores[k][i] for k in keep} for i,t in enumerate(a)}
    pending=[i for i,(_,r,_,x) in enumerate(p) if x=='?' and r not in seen]
    plans={}
    for n in range(len(pending)+1):
        for ids in itertools.combinations(pending,n):
            if len({p[i][1] for i in ids})<n:continue
            price=sum(costs[i] for i in ids)
            groups={}
            for k in keep:
                for m in range(min(n,e-len(bad[k]))+1):
                    for flips in itertools.combinations(ids,m):
                        key=''.join(str(int(bits[k][i])^(i in flips)) for i in ids)
                        groups.setdefault(key,[]).append(k)
            for goal in ['辨清候选','确定共同最优']:
                if goal in plans and (price,n)>=(plans[goal]['费用'],len(plans[goal]['查验'])):continue
                if all(len(g)==1 if goal=='辨清候选' else any(all(t in opt[k] for k in g) for t in a) for g in groups.values()):
                    plans[goal]=dict(费用=price,预算足够=price<=b,查验=[p[i][0] for i in ids],分支={key or '当前':[g,[t for t in a if all(t in opt[k] for k in g)]] for key,g in groups.items()})
    for goal in ['辨清候选','确定共同最优']:result[goal]=plans.get(goal,'现有来源无法保证')
    return result
def analyze(d):
    out=calc(d)
    def brief(x):return {k:x.get(k) for k in ['状态','保留','共同最优','最大遗憾']}
    tests={}
    for e in range(3):tests['误报上限 '+str(e)]=brief(calc(dict(d,误报=str(e))))
    p=rows(d['来源'],4)
    for r in sorted({r for _,r,_,x in p if x in '01'}):
        tests['撤回根 '+r]=brief(calc(dict(d,来源='\n'.join('|'.join([k,t,c,'撤' if t==r else x]) for k,t,c,x in p))))
    out['条件对照']=tests
    return out
def record(d,prev=''):
    v=dict(input=d,result=live(d) if '轨迹' in d else analyze(d),previous=prev)
    v['hash']=hashlib.sha256(json.dumps(v,ensure_ascii=False,sort_keys=True,separators=(',',':')).encode()).hexdigest()
    return v

def live(data):
    from functools import lru_cache
    d=dict(data)
    events=json.loads(d.pop('轨迹'))
    limit=number(d.pop('失败上限'),2)
    require(type(events)==list and len(events)<=20,'最多20步')
    raw=rows(d['来源'],4)
    require(1<=len(raw)<=8,'来源数量错误')
    b=number(d['预算']);start=b
    failures=0;log=[];spent=set()
    for pair in events:
        require(type(pair)==list and len(pair)==2,'事件格式错误')
        i,x=pair
        require(type(i)==int and 0<=i<len(raw) and x in ['0','1','失败','撤回'],'事件无效')
        k,r,c,y=raw[i]
        if x=='撤回':
            require(y in ['0','1'],'只能撤回有效回答')
            for j,row in enumerate(raw):
                if row[1]==r:row[3]='撤'
            pay=0
        else:
            require(y=='?' and r not in spent and not any(v==r and w in ['0','1'] for _,v,_,w in raw),'来源已使用')
            pay=number(c)
            require(b>=pay,'预算不足')
            b-=pay;spent.add(r)
            if x=='失败':
                failures+=1
                require(failures<=limit,'超出本次声明的失败上限')
            for j,row in enumerate(raw):
                if row[1]==r:row[3]=x if i==j and x!='失败' else '撤'
        log.append([k,r,x,pay,b])
    d['预算']=str(b);d['来源']='\n'.join('|'.join(row) for row in raw)
    res=analyze(d)
    obs={r for _,r,_,x in raw if x in ['0','1']}
    choices=[i for i,(_,r,c,x) in enumerate(raw) if x=='?' and r not in obs]
    res['会话']=dict(账本=log,可问=choices,可撤=[i for i,row in enumerate(raw) if row[3] in ['0','1']],已付=start-b,余额=b,余失败=limit-failures,来源=raw)
    if not res['保留']:return res
    if len(choices)>6:
        res['动态限制']='超过六条待查来源，仅显示固定组合与手动取证'
        return res
    bits={k:s for k,_,s,_ in rows(d['候选'],4)}
    state=tuple((k,int(d['误报'])-len(res['逐候选不符根'][k])) for k in res['保留'])
    def solve(goal):
        @lru_cache(None)
        def visit(pool,ids,f):
            common=set.intersection(*(set(res['逐候选最优'][k]) for k,_ in pool))
            if (common if goal=='行动' else len(pool)==1):return 0,None,{}
            best=(None,None,{})
            for i in ids:
                rem=tuple(j for j in ids if raw[j][1]!=raw[i][1])
                branches={}
                for v in (['0','1','失败'] if f else ['0','1']):
                    sub=pool if v=='失败' else tuple((k,m-(bits[k][i]!=v)) for k,m in pool if m or bits[k][i]==v)
                    if not sub:continue
                    value,nxt,_=visit(sub,rem,f-(v=='失败'))
                    if value is None:break
                    branches[v]=[[k for k,_ in sub],value,raw[nxt][0] if nxt!=None else '达标']
                else:
                    total=int(raw[i][2])+max(z[1] for z in branches.values())
                    if best[0] is None or total<best[0]:best=total,i,branches
            return best
        cost,i,br=visit(state,tuple(choices),limit-failures)
        return dict(费用=cost,首问=i,分支=br,可覆盖=cost!=None and cost<=b)
    res['动态']={g:solve(g) for g in ['行动','辨识']}
    return res
