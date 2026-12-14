// (가) 뻔한 폴드 빼기: 아무도 안 들어간 상황(레이즈·콜 없음)에서 시작 패가 상위 50% 밖이고 정답이 폴드인 문제
const fs = require('fs'), path = require('path');
const { require: R } = require('./mods.js'); const AI = R('./ai'), RANK6 = R('./rank6.json');
const Q = '/home/claude/holdem-god/public/quiz/';
const files = fs.readdirSync(Q).filter((f) => /^(easy|mid|hard)-\d+\.json$/.test(f));
const keep = { easy: [], mid: [], hard: [] }; let cut = 0, total = 0; const ex = [];
for (const f of files) for (const q of JSON.parse(fs.readFileSync(Q + f))) {
  total++;
  const h = q.st.hand, me = h.toAct, c = h.players[me].cards, k = AI.classOf(c[0], c[1]);
  const top = Math.max(1, Math.round((q.np === 6 ? RANK6[k] : 1 - AI.CLASS_PCT[k]) * 100));
  const vol = h.log.filter((e) => e.type === 'raise' || e.type === 'call');
  if (q.street === 'preflop' && !vol.length && q.best === 'fold' && top > 50) { cut++; if (ex.length < 5) ex.push(q.id + ' 상위' + top + '%'); continue; }
  keep[q.diff].push(q);
}
for (const f of files) fs.unlinkSync(Q + f);
const idx = { v: Date.now() };
for (const d of ['easy', 'mid', 'hard']) { const qs = keep[d]; idx[d] = Math.ceil(qs.length / 100); for (let i = 0; i < idx[d]; i++) fs.writeFileSync(Q + `${d}-${i}.json`, JSON.stringify(qs.slice(i * 100, i * 100 + 100))); }
fs.writeFileSync(Q + 'index.json', JSON.stringify({ easy: idx.easy, mid: idx.mid, hard: idx.hard, v: idx.v }));
console.log('전체', total, '뺀 문제', cut, '남음', total - cut, { easy: keep.easy.length, mid: keep.mid.length, hard: keep.hard.length }, ex);
