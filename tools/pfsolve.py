# 프리플랍 균형(CFR+) 계산기: 폴드·림프·레이즈·리레이즈·올인
# 단순화: 플랍까지 가는 사람은 최대 2명(먼저 콜한 1명만), 플랍 이후는 '이길 확률 × 위치 보정'만큼 팟을 나눠 가진다고 봄
import numpy as np
from nash import E, W, NC
WS = W.sum(1); PRIOR = NC / 1326
EPS = 0.01
R_OOP = 0.88  # 위치가 나쁜 사람은 이길 확률의 88%만 가져간다고 봄
SW_SHOW_A = np.ascontiguousarray(E * W); SW_SHOW_B = np.ascontiguousarray((1 - E.T) * W); SW_FLOP = {}

class Tree:
    def __init__(s, T, post, sizes, bbseat_idx, sbseat_idx, ip_rank):
        """T: 시작 칩, post: 낸 블라인드, 순서 = 프리플랍 행동 순서(이미 폴드한 사람 제외)
        sizes: {'open':칩, 'iso':칩, '3bet':칩}, ip_rank: 플랍 이후 행동 순서(클수록 나중=좋은 위치)"""
        s.T, s.post, s.sizes, s.bbi, s.sbi, s.ipr = T, post, sizes, bbseat_idx, sbseat_idx, ip_rank
        s.n = len(T); s.nodes = []
        c = list(post); st = ['live'] * s.n
        s.root = s.build(c, st, max(post), 0, None, [], list(range(s.n)), None)
    def build(s, c, st, cur, level, aggr, callers, queue, last):
        n = s.n
        live = [i for i in range(n) if st[i] != 'fold']
        if len(live) == 1:
            return s.term('win', c, live, None)
        if not queue:
            # 베팅 끝: 남은 사람 2명이어야 함
            allin = any(c[i] >= s.T[i] for i in live)
            if len(live) == 3:
                assert allin, (live, c, st)
                return s.term('show3', c, live, None)
            assert len(live) == 2, (live, c, st)
            return s.term('show' if allin else 'flop', c, live, None)
        p = queue[0]; rest = queue[1:]
        if st[p] == 'fold' or c[p] >= s.T[p]:
            return s.build(c, st, cur, level, aggr, callers, rest, last)
        acts, kids = [], []
        toc = cur - c[p]
        def add(name, nc, nst, ncur, nlevel, naggr, ncallers, nq):
            acts.append(name); kids.append(s.build(nc, nst, ncur, nlevel, naggr, ncallers, nq, name))
        others_live = [i for i in live if i != p]
        # 폴드
        if toc > 0:
            st2 = st[:]; st2[p] = 'fold'; add('f', c, st2, cur, level, aggr, callers, rest)
        # 체크(빅 블라인드, 림프 팟)
        if toc == 0:
            add('k', c, st, cur, level, aggr, callers, rest)
        # 콜/림프: 먼저 콜한 사람이 없을 때만(플랍엔 최대 2명)
        if toc > 0:
            contenders = len(callers) + (1 if aggr is not None else 0) + (1 if level == 0 else 0)  # 림프 팟은 빅 블라인드 포함
            if level == 0 and p == s.bbi: contenders -= 1
            amt = min(s.T[p], cur)
            # 림프(레이즈 없이 콜)는 정석대로 스몰 블라인드만
            allin_now = any(c[i] >= s.T[i] for i in others_live)
            if (level == 0 and p == s.sbi and not callers) or (level != 0 and contenders <= 1) or (allin_now and contenders <= 2):
                if True:
                    c2 = c[:]; c2[p] = amt; add('c', c2, st, cur, level, aggr, callers + [p], rest)
        # 레이즈(올인 아닌 크기) + 올인
        cnt_live_can = [i for i in others_live if c[i] < s.T[i]]
        someone_allin = any(c[i] >= s.T[i] for i in others_live)
        if cnt_live_can and level < 3 and not someone_allin:
            if level == 0:
                size = s.sizes['iso'] if callers else s.sizes['open']
            elif level == 1: size = s.sizes['3bet']
            else: size = None
            if size and size < s.T[p] * 0.6 and size > cur:
                c2 = c[:]; c2[p] = size
                nq = [i for i in s.order_after(p) if st[i] != 'fold' and i != p]
                add('r', c2, st, size, level + 1, p, [], nq)
            if s.T[p] > cur:
                c2 = c[:]; c2[p] = s.T[p]
                nq = [i for i in s.order_after(p) if st[i] != 'fold' and i != p]
                add('a', c2, st, max(cur, s.T[p]), 9, p, [], nq)
        if not acts:  # 할 수 있는 게 콜뿐인데 막혔으면 폴드
            st2 = st[:]; st2[p] = 'fold'; return s.build(c, st2, cur, level, aggr, callers, rest, last)
        node = dict(t='dec', p=p, acts=acts, kids=kids, id=len(s.nodes))
        s.nodes.append(node); return node
    def order_after(s, p):
        return [(p + k) % s.n for k in range(1, s.n)]
    def term(s, kind, c, live, _):
        return dict(t=kind, c=c[:], live=live)

def term_values(tr, node):
    """각 사람 기준 (x,y) 결과표 또는 상수 반환 준비"""
    c = node['c']; T = tr.T
    if node['t'] == 'win':
        return
    a, b = node['live']
    m = min(c[a], c[b]); dead = sum(c) - c[a] - c[b]
    node['pot'] = 2 * m + dead; node['ca'] = m; node['cb'] = m
    node['refund'] = (c[a] - m, c[b] - m)
    if node['t'] == 'show':
        node['share'] = E  # a의 몫 = E[x][y]
        node['SW'] = (SW_SHOW_A, SW_SHOW_B); return
    else:
        # 나쁜 위치 쪽이 가져가는 몫 = 이길 확률 × (0.88 + 0.3×(이길 확률−0.5)): 약한 패일수록 덜 가져감
        if tr.ipr[a] > tr.ipr[b]:  # a가 좋은 위치, b가 나쁜 위치
            eo = 1 - E; node['share'] = 1 - np.clip(eo * (R_OOP + 0.3 * (eo - 0.5)), 0, 1)
        else:
            node['share'] = np.clip(E * (R_OOP + 0.3 * (E - 0.5)), 0, 1)
    key = 'ip' if tr.ipr[a] > tr.ipr[b] else 'oop'
    if key not in SW_FLOP:
        S = node['share']; SW_FLOP[key] = (np.ascontiguousarray(S * W), np.ascontiguousarray((1 - S.T) * W))
    node['SW'] = SW_FLOP[key]

def walk(tr, node, reach, it, strat, regret, avg, upd):
    n = tr.n
    if node['t'] == 'win':
        w = node['live'][0]; c = node['c']; pot = sum(c)
        R = [float((PRIOR * reach[i]).sum()) for i in range(n)]
        out = []
        for i in range(n):
            other = np.prod([R[j] for j in range(n) if j != i])
            out.append(np.full(169, other * ((pot - c[i]) if i == w else -c[i])))
        return out
    if node['t'] == 'show3':
        live = node['live']; c = node['c']
        cap = sorted(c[i] for i in live)  # 낮은 순
        lo, mid = cap[0], cap[1]
        dead = sum(c) - sum(c[i] for i in live)
        main = 3 * lo + dead; side = 2 * (mid - lo)
        big = [i for i in live if c[i] >= mid]  # 사이드 팟 두 명(같으면 앞 두 명)
        big = sorted(live, key=lambda i: -c[i])[:2]
        R = [float((PRIOR * reach[i]).sum()) for i in range(n)]
        out = []
        for i in range(n):
            if i not in live:
                out.append(np.full(169, -c[i] * np.prod([R[j] for j in range(n) if j != i]))); continue
            o1, o2 = [j for j in live if j != i]
            other = np.prod([R[j] for j in range(n) if j not in live])
            P1 = (W @ reach[o1]) / WS; P2 = (W @ reach[o2]) / WS
            E1 = (SW_SHOW_A @ reach[o1]) / WS; E2 = (SW_SHOW_A @ reach[o2]) / WS
            share3 = 0.5 * (E1 * P2 + E2 * P1) - P1 * P2 / 6
            ci = min(c[i], mid) if i in big else lo
            v = main * share3 - ci * P1 * P2
            if i in big:
                ob = big[0] if big[1] == i else big[1]
                v = v + side * (E1 * P2 if ob == o1 else E2 * P1)
            out.append(other * v)
        return out
    if node['t'] in ('show', 'flop'):
        if 'pot' not in node: term_values(tr, node)
        a, b = node['live']; c = node['c']; pot = node['pot']; Sa, Sb = node['SW']
        R = [float((PRIOR * reach[i]).sum()) for i in range(n)]
        out = []
        for i in range(n):
            if i == a or i == b:
                o = b if i == a else a
                other = np.prod([R[j] for j in range(n) if j not in (a, b)])
                ci = node['ca'] if i == a else node['cb']
                v = (pot * ((Sa if i == a else Sb) @ reach[o]) - ci * (W @ reach[o])) / WS
                out.append(other * v)
            else:
                other = np.prod([R[j] for j in range(n) if j != i])
                out.append(np.full(169, -c[i] * other))
        return out
    p = node['p']; k = len(node['acts']); nid = node['id']
    sg = strat[nid]
    tot = np.zeros((n, 169)); av = np.zeros((k, 169))
    sp = sg * (1 - EPS) + EPS / k if upd is not None and upd != -1 else sg  # 가끔 다른 선택도 한다고 보고 상대가 모든 경우에 대비하게 함
    for ai, kid in enumerate(node['kids']):
        r2 = list(reach); r2[p] = reach[p] * sp[ai]
        v = walk(tr, kid, r2, it, strat, regret, avg, upd)
        av[ai] = v[p]
        for i in range(n):
            if i == p: tot[i] += sp[ai] * v[i]
            else: tot[i] += v[i]
    if upd == p or upd == 'all':
        regret[nid] = np.maximum(regret[nid] + av - tot[p][None, :], 0)
        avg[nid] += it * reach[p][None, :] * sg
    return list(tot)

def solve(tr, iters=400):
    m = len(tr.nodes)
    regret = [np.zeros((len(nd['acts']), 169)) for nd in tr.nodes]
    avg = [np.zeros((len(nd['acts']), 169)) for nd in tr.nodes]
    strat = [np.full((len(nd['acts']), 169), 1.0 / len(nd['acts'])) for nd in tr.nodes]
    for it in range(1, iters + 1):
        walk(tr, tr.root, [np.ones(169)] * tr.n, it, strat, regret, avg, 'all')  # 모두 동시에 갱신
        for nd in tr.nodes:
            r = regret[nd['id']]; s = r.sum(0)
            strat[nd['id']] = np.where(s > 0, r / np.where(s > 0, s, 1), 1.0 / len(nd['acts']))
    final = []
    for nd, a in zip(tr.nodes, avg):
        s = a.sum(0); final.append(np.where(s > 0, a / np.where(s > 0, s, 1), 1.0 / len(nd['acts'])))
    return final

def evalw(tr, node, reach, strat, br=None):
    """strat로 평가. br=p 이면 p는 각 노드에서 최선 선택. 반환: 사람별 cfv(169)"""
    n = tr.n
    if node['t'] != 'dec': return walk(tr, node, reach, 0, None, None, None, -1)
    p = node['p']; sg = strat[node['id']]
    tot = np.zeros((n, 169)); av = []
    for ai, kid in enumerate(node['kids']):
        r2 = list(reach)
        if br != p: r2[p] = reach[p] * sg[ai]
        v = evalw(tr, kid, r2, strat, br); av.append(v[p])
        for i in range(n):
            if i == p and br != p: tot[i] += sg[ai] * v[i]
            elif i != p: tot[i] += v[i] if br != p else v[i]  # 최선 응답자는 아래에서 처리
    if br == p:
        best = np.max(av, 0); tot[p] = best
        # 다른 사람 값은 최선 선택 기준이어야 하지만 착취도엔 p 값만 씀
    return list(tot)

def exploit(tr, strat):
    """각 사람이 혼자 전략을 바꿔서 더 벌 수 있는 칩(조합 평균)"""
    base = evalw(tr, tr.root, [np.ones(169)] * tr.n, strat)
    gains = []
    for p in range(tr.n):
        b = evalw(tr, tr.root, [np.ones(169)] * tr.n, strat, br=p)
        gains.append(float(((b[p] - base[p]) * PRIOR).sum()))
    return gains
