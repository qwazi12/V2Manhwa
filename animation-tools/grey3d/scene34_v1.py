"""Chapter 34 sample, 10.2 s to 39.7 s of the story sheet. Distances are our own choice; order, action and timing are the sheet's."""
import sys; sys.path.insert(0,'../world')
from figure import *
T0,T1,FPS=10.2,39.7,24
def hop(a,b,peak,n=24): return [[a-.001,0]]+[[a+(b-a)*i/n,peak*4*(i/n)*(1-i/n)] for i in range(n+1)]+[[b+.001,0]]
def runner(id,h,dx,z,seed,hold,late,rest,style,hair=0):
    a,b=13.1+late,13.86+late*1.3; hx,hz=hold; pk=.72-.12*(seed%3)
    path=[[10.2,-2+dx,z],[13.1,-17.4+dx,z],[a,-17.4+dx-5.3*late,z],[b,hx+1.35,hz],[b+.35,hx+.35,hz],[14.8,hx,hz],[16.4,hx+.25,hz]]
    yaw=[[a-.02,180],[a+.36,360 if seed%2 else 360],[14.8,360]]
    gait=[dict(name='run',t0=10.2,cycle=1.9+.05*(seed%3),stance=.22,phase=style['phase'],lift=.25+.02*(seed%4),lean=17,hu=.475)]
    poses=[[10,'run'],[a+.02,'push off',{},.14],[a+.34,'air',{},.26],[b+.12,'land',dict(hf=-.12-.02*(seed%3)),.2],[14.9+.1*(seed%4),('brace','brace low','brace two feet')[seed%3],{},.45]]
    y=hop(a+.02,b,pk)
    return dict(id=id,h=h,path=path,yaw=yaw,poses=poses,gait=gait,y=y,style=dict(style,seed=seed),hair=hair,rest=rest,hx=hx,hz=hz)
R=[runner('hero',1.80,0,2.2,0,(-22.2,2.2),0,(-27.3,2.0),dict(arm=.2,phase=.0,lean=2),.16),
   runner('ponytail',1.74,-1.5,1.6,1,(-23.4,1.6),.05,(-28.1,1.4),dict(arm=.23,phase=.37,lean=-2),.5),
   runner('spiky',1.76,-3.0,1.9,2,(-25.0,2.1),-.05,(-29.9,2.6),dict(arm=.17,phase=.68,lean=4),.12),
   runner('topknot',1.70,-4.4,2.2,3,(-26.4,2.6),.08,(-31.3,1.7),dict(arm=.21,phase=.15,lean=0),.12),
   runner('fourth',1.72,-3.7,3.9,4,(-25.6,4.2),.02,(-30.6,4.2),dict(arm=.19,phase=.82,lean=3),.12),
   runner('fifth',1.75,-5.4,3.6,5,(-27.2,4.0),-.03,(-32.4,3.6),dict(arm=.24,phase=.53,lean=-1),.12)]
D={r['id']:r for r in R}; F={}
h=D['hero']; p=D['ponytail']
# hero looks back in frame 08, steps to the disciple, turns his back to the pull, then shields him
h['poses']=[[10,'run'],[13.12,'push off',{},.14],[13.44,'air',{},.26],[13.98,'land',{},.2],[14.95,'brace',{},.45],[17.15,'support',{},.6],[19.05,'support',dict(hu=.25,lean=30,LF=(.2,0,-.12)),.5],[20.05,'support',dict(hu=.36,hf=.02,lean=40,hp=8,LH=(.12,-.14,-.02),RH=(.16,-.12,.02),LF=(.12,0,-.09),RF=(-.2,0,.1)),.6],[22.75,'shield',{},.7],[24.1,'on side',{},.4],[26.95,'elbows',{},.6],[27.35,'knee',{},.45],[27.95,'guard',{},.55],[35.62,'sprint',{},.25],[36.98,'catch',dict(lean=12,hp=12),.3],[38.6,'catch',dict(hu=.245,lean=15,hp=20),.9]]
h['path']=h['path'][:6]+[[16.5,-22.0,2.2],[17.15,-21.85,1.9],[19.0,-21.75,1.9],[19.65,-21.55,1.98],[21.7,-21.5,1.98],[22.6,-20.68,1.72],[23.05,-20.6,1.72],[23.9,-26.15,1.95],[24.4,-27.2,2.0],[26.5,*h['rest']],[27.95,-27.2,2.0],[35.45,-27.2,2.0],[35.75,-26.75,2.1],[36.1,-25.35,2.4],[36.7,-22.7,2.85],[36.98,-22.16,2.92]]
h['yaw']=[[13.08,180],[13.44,360],[19.45,360],[20.05,180],[23.9,180],[24.0,180],[26.9,180],[27.7,10+0],[27.95,8],[36.98,8]]; h['yaw'][-4:]=[[26.4,180],[27.75,9],[36.6,12],[36.98,2]]
h['gait']+= [dict(name='sprint',t0=35.3,cycle=1.8,stance=.24,phase=.1,lift=.24,lean=24,hu=.465)]
h['y']=hop(13.12,13.86,.72)+hop(23.05,23.9,.75)
p['path']=p['path'][:6]+[[16.42,-23.3,1.6],[16.95,-21.55,1.62],[17.3,-21.35,1.62],[19.0,-21.25,1.62],[23.05,-21.18,1.66],[23.9,-26.85,1.7],[24.5,-28.0,1.45],[26.5,*p['rest']]]
p['poses']=p['poses'][:4]+[[14.95,'brace low',{},.45],[16.75,'slip',{},.3],[17.9,'held up',{},.5],[22.85,'sheltered',{},.6],[24.1,'on side',{},.4],[27.9,'sit up',dict(hu=.1),.8]]
p['y']=hop(13.17,13.92,.6)+hop(23.05,23.9,.66)
for i,r in enumerate(R[2:]):
    a=23.07+.04*i; b=23.86+.05*i; r['path']+=[[a,r['hx']+.75,r['hz']],[b,r['rest'][0]+.9,r['rest'][1]],[b+.5,*r['rest']]]
    r['poses']+=[[a+.3,'flung',dict(lean=(-34,-20,24,-46)[i],tw=(20,-26,14,-8)[i]),.3],[b+.25,('on back','on side','on side','on back')[i],{},.42],[27.0+.35*i,('sit up','elbows','elbows','sit up')[i],{},.8]]; r['y']+=hop(a,b,.7+.2*(i%3))
for r in R: F[r['id']]=Figure(r['id'],r['h'],r['path'],r['yaw'],r['poses'],r['gait'],r['y'],r['style'],r['hair'])
F['younghoon']=Figure('younghoon',1.80,[[28.2,-17.6,5.0],[29.8,-18.7,4.5],[30.3,-19.35,4.2],[30.55,-19.45,4.15],[31.2,-20.3,3.75],[31.45,-20.4,3.7],[32.3,-21.25,3.25],[35.1,-21.25,3.25],[36.0,-21.36,3.2]],[[28,207],[32.15,207],[32.5,193]],
 [[28,'walk'],[32.45,'hurt',{},.3],[32.95,'cough',{},.35],[33.5,'hurt',{},.4],[34.0,'cough',{},.3],[34.5,'head back',{},.28],[35.3,'knees go',{},.4],[35.75,'kneel',{},.4],[37.1,'caught',{},.4]],[dict(name='walk',t0=28,cycle=.62,stance=.62,phase=.2,lift=.05,lean=26,hu=.485,run=False,hold='hurt',hp=16)],None,dict(seed=9),.62)
F['ancestor']=Figure('ancestor',1.5,[[0,9,5]],[[0,180]],[[0,'sit up',dict(hu=.2,lean=0,hp=0,LF=(.1,.1,.12),RF=(.1,.1,-.12),LH=(.12,-.24,.04),RH=(.12,-.24,-.04))]],hair=0)
F['hero'].hands=[(17.0,19.5,'RH','ponytail',lambda J:J['neck']-J['spine']*.24-J['chestf']*.13),(22.7,23.75,'LH','ponytail',lambda J:J['neck']-J['spine']*.2-J['chestf']*.12+J['chestr']*.08),(22.7,23.75,'RH','ponytail',lambda J:J['head']-J['nose']*.1-J['chestr']*.05),(36.85,99,'LH','younghoon',lambda J:J['Rsh']-J['chestf']*.05),(36.95,99,'RH','younghoon',lambda J:J['Lelbow']*.5+J['Lsh']*.5+J['chestr']*-.03)]
SHOW=dict(ancestor=(0,23.1),younghoon=(28.2,99))
# cut: start, end, name, what, eye, look, field of view, person the camera follows
C=[(10.2,11.2,'new 07','The wave comes after the group',(-6.6,1.7,-4.2),(-1.0,1.0,1.0),62,'hero'),
(11.2,12.4,'new 04','Running hard. The hero is last',(-2.1,1.15,-6.4),(-2.1,.95,2),56,'hero'),
(12.4,13.08,'new 08','He looks back',(-1.7,1.5,-1.9),(-.15,1.35,0),44,'hero'),
(13.08,13.9,'new 09','They leap backward, facing it',(-21.4,1.15,-4.6),(-21.6,.95,3),66,None),
(13.9,14.8,'new 10','They land and skid',(-24.0,.8,-2.9),(-23.9,.45,3),68,None),
(14.8,16.4,'005_001','They brace against the pull',(-20.3,.7,-1.3),(-24.2,.5,2.7),62,None),
(16.4,17.2,'new 11','The ponytail disciple slips',(-22.4,.75,-2.5),(-22.1,.55,1.8),52,None),
(17.2,18.2,'new 12',"The hero braces the disciple's back",(-21.5,.85,-1.7),(-21.6,.72,1.8),48,None),
(18.2,19.0,'new 13','The edge creeps closer',(-23.5,1.35,1.55),(9,1.1,4.6),46,None),
(19.0,19.7,'new 14','His foot slides back',(-22.25,.3,.75),(-21.98,.1,1.85),44,None),
(19.7,21.1,'006_001','"If this keeps up, everyone will be drawn in!"',(-.62,1.22,-1.3),(-.5,1.17,0),38,'hero'),
(21.1,21.7,'new 15','Cold blue light touches his face',(-.62,1.22,-1.12),(-.5,1.17,0),38,'hero'),
(21.7,22.4,'new 16','A point of light gathers in the clouds',(-20,1.2,-6),(-13,11,20),62,None),
(22.4,22.9,'006_002','The beam hits the ground',(-7,1.6,-9),(6,3.2,6),62,None),
(22.9,23.3,'006_003','It explodes in the red',(-3,1.6,-6),(8,2,5),58,None),
(23.3,24.2,'new 17','The blast throws them left. He shields the disciple',(-26.3,1.2,-4.7),(-26.4,.95,2.4),72,None),
(24.2,25.0,'006_004','The red falls in front of the gate',(-14,1.4,-3),(-11,3.6,18),56,None),
(25.0,26.2,'new 18','The disc dies. Dust turns blue',(-15,1.7,-9),(-3,1.3,9),62,None),
(26.2,27.6,'new 19','The group lies in the haze. The hero gets up',(-29.3,1.3,-3.4),(-29.5,.4,2.6),64,None),
(27.6,28.8,'new 20','He hears someone',(-30.1,1.55,.6),(-18.5,1.1,4.4),46,None),
(28.8,29.8,'006_005','"Who is it?"',(1.15,1.62,-.55),(0.05,1.6,0),34,'hero'),
(29.8,31.6,'006_006','A hunched figure staggers out of the haze',(-24.6,1.35,1.2),(-19.7,.95,4.0),36,None),
(31.6,32.4,'new 21','He knows him',(1.0,1.6,-.75),(0.05,1.6,0),32,'hero'),
(32.4,34.2,'006_007','"I was sure I killed him."',(-23.4,1.3,1.5),(-21.35,1.15,3.25),46,None),
(34.2,35.1,'007_001','His head snaps back',(-23.1,1.4,1.75),(-21.3,1.3,3.25),44,None),
(35.1,35.9,'new 22','His knees give',(-22.6,.95,-1.0),(-21.5,.75,3.2),46,None),
(35.9,36.7,'new 23','The hero runs to him',(-24.0,1.1,-4.4),(-23.8,.85,2.8),58,None),
(36.7,37.7,'new 24','He gets under him and takes the weight',(-21.9,.95,-.6),(-21.75,.66,3.1),46,None),
(37.7,39.71,'008_001','"His wounds are severe."',(-21.95,.95,.5),(-21.75,.72,3.1),44,None)]
# looking back over the shoulder while still running
_at=F['hero'].at
def at(t,others=None):
    H=F['hero']; k=ease((t-12.38)/.22)*ease((13.12-t)/.12) if 12.3<t<13.12 else 0
    if k<=0: return _at(t,others)
    st=H.step
    def turned(g,u): d=st(g,u); return d
    J=_at(t,others); f,_=fr(H.face(t)+J_tw(H,t)+95*k); J['nose']=f; J['neckyaw']=62*k; J['chestturn']=33*k
    r=J['chestr']; a=math.radians(33*k); c=lambda v:V(v[0]*math.cos(a)-v[2]*math.sin(a),v[1],v[0]*math.sin(a)+v[2]*math.cos(a)); n=J['neck']
    for q in('Lsh','Rsh','Lelbow','Relbow','Lhand','Rhand'): J[q]=n+c(J[q]-n)
    J['chestr']=c(r); J['chestf']=c(J['chestf']); return J
def J_tw(H,t): return 0
F['hero'].at=at
ORDER=['ponytail','younghoon','hero','spiky','topknot','fourth','fifth','ancestor']
def frame(t):
    J={}
    for i in ORDER:
        a,b=SHOW.get(i,(0,99))
        if a<=t<b: J[i]=F[i].at(t,J)
        elif i=='younghoon': J[i]=F[i].at(max(t,28.2),J); J[i]['hide']=1
    return {k:v for k,v in J.items() if 'hide' not in v}
def cam(t):
    c=next(q for q in C if q[0]<=t+1e-6<q[1]); e,l=V(*c[4]),V(*c[5])
    if c[7]: o=F[c[7]].root(t)*V(1,0,1); e=e+o; l=l+o
    return c,e,l
