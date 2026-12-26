import sys,cv2,shutil; from pathlib import Path
O=Path(__file__).resolve().parent; sys.path.insert(0,str(O.parent/'gate')); from common import ask
W=O/'work'; T=cv2.imread(str(O/'tail-ref.png'))[190:600,0:275]; cv2.imwrite(str(W/'tail.png'),cv2.resize(T,None,fx=2,fy=2,interpolation=3))
def run(n,text,refs):
    f=W/f'{n}.png'; f.unlink(missing_ok=True); ask(W,n,None,text+f'\nUse your built-in image generation tool, at most two tries, keep the better one, save it as {n}.png in this folder at 2160x1200. Do not install or browse.',refs,draw=True); assert f.exists(); m=cv2.resize(cv2.imread(str(f)),(2160,1200),interpolation=3); return m
def split(m,k):
    for i in range(6): r,c=divmod(i,3); cv2.imwrite(str(O/f'draw-{k+i+1:02d}.png'),m[r*600:(r+1)*600,c*720:(c+1)*720])
tail='The man with his back to us in the tail reference shows it: the hair is tied behind and the tied tail is LONG and heavy, hanging to his waist.'
A=run('sheet-A2',f'''Image 1 is a sheet of six animation drawings, 3 across and 2 down, on flat green. Image 2 is the tail reference. Edit image 1: replace the short tuft behind his neck with the long tied tail. {tail} In drawings 1 to 3 it hangs down his back to the waist, swaying slightly. In 4 to 6 it lags behind the fall and lifts a little more each time, one continuous movement. Remove the small bright ring-like mark on the hand at his belly. Change NOTHING else: same poses, faces, places, sizes, clothes, green.''',[O/'v1/sheet-A.png',W/'tail.png'])
cv2.imwrite(str(O/'sheet-A.png'),A); split(A,0)
g=cv2.imread(str(O/'guide-B.png'))
for r in(0,1):
    for c in range(3): cv2.rectangle(g,(c*720+354,r*600+556),(c*720+430,r*600+570),(255,0,255),-1)
cv2.imwrite(str(W/'guide-B-foot.png'),g)
B=run('sheet-B2',f'''Six animation drawings, 3 across and 2 down, that continue the sheet in image 1. Image 2 is the pose guide with a magenta bar under the place of his FRONT shoe. Image 3 is an earlier try with the right drawing quality but wrong places. Image 4 is the tail reference.
Draw the same man as in image 1: same face, clothes, robe length, size and line quality, in the guide's six poses.
- The front shoe is planted. In EVERY cell it stands exactly over the magenta bar, toe at 49 percent of the cell width, the same spot as in image 1. It never moves. (In image 3 it was too far left.)
- The whole body sits over that foot as in the guide, compact: hips close behind the front heel, back knee close behind the front foot, not a wide stride. Head and hands where the guide has them.
- Drawing 1 follows directly from the last drawing of image 1: he is sinking, the back knee is still well above the ground. Drawing 2 the knee is lower, drawing 3 it touches. Drawing 4 the right hand lands flat on the ground, 5 the body sinks onto it, 6 it sags.
- {tail} It floats up behind him in 1 to 3, swings forward over his shoulder side in 4, then settles in 5 and 6. The robe skirt lags the same way and settles.
- Four fingers and a thumb on each hand; left hand stays pressed to his belly.
- Flat pure green (0,255,0) background. Do not draw the magenta bar, ground, shadow, borders or text.''',[O/'sheet-A.png',W/'guide-B-foot.png',O/'v1/sheet-B.png',W/'tail.png'])
cv2.imwrite(str(O/'sheet-B.png'),B); split(B,6)
