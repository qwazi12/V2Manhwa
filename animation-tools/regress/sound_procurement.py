"""Two actual unrelated native fixture timelines, inert metadata sources only.
No audio generation/decode, codec invocation or source transfer.
"""
import sys,unittest,tempfile,copy,importlib.util,os,json
from pathlib import Path
from unittest.mock import patch
R=Path(__file__).resolve().parents[1];sys.path[:0]=[str(R),str(R/'studio'),str(R/'regress')]
from finish import sound_procurement as P,sound_assets as A,reviewed_sound as RS
from motion import worker as W
from gateset import Ctx

class Tests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        spec=importlib.util.spec_from_file_location('reviewed_fixture',R/'regress/reviewed_sound.py');mod=importlib.util.module_from_spec(spec);spec.loader.exec_module(mod);cls.fixture=mod.Tests;cls.fixture.setUpClass()
    @classmethod
    def tearDownClass(cls):cls.fixture.tearDownClass()
    def project(self,h,k):
        m,ids,put,people,assets=self.fixture().project(h,k);ids=[i for i in ids if i!='request'];put('inventory','data',dict(format=P.INVENTORY,assets=assets));ids.append('inventory') if 'inventory' not in ids else None
        m.source('exact inert original fixture inventory scope',True,people['owner']);return m,ids,put,people,assets
    def test_actual_native_local_handoff(self):
        meta=dict(rate=48000,channels=1,samples_per_channel=9600,encoding='PCM16LE_RIFF_WAVE')
        for k in (0,1):
            with tempfile.TemporaryDirectory() as t,patch.object(A,'pcm_header',return_value=meta):
                m,ids,put,people,assets=self.project(Path(t).resolve(),k)
                for asset in assets:
                    for w,g,rv,who in [('rights','source-rights',A.SOURCE_RIGHTS,'owner'),('listening','source-listening',A.SOURCE_LISTEN,'reviewer')]:
                        r=A.source_review_row(m,asset['blob']['id'],asset,w);m.record(asset['blob']['id'],g,'PASS',[r],rv,by=people[who])
                d=P.build(m,ids);self.assertFalse(d['provider_authorized']);self.assertFalse(d['production_eligible']);self.assertEqual(len(d['rows']),5 if k==0 else 0)
                choices=[dict(cue=r['cue'],asset=next(x['asset'] for x in r['options'] if x['status']=='CURRENT_RIGHTS_LISTENING_CANDIDATE')) for r in d['rows']];h=P.request(m,ids,choices)
                self.assertEqual(len(h['request']['assignments']),len(choices));self.assertEqual(h['request']['format'],RS.REQUEST);self.assertFalse(h['production_eligible'])
                # Exact existing reviewed work entry consumes the proposed
                # request after explicit fixture registration. No approval.
                put('candidate-request','data',h['request']);E,cat,rows=RS.work(m,[*h['source_ids'],'candidate-request'],'candidate-request');self.assertEqual(len(rows),len(choices));self.assertEqual(E['samples_per_channel'],d['samples_per_channel'])
                put('procurement',P.KIND,d,ids,draft=True);c=Ctx(R,{},m.file('procurement'),m=m,id='procurement')
                # Request registration changes source permission if newly
                # added to root scope. Rebuild current diagnosis, never carry
                # old signature authority silently.
                d2=P.build(m,ids);put('procurement',P.KIND,d2,ids,draft=True);self.assertEqual([x['verdict'] for x in P.gate(c)],['PASS','NEEDS REVIEW'])
    def test_actual_missing_or_stale_source(self):
        with tempfile.TemporaryDirectory() as t:
            m,ids,put,people,assets=self.project(Path(t).resolve(),0);d=P.build(m,ids);self.assertTrue(d['rows']);self.assertTrue(all(r['status']=='ACQUIRE_OR_CLEAR_EXACT_LOCAL_ASSET' for r in d['rows']));self.assertTrue(all(not any(o['status']=='CURRENT_RIGHTS_LISTENING_CANDIDATE' for o in r['options']) for r in d['rows']))
            with self.assertRaises(ValueError):P.request(m,ids,[dict(cue=d['rows'][0]['cue'],asset=assets[0]['id'])])
            with self.assertRaises(ValueError):P.build(m,[i for i in ids if i!='source'])
            put('procurement',P.KIND,d,ids,draft=True);c=Ctx(R,{},m.file('procurement'),m=m,id='procurement');self.assertEqual(P.gate(c)[0]['verdict'],'PASS')
            # Ordinary shipped trusted metadata coordinator, exact stage and
            # private empty attempt folder; no external process or media.
            spec=importlib.util.spec_from_file_location('run',R/'studio/run.py');RUN=importlib.util.module_from_spec(spec);sys.modules['run']=RUN;spec.loader.exec_module(RUN)
            from studio import department_graph as DG
            worker,dept,makes=DG.declaration('sound-procurement','procure',{'output_id':'actual-procurement'})
            st=dict(id='procure',department=dept,run=['{py}',worker,'sound-procurement'],inputs=ids,makes=makes,diagnostic=True);project=dict(name=m.project,stages=[st]);self.assertEqual(RUN.coordinator_mode(st),'sound-procurement');self.assertFalse(RUN.media_stage(st))
            out=m.root/'.staging'/('inert-'+str(os.getpid()))/'procure-1';out.mkdir(parents=True);receipt=RUN.coordinator_call('sound-procurement',m,project,ids,[],out,declared=makes[0]);self.assertFalse(receipt['provider_authorized']);self.assertEqual(json.loads((out/P.PATH).read_bytes()),d);self.assertEqual([x.name for x in out.iterdir()],[P.PATH])
            q=m.file('proof');q.write_bytes(q.read_bytes()+b' changed');self.assertEqual(P.gate(c)[0]['verdict'],'FAIL')
    def sign_sources(self,m,people,assets):
        for asset in assets:
            for w,g,rv,who in [('rights','source-rights',A.SOURCE_RIGHTS,'owner'),('listening','source-listening',A.SOURCE_LISTEN,'reviewer')]:
                r=A.source_review_row(m,asset['blob']['id'],asset,w);m.record(asset['blob']['id'],g,'PASS',[r],rv,by=people[who])
    def test_clearance_exact_candidate(self):
        meta=dict(rate=48000,channels=1,samples_per_channel=9600,encoding='PCM16LE_RIFF_WAVE')
        with tempfile.TemporaryDirectory() as t,patch.object(A,'pcm_header',return_value=meta):
            m,ids,put,people,assets=self.project(Path(t).resolve(),0);self.sign_sources(m,people,assets)
            d=P.build(m,ids);put('procurement',P.KIND,d,ids,draft=True);c=Ctx(R,{},m.file('procurement'),m=m,id='procurement')
            rows=P.clearance_gate(c);good={r['entity'] for r in rows if r['verdict']=='PASS'}
            self.assertEqual(good,{'source',*(r['cue'] for r in d['rows'])},rows)
            self.assertFalse(d['production_eligible']);self.assertFalse(d['provider_authorized'])
    def test_attribution_condition_survives_signed_source_clearance(self):
        meta=dict(rate=48000,channels=1,samples_per_channel=9600,encoding='PCM16LE_RIFF_WAVE')
        with tempfile.TemporaryDirectory() as t,patch.object(A,'pcm_header',return_value=meta):
            m,ids,put,people,assets=self.project(Path(t).resolve(),0)
            rights=RS.doc(m,'rights');rights['attribution']='Fixture creator — exact licensed credit.'
            put('rights','data',rights);assets[0]['rights']=RS.exact_ref('rights',m)
            put('inventory','data',dict(format=P.INVENTORY,assets=assets))
            m.source('current inert fixture conditional licensed source; no delivery',True,people['owner'])
            self.sign_sources(m,people,assets)
            self.assertTrue(A.verify_source_reviews(m,assets[0]))
            d=P.build(m,ids)
            self.assertTrue(d['rows']);self.assertTrue(all(r['status']=='HOLD_REQUIRED_DELIVERY_ATTRIBUTION' for r in d['rows']))
            self.assertTrue(all(o['binding']['attribution_requirement']['text']==rights['attribution'] for r in d['rows'] for o in r['options']))
            with self.assertRaises(ValueError):P.request(m,ids,[dict(cue=d['rows'][0]['cue'],asset=assets[0]['id'])])
            put('procurement',P.KIND,d,ids,draft=True);c=Ctx(R,{},m.file('procurement'),m=m,id='procurement')
            verdict=P.clearance_gate(c);self.assertTrue(all(x['verdict']=='NEEDS REVIEW' for x in verdict if x['entity']!='source'))
    def test_clearance_stale_or_unapproved(self):
        with tempfile.TemporaryDirectory() as t:
            m,ids,put,people,assets=self.project(Path(t).resolve(),0)
            d=P.build(m,ids);put('procurement',P.KIND,d,ids,draft=True);c=Ctx(R,{},m.file('procurement'),m=m,id='procurement')
            rows=P.clearance_gate(c);self.assertTrue(all(r['verdict']=='NEEDS REVIEW' for r in rows if r['entity']!='source'),rows)
            bad=copy.deepcopy(d);bad['rows'].pop();put('procurement',P.KIND,bad,ids,draft=True)
            self.assertEqual(P.clearance_gate(c)[0]['verdict'],'FAIL')
    def test_binding_clearance_exact(self):
        from finish import sound_editorial as E
        meta=dict(rate=48000,channels=1,samples_per_channel=9600,encoding='PCM16LE_RIFF_WAVE')
        with tempfile.TemporaryDirectory() as t,patch.object(A,'pcm_header',return_value=meta):
            m,ids,put,people,assets=self.project(Path(t).resolve(),0)
            d=P.build(m,ids);ed=E.selected(RS.entries(m,d['native_ids']))
            put('editorial','sound-editorial',ed,d['native_ids'],draft=True)
            request=dict(format=A.REQUEST,editorial=RS.exact_ref('editorial',m),assets=assets,assignments=[dict(cue=x['id'],asset=assets[0]['id'],asset_offset_samples=assets[0]['onset_sample']) for x in ed['cues']])
            put('binding-request','data',request);m.source('exact inert source scope after binding request',True,people['owner'])
            parents=['editorial','binding-request','blob','proof','rights']
            b=A.selected(RS.entries(m,parents));put('binding',A.KIND,b,parents,draft=True);c=Ctx(R,{},m.file('binding'),m=m,id='binding')
            before=A.binding_rights_gate(c);self.assertTrue(all(r['verdict']=='NEEDS REVIEW' for r in before if r['entity']!='source'),before)
            self.sign_sources(m,people,assets);after=A.binding_rights_gate(c)
            self.assertEqual({r['entity'] for r in after if r['verdict']=='PASS'},{'source',*(x['id'] for x in ed['cues'])},after)
            self.assertFalse(b['production_eligible'])
            bad=copy.deepcopy(b);bad['bindings'].pop();put('binding',A.KIND,bad,parents,draft=True)
            self.assertEqual(A.binding_rights_gate(c)[0]['verdict'],'FAIL')
if __name__=='__main__':unittest.main(verbosity=2)
