# 확실한 문제만: 세 기준(표준·학습 봇·실전파) 정답이 모두 같고, 각 기준에서 1·2등 차이 ≥ 오차×2 + 빅블라인드×0.1
import json, glob, time, collections
Q = '/home/claude/holdem-god/public/quiz/'
bot = {}; [bot.update(json.load(open(f'/home/claude/sim/bot_{i}.json'))) for i in (0, 1)]
allq = []
for f in sorted(glob.glob(Q + '*-*.json')): allq += json.load(open(f))
c = collections.Counter(); keep = collections.defaultdict(list)
def clear(o, k, sek, bb):
    v = [x for x in o if isinstance(x.get(k), (int, float))]
    if len(v) < 2: return None
    v = sorted(v, key=lambda x: -x[k]); top = v[0]
    return top['k'] if all(top[k] - x[k] >= (2 * x.get(sek, 0) if sek else 0) + 0.1 * bb for x in v[1:]) else False
for q in allq:
    b = bot.get(q['id']); o = q['opts']; bb = q['st']['hand']['bb']
    if not b or not b['n']: c['후보 아님'] += 1; continue
    for x in o:
        v = b['ev'].get(x['k'])
        if v is None: break
        x['ev'] = round(v); x['seB'] = round(b['se'].get(x['k'], 0))
    else:
        s = clear(o, 'evS', None, bb); r = clear(o, 'evR', 'seR', bb); t = clear(o, 'ev', 'seB', bb)
        if s is False or r is False or t is False: c['차이 작음'] += 1; continue
        if r != t or (s is not None and s != t): c['기준끼리 다름'] += 1; continue
        q['best'] = t; q['basis'] = 'std' if s is not None else 'bot'; q.pop('bestB', None)
        keep[q['diff']].append(q); c['남음'] += 1; continue
    c['계산 없음'] += 1
idx = {'v': int(time.time() * 1000)}
for f in glob.glob(Q + '*-*.json'):
    import os; os.remove(f)
for d in ('easy', 'mid', 'hard'):
    qs = keep[d]; n = (len(qs) + 99) // 100; idx[d] = n
    for i in range(n): open(Q + f'{d}-{i}.json', 'w').write(json.dumps(qs[i * 100:(i + 1) * 100], ensure_ascii=False, separators=(',', ':')))
open(Q + 'index.json', 'w').write(json.dumps({'easy': idx['easy'], 'mid': idx['mid'], 'hard': idx['hard'], 'v': idx['v']}, separators=(',', ':')))
print(c, {d: len(keep[d]) for d in keep}, sum(1 for d in keep for q in keep[d] if q['street'] == 'preflop'), '프리플랍')
