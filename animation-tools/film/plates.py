"""plates.py [NAME...]: painted backgrounds over the grey layout, and hand-drawn effect sheets. Plate camera is saved so moves can be re-projected."""
if __name__=='__main__':
    raise SystemExit('RETIRED LEGACY MEDIA CLI: use the signed current studio route')
import sys,json,cv2,subprocess,numpy as np; from pathlib import Path; from concurrent.futures import ThreadPoolExecutor
import sheets as S; O=S.O; from common import ask
STY="Style: exactly the original comic's backgrounds: painterly dark night, desaturated blue-grey, crisp thin ink on near stones and beams, soft haze hiding the far parts, no outlines on clouds."
PAL="The palace: long two-tier hall with dark tiled roofs, upturned ridge ends, painted beams and brackets, red columns, low stone terrace with balustrade. Courtyard of worn blue-grey rectangular slabs with cracks. Night, dark cloudy sky."
# name: (time of the camera, how much wider than the shot, refs, what)
PL=dict(
 A=(10.7,1.0,['p002_008','storm'],"Seen from high up: mostly courtyard paving; far wall and sky at the top. A dark red glow lies on the stones and sky toward the upper right."),
 B=(11.8,1.45,['p002_005','p002_008'],"The long palace hall across the background, courtyard paving in front. A faint red glow comes from the right."),
 D=(13.6,1.0,['p002_008','storm'],"Low view over cracked paving toward the far palace walls. Strong red glow in the haze and sky at right, stones rim-lit red from there."),
 E=(14.8,1.0,['p002_005','hold'],"View down on cracked paving, far palace in dark haze at top. Red light falls from our side across the slabs, long shadows away from us."),
 F=(16.4,1.12,['hold','p002_005'],"Paving with deep parallel scratches running left to right, broken slab edges, the palace dim behind. Red blast haze from the right, dark at left."),
 G=(17.7,1.0,['hold','beam'],"Very close view of worn stone slabs from above, cracks, grit, chipped edges, one seam. Red light from the right."),
 J=(21.2,1.0,['storm','p002_008','beam'],"EXCEPTION to 'no people': the Ancestor, the old blood-red man with the tall topknot crown and long beard, sits tiny and far away at 66 to 70 percent of the width, at ground level, hunched, waist-deep in glowing red. Low view over cracked paving, red lit haze and dark sky round him. Do NOT paint the storm bands or any beam."),
 K=(22.3,1.15,['p002_005','boom2'],"High, very wide view over the whole courtyard and palace halls at night, before the explosion: dark, a few tiles and beams already broken loose."),
 L=(23.5,1.0,['p002_005','yh_far'],"Courtyard paving with scattered rubble, palace hall behind in haze. Hard pink-white light from the right edge, dark blue at left."),
 M=(24.6,1.35,['yh_far','p002_008'],"The empty courtyard after a blast: craters and thrown slabs, broken timber, thick drifting blue dust, dim palace. Last dull red embers at far right only."),
 N=(26.4,1.25,['yh_far','p002_005'],"View down on cracked paving with rubble, grit and dust, palace hall dim in blue haze at the top."),
 O=(28.0,1.0,['yh_far','hero_calm'],"Paving and rubble in front, then thick luminous pale blue haze filling the middle and distance, palace barely visible at left."),
 Q=(30.6,1.0,['yh_far'],"Bright pale blue haze and dust clouds glowing from behind in the centre, broken paving in front with rubble, nothing else."),
 S=(33.3,1.0,['yh_front','yh_far'],"Dark blue drifting haze, faint palace shapes, a little rubble low in the picture. Darker than the last shot, calm centre so a man can stand there."),
 T=(34.8,1.15,['yh_back','p002_005'],"Soft mottled dark blue and mauve clouds, faint underside of a palace roof out of focus at right."),
 U=(35.5,1.0,['p002_005','yh_far'],"Low view over paving with rubble, palace hall and doors dim in blue haze."),
 V=(36.5,1.3,['p002_005','yh_far'],"Paving with rubble, palace hall dim in blue haze behind. Even blue night light."),
 W=(38.5,1.08,['catch','p002_005'],"Out of focus blue haze with floating flecks, palace very dim, a little violet haze at the bottom."))
FX=dict(
 fx_storm=(['storm','p002_008'],"A tall storm of blood-red energy: many jagged, near-horizontal swirling streaks stacked one above another, ring behind ring, wider at the top, darker red behind, bright orange-red edges in front, filling the whole cell height. Six successive drawings of the SAME storm turning: every streak travels round, front streaks move left to right, back ones right to left, so drawing 6 leads back into drawing 1."),
 fx_beam=(['beam'],"A pale blue-white energy beam. It enters at the UPPER LEFT corner, very wide and near, and narrows to a point on the ground at 66 percent of the width and 72 percent of the height. Drawing 1: only a thin bright line. 2: the full beam strikes, star-shaped flash at the point. 3 to 5: beam roaring, ragged blue streaks along it, stone chips thrown up around the point. 6: beam blown out to white, flash large."),
 fx_boom=(['boom','boom2'],"One explosion seen from far and slightly above, centred at 55 percent of the width and 60 percent of the height, standing on the ground. Drawing 1: small white core with pink edge and crimson spikes. 2 and 3: grows fast, white-pink core, long crimson shafts radiating, dark red drops thrown out. 4: fills half the cell. 5: fills the cell, core breaking into pink billows. 6: fading crimson smoke and falling drops with dark gaps."),
 fx_dust=(['yh_far','hold'],"A burst of stone dust kicked up on the ground by a sliding body, side view, low and wide, base line at 80 percent of the height. Drawing 1: small sharp puff with grit. 2 and 3: spreads and rises. 4 and 5: thin billows with soft edges. 6: almost gone. Pale blue-grey dust."))
def plate(n):
    raise RuntimeError('RETIRED LEGACY MEDIA ENTRY: no current signed studio media route')
    t,wd,refs,what=PL[n]; 
    if (O/'plates'/f'{n}.png').exists(): return
    ask(O/'work',f'plate_{n}',None,f"""Use your built-in image generation tool to make ONE picture and save it as plate_{n}.png in this folder, 16:9, 1920x1080. At most two tries; keep the better one. Do not install or browse.
Paint an EMPTY background for an animated scene, no people anywhere. Image 1 is the grey layout: keep its camera, horizon, perspective, and the place and size of buildings and walls exactly; its grid lines show the floor direction only and its boxes become the real palace. The other images are original comic art: take the place, colours, light and painting style from them, and leave out their people, lettering and balloons.
{PAL}
THIS PICTURE: {what}
{STY} No text, no border, no speed lines.""",[O/'plates'/f'{n}-grey.jpg']+[O/'refs'/f'{r}.png' for r in refs],draw=True)
    m=cv2.imread(str(O/'work'/f'plate_{n}.png')); print(n,m.shape,flush=True); cv2.imwrite(str(O/'plates'/f'{n}.png'),cv2.resize(m,(1920,1080),interpolation=cv2.INTER_CUBIC))
def fx(n):
    raise RuntimeError('RETIRED LEGACY MEDIA ENTRY: no current signed studio media route')
    if (O/'fx'/f'{n}.png').exists(): return
    refs,what=FX[n]; ask(O/'work',n,None,f"""Use your built-in image generation tool to make ONE picture and save it as {n}.png in this folder, 2160x1200. At most two tries; keep the better one. Do not install or browse.
A sheet of six drawings of one animated effect, 3 across and 2 down, in reading order, equal cells, no lines between them. The images given are original comic art: match their drawing style, shapes and colours exactly and ignore people, buildings and lettering.
EFFECT: {what}
Pure black (0,0,0) background everywhere, it will be laid over the scene as light. Nothing may cross from one cell into the next. No people, no ground, no text.""",[O/'refs'/f'{r}.png' for r in refs],draw=True)
    m=cv2.imread(str(O/'work'/f'{n}.png')); print(n,m.shape,flush=True); cv2.imwrite(str(O/'fx'/f'{n}.png'),cv2.resize(m,(2160,1200),interpolation=cv2.INTER_CUBIC))
if __name__=='__main__':
    L=[]; C={}
    import cam as CAM, scene34 as Z
    for n,(t,wd,_,_) in PL.items():
        c,e,l=Z.cam(t); f=float(np.degrees(2*np.arctan(np.tan(np.radians(c[6])/2)*wd))); F=dict(S.B['frames'][S.fi(t)]); F.update(eye=e.tolist(),look=l.tolist(),fov=f,roll=0); C[n]=dict(eye=F['eye'],look=F['look'],fov=f); L.append(dict(frame=F,who=[],plate=1,out=str(O/'plates'/f'{n}-grey.jpg')))
    json.dump(C,open(O/'plates/cams.json','w')); json.dump(L,open(O/'plates/list.json','w')); subprocess.run(['/Applications/Blender.app/Contents/MacOS/Blender','-b','--factory-startup','-P','render.py','--',str(O/'plates'),str(O/'plates/list.json')],cwd=S.G,capture_output=True)
    def go(n):
        try: fx(n) if n in FX else plate(n)
        except Exception as x: print('FAILED',n,str(x)[:200],flush=True)
    list(ThreadPoolExecutor(3).map(go,sys.argv[1:] or [*FX,*PL]))
