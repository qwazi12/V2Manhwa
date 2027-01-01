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
    def test_native_source_reaction_guard_scope(self):
        from studio import production_contract as C
        from finish import production_cels as PC
        from motion import worker as W
        for src in ('typed-text','chapter-package'):
            for render in ('bloodshot','optical','ordinary-prop'):
                req=C.requirements(src,'wordless',['guard','clerk'],[24,48,60],character_mode='native-generated',render_mode=render)
                self.assertIn('source-reaction-scope',req['render-request'].guard_direct)
                self.assertIn('actor-tracks',req['source-reaction-scope'].direct)
        with tempfile.TemporaryDirectory() as td:
            p=Path(td);kinds={'m':'motion','j':'approved-native-state-join','f':'source-performance-requirements','plan':'plan-2','source':'story-source','read':'story-reading','stage':'stage','ap':'actor-state-plan','at':'actor-state-tracks','vis':'actor-visibility','intent':'audio-intent','rs':'source-reaction-scope','c':'camera','x':'xsheet','p':'picture-plan','d':'asset-pack','w':'prop-continuity-production'}
            rec={i:(p/(i+'.json'),dict(id=i,kind=k,version=1,fp='a'*64,sha256='b'*64,draft=False)) for i,k in kinds.items()}
            def pin(i):return PC.pin(rec[i][1])
            jr={'plan':'plan','source':'source','reading':'read','stage':'stage','motion':'m','actor-plan':'ap','actor-tracks':'at','visibility':'vis'}
            pr={'plan-2':'plan','story-source':'source','story-reading':'read','audio-intent':'intent'}
            rec['j'][0].write_bytes(W.canon(dict(roles={k:pin(i) for k,i in jr.items()},current_source_event='fixture-source')));rec['f'][0].write_bytes(W.canon(dict(inputs={k:pin(i) for k,i in pr.items()})))
            roles={**pr,'stage':'stage','motion':'m','actor-state-plan':'ap','actor-state-tracks':'at','actor-visibility':'vis','source-performance-requirements':'f'}
            d=dict(roles={k:pin(i) for k,i in roles.items()},source_event='fixture-source',holds=[],actual_perception_approved=False,actual_visual_audio_approved=False,production_release=False)
            r=dict(movement='m');A.reaction_identity(d,rec,r,'j','f')
            self.assertEqual(A.roles(rec,['m','c','x','p','d'],['w','j','f','rs'])[1],'w')
            with self.assertRaises(ValueError):A.roles(rec,['m','c','x','p','d','rs'],['w','j','f'])
            import copy
            for field in ('motion','actor-state-tracks','story-reading','audio-intent','source-performance-requirements'):
                bad=copy.deepcopy(d);bad['roles'][field]['id']='foreign'
                with self.assertRaises(ValueError):A.reaction_identity(bad,rec,r,'j','f')
            for patch in ({'holds':[{'id':'unresolved-reaction'}]},{'source_event':'stale'},{'actual_perception_approved':True},{'actual_visual_audio_approved':True}):
                with self.assertRaises(ValueError):A.reaction_identity(dict(d,**patch),rec,r,'j','f')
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
