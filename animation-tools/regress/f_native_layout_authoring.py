"""Current source-root lifecycle and independent proposed layout metadata.
No real signatures, provider/media, renderer or visual approval. Mocked
signature replay checks structure only; actual live positive remains deferred."""
import sys,copy,tempfile,unittest
from pathlib import Path
from unittest.mock import patch
from types import SimpleNamespace
R=Path(__file__).resolve().parents[1];sys.path[:0]=[str(R),str(R/'regress')]
from studio import run as RUN,studio_app as APP,department_graph as DG,production_contract as P
from world import native_layout_authoring as N,source_proof as SP,background_gate as BG,background_plan as B
from grey3d.motion3_clock import MotionClock
from finish import production_cels as PC
from manifest import Manifest
from e3_backgrounds import Fixtures
H='a'*64
def art(i,k):return dict(id=i,kind=k,version=1,fp=H,sha256=H)
class Tests(unittest.TestCase):
    def setUp(self):
        self.f=Fixtures('/tmp',None);self.clock=MotionClock.from_motion(self.f.m);self.shots={'first':[0,19],'second':[20,40]}
        self.units={'u':dict(id='u',text='An independently authored square',kind='text'),'future':dict(id='future',text='Night comes',kind='text')};self.first={'u':0,'future':20};self.values={}
        self.story=art('story','story-source');self.req=dict(context={'story':PC.pin(self.story)},source_grant={'event':'existing'})
        self.packet=self.packet_for(self.f.l)
    def packet_for(self,L):
        expected,values=N.expected(L,self.clock.terminal_i,self.shots)
        rows=[]
        for k,w in expected.items():
            rows.append(dict(**w,relation='engineering-assumption',evidence=dict(artifact=PC.pin(self.story),unit='u',span=[0,4],quote='An i',method='author-choice',units=SP.field_units(k,values[k]),reason='explicit source-view authored assumption')))
        return dict(format=N.PACKET,request=PC.pin(art('request',N.REQUEST)),author='owner',layout=L,claims=rows)
    def check(self,p):
        return N.claims(p,self.req,self.values,self.clock,self.units,self.first,self.shots,{})
    def test_whole_state_coverage_and_exact_assumption(self):
        want,rows=self.check(self.packet)
        self.assertEqual(set(want),set(rows))
        self.assertEqual([k for k in rows if '/states/' in k],['/locations/0/states/0:40'])
        q=copy.deepcopy(self.packet);q['claims'][0]['evidence']['method']='known-fixture'
        with self.assertRaises(ValueError):self.check(q)
    def test_native_state_span_future_and_gaps(self):
        L=copy.deepcopy(self.f.l)
        for i in range(20,41):L['locations'][0]['states'][i]['lighting']='night'
        p=self.packet_for(L);k=next(x for x in p['claims'] if x['path'].endswith('20:40'))
        k['evidence'].update(unit='future',span=[0,5],quote='Night');self.check(p)
        k=next(x for x in p['claims'] if x['path'].endswith('0:19'));k['evidence'].update(unit='future',span=[0,5],quote='Night')
        with self.assertRaisesRegex(ValueError,'future'):self.check(p)
        L['locations'][0]['states'].pop(10)
        with self.assertRaisesRegex(ValueError,'state track'):self.packet_for(L)
    def test_unknown_duplicate_and_omitted_claim(self):
        p=copy.deepcopy(self.packet);p['claims'].pop()
        with self.assertRaisesRegex(ValueError,'incomplete'):self.check(p)
        p=copy.deepcopy(self.packet);p['claims'].append(p['claims'][0])
        with self.assertRaisesRegex(ValueError,'duplicate'):self.check(p)
        L=copy.deepcopy(self.f.l);L['locations'][0]['states'][7]['weather']='unknown'
        with self.assertRaisesRegex(ValueError,'unknown'):self.packet_for(L)
    def test_existing_source_scope_does_not_expand_with_derived_metadata(self):
        with tempfile.TemporaryDirectory() as tmp:
            base=Path(tmp);m=Manifest(base/'manifest.json','test-layout')
            def reg(i,k,d,parents=()):
                (base/(i+'.json')).write_bytes(SP.canon(d));m.register(i,k,i+'.json',parents=list(parents))
            reg('source','data',{'original':'already registered source'});before=m.source_scope()
            reg('request',N.REQUEST,{'derived':'request'},['source']);reg('result',N.RESULT,{'derived':'result'},['request'])
            self.assertEqual(m.source_scope(),before)
            reg('late-raw','data',{'wrong':'new source root'})
            self.assertNotEqual(m.source_scope(),before)
    def test_response_exact_review_identity_and_digest(self):
        ctx={k:k for k in ('motion','camera','picture-plan')}
        rec={'request':(None,art('request',N.REQUEST)),**{i:(None,art(i,i)) for i in ctx.values()}}
        rec['request'][1]['parents']=[];rec['request'][1]['guard_parents']=[]
        self.f.l['parents']={k:BG.pin(rec[ctx[v]][1]) for k,v in (('motion','motion'),('camera','camera'),('plan','picture-plan'))}
        pkt=self.packet_for(self.f.l);req=dict(self.req,context={'story':PC.pin(self.story)})
        ov=dict(by='owner',key_id='owner-key',event='owner-event',evidence=N.owner_evidence(pkt))
        rv=dict(by='reviewer',key_id='reviewer-key',event='reviewer-event',evidence=N.reviewer_evidence(pkt))
        mocked=(ctx,req['context'],{'plan':None},self.clock,self.units,self.first,self.shots,self.f.m,self.f.c,self.f.p,{})
        with patch.object(N,'request',return_value=req),patch.object(N,'numeric_context',return_value=mocked),patch.object(N,'data',return_value=req),patch.object(N,'signed',side_effect=[ov,rv]),patch.object(N,'source_locations') as locations,patch.object(N,'source_weather') as weather,patch.object(N,'source_lighting',return_value=[]) as lighting:
            d=N.approved_response(None,None,rec,'request');self.assertEqual(d['layout'],self.f.l);locations.assert_called_once();weather.assert_called_once();lighting.assert_called_once()
        bad={**rv,'key_id':ov['key_id']}
        with patch.object(N,'request',return_value=req),patch.object(N,'data',return_value=req),patch.object(N,'signed',side_effect=[ov,bad]):
            with self.assertRaisesRegex(ValueError,'independent'):N.approved_response(None,None,rec,'request')
        bad={**rv,'evidence':N.reviewer_evidence(dict(pkt,author='other'))}
        with patch.object(N,'request',return_value=req),patch.object(N,'data',return_value=req),patch.object(N,'signed',side_effect=[ov,bad]):
            with self.assertRaisesRegex(ValueError,'independent'):N.approved_response(None,None,rec,'request')
    def chapter_fixture(self):
        from plan import readings as RD,story as ST
        text='A stone room.\n\nA wooden door.';src=ST.text_source(text,'typed story');req=RD.request(text);panels=[];mapping=[]
        for j,u in enumerate(src['units']):
            pid='panel'+str(j);span=dict(panel=pid,at=u['at'],text=u['text'])
            panels.append(dict(panel=pid,credit_only=False,description={},analysis={},figures=[],elements=[],location={},spans=[span],analysis_sha256=('b' if j==0 else 'c')*64,crop_sha256=('d' if j==0 else 'e')*64))
            mapping.append(dict(unit=u['id'],at=u['at'],panel=pid,spans=[u['at']]))
        ctx=dict(format='chapter-reading-context-1',source_sha256=req['source_sha256'],ordered_panels=[p['panel'] for p in panels],panels=panels,reader_unit_map=mapping,registry_context={},world_reference=None,narration={'script':[],'segments':[]},unresolved=[])
        ctx['response_contract']=dict(format='chapter-reading-coverage-1',required=RD.chapter_requirements(ctx),instruction='Echo request_sha256 and chapter_context_sha256. Return chapter_coverage with exact kind/id/sha256 and status for every required row. Read spans need substantive exact records; unresolved source/context stays blocked. Context-only acknowledges evidence, not verified visual facts.')
        ctx['context_sha256']=RD.X.sha(ctx);req['chapter_context']=ctx;req['request_sha256']=RD.X.sha({k:v for k,v in req.items() if k!='request_sha256'})
        pac=dict(format='chapter-reader-package-1',request=req,request_sha256=req['request_sha256'],source_sha256=req['source_sha256'])
        return pac,src,{u['id']:j*20 for j,u in enumerate(src['units'])}
    def test_chapter_sentence_panel_exact_mapping(self):
        from plan import readings as RD
        pac,src,first=self.chapter_fixture();by=N.chapter_unit_panels(pac,src,first)
        self.assertEqual([x['panel_id'] for x in by.values()],['panel0','panel1'])
        # Self-resealed but wrong sentence/panel mapping must not pass.
        p=copy.deepcopy(pac);ctx=p['request']['chapter_context'];ctx['reader_unit_map'][0]['panel']='panel1';ctx['context_sha256']=RD.X.sha({k:v for k,v in ctx.items() if k!='context_sha256'})
        p['request']['request_sha256']=RD.X.sha({k:v for k,v in p['request'].items() if k!='request_sha256'});p['request_sha256']=p['request']['request_sha256']
        with self.assertRaises(ValueError):N.chapter_unit_panels(p,src,first)
    def test_chapter_panel_source_refs_bound(self):
        pac,src,first=self.chapter_fixture()
        rows={'package':art('package','data'),'story':art('story','story-source'),'csr':art('csr','chapter-source-record')}
        for i,k,h in [('a0','data','b'),('a1','data','c'),('p0','panel','d'),('p1','panel','e')]:rows[i]={**art(i,k),'sha256':h*64}
        def ref(i):return {('fingerprint' if k=='fp' else k):v for k,v in PC.pin(rows[i]).items() if k!='kind'}
        d=dict(package=ref('package'),inputs=[ref(i) for i in ('a0','a1','p0','p1')]);rec={i:(None,r) for i,r in rows.items()}
        class M:
            def _upstream(self,i):return {'package','a0','a1','p0','p1'}
        with patch.object(N,'data',side_effect=lambda rec,i:{'csr':d,'package':pac,'story':src}[i]):
            by=N.chapter_sources(M(),rec,'csr','story',first)
            self.assertEqual([x['panel']['id'] for x in by.values()],['p0','p1'])
            rows['p0']['sha256']='f'*64
            with self.assertRaises(ValueError):N.chapter_sources(M(),rec,'csr','story',first)
    def test_native_profile_closed_mode_no_late_raw(self):
        for src,mode in (('typed-text','native-generated'),('chapter-package','native-generated'),('chapter-package','native-reuse')):
            q=P.requirements(src,'wordless',['actor'],[24,48,60],character_mode=mode)
            self.assertNotIn('background-layout-input',q);self.assertIn(N.REQUEST,q['background-layout'].direct);self.assertEqual(q[N.RESULT].direct,(N.REQUEST,));self.assertIn(N.RESULT,q['environment-art-work-orders'].direct)
        for mode,n in ((N.REQUEST,8),(N.RESULT,1)):
            worker,department,outputs=DG.declaration(mode,'stage',{'output_id':'asset'});st=dict(id='stage',run=['{py}',worker,mode],department=department,inputs=[str(j) for j in range(n)],makes=outputs)
            self.assertEqual(RUN.coordinator_mode(st),mode);self.assertFalse(RUN.media_stage(st))
            APP.verify_data_graph({'stages':[st]})
            st['inputs']=[];self.assertRaises(ValueError,RUN.coordinator_mode,st)
if __name__=='__main__':unittest.main()
