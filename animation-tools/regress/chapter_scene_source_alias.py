"""Legacy short panel alias is not a missing reader unit. Actual source context."""
import copy,tempfile,sys,unittest
from pathlib import Path
from unittest.mock import patch
ROOT=Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT/'regress'),str(ROOT/'studio'),str(ROOT)]
from regress.chapter_actor_global_boundary import F,header_only
from plan import story,planner as PP,readings as RD,chapter_scene_assembly as CS
from series import chapter_coverage_record as CC
from studio import native_chapter_scene_source_scope as A,obligations as O
from motion import worker as W
import keys
class Tests(unittest.TestCase):
    def test_exact_alias_only_and_real_unread_foreign_source(self):
        with tempfile.TemporaryDirectory() as t:
            h=Path(t).resolve();trust,people=keys.make(h/'keys',{'reviewer':'reviewer'})
            for args in [('oak','Mira','waits',['gallery'],['clock']),('ash','Niko','walks',['room','yard'],['cup','pail'])]:
                with patch.object(F,'png',side_effect=header_only):q,m,r,scope=F.fixture(h,*args,raw_source=True)
                files,_=F.envelopes(q,*args[1:]);reg=RD.new_register(q['text'],q);responses=[]
                for raw in files:
                    d=W.exact_json(raw,'fixture');d['recorded_as']='live';raw=W.canon(d);RD.register(reg,raw,q['text'],F.T,chapter_request=q);responses.append(raw)
                S=story.text_source(q['text'],'typed story');R=RD.compare(q['text'],responses,reg,chapter_request=q)['reading'];p=PP.make(S,reading=R,delivery_rates=(24,48,60));review=RD.review(p,people['reviewer'],'disposable exact source comparison review');R=RD.compare(q['text'],responses,reg,review=review,chapter_request=q)['reading'];p=PP.make(S,reading=R,delivery_rates=(24,48,60));assembly=CS.compile(p,q);D=CC.downstream(p,q,assembly)
                # Only the pure alias checker receives inert structural
                # coverage rows from actual source scene shot assignment.
                # Actual scope() independently replays authorized CAT/COV.
                rows=[dict(unit=i,status='covered',authorization='authorized',detail=['shot:'+s['id'] for sc in assembly['scenes'] for s in sc['shots'] if i in s['panels']]) for i in q['chapter_context']['ordered_panels']]
                cov=dict(request_sha256=q['request_sha256'],coverage={'rows':rows},downstream=D)
                cross=A.aliases(q,S,R,m,cov);self.assertEqual(set(cross),{p['short'] for p in m['panels']})
                bad=[];e=O.Entities(O.read_movement(None,bad),bad);O.add_told(e,[m,S,R],{})
                z=[x for x in bad if x['code']=='STORY NOT READ'];self.assertEqual(len(z),1,z);self.assertTrue(A.exact_problem(z[0],cross))
                for fault in ('missing-panel','foreign-chapter','wrong-reader','unread','missing-unit','foreign-map','omission'):
                    M,rr,d=copy.deepcopy(m),copy.deepcopy(R),copy.deepcopy(cov)
                    if fault=='missing-panel':d['coverage']['rows'].pop()
                    elif fault=='foreign-chapter':M['series_id']='foreign'
                    elif fault=='wrong-reader':rr['source_sha256']='f'*64
                    elif fault=='unread':rr['unresolved']=[dict(unit='000_001')]
                    elif fault=='missing-unit':d['downstream']['reader_units'].pop()
                    elif fault=='foreign-map':d['downstream']['reader_units'][0]['panel']='foreign'
                    else:d['downstream']['omitted']=[dict(id='foreign')]
                    with self.subTest(fault=fault):self.assertRaises(ValueError,A.aliases,q,S,rr,M,d)
                self.assertFalse(A.exact_problem(dict(z[0],detail='1 piece(s) of the story were not understood; nothing at all was read out of 001_001'),cross))
                self.assertFalse(A.exact_problem(dict(z[0],detail='a reading on record was made from another version of the story'),cross))
                self.assertIsNone(A.scope(None,{},ROOT,{},z,'compile-plan',[],[],[],set()))
                self.assertIsNone(A.scope(None,{},ROOT,{},z,'chapter-current-source-replay',None,None,None,set()))
if __name__=='__main__':unittest.main(verbosity=2)
