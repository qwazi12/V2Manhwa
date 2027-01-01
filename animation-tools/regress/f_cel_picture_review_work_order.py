"""Data-only optional production review workflow. No picture/codec/media.
Fixture stage authorization and original published-file receipt are mocked
explicitly; actual manifest metadata, source/owner/reviewer signatures, exact
request and optional verdict issuance/replay are used. Nonplayable .png path
contains inert metadata only, never actual image bytes.
"""
import copy,sys,unittest
from pathlib import Path
from unittest.mock import patch
from types import SimpleNamespace as NS
R=Path(__file__).resolve().parents[1];sys.path[:0]=[str(R/'studio'),str(R),str(R/'regress')]
from regress import f_cel_review_identity as Fixture
from regress.production_cels import data
from studio import cel_picture_review_work_order as Q
from finish import production_cels as PC,cel_picture_observation as CO,cel_visual_review as CVR,production_cel_delivery as CD
from motion import worker as W
from manifest import Manifest

class Tests(unittest.TestCase):
    def setUp(self):
        self.fx=Fixture.Tests();self.fx.setUp();self.m=self.fx.m;self.root=self.fx.root;self.people=self.fx.people;self.project_path=self.root/'project.json';self.build()
    def tearDown(self):self.fx.tearDown()
    def build(self,blank=False):
        m=self.m;n,*_=data();a=m.d['artifacts'];packs={w:PC.pin(a[w+'-pack']) for w in ('visitor','clerk')};n['packs']=packs
        j=n['jobs'][0];j.update(actor='visitor',design=packs['visitor'],state='absent' if blank else 'visible',disposition='TRANSPARENT_ONLY' if blank else 'PAINT_CANDIDATE')
        j['id']=PC.digest({k:v for k,v in j.items() if k not in ('id','uses')});self.j=j
        order=PC.recipe(n,list(packs.values()),[]);self.fx.put('jobs',PC.JOB_KIND,order,['visitor-pack','clerk-pack'])
        if not blank:
            m.record('jobs',PC.AD.AUTH_GATE,'PASS',[dict(rule='fixture-dispatch',verdict='PASS',observed='disposable owner metadata control')],rule_version=PC.AD.AUTH_RULES,by=self.people['art-owner'])
            self.fx.put('delivery',PC.DELIVERY_KIND,{'fixture':'metadata only'},['jobs']);self.fx.put('observation','native-cel-picture-observation',{'fixture':'no pixels'},['jobs','delivery'])
        mode=CD.TRANSPARENT if blank else CD.PAINT;o=CD.declaration(mode,'blank' if blank else 'paint',j);ids=['jobs'] if blank else ['jobs','delivery','observation'];self.i=o['id']
        s=dict(id='cel-stage',run=['{py}',CD.WORKER,mode],inputs=ids,needs=['jobs'] if blank else ['jobs','delivery','observation'],makes=[o]);self.s=s;self.P=dict(name=m.project,stages=[s]);self.project_path.write_bytes(W.canon(self.P));self.project_sha=W.sha(self.project_path.read_bytes())
        p=self.root/o['path'];p.write_text('nonplayable disposable fixture metadata; no image bytes');m.register(self.i,PC.CEL_KIND,p.name,parents=ids,draws=o['draws'],shot=o['shot'],frames=o['frames']);a=m.d['artifacts'][self.i];m.register(self.i,PC.CEL_KIND,p.name,parents=ids,draws=o['draws'],shot=o['shot'],frames=o['frames'],note='fixture key '+Q.LN.key_of(s,a));a=m.d['artifacts'][self.i]
        m.source('disposable exact source metadata only',True,self.people['source-owner']);c=NS(m=m,id=self.i);measure={'visible_pixels':0 if blank else 12,'bbox':None if blank else [1,1,3,4],'decoded_bgra_sha256':'1'*64};rows=[CVR.finding(c,'CELV-01','PASS','inert fixture measured scope stand-in',j['id'],'measured')]
        if blank:rows.append(CVR.finding(c,'CELV-02','PASS','inert fixture exact transparent scope',j['id']+'/transparent','measured'))
        else:
            rows += [CVR.finding(c,'CELV-02','NEEDS REVIEW',q['check']+' exact independent fixture observation',q['unit'],'proxy',q) for q in CVR.unit_scope(j,a,measure)]
            rows.append(CVR.finding(c,'CELV-07','NEEDS REVIEW','current independent picture observation required',j['id']+'/independent-picture','declared'))
        r=Q.GS.routed(PC.CEL_KIND,'visual-art');m.record(self.i,'visual-art','PASS' if blank else 'NEEDS REVIEW',rows,rule_version=PC.RULES,tool='visual-art@'+Q.GS.ident(r[1]));self.expected={self.i:dict(st=s,inputs=set(ids),guards=set())}
    def call(self,fn,*args,**kwargs):
        # Actual request/submit logic and metadata/signature verification,
        # no real media scope, no actual runner publication or raster bytes.
        with patch.object(Q.RUN,'load',return_value=(self.P,self.root,self.root)),patch.object(Q.LN,'required',return_value=(self.P,self.root,self.root,self.expected,[])),patch.object(Q.LN,'proven',return_value=True),patch.object(Q.MA,'active',return_value=Q.RUN.coordinator_mode(self.s)),patch.object(Q.MA,'require'):
            return fn(self.m,self.project_path,self.project_sha,self.i,*args,**kwargs)
    def observations(self,req):return [dict(unit=z['unit'],scope_sha256=z['scope_sha256'],verdict='PASS',observed='disposable explicit independent observation of fixture metadata only') for z in req['units']]
    def test_exact_current_request_and_optional_signed_review(self):
        req=self.call(Q.request);self.assertTrue(req['signature_required']);self.assertEqual(req['status'],'INDEPENDENT_PICTURE_REVIEW_OWED');self.assertTrue(req['units']);self.assertFalse(req['release_authorized']);self.assertIsNone(self.m.verdict(self.i,CO.GATE,CO.RULES))
        out=self.call(Q.submit,req,self.observations(req),self.people['independent-reviewer']);self.assertEqual(out['status'],'SIGNED_HUMAN_REVIEW_RECORDED_RUNNER_REPLAY_REQUIRED');self.assertFalse(out['machine_visual_gate_approved']);self.assertEqual(self.m.verdict(self.i,'visual-art',PC.RULES)['verdict'],'NEEDS REVIEW')
        # Actual current CO.apply consumes optional human gate, no bypass of
        # separate machine prerequisites; fixture rows are non-media metadata.
        rows=self.m.verdict(self.i,'visual-art',PC.RULES)['evidence'];rows=[r for r in rows if r['rule']!='CELV-07'];q=CO.apply(NS(m=self.m,id=self.i),self.j,self.m.d['artifacts'][self.i],{},rows);self.assertTrue(all(r['verdict']=='PASS' for r in q))
    def test_transparent_absent_has_no_picture_review_or_signature(self):
        self.build(blank=True);req=self.call(Q.request);self.assertEqual(req['status'],'NOT_OWED_TRANSPARENT');self.assertFalse(req['signature_required']);self.assertFalse(req['units'])
        with self.assertRaisesRegex(ValueError,'non-owed'):self.call(Q.submit,req,[],self.people['independent-reviewer'])
        self.assertIsNone(self.m.verdict(self.i,CO.GATE,CO.RULES))
    def test_foreign_or_stale_request_incomplete_observation_or_owner_refused(self):
        req=self.call(Q.request);bad=copy.deepcopy(req);bad['artifact']['sha256']='0'*64
        with self.assertRaisesRegex(ValueError,'stale/foreign'):self.call(Q.submit,bad,self.observations(req),self.people['independent-reviewer'])
        with self.assertRaises(ValueError):self.call(Q.submit,req,[],self.people['independent-reviewer'])
        with self.assertRaisesRegex(ValueError,'distinct enrolled reviewer'):self.call(Q.submit,req,self.observations(req),self.people['source-owner'])
        self.assertIsNone(self.m.verdict(self.i,CO.GATE,CO.RULES))
    def test_no_signed_private_scope_never_reads_receipt(self):
        with patch.object(Q.RUN,'load',return_value=(self.P,self.root,self.root)),patch.object(Q.MA,'active',side_effect=Q.MA.Refused('no current scope')),patch.object(Q.LN,'required',side_effect=AssertionError('private lineage read')):
            with self.assertRaisesRegex(ValueError,'no current scope'):Q.request(self.m,self.project_path,self.project_sha,self.i)
    def test_measured_failure_not_signable(self):
        v=self.m.verdict(self.i,'visual-art',PC.RULES);e=copy.deepcopy(v['evidence']);e.append(dict(rule='CELV-04',verdict='FAIL',observed='measured fixture detached seam'))
        self.m.record(self.i,'visual-art','FAIL',e,rule_version=PC.RULES,tool=v['tool'])
        with self.assertRaisesRegex(ValueError,'measured visual faults'):self.call(Q.request)
if __name__=='__main__':unittest.main(verbosity=2)
