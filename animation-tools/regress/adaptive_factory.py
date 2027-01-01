"""Actual generic factory adaptive author route, code/data only."""
import copy,json,sys,tempfile,unittest
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT/'regress'),str(ROOT/'studio'),str(ROOT)]
from f4_project_factory import Tests as Base
from motion import layout_author as LA,layout_author_record as LR,worker as W
from f6_motion_worker import runner,row,artifact
from manifest import Manifest
import policy as PL,gateset as GS
class Tests(unittest.TestCase):
    def fixture(self,k):
        b=Base();b.setUp();self.addCleanup(b.doCleanups)
        h,s=b.fixture(k);old=s.pop('metric_constraints');c=json.loads(Path(old['path']).read_text())
        K=dict(format=LA.FORMAT,source='reusable numeric set geometry from independent fixture',clearance_m=c['clearance_m'],objects=c['objects'],surfaces=c['surfaces'],anchors=c['anchors'],routes=c['routes'],default_facing={'spawn':{'bearing_deg':0}},action_bindings=c['action_constraints'])
        props=dict(format='metric-prop-geometry-1',props={p:{k:v for k,v in a.items() if k!='anchor'} for p,a in c['props'].items()})
        roster=dict(format=LR.FORMAT,bindings={w:a['skeleton'] for w,a in c['actors'].items()},rig_sha256={k:v['rig']['sha256'] for k,v in s['skeletons'].items()})
        def put(k,v):
            d=h/(k+'.json');d.write_bytes(W.canon(v));return dict(path=str(d),sha256=W.sha(d.read_bytes()))
        s['adaptive_layout']={k:put(k,v) for k,v in [('kit',K),('props',props),('rig_bindings',roster)]}
        return b,h,s
    def test_actual_generic_author_stage(self):
        for k in (0,1):
            b,h,s=self.fixture(k);r=b.build(h,s);proj=r['project'];n=next(i for i,x in enumerate(proj['stages']) if x['id']=='layout');proj['stages']=proj['stages'][:n+1]
            p,out=b.load(h,r);proc,report,m=runner(p,out)
            for sid in ('adaptive-constraints','layout'):
                self.assertIn(row(report,sid)['state'],('CURRENT','RAN'),(sid,row(report,sid),proc.stdout[-1500:],proc.stderr[-1500:]))
            self.assertEqual(row(report,'adaptive-constraints')['gates']['constraints']['author'],'PASS')
            self.assertEqual(row(report,'layout')['gates']['metric-layout']['layout'],'PASS')
            self.assertTrue(report['release']['blocked'] and m['artifacts']['constraints']['draft'])
            self.assertEqual(artifact(out,m,'adaptive-layout-proof'),artifact(out,m,'metric-layout'))
    def test_guard_or_foreign_rig_refused(self):
        b,h,s=self.fixture(0);d=Path(s['adaptive_layout']['rig_bindings']['path']);r=json.loads(d.read_text());r['rig_sha256']={k:'0'*64 for k in r['rig_sha256']};d.write_bytes(W.canon(r));s['adaptive_layout']['rig_bindings']['sha256']=W.sha(d.read_bytes())
        with self.assertRaisesRegex(ValueError,'binding differs'):b.build(h,s)
        # Actual registered gate cannot obtain a selected role through guard.
        b,h,s=self.fixture(1);r=b.build(h,s);proj=r['project'];n=next(i for i,x in enumerate(proj['stages']) if x['id']=='adaptive-constraints');proj['stages']=proj['stages'][:n+1];p,out=b.load(h,r);_,rep,data=runner(p,out)
        self.assertEqual(row(rep,'adaptive-constraints')['gates']['constraints']['author'],'PASS')
        m=Manifest(out/'manifest.json',project=proj['name']);a=m.d['artifacts']['constraints'];parents=[v['id'] for v in a['parents']]
        ri=next(i for i in parents if i.endswith('rig_bindings.json'));m.register('constraints','adaptive-constraints',a['path'],parents=[i for i in parents if i!=ri],guard_parents=[ri],draft=True)
        self.assertEqual(GS.run_gates(m,'constraints',PL.POLICY,GS.Ctx(ROOT,proj,m.file('constraints'),m=m,id='constraints'))['author'],'FAIL')
if __name__=='__main__':unittest.main(verbosity=2)
