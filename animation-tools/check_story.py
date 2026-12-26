"""check_story.py BOARD.json LOG_DIR [--facts FILE] [--only "new 03,new 05"] [--jobs 4]
Runs EVERY frame of a story sheet through the anatomy gate, original panels included as a control group, then prints the verdicts and marks them on the sheet.
A frame already judged is skipped only if its picture, crop, facts and the gate itself are all unchanged."""
import sys,json,argparse,subprocess,hashlib,cv2,numpy as np; from pathlib import Path; from concurrent.futures import ThreadPoolExecutor
H=Path(__file__).resolve().parent; q=argparse.ArgumentParser(); q.add_argument('board'); q.add_argument('log'); q.add_argument('--facts'); q.add_argument('--only'); q.add_argument('--jobs',type=int,default=4); z=q.parse_args()
B=json.loads(Path(z.board).read_text()); L=Path(z.log).resolve(); L.mkdir(parents=True,exist_ok=True); root=Path(B['root']).expanduser(); only=z.only and [x.strip() for x in z.only.split(',')]
def pic(f): p=Path(f['image']).expanduser(); return p if p.is_absolute() else root/p
key=lambda f:hashlib.sha256(pic(f).read_bytes()+json.dumps(f.get('box')).encode()+(Path(z.facts).read_bytes() if z.facts else b'')+(H/'gate/image_gate.py').read_bytes()+(H/'gate/species.json').read_bytes()).hexdigest()
def one(f):
    n=f['id'].replace(' ','_'); j=L/f'{n}.json'; k=L/f'{n}.key'; K=key(f)
    if (only and f['id'] not in only) or (j.exists() and k.exists() and k.read_text()==K): return
    [x.unlink() for x in L.glob(f'{n}-*.jpg')]; j.unlink(missing_ok=True)
    c=[sys.executable,str(H/'gate/image_gate.py'),str(pic(f)),f['id'],str(L)]+(['--box',','.join(map(str,f['box']))] if f.get('box') else [])+(['--facts',z.facts] if z.facts else [])
    for _ in range(2):
        r=subprocess.run(c,text=True,capture_output=True)
        if j.exists(): k.write_text(K); print(r.stdout.strip(),flush=True); return
    print(f"{f['id']}: GATE BROKE {r.stderr.strip()[-200:]}",flush=True)
with ThreadPoolExecutor(z.jobs) as ex: list(ex.map(one,B['frames']))
C=dict(PASS=(90,200,90),REVIEW=(0,170,255),FAIL=(60,60,255),none=(150,150,150)); cells=[]; tally={}; lines=[]
for f in B['frames']:
    j=L/f"{f['id'].replace(' ','_')}.json"; k=j.with_suffix('.key'); d=json.loads(j.read_text()) if j.exists() and k.exists() and k.read_text()==key(f) else None; v=d['verdict'] if d else 'none'; tally.setdefault(f['kind'],{}).setdefault(v,0); tally[f['kind']][v]+=1
    m=cv2.imread(str(pic(f))); h,w=m.shape[:2]; b=f.get('box') or [0,0,1,1]; m=m[int(b[1]*h):int(b[3]*h),int(b[0]*w):int(b[2]*w)]; h,w=m.shape[:2]
    for i,x in enumerate(d['defects'] if d else [],1):
        lines.append(f"{f['id']} | {x['severity']} | {x['character']} | {x['body_part']} | {x['defect']} | FIX {x['correction']}")
        if x['box'] and x['severity']!='note': t=max(2,w//250); a=x['box']; cv2.rectangle(m,(int(a[0]*w/100),int(a[1]*h/100)),(int(a[2]*w/100),int(a[3]*h/100)),C[x['severity']],t)
    s=min(400/w,225/h); m=cv2.resize(m,None,fx=s,fy=s,interpolation=3); c=np.full((262,408,3),26,np.uint8); y,x=4+(225-m.shape[0])//2,4+(400-m.shape[1])//2; c[y:y+m.shape[0],x:x+m.shape[1]]=m; cv2.rectangle(c,(2,2),(405,230),C[v],3); cv2.putText(c,f"{f['id']}  {v}",(6,251),0,.6,C[v],2,cv2.LINE_AA); cells.append(c)
while len(cells)%6: cells.append(np.full((262,408,3),26,np.uint8))
cv2.imwrite(str(L/'checked-sheet.png'),np.vstack([np.hstack(cells[i:i+6]) for i in range(0,len(cells),6)])); (L/'faults.txt').write_text('\n'.join(lines)); subprocess.run([sys.executable,str(H/'frame_grid.py'),z.board,str(Path(z.board).resolve().parent/'story-sheet'),'6'],check=True)   # the sheet people read: story chain plus verdicts
print('RESULT',json.dumps(tally)); bad=sum(n for v,n in tally.get('new',{}).items() if v!='PASS'); sys.exit(bool(bad))
