# 확실한 문제만: 세 기준(표준·학습 봇·실전파) 정답이 모두 같고, 각 기준에서 1·2등 차이 ≥ 오차×2 + 빅블라인드×0.1
import json, glob, time, collections
Q = '/home/claude/holdem-god/public/quiz/'
bot = {}; [bot.update(json.load(open(f'/home/claude/sim/bot_{i}.json'))) for i in (0, 1)]
import subprocess
allq = []  # 거르기 전 전체(c6ad19c)
for f in subprocess.run(['git', '-C', '/home/claude/holdem-god', 'ls-tree', '--name-only', 'c6ad19c', 'public/quiz/'], capture_output=True, text=True).stdout.split():
    if 'index' not in f: allq += json.loads(subprocess.run(['git', '-C', '/home/claude/holdem-god', 'show', 'c6ad19c:' + f], capture_output=True, text=True).stdout)
c = collections.Counter(); keep = collections.defaultdict(list)
def clear(o, k, sek, bb):
    v = [x for x in o if isinstance(x.get(k), (int, float))]
    if len(v) < 2: return None
    v = sorted(v, key=lambda x: -x[k]); top = v[0]
    return top['k'] if all(top[k] - x[k] >= (2 * x.get(sek, 0) if sek else 0) + 0.1 * bb for x in v[1:]) else False
for q in allq:  # (가) 정답 판정 기준 하나만 확실하면 남김: 프리플랍=표준, 플랍 이후=학습 봇(다시 계산한 값)
    b = bot.get(q['id']); o = q['opts']; bb = q['st']['hand']['bb']
    for x in o:
        x.pop('ev', None)  # 예전 학습 봇 값은 믿기 어려워서 뺌
        if b and b['n'] and b['ev'].get(x['k']) is not None: x['ev'] = round(b['ev'][x['k']]); x['seB'] = round(b['se'].get(x['k'], 0))
    s = clear(o, 'evS', None, bb)
    if q['street'] == 'preflop' and s is not None:
        if not s: c['표준 차이 작음'] += 1; continue
        q['best'] = s; q['basis'] = 'std'
    else:
        t = clear(o, 'ev', 'seB', bb)
        if not t: c['학습 봇 차이 작음/계산 없음'] += 1; continue
        q['best'] = t; q['basis'] = 'bot'
    q.pop('bestB', None); keep[q['diff']].append(q); c['남음'] += 1
idx = {'v': int(time.time() * 1000)}
for f in glob.glob(Q + '*-*.json'):
    import os; os.remove(f)
for d in ('easy', 'mid', 'hard'):
    qs = keep[d]; n = (len(qs) + 99) // 100; idx[d] = n
    for i in range(n): open(Q + f'{d}-{i}.json', 'w').write(json.dumps(qs[i * 100:(i + 1) * 100], ensure_ascii=False, separators=(',', ':')))
open(Q + 'index.json', 'w').write(json.dumps({'easy': idx['easy'], 'mid': idx['mid'], 'hard': idx['hard'], 'v': idx['v']}, separators=(',', ':')))
print(c, {d: len(keep[d]) for d in keep}, sum(1 for d in keep for q in keep[d] if q['street'] == 'preflop'), '프리플랍')
