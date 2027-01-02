"""Paired reader data, metric placements and numerical skeletons. Not a suite."""
from pathlib import Path
from plan import readings as RD,story
from motion import layout_approved as Layout,worker as W
from regress.f6_motion import numeric_skeleton

T='2027-01-01T06:00:00Z'
A='In a greenhouse, Nia waits. Nia looks at a terrarium. In the greenhouse, Sol waits. Sol nods. In a workshop, Oren waits. Oren nods.'
B='In a conservatory, Ivo waits. Ivo looks at a clock. In a library, Ivo waits. Ivo looks at a lamp.'
UNKNOWN='In a greenhouse, Nia waits. Oren nods. In a workshop, Sol waits.'
MULTI='Nia waits in a greenhouse and Sol nods. In a workshop, Oren waits.'
def pair(text):
    def rows(p):
        a=[]
        def put(i,k,u,q,**kw):a.append(dict(id=p+i,type=k,unit=f'000_{u:03d}',quote=q,**kw))
        def ent(i,u,q,k,n):put(i,'entity',u,q,what=k,name=n)
        def ref(j,u,q,i):put(j,'reference',u,q,means=[p+i],among=[p+i])
        def ev(i,u,q,v,actor,places=(),target=None):put(i,'event',u,q,verb=v,actor=p+actor,places=[[w,p+x] for w,x in places],**({'target':p+target} if target else {}))
        if text==A:
            ent('green',1,'a greenhouse','place','greenhouse');ent('nia',1,'Nia','person','Nia');ev('wait1',1,'waits','wait','nia',[['in','green']])
            ref('n2',2,'Nia','nia');ent('terrarium',2,'a terrarium','thing','terrarium');ev('look',2,'looks','look','nia',[['at','terrarium']],'terrarium')
            ref('g3',3,'the greenhouse','green');ent('sol',3,'Sol','person','Sol');ev('wait2',3,'waits','wait','sol',[['in','green']])
            ref('s4',4,'Sol','sol');ev('nod1',4,'nods','nod','sol')
            ent('work',5,'a workshop','place','workshop');ent('oren',5,'Oren','person','Oren');ev('wait3',5,'waits','wait','oren',[['in','work']])
            ref('o6',6,'Oren','oren');ev('nod2',6,'nods','nod','oren')
        elif text==B:
            ent('con',1,'a conservatory','place','conservatory');ent('ivo',1,'Ivo','person','Ivo');ev('wait1',1,'waits','wait','ivo',[['in','con']])
            ref('i2',2,'Ivo','ivo');ent('clock',2,'a clock','thing','clock');ev('look1',2,'looks','look','ivo',[['at','clock']],'clock')
            ent('lib',3,'a library','place','library');ref('i3',3,'Ivo','ivo');ev('wait2',3,'waits','wait','ivo',[['in','lib']])
            ref('i4',4,'Ivo','ivo');ent('lamp',4,'a lamp','thing','lamp');ev('look2',4,'looks','look','ivo',[['at','lamp']],'lamp')
        elif text==MULTI:
            ent('nia',1,'Nia','person','Nia');ent('green',1,'a greenhouse','place','greenhouse');ev('wait1',1,'waits','wait','nia',[['in','green']])
            ent('sol',1,'Sol','person','Sol');ev('nod',1,'nods','nod','sol');put('join','order',1,'and',first=p+'wait1',second=p+'nod',relation='together')
            ent('work',2,'a workshop','place','workshop');ent('oren',2,'Oren','person','Oren');ev('wait2',2,'waits','wait','oren',[['in','work']])
        else:
            ent('green',1,'a greenhouse','place','greenhouse');ent('nia',1,'Nia','person','Nia');ev('wait1',1,'waits','wait','nia',[['in','green']])
            ent('oren',2,'Oren','person','Oren');ev('nod',2,'nods','nod','oren')
            ent('work',3,'a workshop','place','workshop');ent('sol',3,'Sol','person','Sol');ev('wait2',3,'waits','wait','sol',[['in','work']])
        return a
    reg=RD.new_register(text);files=[]
    for p in 'ab':
        raw=W.canon(dict(format=RD.FORMAT,reader='reader-'+p,kind='person',recorded_as='live',made_at=T,source_sha256=W.sha(text.encode()),records=rows(p)))
        RD.register(reg,raw,text,T);files.append(raw)
    C=RD.compare(text,files,reg)
    return story.text_source(text,'typed story'),C['reading'],C,files,reg

def rect(x,z,w=.2,h=.2):return [[x-w,z-h],[x+w,z-h],[x+w,z+h],[x-w,z+h]]

def metric_fixture(P,home):
    s=P['places'][0]['surfaces'][0]['id'];n=len(P['characters']);anchors={};bind={};ss={}
    for i,a in enumerate(P['characters']):
        key='tall' if i%2==0 else 'small'
        # Actual numeric skeleton schema; copy with explicit distinct fixture
        # character identity rather than silently swapping same-shape actors.
        if key not in ss:raw=Path(numeric_skeleton(home,key)).read_bytes()
        else:raw=ss[key]
        d=W.exact_json(raw,'numeric fixture rig');d['character']='fixture-'+a['id'];k='rig'+str(i)
        ss[k]=W.canon(d);bind[a['id']]=k
        anchors['actor-'+str(i)]=dict(surface=s,polygon_xz=rect(-2+i*2,0),role='entry',source='synthetic independently provided exact placement region')
    props={}
    for i,p in enumerate(P['props']):
        anchors['prop-'+str(i)]=dict(surface=s,polygon_xz=rect(i*2,3),role='prop placement',source='synthetic independently provided exact region')
        is_dim=p['name']=='obelisk';props[p['id']]=dict(shape=dict(kind='box',size=[.4,2.,.4] if is_dim else [.4,.6,.4]),mass=dict(value=15. if is_dim else 3.,source='synthetic independent measurement only'),source='synthetic disposable fixture shape',material=dict(id='steel' if is_dim else 'glass',source='synthetic material fixture',sha256='1'*64))
    K=dict(format=Layout.LA.FORMAT,source='synthetic exact enclosure/regions fixture only',clearance_m=.03,objects=[dict(id='fixture-floor',static=True,p=[0,0,0],q=[1,0,0,0])],surfaces={s:dict(object='fixture-floor',local=[[-7,0,-7],[-7,0,7],[7,0,7],[7,0,-7]],friction=dict(value=.8,source='synthetic calibration only'),source='synthetic finite support')},anchors=anchors,routes={},default_facing={i:dict(bearing_deg=0.) for i in anchors if i.startswith('actor-')},action_bindings={})
    B=dict(format=Layout.LR.FORMAT,bindings=bind,rig_sha256={k:W.sha(v) for k,v in ss.items()});Pr=dict(format='metric-prop-geometry-1',props=props)
    return K,B,Pr,ss
