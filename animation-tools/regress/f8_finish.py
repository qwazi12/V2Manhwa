"""F8 SUITE: the finishing departments between checked movement and a finished video.      python3 regress/f8_finish.py [ONLY]
  finish/xsheet.py (exposure from movement), finish/layerplan.py (what must be seen), finish/soundplan.py (cues from physical events),
  render/request.py (a request only from approved files) and render/backends.py (a backend may only draw).
Everything is made up here and written to a temporary folder; nothing is kept. The movement is two made-up people on a made-up skeleton,
written straight into the public motion-3 format by the arithmetic below: no solver, no story, no drawing of ours. No external tool is
run: the Bloodshot adapter is exercised with a stub program written here. Keys are throwaway test keys (regress/keys.py).
A planted fault counts as caught only when the rule it is meant for FAILS and did not fail in its control (or the request is refused with
the reason named). A control passes only when nothing FAILS and nothing needs review.
  f8_finish.py --fixture OUT_DIR | --tamper SCENE_DIR OUT_DIR      (used by the runner tests: the made-up scene, and a faulty sheet, as stages of a real project)"""
import sys,os,json,copy,math,hashlib,tempfile,stat,subprocess
from fractions import Fraction
from pathlib import Path
import numpy as np
R=Path(__file__).resolve().parent.parent; sys.path[:0]=[str(R/d) for d in('studio','gates','grey3d','finish','render','regress')]
import xsheet as XS, layerplan as LP, soundplan as SP, request as RQ, backends as BK
from rendered import Bad
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
W,H=160,120; HZ=240; LAST=480                                        # two seconds: samples 0 to 480, 48 frames at 24, 96 at 48, 120 at 60

# ================================================================ a made-up scene, straight into motion-3
REST=dict(pelvis=(None,[0,1.0,0]),chest=('pelvis',[0,.45,0]),head_top=('chest',[0,.35,0]))
for s_,x_ in(('L',1),('R',-1)): REST.update({s_+'shoulder':('chest',[.18*x_,0,0]),s_+'elbow':(s_+'shoulder',[0,-.28,0]),s_+'wrist':(s_+'elbow',[0,-.25,0]),s_+'hip':('pelvis',[.1*x_,0,0]),s_+'knee':(s_+'hip',[0,-.45,0]),s_+'ankle':(s_+'knee',[0,-.42,0]),s_+'ball':(s_+'ankle',[0,-.06,.14])})
BONES=dict(torso=('pelvis','chest',.28),head=('chest','head_top',.2))
for s_ in 'LR': BONES.update({s_+'upperarm':(s_+'shoulder',s_+'elbow',.09),s_+'forearm':(s_+'elbow',s_+'wrist',.08),s_+'thigh':(s_+'hip',s_+'knee',.13),s_+'shin':(s_+'knee',s_+'ankle',.1),s_+'foot':(s_+'ankle',s_+'ball',.09)})
def skeleton(who):
    """a made-up skeleton-1 file: joints with offsets, parts as bones in the frame of their first joint"""
    return dict(format='skeleton-1',version=1,species='human',topology='made-up-test',basis='rh-yup-m',character=who,fixture=True,quaternion='wxyz',
                joints=[dict(name=j,parent=p,offset=o) for j,(p,o) in REST.items()],parts={n:dict(frame=a,a=[0,0,0],b=REST[b][1],radius=w/2) for n,(a,b,w) in BONES.items()},patches={})
def pose(x,z=0.,arm=0.):
    """joints of somebody standing at x, z; the left arm swung forward by `arm` radians about the shoulder"""
    J={}
    def at(j):
        if j not in J: p,o=REST[j]; J[j]=[a+b for a,b in zip(at(p) if p else [x,0,z],o)]
        return J[j]
    for j in REST: at(j)
    sh=J['Lshoulder']; J['Lelbow']=[sh[0],sh[1]-.28*math.cos(arm),sh[2]+.28*math.sin(arm)]; J['Lwrist']=[sh[0],sh[1]-.53*math.cos(arm),sh[2]+.53*math.sin(arm)]
    return {j:[round(v,6) for v in p] for j,p in J.items()}
def ada(i):
    """still to sample 120; raises an arm to 240; runs at 3 m/s to 360; then drifts at 0.1 m/s"""
    x=-.9+(0 if i<240 else 3*(i-240)/HZ if i<360 else 1.5+.1*(i-360)/HZ); return pose(x,arm=0 if i<120 else 1.2*min(i-120,120)/120)
def scene():
    """-> dict of the files of the scene, by name"""
    S=[dict(i=i,actors=dict(ada=dict(root=dict(p=ada(i)['pelvis'],q=[1,0,0,0]),local={},joints=ada(i)),bo=dict(root=dict(p=[.7,1.0,-.6],q=[1,0,0,0]),local={},joints=pose(.7,-.6)))) for i in range(LAST+1)]
    sk={a:skeleton(a) for a in('ada','bo')}; js=lambda o:json.dumps(o).encode()
    con=lambda id,actor,part,patch,surface,mode,acq,rel,app=None:dict(id=id,a=dict(actor=actor,part=part,patch=patch),b=dict(object=dict(ground='floor',face='post')[surface],surface=surface,patch='top'),mode=mode,i=dict(approach=acq if app is None else app,acquire=acq,hold=[acq,rel],release=rel),load=dict(claim=None,unit='N'),reason='made up')
    M=dict(format='motion-3',hz=HZ,samples_n=LAST+1,basis='rh-yup-m',skeletons={a:dict(path=f'skeleton-{a}.json',sha256=hashlib.sha256(js(sk[a])).hexdigest(),species='human') for a in sk},
      surfaces=[dict(id='ground',object='floor',material='stone',friction=dict(value=None,source='unknown'),local=[[-4,0,-3],[4,0,-3],[4,0,3],[-4,0,3]]),dict(id='face',object='post',material='wood',friction=dict(value=None,source='unknown'),local=[[-.3,0,0],[.3,0,0],[.3,1.0,0],[-.3,1.0,0]])],
      objects=[dict(id='floor',static=True,transforms=[dict(p=[0,0,0],q=[1,0,0,0])]),dict(id='post',static=True,transforms=[dict(p=[.7,0,-.3],q=[1,0,0,0])])],
      presence=dict(ada=[dict(i=[0,LAST],state='present',reason='in the scene')],bo=[dict(i=[0,119],state='absent',reason='has not arrived'),dict(i=[120,LAST],state='present',reason='arrived')]),samples=S,
      contacts=[con('stand','ada','Rfoot','Rsole','ground','rest',0,240),con('L-step','ada','Lfoot','Lsole','ground','plant',260,300,250),con('R-step','ada','Rfoot','Rsole','ground','plant',325,345,315),
                con('lean','ada','Lforearm','Lforearm_front','face','touch',380,440,370),con('hold','bo','Rforearm','Rpalm','face','grip',400,480,390)],
      events=[dict(id='land',kind='impact',actor='ada',i=[300,302],reason='made up'),dict(id='look',kind='turn',actor='bo',i=[420,440],reason='made up')])
    eye=lambda i:[.2+(.4*(i-240)/240 if i>=240 else 0),1.0,4.2]; k=W/2/math.tan(math.radians(50)/2)
    C=dict(format='camera-1',samples={q:[dict(i=i,matrix=[[k,0,-W/2,W/2*eye(i)[2]-k*eye(i)[0]],[0,-k,-H/2,H/2*eye(i)[2]+k*eye(i)[1]],[0,0,-1,eye(i)[2]]]) for i in range(a,b)] for q,a,b in(('S1',0,240),('S2',240,480))})
    shots=dict(format='shots-1',shots=[dict(id='S1',i=[0,240]),dict(id='S2',i=[240,480])],narration=[dict(id='n1',text='a made-up line',i=[0,200])],dialogue=[dict(id='d1',speaker='bo',text='a made-up answer',i=[400,470])])
    wind=dict(format='wind-1',spans=[dict(id='calm',i=[0,239],speed=0.0,direction=[1,0,0]),dict(id='gust',i=[240,480],speed=6.0,direction=[1,0,0])])
    src=dict(id='synthetic-wind',version='1',commit='559e80921b029bc0841315644227e716a355d19e',sha256=hashlib.sha256(js(wind)).hexdigest())
    contract=dict(format=SP.WA.CONTRACT,source=src,motion_sha256=SP.WA.digest(M),units='m/s',basis='rh-yup-m',hz=HZ,samples_n=LAST+1,
        span_convention='inclusive-native-partition',between_samples='linear-native-explicit',
        events=[dict(id='gust-event',kind='gust',i=[239,480],source='synthetic authored fixture',reason='declared onset')],gusts=[dict(at_i=240,event_id='gust-event',source='synthetic authored fixture')],ramps=[])
    pin=dict(format='wind-adapter-pin-1',pin=dict(source=src,contract_sha256=SP.WA.digest(contract)))
    return {'motion.json':js(M),'camera.json':js(C),'shots.json':js(shots),'wind.json':js(wind),'wind-pin.json':js(pin),'wind-contract.json':js(contract),'skeleton-ada.json':js(sk['ada']),'skeleton-bo.json':js(sk['bo'])}
def hold_across(X):
    """tamper with a sheet: the drawing owed to the start of L-step is dropped and the one before it stays on"""
    D=X['drawings']['ada']; k=next(k for k,d in enumerate(D) if d['i']==260); D[k-1]['until']=D[k]['until']; del D[k]
    for R_ in X['rates'].values():
        for f in R_['frames']: f['show']['ada']=XS.shown(X,'ada',f['i'],f['shot'])
    return X
if sys.argv[1:2]==['--fixture']:
    out=Path(sys.argv[2]); out.mkdir(parents=True,exist_ok=True)
    for n,b in scene().items(): (out/n).write_bytes(b)
    sys.exit(0)
if sys.argv[1:2]==['--tamper']:                                      # --tamper SCENE_DIR OUT_DIR: a sheet of that scene with a drawing held across a contact
    src,out=Path(sys.argv[2]),Path(sys.argv[3]); (out/'xsheet.json').write_text(json.dumps(hold_across(XS.build(json.loads((src/'motion.json').read_text()),json.loads((src/'shots.json').read_text()),motion_sha=sha(src/'motion.json'))))); sys.exit(0)

ONLY=sys.argv[1] if len(sys.argv)>1 else ''; T=Path(tempfile.mkdtemp(prefix='f8-')); RES=[]
def case(name,ok,note=''):
    if ONLY and not name.startswith(ONLY): return
    RES.append(ok); print(f"{'ok  ' if ok else 'FAIL'} {name:26}{note}",flush=True)
fails=lambda F:sorted({x['rule'] for x in F if x['verdict']=='FAIL'}); clean=lambda F:bool(F) and all(x['verdict']=='PASS' for x in F)
def fault(name,rule,F,control,note=''): case(name,rule in fails(F) and rule not in fails(control),f"{note}: {next((x['observed'] for x in F if x['rule']==rule and x['verdict']=='FAIL'),'NOT CAUGHT')[:150]}")
def refused(name,fn,word,note=''):
    try: fn(); case(name,False,f'{note}: NOT REFUSED')
    except (Bad,RQ.Refused) as x: why=' | '.join(getattr(x,'reasons',[str(x)])); case(name,word in why,f'{note}: refused: {why[:170]}')
FILES=scene(); D0=T/'scene'; D0.mkdir()
for n_,b_ in FILES.items(): (D0/n_).write_bytes(b_)
rd=lambda n:json.loads(FILES[n]); M,C,SH,WIND=rd('motion.json'),rd('camera.json'),rd('shots.json'),dict(raw=FILES['wind.json'],pin=rd('wind-pin.json')['pin'],contract=rd('wind-contract.json')); SK={a:rd(f'skeleton-{a}.json') for a in('ada','bo')}
HS=dict(motion=sha(D0/'motion.json'),camera=sha(D0/'camera.json'),skeletons={a:sha(D0/f'skeleton-{a}.json') for a in SK})

# ================================================================ E1 exposure sheet
X=XS.build(M,SH,motion_sha=HS['motion']); (D0/'xsheet.json').write_text(json.dumps(X)); HS['xsheet']=sha(D0/'xsheet.json'); X0=XS.check(X,M,SH,HS['motion'])
case('XS-OK',clean(X0),f"valid sheet: {len(X0)} lines, all PASS; "+', '.join(f"{a} {c['drawings']} drawings, {c['per_second']} a second" for a,c in X['count'].items()))
DA=X['drawings']['ada']; gaps=lambda a,b:{y['i']-x['i'] for x,y in zip(DA,DA[1:]) if a<=x['i'] and y['i']<=b}; hold=lambda k:next((h for h in X['holds'] if h['drawing']==k),{})
case('XS-CADENCE',DA[0]['until']==130 and hold('ada@0').get('kind')=='still' and gaps(130,230)=={20} and gaps(240,360)=={10} and gaps(380,480)=={30} and all(h['reason'] for h in X['holds']),
     f"measured, not typed: still hold to 130 ({hold('ada@0').get('steps')} steps), arm on twos {gaps(130,230)}, run on ones {gaps(240,360)}, drift on threes {gaps(380,480)}; {len(X['holds'])} holds, each with a reason")
case('XS-ABSENT',X['drawings']['bo'][0]['i']==120 and any(o['actor']=='bo' and o['i']==[0,120] for o in X['off']) and all(f['show']['bo'] is None for f in X['rates']['24']['frames'] if f['i']<120),'bo is absent to sample 119: no drawing, declared off with the movement\'s reason')
ev=lambda r,e:X['rates'][r]['events'][e]; on='L-step:start:ada'; offg='R-step:start:ada'
case('XS-RATES',[X['rates'][r]['frames_n'] for r in('24','48','60')]==[48,96,120] and len({json.dumps(X['rates'][r]['frames'][-1]['i']<480) for r in X['rates']})==1 and ev('24',on)['t']==ev('48',on)['t']==ev('60',on)['t']==[13,12] and ev('60',on)['lag']==[0,1],
     f"48, 96 and 120 frames from one movement, end left out; the contact at sample 260 is shown at {ev('24',on)['t']} s at 24, 48 and 60 alike")
case('XS-OFF-GRID',ev('24',offg)['i']==ev('48',offg)['i']==330 and ev('60',offg)['i']==332 and all(Fraction(*ev(r,offg)['lag'])<Fraction(1,24)+Fraction(1,int(r)) for r in X['rates']),
     f"a contact at sample 325, between drawing steps: its drawing is of sample 330; shown at sample {ev('24',offg)['i']} (24, 48) and {ev('60',offg)['i']} (60), the lag stated exactly {ev('60',offg)['lag']} s")
case('XS-SAME-DRAWINGS',all({d for f in X['rates'][r]['frames'] for d in f['show'].values() if d}=={d['id'] for D in X['drawings'].values() for d in D} for r in X['rates']),'every rate shows the same drawings: the rate does not change the cadence')
def xs(name,rule,change,note,motion_sha=None):
    Y=copy.deepcopy(X); change(Y); fault(name,rule,XS.check(Y,M,SH,motion_sha or HS['motion']),X0,note)
xs('XS-HOLD-CONTACT','XS-03',hold_across,'a drawing held across the start of a contact')
def reuse(Y): next(f for f in Y['rates']['24']['frames'] if f['i']==300)['show']['ada']='ada@240'
xs('XS-REUSE','XS-05',reuse,'an old drawing put under a later pose')
xs('XS-FRACTION','XS-02',lambda Y:Y['rates']['24']['frames'][5].update(i=52.5),'a frame on half a sample')
def rate48(Y):
    for f in Y['rates']['48']['frames']: f['i']=f['n']*10
xs('XS-RATE-48','XS-02',rate48,'48 a second counted with the step of 24')
def rate60(Y):
    for f in Y['rates']['60']['frames']: f['i']=f['n']*5
xs('XS-RATE-60','XS-02',rate60,'60 a second counted with the step of 48')
xs('XS-ONE-MORE','XS-02',lambda Y:(Y['rates']['24']['frames'].append(dict(n=48,i=480,shot='S2',show=dict(Y['rates']['24']['frames'][-1]['show']))),Y['rates']['24'].update(frames_n=49)),'the end sample exported as a frame')
def long(Y):
    D=Y['drawings']['ada']; k=next(k for k,d in enumerate(D) if d['i']==280); D[k-1]['until']=D[k]['until']; del D[k]; Y['holds'].append(dict(actor='ada',drawing=D[k-1]['id'],i=[D[k-1]['i'],D[k-1]['until']],steps=2,kind='cadence',reason='typed in'))
xs('XS-LONG','XS-04',long,'a run put on twos with a typed reason')
xs('XS-UNDECLARED','XS-06',lambda Y:Y['holds'].pop(0),'a hold with no declaration')
xs('XS-COUNT','XS-07',lambda Y:Y['count']['ada'].update(drawings=99,per_second=49.5),'more drawings reported than there are')
xs('XS-STALE','XS-01',lambda Y:None,'a sheet made for another movement file',motion_sha='0'*64)
refused('XS-HZ',lambda:XS.build(dict(M,hz=100),SH),'clock','a 100 Hz movement cannot give whole samples at 24')
refused('XS-CUT',lambda:XS.build(M,dict(SH,shots=[dict(id='S1',i=[0,250]),dict(id='S2',i=[250,480])])),'clock','a cut at sample 250 is not a frame at 48 or 60')
refused('XS-GAP',lambda:XS.build(M,dict(SH,shots=[dict(id='S1',i=[0,240])])),'clock','shots that do not cover the movement')

xs('XS-MISSING-RATE','XS-01',lambda Y:Y['rates'].pop('60'),'one supported output rate omitted')
def delete_present(Y):
    D=Y['drawings']['ada'];D.pop(0)
    for R_ in Y['rates'].values():
        for f in R_['frames']:f['show']['ada']=XS.shown(Y,'ada',f['i'],f['shot'])
    Y['count']['ada']['drawings']=len(D);Y['count']['ada']['per_second']=round(len(D)/2,3)
xs('XS-MISSING-DRAWING','XS-05',delete_present,'delete drawing and every corresponding exposure, should not pass against self')
xs('XS-DUPLICATE-DRAWING','XS-05',lambda Y:Y['drawings']['ada'].append(copy.deepcopy(Y['drawings']['ada'][0])),'duplicate drawing identity')
xs('XS-FOREIGN-SHOW','XS-05',lambda Y:Y['rates']['24']['frames'][0]['show'].update(phantom=None),'foreign actor exposure')
xs('XS-ABSENCE-OMITTED','XS-05',lambda Y:Y['off'].clear(),'native absence reason silently omitted')
xs('XS-EVENT-OMITTED','XS-03',lambda Y:Y['events'].pop(),'contact event disappeared from timing ledger')
xs('XS-EVENT-TIME','XS-03',lambda Y:next(iter(Y['rates']['24']['events'].values())).update(i=999),'forged contact display tick')
xs('XS-NATIVE-METADATA','XS-05',lambda Y:Y['drawings']['ada'][0]['speed'].update(value=999),'false speed metadata')

# ================================================================ E2 layer plan
P=LP.build(M,C,X,SK,(W,H),hashes=HS); (D0/'layerplan.json').write_text(json.dumps(P)); L0=LP.check(P,M,C,X,SK,HS)
case('LP-OK',clean(L0),f"valid plan: {len(L0)} lines, all PASS; {len(P['layers'])} layers, {sum(len(v) for v in P['expected'].values())} frames")
row=lambda r,i,part,P_=None:next(p for f in (P_ or P)['expected'][r] if f['i']==i for p in f['parts'] if p['id']==part)
bs=row('24',200,'bo.Lshin'); bh=row('24',200,'bo.head')
case('LP-GEOMETRY',bs['state']=='occluded' and bs['occluded_by'][0]['id']=='face' and bh['state']=='visible' and [s['id'] for s in P['set']]==['face'] and all(p['actor']!='bo' for f in P['expected']['60'] if f['i']<120 for p in f['parts'])
     and row('24',0,'ada.Lforearm')['side']=='L' and row('24',0,'ada.torso')['side']=='C',f"from geometry: bo's shin is hidden by the post ({bs['occluded_by'][0]['share']:.0%}, named), his head is seen; the post is a set piece, the floor is not; bo is in no frame before he arrives")
a1,a2=row('24',180,'ada.Lforearm'),row('24',180,'ada.torso')
case('LP-ORDER',a1['order']>a2['order'] and a1['depth'][0]<a2['depth'][0],f"the arm swung forward is nearer than the torso: depth {a1['depth'][0]} m against {a2['depth'][0]} m, order {a1['order']} over {a2['order']}")
case('LP-HELD',row('24',130,'bo.torso')['drawn_i']==120 and row('60',132,'ada.torso')['drawn_i']==130,'a held drawing is placed where it was drawn: the sheet says for which sample')
far=copy.deepcopy(C)
for c_ in far['samples']['S2']: c_['matrix'][0][3]-=c_['matrix'][0][0]*6; c_['matrix'][2][3]+=0
Pf=LP.build(M,far,X,SK,(W,H)); case('LP-OUT',all(p['state']=='out' for p in next(f for f in Pf['expected']['24'] if f['i']==300)['parts']) and row('24',0,'ada.head',Pf)['state']=='visible','a camera moved six metres aside: everybody is out of the picture, by the camera alone')
import rendered as RD
try: G=RD.Plan(P,M,C); g=G.geometry('ada.Lforearm',G.camera(G.shot(180),180),M['samples'][G.drawn_for('ada',180)]['actors']['ada']['joints']); ok='p' in g
except Exception as x_: ok=False; g=x_
case('LP-GATE-READS-IT',ok,'gates/rendered.py reads the plan as a picture-plan-2 and places a part from it')
def lp(name,rule,change,note,hashes=None):
    Y=copy.deepcopy(P); change(Y); fault(name,rule,LP.check(Y,M,C,X,SK,hashes or HS),L0,note)
def part_of(Y,r,i,part): return next(p for f in Y['expected'][r] if f['i']==i for p in f['parts'] if p['id']==part)
lp('LP-DECLARED','LP-03',lambda Y:part_of(Y,'24',200,'bo.Lshin').update(state='visible',occluded_by=[]),'a hidden part typed in as visible')
lp('LP-SIDE','LP-03',lambda Y:part_of(Y,'48',200,'ada.Lforearm').update(side='R'),'a left arm declared a right arm')
def drop(Y): f=next(f for f in Y['expected']['60'] if f['i']==300); f['parts']=[p for p in f['parts'] if p['id']!='ada.Rfoot']
lp('LP-MISSING-PART','LP-02',drop,'a foot left out of one frame')
lp('LP-EXTRA-LAYER','LP-01',lambda Y:Y['layers'].append(dict(id='ada.cape',kind='part',actor='ada',part='cape',side='C')),'a layer nothing on record gives')
lp('LP-STALE-CAMERA','LP-01',lambda Y:None,'a plan made for another camera file',hashes=dict(HS,camera='0'*64))
refused('LP-NO-CAMERA',lambda:LP.build(M,dict(C,samples=dict(C['samples'],S2=C['samples']['S2'][:50])),X,SK,(W,H)),'camera','the camera is not given for a frame')
refused('LP-WRONG-SKELETON',lambda:LP.build(M,C,X,SK,(W,H),hashes=dict(HS,skeletons=dict(HS['skeletons'],bo='0'*64))),'skeleton','a skeleton file the movement does not name')

lp('LP-DUPLICATE-PART','LP-02',lambda Y:Y['expected']['24'][0]['parts'].append(copy.deepcopy(Y['expected']['24'][0]['parts'][0])),'duplicate part hidden by map conversion')
lp('LP-FALSE-DEPTH','LP-03',lambda Y:part_of(Y,'24',200,'bo.Lshin').update(depth=[0.1,0.2]),'false depth despite correct state')
lp('LP-FALSE-SHARE','LP-03',lambda Y:part_of(Y,'24',200,'bo.Lshin')['occluded_by'][0].update(share=.01),'false occluder share despite correct ID')
lp('LP-FALSE-SET','LP-01',lambda Y:Y['set'][0]['points'][0].__setitem__(0,123),'fake occluder geometry with retained ID')
lp('LP-EXTRA-EFFECT','LP-01',lambda Y:Y['effects'].append({'id':'unbound'}),'effect not derived from actual input')
lp('LP-MISSING-REQUIREMENTS','LP-01',lambda Y:Y['not_planned'].clear(),'unbuilt environment/material obligations silently omitted')
lp('LP-EXTRA-RATE','LP-02',lambda Y:Y['expected'].update({'25':[]}),'unexpected export rate')
dupcam=copy.deepcopy(C);dupcam['samples']['S1'].append(copy.deepcopy(dupcam['samples']['S1'][0]))
refused('LP-DUPLICATE-CAMERA',lambda:LP.build(M,dupcam,X,SK,(W,H)),'duplicate camera','duplicate native camera sample')

# ================================================================ E4 sound plan
S=SP.build(M,SH,WIND,SK,HS['motion']); (D0/'soundplan.json').write_text(json.dumps(S)); S0=SP.check(S,M,SH,WIND,SK,HS['motion'])
cue=lambda k,S_=None:next((c for c in (S_ or S)['cues'] if c['id']==k),None); un={u['event']:u['reason'] for u in S['unheard']}
case('SP-OK',clean(S0),f"valid plan: {len(S0)} lines, all PASS; {len(S['cues'])} cues, {len(S['unheard'])} unheard with reasons, {len(S['slots'])} slots")
case('SP-CAUSES',cue('footstep:L-step')['i']==260 and cue('footstep:L-step')['material']=='stone' and cue('footstep:R-step')['i']==325 and cue('impact:land')['i']==300 and cue('impact:land')['speed']>2 and cue('grip:hold')['i']==400
     and cue('wind:wind-run:gust')['bed_i']==[240,480] and {x['actor'] for x in S['cloth_review']}=={'ada','bo'} and not any(x['kind']=='cloth' for x in S['cues']) and cue('breath:ada:360')['cause']['span']==[240,360] and set(un)=={'stand','lean','look'} and 'm/s' in un['lean'],
     f"footsteps on stone at 260 and 325, impact at 300 ({cue('impact:land')['speed']} m/s), grip at 400, canonical wind over the gust; cloth held for material evidence, a breath where the run ends; unheard: {un['lean'][:44]}")
case('SP-NOTHING-FETCHED',all(c['source']['status']=='to be supplied' for c in S['cues']+S['slots']) and not any(D0.glob('*.wav')) and S['slots'][1]['speaker']=='bo' and S['slots'][0]['i']==[0,200],'every source is a record of what is to be supplied; narration and dialogue slots are the plan\'s')
case('SP-RATES',all(cue('footstep:L-step')['t_exact']==ev(r,on)['t'] for r in X['rates']) and cue('footstep:R-step')['t_exact']==[65,48],'a cue sits on its native sample: the same time at 24, 48 and 60, and the step at 260 is heard on the frame it is drawn')
import soundtrack as SN
case('SP-GATE-READS-IT',not [f for f in SN.plan_faults(S,M) if f['verdict']=='FAIL'],'gates/soundtrack.py reads the plan as a sound-plan-2: every noisy event has its cue')
def sp(name,rule,change,note,motion_sha=None):
    Y=copy.deepcopy(S); change(Y); F=SP.check(Y,M,SH,WIND,SK,motion_sha or HS['motion']); fault(name,rule,F,S0,note); return F
def late(Y): c=cue('footstep:L-step',Y); c.update(i=290,t=290/HZ,t_exact=[29,24]); c['cause']['i']=290
F_=sp('SP-LATE','SP-02',late,'a footstep three frames late'); case('SP-LATE-SAYS-SO',any('3.00 frames at 24, late' in x['observed'] for x in F_),'the finding names the cue, both samples and the three frames')
sp('SP-NO-CAUSE','SP-02',lambda Y:Y['cues'].append(dict(cue('grip:hold',Y),id='thud',event='nothing',cause=dict(type='contact',id='nothing',i=400,phase='acquire'))),'a cue with no cause on record')
sp('SP-NO-CUE','SP-03',lambda Y:Y['cues'].remove(cue('footstep:R-step',Y)),'a foot contact with no cue and no reason')
sp('SP-SILENCED','SP-03',lambda Y:(Y['cues'].remove(cue('grip:hold',Y)),Y['unheard'].append(dict(event='hold',reason='typed in'))),'a grip typed in as unheard')
sp('SP-FETCHED','SP-04',lambda Y:cue('impact:land',Y).update(source=dict(status='file',kind='impact',seconds_min=.2,path='thud.wav')),'a source that is a file, not a record of what to supply')
sp('SP-SLOT','SP-05',lambda Y:Y['slots'][0].update(i=[0,300]),'a narration slot longer than the plan\'s')
sp('SP-STALE','SP-01',lambda Y:None,'a sound plan made for another movement file',motion_sha='0'*64)

sp('SP-DUPLICATE-CAUSE','SP-02',lambda Y:Y['cues'].append(dict(cue('footstep:L-step',Y),id='duplicate-contact')),'same physical event under a new cue ID')
sp('SP-WRONG-KIND','SP-02',lambda Y:cue('grip:hold',Y).update(kind='impact'),'grip mislabeled as impact at valid tick')
sp('SP-WIND-BED-LOST','SP-02',lambda Y: [Y_ .pop('bed_i') for Y_ in Y['cues'] if Y_['kind']=='wind'],'positive wind bed metadata missing')
sp('SP-WIND-STALE','SP-01',lambda Y:Y['wind_binding'].update(field_sha256='0'*64),'exact canonical wind binding changed')
sp('SP-CLOTH-OMITTED','SP-03',lambda Y:Y['cloth_review'].pop(),'missing cloth material/track review disposition')
raw_wind=rd('wind.json')
case('SP-RAW-WIND-HOLD',any(x['verdict']=='NEEDS REVIEW' for x in SP.check(S,M,SH,raw_wind,SK,HS['motion'])),'bare wind-1 never claims complete field')
badwind=dict(WIND,raw=WIND['raw']+b' ')
case('SP-BAD-WIND-PIN','SP-01' in fails(SP.check(S,M,SH,badwind,SK,HS['motion'])),'changed raw wind bytes under stale trusted pin')
def new_wind(w,events=[],gusts=[],ramps=[]):
    raw=json.dumps(w).encode(); c=copy.deepcopy(WIND['contract']); c.update(events=events,gusts=gusts,ramps=ramps); c['source']['sha256']=hashlib.sha256(raw).hexdigest()
    return dict(raw=raw,contract=c,pin=dict(source=c['source'],contract_sha256=SP.WA.digest(c)))
calm=new_wind(dict(format='wind-1',spans=[dict(id='calm',i=[0,LAST],speed=0.,direction=[1,0,0])]))
Z=SP.build(M,SH,calm,SK,HS['motion'])
case('SP-EXPLICIT-CALM',not any(x['kind']=='wind' for x in Z['cues']) and not Z['cloth_review'] and clean(SP.check(Z,M,SH,calm,SK,HS['motion'])),'complete explicit zero field; no fake calm cue')
sparse=new_wind(dict(format='wind-1',spans=[dict(id='gust',i=[240,LAST],speed=6.,direction=[1,0,0])]))
case('SP-SPARSE-WIND-REFUSED','SP-01' in fails(SP.check(S,M,SH,sparse,SK,HS['motion'])),'sparse gust is not explicit calm')
case('SP-NO-WIND-HOLD',any(x['verdict']=='NEEDS REVIEW' for x in SP.check(SP.build(M,SH,None,SK,HS['motion']),M,SH,None,SK,HS['motion'])),'missing native field is unknown, not calm')

# ================================================================ E5 render request, on a real manifest with throwaway keys
import keys as KEYS, signer as SG, policy as PL, gateset as GS
from manifest import Manifest
KEYSDIR,PEOPLE=KEYS.make(T/'people',{'test-owner':'owner','test-reviewer':'reviewer'}); SG.TRUST=KEYSDIR; OWNER=PEOPLE['test-owner']
standin=lambda c:[PL.rec('TEST-01','PASS','a stand-in for a gate another department owns: the file is there')]
# the lines the lead adds to policy.py and gateset.py, made here in memory
PL.POLICY['human']['render']='owner'
PL.POLICY['gates'].update(motion={'moved':'test-1'},camera={'camera':'test-1'},skeleton={'skeleton':'test-1'},xsheet={'xsheet':XS.RULES},pictureplan={'layerplan':LP.RULES},soundplan={'soundplan':SP.RULES},
                          renderrequest={'request':RQ.RULES,'render':'owner-render-1'},renderresult={'backend':BK.RULES},design={'sheetdata':'test-1','design':'owner-design-1'})
GS.ROUTES.update(motion={'moved':(standin,[])},camera={'camera':(standin,[])},skeleton={'skeleton':(standin,[])},design={'sheetdata':(standin,[])},
                 xsheet={'xsheet':(XS.gate,['finish/xsheet.py','grey3d/motion3_clock.py'])},pictureplan={'layerplan':(LP.gate,['finish/layerplan.py','finish/xsheet.py'])},soundplan={'soundplan':(SP.gate,['finish/soundplan.py','finish/xsheet.py','world/wind_adapter.py'])},
                 renderrequest={'request':(RQ.gate,['render/request.py'])},renderresult={'backend':(BK.gate,['render/backends.py','render/request.py'])})
POL=PL.POLICY; ROLES=dict(movement='motion',xsheet='xsheet',layerplan='layerplan',camera='camera',designs=['design:ada'])
def project(tag,sign=True,kinds={},draft=(),skip=(),alter=None):
    """a project folder with the scene on record, every gate run through studio/gateset.py, and the design signed by the test owner (or not)"""
    h=T/tag; h.mkdir()
    for n,b in FILES.items(): (h/n).write_bytes(b)
    if alter: alter(h)
    for n in('xsheet.json','layerplan.json','soundplan.json'): (h/n).write_bytes((D0/n).read_bytes())
    (h/'design-ada.json').write_text(json.dumps(dict(made_up='a design pack that stands for an approved one in this test'))); m=Manifest(h/'manifest.json',project=tag)
    def reg(i,kind,path,parents=()): m.register(i,kinds.get(i,kind),path,parents=parents,draft=i in draft); GS.run_gates(m,i,POL,GS.Ctx(R,{},m.file(i),None,m,i))
    for a in SK: reg(f'skeleton-{a}','skeleton',f'skeleton-{a}.json')
    reg('shots','data','shots.json'); reg('wind','data','wind.json'); reg('wind-pin','data','wind-pin.json'); reg('wind-contract','data','wind-contract.json'); reg('motion','motion','motion.json',['skeleton-ada','skeleton-bo']); reg('camera','camera','camera.json')
    reg('xsheet','xsheet','xsheet.json',['motion','shots']); reg('layerplan','pictureplan','layerplan.json',['motion','camera','xsheet','skeleton-ada','skeleton-bo']); reg('soundplan','soundplan','soundplan.json',['motion','shots','wind','wind-pin','wind-contract','skeleton-ada','skeleton-bo']); reg('design:ada','design','design-ada.json')
    if sign and 'design' not in skip: m.record('design:ada','design','PASS',[PL.rec('DESIGN','PASS','test owner: this made-up pack stands for an approved design')],rule_version='owner-design-1',by=OWNER)
    return m
m=project('ok'); V={i:m.verdict(i,g)['verdict'] for i,g in(('xsheet','xsheet'),('layerplan','layerplan'),('soundplan','soundplan'))}
case('GATES-ON-RECORD',set(V.values())=={'PASS'} and not m.problems(['xsheet','layerplan','soundplan'],POL),f'through studio/gateset.py on a real manifest, against the inputs on record: {V}')
Q=RQ.build(m,POL,ROLES)
case('RQ-OK',all(set(d)=={'id','kind','version','fingerprint','sha256'} for d in [Q['inputs'][r] for r in RQ.ROLES]+Q['inputs']['designs']) and Q['may']==['draw'] and Q['may_not']==['movement','timing','camera'] and RQ.verify(m,POL,Q)==[] and [Q['rates'][r]['frames_n'] for r in('24','48','60')]==[48,96,120],
     f"request {Q['id']}: 5 inputs named by id, kind, version, fingerprint and sha256; {len(Q['layers'])} layers; may draw, may not touch movement, timing or camera")
refused('RQ-UNAPPROVED-DESIGN',lambda:RQ.build(project('unsigned',sign=False),POL,ROLES),'design: NO VERDICT design:ada [design]','a design the owner has not signed')
def typed():
    m_=project('typed',sign=False); m_.record('design:ada','design','PASS',[PL.rec('DESIGN','PASS','a name typed in')],rule_version='owner-design-1'); return RQ.build(m_,POL,ROLES)
refused('RQ-TYPED-APPROVAL',typed,'UNSIGNED design:ada','a design approved by a typed name, with no signature')
def reviewer():
    m_=project('reviewer',sign=False); m_.record('design:ada','design','PASS',[PL.rec('DESIGN','PASS','a reviewer')],rule_version='owner-design-1',by=PEOPLE['test-reviewer']); return RQ.build(m_,POL,ROLES)
refused('RQ-NOT-THE-OWNER',reviewer,'BAD SIGNATURE design:ada','a design signed by somebody who is not the owner')
def stale():
    m_=project('stale'); f=m_.file('motion'); d=json.loads(f.read_text()); d['samples'][300]['actors']['ada']['joints']['Lwrist'][1]+=.2; f.write_text(json.dumps(d)); m_.register('motion','motion','motion.json',parents=['skeleton-ada','skeleton-bo']); GS.run_gates(m_,'motion',POL,GS.Ctx(R,{},f,None,m_,'motion')); return RQ.build(m_,POL,ROLES)
refused('RQ-STALE-MOVEMENT',stale,'xsheet: STALE INPUT xsheet','the movement was changed after the sheet and the plan were made')
def changed():
    m_=project('changed'); f=m_.file('motion'); f.write_bytes(f.read_bytes()+b' '); return RQ.build(m_,POL,ROLES)
refused('RQ-CHANGED-FILE',changed,'movement: CHANGED motion','the movement file is not the registered bytes')
refused('RQ-DRAFT',lambda:RQ.build(project('draft',draft=('xsheet',)),POL,ROLES),'xsheet: DRAFT xsheet','a draft exposure sheet')
refused('RQ-RAW',lambda:RQ.build(project('raw',kinds=dict(motion='data')),POL,ROLES),"no gate checks",'a movement registered as plain data: nothing has checked it')
refused('RQ-MISSING',lambda:RQ.build(m,POL,dict(ROLES,camera=None)),'camera: no file was named','no camera')
refused('RQ-NOT-ON-RECORD',lambda:RQ.build(m,POL,dict(ROLES,camera='camera-2')),'camera-2 is not in the manifest','a camera that is not on record')
def failed():
    m_=project('failed'); (m_.root/'xsheet.json').write_text(json.dumps(hold_across(copy.deepcopy(X)))); m_.register('xsheet','xsheet','xsheet.json',parents=['motion','shots']); GS.run_gates(m_,'xsheet',POL,GS.Ctx(R,{},m_.file('xsheet'),None,m_,'xsheet')); return RQ.build(m_,POL,ROLES)
refused('RQ-FAILED',failed,'FAIL xsheet [xsheet]','an exposure sheet that fails its gate')
def other():
    def alter(h): d=json.loads((h/'camera.json').read_text()); d['samples']['S1'][0]['matrix'][0][3]+=1; (h/'camera.json').write_text(json.dumps(d))
    return RQ.build(project('other',alter=alter),POL,ROLES)
refused('RQ-OTHER-CAMERA',other,'layerplan','a layer plan made for another camera than the one named')
case('RQ-EDITED',any('frames' in r or 'rates' in r for r in RQ.verify(m,POL,dict(Q,rates=dict(Q['rates'],**{'24':dict(Q['rates']['24'],frames_n=49)})))) and RQ.verify(m,POL,dict(Q,may=['draw','movement']))!=[],'a request edited by hand no longer stands')

# ================================================================ E5 backends: flat, and what comes back
FQ=RQ.files(m,Q); res=BK.flat(Q,FQ,T/'flat'); B0=BK.check(Q,FQ,res,T/'flat')
case('RB-OK',clean(B0) and len(list((T/'flat'/'60').glob('*.png')))==120,f"the flat backend drew {sum(len(v['frames']) for v in res['rates'].values())} grey frames; {len(B0)} lines, all PASS")
def rb(name,rule,res_,base,note): fault(name,rule,BK.check(Q,FQ,res_,base),B0,note)
def again(change): Y=copy.deepcopy(res); change(Y); return Y
rb('RB-ONE-MORE','RB-02',again(lambda Y:Y['rates']['24']['frames'].append(dict(Y['rates']['24']['frames'][-1],n=48,i=480))),T/'flat','a backend that returns one frame too many')
def retime(Y):
    for f in Y['rates']['48']['frames'][10:]: f['i']+=5
rb('RB-RETIMED','RB-02',again(retime),T/'flat','a backend that shifts the timing by a frame')
moved=copy.deepcopy(FQ)
for s_ in moved['movement']['samples'][250:350]: s_['actors']['ada']['joints']['Lwrist'][1]+=.25
rb('RB-MOVED-LIMB','RB-05',BK.flat(Q,moved,T/'moved'),T/'moved','a backend that draws a forearm 25 cm from where the movement has it')
pan=copy.deepcopy(FQ)
for c_ in pan['camera']['samples']['S2']: c_['matrix'][0][3]+=c_['matrix'][0][0]*.3
rb('RB-MOVED-CAMERA','RB-05',BK.flat(Q,pan,T/'pan'),T/'pan','a backend that moves the camera 30 cm')
rb('RB-SIZE','RB-03',BK.flat(dict(Q,size=[80,60]),FQ,T/'small'),T/'small','pictures of another size')
rb('RB-LAYER-LOST','RB-04',again(lambda Y:Y['rates']['60']['frames'][7]['layers'].pop(3)),T/'flat','a layer of the plan that did not come back')
rb('RB-PART-ADDED','RB-05',again(lambda Y:Y['rates']['24']['frames'][3]['landmarks'].update({'ada.tail':{'pelvis':[10,10]}})),T/'flat','a part drawn that the request does not have')
rb('RB-OTHER-REQUEST','RB-01',again(lambda Y:Y['request'].update(id='0'*24)),T/'flat','a result made for another request')

# ================================================================ E5 the Bloodshot adapter, with a stub program only
STUB=T/'stub-renderer'; MARK=T/'stub-was-run'
STUB.write_text(f"#!{sys.executable}\n# a stand-in for the external tool, written by the test: it draws the job with the built-in flat backend\nimport sys,os,json\nfrom pathlib import Path\nsys.path[:0]=[{str(R/'render')!r}]\nopen({str(MARK)!r},'a').write('run\\n')\nimport backends as BK\nj=json.load(open(os.environ['STUDIO_RENDER_JOB'])); out=Path(j['output']['folder'])\nF={{r:json.load(open(j['inputs'][r]['path'])) for r in ('movement','xsheet','layerplan','camera')}}\nBK.flat(j['request'],F,out); Path(sys.argv[3]).write_bytes(b'stub')\n"); STUB.chmod(STUB.stat().st_mode|stat.S_IXUSR)
def with_request(tag,approve=True,permit=True):
    m_=project(tag); (m_.root/'request.json').write_text(json.dumps(RQ.build(m_,POL,ROLES))); m_.register('request','renderrequest','request.json',parents=['motion','xsheet','layerplan','camera','design:ada']); G=GS.run_gates(m_,'request',POL,GS.Ctx(R,{},m_.file('request'),None,m_,'request'))
    if approve: m_.record('request','render','PASS',[PL.rec('RENDER','PASS','test owner: this render is approved')],rule_version='owner-render-1',by=OWNER)
    if permit: m_.source('a made-up scene',True,by=OWNER,note='test permission')
    return m_,G
m1,G1=with_request('bs-unapproved',approve=False)
refused('BS-UNAPPROVED',lambda:BK.bloodshot(m1,POL,'request',T/'bs1',STUB),'NO VERDICT request [render]','a request the owner has not approved'); case('BS-UNAPPROVED-RAN-NOTHING',G1.get('request')=='PASS' and not MARK.exists() and not (T/'bs1').exists(),'the request gate passed, the owner had not signed: the tool was not started and no job was written')
m2,_=with_request('bs-no-permission',permit=False)
refused('BS-NO-PERMISSION',lambda:BK.bloodshot(m2,POL,'request',T/'bs2',STUB),'no release-level permission','an approved request with no release-level permission on record'); case('BS-NO-PERMISSION-RAN-NOTHING',not MARK.exists(),'the tool was not started')
m3,_=with_request('bs-stale'); f3=m3.file('camera'); f3.write_bytes(f3.read_bytes()+b' ')
refused('BS-STALE-INPUT',lambda:BK.bloodshot(m3,POL,'request',T/'bs3',STUB),'CHANGED camera','an approved request whose camera changed afterwards'); case('BS-STALE-RAN-NOTHING',not MARK.exists(),'the tool was not started')
m4,_=with_request('bs-ok')
refused('BS-NO-TOOL',lambda:BK.bloodshot(m4,POL,'request',T/'bs4',T/'no-such-tool'),'not a program','no tool named: nothing here knows where one is installed')
try: res4,F4=BK.bloodshot(m4,POL,'request',T/'bs4',STUB); job=json.loads((T/'bs4'/'job.json').read_text()); ok=clean(F4) and MARK.read_text().count('run')==3 and [c['argv'][1] for c in job['commands']]==['render']*3 and job['may_not']==['movement','timing','camera']; note=f"approved, permitted, current: the stub ran {MARK.read_text().count('run')} times (24, 48, 60) and what it returned passes {len(F4)} lines"
except Exception as x_: ok=False; note=f'{type(x_).__name__}: {x_}'[:200]
case('BS-STUB',ok,note)
(m4.root/'result').mkdir(); import shutil; shutil.copytree(T/'bs4',m4.root/'result',dirs_exist_ok=True); m4.register('result','renderresult','result/result.json',parents=['request']); G4=GS.run_gates(m4,'result',POL,GS.Ctx(R,{},m4.file('result'),None,m4,'result'))
case('BS-RESULT-ON-RECORD',G4.get('backend')=='PASS','the result, registered as made from the request, passes its gate through studio/gateset.py')

# ================================================================ through the shipped runner
# The preceding request controls deliberately use disposable keys and a test-only
# policy in this process. The real runner starts in a fresh process with its own
# production policy and explicit diagnostics; synthetic scene never earns release.
def runner(tag,tamper=False):
    h=T/tag; h.mkdir(); fx=['{py}','regress/f8_finish.py','--fixture','{stage}']; o=lambda i,k,p:dict(id=i,kind=k,path=p)
    made=[o(i,'data',p) for i,p in [('motion','motion.json'),('shots','shots.json'),('camera','camera.json'),('wind','wind.json'),('wind-pin','wind-pin.json'),('wind-contract','wind-contract.json'),('skeleton-ada','skeleton-ada.json'),('skeleton-bo','skeleton-bo.json')]]
    dependency='grey3d/run_table.json'
    deps=dict(id='fixture-deps',kind='data',files=[dependency],assets={dependency:dict(sha256=hashlib.sha256((R/dependency).read_bytes()).hexdigest(),is_='synthetic helper lookup')})
    deps['assets'][dependency]['is']=deps['assets'][dependency].pop('is_')
    sheet=[deps,dict(id='scene',needs=['fixture-deps'],run=fx,makes=made,diagnostic=True),dict(id='exposure',needs=['scene'],run=['{py}','regress/f8_finish.py','--tamper','{out}','{stage}'] if tamper else ['{py}','finish/xsheet.py','build','{out}/motion.json','{out}/shots.json','{stage}/xsheet.json'],makes=[o('xsheet','xsheet','xsheet.json')],diagnostic=True)]
    P_=dict(name=tag,about='made-up diagnostic scene through the actual finishing departments',source=dict(origin='synthetic F8 test only'),stages=sheet+[
        dict(id='layout',needs=['scene','exposure'],run=['{py}','finish/layerplan.py','build','{out}/motion.json','{out}/camera.json','{out}/xsheet.json','{stage}/layerplan.json',str(W),str(H),'{out}/skeleton-ada.json','{out}/skeleton-bo.json'],makes=[o('layerplan','picture-plan','layerplan.json')],diagnostic=not tamper),
        dict(id='sound',needs=['scene'],run=['{py}','finish/soundplan.py','build','{out}/motion.json','{out}/shots.json','{stage}/soundplan.json','{out}/wind.json','{out}/wind-pin.json','{out}/wind-contract.json','{out}/skeleton-ada.json','{out}/skeleton-bo.json'],makes=[o('soundplan','sound-plan','soundplan.json')],diagnostic=True),
        dict(id='consume',needs=['layout','sound'],run=['{py}','-c','import pathlib,sys; pathlib.Path(sys.argv[1]).write_text("fixture must not be consumed")','{stage}/never.txt'],makes=[o('consume','data','never.txt')])])
    (h/'p.json').write_text(json.dumps(P_)); proc=subprocess.run([sys.executable,str(R/'studio/run.py'),str(h/'p.json'),'--out',str(h/'out')],capture_output=True,text=True); (h/'runner.log').write_text(proc.stdout+proc.stderr)
    report=h/'out'/'gate-report.json'; rep=json.loads(report.read_text()) if report.is_file() else {'stages':[],'release':{'blocked':True,'problems':[]},'error':proc.stderr[-1000:]}
    return {r['stage']:r for r in rep['stages']},rep
if not ONLY or ONLY.startswith('RUN'):
    st,rep=runner('run-ok'); g=lambda s,i,k:st.get(s,{}).get('gates',{}).get(i,{}).get(k)
    case('RUN-OK',all(st.get(s,{}).get('state')=='RAN' and st[s]['draft'] for s in ('scene','exposure','layout','sound')) and g('exposure','xsheet','xsheet')==g('layout','layerplan','layerplan')==g('sound','soundplan','soundplan')=='PASS' and st.get('consume',{}).get('state')=='BLOCKED' and rep['release']['blocked'],
         'actual runner: synthetic inputs remain DRAFT; no production consumer/release: '+', '.join(f"{s} {st[s]['state']}" for s in st))
    st,rep=runner('run-fault',tamper=True)
    case('RUN-FAULT-BLOCKS',g('exposure','xsheet','xsheet')=='FAIL' and any(q['gate']=='xsheet' and 'held across' in q['detail'] for q in rep['release']['problems']) and st.get('layout',{}).get('state')=='BLOCKED' and any('FAIL xsheet' in w for w in st['layout']['why']) and rep['release']['blocked'],f"actual runner: contact-hold fault blocks non-diagnostic layout ({'; '.join(st.get('layout',{}).get('why',[]))[:80]})")

# ================================================================ every rule has its control and its fault here
NAMES=open(__file__).read(); REG=[r for mod in(XS,LP,SP,RQ,BK) for r in mod.REGISTRY]
lost=[f"{r['id']}:{n}" for r in REG for n in r['controls']+r['faults'] if f"'{n.partition(':')[2]}'" not in NAMES or not n.startswith('f8:')] if not ONLY else []
case('REGISTRY',not lost and all(r['controls'] and r['faults'] for r in REG),f"{len(REG)} rules registered, each naming a control and a fault that are cases of this suite"+(f'; not found: {lost}' if lost else ''))
shutil.rmtree(T,ignore_errors=True)
print(f"\n{sum(RES)} of {len(RES)} cases passed"); sys.exit(0 if RES and all(RES) else 1)
