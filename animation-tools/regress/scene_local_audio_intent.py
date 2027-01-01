"""Independent original source-local documented audio scope, no actual media."""
import sys,tempfile,copy,unittest
from pathlib import Path
from types import SimpleNamespace as NS
from unittest.mock import patch
ROOT=Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT),str(ROOT/'studio'),str(ROOT/'regress')]
from finish import scene_local_audio_intent as L
from regress.scene_runtime_motion import source_case
from regress.typed_story_scene_assembly import pair,A,B
from regress.scene_intrinsic_binding import pin
class Tests(unittest.TestCase):
    def test_two_source_local_intents(self):
        with tempfile.TemporaryDirectory() as td:
            for i,text in enumerate((A,B)):
                h=Path(td)/str(i);h.mkdir();src,rd,*_=pair(text);p,pp,*_=source_case(text,h);p.update(production_release=False,physical_state_verified=False)
                for mode in ('wordless','spoken'):
                    intent=dict(format='audio-intent-1',narration=mode,effects=True,reason='Explicit inert source metadata');ip=pin('global-intent','audio-intent')
                    args=[src,rd,p,pp,intent,ip];z=L.scope(*args)
                    self.assertEqual(z['global_samples'],[x*200 for x in p['scope']['local_native_range']])
                    self.assertEqual(z['global_narration'],mode);self.assertFalse(z['local_voice_authorized']);self.assertFalse(z['actual_sound_approved'])
                    self.assertFalse(z['actual_narration_verified']);self.assertFalse(z['production_release']);self.assertNotEqual(z['format'],'audio-intent-1')
                    self.assertEqual(z['narrator_policy'],'GLOBAL_ORIGINAL_NARRATOR_EXACT_ONCE_NOT_LOCAL_VOICE' if mode=='spoken' else 'NO_GLOBAL_NARRATOR_NOT_SCENE_SILENCE')
                    for f in ('scene','source','clock','approval','intent','effects','foreign-role','mix'):
                        q=copy.deepcopy(args)
                        if f=='scene':q[2]['scope']['scene']='foreign'
                        elif f=='source':q[0]['sha256']='f'*64
                        elif f=='clock':q[2]['scope']['local_native_range'][1]+=1
                        elif f=='approval':q[2]['production_release']=True
                        elif f=='intent':q[4]['narration']='invented'
                        elif f=='effects':q[4]['effects']=False
                        elif f=='foreign-role':q[5]['kind']='data'
                        else:q[4]['mix_requirements']={}
                        with self.subTest(f=f):self.assertRaises((ValueError,StopIteration),L.scope,*q)
                    print(i,mode,z['location'],z['global_samples'])
    def test_exact_private_route(self):
        from studio import run as RUN,department_graph as DG,media_authority as MA,studio_app as APP,scene_runtime_receipts as RR
        st=dict(id='local-audio',run=['{py}',L.WORKER,L.MODE],inputs=['p','a'],makes=[L.declaration('o')])
        self.assertEqual(RUN.coordinator_mode(st),L.MODE);self.assertTrue(RUN.media_stage(st));self.assertIn(L.MODE,RUN.PRIVATE_GATE_READ_MODES)
        self.assertEqual(DG.declaration(L.MODE,st['id'],{'output_id':'o'})[2],st['makes'])
        graph=dict(name='source',stages=[st]);self.assertEqual(MA.roster(graph,[st['id']],RUN.coordinator_mode,RUN.MEDIA_MODES)[0]['mode'],L.MODE)
        with self.assertRaises(APP.Held):APP.verify_data_graph(graph)
        with tempfile.TemporaryDirectory() as td:
            path=Path(td)/'project.json';path.write_bytes(L.W.canon(graph))
            with patch.object(RUN,'load',side_effect=AssertionError('source accessed')),patch.object(RUN,'_run',side_effect=AssertionError('unauthorized local intent')):
                for q in ({},{'approved_media':True},{'approved_media':True,'media_authorization':{}}):
                    report,status=RUN.run(path,quiet=True,**q);self.assertEqual(status,3);self.assertTrue(report['release']['blocked'])
        d={i:{**pin(i,k),'draft':False} for i,k in zip(st['inputs'],[L.RT.PLAN,'audio-intent'])}
        guards=['src:'+L.WORKER,'src:studio/scene_runtime_receipts.py'];d.update({i:{**pin(i,'code'),'draft':False} for i in guards})
        rec={i:(None,a) for i,a in d.items()};raw=b'INERT METADATA';o=st['makes'][0]
        receipt=RR.build(L.MODE,False,o,raw,rec,st['inputs'],guards);files={o['path']:dict(sha256=L.W.sha(raw),bytes=len(raw))}
        self.assertTrue(RR.matches(st,receipt,files,receipt['selected'],receipt['guards'],d))
        bad=copy.deepcopy(d);bad['p']['draft']=True;self.assertFalse(RR.matches(st,receipt,files,receipt['selected'],receipt['guards'],bad))
        for bad in (dict(st,diagnostic=True),dict(st,guard_inputs=['foreign']),dict(st,inputs=['p'])):self.assertRaises(ValueError,RUN.coordinator_mode,bad)
    def test_no_scope(self):
        with patch.object(L.MA,'active',side_effect=L.MA.Refused('no owner scope')),patch.object(L.PC,'exact') as read,patch.object(L.TREE,'selected_tree') as tree:
            c=NS(m=NS(d={'artifacts':{'x':dict(kind=L.KIND,draft=False,version=1,sha256='a'*64,fp='b'*64)}}),id='x')
            self.assertEqual(L.gate(c)[0]['verdict'],'NEEDS REVIEW')
            with self.assertRaises(ValueError):L.stage_metadata(None,None,None,[],[],None,{},approved_media=True)
            read.assert_not_called();tree.assert_not_called()
if __name__=='__main__':unittest.main(verbosity=2)
