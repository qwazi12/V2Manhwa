"""Whole-chapter drawing route. One fixed courtyard, one background plate per sequence and direction, six drawings per shot staged from its manhwa panel.
chapter.py plates | draw [IDS] | judge [IDS] | fix [IDS] | comp OUT.mp4 --release|--draft       (needs MANHWA_PROJECT)
k shots: characters on green over the sequence's plate (background cannot flicker). f shots: six whole pictures (effects and crowds, where everything moves)."""
import sys,os,json,cv2,importlib.util,numpy as np; from pathlib import Path; from concurrent.futures import ThreadPoolExecutor
O=Path(__file__).resolve().parent; C=O/'ch'; sys.path.insert(0,str(O.parent/'gate')); from common import ask,o,a,e,S,N
sp=importlib.util.spec_from_file_location('plan',O.parent/'plan/chapter34.py'); PL=importlib.util.module_from_spec(sp); sp.loader.exec_module(PL); ROWS={r['id']:r for r in PL.rows()}
P=Path(os.environ['MANHWA_PROJECT'])/'crops'; CHR=O.parent/'ch34/characters'; RF=O/'refs'; W,H,CW,CH=1280,720,720,600
WORLD="WORLD, the same in every shot of this film: one wide stone-paved palace courtyard at night. The danger stands at screen RIGHT, before the wrecked terrace steps of the main hall. The hero stands at screen LEFT and faces RIGHT. The ancestor faces LEFT. The disciples and the wounded man retreat behind the hero, toward the gate wall at far screen LEFT. Never flip these directions."
BASE="short-sleeved dark charcoal martial robe with a white crossed collar, dark sash, loose dark trousers, white cloth wraps on both forearms and both shins, dark cloth shoes"
LOOK=dict(hero=f"HERO: young man, messy medium-short silver-grey hair, amber eyes, slim face, {BASE}, white cloth sash, white bandage wraps over both hands. He carries one straight slim sword with a plain round guard and a white cloth-wrapped grip.",
younghoon="YOUNGHOON (wounded, barely conscious): man about thirty, black hair combed back and tied behind with one loose strand at the forehead, strong jaw, long plain black robe to the ankles with long sleeves, blood at his mouth and on his belly.",
ancestor="ANCESTOR (an ancient cultivator inside the emperor's body): man of about fifty, black hair pulled tight into a tall squared topknot held by a small gold crown pin, long thin moustache pointing outward and a narrow chin beard, glowing purple eyes, blood smeared on his mouth and cheek, cruel grin, wide-sleeved imperial robe of orange-gold with red dragon patterns over a pale inner collar, broad ornate belt, ornate boots.",
emperor="EMPEROR: man of about fifty with a thin moustache, flat-topped ceremonial crown with hanging beads, floor-length dark navy robe with very wide sleeves, terrified.",
retainers="IMPERIAL RETAINERS: men in blue wide-sleeved court robes with black hair in round topknots.",
jin="JIN CLAN CULTIVATORS: men in long teal-grey wide-sleeved robes with dark sashes, black hair in small high topknots.",
disciples=f"DISCIPLES: young men, each in a {BASE}; one has a grey-brown buzz cut, one a reddish-brown high ponytail, one short dark hair.",
youth="YOUNG MARTIAL ARTIST: young man with tousled black hair and pale grey eyes, in the same dark martial robe as the disciples.")
CREF=dict(hero=[RF/'hero_calm.png',RF/'hero_full.png'],younghoon=[RF/'yh_front.png'],ancestor=[CHR/'level1-ancestor.jpg'],emperor=[CHR/'level2-emperor.jpg'],retainers=[CHR/'level3-retainers.jpg'],jin=[CHR/'level2-jin.jpg'],disciples=[RF/'hold.png'],youth=[RF/'hold.png'])
FACTS="Every hand has four fingers and one thumb on the correct side; every person has two arms and two legs, and joints bend the right way. Nobody wears a headband. Feet stand on the ground unless the action says otherwise; a body that moves shifts its weight first."
LIGHT={'1':'cold blue night light, with deep red light from the blood at screen right','3':'dark red and purple light from screen right, cold blue haze at screen left','4':'hot orange firelight from screen right, dark smoke','5':'bright gold firelight from screen right and above, sparks','6':'violet-purple light from above and from screen right'}
VIEW=dict(R="looking toward the main hall: wide stone terrace steps and the great hall with its tiled roof at centre-right, side pavilions, open paving in the foreground",L="the reverse view, looking toward the gate wall: a long courtyard wall with a roofed gate at centre-left, two small pavilions, open paving in the foreground")
STATE={'1':"Undamaged. A dark pool of blood lies in the paving at centre-right in the R view.",'3':"After a great blast: the paving is cratered and cracked, the terrace steps are broken, the hall front is damaged, red haze and drifting embers.",'4':"The same damage, now on fire: one pavilion burns, flames along the broken terrace, smoke and embers.",'5':"The same damage, the hall roof broken open and burning, gold fire glare, a pale moon through smoke.",'6':"The same damage with fires dying down, and a huge translucent violet dome of energy closing over the whole courtyard; in the L view the dome's wall seals the gate."}
# id: mode, plate side, framing (W wide, M medium, C close), cx, who, sheets, extra
T='''
1A f R W .5 - 1 No people. The column bursts up from the paving at centre-right.
1B f R W .5 - 1 No people. The arc of blood falls back across the paving.
1C f R W .5 emperor,retainers 1 The emperor's party stands small on the terrace at right and turns toward the blood.
1D f R M .5 emperor,retainers 1 The emperor in front with attendants behind him; spatters land on their robes.
1E f R M .5 - 1 No people. Dark picture: a spray crosses the pale hall wall.
1F k L C .5 youth 1 Close on his face, turned toward screen right.
1G f R M .5 - 1 Close on the boiling pool; a dark shape begins to stand inside it. No faces.
1H f R W .5 emperor 1 The emperor's body, lit solid red, rises from the steaming pool at centre-right, eyes glowing, seen small and full height.
1I f L M .5 retainers 1 Four men recoil from something at screen right.
1J f L M .5 disciples 1 Three disciples stare toward screen right; the one with the buzz cut starts to shout.
1K f R W .5 emperor,retainers 1 A spiral of red energy opens round the pool and pulls the small figures of the imperial party toward it.
1L k R C .5 emperor 1 Close: he reaches toward us with one clawing hand while red energy drags him backward.
1M f R W .5 retainers 1 Bodies are only dark shapes inside the red torrent; no wounds shown.
1N f R W .5 - 1 No people. A shockwave cuts a trench across the paving from right to left.
3A k L C .5 hero,younghoon 1 Waist up. The hero stands holding Younghoon, who hangs slumped against him on the screen LEFT side with one arm over the hero's shoulders. The hero turns his head sharply to screen right.
3B f R W .5 ancestor 1 The red haze thins and a standing figure shows through it at centre-right, at first only a dark shape.
3C f R C .5 - 1 Ground level close-up: one ornate boot steps out of the dark blood and plants on the paving. Only the leg below the knee and the robe hem are seen.
3D k R M .55 ancestor 1 Knee up. He lifts his blood-covered right hand before his face, turns it over, flexes the fingers, sneers.
3E k L W .5 hero,younghoon,disciples 2 Full figures. Two disciples run in from screen left, slow down with short steps, and each takes one of Younghoon's arms over his own shoulders; the hero lets the weight pass to them and straightens.
3F k L M .5 hero,younghoon,disciples 1 The hero, waist up at centre-right, looks back over his shoulder to screen left, where the two disciples walk away carrying Younghoon between them, small.
3G k L C .5 hero 1 Close on his bandaged hand at his left hip closing round the sword hilt; the sword is in its scabbard. Only the hand, hilt, hip and forearm are seen.
3H f R W .5 ancestor 1 He stands full height at centre-right while a purple aura climbs round him and lifts his robe.
3I k R C .5 ancestor 1 Face only, turned three-quarters to screen left.
3J k L C .5 hero 1 Face only, straight on, frozen.
3K f R W .5 ancestor 1 Crimson energy surges off him in waves across the courtyard.
3L k R C .5 ancestor 1 Chest up, leaning forward toward screen left, lit red from below.
3M k L M .5 hero,disciples 1 The hero chest up in profile facing right turns his head to screen left and shouts; three disciples stand small behind him.
3N k L W .5 disciples,younghoon 1 Full figures. Two disciples, each with one of Younghoon's arms over his shoulders and a hand at his back, turn and carry him away to screen left; his feet drag.
3O f L W .5 - 1 No people. Embers and burnt paper talismans drift across the courtyard.
3P k L W .5 hero 2 Full figure facing right. He draws the sword from the scabbard at his left hip with his right hand, slides his rear foot back, and sinks into a wide low stance with the blade held low.
3Q k L C .5 hero 1 Face only, three-quarters to screen right, hair blown back.
4A f R W .5 jin 1 High view down on the courtyard and hall; tiny figures leap clear of a spreading blast.
4B f R W .5 jin 1 A second blast opens among the pavilions and small figures are thrown through the air.
4C k R M .5 ancestor 1 Knee up, standing in red light, laughing, head tilted.
4D k L M .5 hero 2 Waist up facing right. He shouts and raises his drawn sword in both hands to a guard before him.
4E k L M .45 jin 1 One Jin cultivator, waist up, locks his fingers into a hand sign before his chest and shouts; his sleeves swing.
4F k L W .5 jin 2 Full figures. Three Jin cultivators run in from screen left, spread apart, stop with short braking steps and set their feet, facing right.
4G f R W .5 ancestor 1 He sweeps one arm and a gale rips the paving up in a line toward screen left.
4H f R W .5 ancestor 1 He stands small at the centre of an expanding ring of dust and red light.
4I f R W .5 - 1 No people. The shockwave hurls stones and embers outward.
4J f R W .5 - 1 No people. Curved blades of flame sweep across the air from right to left.
4K f R W .5 - 1 No people. The firestorm tears a pavilion apart; roof and timbers fall.
4L f R M .5 ancestor 1 He roars with arms wide inside a whirl of fire.
4M f L W .5 jin 1 Three Jin cultivators brace, slide backward on the paving, and are lifted off their feet by the gale from screen right.
4N f L W .5 jin,disciples 1 Fighters leap up and away to screen left as fire sweeps under them.
4O k L W .5 hero 1 Full figure facing right, sword held low in his right hand, leaning into the heat with feet set wide; his robe snaps back to screen left.
5A k R C .5 ancestor 1 Chest up, head thrown back laughing, one arm rising.
5B f R W .5 - 1 No people. One huge wing of gold flame unfurls across the picture.
5C f R W .5 - 1 No people. A colossal golden phoenix of flame rises above the hall and spreads its wings.
5D f R W .5 - 1 No people. The phoenix screeches, drops its head and crushes the hall roof.
5E k L C .5 hero 1 Face in profile facing right, sweat running.
5F k L C .5 hero 1 Close on his bandaged right hand tightening on the sword grip. Only hand, grip and forearm.
5G f L W .5 disciples,younghoon 1 Far away near the gate, two tiny disciples hurry along carrying Younghoon.
5H k L W .5 hero 2 Full figure facing right. From one knee he pushes up to standing and brings the sword up to rest by his right shoulder, feet apart.
5I f R W .5 hero 1 The phoenix dives from upper right toward the hero, who stands tiny at lower left with his back partly to us.
5J k L W .5 hero 2 Full figure facing right. He coils with his weight on the back leg, then swings the sword up and across in one great diagonal cut from low left to high right, hips turning first, ending with the blade high.
5K f R W .5 - 1 No people. One blue-white line of light slashes diagonally across the gold fire.
5L f R W .5 - 1 No people. The line splits the phoenix's head in two and the halves peel apart in sparks.
5M f L W .5 hero 1 The hero stands small at centre while the two burning halves pass either side of him and break on the paving.
5N k L W .5 hero 1 Full figure facing right, low braced stance, sword down, robe whipping to screen left; his feet slide a hand's width and hold.
5O k L C .5 hero 1 Face and shoulders seen from slightly above; he lifts his head and looks up to the upper right.
5P k L C .5 hero 1 Close on both bandaged hands tightening on the sword grip before his body, shoulders rising and falling with one breath out.
6A k R M .5 ancestor 1 Knee up, hands behind his back, he smirks and takes one slow step toward screen left.
6B k R C .5 ancestor 1 Close on his open right palm rising, fingers spread; violet light gathers above it.
6C f R W .5 ancestor 1 A beam of violet light shoots from his raised palm into the sky.
6D f L W .5 hero 1 The hero seen small from behind at the bottom, looking up at violet lightning twisting into a vortex that fills the sky.
6E k L C .5 hero 1 Face only, three-quarters right; violet light sweeps across it and his eyes narrow.
6F f L W .5 disciples 1 The edge of the violet dome comes down over the pavilions and small figures scatter.
6G f L W .5 disciples,younghoon 1 The retreating group reaches the gate, now sealed by the violet wall; they stop short and one recoils from it with a hand up.
6H k L W .5 disciples,younghoon 1 Full figures. The two disciples kneel and lower Younghoon to sit against the wall; one keeps a hand behind his shoulders.
6I k R W .5 ancestor 2 Full figure. He runs straight toward screen left and toward us, robe and sleeves streaming behind, arms low, grinning.
6J k R C .5 ancestor 1 Face only; he licks his upper lip with a manic grin.
6K k L C .5 hero 1 Extreme close-up of one amber eye and the bridge of the nose, facing right.
6L k L M .5 hero 1 Thigh up facing right. He settles into his stance holding the sword in both hands; the blade lights up pale blue; he gives a small grim laugh.
'''
SH={}
for l in T.strip().split('\n'):
    i,m,side,fr,cx,who,n,ex=l.split(' ',7); SH[i]=dict(ROWS[i],mode=m,plate=i[0]+side,fr=fr,cx=float(cx),who=[] if who=='-' else who.split(','),n=int(n),extra=ex)
def panel(s): k=s['panel']; p=P/f'page{k[:3]}_panel_{k[4:]}.png'; return p if p.exists() else None
def plates(keys=None):
    def one(k,ref=None):
        seq,side=k[0],k[1]; out=C/'plates'/f'{k}.png'
        if out.exists(): return
        if ref is None: imgs=[RF/'palace.png']; lead="Image 1 is original comic art of this palace, for architecture and drawing style only."
        else: imgs=[ref,RF/'palace.png']; lead="Image 1 is the finished background of this exact view at an earlier moment. Redraw the SAME view: same buildings, same camera, same horizon, every building in the same place. Change only the light and the damage as told. Image 2 is original comic art of the palace, for style."
        p=f"""Use your built-in image generation tool to make ONE picture and save it as {k}.png in this folder, 1920x1080 (16:9). One try. Do not install or browse.
{lead}
A background painting for an animated film in the style of the original comic: painterly digital background, sharp architectural drawing, no outlines round soft things.
PLACE: a wide stone-paved palace courtyard at night. VIEW: {VIEW[side]}. Camera at standing eye height, level horizon one third up the picture.
STATE: {STATE[seq]} LIGHT: {LIGHT[seq]}.
No people, no animals, no text, no borders, nothing in the near foreground."""
        try: ask(C/'work',k,None,p,imgs,effort='medium',draw=True); m=cv2.imread(str(C/'work'/f'{k}.png')); cv2.imwrite(str(out),cv2.resize(m,(1920,1080),interpolation=cv2.INTER_AREA)); print('plate',k,flush=True)
        except Exception as x: print('FAILED plate',k,str(x)[:200],flush=True)
    list(ThreadPoolExecutor(2).map(one,['1R','1L']))
    list(ThreadPoolExecutor(8).map(lambda k:one(k,C/'plates'/f'1{k[1]}.png'),[q+s for q in '3456' for s in 'RL']))
def prompt(s,k,fix=None):
    n=f"{s['id']}_{k}"; imgs=[]; names=[]
    def add(p,t):
        if p and Path(p).exists() and len(imgs)<5: imgs.append(p); names.append(f"Image {len(imgs)} is {t}.")
    if fix: add(C/'sheets'/f'{n}.png',"the current sheet: edit it")
    add(C/'plates'/f"{s['plate']}.png","the finished background of this place, for the setting, light and where the ground is"+("" if s['mode']=='f' else "; the film will put your figures over it"))
    if panel(s): add(panel(s),"the original comic panel this shot is staged from. Take the staging, pose, expression and drawing style from it. Never copy its lettering, balloons or sound-effect marks")
    if k==2: add(C/'sheets'/f"{s['id']}_1.png","the finished first sheet of this same shot, moments 1 to 6. Yours continues it")
    for w in s['who']:
        for r in CREF[w][:1 if len(s['who'])>1 else 2]:
            if not Path(r).exists(): raise SystemExit(f"BLOCKED: the reference picture of {w} for shot {s['id']} is missing ({Path(r).name}). A drawing is never requested without the character's reference.")
            add(r,f"original art of {w.upper()}, for face, hair and clothes")
    fr=dict(W='Full figures, with room above the heads and below the feet.',M='Medium shot.',C='Close-up.')[s['fr']]
    part=("" if s['n']==1 else f"This shot has twelve drawings on two sheets. This is sheet {k}: moments {1 if k==1 else 7} to {6 if k==1 else 12}. "+("Stop half way through the movement." if k==1 else "Begin exactly where sheet 1 ended and finish the movement; keep figures the same size and in the same place as sheet 1."))
    who=' '.join(LOOK[w] for w in s['who'])
    if s['mode']=='k': body=f"""Draw ONLY the people{' and what they hold' if 'hero' in s['who'] else ''}, on a flat pure green (0,255,0) background everywhere: no ground, no shadow on the ground, no dust, no speed lines, no glow, no borders. Each cell is the middle part of one film frame whose background is image {2 if fix else 1}: place and size the figures so they would stand correctly in that picture, and keep them the same size and in the same place in all six cells unless the action moves them."""
    else: body=f"""Each cell is a complete picture: the same place as image {2 if fix else 1}, seen from the same side, with the action in it. Keep the buildings and horizon in the same place in all six cells; only the action, effects and light change. Keep everything important inside the middle band of each cell: the top and bottom eighth will be cut off."""
    p=f"""Use your built-in image generation tool to make ONE picture and save it as {n}.png in this folder, 2160x1200. At most two tries; keep the better one. Do not install or browse.
{' '.join(names)}
{"Edit the current sheet: "+fix+" Change nothing else." if fix else ""}
The picture is a sheet of SIX animation drawings, 3 across and 2 down, read left to right then top to bottom, every cell the same size, thin grey lines between cells, no numbers or text anywhere. The six drawings will be played one after another as film, so they must be six successive moments of ONE continuous movement, evenly spaced over {s['sec']/s['n']:.1f} seconds: each differs from the one before by a small clear step, never a jump, never two the same. Faces, clothes, proportions, colours and line must be identical in all six.
SHOT: {s['what']} {s['extra']} {fr}
MOVES: {s['moves']}. {part}
{WORLD}
{('WHO: '+who) if who else ''}
{body}
RULES
- Style: exactly the original comic art: sharp thin dark ink line, hard-edged cel shading in two or three tones. LIGHT: {LIGHT[s['seq']]}.
- {FACTS}
- No lettering of any kind. No gore close up: blood is flat dark red shapes."""
    return n,p,imgs
def draw(ids,fixes=None):
    def one(i):
        s=SH[i]
        for k in range(1,s['n']+1):
            n,p,imgs=prompt(s,k,(fixes or {}).get(f'{i}_{k}'))
            if (C/'sheets'/f'{n}.png').exists() and not fixes: continue
            if fixes and f'{i}_{k}' not in fixes: continue
            try:
                (C/'work'/f'{n}.png').unlink(missing_ok=True); ask(C/'work',n,None,p,imgs,effort='medium',draw=True); m=cv2.imread(str(C/'work'/f'{n}.png')); assert m is not None
                if fixes: (C/'sheets'/f'{n}.png').rename(C/'sheets'/f'{n}.before-fix.png')
                cv2.imwrite(str(C/'sheets'/f'{n}.png'),cv2.resize(m,(CW*3,CH*2),interpolation=cv2.INTER_CUBIC)); print('drawn',n,flush=True)
            except Exception as x: print('FAILED',n,str(x)[:160],flush=True); break
    list(ThreadPoolExecutor(8).map(one,ids))
JS=o(verdict=e('PASS','FAIL'),defects=a(o(cells=S,kind=e('anatomy','identity','jump or repeat','direction','contact or weight','background','lettering','other'),defect=S)),fix=S)
def judge(ids):
    def one(i):
        s=SH[i]
        for k in range(1,s['n']+1):
            n=f'{i}_{k}'; f=C/'sheets'/f'{n}.png'
            if not f.exists(): continue
            imgs=[f]+([panel(s)] if panel(s) else [])+[r for w in s['who'][:2] for r in CREF[w][:1]]
            p=f"""You are an independent checker of animation drawings. Do not be generous: you did not draw these.
Image 1 is a sheet of six drawings (3 across, 2 down, reading order) that will be played in order as film. {'Image 2 is the comic panel the shot is staged from. ' if panel(s) else ''}Any later images are original art of the characters.
SHOT: {s['what']} {s['extra']} MOVES: {s['moves']}.
{WORLD}
WHO: {' '.join(LOOK[w] for w in s['who'])}
Check, cell by cell and in order: 1 anatomy (limbs, fingers, joints, proportions); 2 identity (same face, hair and clothes in every cell and matching the original art); 3 sequence (six successive moments of one movement: no jump, no two cells the same, no reset; a body that moves shifts weight; hands that hold something stay on it); 4 direction (hero faces right, ancestor faces left, danger at right); 5 no lettering or numbers; 6 {'the background is flat green in every cell' if s['mode']=='k' else 'buildings and horizon stay in the same place in every cell'}.
FAIL if any defect would be noticed by a viewer at normal speed. In fix, write one short instruction an artist could follow to correct the sheet, or an empty string."""
            try: r=ask(C/'gate',n,JS,p,imgs,effort='medium'); json.dump(r,open(C/'gate'/f'{n}.json','w'),indent=1); print(n,r['verdict'],'; '.join(d['kind'] for d in r['defects']),flush=True)
            except Exception as x: print('NOJUDGE',n,str(x)[:120],flush=True)
    list(ThreadPoolExecutor(8).map(one,ids))
def cells(i):
    s=SH[i]; L=[]
    for k in range(1,s['n']+1):
        m=cv2.imread(str(C/'sheets'/f'{i}_{k}.png'))
        if m is None: break
        L+=[m[r*CH+4:(r+1)*CH-4,q*CW+4:(q+1)*CW-4] for r in range(2) for q in range(3)]
    return L
def frames(i):
    """the shot's film frames, each drawing held for an equal share of the shot"""
    s=SH[i]; L=cells(i); nf=int(round(s['sec']*24))
    if not L: return None
    bg=cv2.imread(str(C/'plates'/f"{s['plate']}.png")); z=dict(W=1.,M=.62,C=.4)[s['fr']]; bw=int(1920*z); bh=int(1080*z); x0=int((1920-bw)*(.62 if s['plate'][1]=='R' else .38)); y0=int((1080-bh)*.45)
    bg=cv2.resize(bg[y0:y0+bh,x0:x0+bw],(W,H),interpolation=cv2.INTER_CUBIC)
    if z<1: bg=cv2.GaussianBlur(bg,(0,0),3 if s['fr']=='M' else 7)
    out=[]
    for c in L:
        if s['mode']=='f': m=cv2.resize(c,(W,int(W*c.shape[0]/c.shape[1])),interpolation=cv2.INTER_CUBIC); y=(m.shape[0]-H)//2; out.append(m[y:y+H])
        else:
            if s['fr']=='C': c=cv2.resize(c,(W,int(W*c.shape[0]/c.shape[1])),interpolation=cv2.INTER_CUBIC); y=(c.shape[0]-H)//2; c=c[y:y+H].astype(np.float32)      # a close-up fills the frame
            else: c=cv2.resize(c,(int(H*c.shape[1]/c.shape[0]),H),interpolation=cv2.INTER_CUBIC).astype(np.float32)
            b,g,r=cv2.split(c); k=np.clip((g-np.maximum(r,b)-18)/55,0,1); al=cv2.GaussianBlur(1-k,(0,0),.7)[...,None]; c[...,1]=np.minimum(g,np.maximum(r,b)+12)
            im=bg.astype(np.float32).copy(); x=int((.5 if s['fr']=='C' else s['cx'])*W-c.shape[1]/2); a0,a1=max(0,x),min(W,x+c.shape[1]); im[:,a0:a1]=im[:,a0:a1]*(1-al[:,a0-x:a1-x])+c[:,a0-x:a1-x]*al[:,a0-x:a1-x]; out.append(np.clip(im,0,255).astype(np.uint8))
    return [out[min(len(out)-1,j*len(out)//nf)] for j in range(nf)]
def comp(dst,mode=None):
    import subprocess
    # RELEASE GUARD (studio/manifest.py): release needs every sheet registered, unchanged and passed, and a plan in whole frames. Draft marks every frame.
    sys.path[:0]=[str(O.parent/'studio'),str(O.parent/'gates')]; from manifest import Manifest,guard,Blocked; import timeline, check as CK
    M=Manifest(C/'manifest.json',project='chapter 34, whole chapter'); ids=[f"sheet:{i}_{k}" for i,s in SH.items() for k in range(1,s['n']+1)]; P=guard(M,ids,CK.POLICY,mode)
    tl=[r for r in timeline.check_rows([r for r in PL.rows() if r['seq']!='2']) if r['verdict']=='FAIL']
    if mode=='release' and tl: raise Blocked([dict(code='FAIL',artifact='plan',gate='timeline',detail=tl[0]['observed'])])
    if mode=='draft' and 'draft' not in Path(dst).name.lower(): raise SystemExit('a draft file must have "draft" in its name')
    pr=subprocess.Popen(['ffmpeg','-v','error','-y','-f','rawvideo','-pix_fmt','bgr24','-s',f'{W}x{H}','-r','24','-i','-','-c:v','libx264','-crf','17','-pix_fmt','yuv420p',dst],stdin=subprocess.PIPE); sample=cv2.VideoCapture(str(O/'film-silent.mp4')); miss=[]
    for r in PL.rows():
        if r['seq']=='2': continue
        if r['id']=='3A':
            while True:
                ok,m=sample.read()
                if not ok: break
                pr.stdin.write(m.tobytes())
        F=frames(r['id'])
        if F is None: miss.append(r['id']); F=[np.full((H,W,3),40,np.uint8)]*int(round(r['sec']*24)); [cv2.putText(F[0],f"{r['id']} not drawn",(60,360),0,1.4,(200,200,200),2)]
        for m in F:
            if mode=='draft': m=m.copy(); cv2.putText(m,'DRAFT - NOT APPROVED',(20,H-24),0,.9,(0,0,0),5,16); cv2.putText(m,'DRAFT - NOT APPROVED',(20,H-24),0,.9,(0,220,255),2,16)
            pr.stdin.write(m.tobytes())
    pr.stdin.close(); pr.wait(); print('missing',miss)
if __name__=='__main__':
    c=sys.argv[1]; ids=sys.argv[2:] or list(SH)
    if c=='plates': plates()
    elif c=='draw': draw(ids)
    elif c=='judge': judge(ids)
    elif c=='fix': draw(list({k.split('_')[0] for k in F}),F) if (F:={p.stem:json.load(open(p))['fix'] for p in (C/'gate').glob('*_?.json') if json.load(open(p))['verdict']=='FAIL' and json.load(open(p))['fix'] and (not sys.argv[2:] or p.stem.split('_')[0] in sys.argv[2:])}) else print('nothing to fix')
    elif c=='comp': comp(sys.argv[2],'release' if '--release' in sys.argv else 'draft' if '--draft' in sys.argv else None)
