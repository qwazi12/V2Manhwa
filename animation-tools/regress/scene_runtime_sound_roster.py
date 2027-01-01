"""Complete multi-scene numeric source sound roster, no media or live keys."""
import sys,unittest,tempfile,copy
from pathlib import Path
from types import SimpleNamespace as NS
from unittest.mock import patch
ROOT=Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT),str(ROOT/'studio'),str(ROOT/'regress')]
from finish import scene_runtime_sound_roster as R
from regress.scene_runtime_sound import original,pair,A,B
from regress.scene_intrinsic_binding import pin
from regress.scene_local_metric import case
from motion import scene_runtime as T,scene_local_metric as L
def records(text,home,spoken):
    source,reading,*_=pair(text);A0=R.S.SA.compile(source,reading)
    intent=dict(format='audio-intent-1',narration='spoken' if spoken else 'wordless',effects=True,reason='Synthetic source metadata only')
    out=[];timing=None
    for n,s in enumerate(A0['scenes']):
        h=home/str(n);h.mkdir();args=case(text,h,scene_index=n);z=L.numeric(*args);w=args[2];wp=pin('work',T.M.KIND);mp=pin('metric'+str(n),L.RETURN)
        met=dict(format=L.AR,authority='CURRENT_SIGNED_LOCAL_DOCUMENTARY_NUMERIC_SCOPE_ONLY',work=wp,source_event=w['source_event'],proof=z,physical_state_verified=False,physical_support_verified=False,production_release=False)
        r=T.source_plan(args[0],args[1],w,wp,met,mp);pp=pin('runtime'+str(n),T.PLAN);sp=pin('stage'+str(n),T.STAGE)
        plan=dict(format=T.rules(T.PLAN),authority='CURRENT_SIGNED_SOURCE_LOCAL_RUNTIME_PLAN_ONLY',scope=r);st=T.numeric_stage(plan,pp,met,mp)
        if spoken and timing is None:timing=original(source,reading,intent,r['source_event'])
        local=R.S.scope(source,reading,plan,pp,st,sp,met,mp,intent,timing)
        local.update(global_audio_intent_pin=pin('intent','audio-intent'),local_narrator_timing_pin=pin('timing',R.S.L.KIND) if spoken else None)
        out.append((pin('sound'+str(n),R.S.KIND),copy.deepcopy(local)))
    return source,reading,pin('source','story-source'),pin('reading','story-reading'),out,timing
class Tests(unittest.TestCase):
    def test_two_complete_source_rosters(self):
        with tempfile.TemporaryDirectory() as t:
            for n,text in enumerate((A,B)):
                for spoken in (False,True):
                    h=Path(t)/f'{n}-{spoken}';h.mkdir();a=records(text,h,spoken);d=R.scope(*a)
                    self.assertEqual(len(d['scenes']),2);self.assertEqual(d['scenes'][0]['global_samples'][1],d['scenes'][1]['global_samples'][0]);self.assertFalse(d['automatic_mix']);self.assertFalse(d['production_release'])
                    self.assertNotEqual(d['scenes'][0]['location'],d['scenes'][1]['location']);self.assertEqual(d['cuts'][0]['global_sample'],d['scenes'][1]['global_samples'][0]);self.assertFalse(d['cuts'][0]['tail_carry_authorized'])
                    self.assertEqual(bool(d['original_word_ids']),spoken)
                    for f in ('missing','duplicate','order','clock','source','room','foreign-intent','foreign-timing','source-event','source-unit','shot','sound','carry','source-constraints'):
                        q=copy.deepcopy(a);r=q[4];x=r[-1][1]
                        if f=='missing':r.pop()
                        elif f=='duplicate':r[1]=copy.deepcopy(r[0])
                        elif f=='order':r.reverse()
                        elif f=='clock':x['global_samples'][0]+=1
                        elif f=='source':x['source_sha256']='f'*64
                        elif f=='room':x['location']=r[0][1]['location']
                        elif f=='foreign-intent':x['global_audio_intent_pin']['id']='wrong'
                        elif f=='foreign-timing':x['local_narrator_timing_pin']=pin('other',R.S.L.KIND)
                        elif f=='source-event':x['source_events'][0]['event']='other'
                        elif f=='source-unit':x['source_units'].pop()
                        elif f=='shot':x['shot_context'].pop()
                        elif f=='sound':x['source_events'][0]['actual_acoustic_onset']=0
                        elif f=='carry':x['acoustic_carry_authorized']=True
                        else:x['source_constraints'].append({'fabricated':True})
                        with self.subTest(f=f):self.assertRaises(ValueError,R.scope,*q)
                    if spoken:
                        q=copy.deepcopy(a);q[4][-1][1]['original_narrator_local']['original_narrator_fragments'][-1]['original']['id']='new-gap'
                        self.assertRaises(ValueError,R.scope,*q)
                    print(n,spoken,d['global_samples'],[(s['location'],s['global_samples']) for s in d['scenes']],len(d['original_word_ids']))
    def test_actual_route_and_unsigned_roster(self):
        from studio import run as RUN,department_graph as DG,media_authority as MA,policy,studio_app as APP,lineage as LIN
        st=dict(id='sound-roster',run=['{py}',R.WORKER,R.MODE],inputs=['s1','s2'],makes=[R.declaration('o')],diagnostic=True)
        self.assertEqual(RUN.coordinator_mode(st),R.MODE);self.assertTrue(RUN.media_stage(st));self.assertIn(R.MODE,RUN.PRIVATE_GATE_READ_MODES)
        self.assertEqual(DG.declaration(R.MODE,st['id'],{'output_id':'o'})[2],st['makes'])
        graph=dict(name='source-roster',stages=[st]);self.assertEqual(MA.roster(graph,[st['id']],RUN.coordinator_mode,RUN.MEDIA_MODES)[0]['mode'],R.MODE)
        with self.assertRaises(MA.Refused):MA.narrator_graph_before_read(graph,R.W.canon(graph),None,None,RUN.coordinator_mode,RUN.MEDIA_MODES)
        with self.assertRaises(APP.Held):APP.verify_data_graph(graph)
        with tempfile.TemporaryDirectory() as td:
            path=Path(td)/'project.json';path.write_bytes(R.W.canon(graph))
            with patch.object(RUN,'load',side_effect=AssertionError('source tree accessed')),patch.object(RUN,'_run',side_effect=AssertionError('unauthorized roster')):
                for q in ({},{'approved_media':True},{'approved_media':True,'media_authorization':{}}):
                    report,status=RUN.run(path,quiet=True,**q);self.assertEqual(status,3);self.assertTrue(report['release']['blocked'])
        o=st['makes'][0];pins=[pin(i,R.S.KIND) for i in st['inputs']];files={o['path']:dict(sha256='e'*64,bytes=10)}
        receipt=R.receipt(o,'e'*64,pins,[]);self.assertTrue(LIN.scene_runtime_sound_roster_matches(st,receipt,files,list(reversed(pins)),[]))
        bad=copy.deepcopy(receipt);bad['selected'][0]['version']+=1;self.assertFalse(LIN.scene_runtime_sound_roster_matches(st,bad,files,pins,[]))
        for bad in (dict(st,diagnostic=False),dict(st,guard_inputs=['unseen']),dict(st,inputs=['s1'])):self.assertRaises(ValueError,RUN.coordinator_mode,bad)
    def test_no_scope(self):
        with patch.object(R.MA,'active',side_effect=R.MA.Refused('no owner scope')),patch.object(R.PC,'exact') as read,patch.object(R.TREE,'selected_tree') as tree:
            c=NS(m=NS(d={'artifacts':{'x':dict(kind=R.KIND,draft=True,version=1,sha256='a'*64,fp='b'*64)}}),id='x')
            self.assertEqual(R.gate(c)[0]['verdict'],'NEEDS REVIEW')
            with self.assertRaises(ValueError):R.stage_metadata(None,None,None,[],[],None,{},approved_media=True)
            read.assert_not_called();tree.assert_not_called()
if __name__=='__main__':unittest.main(verbosity=2)
