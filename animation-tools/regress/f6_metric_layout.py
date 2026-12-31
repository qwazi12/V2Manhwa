"""Generic metric placement from synthetic *regions* (not coordinates per actor).
Two real offline story plans; approved/source metrics remain separate. No media.
"""
import copy,json,os,sys,tempfile,unittest,subprocess
from pathlib import Path
R=Path(__file__).resolve().parents[1];sys.path[:0]=[str(R/'motion'),str(R/'regress')]
import layout as G,worker as W
from f6_motion import fixture,numeric_skeleton,S,C,ST,MotionClock

def rect(x,z,w=.25,h=.25):return [[x-w,z-h],[x+w,z-h],[x+w,z+h],[x-w,z+h]]
def contract_fixture(k,root,source_text=None):
    P,_,_=fixture(k,source_text);raw=W.canon(P)+b'\n';who=P['characters'][0]['id'];sid=P['places'][0]['surfaces'][0]['id'];key='tall' if k==0 else 'small';path=Path(numeric_skeleton(root,key));sk=path.read_bytes();skd=json.loads(sk)
    # These are scene-design region extents and metric world surfaces, not an
    # authored per-character/prop placement or animation. Solver finds centres.
    anchors={'spawn':dict(surface=sid,polygon_xz=rect(0,0,.1,.1),role='entry',source='synthetic region'), 'route-end':dict(surface=sid,polygon_xz=rect(0,.4,.1,.1),role='exit',source='synthetic route region')}
    props={}
    for i,p in enumerate(P['props']):
        aid='prop-region-'+str(i);anchors[aid]=dict(surface=sid,polygon_xz=rect(2-i,3,.12,.12),role='prop placement',source='synthetic region')
        props[p['id']]=dict(shape=dict(kind='box',size=[.4,.8,.4] if i==0 else [.3,1.6,.3]),mass=dict(value=15 if i==0 else .5,source='synthetic metric'),anchor=aid,source='synthetic prop design')
    c=dict(format=G.CONTRACT,basis='rh-yup-m',unit='m',units=W.UNITS,plan_sha256=W.sha(raw),plan_semantic_sha256=P['plan_sha256'],source='synthetic independently declared metric regions and shapes',placement_policy='nearest-region-centroid',clearance_m=.05,
      objects=[dict(id='platform',static=True,p=[0,0,0],q=[1,0,0,0])],surfaces={sid:dict(object='platform',local=[[-6,0,-6],[-6,0,6],[6,0,6],[6,0,-6]],friction=dict(value=.8,source='synthetic material'),source='synthetic finite floor')},anchors=anchors,
      actors={who:dict(skeleton=key,skeleton_sha256=W.sha(sk),character_id=skd['character'],anchor='spawn',facing=dict(toward='route-end'),source='synthetic role binding')},props=props,relations=[],routes={P['places'][0]['id']:dict(goal_anchor='route-end',source='synthetic declared route')} if k==0 else {},action_constraints={})
    return P,raw,c,{key:sk},{key:str(path)}

class MetricTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp=tempfile.TemporaryDirectory(prefix='metric-region-fixtures-');cls.root=Path(cls.tmp.name);cls.controls=[]
        for k in range(2):
            P,raw,c,skeletons,paths=contract_fixture(k,cls.root);out=G.generate(raw,c,skeletons);stage=ST.from_plan(P,out['layout']);print('generated metric story',k,flush=True);M,Cam,ref=S.solve_bundle(stage,paths)
            if M is None:raise AssertionError(f'generated layout story {k} refused {ref}')
            cls.controls.append((P,raw,c,skeletons,paths,out,stage,M,Cam))
    @classmethod
    def tearDownClass(cls):cls.tmp.cleanup()
    def test_two_generically_placed_stories_solve(self):
        for k,(P,raw,c,ss,paths,o,stage,M,Cam) in enumerate(self.controls):
            with self.subTest(k=k):
                self.assertFalse(stage['unresolved']);self.assertTrue(stage['declared']);self.assertEqual(o['plan_sha256'],W.sha(raw));self.assertIn('derived engineering',o['source']);self.assertEqual(o,G.generate(raw,c,ss));self.assertEqual(M['samples_n'],721);self.assertEqual(sum(len(x) for x in Cam['samples'].values()),720)
                for f in (24,48,60):self.assertEqual(len(MotionClock.from_motion(M).full_export(f)),f*3)
    def test_derived_route_and_prop_centres(self):
        P,raw,c,ss,paths,o,stage,M,Cam=self.controls[0];who=P['characters'][0]['id'];self.assertAlmostEqual(o['layout']['people'][who]['at'][0],0,places=8);self.assertAlmostEqual(o['layout']['people'][who]['facing'],0,places=8)
        self.assertEqual(o['layout']['requests'][P['actions'][0]['id']]['target']['place'],[0.,.4]);self.assertTrue(any('derived from registered goal region' in d['reason'] for d in o['layout']['declared']))
        P,raw,c,ss,paths,o,stage,M,Cam=self.controls[1];self.assertEqual(set(o['layout']['things']),{p['id'] for p in P['props']});self.assertTrue(all('at' in p for p in o['layout']['things'].values()))
    def test_region_translation_changes_geometry_without_story_code(self):
        P,raw,c,ss,paths,o,stage,M,Cam=self.controls[0];c=copy.deepcopy(c)
        for a in c['anchors'].values():a['polygon_xz']=[[x+1.25,z+.7] for x,z in a['polygon_xz']]
        n=G.generate(raw,c,ss);who=P['characters'][0]['id'];p=n['layout']['people'][who]['at'];q=n['layout']['requests'][P['actions'][0]['id']]['target']['place']
        self.assertAlmostEqual(p[0],1.25);self.assertAlmostEqual(p[1],.7);self.assertAlmostEqual(q[0],1.25);self.assertAlmostEqual(q[1],1.1)
    def test_missing_metrics_unknown_units_hash_and_ambiguous_facing(self):
        P,raw,c,ss,*_=self.controls[0];who=P['characters'][0]['id']
        for tag in ('route','anchor','units','seal','skeleton','facing','friction','bad_floor'):
            C=copy.deepcopy(c);S=copy.deepcopy(ss)
            if tag=='route':C['routes']={}
            elif tag=='anchor':C['actors'][who]['anchor']='nope'
            elif tag=='units':C['units']['position']='cm'
            elif tag=='seal':C['plan_sha256']='0'*64
            elif tag=='skeleton':S={}
            elif tag=='facing':C['actors'][who]['facing']={'toward':'spawn'}
            elif tag=='friction':C['surfaces'][next(iter(C['surfaces']))]['friction']['value']=None
            else:C['surfaces'][next(iter(C['surfaces']))]['local']=[[0,0,0],[0,0,1],[1,0,1],[1,0,0]]
            with self.subTest(tag=tag),self.assertRaises((G.Refused,W.Refused)):G.generate(raw,C,S)
    def test_overlap_refused_without_explicit_relation_and_solved_with(self):
        floor=dict(G.polygon(rect(0,0,4,4),'floor'),y=0.);region=dict(G.polygon(rect(0,0,2,2),'region'),surface='floor');items={w:dict(anchor='shared',radius=.4,height=1.7) for w in ('a','b')}
        with self.assertRaises(G.ReviewRequired):G.placement(items,[],{'floor':floor},{'shared':region},.1)
        pos=G.placement(items,[dict(a='a',b='b',axis_xz=[1,0],min_gap_m=.1)],{'floor':floor},{'shared':region},.1)
        self.assertGreaterEqual(pos['b'][0]-pos['a'][0],.9-1e-8)
    def test_actual_runner_generated_layout_to_motion_bundle(self):
        # Real runner, raw layout candidate followed by physical diagnostic
        # worker. Typed skeleton here is explicitly unapproved numeric fixture.
        from f6_motion_worker import runner,row,artifact,MODEL,SKEL,MOTION
        d=self.root/'generated-run';d.mkdir();P,raw,c,ss,paths,*_=self.controls[0];(d/'plan.json').write_bytes(raw);(d/'constraints.json').write_bytes(W.canon(c)+b'\n');(d/'source-rig.json').write_bytes(ss['tall']);script=d/'fixture_copy.py';script.write_text('import sys\nfrom pathlib import Path\np=Path(sys.argv[2]);p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(Path(sys.argv[1]).read_bytes())\n')
        stages=[dict(id='sources',files=[str(d/'plan.json'),str(d/'constraints.json'),str(d/'source-rig.json'),str(W.MODEL)],kind='data'),dict(id='rig',needs=['sources'],diagnostic=True,run=['{py}',str(script),str(d/'source-rig.json'),'{stage}/rig/skeleton.json'],makes=[dict(id=SKEL,kind='skeleton',path='rig/skeleton.json')]),dict(id='layout',needs=['sources','rig'],diagnostic=True,run=['{py}','motion/layout.py','--inputs','{inputs}','--plan','src:plan.json','--constraints','src:constraints.json','--skeleton','tall='+SKEL,'--output','{stage}/layout','--diagnostic'],makes=[dict(id='generated-layout',kind='data',path='layout/layout.json'),dict(id='layout-evidence',kind='report',path='layout/receipt.json')]),dict(id='motion',needs=['sources','rig','layout'],diagnostic=True,run=['{py}','motion/worker.py','--mode','bundle','--inputs','{inputs}','--plan','src:plan.json','--layout','generated-layout','--skeleton','tall='+SKEL,'--model',MODEL,'--output','{stage}/bundle','--diagnostic'],makes=[dict(id=MOTION,kind='motion',path='bundle/motion.json'),dict(id='generated-camera',kind='camera',path='bundle/camera.json'),dict(id='motion-evidence',kind='report',path='bundle/receipt.json')])]
        p=d/'project.json';p.write_bytes(W.canon(dict(name='generated-metric-motion',fps=[24,48,60],source=dict(origin='synthetic diagnostic regions, no release'),stages=stages)));r,report,manifest=runner(p,d/'out')
        self.assertIn(row(report,'layout')['state'],('RAN','CURRENT'),(r.stdout[-2000:],r.stderr[-1000:]));self.assertIn(row(report,'motion')['state'],('RAN','CURRENT'),(r.stdout[-2000:],r.stderr[-1000:]));self.assertTrue(report['release']['blocked']);o=artifact(d/'out',manifest,'generated-layout');self.assertEqual(o,self.controls[0][5]);self.assertEqual(artifact(d/'out',manifest,MOTION)['samples_n'],721);self.assertTrue(manifest['artifacts'][MOTION]['draft'])
    def test_invalid_polygon_and_no_silent_clipping(self):
        with self.assertRaises(G.Refused):G.polygon([[0,0],[1,1],[0,1],[1,0]],'bowtie')
        P,raw,c,ss,*_=self.controls[0];c=copy.deepcopy(c);c['anchors']['spawn']['polygon_xz']=rect(10,0)
        with self.assertRaises(G.Refused):G.generate(raw,c,ss)

if __name__=='__main__':unittest.main(verbosity=2)
