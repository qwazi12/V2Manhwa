"""Model-free independent pixel-only colored-cel triage (not enrolled).

Future CLI accepts only anonymous RGBA PNG and writes bounded data. It cannot
recognize actor identity, anatomy, hand side, contact or hidden occlusion.
Those fields explicitly remain unknown. No renderer/source input accepted.
"""
import json,sys
from pathlib import Path
FORMAT='cel-blind-answer-1'
def observe(pixels):
    import numpy as np
    if pixels.dtype!=np.uint8 or pixels.ndim!=3 or pixels.shape[2]!=4:raise ValueError('exact RGBA only')
    h,w=pixels.shape[:2];m=(pixels[:,:,3]>=128).reshape(-1);e=np.flatnonzero(np.diff(np.r_[False,m,False]));runs=[[int(a),int(b-a)] for a,b in zip(e[::2],e[1::2])]
    if len(runs)>250000:raise ValueError('bounded silhouette runs exceeded')
    # Alpha describes actual visible pixels, not independent anatomy,
    # membership, hidden silhouette or a rendered semantic mask.
    return dict(format=FORMAT,canvas=[w,h],regions=[dict(id='anonymous-1',part='unknown',side='unknown',runs=runs,landmarks={},samples=[])] if runs else [],unknown=['identity','anatomy','side','landmarks','hand','face','contact','occlusion','palette-material'])
def main():
    if len(sys.argv)!=3 or Path(sys.argv[1]).name!='picture.png' or Path(sys.argv[2]).name!='seen.json':raise ValueError('anonymous image-only input/output required')
    import cv2
    p=cv2.imread(sys.argv[1],cv2.IMREAD_UNCHANGED)
    if p is None:raise ValueError('unreadable anonymous image')
    d=observe(p);Path(sys.argv[2]).write_text(json.dumps(d,sort_keys=True,separators=(',',':')))
if __name__=='__main__':main()
