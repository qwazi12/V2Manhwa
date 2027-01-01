"""RETIRED HISTORICAL IMAGE GATE (disabled). image_gate.py IMAGE FRAME_ID LOG_DIR [--box x0,y0,x1,y1] [--sheet MODEL_SHEET] [--before IMG] [--after IMG] [--plan PLAN.json]
AI eyes describe, code decides. Hands are cut out and enlarged, counted without telling the reader which hand to expect, and left or right is worked out from thumb and finger directions.
PASS only if nothing is wrong AND nothing is unexplained. FAIL = redraw. REVIEW = a person must look. Only PASS is written to approved.json, tied to the exact file."""
import sys,json,math,csv,cv2,argparse,time
from pathlib import Path
from common import *
raise SystemExit(LEGACY_PROVIDER_BLOCK)
q=argparse.ArgumentParser(); q.add_argument('image'); q.add_argument('frame'); q.add_argument('log'); [q.add_argument('--'+x) for x in('box','sheet','before','after','plan','facts')]; z=q.parse_args()
L=Path(z.log).resolve(); W=L/'work'/z.frame.replace(' ','_'); W.mkdir(parents=True,exist_ok=True); m=cv2.imread(z.image); assert m is not None,'no image'
if z.box: b=[float(v) for v in z.box.split(',')]; h,w=m.shape[:2]; m=m[int(b[1]*h):int(b[3]*h),int(b[0]*w):int(b[2]*w)]
s=max(1,1500/max(m.shape[:2])); M=cv2.resize(m,None,fx=s,fy=s,interpolation=cv2.INTER_CUBIC); H,Wd=M.shape[:2]; cv2.imwrite(str(W/'frame.png'),M)
SEV=e('impossible','wrong','minor'); DEF=o(body_part=S,defect=S,correction=S,severity=SEV,box=BOX,confidence=e('certain','likely','unsure'))
LIMB=o(part=e('left arm','right arm','left leg','right leg','extra limb','other'),seen=e('whole','partly','hidden'),hidden_by=S,joined_to_body=e('yes','no','cannot tell'),joint_bends_correct_way=e('yes','no','cannot tell'),length_matches_other_side=e('yes','no','cannot tell'),doing=S)
HAND=o(kind=e('hand','foot'),owner=S,side=e('left','right','cannot tell'),box=BOX)
C=o(who=S,species=S,box=BOX,chest_faces=S,pelvis_faces=S,head_faces=S,neck_and_spine_possible=e('yes','no','cannot tell'),balance=S,balance_possible=e('yes','no','cannot tell'),limbs=a(LIMB),hair_and_cloth_direction=S,matches_model_sheet=e('yes','no','no sheet given'))
A=o(characters=a(C),hands_and_feet=a(HAND),force_seen=S,contacts=a(S),defects=a(DEF))
im=[W/'frame.png']; extra=''
for k,t in(('sheet','the approved model sheet'),('before','the approved frame just before'),('after','the approved frame just after')):
    if getattr(z,k): im.append(getattr(z,k)); extra+=f' Image {len(im)} is {t}: compare face, hair, limb lengths, clothing and held items, and report any unexplained change.'
if z.facts: extra+='\nWritten facts about the design, taken from the original panels. They outrank what you think you see in the sheet, whose views hide some parts. Judge matches_model_sheet by these facts first:\n'+Path(z.facts).read_text()
if z.plan: extra+='\nThe frame was meant to show this plan; report every difference that changes the action, contact, limb use or direction. Small differences in position in the picture, size, spacing or exact angle are not faults:\n'+Path(z.plan).read_text()[:9000]
base=f'''You are the anatomy and movement inspector for an animation studio. Image 1 is frame "{z.frame}".{extra}
Find reasons to reject it. An attractive picture is not evidence. Do not run commands.
Work through each figure: count arms, legs, hands and feet and trace each one back to its own shoulder or hip. Decide which way chest, pelvis and head face, then whether neck and spine could do that. Check that elbows and knees bend the right way and that paired limbs match in length once foreshortening is allowed for. Check that the weight is over the feet or that a visible force or motion explains it. Check that hands really touch what they hold, that anyone pushed or pulled reacts, and that hair, cloth, dust and debris all agree with one force. Name limbs by the FIGURE'S OWN left and right.
List both arms and both legs for EVERY figure, even those you cannot see. Hidden parts are fine when something visible covers them or when they fall outside the picture: name what covers them in hidden_by, or write "outside the picture". Write species as "human" for any person, whatever their colour or glow. Known comic conventions (speed lines, simplified far-away faces, hair over eyes) are not defects. Report only what you can point to; use confidence honestly. "impossible" = no body could do it, "wrong" = clearly drawn wrong or contradicts the scene, "minor" = would not be noticed in motion.
In hands_and_feet give a tight box for EVERY visible hand and foot. Boxes are percent of image 1 as x0,y0,x1,y1.'''
r=ask(W,'body',A,base,im)
D=[]; add=lambda who,part,why,fix,sev,box=None,src='':D.append(dict(frame=z.frame,character=who,body_part=part,defect=why,correction=fix,severity=sev,box=box,found_by=src))
for d in r['defects']: add('',d['body_part'],d['defect'],d['correction'],'REVIEW' if d['confidence']=='unsure' and d['severity']!='minor' else {'impossible':'FAIL','wrong':'FAIL','minor':'note'}[d['severity']],d['box'],'body check')
SP=json.loads((Path(__file__).parent/'species.json').read_text())
for c in r['characters']:
    n=c['who']; k_=c['species'].lower().strip(); sp=SP.get('human' if k_.startswith('human') or k_ in('man','woman','person','boy','girl','child') else k_)
    if not sp: add(n,'whole body',f"no anatomy rules for '{c['species']}'",'write them in species.json from the source','REVIEW',c['box'],'code'); continue
    P=[l['part'] for l in c['limbs']]
    for k,want in(('arm',sp['arms']),('leg',sp['legs'])):
        g=[x for x in P if x.endswith(k)]
        if len(g)>want or len(set(g))<len(g): add(n,k+'s',f'{len(g)} listed: {g}','draw exactly two','FAIL',c['box'],'code')
        elif len(g)<want: add(n,k+'s','one is not accounted for','show it or show what hides it','REVIEW',c['box'],'code')
    if 'extra limb' in P: add(n,'extra limb','a limb that belongs to nobody','remove it','FAIL',c['box'],'code')
    for l in c['limbs']:
        if l['seen']!='whole' and len(l['hidden_by'].strip())<3: add(n,l['part'],'partly missing with nothing covering it','draw it or cover it','REVIEW',c['box'],'code')
        for f,t in(('joined_to_body','not joined to the body'),('joint_bends_correct_way','joint bends the wrong way'),('length_matches_other_side','length differs from the other side')):
            if l[f]=='no': add(n,l['part'],t,'redraw this limb','FAIL',c['box'],'code')
    for f,t in(('neck_and_spine_possible','head, neck and spine do not fit together'),('balance_possible','cannot hold this balance')):
        if c[f]=='no': add(n,f.split('_')[0],t,'change the pose','FAIL',c['box'],'code')
    if c['matches_model_sheet']=='no': add(n,'identity','does not match the model sheet','redraw to the sheet','FAIL',c['box'],'code')
# hands and feet, enlarged and read blind
HF=[]
for i,x in enumerate(r['hands_and_feet']):
    b=x['box']; x0,y0,x1,y1=b[0]*Wd/100,b[1]*H/100,b[2]*Wd/100,b[3]*H/100; p=.35*max(x1-x0,y1-y0)+6; q=M[int(max(0,y0-p)):int(min(H,y1+p)),int(max(0,x0-p)):int(min(Wd,x1+p))]
    if min(q.shape[:2])<8: continue
    src=max(x1-x0,y1-y0)/s; g=620/max(q.shape[:2]); f=W/f'part{i+1}.png'; cv2.imwrite(str(f),cv2.resize(q,None,fx=g,fy=g,interpolation=cv2.INTER_CUBIC)); HF.append((x,f,src))
CL=e(*map(str,range(1,13)),'cannot tell')
PT=o(number=I,what_it_is=e('hand','foot','neither'),fingers_visible_without_thumb=I,thumb_visible=T,digits_hidden=I,hidden_by=S,closed_fist=T,seen_from=e('palm side','back of hand','edge','not a hand','cannot tell'),fingers_point_to_clock=CL,thumb_points_to_clock=CL,joined_to_wrist_or_ankle=e('yes','no','cannot tell'),shape=e('correct','wrong','too small to judge'),problem=S)
for j in range(0,len(HF),8):
    G=HF[j:j+8]; t=ask(W,f'parts{j//8+1}',o(parts=a(PT)),f'''Each image is an enlarged cut-out from a comic drawing, centred on one hand or foot. Report on images 1 to {len(G)}, using the image number. Do not run commands. You are not told which hand it should be.
Count only fingers you can separately see at the centre; count the thumb apart. Say how many digits are hidden and by what. For hands, say whether we see the palm or the back, and where the fingers and the thumb point as a clock face (12 = top of the image). If it is blurred or tiny, choose "too small to judge" instead of guessing. A closed fist hides fingertips, not fingers: set closed_fist true when all fingers are curled in. For feet in shoes put 0 fingers, false, 0. Put "none" in problem if it is right.''',[f for _,f,_ in G])
    for p in t['parts']:
        if not 1<=p['number']<=len(G): continue
        x,f,src=G[p['number']-1]; n,lab,b=x['owner'],f"{x['side']} {x['kind']}",x['box']; bg='FAIL' if src>=26 else 'REVIEW'
        if p['shape']=='wrong': add(n,lab,p['problem'],'redraw this part',bg,b,'close-up')
        if p['joined_to_wrist_or_ankle']=='no': add(n,lab,'not joined to a wrist or ankle','redraw this part',bg,b,'close-up')
        if x['kind']=='hand' and p['what_it_is']=='hand' and p['shape']!='too small to judge':
            v=p['fingers_visible_without_thumb']; tot=v+p['thumb_visible']+p['digits_hidden']
            if v>4: add(n,lab,f'{v} fingers plus thumb','draw four fingers and a thumb',bg,b,'count')
            elif v+p['thumb_visible']<5 and (tot!=5 or len(p['hidden_by'].strip())<3 or p['hidden_by'].lower().startswith('none')): add(n,lab,f"{v} fingers, thumb {'seen' if p['thumb_visible'] else 'not seen'}, {p['digits_hidden']} hidden: does not add up to five",'draw the missing digits or show what covers them','REVIEW',b,'count')
            A1,A2=p['fingers_point_to_clock'],p['thumb_points_to_clock']
            if not p['closed_fist'] and p['thumb_visible'] and p['seen_from'] in('palm side','back of hand') and A1.isdigit() and A2.isdigit() and x['side']!='cannot tell':
                u,k=[(math.sin(int(c)*math.pi/6),math.cos(int(c)*math.pi/6)) for c in(A1,A2)]; cr=u[0]*k[1]-u[1]*k[0]
                if abs(cr)>.45:
                    real='right' if (cr>0)!=(p['seen_from']=='palm side') else 'left'
                    if real!=x['side']:
                        t2=ask(W,f'second{j}_{p["number"]}',o(seen_from=e('palm side','back of hand','cannot tell'),evidence=S),f"""One enlarged hand from a comic drawing. Fingers point to {A1} o'clock and the thumb to {A2} o'clock. Is the side turned to us the palm or the back? Look for nails, knuckles and tendons (back) or creases, pads and the thumb mound (palm), and for what the hand is pressing on: a hand pressed against something shows its back. Do not run commands.""",[f])
                        if t2['seen_from']!=p['seen_from']: continue
                        add(n,lab,f'this is drawn as a {real} hand on the {x["side"]} arm (thumb on the wrong side)','mirror or redraw the hand','REVIEW',b,'thumb rule')
sev=[d['severity'] for d in D]; V='FAIL' if 'FAIL' in sev else 'REVIEW' if 'REVIEW' in sev else 'PASS'
if not r['characters'] and r['hands_and_feet']: V='REVIEW'
v=M.copy()
for i,d in enumerate(D,1):
    if d['box']:
        c={'FAIL':(60,60,255),'REVIEW':(0,190,255),'note':(200,200,200)}[d['severity']]; p=[int(t*k/100) for t,k in zip(d['box'],(Wd,H,Wd,H))]; cv2.rectangle(v,(p[0],p[1]),(p[2],p[3]),c,3); cv2.putText(v,str(i),(p[0]+4,min(H-6,p[1]+26)),0,.9,(0,0,0),5); cv2.putText(v,str(i),(p[0]+4,min(H-6,p[1]+26)),0,.9,c,2)
cv2.putText(v,f'{z.frame}: {V}',(12,H-16),0,1.1,(0,0,0),7); cv2.putText(v,f'{z.frame}: {V}',(12,H-16),0,1.1,{'PASS':(120,235,130),'FAIL':(60,60,255),'REVIEW':(0,190,255)}[V],3); cv2.imwrite(str(L/f"{z.frame.replace(' ','_')}-{V}.jpg"),v,[1,90])
rec=dict(frame=z.frame,verdict=V,image=str(Path(z.image).resolve()),sha256=sha(z.image),box=z.box,checked=time.strftime('%Y-%m-%dT%H:%M:%SZ',time.gmtime()),parts_enlarged=len(HF),defects=D); (L/f"{z.frame.replace(' ','_')}.json").write_text(json.dumps(rec,indent=1,ensure_ascii=False))
if V=='PASS': (L/'approved').mkdir(exist_ok=True); (L/'approved'/f"{z.frame.replace(' ','_')}.json").write_text(json.dumps({k:rec[k] for k in('frame','sha256','box','checked')}))
else: (L/'approved'/f"{z.frame.replace(' ','_')}.json").unlink(missing_ok=True)
print(f'{z.frame}: {V}'); [print(f"  {i} {d['severity']} | {d['character']} | {d['body_part']} | {d['defect']} | FIX {d['correction']} [{d['found_by']}]") for i,d in enumerate(D,1)]; sys.exit(V!='PASS')
