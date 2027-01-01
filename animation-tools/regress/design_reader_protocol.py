"""Actual disposable independently signed typed protocol and design intake.
No provider, generated art, real keys, asset approval or production release.
"""
import copy,sys,unittest
from unittest.mock import patch
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT/'regress'),str(ROOT/'studio'),str(ROOT)]
import reader_commit_reveal as F
from assets import design_jobs as D,design_job_worker as DW
from series import original_source_record as OS
from studio import reader_commit_reveal as CR,source_normalization as SN,signer as SG
import gateset as GS,policy as PL,signer
from motion import worker as W
class Tests(unittest.TestCase):
    def test_actual_typed_original_design_protocol(self):
        f=F.Tests();f.setUp();self.addCleanup(f.doCleanups);patcher=patch.object(SG,'TRUST',Path(f.trust));patcher.start();self.addCleanup(patcher.stop);p2=patch.object(signer,'TRUST',Path(f.trust));p2.start();self.addCleanup(p2.stop);f.test_actual_accountable_protocol_reading_and_plan();m=f.m;P=f.P;readers=['response-a','response-b','register','review'];roles=dict(plan='compiled',source='source',source_record='source-proof',readers=readers,candidates=[],intent='design-intent');f.data('design-intent',dict(format=D.INTENT,departments={k:dict(tool='disposable fixture tool',model='not invoked',tool_sha256='a'*64) for k in ('character','prop','location')}));f.data('design-selection',dict(format=D.SELECTION,source_mode='typed-text',roles=roles));m.source(OS.ORIGIN,True,by=f.people['owner']);self.assertTrue(m.source_ok())
        d=OS.derive(m,['source','normalized','reading','compiled'],ROOT,P);self.assertEqual(d['reader_pair'][2]['kind'],CR.REGISTER_KIND);self.assertEqual(d['reader_protocol']['register']['id'],'register');self.assertFalse(d['art_approved']);f.write('source-proof',OS.KIND,d,['source','normalized','reading','compiled']);self.assertEqual(OS.gate(f.ctx('source-proof'))[0]['verdict'],'PASS')
        # Live actual current gate witnesses, not fixture PASS labels.
        for i in ('normalized','order','pair','revealed','register','comparison','reading','compiled','source-proof'):
            g=GS.run_gates(m,i,PL.POLICY,f.ctx(i));self.assertTrue(g and all(v=='PASS' for v in g.values()),(i,g,[x for v in m.d['verdicts'] if v.get('artifact')==i for x in v.get('evidence',[]) if x.get('verdict')!='PASS']))
        ids=['design-selection','compiled','source','source-proof',*readers,'design-intent'];rec={i:(m.file(i),m.d['artifacts'][i]) for i in m.d['artifacts']};sel,s=DW.select(m,ids,[],rec);self.assertEqual(sel,'design-selection');doc=D.build(m,'compiled','source',source_mode='typed-text',source_record_id='source-proof',reader_ids=readers,intent_id='design-intent',selection_id='design-selection',context=f.c);self.assertEqual(doc['reader_protocol'],d['reader_protocol']);self.assertTrue(doc['source_authorized']);self.assertTrue(doc['plan_reviewed']);self.assertFalse(doc['dispatch_authorized']);self.assertTrue(doc['jobs']);self.assertTrue(all(j['status']!='APPROVED' for j in doc['jobs']))
        live,c,records,ready=DW.prepare(m,ROOT,P,ids,[]);self.assertEqual(ready,doc);f.write('design-jobs',D.KIND,doc,ids);self.assertEqual(D.gate(f.ctx('design-jobs'))[0]['verdict'],'PASS');bad_doc=dict(doc,reader_protocol=dict(doc['reader_protocol'],pair_sha256='0'*64));f.write('forged-design',D.KIND,bad_doc,ids);self.assertEqual(D.gate(f.ctx('forged-design'))[0]['verdict'],'FAIL')
        # Even a byte-identical raw register, a foreign typed parent, and
        # guard-only design register must not replace the actual typed scope.
        legacy=[*readers[:2],'legacy-reg-copy',readers[3]];self.assertRaisesRegex(ValueError,'typed revealed register',D.reader_protocol,m,'compiled','source',legacy,context=f.c)
        f.write('fake-register',CR.REGISTER_KIND,m.file('register').read_bytes(),parents=['pair']);bad=dict(roles,readers=[*readers[:2],'fake-register',readers[3]]);f.data('wrong-selection',dict(format=D.SELECTION,source_mode='typed-text',roles=bad));badids=['wrong-selection',*ids[1:]];badids[badids.index('register')]='fake-register';rec={i:(m.file(i),a) for i,a in m.d['artifacts'].items()};self.assertRaisesRegex(ValueError,'direct current revealed pair',DW.select,m,badids,[],rec);self.assertRaises(ValueError,DW.select,m,[i for i in ids if i!='register'],['register'],rec)
if __name__=='__main__':unittest.main(verbosity=2)
