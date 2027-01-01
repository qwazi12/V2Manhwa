"""Actual source-derived native numerical environment author input controls."""
import copy,os,sys,tempfile,unittest
from pathlib import Path
from unittest.mock import patch
ROOT=Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT),str(ROOT/'studio'),str(ROOT/'regress')]
from regress.f6_motion import fixture,numeric_skeleton,S
from world import environment_layout_seed as E,native_layout_authoring as NLA
from manifest import Manifest
from gateset import Ctx
import keys

class Tests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp=tempfile.TemporaryDirectory();base=Path(cls.tmp.name);rigs={k:numeric_skeleton(base,k) for k in ('small','tall')};cls.scenes=[]
        for k in (0,1):
            P,_,St=fixture(k);M,C,why=S.solve_bundle(St,rigs,width=160,height=120);assert M is not None and C is not None,why
            # Native picture-plan's exact source clock and camera metadata
            # only: no rasterized depth picture or actual art is supplied.
            Pic=dict(format='picture-plan-2',size=[160,120],fps=[24,48,60],shots=[dict(id=q['id'],i=q['i']) for q in C['shots']])
            cls.scenes.append((P,St,M,C,Pic))
    @classmethod
    def tearDownClass(cls):cls.tmp.cleanup()

    def test_two_registered_native_sources(self):
        for k,(P,St,M,C,Pic) in enumerate(self.scenes):
            with tempfile.TemporaryDirectory() as t:
                b=Path(t).resolve();home=b/'project';home.mkdir();trust,sign=keys.make(b/'keys',{'fixture-owner':'owner'})
                m=Manifest(home/'manifest.json',project='environment-seed-number-'+str(k),trust=trust);project=dict(name=m.project,stages=[])
                def put(i,kind,d,parents=(),draft=False):
                    f=home/(i+'.json');f.write_bytes(d if type(d) is bytes else E.W.canon(d)+b'\n');m.register(i,kind,f.name,parents=parents,draft=draft);return Ctx(ROOT,project,f,m=m,id=i)
                put('story','story-source',P['source']);put('plan','plan-2',P,['story']);put('source-record','original-story-source-record',dict(format='original-story-source-record-1',fixture='synthetic source scope, not real approval'),['story','plan'])
                put('stage','stage',St,['plan']);put('motion','motion',M,['stage']);put('camera','camera',C,['motion','stage']);put('picture','picture-plan',Pic,['motion','camera']);put('directives','world-directives',dict(format='world-directives-1',fixture='unreviewed fixture only'),['plan','stage'])
                source=['story','plan','stage','motion','camera','picture','directives','source-record'];m.source('DISPOSABLE original environment layout source fixture',True,sign['fixture-owner'])
                # Simulated upstream source standing only, never actual
                # art/geometry/material approval or owner layout response.
                with patch.object(E.PC,'approved'):
                    live,c,rec=E.CW.selected_tree(m,ROOT,project,source,[]);req=NLA.request(live,c,rec,source,[])
                    put('request',NLA.REQUEST,req,source)
                    o=E.declaration('seed');project['stages'].append(dict(id='seed-stage',run=['{py}',E.WORKER,E.KIND],diagnostic=True,inputs=['request'],makes=[o]))
                    out=home/'.staging'/('fixture-'+str(os.getpid()))/'seed-1';out.mkdir(parents=True)
                    from studio import run as RUN
                    self.assertEqual(RUN.coordinator_mode(project['stages'][-1]),E.KIND);self.assertFalse(RUN.media_stage(project['stages'][-1]))
                    receipt=RUN.coordinator_call(E.KIND,m,project,['request'],[],out,declared=o);self.assertTrue(receipt['must_register_draft'])
                    raw=(out/o['path']).read_bytes();c=put('seed',E.KIND,raw,['request'],True);d=E.NLA.CEL.read(c.file)
                    self.assertEqual([x['verdict'] for x in E.gate(c)],['PASS','NEEDS REVIEW'])
                    self.assertFalse(d['complete_layout']);self.assertIn('/scene',d['unresolved_field_paths']);self.assertEqual(d['authoring_template']['target_format'],E.B.LAYOUT);self.assertIsNone(d['authoring_template']['scene']);self.assertFalse(d['source_approval']);self.assertFalse(d['provider_authorized'])
                    self.assertEqual({r['id'] for r in d['objects']},{r['id'] for r in M['objects']});self.assertEqual({r['id'] for r in d['surfaces']},{r['id'] for r in M['surfaces']})
                    self.assertEqual({r['id'] for r in d['objects'] if r['role']=='prop'},set(M['things']))
                    self.assertEqual(sum(r['delivery_uses']['24'] for r in d['shots']),P['timing']['frames'])
                    self.assertTrue(all(r['sky_status']=='UNKNOWN_NOT_ABSENCE' and r['palette_rgb'] is None and r['weather'] is None and r['lighting'] is None for r in d['locations']))
                    if k==0:self.assertEqual(d['shots'][0]['location_candidate'],'corridor')
                    else:self.assertIsNone(d['shots'][0]['location_candidate']);self.assertEqual({r['id'] for r in d['objects'] if r['role']=='prop'},{'clock','counter'})
                    print('ENV SEED',k,len(d['objects']),len(d['surfaces']),len(d['anchor_candidates']),len(d['holds']),flush=True)
                    tampered=copy.deepcopy(d);tampered['locations'][0]['palette_rgb']={'invented':[1,2,3]};c=put('seed',E.KIND,tampered,['request'],True);self.assertEqual(E.gate(c)[0]['verdict'],'FAIL')
                    c=put('seed',E.KIND,raw,['request'],False);self.assertEqual(E.gate(c)[0]['verdict'],'FAIL')
                    c=put('seed',E.KIND,raw,['request'],True)
                    if k==0:
                        req['clock']['samples_n']+=1;put('request',NLA.REQUEST,req,source);self.assertEqual(E.gate(c)[0]['verdict'],'FAIL')
                    else:
                        m.source('DISPOSABLE fixture permission withdrawal',False,sign['fixture-owner']);self.assertFalse(m.source_ok());self.assertEqual(E.gate(c)[0]['verdict'],'NEEDS REVIEW')
                # Original fixture owner root absent/modified => source hold.

    def test_numeric_faults(self):
        for P,St,M,C,Pic in self.scenes:
            u={r['id']:r for r in P['source']['units']};first={i:0 for i in u}
            kw=dict(units=u,first=first,panel_sources={},request_pin={},request_sha256='a'*64,parents={})
            d=E.prepare(P,St,M,C,Pic,**kw);self.assertFalse(d['production_release'])
            for fault in ('foreign-stage','camera-gap','foreign-face','prop-omission','source-clock'):
                p,s,m,c,q=copy.deepcopy((P,St,M,C,Pic))
                if fault=='foreign-stage':s['source']['plan_sha256']='0'*64
                elif fault=='camera-gap':c['samples'][c['shots'][0]['id']].pop()
                elif fault=='foreign-face':m['surfaces'][0]['object']='foreign';c['parents']['motion_sha256']=E.digest(m)
                elif fault=='prop-omission':
                    if not m['things']:continue
                    m['things'].pop(next(iter(m['things'])));c['parents']['motion_sha256']=E.digest(m)
                else:q['shots'][0]['i'][0]+=1
                with self.subTest(fault=fault),self.assertRaises(ValueError):E.prepare(p,s,m,c,q,**kw)
        self.assertFalse(E.stage_metadata(None,None,None,[],[],None,None)['production_release'])
        with self.assertRaises(ValueError):E.stage_metadata(None,None,None,[],[],Path('/invalid'),None)
if __name__=='__main__':unittest.main(verbosity=2)
