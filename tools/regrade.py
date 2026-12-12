import json,glob,sys
sys.path.insert(0,'/home/claude/tools'); from nash import *
Q='/home/claude/holdem-god/public/quiz/'
def order(h,n):
    # 프리플랍 행동 순서: 빅블라인드 다음 자리부터
    seats=[i for i in range(n) if h['players'][i] is not None]
    bb=h['bbSeat']; start=seats.index(bb)
    return seats[start+1:]+seats[:start+1]
def classify(q):
    h=q['st']['hand']; me=h['toAct']; bb=h['bb']; P=h['players']
    if q['street']!='preflop': return 'keep',None
    vol=[l for l in h['log'] if l['type'] not in ('sb','bb','fold')]
    st=[(h['startStacks'][i] if p else 0) for i,p in enumerate(P)]
    live=[i for i,p in enumerate(P) if p and not p['folded'] and i!=me]
    eff=min(st[me], max(st[i] for i in live))/bb
    if not vol:
        if eff>15: return 'keep',None
        r=[o for o in q['opts'] if o['k']=='raise']
        if r and r[0]['a']['to']>=st[me]: return 'wait',None   # 올인/폴드/콜 67개: (나)까지 그대로
        return 'hide',None
    # 앞에서 한 명이 처음 들어오며 올인, 나는 콜/폴드만
    if len(vol)==1 and P[vol[0]['seat']]['allIn'] and sorted(o['k'] for o in q['opts'])==['call','fold']:
        pu=vol[0]['seat']; e2=min(st[me],st[pu])/bb
        if e2<=15: return 'nash',pu
        return 'keep',None
    if eff<=15: return 'hide',None
    return 'keep',None
def post(h,i):
    return sum(l['amount'] for l in h['log'] if l['seat']==i and l['type'] in ('sb','bb'))
