# compile a chosen template set into a human decision list of precedence rules, exact over 5040 bag-2 orders
import itertools, sys
K='IOTSZJL'
def perms():
    out=[]
    def r(p,rest):
        if not rest: out.append(p[:]); return
        for i in range(len(rest)):
            c=rest.pop(i); p.append(c); r(p,rest); p.pop(); rest.insert(i,c)
    r([],list(K)); return out
PM=perms(); N=5040
POS=[{c:i for i,c in enumerate(p)} for p in PM]
PAIRS=[(a,b) for a in K for b in K if a!=b]
PM_MASK={pr: sum(1<<o for o in range(N) if POS[o][pr[0]]<POS[o][pr[1]]) for pr in PAIRS}
ALL=(1<<N)-1
def conj(c):
    m=ALL
    for pr in c: m&=PM_MASK[pr]
    return m
def compile_rules(sel, maxlen=3, maxrules=4):
    """sel: list of dicts with P, W (bitmask). returns steps [(template idx, [rules]), ...], value"""
    order=sorted(range(len(sel)), key=lambda i:-sel[i]['P'])
    U=ALL; steps=[]; got=[0]*N
    cands=[()]+[(p,) for p in PAIRS]+[c for c in itertools.combinations(PAIRS,2)]
    if maxlen>=3: cands+= [c for c in itertools.combinations(PAIRS,3)]
    cm={c:conj(c) for c in cands}
    for i in order:
        W=sel[i]['W']; rules=[]
        for _ in range(maxrules):
            best=None
            for c,m in cm.items():
                mu=m&U
                if not mu or mu&~W: continue
                n=bin(mu).count('1')
                if best is None or n>best[0] or (n==best[0] and len(c)<len(best[1])): best=(n,c,mu)
            if best is None or best[0]==0: break
            rules.append((best[1],best[0])); U&=~best[2]
            for o in range(N):
                if best[2]>>o&1: got[o]=sel[i]['P']
        steps.append((i,rules))
    return steps, sum(got)/N/N, bin(U).count('1')
