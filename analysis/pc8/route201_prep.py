import json,subprocess,os
def bits(wh):
    b=0
    for i in range(0,len(wh),16): b|=int(wh[i:i+16],16)<<(64*(i//16))
    return b
T=[];cur=None
for l in open('/tmp/tpl/pat.txt'):
    if l.startswith('TEMPLATE'):
        rec=l.split(None,5)[5].strip(); cur={'rec':rec,'pats':[]}; T.append(cur)
    elif l.startswith('PAT'):
        a,wh=l.rstrip().split(' | '); t=a.split()
        cur['pats'].append({'n':int(t[1]),'W':int(t[3]),'a3':int(t[5]),'rec':' '.join(t[6:]),'bits':bits(wh)})
out=[]
for tp in T:
    u=0
    for p in tp['pats']: u|=p['bits']
    left=u; ch=[]
    while left:
        b=max(tp['pats'],key=lambda p:bin(p['bits']&left).count('1')); g=bin(b['bits']&left).count('1'); left&=~b['bits']
        ch.append(dict(rec=b['rec'],a3=b['a3'],W=b['W'],gain=g,cum=bin(u&~left).count('1')))
    out.append({'rec':tp['rec'],'P':bin(u).count('1'),'chosen':ch})
with open('/tmp/route201/w.txt','w') as f:
    for tp in out:
        r=tp['rec'].rsplit(' hold',1)[0]+' hold '+tp['rec'].rsplit('hold ',1)[1]
        f.write(f"RECIPE {tp['rec']} | {' '.join(str(c['a3']) for c in tp['chosen'])}\n")
env=dict(os.environ,START_HEX='201e27f8df7:T',NOATK='1',TPLW='/tmp/route201/w.txt',MC_BUDGET='20000000')
res=subprocess.run(['/home/user/tetrio-replay-report/pipeline/sim/pc8-rs/target/release/pc8'],env=env,capture_output=True,text=True).stdout.strip().split('\n')
i=0
for tp in out:
    for c in tp['chosen']:
        l=res[i]; i+=1; assert l.split()[2]==str(c['a3']); c['wit']=l
json.dump(out,open('/tmp/route201/data.json','w'),indent=1)
print([ (tp['P'],len(tp['chosen'])) for tp in out])
