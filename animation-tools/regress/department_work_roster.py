"""Canonical actual department work-order expansion; disposable data only."""
import copy,os,sys,tempfile,unittest
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT/'regress'),str(ROOT/'studio'),str(ROOT)]
from studio import department_work_roster as D,department_work_roster_record as DR,production_contract as PC,source_normalization as SN,reader_attestation as RA,plan_compilation as AP
from plan import planner as PP,story,readings as RD,schema as X,story_scene_assembly as SA,story_scene_jobs as SJ,story_scene_join as SC
from regress.typed_story_scene_assembly import pair as multipair,B
from motion import worker as W
from manifest import Manifest
from gateset import Ctx
import keys
T='2027-01-01T06:00:00Z'
def pair(prop=False):
    text='In a museum, Nia waits. Nia looks at a sculpture.' if prop else 'In a station, Oren waits.'
    reg=RD.new_register(text);files=[]
    for p in 'ab':
        rows=[dict(id=p+'place',type='entity',unit='000_001',quote='a museum' if prop else 'a station',what='place',name='museum' if prop else 'station'),
            dict(id=p+'actor',type='entity',unit='000_001',quote='Nia' if prop else 'Oren',what='person',name='Nia' if prop else 'Oren'),
            dict(id=p+'wait',type='event',unit='000_001',quote='waits',actor=p+'actor',verb='wait',places=[['in',p+'place']])]
        if prop:rows += [dict(id=p+'ref',type='reference',unit='000_002',quote='Nia',means=[p+'actor'],among=[p+'actor']),dict(id=p+'prop',type='entity',unit='000_002',quote='a sculpture',what='thing',name='sculpture'),dict(id=p+'look',type='event',unit='000_002',quote='looks',actor=p+'actor',verb='look',target=p+'prop',places=[['at',p+'prop']])]
        b=W.canon(dict(format=RD.FORMAT,reader='reader-'+p,kind='person',recorded_as='live',made_at=T,source_sha256=W.sha(text.encode()),records=rows));RD.register(reg,b,text,T);files.append(b)
    S=story.text_source(text,'typed story');C=RD.compare(text,files,reg);return text,S,C['reading'],files,reg
def profile(S,R,sha,prop=False):
    return dict(format=D.PROFILE,source_sha256=S['sha256'],reading_sha256=X.sha(R),plan_scope_sha256=sha,source_mode='typed-text',audio_mode='wordless',character_mode='native-generated' if prop else 'supplied',render_mode='ordinary-prop' if prop else 'bloodshot',sound_mode='procedural',rates=[24,48,60])
class Tests(unittest.TestCase):
    def test_scope_and_profiles(self):
        for prop in (False,True):
            text,S,R,*_=pair(prop);P=AP.compile_semantics(S,R,{'fps':[24,48,60]});pr=profile(S,R,P['plan_sha256'],prop);z=D.compile(S,R,P,pr,{})
            scene=z['scenes'][0];roles={r['role']:r for r in scene['roles']};want=PC.requirements('typed-text','wordless',scene['actors'],[24,48,60],'procedural',pr['character_mode'],pr['render_mode'])
            self.assertEqual(set(roles),set(want));self.assertEqual(scene['props'],[p['id'] for p in P['props']]);self.assertTrue(all(r['output'] is None and r['command'] is None and r['desk']['state']=='NOT_CLAIMABLE' for r in roles.values()))
            self.assertTrue(roles['ordinary-prop-visual-video@60' if prop else 'film@60']['rate']==60)
            bad=copy.deepcopy(pr);bad['plan_scope_sha256']='1'*64;self.assertRaises(ValueError,D.compile,S,R,P,bad,{})
        S,R,*_=multipair(B);a=SA.compile(S,R);j=SJ.compile(S,R,a);c=SC.compile(S,R,a,j);pr=profile(S,R,c['join_sha256'],True)
        z=D.compile(S,R,None,pr,{},assembly=a,jobs=j,join=c);self.assertEqual(len(z['scenes']),2);self.assertTrue(z['cross_scene']['holds'])
        self.assertNotEqual(z['scenes'][0]['roles'][0]['id'],z['scenes'][1]['roles'][0]['id']);self.assertEqual(z['scenes'][0]['shots'][-1]['editorial_native_range'][1],z['scenes'][1]['shots'][0]['editorial_native_range'][0]);self.assertTrue(all(r['known_input'] is None for s in z['scenes'] for r in s['roles']))
        from plan import story_scene_asset_binding as AB
        from regress.typed_story_scene_assembly import A
        for text in (A,B):
            s0,r0,*_=multipair(text);aa=SA.compile(s0,r0);jj=SJ.compile(s0,r0,aa);cc=SC.compile(s0,r0,aa,jj);pp=profile(s0,r0,cc['join_sha256'],True)
            rr=D.compile(s0,r0,None,pp,{},assembly=aa,jobs=jj,join=cc)['cross_scene']
            self.assertEqual(rr['source_asset_requirements'],AB.requirements(jj));self.assertEqual(rr['source_asset_binding_action']['mode'],AB.MODE)
            self.assertTrue(rr['source_asset_requirements']['production_blocking'])
        bad=copy.deepcopy(c);bad['cuts'][0]['elapsed']=[1,1];self.assertRaises(ValueError,D.compile,S,R,None,pr,{},assembly=a,jobs=j,join=bad)
    def test_registered_source_plan_roster(self):
        for prop in (False,True):
            tmp=tempfile.TemporaryDirectory();self.addCleanup(tmp.cleanup);h=Path(tmp.name).resolve();d=h/'project';d.mkdir();trust,people=keys.make(h/'keys',{'owner':'owner','reader-a':'reader','reader-b':'reader','reviewer':'reviewer'})
            text,S,R,files,reg=pair(prop);P=PP.make(S,reading=R,delivery_rates=(24,48,60));review=RD.review(P,people['reviewer'],'disposable independent exact source review')
            m=Manifest(d/'manifest.json',project='department-roster-'+str(prop),trust=trust);project=dict(name=m.project,source=dict(origin='disposable fixture source'),fps=[24,48,60],stages=[])
            def put(i,k,b,parents=(),guards=(),draft=False):
                p=d/(i+('.txt' if i=='source' else '.json'));p.write_bytes(b if type(b) is bytes else W.canon(b)+b'\n');m.register(i,k,p.name,parents=parents,guard_parents=guards,draft=draft);return Ctx(ROOT,project,p,m=m,id=i)
            put('source','data',text.encode());put('reader-a','data',files[0]);put('reader-b','data',files[1]);put('register','data',reg);put('review','data',review)
            att=RA.create(m,'source','register',['reader-a','reader-b'],'review',[people['reader-a'],people['reader-b']],people['reviewer']);put('accountability','data',att)
            c=put('story','story-source',SN.derive_source(SN._rows(m,['source']),'source'),['source'])
            ins=['source','story','reader-a','reader-b','register','review','accountability'];normalized=SN.derive_reading(SN._rows(m,ins),'source','story',['reader-a','reader-b'],'register','review')
            c=put('reading','story-reading',normalized,ins);plan=AP.compile_semantics(S,normalized,project)
            # Exact diagnostic coordinator plan, independently replayed; never
            # proof of physical or actual drawing authority.
            made=dict(id='plan',kind='plan-2',path='plan.json');project['stages'].append(dict(id='plan',department='planning',diagnostic=True,run=['{py}','studio/source_normalization.py','compile-plan'],inputs=[*ins,'reading'],makes=[made]))
            c=put('plan','plan-2',plan,[*ins,'reading'],draft=True)
            pr=profile(S,normalized,plan['plan_sha256'],prop);put('profile','data',pr);m.source(project['source']['origin'],True,people['owner'])
            self.assertEqual([x['verdict'] for x in AP.gate(c)],['PASS'],AP.gate(c))
            selected=['story','reading','plan','profile'];made=DR.declaration('department-roster');project['stages'].append(dict(id='department-roster',department='planning',diagnostic=True,run=['{py}',DR.WORKER,DR.MODE],inputs=selected,guard_inputs=[],makes=[made]))
            out=d/'.staging'/('fixture-'+str(os.getpid()))/'department-roster-1';out.mkdir(parents=True)
            DR.stage_metadata(m,ROOT,project,selected,[],out,made,code_only=False);raw=(out/made['path']).read_bytes();c=put('department-roster',DR.KIND,raw,selected,draft=True)
            self.assertEqual([x['verdict'] for x in DR.gate(c)],['PASS','NEEDS REVIEW'],DR.gate(c));z=W.exact_json(raw,'work roster')
            self.assertEqual(z['roster']['known_context']['plan']['id'],'plan')
            bad=copy.deepcopy(z);bad['roster']['scenes'][0]['roles'].pop();c=put('department-roster',DR.KIND,bad,selected,draft=True);self.assertEqual(DR.gate(c)[0]['verdict'],'FAIL')
            c=put('department-roster',DR.KIND,raw,selected,draft=False);self.assertEqual(DR.gate(c)[0]['verdict'],'FAIL')
            c=put('department-roster',DR.KIND,raw,selected,draft=True);m.file('source').write_bytes(text.encode()+b' ');self.assertEqual(DR.gate(c)[0]['verdict'],'FAIL')
    def test_registered_multiscene_and_existing_declaration(self):
        from plan import story_scene_record as TA,story_scene_jobs_record as TJ,story_scene_join_record as TC
        tmp=tempfile.TemporaryDirectory();self.addCleanup(tmp.cleanup);h=Path(tmp.name).resolve();d=h/'project';d.mkdir();trust,people=keys.make(h/'keys',{'owner':'owner','reader-a':'reader','reader-b':'reader','reviewer':'reviewer'})
        S,R,C,files,reg=multipair(B);P=PP.make(S,reading=R,delivery_rates=(24,48,60));review=RD.review(P,people['reviewer'],'disposable scene source review only')
        m=Manifest(d/'manifest.json',project='scene-department-test',trust=trust);project=dict(name=m.project,source=dict(origin='disposable fixture source'),fps=[24,48,60],stages=[])
        def put(i,k,b,parents=(),draft=False):
            p=d/(i+('.txt' if i=='source' else '.json'));p.write_bytes(b if type(b) is bytes else W.canon(b)+b'\n');m.register(i,k,p.name,parents=parents,draft=draft);return Ctx(ROOT,project,p,m=m,id=i)
        put('source','data',B.encode());put('reader-a','data',files[0]);put('reader-b','data',files[1]);put('register','data',reg);put('review','data',review)
        att=RA.create(m,'source','register',['reader-a','reader-b'],'review',[people['reader-a'],people['reader-b']],people['reviewer']);put('accountability','data',att)
        put('story','story-source',SN.derive_source(SN._rows(m,['source']),'source'),['source'])
        ins=['source','story','reader-a','reader-b','register','review','accountability'];normalized=SN.derive_reading(SN._rows(m,ins),'source','story',['reader-a','reader-b'],'register','review');put('reading','story-reading',normalized,ins)
        a=SA.compile(S,normalized);jobs=SJ.compile(S,normalized,a);join=SC.compile(S,normalized,a,jobs);pr=profile(S,normalized,join['join_sha256'],True);put('profile','data',pr)
        m.source(project['source']['origin'],True,people['owner'])
        for module,selected in [(TA,['story','reading']),(TJ,[TA.KIND]),(TC,[TJ.KIND]),(DR,[TC.KIND,'profile'])]:
            made=module.declaration(module.KIND);project['stages'].append(dict(id=module.KIND,department='planning',diagnostic=True,run=['{py}',module.WORKER,module.MODE],inputs=selected,guard_inputs=[],makes=[made]))
            out=d/'.staging'/('fixture-'+str(os.getpid()))/(module.KIND+'-1');out.mkdir(parents=True)
            module.stage_metadata(m,ROOT,project,selected,[],out,made,code_only=False);c=put(module.KIND,module.KIND,(out/made['path']).read_bytes(),selected,draft=True)
            self.assertEqual([x['verdict'] for x in module.gate(c)],['PASS','NEEDS REVIEW'],module.gate(c))
        roster=W.exact_json(c.file.read_bytes(),'multi scene canonical department roster')['roster'];self.assertEqual(len(roster['scenes']),2)
        self.assertEqual(set(roster['known_context']),{'source-normalized','reading-comparison','typed-story-scene-assembly','typed-story-scene-jobs','typed-story-scene-join'})
        self.assertTrue(all(r['known_input'] is None for s in roster['scenes'] for r in s['roles']))
        # Existing typed department declaration is generated only after exact
        # caller input and parameters exist. Delegate to actual DG and Desk.
        text,S,R,*_=pair(False);P=AP.compile_semantics(S,R,{'fps':[24,48,60]});src=d/'separate.txt';src.write_bytes(text.encode());stage=dict(id='original',department='intake',kind='data',files=[str(src)],assets={str(src):{'sha256':W.sha(src.read_bytes()),'is':'disposable source'}})
        p=dict(name='separate-example',fps=[24,48,60],stages=[stage]);known={'source':dict(id='src:separate.txt',kind='data',sha256=W.sha(src.read_bytes()))}
        sc=D.compile(S,R,P,profile(S,R,P['plan_sha256']),known)['scenes'][0]
        request=dict(id='normalize',mode='normalize-source',needs=['original'],inputs=['src:separate.txt'],params={'output_id':'story-source'})
        graph=D.extend_declared(p,d,sc,'source-normalized',request,{'source':['original']})
        self.assertEqual(graph['stages'][-1]['run'],['{py}','studio/source_normalization.py','normalize-source'])
        desk=D.desk_context(graph,d);self.assertFalse(desk['claimable']);self.assertIn('src:separate.txt',desk['registered_path_requirements'])
        bad=copy.deepcopy(request);bad['inputs']=['foreign'];self.assertRaises(ValueError,D.extend_declared,p,d,sc,'source-normalized',bad,{'source':['original']})
    def test_current_canonical_reference_candidates(self):
        from regress.environment_reuse_catalog import Tests as Fixture
        for spec in [('cedar','Mira','Atrium','Lantern'),('river','Niko','Depot','Crate')]:
            f=Fixture();self.addCleanup(f.doCleanups);m,p,key,assets,stage,put,old,current,history=f.setup_series(*spec)
            z=D.reference_candidates(current,history);got={x['entity']:x for x in z}
            self.assertEqual({x['entity'] for x in z if x['references']},set(assets))
            self.assertTrue(all(x['decision']=='REVIEW_REFERENCE_REUSE_BEFORE_NEW_ART' and x['references'][0]['status']=='EXACT_HISTORICAL_REFERENCE_REVIEW_REQUIRED' and not x['new_art_ordered'] and not x['approval_transferred'] for x in z if x['references']))
            bad=copy.deepcopy(history);bad['series_id']='foreign';self.assertRaises(ValueError,D.reference_candidates,current,bad)
            # An ambiguous current location/prop is not reusable by name.
            bad=copy.deepcopy(current);entity=next(iter(assets))
            for p0 in bad['chapter_visual_context']:
                for v in [p0['location'],*p0['elements']]:
                    if v.get('entity')==entity:v['candidates']=[entity,'foreign']
            self.assertNotIn(entity,{x['entity'] for x in D.reference_candidates(bad,history)})
if __name__=='__main__':unittest.main(verbosity=2)
