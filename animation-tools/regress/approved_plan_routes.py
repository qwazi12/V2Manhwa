"""Actual ordinary trusted approved-plan data-only source replay controls.
All reader envelopes/signers/source are disposable fixture data, no live provider.
"""
import copy,json,sys,unittest
from pathlib import Path
from unittest.mock import patch
ROOT=Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT/'regress'),str(ROOT/'studio'),str(ROOT)]
from source_profile_routes import Tests as SourceFixture,T,attach_accountability
from studio import run as RUN,source_normalization as SN,plan_compilation as AP,project_factory as PF
from plan import story,readings as RD,schema as X,planner as PP
from motion import worker as W
from manifest import Manifest
import manifest as MF,gateset as GS
class Tests(unittest.TestCase):
    def actual(self,p,out,trust,people):
        P=json.loads(p.read_bytes());origin=P['source']['origin']
        with patch.object(MF.SG,'TRUST',Path(trust)):
            r,_=RUN.run(p,out,quiet=True);self.assertTrue(r['release']['blocked']);m=Manifest(out/'manifest.json',project=P['name'],trust=trust);self.assertNotIn('plan',m.d['artifacts']);bundle=attach_accountability(p,m,people);P=json.loads(p.read_bytes());m.source(origin,True,by=people['owner'])
            r,_=RUN.run(p,out,quiet=True)
        m=Manifest(out/'manifest.json',project=P['name'],trust=trust);states={s['stage']:s for s in r['stages']}
        for stage in ('chapter-source','series-research','source-normalization','reading-normalization','plan'):
            if stage not in states:continue
            log=out/'logs'/f'{stage}.log';self.assertIn(states[stage]['state'],('RAN','CURRENT'),(states[stage],log.read_text()[-3000:] if log.is_file() else 'no log'))
        self.assertFalse(m.d['artifacts']['plan']['draft']);self.assertTrue(r['release']['blocked']);self.assertTrue(all(x['signed']['event'] in m.d.get('events',{}) for x in [*bundle['readers'],bundle['reviewer']]));self.assertEqual(AP.gate(GS.Ctx(ROOT,P,m.file('plan'),m=m,id='plan'))[0]['verdict'],'PASS')
        from policy import POLICY
        verdict=m.verdict('plan','plan',POLICY['gates']['plan-2']['plan']);self.assertIsNotNone(verdict);self.assertNotEqual(verdict['verdict'],'FAIL',verdict);self.last_plan_verdict=verdict['verdict'];self.last_plan_reviews=[(x['rule'],x['entity'],x.get('observed')) for x in verdict['evidence'] if x['verdict']=='NEEDS REVIEW'];print('actual integrated plan gate:',P['name'],verdict['verdict'],self.last_plan_reviews,flush=True)
        # Same exact source IDs, but mutate one camera intent or source stage
        # rationale; re-sealing is not authority and must fail whole replay.
        raw=json.loads(m.file('plan').read_bytes());mut=copy.deepcopy(raw);mut['shots'][0]['prov']['why']+=' producer arbitrary override';mut=X.seal(mut);bad=out/'mutated-plan.json';bad.write_text(X.canon(mut));parents=[q['id'] for q in m.d['artifacts']['plan']['parents']];guards=[q['id'] for q in m.d['artifacts']['plan'].get('guard_parents',[])]
        m.register('mutated-plan','plan-2',bad.name,parents=parents,guard_parents=guards,draft=False);self.assertEqual(AP.gate(GS.Ctx(ROOT,P,bad,m=m,id='mutated-plan'))[0]['verdict'],'FAIL')
        # Wrong extra raw plan candidate is not consumed by compiler, even when
        # canonical output bytes are otherwise unchanged.
        extra=out/'extra-candidate.json';extra.write_bytes(m.file('plan').read_bytes());m.register('extra-candidate','data',extra.name,parents=parents,draft=False);same=out/'copied-plan.json';same.write_bytes(extra.read_bytes());m.register('copied-plan','plan-2',same.name,parents=parents+['extra-candidate'],guard_parents=guards,draft=False);self.assertEqual(AP.gate(GS.Ctx(ROOT,P,same,m=m,id='copied-plan'))[0]['verdict'],'FAIL')
        return m
    def test_plan_metadata_not_visual_asset(self):
        import tempfile
        from studio import obligations as O
        with tempfile.TemporaryDirectory() as d:
            p=Path(d);m=Manifest(p/'manifest.json',project='plan-asset-test');src=story.text_source('A guard waits.','typed story');(p/'story.json').write_text(X.canon(src));m.register('story','story-source','story.json',draft=True);plan=PP.make(src);(p/'plan.json').write_text(X.canon(plan));m.register('plan','plan-2','plan.json',parents=['story'],draft=True)
            (p/'not-a-real-sheet.json').write_text('{}');m.register('real-asset-role','character-sheet','not-a-real-sheet.json',parents=['plan'],draft=True);pack=O.pack_from_run(m,dict(name='plan-asset-test'),ROOT);obs=O.generate(pack)
            self.assertEqual(pack['assets'],[dict(id='real-asset-role')]);self.assertFalse(any(o['kind']=='asset' and o['entity']=='plan' for o in obs['obligations']));self.assertTrue(any(o['kind']=='shot' for o in obs['obligations']));self.assertTrue(any(o['kind']=='asset' and o['entity']=='real-asset-role' for o in obs['obligations']))
            (p/'wrong.json').write_text('{"format":"reading-1"}');m.register('plan','plan-2','wrong.json',parents=['story'],draft=True);pack=O.pack_from_run(m,dict(name='plan-asset-test'),ROOT);self.assertTrue(any(x['code']=='WRONG KIND' and x['about']=='plan' for x in pack['found']))
    def test_apc_exact_plan_wrapper_qualifies(self):
        import registry as REG,gateset as GS
        from studio import source_routes as CSR,plan_compilation as AP
        q=GS.ROUTES['plan-2']['plan'];self.assertIs(q[0],CSR.plan_gate);self.assertIn('studio/plan_compilation.py',q[1])
        # Actual registry uses the wrapper's named route rather than a
        # borrowed-use gate that happens to reach AP elsewhere.
        r=REG.Registry();self.assertEqual(r.qualify('APC-01','plan'),'APC-01');self.assertIsNone(r.qualify('APC-01','unrelated-gate'))
        from plan import schema as X
        for key,d in X.RULE.items():
            self.assertEqual(r.by_id[key]['checker'],'plan/schema.py:'+d['fn'].__name__);self.assertEqual(r.qualify(key,'plan'),key)
    def test_actual_approved_original_story(self):
        f=SourceFixture();f.setUp();self.addCleanup(f.doCleanups);p,ids=f.source_fixture();P=json.loads(p.read_bytes());P['stages'].append(dict(id='plan',department='planning',needs=['source','first','second','register','review','source-normalization','reading-normalization'],inputs=[ids['source'],SN.SOURCE,SN.READING,*[ids[i] for i in ('first','second','register','review')]],run=['{py}','studio/source_normalization.py','compile-plan'],makes=[dict(id='plan',kind='plan-2',path='plan.json')]));p.write_bytes(W.canon(P))
        m=self.actual(p,f.home/'out',f.trust,f.people);d=json.loads(m.file('plan').read_bytes());self.assertEqual(d['status'],'COMPLETE');self.assertTrue(d['shots'] and d['actions'] and d['beats']);self.assertEqual(d['source'],story.text_source('A guard waits.','typed story'));self.assertEqual(self.last_plan_verdict,'NEEDS REVIEW');self.assertEqual([(x[0],x[1]) for x in self.last_plan_reviews],[('PLN-03','places:place')]);self.assertIn('source names no place',str(self.last_plan_reviews))
    def test_actual_approved_explicit_place(self):
        f=SourceFixture();f.setUp();self.addCleanup(f.doCleanups);p,ids=f.source_fixture();Pj=json.loads(p.read_bytes());home=f.home;text='In a station, a clerk waits.';reg=RD.new_register(text);files=[]
        for prefix in ('a','b'):
            d=dict(format=RD.FORMAT,reader='reader-'+prefix,kind='person',recorded_as='live',made_at=T,source_sha256=W.sha(text.encode()),records=[dict(id=prefix+'place',type='entity',unit='000_001',quote='a station',what='place',name='station'),dict(id=prefix+'person',type='entity',unit='000_001',quote='a clerk',what='person',name='clerk'),dict(id=prefix+'event',type='event',unit='000_001',quote='waits',actor=prefix+'person',verb='wait',places=[['in',prefix+'place']])]);raw=W.canon(d);RD.register(reg,raw,text,T);files.append(raw)
        comp=RD.compare(text,files,reg);self.assertFalse(comp['reading']['unresolved'],comp);src=story.text_source(text,'typed story');plan=PP.make(src,reading=comp['reading'],delivery_rates=(24,48,60));review=RD.review(plan,f.people['reviewer'],'disposable exact explicit setting independent comprehension review')
        inputs={'source':text.encode(),'first':files[0],'second':files[1],'register':W.canon(reg),'review':W.canon(review)}
        for st in Pj['stages']:
            if st['id'] not in inputs:continue
            path=Path(st['files'][0]);raw=inputs[st['id']];path.write_bytes(raw);st['assets'][str(path)]['sha256']=W.sha(raw)
        Pj['stages'].append(dict(id='plan',department='planning',needs=['source','first','second','register','review','source-normalization','reading-normalization'],inputs=[ids['source'],SN.SOURCE,SN.READING,*[ids[i] for i in ('first','second','register','review')]],run=['{py}','studio/source_normalization.py','compile-plan'],makes=[dict(id='plan',kind='plan-2',path='plan.json')]));p.write_bytes(W.canon(Pj))
        m=self.actual(p,home/'out',f.trust,f.people);d=json.loads(m.file('plan').read_bytes());self.assertEqual(self.last_plan_verdict,'PASS',self.last_plan_reviews);self.assertFalse(self.last_plan_reviews);self.assertEqual(d['places'][0]['name'],'station');self.assertEqual(d['places'][0]['prov']['kind'],'source');self.assertEqual(d['places'][0]['prov']['quote'],'a station')
    def test_actual_approved_chapter(self):
        import f5_scene_assembly_routes as F
        f=F.Tests();f.setUp();self.addCleanup(f.doCleanups)
        import keys
        f.trust,f.people=keys.make(f.home/'accountability-keys',{'owner':'owner','reviewer':'reviewer','reader-a':'reader','reader-b':'reader'});h,r=f.entry('cedar','Mira','walks',['garden','garden'],['cup','crate'])
        # Original independently authorized fixture chapter package is unchanged.
        # Re-seal two disposable reader envelopes as live only in this throwaway
        # test, and sign comparison with a third temporary enrolled reviewer.
        fs=json.loads(Path(r['outputs']['factory-spec.json']['path']).read_bytes());q=json.loads(Path(fs['source']['ref']['path']).read_bytes())['request'];reg=RD.new_register(q['text'],q);responses=[]
        def save(name,b):p=h/name;p.write_bytes(b);return dict(path=str(p),sha256=W.sha(b))
        for k in ('first','second'):
            d=json.loads(Path(fs['reader_pair'][k]['path']).read_bytes());d['recorded_as']='live';raw=W.canon(d,ascii=False);RD.register(reg,raw,q['text'],T,chapter_request=q);responses.append(raw);fs['reader_pair'][k]=save('approved-'+k+'.json',raw)
        fs['reader_pair']['register']=save('approved-register.json',W.canon(reg));comp=RD.compare(q['text'],responses,reg,chapter_request=q);P=PP.make(story.text_source(q['text'],'typed story'),reading=comp['reading'],delivery_rates=(24,48,60));review=RD.review(P,f.people['reviewer'],'disposable exact chapter independent comprehension review');fs['reading_review']=save('approved-review.json',W.canon(review));fs.pop('plan',None);fs['derive_plan']=True
        raw=PF.canon(fs);factory=PF.create(raw,W.sha(raw),h);P=factory['project'];P['stages']=P['stages'][:next(i for i,s in enumerate(P['stages']) if s['id']=='plan')+1]
        for stage in P['stages']:stage.pop('diagnostic',None)
        p=h/'approved-derived-plan-project.json';p.write_bytes(W.canon(P));m=self.actual(p,h/'approved-run',f.trust,f.people);d=json.loads(m.file('plan').read_bytes());self.assertEqual(d['status'],'COMPLETE');self.assertTrue(d['shots'] and d['actions']);self.assertFalse(m.d['artifacts']['chapter-source-record']['draft']);self.assertFalse(m.d['artifacts']['series-research']['draft']);self.assertEqual(self.last_plan_verdict,'PASS',self.last_plan_reviews)
if __name__=='__main__':unittest.main(verbosity=2)
