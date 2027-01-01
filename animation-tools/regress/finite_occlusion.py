"""Finite original world numeric controls, no images or real signatures."""
import copy,sys,unittest
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT),str(ROOT/'regress'),str(ROOT/'studio')]
import render.native_raster_worker
import numpy as np
from e3_backgrounds import Fixtures,mat
from world import finite_occlusion as F,background_plan as B,environment_art_jobs as J
H='a'*64

def fixture(k):
    f=Fixtures('/tmp',None)
    if k:
        # Different scene: raised ramp, slanted canopy, near-camera opaque
        # wall segment. No box approximations or moving prop.
        f.m['objects']=[dict(id=x,static=True,transforms=[dict(p=[0,0,0],q=[1,0,0,0])]) for x in ('ramp','canopy','screen')]
        f.m['surfaces']=[
            dict(id='slope',object='ramp',material='earth',local=[[-2,-1,-2],[2,-1,-2],[2,0,2],[-2,0,2]]),
            dict(id='overhang',object='canopy',material='wood',local=[[-1.5,-.4,1],[1.5,-.4,2.5],[1.5,1.2,2.5],[-1.5,1.2,1]]),
            dict(id='angle',object='screen',material='cloth',local=[[-.8,-.7,3.5],[.8,-.7,4.1],[.8,.7,4.1],[-.8,.7,3.5]])]
        f.l['scene']='mountain';f.l['locations'][0].update(id='shelter',palette={'earth':[65,50,35],'wood':[90,80,70],'cloth':[180,170,150]})
        f.l['objects']=[dict(id=x['id'],role='set-static',location='shelter') for x in f.m['objects']]
        f.l['surface_materials']={s['id']:s['material'] for s in f.m['surfaces']};f.l['anchors']=[]
        f.l['shots']=[dict(id=s,location='shelter') for s in ('first','second')]
        f.c['samples']['second']=[dict(i=i,matrix=mat(-.45,5.)) for i in range(20,40)]
    ref=dict(id='original-numeric-source',version=1,sha256=H,fingerprint=H)
    values,_=J.SP.slots(f.l,40,{'first':[0,19],'second':[20,40]})
    proof=dict(ledger={},claims={p:dict(v,relation='engineering-assumption',evidence=dict(artifact=ref,unit='fixture')) for p,v in values.items()})
    pins={p:dict(ref,id=p) for p in ('motion','camera','picture-plan','background-layout')}
    stage=dict(things=[dict(id='cart',material='wood',shape={'width_m':.4})]);tracks=dict(props=[dict(id='cart',samples=[dict(i=i,state=dict(mode='free',owner=None,attachment=None,source='story')) for i in range(41)])])
    work=J.recipe(f.m,f.c,f.p,f.l,proof,pins,stage=stage if not k else None,tracks=tracks if not k else None)
    return f,pins,work

class Tests(unittest.TestCase):
    def test_two_exact_source_layouts(self):
        for k in (0,1):
            f,p,w=fixture(k);d=F.build(f.m,f.c,f.p,f.l,p,w)
            self.assertFalse(d['production_release']);self.assertEqual(d['rates'],['24','48','60'])
            self.assertEqual(sum(len(x['source_uses']) for x in d['frames']),22)
            self.assertEqual(len(d['frames']),16)
            L=B.Layout(f.m,f.l,f.p,f.c,B.MotionClock.from_motion(f.m),24,*f.p['size'])
            for frame in d['frames']:
                geo=L.geometry(frame['location'],frame['i']);cam=L.cams[frame['shot']][frame['i']]
                for r in frame['surfaces']:
                    if r['clipped_polygon_px'] is None:continue
                    self.assertAlmostEqual(sum(r['area_px2'].values()),F.area(np.array(r['clipped_polygon_px'])),places=5)
                    for piece in r['fragments']:
                        q=np.array(piece['polygon_px']).mean(0)
                        # Independent analytic metric plane/ray intersection;
                        # use native BG hit tests then native near threshold.
                        hits=[v for v in B.hits(cam,*q,geo) if v[0]>=F.NEAR-1e-8]
                        own=next(v for v in hits if v[1]==r['id'])
                        self.assertAlmostEqual(1/(np.r_[q,1.]@r['inverse_depth_coeff']),own[0],places=7)
                        if piece['status']=='visible':self.assertEqual(hits[0][1],r['id'])
                        elif piece['status']=='occluded':self.assertLess(hits[0][0],own[0])
            a,b=d['frames'][0],d['frames'][-1]
            self.assertEqual(set(a['object_ledger']),set(b['object_ledger']))
            if not k:
                def face(x,s):return next(r for r in x['surfaces'] if r['id']==s)
                self.assertEqual(face(b,'cartface')['status'],'OUTSIDE_OR_EDGE_ON')
                self.assertGreater(face(a,'wallface')['area_px2']['occluded'],0)
            else:
                self.assertEqual({r['id'] for r in a['surfaces']},{'slope','overhang','angle'})
                self.assertTrue(any(r['area_px2']['occluded']>0 for r in a['surfaces']))
            print('FINITE',k,len(d['frames']),sum(len(r['fragments']) for x in d['frames'] for r in x['surfaces']),flush=True)
    def test_near_clip_and_coplanar_tie(self):
        c=B.projection(mat(),32,20)
        q=[[-.2,-.2,3.7],[.2,-.2,4.1],[.2,.2,4.1],[-.2,.2,3.7]]
        a=F.project_face(c,q,32,20)
        self.assertIsNotNone(a);self.assertTrue(np.all(a['poly']>=-1e-8));self.assertTrue(np.all(a['poly']<=np.array([32,20])+1e-8));self.assertGreater(a['zmin'],0.)
        t=F.partition(a,[a]);self.assertTrue(all(s=='ambiguous' for s,_ in t))
        self.assertAlmostEqual(sum(F.area(x) for _,x in t),F.area(a['poly']))
        self.assertIsNone(F.project_face(c,[[v[0],v[1],5.] for v in q],32,20))
    def test_crossing_depth_planes(self):
        c=B.projection(mat(),32,20)
        def face(sign):
            return F.project_face(c,[[-1,-1,sign*.6],[1,-1,-sign*.6],[1,1,-sign*.6],[-1,1,sign*.6]],32,20)
        a,b=face(1),face(-1)
        p=F.partition(a,[b]);self.assertEqual(set(s for s,_ in p),{'visible','occluded','ambiguous'})
        self.assertAlmostEqual(sum(F.area(x) for _,x in p),F.area(a['poly']),places=6)
    def test_registered_sources(self):
        """Real manifest, stage writes, source grant and gate replays. Only
        upstream independent documentary review / gate standing simulated."""
        import tempfile,os,keys
        from unittest.mock import patch
        from manifest import Manifest
        from gateset import Ctx
        for k in (0,1):
            f,_,_=fixture(k)
            with tempfile.TemporaryDirectory() as t:
                base=Path(t).resolve();h=base/'project';h.mkdir();trust,sign=keys.make(base/'keys',{'fixture-owner':'owner'})
                m=Manifest(h/'manifest.json',project='original-finite-world',trust=trust)
                project=dict(name=m.project,stages=[])
                def put(id,kind,d,parents=(),draft=False):
                    q=h/(id+'.json');q.write_bytes(d if isinstance(d,bytes) else J.W.canon(d)+b'\n');m.register(id,kind,q.name,parents,draft=draft)
                    return Ctx(ROOT,project,q,m=m,id=id)
                put('original','data',dict(text='Disjoint original geometry fixture',case=k))
                put('source','story-source',dict(units=[dict(id='u',kind='text')]),['original'])
                st=dict(things=[dict(id='cart',material='wood',shape={'width_m':.4})]) if not k else dict(things=[])
                put('stage','stage',st,['source']);put('motion','motion',f.m,['stage'])
                put('camera','camera',f.c,['stage','motion']);put('picture','picture-plan',f.p,['motion','camera'])
                f.l['parents']={role:J.BC.G.pin(m.d['artifacts'][id]) for role,id in (('motion','motion'),('camera','camera'),('plan','picture'))}
                ledger=dict(format='world-source-evidence-1',context={'story':F.PC.pin(m.d['artifacts']['source']),'stage':F.PC.pin(m.d['artifacts']['stage'])},fixture_case=k)
                put('ledger','world-source-evidence',ledger,['source','stage','motion','camera','picture'])
                put('layout','background-layout',f.l,['motion','camera','picture','ledger'])
                if not k:
                    tracks=dict(hz=f.m['hz'],samples_n=f.m['samples_n'],inputs=dict(motion_sha256=J.W.sha(J.W.canon(f.m))),props=[dict(id='cart',samples=[dict(i=i,state=dict(mode='free',owner=None,attachment=None,source='story')) for i in range(41)])])
                    put('tracks','actor-state-tracks',tracks,['motion','stage'])
                m.source('DISPOSABLE numeric source fixture only',True,sign['fixture-owner'])
                vals,_=J.SP.slots(f.l,40,{'first':[0,19],'second':[20,40]})
                proof=dict(ledger=ledger,missing=[],claims={p:dict(v,relation='engineering-assumption',evidence=dict(artifact=F.PC.pin(m.d['artifacts']['original']),unit='u')) for p,v in vals.items()})
                work_ids=['layout','motion','camera','picture','ledger']+(['stage','tracks'] if not k else [])
                ids=['layout','motion','camera','picture','work']
                # Exact source proof is an explicit simulated upstream signoff
                # of this original fixture, not a production reviewer.
                with patch.object(F.PC,'approved'),patch.object(F.SP,'authored',return_value=proof):
                    live,c,rec=F.CW.selected_tree(m,ROOT,project,work_ids,[])
                    work=J.derive(live,c,rec,work_ids,[])
                    put('work',J.KIND,work,work_ids)
                    out=F.declaration('visibility')
                    project['stages'].append(dict(id='visibility-stage',diagnostic=True,run=['{py}',F.WORKER,F.KIND],inputs=ids,guard_inputs=[],makes=[out]))
                    p=h/'.staging'/('fixture-'+str(os.getpid()))/'visibility-1';p.mkdir(parents=True)
                    receipt=F.stage_metadata(m,ROOT,project,ids,[],p,out,code_only=False)
                    self.assertTrue(receipt['must_register_draft'])
                    original=(p/out['path']).read_bytes();cc=put('visibility',F.KIND,original,ids,draft=True)
                    self.assertEqual([r['verdict'] for r in F.gate(cc)],['PASS','NEEDS REVIEW'])
                    d=J.data({cc.id:(cc.file,m.d['artifacts'][cc.id])},cc.id)
                    self.assertTrue(all(j['actual_source_art_obligation_waived'] is False for f0 in d['frames'] for u in f0['source_uses'] for j in u['jobs']))
                    # Background source stays separately visible even where a
                    # prop occludes it in the complete scene composite.
                    if not k:
                        self.assertTrue(any(r['isolated_area_px2']['visible']>r['scene_area_px2']['visible'] for f0 in d['frames'] for u in f0['source_uses'] for j in u['jobs'] if j['role']=='background' for r in j['faces']))
                    bad=copy.deepcopy(d);bad['frames'][0]['surfaces'][0]['area_px2']['visible']+=1
                    cc=put('visibility',F.KIND,bad,ids,draft=True);self.assertEqual(F.gate(cc)[0]['verdict'],'FAIL')
                    cc=put('visibility',F.KIND,original,ids,draft=False);self.assertEqual(F.gate(cc)[0]['verdict'],'FAIL')
                    cc=put('visibility',F.KIND,original,ids,draft=True)
                    # Actual new current manifest motion version invalidates
                    # the old exact selected dependency edges.
                    mutated=copy.deepcopy(f.m);mutated['objects'][0]['transforms'][0]['p'][0]+=.1
                    put('motion','motion',mutated,['stage']);self.assertNotEqual(F.gate(cc)[0]['verdict'],'PASS')
    def test_code_only_scope(self):
        self.assertFalse(F.stage_metadata(None,None,None,[],[],None,None)['production_release'])
        with self.assertRaises(ValueError):F.stage_metadata(None,None,None,[],[],Path('/invalid'),None)
    def test_foreign_source_view_and_scope(self):
        f,p,w=fixture(1)
        for fault in ('pin','camera','surface','missing','claims','rate','duplicate','state','role'):
            z=copy.deepcopy(w)
            if fault=='pin':z['inputs']['motion']['version']+=1
            elif fault=='camera':z['jobs'][0]['scope']['camera'][0][3]+=1
            elif fault=='surface':z['jobs'][0]['scope']['surfaces'][0]['world_m'][0][0]+=1
            elif fault=='missing':z['jobs'].pop()
            elif fault=='claims':z['jobs'][0]['uses'][0]['source_claims_sha256']='fake'
            elif fault=='rate':z['jobs'][0]['uses'][0]['rate']='30'
            elif fault=='duplicate':z['jobs'].append(copy.deepcopy(z['jobs'][0]))
            elif fault=='state':z['jobs'][0]['scope']['state']['lighting']='different'
            elif fault=='role':z['jobs'][0]['scope']['role']='prop'
            # Rehash attacker edits: current semantic comparison, not just
            # an accidental stale self-digest, must refuse the packet.
            for j in z['jobs']:
                j['scope_sha256']=J.W.sha(J.W.canon(j['scope']))
                j['id']=J.W.sha(J.W.canon({k:v for k,v in j.items() if k!='id'}))
            z['uses_n']=sum(len(j['uses']) for j in z['jobs'])
            z['jobs_sha256']=J.W.sha(J.W.canon({k:v for k,v in z.items() if k!='jobs_sha256'}))
            with self.subTest(fault=fault),self.assertRaises(ValueError):F.build(f.m,f.c,f.p,f.l,p,z)
if __name__=='__main__':unittest.main(verbosity=2)
