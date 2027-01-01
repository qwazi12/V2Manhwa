"""Data-only worker controls. No artwork/readback/codec/provider or real
owner signatures. Hypothetical pure recipe controls are not live approval."""
import copy,os,sys,tempfile,unittest
from pathlib import Path
R=Path(__file__).resolve().parents[1];sys.path[:0]=[str(R),str(R/'studio'),str(R/'regress')]
from finish import production_cel_worker as W,production_cels as PC
from regress.production_cels import data,pin
from manifest import Manifest
from unittest.mock import patch
H='1'*64;H2='2'*64
def fixture():
    _,_,_,o,x,*_=data();j=o['jobs'][0];a=dict(pin('cel',PC.CEL_KIND),draft=False,draws=dict(actor=j['actor'],side=j['side'],part=j['part'],item=j['id']),shot=j['shot'],frames=[j['i'],j['i']+1])
    m=dict(decoded_bgra_sha256=H,visible_pixels=5)
    return o,x['job_set'],{j['id']:(j,a,m,None)}
class Tests(unittest.TestCase):
    def test_return_pure(self):
        o,p,r=fixture();v=W.return_document(o,p,r)
        self.assertEqual(v['job_set'],p);self.assertEqual(len(v['returns']),1);self.assertFalse(v['art_approved']);self.assertFalse(v['production_release'])
    def test_return_missing(self):
        o,p,r=fixture()
        with self.assertRaisesRegex(ValueError,'complete'):W.return_document(o,p,{})
    def test_wrong_role(self):
        for k,v in [('draft',True),('frames',[1,2]),('kind','cel-candidate')]:
            o,p,r=fixture();next(iter(r.values()))[1][k]=v
            with self.assertRaises(ValueError):W.return_document(o,p,r)
    def test_missing_visible(self):
        o,p,r=fixture();next(iter(r.values()))[2]['visible_pixels']=0
        with self.assertRaisesRegex(ValueError,'missing visible'):W.return_document(o,p,r)
    def test_wrong_job_actor(self):
        o,p,r=fixture();j,a,m,f=next(iter(r.values()));r[j['id']]=(dict(j,actor='other'),a,m,f)
        with self.assertRaisesRegex(ValueError,'foreign returned job'):W.return_document(o,p,r)
    def test_code_only_not_artifact(self):
        with patch.object(W,'selected_tree',side_effect=AssertionError('preview may not access selected records')):
            for fn in (W.run_jobs,W.run_returns):
                v=fn(None,None,None,[])
                self.assertEqual(v['format'],'production-cel-worker-preview-1');self.assertFalse(v['production_eligible'])
                with self.assertRaisesRegex(ValueError,'cannot target'):fn(None,None,None,[],output=Path('/tmp/unapproved'))
    def test_attempt_path(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d).resolve();m=Manifest(root/'manifest.json',project='original')
            good=root/'.staging'/f'run-{os.getpid()}'/'jobs-1';good.mkdir(parents=True)
            self.assertEqual(W.attempt_folder(m,good),good)
            wrong=root/'.staging'/'run-0'/'jobs-1';wrong.mkdir(parents=True)
            outside=root/'other-1';outside.mkdir()
            for p in (wrong,outside):
                with self.assertRaises(ValueError):W.attempt_folder(m,p)
            symlink=good.parent/'other-2';symlink.symlink_to(good)
            with self.assertRaises(ValueError):W.attempt_folder(m,symlink)
            (good/'existing').write_text('{}')
            with self.assertRaisesRegex(ValueError,'empty'):W.attempt_folder(m,good)
    def test_actual_unsigned_source_refused(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d).resolve();m=Manifest(root/'manifest.json',project='original');p=root/'input.json';p.write_text('{}');m.register('in','data','input.json')
            dest=root/'.staging'/f'run-{os.getpid()}'/'jobs-1';dest.mkdir(parents=True)
            with self.assertRaises((ValueError,PC.Hold)):W.run_jobs(m,R,{'name':'original'},['in'],output=dest,code_only=False)
            self.assertEqual(list(dest.iterdir()),[]);self.assertNotIn('production-cel-job-set',[a['kind'] for a in m.d['artifacts'].values()])
    def test_actual_guard_role_refused(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d).resolve();m=Manifest(root/'manifest.json',project='original')
            for k in ('jobs','cel'):(root/(k+'.json')).write_text('{}')
            m.register('jobs',PC.JOB_KIND,'jobs.json');m.register('cel',PC.CEL_KIND,'cel.json',draft=True)
            dest=root/'.staging'/f'run-{os.getpid()}'/'returns-1';dest.mkdir(parents=True)
            with self.assertRaisesRegex(ValueError,'draft/diagnostic'):W.run_returns(m,R,{'name':'original'},['jobs'],['cel'],output=dest,code_only=False)
            self.assertEqual(list(dest.iterdir()),[])
    def test_atomic_metadata_no_register_mock(self):
        # Explicit mocked upstream witness/recipe, only plumbing. This
        # temporary output is not registered, signed or sent to real gate.
        with tempfile.TemporaryDirectory() as d:
            root=Path(d).resolve();m=Manifest(root/'manifest.json',project='original');dest=root/'.staging'/f'run-{os.getpid()}'/'jobs-1';dest.mkdir(parents=True)
            rec={'x':(root/'dummy',dict(pin('x','data'),draft=False))}
            _,_,_,doc,_,*_=data();doc=copy.deepcopy(doc);doc['selected_inputs']=[PC.pin(rec['x'][1])];doc['guard_inputs']=[]
            with patch.object(W,'selected_tree',return_value=(m,None,rec)),patch.object(W,'snapshot_same',return_value=m),patch.object(W.PC,'prepare',return_value=doc):
                r=W.run_jobs(m,R,{'name':'original'},['x'],output=dest,code_only=False)
                self.assertEqual(r['output']['sha256'],W.MW.sha((dest/W.JOBS_FILE).read_bytes()))
                self.assertTrue(r['requires_existing_pc_gate']);self.assertFalse(r['provider_authorized'])
                with self.assertRaisesRegex(ValueError,'empty'):W.run_jobs(m,R,{'name':'original'},['x'],output=dest,code_only=False)
            self.assertEqual(m.d['artifacts'],{})
    def test_changed_approval_after_stage_no_output(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d).resolve();m=Manifest(root/'manifest.json',project='original');dest=root/'.staging'/f'run-{os.getpid()}'/'jobs-1';dest.mkdir(parents=True)
            rec={'x':(root/'dummy',dict(pin('x','data'),draft=False))}
            _,_,_,doc,_,*_=data();doc=copy.deepcopy(doc);doc['selected_inputs']=[PC.pin(rec['x'][1])];doc['guard_inputs']=[]
            with patch.object(W,'selected_tree',return_value=(m,None,rec)),patch.object(W,'snapshot_same',side_effect=[m,W.Invalid('source revoked')]),patch.object(W.PC,'prepare',return_value=doc):
                with self.assertRaisesRegex(ValueError,'revoked'):W.run_jobs(m,R,{'name':'original'},['x'],output=dest,code_only=False)
            self.assertEqual(list(dest.iterdir()),[])
if __name__=='__main__':unittest.main()
