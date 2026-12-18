import sys, itertools, collections
rows=[]
for f in sys.argv[1:]:
    for l in open(f):
        if not l.startswith('TPL '): continue
        a,wh=l.rstrip('\n').split(' | ')
        t=a.split(); P=int(t[3]); W=int(t[5]); lines=int(t[7])
        rec=' '.join(t[8:])
        cells=[]; 
        for w in t[8:-2]: cells+= [int(x) for x in w[1:].split(',')]
        occ=frozenset(cells); hold=t[-1]
        wb=int(''.join(wh[i:i+16][::1] for i in range(0,len(wh),16)) or '0',16)  # placeholder
        # decode little-endian words: word i holds orders 64i..64i+63
        bits=0
        for i in range(0,len(wh),16): bits|=int(wh[i:i+16],16)<<(64*(i//16))
        rows.append((occ,hold,P,lines,rec,bits))
G={}
for occ,hold,P,lines,rec,bits in rows:
    k=(occ,hold)
    if k in G: G[k]['W']|=bits; G[k]['recs'].append(rec)
    else: G[k]={'P':P,'W':bits,'lines':lines,'recs':[rec]}
T=list(G.values())
print('templates',len(T),'recipes',len(rows))
N=5040
def val(sel):
    best=[0]*N
    for t in sel:
        w=t['W']; p=t['P']
        for a in range(N):
            if w>>a&1 and p>best[a]: best[a]=p
    return sum(best)/N/N, sum(1 for b in best if b>0)
# greedy
sel=[]
cur=[0]*N
for k in range(1,9):
    bestg=None
    for t in T:
        if t in sel: continue
        w=t['W'];p=t['P']; g=0
        x=w; a=0
        while x:
            if x&1 and p>cur[a]: g+=p-cur[a]
            x>>=1; a+=1
        if bestg is None or g>bestg[0]: bestg=(g,t)
    t=bestg[1]; sel.append(t)
    w=t['W']
    for a in range(N):
        if w>>a&1 and t['P']>cur[a]: cur[a]=t['P']
    print(f"k={k} value {sum(cur)/N/N:.4f} covered {sum(1 for c in cur if c>0)}/{N}  +P {t['P']} W {bin(t['W']).count('1')} lines {t['lines']} | {t['recs'][0]}")
