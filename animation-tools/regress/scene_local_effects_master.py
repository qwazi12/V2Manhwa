"""Pure descriptor controls over actual unrelated source scope, no media."""
import copy,sys,unittest,tempfile
from pathlib import Path
from types import SimpleNamespace as NS
from unittest.mock import patch
ROOT=Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT),str(ROOT/'studio'),str(ROOT/'regress')]
from finish import scene_local_effects_master as L,scene_local_audio_intent as I,local_audio_scope as LA,sound_master as SM
from regress.scene_runtime_motion import source_case
from regress.typed_story_scene_assembly import pair,A,B
from regress.scene_intrinsic_binding import pin
class Tests(unittest.TestCase):
    def test_metadata_two_sources(self):
        with tempfile.TemporaryDirectory() as td:
            for i,text in enumerate((A,B)):
                h=Path(td)/str(i);h.mkdir();p,pp,*_=source_case(text,h);p.update(production_release=False,physical_state_verified=False);src,rd,*_=pair(text)
                for mode in ('spoken','wordless'):
                    intent=I.scope(src,rd,p,pp,dict(format='audio-intent-1',narration=mode,effects=True,reason='Inert original source metadata'),pin('original','audio-intent'))
                    ip=pin('local',I.KIND)
                    refs={k:dict(id=k,version=1,fingerprint='b'*64,sha256='a'*64) for k in SM.BASE};refs['audio_intent']['id']='local'
                    n=intent['local_samples'][1]
                    D=dict(format=SM.FORMAT,version=SM.VERSION,authority='EXACT_EXISTING_SOUND_MASTER_INPUT_ONLY_NO_FILM_OR_RELEASE',roles=refs,local_audio_scope=LA.marker(intent),global_mix_authorized=False,clock=dict(sample_rate=48000,channels=2,samples_per_channel=n,rates=[24,48,60]),source_voice=None,voice_slots=[],pcm=dict(samples_per_channel=n,protected_samples=0,pcm_sha256=dict(effects='a'*64,mix='a'*64,voice='b'*64),peak=2),cue_scope=[dict(id='cue',samples=[0,1],asset_pcm_sha256='c'*64)])
                    z=L.scope(intent,ip,D,refs);self.assertEqual(z['global_narration'],mode);self.assertFalse(z['global_narrator_added']);self.assertFalse(z['global_mix_authorized']);self.assertNotEqual(z['format'],SM.FORMAT)
                    for f in ('clock','local-voice','slot','alias','cue','mix','source','clipping'):
                        q=copy.deepcopy((intent,ip,D,refs));x=q[2]
                        if f=='clock':x['clock']['samples_per_channel']+=1
                        elif f=='local-voice':x['source_voice']={'id':'fake'}
                        elif f=='slot':x['voice_slots']=[{'id':'fake'}]
                        elif f=='alias':q[1]['kind']='audio-intent'
                        elif f=='cue':x['cue_scope'][0]['samples']=[0,n+1]
                        elif f=='mix':x['pcm']['pcm_sha256']['mix']='f'*64
                        elif f=='source':x['local_audio_scope']['scene']='foreign'
                        else:x['pcm']['peak']=32767
                        with self.subTest(f=f):self.assertRaises(ValueError,L.scope,*q)
    def test_no_scope(self):
        with patch.object(L.TREE,'selected_tree',side_effect=AssertionError('private input read')) as tree,patch.object(L.PC,'exact',side_effect=AssertionError('private input read')) as exact:
            m=NS(d={'artifacts':{'x':dict(kind=L.KIND,draft=False,version=1,sha256='a'*64,fp='b'*64,parents=[],guard_parents=[])}})
            c=NS(m=m,id='x',root=None,project={})
            self.assertEqual(L.gate(c)[0]['verdict'],'NEEDS REVIEW')
            self.assertRaises(ValueError,L.stage_metadata,m,None,{},[],[],None,L.declaration('x'),approved_media=True)
            tree.assert_not_called();exact.assert_not_called()
        kinds=list(SM.BASE.values());kinds[kinds.index('audio-intent')]=I.KIND
        self.assertTrue(L.roles(kinds));self.assertFalse(L.roles(kinds+['audio-intent']));self.assertFalse(L.roles(kinds[:-1]))
    def test_exact_private_route(self):
        from studio import run as RUN,department_graph as DG,media_authority as MA,studio_app as APP,scene_runtime_receipts as RR
        kinds=list(SM.BASE.values());kinds[kinds.index('audio-intent')]=I.KIND;ids=['a'+str(i) for i in range(len(kinds))]
        st=dict(id='local-master',run=['{py}',L.WORKER,L.MODE],inputs=ids,makes=[L.declaration('o')])
        self.assertEqual(RUN.coordinator_mode(st),L.MODE);self.assertTrue(RUN.media_stage(st));self.assertIn(L.MODE,RUN.PRIVATE_GATE_READ_MODES)
        self.assertEqual(DG.declaration(L.MODE,st['id'],{'output_id':'o'})[2],st['makes'])
        graph=dict(name='source',stages=[st]);self.assertEqual(MA.roster(graph,[st['id']],RUN.coordinator_mode,RUN.MEDIA_MODES)[0]['mode'],L.MODE)
        with self.assertRaises(APP.Held):APP.verify_data_graph(graph)
        with tempfile.TemporaryDirectory() as td:
            path=Path(td)/'project.json';path.write_bytes(L.W.canon(graph))
            with patch.object(RUN,'load',side_effect=AssertionError('private input accessed')),patch.object(RUN,'_run',side_effect=AssertionError('unauthorized local master')):
                for q in ({},{'approved_media':True},{'approved_media':True,'media_authorization':{}}):
                    report,status=RUN.run(path,quiet=True,**q);self.assertEqual(status,3);self.assertTrue(report['release']['blocked'])
        d={i:{**pin(i,k),'draft':False} for i,k in zip(ids,kinds)};guards=['src:'+L.WORKER,'src:studio/scene_runtime_receipts.py'];d.update({i:{**pin(i,'code'),'draft':False} for i in guards})
        rec={i:(None,a) for i,a in d.items()};raw=b'INERT METADATA';o=st['makes'][0];receipt=RR.build(L.MODE,False,o,raw,rec,ids,guards);files={o['path']:dict(sha256=L.W.sha(raw),bytes=len(raw))}
        self.assertTrue(RR.matches(st,receipt,files,receipt['selected'],receipt['guards'],d))
        for q in (dict(st,diagnostic=True),dict(st,guard_inputs=['foreign']),dict(st,inputs=ids[:-1])):self.assertRaises(ValueError,RUN.coordinator_mode,q)
if __name__=='__main__':unittest.main(verbosity=2)
