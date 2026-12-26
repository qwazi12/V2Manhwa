"""Chapter 34 sample v2, corrected against the full chapter pages (see QC-ch34.md). Distances are our own; order, facing and action are the chapter's.
Danger is always screen right. The group faces LEFT, away from it, until the strike. Left to right: dark bun, brown, spiky, hero, ponytail, topknot (panel 005_001)."""
import sys; sys.path.insert(0,'../world')
from figure import *
T0,T1,FPS=10.2,39.7,24
def hop(a,b,peak,n=24): return [[a-.001,0]]+[[a+(b-a)*i/n,peak*4*(i/n)*(1-i/n)] for i in range(n+1)]+[[b+.001,0]]
def runner(id,h,dx,z,seed,late,dig,rest,down,style,hair=0):
    a=13.1+late; x=-17.4+dx-5.3*late; H=x-1.25                                   # last stride, then the pull stops them and takes ground back
    path=[[10.2,-2+dx,z],[a,x,z],[a+.32,x-1.15,z,9.5],[a+.55,H,z,9.5],[a+.95,H+.28,z],[15.2,H+.42,z],[22.8,H+1.05,z],[22.93,H+1.05,z],[23.05,H+1.0,z,'sharp'],*throw(23.05,(H+1.0,z),23.9,rest)]      # the blast is a blow: the velocity changes at once there. They fly at one speed, land at 23.9 and friction stops them
    poses=[[10,'run'],[a+.34,'yanked',{},.24],[a+.92,dig,{},.42],[23.3,'flung',dict(lean=34+6*(seed%3),hp=-10,LF=(-.22,.1,-.1),RF=(-.28,.03,.1)),.28],[24.12,'on side',{},.42],*([[26.75+.4*(seed%4),'elbows',{},.5],[27.45+.4*(seed%4),down,{},.6]] if down=='kneel' else [[27.2+.4*(seed%4),down,{},.9]])]      # getting up in stages with the feet staying behind: first onto the hands and elbows (support), then the weight goes back onto the knees. No leg is swung round or through the body
    return Figure(id,h,path,[[0,180]],poses,[dict(name='run',t0=10.2,cycle=1.9+.05*(seed%3),stance=.22,phase=style['phase'],lift=.25+.02*(seed%4),lean=17,hu=.475)],hop(a+.08,a+.42,.1)+hop(23.05,23.9,.55+.15*(seed%3)),dict(style,seed=seed),hair)
F={'hero':runner('hero',1.80,0,2.2,0,0,'dig',(-24.4,2.0),'knee',dict(arm=.2,phase=.0,lean=2),.16),
'ponytail':runner('ponytail',1.74,1.45,1.75,1,.05,'dig low',(-25.5,1.6),'elbows',dict(arm=.23,phase=.37,lean=-2),.5),
'topknot':runner('topknot',1.70,2.9,2.7,3,-.05,'dig',(-23.4,4.6),'kneel',dict(arm=.21,phase=.15,lean=0),.12),
'spiky':runner('spiky',1.76,-1.5,1.7,2,.03,'dig low',(-27.1,2.6),'elbows',dict(arm=.17,phase=.68,lean=4),.12),
'fourth':runner('fourth',1.72,-2.9,2.6,4,-.02,'dig',(-28.4,3.7),'kneel',dict(arm=.19,phase=.82,lean=3),.12),
'fifth':runner('fifth',1.75,-4.3,2.0,5,.06,'dig low',(-29.8,1.9),'elbows',dict(arm=.24,phase=.53,lean=-1),.12)}
h,p=F['hero'],F['ponytail']; X=-18.65                                                   # where the hero digs in
h.path=h.path[:4]+[[14.05,X+.28,2.2],[14.55,X+.40,2.05],[15.2,X+.46,2.0],[20.9,X+.85,2.1],[22.8,X+1.0,2.1],[23.05,X+.9,2.0,'sharp'],*throw(23.05,(X+.9,2.0),23.9,(-24.6,2.0)),[35.60,-24.6,2.0],[35.85,-24.3,2.05],[36.15,-23.3,2.2],[36.5,-22.1,2.42],[36.7,-21.68,2.44],[36.86,-21.44,2.46],[37.02,-21.37,2.46],[37.14,-21.36,2.46]]
h.poses=[[10,'run'],[13.44,'yanked',{},.24],[14.02,'dig',{},.42],[14.8,'dig one',dict(tw=14),.4],[22.85,'shield',{},.6],[24.1,'on side',{},.4],[25.55,'elbows',{},.35],[25.8,'elbows',dict(hu=.2,lean=58),.25],[26.05,'dig',{},.25,'step'],[26.3,'stand',dict(hu=.34,lean=28),.25,'step'],[27.15,'guard',{},.35],[35.8,'sprint',{},.25],[36.74,'brake',{},.16],[37.0,'carry',dict(hu=.425,lean=10),.26],[37.55,'carry',{},.5],[38.6,'carry',dict(hu=.485,lean=10),.9]]
h.yaw=[[0,180],[26.25,180],[26.9,8],[36.62,8],[37.08,-84]]; h.gait=h.gait+[dict(name='sprint',t0=35.5,cycle=1.8,stance=.24,phase=.1,lift=.24,lean=22,hu=.465)]
p.path=[[10.2,-.55,1.75],[13.15,-16.2,1.75],[13.47,-17.35,1.75,9.5],[13.7,-17.45,1.72,9.5],[14.1,-17.2,1.7],[14.3,-17.1,1.68],[14.62,-17.28,1.62],[14.95,-17.76,1.6],[15.2,-17.84,1.6],[20.9,-17.42,1.6],[21.9,-17.45,1.6],[22.6,-17.95,1.75],[23.05,-18.1,1.8,'sharp'],*throw(23.05,(-18.1,1.8),23.9,(-25.6,1.6))]
p.poses=[[10,'run'],[13.49,'yanked',{},.24],[14.05,'dig low',{},.42],[14.4,'slide',{},.28],[15.0,'gripped',{},.45],[22.85,'sheltered',{},.6],[24.12,'on side',{},.4],[27.9,'elbows',{},.8]]
h.hands=[(14.62,22.3,'LH','ponytail',lambda J:J['neck']-J['spine']*.05+J['chestf']*.02-UP*-.09),(22.65,23.85,'LH','ponytail',lambda J:J['neck']-J['spine']*.2-J['chestf']*.12-J['chestr']*.08),
 (36.94,99,'LH','younghoon',lambda J:J['Lhand']),(36.8,99,'RH','younghoon',lambda J:J['neck']-J['spine']*.26-J['chestf']*.13+J['chestr']*.02)]
F['younghoon']=Figure('younghoon',1.80,[[27.6,-17.19,5.19],[28.2,-17.6,5.0],[29.8,-18.7,4.5],[30.3,-19.35,4.2],[30.55,-19.45,4.15],[31.2,-20.3,3.75],[31.45,-20.4,3.7],[32.3,-21.25,3.25],[36.66,-21.3,3.22],[37.1,-21.8,2.68],[39.7,-21.8,2.68]],[[27.6,207],[32.15,207],[32.5,193],[34.9,193],[36.7,262]],
 [[27.6,'walk'],[32.45,'hurt',{},.3],[32.95,'cough',{},.35],[33.5,'hurt',{},.4],[34.0,'cough',{},.3],[34.5,'head back',{},.28],[35.4,'sag',{},.5],[36.5,'sag',dict(hu=.36,lean=34),.7],[37.1,'carried',{},.36],[38.7,'carried',dict(hu=.42,lean=47),.9]],[dict(name='walk',t0=27.6,cycle=.62,stance=.62,phase=.93,lift=.05,lean=26,hu=.485,run=False,hold='hurt',hp=16)],None,dict(seed=9),.62)
F['ancestor']=Figure('ancestor',1.5,[[0,9,5]],[[0,-150]],[[0,'sit up',dict(hu=.2,lean=0,hp=0,LF=(.1,.1,.12),RF=(.1,.1,-.12),LH=(.12,-.24,.04),RH=(.12,-.24,-.04))]],hair=0)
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
ORDER=['ponytail','younghoon','hero','spiky','topknot','fourth','fifth','ancestor']
def frame(t):
    J={}
    for i in ORDER:
        a,b=SHOW.get(i,(0,99))
        if a<=t<b: J[i]=F[i].at(t,J)
        elif i=='younghoon': J[i]=F[i].at(max(t,a),J); J[i]['hide']=1
    return {k:v for k,v in J.items() if 'hide' not in v}
def cam(t):
    q=CAM.shot(SHOTS,t); e,l,f,r=CAM.path(q,t,lambda i,u:F[i].root(u)); return (q['t'][0],q['t'][1],q['id']+' '+q['panel'],q['beat'],0,0,f,r),e,l
# ---- what the baker needs from this scene besides the figures: its world, and the air the hair moves through
WORLD='../world/ch34-courtyard.json'
HAIR_LIFT=dict(ponytail=.05)                                    # where the hair is tied, above (+) or below (-) the back of the head; others -.02
def pull(t): return max(0,min(1,(23.0-t)/.1)) if t<23.1 else 0
def wind(t,n,i,a0):                                             # the storm's pull towards the vortex, the blast at 23 s, and a little moving air
    d=V(9,.9,5)-a0; d/=np.linalg.norm(d); return d*(17*pull(t))*(1+.35*math.sin(t*9+n*.1+len(i)))+(-d*70*max(0,1-(t-23)/.9) if 23<=t<23.9 else 0)+V(math.sin(t*2.3),0,math.cos(t*1.7))*.8
