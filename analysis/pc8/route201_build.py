import json,sys,html,os
sys.path.insert(0,'/tmp/pc8/demo4/s')
from lib6 import b1grid, svg
D=json.load(open('/tmp/route201/data.json'))
o=int('201e27f8df7',16); B=[(o>>(10*y))&0x3ff for y in range(8)]
B1=b1grid(B)
cells1={}
for r in range(8):
    for c in range(10):
        if B1[r][c]: cells1.setdefault(B1[r][c],[]).append(r*10+c)
B1ORDER=['I','L','J','O','Z','S']
def clearfull(g):
    full=[r for r in range(8) if all(g[r])]
    return [g[r] for r in range(8) if r not in full]+[[None]*10 for _ in full], full
def enc(g,new): return [''.join((g[r][c] or '.') for c in range(10)) for r in range(8)], [r*10+c for r,c in new]
def game(trec, wit, mirror=False):
    fr=[]; g=[[None]*10 for _ in range(8)]
    fr.append((enc(g,[]),[], '開始：空盤，T 會留喺 hold'))
    for p in B1ORDER:
        new=[]
        for x in cells1[p]: r,c=divmod(x,10); g[r][c]=p; new.append((r,c))
        fr.append((enc(g,new),[], f'第 1 巡：{p}'))
    fr[-1]=(fr[-1][0],[],fr[-1][2]+'（T 喺 hold）')
    alive=list(range(8))
    toks=trec.split(); hold=toks[-1]
    for w in toks[:-2]:
        p=w[0]; new=[]
        for x in map(int,w[1:].split(',')):
            r,c=divmod(x,10); cr=alive.index(r); assert g[cr][c] is None; g[cr][c]=p; new.append((cr,c))
        snap=[row[:] for row in g]; g,full=clearfull(g)
        for f in sorted(full,reverse=True): alive.pop(f)
        fr.append((enc(snap,new),full, f'第 2 巡：{p}'+(f'，清 {len(full)} 行' if full else '')))
    t=wit.split()
    for w in t[4:]:
        if w[0]=='H': continue
        p=w[0]; cs,ln=w[1:].split('/'); new=[]
        for x in map(int,cs.split(',')): r,c=divmod(x,10); assert g[r][c] is None; g[r][c]=p; new.append((r,c))
        snap=[row[:] for row in g]; g,full=clearfull(g); assert len(full)==int(ln)
        e=all(v is None for row in g for v in row)
        fr.append((enc(snap,new),full, f'第 3 巡：{p}'+(f'，清 {len(full)} 行' if full else '')+('，全消！' if e else '')))
    assert e
    return [{'g':f[0][0],'n':f[0][1],'f':f[1],'c':f[2]} for f in fr]
def board_after(trec):
    g=b1grid(B); new=[]
    for w in trec.split()[:-2]:
        p=w[0]
        for x in map(int,w[1:].split(',')): r,c=divmod(x,10); g[r][c]=p; new.append((r,c))
    full=[r for r in range(8) if all(g[r])]
    return g,new,full
def pat_board(trec,wit):
    fr=game(trec,wit); last=fr[13]  # board after bag 2 (frame 13 is last bag-2 lock); rebuild state after clears
    # replay to get state at start of bag 3 and union of bag-3 cells (current frame of start)
    g=[[None]*10 for _ in range(8)]
    return None
demos=[]
names=['A','B']
for ti,tp in enumerate(D):
    for pi,c in enumerate(tp['chosen']):
        demos.append({'id':f'{names[ti]}{pi+1}','t':names[ti],'seq':c['wit'].split()[3],'frames':game(tp['rec'],c['wit'])})
json.dump(demos,open('/tmp/route201/demos.json','w'))
print(len(demos), sum(len(d['frames']) for d in demos))

def start3(trec):
    g=b1grid(B); alive=list(range(8))
    for w in trec.split()[:-2]:
        p=w[0]
        for x in map(int,w[1:].split(',')): r,c=divmod(x,10); g[alive.index(r)][c]=p
        g,full=clearfull(g)
        for f in sorted(full,reverse=True): alive.pop(f)
    return g
def patfig(trec,prec):
    g=[[('G' if v else None) for v in row] for row in start3(trec)]; new=[]
    for w in prec.split()[:-2]:
        p=w[0]
        for x in map(int,w[1:].split(',')): r,c=divmod(x,10); assert g[r][c] is None; g[r][c]=p; new.append((r,c))
    assert all(all(row) for row in g[:max(r for r,_ in new)+1]), 'pattern does not fill'
    return svg(g,new,[],s=14)
COND1='bag 1 嘅 L 早過 T，或者 L 早過 S → 正向；否則 J 早過 Z，或者 J 早過 T → 左右反轉（J↔L、S↔Z）'
COND2='bag 2 嘅 T 早過 Z、或者早過 J、或者同時早過 O 同 S → 形 A；否則 → 形 B'
def esc(s): return html.escape(s)
g1=b1grid(B); m1=[[None]*10 for _ in range(8)]
mir={'J':'L','L':'J','S':'Z','Z':'S'}
for r in range(8):
    for c in range(10):
        if g1[r][c]: m1[r][9-c]=mir.get(g1[r][c],g1[r][c])
parts=[]
parts.append(f'''<header><p class="eyebrow">solver 構造 · 唔屬於信任鏈</p><h1>201e27 全路線（8 行全消，未經證明）</h1>
<p class="lead">盲搜搵出嚟嘅 8 行全消開局 <code>201e27f8df7:T</code>，照 repo 定式路線頁嘅格式排：第一巡、第二巡分支、第三巡全消圖譜、示範重播。所有率都係全計：每一巡 5040 個出牌次序逐個計，唔係抽樣。</p></header>
<div class="note"><p><b>呢版唔屬於信任鏈。</b>呢個開局唔係網上嘅定式，冇原頁；路線同率全部由 pc8 solver（repo 嘅引擎，SRS+，冇 180 轉）計出嚟，冇第二份獨立實作，亦唔係 corpus 數據。</p>
<p>「砌得到」= 有一個用 hold（一格）嘅擺法，每粒都係引擎搵得到嘅落點。第三巡假設 7 粒全部見到（現時粒 + 5 粒 preview + 7-bag 推算），揀可以全消嘅砌法。</p>
<p>示範重播係我哋揀嘅一個出牌次序，唔係對局。</p></div>''')
# overview tree
parts.append('''<section><h2>派生概要</h2><div class="tree"><div class="node">第一巡<br><b>86.7%</b></div><div class="arr">→</div><div class="col"><div class="node">形 A<br>70.0%</div><div class="node">形 B<br>29.4%</div></div><div class="arr">→</div><div class="col"><div class="node">PC 90.0%<br>8 款</div><div class="node">PC 85.5%<br>10 款</div></div></div>
<p class="small">第二巡 → 全消：88.1%；連第一巡：76.4%。</p></section>''')
parts.append(f'''<section><h2>第一巡</h2><p>6 粒擺好，T 留喺 hold。條件：{esc(COND1)}。</p>
<div class="row"><figure>{svg(g1,[],[],s=18)}<figcaption>正向（T 喺 hold）<br>3360 / 5040</figcaption></figure><figure>{svg(m1,[],[],s=18)}<figcaption>左右反轉<br>3360 / 5040</figcaption></figure></div>
<p class="small">兩邊加埋（同一個次序揀其中一邊）：<b>4368 / 5040（86.7%）</b>。上面條件揀邊一邊，正好去到 4368。之後嘅圖全部畫正向；反轉嘅話成套左右反轉。</p></section>''')
fig2=[]
for ti,(tp,nm) in enumerate(zip(D,names)):
    g,new,full=board_after(tp['rec'])
    W={'A':3528,'B':4080}[nm]
    fig2.append(f'<figure>{svg(g,new,full,s=18)}<figcaption><b>形 {nm}</b>：砌得到嘅次序 {W} / 5040<br>之後全消 {tp["P"]} / 5040（{tp["P"]/50.4:.1f}%）<br>最後 hold {tp["rec"].split()[-1]}</figcaption></figure>')
parts.append(f'''<section><h2>第二巡</h2><p>bag 2 開始時已經見到 bag 2 全部 7 粒。條件：{esc(COND2)}。</p><div class="row">{''.join(fig2)}</div>
<div class="tblw"><table><tr><th>bag 2 次序（5040）</th><th>個數</th></tr><tr><td>揀形 A</td><td>3528</td></tr><tr><td>揀形 B</td><td>1482</td></tr><tr><td>兩個形都砌唔到</td><td>30</td></tr></table></div>
<p class="small">第一粒 T 係 bag 1 hold 住嗰粒，先入左邊個位。白框係第二巡落嘅粒，淡色橫條係會清走嘅行。</p></section>''')
for ti,(tp,nm) in enumerate(zip(D,names)):
    fs=[]
    for pi,c in enumerate(tp['chosen']):
        fs.append(f'<figure>{patfig(tp["rec"],c["rec"])}<figcaption>第 {pi+1} 款 · <a href="#demo-{nm}{pi+1}">睇示範</a><br>砌得到 {c["W"]} / 5040<br>累計 {c["cum"]} / 5040</figcaption></figure>')
    parts.append(f'<section><h2>第三巡：形 {nm} → 全消</h2><p>{len(tp["chosen"])} 款已經蓋晒形 {nm} 所有打得成嘅次序：<b>{tp["P"]} / 5040（{tp["P"]/50.4:.2f}%）</b>。累計係由第 1 款加到嗰款，次序冇重複計。灰色係第三巡開始時個盤。</p><div class="row pats">{"".join(fs)}</div></section>')
parts.append('<section><h2>示範重播</h2><p class="small">由空盤開始逐粒擺：第 1 巡 → 第 2 巡 → 第 3 巡全消。㩒 ▶ 自動播，或者用 ‹ › 一粒粒睇。</p>')
for d in demos:
    parts.append(f'<div class="demo" id="demo-{d["id"]}"><h3>形 {d["t"]} 第 {d["id"][1:]} 款：第 3 巡派 <code>{d["seq"]}</code></h3><div class="player" data-id="{d["id"]}"><svg viewBox="0 0 200 160" width="200" height="160"></svg><div class="ctl"><button class="p">‹</button><button class="g">▶</button><button class="n">›</button><span class="cap"></span></div></div></div>')
parts.append('</section>')
COLJ=json.dumps({'I':'#2bb5d8','O':'#e8c22e','T':'#a04fd0','S':'#58b947','Z':'#e0453a','J':'#3b63d6','L':'#ef8a2c','G':'#8a8f98'})
DATA=json.dumps({d['id']:d['frames'] for d in demos},separators=(',',':'))
js='''<script>const COL=%s;const DEMOS=%s;const NS="http://www.w3.org/2000/svg";
function draw(svgEl,f){while(svgEl.firstChild)svgEl.removeChild(svgEl.firstChild);const s=20;const bg=document.createElementNS(NS,"rect");bg.setAttribute("width","200");bg.setAttribute("height","160");bg.setAttribute("class","bg");svgEl.appendChild(bg);
for(const r of f.f){const e=document.createElementNS(NS,"rect");e.setAttribute("x","0");e.setAttribute("y",String((7-r)*s));e.setAttribute("width","200");e.setAttribute("height",String(s));e.setAttribute("class","clr");svgEl.appendChild(e);}
for(let r=0;r<8;r++)for(let c=0;c<10;c++){const v=f.g[r][c];if(v==="."){continue}const e=document.createElementNS(NS,"rect");e.setAttribute("x",String(c*s+.5));e.setAttribute("y",String((7-r)*s+.5));e.setAttribute("width",String(s-1));e.setAttribute("height",String(s-1));e.setAttribute("rx","2");e.setAttribute("fill",COL[v]);if(f.n.includes(r*10+c)){e.setAttribute("stroke","#fff");e.setAttribute("stroke-width","2")}else e.setAttribute("opacity",".8");svgEl.appendChild(e);}}
for(const p of document.querySelectorAll(".player")){const fr=DEMOS[p.dataset.id];let i=0,t=null;const sv=p.querySelector("svg"),cap=p.querySelector(".cap");
const show=()=>{draw(sv,fr[i]);cap.textContent=(i)+" / "+(fr.length-1)+"　"+fr[i].c};
p.querySelector(".p").addEventListener("click",()=>{if(i>0)i--;show()});p.querySelector(".n").addEventListener("click",()=>{if(i<fr.length-1)i++;show()});
p.querySelector(".g").addEventListener("click",(ev)=>{if(t){clearInterval(t);t=null;ev.target.textContent="▶";return}ev.target.textContent="❚❚";if(i>=fr.length-1)i=0;t=setInterval(()=>{if(i<fr.length-1){i++;show()}else{clearInterval(t);t=null;ev.target.textContent="▶"}},600)});show();}
</script>'''%(COLJ,DATA)
css='''body{font-family:system-ui,-apple-system,"Noto Sans HK",sans-serif;margin:0;background:#f6f7f9;color:#1d2230;line-height:1.55}main{max-width:900px;margin:0 auto;padding:16px}h1{font-size:1.4rem;margin:.2em 0}h2{font-size:1.15rem;margin:1.2em 0 .4em}h3{font-size:1rem;margin:.8em 0 .3em}.eyebrow{color:#6b7280;font-size:.85rem;margin:0}.lead{font-size:1rem}.small{font-size:.88rem;color:#4b5563}.note{background:#fff;border:1px solid #e3e6ea;border-radius:12px;padding:10px 14px;font-size:.92rem}section{background:#fff;border:1px solid #e3e6ea;border-radius:12px;padding:10px 14px;margin:14px 0}.row{display:flex;flex-wrap:wrap;gap:12px}figure{margin:0}figcaption{font-size:.82rem;line-height:1.4;max-width:190px}.pats figure{width:150px}svg .bg,svg rect.bg{fill:#1f232b}svg .clr{fill:#fff;opacity:.13}.tree{display:flex;align-items:center;gap:8px;flex-wrap:wrap}.col{display:flex;flex-direction:column;gap:6px}.node{border:1px solid #cbd2db;border-radius:8px;padding:4px 10px;font-size:.88rem;text-align:center;background:#fafbfc}.arr{color:#6b7280}.tblw{overflow-x:auto}table{border-collapse:collapse;font-size:.9rem;margin:.5em 0}td,th{border-bottom:1px solid #e5e7eb;padding:4px 8px;text-align:left}.demo{border-top:1px solid #eef0f3;padding-top:6px}.ctl{display:flex;gap:6px;align-items:center;flex-wrap:wrap;margin-top:4px}.ctl button{font-size:1rem;min-width:40px;min-height:36px;border-radius:8px;border:1px solid #cbd2db;background:#fff}.cap{font-size:.85rem}code{font-size:.9em}'''
page=f'<!DOCTYPE html><html lang="zh-HK"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>201e27 全路線（8 行全消）</title><style>{css}</style></head><body><main>{"".join(parts)}</main>{js}</body></html>'
os.makedirs('/home/user/route201',exist_ok=True)
open('/home/user/route201/index.html','w').write(page)
print('bytes',len(page))
