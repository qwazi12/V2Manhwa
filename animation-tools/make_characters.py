"""Usage: make_characters.py CROPS_DIR CAST.json OUT_DIR   Collects every appearance of every character from the records into one reference sheet each, by level.
Matching uses the name at the START of the record; anything matching nobody lands in the last group so no figure is lost."""
import sys,json,cv2,textwrap,numpy as np
from pathlib import Path
from collections import Counter
crops,cast,out=Path(sys.argv[1]),json.loads(Path(sys.argv[2]).read_text()),Path(sys.argv[3]); D=out/'characters'; D.mkdir(exist_ok=True); [f.unlink() for f in D.glob('*.jpg')]
got={c['id']:[] for c in cast}
for f in sorted((out/'records').glob('*.json')):
    p=json.loads(f.read_text())
    for c in p['characters']:
        w=c['who'].lower().split(', behind')[0].split(' behind ')[0].split(' beside ')[0].split(' near ')[0]
        # earliest mention wins; at the same spot the earlier cast entry wins
        hit=min(((w.find(m),i) for i,x in enumerate(cast) for m in x['match'] if m and m in w),default=(0,len(cast)-1))[1]
        got[cast[hit]['id']].append((p['panel'],c))
rep=[]
for x in cast:
    A=got[x['id']]
    if not A: rep.append((x,0)); continue
    T=[]
    for k,c in A:
        m=cv2.imread(str(crops/f'page{k[:3]}_panel_{k[4:]}.png')); h,w=m.shape[:2]; b=c['box']; q=m[int(b[1]*h/100):max(int(b[1]*h/100)+8,int(b[3]*h/100)),int(b[0]*w/100):max(int(b[0]*w/100)+8,int(b[2]*w/100))]
        s=min(300/q.shape[1],380/q.shape[0]); q=cv2.resize(q,None,fx=s,fy=s,interpolation=3); t=np.full((500,310,3),30,np.uint8); t[26:26+q.shape[0],5:5+q.shape[1]]=q
        cv2.putText(t,f"{k.replace('_',' / ')}  {c['confidence']}",(6,18),0,.48,(255,255,255),1,cv2.LINE_AA)
        for j,l in enumerate(textwrap.wrap(c['action_now'] if len(c['action_now'])>5 else c['pose'],42)[:5]): cv2.putText(t,l.encode('ascii','replace').decode(),(6,424+16*j),0,.4,(200,220,200),1,cv2.LINE_AA)
        T.append(t)
    while len(T)%6: T.append(np.full((500,310,3),30,np.uint8))
    g=np.vstack([np.hstack(T[i:i+6]) for i in range(0,len(T),6)]); H=np.full((56,g.shape[1],3),30,np.uint8); cv2.putText(H,f"LEVEL {x['level']}   {x['name']}   {len(A)} appearances",(10,38),0,1,(80,220,255),2,cv2.LINE_AA)
    cv2.imwrite(str(D/f"level{x['level']}-{x['id']}.jpg"),np.vstack([H,g]),[1,90])
    facts={k:Counter(c[k] for _,c in A if c[k] and 'not visible' not in c[k].lower()).most_common(8) for k in('hair','eyes','clothing','accessories_and_weapons','wounds_and_blood')}
    (D/f"level{x['level']}-{x['id']}.json").write_text(json.dumps(dict(name=x['name'],level=x['level'],panels=[k for k,_ in A],seen=facts,poses=[dict(panel=k,pose=c['pose'],left_hand=c['left_hand'],right_hand=c['right_hand'],expression=c['expression'],facing=c['facing'],action=c['action_now']) for k,c in A]),indent=1,ensure_ascii=False)); rep.append((x,len(A)))
for x,n in rep: print(f"level {x['level']}  {x['name']}: {n}")
print('unmatched:',sorted({c['who'] for _,c in got[cast[-1]['id']]}))
