"""Actual native source-bound no-asset/quiet controls, metadata only.

No audio source files, codec, sound worker, signatures, actual source grant,
media access or provider calls. The positive no-added-cue case only permits
construction of an unsigned disposition proposal; the actual consumer
gate must still refuse owner/reviewer absence.
"""
import copy,json,sys,tempfile,unittest
from pathlib import Path
from types import SimpleNamespace as NS
from unittest.mock import patch
ROOT=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(ROOT/'studio'),str(ROOT/'regress'),str(ROOT)]
from finish import reviewed_sound as RS,sound_editorial as E,sound_assets as A,sound_review_handoff as H
from manifest import Manifest
from regress import sound_editorial as F
from regress import sound_acoustic_source as Q
from studio import production_contract as PC
from grey3d.motion3_clock import MotionClock
from gateset import Ctx
from studio import run as RUN

def register(h,f,rig_bytes):
    m=Manifest(h/'manifest.json',project=h.name);ids=[]
    def put(i,kind,d,parents=()):
        p=h/(i+'.json');p.write_bytes(d if isinstance(d,bytes) else E.W.canon(d));m.register(i,kind,p.name,parents=list(parents),draft=False);ids.append(i);return p
    put('source','data',f['source']);put('plan','plan-2',f['plan'],['source'])
    put('rig','skeleton',rig_bytes);put('stage','stage',f['stage'],['plan'])
    put('motion','motion',f['motion'],['stage','rig']);put('intent','audio-intent',f['intent'])
    put('shots','shot-plan',f['shots'],['plan','stage','motion','intent'])
    wind=f['wind'];put('wind-source','wind-source',wind['raw'],['motion'])
    put('wind-contract','wind-contract',wind['contract'],['motion','wind-source'])
    put('wind-pin','wind-pin',dict(format='wind-adapter-pin-1',pin=wind['pin']),['wind-source','wind-contract'])
    put('wind-field','wind-field',E.SP.wind_field(f['motion'],wind),['wind-source','wind-contract','wind-pin','motion'])
    put('sound','sound-plan',f['sound'],['motion','shots','rig','wind-source','wind-contract','wind-pin','wind-field'])
    ed=E.selected(RS.entries(m,ids))
    req=dict(format=RS.REQUEST,editorial_sha256=RS.SG.digest(ed),assets=[],assignments=[])
    put('request','data',req)
    return m,ids,put,req,ed

class Tests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        F.Tests.setUpClass();Q.Cases.setUpClass()
    @classmethod
    def tearDownClass(cls):
        F.Tests.tearDownClass();Q.Cases.tearDownClass()
    def test_actual_optional_local_sources_only_when_exact_no_added_cue(self):
        with tempfile.TemporaryDirectory() as d,patch.object(A,'pcm_header',side_effect=AssertionError('no audio header reads')),patch.object(E.SW,'compute',side_effect=AssertionError('no sound worker execution')):
            h=Path(d).resolve()
            for i,(source,f) in enumerate([('walk',F.Tests.fixtures[0]),('idle',F.Tests.fixtures[1]),('quiet-walk',Q.Cases.docs[0]),('quiet-idle',Q.Cases.docs[1])]):
                p=h/source;p.mkdir();k=i%2
                rig=(F.Tests.h/(('tall','small')[k]+'.json')).read_bytes() if i<2 else (Path(Q.Cases.tmp.name)/(('tall','small')[k]+'.json')).read_bytes()
                m,ids,put,req,orig=register(p,f,rig)
                self.assertFalse(m.source_ok());self.assertFalse(any(a['kind']=='local-sfx-source' for a in m.d['artifacts'].values()))
                ed,assets,rows=RS.work(m,ids,'request')
                self.assertEqual(orig,ed);self.assertEqual(assets,{})
                self.assertEqual(len(rows),len(f['sound']['cues']));self.assertTrue(all(r['asset'] is None and r['status']=='HOLD' for r in rows))
                tasks=RS.obligations(ed,assets,rows)
                # Source-bound numeric/editorial work can prepare exact
                # unsigned review payload, but has no approval to use it.
                meta=NS(d=dict(m.d,source={'scope':m.source_scope()}))
                bad=[dict(id=t['id'],scope_sha256=t['scope_sha256'],decision=t['allowed'][0] if t['allowed'] else 'NO_INTRINSIC_SOUND_REQUIRED',evidence='Independent source disposition proposal only, not actual listening or approval.') for t in tasks]
                if source=='idle':
                    self.assertFalse(ed['cues']);self.assertTrue(tasks);self.assertTrue(all(t['allowed'] for t in tasks))
                    self.assertIn('NO_ADDED_NON_DIEGETIC_OR_UNSPECIFIED_AMBIENCE',{x['decision'] for x in bad})
                    self.assertIn('NO_INTRINSIC_SOUND_REQUIRED',{x['decision'] for x in bad})
                    packet=RS.review_payload(meta,ids,'request',ed,assets,rows,bad)
                    self.assertEqual(packet['decisions'],bad)
                    with self.assertRaisesRegex(ValueError,'complete exact semantic disposition'):RS.review_payload(meta,ids,'request',ed,assets,rows,[])
                else:
                    self.assertTrue(any(not t['allowed'] for t in tasks))
                    with self.assertRaisesRegex(ValueError,'cannot be waived'):RS.review_payload(meta,ids,'request',ed,assets,rows,bad)
                    if source.startswith('quiet'):
                        self.assertTrue(any(t['id'].startswith('environment:source-acoustics:') and not t['allowed'] for t in tasks))
                    if source.endswith('walk'):
                        self.assertTrue(rows);self.assertTrue(any(t['id'].startswith('cue:') and not t['allowed'] for t in tasks))
                # No fake signature, no source grant. Actual legacy and late
                # successor paths cannot use even the exact empty request.
                with self.assertRaises(ValueError):H.source_plan(m,[i for i in ids if i!='request'],req)
                with self.assertRaises(ValueError):RS.derive(m,[i for i in ids if i!='request'])
                source_ids=list(ids);put('review','data',{'format':RS.REVIEW,'unsigned':True},source_ids)
                with self.assertRaises(ValueError):RS.derive(m,source_ids,'request','review')
                out=put('successor',RS.KIND,{'format':RS.FORMAT,'version':RS.RULES,'bindings':[],'dispositions':bad,'production_eligible':False},[*source_ids,'review'])
                self.assertEqual(RS.gate(Ctx(ROOT,{},out,m=m,id='successor'))[0]['verdict'],'FAIL')
                print(source,'native ticks',MotionClock.from_motion(f['motion']).samples_n,'cues',len(rows),'tasks',len(tasks),'unresolved',sum(not t['allowed'] for t in tasks),flush=True)
    def test_static_optional_asset_role_no_semantic_waiver(self):
        for src in ('typed-text','chapter-package'):
            for audio in ('wordless','spoken'):
                q=PC.requirements(src,audio,['actor'],[24,48,60],character_mode='native-generated',sound_mode='local-sfx')
                self.assertTrue(q['local-sfx-sources'].optional);self.assertIn('local-sfx-sources',q['reviewed-sfx-binding'].direct);self.assertFalse(q['reviewed-sfx-binding'].optional)
        st=dict(id='binding',run=['{py}',RS.COMMAND,'build'],inputs=['plan','sound'],makes=[dict(id='binding',kind=RS.KIND,path=RS.OUTPUT)])
        self.assertEqual(RUN.coordinator_mode(st),'reviewed-sfx-binding');self.assertFalse(RUN.media_stage(st))
if __name__=='__main__':unittest.main(verbosity=2)
