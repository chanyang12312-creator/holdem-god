import sys; sys.path.insert(0,'/home/claude/tools'); from regrade import *
R='23456789TJQKA'; S='shdc'
def cs(c): return R[c>>2]+'♠♥♦♣'[c&3]
res=[]; cache={}
for f in sorted(glob.glob(Q+'*-*.json')):
  for q in json.load(open(f)):
    k,pu=classify(q)
    if k!='nash': continue
    h=q['st']['hand']; n=len(h['players']); me=h['toAct']; o=order(h,n)
    i0=o.index(pu); seq=o[i0:]           # 올인한 사람 → 뒤 사람들
    T=[h['startStacks'][s] for s in seq]; p=[post(h,s) for s in seq]
    key=(tuple(T),tuple(p))
    if key not in cache: cache[key]=solve(list(T),list(p))
    sol=cache[key]; j=seq.index(me)
    g=grade_call(sol,j,h['players'][me]['cards'],post(h,me))
    old={x['k']:x['ev'] for x in q['opts']}
    res.append(dict(f=f.split('/')[-1],id=q['id'],np=q['np'],bb=h['bb'],cards=' '.join(cs(c) for c in h['players'][me]['cards']),
       eff=round(min(h['startStacks'][me],h['startStacks'][pu])/h['bb'],1),seq=len(seq),j=j,pushpct=round(pct(sol['push']),1),
       gain=max(sol['gain']),old=old,oldbest=q['best'],new={k2:round(v) for k2,v in g.items()}))
for r in res:
    nb=max(r['new'],key=r['new'].get)
    print(f"{r['id']:>8} {r['np']}인 {r['cards']} 칩{r['eff']:>5}배 상대올인범위 {r['pushpct']:>5}% | 예전 {r['oldbest']:>4} {r['old']} | 표준 {nb:>4} {r['new']} {'바뀜' if nb!=r['oldbest'] else ''}")
json.dump(res,open('/home/claude/tools/res_a.json','w'),ensure_ascii=False)
