"""Image-only anonymous region proposal observer; never an enrolled authority.

No renderer palette, actor identifiers, coordinates, masks, expected scene,
depth or planner inputs. Regions are inferred from actual decoded RGB using
connected appearance segments. This is intentionally NOT semantic anatomy or
occlusion recognition: actor class, hidden joints and depth order are unknown.
A separate independently evaluated/enrolled richer observer is required for
complete production preview acceptance.
"""
import json,sys
from pathlib import Path
MAX_PIXELS=1920*1080;MAX_REGIONS=64

def spans(mask):
    import numpy as np
    v=np.asarray(mask,dtype=bool).reshape(-1);edges=np.flatnonzero(np.diff(np.r_[False,v,False]));return [[int(a),int(b-a)] for a,b in zip(edges[::2],edges[1::2])]

def observe_pixels(a):
    import cv2,numpy as np
    if not isinstance(a,np.ndarray) or a.dtype!=np.uint8 or a.ndim!=3 or a.shape[2]!=3 or a.shape[0]*a.shape[1]>MAX_PIXELS:raise ValueError('unsupported bounded independent image')
    H,W=a.shape[:2];grey=cv2.cvtColor(a,cv2.COLOR_BGR2GRAY)
    # Image-derived appearance clusters, not fixed renderer identity colors.
    hist=np.bincount(grey.ravel(),minlength=256);peaks=[i for i in range(256) if hist[i]>=max(8,W*H//1000) and hist[i]>=max(hist[max(0,i-2):min(256,i+3)])]
    peaks=sorted(peaks,key=lambda x:(-hist[x],x));seeds=[]
    for p in peaks:
        if all(abs(p-q)>=8 for q in seeds):seeds.append(p)
        if len(seeds)>=16:break
    if not seeds:return dict(format='preview-blind-answer-1',canvas=[W,H],regions=[],relations=[],unknown=['silhouette','joint-visibility','occlusion'])
    distance=np.stack([np.abs(grey.astype(np.int16)-p) for p in seeds]);lab=np.argmin(distance,axis=0);close=np.min(distance,axis=0)<=6
    regions=[]
    for j in range(len(seeds)):
        n,labels,stats,_=cv2.connectedComponentsWithStats(((lab==j)&close).astype(np.uint8),connectivity=8)
        for i in range(1,n):
            if stats[i,cv2.CC_STAT_AREA]<max(8,W*H//10000):continue
            if len(regions)>=MAX_REGIONS:raise ValueError('anonymous image segmentation exceeds bounded region count')
            regions.append(dict(id=f'region-{len(regions):04d}',kind='unknown',runs=spans(labels==i),landmarks={}))
    return dict(format='preview-blind-answer-1',canvas=[W,H],regions=regions,relations=[],unknown=['semantic-instance-identity','joint-visibility','occlusion'])

def main():
    # This standalone observer never grants approval. The actual signed blind
    # supervisor and enrolled receipt are independent and separate.
    import cv2
    if len(sys.argv)!=3 or Path(sys.argv[1]).name!='picture.png' or Path(sys.argv[2]).name!='seen.json':raise ValueError('only anonymous image and answer path expected')
    a=cv2.imread(sys.argv[1],cv2.IMREAD_COLOR);d=observe_pixels(a)
    with open(sys.argv[2],'x') as f:json.dump(d,f,separators=(',',':'))
if __name__=='__main__':main()
