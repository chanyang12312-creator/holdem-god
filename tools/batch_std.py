import sys, json, time; sys.path.insert(0, '/home/claude/tools')
from stdgrade import *
W_ID, NW = int(sys.argv[1]), int(sys.argv[2])
qs = [q for q in load_orig() if q['street'] == 'preflop']
groups = {}
for q in qs:
    s, why = setup(q)
    if s: groups.setdefault(s['key'], []).append(q)
keys = sorted(groups, key=lambda k: -len(k[0]))  # 큰 나무부터
mine = [k for i, k in enumerate(keys) if i % NW == W_ID]
out = {}; t0 = time.time()
for j, k in enumerate(mine):
    for q in groups[k]:
        try:
            g, why = grade(q)
            out[q['id']] = g if g else {'skip': why}
        except Exception as e:
            out[q['id']] = {'skip': 'error ' + str(e)[:80]}
    CACHE.clear()
    if j % 10 == 0 or j == len(mine) - 1:
        json.dump(out, open(f'/home/claude/tools/std_{W_ID}.json', 'w'))
        print(j + 1, '/', len(mine), 'trees', round(time.time() - t0), 's', flush=True)
