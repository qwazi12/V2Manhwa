"""Actual source-derived native cuts, no media, no audio writes."""
import copy,sys,tempfile,unittest
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT),str(ROOT/'studio'),str(ROOT/'regress')]
from finish import local_audio_scope as LA,scene_local_audio_intent as I,shot_plan as SH
from regress.scene_runtime_motion import source_case,N
from regress.typed_story_scene_assembly import A,B,pair
from regress.scene_intrinsic_binding import pin
class Tests(unittest.TestCase):
    def test_two_source_local_native_shot_scopes(self):
        with tempfile.TemporaryDirectory() as td:
            for i,text in enumerate((A,B)):
                h=Path(td)/str(i);h.mkdir();args=source_case(text,h);p,pp,st=args[:3];m=N.scope(*args)['motion'];src,rd,*_=pair(text)
                p.update(production_release=False,physical_state_verified=False)
                for original in ('spoken','wordless'):
                    intent=dict(format='audio-intent-1',narration=original,effects=True,reason='Explicit inert original source')
                    # Exact inert manifest-shaped source records: no local
                    # reader is independently enrolled or fed as global.
                    from finish import sound_editorial as E,soundplan as SP
                    from motion import worker as W,scene_runtime as RT
                    folder=h/original;folder.mkdir();entries={}
                    def add(k,kind,doc,parents=(),raw=None):
                        raw=W.canon(doc)+b'\n' if raw is None else raw
                        path=folder/(k+'.json');path.write_bytes(raw)
                        entries[k]=dict(kind=kind,path=str(path.resolve()),version=1,fingerprint='b'*64,sha256=W.sha(raw),parents=[dict(id=j,version=1,fp=entries[j]['fingerprint'],sha256=entries[j]['sha256']) for j in parents],draft=False,draws=None)
                        return E.REC.pin(k,entries)
                    sr=add('source','story-source',src);rr=add('reader','story-reading',rd)
                    p['scope']['source']=sr;p['scope']['reading']=rr
                    runtime=add('runtime',RT.PLAN,p,['source','reader'])
                    local=I.scope(src,rd,p,runtime,intent,pin('global','audio-intent'))
                    ip=add('intent',LA.KIND,local,['runtime'])
                    add('plan','plan-2',p['scope']['plan'],['runtime'])
                    add('stage','stage',st['stage'],['plan'])
                    mm=add('motion','motion',m,['stage'])
                    d=SH.derive(p['scope']['plan'],st['stage'],m,local)
                    self.assertEqual(d['narration'],[]);self.assertEqual(d['dialogue'],[]);self.assertEqual(d['local_audio_scope'],LA.marker(local));self.assertEqual(d['parents']['intent'],SH.W.sha(SH.canon(local)))
                    self.assertEqual(local['global_narration'],original);self.assertFalse(LA.voice_required(local))
                    add('shots','shot-plan',d,['plan','stage','motion','intent'])
                    sk={actor:next(W.exact_json(raw,'rig fixture') for path,raw in args[6].items() if W.sha(raw)==ref['sha256']) for actor,ref in m['skeletons'].items()}
                    rigids=[]
                    for n,(path,raw) in enumerate(args[6].items()):
                        k='rig'+str(n);add(k,'skeleton',None,raw=raw);rigids.append(k)
                    sound=SP.build(m,d,None,sk,mm['sha256']);add('sound','sound-plan',sound,['motion','shots']+rigids)
                    ledger=E.selected(entries);self.assertEqual(ledger['voice_slots'],[]);self.assertEqual(ledger['voice_status'],'GLOBAL_ORIGINAL_NARRATOR_SEPARATE_LOCAL_EFFECTS_ONLY')
                    self.assertEqual(ledger['samples_per_channel'],local['local_samples'][1])
                    q=copy.deepcopy(entries);q['plan']['parents']=[];self.assertRaises(ValueError,E.selected,q)
                    for f in ('voice','policy','clock','event','alias','speech'):
                        q=copy.deepcopy(local)
                        if f=='voice':q['local_voice_authorized']=True
                        elif f=='policy':q['narrator_policy']='NO_GLOBAL_NARRATOR'
                        elif f=='clock':q['local_samples'][1]+=200
                        elif f=='event':q['source_events'].reverse()
                        elif f=='alias':q['narration']='wordless'
                        else:q['local_speech_action_hold']=True
                        if q==local:continue
                        with self.subTest(f=f):self.assertRaises(ValueError,SH.derive,p['scope']['plan'],st['stage'],m,q)
                    self.assertRaises(ValueError,SH.derive,p['scope']['plan'],st['stage'],m,local,aligned={})
                    if original=='spoken':self.assertRaises(ValueError,SH.derive,p['scope']['plan'],st['stage'],m,intent)
    def test_current_scope_refuses_without_owner_before_read(self):
        from studio import media_authority as MA,scene_ordinary_plan as OP
        from motion import scene_runtime as RT
        from types import SimpleNamespace as NS
        from unittest.mock import Mock
        def ref(i):return dict(id=i,version=1,fp='b'*64,sha256='a'*64)
        def a(i,k,ps=()):return dict(**ref(i),kind=k,draft=False,parents=[ref(x) for x in ps])
        A={'r':a('r',RT.PLAN),'g':a('g','audio-intent'),'p':a('p','plan-2',['r']),'i':a('i',LA.KIND,['r','g'])}
        project={'stages':[dict(run=['{py}',OP.WORKER,OP.MODE],makes=[OP.declaration('p')],inputs=['r']),dict(run=['{py}',I.WORKER,I.MODE],makes=[I.declaration('i')],inputs=['r','g'])]}
        m=NS(d={'artifacts':A},file=Mock(side_effect=AssertionError('private source path touched')))
        self.assertEqual(LA.registered_bind(m,project,'p','i'),'r')
        self.assertRaises(ValueError,LA.current_scope,m,None,project,'i','p')
        m.file.assert_not_called()
        q=copy.deepcopy(A);q['other']=a('other',RT.PLAN);q['p']['parents']=[ref('other')]
        self.assertRaises(ValueError,LA.registered_bind,NS(d={'artifacts':q}),project,'p','i')
        q=copy.deepcopy(A);q['i']['parents']=[ref('g')];q['i']['guard_parents']=[ref('r')]
        self.assertRaises(ValueError,LA.registered_bind,NS(d={'artifacts':q}),project,'p','i')
if __name__=='__main__':unittest.main(verbosity=2)
