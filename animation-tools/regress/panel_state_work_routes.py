"""Actual ordinary local chapter-integrity work orders; only inert header
source metadata and disposable fixture permissions, no media/provider calls."""
import copy,json,sys,unittest
from pathlib import Path
from unittest.mock import patch
ROOT=Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT/'regress'),str(ROOT/'studio'),str(ROOT)]
from studio import run as RUN,project_factory as PF,panel_state_work_record as PS,source_normalization as SN,obligations as O,policy as PL,registry as REG
from series import source_integrity as SI,chapter_source_record as CSR,intake,registry as SR,reader_bridge as RB
from motion import worker as W
from plan.source_population_work import canon
from manifest import Manifest
import manifest as MF,gateset as GS
import chapter_source_integrity as FX
from f_chapter_project_entry import j,T

class Fixture(FX.Tests):
    def make_manifest(self,series,n,who):
        m=super().make_manifest(series,n,who);d=self.d/(series+'-'+str(n));p=d/'records/001_001.json';r=json.loads(p.read_bytes());r['characters'][0][self.field]=self.value;r['unsure_about']=['current figure condition between source panels unclear'];p.write_bytes(W.canon(r));return intake.manifest(d,records=d/'records')

class Tests(unittest.TestCase):
    def test_actual_two_chapter_work(self):
        Fixture.setUpClass();self.addCleanup(Fixture.tearDownClass)
        for series,who,field,value in [('cedar','Mira','costume','gray cloak'),('river','Niko','injury','bandaged hand')]:
            f=Fixture("test_actual_unresolved_source_stays_held");f.setUp();self.addCleanup(f.doCleanups);f.field=field;f.value=value
            source=f.chapter(series,who)['source'];m=RB.parse(Path(source['manifest']['path']).read_bytes(),'manifest');reg=SR.Registry(f.d/'registry',series)
            if field=='costume':
                p=m['panels'][0];ev=[dict(chapter=1,panel=p['id'],kind='crop',sha256=p['crop']['sha256'])];g,_=reg.put(dict(id=series+':cloak',kind='costume',owner=series+':'+who.lower(),state='cloak-1',status='source-confirmed',evidence=ev));self.assertFalse(any(z['verdict']=='FAIL' for z in g));reg.save();source['registry']=j(Path(source['registry']['path']),reg.d);s=json.loads(Path(source['scope']['path']).read_bytes());s['registry_sha256']=reg.d['registry_sha256'];source['scope']=j(Path(source['scope']['path']),s)
            pkg,status,refs=CSR.collect(source,f.d,trust=f.trust,checked_at=T);self.assertEqual(status['status'],'AUTHORIZED_LOCAL_SOURCE');p=j(f.d/'state-package.json',pkg);spec=j(f.d/'state-spec.json',CSR.spec(source))
            opts=dict(format=PF.FORMAT,name=series+'-state',source=dict(format='chapter-package',ref=p),chapter_source=dict(spec=spec,original_refs=refs),source_integrity_only=True,fps=[24])
            full=copy.deepcopy(opts);full.pop('source_integrity_only');G=PF.create(PF.canon(full),W.sha(PF.canon(full)),f.d)['project'];self.assertEqual(next(z for z in G['stages'] if z['id']==PS.KIND)['inputs'],['src:state-package.json',SI.KIND]);self.assertIn('chapter-source-record',next(z for z in G['stages'] if z['id']=='source-normalization')['inputs'])
            P=PF.create(PF.canon(opts),W.sha(PF.canon(opts)),f.d)['project'];P['stages']=P['stages'][:next(i for i,s in enumerate(P['stages']) if s['id']==PS.KIND)+1]
            path=f.d/'state-project.json';path.write_bytes(W.canon(P));out=f.d/'state-out'
            with patch.object(MF.SG,'TRUST',Path(f.trust)):
                r,_=RUN.run(path,out,quiet=True);M=Manifest(out/'manifest.json',project=P['name'],trust=f.trust);self.assertNotIn(PS.KIND,M.d['artifacts']);M.source(P['source']['origin'],True,by=f.people['owner']);r,_=RUN.run(path,out,quiet=True)
            M=Manifest(out/'manifest.json',project=P['name'],trust=f.trust);row=next(x for x in r['stages'] if x['stage']==PS.KIND);log=out/'logs'/f'{PS.KIND}.log';self.assertIn(row['state'],('RAN','CURRENT'),(row,log.read_text()[-3000:] if log.is_file() else 'no log'));self.assertTrue(r['release']['blocked']);self.assertTrue(M.d['artifacts'][PS.KIND]['draft']);ctx=GS.Ctx(ROOT,P,M.file(PS.KIND),m=M,id=PS.KIND);self.assertEqual(PS.gate(ctx)[0]['verdict'],'PASS');d=W.exact_json(M.file(PS.KIND).read_bytes(),'current state work')
            self.assertTrue(d['unresolved_chapter_source']);self.assertFalse(d['source_semantics_approved']);self.assertFalse(d['production_release']);self.assertEqual([x['verdict'] for x in SI.gate(GS.Ctx(ROOT,P,M.file(SI.KIND),m=M,id=SI.KIND))],['PASS','NEEDS REVIEW']);self.assertEqual(PS.current(M,ROOT,P)[0]['state'],'HOLD');self.assertNotIn(SN.SOURCE,M.d['artifacts'])
            first,second=[z for z in d['panel_state']['occurrences'] if z['key']['kind']=='character'];self.assertTrue(any(z['field']==field and z['value']==value for z in first['panel_claims']));self.assertFalse(second['panel_claims']);self.assertIsNone(second['selected_state']);self.assertFalse(second['design_reuse_authorized']);self.assertTrue(any(z['field']==field and z['value']==value and z['origin']=='OTHER_PANEL_ANALYSIS_REFERENCE' for z in second['other_scope_references']));self.assertTrue(any(z['code']=='PANEL_STATE_NOT_ESTABLISHED' and z.get('field')==field for z in second['requirements']));self.assertTrue(any(j['occurrence']==second for j in PS.current(M,ROOT,P)[0]['jobs']))
            F=O.findings_from_run(M,PL.POLICY);registry=O._REGISTRY[0] if O._REGISTRY else REG.Registry();good=PS.metadata_witnesses(M,ROOT,P,PL.POLICY,registry,F);self.assertEqual(len(good),1,good);target=next(x for x in F if x.get('rule')=='PANEL-STATE-WORK-01')
            for mut in ({'verdict':'FAIL'},{'verdict':'NEEDS REVIEW'},{'not_run':'declared only'},{'entity':'foreign'},{'gate':'not-exact'},{'observed':'forged'}):
                self.assertFalse(PS.metadata_witnesses(M,ROOT,P,PL.POLICY,registry,[dict(z,**mut) if z is target else z for z in F]))
            self.assertFalse(PS.metadata_witnesses(M,ROOT,P,PL.POLICY,registry,F+[target]));self.assertFalse(PS.metadata_witnesses(M,ROOT,{'stages':[]},PL.POLICY,registry,F))
            a=M.d['artifacts'][PS.KIND];parents=[z['id'] for z in a['parents']];guards=[z['id'] for z in a.get('guard_parents',[])];bad=copy.deepcopy(d);bad['panel_state']['occurrences'][1]['selected_state']=value
            for label,doc,pa,gs,draft in [('fake-state',bad,parents,guards,True),('nondraft',d,parents,guards,False),('guard-source',d,[i for i in parents if i!=SI.KIND],guards+[SI.KIND],True)]:
                z=out/(label+'.json');z.write_bytes(canon(doc));M.register(label,PS.KIND,z.name,parents=pa,guard_parents=gs,draft=draft);self.assertEqual(PS.gate(GS.Ctx(ROOT,P,z,m=M,id=label))[0]['verdict'],'FAIL')
            st=next(s for s in P['stages'] if s['id']==PS.KIND);self.assertRaises(ValueError,RUN.coordinator_mode,dict(st,diagnostic=False))
    def test_registry_exact_work_scope(self):
        self.assertTrue(PS.roles(['data',SI.KIND]));self.assertTrue(PS.roles(['data',CSR.KIND]))
        for z in (['data'],['data',SI.KIND,CSR.KIND],['data','story-reading']):
            with self.assertRaises(ValueError):PS.roles(z)
        r=REG.Registry();self.assertEqual(r.by_id[r.qualify('PANEL-STATE-WORK-01',PS.GATE)]['checker'],PS.WORKER+':gate')
        self.assertEqual(GS.ROUTES[PS.KIND][PS.GATE][0],GS.panel_state_work_gate)
# Fixture inherits a separate module's TestCase solely for its source setup.
# Its nine inherited baseline methods are exercised in chapter_source_integrity;
# do not run them again against the deliberately modified, uninitialized helper.
def load_tests(loader,tests,pattern):
    return loader.loadTestsFromTestCase(Tests)

if __name__=='__main__':unittest.main(verbosity=2)
