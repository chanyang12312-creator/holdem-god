# 프리플랍 문제를 문제 풀기(quiz/)에서 떼어 '프리플랍 연습'(pf/)으로 옮김
# - 솔버(표준) 기준 문제만(학습 봇 기준 18개는 뺌), 장면별로 나눔
# - quiz/ 에는 플랍 이후 문제만 남기고 100개씩 다시 묶음
import json, glob, os, time
from collections import defaultdict

ROOT = os.path.join(os.path.dirname(__file__), '..', 'public')
Q, P = os.path.join(ROOT, 'quiz'), os.path.join(ROOT, 'pf')
CH = 100

def scene(q):
    h = q['st']['hand']; me = h['toAct']; pl = h['players']
    n = sum(1 for p in pl if p)
    if n == 2: return 'hu'
    pre = [e for e in h['log'] if e.get('street') == 'preflop' and e['type'] not in ('sb', 'bb')]
    raises = sum(1 for e in pre if e['type'] == 'raise')
    facing_jam = any(p and i != me and not p['folded'] and p.get('allIn') for i, p in enumerate(pl)) and h['currentBet'] > pl[me]['bet']
    if facing_jam: return 'vsjam'
    if raises == 0: return 'open'
    if me == h['bbSeat'] and raises == 1: return 'bbdef'
    return 'vsraise'

post = defaultdict(list); pf = defaultdict(list); drop = 0
for f in sorted(glob.glob(os.path.join(Q, '*-*.json'))):
    for q in json.load(open(f)):
        if q['street'] != 'preflop': post[q['diff']].append(q); continue
        if q.get('basis') != 'std' or not any(isinstance(o.get('evS'), (int, float)) for o in q['opts']): drop += 1; continue
        # 솔버 정답 = 표준 기댓값이 가장 큰 선택
        q['best'] = max((o for o in q['opts'] if isinstance(o.get('evS'), (int, float))), key=lambda o: o['evS'])['k']
        q['scene'] = scene(q)
        pf[q['scene']].append(q)

def write(dirp, groups):
    os.makedirs(dirp, exist_ok=True)
    for f in glob.glob(os.path.join(dirp, '*-*.json')): os.remove(f)
    idx = {}
    for k, L in groups.items():
        L.sort(key=lambda q: q['id']); c = 0
        for i in range(0, len(L), CH):
            json.dump(L[i:i + CH], open(os.path.join(dirp, f'{k}-{c}.json'), 'w'), ensure_ascii=False, separators=(',', ':')); c += 1
        idx[k] = c
    idx['v'] = int(time.time() * 1000)
    idx['count'] = {k: len(L) for k, L in groups.items()}
    json.dump(idx, open(os.path.join(dirp, 'index.json'), 'w'))
    return idx

print('프리플랍', write(P, pf), '뺀 문제', drop)
print('플랍 이후', write(Q, post))
