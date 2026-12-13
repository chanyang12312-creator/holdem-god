// 시트 앤 고 대결: node match.js <A레벨> <B레벨> <인원> <판 수> <시드>
const { require: R } = require('./mods.js');
const G = R('./game'), AI = R('./ai');
const [A, B, np, N, seed0] = [process.argv[2], process.argv[3], +process.argv[4], +process.argv[5], +(process.argv[6] || 1)];
let s = seed0 >>> 0 || 1; const rng = () => { s ^= s << 13; s >>>= 0; s ^= s >> 17; s ^= s << 5; s >>>= 0; return s / 4294967296; };
const res = { [A]: 0, [B]: 0 }, place = { [A]: 0, [B]: 0 }; let hands = 0, errs = 0;
const st6 = {}; // 실전파 통계: 자리별 참여·레이즈
for (let t = 0; t < N; t++) {
  const lv = Array.from({ length: np }, (_, i) => ((i + t) % 2 === 0 ? A : B));
  const st = G.createTournament(lv.map((l, i) => ({ id: 'p' + i, name: l })), { startingStack: 15000 });
  st.button = t % np;
  const mem = lv.map(() => AI.newMemory());
  let lvl = 0, hn = 0;
  while (st.seats.filter((x) => !x.out).length > 1 && hn < 600) {
    lvl = Math.floor(hn / 20); G.startHand(st, { level: lvl, rng }); hn++; hands++;
    let guard = 0;
    while (!st.hand.over && guard++ < 200) {
      const L = G.legalActions(st); const me = L.seat;
      let a;
      try { a = AI.decide(st, me, lv[me], mem[me], rng).action; } catch (e) { errs++; if (errs < 4) console.error(lv[me], e.stack.split('\n').slice(0, 3).join(' | ')); a = G.timeoutAction(st); }
      try { G.applyAction(st, me, a); } catch (e) { errs++; if (errs < 4) console.error('illegal', lv[me], JSON.stringify(a), e.message); G.applyAction(st, me, G.timeoutAction(st)); }
    }
    for (let i = 0; i < np; i++) if (st.seats[i] && !st.seats[i].out) { try { AI.learn(mem[i], st, i); } catch (e) {} }
  }
  const win = st.seats.findIndex((x) => !x.out);
  res[lv[win]]++;
  st.seats.forEach((x, i) => { place[lv[i]] += x.out ? x.place : 1; });
}
console.log(JSON.stringify({ A, B, np, N, wins: res, avgPlace: { [A]: (place[A] / (N * np / 2)).toFixed(2), [B]: (place[B] / (N * np / 2)).toFixed(2) }, hands, errs }));
