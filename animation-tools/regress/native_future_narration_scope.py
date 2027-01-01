"""Actual disposable given-source gate records; no real audio or approval.
Only the local scope token is supplied to isolate this helper; actual chapter
scope is independently checked by native_chapter_coverage.scope."""
import copy,sys,unittest
from pathlib import Path
from fractions import Fraction
from unittest.mock import patch
ROOT=Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT),str(ROOT/'studio'),str(ROOT/'regress')]
from regress import layout_input_claims as F,native_narration_coverage as T
from studio import native_asset_coverage as N,obligations as O,policy as PL
from narration import align as AL
from gates import voice
import gateset as GS,registry as REG,manifest as MF
class Tests(unittest.TestCase):
    def test_exact_pending_future_raw_and_selected_negative(self):
        ff=F.Tests();self.addCleanup(ff.doCleanups);f,S,P,*_=ff.setup_case(False);m=f.m
        t=T.Tests();b,ids,duration,*_=t.scope(f,S,P);t.declare(f,'narration-set','nset',list(ids.values()))
        with patch.object(MF.SG,'TRUST',Path(f.trust)),patch.object(AL,'wav_duration',return_value=Fraction(duration)),patch.object(voice.AL,'wav_duration',return_value=Fraction(duration)):
            f.witness(ids['audio']);f.witness('audio-intent:voice-intent')
            files=O.files_now(m);reg=REG.Registry();owned={i:N.declared(m,f.p,files,PL.POLICY,i) for i in (ids['audio'],'audio-intent:voice-intent')}
            old=lambda *args:None
            rows=[r for r in O.findings_from_run(m,PL.POLICY,witness=old) if r.get('evidence',{}).get('artifact') in owned]
            self.assertEqual(len(rows),2,rows)
            def query(rows=rows,far=(),scope={'authority':'test supplied local scope'},witness=old,project=f.p):
                return N.future_rows(m,project,ROOT,PL.POLICY,files,owned,set(far),scope,rows,reg,witness)
            q=query();self.assertEqual(len(q),2,rows)
            self.assertEqual(len(query(far=[ids['audio']])),1)
            self.assertFalse(query(far=owned));self.assertFalse(query(scope=None));self.assertFalse(query(witness=GS.witness(m)))
            for r in q:
                self.assertIn(r['finding'],rows);self.assertTrue(N.defer_future_problem(r['problem'],dict(future_policy_rows=q)))
                self.assertFalse(N.defer_future_problem(dict(r['problem'],detail='foreign'),dict(future_policy_rows=q)))
                self.assertFalse(N.defer_future_problem(r['problem'],{}))
            self.assertEqual(len(query(rows=rows+[copy.deepcopy(rows[0])])),1)
            for field,val in [('verdict','FAIL'),('verdict','NEEDS REVIEW'),('rule','FOREIGN'),('not_run',''),('key','stale')]:
                bad=copy.deepcopy(rows);bad[0][field]=val;self.assertEqual(len(query(rows=bad)),1)
            bad=copy.deepcopy(rows);bad[0]['evidence']['checker_sha256']='0'*64;self.assertEqual(len(query(rows=bad)),1)
            bad=copy.deepcopy(f.p);raw=next(s for s in bad['stages'] if s.get('kind')=='narration-source-audio');raw['assets'][raw['files'][0]]['sha256']='0'*64;self.assertEqual(len(query(project=bad)),1)
if __name__=='__main__':unittest.main(verbosity=2)
