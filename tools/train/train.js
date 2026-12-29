// 자가 학습(매일 자동): AI끼리 같은 카드로 두 번 쳐서(새 설정 / 지금 설정) 새 설정이 확실히 이길 때만 바꿈
// 실행: node tools/train/train.js [분] [코어 수]   → public/ai/self.json 갱신
// 학습하는 것: 초고수(god)의 숫자 손잡이(언제 들어갈지, 얼마나 크게 칠지, 콜 기준 등)를 인원(2~10명)마다 따로
'use strict';
const fs = require('fs'), path = require('path'), os = require('os');
const { Worker, isMainThread, parentPort, workerData } = require('worker_threads');
const ROOT = path.join(__dirname, '..', '..'), HTML = path.join(ROOT, 'public', 'index.html'), OUT = path.join(ROOT, 'public', 'ai', 'self.json');

// 손잡이: [이름, 기본값, 최소, 최대, 한 번에 움직이는 폭]
const COMMON = [['ra', 0.9, 0.4, 1.5, 0.12], ['K', 220, 120, 360, 30], ['R', 40, 15, 80, 8], ['calW', 3, 1, 8, 1], ['penK', 2, 1, 3.5, 0.3], ['mixW', 0.03, 0, 0.1, 0.015]];
const MULTI = [['mOpen', 1, 0.6, 1.6, 0.1], ['mOpenSz', 2.5, 2, 3.5, 0.2], ['m3b', 0.95, 0.9, 0.99, 0.01], ['mCallK', 1, 0.7, 1.3, 0.06], ['mVal', 1.45, 1.1, 2.2, 0.1], ['mBetF', 0.6, 0.35, 1, 0.08], ['mRaiseR', 2, 1.5, 3, 0.15], ['mBehind', 0.15, 0, 0.4, 0.04], ['open', 0.82, 0.6, 1, 0.04]];
const HU = [['nashShort', 12, 8, 16, 1], ['cfrMin', 50, 30, 70, 5]];
const SPEC = (n) => (n === 2 ? [...COMMON, ...HU] : [...COMMON, ...MULTI]);
const SIZES = [2, 3, 4, 5, 6, 7, 8, 9, 10];
const BLOCK = 30; // 한 묶음 핸드 수(같은 상대 기억을 이어 감)
const RULE = { z: 3, minHands: (n) => (n === 2 ? 3000 : 6000), maxHands: (n) => (n === 2 ? 20000 : 40000) }; // 교체 기준

function defaults(n) { const p = {}; for (const [k, v] of SPEC(n)) p[k] = v; return p; }
function rngOf(seed) { let s = seed >>> 0 || 1; return () => { s = (s * 1664525 + 1013904223) >>> 0; return s / 4294967296; }; }
function propose(n, cur, rnd) { // 손잡이 1~3개를 조금 움직인 새 설정
  const spec = SPEC(n), p = { ...cur }, k = 1 + Math.floor(rnd() * 3), moved = [];
  for (let t = 0; t < k; t++) {
    const [name, , lo, hi, step] = spec[Math.floor(rnd() * spec.length)];
    const g = (rnd() + rnd() + rnd() - 1.5) * 1.4; // 대략 정규분포
    let v = (p[name] === undefined ? defaults(n)[name] : p[name]) + g * step;
    v = Math.min(hi, Math.max(lo, v)); v = Math.abs(step) >= 1 ? Math.round(v) : Math.round(v * 1000) / 1000;
    p[name] = v; moved.push(name);
  }
  return { p, moved: [...new Set(moved)] };
}

// ── 한 묶음: 같은 카드·같은 상대로 '새 설정'과 '지금 설정'을 각각 쳐서 차이(빅블라인드)를 냄 ──
function makeEngine() {
  const L = fs.readFileSync(HTML, 'utf8').split('\n');
  const S = L.findIndex((l) => l.startsWith('const __m={}')), E = L.findIndex((l, i) => i > S && l === '{');
  if (S < 0 || E < 0) throw new Error('엔진 모듈을 못 찾음');
  const req = new Function('window', 'document', 'localStorage', L.slice(S, E).join('\n') + '\nreturn require;')({}, undefined, undefined);
  return { G: req('./game'), AI: req('./ai') };
}
function playBlock(eng, n, candP, curP, seed) {
  const { G, AI } = eng, r0 = rngOf(seed);
  AI.LEVELS.__cand = { ...AI.LEVELS.god, ...candP }; AI.LEVELS.__cur = { ...AI.LEVELS.god, ...curP };
  const POOL = ['__cur', '__cur', 'god', 'god', 'real', 'pro']; // 상대: 지금 설정·초고수·실전파·고수 섞어서(자기 자신만 이기는 쪽으로 치우치지 않게)
  const me = Math.floor(r0() * n), opp = Array.from({ length: n }, (_, i) => (i === me ? null : POOL[Math.floor(r0() * POOL.length)]));
  const bbs = [10, 15, 25, 40, 60, 100, 150][Math.floor(r0() * 7)], b0 = Math.floor(r0() * n);
  const seeds = Array.from({ length: BLOCK }, () => Math.floor(r0() * 4294967296));
  const res = [];
  for (const mine of ['__cand', '__cur']) {
    const mems = Array.from({ length: n }, () => AI.newMemory()); let tot = 0;
    for (let k = 0; k < BLOCK; k++) {
      const st = G.createTournament(Array.from({ length: n }, (_, i) => ({ id: 'p' + i, name: 'p' + i })), { startingStack: bbs * 200 });
      st.button = (b0 + k) % n; const dr = rngOf(seeds[k]), ar = rngOf(seeds[k] ^ 0x9e3779b9);
      G.startHand(st, { level: 0, rng: dr });
      const before = st.seats[me].stack + st.hand.players[me].committed; let guard = 0;
      while (!st.hand.over && guard++ < 400) { const s = st.hand.toAct; G.applyAction(st, s, AI.decide(st, s, s === me ? mine : opp[s], mems[s], ar).action); }
      for (let s = 0; s < n; s++) AI.learn(mems[s], st, s);
      tot += (st.seats[me].stack - before) / st.hand.bb;
    }
    res.push(tot);
  }
  return { d: (res[0] - res[1]) / BLOCK, hands: BLOCK }; // 핸드당 빅블라인드 차이(+면 새 설정이 더 벌었음)
}

// ── 한 인원 학습: 시간 동안 후보를 시험하고, 기준을 넘으면 교체 ──
function trainSize(eng, n, state, ms, seed) {
  const rnd = rngOf(seed), end = Date.now() + ms, log = [];
  const st = state || { cur: defaults(n), cand: null, gen: 0, hands: 0, tried: 0 };
  st.cur = { ...defaults(n), ...st.cur };
  while (Date.now() < end) {
    if (!st.cand) { const pr = propose(n, st.cur, rnd); st.cand = { p: pr.p, moved: pr.moved, n: 0, s: 0, q: 0, hands: 0 }; st.tried++; }
    const c = st.cand, b = playBlock(eng, n, c.p, st.cur, Math.floor(rnd() * 4294967296));
    c.n++; c.s += b.d; c.q += b.d * b.d; c.hands += b.hands; st.hands += b.hands * 2;
    const mean = c.s / c.n, sd = Math.sqrt(Math.max(1e-9, c.q / c.n - mean * mean)), z = c.n > 3 ? mean / (sd / Math.sqrt(c.n)) : 0;
    if (c.hands >= RULE.minHands(n) && z >= RULE.z) { // 확실히 이김 → 교체
      log.push({ n, t: new Date().toISOString(), moved: c.moved, gain: +mean.toFixed(4), z: +z.toFixed(2), hands: c.hands, from: pick(st.cur, c.moved), to: pick(c.p, c.moved) });
      st.cur = c.p; st.gen++; st.cand = null;
    } else if (c.hands >= RULE.maxHands(n) || (c.hands >= RULE.minHands(n) / 2 && z <= -1)) st.cand = null; // 못 이김 → 버리고 다음 후보
  }
  return { state: st, log };
}
const pick = (p, ks) => Object.fromEntries(ks.map((k) => [k, p[k]]));

if (!isMainThread) {
  const eng = makeEngine();
  parentPort.on('message', (m) => { if (m === 'stop') process.exit(0); const r = trainSize(eng, m.n, m.state, m.ms, m.seed); parentPort.postMessage({ n: m.n, ...r }); });
} else if (require.main === module) {
  const mins = +(process.argv[2] || 300), cores = +(process.argv[3] || os.cpus().length), SLICE = Math.min(20, Math.max(1, mins / 6)) * 60000;
  const data = fs.existsSync(OUT) ? JSON.parse(fs.readFileSync(OUT, 'utf8')) : { v: 1, sizes: {}, log: [] };
  const end = Date.now() + mins * 60000, queue = [];
  let order = SIZES.slice().sort((a, b) => ((data.sizes[a] || {}).hands || 0) - ((data.sizes[b] || {}).hands || 0)); // 덜 학습한 인원부터
  const busy = new Set();
  const next = () => { for (let t = 0; t < 30; t++) { if (!queue.length) queue.push(...order); const n = queue.shift(); if (!busy.has(n)) { busy.add(n); return n; } } return null; };
  let live = 0, changed = 0;
  const save = () => { data.updated = new Date().toISOString(); data.log = (data.log || []).slice(-200); fs.mkdirSync(path.dirname(OUT), { recursive: true }); fs.writeFileSync(OUT, JSON.stringify(data)); };
  for (let w = 0; w < cores; w++) {
    const wk = new Worker(__filename); live++;
    const give = () => { const left = end - Date.now(); if (left < 30000) { wk.postMessage('stop'); return; } const n = next(); if (n === null) { wk.postMessage('stop'); return; } wk.postMessage({ n, state: data.sizes[n], ms: Math.min(SLICE, left - 10000), seed: (Date.now() ^ (n * 7919) ^ (w << 16)) >>> 0 }); };
    wk.on('message', (r) => { busy.delete(r.n); data.sizes[r.n] = r.state; if (r.log.length) { data.log.push(...r.log); changed += r.log.length; } save(); console.log(new Date().toISOString().slice(11, 19), `${r.n}인`, '세대', r.state.gen, '시험한 후보', r.state.tried, '누적 핸드', r.state.hands, r.log.length ? '교체! ' + JSON.stringify(r.log) : ''); give(); });
    wk.on('exit', () => { if (--live === 0) { save(); console.log('끝. 이번에 바뀐 설정', changed); } });
    give();
  }
}
module.exports = { makeEngine, playBlock, defaults, SPEC };
