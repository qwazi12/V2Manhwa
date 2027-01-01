"""Two original authorized-local synthetic chapter packets, dual-reader
corroborating visual claims and actual source-informed plan framing.
Header-only source fixtures, no image/audio/model calls.
"""
import copy,json,sys,tempfile,unittest
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT/'regress'),str(ROOT),str(ROOT/'studio')]
from series import intake,registry as REG,reader_bridge as RB
from plan import readings as RD,chapter_intent as CI,planner,story,schema as X
from f5_chapter_reader_bridge import png
T='2026-12-31T00:00:00Z'
def put(path,d):path.write_bytes(RB.canon(d));return path
def fixture(root,series,who,verb,place,assets,*,raw_source=False):
    d=root/series;(d/'crops').mkdir(parents=True);(d/'records').mkdir();ds=[];script=[];segs=[]
    places=[place]*len(assets) if isinstance(place,str) else list(place)
    for n,asset in enumerate(assets,1):
        room=places[n-1]
        pid=f'page001_panel_{n:03}';short=f'001_{n:03}'
        desc=dict(panel_id=pid,width=4,height=3,file=pid+'.png',role='art',visual_description=f'{who} {verb}.',ocr_text='',lines=[])
        ds.append(desc);(d/'crops'/desc['file']).write_bytes(png())
        put(d/'records'/f'{short}.json',dict(panel=short,size_px=[4,3],summary=f'{who} {verb}.',setting=f'A {room}.',characters=[dict(who=who,action_now=verb,confidence='certain',box=[.15,.12,.8,.92])],elements=[dict(kind='prop',name=asset)],text=[],unsure_about=[]))
        script.append(dict(scene_id=n,panel_ids=[pid],text=f'Narrator: {who} {verb}.'));segs.append(dict(seg_index=n-1,panel_id=pid,start=n-1,end=n,beats=[]))
    put(d/'descriptions.json',ds);put(d/'script.json',script);put(d/'segments.json',segs)
    put(d/'project.json',dict(series=series,url=f'https://example.invalid/{series}/chapter/1',chapter='1',duration=2,n_segments=2))
    m=intake.manifest(d,records=d/'records');reg=REG.Registry(root/(series+'-registry'),series);reg.register_chapter(m)
    p=m['panels'][0];ev=[dict(chapter=1,panel=p['id'],kind='crop',sha256=p['crop']['sha256'])]
    for name,kind in [(who,'character'),*[(x,'location') for x in dict.fromkeys(places)],*[(a,'prop') for a in assets]]:
        G,_=reg.put(dict(id=series+':'+name.lower(),kind=kind,name=name,status='source-confirmed',level=1 if kind=='character' else None,evidence=ev))
        assert not any(g['verdict']=='FAIL' for g in G),G
    reg.save();r=reg.d;scope=dict(format='chapter-reading-scope-1',version=1,series_id=series,chapter=1,variant=m.get('variant'),edition=m.get('edition'),ordered_panels=[p['id'] for p in m['panels']],manifest_sha256=m['manifest_sha256'],registry_sha256=r['registry_sha256'],registry_as_of_chapter=1,prior_manifests=[],cast_bindings=[dict(panel=p['id'],figure=0,entity=series+':'+who.lower()) for p in m['panels']])
    b=tuple(RB.canon(x) for x in (m,r,scope));q=RB.build(*b,{k:RB.sha(x) for k,x in zip(('manifest','registry','scope'),b)},[root])['request']
    return (q,m,r,scope) if raw_source else q

def envelopes(q,who,verb,place,assets,*,corroborate=True):
    ctx=q['chapter_context'];text=q['text'];source=story.text_source(text)
    U={u['id']:u for u in source['units']}
    places=[place]*len(assets) if isinstance(place,str) else list(place)
    files=[]
    for prefix in ('a','b'):
        records=[];person=prefix+'person';location=prefix+'place'
        def rec(i,typ,u,quote,**kw):records.append(dict(id=prefix+i,type=typ,unit=u,quote=quote,**kw))
        for n,p in enumerate(ctx['panels']):
            def unit(field):
                s=next(z for z in p['spans'] if z['field']==field)
                hits=[u['id'] for u in U.values() if u['at'][0]<=s['at'][0] and u['at'][1]>=s['at'][1]]
                assert len(hits)==1,(s,hits,U)
                return hits[0]
            summary=unit('summary');detail=unit('characters[0].who + action_now');setting=unit('setting');prop=unit('elements[0].name')
            room=places[n];place_id='place'+str(places.index(room));location=prefix+place_id
            if n==0:
                rec('person','entity',summary,who,what='person',name=who)
            else:rec('personref'+str(n),'reference',summary,who,means=[person],among=[person])
            if places.index(room)==n:rec(place_id,'entity',setting,'A '+room,what='place',name=room)
            else:rec('placeref'+str(n),'reference',setting,'A '+room,means=[location],among=[location])
            rec('prop'+str(n),'entity',prop,assets[n],what='thing',name=assets[n])
            event=prefix+'event'+str(n);rec('event'+str(n),'event',summary,verb,verb=verb[:-1],actor=person)
            rec('detailref'+str(n),'reference',detail,who,means=[person],among=[person])
            if corroborate:rec('corrob'+str(n),'corroboration',detail,verb,event=event,verb=verb[:-1],actor=person)
            else:rec('duplicate'+str(n),'event',detail,verb,verb=verb[:-1],actor=person)
        doc=dict(format=RD.FORMAT,reader='reader-'+prefix,kind='person',recorded_as='fixture',made_at=T,source_sha256=q['source_sha256'],records=records,request_sha256=q['request_sha256'],chapter_context_sha256=ctx['context_sha256'],chapter_coverage=[dict(kind=r['kind'],id=r['id'],sha256=r['sha256'],status=r['allowed'][0]) for r in ctx['response_contract']['required']])
        files.append(RB.canon(doc))
    reg=RD.new_register(text,q)
    for f in files:RD.register(reg,f,text,T,chapter_request=q)
    return files,reg

class Tests(unittest.TestCase):
    def setUp(self):
        t=tempfile.TemporaryDirectory();self.addCleanup(t.cleanup);self.root=Path(t.name).resolve()
    def go(self,series,who,verb,place,assets,corroborate=True):
        q=fixture(self.root,series,who,verb,place,assets);files,reg=envelopes(q,who,verb,place,assets,corroborate=corroborate)
        c=RD.compare(q['text'],files,reg,chapter_request=q)
        self.assertFalse(c['disagreements'] or c['ungrounded'] or c['reading']['unresolved'],c)
        p=planner.make(story.text_source(q['text'],'typed story'),reading=c['reading'],delivery_rates=(24,48,60))
        self.assertFalse([r for r in X.check(p) if r['verdict']=='FAIL'])
        return q,c,p
    def test_actual_chapter_source_corroboration_context_and_adaptive_shots(self):
        for series,who,verb,place,assets in [('copper','Mira','walks','workshop',['cup','crate']),('river','Niko','runs','orchard',['lamp','basket'])]:
            q,c,p=self.go(series,who,verb,place,assets)
            self.assertEqual(len(c['reading']['events']),2);self.assertEqual(len([r for r in c['reading']['relations'] if r['type']=='corroboration']),2)
            carried=[r for r in c['reading']['relations'] if r['type']=='chapter-context'];self.assertTrue(carried)
            self.assertTrue(all(any(r['unit'] in s['units'] for s in p['shots']) for r in carried))
            self.assertEqual(len(p['actions']),2) # context and corroboration do not make fake movements
            q2,intent=CI.adapt(p,q);self.assertIsNotNone(q2,intent);self.assertEqual(intent['status'],'NEEDS REVIEW');self.assertTrue(intent['production_blocking'])
            self.assertEqual(q2['actions'],p['actions']);self.assertEqual(q2['timing'],p['timing'])
            self.assertGreater(len(q2['shots']),len(p['shots']));self.assertTrue(any(x['decision']=='CANONICAL_VISIBLE_ROSTER_CHANGE_ADAPTIVE_CUT' for x in intent['cuts']))
            self.assertEqual([r['panel'] for r in intent['panels']],[r['panel'] for r in q['chapter_context']['panels']]);self.assertTrue(all(r['shots'] for r in intent['panels']))
            self.assertTrue(CI.verify_adapted(q2,q))
            with self.assertRaises(CI.Refused):CI.verify_adapted(p,q)
    def test_repeated_source_descriptions_become_hold_not_duplicate_action(self):
        q,c,p=self.go('tin','Rina','walks','yard',['cup','crate'],False)
        with self.assertRaisesRegex(CI.Refused,'ambiguous repeated source event'):CI.adapt(p,q)
    def test_distinct_canonical_locations_segment_instead_of_fake_shared_world(self):
        q,c,p=self.go('stone','Rina','walks',['workshop','yard'],['cup','crate'])
        adapted,intent=CI.adapt(p,q);self.assertIsNone(adapted)
        self.assertEqual([s['location'] for s in intent['scenes']],['stone:workshop','stone:yard'])
        self.assertTrue(any(h['code']=='SEPARATE_CANONICAL_LOCATION_SCENES_REQUIRE_NATIVE_SCENE_ASSEMBLY' for h in intent['holds']))
        self.assertEqual(intent['status'],'BLOCKED')
    def test_actual_authorized_chapter_entry_promotes_only_source_adaptive_draft(self):
        from studio import chapter_project_entry as E,signer as SG
        from series import catalog as C
        import keys,uuid
        for series,who,verb,place,assets in [('cedar','Mira','walks','workshop',['cup','crate']),('elm','Niko','runs','orchard',['lamp','basket'])]:
            q,m,r,scope=fixture(self.root,series,who,verb,place,assets,raw_source=True)
            trust,people=keys.make(self.root/(series+'-keys'),{'owner':'owner','reviewer':'reviewer'})
            doc=(series+' isolated synthetic source grant').encode();cat=C.new(series);C.permit(cat,'grant','owner',T,RB.sha(doc));loc=C.from_manifest(cat,m,'fixture',T,'grant',b'isolated fixture scope')
            sig=C.permission_facts(cat,cat['permissions'][0]);owner=people['owner'];sig.update(signer=owner.principal,key_id=owner.id,event=uuid.uuid4().hex,time=T)
            sig=dict(sig,sig=owner.sign(SG.canon(sig)))
            def ref(name,v):
                p=self.root/(series+'-'+name);raw=v if type(v) is bytes else RB.canon(v);p.write_bytes(raw);return dict(path=str(p),sha256=RB.sha(raw))
            specsrc=dict(catalog=ref('catalog.json',cat),manifest=ref('manifest.json',m),registry=ref('registry.json',r),scope=ref('scope.json',scope),locator_map=ref('locators.json',loc),permission_records={'grant':dict(document=ref('permission.txt',doc),signature=ref('sig.json',sig))},at=T)
            package,_,_=E.chapter(specsrc,RB.Files([self.root]),trust,T)
            q=package['request'];files,reg=envelopes(q,who,verb,place,assets)
            spec=dict(format=E.FORMAT,name=series,mode='chapter',source=specsrc,seconds='natural',factory=dict(fps=[24,48,60]),reader_pair=dict(first=ref('reader-a.json',files[0]),second=ref('reader-b.json',files[1]),register=ref('reader-register.json',reg)))
            b=RB.canon(spec);report=E.entry(b,RB.sha(b),self.root,trust=trust,checked_at=T)
            self.assertIsNotNone(report['candidate_plan'],report)
            self.assertTrue(report['production_blocking']);self.assertEqual(report['status'],'NEEDS REVIEW')
            p=json.loads(Path(report['candidate_plan']['path']).read_bytes());intent=json.loads(Path(report['outputs']['chapter-shot-intent.json']['path']).read_bytes())
            self.assertTrue(CI.verify_adapted(p,q));self.assertEqual(intent['plan_sha256'],p['plan_sha256'])
            graph=json.loads(Path(report['project']['path']).read_bytes())
            self.assertTrue(any(s['id']=='plan' and s['diagnostic'] for s in graph['stages']))
    def test_exact_chapter_context_carry_cannot_be_stripped_or_shot_unbound(self):
        q,c,p=self.go('clay','Mira','walks','yard',['cup','crate'])
        adapted,intent=CI.adapt(p,q);self.assertTrue(CI.verify_adapted(adapted,q))
        bad=copy.deepcopy(adapted);bad['reader']['relations']=[x for x in bad['reader']['relations'] if x['type']!='chapter-context'];X.seal(bad)
        with self.assertRaises(CI.Refused):CI.verify_plan_context(bad,q)
        bad=copy.deepcopy(adapted);carry=next(x for x in bad['reader']['relations'] if x['type']=='chapter-context')
        for b in bad['beats']:
            if carry['unit'] in b['units']:b['units'].remove(carry['unit'])
        for s in bad['shots']:
            if carry['unit'] in s['units']:s['units'].remove(carry['unit'])
        X.seal(bad);self.assertTrue(any(r['rule']=='PLN-02' and r['verdict']=='FAIL' for r in X.check(bad)))
        with self.assertRaises(CI.Refused):CI.verify_adapted(bad,q)
    def test_registered_gate_replays_exact_chapter_context_and_source_visual_shots(self):
        from studio import native_gates as NG
        from manifest import Manifest
        from gateset import Ctx
        from keys import make
        q,c,p=self.go('silver','Mira','walks','yard',['cup','crate'])
        adapted,_=CI.adapt(p,q);trust,_=make(self.root/'gate-keys',{'owner':'owner','reviewer':'reviewer'})
        home=self.root/'gate-project';home.mkdir();m=Manifest(home/'manifest.json','chapter-gate-fixture',trust=trust)
        def reg(i,k,d,parents=()):
            path=put(home/(i+'.json'),d);m.register(i,k,path.name,parents=parents,draft=True);return path
        package=dict(format='chapter-reader-package-1',request=q,request_sha256=q['request_sha256'],source_sha256=q['source_sha256'])
        reg('package','data',package);reg('source','story-source',story.text_source(q['text'],'typed story'),['package'])
        reg('reading','story-reading',c['reading'],['source','package'])
        path=reg('plan','plan-2',adapted,['package','source','reading'])
        rows=NG.plan(Ctx(ROOT,{},path,m=m,id='plan'))
        self.assertFalse([r for r in rows if r['verdict']=='FAIL'],rows)
        bad=reg('bad-plan','plan-2',p,['package','source','reading'])
        fail=NG.plan(Ctx(ROOT,{},bad,m=m,id='bad-plan'));self.assertTrue(any(r['verdict']=='FAIL' for r in fail),fail)
        foreign=reg('foreign-plan','plan-2',adapted,['source','reading'])
        fail=NG.plan(Ctx(ROOT,{},foreign,m=m,id='foreign-plan'));self.assertTrue(any(r['verdict']=='FAIL' for r in fail),fail)
    def test_cross_panel_or_other_actor_corroboration_refused(self):
        q=fixture(self.root,'glass','Mira','walks','yard',['cup','crate']);f,_=envelopes(q,'Mira','walks','yard',['cup','crate'])
        d=json.loads(f[0]);r=next(x for x in d['records'] if x['type']=='corroboration');r['event']='aevent1'
        with self.assertRaises(RD.ReadingsError):RD.load(RB.canon(d),q['text'],q)
        d=json.loads(f[0]);r=next(x for x in d['records'] if x['type']=='corroboration');r['verb']='run'
        with self.assertRaises(RD.ReadingsError):RD.load(RB.canon(d),q['text'],q)
        with self.assertRaises(RD.ReadingsError):RD.load(f[0],q['text'])
if __name__=='__main__':unittest.main(verbosity=2)
