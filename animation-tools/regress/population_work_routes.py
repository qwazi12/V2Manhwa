"""Ordinary registered source population work, disposable source grants only.
No real signing keys, image/visual observer, provider or media execution.
Chapter fixture existing synthetic header/source metadata only.
"""
import copy,json,sys,tempfile,unittest
from pathlib import Path
from unittest.mock import patch
ROOT=Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT/'regress'),str(ROOT/'studio'),str(ROOT)]
from studio import run as RUN,project_factory as PF,population_work_record as PW,source_normalization as SN,reader_commit_reveal as RC,reader_work_orders as RO
from plan import readings as RD,source_population_work as Q
from motion import worker as W
from manifest import Manifest
import manifest as MF,gateset as GS,keys
from series import source_integrity as SI,intake
import chapter_source_integrity as FX

def chapter_fixture():
    class CrowdChapter(FX.Tests):
        def make_manifest(self,series,n,who):
            m=super().make_manifest(series,n,who);d=self.d/(series+'-'+str(n));p=d/'records/001_001.json';r=json.loads(p.read_bytes());r['summary']='Some workers wait. '+r['summary'];p.write_bytes(W.canon(r));return intake.manifest(d,records=d/'records')
    return CrowdChapter

class Tests(unittest.TestCase):
    def ordinary(self,P,home,trust,owner):
        path=home/'population-project.json';path.write_bytes(W.canon(P));out=home/'population-out'
        with patch.object(MF.SG,'TRUST',Path(trust)):
            rep,_=RUN.run(path,out,quiet=True);m=Manifest(out/'manifest.json',project=P['name'],trust=trust);self.assertNotIn(PW.KIND,m.d['artifacts']);m.source(P['source']['origin'],True,by=owner);rep,_=RUN.run(path,out,quiet=True)
        m=Manifest(out/'manifest.json',project=P['name'],trust=trust);row=next(x for x in rep['stages'] if x['stage']==PW.KIND);log=out/'logs'/f'{PW.KIND}.log';self.assertIn(row['state'],('RAN','CURRENT'),(row,log.read_text()[-3000:] if log.is_file() else 'no log'));self.assertTrue(rep['release']['blocked']);self.assertTrue(m.d['artifacts'][PW.KIND]['draft']);self.assertEqual(PW.gate(GS.Ctx(ROOT,P,m.file(PW.KIND),m=m,id=PW.KIND))[0]['verdict'],'PASS');return m,rep,P
    def test_actual_original_and_chapter_source_work(self):
        with tempfile.TemporaryDirectory() as tmp:
            home=Path(tmp).resolve();trust,people=keys.make(home/'keys',{'owner':'owner'});p=home/'source.txt';p.write_text('A crowd waits in a museum. A guard waits.');spec=dict(format=PF.FORMAT,name='population-original',source=dict(format='typed-text',ref=dict(path=str(p),sha256=W.sha(p.read_bytes()))),fps=[24]);P=PF.create(PF.canon(spec),W.sha(PF.canon(spec)),home)['project'];P['stages']=P['stages'][:next(i for i,s in enumerate(P['stages']) if s['id']==PW.KIND)+1];m,rep,P=self.ordinary(P,home,trust,people['owner']);d=W.exact_json(m.file(PW.KIND).read_bytes(),'population work');self.assertEqual(d['population']['jobs'][0]['anchor']['quote'],'A crowd');self.assertIsNone(d['population']['jobs'][0]['expected_count']);self.assertFalse(d['source_semantics_approved']);self.assertEqual(PW.current(m,ROOT,P)[0]['state'],'HOLD');self.assertFalse(any(a['kind'] in ('motion','film','plan-2') for a in m.d['artifacts'].values()))
            from studio import obligations as O,policy as PL,registry as REG
            registry=O._REGISTRY[0] if O._REGISTRY else REG.Registry();F=O.findings_from_run(m,PL.POLICY);own=PW.metadata_witnesses(m,ROOT,P,PL.POLICY,registry,F);self.assertEqual(len(own),1,own);self.assertEqual(own[0]['source_status'],'HOLD');self.assertEqual(own[0]['pending_source_mentions'],1);self.assertEqual(own[0]['raw']['rule'],'POPULATION-WORK-01')
            # Neither an altered PASS nor an actual failure/review/no witness
            # or duplicate may be removed by diagnostic metadata handling.
            target=next(x for x in F if x.get('rule')=='POPULATION-WORK-01');
            for mut in ({'verdict':'FAIL'},{'verdict':'NEEDS REVIEW'},{'not_run':'only on record'},{'entity':'fake-work'},{'gate':'different-gate'},{'observed':'invented PASS'}):
                altered=[dict(x,**mut) if x is target else x for x in F];self.assertFalse(PW.metadata_witnesses(m,ROOT,P,PL.POLICY,registry,altered))
            self.assertFalse(PW.metadata_witnesses(m,ROOT,P,PL.POLICY,registry,[*F,target]));self.assertFalse(PW.metadata_witnesses(m,ROOT,{'stages':[]},PL.POLICY,registry,F))
            # Current diagnostic population work is not a visual/story asset
            # and the actual unknown source remains an open work requirement.
            pack=O.pack_from_run(m,P,ROOT);self.assertNotIn(PW.KIND,{r['id'] for r in pack['assets']});self.assertFalse(any(x['code']=='WRONG KIND' and x['about']==PW.KIND for x in pack['found']))
            a=m.d['artifacts'][PW.KIND];parents=[q['id'] for q in a['parents']];guards=[q['id'] for q in a.get('guard_parents',[])];bad=copy.deepcopy(d);bad['population']['jobs'][0]['expected_count']=3
            for label,doc,ps,gs,draft in [('fake-count',bad,parents,guards,True),('non-draft',d,parents,guards,False),('guard-normalized',d,[i for i in parents if i!=SN.SOURCE],[*guards,SN.SOURCE],True)]:
                q=m.root/(label+'.json');q.write_bytes(Q.canon(doc));m.register(label,PW.KIND,q.name,parents=ps,guard_parents=gs,draft=draft);self.assertEqual(PW.gate(GS.Ctx(ROOT,P,q,m=m,id=label))[0]['verdict'],'FAIL')
            # The project output declaration itself cannot be promoted.
            s=next(s for s in P['stages'] if s['id']==PW.KIND);self.assertRaises(ValueError,RUN.coordinator_mode,dict(s,diagnostic=False))
        CrowdChapter=chapter_fixture();CrowdChapter.setUpClass();self.addCleanup(CrowdChapter.tearDownClass);f=CrowdChapter();f.setUp();self.addCleanup(f.doCleanups);integrity=f.setup_case(draft_art=True,no_narration=True,uncertain=True);self.assertEqual(integrity['status'],'SOURCE_REVIEW_REQUIRED');rows=f.rows;refs=[dict(path=v['path'],sha256=v['sha256']) for i,v in rows.items() if i not in ('package','spec')];spec=dict(format=PF.FORMAT,name='population-chapter',source=dict(format='chapter-package',ref=f.package),chapter_source=dict(spec=dict(path=rows['spec']['path'],sha256=rows['spec']['sha256']),original_refs=refs),source_integrity_only=True,fps=[24]);P=PF.create(PF.canon(spec),W.sha(PF.canon(spec)),f.d)['project'];default=copy.deepcopy(spec);default.pop('source_integrity_only');full=PF.create(PF.canon(default),W.sha(PF.canon(default)),f.d)['project'];work=next(z for z in full['stages'] if z['id']==PW.KIND);self.assertEqual(work['needs'],next(z for z in P['stages'] if z['id']==PW.KIND)['needs']);self.assertTrue(any(z.get('id')=='chapter-source' for z in full['stages']));self.assertIn('chapter-source-record',next(z for z in full['stages'] if z['id']=='source-normalization')['inputs']);P['stages']=P['stages'][:next(i for i,s in enumerate(P['stages']) if s['id']==PW.KIND)+1];self.assertFalse(any(o['kind']==SN.SOURCE for s in P['stages'] for o in s.get('makes',[])));m,rep,P=self.ordinary(P,f.d,f.trust,f.people['owner']);d=W.exact_json(m.file(PW.KIND).read_bytes(),'chapter population');self.assertTrue(d['normalized_readback_only']);self.assertTrue(d['unresolved_chapter_source']);self.assertIsNone(d['roles']['normalized']);self.assertEqual(d['roles']['chapter']['kind'],SI.KIND);self.assertTrue(any(j['anchor']['quote']=='Some workers' and j['anchor']['canonical_panel'] is not None for j in d['population']['jobs']));self.assertFalse(d['production_release']);self.assertNotIn(SN.SOURCE,m.d['artifacts']);F=SI.gate(GS.Ctx(ROOT,P,m.file(SI.KIND),m=m,id=SI.KIND));self.assertEqual([x['verdict'] for x in F],['PASS','NEEDS REVIEW']);self.assertEqual(PW.current(m,ROOT,P)[0]['state'],'HOLD')
    def test_current_optional_exact_reader_comparison_retains_source_hold(self):
        from regress.reader_commit_reveal import Tests as F
        from regress.f5_passive_placement import fixture as reader_fixture
        f=F();f.setUp();self.addCleanup(f.doCleanups);f.text='A crowd waits in a museum. A guard waits.';f.data('source',f.text.encode());f.authorize();f.write('normalized',SN.SOURCE,SN.derive_source(SN._rows(f.m,['source']),'source'),['source']);f.d=RO.derive(f.c,f.m,SN._rows(f.m,['source','roster','normalized']),diagnostic=False);f.write('order',RO.KIND,f.d,['source','roster','normalized']);self.assertEqual(RO.gate(f.ctx('order'))[0]['verdict'],'PASS')
        def response(j,copy_records=False,made_at=None):
            name='fixture-a' if j['reader']=='reader-a' else 'fixture-b';d=W.exact_json(reader_fixture(f.text,name),'disposable independent response');d.update(reader=j['reader'],kind=j['kind'],recorded_as='live',made_at=made_at or RC.now());return W.canon(d)
        f.response=response;f.phase1();f.phase2();rev,reg,comp=f.accept();self.assertTrue(comp['reading']['unresolved']);self.assertFalse(rev['semantic_approved']);f.write('revealed',RC.REVEAL_SET,rev,['pair','reveal-a','reveal-b','response-a','response-b']);self.assertEqual(RC.gate(f.ctx('revealed'))[0]['verdict'],'PASS');f.m.keep_events();f.write('comparison',RC.COMPARISON_KIND,comp,['revealed']);self.assertEqual(RC.gate(f.ctx('comparison'))[0]['verdict'],'PASS');f.m.keep_events()
        ids=['source','normalized','comparison'];d=PW.derive(f.c,f.m,SN._rows(f.m,ids));self.assertEqual(d['roles']['comparison']['id'],'comparison');self.assertTrue(d['population']['source_reading_present']);self.assertEqual(d['population']['status'],'HOLD');self.assertFalse(d['source_semantics_approved']);self.assertIsNone(d['population']['jobs'][0]['expected_count']);f.write('population',PW.KIND,Q.canon(d),ids,draft=True);self.assertEqual(PW.gate(f.ctx('population'))[0]['verdict'],'PASS')
        # A changed/resealed comparison not equal to the actual committed
        # pair cannot be used to replace an unresolved source work request.
        bad=copy.deepcopy(comp);bad['reading']['unresolved']=[];f.write('bad-compare',RC.COMPARISON_KIND,bad,['revealed']);self.assertRaises(Exception,PW.derive,f.c,f.m,SN._rows(f.m,['source','normalized','bad-compare']))
        f.data('other-source',b'Some workers wait.');f.authorize();f.write('other-normalized',SN.SOURCE,SN.derive_source(SN._rows(f.m,['other-source']),'other-source'),['other-source']);self.assertRaises(Exception,PW.derive,f.c,f.m,SN._rows(f.m,['other-source','other-normalized','comparison']))
    def test_exact_roles_registry_and_optional_comparison_wiring(self):
        for ks in (['data','story-source'],['data','chapter-source-integrity'],['data','chapter-source-record','story-source'],['data','story-source','reader-reveal-comparison']):self.assertTrue(PW.roles(ks))
        for ks in (['data','reader-reveal-comparison'],['data','chapter-source-record'],['data','story-source','data'],['data','story-source','chapter-source-integrity','chapter-source-record']):
            with self.assertRaises(Exception):PW.roles(ks)
        from studio import registry as R
        rules,bad=R.collect();self.assertTrue(any(r['id']=='POPULATION-WORK-01' and r['checker']==PW.WORKER+':gate' for r in rules));self.assertFalse(any(x.get('entity')==PW.WORKER for x in bad));self.assertEqual(GS.ROUTES[PW.KIND][PW.GATE][0],GS.population_work_gate)
        # Exact ordinary worker selection, not a generic subprocess.
        st=dict(id=PW.KIND,department='intake',needs=['source','norm','compare'],inputs=['raw','normal','comparison'],diagnostic=True,run=['{py}',PW.WORKER,PW.MODE],makes=[PW.declaration(PW.KIND)]);self.assertEqual(RUN.coordinator_mode(st),PW.MODE);self.assertFalse(RUN.media_stage(st))
if __name__=='__main__':unittest.main(verbosity=2)
