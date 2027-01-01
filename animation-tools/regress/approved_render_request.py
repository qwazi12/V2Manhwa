"""Exact guarded request shape tests; no media or actual source/approval."""
import sys,unittest,tempfile,json
from unittest.mock import patch
from types import SimpleNamespace
from pathlib import Path
R=Path(__file__).resolve().parents[1];sys.path[:0]=[str(R/'studio'),str(R)]
from render import request_production as A
import run
class Tests(unittest.TestCase):
    def test_guard_only_roles(self):
        roles={k:(None,dict(kind=v,draft=False)) for k,v in [('m','motion'),('c','camera'),('x','xsheet'),('p','picture-plan'),('d','asset-pack'),('w','prop-continuity-production')]}
        pick=['m','c','x','p','d'];self.assertEqual(A.roles(roles,pick,['w'])[1],'w')
        for chosen,guard in [(pick,[]),(pick+['w'],[]),(pick+['w'],['w'])]:
            with self.assertRaises(ValueError):A.roles(roles,chosen,guard)
        roles['w'][1]['draft']=True
        with self.assertRaises(ValueError):A.roles(roles,pick,['w'])
    def test_missing_draft_and_extra_guard_refused(self):
        pick=['m','c','x','p','d']
        base={k:(None,dict(kind=v,draft=False)) for k,v in [('m','motion'),('c','camera'),('x','xsheet'),('p','picture-plan'),('d','asset-pack'),('w','prop-continuity-production'),('other','data')]}
        with self.assertRaises(ValueError):A.roles(base,pick,['w','other'])
        for key in ('m','c','x','p','d','w'):
            saved=base[key][1].pop('draft')
            with self.assertRaises(ValueError):A.roles(base,pick,['w'])
            base[key][1]['draft']=saved
    def test_proof_exact_motion_camera_identity(self):
        from finish import production_cels as PC
        r=dict(movement='m',camera='c')
        rec={i:(None,dict(id=i,kind=kind,version=1,fp='a'*64,sha256='b'*64)) for i,kind in [('m','motion'),('c','camera'),('other','motion')]}
        packet=dict(roles={'motion':PC.pin(rec['m'][1]),'camera':PC.pin(rec['c'][1])})
        A.proof_identity(packet,rec,r)
        packet['roles']['motion']=PC.pin(rec['other'][1])
        with self.assertRaisesRegex(ValueError,'exact selected motion'):A.proof_identity(packet,rec,r)
        packet['roles']['motion']=PC.pin(rec['m'][1]);packet['roles']['camera']['sha256']='f'*64
        with self.assertRaisesRegex(ValueError,'exact selected camera'):A.proof_identity(packet,rec,r)
    def test_explicit_profile_legacy_worker_blocked_at_loader_and_gate(self):
        p=dict(name='fixture',render_mode='bloodshot',stages=[dict(id='rq',run=['{py}','render/request.py','build'],makes=[dict(id='rq',kind='renderrequest',path='rq.json')])])
        with tempfile.TemporaryDirectory() as d:
            f=Path(d)/'project.json';f.write_text(json.dumps(p))
            with self.assertRaises(run.Invalid) as err:run.load(f,Path(d)/'out')
            self.assertIn('independently guarded render request',str(err.exception))
        a=dict(version=1,fp='a'*64,sha256='b'*64,draft=False)
        c=SimpleNamespace(project=p,id='rq',m=SimpleNamespace(d={'artifacts':{'rq':a}}))
        with patch.object(A.RQ,'gate',return_value=[{'verdict':'PASS'}]):
            self.assertEqual(A.gate(c)[-1]['verdict'],'FAIL')
            p.pop('render_mode');self.assertEqual(A.gate(c),[{'verdict':'PASS'}])
    def test_unmarked_modern_actual_media_and_release_refused(self):
        from studio import run as R
        P={'name':'modern','stages':[{'id':'legacy','makes':[{'id':'rq','kind':'renderrequest'}]},{'id':'final','makes':[{'id':'film','kind':'film','path':'master.mov'}]}]}
        with tempfile.TemporaryDirectory() as d:
            f=Path(d)/'project.json';f.write_text(json.dumps(P))
            with patch.object(R,'load',return_value=(P,Path(d),Path(d)/'out')),patch.object(R,'_run',side_effect=AssertionError('execution')):
                rep,code=R.run(f,Path(d)/'out',approved_media=True,media_authorization={})
            self.assertEqual(code,3);self.assertIn('explicit guarded render profile',rep['release']['problems'][0]['detail'])
            self.assertIn('explicit guarded render profile',R.release_target(P,('film','master.mov'),R.PL.POLICY)['detail'])
    def test_legacy_draft_cannot_enter_approved_layout(self):
        from motion import layout_approved as LA
        from finish import production_cels as PC
        for a in ({'draft':True},{}):
            with patch.object(PC,'approved',side_effect=AssertionError('upstream authority')),self.assertRaisesRegex(ValueError,'draft ancestor'):
                LA.approved_inputs(None,None,{'plan':(None,a)},['plan'],[])
    def test_exact_coordinator_no_render(self):
        s=dict(id='request',department='render',run=['{py}',A.WORKER,A.MODE],inputs=['m','c','x','p','d'],guard_inputs=['w'],makes=[dict(id='rq',kind=A.KIND,path=A.PATH)])
        self.assertEqual(run.coordinator_mode(s),A.MODE);self.assertFalse(run.media_stage(s))
        s.pop('guard_inputs')
        with self.assertRaises(ValueError):run.coordinator_mode(s)
if __name__=='__main__':unittest.main(verbosity=2)
