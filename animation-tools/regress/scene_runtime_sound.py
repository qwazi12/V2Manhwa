"""Two independent source runtime metadata fixtures; no PCM or media."""
import sys,unittest,tempfile,copy
from pathlib import Path
from types import SimpleNamespace as NS
from unittest.mock import patch
ROOT=Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT),str(ROOT/'studio'),str(ROOT/'regress')]
from finish import scene_runtime_sound as S
from regress.scene_runtime_motion import source_case
from regress.typed_story_scene_assembly import A,B,pair
from narration import align as AL,scene_narration_projection as P
from regress.scene_narration_projection import review
from fractions import Fraction as F
def original(source,reading,intent,event):
    a=S.SA.compile(source,reading);j=S.J.compile(source,reading,a);join=S.JOIN.compile(source,reading,a,j)
    by={u['id']:u['text'] for u in source['units']};text=' '.join('Then' for q in join['narration']['shots'])
    tok=AL.lexical(text);words=[];beats=[];gaps=[];prev=F(0)
    for q in join['narration']['shots']:
        x,y=[F(i,240) for i in q['native_range']];n=1;start=len(words)
        low=x+F(1,4);high=y-F(1,4);dt=(high-low)/n
        gaps.append(dict(id='gap:'+str(start),time=AL.span(prev,low),kind='hold',intent='Exact source fixture',source_ids=(beats[-1]['source_ids']+q['source_ids'] if beats else q['source_ids'])))
        for i in range(n):
            lo,hi,w=tok[len(words)];words.append(dict(i=len(words),chars=[lo,hi],text=w,time=AL.span(low+dt*i,low+dt*(i+1))))
        beats.append(dict(id=q['id'],source_ids=q['source_ids'],word_range=[start,len(words)],shots=[dict(id=q['id'],source_ids=q['source_ids'],word_range=[start,len(words)],fixed_silence=None)]));prev=high
    gaps.append(dict(id='gap:'+str(len(words)),time=AL.span(prev,y),kind='hold',intent='Exact source fixture',source_ids=q['source_ids']))
    raw=dict(text=text.encode(),audio=b'INERT NUMERICAL METADATA')
    W=S.W
    raw['words']=W.canon(dict(format='narration-words-1',version=1,text_sha256=W.sha(raw['text']),audio_sha256=W.sha(raw['audio']),audio_duration=[y.numerator,y.denominator],words=words))
    raw['scope']=W.canon(dict(format='narration-source-scope-1',version=1,source_ids=join['narration']['source_ids']))
    raw['plan']=W.canon(dict(format='narration-semantic-plan-1',version=1,**{k+'_sha256':W.sha(raw[k]) for k in ('text','audio','words','scope')},beats=beats,silences=gaps))
    with patch.object(AL,'wav_duration',return_value=y):al=AL.align(*(raw[k] for k in ('text','audio','words','scope','plan')),{k:W.sha(v) for k,v in raw.items()})
    assert al['verdict']=='PASS',al['findings']
    Q=P.request(source,reading,a,j,join,al,text)
    r=dict(word_observations=[dict(scope=x,decision='WORDS_AND_TIME_CONFIRMED',observed='Synthetic metadata observation only') for x in Q['words']],gap_observations=[dict(scope=x,decision='NO_UNTRANSCRIBED_SPEECH',observed='Synthetic metadata observation only') for x in Q['gaps']],claims=[dict(word_range=[i,i+1],text='Then',decision='NONASSERTIVE_CONNECTIVE',task_ids=[],observed='Synthetic connective only') for i,x in enumerate(Q['words'])],source_dispositions=[dict(task_id=x['id'],decision='VISUAL_CARRY_REQUIRED',word_range=None,shot_id=next(q['id'] for q in Q['shots'] if x['unit'] in q['source_ids']),observed='Synthetic visual source obligation only') for x in Q['source_tasks']])
    v=S.L.source_projection(source,reading,a,j,join,Q,al,text,P.review_scope(Q,text,r),intent)
    # Reviewer-shaped metadata for pure scope only. Not enrolled/authorized.
    return dict(format=S.L.RULES,independent_global_narrator_review_replayed=True,production_blocking=True,production_release=False,source_event=event,source_timing=v)
class Tests(unittest.TestCase):
    def test_two_runtime_contexts(self):
        with tempfile.TemporaryDirectory() as t:
            for n,text in enumerate((A,B)):
                h=Path(t)/str(n);h.mkdir();src,r,*_=pair(text);plan,pp,stage,sp,met,mp,*_=source_case(text,h)
                intent=dict(format='audio-intent-1',narration='wordless',effects=True,reason='Explicit test intent')
                args=[src,r,plan,pp,stage,sp,met,mp,intent]
                d=S.scope(*args);self.assertFalse(d['actual_audio_verified']);self.assertFalse(d['native_motion_verified']);self.assertIsNone(d['actual_room_response'])
                self.assertEqual(d['global_samples'],[v*200 for v in plan['scope']['local_native_range']]);self.assertTrue(d['source_events'])
                self.assertTrue(all(x['actual_acoustic_onset'] is None for x in d['source_events']))
                q=copy.deepcopy(args);q[8]['narration']='spoken';self.assertRaises(ValueError,S.scope,*q)
                timing=original(src,r,q[8],plan['scope']['source_event']);x=S.scope(*q,timing)
                self.assertEqual(x['global_samples'],d['global_samples']);self.assertEqual(x['original_narrator_local']['original_samples'],x['global_samples'])
                self.assertFalse(x['acoustic_carry_authorized']);self.assertFalse(x['retimed'])
                for f in ('clock','scene','source','stage','location','wordless','intent','original_clock','local_offset','actor_voice','missing_fragment'):
                    z=copy.deepcopy(q+[timing])
                    if f=='clock':z[4]['local_native_range'][1]+=1
                    elif f=='scene':z[2]['scope']['scene']='foreign'
                    elif f=='source':z[0]['sha256']='f'*64
                    elif f=='stage':z[4]['stage']['samples_n']+=1
                    elif f=='location':z[9]['source_timing']['scenes'][0]['location']='wrong'
                    elif f=='wordless':z[8]['narration']='wordless'
                    elif f=='intent':z[9]['independent_global_narrator_review_replayed']=False
                    elif f=='original_clock':z[9]['source_timing']['original_global_samples'][1]+=1
                    elif f=='local_offset':z[9]['source_timing']['scenes'][0]['original_narrator_fragments'][0]['local_samples'][1]+=1
                    elif f=='actor_voice':z[9]['source_timing']['scenes'][0]['original_narrator_fragments'][0]['actor_mouth_authorized']=True
                    else:z[9]['source_timing']['scenes'][0]['original_narrator_fragments'].pop()
                    with self.subTest(f=f):self.assertRaises((ValueError,KeyError,StopIteration),S.scope,*z)
                print(n,d['location'],d['global_samples'],len(d['source_events']),len(x['original_narrator_local']['original_narrator_fragments']))
    def test_declared_route_and_unsigned_roster(self):
        from studio import run as RUN,department_graph as DG,media_authority as MA,policy,studio_app as APP,lineage as LIN
        for ids in (['p','s','a'],['p','s','a','l']):
            st=dict(id='snd',run=['{py}',S.WORKER,S.MODE],inputs=ids,makes=[S.declaration('o')],diagnostic=True)
            self.assertEqual(RUN.coordinator_mode(st),S.MODE)
            self.assertTrue(RUN.media_stage(st));self.assertIn(S.MODE,RUN.PRIVATE_GATE_READ_MODES)
            self.assertEqual(DG.declaration(S.MODE,'snd',{'output_id':'o'})[2],st['makes'])
            graph=dict(name='synthetic',stages=[st]);self.assertEqual(MA.roster(graph,['snd'],RUN.coordinator_mode,RUN.MEDIA_MODES)[0]['mode'],S.MODE)
            with self.assertRaises(MA.Refused):MA.narrator_graph_before_read(graph,S.W.canon(graph),None,None,RUN.coordinator_mode,RUN.MEDIA_MODES)
            with self.assertRaises(APP.Held):APP.verify_data_graph(graph)
            with tempfile.TemporaryDirectory() as td:
                path=Path(td)/'project.json';path.write_bytes(S.W.canon(graph))
                with patch.object(RUN,'load',side_effect=AssertionError('source tree accessed')),patch.object(RUN,'_run',side_effect=AssertionError('unauthorized runtime sound')):
                    for q in ({},{'approved_media':True},{'approved_media':True,'media_authorization':{}}):
                        report,status=RUN.run(path,quiet=True,**q);self.assertEqual(status,3);self.assertTrue(report['release']['blocked'])
            roles=[S.RT.PLAN,S.RT.STAGE,'audio-intent',S.L.KIND][:len(ids)]
            pins=[dict(id=i,kind=k,version=1,fp='a'*64,sha256='b'*64) for i,k in zip(ids,roles)]
            o=st['makes'][0];files={o['path']:dict(sha256='e'*64,bytes=10)}
            receipt=S.receipt(o,'e'*64,pins,[]);self.assertTrue(LIN.scene_runtime_sound_matches(st,receipt,files,list(reversed(pins)),[]))
            bad=copy.deepcopy(receipt);bad['selected'][0]['version']=2;self.assertFalse(LIN.scene_runtime_sound_matches(st,bad,files,pins,[]))
            for bad in (dict(st,diagnostic=False),dict(st,guard_inputs=['foreign']),dict(st,inputs=['p','s'])):
                self.assertRaises(ValueError,RUN.coordinator_mode,bad)
        self.assertTrue(S.roles([S.RT.PLAN,S.RT.STAGE,'audio-intent',S.L.KIND]))
        self.assertFalse(S.roles([S.RT.PLAN,S.RT.STAGE,S.L.KIND,'audio-intent']))
    def test_no_private_scope(self):
        with patch.object(S.MA,'active',side_effect=S.MA.Refused('no owner scope')),patch.object(S.PC,'exact') as read,patch.object(S.TREE,'selected_tree') as tree:
            c=NS(m=NS(d={'artifacts':{'x':dict(kind=S.KIND,draft=True,version=1,sha256='a'*64,fp='b'*64)}}),id='x')
            self.assertEqual(S.gate(c)[0]['verdict'],'NEEDS REVIEW')
            with self.assertRaises(ValueError):S.stage_metadata(None,None,None,[],[],None,{},approved_media=True)
            read.assert_not_called();tree.assert_not_called()
if __name__=='__main__':unittest.main(verbosity=2)
