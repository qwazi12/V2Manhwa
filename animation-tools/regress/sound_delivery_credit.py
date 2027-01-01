"""Actual native/source metadata and disposable test signatures only.
No actual audio, film, remote destination, provider or release."""
import copy,json,sys,tempfile,unittest,runpy,os,importlib.util
from pathlib import Path
from unittest.mock import patch
ROOT=Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT),str(ROOT/'regress'),str(ROOT/'studio')]
from finish import sound_delivery_credit as C,sound_assets as A,sound_editorial as E,reviewed_sound as RS,sound_review_handoff as H
from motion import worker as W
import gateset as GS,policy as PL
class Tests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.control=runpy.run_path(str(ROOT/'regress'/'reviewed_sound.py'))['Tests'];cls.control.setUpClass()
    @classmethod
    def tearDownClass(cls):cls.control.tearDownClass()
    def project(self,h,required=True):
        m,ids,put,people,assets=self.control().project(h,0,with_request=False)
        if required:
            r=RS.doc(m,'rights');r['attribution']='Fixture credit — exact author.\nFixture licensed source.'
            put('rights','data',r);assets[0]['rights']=RS.exact_ref('rights',m)
        ids=list(dict.fromkeys(ids));m.source('inert synthetic source only, not actual delivery',True,people['owner'])
        for a in assets:
            for name,g,rv,who in [('rights','source-rights',A.SOURCE_RIGHTS,'owner'),('listening','source-listening',A.SOURCE_LISTEN,'reviewer')]:
                row=A.source_review_row(m,a['blob']['id'],a,name);m.record(a['blob']['id'],g,'PASS',[row],rv,by=people[who])
        ed=E.selected(RS.entries(m,[i for i in ids if i not in ('blob','proof','rights')]))
        req=dict(format=RS.REQUEST,editorial_sha256=RS.SG.digest(ed),assets=assets,assignments=[dict(cue=x['id'],asset=assets[0]['id'],asset_offset_samples=assets[0]['onset_sample']) for x in ed['cues']])
        pid,_,_,_,payload=H.source_plan(m,ids,req);m.record(pid,H.ASSIGN,'PASS',[H.assignment_row(payload)],H.RULES,by=people['owner'])
        return m,ids,put
    def test_actual_registered_credit_work(self):
        spec=importlib.util.spec_from_file_location('run',ROOT/'studio/run.py');RUN=importlib.util.module_from_spec(spec);sys.modules['run']=RUN;spec.loader.exec_module(RUN)
        from studio import department_graph as DG,production_contract as PC
        meta=dict(rate=48000,channels=1,samples_per_channel=9600,encoding='PCM16LE_RIFF_WAVE')
        for required in (True,False):
            with tempfile.TemporaryDirectory() as t,patch.object(A,'pcm_header',return_value=meta):
                m,ids,put=self.project(Path(t).resolve(),required)
                q=C.build(m,ids);self.assertFalse(q['verified_delivery']);self.assertFalse(q['release'])
                self.assertEqual(len(q['credits']),int(required))
                if required:
                    credit=q['credits'][0];self.assertEqual(len(credit['cues']),5);self.assertEqual(credit['text'],q['proposed_exact_credit_block']);self.assertIsNone(credit['verified_delivery'])
                w,d,makes=DG.declaration(C.MODE,'credit',{'output_id':'work'});st=dict(id='credit',department=d,run=['{py}',w,C.MODE],inputs=ids,makes=makes,diagnostic=True);project=dict(name=m.project,stages=[st])
                self.assertEqual(RUN.coordinator_mode(st),C.MODE);self.assertFalse(RUN.media_stage(st))
                out=m.root/'.staging'/('inert-'+str(os.getpid()))/'credit-1';out.mkdir(parents=True)
                receipt=RUN.coordinator_call(C.MODE,m,project,ids,[],out,declared=makes[0]);self.assertFalse(receipt['production_release'])
                f=out/C.PATH;self.assertEqual(json.loads(f.read_bytes()),q);m.register('work',C.KIND,str(f.relative_to(m.root)),parents=ids,draft=True)
                g=GS.run_gates(m,'work',PL.POLICY,GS.Ctx(ROOT,{},f,m=m,id='work'));self.assertEqual(g['credit-work'],'NEEDS REVIEW',m.verdict('work','credit-work')['evidence'])
                self.assertTrue(any(x['rule']=='SDC-01' and x['verdict']=='PASS' for x in m.verdict('work','credit-work')['evidence']))
                self.assertTrue(any(x['rule']=='SDC-02' and x['verdict']=='NEEDS REVIEW' for x in m.verdict('work','credit-work')['evidence']))
                roles=PC.requirements('typed-text','wordless',['guard'],[24,48,60],sound_mode='local-sfx');self.assertTrue(roles[C.KIND].optional);self.assertEqual(roles[C.KIND].mode,'diagnostic')
                self.assertFalse(any(C.KIND in r.direct or C.KIND in r.guard_direct for r in roles.values()))
    def test_stale_source_and_no_delivery(self):
        meta=dict(rate=48000,channels=1,samples_per_channel=9600,encoding='PCM16LE_RIFF_WAVE')
        with tempfile.TemporaryDirectory() as t,patch.object(A,'pcm_header',return_value=meta):
            m,ids,put=self.project(Path(t).resolve());q=C.build(m,ids)
            with self.assertRaises(ValueError):C.build(m,[i for i in ids if i!='rights'])
            # Inert fixture metadata only, not real film or destination proof.
            workraw=W.canon(q);ref=lambda i,h:dict(id=i,version=1,fp='a'*64,sha256=h)
            work=ref('credit-work',W.sha(workraw));film=ref('future-film','f'*64)
            rb=dict(format=C.READBACK,work_order=work,film=film,destination=dict(platform='fixture',account_id='fictional',object_id='fictional-object'),visibility='PRIVATE',
                description='Example heading\n'+q['proposed_exact_credit_block']+'\nOther fixture text',source_locator='inert test only',observed_at='2026-12-31T23:00:00Z')
            raw=W.canon(rb);p=C.future_scope(workraw,work,film,raw,ref('future-readback',W.sha(raw)))
            self.assertFalse(p['actual_remote_delivery_verified']);self.assertFalse(p['release_authorized']);self.assertEqual(p['required_independent_roles'],['owner','reviewer'])
            self.assertNotEqual(C.future_review_row(p,'owner'),C.future_review_row(p,'reviewer'))
            for fault in ('paraphrase','substring','foreign-film','extra-verified','missing-text','wrong-time'):
                x=copy.deepcopy(rb)
                if fault=='paraphrase':x['description']=x['description'].replace('author','Author')
                elif fault=='substring':x['description']='prefix '+q['proposed_exact_credit_block']
                elif fault=='foreign-film':x['film']=dict(film,id='other')
                elif fault=='extra-verified':x['verified_delivery']=True
                elif fault=='wrong-time':x['observed_at']='fixture-time'
                else:x['description']=''
                b=W.canon(x)
                with self.subTest(fault=fault),self.assertRaises(ValueError):C.future_scope(workraw,work,film,b,ref('future-readback',W.sha(b)))
            # A literal matching readback plus an inert nonfilm record is
            # not a verified actual delivery. No actual film or destination.
            put('future-work',C.KIND,q,ids,draft=True)
            put('fake-film','data',dict(inert='not a film'),['future-work'])
            put('fake-readback','data',rb,['future-work','fake-film'])
            with self.assertRaises(ValueError):C.future_documentary_review(m,'future-work','fake-film','fake-readback')
            m.file('rights').write_bytes(m.file('rights').read_bytes()+b' ');m.register('rights','data',m.file('rights').name)
            with self.assertRaises(ValueError):C.build(m,ids)
if __name__=='__main__':unittest.main(verbosity=2)
