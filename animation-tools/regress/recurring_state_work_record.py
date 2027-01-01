"""Actual independently registered prior source-context work using existing
ordinary consecutive chapter source routes and disposable source grants.
No artwork, audio, image observer or provider."""
import copy,json,sys,unittest
from unittest.mock import patch
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT/'regress'),str(ROOT/'studio'),str(ROOT)]
from studio import recurring_state_work_record as R,source_normalization as SN,project_factory as PF,run as RUN,obligations as O,policy as PL,registry as REG
from manifest import Manifest
import manifest as MF
from series import research_record as SR,chapter_source_record as CSR,source_integrity as SI,intake
from motion import worker as W
import gateset as GS
from gateset import Ctx
from plan.source_population_work import canon
import series_research_continuity as FX
class Tests(unittest.TestCase):
    def test_actual_prior_source_research_state_scope(self):
        for args in [('cedar','Nia','costume','gray coat','blue coat'),('elm','Sol','injury','bandage','healed')]:
            f=FX.Tests();f.setUp();self.addCleanup(f.doCleanups)
            original=FX.MFIX.make_manifest
            def manifest(self,series,n,who):
                m=original(self,series,n,who)
                if series=='elm' and n==2:
                    d=self.d/(series+'-'+str(n));p=d/'records/001_001.json';r=json.loads(p.read_bytes());r['unsure_about']=['current source figure state uncertain'];p.write_bytes(W.canon(r));return intake.manifest(d,records=d/'records')
                return m
            with patch.object(FX.MFIX,'make_manifest',manifest):home,pair=f.pair(*args)
            spec=dict(format=PF.FORMAT,name=args[0],source=dict(format='chapter-package',ref=pair[1]['source']),chapter_source=pair[1]['chapter_source'],prior_chapter=pair[0],fps=[24])
            default=PF.create(PF.canon(spec),W.sha(PF.canon(spec)),home)['project'];self.assertNotIn(R.KIND,{s['id'] for s in default['stages']});self.assertTrue(next(s for s in default['stages'] if s['id']=='prior-series-research')['diagnostic'])
            spec['recurring_state_work_orders']=True;raw=PF.canon(spec);P=PF.create(raw,W.sha(raw),home)['project'];P['stages']=P['stages'][:next(i for i,s in enumerate(P['stages']) if s['id']==R.KIND)+1]
            st=next(s for s in P['stages'] if s['id']==R.KIND);self.assertTrue(st['diagnostic']);self.assertFalse(next(s for s in P['stages'] if s['id']=='prior-series-research')['diagnostic'])
            self.assertRaises(ValueError,RUN.coordinator_mode,dict(st,diagnostic=False))
            path=home/'source-history-project.json';path.write_bytes(W.canon(P));out=home/'history-state-out'
            with patch.object(MF.SG,'TRUST',Path(f.trust)):
                report,_=RUN.run(path,out,quiet=True);m=Manifest(out/'manifest.json',project=P['name'],trust=f.trust);self.assertTrue(m.d['artifacts'],report);self.assertNotIn('prior-series-research',m.d['artifacts']);self.assertNotIn(R.KIND,m.d['artifacts']);self.assertEqual(R.current(m,ROOT,P)[0]['state'],'PENDING_REGISTERED_SOURCE_WORK');m.source(P['source']['origin'],True,by=f.people['owner']);report,_=RUN.run(path,out,quiet=True)
            m=Manifest(out/'manifest.json',project=P['name'],trust=f.trust);state=next(z for z in report['stages'] if z['stage']==R.KIND);log=out/'logs'/f'{R.KIND}.log';self.assertIn(state['state'],('RAN','CURRENT'),(state,log.read_text()[-3000:] if log.is_file() else 'no log'));self.assertTrue(report['release']['blocked']);self.assertTrue(m.d['artifacts'][R.KIND]['draft'])
            curr=SI.KIND if args[0]=='elm' else 'chapter-source-record';prior='prior-series-research';c0=W.exact_json(m.file(curr).read_bytes(),'current original');c0=c0['source_replay'] if curr==SI.KIND else c0;p0=W.exact_json(m.file(prior).read_bytes(),'prior research')
            if curr==SI.KIND:self.assertEqual([z['verdict'] for z in SI.gate(Ctx(ROOT,P,m.file(curr),m=m,id=curr))],['PASS','NEEDS REVIEW'])
            ids=[c0['package']['id'],curr,p0['package']['id'],prior];ctx=Ctx(ROOT,P,m.path,m=m,id=None)
            d=R.derive(ctx,m,SN._rows(m,ids));self.assertTrue(d['previous_source_context_verified']);self.assertFalse(d['previous_visual_or_state_approval_transferred']);self.assertFalse(d['current_source_semantics_approved']);self.assertTrue(all(r['selected_state'] is None for r in d['state']['occurrences']));self.assertIn('EXPLICIT_CURRENT_SOURCE_SUPERSESSION_CANDIDATE',{r['status'] for r in d['state']['occurrences']});self.assertIn('CURRENT_STATE_NOT_ESTABLISHED_NO_HISTORICAL_CARRY',{r['status'] for r in d['state']['occurrences']})
            def put(i,obj,parents,draft=True,guards=()):
                p=m.root/(i+'.json');p.write_bytes(canon(obj));m.register(i,R.KIND,p.name,parents=parents,guard_parents=list(guards),draft=draft);return R.gate(Ctx(ROOT,P,p,m=m,id=i))[0]['verdict']
            self.assertEqual(W.exact_json(m.file(R.KIND).read_bytes(),'actual recurring state work'),d);self.assertEqual(R.current(m,ROOT,P)[0]['state'],'HOLD')
            self.assertEqual(R.gate(Ctx(ROOT,P,m.file(R.KIND),m=m,id=R.KIND))[0]['verdict'],'PASS')
            F=O.findings_from_run(m,PL.POLICY);reg=O._REGISTRY[0] if O._REGISTRY else REG.Registry();good=R.metadata_witnesses(m,ROOT,P,PL.POLICY,reg,F);self.assertEqual(len(good),1,good);target=next(z for z in F if z.get('rule')=='RECURRING-STATE-WORK-01')
            for mutation in ({'verdict':'FAIL'},{'verdict':'NEEDS REVIEW'},{'not_run':'declared only'},{'entity':'foreign'},{'gate':'wrong'},{'observed':'forged'}):
                self.assertFalse(R.metadata_witnesses(m,ROOT,P,PL.POLICY,reg,[dict(z,**mutation) if z is target else z for z in F]))
            self.assertFalse(R.metadata_witnesses(m,ROOT,P,PL.POLICY,reg,F+[target]));self.assertFalse(R.metadata_witnesses(m,ROOT,{'stages':[]},PL.POLICY,reg,F))
            b=copy.deepcopy(d);b['state']['occurrences'][0]['selected_state']=args[-1]
            self.assertEqual(put('forged-state',b,ids),'FAIL');self.assertEqual(put('promoted-state',d,ids,draft=False),'FAIL');self.assertEqual(put('guard-history',d,ids[:-1],guards=[ids[-1]]),'FAIL')
            # Copying valid prior source-context bytes to a draft record with
            # identical input scope cannot grant independent prior approval.
            p=m.root/'prior-draft.json';p.write_bytes(m.file(prior).read_bytes());m.register('prior-draft',SR.KIND,p.name,parents=SN._direct(m,prior),draft=True)
            with self.assertRaises(ValueError):R.derive(ctx,m,SN._rows(m,ids[:-1]+['prior-draft']))
            p=Path(pair[0]['source']['path']);p.write_bytes(p.read_bytes()+b' ');self.assertEqual(R.gate(Ctx(ROOT,P,m.file(R.KIND),m=m,id=R.KIND))[0]['verdict'],'FAIL')
if __name__=='__main__':unittest.main(verbosity=2)
