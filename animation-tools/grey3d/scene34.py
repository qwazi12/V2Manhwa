"""Chapter 34 sample v2, corrected against the full chapter pages (see QC-ch34.md). Distances are our own; order, facing and action are the chapter's.
Danger is always screen right. The group faces LEFT, away from it, until the strike. Left to right: dark bun, brown, spiky, hero, ponytail, topknot (panel 005_001)."""
import sys; sys.path.insert(0,'../world')
from figure import *
T0,T1,FPS=10.2,39.7,24
def hop(a,b,peak,n=24): return [[a-.001,0]]+[[a+(b-a)*i/n,peak*4*(i/n)*(1-i/n)] for i in range(n+1)]+[[b+.001,0]]
# ---- thrown by the blast (shot L). They face left, the blow comes from behind: the chest is punched forward and the head and arms are left behind (hit); the body
# turns over forward in the air and the arms come round to break the fall, one ahead of the other (thrown); hands and face reach for the ground (reach); the hands
# land first and the elbows give as the chest comes down (crash); then the body slides on its front until friction stops it (slide) and settles (on side).
# No tumbling, no flips: the chapter shows them thrown forward and down, nothing more.
P.update(hit=dict(hu=.27,hf=-.10,lean=44,hp=-30,tw=0,LH=(.02,-.10,-.24),RH=(-.06,-.06,.24),LF=(-.20,.05,-.09),RF=(-.32,.02,.10)),
 thrown=dict(hu=.36,hf=-.08,lean=60,hp=-12,tw=12,LH=(.22,-.04,-.14),RH=(.12,.06,.20),LF=(-.36,.14,-.10),RF=(-.28,.07,.12)),
 reach=dict(hu=.30,hf=-.06,lean=76,hp=-28,tw=6,LH=(.26,-.12,-.07),RH=(.21,-.17,.09),LF=(-.42,.11,-.10),RF=(-.36,.05,.10)),
 touch=dict(hu=.23,hf=-.06,lean=79,hp=-30,tw=0,LH=(.36,.02,-.17,1),RH=(.31,.02,.18,1),LF=(-.42,.08,-.09),RF=(-.36,.03,.10)),      # the hands are down and the pelvis is still up: the arms take the landing first
 crash=dict(hu=.14,hf=-.08,lean=72,hp=-32,tw=0,LH=(.36,.02,-.17,1),RH=(.29,.02,.18,1),LF=(-.44,0,-.09),RF=(-.36,0,.10)))
P.update(struck=dict(hu=.37,hf=.03,lean=20,hp=-26,tw=-8,LH=(.20,-.10,.06),RH=(-.04,-.02,.27),LF=(-.08,.07,-.09),RF=(-.22,.04,.11)),
 wrap=dict(hu=.40,hf=0,lean=50,hp=22,tw=10,LH=(.22,-.10,.06),RH=(.24,-.10,-.06),LF=(.10,.13,-.08),RF=(.00,.09,.10)),
 brace=dict(hu=.30,hf=-.03,lean=66,hp=6,tw=18,LH=(.22,-.12,.04),RH=(.24,-.16,.10),LF=(-.14,.10,-.09),RF=(-.26,.05,.10)),
 downed=dict(hu=.13,hf=-.06,lean=74,hp=-16,tw=8,LH=(.36,.02,-.12,1),RH=(.30,.02,.17,1),LF=(-.42,0,-.08),RF=(-.32,0,.09)),
 jolt=dict(hu=.31,hf=0,lean=44,hp=36,LH=(.10,.03,.04),RH=(.10,.01,-.04),LF=(.06,.06,-.07),RF=(-.08,.03,.08)),
 tuck=dict(hu=.36,hf=0,lean=58,hp=38,LH=(.12,.06,.03),RH=(.12,.04,-.03),LF=(.12,.13,-.07),RF=(.04,.09,.08)),
 untuck=dict(hu=.28,hf=-.03,lean=72,hp=4,LH=(.22,-.13,-.08),RH=(.19,-.17,.09),LF=(-.22,.10,-.08),RF=(-.30,.05,.09)))
def mirror(p): fz=lambda q:(q[0],q[1],-q[2],*q[3:]); return dict(p,LH=fz(p['RH']),RH=fz(p['LH']),LF=fz(p['RF']),RF=fz(p['LF']),tw=-p.get('tw',0))
def flight(seed,t=23.05):
    """the five keys of one body's flight and landing; odd seeds lead with the other arm, and each seed is a little early or late and leans a little more or less"""
    o=.02*((seed%3)-1); K=((.17+o,'hit',dict(lean=40+4*(seed%3)),.15),(.44+o,'thrown',dict(lean=56+5*(seed%3)),.26),(.72+o,'reach',{},.27),(.87,'touch',{},.13),(1.05,'crash',{},.18),(1.30,'slide',{},.25))
    return [[t+dt,nm,(mirror(dict(P[nm],**ov)) if seed%2 else ov),bl] for dt,nm,ov,bl in K]
def runner(id,h,dx,z,seed,late,dig,rest,down,style,hair=0):
    a=13.1+late; x=-17.4+dx-5.3*late; H=x-1.25                                   # last stride, then the pull stops them and takes ground back
    path=[[10.2,-2+dx,z],[a,x,z],[a+.32,x-1.15,z,9.5],[a+.55,H,z,9.5],[a+.95,H+.28,z],[15.2,H+.42,z],[22.8,H+1.05,z],[22.93,H+1.05,z],[23.05,H+1.0,z,'sharp'],*throw(23.05,(H+1.0,z),23.9,rest)]      # the blast is a blow: the velocity changes at once there. They fly at one speed, land at 23.9 and friction stops them
    poses=[[10,'run'],[a+.34,'yanked',{},.24],[a+.92,dig,{},.42],*flight(seed),[24.75,'on side',{},.45],*([[26.75+.4*(seed%4),'elbows',{},.5],[27.45+.4*(seed%4),down,{},.6]] if down=='kneel' else [[27.2+.4*(seed%4),down,{},.9]])]      # getting up in stages with the feet staying behind: first onto the hands and elbows (support), then the weight goes back onto the knees. No leg is swung round or through the body
    return Figure(id,h,path,[[0,180]],poses,[dict(name='run',t0=10.2,cycle=1.9+.05*(seed%3),stance=.22,phase=style['phase'],lift=.25+.02*(seed%4),lean=17,hu=.475)],hop(a+.08,a+.42,.1)+hop(23.05,23.9,.55+.15*(seed%3)),dict(style,seed=seed),hair)
F={'hero':runner('hero',1.80,0,2.2,0,0,'dig',(-24.4,2.0),'knee',dict(arm=.2,phase=.0,lean=2),.16),
'ponytail':runner('ponytail',1.74,1.45,1.75,1,.05,'dig low',(-25.5,1.6),'elbows',dict(arm=.23,phase=.37,lean=-2),.5),
'topknot':runner('topknot',1.70,2.9,2.7,3,-.05,'dig',(-23.4,4.6),'kneel',dict(arm=.21,phase=.15,lean=0),.12),
'spiky':runner('spiky',1.76,-1.5,1.7,2,.03,'dig low',(-27.1,2.6),'elbows',dict(arm=.17,phase=.68,lean=4),.12),
'fourth':runner('fourth',1.72,-2.9,2.6,4,-.02,'dig',(-28.4,3.7),'kneel',dict(arm=.19,phase=.82,lean=3),.12),
'fifth':runner('fifth',1.75,-4.3,2.0,5,.06,'dig low',(-29.8,1.9),'elbows',dict(arm=.24,phase=.53,lean=-1),.12)}
def together(p0,rest0,p1,rest1,t0=23.05,t1=23.9,a=6.5):
    """the friction that lets a second body, thrown from p1 to rest1, fly at the speed of the first (p0 to rest0, friction a): for throw(...,a)"""
    D0=math.hypot(rest0[0]-p0[0],rest0[1]-p0[1]); T=t1-t0; v=a*(-T+math.sqrt(T*T+2*D0/a)); D1=math.hypot(rest1[0]-p1[0],rest1[1]-p1[1]); return v*v/(2*(D1-v*T))
def collar(down,out,side=0):
    """a point on someone's back below the neck: `down` metres along the spine, `out` metres off the middle line of the trunk, square to the spine (not level with the ground: a leaning back is still a back), `side` to their right"""
    def at(J): u=J['spine']; f=J['chestf']-u*(J['chestf']@u); f=f/np.linalg.norm(f); return J['neck']-u*down-f*out+np.cross(u,f)*side
    return at
h,p=F['hero'],F['ponytail']; X=-18.65                                                   # where the hero digs in
h.path=h.path[:4]+[[14.05,X+.28,2.2],[14.55,X+.40,2.05],[15.2,X+.46,2.0],[20.9,X+.85,2.1],[22.8,X+1.0,2.1],[23.05,X+.9,2.0,'sharp'],*throw(23.05,(X+.9,2.0),23.9,(-24.6,2.0)),[35.60,-24.6,2.0],[35.85,-24.3,2.05],[36.15,-23.3,2.2],[36.5,-22.1,2.42],[36.7,-21.68,2.44],[36.86,-21.44,2.46],[37.02,-21.37,2.46],[37.14,-21.36,2.46]]
h.poses=[[10,'run'],[13.44,'yanked',{},.24],[14.02,'dig',{},.42],[14.8,'dig one',dict(tw=14),.4],[22.85,'shield',{},.6],[23.21,'struck',{},.15],[23.47,'wrap',{},.26],[23.76,'brace',{},.28],[23.92,'touch',dict(tw=14,hp=-12,LH=(.22,-.12,.04)),.16],[24.1,'downed',{},.18],[24.65,'on side',{},.5],[25.5,'elbows',{},.35],[25.74,'elbows',dict(hu=.2,lean=58),.24],[26.14,'dig',{},.4,'step'],[26.56,'stand',dict(hu=.34,lean=28),.42,'step'],[27.15,'guard',{},.35],[35.8,'sprint',{},.25],[36.74,'brake',dict(LH=(.12,-.16,-.2)),.16],[36.9,'brake',dict(hu=.44,hf=-.02,lean=4,hp=12,LF=(.24,0,-.12),RF=(-.10,0,.12),LH=(.14,-.14,-.18)),.16],[37.12,'carry',dict(hu=.395,lean=-2,LF=(.14,0,-.16),RF=(-.14,0,.14)),.22],[37.75,'carry',dict(hu=.45,lean=8),.6],[38.45,'carry',dict(hu=0.445,lean=6,side=11,hp=24,hd=-30,LF=(-.05,0,-.07),RF=(.08,0,.10)),.7],[39.6,'carry',dict(hu=0.45,lean=5,side=10,hp=30,hd=-36,LF=(-.05,0,-.07),RF=(.08,0,.10)),1.1]]      # the catch: he brakes, steps in beside the falling man, sinks and leans back as the weight lands on him, then lifts
h.yaw=[[0,180],[26.25,180],[26.9,8],[36.62,8],[37.08,-84]]; h.gait=h.gait+[dict(name='sprint',t0=35.5,cycle=1.8,stance=.24,phase=.1,lift=.24,lean=22,hu=.465)]
p.path=[[10.2,-.55,1.75],[13.15,-16.2,1.75],[13.47,-17.35,1.75,9.5],[13.7,-17.45,1.72,9.5],[14.1,-17.2,1.7],[14.3,-17.1,1.68],[14.62,-17.28,1.62],[14.95,-17.76,1.6],[15.2,-17.84,1.6],[20.9,-17.42,1.6],[21.9,-17.45,1.6],[22.6,-18.0,1.55],[23.05,X+.48,1.55,'sharp'],*throw(23.05,(X+.48,1.55),23.9,(-25.6,1.6),together((X+.9,2.0),(-24.6,2.0),(X+.48,1.55),(-25.6,1.6)))]      # he hauls her past his left side, a full half metre clear of him, and she ends ahead of him and to his left: beside and in front, not under his knee (26 Dec: his thigh and forearm lay inside her). In the air they fly as one: the same speed as his, so the hold neither stretches nor crushes; she slides further than he does after they land
p.poses=[[10,'run'],[13.49,'yanked',{},.24],[14.05,'dig low',{},.42],[14.4,'slide',{},.28],[15.0,'gripped',{},.45],[22.85,'sheltered',{},.6],[23.23,'jolt',{},.15],[23.49,'tuck',{},.26],[23.78,'untuck',{},.28],[23.93,'touch',{},.15],[24.11,'crash',{},.18],[24.36,'slide',{},.25],[24.85,'on side',{},.45],[27.9,'elbows',{},.8]]
h.hands=[(14.62,24.12,'LH','ponytail',collar(.08,.10)),      # one grip, never let go and taken again: the back of her collar, a point ON her back (0.10 m out from the middle line of the trunk, measured square to her spine however far she leans), 0.08 m below the neck. Before 26 Dec there were two holds with a gap between them, the second aimed at a point inside her trunk when she leaned
 (37.3,99,'LH','younghoon',lambda J:J['Lhand']+(J['Lelbow']-J['Lhand'])*.25+np.array([0,0,-.045])),(36.8,99,'RH','younghoon',lambda J:J['neck']-J['spine']*.24-J['chestf']*.13-J['chestr']*.08),(37.3,99,'RH','younghoon',collar(.10,.11,.12))]      # the left hand takes his wrist once it is over the shoulder; the right goes under his raised arm and round behind his back
# younghoon's fall in V: he pitches forward over his feet as his legs go, is stopped low, and only then is lifted
F['younghoon']=Figure('younghoon',1.80,[[27.6,-17.19,5.19],[28.2,-17.6,5.0],[29.8,-18.7,4.5],[30.3,-19.35,4.2],[30.55,-19.45,4.15],[31.2,-20.3,3.75],[31.45,-20.4,3.7],[32.3,-21.25,3.25],[36.7,-21.3,3.22],[37.14,-21.8,2.68],[37.45,-21.76,2.79],[37.75,-21.623,2.797],[38.45,-21.715,2.857],[39.6,-21.701,2.86]],[[27.6,207],[32.15,207],[32.5,193],[34.9,193],[36.55,262]],
 [[27.6,'walk'],[32.45,'hurt',{},.3],[32.95,'cough',{},.35],[33.5,'hurt',{},.4],[34.0,'cough',{},.3],[34.5,'head back',{},.28],[35.4,'sag',{},.5],[36.5,'sag',dict(hu=.36,lean=34,LH=(.08,-.22,-.16)),.7],[36.98,'caught',dict(hu=.30,lean=42,hp=34,LF=(.03,0,-.08),RF=(-.16,0,.10),LH=(.05,.04,-.27),RH=(.1,-.22,-.06)),.26],[37.2,'carried',dict(hu=.36,lean=36),.22],[37.75,'carried',dict(hu=0.4776,lean=44,side=10,hp=58,hd=28,ht=12,RH=(.05,-.30,.06),LF=(-.04,0,-.07),RF=(-.13,0,.11)),0.55],[38.45,'carried',dict(hu=0.4651,lean=50,side=12,hp=70,hd=35,ht=18,RH=(.05,-.30,.06),LF=(-.04,0,-.07),RF=(-.13,0,.11)),0.7],[39.6,'carried',dict(hu=0.4831,lean=52,side=13,hp=74,hd=36,ht=20,RH=(.05,-.30,.06),LF=(-.04,0,-.07),RF=(-.13,0,.11)),1.1]],[dict(name='walk',t0=27.6,cycle=.62,stance=.62,phase=.93,lift=.05,lean=26,hu=.485,run=False,hold='hurt',hp=16)],None,dict(seed=9),.62)
# THE CARRY (source panel 008_001): his arm goes over the back of the hero's neck and ends in front of the hero's far shoulder, where the hero holds the wrist; the hero's other arm is round his back.
# The elbow is told to point up and behind the hero so the arm lies over his shoulders, not through his chest
# W, corrected 26 Dec against the panel (Dot): from 37.2 s he slumps (chest about 50 degrees forward, the shoulder on the hero's side tipped up, head hanging), his
# shoulder is tucked behind the hero's near shoulder, the forearm hangs down the front of the hero's far shoulder and the hero holds it a quarter of the way up
# from the wrist; the hero's right arm goes under the raised arm and round his back; the hero dips the near shoulder, bends his knees and steps his feet in.
# His root and pelvis height at 37.75, 38.45 and 39.6 are solved from where his left shoulder must sit on the hero (0.16 m to the hero's right of the hero's neck,
# 0.11 below, 0.12 behind). Every key and hold that acts before 37.17 s is left as it was, so shot V (to frame 647) is the same frames as before.
F['younghoon'].hands=[(36.9,37.42,'LH','hero',lambda J:J['neck']+J['spine']*.10-J['chestf']*.18-J['chestr']*.06),(37.17,99,'LH','hero',lambda J:J['Lsh']+J['chestr']*.04-UP*.12+J['chestf']*.11)]      # his left arm is out to his left as he falls; the hero comes in low in front of it, so it lies behind the hero's neck with the hand on the front of the hero's far shoulder: as far as an arm laid behind the neck reaches
F['younghoon'].poles=[(36.9,99,'L','hero',lambda J:UP*.8+np.array([0,0,1.2])),(37.3,99,'L','hero',lambda J:UP*1.0-J['chestr']*.45-J['chestf']*.35)]      # up and away from the camera: behind the hero once he has turned. A fixed direction, so the elbow does not swing round with the hero's turn
h.poles=[(14.62,24.3,'L','ponytail',lambda J:J['chestr']*1.0+UP*.5-J['chestf']*.3),(37.0,99,'L','hero',lambda J:-J['spine']*.9+J['chestf']*.35-J['chestr']*.3),(36.8,99,'R','younghoon',lambda J:-UP*1.0-J['chestr']*.4),(37.3,99,'R','hero',lambda J:-J['chestf']*1.0-UP*.35+J['chestr']*.1)]      # the hero's own elbow stays out to his side and forward as he lifts the arm over his head and holds the wrist at his chest
F['ancestor']=Figure('ancestor',1.5,[[0,9,5]],[[0,-150]],[[0,'sit up',dict(hu=.2,lean=0,hp=0,LF=(.1,.1,.12),RF=(.1,.1,-.12),LH=(.12,-.24,.04),RH=(.12,-.24,-.04))]],hair=0)
# >>> recovery
# AFTER THE BLAST NOBODY IS A PROP (26 Dec, owner). Until this block every disciple stopped for good about 28 s in and the hero stood in one pose from 27.15 to
# 35.8 s; the world actor gate (gates/world_actors.py) fails that. Each of them now has their own strand, at their own time, answering what happens: someone is
# heard coming through the haze, he coughs blood, his legs give and the hero catches him. Nobody is given a second fall and nobody stands who was thrown that hard:
# they get as far as their knees. What the source does not show is our own choice and is marked so in the plan (STATES in shots34.py).
# The hero's and the wounded man's frames from 35.9 s on (shots V and W) are left exactly as they were, so drawings made of those two still stand.
HE=(-21.0,1.5,3.4)                                               # where the wounded man stops and falls, at about head height: what the ones who are solved before him look at
def more(i,keys,yaw=(),watch=(),breath=None):
    f=F[i]; f.poses=f.poses+keys; f.yaw=f.yaw+[list(k) for k in yaw]; f.watch=list(watch)
    if breath: f.style=dict(f.style,breath=breath)
# topknot, 2.8 m from the catch: hears the steps behind him and twists to look, shuffles round on his knees to face it, braces a hand on his thigh, gets a foot under him at the
# cough, pushes up off his knee when the man's legs go and his arm gives (back onto the knee, not a fall), follows the hero's run with his head, and is half up again at the end
more('topknot',[[30.3,'kneel',dict(tw=28,hp=14),.7],[32.9,'kneel',dict(lean=18,hp=8,LH=(.1,-.26,-.02)),.6],[33.85,'knee',dict(lean=26,hp=6,LH=(.12,-.25,-.04)),.9,'step'],[36.2,'knee',dict(hu=.335,lean=30,hp=4,LH=(.14,-.24,-.04),RH=(.14,-.2,.06)),.55],[36.85,'knee',dict(hu=.262,lean=38,hp=10,LH=(.12,-.27,-.04),RH=(.1,-.27,.05)),.5],[38.0,'knee',dict(hu=.3,lean=20,hp=4,LH=(.12,-.2,-.05),RH=(.14,-.18,.07)),.9],[39.55,'knee',dict(hu=.36,hf=.03,lean=22,hp=2,LH=(.14,-.2,-.05),RH=(.2,-.1,.06)),1.2]],
     yaw=[(30.6,180),(32.3,300)],watch=[(29.6,35.6,'younghoon',70),(35.6,37.15,'hero',70),(37.15,99,'younghoon',70)],breath=(28.2,.5,.006))
# (a neck on a body lying on its front turns less: those three crawl round to face it and their heads follow 45 degrees, not 70)
# ponytail, beside where the hero was: lifts her head and crawls round on her elbows to see, pushes up onto her hands at the cough, and gets to her knees when he runs from her side
more('ponytail',[[30.6,'elbows',dict(hu=.14,lean=58,hp=-34,tw=20),.8],[33.9,'elbows',dict(hu=.19,lean=50,hp=-30,LH=(.22,.02,-.15,1),RH=(.22,.02,.15,1)),.9],[36.7,'kneel',dict(lean=20,hp=10),1.0,'step']],
     yaw=[(29.2,180),(31.2,320)],watch=[(29.8,99,HE,45)],breath=(26.0,.55,.007))
# spiky, 5.6 m off: crawls round on his elbows to see, pushes up on his hands at the cough, and gets onto his knees at the catch
more('spiky',[[32.3,'elbows',dict(hu=.14,lean=58,hp=-30),.5],[34.0,'elbows',dict(hu=.19,lean=48,hp=-24,LH=(.22,.02,-.16,1),RH=(.22,.02,.16,1)),.8],[37.3,'kneel',dict(lean=26,hp=6),1.2,'step']],
     yaw=[(30.4,180),(32.2,320)],watch=[(31.4,99,HE,45)],breath=(26.5,.42,.006))
# fourth, 7 m off: looks over his shoulder, turns round on his knees at the cough, gets a foot under him when the man falls
more('fourth',[[31.9,'kneel',dict(tw=30,hp=12),.8],[35.4,'kneel',dict(lean=14,hp=6),.8],[36.9,'knee',dict(lean=22,hp=4),1.0,'step'],[39.3,'knee',dict(hu=.34,lean=20,LH=(.12,-.2,-.05),RH=(.12,-.2,.05)),1.2]],
     yaw=[(33.1,180),(35.0,285)],watch=[(31.3,99,HE,70)],breath=(26.2,.38,.005))
# fifth, furthest and worst winded: slow to lift his head, drags himself round late, and has only got up onto his forearms by the end
more('fifth',[[32.9,'elbows',dict(hu=.13,hp=-34,tw=24),1.0],[38.2,'elbows',dict(hu=.17,lean=54,hp=-30),1.2]],
     yaw=[(34.0,180),(36.6,315)],watch=[(32.4,99,HE,45)],breath=(26.0,.5,.008))
# the hero, 27.15 to 35.8 s: he knows the man (the guard drops), starts forward at the cough with a hand coming up, and is leaning in when the legs go. His feet stay where they were
_i=next(k for k,q in enumerate(h.poses) if q[1]=='sprint'); h.poses=h.poses[:_i]+[[31.95,'guard',dict(hu=.51,lean=2,tw=-4,LH=(.12,-.24,-.03),RH=(.08,-.28,.05)),.5],[33.5,'guard',dict(hu=.5,lean=12,hp=4,LH=(.24,-.14,-.04),RH=(.1,-.26,.06)),.5],[35.2,'guard',dict(hu=.49,lean=14,hp=2,LH=(.2,-.16,-.04),RH=(.1,-.24,.06)),.6]]+h.poses[_i:]
# <<< recovery
from shots34 import SHOTS
FORMS={e['who']:e['forms'] for s in SHOTS for e in s.get('enter',[]) if isinstance(e,dict) and e.get('forms')}      # who forms out of the haze, and over what time: authored in the plan (enter=[dict(..., forms=(t0,t1))]), nowhere else
SHOW=dict(ancestor=(0,23.1),younghoon=(FORMS['younghoon'][0],99))
def seen(i,t):
    """how much of a figure the haze lets through at t, 0 to 1. He is already walking when the first of him shows; 1 for everyone the plan does not say forms"""
    if i not in FORMS: return 1.
    a,b=FORMS[i]; u=min(1.,max(0.,(t-a)/(b-a))); return u*u*(3-2*u)
import cam as CAM
_at=h.at
def at(t,others=None):
    k=ease((t-12.08)/.4)*ease((13.34-t)/.22) if 12.0<t<13.34 else 0; J=_at(t,others)
    if k<=0: return J
    f,_=fr(h.face(t)+95*k); J['nose']=f; J['neckyaw']=62*k; a=math.radians(33*k); c=lambda v:V(v[0]*math.cos(a)-v[2]*math.sin(a),v[1],v[0]*math.sin(a)+v[2]*math.cos(a)); n=J['neck']
    for q in('Lsh','Rsh','Lelbow','Relbow','Lhand','Rhand'): J[q]=n+c(J[q]-n)
    J['chestr'],J['chestf']=c(J['chestr']),c(J['chestf']); return J
h.at=at
for _s in SHOTS:                                                 # the plan is the one place a skid is authored; the rig lets a planted foot slide nowhere else
    for _e in _s.get('slip',[]): F[_e['who']].slides.append((_e['t'][0],_e['t'][1],_e.get('foot','both')))
CARRY=36.9
ORDER=['ponytail','younghoon','hero','spiky','topknot','fourth','fifth','ancestor']
def frame(t):
    J={}
    pre={'hero':F['hero'].at(t,None)} if t>=CARRY else {}      # the injured man's arm is laid over the hero's shoulders, so he needs to know where they are before the hero's hands reach for him. The hero's trunk and shoulders do not depend on his hands; this first pass is seen only by those solved before the hero
    for i in ORDER:
        a,b=SHOW.get(i,(0,99))
        O=J if 'hero' in J or not pre else {**J,**pre}
        if a<=t<b: J[i]=F[i].at(t,O)
        elif i=='younghoon': J[i]=F[i].at(max(t,a),O); J[i]['hide']=1
    return {k:v for k,v in J.items() if 'hide' not in v}
def cam(t):
    q=CAM.shot(SHOTS,t); e,l,f,r=CAM.path(q,t,lambda i,u:F[i].root(u)); return (q['t'][0],q['t'][1],q['id']+' '+q['panel'],q['beat'],0,0,f,r),e,l
# ---- what the baker needs from this scene besides the figures: its world, and the air the hair moves through
WORLD='../world/ch34-courtyard.json'
HAIR_AIR=dict(gain={'vortex pull':2.2,'blast':1.8,'night breeze':.7})   # hair is moved by the world's own field at every node (world/engine.py field), the one the loose stones answer; wind() below is no longer used for it.
# How strongly hair answers each force is OUR CHOICE: set so it streams near level toward the storm as in panels 005_001 and 006_001; the breeze at the hair material's own catch
HAIR_LIFT=dict(ponytail=.05)                                    # where the hair is tied, above (+) or below (-) the back of the head; others -.02
def pull(t): return max(0,min(1,(23.0-t)/.1)) if t<23.1 else 0
def wind(t,n,i,a0):                                             # the storm's pull towards the vortex, the blast at 23 s, and a little moving air
    d=V(9,.9,5)-a0; d/=np.linalg.norm(d); return d*(17*pull(t))*(1+.35*math.sin(t*9+n*.1+len(i)))+(-d*70*max(0,1-(t-23)/.9) if 23<=t<23.9 else 0)+V(math.sin(t*2.3),0,math.cos(t*1.7))*.8
