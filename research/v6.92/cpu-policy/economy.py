"""Exact two-variable closed linear feasibility in a declared bounded box."""
from fractions import Fraction as F
from itertools import combinations
import re
from lab import rows,require
from frontier import digest

def num(s):
    require(re.fullmatch(r'-?[0-9]{1,7}(?:\.[0-9]{1,5})?',s.strip()),'请输入有限小数，整数最多7位，小数最多5位 '+s)
    return F(s.strip())
def band(a,b,l,h):
    a,b,l,h=map(num,(a,b,l,h))
    require(l<=h and (a or b),'不合法的上下界或零系数')
    return [(a,b,h),(-a,-b,-l)]
def clip(points,ineq):
    for a,b,c in ineq:
        nxt=[]
        for u,v in zip(points,points[1:]+points[:1]):
            x=a*u[0]+b*u[1]-c;y=a*v[0]+b*v[1]-c
            if x<=0:nxt.append(u)
            if x*y<0:nxt.append(tuple(i+(j-i)*x/(x-y) for i,j in zip(u,v)))
        points=list(dict.fromkeys(nxt))
        if not points:break
    return points
def fmt(pt):return ', '.join(map(str,pt))
def run(d,events):
    require(type(d)==dict and set(d)==set('标题 说明 变量 条件 解释 方案'.split()) and all(type(s)==str and 0<len(s.strip())<=1500 for s in d.values()),'输入不完整')
    axes=rows(d['变量'],3)
    require(len(axes)==2,'限定两个连续变量')
    x,y=[(num(l),num(h)) for _,l,h in axes]
    require(x[0]<x[1] and y[0]<y[1],'变量下界须小于上界')
    box=[(x[0],y[0]),(x[1],y[0]),(x[1],y[1]),(x[0],y[1])]
    groups={};sources={}
    for k,g,desc,*v in rows(d['条件'],7):
        groups.setdefault(g,[]).extend(band(*v));sources.setdefault(g,[]).append(k+' '+desc)
    mech={k:band(*v) for k,*v in rows(d['解释'],5)}
    plans={k:tuple(map(num,v)) for k,*v in rows(d['方案'],4)}
    require(1<=len(groups)<=8 and sum(map(len,groups.values()))<=24 and 1<=len(mech)<=10 and 2<=len(plans)<=6,'条件最多12行8组，解释1–10，方案2–6')
    require(type(events)==list and len(events)<=20,'事件数上限20')
    off=set()
    for event in events:
        require(type(event)==list and len(event)==2,'事件格式错误')
        k,op=event
        require(k in groups and op==('恢复' if k in off else '撤回'),'条件不存在或重复操作')
        if op=='撤回':off.add(k)
        else:off.remove(k)
    active=[k for k in groups if k not in off]
    def poly(keys):return clip(box,[q for k in keys for q in groups[k]])
    def score(k,p):
        a,b,c=plans[k];return a*p[0]+b*p[1]+c
    def compute(p):
        if not p:return [],[],[]
        ranges=[fmt([min(z),max(z)]) for z in zip(*p)]
        return ranges,[k for k,m in mech.items() if clip(p,m)],[k for k in plans if all(score(k,z)<=score(j,z) for j in plans for z in p)]
    p=poly(active);bounds,keep,common=compute(p)
    out=dict(vertices=[list(map(str,z)) for z in p],bounds=bounds,keep=keep,common=common,groups=sources,off=sorted(off),changes=[],actions=[],mechanisms=[],repairs=[],conflicts=[])
    for k in groups:
        q=poly([j for j in groups if (j in active)!=(j==k)])
        out['changes'].append([k,'恢复' if k in off else '撤回','可行' if q else '冲突',*compute(q)])
    if not p:
        for n in range(1,len(active)+1):
            for keys in combinations(active,n):
                if not out['conflicts'] or len(out['conflicts'][0])==n:
                    if not poly(keys):out['conflicts'].append(keys)
                if not out['repairs'] or len(out['repairs'][0])==n:
                    if poly([i for i in active if i not in keys]):out['repairs'].append(keys)
        return out
    for k,m in mech.items():
        q=clip(p,m)
        out['mechanisms'].append([k,'排除' if not q else '全域成立' if set(q)==set(p) else '部分相容',fmt(q[0]) if q else '—'])
    out['gap']=not keep
    for k,(a,b,c) in plans.items():
        q=clip(p,[(a-i,b-j,t-c) for i,j,t in plans.values()])
        regret,z,j=max((score(k,z)-score(j,z),z,j) for z in p for j in plans)
        margin=min(score(j,z)-score(k,z) for j in plans if j!=k for z in p)
        values=[score(k,z) for z in p]
        out['actions'].append([k,fmt([min(values),max(values)]),str(regret),fmt(z),j,str(margin),fmt(q[0]) if q else '无'])
    best=min(F(v[2]) for v in out['actions'])
    out['robust']=[v[0] for v in out['actions'] if F(v[2])==best]
    return out
def snapshot(data,events,parent,prev):
    require(type(parent)==int and -1<=parent<30 and type(prev)==str and len(prev)<=64,'版本错误')
    v=dict(data=data,events=events,parent=parent,previous=prev,result=run(data,events))
    v['sha256']=digest(v)
    return v
