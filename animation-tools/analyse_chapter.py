"""Usage: analyse_chapter.py CROPS_DIR CAST.md OUT_DIR [panel ids...]   One record per panel; finished panels are skipped, so it can be re-run."""
raise SystemExit('legacy provider route disabled; use registered studio source and reader authority')
import sys,json,subprocess,cv2,re,shutil
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
from SCHEMA import SCHEMA
CX=shutil.which('codex') or '/Applications/ChatGPT.app/Contents/Resources/codex-cli/bin/codex'
crops,cast,out=Path(sys.argv[1]),Path(sys.argv[2]).read_text(),Path(sys.argv[3]); want=sys.argv[4:]
(out/'records').mkdir(parents=True,exist_ok=True); (out/'work').mkdir(exist_ok=True); (out/'work/schema.json').write_text(json.dumps(SCHEMA))
files=sorted(crops.glob('page*_panel_*.png')); ids=[re.sub(r'page(\d+)_panel_(\d+)',r'\1_\2',f.stem) for f in files]
def run(i):
    k=ids[i]; dst=out/'records'/f'{k}.json'
    if dst.exists(): return k,'already done'
    m=cv2.imread(str(files[i])); h,w=m.shape[:2]
    if h<150: return k,'too small, skipped'
    d=out/'work'/k; d.mkdir(exist_ok=True); im=[]; tiles=[]
    f=d/'whole.png'; s=min(1,1500/h); cv2.imwrite(str(f),cv2.resize(m,None,fx=s,fy=s,interpolation=3)); im.append(f)
    n=max(1,-(-(h-150)//850)); step=(h-min(h,1000))/max(1,n-1) if n>1 else 0
    for t in range(n):
        y=int(t*step); f=d/f'zoom{t+1}.png'; cv2.imwrite(str(f),m[y:y+1000]); im.append(f); tiles.append(f'zoom{t+1} covers {100*y/h:.0f}-{100*min(h,y+1000)/h:.0f}% of the height')
    prev=''
    if i: f=d/'previous.png'; p=cv2.imread(str(files[i-1])); q=min(1,700/p.shape[0]); cv2.imwrite(str(f),cv2.resize(p,None,fx=q,fy=q,interpolation=3)); im.append(f); prev='The LAST image is the previous panel, for continuity only: do not list its contents.'
    ask=f'''You are cataloguing one manhwa panel so animators can redraw it without missing anything. Return exactly one record, panel "{k}".
Image 1 is the whole panel. Then close-ups at full size: {"; ".join(tiles)}. {prev}
Do not run any commands. Work only from the images.

Method:
1. Go through each close-up from top to bottom, left to right. List EVERYTHING drawn: people, body parts at the edge, wounds, every patch and drop of blood, sweat, buildings and their parts (roof, eaves, columns, steps, walls, windows, lanterns), paving, sky, clouds, trees, weapons, belts, wraps, sleeve bands, crowns, embroidery, debris, smoke, sparks, energy, speed lines, shadows, light sources, crowds.
2. Look a second time only for what you missed: small, dark, blurred, cropped or behind something. Put those in elements too and name them in found_on_second_look.
3. Group many tiny things of one kind into one element with an approximate count.
Rules: boxes are percent of the WHOLE panel, x0,y0,x1,y1. Left and right hand mean the character's own. Say where blood comes from and whose it is, if the picture shows it. Never guess to fill a field: write "not visible", and use confidence and unsure_about. Do not name a character unless hair, clothes or face match the cast below; otherwise describe them. Copy text exactly; for Korean sound effects give the English meaning. what_must_move lists only movement the drawing itself implies. Leave characters empty if there are none.

Cast:
{cast}'''
    cmd=[CX,'exec','-C',str(d),'--skip-git-repo-check','-s','read-only','--output-schema',str((out/'work/schema.json').resolve()),'-o',str(d/'reply.json'),'-c','model_reasoning_effort="medium"','-c','approval_policy="never"','-c','web_search="disabled"']
    for x in ('browser_use','browser_use_external','computer_use','in_app_browser','apps','plugins','image_generation'): cmd+=['--disable',x]
    for f in im: cmd+=['-i',str(f.resolve())]
    for go in (1,2):
        try:
            r=subprocess.run(cmd+['-'],input=ask,text=True,capture_output=True,timeout=900); (d/'log.txt').write_text(r.stdout[-4000:]+r.stderr[-4000:])
            p=json.loads((d/'reply.json').read_text())['panels']; assert len(p)==1; p=p[0]; p['panel']=k; p['size_px']=[w,h]
            bad=[e.get('name') or e.get('who') or e.get('text') for g in('characters','elements','text') for e in p[g] if not(0<=e['box'][0]<e['box'][2]<=100 and 0<=e['box'][1]<e['box'][3]<=100)]
            p['bad_boxes']=bad; dst.write_text(json.dumps(p,indent=1,ensure_ascii=False)); return k,f"{len(p['characters'])} people, {len(p['elements'])} things, {len(p['text'])} texts, bad boxes {len(bad)}"
        except Exception as x: err=f'{type(x).__name__}: {x}'[:200]
    return k,'FAILED '+err
todo=[i for i,k in enumerate(ids) if not want or k in want]
with ThreadPoolExecutor(4) as ex:
    for r in ex.map(run,todo): print(*r,flush=True)
