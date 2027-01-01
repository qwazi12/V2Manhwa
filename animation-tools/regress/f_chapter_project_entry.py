"""Exact local source -> reader -> diagnostic project tests.
No real provider/media: crop bytes below are non-decodable header-only fixtures.
"""
import hashlib,json,os,struct,sys,tempfile,unittest,uuid
from pathlib import Path
R=Path(__file__).resolve().parents[1];sys.path[:0]=[str(R),str(R/'studio'),str(R/'regress')]
from studio import chapter_project_entry as E, signer as SG
from series import catalog as C, intake, registry as REG, reader_bridge as RB
from plan import readings as RD
import keys, run as RUN
T='2026-12-31T00:00:00Z'
def sha(b):return hashlib.sha256(b).hexdigest()
def ref(p,b):p.write_bytes(b);return dict(path=str(p),sha256=sha(b))
def j(p,x):return ref(p,RB.canon(x))
class Tests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp=tempfile.TemporaryDirectory();cls.root=Path(cls.tmp.name).resolve()
        cls.trust,cls.people=keys.make(cls.root/'keys',{'owner':'owner','reviewer':'reviewer'})
    @classmethod
    def tearDownClass(cls):cls.tmp.cleanup()
    def setUp(self):
        self.case=tempfile.TemporaryDirectory(dir=self.root);self.addCleanup(self.case.cleanup);self.d=Path(self.case.name)
    def go(self,s):
        b=RB.canon(s);return E.entry(b,sha(b),self.d,trust=self.trust)
    def typed(self,name,who,place,verb):
        txt=f'A {who} {verb} in a {place}.'
        source=ref(self.d/(name+'.txt'),txt.encode())
        files=[]
        for prefix in ('a','b'):
            forword='sit' if verb=='sits' else 'wait'
            doc=dict(format=RD.FORMAT,reader='reader-'+prefix,kind='person',recorded_as='fixture',made_at=T,source_sha256=sha(txt.encode()),records=[
                dict(id=prefix+'person',type='entity',unit='000_001',quote='A '+who,what='person',name=who),
                dict(id=prefix+'place',type='entity',unit='000_001',quote='a '+place,what='place',name=place),
                dict(id=prefix+'act',type='event',unit='000_001',quote=verb,verb=forword,actor=prefix+'person',places=[['in',prefix+'place']],already=True)])
            files.append(j(self.d/(name+'-'+prefix+'.json'),doc))
        reg=RD.new_register(txt)
        for q in files:RD.register(reg,Path(q['path']).read_bytes(),txt,T)
        rr=j(self.d/(name+'-register.json'),reg)
        return dict(format=E.FORMAT,name=name,mode='typed-text',source=dict(ref=source),seconds='natural',factory=dict(fps=[24,48,60]),reader_pair=dict(first=files[0],second=files[1],register=rr))
    def make_manifest(self,series,n,who):
        d=self.d/(series+'-'+str(n));(d/'crops').mkdir(parents=True);(d/'records').mkdir()
        desc=[];script=[];segments=[]
        for k in (1,2):
            pid=f'page001_panel_{k:03}';short=f'001_{k:03}'
            # Header metadata only; no PNG IDAT/pixels are made.
            (d/'crops'/(pid+'.png')).write_bytes(b'\x89PNG\r\n\x1a\n'+b'\0'*8+struct.pack('>II',4,3)+f'{series}{n}{k}'.encode())
            desc.append(dict(panel_id=pid,width=4,height=3,file=pid+'.png',role='art',visual_description=f'{who} stands.',ocr_text='',lines=[]))
            j(d/'records'/(short+'.json'),dict(panel=short,size_px=[4,3],summary=f'{who} stands.',setting='A room.',characters=[dict(who=who,action_now='stands',confidence='certain')],elements=[],text=[],unsure_about=[]))
            script.append(dict(scene_id=k,panel_ids=[pid],text=f'{who} waits in the room.'))
            segments.append(dict(seg_index=k-1,panel_id=pid,start=k-1,end=k,beats=[]))
        j(d/'descriptions.json',desc);j(d/'script.json',script);j(d/'segments.json',segments)
        j(d/'project.json',dict(series=series,url='https://example.invalid/comics/'+series+'/chapter/'+str(n),chapter=str(n),duration=2,n_segments=2))
        return intake.manifest(d,records=d/'records')
    def chapter(self,series='cedar',who='Mira'):
        m=self.make_manifest(series,1,who);future=self.make_manifest(series,2,who)
        c=C.new(series);doc=(series+' original source grant only fixture').encode();permission=C.permit(c,'grant','owner',T,sha(doc))
        loc=C.from_manifest(c,m,'test-supplier',T,'grant',b'test fixture secret scope')
        loc.update(C.from_manifest(c,future,'test-supplier',T,'grant',b'test fixture secret scope'))
        C.add_fact(c,'current-fact',who.lower(),'location','room',[C.span(c,1,m['panels'][0]['id'])])
        C.add_fact(c,'future-fact',who.lower(),'condition','NOT-YET-KNOWN',[C.span(c,2,future['panels'][0]['id'])])
        sig=C.permission_facts(c,c['permissions'][0]);owner=self.people['owner'];sig.update(signer=owner.principal,key_id=owner.id,event=uuid.uuid4().hex,time=T)
        sig=dict(sig,sig=owner.sign(SG.canon(sig)))
        reg=REG.Registry(self.d/'registry',series);reg.register_chapter(m)
        p=m['panels'][0];evidence=[dict(chapter=1,panel=p['id'],kind='crop',sha256=p['crop']['sha256'])]
        for label,kind in [(who,'character'),('room','location')]:
            g,_=reg.put(dict(id=series+':'+label.lower(),kind=kind,name=label,status='source-confirmed',level=1 if kind=='character' else None,evidence=evidence))
            self.assertFalse(any(z['verdict']=='FAIL' for z in g),g)
        reg.save();r=reg.d
        scope=dict(format='chapter-reading-scope-1',version=1,series_id=series,chapter=1,variant=m.get('variant'),edition=m.get('edition'),ordered_panels=[p['id'] for p in m['panels']],manifest_sha256=m['manifest_sha256'],registry_sha256=r['registry_sha256'],registry_as_of_chapter=1,prior_manifests=[],cast_bindings=[dict(panel=p['id'],figure=0,entity=series+':'+who.lower()) for p in m['panels']])
        source=dict(catalog=j(self.d/(series+'-catalog.json'),c),manifest=j(self.d/(series+'-manifest.json'),m),registry=j(self.d/(series+'-registry.json'),r),scope=j(self.d/(series+'-scope.json'),scope),locator_map=j(self.d/(series+'-locators.json'),loc),permission_records={'grant':dict(document=ref(self.d/(series+'-permission.txt'),doc),signature=j(self.d/(series+'-signature.json'),sig))},at=T)
        return dict(format=E.FORMAT,name=series,mode='chapter',source=source,seconds='natural',factory=dict(fps=[24]))
    def test_two_typed_stories_actual_factory_diagnostic_plan(self):
        for name,person,place,verb in [('cook','cook','kitchen','sits'),('guard','guard','yard','stands')]:
            out=self.go(self.typed(name,person,place,verb))
            self.assertEqual(out['status'],'NEEDS REVIEW',out)
            self.assertTrue(out['candidate_plan'])
            plan=json.loads(Path(out['candidate_plan']['path']).read_text());self.assertTrue(all(v%2==0 for v in [plan['timing']['frames']]+[x for shot in plan['shots'] for x in shot['f']]))
            self.assertIn('reading-review',{x['stage'] for x in out['holds']})
            self.assertTrue(out['production_blocking'])
            P,_,_=RUN.load(out['project']['path'],self.d/(name+'-out'))
            self.assertTrue(any(s['id']=='plan' and s['diagnostic'] for s in P['stages']))
        out,path=(out,self.d/'runner-proof')
        rep,code=RUN.run(out['project']['path'],path,quiet=True)
        self.assertTrue(rep['release']['blocked'])
        row=next(x for x in rep['stages'] if x['stage']=='plan')
        self.assertIn(row['state'],('RAN','CURRENT'),row)
        self.assertTrue(rep['files']['plan']['draft'])
    def test_two_authorized_chapters_sealed_asof_and_no_future(self):
        for series,who in [('cedar','Mira'),('river','Niko')]:
            out=self.go(self.chapter(series,who))
            self.assertEqual(out['source']['status'],'AUTHORIZED_LOCAL_SOURCE',out)
            self.assertEqual(out['status'],'BLOCKED');self.assertIsNone(out['candidate_plan'])
            q=json.loads((self.d/(series+'-reader-request.json')).read_text());ctx=q['chapter_context']
            self.assertEqual(len(ctx['ordered_panels']),2)
            self.assertEqual(ctx['world_reference']['catalog_as_of']['facts'][0]['id'],'current-fact')
            self.assertNotIn('NOT-YET-KNOWN',json.dumps(q))
            RD.chapter_contract(q,q['text'])
            RUN.load(out['project']['path'],self.d/(series+'-out'))
    def test_chapter_reader_seal_binds_catalog_context(self):
        s=self.chapter();self.go(s)
        q=json.loads((self.d/'cedar-reader-request.json').read_bytes());ctx=q['chapter_context'];reg=RD.new_register(q['text'],q)
        pair={}
        for k,prefix in [('first','alpha'),('second','beta')]:
            rows=[dict(kind=r['kind'],id=r['id'],sha256=r['sha256'],status='context-only' if 'context-only' in r['allowed'] else 'unresolved') for r in ctx['response_contract']['required']]
            records=[dict(id=prefix+str(n),type='unresolved',unit=u['id'],quote=u['text'],reason='unsupported',why='fixture does not independently read the source') for n,u in enumerate(q['units'])]
            doc=dict(format=RD.FORMAT,reader=prefix,kind='person',recorded_as='fixture',made_at=T,source_sha256=q['source_sha256'],request_sha256=q['request_sha256'],chapter_context_sha256=ctx['context_sha256'],chapter_coverage=rows,records=records)
            pair[k]=j(self.d/(prefix+'.json'),doc);RD.register(reg,Path(pair[k]['path']).read_bytes(),q['text'],T,q)
        pair['register']=j(self.d/'register.json',reg)
        s['reader_pair']=pair;s['name']='cedar-followup';out=self.go(s)
        self.assertEqual(out['status'],'BLOCKED');self.assertIsNone(out['candidate_plan'])
        cc=json.loads((self.d/'cedar-followup-comparison.json').read_text())
        self.assertEqual(cc['chapter_context_sha256'],ctx['context_sha256'])
        # An authorized catalog context changes without changing the reader
        # story text; frozen earlier response must no longer be accepted.
        p=Path(s['source']['catalog']['path']);c=json.loads(p.read_bytes())
        C.add_fact(c,'new-current','mira','role','helper',[C.span(c,1,'page001_panel_001')])
        s['source']['catalog']=j(p,c);s['name']='cedar-stale'
        with self.assertRaises(ValueError):self.go(s)
        self.assertFalse((self.d/'cedar-stale-reader-request.json').exists())
    def test_unsigned_or_stale_source_does_not_expose_request(self):
        s=self.chapter();s['source']['permission_records']={}
        out=self.go(s);self.assertEqual(out['source']['status'],'BLOCKED')
        self.assertFalse((self.d/'cedar-reader-request.json').exists())
        t=self.chapter('river','Niko')
        m=json.loads(Path(t['source']['manifest']['path']).read_bytes());p=Path(m['panels'][0]['crop']['path']);p.write_bytes(p.read_bytes()+b'changed')
        out=self.go(t);self.assertEqual(out['source']['status'],'BLOCKED');self.assertFalse((self.d/'river-reader-request.json').exists())
    def test_historical_valid_grant_revoked_now_blocks_exposure(self):
        s=self.chapter();p=Path(s['source']['catalog']['path']);c=json.loads(p.read_bytes())
        C.revoke(c,'grant','owner','2026-12-31T01:00:00Z','test source permission withdrawn')
        s['source']['catalog']=j(p,c);b=RB.canon(s)
        report=E.entry(b,sha(b),self.d,trust=self.trust,checked_at='2026-12-31T02:00:00Z')
        self.assertEqual(report['source']['status'],'BLOCKED')
        self.assertFalse((self.d/'cedar-reader-request.json').exists())
    def test_omitted_panel_and_future_prior_ref_refused(self):
        s=self.chapter();p=Path(s['source']['scope']['path']);scope=json.loads(p.read_bytes());scope['ordered_panels'].pop()
        s['source']['scope']=j(p,scope)
        with self.assertRaises(ValueError):self.go(s)
        self.assertFalse((self.d/'cedar-reader-request.json').exists())
        scope['prior_manifests']=[dict(chapter=2,path='/not-read',sha256='0'*64)];s['source']['scope']=j(p,scope)
        with self.assertRaisesRegex(ValueError,'future'):self.go(s)
    def test_two_registered_but_semantically_wrong_readings_no_plan(self):
        s=self.typed('wrong','cook','kitchen','sits');text=Path(s['source']['ref']['path']).read_text();reg=RD.new_register(text)
        for k in ('first','second'):
            p=Path(s['reader_pair'][k]['path']);x=json.loads(p.read_bytes());x['records'][-1]['verb']='run'
            s['reader_pair'][k]=j(p,x);RD.register(reg,p.read_bytes(),text,T)
        rp=Path(s['reader_pair']['register']['path']);s['reader_pair']['register']=j(rp,reg)
        out=self.go(s);self.assertEqual(out['status'],'BLOCKED');self.assertIsNone(out['candidate_plan'])
        self.assertFalse((self.d/'wrong-plan-candidate.json').exists())
        self.assertIn('readers',{x['stage'] for x in out['holds']})
    def test_unregistered_or_both_wrong_reads_no_plan(self):
        s=self.typed('story','cook','kitchen','sits')
        p=Path(s['reader_pair']['second']['path']);x=json.loads(p.read_bytes());x['records'][-1]['verb']='run'
        s['reader_pair']['second']=j(p,x)
        with self.assertRaises(ValueError):self.go(s)
        self.assertFalse((self.d/'story-plan-candidate.json').exists())
        self.assertFalse((self.d/'story-reader-request.json').exists())
if __name__=='__main__':unittest.main(verbosity=2)
