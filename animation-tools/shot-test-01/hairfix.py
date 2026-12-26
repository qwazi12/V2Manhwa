import sys,cv2,numpy as np; from pathlib import Path
O=Path(__file__).resolve().parent; sys.path.insert(0,str(O.parent/'gate')); from common import ask
W=O/'work'; I=[cv2.imread(str(O/f'draw-{i:02d}.png')) for i in(9,10,11,12)]; cv2.imwrite(str(W/'late.png'),np.vstack([np.hstack(I[:2]),np.hstack(I[2:])])); f=W/'late2.png'; f.unlink(missing_ok=True)
ask(W,'late2',None,'''Image 1 holds four consecutive animation drawings, 2 across and 2 down, on flat green: a, b, c, d in reading order. Edit it: redraw ONLY the long tied ponytail in b, c and d. Leave a untouched.
In a the ponytail streams out behind his head toward screen right. In b, c, d it now jumps in front of his supporting arm, which is wrong. Remove that hanging hair completely and restore the arm and robe behind it.
- b: the tail is still behind his head to screen right, no longer flying: its middle sags and the tip curves down toward his back.
- c: the tail lands on his back, lying along it toward screen right, the last part lifting slightly.
- d: the tail lies at rest along his back, tip draped over his side, drooping.
Same length and thickness as in a, tied at the same place, same shading. It never crosses the arms or chest. The one long loose lock in front of his face stays as it is.
Everything else stays identical: pose, face, hands, wraps, robe, position, size, flat pure green background.
Use your built-in image generation tool, at most two tries, keep the better one, save it as late2.png in this folder at 1440x1200. Do not install or browse.''',[W/'late.png'],draw=True)
m=cv2.resize(cv2.imread(str(f)),(1440,1200),interpolation=3)
for k,i in((1,10),(2,11),(3,12)): r,c=divmod(k,2); q=m[r*600:(r+1)*600,c*720:(c+1)*720]; cv2.imwrite(str(O/f'draw-{i}.png'),q); d=np.abs(q.astype(int)-I[k]).max(2)[330:,:]; print(i,'changed below the back: %.1f%%'%(100*(d>40).mean()))
cv2.imwrite(str(O/'c.png'),m)
