"""Canonical panel metadata controls, deliberately no image data or key.

The existing chapter fixture normally creates tiny decodable PNGs. Here we
supply only an incomplete 24-byte header plus dimensions, not an image, to
exercise the established metadata reader. No source artwork is approved.
"""
import copy,struct,sys,tempfile,unittest
from pathlib import Path
from types import SimpleNamespace as NS
from unittest.mock import patch
ROOT=Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT),str(ROOT/'studio'),str(ROOT/'regress')]
from regress import f5_chapter_intent as F
from plan import chapter_scene_assembly as CS,chapter_scene_native as CN,chapter_intent as CI,planner,story,readings as RD,schema as X
from series import scene_asset_source as S,original_source_record as OS
from studio import source_normalization as SN
from assets import scene_actor_global_work as G
from motion import worker as W
from regress.scene_intrinsic_binding import pin

def header_only():
    return b'\x89PNG\r\n\x1a\n'+struct.pack('>I',13)+b'IHDR'+struct.pack('>II',4,3)

class Tests(unittest.TestCase):
    def test_two_chapter_source_actor_panel_scopes(self):
        with tempfile.TemporaryDirectory() as t:
            h=Path(t).resolve()
            for series,who,verb,places,props in [('copper','Mira','walks',['workshop','yard','workshop'],['cup','crate','lamp']),('cedar','Niko','runs',['orchard','station'],['basket','bench'])]:
                with patch.object(F,'png',side_effect=header_only):
                    q=F.fixture(h,series,who,verb,places,props)
                # The incomplete input header contains no IDAT payload and
                # cannot yield an actual image, proof of art or live reader.
                self.assertTrue(all(f.stat().st_size==24 for f in (h/series/'crops').iterdir()))
                files,register=F.envelopes(q,who,verb,places,props);c=RD.compare(q['text'],files,register,chapter_request=q);r=c['reading']
                self.assertFalse(r['unresolved'] or c['ungrounded'] or c['disagreements'])
                self.assertEqual(r['recorded_as'],'fixture')
                p=planner.make(story.text_source(q['text'],'typed story'),reading=r,delivery_rates=(24,48,60));a=CS.compile(p,q);self.assertTrue(a['production_blocking'])
                canonical=series+':'+who.lower();self.assertEqual([s['location'] for s in a['scenes']],[series+':'+x for x in places])
                expected=[u['panel'] for u in q['chapter_context']['panels']]
                seen=[];cursor=0
                for scene in a['scenes']:
                    self.assertEqual(scene['window']['plan_frames'][0],cursor);cursor=scene['window']['plan_frames'][1]
                    actors=[b for b in scene['roster'] if b['kind']=='character'];self.assertEqual(len(actors),1);self.assertEqual(actors[0]['entity'],canonical);self.assertTrue(actors[0]['panels']);seen+=scene['panel_ids']
                    self.assertFalse(any('root' in b or 'position' in b for b in scene['roster']))
                self.assertEqual(seen,expected);self.assertEqual(cursor,p['timing']['frames']);self.assertEqual(a['clock']['exports'],{'24':cursor,'48':2*cursor,'60':5*cursor//2})
                self.assertTrue(all(canonical in l['shared_identity'] and l['physical_transfer'] is None for l in a['edits']))
                native=CN.compile(p,r,q,a);self.assertTrue(native['production_blocking'])
                for row in native['scenes']:
                    self.assertEqual(row['reading']['recorded_as'],'fixture');self.assertIsNone(row['reading']['review']);self.assertIn(canonical,{x['canonical_id'] for x in row['identity']})
                self.assertEqual({x['scene'] for x in native['scenes']}|{x['scene'] for x in native['unresolved']},{s['id'] for s in a['scenes']})
                print(series,'chapter scene count',len(a['scenes']),'native draft projected',len(native['scenes']),'holds',native['unresolved'],flush=True)
                # Cross-chapter/source identity must not be inferred by name,
                # nor may a panel or scene be removed while preserving a seal.
                for bad in (list(reversed(a['scenes'])),a['scenes'][:-1]):
                    with self.assertRaises(CS.Refused):CS.merge(p,q,bad)
                bad=copy.deepcopy(a['scenes']);bad[1]['roster'][0]['entity']='foreign:'+who.lower()
                with self.assertRaises(CS.Refused):CS.merge(p,q,bad)
                # A current canonical chapter scene can't be relabeled as the
                # original typed-source global roster. Actual registered
                # route requires M/current I and V, not chapter draft kinds.
                self.assertFalse(G.roles(['chapter-scene-assembly',G.V.KIND]))
                self.assertFalse(G.roles(['chapter-native-scene-project',G.V.KIND]))
                with self.assertRaises((ValueError,KeyError)):G.prepare(a,pin('chapter','chapter-scene-assembly'),{},pin('fake','approved-typed-scene-intrinsic-asset-binding'),[])
    def test_legacy_draft_native_chapter_has_no_current_canonical_rig_binding(self):
        # Evidence of the remaining integration gap, NOT a production
        # control: two different metric-supplied fixture bodies can follow
        # the same series character through an editorial cut. The old route
        # explicitly remains diagnostic; never bless this as C2/C3 reuse.
        from regress.f5_scene_native import Tests as Old
        from regress.f6_motion import numeric_skeleton
        with tempfile.TemporaryDirectory() as t:
            h=Path(t).resolve();rigs={n:numeric_skeleton(h,n) for n in ('tall','small')}
            for series,who,places,props in [('maple','Emi',['hall','yard'],['cup','lamp']),('birch','Tari',['studio','garden'],['box','pail'])]:
                with patch.object(F,'png',side_effect=header_only):q=F.fixture(h,series,who,'waits',places,props)
                fs,reg=F.envelopes(q,who,'waits',places,props);r=RD.compare(q['text'],fs,reg,chapter_request=q)['reading'];p=planner.make(story.text_source(q['text'],'typed story'),reading=r,delivery_rates=(24,48,60));sc=CN.propose_schedule(p,r,q)
                self.assertEqual(sc['status'],'NEEDS REVIEW',sc['unresolved']);canonical=series+':'+who.lower();bundles=[];inputs={}
                self.assertEqual(len(sc['scenes']),2)
                for loc,(scene,key) in enumerate(zip(sc['scenes'],('tall','small'))):
                    a=next(x for x in scene['identity'] if x['canonical_id']==canonical);self.assertTrue(a['entity'])
                    metric=Old.metric(NS(rigs=rigs),scene,False,key,loc);paths={key:rigs[key]};inputs[scene['scene']]=dict(metric=metric,skeleton_paths=paths)
                    b=CN.numerical_scene(scene,metric,paths,width=160,height=120);self.assertTrue(b['production_blocking']);bundles.append(b)
                one=next(iter(bundles[0]['motion']['skeletons'].values()));two=next(iter(bundles[1]['motion']['skeletons'].values()));self.assertNotEqual(one['sha256'],two['sha256'])
                joined=CN.join_numerical(sc,bundles,inputs);self.assertTrue(joined['production_blocking']);self.assertIn('NO_SHARED_WORLD_PHYSICAL_TRAJECTORY_OR_RELEASE',joined['authority'])
                self.assertIn(canonical,joined['edits'][0]['shared_identity']);self.assertIsNone(joined['edits'][0]['transport'])
                print(series,'same canonical actor accepted two distinct synthetic rigs in legacy *draft* only',one['sha256'][:12],two['sha256'][:12],flush=True)
    def test_chapter_origin_cannot_be_laundered_as_original_typed_authority(self):
        with tempfile.TemporaryDirectory() as t:
            root=Path(t);raw=root/'chapter.json';raw.write_bytes(W.canon(dict(format='chapter-reader-package-1',request={'fixture':'no source artwork'})))
            self.assertEqual(SN.source_mode(raw.read_bytes()),'chapter-package')
            by={i:dict(pin(i,k),draft=False,parents=[]) for i,k in [('raw','data'),('source',SN.SOURCE),('read',SN.READING)]}
            by['source']['parents']=[{'id':'raw'}];by['read']['parents']=[{'id':'raw'},{'id':'source'}]
            rec={i:(raw if i=='raw' else root/(i+'.json'),a) for i,a in by.items()}
            m=NS(d={'source':{'origin':'canonical-chapter'},'artifacts':by},source_ok=lambda:True,source_scope=lambda:dict(inputs=[{'id':'raw'}]))
            # source_ok is explicitly a fixture stub; no actual user source
            # grant or key. Actual origin/schema predicate is exercised.
            with patch.object(S.SN,'source_gate') as gate,patch.object(S.SN,'reading_gate') as reading:
                with self.assertRaisesRegex(ValueError,'original typed story rights'):S.derive(m,None,rec,list(rec),[],S.SOURCE)
                m.d['source']['origin']=OS.ORIGIN
                with self.assertRaisesRegex(ValueError,'chapter cannot substitute original typed source'):S.derive(m,None,rec,list(rec),[],S.SOURCE)
                gate.assert_not_called();reading.assert_not_called()
if __name__=='__main__':unittest.main(verbosity=2)
