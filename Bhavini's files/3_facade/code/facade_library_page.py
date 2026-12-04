"""NOMAD facade booklet (PRIVATE, local only): private/facade_library_PRIVATE/index.html
One building per slide, three tabs: Yet to be reviewed / Being corrected / Approved.
Decisions save to 3_facade/library/decisions.json through library_server.py (nomad-site preview):
http://127.0.0.1:8766/private/facade_library_PRIVATE/index.html
Never published, never uploaded: it shows Google Street View and Catastro photos (private use).
Run (.venv): python 3_facade/code/facade_library_page.py
"""
import html
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
GSV = ROOT / "private/google_streetview_PRIVATE"
DR = ROOT / "3_facade/library/drafts"
OUT = ROOT / "private/facade_library_PRIVATE"
E = html.escape


def rel(p):
    return "../../" + str(Path(p).relative_to(ROOT)).replace("\\", "/")


def load(p, d=None):
    try:
        return json.load(open(p, encoding="utf-8"))
    except Exception:
        return d


def img(p):
    return rel(p) if Path(p).exists() else None


def building(b, street_png):
    ref = b["ref"]; lib = GSV / ref / "lib"
    O = load(lib / "orthos.json", {}); R = load(ROOT / "3_facade/library/reads" / f"{ref}.json", {})
    S = load(lib / "sam3.json", {}).get("views", {}); Dj = load(DR / ref / "draft.json", {})
    views = []
    for r in O.get("rendered", []):
        s = S.get(r["tag"], {})
        views.append({"tag": r["tag"], "date": f'{r["date"][0]}-{r["date"][1]:02d}', "season": r.get("season", ""),
                      "dist": r.get("side_m"), "off": r.get("mid_off_deg"), "hidden": s.get("obstructed_pct"),
                      "score": r.get("score"), "sam_pick": r["tag"] == O.get("selected"), "my_pick": r["tag"] == R.get("source"),
                      "raw": img(lib / f"raw_{r['tag']}_PRIVATE.jpg"), "ortho": img(lib / f"ortho_{r['tag']}_PRIVATE.jpg")})
    facts = [[t, R[k]] for k, t in (("boundary", "Boundary"), ("floors_seen", "Floors"), ("symmetry", "Symmetry test"),
                                     ("inferred_by", "Dashed = inferred by"), ("notes", "Reading")) if R.get(k)]
    if Dj.get("floors_above_model"):
        facts.insert(0, ["Check", f'Photo floors {Dj["floors_above_model"]} are above the model box: not drawn (model floors to check).'])
    return {"ref": ref, "block": b["block"], "street": b["street"],
            "name": (f"No. {b['number']} · {ref[:7]} (3D map)" if b["number"] else f"{ref} (3D map)") if b.get("auto") else f"Av. Diagonal {b['number']}" if b["number"] else ref, "approved_before": b["approved"],
            "facade_m": Dj.get("facade_m") or O.get("facade_m"), "floors": Dj.get("floors") or O.get("floors"),
            "pictures": {"found": O.get("captures_found"), "usable": O.get("captures_usable"),
                         "dates": len(O.get("dates_found", [])), "compared": len(views),
                         "sam_pick": O.get("selected"), "my_pick": R.get("source"),
                         "checked": R.get("also_checked", [])},
            "views": views, "facts": facts, "faces": [x.get("name") for x in Dj.get("faces", [])],
            "img": {"model": img(DR / ref / "model3d_city.png"), "draft": img(DR / ref / "draft_PRIVATE.png"), "methods": img(DR / ref / ("corner_faces_PRIVATE.png" if (DR / ref / "corner_faces_PRIVATE.png").exists() else "compare_PRIVATE.png")),
                    "record": img(DR / ref / "record_PRIVATE.jpg"),
                    **{f"face{j}": img(DR / ref / f"face_F{j}_PRIVATE.png") for j in range(4)},
                    "elevation": img(ROOT / "3_facade/output/approved" / ref / "elevation.png"), "street": street_png}}


CSS = """
:root{--paper:#E9E9E6;--ink:#111211;--neon:#D4FF00;--mute:#5E605C;--line:#C9CAC5;--card:#F4F4F1;--stage:#FFFFFF}
@media (prefers-color-scheme:dark){:root:not([data-theme=light]){--paper:#161716;--ink:#ECECE8;--mute:#A3A59F;--line:#33352F;--card:#1E1F1D;--stage:#F4F4F1}}
*{box-sizing:border-box}html,body{height:100%}
body{margin:0;background:var(--paper);color:var(--ink);font:14px/1.45 Inter,system-ui,sans-serif;display:flex;flex-direction:column;overflow:hidden}
.lbl{font:600 11px/1.4 "JetBrains Mono",ui-monospace,monospace;text-transform:uppercase;letter-spacing:.06em;color:var(--mute);margin:0}
h1,h2{font-family:"Inter Tight",Inter,sans-serif;letter-spacing:-.02em;margin:0}
h1{font-size:20px}h2{font-size:28px;line-height:1.1;margin:4px 0}
button{font:700 12px "JetBrains Mono",monospace;text-transform:uppercase;letter-spacing:.04em;border-radius:6px;padding:10px 14px;cursor:pointer;
 background:transparent;color:var(--ink);border:1px solid var(--line)}
button:hover{border-color:var(--ink)}button:disabled{opacity:.35;cursor:default}
button.go{background:var(--neon);color:#111;border-color:#111}
header.top{display:flex;align-items:center;gap:24px;padding:12px 16px;border-bottom:1px solid var(--line);flex-wrap:wrap}
.tabs{display:flex;gap:4px}
.tabs button{border:none;border-bottom:3px solid transparent;border-radius:0;padding:8px 12px}
.tabs button[aria-selected=true]{border-bottom-color:var(--neon);background:var(--card)}
.tabs b{display:inline-block;min-width:22px;margin-left:6px;padding:1px 6px;border-radius:99px;background:var(--ink);color:var(--paper)}
.save{margin-left:auto}
main{flex:1;min-height:0;display:flex}
.lw{flex:1;min-height:0;display:flex;gap:16px;padding:16px;overflow:hidden}
.lw nav{width:220px;flex:none;display:flex;flex-direction:column;gap:6px;overflow:auto}
.lw nav button{text-align:left}.lw nav button[aria-pressed=true]{background:var(--neon);color:#111;border-color:#111}
.lw nav .lbl{margin-top:10px}
.lbody{flex:1;min-width:0;overflow:auto;display:flex;flex-direction:column;gap:12px;padding-right:6px}
.lbody h2{font:800 26px "Inter Tight",sans-serif;margin:0}.lbody .intro{color:var(--mute);max-width:820px;margin:0}
.rule,.lf{background:var(--card);border:1px solid var(--line);border-radius:8px;padding:12px 14px}
.rule h3,.lf h3{margin:0 0 6px;font:700 16px Inter,sans-serif}.rule .id{font:700 12px "JetBrains Mono",monospace;background:var(--ink);color:var(--paper);padding:1px 6px;border-radius:4px;margin-right:8px}
.rule p,.lf p{margin:4px 0;max-width:900px}.rule .k,.lf .k{font:600 11px "JetBrains Mono",monospace;text-transform:uppercase;color:var(--mute);margin-right:6px}
.chips{display:flex;flex-wrap:wrap;gap:4px;margin-top:6px}.chips button{padding:2px 8px;font:600 11px "JetBrains Mono",monospace}
.lesson{border-top:1px solid var(--line);padding-top:8px;margin-top:8px;display:grid;grid-template-columns:150px 1fr;gap:2px 10px}
.lesson .k{padding-top:2px}.lf.hi,.rule.hi{outline:3px solid var(--neon)}
.wf svg{width:100%;height:auto;max-width:1240px;display:block}
.wf .node rect{fill:var(--card);stroke:var(--ink);stroke-width:1.5}.wf .node.on rect{fill:var(--neon);stroke:#111}
.wf .node text{font:600 13px Inter,sans-serif;fill:var(--ink)}.wf .node.on text{fill:#111}.wf .node .n{font:700 12px "JetBrains Mono",monospace}
.wf .node .r{font:600 10.5px "JetBrains Mono",monospace;fill:var(--mute)}.wf .node.on .r{fill:#111}
.wf .node{cursor:pointer}.wf .node:focus{outline:none}.wf .node:focus rect{stroke-width:3}
.wf .ar{stroke:var(--ink);stroke-width:1.6;fill:none}.wf .loop{stroke:#C4473A;stroke-dasharray:6 4}.wf .fb{stroke:#2C5D8F;stroke-dasharray:6 4}
.wf .lab{font:600 11px "JetBrains Mono",monospace;fill:var(--mute)}
.wfd{background:var(--card);border:1px solid var(--line);border-radius:8px;padding:12px 14px}
.lsearch{font:13px Inter,sans-serif;padding:8px;border:1px solid var(--line);border-radius:6px;background:var(--card);color:var(--ink);width:100%}
.stage{flex:1;min-width:0;background:var(--stage);margin:12px;border-radius:8px;border:1px solid var(--line);display:flex;flex-direction:column;overflow:hidden}
.stage .pic{flex:1;min-height:0;display:flex;align-items:center;justify-content:center;padding:8px}
.stage .pic img{max-width:100%;max-height:100%;object-fit:contain;display:block}
.stage .cap{padding:6px 12px;border-top:1px solid #ddd;color:#555;font-size:12px}
.grid{flex:1;min-height:0;display:grid;grid-template-columns:repeat(4,1fr);grid-auto-rows:minmax(0,1fr);gap:8px;padding:8px;color:#111}
.cell{min-height:0;display:flex;flex-direction:column;border:2px solid transparent;border-radius:6px;padding:4px;background:#f1f1ee}
.cell.mine{border-color:#111}.cell .ims{flex:1;min-height:0;display:flex;flex-direction:column;gap:2px}
.cell .ims a{flex:1;min-height:0;display:flex;justify-content:center}.cell img{max-width:100%;max-height:100%;object-fit:contain}
.cell p{margin:2px 0 0;font:600 10px/1.3 "JetBrains Mono",monospace}
.tag{display:inline-block;padding:0 5px;border-radius:3px;background:#111;color:#fff}.tag.n{background:var(--neon);color:#111}
aside{width:380px;flex:0 0 380px;margin:12px 12px 12px 0;display:flex;flex-direction:column;min-height:0;gap:12px}
.chips{display:flex;flex-wrap:wrap;gap:6px}.chips button{padding:6px 10px}.chips button[aria-pressed=true]{background:var(--ink);color:var(--paper);border-color:var(--ink)}
.facts{flex:1;min-height:0;overflow:auto;border-top:1px solid var(--line);padding-top:8px}
.facts dt{font:700 11px "JetBrains Mono",monospace;text-transform:uppercase;color:var(--mute);margin-top:10px}.facts dd{margin:2px 0 0}
.facts dd.warn{border-left:4px solid var(--neon);padding-left:8px;font-weight:600}
.note{border-left:4px solid var(--neon);padding:6px 10px;background:var(--card);border-radius:0 6px 6px 0}
.decide{border-top:1px solid var(--line);padding-top:10px;display:flex;flex-direction:column;gap:8px}
.decide .row{display:flex;gap:8px}.decide .row button{flex:1}
textarea{width:100%;min-height:56px;resize:vertical;font:13px Inter,sans-serif;background:var(--card);color:var(--ink);border:1px solid var(--line);border-radius:6px;padding:8px}
footer{display:flex;align-items:center;justify-content:center;gap:16px;padding:10px 16px;border-top:1px solid var(--line)}
footer .count{font:700 13px "JetBrains Mono",monospace;min-width:90px;text-align:center}
footer select{font:12px "JetBrains Mono",monospace;background:var(--card);color:var(--ink);border:1px solid var(--line);border-radius:6px;padding:8px;max-width:260px}
.empty{margin:auto;text-align:center;color:var(--mute)}
.toast{position:fixed;left:50%;bottom:72px;transform:translateX(-50%);background:var(--ink);color:var(--paper);padding:10px 14px;border-radius:8px;display:flex;gap:12px;align-items:center;opacity:0;pointer-events:none;transition:opacity .2s}
.drop{display:flex;flex-direction:column;gap:6px;border-radius:8px}.drop.over{outline:2px dashed var(--neon)}
.thumbs,.shots{display:flex;flex-wrap:wrap;gap:6px}.th{position:relative}.th img,.shots img{height:56px;border-radius:4px;border:1px solid var(--line);display:block}
.th button{position:absolute;top:-6px;right:-6px;padding:0 6px;border-radius:99px;background:var(--ink);color:var(--paper)}
.addrow{display:flex;gap:8px;align-items:center}.addrow button{padding:6px 10px;white-space:nowrap;flex:none}
.note p{margin:4px 0}.facts{display:flex;flex-direction:column;gap:8px}
.dot{display:inline-block;width:8px;height:8px;border-radius:99px;background:var(--neon);border:1px solid #111;margin-left:6px}
.toast.on{opacity:1;pointer-events:auto}.toast button{color:var(--paper);border-color:var(--mute);padding:6px 10px}
dialog{max-width:640px;border:1px solid var(--line);border-radius:10px;background:var(--card);color:var(--ink)}
@media (max-width:860px){.lw{flex-direction:column;overflow:visible}.lw nav{width:auto;flex-direction:row;flex-wrap:wrap}.lw nav .lsearch{flex:1 1 100%}.lbody{overflow:visible}
 body{overflow:auto}main{flex-direction:column}aside{width:auto;flex:none;margin:0 12px}
 .stage{min-height:60vh}.grid{grid-template-columns:repeat(2,1fr);grid-auto-rows:220px}.facts{overflow:visible}}
"""

JS = r"""
const B=DATA.buildings,TABS=[['review','Yet to be reviewed'],['working','Being corrected'],['approved','Approved']];
const LK='nomad_facade_decisions',PK='nomad_booklet_pos',SK='nomad_booklet_seen';
let DEC={},saved=true,tab='review',view='draft',idx={review:0,working:0,approved:0},pend=[],cur=null,seen={};
try{const P=JSON.parse(localStorage.getItem(PK)||'{}');Object.assign(idx,P.idx||{});tab=P.tab||tab}catch(e){}
try{seen=JSON.parse(localStorage.getItem(SK)||'{}')}catch(e){}
const $=s=>document.querySelector(s),esc=s=>String(s??'').replace(/[&<>"]/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;'}[c]));
const up=p=>'../../'+p;
function status(b){const d=DEC[b.ref]&&DEC[b.ref].d;
 if(d==='approve')return'approved';if(d==='reject'||d==='correct')return'working';if(d==='corrected'||d==='review')return'review';
 return b.approved_before?'approved':'review'}
const isNew=b=>{const d=DEC[b.ref];return d&&d.d==='corrected'&&seen[b.ref]!==d.t};
function list(t){const L=B.filter(b=>status(b)===t);
 if(t==='review'){const c=x=>DEC[x.ref]&&DEC[x.ref].d==='corrected'?0:1;L.sort((a,b)=>c(a)-c(b))}return L}
function pos(){try{localStorage.setItem(PK,JSON.stringify({tab,idx}))}catch(e){}}
function markSeen(b){const d=DEC[b.ref];if(d&&d.d==='corrected'&&seen[b.ref]!==d.t){seen[b.ref]=d.t;try{localStorage.setItem(SK,JSON.stringify(seen))}catch(e){}}}
async function post(ref,d,note,images){
 try{const r=await fetch('/api/facade_decisions',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({ref,d,note,images:images||[]})});
  if(!r.ok)throw 0;DEC=await r.json();saved=true}
 catch(e){if(d===null)delete DEC[ref];else DEC[ref]={d,note,images:images||[],t:new Date().toISOString()};saved=false}
 try{localStorage.setItem(LK,JSON.stringify(DEC))}catch(e){}}
function toast(msg,label,fn){const t=$('#toast');t.querySelector('span').textContent=msg;const k=t.querySelector('button');
 k.textContent=label||'Undo';t.classList.add('on');k.onclick=async()=>{t.classList.remove('on');if(fn)await fn();render()};
 clearTimeout(t._h);t._h=setTimeout(()=>t.classList.remove('on'),8000)}
async function addImages(files){const b=cur;if(!b)return;
 for(const f of files){if(!/^image\/(png|jpeg|webp|gif)$/.test(f.type))continue;
  try{const r=await fetch('/api/facade_image',{method:'POST',headers:{'Content-Type':f.type,'X-Ref':b.ref},body:f});
   if(!r.ok)throw 0;pend.push((await r.json()).path)}catch(e){toast('Could not save the image (server off?)','OK')}}
 thumbs()}
function thumbs(){const el=$('#thumbs');if(!el)return;
 el.innerHTML=pend.map((p,i)=>`<span class="th"><img src="${up(p)}" alt="screenshot ${i+1}"><button data-x="${i}" aria-label="remove">×</button></span>`).join('');
 el.querySelectorAll('[data-x]').forEach(x=>x.onclick=()=>{pend.splice(+x.dataset.x,1);thumbs();ready()});ready()}
function ready(){const n=$('#note'),c=$('#bc');if(n&&c)c.disabled=!n.value.trim()&&!pend.length}
async function decide(b,d){const n=$('#note');let note=n?n.value.trim():'';let images=[...pend];const prev=DEC[b.ref]?{...DEC[b.ref]}:null;
 if(d==='update'){d=prev.d;note=[prev.note,note].filter(Boolean).join('\n\n— added: ');images=[...(prev.images||[]),...images]}
 else if(d==='approve'||d==='review'){note=note||'';}
 pend=[];await post(b.ref,d,note,images);
 const where={approve:'Approved',reject:'Being corrected',correct:'Being corrected',review:'Yet to be reviewed'}[d];
 toast(`${b.name} → ${where}`,'Undo',()=>post(b.ref,prev?prev.d:null,prev?prev.note:'',prev?prev.images:[]));render()}
function pics(a){return a&&a.length?'<div class="shots">'+a.map(p=>`<a href="${up(p)}" target="_blank"><img src="${up(p)}" alt="screenshot"></a>`).join('')+'</div>':''}
function stage(b){
 if(view==='photos'){const v=b.views;if(!v.length)return'<div class="empty">no Street View photos for this one</div>';
  return '<div class="grid">'+v.map(x=>`<div class="cell ${x.my_pick?'mine':''}"><div class="ims">
   <a href="${x.raw}" target="_blank"><img src="${x.raw}" alt="original ${x.tag}"></a>
   <a href="${x.ortho}" target="_blank"><img src="${x.ortho}" alt="straightened ${x.tag}"></a></div>
   <p>${x.tag} · ${x.season} ${x.my_pick?'<span class="tag n">my pick</span>':''} ${x.sam_pick?'<span class="tag">SAM 3 pick</span>':''}</p>
   <p>${x.hidden??'-'}% hidden · ${x.off}° off · ${x.dist} m · score ${x.score??'-'}</p></div>`).join('')+
   '</div><div class="cap">Each view: original above, straightened on the wall below. Click a picture to open it full size.</div>'}
 const cap={model:'STEP 0 · the building in the City in 3D model: its size (front width + height of each part) is ALWAYS right; the facade is read on top of it.',draft:'The chosen photo read by eye (left) and the DRAFT drawn on the model box (right). Solid = seen, dashed = inferred.',
  methods:'What each method finds by itself: Catastro v1, SAM 3 on the merged views, SAM 3 on the chosen photo, and the reading by eye.',
  record:'The full record sheet: every picture, the choice, the boundary and the draft on one page.',
  street:'The whole block front, left to right as seen from the street, on the model heights.',
  elevation:'Approved elevation (locked copy).'}[view]||(view.startsWith('face')?'This street face alone, large: drawn on the City in 3D model face (solid = seen, dashed = inferred). Click to open full size.':'');
 const src=b.img[view];if(!src)return'<div class="empty">not made for this building</div>';
 const v=DEC[b.ref]&&DEC[b.ref].t?'?v='+encodeURIComponent(DEC[b.ref].t):'';
 return `<div class="pic"><a href="${src}${v}" target="_blank"><img src="${src}${v}" alt="${view}"></a></div><div class="cap">${cap}</div>`}
function composer(ph){return `<div class="drop" id="drop"><textarea id="note" placeholder="${ph}"></textarea>
  <div class="thumbs" id="thumbs"></div><div class="addrow"><button id="addimg" type="button">+ Image</button>
  <span class="lbl">or paste (Ctrl+V) / drop screenshots here</span><input id="file" type="file" accept="image/*" multiple hidden></div></div>`}

const LR=DATA.learn||{rules:[],facades:{}},NM={};B.forEach(b=>NM[b.ref]=b.name!==b.ref?b.name:'Corner '+b.ref.slice(0,7)+' · '+(b.street.split(' · ')[1]||b.street));
let lview='rulebook',lgroup='all',lq='',lfocus=null;
const nm=r=>({'9331705DF2893A':'Av. Diagonal 413','9933102DF2893D':'Av. Diagonal 381-383'}[r])||NM[r]||r;
const RULE={};LR.rules.forEach(r=>RULE[r.id]=r);
function goFacade(r){lview='facades';lfocus=r;renderLearn()}
function goRule(id){lview='rulebook';lgroup='all';lq='';lfocus=id;renderLearn()}

const WF=[
 {n:'0',t:'City in 3D model',s:'size, parts, street faces',r:['R01','R02','R15'],d:'Every facade starts from the City in 3D model: the Catastro front width, 4,5 m + 3 m a floor, the stepped silhouette and which faces touch a street (a corner building has several). Click a building on the 3D map to start here.'},
 {n:'1',t:'Street View captures',s:'walk to the facade, all dates',r:[],d:'Walk from the nearest known panorama to the facade and collect every capture within 75 m, all dates (winter first: bare trees).'},
 {n:'2',t:'Straighten',s:'exact wall-plane projection',r:[],d:'Each capture is projected exactly onto the wall plane (wall from Catastro, camera from the panorama): metres on the photo = metres on the wall.'},
 {n:'3',t:'SAM 3 + LiDAR',s:'what hides it · openings · height',r:['R18'],d:'SAM 3 measures what hides the building (trees, vehicles, people) and finds windows, doors and balconies; LiDAR measures the wall top at the face.'},
 {n:'4',t:'Choose views',s:'least hidden wins, combine',r:['R11'],d:'Start from the least-hidden view, use the others where they are sharper; where they disagree the clearer one wins. Only what all views hide is predicted.'},
 {n:'5',t:'Boundary',s:'whole building, only the building',r:['R03','R12'],d:'Box the whole building (every wing, bay and step that shares its design) and stop at the neighbours; a change of material is a change of building.'},
 {n:'6',t:'Height',s:'model always; LiDAR if far too low',r:['R01','R14','R17'],d:'The drawing is the model height; the photo floors fill it. Only when LiDAR shows the model far too low is the face drawn 1:1 (stepped). No distortion.'},
 {n:'7',t:'Read',s:'rows, columns, kinds',r:['R09','R10','R13','R22'],d:'Rows become floors, openings stack in columns, balconies get balcony doors, no invented doors, repeated columns are filled where hidden, attic floors keep their rhythm.'},
 {n:'8',t:'Apply the rulebook',s:'one language · symmetry · alignment',r:['R04','R05','R06','R07','R08','R16'],d:'One building = one set of rows and sizes on every face; one ground head; mirrored about the axis; straight columns, one width; even spacing; curved fronts reach the edge.'},
 {n:'9',t:'Draw + self-check',s:'on the model box · sheet',r:['R19','R21'],d:'Drawn on the City in 3D box (solid = seen, dashed = inferred) with a sheet and large face views; before posting, the whole checklist is run on every face.'},
 {n:'10',t:'Booklet review',s:'you: approve or correct',r:[],d:'The draft waits under "Yet to be reviewed". A correction goes back to the reading and the rules (red loop); every note becomes a lesson.'},
 {n:'11',t:'Approved',s:'frozen · solid on the 3D map',r:['R20'],d:'The approved drawing is frozen (never edited again) and drawn solid on the City in 3D map; automatic drafts show pale until approved.'},
 {n:'12',t:'Learnings + rulebook',s:'every note becomes a rule',r:[],d:'Each approved facade adds its lessons (decision, what happened, why, learned, from now on); new rules go into the code and the checklist (blue loop), so the next facade starts better. More clicks, more facades: the dataset grows.'}];
let wfOn='0';
function wfSvg(){
 const W=200,H=96,GX=46,GY=70,X0=20,Y0=40,cols=5,pos=i=>{const r=Math.floor(i/cols),c=r%2?cols-1-i%cols:i%cols;return[X0+c*(W+GX),Y0+r*(H+GY)]};
 const P=WF.map((_,i)=>pos(i)),VW=X0*2+cols*W+(cols-1)*GX,VH=Y0+3*(H+GY)+20;
 let a='';
 for(let i=0;i<WF.length-1;i++){const[x,y]=P[i],[x2,y2]=P[i+1];
  if(y===y2){const l=x<x2;a+=`<path class="ar" marker-end="url(#ah)" d="M${l?x+W:x} ${y+H/2} L${l?x2:x2+W} ${y2+H/2}"/>`}
  else a+=`<path class="ar" marker-end="url(#ah)" d="M${x+W/2} ${y+H} L${x2+W/2} ${y2}"/>`}
 const[bx,by]=P[10],[rx,ry]=P[7];a+=`<path class="ar loop" marker-end="url(#ahr)" d="M${bx+W/2} ${by+H} C${bx+W/2} ${by+H+60}, ${rx+W/2} ${ry-60}, ${rx+W/2} ${ry}"/><text class="lab" x="${(bx+rx)/2+W/2-40}" y="${by+H+48}" fill="#C4473A">correct: back to reading</text>`;
 const[lx,ly]=P[12],[gx,gy]=P[8];a+=`<path class="ar fb" marker-end="url(#ahb)" d="M${lx+W} ${ly+H/2} C${lx+W+120} ${ly+H/2}, ${gx+W+80} ${gy-80}, ${gx+W/2} ${gy}"/><text class="lab" x="${lx+W+8}" y="${ly+H/2-8}" fill="#2C5D8F">new rules feed back</text>`;
 const nodes=WF.map((w,i)=>{const[x,y]=P[i];return `<g class="node${wfOn===w.n?' on':''}" data-w="${w.n}" tabindex="0" role="button" aria-label="Step ${w.n}: ${esc(w.t)}"><rect x="${x}" y="${y}" width="${W}" height="${H}" rx="8"/>
  <text class="n" x="${x+12}" y="${y+22}">${w.n}</text><text x="${x+34}" y="${y+22}">${esc(w.t)}</text>
  <text class="r" x="${x+12}" y="${y+46}">${esc(w.s.length>30?w.s.slice(0,29)+'…':w.s)}</text>
  <text class="r" x="${x+12}" y="${y+H-14}">${w.r.join(' ')}</text></g>`}).join('');
 const mk=(id,c)=>`<marker id="${id}" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="7" markerHeight="7" orient="auto-start-reverse"><path d="M0 0 L10 5 L0 10 z" style="fill:${c}"/></marker>`;
 return `<svg viewBox="0 0 ${VW+20} ${VH}" role="img" aria-label="Facade workflow, 13 steps from the City in 3D click to the rulebook"><defs>${mk('ah','var(--ink)')}${mk('ahr','#C4473A')}${mk('ahb','#2C5D8F')}</defs>
  <text class="lab" x="${X0}" y="22">CLICK A BUILDING ON THE 3D MAP (or pick one in the library) → the steps run in order → you approve → it grows the map and the rulebook</text>${a}${nodes}</svg>`}
function renderLearn(){
 const groups=['all',...new Set(LR.rules.map(r=>r.group))],fac=Object.keys(LR.facades);
 const q=lq.toLowerCase(),hit=t=>!q||t.toLowerCase().includes(q);
 let body='';
 if(lview==='rulebook'){
  const R=LR.rules.filter(r=>(lgroup==='all'||r.group===lgroup)&&hit(JSON.stringify(r)+r.from.map(nm).join(' ')));
  body=`<h2>Rulebook</h2><p class="intro">${R.length} of ${LR.rules.length} rules. Each rule comes from your notes on the facades listed under it, and is checked on every draft before it reaches you. Updated ${esc(LR.updated)}.</p>`+
  R.map(r=>`<div class="rule${lfocus===r.id?' hi':''}" id="r_${r.id}"><h3><span class="id">${r.id}</span>${esc(r.title)}</h3>
   <p><span class="k">Rule</span>${esc(r.rule)}</p>${r.exception?`<p><span class="k">Exception</span>${esc(r.exception)}</p>`:''}
   <p><span class="k">Check</span>${esc(r.check)}</p><p><span class="k">Where</span>${esc(r.code)}</p>
   <p class="k" style="margin-top:8px">Learned on (${r.from.length})</p><div class="chips">${r.from.map(f=>`<button data-f="${f}">${esc(nm(f))}</button>`).join('')}</div></div>`).join('');
 }else{
  const F=fac.filter(f=>hit(nm(f)+' '+f+' '+JSON.stringify(LR.facades[f]))).sort((a,b)=>nm(a).localeCompare(nm(b),undefined,{numeric:true}));
  if(lview==='workflow'){const w=WF.find(x=>x.n===wfOn)||WF[0];
  body=`<h2>Workflow</h2><p class="intro">The whole facade workflow, from a click on the City in 3D to an approved facade on the map and a new rule in the rulebook. Click a step to read it. Solid arrows = the order; red = your correction loop; blue = learnings feeding the rules.</p>
   <div class="wf">${wfSvg()}</div><div class="wfd"><h3 style="margin:0 0 6px">${w.n} · ${esc(w.t)}</h3><p style="margin:0 0 6px">${esc(w.d)}</p>${w.r.length?`<div class="chips">${w.r.map(i=>`<button data-r="${i}">${i} ${esc((RULE[i]||{}).title||'')}</button>`).join('')}</div>`:''}</div>`;
 }else
  body=`<h2>Learnings by facade</h2><p class="intro">${F.length} approved facades. For each: the decision I took, what happened, why it happened, what I learned, and how I use it from now on.</p>`+
  F.map(f=>`<div class="lf${lfocus===f?' hi':''}" id="f_${f}"><h3>${esc(nm(f))} <span class="lbl">${f}</span></h3>`+
   LR.facades[f].map(x=>`<div class="lesson"><span class="k">Decision</span><p>${esc(x.d)}</p><span class="k">What happened</span><p>${esc(x.h)}</p>
    <span class="k">Why</span><p>${esc(x.y)}</p><span class="k">Learned</span><p>${esc(x.l)}</p><span class="k">From now on</span><p>${esc(x.a)}</p>
    <span class="k">Rules</span><div class="chips">${(x.r||[]).map(i=>`<button data-r="${i}" title="${esc((RULE[i]||{}).title)}">${i} ${esc((RULE[i]||{}).title||'')}</button>`).join('')}</div></div>`).join('')+`</div>`).join('');
 }
 $('main').innerHTML=`<div class="lw"><nav aria-label="learnings">
  <button aria-pressed="${lview==='rulebook'}" data-v="rulebook">Rulebook (${LR.rules.length})</button>
  <button aria-pressed="${lview==='facades'}" data-v="facades">By facade (${fac.length})</button>
  <button aria-pressed="${lview==='workflow'}" data-v="workflow">Workflow</button>
  <input class="lsearch" id="lq" placeholder="Search" value="${esc(lq)}" aria-label="search learnings">
  ${lview==='rulebook'?'<p class="lbl">Group</p>'+groups.map(g=>`<button aria-pressed="${g===lgroup}" data-g="${esc(g)}">${g==='all'?'All rules':esc(g)}</button>`).join(''):''}
  </nav><div class="lbody">${body}</div></div>`;
 const m=$('main');
 m.querySelectorAll('[data-v]').forEach(x=>x.onclick=()=>{lview=x.dataset.v;lfocus=null;renderLearn()});
 m.querySelectorAll('[data-g]').forEach(x=>x.onclick=()=>{lgroup=x.dataset.g;lfocus=null;renderLearn()});
 m.querySelectorAll('[data-f]').forEach(x=>x.onclick=()=>goFacade(x.dataset.f));
 m.querySelectorAll('[data-r]').forEach(x=>x.onclick=()=>goRule(x.dataset.r));
 m.querySelectorAll('[data-w]').forEach(x=>{const go=()=>{wfOn=x.dataset.w;renderLearn()};x.onclick=go;x.onkeydown=e=>{if(e.key==='Enter'||e.key===' '){e.preventDefault();go()}}});
 const qi=$('#lq');qi.oninput=()=>{lq=qi.value;const p=qi.selectionStart;renderLearn();const n=$('#lq');n.focus();n.setSelectionRange(p,p)};
 if(lfocus){const el=document.getElementById((lview==='rulebook'?'r_':'f_')+lfocus);if(el)el.scrollIntoView({block:'start'})}
}
function tabsHtml(){return TABS.map(([k,t])=>{const nw=k==='review'&&list('review').some(isNew);
 return `<button role="tab" aria-selected="${k===tab}" data-t="${k}">${t}<b>${list(k).length}</b>${nw?'<i class="dot" title="corrections ready to check"></i>':''}</button>`}).join('')+
 `<button role="tab" aria-selected="${tab==='learnings'}" data-t="learnings">Learnings<b>${LR.rules.length}</b></button>`}
function render(){
 $('#tabs').innerHTML=tabsHtml();
 $('#tabs').querySelectorAll('button').forEach(x=>x.onclick=()=>{tab=x.dataset.t;view='draft';pos();render()});
 $('#save').textContent=saved?'Decisions save to 3_facade/library/decisions.json':'Not saved to the file (server off): kept in this browser';
 $('footer').style.display=tab==='learnings'?'none':'';
 if(tab==='learnings'){renderLearn();return}
 const L=list(tab);idx[tab]=Math.max(0,Math.min(idx[tab],L.length-1));const b=L[idx[tab]];
 if(!b||!cur||b.ref!==cur.ref)pend=[];cur=b;
 $('#count').textContent=L.length?`${idx[tab]+1} / ${L.length}`:'0 / 0';
 $('#prev').disabled=!L.length||idx[tab]===0;$('#next').disabled=!L.length||idx[tab]>=L.length-1;
 $('#jump').innerHTML=L.map((x,i)=>`<option value="${i}" ${i===idx[tab]?'selected':''}>${i+1}. ${isNew(x)?'● ':''}${esc(x.name)} · ${esc(x.street.split(' · ')[0])}</option>`).join('');
 if(!b){$('main').innerHTML=`<div class="empty"><h2>Nothing here</h2><p>${tab==='review'?'Everything has been reviewed.':tab==='working'?'Nothing is being corrected.':'Nothing approved yet.'}</p></div>`;return}
 const V=b.approved_before&&!b.img.draft?[['elevation','Elevation'],['street','Street']]:[['draft','Draft'],...[0,1,2,3].filter(j=>b.img['face'+j]).map(j=>['face'+j,'Face '+(j+1)+((b.faces||[])[j]?' · '+b.faces[j]:'')]),['photos',`Photos (${b.views.length})`],['methods','Methods'],['record','Record'],['street','Street']];
 if(!V.some(v=>v[0]===view))view=V[0][0];
 const d=DEC[b.ref],p=b.pictures;let note='';
 if(d&&d.d==='corrected'){const a=d.asked||{};
  note=`<div class="note"><b>Corrected${isNew(b)?' · new':''}</b> (${esc(d.t)}) — check again.<p class="lbl">You asked</p><p>${esc(a.note)||'—'}</p>${pics(a.images)}
   <p class="lbl">I changed</p><p>${esc(d.note)}</p>${pics(d.images)}</div>`;markSeen(b)}
 if(d&&(d.d==='correct'||d.d==='reject'))note=`<div class="note"><b>${d.d==='reject'?'Rejected':'To correct'}</b> (${esc(d.t)})<p>${esc(d.note)||'no note'}</p>${pics(d.images)}</div>`;
 let act='';
 if(tab==='review')act=composer('Comment, or what to correct (write, paste or drop screenshots). Saved with Approve too.')+
  `<div class="row"><button class="go" data-d="approve">Approve</button><button data-d="correct" id="bc" disabled>Correct</button><button data-d="reject">Reject</button></div>`;
 if(tab==='working')act=composer('Add more to this correction')+
  `<div class="row"><button data-d="update" id="bc" disabled>Add to correction</button><button class="go" data-d="approve">Approve as it is</button><button data-d="review">Back to review</button></div>`;
 if(d&&d.d==='approve')note=`<div class="note"><b>Approved</b> (${esc(d.t)})<p class="lbl">Your comment</p><p>${esc(d.note)||'—'}</p>${pics(d.images)}</div>`;
 if(d&&(d.history||[]).length)note+=`<details class="note"><summary>Earlier (${d.history.length})</summary>${d.history.slice().reverse().map(h=>
  `<p class="lbl">${esc({approve:'Approved',correct:'To correct',reject:'Rejected',corrected:'Corrected',review:'Back to review'}[h.d]||h.d)} · ${esc(h.t||'')}${h.by==='claude'?' · Claude':''}</p>`+
  (h.asked&&h.asked.note?`<p><i>You asked:</i> ${esc(h.asked.note)}</p>`:'')+`<p>${esc(h.note)||'—'}</p>${pics(h.images)}`).join('')}</details>`;
 if(tab==='approved')act=composer('Add a comment (write, paste or drop screenshots)')+
  `<div class="row"><button class="go" data-d="update" id="bc" disabled>Add comment</button><button data-d="review">Move back to review</button></div>`;
 const pic=p.compared?`${p.found} Street View captures found, ${p.usable} usable, ${p.dates} dates; ${p.compared} views straightened and compared. My pick: ${esc(p.my_pick)}; SAM 3 pick: ${esc(p.sam_pick)}${p.my_pick!==p.sam_pick?' (I kept mine: the original photo decides)':''}.`:'';
 $('main').innerHTML=`<section class="stage">${stage(b)}</section><aside>
  <div><p class="lbl">${esc(b.street)}</p><h2>${esc(b.name)}</h2><p class="lbl">${b.ref} · ${b.facade_m??'?'} m front · ${b.floors??'?'} floors (model)</p></div>
  <div class="chips">${V.map(([k,t])=>`<button aria-pressed="${k===view}" data-v="${k}">${t}</button>`).join('')}</div>
  <div class="facts">${note}<dl>${pic?`<dt>Pictures</dt><dd>${pic}</dd>`:''}${b.facts.map(([t,v])=>`<dt>${esc(t)}</dt><dd class="${t==='Check'?'warn':''}">${esc(v)}</dd>`).join('')}
   ${b.approved_before&&!b.img.draft?'<dt>Status</dt><dd>Approved earlier (locked copy).</dd>':''}</dl></div>
  <div class="decide">${act}</div></aside>`;
 $('main').querySelectorAll('[data-v]').forEach(x=>x.onclick=()=>{view=x.dataset.v;render()});
 $('main').querySelectorAll('[data-d]').forEach(x=>x.onclick=()=>decide(b,x.dataset.d));
 const n=$('#note');if(n){n.oninput=ready;
  n.onpaste=e=>{const f=[...(e.clipboardData||{}).items||[]].filter(i=>i.kind==='file').map(i=>i.getAsFile()).filter(Boolean);if(f.length){e.preventDefault();addImages(f)}};
  const dr=$('#drop');dr.ondragover=e=>{e.preventDefault();dr.classList.add('over')};dr.ondragleave=()=>dr.classList.remove('over');
  dr.ondrop=e=>{e.preventDefault();dr.classList.remove('over');addImages([...e.dataTransfer.files])};
  $('#addimg').onclick=()=>$('#file').click();$('#file').onchange=e=>addImages([...e.target.files]);thumbs()}}
function go(k){const L=list(tab);idx[tab]=Math.max(0,Math.min(idx[tab]+k,L.length-1));pos();render()}
function busy(){const n=$('#note');return tab==='learnings'||(n&&n.value.trim())||pend.length||document.activeElement===n}
async function poll(){try{const r=await fetch('/api/facade_decisions');if(!r.ok)return;const N=await r.json();
 if(JSON.stringify(N)===JSON.stringify(DEC))return;
 const fresh=B.filter(b=>N[b.ref]&&N[b.ref].d==='corrected'&&N[b.ref].by==='claude'&&(!DEC[b.ref]||DEC[b.ref].t!==N[b.ref].t));
 DEC=N;saved=true;if(busy())$('#tabs').innerHTML=tabsHtml(),$('#tabs').querySelectorAll('button').forEach(x=>x.onclick=()=>{tab=x.dataset.t;view='draft';pos();render()});else render();
 if(fresh.length){const f=fresh[0];toast(`${fresh.length>1?fresh.length+' corrections':f.name+': correction'} ready to check`,'Show',()=>{tab='review';idx.review=list('review').indexOf(f);view='draft';pos()});
  try{if(Notification.permission==='granted')new Notification('NOMAD facade booklet',{body:`${fresh.map(x=>x.name).join(', ')}: corrected, ready to check`})}catch(e){}}}catch(e){}}
$('#prev').onclick=()=>go(-1);$('#next').onclick=()=>go(1);$('#jump').onchange=e=>{idx[tab]=+e.target.value;pos();render()};
document.addEventListener('keydown',e=>{if(/TEXTAREA|SELECT|INPUT/.test(e.target.tagName))return;if(e.key==='ArrowLeft')go(-1);if(e.key==='ArrowRight')go(1)});
$('#how').onclick=()=>$('#method').showModal();
$('#bell').onclick=async()=>{try{const r=await Notification.requestPermission();$('#bell').textContent=r==='granted'?'Alerts on':'Alerts blocked'}catch(e){}};
try{if(Notification.permission==='granted')$('#bell').textContent='Alerts on'}catch(e){$('#bell').hidden=true}
(async()=>{let local={};try{local=JSON.parse(localStorage.getItem(LK)||'{}')}catch(e){}
 try{const r=await fetch('/api/facade_decisions');if(!r.ok)throw 0;DEC=await r.json();
  for(const [ref,v] of Object.entries(local))if(!DEC[ref]&&v&&v.d)await post(ref,v.d,v.note||'',[])}
 catch(e){DEC=local;saved=false}
 render();const n=list('review').filter(isNew);if(n.length)toast(`${n.length} correction${n.length>1?'s':''} ready to check`,'Show',()=>{tab='review';idx.review=0;pos()});
 setInterval(poll,15000)})();
"""


def main():
    B = load(ROOT / "3_facade/library/buildings.json")
    data = []
    for b in B["buildings"]:
        Rb = load(ROOT / "3_facade/library/reads" / f"{b['ref']}.json", {})
        if Rb.get("merged_into"):                     # one building over two parcels (user): shown once, on the first parcel
            continue
        if Rb.get("merged_with"):
            nums = [b["number"]] + [x["number"] for x in B["buildings"] if x["ref"] in Rb["merged_with"]]
            b = {**b, "number": "-".join(n for n in nums if n)}
        se = ROOT / "3_facade/output/street" / f"{b['block']}_street_elevation_PRIVATE.png"
        data.append(building(b, img(se)))
    learn = load(ROOT / "3_facade/library/learnings.json", {"rules": [], "facades": {}})
    blob = json.dumps({"buildings": data, "learn": learn}, ensure_ascii=False).replace("</", "<\\/")
    p = (f'<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">'
         f'<title>Facade Booklet</title><link rel="preconnect" href="https://fonts.googleapis.com">'
         f'<link href="https://fonts.googleapis.com/css2?family=Inter:wght@400;600;700&family=Inter+Tight:wght@700&family=JetBrains+Mono:wght@600;700&display=swap" rel="stylesheet">'
         f'<style>{CSS}</style></head><body>'
         f'<header class="top"><div><p class="lbl">NOMAD · private · local only</p><h1>Facade booklet</h1></div>'
         f'<nav class="tabs" id="tabs" role="tablist"></nav><button id="how">Method</button><button id="bell" title="desktop alert when a correction is ready">Turn on alerts</button><p class="lbl save" id="save"></p></header>'
         f'<main></main>'
         f'<footer><button id="prev" aria-label="previous">← Prev</button><span class="count" id="count"></span>'
         f'<button id="next" aria-label="next">Next →</button><select id="jump" aria-label="jump to building"></select></footer>'
         f'<div class="toast" id="toast" role="status"><span></span><button>Undo</button></div>'
         f'<dialog id="method"><h2>How each draft is made</h2><ol>'
         f'<li><b>Pictures.</b> Every Street View capture around the facade is listed with its date; the best spot of each date is kept, winter (bare trees) first.</li>'
         f'<li><b>Straightening.</b> Each view is projected exactly onto the wall plane (wall from Catastro, camera from the panorama).</li>'
         f'<li><b>Choosing.</b> SAM 3 measures how much of the building is hidden in each view. I check the views by eye and read the clearest; the original photo decides.</li>'
         f'<li><b>Boundary.</b> By wall material and the neighbours, never only by the Catastro ends; conflicts are written down.</li>'
         f'<li><b>Reading.</b> Floor levels, columns, every opening; symmetry only if the test passes, else repetition.</li>'
         f'<li><b>Drawing.</b> On the City in 3D model box (4,5 m + 3 m per floor). Solid = seen, dashed = inferred.</li></ol>'
         f'<p>Full method: docs/facade_workflow.md.</p><form method="dialog"><button class="go">Close</button></form></dialog>'
         f'<script>const DATA={blob};</script><script>{JS}</script></body></html>')
    # the rulebook also as a document (user, 4 Dec: "build yourself a full-fledged rulebook")
    md = ["# Facade rulebook (private)", "", f"Built from 3_facade/library/learnings.json, {learn.get('updated', '')}. Each rule comes from the user's notes on the approved facades listed under it.", ""]
    names = {d["ref"]: d["name"] for d in data}
    for r in learn.get("rules", []):
        md += [f"## {r['id']} {r['title']} ({r['group']})", "", f"- Rule: {r['rule']}"] + ([f"- Exception: {r['exception']}"] if r.get("exception") else []) +               [f"- Check: {r['check']}", f"- Where: {r['code']}", f"- Learned on: " + ", ".join(names.get(f, f) for f in r["from"]), ""]
    (ROOT / "docs/facade_rulebook.md").write_text(chr(10).join(md), encoding="utf-8")
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "index.html").write_text(p, encoding="utf-8")
    print(OUT / "index.html", len(data), "buildings")


if __name__ == "__main__":
    main()
