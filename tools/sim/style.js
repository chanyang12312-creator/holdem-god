const { require: R } = require('./mods.js');
const G = R('./game'), AI = R('./ai');
const X = process.argv[2], N = +process.argv[3];
let s = 99; const rng = () => { s ^= s << 13; s >>>= 0; s ^= s >> 17; s ^= s << 5; s >>>= 0; return s / 4294967296; };
const fi = {}, cb = [0, 0], ftb = {}; const inc = (o, k, y) => { o[k] = o[k] || [0, 0]; o[k][1]++; if (y) o[k][0]++; };
for (let t = 0; t < N; t++) {
  const lv = [0, 1, 2, 3, 4, 5].map((i) => ((i + t) % 2 ? X : 'god'));
  const st = G.createTournament(lv.map((l, i) => ({ id: 'p' + i, name: l })), { startingStack: 15000 });
  const mem = lv.map(() => AI.newMemory()); let hn = 0;
  while (st.seats.filter((x) => !x.out).length > 1 && hn < 600) {
    G.startHand(st, { level: Math.floor(hn / 20), rng }); hn++;
    const h = st.hand, dealt = h.players.filter(Boolean).length;
    while (!h.over) {
      const L = G.legalActions(st), me = L.seat, a = AI.decide(st, me, lv[me], mem[me], rng).action;
      if (lv[me] === X) {
        const pre = h.log.filter((e) => (e.street || 'preflop') === 'preflop'), vol = pre.filter((e) => e.type === 'raise' || e.type === 'call');
        const bbs = (st.seats[me].stack + h.players[me].committed) / h.bb;
        if (h.street === 'preflop' && !vol.length && L.toCall > 0) {
          const behind = (() => { let n = 0, i = me; for (;;) { i = (i + 1) % h.players.length; if (h.players[i] && !h.players[i].folded) n++; if (i === h.bbSeat) break; } return n; })();
          inc(fi, (dealt === 2 ? 'HU' : '뒤' + behind + '명') + (bbs > 15 ? '' : ' 짧음'), a.type === 'raise');
        }
        if (h.street === 'flop' && L.toCall === 0) { const lr = [...pre].reverse().find((e) => e.type === 'raise'); if (lr && lr.seat === me && !h.log.some((e) => e.street === 'flop' && e.type === 'raise')) { cb[1]++; if (a.type === 'raise') cb[0]++; } }
        if (h.street !== 'preflop' && L.toCall > 0) { const pot = h.players.reduce((x, p) => x + (p ? p.committed : 0), 0) - L.toCall; const sz = L.toCall / Math.max(1, pot); inc(ftb, h.street + (sz > 0.8 ? ' 큰 베팅' : ' 작은 베팅'), a.type === 'fold'); }
      }
      G.applyAction(st, me, a);
    }
    for (let i = 0; i < 6; i++) if (!st.seats[i].out) AI.learn(mem[i], st, i);
  }
}
const f = (o) => Object.entries(o).sort().map(([k, v]) => `${k}: ${(100 * v[0] / v[1]).toFixed(0)}% (${v[1]})`).join(' · ');
console.log('처음 들어갈 때 레이즈 비율 →', f(fi)); console.log('플랍 이어서 베팅(레이즈한 사람) →', (100 * cb[0] / cb[1]).toFixed(0) + '% (' + cb[1] + ')'); console.log('베팅 받고 폴드 비율 →', f(ftb));
