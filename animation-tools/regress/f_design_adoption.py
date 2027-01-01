"""Only numeric/synthetic metadata controls; no images produced."""
import copy,sys,unittest
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT),str(ROOT/'studio'),str(ROOT/'character')]
from assets import design_adoption as D,design_returns as DR,design_dispatch as DD
from character import fixture as FX,sheet as SH
H='1'*64
def pin(i,kind='data',sha=H):return dict(id=i,kind=kind,version=1,fp='2'*64,sha256=sha)
def data():
    ent='synthetic:person';actor=D.stable_actor(ent);state='coat';source=[dict(panel='p1',crop_sha256=H)]
    roles=[f'turnaround:{v}' for v in SH.VIEWS]+[f'expression:{v}' for v in SH.HEAD]+[f'hand:{s}:{v}' for s in 'LR' for v in ('palm','back')]+[f'foot:{s}:{v}' for s in 'LR' for v in ('sole','profile')]
    jobs=[];items=[];observed=[]
    for n,role in enumerate(roles):
        j=dict(id='%064x'%(100+n),subject=dict(canonical_entity=ent,kind='character'),role=role,state=state,source_spans=source)
        raw=pin('raw-'+str(n),DD.RAW_KIND,'%064x'%(n+10));jobs.append(j);items.append(dict(job=j['id'],subject=j['subject'],role=role,state=state,raw=raw,measurement=dict(sha256=raw['sha256'],canvas=[640,640])))
        z=dict(role=role,job=j['id'],raw=raw,sources=[dict(panel='p1',sha256=H,region=[0,0,300,300])],inferred=False,reason='synthetic observed control')
        if role.startswith('turnaround:'):
            z.update(yaw={'front':0,'back':180,'side':90,'threequarter':45}[role.split(':')[1]],design_landmarks=dict(head_top=20,chin=90,shoulder=100,hip=250,knee=400,sole=600),view_landmarks={k:[100+n,120+n] for k in SH.VIEW_JOINTS})
        if role.startswith('hand:'):z.update(landmarks={k:[10+i,20+i] for i,k in enumerate(SH.HAND_MARKS)},pose='neutral')
        observed.append(z)
    b=FX.BODIES['tall'];G=dict(offsets=FX.offsets(b),widths=FX.widths(b),palette={'neutral':{k:list(v) for k,v in FX.COLOURS.items() if k!='collar'}},costume=[],asymmetric=[],uneven=[],symmetric_parts=[])
    for k in ('head','neck','torso','pelvis','upperarm','forearm','hand','thigh','shin','foot'):assert k in G['palette']['neutral']
    o=dict(format=D.OBS,pack=pin('pack',DR.PACK_KIND),job_set=pin('jobs',DD.JOB_KIND),canonical_entity=ent,actor=actor,state=state,version=1,level=1,calibration=dict(fact='height',height_m=b['height']),roles=observed,geometry=G,palette_samples=[dict(material=k,panel='p1',sha256=H,xy=[4,3],rgb=v) for k,v in G['palette']['neutral'].items()])
    p=dict(format=DR.PACK_FORMAT,job_set=o['job_set'],items=items,art_approved=False,production_release=False)
    facts=dict(facts=[dict(id='height',kind='fact',subject=ent,field='height-m',value=b['height'],spans=[dict(chapter=1,item='p1',sha256=H,at=None)])])
    return o,p,dict(jobs=jobs),facts

class Tests(unittest.TestCase):
    def test_exact_draft_recipe(self):
        o,p,j,f=data();d=D.recipe(o,p,j,f)
        self.assertEqual(d['actor'],D.stable_actor(o['canonical_entity']))
        self.assertEqual(d['character_sheet']['offsets'],o['geometry']['offsets'])
        self.assertEqual(len(d['bindings']),len(j['jobs']))
        self.assertNotIn('approval',d['character_sheet']);self.assertNotIn('approval',d['design_set']);self.assertFalse(d['art_approved'])
        self.assertEqual(d,D.recipe(o,p,j,f))
    def test_wrong_or_missing_geometry(self):
        for mut in (
            lambda o,p,j,f:o['geometry']['offsets'].pop('Lwrist'),
            lambda o,p,j,f:o['roles'][0]['view_landmarks'].pop('Lwrist'),
            lambda o,p,j,f:o['roles'][0]['raw'].update(sha256='9'*64),
            lambda o,p,j,f:o['palette_samples'][0].update(rgb=[0,0,0]),
            lambda o,p,j,f:f['facts'].clear(),
            lambda o,p,j,f:o.update(actor='wrong'),
            lambda o,p,j,f:o['roles'].pop(),
        ):
            o,p,j,f=data();mut(o,p,j,f)
            with self.assertRaises(ValueError):D.recipe(o,p,j,f)
    def test_inferred_view_remains_held(self):
        o,p,j,f=data();o['roles'][0]['inferred']=True
        d=D.recipe(o,p,j,f);self.assertTrue(d['holds']);self.assertFalse(d['art_approved'])
    def test_approval_cannot_change_draft_geometry(self):
        o,p,j,f=data();d=D.recipe(o,p,j,f);new=copy.deepcopy(d['design_set']);new['scale']=1.2;new['approval']={}
        with self.assertRaises(ValueError):D.recipe(o,p,j,f,approved_design_set=new)
if __name__=='__main__':unittest.main()
