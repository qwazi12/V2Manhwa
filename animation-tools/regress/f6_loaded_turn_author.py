import sys,copy,math,tempfile,unittest
from pathlib import Path
import numpy as np
ROOT=Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT/'regress'),str(ROOT)]
from plan import story,planner,readings
from f5_source_plan_effects import rec,entity,event,ref,reading
def fixture(k=0):
 who,obj,src,dst,place,hand=('cook','cup','counter','table','kitchen','right') if k==0 else ('clerk','box','table','counter','shop','left')
 t=f'A {who} waits by a {obj} on the {src} in a {place}. The {who} reaches for the {obj} with his {hand} hand. The {who} grips the {obj} with his {hand} hand. The {who} lifts the {obj} with his {hand} hand. After the {who} carries the {obj}, the {who} turns towards the {dst} before the {who} carries the {obj}. The {who} puts the {obj} down on the {dst}. The {who} releases the {obj}.'
 rs=[entity(place,1,'a '+place,'place',place),entity(who,1,'A '+who,'person',who),entity(obj,1,'a '+obj,'thing',obj),entity(src,1,'the '+src,'thing',src),event('wait',1,'waits','wait',who,target=obj,places=[['in',place],['by',obj],['on',src]])]
 for u,v,word in [(2,'reach','reaches'),(3,'grip','grips'),(4,'lift','lifts')]:
  rs.extend([ref('actor'+str(u),u,'The '+who,who),ref('prop'+str(u),u,'the '+obj,obj),ref('his'+str(u),u,'his',who),event(v,u,word+(' for' if u==2 else '')+' the '+obj+' with his '+hand+' hand',v,who,target=obj,hand=hand,how=['with'],**({'places':[['for',obj]]} if u==2 else {}))])
 rs.extend([entity(dst,5,'the '+dst,'thing',dst),dict(ref('actor5a',5,'the '+who,who),nth=1),dict(ref('actor5b',5,'the '+who,who),nth=2),dict(ref('actor5c',5,'the '+who,who),nth=3),dict(ref('prop5a',5,'the '+obj,obj),nth=1),dict(ref('prop5b',5,'the '+obj,obj),nth=2),dict(event('carry1',5,'carries','carry',who,target=obj),nth=1),event('turn',5,'turns','turn',who,target=dst,places=[['towards',dst]]),dict(event('carry2',5,'carries','carry',who,target=obj),nth=2),rec('order1','order',5,'After',first='carry1',second='turn',relation='before'),rec('order2','order',5,'before',first='turn',second='carry2',relation='before'),ref('actor6',6,'The '+who,who),ref('prop6',6,'the '+obj,obj),ref('dst6',6,'the '+dst,dst),event('place',6,'puts the '+obj+' down','put_down',who,target=obj,receiver=dst,how=['down'],places=[['on',dst]]),ref('actor7',7,'The '+who,who),ref('prop7',7,'the '+obj,obj),event('release',7,'releases','release',who,target=obj)])
 r=reading(t,rs);p=planner.make(story.text_source(t,'typed story'),reading=r,seconds=14,delivery_rates=(24,48,60))
 return t,r,p

from motion import loaded_turn_author as M,solve as S,stage as ST
from world import rigid_angular as AA
from plan import loaded_turn_source as LS,approach as AP,schema as X
from f5_prop_handoff import layout
from f6_motion import numeric_skeleton
from f6_loaded_navigation import rect

def metrics(k,p,w,root):
    l=layout(p);who,obj=w['actor'],w['target'];src=w['source_support'];dst=w['destination_support'];rigkey='tall' if k==0 else 'small';rig=Path(numeric_skeleton(root,rigkey));l['people'][who]['skeleton']=rigkey
    y0=.0 if k==0 else -.3;y1=.45 if k==0 else -.8;l['people'][who]['facing']=math.degrees(y0);ground=l['people'][who]['surface']
    a=np.array([0.,.9 if k==0 else .7,0.]);mid=a+AA.rotation(y0)@np.array([0.,0.,.32]);z=mid+AA.rotation(y1)@np.array([0.,0.,.34])
    height=.08;top=a[1]-height;offset=np.array([.07 if k==0 else -.06,0.,.09]);start=a+AA.rotation(y0)@offset;end=z+AA.rotation(y1)@offset
    x0,z0=start[[0,2]];x1,z1=end[[0,2]]
    l['objects'] += [dict(id=t,static=True,p=[0,0,0],q=[1,0,0,0]) for t in (src,dst)]
    def plate(x,z,rad):return [[float(x-rad),float(top),float(z-rad)],[float(x-rad),float(top),float(z+rad)],[float(x+rad),float(top),float(z+rad)],[float(x+rad),float(top),float(z-rad)]]
    l['supported_surfaces']={k:dict(id=i,object=k,local=plate(x,z,.18),friction=dict(value=.65,source='independent numeric fixture'),source='independent finite support geometry') for k,i,x,z in ((src,'source_top',x0,z0),(dst,'destination_top',x1,z1))}
    shape=dict(kind='box',size=[.075,.14,.075]) if k==0 else dict(kind='prism',sides=8,radius=.033,height=.11)
    l['things'][obj].update(shape=shape,at=dict(surface='source_top',p=[float(x0),float(z0)]))
    l['requests'][w['grip']]=dict(params=dict(supported_contact=dict(surface='source_top',face=0,source='independent numeric fixture',reason='not contact approval')))
    l['requests'][w['lift']]=dict(params=dict(lift_height_m=height))
    l['requests'][w['put_down']]=dict(params=dict(destination_surface='destination_top',destination_xz=[float(x1),float(z1)]))
    world=S.World(dict(objects=l['objects'],surfaces=[dict(id=k,**v) for k,v in l['surfaces'].items()]+list(l['supported_surfaces'].values()),things=[]));thing=S.Thing(world,dict(id=obj,**l['things'][obj]));g=[dict(id=i,vertices=v) for i,v in thing.surfaces()]
    masses=[];mass=thing.mass;i=0
    for sx in (-1,1):
      for sy in (-1,1):
       for sz in (-1,1):
        masses.append(dict(id=str(i),mass_kg=float(mass*(i+1)/36),local_m=[float(sx*thing.rc*.2),float(thing.h*(.5+sy*.2)),float(sz*thing.rc*.2)]));i+=1
    pp=np.asarray([v['local_m'] for v in masses]);mm=np.asarray([v['mass_kg'] for v in masses]);C=mm@pp/mass;d=pp-C;I=np.sum(mm[:,None,None]*(AA.norm(d)[:,None,None]**2*np.eye(3)-np.einsum('ni,nj->nij',d,d)),0)
    cal=dict(format=AA.CAL,object=obj,geometry_sha256=AA.digest(g),mass_kg=mass,com_local_m=C.tolist(),inertia_local_kg_m2=I.tolist(),mass_distribution=masses,evidence=dict(kind='synthetic-fixture',sha256='a'*64),max_angular_speed_rad_s=3.,max_angular_accel_rad_s2=12.)
    l['requests'][w['lift']]['params']['angular_calibration_sha256']=AA.digest(cal) # explicit bound, not native lift approval
    sub=[dict(action=x['action'],from_m=u.tolist(),to_m=v.tolist(),yaw_from_rad=q,yaw_to_rad=r) for x,u,v,q,r in zip(w['sublegs'],(a,mid,mid),(mid,mid,z),(y0,y0,y1),(y0,y1,y1))]
    intent=dict(format=M.FORMAT,authority='INDEPENDENT_METRIC_DRAFT_UNVERIFIED',plan_sha256=AA.digest(p),layout_sha256=AA.digest(l),rig_sha256={rigkey:W.sha(rig.read_bytes())},source_witness_sha256=AA.digest(w),geometry_sha256=AA.digest(g),calibration_sha256=AA.digest(cal),reach=w['reach'],actor=who,object=obj,ground_surface=ground,object_origin_in_holder_m=offset.tolist(),turn_target_xz=z[[0,2]].tolist(),clearance_m=.01,corridors={'hall':dict(polygon_xz=rect(-2,-2,2,2),source_ref='synthetic independently authored route')},excluded_regions={},sublegs=sub)
    return l,{rigkey:rig},g,cal,intent

from motion import worker as W
class Tests(unittest.TestCase):
    def test_actual_compared_source_order_to_calibrated_numeric_path(self):
        with tempfile.TemporaryDirectory() as d:
            for k in (0,1):
                text,r,p=fixture(k);w,why=LS.witness(p,'a02');self.assertIsNotNone(w,why);self.assertFalse(AP.supported_lift(p,'a02')[0]);self.assertFalse([x for x in X.check(p) if x['verdict']=='FAIL'])
                l,rigs,g,c,i=metrics(k,p,w,Path(d));out=M.author(p,l,rigs,g,c,i);self.assertFalse(out['production_eligible']);self.assertFalse(out['native_actor_accepted']);self.assertEqual(out['status'],'HOLD_NATIVE_ACTOR_TURN_UNPROVED')
                self.assertEqual([x['source_action'] for x in out['path']['sublegs']],[x['action'] for x in w['sublegs']]);self.assertEqual(out['absolute_native_i'],[w['sublegs'][0]['f'][0]*10,w['sublegs'][-1]['f'][1]*10])
                self.assertGreater(out['max_reference_torque_Nm'],0.);ref=AA.trajectory(out['path'],c,g);self.assertTrue(np.allclose(ref['R'][0],np.eye(3)))
                # Actual original source stage continues to refuse this new
                # diagnostic authoring intent; no hidden motion execution.
                stage=ST.from_plan(p,l);self.assertTrue(ST.problems(stage))
    def test_ambiguous_order_and_forged_source_refused(self):
        text,r,p=fixture(0)
        offline=planner.make(story.text_source(text),seconds=14,delivery_rates=(24,48,60));self.assertIsNone(LS.witness(offline,'a02')[0])
        for op in ('missing','during','quote','overlap','hand','target','unreviewed'):
            q=copy.deepcopy(p);turn=next(a for a in q['actions'] if a['verb']=='turn')
            if op=='missing':q['reader']['relations']=[x for x in q['reader']['relations'] if x['type']!='order']
            elif op=='during':next(x for x in q['reader']['relations'] if x['type']=='order')['relation']='during'
            elif op=='quote':next(x for x in q['reader']['relations'] if x['type']=='order')['span']=[1,6]
            elif op=='overlap':q['timing']['actions'][turn['id']]['f'][0]-=1
            elif op=='hand':next(a for a in q['actions'] if a['verb']=='carry')['hand']='Lhand'
            elif op=='target':turn['target']='cup'
            else:q['reader']['readers']=[]
            X.seal(q);self.assertIsNone(LS.witness(q,'a02')[0],op)
    def test_foreign_metric_calibration_and_route_refused(self):
        with tempfile.TemporaryDirectory() as d:
            _,_,p=fixture(0);w,_=LS.witness(p,'a02');l,rigs,g,c,i=metrics(0,p,w,Path(d))
            for op in ('wrongpin','reorder','yaw','gap','end','target','obstacle','rig','calibration'):
                q=copy.deepcopy(i);cal=copy.deepcopy(c)
                if op=='wrongpin':q['plan_sha256']='0'*64
                elif op=='reorder':q['sublegs'][0]['action']=q['sublegs'][1]['action']
                elif op=='yaw':q['sublegs'][1]['yaw_to_rad']+=.2
                elif op=='gap':q['sublegs'][1]['from_m'][0]+=.01
                elif op=='end':q['sublegs'][-1]['to_m'][2]+=.01
                elif op=='target':q['turn_target_xz']=[5.,5.]
                elif op=='obstacle':q['excluded_regions']['block']=dict(polygon_xz=rect(-.1,.1,.1,.2),source_ref='synthetic forbidden strip')
                elif op=='rig':q['rig_sha256']={k:'0'*64 for k in rigs}
                else:cal['mass_kg']*=2;q['calibration_sha256']=AA.digest(cal)
                with self.subTest(op=op),self.assertRaises(ValueError):M.author(p,l,rigs,g,cal,q)
if __name__=='__main__':unittest.main(verbosity=2)
