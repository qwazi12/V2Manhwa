"""Metadata-only synthetic gate rows; no actual media/PCM, signer enrollment or listening."""
import copy,sys,tempfile,unittest
from pathlib import Path
R=Path(__file__).resolve().parents[1];sys.path[:0]=[str(R),str(R/'studio'),str(R/'regress')]
import obligations as O
from manifest import Manifest
from finish import sound_master as SM
import keys

def docs():
    cues=[dict(id='walk-1',kind='footstep'),dict(id='walk-2',kind='footstep'),dict(id='shoe-1',kind='slide')]
    plan=dict(seconds_exact=[1,1],rates=[24,48,60]);motion=dict(events=[dict(id='impact-1',kind='impact')]);ids=[q['id'] for q in cues]
    def row(rule,v,unit,units,rate='plan',who='film',kind='measured',**more):return dict(rule=rule,verdict=v,unit=unit,units=units,rate=rate,entity=who,evidence={'kind':kind},key=f'{rule}/{rate}/{who}',observed='synthetic fixture metadata only',missing_units=[],**more)
    rows=[row('SND-03','PASS','events and the plan',['plan','impact-1'])]
    for r in ('24','48','60'):
        rows += [row('SND-04','PASS','cues',ids,r),row('SND-05','PASS','5 ms readings',[[0,199]],r),row('SND-06','PASS','5 ms readings',[[0,199]],r)]
    pin=dict(id='report',version=1,fingerprint='a'*64,sha256='b'*64);scope=dict(sample_scope=[0,48000],sample_rate=48000,channels=2,pcm_sha256={k:'c'*64 for k in ('effects','voice','mix')},cue_scope_sha256='d'*64,voice_slots_sha256='e'*64,source_roles_sha256='f'*64)
    listen_version=SM.LISTEN_RULES;unit='stereo samples per channel (inclusive range)'
    l=[row('SML-01','PASS',unit,[[0,47999]],who='report',**scope),row('SML-02','NEEDS REVIEW',unit,[[0,47999]],who='report',kind='proxy',**scope)]
    for k in ('footstep','slide'):
        rows.append(row('SND-10','NOT APPLICABLE','cue IDs delegated, not heard',[q['id'] for q in cues if q['kind']==k],who=k,reason=dict(type='exact-independent-listening-successor',text='not a waiver'), listening_successor=dict(report=pin,gate='listening',rule='SML-02',rule_version=listen_version,**scope)))
    return plan,motion,cues,rows,l,pin,listen_version
def export_docs():
    a=list(docs());sound,motion,cues,rows,ls,pin,rv=a
    motion['hz']=[240,1];sound['slots']=[dict(id='words-1',kind='narration',i=[24,48])];source=dict(rates={'24','48','60'},pcm_sha256=ls[0]['pcm_sha256'],voice_slots=[dict(id='words-1',kind='narration',samples=[4800,9600])],original_voice_receipt=True)
    for f in ls:f['voice_slots_sha256']=SM.sha(SM.enc(source['voice_slots']))
    for r in ('24','48','60'):
        for rule in ('SND-01','SND-02','SND-07','SND-08','SND-09'):
            unit='5 ms readings' if rule=='SND-07' else 'first samples of the pieces' if rule=='SND-09' else 'files';units=[[0,199]] if rule=='SND-07' else list(range(0,48000,4800)) if rule=='SND-09' else [r]
            rows.append(dict(rule=rule,verdict='PASS',unit=unit,units=units,rate=r,entity='film',evidence={'kind':'measured'},key=f'{rule}/{r}',missing_units=[]))
    return sound,motion,rows,ls,source,dict(id='native-export',fps=48,frames=48),['48','60']

class Tests(unittest.TestCase):
    def test_exact_registered_voice_receipt_no_guard_substitution(self):
        import json
        from finish import narrator_inputs as NI
        with tempfile.TemporaryDirectory() as tmp:
            base=Path(tmp).resolve();root=base/'project';root.mkdir();trust,_=keys.make(base/'keys',{'reviewer':'reviewer'});m=Manifest(root/'manifest.json',project='metadata-only-voice-receipt',trust=trust)
            def put(i,k,d,parents=(),guards=(),name=None):
                f=root/(name or i+'.json');f.write_text(json.dumps(d));m.register(i,k,f.name,parents=parents,guard_parents=guards);return m.d['artifacts'][i]
            source={}
            for k in NI.KEYS:source[k]=put('archive-'+k,NI.KINDS[k],dict(fixture='NOT actual source media',role=k))
            narration=put('narration','narration',dict(format='narration-set-1',**{k:v['sha256'] for k,v in source.items()}),[v['id'] for v in source.values()]);sound,*_=export_docs();sp=put('sound-plan','sound-plan',sound);parents=['sound-plan','narration',*[v['id'] for v in source.values()]]
            stems={}
            for k in ('effects','voice','mix'):
                # Deliberately nonplayable text placeholders; not WAV media
                # and never decoded or copied by the metadata proof.
                a=put(k,'sound-worker-pcm',dict(fixture='NONPLAYABLE',stem=k),parents,name=k+'.wav');stems[k]=dict(path=k+'.wav',sha256=a['sha256'],pcm_sha256='c'*64)
            want=dict(path='mix.wav',sha256=stems['mix']['sha256']);t=put('soundtrack','soundtrack',dict(format='soundtrack-1',mix=want,files=[dict(rate=r,**want) for r in sound['rates']]),parents,name='soundtrack.json')
            r=dict(format='sound-worker-report-1',soundtrack_sha256=t['sha256'],input_sha256={'sound-plan':sp['sha256']},unresolved=[],rates=sound['rates'],stems=stems,voice_slots=[dict(id='words-1',kind='narration',samples=[4800,9600])],source_voice=dict(set='narration',source_audio=source['audio']['id'],sha256=source['audio']['sha256'],aligned_sha256='e'*64));put('report','sound-worker-report',r,parents,name='sound-worker-report.json')
            f=O.files_now(m);z=O.native_sound_receipt(m,f,'sound-plan','soundtrack','report',sound,[]);self.assertTrue(z['original_voice_receipt']);self.assertEqual(z['voice_slots'],r['voice_slots'])
            r['source_voice']=None;put('report','sound-worker-report',r,parents,name='sound-worker-report.json')
            with self.assertRaises(ValueError):O.native_sound_receipt(m,O.files_now(m),'sound-plan','soundtrack','report',sound,[])
            r['source_voice']=dict(set='narration',source_audio=source['audio']['id'],sha256=source['audio']['sha256'],aligned_sha256='e'*64)
            put('report','sound-worker-report',r,[i for i in parents if i!=source['audio']['id']],guards=[source['audio']['id']],name='sound-worker-report.json')
            with self.assertRaises(ValueError):O.native_sound_receipt(m,O.files_now(m),'sound-plan','soundtrack','report',sound,[])
    def test_native_export_requested_rate_and_voice_independent_scope(self):
        a=export_docs();d,used=O.native_export_voice_answers(*a,False)
        for rule in O._NATIVE_EXPORT_RULES:
            row=d[rule,'native-export'];self.assertEqual(row['state'],O.MET);self.assertEqual(row['delivery_rate'],48);self.assertEqual(row['checked_rates'],['24','48','60'])
        for rule in ('SND-04','SND-10'):self.assertEqual(d[rule,'words-1']['state'],O.REVIEW)
        d,used=O.native_export_voice_answers(*a,True)
        self.assertTrue(all(d[rule,'words-1']['state']==O.MET for rule in O._NATIVE_CUE_RULES))
        for fault in ('missing-rate','foreign-rate','short-mix','missing-voice','foreign-slot','missing-listen','wrong-pcm'):
            q=list(copy.deepcopy(a));sound,motion,rows,ls,source,export,requested=q
            if fault=='missing-rate':rows[:]=[r for r in rows if not(r['rule']=='SND-09' and r['rate']=='24')]
            elif fault=='foreign-rate':export['fps']=24
            elif fault=='short-mix':next(f for f in rows if f['rule']=='SND-09')['units']=[0]
            elif fault=='missing-voice':source['original_voice_receipt']=False
            elif fault=='foreign-slot':source['voice_slots'][0]['samples']=[4801,9600]
            elif fault=='missing-listen':ls.pop()
            else:source['pcm_sha256']=dict(effects='a'*64,voice='a'*64,mix='a'*64)
            d,_=O.native_export_voice_answers(*q,True)
            self.assertFalse(d.get(('SND-10','words-1'),{}).get('state')==O.MET,fault)
            if fault in ('short-mix','missing-rate','foreign-rate','missing-listen','wrong-pcm'):self.assertNotIn(('SND-09','native-export'),d)
    def test_independent_exact_scope_never_rewrites_signed_rows(self):
        args=docs();before=copy.deepcopy(args);d,used=O.native_sound_answers(*args,False)
        for q in args[2]:
            self.assertEqual(d['SND-10',q['id']]['state'],O.REVIEW)
            for rule in ('SND-03','SND-04','SND-05','SND-06'):self.assertEqual(d[rule,q['id']]['state'],O.MET)
        self.assertEqual(before,args)
        # Approving this *disposable synthetic* exact fixture resolution only;
        # no audio or actual listener claim. Actual manifest crypto verifies.
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp).resolve();trust,people=keys.make(root/'keys',{'reviewer':'reviewer'});base=root/'project';base.mkdir();(base/'report.json').write_text('{}')
            m=Manifest(base/'manifest.json',project='synthetic-sound-coverage-fixture',trust=trust);m.register('report','sound-worker-report','report.json')
            m.record('report','listening','NEEDS REVIEW',args[4],SM.LISTEN_RULES,tool='metadata fixture only');v=m.verdict('report','listening',SM.LISTEN_RULES);f=v['evidence'][1]
            self.assertFalse(m._resolved('report',v,f));m.resolve('report','listening',f['finding'],people['reviewer'],'disposable scope fixture only','synthetic metadata, no actual hearing',SM.LISTEN_RULES)
            self.assertTrue(m._resolved('report',v,f));d,used=O.native_sound_answers(*args,m._resolved('report',v,f))
            self.assertTrue(all(d['SND-10',q['id']]['state']==O.MET for q in args[2]));self.assertIn(args[4][1]['key'],used)
            (base/'report.json').write_text('{"changed":true}');m.register('report','sound-worker-report','report.json');self.assertFalse(m._resolved('report',v,f))
        self.assertEqual(before,args)
    def test_exact_registered_procedural_native_intent_and_foreign_guard(self):
        # Real manifest and disposable signatures. The raw audio-decode
        # witnesses themselves are *synthetic mock metadata* only; actual
        # decoder/provider/PCM and live reviewer enrollment are not invoked.
        from unittest.mock import patch
        import gateset as GS,json
        from studio import native_obligation_intent as NOI
        from gates import soundtrack as ST
        a=list(docs());sound,motion,cues,rows,listen,pin,lv=a
        sound.update(format='sound-plan-2',cues=cues);coverage=[dict(id=q['id'],kind=q['kind'],i=[n,n]) for n,q in enumerate(cues)]
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp).resolve();trust,people=keys.make(root/'keys',{'owner':'owner','reviewer':'reviewer'});base=root/'project';base.mkdir();m=Manifest(base/'manifest.json',project='synthetic-native-sound',trust=trust)
            def put(i,k,d,parents=(),guards=()):
                f=base/(i+'.json');f.write_text(json.dumps(d));m.register(i,k,f.name,parents=parents,guard_parents=guards);return m.d['artifacts'][i]
            mo=put('motion','motion',motion);s=put('sound','sound-plan',sound,['motion']);pick=lambda x:{k:x[k] for k in ('id','kind','version','fp','sha256')}
            d=dict(format=NOI.RULES,authority='NATIVE_EXPECTED_OBLIGATIONS_ONLY_NOT_MEASURED_OUTPUT',roles={'sound':pick(s),'motion':pick(mo)},rates={str(r):{} for r in sound['rates']},coverage={'sound':coverage})
            put('intent',NOI.KIND,d,['motion','sound']);put('soundtrack','soundtrack',{},['motion','sound']);r=put('sound-worker-report','sound-worker-report',{},['motion','sound']);pin=SM.pin('sound-worker-report',r)
            for f in rows:
                if f['rule']=='SND-10':f['listening_successor']['report']=pin
            m.source('disposable metadata fixture only, no audio',True,people['owner']);m.record('sound-worker-report','listening','NEEDS REVIEW',listen,lv,tool='fixture metadata only');v=m.verdict('sound-worker-report','listening',lv);ls=v['evidence'];m.resolve('sound-worker-report','listening',ls[1]['finding'],people['owner'],'synthetic owner QA','no media; disposable fixture only',lv)
            self.assertTrue(m._resolved('sound-worker-report',v,ls[1]));self.assertFalse(O.native_listening_resolved(m,'sound-worker-report',v,ls[1]))
            m.resolve('sound-worker-report','listening',ls[1]['finding'],people['reviewer'],'synthetic QA','no media; disposable fixture scope',lv)
            self.assertTrue(O.native_listening_resolved(m,'sound-worker-report',v,ls[1]))
            policy={'gates':{NOI.KIND:{'native-obligations':NOI.RULES},'soundtrack':{'soundtrack':ST.RULES},'sound-worker-report':{'listening':lv}}}
            def pack():return dict(files=O.files_now(m),artifacts={'movement':'motion','soundtrack':'soundtrack'},sound=coverage,movement=motion)
            with patch.object(GS,'witness_rows',side_effect=lambda m,i,*_: [{'rule':'NOI-01','verdict':'PASS'}] if i=='intent' else rows if i=='soundtrack' else ls if i=='sound-worker-report' else None):
                ans,used,ids=O.native_sound_projection(m,pack(),policy);self.assertEqual(ids,{q['id'] for q in cues});self.assertTrue(all(ans['SND-10',i]['state']==O.MET for i in ids))
                # Wrong source role as guard cannot qualify; no scalar scope
                # patch can expand or substitute the registered native source.
                m.register('intent',NOI.KIND,'intent.json',parents=['motion'],guard_parents=['sound'])
                self.assertEqual(O.native_sound_projection(m,pack(),policy),({},set(),set()))
    def test_incomplete_or_foreign_scope_never_settles(self):
        for fault in ('wrong-cue','duplicate-cue','foreign-report','wrong-pcm','wrong-scope','missing-signed-finding','missing-rate','short-readings','real-failure'):
            a=list(copy.deepcopy(docs()));rows,ls=a[3:5]
            if fault=='wrong-cue':rows[-1]['units']=['walk-1']
            elif fault=='duplicate-cue':rows[-2]['units']=['walk-1','walk-1']
            elif fault=='foreign-report':rows[-1]['listening_successor']['report']={'id':'foreign'}
            elif fault=='wrong-pcm':ls[1]['pcm_sha256']=dict(effects='1'*64,voice='2'*64,mix='3'*64)
            elif fault=='wrong-scope':ls[1]['units']=[[0,47998]]
            elif fault=='missing-signed-finding':ls.pop()
            elif fault=='missing-rate':rows.pop(1)
            elif fault=='short-readings':rows[2]['units']=[[0,198]]
            else:rows[3]['verdict']='FAIL'
            d,used=O.native_sound_answers(*a,True)
            self.assertFalse(any(d.get(('SND-10',q['id']),{}).get('state')==O.MET for q in a[2]),fault)
            self.assertFalse(any(f['key'] in used for f in rows if f['verdict']=='FAIL'),fault)
if __name__=='__main__':unittest.main(verbosity=2)
