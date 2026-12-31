"""Synthetic structural accounting controls. No actual paid work or billing APIs."""
import copy
import hashlib
import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT=Path(__file__).resolve().parent.parent
sys.path.insert(0,str(ROOT/'studio'))
import accounting as A


def sha(b):return hashlib.sha256(b).hexdigest()
def raw(o):return json.dumps(o,sort_keys=True,separators=(',',':'),ensure_ascii=True,allow_nan=False).encode()
def h(s):return sha(s.encode())
SEC=10**9
WALL=1700000000*SEC


def fixture():
    src={'src':h('source')};a={'a':h('artifact-a')};b={'b':h('artifact-b')};c={'c':h('artifact-c')};d={'d':h('cached-output')}
    p=dict(format='accounting-plan-1',version=1,run_id='run-1',currency='USD',owner_cap_micro=1000000,
           providers={'local':dict(paid=False,no_paid=True),'api':dict(paid=True,no_paid=True),'forbidden':dict(paid=False,no_paid=False)},
           end_to_end=True,workload=dict(kind='frames',measured_units=48,chapter_units=12960),stages=[
               dict(id='a',needs=[],inputs=src,outputs=a),dict(id='b',needs=['a'],inputs=a,outputs=b),
               dict(id='c',needs=['a'],inputs=a,outputs=c),dict(id='d',needs=['b','c'],inputs={**b,**c},outputs=d),
               dict(id='e',needs=['b','c'],inputs={**b,**c},outputs=d)],
           cache=[dict(id='prior',origin_run_id='run-old',origin_attempt_id='old-d',receipt_sha256=h('old-receipt'),
                       inputs={**b,**c},outputs=d)])
    def row(sid,ord_,start,end,status='success'):
        q=next(x for x in p['stages'] if x['id']==sid)
        aid=sid+str(ord_)
        return dict(id=aid,stage=sid,ordinal=ord_,work_id='work-'+aid,status=status,start_ns=start*SEC,end_ns=end*SEC,
                    duration_ns=(end-start)*SEC,wall_start_utc_ns=WALL+start*SEC,wall_end_utc_ns=WALL+end*SEC,
                    compute_ns=2*(end-start)*SEC,labor_ns=(end-start)*SEC//2,inputs=q['inputs'],outputs=q['outputs'] if status!='failed' else {},
                    cache_id='prior' if status=='cached' else None,receipt_sha256=h('placeholder'))
    l=dict(format='accounting-attempt-log-1',version=1,run_id='run-1',plan_sha256=h('placeholder'),complete=True,clock_id='monotonic-run-1',
           start_ns=0,end_ns=40*SEC,wall_start_utc_ns=WALL,wall_end_utc_ns=WALL+40*SEC,attempts=[
               row('a',1,0,10),row('b',1,10,30),row('c',1,10,15,'failed'),row('c',2,18,25),row('d',1,30,35,'cached'),row('e',1,30,32,'cached')])
    r=dict(format='accounting-receipt-index-1',version=1,run_id='run-1',log_sha256=h('placeholder'),receipts={})
    q=dict(format='accounting-charge-ledger-1',version=1,run_id='run-1',log_sha256=h('placeholder'),currency='USD',complete=True,
           charges=[dict(id='charge-'+x['id'],attempt_id=x['id'],provider='local',state='measured',micro=0,basis='observed-no-paid',evidence_sha256=h('no-paid-'+x['id'])) for x in l['attempts']])
    return tuple(copy.deepcopy(x) for x in (p,l,r,q))


def bind(p,l,r,q):
    l['plan_sha256']=sha(raw(p))
    for x in l['attempts']:x['receipt_sha256']=A.attempt_receipt(x)
    r['log_sha256']=q['log_sha256']=sha(raw(l))
    r['receipts']={x['id']:x['receipt_sha256'] for x in l['attempts']}
    return p,l,r,q


def pack(parts,rebind=True):
    parts=copy.deepcopy(parts)
    if rebind:parts=bind(*parts)
    data=tuple(raw(x) for x in parts)
    return data,{k:sha(v) for k,v in zip(('plan','log','receipts','ledger'),data)}


def report(*parts,rebind=True):
    data,pins=pack(parts or fixture(),rebind)
    return A.account(*data,pins)


class Tests(unittest.TestCase):
    def test_01_parallel_retries_and_shared_cached_work_timing(self):
        out=report();t=out['timing']
        self.assertEqual(out['verdict'],'PASS')
        self.assertEqual(out['attempts'],6)
        self.assertEqual(t['monotonic_elapsed_ns'],40*SEC)
        self.assertEqual(t['wall_elapsed_ns'],40*SEC)
        self.assertEqual(t['total_attempt_elapsed_ns'],49*SEC)
        self.assertEqual(t['union_active_elapsed_ns'],35*SEC)
        self.assertEqual(t['concurrent_overlap_ns'],14*SEC)
        self.assertEqual(t['outside_attempt_intervals_ns'],5*SEC)
        self.assertEqual(t['critical_path_active_ns'],35*SEC)
        self.assertEqual(t['compute']['exact_total_ns'],98*SEC)
        self.assertEqual(t['labor']['exact_total_ns'],49*SEC//2)
        self.assertEqual(t['cache_origin_uses'],{'prior':['d1','e1']})
        self.assertEqual(next(x for x in t['stages'] if x['id']=='c')['retries'],1)
        self.assertEqual(out['cost']['exact_total_micro'],0)
        self.assertTrue(out['cost']['observed_zero_spend'])
        self.assertEqual(out['chapter_throughput']['chapter_elapsed_ns'],[10800*SEC,1])
        self.assertEqual(out['chapter_throughput']['chapters_per_24h'],[8,1])
        self.assertEqual(out['chapter_throughput']['chapter_cost_micro'],[0,1])
    def test_02_deterministic_report_and_exact_pins(self):
        data,pins=pack(fixture())
        a=A.account(*data,pins);b=A.account(*data,pins)
        self.assertEqual(A.canonical(a),A.canonical(b))
        self.assertEqual(a['input_sha256'],pins)
        for k in pins:
            with self.subTest(k=k),self.assertRaises(A.AccountingError):
                A.account(*data,{**pins,k:'0'*64})
    def test_03_actual_provider_paid_retry_and_cache_retrieval_cost(self):
        p,l,r,q=fixture()
        for row in q['charges']:
            if row['attempt_id'] in ('c1','c2','d1','e1'):
                row.update(provider='api',micro=170000,basis='provider-ledger')
        out=report(p,l,r,q)
        self.assertEqual(out['cost']['exact_total_micro'],680000)
        self.assertEqual(out['chapter_throughput']['chapter_cost_micro'],[183600000,1])
        self.assertFalse(out['cost']['observed_zero_spend'])
        self.assertEqual(out['verdict'],'PASS')
    def test_04_unknown_is_never_zero_and_quote_separate(self):
        p,l,r,q=fixture()
        q['charges'][0].update(state='unknown',micro=None,basis='unknown',evidence_sha256=None)
        q['charges'][1].update(state='estimated',micro=123456,basis='quote')
        out=report(p,l,r,q)
        self.assertEqual(out['cost']['measured_subtotal_micro'],0)
        self.assertEqual(out['cost']['estimated_subtotal_micro'],123456)
        self.assertIsNone(out['cost']['exact_total_micro'])
        self.assertFalse(out['cost']['observed_zero_spend'])
        self.assertEqual(out['cost']['unknown_charge_ids'],['charge-a1'])
        self.assertIsNone(out['chapter_throughput']['chapter_cost_micro'])
        self.assertEqual(out['verdict'],'NEEDS REVIEW')
        q['charges'][0]['micro']=0
        with self.assertRaises(A.AccountingError):report(p,l,r,q)
    def test_05_incomplete_ledger_does_not_imply_zero(self):
        p,l,r,q=fixture();q['charges'].pop();q['complete']=False
        out=report(p,l,r,q)
        self.assertEqual(out['verdict'],'NEEDS REVIEW')
        self.assertEqual(out['cost']['uncovered_attempt_ids'],['e1'])
        self.assertIsNone(out['cost']['exact_total_micro'])
        q['complete']=True
        with self.assertRaises(A.AccountingError):report(p,l,r,q)
    def test_06_owner_cap_fail_estimates_review_and_unauthorized_provider(self):
        p,l,r,q=fixture();p['owner_cap_micro']=100
        q['charges'][0].update(provider='api',micro=101,basis='provider-ledger')
        self.assertEqual(report(p,l,r,q)['verdict'],'FAIL')
        q['charges'][0].update(state='estimated',basis='quote')
        self.assertEqual(report(p,l,r,q)['verdict'],'NEEDS REVIEW')
        p['owner_cap_micro']=1000;q['charges'][0].update(provider='local',state='measured',basis='provider-ledger')
        self.assertEqual(report(p,l,r,q)['verdict'],'FAIL')
        q['charges'][0].update(provider='forbidden',state='measured',micro=0,basis='observed-no-paid')
        out=report(p,l,r,q);self.assertEqual(out['verdict'],'NEEDS REVIEW');self.assertFalse(out['cost']['observed_zero_spend'])
    def test_07_incomplete_run_preserves_observed_total_not_chapter_forecast(self):
        p,l,r,q=fixture();l['complete']=False;l['attempts']=l['attempts'][:4];q['charges']=q['charges'][:4];q['complete']=False
        l['attempts'][0]['compute_ns']=None
        out=report(p,l,r,q)
        self.assertEqual(out['verdict'],'NEEDS REVIEW')
        self.assertEqual(out['missing_stages'],['d','e'])
        self.assertEqual(out['unfinished_stages'],['d','e'])
        self.assertEqual(out['chapter_throughput']['status'],'UNAVAILABLE')
        self.assertIsNone(out['timing']['compute']['exact_total_ns'])
        self.assertIsNone(out['cost']['exact_total_micro'])
        l['complete']=True
        with self.assertRaises(A.AccountingError):report(p,l,r,q)
    def test_08_non_end_to_end_scope_prevents_forecast_even_if_complete(self):
        p,l,r,q=fixture();p['end_to_end']=False
        self.assertEqual(report(p,l,r,q)['chapter_throughput']['status'],'UNAVAILABLE')
    def test_09_duplicate_attempt_work_charge_and_cache_origin_rejected(self):
        for fault in ('attempt','work','charge','cache'):
            p,l,r,q=fixture()
            if fault=='attempt':l['attempts'][1]['id']=l['attempts'][0]['id']
            elif fault=='work':l['attempts'][1]['work_id']=l['attempts'][0]['work_id']
            elif fault=='charge':q['charges'][1]['id']=q['charges'][0]['id']
            else:p['cache'].append({**p['cache'][0],'id':'other'})
            with self.subTest(fault=fault),self.assertRaises(A.AccountingError):report(p,l,r,q)
    def test_10_stale_artifact_and_failed_publish_rejected(self):
        for fault in ('inputs','outputs','failed_outputs','cache','missing_dep'):
            p,l,r,q=fixture()
            if fault=='inputs':l['attempts'][1]['inputs']['a']=h('stale')
            elif fault=='outputs':l['attempts'][1]['outputs']['b']=h('stale')
            elif fault=='failed_outputs':l['attempts'][2]['outputs']={'temp':h('failed')}
            elif fault=='cache':p['cache'][0]['outputs']={'d':h('stale')}
            else:p['stages'][1]['inputs']={}
            with self.subTest(fault=fault),self.assertRaises(A.AccountingError):report(p,l,r,q)
    def test_11_clock_rollback_duration_dependency_and_retry_order(self):
        for fault in ('monotonic','wall','duration','outside','dependency','overlap','ordinal','retry_after_done'):
            p,l,r,q=fixture()
            if fault=='monotonic':l['attempts'][0]['end_ns']=-1
            elif fault=='wall':l['attempts'][0]['wall_end_utc_ns']=WALL-1
            elif fault=='duration':l['attempts'][0]['duration_ns']=1
            elif fault=='outside':l['attempts'][0]['end_ns']=41*SEC;l['attempts'][0]['duration_ns']=41*SEC
            elif fault=='dependency':l['attempts'][1]['start_ns']=9*SEC;l['attempts'][1]['duration_ns']=21*SEC
            elif fault=='overlap':l['attempts'][3]['start_ns']=14*SEC;l['attempts'][3]['duration_ns']=11*SEC
            elif fault=='ordinal':l['attempts'][3]['ordinal']=3
            else:l['attempts'][2].update(status='success',outputs=p['stages'][2]['outputs'])
            with self.subTest(fault=fault),self.assertRaises(A.AccountingError):report(p,l,r,q)
    def test_12_cycle_and_unknown_dep_block(self):
        p,l,r,q=fixture();p['stages'][0]['needs']=['b'];p['stages'][0]['inputs']={**p['stages'][0]['inputs'],**p['stages'][1]['outputs']}
        with self.assertRaisesRegex(A.AccountingError,'cycle'):report(p,l,r,q)
        p,l,r,q=fixture();p['stages'][0]['needs']=['absent']
        with self.assertRaises(A.AccountingError):report(p,l,r,q)
    def test_13_receipts_independent_and_stale_plan_or_ledger_binding(self):
        p,l,r,q=bind(*fixture());r['receipts']['a1']='0'*64
        with self.assertRaises(A.AccountingError):report(p,l,r,q,rebind=False)
        p,l,r,q=bind(*fixture());l['attempts'][0]['compute_ns']=999
        r['log_sha256']=q['log_sha256']=sha(raw(l))
        with self.assertRaises(A.AccountingError):report(p,l,r,q,rebind=False)
        p,l,r,q=bind(*fixture());p['owner_cap_micro']=10
        with self.assertRaises(A.AccountingError):report(p,l,r,q,rebind=False)
        p,l,r,q=bind(*fixture());q['log_sha256']='0'*64
        with self.assertRaises(A.AccountingError):report(p,l,r,q,rebind=False)
    def test_14_exact_monetary_schema_and_currency(self):
        for fault in ('float','bool','negative','currency','bad_evidence','bad_basis','no_paid_positive','unknown_provider'):
            p,l,r,q=fixture();x=q['charges'][0]
            if fault=='float':x['micro']=0.
            elif fault=='bool':x['micro']=False
            elif fault=='negative':x['micro']=-1
            elif fault=='currency':q['currency']='EUR'
            elif fault=='bad_evidence':x['evidence_sha256']=None
            elif fault=='bad_basis':x['basis']='quote'
            elif fault=='no_paid_positive':x['micro']=1
            else:x['provider']='unregistered'
            with self.subTest(fault=fault),self.assertRaises(A.AccountingError):report(p,l,r,q)
    def test_15_wall_elapsed_reported_distinctly(self):
        p,l,r,q=fixture();l['wall_end_utc_ns']+=SEC
        out=report(p,l,r,q)
        self.assertEqual(out['timing']['wall_elapsed_ns'],41*SEC)
        self.assertEqual(out['timing']['wall_minus_monotonic_ns'],SEC)
        self.assertEqual(out['timing']['monotonic_elapsed_ns'],40*SEC)
    def test_16_no_provider_evidence_cannot_mean_free(self):
        p,l,r,q=fixture();q['complete']=False;q['charges']=[]
        out=report(p,l,r,q)
        self.assertIsNone(out['cost']['measured_subtotal_micro'])
        self.assertIsNone(out['cost']['exact_total_micro'])
        self.assertFalse(out['cost']['observed_zero_spend'])
    def test_17_cli_read_only_and_fresh_pin_rejects_stale(self):
        data,pins=pack(fixture())
        with tempfile.TemporaryDirectory() as d:
            cmd=[sys.executable,str(ROOT/'studio/accounting.py')]
            for k,v in zip(pins,data):
                path=Path(d)/k;path.write_bytes(v);cmd.extend(['--'+k,str(path),'--'+k+'-sha256',pins[k]])
            proc=subprocess.run(cmd,capture_output=True,env={**os.environ,'PYTHONDONTWRITEBYTECODE':'1'})
            self.assertEqual(proc.returncode,0,proc.stderr.decode())
            self.assertEqual(json.loads(proc.stdout),report())
            cmd[-1]='0'*64
            proc=subprocess.run(cmd,capture_output=True,env={**os.environ,'PYTHONDONTWRITEBYTECODE':'1'})
            self.assertEqual(proc.returncode,2)
            self.assertEqual(proc.stdout,b'')
            self.assertIn(b'BLOCKED',proc.stderr)
    def test_18_missing_duplicate_json_keys_or_receipts(self):
        p,l,r,q=bind(*fixture());r['receipts'].pop('a1')
        with self.assertRaises(A.AccountingError):report(p,l,r,q,rebind=False)
        data,pins=pack(fixture());data=list(data);data[0]=data[0].replace(b'"version":1',b'"version":1,"version":1')
        pins['plan']=sha(data[0])
        with self.assertRaises(A.AccountingError):A.account(*data,pins)


    def test_19_concurrent_wall_rollback_and_out_of_order_log_rows(self):
        p,l,r,q=fixture()
        l['attempts'].reverse()
        self.assertEqual(report(p,l,r,q)['verdict'],'PASS')
        p,l,r,q=fixture()
        # Each interval and dependency remains individually valid, but the
        # b start at monotonic 10 claims wall 20; c end at mono 15 claims wall 15.
        l['attempts'][1]['wall_start_utc_ns']=WALL+20*SEC
        with self.assertRaisesRegex(A.AccountingError,'rollback'):
            report(p,l,r,q)

if __name__=='__main__':unittest.main(verbosity=2)
