// ── 실전파: 사람들이 많이 쓰는 정석대로 치되 계산은 정확하게 ──
// 프리플랍: 자리별 정석 오픈 범위 · 강한 패 위주 리레이즈 · 칩 15배 이하는 올인/폴드 표준표
// 플랍 이후: 레이즈한 사람이 자주 이어서 베팅 · 좋은 패는 크게 · 블러프는 드로우 위주로 적게 · 콜은 필요한 이길 확률로 정확히
const PUSH6 = require('./push6.json'), RANK6R = require('./rank6.json'); // [뒤에 남은 사람 수-1][칩 배수-2][시작 패]
const REAL_OPEN = [0.40, 0.45, 0.27, 0.19, 0.15]; // 뒤에 남은 사람 1~5명 (1명 = 스몰 블라인드)
function realDecide(st, me, lv, rng, L, opps) {
  const h = st.hand, mine = h.players[me].cards, bb = h.bb, toCall = L.toCall;
  const dealt = h.players.filter(Boolean).length, hu = dealt === 2;
  const pot = h.players.reduce((a, p) => a + (p ? p.committed : 0), 0);
  const myTot = st.seats[me].stack + h.players[me].committed, myBet = h.players[me].bet;
  const tot = (i) => st.seats[i].stack + h.players[i].committed;
  const effBB = Math.min(myTot, Math.max(...opps.map(tot))) / bb;
  const think = lv.think[0] + rng() * (lv.think[1] - lv.think[0]);
  const callOrCheck = () => (L.canCheck ? { type: 'check' } : { type: 'call' });
  const passive = () => (L.canCheck ? { type: 'check' } : { type: 'fold' });
  const out = (a, info) => ({ action: a || callOrCheck(), think, info });
  const raiseTo = (x) => {
    if (!L.canRaise) return null;
    let to = Math.round(x / 10) * 10; to = Math.max(L.minRaiseTo, Math.min(L.maxRaiseTo, to));
    if (to >= L.maxRaiseTo * 0.7) to = L.maxRaiseTo;
    return { type: 'raise', to };
  };
  const rk = (c) => (hu ? 1 - CLASS_PCT[c] : RANK6R[c]); // 0에 가까울수록 강함
  const dead = new Set([...mine, ...h.board]);
  const topRange = (width) => { const w = new Float64Array(1326); for (let i = 0; i < 1326; i++) { const [a, b] = COMBOS[i]; if (!dead.has(a) && !dead.has(b) && rk(COMBO_CLASS[i]) <= width) w[i] = 1; } return w; };
  const pushRange = (k, bbs) => { const t = PUSH6[Math.min(5, Math.max(1, k)) - 1][Math.min(15, Math.max(2, Math.round(bbs))) - 2]; const w = new Float64Array(1326); for (let i = 0; i < 1326; i++) { const [a, b] = COMBOS[i]; if (!dead.has(a) && !dead.has(b)) w[i] = t[COMBO_CLASS[i]]; } return w; };
  const pre = h.log.filter((e) => (e.street || 'preflop') === 'preflop');
  // 프리플랍 행동 순서상 seat 뒤에 아직 행동할 사람 수(처음 들어갈 때 기준)
  const order = (() => { const s = []; let i = h.bbSeat; for (let k = 0; k < h.players.length; k++) { i = (i + 1) % h.players.length; if (h.players[i]) s.push(i); } return s; })();
  if (h.street === 'preflop') {
    const cls = classOf(mine[0], mine[1]), r = rk(cls);
    const raises = pre.filter((e) => e.type === 'raise');
    const limpers = pre.filter((e) => e.type === 'call').length;
    const info = { street: 'preflop' };
    const behind = order.slice(order.indexOf(me) + 1).filter((i) => !h.players[i].folded).length;
    if (!raises.length) {
      if (toCall === 0) { // 빅 블라인드: 림프만 들어옴
        if (r <= 0.1) return out(effBB <= 15 ? raiseTo(L.maxRaiseTo) : raiseTo(bb * (3 + limpers)), info);
        return out({ type: 'check' }, info);
      }
      if (effBB <= 15) { // 올인/폴드 표준표
        const t = PUSH6[Math.min(5, Math.max(1, behind)) - 1][Math.min(15, Math.max(2, Math.round(effBB))) - 2][cls];
        const f = limpers ? (t >= 0.99 && r <= 0.12 ? 1 : 0) : t;
        return out(rng() < f ? raiseTo(L.maxRaiseTo) : { type: 'fold' }, info);
      }
      const open = hu ? 0.8 : REAL_OPEN[Math.min(5, Math.max(1, behind)) - 1];
      if (r <= open * (limpers ? 0.6 : 1)) return out(raiseTo(bb * ((hu || effBB < 25 ? 2.2 : 2.5) + limpers)), info);
      return out(passive(), info);
    }
    // 레이즈를 상대함
    const last = raises[raises.length - 1], rs = last.seat, rsAllIn = st.seats[rs].stack === 0;
    const required = toCall / (pot + toCall);
    const first = raises[0], fBehind = order.slice(order.indexOf(first.seat) + 1).length;
    const openW = hu ? (first.seat === h.sbSeat ? 0.8 : 0.4) : REAL_OPEN[Math.min(5, Math.max(1, fBehind)) - 1];
    let w;
    if (raises.length === 1 && rsAllIn && tot(rs) / bb <= 15.5) w = pushRange(hu ? 1 : fBehind, tot(rs) / bb); // 짧은 칩 첫 올인 = 표준 범위
    else if (raises.length === 1) w = topRange(rsAllIn ? Math.min(openW, 0.3) : openW);
    else if (raises.length === 2) w = topRange(rsAllIn ? 0.08 : 0.05);
    else w = topRange(0.025);
    const others = opps.filter((o) => o !== rs && !h.players[o].folded).length;
    const eq = preflopEquity(cls, w) * Math.pow(0.85, others);
    info.equity = eq;
    const allInCall = toCall >= st.seats[me].stack || rsAllIn;
    if (allInCall) return out(eq >= required ? { type: 'call' } : { type: 'fold' }, info);
    const inPos = hu ? me === h.sbSeat : !(me === h.sbSeat || me === h.bbSeat);
    if (raises.length === 1) {
      const valW = openW >= 0.4 ? 0.07 : 0.035;
      const ax = // A5s~A2s 블러프 리레이즈
        Math.max(mine[0] >> 2, mine[1] >> 2) === 12 && Math.min(mine[0] >> 2, mine[1] >> 2) <= 3 && (mine[0] & 3) === (mine[1] & 3);
      if (L.canRaise && (r <= valW || (ax && rng() < 0.3))) {
        const to = h.currentBet * (inPos ? 3 : 3.6);
        if (effBB <= 30 || to >= myTot * 0.38) return out(r <= valW ? raiseTo(L.maxRaiseTo) : passive(), info);
        return out(raiseTo(to), info);
      }
      const realize = me === h.bbSeat ? 0.85 : inPos ? 0.92 : 0.75;
      if (r <= openW * 1.1 + (me === h.bbSeat ? 0.25 : 0) && eq * realize >= required + 0.02 * others) return out({ type: 'call' }, info);
      return out(passive(), info);
    }
    if (raises.length === 2) { // 리레이즈를 받음
      if (L.canRaise && r <= 0.02) return out(raiseTo(effBB <= 40 ? L.maxRaiseTo : h.currentBet * 2.3), info);
      if (r <= 0.06 && eq * (inPos ? 0.92 : 0.8) >= required) return out({ type: 'call' }, info);
      return out(passive(), info);
    }
    if (L.canRaise && r <= 0.012) return out(raiseTo(L.maxRaiseTo), info);
    return out(r <= 0.025 && eq >= required ? { type: 'call' } : passive(), info);
  }
  // ── 플랍 이후 ──
  const si = ['flop', 'turn', 'river'].indexOf(h.street);
  const ranges = opps.map((o) => oppRange(st, me, lv, null, o));
  const n = opps.length;
  const E = n === 1 ? equity(mine, h.board, ranges[0], lv.samples, rng) : multiEquity(mine, h.board, ranges, Math.max(400, lv.samples >> 1), rng);
  const S = boardStrengths(h.board, []);
  const myIdx = COMBOS.findIndex(([a, b]) => a === Math.min(...mine) && b === Math.max(...mine));
  const draw = si < 2 ? S.draw[myIdx] : 0;
  const info = { equity: E, street: h.street };
  const share = E * (n + 1); // 1보다 크면 사람 수 대비 평균 이상
  const spr = st.seats[me].stack;
  const prevSt = ['preflop', 'flop', 'turn'][si];
  const lastAgg = [...h.log].reverse().find((e) => e.type === 'raise' && (e.street || 'preflop') === prevSt);
  const aggressor = lastAgg && lastAgg.seat === me;
  if (toCall === 0) {
    const valT = n === 1 ? [0.62, 0.65, 0.68][si] : 1.5 + 0.1 * si;
    if ((n === 1 ? E : share) >= valT) {
      const frac = si === 0 ? 0.66 : si === 1 ? 0.75 : (E > 0.85 ? 1 : 0.8);
      if (spr <= pot * 1.2) return out(raiseTo(L.maxRaiseTo), info);
      return out(raiseTo(myBet + pot * frac), info);
    }
    if (aggressor && si === 0 && rng() < (n === 1 ? 0.65 : n === 2 ? 0.4 : 0.2) * (E < 0.25 && !draw ? 0.7 : 1)) return out(raiseTo(myBet + pot * (n === 1 ? 0.33 : 0.5)), info);
    if (draw && rng() < (draw === 2 ? 0.5 : 0.25) / n) return out(raiseTo(myBet + pot * 0.6), info);
    if (si === 2 && n === 1 && aggressor && E < 0.2 && rng() < 0.08) return out(raiseTo(myBet + pot * 0.75), info);
    return out({ type: 'check' }, info);
  }
  const required = toCall / (pot + toCall);
  const implied = draw ? 0.04 : 0;
  if (L.canRaise && (n === 1 ? E >= [0.85, 0.87, 0.9][si] : share >= 2.2)) return out(raiseTo(st.seats[me].stack <= (pot + toCall) * 1.2 ? L.maxRaiseTo : h.currentBet * 3), info);
  if (L.canRaise && n === 1 && draw === 2 && si === 0 && rng() < 0.15) return out(raiseTo(h.currentBet * 3), info);
  if (E + implied >= required) return out({ type: 'call' }, info);
  return out({ type: 'fold' }, info);
}
