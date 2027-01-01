"""Source-only fixtures of distinct canonical chapter environments."""
import copy,tempfile,unittest,sys
from pathlib import Path
from unittest.mock import patch
ROOT=Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT/'regress'),str(ROOT/'studio'),str(ROOT)]
from regress.chapter_actor_global_boundary import F,header_only
from plan import chapter_scene_metric_scope as B,chapter_scene_native as N,planner as PP,story,readings as RD
from series import chapter_scene_asset_source as C
class Tests(unittest.TestCase):
    def source(self,h,name,who,verb,places,props):
        with patch.object(F,'png',side_effect=header_only):q=F.fixture(h,name,who,verb,places,props)
        files,reg=F.envelopes(q,who,verb,places,props);r=RD.compare(q['text'],files,reg,chapter_request=q)['reading'];s=story.text_source(q['text'],'typed story');p=PP.make(s,reading=r,delivery_rates=(24,48,60));c=C.source_scope(q,s,r);n=N.propose_schedule(p,r,q)
        return q,s,r,c,C.jobs(c),n
    def test_one_and_many_scene_source_bound_metric_scope(self):
        with tempfile.TemporaryDirectory() as t:
            h=Path(t).resolve()
            for a in [('copper','Mira','walks',['workshop','yard','workshop'],['cup','crate','lamp']),('amber','Tari','waits',['hall','hall'],['box','pail'])]:
                d=self.source(h,*a);z=B.compile_scope(*d)
                self.assertEqual(len(z['scenes']),3 if a[0]=='copper' else 1)
                self.assertEqual([p for x in z['scenes'] for p in x['panels']],d[0]['chapter_context']['ordered_panels'])
                self.assertEqual(z['exports'],d[-1]['exports']);self.assertTrue(z['production_blocking'])
                self.assertFalse(z['metric_approved']);self.assertFalse(z['intrinsic_approved'])
                for x in z['scenes']:
                    self.assertTrue(all(e['intrinsic'] is None and e['metric_placement'] is None and e['required'] for e in x['entities']))
                    self.assertEqual({p for sh in x['shots'] for p in sh['panels']},set(x['panels']))
                for fault in ('identity','source','panel','clock','work','approval'):
                    bad=copy.deepcopy(d)
                    if fault=='identity':bad[3]['subjects'][0]['subject']['canonical_entity']='foreign'
                    elif fault=='source':bad[2]['source_sha256']='a'*64
                    elif fault=='panel':bad[-1]['scenes'][0]['panels'].pop()
                    elif fault=='clock':bad[-1]['scenes'][0]['new_global_frames'][1]+=2
                    elif fault=='work':bad[4].pop()
                    else:bad[-1]['production_blocking']=False
                    with self.subTest(fault=fault):self.assertRaises(ValueError,B.compile_scope,*bad)
    def test_natural_location_openings_solve_common_clock_and_readable_minimum(self):
        from plan import chapter_scene_assembly as CS, schema as X
        with tempfile.TemporaryDirectory() as t:
            h=Path(t).resolve()
            for series,actor,locations,props in [('larch','Niko',['orchard','station'],['basket','bench']),('maple','Tari',['library','garden','library'],['book','pail','lamp'])]:
                with patch.object(F,'png',side_effect=header_only):q=F.fixture(h,series,actor,'waits',locations,props)
                raw,reg=F.envelopes(q,actor,'waits',locations,props);R=RD.compare(q['text'],raw,reg,chapter_request=q)['reading'];S=story.text_source(q['text'],'typed story')
                P=PP.make(S,reading=R,delivery_rates=(24,48,60));A=CS.compile(P,q)
                self.assertEqual(len(A['scenes']),len(locations));self.assertFalse([x for x in X.check(P) if x['verdict']=='FAIL'])
                self.assertTrue(all(s['window']['plan_frames'][0]%2==s['window']['plan_frames'][1]%2==0 and s['window']['plan_frames'][1]-s['window']['plan_frames'][0]>=PP.SHOT_MIN for s in A['scenes']))
                self.assertIn('minimum readable shot duration',P['seconds_prov']['why'])
                with patch.object(PP,'chapter_grid_events',return_value={}):old=PP.make(S,reading=R,delivery_rates=(24,48,60))
                self.assertRaisesRegex(ValueError,'non-common scene/edit boundary',CS.compile,old,q)
                self.assertEqual(P['actions'],old['actions'])
                bad=copy.deepcopy(R);bad['account']=[a for a in bad['account'] if a['entity'] not in {x['id'] for x in bad['entities'] if x['kind']=='place'}];self.assertEqual(PP.chapter_grid_events(bad),{})
    def test_registered_private_boundary(self):
        from studio import run as RUN,department_graph as DG,studio_app as APP,scene_runtime_receipts as REC,media_authority as MA,policy as POL,gateset as GS
        from regress.scene_intrinsic_binding import pin
        from plan import chapter_native_record as NR
        from series import chapter_coverage_record as CC
        from manifest import Manifest
        from motion import worker as W
        from types import SimpleNamespace as NS
        with tempfile.TemporaryDirectory() as t:
            h=Path(t).resolve();o=B.declaration('metric-work')
            stages=[dict(id='source-work',diagnostic=False,run=['{py}',C.WORKER,C.WORK],inputs=['source-auth'],makes=[C.declaration(C.WORK,'source-work')]),dict(id='schedule-stage',diagnostic=True,run=['{py}','plan/chapter_native_record.py',NR.SCHEDULE],inputs=['raw'],makes=[dict(id=NR.SCHEDULE,kind=NR.SCHEDULE,path=NR.SCHEDULE+'.json')]),dict(id='cov-stage',diagnostic=True,run=['{py}','series/chapter_coverage_record.py',CC.KIND],inputs=['raw','csr','research','source-plan','assembly'],makes=[dict(id=CC.KIND,kind=CC.KIND,path=CC.PATH)])]
            st=dict(id='metric-work',diagnostic=True,needs=[x['id'] for x in stages],inputs=['source-work',NR.SCHEDULE,CC.KIND],run=['{py}',B.WORKER,B.MODE],makes=[o]);self.assertEqual(RUN.coordinator_mode(st),B.MODE);self.assertTrue(RUN.chapter_local_scope_inputs(st,stages,st['inputs']))
            for n in range(3):
                bad=copy.deepcopy(stages);bad[n]['diagnostic']=not bad[n]['diagnostic'];self.assertRaises(ValueError,RUN.chapter_local_scope_inputs,st,bad,st['inputs'])
            self.assertRaises(ValueError,RUN.coordinator_mode,dict(st,diagnostic=False));self.assertRaises(ValueError,RUN.coordinator_mode,dict(st,guard_inputs=['foreign']))
            self.assertTrue(B.MODE in RUN.MEDIA_MODES and B.MODE in RUN.PRIVATE_GATE_READ_MODES and B.MODE in RUN.CODE_GUARD_MODES);self.assertEqual(DG.declaration(B.MODE,'metric-work',{'output_id':'metric-work'}),(B.WORKER,'planning',[o]))
            self.assertEqual(POL.POLICY['gates'][B.KIND][B.KIND],B.RULES);self.assertIs(GS.routed(B.KIND,B.KIND)[0],B.gate)
            self.assertEqual(MA.roster({'stages':[st]},[st['id']],RUN.coordinator_mode,RUN.MEDIA_MODES)[0]['mode'],B.MODE)
            project=h/'project.json';project.write_bytes(W.canon(dict(name='private-chapter',stages=[st])))
            with patch.object(RUN,'load',side_effect=AssertionError('private source read before permission')) as read:
                for approved in (False,True):
                    r,status=RUN.run(project,h/'out',approved_media=approved);self.assertEqual(status,3);self.assertEqual(r['release']['problems'][0]['code'],'MEDIA_AUTHORITY_BLOCKED')
                read.assert_not_called()
            with patch.object(B,'registered',side_effect=AssertionError('unapproved source read')) as read:
                c=NS(m=NS(d={'artifacts':{'x':dict(kind=B.KIND,draft=True,version=1,fp='a'*64,sha256='b'*64)}}),id='x');self.assertEqual(B.gate(c)[0]['verdict'],'NEEDS REVIEW')
                self.assertRaises(ValueError,B.stage_metadata,None,None,None,[],[],None,{},approved_media=True);read.assert_not_called()
            kinds=[C.WORK,NR.SCHEDULE,CC.KIND];ps=[pin(i,k) for i,k in zip(st['inputs'],kinds)];gs=[pin('src:'+B.WORKER,'code'),pin('src:studio/scene_runtime_receipts.py','code')];A={x['id']:dict(x,draft=x['kind'] in (NR.SCHEDULE,CC.KIND)) for x in ps+gs};rec={i:(h/i,a) for i,a in A.items()};b=b'inert registered scope receipt metadata'
            w=REC.build(B.MODE,True,o,b,rec,[q['id'] for q in ps],[q['id'] for q in gs]);files={o['path']:{'sha256':W.sha(b),'bytes':len(b)}}
            self.assertTrue(REC.matches(st,w,files,w['selected'],w['guards'],A))
            for kind in kinds:
                bad=copy.deepcopy(A);i=next(i for i,a in bad.items() if a['kind']==kind);bad[i]['draft']=not bad[i]['draft'];self.assertFalse(REC.matches(st,w,files,w['selected'],w['guards'],bad))
            # Actual registered wrong role fixture fails before any private source bytes.
            m=Manifest(h/'manifest.json',project='private-chapter');(h/'wrong.json').write_text('{}');m.register('wrong','data','wrong.json',draft=False)
            self.assertRaises(ValueError,B.registered,m,ROOT,{'name':'private-chapter'},['wrong'])
    def test_actual_disposable_chapter_source_private_scope(self):
        self._actual_chapter_private(('ash','Mira','waits',['hall'],['clock']))
    def test_actual_disposable_multiscene_chapter_source_private_scope(self):
        self._actual_chapter_private(('larch','Niko','waits',['orchard','station'],['basket','bench']),negative=True)
    def _actual_chapter_private(self,args,negative=False):
        """Actual ordinary source roles; no fake source gate or media execution."""
        import datetime,json,uuid
        import f5_scene_assembly_routes as Fr
        from studio import run as RUN,project_factory as PF,media_authority as MA,signer as SG
        from regress.source_profile_routes import attach_accountability,T
        from plan import chapter_native_record as NR
        from series import chapter_coverage_record as CC
        from motion import worker as W
        from manifest import Manifest
        import manifest as MF,keys
        f=Fr.Tests();f.setUp();self.addCleanup(f.doCleanups)
        f.trust,f.people=keys.make(f.home/'accountability-keys',{'owner':'owner','reviewer':'reviewer','reader-a':'reader','reader-b':'reader'})
        with patch.object(sys.modules[Fr.fixture.__module__],'png',side_effect=header_only):h,r=f.entry(*args,chapter_pipeline=True)
        fs=json.loads(Path(r['outputs']['factory-spec.json']['path']).read_bytes());q=json.loads(Path(fs['source']['ref']['path']).read_bytes())['request']
        reg=RD.new_register(q['text'],q);responses=[]
        def save(name,b):
            p=h/name;p.write_bytes(b);return dict(path=str(p),sha256=W.sha(b))
        for k in ('first','second'):
            d=json.loads(Path(fs['reader_pair'][k]['path']).read_bytes());d['recorded_as']='live';raw=W.canon(d,ascii=False);RD.register(reg,raw,q['text'],T,chapter_request=q);responses.append(raw);fs['reader_pair'][k]=save('approved-'+k+'.json',raw)
        fs['reader_pair']['register']=save('approved-register.json',W.canon(reg));comp=RD.compare(q['text'],responses,reg,chapter_request=q)
        P=PP.make(story.text_source(q['text'],'typed story'),reading=comp['reading'],delivery_rates=(24,48,60));fs['reading_review']=save('approved-review.json',W.canon(RD.review(P,f.people['reviewer'],'disposable exact canonical chapter source comprehension review')))
        raw=PF.canon(fs);P=PF.create(raw,W.sha(raw),h)['project'];P['stages']=P['stages'][:max(i for i,s in enumerate(P['stages']) if any(o['kind']==NR.LOCAL for o in s.get('makes',[])))+1]
        for st in P['stages']:
            if st['id'] in ('chapter-source','series-research','source-normalization','reading-normalization'):st.pop('diagnostic',None)
        p=h/'scope-project.json';p.write_bytes(W.canon(P));out=h/'scope-run'
        with patch.object(MF.SG,'TRUST',Path(f.trust)),patch.object(SG,'PINNED',Path(f.trust)):
            r,_=RUN.run(p,out,quiet=True);m=Manifest(out/'manifest.json',project=P['name'],trust=f.trust);attach_accountability(p,m,f.people);m.source(P['source']['origin'],True,f.people['owner']);r,_=RUN.run(p,out,quiet=True)
            m=Manifest(out/'manifest.json',project=P['name'],trust=f.trust);states={x['stage']:x for x in r['stages']}
            for k in ('chapter-source','series-research','source-normalization','reading-normalization',NR.SCHEDULE,CC.KIND):
                self.assertIn(states[k]['state'],('RAN','CURRENT'),states[k])
            P=json.loads(p.read_bytes());sr=next(x for x in P['stages'] if x['id']=='source-normalization');source=sr['inputs'][0];source_stage=sr['needs'][0]
            P['stages'].extend([dict(id='chapter-source-art',department='character-design',needs=[source_stage,'chapter-source','series-research','source-normalization','reading-normalization'],inputs=[source,'chapter-source-record','series-research','story-source','story-reading'],run=['{py}',C.WORKER,C.SOURCE],makes=[C.declaration(C.SOURCE,'chapter-source-art')]),dict(id='chapter-design-work',department='character-design',needs=['chapter-source-art'],inputs=['chapter-source-art'],run=['{py}',C.WORKER,C.WORK],makes=[C.declaration(C.WORK,'chapter-design-work')]),dict(id='chapter-metric-scope',department='planning',needs=['chapter-design-work',NR.SCHEDULE,CC.KIND],inputs=['chapter-design-work',NR.SCHEDULE,CC.KIND],run=['{py}',B.WORKER,B.MODE],diagnostic=True,makes=[B.declaration('chapter-metric-scope')])])
            raw=W.canon(P);p.write_bytes(raw);now=datetime.datetime.now(datetime.timezone.utc).replace(microsecond=0);issued=now.strftime('%Y-%m-%dT%H:%M:%SZ');expiry=(now+datetime.timedelta(minutes=30)).strftime('%Y-%m-%dT%H:%M:%SZ')
            ids=['chapter-source-art','chapter-design-work','chapter-metric-scope'];payload=MA.payload(m,P,raw,ids,None,issued,expiry,RUN.coordinator_mode,RUN.MEDIA_MODES);person=f.people['owner'];doc=dict(payload=payload,by=person.principal,key_id=person.id,event=uuid.uuid4().hex,time=issued);doc['sig']=person.sign(SG.canon(MA.facts(payload,doc)))
            from studio import native_chapter_scene_source_scope as CLS
            actual_scope=CLS.scope
            def trace(*args,**kwargs):
                ans=actual_scope(*args,**kwargs)
                if ans:print('actual source alias scope',ans.get('construction'),ans.get('authority'),ans.get('reason',''),len(ans.get('panel_aliases',{})),flush=True)
                return ans
            from studio import chapter_scene_source_metadata as CSM
            actual_meta=CSM.witnesses
            def trace_meta(*args,**kwargs):
                ans=actual_meta(*args,**kwargs)
                if ans:print('actual current chapter metadata identities',[(x['artifact'],x['kind']) for x in ans],flush=True)
                return ans
            with patch.object(CLS,'scope',side_effect=trace),patch.object(CSM,'witnesses',side_effect=trace_meta):
                r,code=RUN.run(p,out,quiet=True,approved_media=True,media_authorization=doc,**({'chapter_continuation':True,'expected_project_sha':W.sha(raw)} if negative else {}))
            print('actual chapter private status',code,[(x['stage'],x['state'],x.get('why')) for x in r.get('stages',[]) if x['state'] not in ('RAN','CURRENT','REGISTERED') or x['stage'] in ids],flush=True)
            m=Manifest(out/'manifest.json',project=P['name'],trust=f.trust);states={x['stage']:x for x in r['stages']}
            for k in ids:self.assertIn(states[k]['state'],('RAN','CURRENT'),states[k])
            self.assertFalse(m.d['artifacts']['chapter-design-work']['draft']);self.assertTrue(m.d['artifacts']['chapter-metric-scope']['draft']);d=W.exact_json(m.file('chapter-metric-scope').read_bytes(),'actual current draft chapter source metric procurement');self.assertTrue(d['production_blocking'])
            self.assertEqual(d['scope']['origin'],'canonical-chapter-panels');self.assertEqual([p for s in d['scope']['scenes'] for p in s['panels']],q['chapter_context']['ordered_panels']);self.assertEqual([s['canonical_location'] for s in d['scope']['scenes']],[args[0]+':'+x for n,x in enumerate(args[-2]) if n==0 or x!=args[-2][n-1]])
            self.assertTrue(r['release']['blocked'])
            if negative:
                # Actual freshly witnessed source-work stage drives the
                # next setup automatically. Missing later inputs hold; no
                # unapproved child graph or actual media may execute.
                advance=r['chapter_continuation'];self.assertFalse(advance['production_ready']);self.assertFalse(advance['release_authorized']);self.assertFalse(advance['executed_next_graph']);self.assertTrue(advance['holds']);self.assertIsNone(r.get('released'))
                work=NR.read(m,'chapter-design-work');sch=NR.read(m,NR.SCHEDULE);src=NR.read(m,'story-source');read=NR.read(m,'story-reading')
                bad=copy.deepcopy(sch);bad['scenes'][0]['location']='foreign:orchard'
                self.assertRaises(ValueError,B.compile_scope,q,src,read,work['scene_scope'],work['jobs'],bad)
                bad=copy.deepcopy(work['scene_scope']);bad['subjects'][0]['subject']['canonical_entity']='foreign:actor'
                self.assertRaises(ValueError,B.compile_scope,q,src,read,bad,work['jobs'],sch)
                from studio import obligations as O,registry as REG
                from policy import POLICY
                raw_rows=O.findings_from_run(m,POLICY);reg=REG.Registry();file_rows=O.files_now(m)
                with MA.scope(doc,raw,None,RUN.coordinator_mode,RUN.MEDIA_MODES,p):
                    good=CSM.witnesses(m,ROOT,P,POLICY,reg,raw_rows,file_rows);self.assertEqual({x['artifact'] for x in good},{'chapter-source-art','chapter-design-work'})
                    stale=copy.deepcopy(raw_rows);row=next(x for x in stale if x.get('entity')=='chapter-source-art' and x.get('rule')=='CSAS-01');row['not_run']='stale witness'
                    bad=CSM.witnesses(m,ROOT,P,POLICY,reg,stale,file_rows);self.assertNotIn('chapter-source-art',{x['artifact'] for x in bad})
if __name__=='__main__':unittest.main(verbosity=2)
