import json,sys,numpy as np; sys.path.insert(0,'.'); from nash import *
s=open('/home/claude/holdem-god/public/index.html').read().split('\n')[1334]
PFc=json.loads(s[s.index('={')+1:s.rindex('}')+1])['classes']
def mycid(h,l,t): return h*13+h if t==0 else (h*13+l if t==1 else l*13+h)
order=[mycid(*c) for c in PFc]
tab=[]; gains=[]
for k in range(1,6):
    row=[]
    for bbs in range(2,16):
        T=[bbs*200]*(k+1)
        p=[100,200] if k==1 else [0]*(k-1)+[100,200]
        sol=solve(T,p,iters=2000); gains.append(max(sol['gain']))
        row.append([round(float(sol['push'][o]),2) for o in order])
        print(k,bbs,'%.1f%%'%pct(sol['push']),file=sys.stderr)
    tab.append(row)
json.dump(tab,open('push6.json','w'),separators=(',',':'))
print('max remaining gain (chips at bb=200):',max(gains))
