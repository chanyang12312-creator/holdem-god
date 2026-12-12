# 올인/폴드 표준(내시 균형) 계산: 먼저 올인한 사람 1명 + 뒤에서 콜할 수 있는 사람들(먼저 콜한 1명만 상대, 추가 콜은 계산에서 뺌)
import numpy as np, subprocess, functools
_m = np.fromfile('/home/claude/tools/m.bin', dtype=np.float64)
E = _m[:169*169].reshape(169,169); W = _m[169*169:].reshape(169,169)
NC = np.array([6 if i//13==i%13 else (4 if i//13>i%13 else 12) for i in range(169)], float)
def cid(a,b):
    r1,r2=a>>2,b>>2
    if r1<r2: r1,r2=r2,r1
    if r1==r2: return r1*13+r1
    return r1*13+r2 if (a&3)==(b&3) else r2*13+r1
def name(i):
    R='23456789TJQKA'; r1,r2=i//13,i%13
    if r1==r2: return R[r1]*2
    return (R[r1]+R[r2]+'s') if r1>r2 else (R[r2]+R[r1]+'o')
def pct(rng): return float((rng*NC).sum()/1326*100)

def solve(T, p, iters=3000):
    """T: 시작 칩(블라인드 내기 전), p: 낸 블라인드. 0번=올인하는 사람, 1..k = 뒤에서 순서대로 콜 여부 결정"""
    k=len(T)-1; tot=sum(p)
    A=[min(T[0],T[j]) for j in range(k+1)]
    pot=[2*A[j]+tot-p[0]-p[j] for j in range(k+1)]
    push=np.ones(169)*0.5; call=[np.ones(169)*0.3 for _ in range(k+1)]
    sp=np.zeros(169); sc=[np.zeros(169) for _ in range(k+1)]
    Ws=W.sum(1)
    def br_push(call):
        reach=np.ones(169); ev=np.zeros(169)
        for j in range(1,k+1):
            cw=(W*call[j][None,:])           # [x,y]
            pc=cw.sum(1)/Ws                   # x가 올인했을 때 j가 콜할 확률
            ev+=reach*((cw*(E*pot[j]-A[j])).sum(1)/Ws)
            reach=reach*(1-pc)
        ev+=reach*(tot-p[0])
        return ev, -p[0]
    def br_call(push, j):
        pw=W*push[None,:]; s=pw.sum(1)
        ev=np.where(s>0,(pw*(E*pot[j]-A[j])).sum(1)/np.maximum(s,1e-12),-p[j])
        return ev, -p[j]
    for t in range(1,iters+1):
        ev,f=br_push(call); bp=(ev>f).astype(float)
        bc=[None]+[(br_call(push,j)[0]>-p[j]).astype(float) for j in range(1,k+1)]
        a=1.0/(t+1)
        push=(1-a)*push+a*bp
        for j in range(1,k+1): call[j]=(1-a)*call[j]+a*bc[j]
    # 남은 오차(상대가 최선으로 바꾸면 더 벌 수 있는 칩, 패 조합 평균)
    ev,f=br_push(call); cur=(push*ev+(1-push)*f); gain=[float(((np.maximum(ev,f)-cur)*NC).sum()/1326)]
    for j in range(1,k+1):
        pw=W*push[None,:]; reachp=1.0  # 도달 확률은 무시하고 콜 결정만 확인
        ev,f=br_call(push,j); cur=call[j]*ev+(1-call[j])*f; gain.append(float(((np.maximum(ev,f)-cur)*NC).sum()/1326))
    return dict(push=push, call=call, A=A, pot=pot, tot=tot, gain=gain)

@functools.lru_cache(None)
def hand_eq(a,b,n=200000):
    out=subprocess.run(['/home/claude/tools/pf','hand',str(a),str(b),str(n),str(a*52+b)],capture_output=True,text=True,check=True).stdout.split()
    v=np.array(out,float).reshape(169,2); return v[:,0], v[:,1]

def grade_call(sol, j, cards, p_me):
    """j번째 콜러가 정확한 내 패로 콜/폴드: 지금 칩(블라인드 낸 뒤) 기준 평균 변화"""
    e,c=hand_eq(*sorted(cards)); w=sol['push']*c
    ev=(w*(e*sol['pot'][j]-sol['A'][j])).sum()/w.sum()+p_me
    return {'call':float(ev),'fold':0.0}
