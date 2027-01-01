"""Two actual independent metadata Desk graphs and synthetic cost ledgers.
No spending, providers, process execution, or real approvals.
"""
import tempfile,unittest
from pathlib import Path
from regress.production_desk import Case,S,D
from regress import f4_accounting as A

class Tests(unittest.TestCase):
    def bundle(self,x,c,r,amount):
        run=c['claim_id'];inputs={v.id:v.sha256 for v in r.snapshot.refs};outputs={o.id:o.sha256 for o in r.outputs}
        p=dict(format='accounting-plan-1',version=1,run_id=run,currency='USD',owner_cap_micro=0,providers={'local':dict(paid=False,no_paid=True)},end_to_end=False,workload=dict(kind='shots',measured_units=1,chapter_units=1),stages=[dict(id=r.stage,needs=[],inputs=inputs,outputs=outputs)],cache=[])
        t=x.clock();row=dict(id=r.attempt,stage=r.stage,ordinal=1,work_id='work-'+r.attempt,status='success',start_ns=0,end_ns=S,duration_ns=S,wall_start_utc_ns=t,wall_end_utc_ns=t+S,compute_ns=S,labor_ns=0,inputs=inputs,outputs=outputs,cache_id=None,receipt_sha256='0'*64)
        l=dict(format='accounting-attempt-log-1',version=1,run_id=run,plan_sha256='0'*64,complete=True,clock_id='clock-'+run,start_ns=0,end_ns=S,wall_start_utc_ns=t,wall_end_utc_ns=t+S,attempts=[row])
        idx=dict(format='accounting-receipt-index-1',version=1,run_id=run,log_sha256='0'*64,receipts={})
        led=dict(format='accounting-charge-ledger-1',version=1,run_id=run,log_sha256='0'*64,currency='USD',complete=True,charges=[dict(id='charge',attempt_id=r.attempt,provider='local',state='measured',micro=amount,basis='provider-ledger',evidence_sha256='a'*64)])
        x.clock.n+=S;raw,pins=A.pack((p,l,idx,led));refs={}
        for k,v in zip(('plan','log','receipts','ledger'),raw):
            i='account-'+k;f=x.out/(i+'.json');f.write_bytes(v);x.m.register(i,'report',f.name);refs[k]=D.MG.fresh_ref(x.m,i)
        return refs,pins
    def test_parallel_budget_overrun_holds_unbegun_begun_and_retry(self):
        for k in (0,1):
            with self.subTest(project=k),tempfile.TemporaryDirectory() as t:
                x=Case(Path(t),k);a,b,c=x.names;x.snapshot();mg=x.d.manager
                sa=mg.snapshot_for(a);sc=mg.snapshot_for(c);ca=mg.claim(a,'one',sa,5*S);cc=mg.claim(c,'two',sc,5*S)
                jobs=mg.load()[1]['jobs'];da=jobs[a][0].definition_sha256;dc=jobs[c][0].definition_sha256
                mg.begin(ca['claim_id'],'one','attempt-a',sa,da,4*S)
                if k:mg.begin(cc['claim_id'],'two','attempt-c',sc,dc,4*S)
                out=x.out/(a+'.json');out.write_text('inert metadata result '+str(k));x.m.register(a+'-out','data',out.name,parents=[r.id for r in sa.refs])
                r=D.MG.D.Receipt(a,ca['key'],'attempt-a',1,sa,(D.MG.fresh_ref(x.m,a+'-out'),),False)
                amount=7+4*k;refs,pins=self.bundle(x,ca,r,amount)
                mg.finish(ca['claim_id'],'one',receipt=r,verify_receipt=lambda *_:True,bundle=refs,pins=pins,verify_accounting=lambda *_:True)
                st=mg.status();self.assertEqual(st['budget']['historical_recorded_floor_micro'],amount)
                self.assertEqual(st['jobs'][a]['state'],'COMPLETE')
                self.assertEqual(st['jobs'][b]['state'],'BLOCKED');self.assertEqual(st['jobs'][c]['state'],'RECOVERY_REQUIRED')
                self.assertIn('cost exceeds cap',st['jobs'][b]['reasons'][0]);self.assertIn('cost exceeds cap',st['jobs'][c]['reasons'][0])
                self.assertIn(cc['claim_id'],st['budget']['active_unmeasured_claims'])
                self.assertEqual(x.d.episode_schedule()['dispatch_wave'],[])
                with self.assertRaises(ValueError):mg.renew(cc['claim_id'],'two',2*S)
                if not k:
                    with self.assertRaises(ValueError):mg.begin(cc['claim_id'],'two','attempt-c',sc,dc,S)
                else:
                    with self.assertRaises(ValueError):mg.verify_publication_claim(cc['claim_id'],'two','attempt-c',sc)
                # Accounting proof staleness does not erase the historical
                # charge floor. Independently stop/reconcile active work.
                f=x.m.file(refs['ledger'].id);raw=f.read_bytes();f.write_bytes(b'changed');x.m.register(refs['ledger'].id,'report',f.name);f.write_bytes(raw);x.m.register(refs['ledger'].id,'report',f.name)
                term=x.out/'terminal.json';term.write_text('test only independently reconciled '+str(k));x.m.register('terminal','report',term.name)
                mg.recover(cc['claim_id'],evidence=D.MG.fresh_ref(x.m,'terminal'),verify_reaped=lambda *_:True)
                st=mg.status();self.assertIsNone(st['budget']['exact_total_micro']);self.assertEqual(st['budget']['historical_recorded_floor_micro'],amount);self.assertEqual(st['jobs'][c]['state'],'BLOCKED')
                with self.assertRaises(ValueError):mg.claim(c,'two',mg.snapshot_for(c),3*S)
                self.assertEqual(len(mg.load()[1]['claims']),2)
                out.write_text('new registered output');x.m.register(a+'-out','data',out.name,parents=[r.id for r in sa.refs])
                self.assertEqual(mg.status()['jobs'][a]['state'],'STALE')
                row=next(z for z in x.d.status()['queue'] if z['stage']==a)
                self.assertEqual(row['state'],'BLOCKED');self.assertIn('cost exceeds cap',' '.join(row['reasons']))
                self.assertEqual(row['eligible_workers'],[])
if __name__=='__main__':unittest.main(verbosity=2)
