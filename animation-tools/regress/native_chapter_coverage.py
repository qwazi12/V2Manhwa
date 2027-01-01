"""Ordinary approved chapter source coverage and exact panel alias guard.
Disposable original catalog/source fixtures, reader/reviewer/owner keys,
no production media, actual provider, or publication.
"""
import copy,json,sys,unittest
from pathlib import Path
from unittest.mock import patch
ROOT=Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT/'regress'),str(ROOT/'studio'),str(ROOT)]
from regress import f5_scene_assembly_routes as F
import keys
from studio import run as RUN,project_factory as PF,native_chapter_coverage as NC,obligations as O
from regress.source_profile_routes import attach_accountability,T
from plan import story,readings as RD,planner as PP
from motion import worker as W
from series import approved_chapter_coverage as A
from world import continuity_record as CR
from manifest import Manifest
import manifest as MF
from gateset import Ctx
from policy import POLICY

class Tests(unittest.TestCase):
    def project(self,args,render_mode=None):
        f=F.Tests();f.setUp();self.addCleanup(f.doCleanups)
        f.trust,f.people=keys.make(f.home/'accountability-keys',{'owner':'owner','reviewer':'reviewer','reader-a':'reader','reader-b':'reader'})
        h,r=f.entry(*args);fs=json.loads(Path(r['outputs']['factory-spec.json']['path']).read_bytes());q=json.loads(Path(fs['source']['ref']['path']).read_bytes())['request']
        reg=RD.new_register(q['text'],q);responses=[]
        def save(name,b):
            p=h/name;p.write_bytes(b);return dict(path=str(p),sha256=W.sha(b))
        for k in ('first','second'):
            d=json.loads(Path(fs['reader_pair'][k]['path']).read_bytes());d['recorded_as']='live';raw=W.canon(d,ascii=False);RD.register(reg,raw,q['text'],T,chapter_request=q);responses.append(raw);fs['reader_pair'][k]=save('approved-'+k+'.json',raw)
        fs['reader_pair']['register']=save('approved-register.json',W.canon(reg));comp=RD.compare(q['text'],responses,reg,chapter_request=q)
        P=PP.make(story.text_source(q['text'],'typed story'),reading=comp['reading'],delivery_rates=(24,48,60))
        review=RD.review(P,f.people['reviewer'],'disposable exact chapter independent comprehension review');fs['reading_review']=save('approved-review.json',W.canon(review));fs.pop('plan',None);fs['derive_plan']=True
        raw=PF.canon(fs);factory=PF.create(raw,W.sha(raw),h);P=factory['project'];P['stages']=P['stages'][:next(i for i,s in enumerate(P['stages']) if s['id']=='plan')+1]
        for stage in P['stages']:stage.pop('diagnostic',None)
        sourced=next(s for s in P['stages'] if s['id']=='source-normalization');source=sourced['inputs'][0];source_stage=sourced['needs'][0]
        P['stages'].append(dict(id=A.KIND,department='planning',needs=[source_stage,'chapter-source','series-research','plan','series-research-continuity'],inputs=[source,'chapter-source-record','series-research','plan','series-research-continuity'],run=['{py}',A.WORKER,A.KIND],makes=[A.declaration(A.KIND)]))
        P['stages'].append(dict(id=CR.SOURCE_REQUIREMENTS,department='world',needs=['plan',A.KIND],inputs=['plan'],guard_inputs=[A.KIND],run=['{py}','world/continuity_record.py',CR.SOURCE_REQUIREMENTS],makes=[dict(id=CR.SOURCE_REQUIREMENTS,kind=CR.SOURCE_REQUIREMENTS,path=CR.SOURCE_REQUIREMENTS+'.json')]))
        P['stages'].append(dict(id=CR.APPROVED_LEDGER,department='world',needs=['plan',CR.SOURCE_REQUIREMENTS],inputs=['plan',CR.SOURCE_REQUIREMENTS],run=['{py}','world/continuity_record.py',CR.APPROVED_LEDGER],makes=[dict(id=CR.APPROVED_LEDGER,kind=CR.APPROVED_LEDGER,path=CR.APPROVED_LEDGER+'.json')]))
        if render_mode is not None:P['render_mode']=render_mode
        p=h/'approved-derived-plan-project.json';p.write_bytes(W.canon(P));out=h/'approved-run'
        with patch.object(MF.SG,'TRUST',Path(f.trust)):
            r,_=RUN.run(p,out,quiet=True);self.assertNotIn('invalid',r,r)
            m=Manifest(out/'manifest.json',project=P['name'],trust=f.trust)
            self.assertNotIn(A.KIND,m.d['artifacts'])
            attach_accountability(p,m,f.people);m.source(P['source']['origin'],True,by=f.people['owner']);r,_=RUN.run(p,out,quiet=True)
        return Manifest(out/'manifest.json',project=P['name'],trust=f.trust),json.loads(p.read_bytes()),r
    def test_actual_two_chapter_preart(self):
        for args in [('cedar','Mira','walks',['garden','garden'],['cup','crate']),('elm','Niko','runs',['orchard','orchard'],['basket','lamp'])]:
            with self.subTest(chapter=args[0]):
                m,P,r=self.project(args);states={v['stage']:v for v in r['stages']};self.assertTrue(r['release']['blocked'])
                for i,k,g in [('plan','plan-2','plan'),(A.KIND,A.KIND,A.KIND),(CR.SOURCE_REQUIREMENTS,CR.SOURCE_REQUIREMENTS,'source-obligations'),(CR.APPROVED_LEDGER,CR.APPROVED_LEDGER,CR.APPROVED_LEDGER)]:
                    self.assertIn(states[i]['state'],('RAN','CURRENT'),states[i])
                    self.assertFalse(m.d['artifacts'][i]['draft'])
                    self.assertEqual(m.verdict(i,g,POLICY['gates'][k][g])['verdict'],'PASS')
                self.assertIn(A.KIND,[v['id'] for v in m.d['artifacts'][CR.SOURCE_REQUIREMENTS]['guard_parents']])
                pack=O.pack_from_run(m,P,ROOT);proof=W.exact_json(m.file(A.KIND).read_bytes(),'actual ordinary approved chapter coverage')
                cross=NC.aliases(m,pack,proof);self.assertEqual(set(cross),{'001_001','001_002'})
                # No noncanonical or missing reader/shot identifiers may be
                # hidden behind the old short-panel representation.
                bad=copy.deepcopy(proof);bad['coverage']['coverage']['rows'].pop(0)
                with self.assertRaises(ValueError):NC.aliases(m,pack,bad)
                bad=copy.deepcopy(pack);next(s for s in bad['story'] if s.get('format')=='series-chapter-manifest-1')['panels'][0]['short']='999_999'
                with self.assertRaises(ValueError):NC.aliases(m,bad,proof)
                with self.assertRaises(ValueError):NC.verify_guard(m,Ctx(ROOT,P,m.file('plan'),m=m,id='plan'),'plan',[])
                with self.assertRaises(ValueError):NC.verify_guard(m,Ctx(ROOT,P,m.file('plan'),m=m,id='plan'),'plan',['series-research'])
                self.assertFalse(any(a['kind'] in ('motion','rendered','video','film','soundtrack') for a in m.d['artifacts'].values()))
    def test_only_exact_legacy_alias_and_missing_rows(self):
        c=dict(chapter_scope=dict(plan='plan',legacy_entities=['001_001'],source_panel_crosswalk={'001_001':{'panel':'page001_panel_001'}}))
        x=dict(code='STORY NOT SHOWN',role='plan',about='001_001',detail='this panel is in the story and the plan neither shows it nor says specifically why it is left out')
        self.assertTrue(NC.defer_problem(x,c));self.assertFalse(NC.defer_problem(dict(x,about='999_999'),c));self.assertFalse(NC.defer_problem(dict(x,detail='actual source event omitted'),c));self.assertFalse(NC.defer_problem(x,{}))
        o=dict(artifact='plan',role='plan',entity='001_001',rule='CAT-COV-01',state='MISSING')
        self.assertTrue(NC.defer(o,c))
        for bad in (dict(o,state='FAIL'),dict(o,state='NEEDS REVIEW'),dict(o,entity='999_999'),dict(o,rule='unknown'),dict(o,artifact='foreign')):
            self.assertFalse(NC.defer(bad,c))
if __name__=='__main__':unittest.main(verbosity=2)
