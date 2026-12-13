# 문제 → 프리플랍 균형 나무 → 내 선택지별 평균 칩 (표준 기준)
import json, subprocess, sys, numpy as np
sys.path.insert(0, '/home/claude/tools')
from pfsolve import Tree, solve, evalw, W, WS, PRIOR
BUCKETS = [25, 35, 50, 75, 100, 150]
def load_orig():
    root = '/home/claude/holdem-god'
    files = subprocess.run(['git', '-C', root, 'ls-tree', '--name-only', '4254e0e', 'public/quiz/'], capture_output=True, text=True).stdout.split()
    out = []
    for f in files:
        if f.endswith('index.json'): continue
        for q in json.loads(subprocess.run(['git', '-C', root, 'show', '4254e0e:' + f], capture_output=True, text=True).stdout): q['_file'] = f.split('/')[-1]; out.append(q)
    return out
def cls_of(a, b):
    r1, r2 = a >> 2, b >> 2
    if r1 < r2: r1, r2 = r2, r1
    if r1 == r2: return r1 * 13 + r1
    return r1 * 13 + r2 if (a & 3) == (b & 3) else r2 * 13 + r1
def setup(q):
    """반환: (key, tree 인자, 경로, 내 위치, 선택지→나무 행동, 배율) 또는 None(사유)"""
    h = q['st']['hand']; P = h['players']; n0 = len(P); me = h['toAct']; bb = h['bb']; sc = 200 / bb
    seats = [i for i in range(n0) if P[i] is not None]
    k = seats.index(h['bbSeat']); order = seats[k + 1:] + seats[:k + 1]
    log = [e for e in h['log'] if e['type'] not in ('sb', 'bb')]
    # 처음으로 폴드 아닌 행동을 한 사람(또는 나)부터 시작
    start = None
    for e in log:
        if e['type'] != 'fold': start = e['seat']; break
    if start is None: start = me
    pre_fold = []
    for e in log:
        if e['seat'] == start: break
        pre_fold.append(e['seat'])
    seq = [s for s in order if s not in pre_fold]
    seq = seq[seq.index(start):] + seq[:seq.index(start)]
    if len(seq) < 2: return None, '사람 부족'
    deep = False
    T, post = [], []
    for s in seq:
        t = h['startStacks'][s] * sc
        if t / 200 > 20: deep = True
        post.append(sum(e['amount'] for e in h['log'] if e['seat'] == s and e['type'] in ('sb', 'bb')) * sc)
        T.append(t)
    if any(t <= p + 1 for t, p in zip(T, post)): return None, '블라인드로 올인'
    eff_me = min(T[seq.index(me)], max(t for i, t in enumerate(T) if seq[i] != me)) / 200
    exact = eff_me <= 20
    if not exact:
        eb = min(BUCKETS, key=lambda b: abs(b - eff_me)) * 200  # 단순 계산: 깊은 칩은 모두 같은 깊이로
        T = [t if t / 200 <= 20 else eb for t in T]
    # 크기
    raises = [e for e in log if e['type'] == 'raise']
    def allin_by(e): return e['to'] >= h['startStacks'][e['seat']]
    opt_r = [o for o in q['opts'] if o['k'] == 'raise']
    my_total = h['startStacks'][me]
    open_sz = next((e['to'] for e in raises[:1] if not allin_by(e)), None)
    three = next((e['to'] for e in raises[1:2] if not allin_by(e)), None)
    if opt_r and opt_r[0]['a']['to'] < my_total:
        if len(raises) == 0: open_sz = open_sz or opt_r[0]['a']['to']
        elif len(raises) == 1: three = opt_r[0]['a']['to']
        elif len(raises) >= 2: return None, '4벳 크기 선택지'
    open_sz = round((open_sz or 2.5 * bb) * sc / 10) * 10
    three = round((three or (open_sz / sc) * 3) * sc / 10) * 10
    sizes = {'open': open_sz, 'iso': 800, '3bet': three}
    # 플랍 이후 순서: SB, BB, 그다음 앞자리부터
    post_order = [h['sbSeat'], h['bbSeat']] + [s for s in order if s not in (h['sbSeat'], h['bbSeat'])]
    if n0 == 2 or len(seats) == 2: post_order = [h['bbSeat'], h['sbSeat']]
    ipr = [post_order.index(s) for s in seq]
    bbi = seq.index(h['bbSeat']) if h['bbSeat'] in seq else -1
    sbi = seq.index(h['sbSeat']) if h['sbSeat'] in seq else -1
    # 경로
    path = []
    for e in log:
        if e['seat'] in pre_fold and e['type'] == 'fold' and not path: continue
        t = e['type']
        a = 'f' if t == 'fold' else 'k' if t == 'check' else 'c' if t == 'call' else ('a' if allin_by(e) else 'r')
        path.append((seq.index(e['seat']), a))
    optmap = {}
    for o in q['opts']:
        if o['k'] == 'fold': optmap['fold'] = 'f'
        elif o['k'] == 'call': optmap['call'] = 'c'
        else: optmap['raise'] = 'a' if o['a']['to'] >= my_total else 'r'
    key = (tuple(round(t / 10) for t in T), tuple(round(p) for p in post), tuple(sorted(sizes.items())), tuple(ipr), bbi, sbi)
    return dict(key=key, T=T, post=post, sizes=sizes, ipr=ipr, bbi=bbi, sbi=sbi, path=path, me=seq.index(me), optmap=optmap,
                sc=sc, exact=exact, cls=cls_of(*P[me]['cards']), cur=P[me]['committed'] * sc), None

CACHE = {}
def grade(q, iters=300):
    s, why = setup(q)
    if s is None: return None, why
    if s['key'] not in CACHE:
        tr = Tree(s['T'], s['post'], s['sizes'], s['bbi'], s['sbi'], s['ipr'])
        CACHE[s['key']] = (tr, solve(tr, iters))
    tr, st = CACHE[s['key']]
    node = tr.root; reach = [np.ones(169) for _ in range(tr.n)]
    for (pl, a) in s['path']:
        while node['t'] == 'dec' and node['p'] != pl:
            return None, '경로 불일치(순서)'
        if node['t'] != 'dec' or a not in node['acts']: return None, '경로 불일치(행동 %s)' % a
        ai = node['acts'].index(a); reach[pl] = reach[pl] * st[node['id']][ai]; node = node['kids'][ai]
    if node['t'] != 'dec' or node['p'] != s['me']: return None, '내 차례 아님'
    p = s['me']; x = s['cls']
    Z = np.prod([float((PRIOR * reach[j]).sum()) for j in range(tr.n) if j != p])
    res = {}
    for k, a in s['optmap'].items():
        if a not in node['acts']: res[k] = None; continue  # 표준에서 안 쓰는 선택(림프 등)
        kid = node['kids'][node['acts'].index(a)]
        v = evalw(tr, kid, reach, st)[p][x] / Z
        res[k] = float(v / s['sc'] + s['cur'] / s['sc'])  # 원래 칩 단위, 지금 칩 기준
    # 내 클래스의 균형 전략(참고)
    mix = dict(zip(node['acts'], st[node['id']][:, x].round(3).tolist()))
    return dict(ev=res, mix=mix, exact=s['exact'], n=tr.n), None
