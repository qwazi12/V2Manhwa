"""draw_sheets.py A|B : one sheet of six drawings over the rig's poses, flat green behind, then split into frames."""
import sys,cv2,shutil; from pathlib import Path
O=Path(__file__).resolve().parent; sys.path.insert(0,str(O.parent/'gate')); from common import ask
n=sys.argv[1]; B=O.parent.parent/'ai-art/03-storyboard/refs'; W=O/'work'; W.mkdir(exist_ok=True)
refs=[O/f'guide-{n}.png',B/'E-younghoon.png']+([O/'sheet-A.png'] if n=='B' else [])
act={'A':'He stands hunched, sways, then his knees start to give.','B':'His right knee drops to the ground, he falls forward and catches himself on his right hand, then sags.'}[n]
ask(W,f'sheet-{n}',None,f'''Use your built-in image generation tool to make ONE picture and save it as sheet-{n}.png in this folder. At most two tries; keep the better one. Do not install or browse.
Image 1 is a pose guide: six moments of one movement, 3 across and 2 down, reading order. Image 2 is original comic art of the man to draw, Younghoon.{" Image 3 is the approved first half of this movement: same man, same size, same clothes." if n=="B" else ""}
Draw Younghoon six times, one per cell, in EXACTLY the guide's poses, positions, sizes and camera angle, so the drawings can be played one after another as animation. {act}
- Same man in all six: long black hair combed back and tied behind, loose strands, narrow face, plain black robe with long sleeves and a robe skirt over black trousers, DARK cloth wraps on both forearms and shins, black cloth shoes. His own LEFT hand presses his wounded abdomen. His own RIGHT arm hangs, then reaches down. He faces screen left, turned slightly toward us.
- Thin sharp ink and hard cel shading as in image 2, under cool blue night light.
- Every hand has four fingers and a thumb on the correct side. Both legs and feet traceable. Head no larger than in the guide.
- Hair and robe follow the fall: they trail upward and behind as he drops, then settle.
- Flat pure green (0,255,0) background everywhere. No ground line, shadow, dust, border, text or number. Keep each figure fully inside its own cell.''',refs,draw=True)
g=W/f'sheet-{n}.png'; assert g.exists(),'no sheet'; shutil.copy(g,O/g.name); m=cv2.imread(str(g)); h,w=m.shape[:2]; print(w,h)
for i in range(6): r,c=divmod(i,3); cv2.imwrite(str(O/f"draw-{(6 if n=='B' else 0)+i+1:02d}.png"),m[r*h//2:(r+1)*h//2,c*w//3:(c+1)*w//3])
