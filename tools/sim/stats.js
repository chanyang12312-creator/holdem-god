const { require: R } = require('./mods.js');
const G = R('./game'), AI = R('./ai');
const [A, B, N, seed0] = [process.argv[2], process.argv[3], +process.argv[4], +process.argv[5]];
let s = seed0 >>> 0 || 1; const rng = () => { s ^= s << 13; s >>>= 0; s ^= s >> 17; s ^= s << 5; s >>>= 0; return s / 4294967296; };
const net = {}; const add = (k, v) => { net[k] = net[k] || [0, 0]; net[k][0] += v; net[k][1]++; };
const cnt = {}; const c = (k) => (cnt[k] = (cnt[k] || 0) + 1);
for (let t = 0; t < N; t++) {
  const lv = [t % 2 ? A : B, t % 2 ? B : A];
  const st = G.createTournament(lv.map((l, i) => ({ id: 'p' + i, name: l })), { startingStack: 15000 });
  const mem = lv.map(() => AI.newMemory()); let hn = 0;
  while (st.seats.filter((x) => !x.out).length > 1 && hn < 600) {
    G.startHand(st, { level: Math.floor(hn / 20), rng }); hn++;
    const a0 = lv.indexOf(A), before = st.seats[a0].stack + st.hand.players[a0].committed, bbs = Math.min(...st.hand.startStacks) / st.hand.bb;
    while (!st.hand.over) {
      const L = G.legalActions(st), me = L.seat; const a = AI.decide(st, me, lv[me], mem[me], rng).action;
      if (me === a0) { const k = st.hand.street + (L.toCall ? ':facing' : ':open') + ':' + a.type; c(k); }
      G.applyAction(st, me, a);
    }
    const h = st.hand, d = st.seats[a0].stack - before;
    const lastStreet = h.board.length === 0 ? 'pre' : h.board.length === 3 ? 'flop' : h.board.length === 4 ? 'turn' : 'river';
    const dep = bbs <= 15 ? 'short' : bbs <= 40 ? 'mid' : 'deep';
    add(dep + ':' + (h.result && h.result.showdown ? 'showdown' : 'nosd') + ':' + lastStreet, d / h.bb);
    for (let i = 0; i < 2; i++) if (!st.seats[i].out) AI.learn(mem[i], st, i);
  }
}
for (const [k, v] of Object.entries(net).sort()) console.log(k.padEnd(26), 'BB합', v[0].toFixed(0).padStart(7), '핸드', v[1], '핸드당', (v[0] / v[1]).toFixed(2));
console.log(Object.entries(cnt).sort().map(([k, v]) => k + '=' + v).join('  '));
