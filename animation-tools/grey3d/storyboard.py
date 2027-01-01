"""storyboard.py: start, middle and end frame of every shot with its caption, from the grey scene."""
# Historical production entry is retired; use signed current studio routes.
raise SystemExit('RETIRED LEGACY MEDIA ENTRY: no current signed studio media route')
import math,json,cv2,sys,subprocess,numpy as np; from pathlib import Path; from shots34 import SHOTS
O=Path('../ch34/camera/frames').resolve(); O.mkdir(parents=True,exist_ok=True); L=[]; B=json.load(open('bake.json'))
for s in SHOTS:
    a,b=[math.ceil((x-10.2)*24-1e-6) for x in s['t']]
    for k,n in enumerate((a,(a+b)//2,b-1)): L.append((s,k,n))
for s,k,n in L: subprocess.run(['/Applications/Blender.app/Contents/MacOS/Blender','-b','--factory-startup','-P','render.py','--',str(O),str(n),str(n),'1'],capture_output=True) if not (O/f'{n:04d}.jpg').exists() or '-f' in sys.argv else 0
R=[]
for i in range(0,len(L),3):
    s=L[i][0]; c=np.full((250,1200,3),24,np.uint8)
    for k in range(3): c[4:229,k*400:k*400+400]=cv2.resize(cv2.imread(str(O/f'{L[i+k][2]:04d}.jpg')),(400,225),interpolation=3)
    cv2.putText(c,f"{s['id']}  {s['t'][0]-10.2:.1f}-{s['t'][1]-10.2:.1f}s  {s['size']}, {s['angle']}, {s['move']}  [{s['panel']}]  {s['beat']}"[:128],(6,245),0,.47,(120,235,250),1,16); R.append(c)
if len(R)%2: R.append(R[0]*0+24)
cv2.imwrite('../ch34/camera/storyboard-grey.jpg',np.vstack([np.hstack(R[i:i+2]) for i in range(0,len(R),2)]))
