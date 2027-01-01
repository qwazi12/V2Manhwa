"""Code-only private narrator review route, declaration and lineage refusal.
No actual audio file, media, key/signature, reviewer or renderer."""
import copy,sys,tempfile,unittest,json,datetime
from pathlib import Path
from unittest.mock import patch
ROOT=Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT),str(ROOT/'studio')]
from studio import run as RUN,department_graph as DG,studio_app as APP,media_authority as MA,policy as PL,lineage as L
from narration import scene_narration_review as N
import gateset as GS

class Tests(unittest.TestCase):
    def stage(self):
        return dict(id='review-stage',department='sound',run=['{py}',N.WORKER,N.MODE],diagnostic=True,inputs=['requirements','narration-source-audio:original'],guard_inputs=[],makes=[N.declaration('reviewed')])
    def test_private_mode_never_runs_data_only(self):
        st=self.stage();self.assertEqual(RUN.coordinator_mode(st),N.MODE);self.assertTrue(RUN.media_stage(st))
        self.assertIn(N.MODE,RUN.CODE_GUARD_MODES);self.assertIn(N.MODE,RUN.MEDIA_MODES);self.assertIn(N.MODE,RUN.PRIVATE_GATE_READ_MODES)
        self.assertEqual(DG.declaration(N.MODE,st['id'],{'output_id':'reviewed'}),(N.WORKER,'sound',st['makes']))
        self.assertIn(N.KIND,PL.POLICY['internal']);self.assertEqual(PL.POLICY['gates'][N.KIND],{N.KIND:N.RULES});self.assertEqual(PL.POLICY['human'][N.REVIEW],'reviewer');self.assertEqual(PL.POLICY['gates'][N.R.KIND][N.REVIEW],N.RULES)
        self.assertIs(GS.ROUTES[N.KIND][N.KIND][0],N.gate)
        doc=dict(stages=[st]);x=MA.roster(doc,[st['id']],RUN.coordinator_mode,RUN.MEDIA_MODES);self.assertEqual(x[0]['mode'],N.MODE)
        with self.assertRaisesRegex(APP.Held,'original narrator audio read requires exact signed private media scope'):APP.verify_data_graph(doc)
        for q in (dict(st,diagnostic=False),dict(st,inputs=['a','a']),dict(st,guard_inputs=['hidden']),dict(st,makes=[dict(st['makes'][0],path='forged.json')])):
            with self.assertRaises(ValueError):RUN.coordinator_mode(q)
            with self.assertRaises(ValueError):MA.roster({'stages':[q]},[q['id']],RUN.coordinator_mode,RUN.MEDIA_MODES)
        with patch.object(RUN,'_coordinator_call',side_effect=AssertionError('private runner invoked without owner authorization')):
            with self.assertRaisesRegex(ValueError,'code-only'):RUN.coordinator_call(N.MODE,None,doc,[],[],None,declared=st['makes'][0])
            with self.assertRaises(MA.Refused):RUN.coordinator_call(N.MODE,None,doc,[],[],None,declared=st['makes'][0],approved_media=True)
    def test_direct_runner_preflight_without_scope(self):
        # No original audio exists; a poisoned ordinary loader/runner proves
        # refusal occurs before source tree access, not downstream at media stage.
        with tempfile.TemporaryDirectory() as td:
            h=Path(td);path=h/'project.json';st=self.stage()
            p=dict(name='private-narrator-preflight',stages=[dict(id='audio',kind=N.AUDIO,files=[str(h/'ORIGINAL-NOT-READ.wav')]),st])
            path.write_text(json.dumps(p))
            forbidden=AssertionError('ordinary runner touched private source before authorization')
            with patch.object(RUN,'load',side_effect=forbidden),patch.object(RUN,'_run',side_effect=forbidden),patch.object(RUN,'Manifest',side_effect=forbidden):
                for kw in ({},{'approved_media':True},{'approved_media':True,'media_authorization':{}},{'approved_media':True,'media_authorization':{'payload':{}}}):
                    report,code=RUN.run(path,quiet=True,**kw)
                    self.assertEqual(code,3,report);self.assertTrue(report['release']['blocked']);self.assertEqual(report['stages'],[])
            # Unscoped legacy metadata graph is not affected. The sentinel
            # proves it reaches the same pre-existing ordinary runner.
            path.write_text(json.dumps(dict(name='metadata-only',stages=[dict(id='metadata',files=['metadata.json'],kind='data')])))
            with patch.object(RUN,'_run',return_value=('metadata-unchanged',3)):
                self.assertEqual(RUN.run(path,quiet=True),('metadata-unchanged',3))
    def test_exact_private_metadata_receipt(self):
        st=self.stage();o=st['makes'][0]
        p=[dict(id=i,kind=k,version=1,fp='a'*64,sha256='b'*64) for i,k in zip(st['inputs'],(N.R.KIND,N.AUDIO))]
        g=[dict(id='src:worker.py',kind='code',version=1,fp='c'*64,sha256='d'*64)]
        files={o['path']:dict(sha256='e'*64,bytes=123)};w=N.receipt(o,'e'*64,p,g)
        self.assertTrue(L.scene_narration_review_matches(st,w,files,list(reversed(p)),g));self.assertFalse(w['media_authorized']);self.assertFalse(w['production_release'])
        for f in ('wrong-order','stale','foreign','extra-output','guard','promotion','output','authority'):
            v=copy.deepcopy(w);xx=copy.deepcopy(files);ss=copy.deepcopy(st);pp=copy.deepcopy(p);gg=copy.deepcopy(g)
            if f=='wrong-order':v['selected'].reverse()
            elif f=='stale':pp[0]['version']+=1
            elif f=='foreign':v['selected'][1]['kind']='data'
            elif f=='extra-output':xx['audio.wav']=dict(sha256='f'*64,bytes=1)
            elif f=='guard':gg[0]['sha256']='0'*64
            elif f=='promotion':ss['diagnostic']=False
            elif f=='output':v['output']['sha256']='f'*64
            else:v['production_release']=True
            with self.subTest(fault=f):self.assertFalse(L.scene_narration_review_matches(ss,v,xx,pp,gg))
    def test_desk_fake_source_producer_refused(self):
        with tempfile.TemporaryDirectory() as td:
            h=Path(td).resolve()
            # Static declarations only; no actual WAV file or read.
            p=dict(name='static-private-review',fps=[24,48,60],stages=[
                dict(id='requirements',department='sound',needs=[],run=['{py}','fixture.py'],makes=[N.R.declaration('requirements')]),
                dict(id='original',department='sound',kind=N.AUDIO,files=[str(h/'original.wav')])])
            req=dict(id='review',mode=N.MODE,needs=['requirements','original'],inputs=['requirements','narration-source-audio:original'],params=dict(output_id='reviewed'))
            with self.assertRaisesRegex(ValueError,'exact trusted original narrator audio'):DG.extend(p,[req],h)
if __name__=='__main__':unittest.main(verbosity=2)
