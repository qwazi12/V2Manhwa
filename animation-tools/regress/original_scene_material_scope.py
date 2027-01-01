"""Actual two independently read original source scenes with literal material.
Explicit inert documentary metric/material data only; no real review/material
measurement, physical force, art, media or release approval.
"""
import copy,sys,tempfile,unittest
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT),str(ROOT/'studio'),str(ROOT/'regress')]
from plan import readings as RD,story,story_scene_assembly as SA
from regress.f5_source_plan_effects import entity,event
from regress.scene_local_metric import case
from regress.scene_intrinsic_binding import pin
from motion import scene_local_metric as LM,layout_requirements as Q,scene_runtime as RT,scene_ordinary_geometry as OG,worker as W

def source(k):
    a,b,c,d,ma,mb=('Nia','Sol','gallery','workshop','stone','wooden') if not k else ('Ivo','Uma','station','library','brick','wooden')
    text=f'In a {ma} {c}, {a} waits. In a {mb} {d}, {b} waits.'
    def rows(p):
        return [dict(entity(p+'room',1,'a '+ma+' '+c,'place',c),traits=[ma]),entity(p+'actor',1,a,'person',a),event(p+'wait',1,'waits','wait',p+'actor',places=[['in',p+'room']]),dict(entity(p+'otherroom',2,'a '+mb+' '+d,'place',d),traits=[mb]),entity(p+'otheractor',2,b,'person',b),event(p+'otherwait',2,'waits','wait',p+'otheractor',places=[['in',p+'otherroom']])]
    t='2027-01-01T06:00:00Z';reg=RD.new_register(text);raw=[W.canon(dict(format=RD.FORMAT,reader='fixture-'+p,kind='person',recorded_as='live',made_at=t,source_sha256=W.sha(text.encode()),records=rows(p))) for p in ('a','b')]
    for x in raw:RD.register(reg,x,text,t)
    return text,story.text_source(text,'typed story'),RD.compare(text,raw,reg)['reading']

class Tests(unittest.TestCase):
    def test_two_named_material_current_local_stage(self):
        with tempfile.TemporaryDirectory() as t:
            for n in (0,1):
                h=Path(t)/str(n);h.mkdir();text,S,R=source(n);a=case(text,h,scene_index=n,source_pair=(S,R));scene=SA.compile(S,R)['scenes'][n];P=scene['plan']
                for x in P['actions']:
                    i,j=P['timing']['actions'][x['id']]['f'];a[4]['action_bindings'][x['id']]=dict(source='explicit synthetic idle phases',motion_phases={'breathe':[10*i,10*j]})
                fields=[];vals={}
                for role,obj in [('kit',a[4]),('bindings',a[5]),('props',a[6])]:
                    for path,v in LM.LA.leaves(obj):
                        m=role+path;vals[m]=v;fields.append(dict(role=role,path=path,calibration='cal',measurement=m))
                a[8]['fields']=fields;a[9]['cal']['values']=vals
                self.assertRaises(Q.Hold,LM.numeric,*a)
                place=P['places'][0];face=place['surfaces'][0];sid=face['id'];kit=a[4];g=kit['surfaces'][sid];obj=next(o for o in kit['objects'] if o['id']==g['object'])
                want=Q.request(W.canon(scene['source']),W.canon(P));fact=next(x for r in want['roles'] if r['id']==place['id'] for x in r['source_facts'] if x['field']=='material')
                d=dict(format=Q.MATERIAL_DOC,scene_intent=a[3]['intent'],plan_sha256=P['plan_sha256'],kit_sha256=Q.sha(kit),faces=[dict(surface=sid,material=face['material'],geometry_sha256=Q.sha(dict(surface=sid,polygon=g['local'],object=obj)),method='calibrated-material-reference',reference_locator='explicit inert documentary fixture, no real material measurement',source_facts=[dict(role=place['id'],source=fact['source'])])])
                def input(doc):
                    b=W.canon(doc)+b'\n';return b,pin('material-doc','data',W.sha(b))
                a[3]['environment_materials']='material-doc';z=LM.numeric(*a,material_document=input(d));m=LM.stage_materials(z);self.assertEqual(m[sid]['id'],face['material']);self.assertEqual(m[sid]['sha256'],input(d)[1]['sha256'])
                sf=next(x for x in z['stage']['surfaces'] if x['id']==sid);self.assertEqual(sf['material_source'],m[sid]);self.assertEqual(sf['friction'],g['friction'])
                self.assertFalse(z['physical_state_verified']);self.assertFalse(z['production_release'])
                w=a[2];wp=pin('work',RT.M.KIND);met=dict(format=LM.AR,authority='CURRENT_SIGNED_LOCAL_DOCUMENTARY_NUMERIC_SCOPE_ONLY',work=wp,source_event=w['source_event'],proof=z,physical_state_verified=False,physical_support_verified=False,production_release=False)
                mp=pin('metric',LM.RETURN,W.sha(W.canon(met)+b'\n'));rr=RT.source_plan(S,R,w,wp,met,mp);p0=dict(format=RT.rules(RT.PLAN),authority='CURRENT_SIGNED_SOURCE_LOCAL_RUNTIME_PLAN_ONLY',scope=rr,production_release=False,physical_state_verified=False);pp=pin('runtime',RT.PLAN,W.sha(W.canon(p0)+b'\n'))
                st=RT.numeric_stage(p0,pp,met,mp);self.assertEqual(st['stage'],z['stage']);self.assertEqual(OG.stage_scope(W.canon(P),p0,pp,met,mp,z['layout'],st),z['stage'])
                from motion import scene_runtime_motion as N
                sp=pin('stage',RT.STAGE,W.sha(W.canon(st)+b'\n'));native=N.scope(p0,pp,st,sp,met,mp,a[7],W.MODEL.read_bytes())
                self.assertEqual(native['status'],'NUMERIC_CANDIDATE',native.get('refusals'));self.assertEqual(next(x for x in native['motion']['surfaces'] if x['id']==sid)['material_source'],m[sid]);self.assertFalse(native['physical_state_verified'])

                for which in ('material','face','quote','geometry','method','scene','missing'):
                    bad=copy.deepcopy(d);r0=bad['faces'][0]
                    if which=='material':r0['material']='glass'
                    elif which=='face':r0['surface']='foreign'
                    elif which=='quote':r0['source_facts'][0]['source']['unit']='wrong'
                    elif which=='geometry':r0['geometry_sha256']='0'*64
                    elif which=='method':r0['method']='source-label-only'
                    elif which=='scene':bad['scene_intent']['scene']='foreign'
                    else:bad['faces']=[]
                    self.assertRaises(ValueError,LM.numeric,*a,material_document=input(bad))
                self.assertRaises(ValueError,LM.numeric,*a,material_document=(input(d)[0]+b' ',input(d)[1]))
                self.assertRaises(ValueError,LM.numeric,*a)
if __name__=='__main__':unittest.main()
