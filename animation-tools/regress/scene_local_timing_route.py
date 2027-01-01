"""Exact private scene-local narrator timing route: metadata only."""
import copy,sys,tempfile,json,unittest
from pathlib import Path
from unittest.mock import patch
ROOT=Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT),str(ROOT/'studio')]
from studio import run as RUN,department_graph as DG,studio_app as APP,media_authority as MA,policy as PL,lineage as LIN
from narration import scene_local_timing as N
import gateset as GS

class Tests(unittest.TestCase):
    def stage(self):
        return dict(id='local-timing',department='sound',run=['{py}',N.WORKER,N.MODE],diagnostic=True,inputs=['reviewed-global','jobs'],guard_inputs=[],makes=[N.declaration('local')])
    def test_exact_mode_and_direct_read_fence(self):
        s=self.stage();self.assertEqual(RUN.coordinator_mode(s),N.MODE);self.assertTrue(RUN.media_stage(s));self.assertIn(N.MODE,RUN.CODE_GUARD_MODES);self.assertIn(N.MODE,RUN.PRIVATE_GATE_READ_MODES)
        self.assertEqual(DG.declaration(N.MODE,s['id'],dict(output_id='local')),(N.WORKER,'sound',s['makes']))
        self.assertIn(N.KIND,PL.POLICY['internal']);self.assertEqual(PL.POLICY['gates'][N.KIND],{N.KIND:N.RULES});self.assertIs(GS.ROUTES[N.KIND][N.KIND][0],N.gate)
        self.assertEqual(MA.roster(dict(stages=[s]),[s['id']],RUN.coordinator_mode,RUN.MEDIA_MODES)[0]['mode'],N.MODE)
        with self.assertRaisesRegex(APP.Held,'original narrator audio read requires exact signed private media scope'):APP.verify_data_graph(dict(stages=[s]))
        for f in (dict(s,diagnostic=False),dict(s,guard_inputs=['hidden']),dict(s,inputs=['jobs','jobs'])):
            with self.assertRaises(ValueError):RUN.coordinator_mode(f)
        with tempfile.TemporaryDirectory() as td:
            path=Path(td)/'project.json';path.write_text(json.dumps(dict(name='private-local-narrator',stages=[s])))
            with patch.object(RUN,'load',side_effect=AssertionError('source tree accessed')),patch.object(RUN,'_run',side_effect=AssertionError('unauthorized run')):
                for q in ({},{'approved_media':True},{'approved_media':True,'media_authorization':{}}):
                    report,status=RUN.run(path,quiet=True,**q);self.assertEqual(status,3);self.assertTrue(report['release']['blocked'])
    def test_exact_metadata_receipt(self):
        s=self.stage();o=s['makes'][0];p=[dict(id=i,kind=k,version=1,fp='a'*64,sha256='b'*64) for i,k in zip(s['inputs'],(N.G.KIND,N.JR.KIND))]
        g=[dict(id='src:worker.py',kind='code',version=1,fp='c'*64,sha256='d'*64)];files={o['path']:dict(sha256='e'*64,bytes=120)}
        w=N.receipt(o,'e'*64,p,g);self.assertTrue(LIN.scene_local_narration_matches(s,w,files,list(reversed(p)),g));self.assertFalse(w['production_release'])
        for f in ('wrong-order','stale','foreign-role','extra-output','draft-removal','authority'):
            x=copy.deepcopy(w);ff=copy.deepcopy(files);ss=copy.deepcopy(s);pp=copy.deepcopy(p)
            if f=='wrong-order':x['selected'].reverse()
            elif f=='stale':pp[0]['version']+=1
            elif f=='foreign-role':x['selected'][1]['kind']='data'
            elif f=='extra-output':ff['audio.wav']=dict(sha256='f'*64,bytes=1)
            elif f=='draft-removal':ss['diagnostic']=False
            else:x['production_release']=True
            with self.subTest(fault=f):self.assertFalse(LIN.scene_local_narration_matches(ss,x,ff,pp,g))
    def test_desk_rejects_fake_global_producer(self):
        with tempfile.TemporaryDirectory() as td:
            p=dict(name='private-local-source',fps=[24,48,60],stages=[dict(id=i,department='sound',needs=[],run=['{py}','fixture.py'],makes=[m.declaration(i)]) for i,m in [('reviewed-global',N.G),('jobs',N.JR)]])
            q=dict(id='local',mode=N.MODE,needs=['reviewed-global','jobs'],inputs=['reviewed-global','jobs'],params=dict(output_id='local'))
            with self.assertRaisesRegex(ValueError,'exact trusted global narrator'):DG.extend(p,[q],Path(td))
if __name__=='__main__':unittest.main(verbosity=2)
