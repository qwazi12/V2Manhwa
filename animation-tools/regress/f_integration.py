"""Actual shipped runner boundary tests. Tiny text/JSON fixtures, never film generation."""
import copy,json,os,stat,subprocess,sys,tempfile,unittest
from pathlib import Path
R=Path(__file__).resolve().parents[1];sys.path[:0]=[str(R/'studio'),str(R/'gates'),str(R/'grey3d'),str(R/'regress')]
from manifest import Manifest,sha
import gateset as GS,findings as F,policy as PL,rigcontract as RC,observe as OBS,keys

class Tests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory();self.addCleanup(self.tmp.cleanup);self.home=Path(self.tmp.name);self.out=self.home/'out';self.p=self.home/'project.json';self.raw=self.home/'raw.txt';self.raw.write_text('synthetic')
    def project(self,extra=None):
        self.q=dict(name='integration-fixture',source=dict(origin='synthetic test only'),stages=[dict(id='raw',kind='data',files=[str(self.raw)],assets={str(self.raw):dict(sha256=sha(self.raw),**{'is':'text fixture'})}),
          dict(id='first',needs=['raw'],run=['{py}','-c','import sys, pathlib; p=pathlib.Path(sys.argv[1]); p.write_text(pathlib.Path(sys.argv[2]).read_text()); p.with_name("sidecar.txt").write_text("sealed")','{stage}/first.txt',str(self.raw)],makes=[dict(id='first',kind='data',path='first.txt')]),
          dict(id='second',needs=['first'],run=['{py}','-c','import sys, shutil; shutil.copyfile(sys.argv[1],sys.argv[2])','{out}/first.txt','{stage}/second.txt'],makes=[dict(id='second',kind='data',path='second.txt')])])
        if extra:extra(self.q)
        self.p.write_text(json.dumps(self.q));return self.q
    def run_project(self):
        proc=subprocess.run([sys.executable,str(R/'studio/run.py'),str(self.p),'--out',str(self.out)],capture_output=True,text=True,env=dict(os.environ,PYTHONDONTWRITEBYTECODE='1'));report=self.out/'gate-report.json'
        self.assertTrue(report.is_file(),proc.stdout[-2000:]+proc.stderr[-2000:]);return proc.returncode,json.loads(report.read_text())
    def test_receipts_actual_runner_current_and_sealed_sidecar(self):
        self.project();c,r=self.run_project();self.assertEqual(c,3,r);self.assertEqual([s['state'] for s in r['stages']],['REGISTERED','RAN','RAN']);m=Manifest(self.out/'manifest.json')
        for i in ('first','second'):
            self.assertIn('receipt ',m.d['artifacts'][i]['note']);self.assertFalse(m.file(i).stat().st_mode&0o222);self.assertTrue((m.file(i).parent/'.receipt.json').is_file())
        side=m.file('first').parent/'sidecar.txt';self.assertFalse(side.stat().st_mode&0o222);_,b=self.run_project();self.assertEqual([s['state'] for s in b['stages']],['REGISTERED','CURRENT','CURRENT'])
        side.chmod(0o644);side.write_text('changed');_,b=self.run_project();self.assertEqual(b['stages'][1]['state'],'RAN',b['stages'])
    def test_declared_panel_kind_is_preserved_in_actual_runner(self):
        self.project(lambda q:q['stages'][0].update(kind='panel'));_,r=self.run_project();m=Manifest(self.out/'manifest.json');self.assertEqual(m.d['artifacts']['src:raw.txt']['kind'],'panel');self.assertFalse(any(x['code']=='LINEAGE FAIL' for x in r['release']['problems']),r)
        self.project();c,r=self.run_project();self.assertEqual(c,1,r);self.assertEqual(r['stages'][0]['state'],'FAILED');self.assertIn('not as data',str(r['stages'][0]['why']))
    def test_output_symlink_rejected_without_touching_input(self):
        def edit(q):q['stages'][1]['run']=['{py}','-c','import os,sys; os.symlink(sys.argv[1],sys.argv[2])',str(self.raw),'{stage}/first.txt']
        self.project(edit);mode=stat.S_IMODE(self.raw.stat().st_mode);c,r=self.run_project();self.assertEqual(c,1,r);self.assertEqual(r['stages'][1]['state'],'FAILED');self.assertEqual(stat.S_IMODE(self.raw.stat().st_mode),mode);self.assertFalse((self.out/'first.txt').exists())
    def test_transitive_mutation_during_worker_blocks_publication(self):
        def edit(q):q['stages'][2]['run']=['{py}','-c',f'import pathlib,sys,shutil; shutil.copyfile(sys.argv[1],sys.argv[2]); pathlib.Path({str(self.raw)!r}).write_text("mutated")','{out}/first.txt','{stage}/second.txt']
        self.project(edit);c,r=self.run_project();self.assertEqual(c,1,r);self.assertEqual(r['stages'][2]['state'],'FAILED');self.assertIn('changed while',str(r['stages'][2]['why']));self.assertFalse((self.out/'second.txt').exists())
    def design(self):
        p=self.home/'sheet.json';p.write_text(json.dumps(dict(format='model-sheet-1',id='sheet',version=1,character='ada',fixture=False,skeleton='humanoid',unit='m',rest={k:.3 for k in RC.HUMANOID})));return p
    def test_exact_machine_witness_rejects_changed_extra_field(self):
        p=self.design();m=Manifest(self.home/'manifest.json',project='witness');m.register('design:sheet','design',p.name);i='design:sheet';a=m.d['artifacts'][i];rv=PL.POLICY['gates']['design']['sheetdata'];ctx=GS.Ctx(R,{},p,m=m,id=i)
        self.assertEqual(GS.run_gates(m,i,PL.POLICY,ctx)['sheetdata'],'PASS');rows=GS.witness_rows(m,i,a['version'],a['fp'],'sheetdata',rv);self.assertTrue(rows)
        # Alter a field excluded by the old partial evidence comparison, while aggregate verdict remains PASS.
        m.d['verdicts'][-1]['evidence'][0]['rate']=999;m.save();self.assertIsNone(GS.witness_rows(m,i,a['version'],a['fp'],'sheetdata',rv));self.assertIsNone(GS.witness(m)(i,a['version'],a['fp'],'sheetdata',rv))
        GS.run_gates(m,i,PL.POLICY,ctx);self.assertEqual(rows,GS.witness_rows(m,i,a['version'],a['fp'],'sheetdata',rv));GS.reset_witness(m);self.assertIsNone(GS.witness_rows(m,i,a['version'],a['fp'],'sheetdata',rv))
    def test_draws_identity_tamper_invalidates_fingerprint(self):
        p=self.home/'cel.json';p.write_text('{}');m=Manifest(self.home/'manifest.json');m.register('cel','cel',p.name,draws=dict(actor='ada',side='L',part='hand'));m.d['artifacts']['cel']['draws']['side']='R';m.save();self.assertIn('RECORD CHANGED',{x['code'] for x in m.own('cel',PL.POLICY)})
    def test_stale_and_unrouted_evidence_not_laundered(self):
        a=dict(artifact='x',version=2,fingerprint='a'*64,sha256='b'*64);f=dict(rule='X',verdict='PASS',observed='looks good',entity='ada',units=[1],unit='frame',rate=24,evidence=dict(kind='measured',checker='gates/rigcontract.py',artifact='x',version=1,fingerprint='a'*64,sha256='c'*64))
        e=F.shaped([f],a,'gates/rigcontract.py','r')[0];self.assertEqual(e['verdict'],'FAIL');self.assertEqual(e['evidence']['kind'],'proxy');self.assertIn('different bytes',e['observed'])
        f['evidence'].update(version=2,sha256=a['sha256'],checker='studio/observer.py');e=F.shaped([f],a,'gates/rigcontract.py','r')[0];self.assertEqual(e['verdict'],'FAIL');self.assertIn('checker not in',e['observed'])
    def test_given_unsigned_is_explicit_report_blocker(self):
        p=self.design();q=dict(name='given-fixture',source=dict(origin='synthetic only'),stages=[dict(id='given',kind='design',files=[str(p)],assets={str(p):dict(sha256=sha(p),**{'is':'model sheet fixture'})})]);self.p.write_text(json.dumps(q));self.run_project();m=Manifest(self.out/'manifest.json');m.record('design:sheet','design','PASS',[PL.rec('D','PASS','unsigned typed claim')],rule_version='owner-design-1');c,r=self.run_project();codes={p['code'] for p in r['release']['problems']};self.assertTrue(r['release']['blocked']);self.assertIn('UNSIGNED',codes);self.assertIn('NOT AUTHORISED',codes)
    def test_generic_review_cannot_supply_missing_typed_evidence(self):
        trust,people=keys.make(self.home/'outside-keys',{'reviewer':'reviewer'});base=self.home/'review-project';base.mkdir();p=base/'item.json';p.write_text('{}');m=Manifest(base/'manifest.json',project='review-fixture',trust=trust);m.register('x','data',p.name)
        def line(kind,units,missing,rate=24):return dict(rule='CHECK',verdict='NEEDS REVIEW',observed='human judgment requested',entity='ada',unit='frame',units=units,missing_units=missing,rate=rate,key='typed:'+str(rate),evidence={'kind':kind})
        for f in (line('declared',[4],[]),line('proxy',[],[4]),line('measured',[4],[5])):
            m.record('x','g','NEEDS REVIEW',[f],rule_version='r');at=m.findings('x','g')[0]
            with self.assertRaisesRegex(ValueError,'lacks required'):m.resolve('x','g',at['finding'],people['reviewer'],'looked at it','fixture',rule_version='r')
            self.assertEqual(len(m.findings('x','g')),1)
        m.record('x','g','NEEDS REVIEW',[line('proxy',[4],[],24),line('proxy',[4],[],48)],rule_version='r');a,b=m.findings('x','g');self.assertNotEqual(a['finding'],b['finding']);m.resolve('x','g',a['finding'],people['reviewer'],'checked the actual uncertainty','fixture',rule_version='r');self.assertEqual([e['rate'] for e in m.findings('x','g')],[48])
    def test_exact_adapter_hash_not_arbitrary_relabel(self):
        a=dict(artifact='motion',version=1,fingerprint='a'*64,sha256='b'*64)
        f=dict(rule='TMP-01',verdict='PASS',observed='clock clean',entity='film',unit='sample',units=[[0,10]],evidence=dict(kind='measured',checker='gates/temporal.py',artifact='in memory',sha256='c'*64))
        self.assertEqual(F.shaped([f],a,'gates/temporal.py','tmp')[0]['verdict'],'FAIL')
        good=F.shaped([f],a,'gates/temporal.py','tmp',verified_transforms={'in memory':'c'*64})[0];self.assertEqual(good['verdict'],'PASS');self.assertEqual(good['evidence']['sha256'],a['sha256']);self.assertEqual(good['evidence']['looked_at']['sha256'],'c'*64)
        self.assertEqual(F.shaped([f],a,'gates/temporal.py','tmp',verified_transforms={'in memory':'d'*64})[0]['verdict'],'FAIL')
    def test_producer_observer_cannot_supply_trusted_scope(self):
        rec={'observed':{'source':'observer','receipt':{'format':'observation-2','observer':'not-enrolled','units':['ada.hand']}},'image':{'path':'missing.png'}};before=copy.deepcopy(rec);m=Manifest(self.home/'manifest.json');self.assertEqual(OBS.confirm(m,[rec],self.home),[]);raw,ok=OBS.settle(m,rec,self.home);self.assertFalse(ok);self.assertEqual(raw,before)

if __name__=='__main__':unittest.main(verbosity=2)
