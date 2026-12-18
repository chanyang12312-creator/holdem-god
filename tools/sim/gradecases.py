# 채점 기준 테스트: 누가 봐도 답이 뻔한 프리플랍 장면들이 제대로 채점되는지 (각 장면 3번씩, 씨드 다르게)
import asyncio, json, sys
from playwright.async_api import async_playwright
URL = 'http://localhost:8765/index.html'
JS = r"""
(cases) => {
  const G = require('./game'), SG = require('./simgrade');
  const R = '23456789TJQKA', SU = '♠♥♦♣';
  const C = (s) => R.indexOf(s[0]) * 4 + SU.indexOf(s[1]);
  const out = [];
  for (const cs of cases) for (let rep = 0; rep < cs.reps; rep++) {
    const st = G.createTournament(Array.from({ length: cs.np }, (_, i) => ({ id: 'p' + i, name: 'p' + i })), { startingStack: cs.stack });
    G.startHand(st, { level: 0 });
    const h = st.hand;
    // 앞사람들 행동(pre: 'f' 폴드, 'j' 올인)
    for (const a of cs.pre) { const s = h.toAct, L = G.legalActions(st); G.applyAction(st, s, a === 'f' ? { type: 'fold' } : a === 'j' ? { type: 'raise', to: L.maxRaiseTo } : { type: 'call' }); }
    const me = h.toAct;
    const used = new Set();
    h.players[me].cards = cs.hand.map(C); cs.hand.map(C).forEach((c) => used.add(c));
    // 다른 사람 카드는 겹치지 않게 다시 섞기
    const deck = [...Array(52).keys()].filter((c) => !used.has(c));
    for (let i = deck.length - 1; i > 0; i--) { const j = Math.floor(Math.random() * (i + 1)); [deck[i], deck[j]] = [deck[j], deck[i]]; }
    h.players.forEach((p, i) => { if (p && i !== me) p.cards = [deck.pop(), deck.pop()]; }); h.deck = deck;
    const L = G.legalActions(st);
    const act = cs.act === 'jam' ? { type: 'raise', to: L.maxRaiseTo } : cs.act === 'fold' ? { type: 'fold' } : cs.act === 'call' ? { type: 'call' } : { type: 'raise', to: Math.min(L.maxRaiseTo, cs.to) };
    const t0 = Date.now();
    const job = SG.createJob(st, me, act, { n: 400, seed: (Math.random() * 1e9) | 0 });
    while (!job.step(1e9));
    const g = job.result;
    out.push({ name: cs.name, cat: g.cat, n: g.n, se: g.se, loss: g.loss, best: g.best.type + (g.best.to ? ' ' + g.best.to : ''), ms: Date.now() - t0, opts: g.opts.map((o) => o.a.type + (o.a.to ? o.a.to : '') + ':' + o.ev).join(' ') });
  }
  return out;
}
"""
# want: 허용되는 등급 범위 (0 완벽함 1 좋음 2 일반 3 실수 4 악수)
CASES = [
  dict(name='6인 첫 진입 92o 200BB 올인', np=6, stack=40000, pre=[], hand=['9♠', '2♣'], act='jam', want=[3, 4]),
  dict(name='6인 한 명 폴드 뒤 92o 200BB 올인', np=6, stack=40000, pre=['f'], hand=['9♠', '2♣'], act='jam', want=[3, 4]),
  dict(name='6인 세 명 폴드 뒤(버튼) 92o 200BB 올인', np=6, stack=40000, pre=['f','f','f'], hand=['9♠', '2♣'], act='jam', want=[3, 4]),
  dict(name='6인 첫 진입 72o 200BB 올인', np=6, stack=40000, pre=[], hand=['7♦', '2♣'], act='jam', want=[3, 4]),
  dict(name='6인 첫 진입 92o 폴드', np=6, stack=40000, pre=[], hand=['9♠', '2♣'], act='fold', want=[0, 1]),
  dict(name='6인 첫 진입 AA 600 레이즈', np=6, stack=40000, pre=[], hand=['A♠', 'A♥'], act='raise', to=600, want=[0, 1]),
  dict(name='6인 첫 진입 AA 폴드', np=6, stack=40000, pre=[], hand=['A♠', 'A♥'], act='fold', want=[3, 4]),
  dict(name='6인 앞사람 200BB 올인 · AA 콜', np=6, stack=40000, pre=['j'], hand=['A♠', 'A♥'], act='call', want=[0, 1]),
  dict(name='6인 앞사람 200BB 올인 · 92o 콜', np=6, stack=40000, pre=['j'], hand=['9♠', '2♣'], act='call', want=[3, 4]),
  dict(name='6인 앞사람 200BB 올인 · 92o 폴드', np=6, stack=40000, pre=['j'], hand=['9♠', '2♣'], act='fold', want=[0, 1]),
  dict(name='1:1 버튼 7.5BB K9o 올인', np=2, stack=1500, pre=[], hand=['K♠', '9♣'], act='jam', want=[0, 1]),
  dict(name='6인 첫 진입 K9o 200BB 올인', np=6, stack=40000, pre=[], hand=['K♠', '9♣'], act='jam', want=[3, 4]),
  dict(name='1:1 버튼 12BB A5o 올인', np=2, stack=2400, pre=[], hand=['A♠', '5♣'], act='jam', want=[0, 1]),
  dict(name='1:1 버튼 75BB 72o 올인', np=2, stack=15000, pre=[], hand=['7♠', '2♣'], act='jam', want=[3, 4]),
]
ONLY = sys.argv[2] if len(sys.argv) > 2 else None
async def main():
  reps = int(sys.argv[1]) if len(sys.argv) > 1 else 3
  global CASES
  if ONLY: CASES = [c for c in CASES if ONLY in c['name']]
  for c in CASES: c['reps'] = reps
  async with async_playwright() as p:
    b = await p.chromium.launch(); pg = await b.new_page()
    await pg.goto(URL); await pg.wait_for_timeout(500)
    res = await pg.evaluate(JS, CASES)
    G = ['완벽함', '좋음', '일반', '실수', '악수']; bad = 0
    for c in CASES:
      rs = [r for r in res if r['name'] == c['name']]
      ok = all(r['cat'] in c['want'] for r in rs); bad += not ok
      print(('통과' if ok else '실패'), c['name'], '→', ', '.join(G[r['cat']] for r in rs), '| 시뮬', '/'.join(str(r['n']) for r in rs), '| 최고', rs[0]['best'], '| 걸린 ms', max(r['ms'] for r in rs))
      if not ok:
        for r in rs: print('     ', r)
    print('실패', bad, '/', len(CASES)); await b.close()
asyncio.run(main())
