// 실전파 기준 채점: 상대와 나(이후 행동)를 모두 실전파로 끝까지 쳐서 선택지별 평균 칩
// node rollreal.js <입력 json(문제 배열)> <출력 json> <판 수> <작업자 번호> <작업자 수>
const fs = require('fs');
const { require: R } = require('./mods.js');
const G = R('./game'), AI = R('./ai');
AI.LEVELS.realF = { ...AI.LEVELS.real, samples: 400 }; // 시뮬용(빠르게)
AI.LEVELS.rollF = { ...AI.LEVELS.roll, samples: +(process.env.SAMP || 200) };
const LVL = process.env.LVL || 'realF'; // 학습 봇 기준은 LVL=roll(빠른 초고수)
const [inF, outF, N, wid, nw] = [process.argv[2], process.argv[3], +process.argv[4], +(process.argv[5] || 0), +(process.argv[6] || 1)];
const qs = JSON.parse(fs.readFileSync(inF)).filter((_, i) => i % nw === wid);
function seeded(seed) { let s = seed >>> 0 || 1; return () => { s = (s * 1664525 + 1013904223) >>> 0; return s / 4294967296; }; }
const clone = (x) => JSON.parse(JSON.stringify(x));
function prevButton(base) { const h = base.hand, n = base.seats.length; for (let k = 1; k <= n; k++) { const p = (h.button - k + n) % n; if (!base.seats[p].out && h.players[p]) return p; } return h.button; }
// 실전파라면 지금까지의 프리플랍 행동을 했을 패인지 확인(무작위 섞인 결정은 한 번 뽑아 비교)
function consistent(base, me, hands, rng) {
  const h = base.hand, acts = h.log.filter((e) => (e.street || 'preflop') === 'preflop' && e.type !== 'sb' && e.type !== 'bb');
  const st = clone(base); st.seats.forEach((x, i) => { x.stack = h.startStacks[i]; }); st.hand = null; st.button = prevButton(base);
  G.startHand(st, { level: h.level, rng });
  for (const o in hands) st.hand.players[o].cards = hands[o];
  st.hand.players[me].cards = h.players[me].cards.slice();
  for (const e of acts) {
    if (st.hand.toAct !== e.seat) return false;
    if (e.seat !== me && hands[e.seat]) {
      const d = AI.decide(st, e.seat, LVL, null, rng).action;
      const same = d.type === e.type || (d.type === 'check' && e.type === 'call') || (d.type === 'call' && e.type === 'check');
      if (!same) return false;
    }
    try { G.applyAction(st, e.seat, e.type === 'raise' ? { type: 'raise', to: e.to } : { type: e.type }); } catch (err) { return false; }
  }
  return true;
}
function sampleOpps(ranges, opps, dead, rng) {
  const used = new Set(dead), res = {};
  for (let k = 0; k < opps.length; k++) {
    const w = ranges[k]; let tot = 0;
    for (let i = 0; i < 1326; i++) { const [a, b] = AI.COMBOS[i]; if (w[i] && !used.has(a) && !used.has(b)) tot += w[i]; }
    if (!tot) return null;
    let r = rng() * tot, pick = -1;
    for (let i = 0; i < 1326; i++) { const [a, b] = AI.COMBOS[i]; if (!w[i] || used.has(a) || used.has(b)) continue; r -= w[i]; if (r <= 0) { pick = i; break; } }
    if (pick < 0) return null; const [a, b] = AI.COMBOS[pick]; used.add(a); used.add(b); res[opps[k]] = [a, b];
  }
  return res;
}
const out = fs.existsSync(outF) ? JSON.parse(fs.readFileSync(outF)) : {};
let done = 0; const t0 = Date.now();
for (const q of qs) {
  if (out[q.id]) { done++; continue; }
  const base = clone(q.st), h = base.hand, me = h.toAct;
  const opps = h.players.map((p, i) => (p && !p.folded && i !== me ? i : -1)).filter((i) => i >= 0);
  const vis = AI.__sanitize(base, me);
  const ranges = opps.map((o) => AI.oppRange(vis, me, AI.LEVELS.god, null, o));
  const before = base.seats[me].stack;
  const vals = q.opts.map(() => []); let rej = 0, k = 0, tries = 0, loose = false, target = N;
  const gap = () => { // 1·2등 차이가 오차의 2배보다 작으면 더 많이 쳐 봄(최대 4배)
    const m = vals.map((v) => v.reduce((a, x) => a + x, 0) / Math.max(1, v.length)); const o = m.map((_, i) => i).sort((a, b) => m[b] - m[a]);
    if (o.length < 2) return false; const d = vals[o[0]].map((x, i) => x - vals[o[1]][i]); const mu = d.reduce((a, x) => a + x, 0) / d.length;
    const sd = Math.sqrt(d.reduce((a, x) => a + (x - mu) ** 2, 0) / d.length / d.length); return mu < 2 * sd + 0.1 * h.bb; }; // 확실 기준(오차 2배 + 빅블라인드 0.1배)에 못 미치면 더 쳐 봄
  for (;;) {
    if (k >= target) { if (target < N * 4 && gap()) target = Math.min(N * 4, target * 2); else break; }
    if (tries >= target * 40) break;
    tries++;
    const rng = seeded(k * 104729 + tries * 7 + 17);
    const hands = sampleOpps(ranges, opps, [...h.players[me].cards, ...h.board], rng);
    if (!hands) continue;
    if (process.env.NOCHK) loose = true;
    if (!loose && tries > N * 10 && k < N / 4) loose = true; // 실전파가 거의 안 하는 행동 기록이면 확인 없이 범위에서만 뽑음
    if (!loose && !consistent(base, me, hands, rng)) { rej++; continue; }
    const used = new Set([...h.players[me].cards, ...h.board, ...Object.values(hands).flat()]);
    const deck = [...Array(52).keys()].filter((c) => !used.has(c));
    for (let i = deck.length - 1; i > 0; i--) { const j = Math.floor(rng() * (i + 1)); [deck[i], deck[j]] = [deck[j], deck[i]]; }
    q.opts.forEach((o, c) => {
      if (o.k === 'fold') { vals[c].push(0); return; }
      const st = clone(base); st.hand.deck = deck.slice();
      for (const p of opps) st.hand.players[p].cards = hands[p].slice();
      const r2 = seeded(k * 977 + 31); // 선택지끼리 같은 난수
      G.applyAction(st, me, o.a.type === 'call' && G.legalActions(st).canCheck ? { type: 'check' } : o.a);
      let guard = 0;
      while (!st.hand.over && guard++ < 300) { const s = st.hand.toAct; G.applyAction(st, s, AI.decide(st, s, LVL, null, r2).action); }
      vals[c].push(st.seats[me].stack - before);
    });
    k++;
  }
  const ev = {}, se = {};
  const fi = q.opts.findIndex((o) => o.k === 'fold');
  q.opts.forEach((o, c) => { const v = vals[c]; ev[o.k] = v.length ? v.reduce((a, x) => a + x, 0) / v.length : null; });
  // 가장 좋은 선택과의 차이 오차(같은 카드로 비교)
  const keys = q.opts.map((o) => o.k), bi = keys.reduce((b, x, i) => (ev[x] > ev[keys[b]] ? i : b), 0);
  q.opts.forEach((o, c) => { if (c === bi) { se[o.k] = 0; return; } const d = vals[bi].map((x, i) => x - vals[c][i]); const m = d.reduce((a, x) => a + x, 0) / d.length; se[o.k] = Math.sqrt(d.reduce((a, x) => a + (x - m) ** 2, 0) / d.length / d.length); });
  out[q.id] = { ev, se, n: k, acc: k / Math.max(1, k + rej), loose };
  done++;
  if (done % 10 === 0) { fs.writeFileSync(outF, JSON.stringify(out)); console.log(done, '/', qs.length, Math.round((Date.now() - t0) / 1000) + 's'); }
}
fs.writeFileSync(outF, JSON.stringify(out)); console.log('끝', done);
