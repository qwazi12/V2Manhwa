"""ASSET REGISTER (world gate, sections 1 and 2). asset_register.py RECORDS_DIR CROPS_DIR WORLD.json OUT_DIR FIRST LAST [rules.json]
Takes every element the panel analyser recorded, across the whole passage, and sorts each into one lasting asset or marks it as page furniture (borders, balloons).
AI sorts and names. Code checks: nothing left out, nothing invented, every asset has a panel and a cut-out, every built part of the world says where it comes from."""
import sys,json,re,cv2,numpy as np; from pathlib import Path
H=Path(__file__).resolve().parent; sys.path.insert(0,str(H.parent/'gate')); from common import *
rec,crops,world,out,lo,hi=Path(sys.argv[1]),Path(sys.argv[2]),json.load(open(sys.argv[3])),Path(sys.argv[4]),sys.argv[5],sys.argv[6]; (out/'cutouts').mkdir(parents=True,exist_ok=True)
R=[json.loads(p.read_text()) for p in sorted(rec.glob('*.json')) if lo<=p.stem<=hi]; E={}
for d in R:
    for i,e_ in enumerate(d['elements']): E[f"{d['panel']}.{i}"]=dict(e_,panel=d['panel'])
CAT=e('architecture','ground','sky and weather','prop','weapon','costume part','body mark','debris','smoke and dust','energy and light','blood and liquid','motion mark','other')
AS=o(id=S,name=S,category=CAT,owner=S,looks=S,material=S,size_estimate=S,size_basis=e('measured against a person','construction knowledge','cannot tell'),how_it_moves=S,reacts_to=a(S),best_view=S,recurs=T,elements=a(S),confirmed=a(S),inferred=a(S))
lst='\n'.join(f"{k} | {v['kind']} | {v['name']} | {v['description'][:150]} | {v['state_or_motion'][:60]}" for k,v in E.items()); sets='\n'.join(f"{d['panel']}: {d['setting'][:220]}" for d in R)
p=f'''You are the asset supervisor for an animated scene made from comic panels. Below is every element an analyser recorded: id | kind | name | description | movement. Do not run commands.
1. Group them into lasting assets. The same roof, paving, robe or wrap in several panels is ONE asset. Keep different things apart.
2. Put every id in exactly one place: the elements list of one asset, or page_furniture (panel borders, white gutters, speech balloons, lettering). Miss none, invent none, repeat none.
3. confirmed = only what the panels show. inferred = what you add from general knowledge of East Asian palace building, cloth, stone, smoke or blood. Never mix them.
4. best_view = the one element id that shows the asset best. how_it_moves and reacts_to say what force makes it move (pull to the red storm, blast, wind, gravity, footsteps).
5. conflicts = places where panels disagree or where the story needs something no panel shows.
Settings:\n{sets}\nElements:\n{lst}'''
f=out/'sorted.json'
r=json.loads(f.read_text()) if f.exists() else ask(out/'work','sort',o(assets=a(AS),page_furniture=a(S),conflicts=a(S)),p,effort='medium'); 
seen={}; bad=[]
for A in r['assets']:
    A['elements']=[x for x in A['elements'] if (x in E or bad.append(f'invented id {x} in {A["id"]}'))]
    for x in A['elements']: bad.append(f'{x} is in two assets: {seen[x]}, {A["id"]}') if x in seen else seen.__setitem__(x,A['id'])
for x in r['page_furniture']: seen.setdefault(x,'page')
miss=[k for k in E if k not in seen]
if miss:                                                            # a second pass for what was forgotten
    q=ask(out/'work','missed',o(place=a(o(element=S,asset=S))),'Put each element into the best existing asset id, or "page" for borders, balloons and lettering, or "NEW: short name". Do not run commands.\nAssets:\n'+'\n'.join(f"{A['id']}: {A['name']}" for A in r['assets'])+'\nElements:\n'+'\n'.join(f"{k} | {E[k]['name']} | {E[k]['description'][:120]}" for k in miss),effort='low'); ix={A['id']:A for A in r['assets']}
    for t in q['place']:
        k,v=t['element'],t['asset']
        if k not in miss: continue
        if v=='page': r['page_furniture'].append(k); seen[k]='page'
        elif v in ix: ix[v]['elements'].append(k); seen[k]=v
miss=[k for k in E if k not in seen]; f.write_text(json.dumps(r,indent=1,ensure_ascii=False))
if miss: bad.append(f'{len(miss)} elements not sorted: '+', '.join(f"{k} {E[k]['name']}" for k in miss[:12]))
tiles=[]
for A in r['assets']:
    if not A['elements']: bad.append(f"{A['id']} has no panel behind it"); continue
    k=A['best_view'] if A['best_view'] in A['elements'] else max(A['elements'],key=lambda x:np.prod(np.subtract(E[x]['box'][2:],E[x]['box'][:2]))); a1,b1=E[k]['panel'].split('_'); m=cv2.imread(str(next(crops.glob(f'page{a1}_panel_{b1}*'))))
    h,w=m.shape[:2]; x0,y0,x1,y1=[int(v*s/100) for v,s in zip(E[k]['box'],(w,h,w,h))]; c=m[max(0,y0-8):y1+8,max(0,x0-8):x1+8]; A['cutout']=f"cutouts/{re.sub('[^a-z0-9]+','-',A['id'].lower())}.png"; cv2.imwrite(str(out/A['cutout']),c)
    A['panels']=sorted({E[x]['panel'] for x in A['elements']}); s=min(300/c.shape[1],170/c.shape[0]); t=np.full((215,310,3),26,np.uint8); c=cv2.resize(c,(max(1,int(c.shape[1]*s)),max(1,int(c.shape[0]*s))),interpolation=3); t[4:4+c.shape[0],5:5+c.shape[1]]=c; cv2.putText(t,A['name'][:40],(5,188),0,.42,(120,235,250),1,16); cv2.putText(t,f"{A['category']} | {len(A['panels'])} panels | {k.split('.')[0]}",(5,206),0,.38,(200,200,200),1,16); tiles.append(t)
while len(tiles)%6: tiles.append(np.full((215,310,3),26,np.uint8))
cv2.imwrite(str(out/'asset-sheet.jpg'),np.vstack([np.hstack(tiles[i:i+6]) for i in range(0,len(tiles),6)]),[1,88])
W=[]
for x in world['places']+world['entities']+world['lights']+world['forces']:
    n,s=x.get('id','?'),x.get('source',''); own=any(q in s for q in('own','not stated')); W.append((n,'designed by us' if own and not re.search(r'\d{3}_\d{3}',s) else 'confirmed, size ours' if own else 'confirmed' if re.search(r'\d{3}_\d{3}',s) else 'NO SOURCE',s))
    if W[-1][1]=='NO SOURCE': bad.append(f'world item {n} does not say where it comes from')
L=[f'# Asset register, panels {lo} to {hi}','',f'Verdict: **{"FAIL" if bad else "PASS"}**. {len(E)} recorded elements in {len(R)} panels: {len(seen)-len(r["page_furniture"])} sorted into {len(r["assets"])} assets, {len(r["page_furniture"])} are page borders, balloons or lettering.','','**Confirmed** = drawn in the chapter. **Inferred** = our knowledge, never allowed to overrule the drawing.','']
for c in dict.fromkeys(A['category'] for A in r['assets']):
    L+=[f'## {c.capitalize()}','| Asset | Owner | Panels | Looks | Material, size | Moves, reacts to | Confirmed | Inferred |','|---|---|---|---|---|---|---|---|']+[f"| {A['name']} | {A['owner']} | {', '.join(A.get('panels',[]))} | {A['looks']} | {A['material']}, {A['size_estimate']} ({A['size_basis']}) | {A['how_it_moves']} / {', '.join(A['reacts_to'])} | {'; '.join(A['confirmed'])} | {'; '.join(A['inferred']) or 'none'} |" for A in r['assets'] if A['category']==c]+['']
L+=['## What the built world is based on','| Item | Status | Source |','|---|---|---|']+[f'| {x} | {y} | {z} |' for x,y,z in W]+['','## Panels that disagree, or gaps the story leaves']+[f'- {x}' for x in r['conflicts']]+['','## Faults']+([f'- {x}' for x in bad] or ['- none'])
(out/'ASSET-REGISTER.md').write_text('\n'.join(L)+'\n'); (out/'assets.json').write_text(json.dumps(r['assets'],indent=1,ensure_ascii=False)); print(len(r['assets']),'assets'); [print('FAIL',b) for b in bad]; print('ASSET REGISTER:','FAIL' if bad else 'PASS'); sys.exit(bool(bad))
