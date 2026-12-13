import sys, json, time, subprocess, collections
sys.path.insert(0, '/home/claude/tools')
from stdgrade import load_orig
Q = '/home/claude/holdem-god/public/quiz/'
std = {}; [std.update(json.load(open(f'/home/claude/tools/std_{i}.json'))) for i in (0, 1)]
real = {}
if '--real' in sys.argv: [real.update(json.load(open(f'/home/claude/sim/real_{i}.json'))) for i in (0, 1)]
files = collections.defaultdict(list); c = collections.Counter()
for q in load_orig():
    f = q.pop('_file')
    s = std.get(q['id']); r = real.get(q['id'])
    if s and 'ev' in s:
        for o in q['opts']:
            v = s['ev'].get(o['k']); o['evS'] = None if v is None else round(v)
        ok = [o for o in q['opts'] if o['evS'] is not None]
        q['bestB'] = q['best']; q['best'] = max(ok, key=lambda o: o['evS'])['k']; q['basis'] = 'std'; c['std'] += 1
    else: q['basis'] = 'bot'; c['bot'] += 1
    if r and r['n'] > 0:
        for o in q['opts']:
            v = r['ev'].get(o['k'])
            if v is not None: o['evR'] = round(v); o['seR'] = round(r['se'].get(o['k'], 0))
        c['real'] += 1
    files[f].append(q)
for f, qs in files.items(): open(Q + f, 'w').write(json.dumps(qs, ensure_ascii=False, separators=(',', ':')))
idx = json.load(open(Q + 'index.json')); idx['v'] = int(time.time() * 1000); open(Q + 'index.json', 'w').write(json.dumps(idx, separators=(',', ':')))
print(c, sum(len(v) for v in files.values()))
