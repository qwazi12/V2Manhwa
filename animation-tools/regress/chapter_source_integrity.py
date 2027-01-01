"""Actual registered original source/grant controls, no generated art/audio."""
import copy,json,sys,unittest
from pathlib import Path
from types import SimpleNamespace
ROOT=Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT/'regress'),str(ROOT/'studio'),str(ROOT)]
import f_chapter_source_record as C
from f_chapter_project_entry import j,T,RB,ref
from series import source_integrity as SI,chapter_source_record as CSR,registry as REG,intake
from motion import worker as W
from studio.manifest import Manifest

class Tests(C.Tests):
    # Retain independent exact source fixture construction; add only source
    # metadata optional obligations, never generated image/audio content.
    def make_manifest(self,series,n,who):
        m=super().make_manifest(series,n,who)
        d=self.d/(series+'-'+str(n));changed=False
        if getattr(self,'no_narration',False):
            (d/'script.json').unlink();changed=True
        if getattr(self,'uncertain',False):
            p=d/'records/001_001.json';r=json.loads(p.read_bytes());r['unsure_about']=['unknown actor action'];j(p,r);changed=True
        if changed:m=intake.manifest(d,records=d/'records')
        return m
    def setup_case(self,*,draft_art=False,no_narration=False,uncertain=False):
        self.no_narration=no_narration;self.uncertain=uncertain;x=self.chapter();source=x['source']
        if draft_art:
            reg=REG.Registry(self.d/'registry','cedar')
            f=ref(self.d/'draft-art-reference.txt',b'Existing local unapproved source reference metadata only');G,_=reg.add_asset('cedar:mira',dict(asset_id='unfinished-model',status='draft',files=[dict(role='source-reference',**f)]));self.assertFalse(any(z['verdict']=='FAIL' for z in G),G);reg.save();source['registry']=j(Path(source['registry']['path']),reg.d)
            p=Path(source['scope']['path']);scope=json.loads(p.read_bytes());scope['registry_sha256']=reg.d['registry_sha256'];source['scope']=j(p,scope)
        pkg,status,refs=CSR.collect(source,self.d,trust=self.trust,checked_at=T);self.assertEqual(status['status'],'AUTHORIZED_LOCAL_SOURCE');s=j(self.d/'integrity-spec.json',CSR.spec(source));p=j(self.d/'integrity-package.json',pkg)
        m=Manifest(self.d/'integrity-manifest.json',project='integrity-proof',trust=self.trust)
        for i,r in [('package',p),('spec',s)]+[(f'raw-{n}',r) for n,r in enumerate(refs)]:m.register(i,'data',str(Path(r['path']).relative_to(self.d)))
        ids=list(m.d['artifacts']);rows=SI.rows(m,ids);d=SI.derive(rows,'spec','package',trust=self.trust,checked_at=T);out=self.d/SI.PATH;out.write_bytes(W.canon(d)+b'\n');m.register(SI.KIND,SI.KIND,out.name,parents=ids,draft=True);self.m=m;self.rows=rows;self.package=p;self.source=source;self.ctx=SimpleNamespace(m=m,id=SI.KIND,file=out);return d
    def test_actual_missing_art_and_narration(self):
        d=self.setup_case(draft_art=True,no_narration=True);self.assertEqual(d['status'],'SOURCE_INTEGRITY_MATCH',d);self.assertTrue(d['reader_preparation_eligible']);self.assertEqual({x['obligation']['code'] for x in d['downstream_obligations']},{'ASSET_NOT_APPROVED','NO_NARRATION'});self.assertEqual(d['source_replay']['status'],'HOLD');self.assertEqual(SI.gate(self.ctx)[0]['verdict'],'PASS');self.assertFalse(any(d[k] for k in ('source_semantics_approved','history_approved','design_approved','narration_approved','provider_authorized','production_release')))
        # The original complete source authority still refuses this exact scope.
        p=self.d/'full-source.json';p.write_bytes(W.canon(d['source_replay'])+b'\n');self.m.register('full-source',CSR.KIND,p.name,parents=list(self.rows),draft=True);self.assertEqual(CSR.gate(SimpleNamespace(m=self.m,id='full-source',file=p))[0]['verdict'],'FAIL')
    def test_diagnostic_source_reader_preparation(self):
        from studio import source_normalization as SN,reader_work_orders as RO
        from gateset import Ctx
        d=self.setup_case(draft_art=True,no_narration=True);m=self.m;P={'name':m.project,'stages':[]};norm_ids=['package',SI.KIND];E=SN._rows(m,norm_ids);norm=SN.derive_source(E,'package');p=self.d/'story-source.json';p.write_bytes(W.canon(norm)+b'\n');m.register(SN.SOURCE,SN.SOURCE,p.name,parents=norm_ids,draft=True)
        self.assertEqual(SN.source_gate(Ctx(ROOT,P,p,m=m,id=SN.SOURCE))[0]['verdict'],'PASS')
        # A legacy or forged non-draft role cannot convert integrity to a
        # production original source, even with current project owner scope.
        m.register('fake-approved-source',SN.SOURCE,p.name,parents=norm_ids,draft=False)
        roster=dict(format=RO.ROSTER,readers=[dict(principal='reader-a',kind='person'),dict(principal='reader-b',kind='person')]);f=self.d/'roster.json';f.write_bytes(W.canon(roster));m.register('roster','data',f.name,draft=False);m.source('authorized disposable source integrity fixture',True,by=self.people['owner']);self.assertTrue(m.source_ok())
        self.assertEqual(SN.source_gate(Ctx(ROOT,P,p,m=m,id='fake-approved-source'))[0]['verdict'],'FAIL')
        ids=['package',SI.KIND,SN.SOURCE,'roster'];E=SN._rows(m,ids);c=Ctx(ROOT,P,m.path,m=m,id=None);orders=RO.derive(c,m,E,diagnostic=True);self.assertEqual(orders['chapter_source']['kind'],SI.KIND);self.assertFalse(orders['provider_authorized']);self.assertEqual(RO.payload(orders,orders['jobs'][0]['id']),RO.payload(orders,orders['jobs'][1]['id']));q=self.d/RO.PATH;q.write_bytes(W.canon(orders)+b'\n');m.register(RO.KIND,RO.KIND,q.name,parents=ids,draft=True);self.assertEqual(RO.gate(Ctx(ROOT,P,q,m=m,id=RO.KIND))[0]['verdict'],'PASS')
        self.assertRaisesRegex(ValueError,'integrity',RO.derive,c,m,E,diagnostic=False)
        m.register('fake-approved-orders',RO.KIND,q.name,parents=ids,draft=False);self.assertEqual(RO.gate(Ctx(ROOT,P,q,m=m,id='fake-approved-orders'))[0]['verdict'],'FAIL')
    def test_actual_unresolved_source_stays_held(self):
        d=self.setup_case(draft_art=True,uncertain=True);self.assertEqual(d['status'],'SOURCE_REVIEW_REQUIRED',d);self.assertFalse(d['reader_preparation_eligible']);self.assertEqual(d['source_blockers'][0]['obligation']['code'],'ANALYST_UNCERTAIN');self.assertEqual([x['verdict'] for x in SI.gate(self.ctx)],['PASS','NEEDS REVIEW'])
    def test_integrity_attacks(self):
        d=self.setup_case(draft_art=True);self.assertEqual(SI.gate(self.ctx)[0]['verdict'],'PASS');m=self.m;original=list(self.rows);p=self.d/'nondraft.json';p.write_bytes(self.ctx.file.read_bytes());m.register('non-draft',SI.KIND,p.name,parents=original,draft=False);self.assertEqual(SI.gate(SimpleNamespace(m=m,id='non-draft',file=p))[0]['verdict'],'FAIL')
        p=self.d/'forged.json';b=copy.deepcopy(d);b['design_approved']=True;p.write_bytes(W.canon(b)+b'\n');m.register('forged',SI.KIND,p.name,parents=original,draft=True);self.assertEqual(SI.gate(SimpleNamespace(m=m,id='forged',file=p))[0]['verdict'],'FAIL')
        code=self.d/'implementation.py';code.write_text('# inert code identity only');m.register('implementation','code',code.name,draft=False);p=self.d/'code-guard.json';p.write_bytes(self.ctx.file.read_bytes());m.register('code-guard',SI.KIND,p.name,parents=original,guard_parents=['implementation'],draft=True);self.assertEqual(SI.gate(SimpleNamespace(m=m,id='code-guard',file=p))[0]['verdict'],'PASS')
        p=self.d/'guard-only.json';p.write_bytes(self.ctx.file.read_bytes());m.register('guard-only',SI.KIND,p.name,parents=original[:-1],guard_parents=original[-1:],draft=True);self.assertEqual(SI.gate(SimpleNamespace(m=m,id='guard-only',file=p))[0]['verdict'],'FAIL')
        ctx=RB.parse(Path(self.package['path']).read_bytes(),'package')['request']['chapter_context'];ctx['unresolved'].append(dict(code='AMBIGUOUS_OR_UNKNOWN_CAST',panel=ctx['panels'][0]['panel'],figure=0,candidates=[]));source,pending=SI.classify(ctx);self.assertEqual(source[-1]['obligation']['code'],'AMBIGUOUS_OR_UNKNOWN_CAST');self.assertTrue(pending)
        x=Path(self.source['catalog']['path']);x.write_bytes(x.read_bytes()+b' ');self.assertEqual(SI.gate(self.ctx)[0]['verdict'],'FAIL')
if __name__=='__main__':unittest.main(verbosity=2)
