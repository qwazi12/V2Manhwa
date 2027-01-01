"""Two actual unrelated numerical native timelines, disposable metadata-only
source rights/listening and late manifest decisions. No audio/media/codec.
"""
import sys,unittest,tempfile,importlib.util,copy,os,json
from pathlib import Path
from unittest.mock import patch
R=Path(__file__).resolve().parents[1];sys.path[:0]=[str(R),str(R/'studio'),str(R/'regress')]
from finish import sound_review_handoff as H,reviewed_sound as RS,sound_assets as A,sound_procurement as P,local_sfx_mix as L,local_sfx_package as LP
from gateset import Ctx

class Tests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        spec=importlib.util.spec_from_file_location('reviewed_fixture',R/'regress/reviewed_sound.py');mod=importlib.util.module_from_spec(spec);spec.loader.exec_module(mod);cls.fixture=mod.Tests;cls.fixture.setUpClass()
    @classmethod
    def tearDownClass(cls):cls.fixture.tearDownClass()
    def project(self,h,k):
        m,ids,put,people,assets=self.fixture().project(h,k,with_request=False);native=list(ids);put('inventory','data',dict(format=P.INVENTORY,assets=assets))
        for rel in (RS.COMMAND,L.COMMAND,'finish/sound_editorial.py','finish/sound_assets.py','finish/sound_worker.py','finish/sound_master.py','finish/sound_review_handoff.py'):
            m.register('src:'+rel,'code',str((R/rel).resolve()))
        m.source('exact original inert fixture and local inventory',True,people['owner'])
        for z in assets:
            for kind,gate,rv,who in [('rights','source-rights',A.SOURCE_RIGHTS,'owner'),('listening','source-listening',A.SOURCE_LISTEN,'reviewer')]:
                v=A.source_review_row(m,z['blob']['id'],z,kind);m.record(z['blob']['id'],gate,'PASS',[v],rv,by=people[who])
        d=P.build(m,[*native,'inventory']);choices=[dict(cue=r['cue'],asset=next(x['asset'] for x in r['options'] if x['status']=='CURRENT_RIGHTS_LISTENING_CANDIDATE')) for r in d['rows']];req=P.request(m,[*native,'inventory'],choices);selected=req['source_ids'];self.assertEqual(set(selected),set(native))
        return m,selected,put,people,req['request'],req
    def test_late_native_procurement_to_master_lineage_without_new_source_root(self):
        meta=dict(rate=48000,channels=1,samples_per_channel=9600,encoding='PCM16LE_RIFF_WAVE')
        for k in (0,1):
            with tempfile.TemporaryDirectory() as t,patch.object(A,'pcm_header',return_value=meta):
                m,sel,put,people,req,proc=self.project(Path(t).resolve(),k);scope=m.source_scope();source_event=m.d['source']['event'];i,ed,cat,rows,payload=H.source_plan(m,sel,req)
                with self.assertRaises(ValueError):RS.derive(m,sel)
                m.record(i,H.ASSIGN,'PASS',[H.assignment_row(payload)],H.RULES,by=people['owner'])
                decisions=[dict(id=t['id'],scope_sha256=t['scope_sha256'],decision=t['allowed'][0],evidence='Exact inert fixture independent native review; no actual audio.') for t in RS.obligations(ed,cat,rows)]
                self.assertEqual(proc['late_owner_review']['evidence'],H.assignment_row(payload))
                line=H.semantic_row(m,sel,req,decisions);m.record(i,H.SEMANTIC,'PASS',[line],H.RULES,by=people['owner'])
                with self.assertRaises(ValueError):RS.derive(m,sel)
                m.record(i,H.SEMANTIC,'PASS',[line],H.RULES,by=people['reviewer']);d=RS.derive(m,sel);self.assertEqual(d['review_mode'],'LATE_MANIFEST_SOUND_PLAN_DECISIONS');self.assertEqual(len(d['bindings']),5 if k==0 else 0)
                # Actual ordinary run coordinator: exact source/guard roles,
                # normal upstream authority refusal first. In the positive
                # serialization control ONLY the upstream unrelated art/native
                # production approval is mocked; actual late proof/gate isn't.
                spec=importlib.util.spec_from_file_location('run',R/'studio/run.py');RUN=importlib.util.module_from_spec(spec);sys.modules['run']=RUN;spec.loader.exec_module(RUN)
                guards=[x for x,a in m.d['artifacts'].items() if a['kind']=='code'];from finish import production_cels as PC
                dec=dict(id='binding',kind=RS.KIND,path=RS.OUTPUT);st=dict(id='binding-stage',run=['{py}',RS.COMMAND,'build'],cwd='.',inputs=sel,makes=[dec]);project=dict(name=m.project,stages=[st]);self.assertEqual(RUN.coordinator_mode(st),'reviewed-sfx-binding');self.assertFalse(RUN.media_stage(st))
                out=m.root/'.staging'/('inert-'+str(os.getpid()))/'binding-1';out.mkdir(parents=True)
                with self.assertRaises(ValueError):RUN.coordinator_call('reviewed-sfx-binding',m,project,sel,guards,out,declared=dec)
                self.assertFalse(list(out.iterdir()))
                with patch.object(PC,'approved'):
                    receipt=RUN.coordinator_call('reviewed-sfx-binding',m,project,sel,guards,out,declared=dec)
                self.assertFalse(receipt['release']);self.assertEqual(json.loads((out/RS.OUTPUT).read_bytes()),d)
                m.register('binding',RS.KIND,str((out/RS.OUTPUT).relative_to(m.root)),parents=sel,guard_parents=guards);c=Ctx(R,{},m.file('binding'),m=m,id='binding');self.assertEqual(RS.gate(c)[0]['verdict'],'PASS')
                with self.assertRaises(ValueError):L.derive(m,'binding',{})
                for kind,gate,who in [('rights',H.RIGHTS,'owner'),('listening',H.LISTEN,'reviewer')]:m.record('binding',gate,'PASS',[H.local_row(m,'binding',d,kind)],H.RULES,by=people[who])
                plan=L.derive(m,'binding',{});self.assertFalse(plan['production_eligible']);self.assertEqual(len(plan['cues']),len(d['bindings']))
                dec=dict(id='mix-plan',kind=L.KIND,path=L.OUTPUT);st=dict(id='mix-stage',run=['{py}',L.COMMAND,'plan'],cwd='.',inputs=['binding'],makes=[dec]);project=dict(name=m.project,stages=[st]);self.assertEqual(RUN.coordinator_mode(st),'local-sfx-plan');self.assertFalse(RUN.media_stage(st));out=m.root/'.staging'/('inert-'+str(os.getpid()))/'mix-1';out.mkdir(parents=True)
                with patch.object(PC,'approved'):
                    receipt=RUN.coordinator_call('local-sfx-plan',m,project,['binding'],guards,out,declared=dec)
                self.assertFalse(receipt['release']);self.assertEqual(json.loads((out/L.OUTPUT).read_bytes()),plan);m.register('mix-plan',L.KIND,str((out/L.OUTPUT).relative_to(m.root)),parents=['binding'],guard_parents=guards);c=Ctx(R,{},m.file('mix-plan'),m=m,id='mix-plan');self.assertEqual([x['verdict'] for x in L.gate(c)],['PASS','PASS'])
                lin=LP.source_lineage(m,'binding');self.assertEqual(lin['roles']['motion']['id'],'motion');self.assertEqual(lin['roles']['shots']['id'],'shots');self.assertEqual(lin['roles']['sound_plan']['id'],'sound');self.assertIsNone(lin['source_voice'])
                self.assertEqual(m.source_scope(),scope);self.assertEqual(m.d['source']['event'],source_event);self.assertTrue(m.source_ok());self.assertTrue(all(x not in m.d['artifacts'] for x in ('request','review','rights-assignment','listening-assignment')))
                # Changed/replaced current owner signature invalidates exact
                # semantic decision even with identical request/asset bytes.
                m.record(i,H.ASSIGN,'PASS',[H.assignment_row(payload)],H.RULES,by=people['owner']);self.assertEqual(RS.gate(Ctx(R,{},m.file('binding'),m=m,id='binding'))[0]['verdict'],'FAIL')
    def test_actual_missing_or_foreign_role_held(self):
        with tempfile.TemporaryDirectory() as t,patch.object(A,'pcm_header',return_value=dict(rate=48000,channels=1,samples_per_channel=9600,encoding='PCM16LE_RIFF_WAVE')):
            m,sel,put,people,req,proc=self.project(Path(t).resolve(),0);i,ed,cat,rows,payload=H.source_plan(m,sel,req)
            for bad in ([x for x in sel if x!='motion'],[*sel,'inventory']):
                with self.assertRaises(ValueError):H.source_plan(m,bad,req)
            q=copy.deepcopy(req);q['assignments'][0]['asset_offset_samples']+=1
            j,e,c,r,p=H.source_plan(m,sel,q);m.record(i,H.ASSIGN,'PASS',[H.assignment_row(p)],H.RULES,by=people['owner']);tasks=RS.obligations(e,c,r);bad=[dict(id=x['id'],scope_sha256=x['scope_sha256'],decision=x['allowed'][0] if x['allowed'] else 'USE_EXACT_LOCAL_CUE',evidence='Inert invalid offset cannot waive native acoustic cause') for x in tasks]
            with self.assertRaises(ValueError):H.semantic_row(m,sel,q,bad)
    def test_unsigned_manual_packets_two_native_sources(self):
        from studio import sound_review_packet as T
        meta=dict(rate=48000,channels=1,samples_per_channel=9600,encoding='PCM16LE_RIFF_WAVE')
        for k in (0,1):
            with tempfile.TemporaryDirectory() as t,patch.object(A,'pcm_header',return_value=meta):
                m,ids,put,people,assets=self.fixture().project(Path(t).resolve(),k,with_request=False);native=list(ids);put('inventory','data',dict(format=P.INVENTORY,assets=assets));m.source('exact original inert fixture inventory',True,people['owner'])
                def stage(sid,cmd,mode,selected,kind,path):return dict(id=sid,run=['{py}',cmd,mode],inputs=selected,makes=[dict(id=sid+'.out',kind=kind,path=path)])
                project=dict(name=m.project,stages=[stage('proc',P.COMMAND,'sound-procurement',[*native,'inventory'],P.KIND,P.PATH),stage('binding',RS.COMMAND,'build',native,RS.KIND,RS.OUTPUT),stage('mix',L.COMMAND,'plan',['binding.out'],L.KIND,L.OUTPUT)])
                def packet(mode,request,stage='binding'):
                    before=m.path.read_bytes();o=T.packet(m,project,stage,mode,request);self.assertEqual(m.path.read_bytes(),before);self.assertFalse(o['approved']);self.assertFalse(o['media_authorized']);return o
                for a in assets:
                    for mode,person,kind in [('source-rights','owner','rights'),('source-listening','reviewer','listening')]:
                        p=packet(mode,dict(procurement_stage='proc',asset=a['id']))['manual_packet'];self.assertEqual(p['role'],person);self.assertEqual(p['unsigned_evidence'],A.source_review_row(m,a['blob']['id'],a,kind));m.record(a['blob']['id'],p['gate'],'PASS',[p['unsigned_evidence']],p['rule_version'],by=people[person])
                with self.assertRaises(ValueError):packet('semantic-work',{})
                dp=P.build(m,[*native,'inventory']);choices=[dict(cue=r['cue'],asset=next(x['asset'] for x in r['options'] if x['status']=='CURRENT_RIGHTS_LISTENING_CANDIDATE')) for r in dp['rows']]
                p=packet('assignment',dict(procurement_stage='proc',choices=choices))['manual_packet'];self.assertEqual(p['role'],'owner');m.record(p['artifact']['id'],p['gate'],'PASS',[p['unsigned_evidence']],p['rule_version'],by=people['owner'])
                w=packet('semantic-work',{})['work'];self.assertFalse(w['blocked'])
                with self.assertRaises(ValueError):packet('semantic',{'decisions':[]})
                decisions=[dict(id=q['id'],scope_sha256=q['scope_sha256'],decision=q['allowed'][0],evidence='Disposable independent native metadata fixture; no actual listening.') for q in w['tasks']]
                bad=copy.deepcopy(decisions);bad[0]['scope_sha256']='f'*64
                with self.assertRaises(ValueError):packet('semantic',{'decisions':bad})
                p=packet('semantic',{'decisions':decisions})['manual_packet'];self.assertEqual(p['role'],'reviewer');m.record(p['artifact']['id'],p['gate'],'PASS',[p['unsigned_evidence']],p['rule_version'],by=people['reviewer'])
                d=RS.derive(m,native);put('binding.out',RS.KIND,d,native)
                for mode,person in [('assignment-rights','owner'),('assignment-listening','reviewer')]:
                    p=packet(mode,{},stage='mix')['manual_packet'];self.assertEqual(p['role'],person);m.record(p['artifact']['id'],p['gate'],'PASS',[p['unsigned_evidence']],p['rule_version'],by=people[person])
                self.assertEqual(len(L.derive(m,'binding.out',{})['cues']),5 if k==0 else 0)
                # Wrong selected scope must not mint a signable template.
                project['stages'][1]['inputs']=[x for x in native if x!='motion']
                with self.assertRaises(ValueError):packet('semantic-work',{})
if __name__=='__main__':unittest.main(verbosity=2)
