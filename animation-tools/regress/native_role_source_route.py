"""Actual ordinary immutable source/reader/plan routing. Disposable text-only
reader/signature fixtures; no narration/audio, artwork, media or release."""
import json,sys,unittest
from pathlib import Path
from unittest.mock import patch
ROOT=Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT/'regress'),str(ROOT/'studio'),str(ROOT)]
from source_profile_routes import Tests as SourceFixture,T,attach_accountability
from studio import run as RUN,source_normalization as SN,obligations as O
from plan import story,readings as RD,planner as PP
from motion import worker as W
from manifest import Manifest
import manifest as MF,gateset as GS
from policy import POLICY
class Tests(unittest.TestCase):
    def test_actual_two_text_source_routes(self):
        for place,actor in [('station','clerk'),('garden','gardener')]:
            with self.subTest(place=place):
                f=SourceFixture();f.setUp();self.addCleanup(f.doCleanups);p,ids=f.source_fixture();P=json.loads(p.read_bytes());home=f.home;text=f'In a {place}, a {actor} waits.';reg=RD.new_register(text);files=[]
                for prefix in ('a','b'):
                    d=dict(format=RD.FORMAT,reader='reader-'+prefix,kind='person',recorded_as='live',made_at=T,source_sha256=W.sha(text.encode()),records=[dict(id=prefix+'place',type='entity',unit='000_001',quote='a '+place,what='place',name=place),dict(id=prefix+'person',type='entity',unit='000_001',quote='a '+actor,what='person',name=actor),dict(id=prefix+'event',type='event',unit='000_001',quote='waits',actor=prefix+'person',verb='wait',places=[['in',prefix+'place']])]);raw=W.canon(d);RD.register(reg,raw,text,T);files.append(raw)
                comp=RD.compare(text,files,reg);src=story.text_source(text,'typed story');plan=PP.make(src,reading=comp['reading'],delivery_rates=(24,48,60));review=RD.review(plan,f.people['reviewer'],'disposable exact source independent comprehension review')
                inputs={'source':text.encode(),'first':files[0],'second':files[1],'register':W.canon(reg),'review':W.canon(review)}
                for st in P['stages']:
                    if st['id'] in inputs:
                        path=Path(st['files'][0]);raw=inputs[st['id']];path.write_bytes(raw);st['assets'][str(path)]['sha256']=W.sha(raw)
                P['stages'].append(dict(id='plan',department='planning',needs=['source','first','second','register','review','source-normalization','reading-normalization'],inputs=[ids['source'],SN.SOURCE,SN.READING,*[ids[i] for i in ('first','second','register','review')]],run=['{py}','studio/source_normalization.py','compile-plan'],makes=[dict(id='plan',kind='plan-2',path='plan.json')]));p.write_bytes(W.canon(P));out=home/'out'
                with patch.object(MF.SG,'TRUST',Path(f.trust)):
                    r,_=RUN.run(p,out,quiet=True);m=Manifest(out/'manifest.json',project=P['name'],trust=f.trust);self.assertNotIn('plan',m.d['artifacts']);attach_accountability(p,m,f.people);m.source(P['source']['origin'],True,by=f.people['owner']);r,_=RUN.run(p,out,quiet=True)
                P=json.loads(p.read_bytes());m=Manifest(out/'manifest.json',project=P['name'],trust=f.trust);states={s['stage']:s for s in r['stages']}
                for sid in ('source-normalization','reading-normalization','plan'):self.assertIn(states[sid]['state'],('RAN','CURRENT'),states[sid])
                self.assertTrue(r['release']['blocked']);self.assertFalse(m.d['artifacts']['plan']['draft']);self.assertEqual(Path(m.d['artifacts']['plan']['path']).parts[:2],('.store','plan'))
                pack=O.pack_from_run(m,P,ROOT);self.assertEqual(pack['artifacts'].get('plan'),'plan',pack['found']);self.assertEqual(pack['plan']['places'][0]['name'],place);self.assertNotIn('film',pack['artifacts']);self.assertNotIn('native_role_selection',pack)
                from studio import native_role_selection as S
                selected=S.select(m,dict(P,render_mode='bloodshot'),O.files_now(m));self.assertEqual(selected['roles'].get('plan'),'plan',selected);self.assertIsNone(selected['projection_rate'])
                if place=='station':
                    # Real repeat RUN.run in the same Python process: original
                    # current plan witness visibly exists at invocation, then
                    # exact run-scoped reset removes it before any stage
                    # blocker. Current output must get a fresh live witness.
                    a=m.d['artifacts']['plan'];rv=POLICY['gates']['plan-2']['plan'];before=GS.witness_rows(m,'plan',a['version'],a['fp'],'plan',rv);self.assertTrue(before)
                    reset=GS.reset_witness;observed=[]
                    def observe(target):
                        if target.path.resolve()==m.path.resolve():
                            self.assertEqual(GS.witness_rows(target,'plan',a['version'],a['fp'],'plan',rv),before)
                            reset(target);self.assertIsNone(GS.witness_rows(target,'plan',a['version'],a['fp'],'plan',rv));observed.append('exact run reset')
                        else:reset(target)
                    with patch.object(GS,'reset_witness',side_effect=observe),patch.object(MF.SG,'TRUST',Path(f.trust)):
                        again,_=RUN.run(p,out,quiet=True)
                    self.assertEqual(observed,['exact run reset']);self.assertEqual(next(x for x in again['stages'] if x['stage']=='plan')['state'],'CURRENT')
                    fresh=Manifest(out/'manifest.json',project=P['name'],trust=f.trust);b=fresh.d['artifacts']['plan'];self.assertEqual((b['version'],b['fp']),(a['version'],a['fp']));self.assertEqual(GS.witness_rows(fresh,'plan',b['version'],b['fp'],'plan',rv),before)
                    self.assertTrue(again['release']['blocked'])

if __name__=='__main__':unittest.main(verbosity=2)
