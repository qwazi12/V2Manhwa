"""Actual ordinary data-only source→plan→symbolic continuity registration.
All source, reader, reviewer and owner records are disposable fixtures.
No render, provider, audio, artwork or release.
"""
import json,sys,unittest
from pathlib import Path
from unittest.mock import patch
ROOT=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(ROOT/'regress'),str(ROOT/'studio'),str(ROOT)]
from regress import source_profile_routes as F
from regress.department_work_roster import pair
from studio import run as RUN,source_normalization as SN
from plan import planner as PP,readings as RD
from motion import worker as W
from world import continuity_record as CR
from manifest import Manifest
import manifest as MF
from policy import POLICY

class Tests(unittest.TestCase):
    def test_ordinary_two_unrelated_preart_source_routes(self):
        for prop in (False,True):
            with self.subTest(prop=prop):
                f=F.Tests();f.setUp();self.addCleanup(f.doCleanups)
                p,ids=f.source_fixture();P=json.loads(p.read_bytes())
                text,S,R,files,reg=pair(prop)
                review=RD.review(PP.make(S,reading=R,delivery_rates=(24,48,60)),f.people['reviewer'],'disposable independent exact source')
                data={'source':text.encode(),'first':files[0],'second':files[1],'register':W.canon(reg),'review':W.canon(review)}
                for st in P['stages']:
                    if st['id'] in data:
                        path=Path(st['files'][0]);raw=data[st['id']];path.write_bytes(raw);st['assets'][str(path)]['sha256']=W.sha(raw)
                P['fps']=[24,48,60]
                P['stages'].append(dict(id='plan',department='planning',needs=['source','first','second','register','review','source-normalization','reading-normalization'],inputs=[ids['source'],SN.SOURCE,SN.READING,*[ids[i] for i in ('first','second','register','review')]],run=['{py}','studio/source_normalization.py','compile-plan'],makes=[dict(id='plan',kind='plan-2',path='plan.json')]))
                for mode,inputs in [(CR.SOURCE_REQUIREMENTS,['plan']),(CR.APPROVED_LEDGER,['plan',CR.SOURCE_REQUIREMENTS])]:
                    P['stages'].append(dict(id=mode,department='world',needs=inputs,inputs=inputs,run=['{py}','world/continuity_record.py',mode],makes=[dict(id=mode,kind=mode,path=mode+'.json')]))
                p.write_bytes(W.canon(P));out=f.home/'out'
                with patch.object(MF.SG,'TRUST',Path(f.trust)):
                    before,_=RUN.run(p,out,quiet=True)
                    self.assertNotIn('invalid',before,before)
                    self.assertTrue(before['release']['blocked'])
                    m=Manifest(out/'manifest.json',project=P['name'],trust=f.trust)
                    self.assertNotIn(CR.SOURCE_REQUIREMENTS,m.d['artifacts'])
                    F.attach_accountability(p,m,f.people)
                    m.source(P['source']['origin'],True,by=f.people['owner'])
                    r,_=RUN.run(p,out,quiet=True)
                self.assertTrue(r['release']['blocked'])
                states={v['stage']:v for v in r['stages']}
                m=Manifest(out/'manifest.json',project=P['name'],trust=f.trust)
                for i,k,gate in [('plan','plan-2','plan'),(CR.SOURCE_REQUIREMENTS,CR.SOURCE_REQUIREMENTS,'source-obligations'),(CR.APPROVED_LEDGER,CR.APPROVED_LEDGER,'approved-source-continuity')]:
                    self.assertIn(states[i]['state'],('RAN','CURRENT'),states[i])
                    a=m.d['artifacts'][i]
                    self.assertFalse(a['draft'])
                    self.assertTrue(a['path'].startswith('.store/'))
                    self.assertEqual(m.verdict(i,gate,POLICY['gates'][k][gate])['verdict'],'PASS')
                self.assertFalse(any(a['kind'] in ('motion','rendered','video','film','soundtrack') for a in m.d['artifacts'].values()))
if __name__=='__main__':unittest.main(verbosity=2)
