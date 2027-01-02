"""Pure typed visual metadata. All picture, measurement and guard references
are inert numeric test inputs. Nothing is enrolled, approved or decoded.
"""
import copy
from fractions import Fraction
from pathlib import Path
import sys
import tempfile
import unittest

ROOT=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(ROOT),str(ROOT/'studio'),str(ROOT/'regress')]
from regress import typed_visual_fixture as base
from render import ordinary_prop_scene_bridge as SB,ordinary_prop_actor_semantics as AS,ordinary_prop_visual_story_review as VS
from film import scene_global_visual_admission as V


def single_source(home):
    """Use both readers and the text from the same one-scene studio setup."""
    from regress import character_setup as setup
    spec,_=setup.fixture(home,setup.B)
    text=Path(spec['source']['ref']['path']).read_text(encoding='utf-8')
    pair=spec['reader_pair']
    raw=[Path(pair[k]['path']).read_bytes() for k in ('first','second')]
    reading=setup.RD.compare(text,raw,setup.load(pair['register']))['reading']
    source=setup.story.text_source(text,'typed story')
    return base.fixture(text,home,source_pair=(source,reading))


def fixture(home,*,single=False):
    # Reuse the existing source and native clock descriptors. Only numeric
    # addresses and inert hashes are copied from the old frame descriptors.
    args=single_source(home) if single else base.fixture(base.B,home)
    for n,L in enumerate(args[-1]):
        tag='inert-'+str(n)+'-'
        def pin(k):
            return base.pin(tag+k,k)
        def docpin(k,d):
            return base.docpin(tag+k,k,d)
        q=L['request']
        q['inputs']={k:dict(id=p['id'],version=p['version'],fingerprint=p['fp'],kind=p['kind'],sha256=p['sha256'])
                     for k,p in q['inputs'].items()}
        qp=L['request_pin']=docpin('renderrequest',q)
        c=L['candidate']=dict(kind=V.PROP_CANDIDATE,format=SB.PP.RULES,authority=SB.RT.AUTHORITY,
              request=qp,ledger=pin(SB.LED.KIND),prop_requests=pin(SB.PR.KIND),size=q['size'],
              rates={r:[dict(row) for row in rows] for r,rows in L['candidate']['rates'].items()})
        cp=L['candidate_pin']=docpin(V.PROP_CANDIDATE,c)
        complete=dict(kind=SB.OPA.ALL,format=SB.OPA.RULES,holds=[],candidate=cp,
                      force_proof=pin(SB.OPA.NF.KIND),whole_final_semantic_review_required=True,
                      authority='COMPLETE_INDEPENDENT_PROP_VISUAL_AND_REQUIRED_NATIVE_FORCE_SCOPE_NOT_WHOLE_FILM',
                      production_release=False)
        op=docpin(SB.OPA.ALL,complete)
        entries=[];folder=tag+'candidate';clips=L['clips']={}
        for rate in V.RATES:
            r=str(rate)
            clips[r]=dict(pin=base.pin(tag+'clip'+r,V.PROP_VIDEO,V.W.sha((tag+r).encode())),
                          path=tag+'clips/prop-visual-'+r+'.mov')
            for z in c['rates'][r]:
                i=tag+r+'-'+str(z['n'])
                f=dict(kind=SB.FRAME,format=SB.RULES,clock=dict(fps=[rate,1],frame=z['n'],shot=z['shot'],i=z['i']),
                       image=dict(path=folder+'/'+z['path'],sha256=z['image_sha256'],width=z['width'],height=z['height']),
                       canvas=c['size'],pixels_sha256=z['decoded_bgr_sha256'],candidate=cp,prop_complete=op,
                       acquisition=base.pin(i+'-acq',SB.ACQ),production_release=False,
                       authority='CURRENT_INDEPENDENT_FULL_SCENE_MASK_AND_SOURCE_SCOPE_ONLY_NOT_FINAL_ACTOR_SEMANTIC_APPROVAL')
                entries.append((base.docpin(i,SB.FRAME,f),f))
        L['prop_evidence']=dict(folder=folder,frames=entries,complete=complete)
        inputs={p['kind']:p for p in [cp,op,qp,c['ledger'],c['prop_requests'],L['pins']['motion'],L['pins']['camera'],L['intent']['roles']['picture']]}
        source=dict(actor_sequence=pin(AS.SEQUENCE),story_review=pin(VS.REVIEW),frames=[p for p,f in entries],
                    visuals={r:x['pin'] for r,x in clips.items()},production_release=False)
        d=L['rendered']=SB.visual_receipt(inputs,source,'d'*64)
        L['pins']['rendered']=docpin(V.PROP_RENDERED,d)
    return args


class Tests(unittest.TestCase):
    def test_no_alias(self):
        kinds=[V.M.KIND,*V.PROP_LOCAL,*([V.PROP_VIDEO]*3)]
        self.assertTrue(V.roles(kinds,'ordinary-prop'))
        self.assertFalse(V.roles(kinds,V.LEGACY_PROFILE))
        self.assertFalse(V.roles([V.CG.KIND,*kinds[1:]]))
        self.assertFalse(V.roles([*kinds[:-1],'video']))
        self.assertFalse(V.roles([V.M.KIND,*V.LOCAL,*([V.PROP_VIDEO]*3)]))
        self.assertFalse(V.roles([*kinds,kinds[-1]]))
        self.assertFalse(V.roles([V.M.KIND,*V.LOCAL,*(['video']*3)],'ordinary-prop'))

    def check_addresses(self,result):
        for rate in V.RATES:
            V.verify_prop_frames(result,rate)
            hashes=[h for scene in result['scenes'] for h in scene['rates'][str(rate)]['ordered_bgr_sha256']]
            size=result['canvas'][0]*result['canvas'][1]*3
            rows=[(Fraction(n,rate),Fraction(1,rate),size,h) for n,h in enumerate(hashes)]
            self.assertEqual(V.verify_decoded_rows(result,rate,rows),V.hashrows(hashes))
            self.assertRaises(ValueError,V.verify_decoded_rows,result,rate,rows[:-1])
            self.assertRaises(ValueError,V.verify_decoded_rows,result,rate,[*rows[:-1],rows[0]])
            self.assertRaises(ValueError,V.verify_decoded_rows,result,rate,list(reversed(rows)))
            bad=copy.deepcopy(result)
            row=bad['scenes'][0]['rates'][str(rate)]
            row['ordered_bgr_sha256'][0]='f'*64
            row['frame_roster_sha256']=V.hashrows(row['ordered_bgr_sha256'])
            self.assertRaises(ValueError,V.verify_prop_frames,bad,rate)

    def test_single_scene_all_rates(self):
        with tempfile.TemporaryDirectory() as tmp:
            args=fixture(Path(tmp),single=True)
            result=V.scope(*args,profile='ordinary-prop')
            scene,=result['scenes']
            self.assertFalse(result['cut_review'])
            self.assertFalse(result['production_release'])
            self.assertEqual(scene['global_native_range'],result['global_native_range'])
            for rate in V.RATES:
                frame=scene['rates'][str(rate)]
                self.assertEqual(frame['source_frames'],frame['destination_frames'])
                self.assertEqual(frame['clip'],args[-1][0]['clips'][str(rate)]['pin'])
            self.check_addresses(result)

    def test_current_all_rate_receipts(self):
        with tempfile.TemporaryDirectory() as tmp:
            args=fixture(Path(tmp))
            result=V.scope(*args,profile='ordinary-prop')
            self.assertEqual(result['visual_profile'],'ordinary-prop')
            for k in ('actual_video_written','whole_video_decoded','whole_visual_reviewed','audio_verified','production_release'):
                self.assertIs(result[k],False)
            self.assertRaises(ValueError,V.scope,*args)
            self.assertEqual(len(result['scenes']),2)
            self.assertTrue(result['cut_review'])
            self.check_addresses(result)
            L=args[-1][0]
            for fault in ('missing','repeat','swap','stale','foreign-clip','wrong-guard','release','request','candidate'):
                x=copy.deepcopy(L)
                frames=x['prop_evidence']['frames'];d=x['rendered']
                if fault=='missing':frames.pop()
                elif fault=='repeat':frames[-1]=frames[0]
                elif fault=='swap':frames[:2]=frames[1::-1]
                elif fault=='stale':frames[0][1]['pixels_sha256']='f'*64
                elif fault=='foreign-clip':x['clips']['24']['pin']=args[-1][1]['clips']['24']['pin']
                elif fault=='wrong-guard':d['actor_sequence']=d['story_review']
                elif fault=='release':d['production_release']=True
                elif fault=='request':x['request']['inputs']['movement']['fingerprint']='f'*64
                else:x['candidate']['rates']['60'][0]['i']=1
                x['pins']['rendered']=base.docpin(x['pins']['rendered']['id'],V.PROP_RENDERED,d)
                with self.subTest(fault=fault):
                    self.assertRaises((ValueError,V.PC.Hold),V._prop_scope,x,[])


if __name__=='__main__':
    unittest.main()
