"""Canonical panel metadata, header-only inert synthetic source fixtures only."""
import copy,sys,tempfile,unittest
from pathlib import Path
from unittest.mock import patch
ROOT=Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT),str(ROOT/'studio'),str(ROOT/'regress')]
from regress.chapter_actor_global_boundary import F,header_only
from plan import story,readings as RD,schema as X
from series import chapter_scene_asset_source as C
from world import chapter_environment_work as W

def reseal(q):
    c=q['chapter_context'];c['response_contract']['required']=RD.chapter_requirements(c)
    c['context_sha256']=X.sha({k:v for k,v in c.items() if k!='context_sha256'});q['request_sha256']=X.sha({k:v for k,v in q.items() if k!='request_sha256'})
    return q

class Tests(unittest.TestCase):
    def test_canonical_scene_environment_occurrences_and_unknown_effects(self):
        with tempfile.TemporaryDirectory() as temp:
            for series,who,verb,places,props in [('ivy','Mira','walks',['workshop','yard','workshop'],['lamp','crate','bell']),('fir','Niko','runs',['orchard','orchard'],['basket','pail'])]:
                with patch.object(F,'png',side_effect=header_only):q=F.fixture(Path(temp).resolve(),series,who,verb,places,props)
                self.assertTrue(all(f.stat().st_size==24 for f in (Path(temp)/series/'crops').iterdir()))
                # Inject explicit analysis field claims into synthetic metadata
                # before independent fixture readers freeze. No measured state.
                for n,p in enumerate(q['chapter_context']['panels']):
                    a=p['analysis'];a['elements'][0]['material']='wood' if n==0 else 'iron';a['lighting']='dim' if n==0 else 'bright'
                    p['analysis_sha256']=X.sha(a)
                    for x in p['spans']:
                        if x['source_kind']=='panel-analysis-claim':x['record_sha256']=p['analysis_sha256']
                # Exact spans include repeated attribution of same lexical word.
                ctx=q['chapter_context'];S=story.text_source(q['text'],'typed story');flat=[x for p in ctx['panels'] for x in p['spans']];ctx['reader_unit_map']=[dict(unit=u['id'],at=u['at'],panel=next(x['panel'] for x in flat if x['at'][0]<u['at'][1] and u['at'][0]<x['at'][1]),spans=[x['at'] for x in flat if x['at'][0]<u['at'][1] and u['at'][0]<x['at'][1]]) for u in S['units']]
                reseal(q);files,reg=F.envelopes(q,who,verb,places,props);c=RD.compare(q['text'],files,reg,chapter_request=q);self.assertFalse(c['disagreements'] or c['ungrounded'] or c['reading']['unresolved']);R=c['reading'];authority=C.source_scope(q,S,R)
                d=W.scope(q,q['request_sha256'],S,R,authority);self.assertTrue(W.verify(q,q['request_sha256'],S,R,authority,d))
                self.assertEqual([s['canonical_location'] for s in d['scenes']],[series+':'+p for i,p in enumerate(places) if i==0 or p!=places[i-1]])
                panels=[p for s in d['scenes'] for p in s['panels']];self.assertEqual([p['panel'] for p in panels],ctx['ordered_panels']);self.assertEqual([p['crop_sha256'] for p in panels],[p['crop_sha256'] for p in ctx['panels']]);self.assertEqual([p['analysis_sha256'] for p in panels],[p['analysis_sha256'] for p in ctx['panels']]);self.assertFalse(any(s['prior_scene_state_reused'] for s in d['scenes']))
                self.assertEqual(panels[0]['environment_claims'][0]['value'],'dim');self.assertEqual(panels[1]['environment_claims'][0]['value'],'bright');self.assertIsNone(panels[0]['actual_lighting']);self.assertIsNone(panels[0]['elements'][0]['selected_material']);self.assertEqual(panels[0]['elements'][0]['claims'][0]['value'],'wood');self.assertIsNone(panels[0]['elements'][0]['native_effect']);self.assertFalse(d['production_ready'])
                for fault in ('location','panel','clock','effect','state','omit'):
                    bad=copy.deepcopy(d)
                    if fault=='location':bad['scenes'][0]['canonical_location']='foreign'
                    elif fault=='panel':bad['scenes'][0]['panels'][0]['crop_sha256']='f'*64
                    elif fault=='clock':bad['scenes'][0]['global_frames'][1]+=1
                    elif fault=='effect':bad['scenes'][0]['panels'][0]['elements'][0]['native_effect']={'invented':True}
                    elif fault=='state':bad['scenes'][0]['panels'][0]['actual_lighting']='dim'
                    else:bad['scenes'][0]['panels'].pop()
                    with self.assertRaises(ValueError):W.verify(q,q['request_sha256'],S,R,authority,bad)
                bad=copy.deepcopy(authority);bad['scenes'][0]['panel_roles'][0]['analysis_sha256']='f'*64
                with self.assertRaisesRegex(ValueError,'scope'):W.scope(q,q['request_sha256'],S,R,bad)
                with self.assertRaisesRegex(ValueError,'request identity'):W.scope(q,'e'*64,S,R,authority)
    def test_effect_occurrence_never_establishes_native_geometry(self):
        panel=dict(analysis_sha256='a'*64,analysis=dict(elements=[dict(kind='effect',name='blue streak',appearance='luminous'),dict(kind='dust',name='cloud',material='unknown')]),elements=[dict(index=0,kind='effect',label='blue streak',entity='fx',candidates=['fx']),dict(index=1,kind='effect',label='cloud',entity=None,candidates=[])])
        entries={'fx':{'kind':'effect'}}
        rows=W.element_claims(panel,entries)
        self.assertEqual(rows[0]['canonical_entity'],'fx');self.assertEqual(rows[1]['raw_kind'],'dust');self.assertEqual(rows[0]['claims'][0]['value'],'luminous');self.assertTrue(all(r['native_effect'] is None and r['actual_geometry'] is None and r['selected_material'] is None for r in rows))
        for fault in ('index','role','entity','label'):
            bad=copy.deepcopy(panel)
            if fault=='index':bad['elements'][1]['index']=0
            elif fault=='role':bad['elements'][1]['kind']='prop'
            elif fault=='entity':bad['elements'][1]['entity']='fx'
            else:bad['elements'][1]['label']='rain'
            with self.assertRaises(ValueError):W.element_claims(bad,entries)
if __name__=='__main__':unittest.main(verbosity=2)
