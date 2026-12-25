"""from_panels.py CROPS RECORDS OUT : collects what the panel analyser saw of the world, with its panel, as evidence for a world file, and builds the environment model sheet."""
import sys,json,cv2,numpy as np; from pathlib import Path
C,R,O=map(lambda x:Path(x).expanduser(),sys.argv[1:4]); O.mkdir(parents=True,exist_ok=True); G=dict(architecture=('building',),ground=('ground','damage'),sky_and_weather=('sky_weather','smoke_dust'),light=('light_source','fire','energy_magic'),objects=('prop','weapon','debris'),living=('animal','crowd')); out={k:[] for k in G}; per={}
for f in sorted(R.glob('*.json')):
    d=json.loads(f.read_text()); p=d['panel']; per[p]={k:d.get(k,'') for k in('setting','time_and_weather','lighting','forces_and_direction','camera')}; im=None
    for e in d['elements']:
        g=next((k for k,v in G.items() if e['kind'] in v),None)
        if g: out[g].append(dict(panel=p,name=e['name'],description=e['description'],state=e.get('state_or_motion',''),box=e['box'],confidence=e.get('confidence','')))
(O/'evidence.json').write_text(json.dumps(dict(elements=out,panels=per),indent=1,ensure_ascii=False)); rows=[]
for g in out:
    big=sorted([x for x in out[g] if x['confidence']!='unsure'],key=lambda x:-min(1500,(x['box'][2]-x['box'][0])*(x['box'][3]-x['box'][1]))); used=set(); cells=[]
    for x in big:
        if x['panel'] in used or len(cells)==7: continue
        a,b=x['panel'].split('_'); im=cv2.imread(str(C/f'page{a}_panel_{b}.png'))
        if im is None: continue
        used.add(x['panel']); h,w=im.shape[:2]; q=x['box']; m=im[int(q[1]*h/100):max(int(q[3]*h/100),int(q[1]*h/100)+4),int(q[0]*w/100):max(int(q[2]*w/100),int(q[0]*w/100)+4)]; s=min(270/m.shape[1],210/m.shape[0]); m=cv2.resize(m,None,fx=s,fy=s,interpolation=3); c=np.full((262,280,3),28,np.uint8); c[4:4+m.shape[0],5:5+m.shape[1]]=m; cv2.putText(c,x['panel'],(5,232),0,.45,(120,220,255),1,cv2.LINE_AA); cv2.putText(c,x['name'][:38],(5,250),0,.4,(235,235,235),1,cv2.LINE_AA); cells.append(c)
    while len(cells)<7: cells.append(np.full((262,280,3),28,np.uint8))
    t=np.full((30,1960,3),50,np.uint8); cv2.putText(t,f"{g.replace('_',' ')}: {len(out[g])} seen in the chapter",(8,21),0,.6,(255,255,255),1,cv2.LINE_AA); rows+=[t,np.hstack(cells)]
cv2.imwrite(str(O/'environment-model-sheet.png'),np.vstack(rows)); print({k:len(v) for k,v in out.items()})
