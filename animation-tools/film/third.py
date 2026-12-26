"""third.py: redraws asked for by the finished-shot gate. Old sheets stay in versions-3/. R gets a wider window first, because its hair ran into the edge of the cell."""
import cv2,json,shutil,sys,numpy as np; from concurrent.futures import ThreadPoolExecutor
import sheets as S, sheet_gate as Q; from common import ask; O=S.O; V=O/'versions-3'; V.mkdir(exist_ok=True)
def widen(n,f=.8):
    for d in('sheets','guides'):
        shutil.copy(O/d/f'{n}.png',V/f'{d}-{n}.png'); m=cv2.resize(cv2.imread(str(O/d/f'{n}.png')),(2160,1200)); bg=m[2,2] if d=='guides' else np.uint8([0,255,0]); o=np.zeros_like(m)+np.uint8(bg)
        for i in range(6): r,q=divmod(i,3); c=cv2.resize(m[r*600:(r+1)*600,q*720:(q+1)*720],(int(720*f),int(600*f)),interpolation=cv2.INTER_AREA); h,w=c.shape[:2]; o[(r+1)*600-h:(r+1)*600,(q+1)*720-w:(q+1)*720]=c
        cv2.imwrite(str(O/d/f'{n}.png'),o)
    p=O/'guides'/f'{n}.json'; shutil.copy(p,V/f'guides-{n}.json'); L=json.loads(p.read_text())
    for w in L: x,y,a,b=w['win']; w['win']=[x-a*(1/f-1),y-b*(1/f-1),a/f,b/f]
    p.write_text(json.dumps(L))
FIX=dict(
 C_hero="In every drawing his loose hair and the ends of his sash stream to the RIGHT of the picture, because the storm pulls that way; it never blows left. Both short sleeves keep the same wide white cuff in all six drawings. In drawings 3 and 4 the reaching arm is his LEFT arm, stretched toward us and foreshortened, palm down, fingers spread and angled downward; the other arm stays bent at his side.",
 U_yh="A heavy trail of blood runs from his mouth down his chin, throat and collar in all six drawings. BOTH bloody hands stay pressed on the belly wound in all six. From drawing 3 on one knee buckles: hips and head sink lower in every drawing, and by drawing 6 his shoulders tip forward past his front foot, clearly about to fall. The front shoe stays on exactly the same spot in all six.",
 W_pair="The two men have exactly the same size in all six drawings, the size they have in drawing 1. The wounded man keeps his blood-soaked belly and an ankle-length robe with no trousers or white shin wraps showing. From drawing 3 on his chest and hanging arm sag a little lower into the hero's shoulder, and the hero's near shoulder dips under the weight. All hand contacts stay.",
 S_yh1="In the last two drawings, where he folds forward in a cough, his mouth is wide open and a short spray of blood drops leaves it, with fresh blood on the chin.",
 S_yh2="In drawings 1 to 3 the inner ends of his brows are lifted and his eyes a little wider: unsure, not angry. In the drawings where he folds forward in the second cough his mouth is wide open and a short spray of blood drops leaves it.",
 R_hero="Finish the hair at the LEFT side and top of the head, which now stops at a hard straight or round edge: full swept-back silhouette with tapering inked strand ends, against flat green, same shape in all six drawings.")
def one(n):
    if n!='R_hero': shutil.copy(O/'sheets'/f'{n}.png',V/f'sheets-{n}.png')
    try: S.draw(n,FIX[n]+' '); Q.gate(n); print('==',n,json.loads((O/'gate'/f'{n}.json').read_text())['verdict'],flush=True)
    except Exception as x: print('==',n,'failed',str(x)[:200],flush=True)
def roof(_):
    m=cv2.imread(str(O/'plates/K.png')); h,w=m.shape[:2]
    ask(O/'work','K2',None,f"""Use your built-in image generation tool to make ONE picture and save it as K2.png in this folder, {w}x{h}. At most two tries. Do not install or browse.
Image 1 is a painted background. Edit it: an explosion has just torn the palace roofs. Open several jagged holes in the long tiled roof at left with broken rafters and splintered beams showing, tiles missing along the ridge, a little dust rising. Everything else, the camera, walls, pillars, courtyard, sky, colours and line, stays exactly the same and in exactly the same place. No people, no text.""",[O/'plates/K.png'],draw=True)
    k=cv2.imread(str(O/'work/K2.png')); cv2.imwrite(str(O/'plates/K2.png'),cv2.resize(k,(w,h),interpolation=cv2.INTER_CUBIC)); print('== K2 painted',k.shape,flush=True)
if __name__=='__main__':
    widen('R_hero')
    with ThreadPoolExecutor(4) as p: a=p.submit(roof,0); list(p.map(one,FIX)); a.result()
