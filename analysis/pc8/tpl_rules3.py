import sys,pickle
T=pickle.load(open(sys.argv[1],'rb')); k=int(sys.argv[2])
N=5040
# greedy selection (same as cover.py)
cur=[0]*N; sel=[]
for _ in range(k):
    best=None
    for t in T:
        if t in sel: continue
        w=t['W'];p=t['P'];g=0;x=w;a=0
        while x:
            if x&1 and p>cur[a]: g+=p-cur[a]
            x>>=1;a+=1
        if best is None or g>best[0]: best=(g,t)
    t=best[1]; sel.append(t)
    for a in range(N):
        if t['W']>>a&1 and t['P']>cur[a]: cur[a]=t['P']
print('exact',sum(cur)/N/N)
ns={}; exec(open('/tmp/tpl/s/rules.py').read(),ns)
steps,v,left=ns['compile_rules'](sel,maxlen=3,maxrules=4)
print('rule3 value',round(v,4),'undecided',left)
for i,rules in steps: print('  P',sel[i]['P'],[(r,n) for r,n in rules])
