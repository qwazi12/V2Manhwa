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
if __name__=='__main__':unittest.main(verbosity=2)
