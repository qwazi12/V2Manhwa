"""Disposable independent original-source keys only, no design/art/media."""
import copy,os,sys,tempfile,unittest
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT/'regress'),str(ROOT/'studio'),str(ROOT)]
from regress.typed_story_scene_assembly import pair,A,B
from series import scene_asset_source as S,original_source_record as OS
from plan import planner as PP,readings as RD
from studio import project_factory as PF,source_normalization as SN,reader_attestation as RA,studio_app
from motion import worker as W
from manifest import Manifest
import gateset as GS,policy as PL
import keys

class Tests(unittest.TestCase):
    def test_two_current_independent_source_authorities(self):
        for n,text in enumerate((A,B)):
            with tempfile.TemporaryDirectory() as tmp:
                h=Path(tmp).resolve();d=h/'project';d.mkdir();out=d/'out';out.mkdir();trust,people=keys.make(h/'keys',{'owner':'owner','reader-a':'reader','reader-b':'reader','reviewer':'reviewer'})
                m=Manifest(out/'manifest.json',project='scene-source-authority-'+str(n),trust=trust)
                src,R,C,files,reg=pair(text);P=PP.make(src,reading=R,delivery_rates=(24,48,60));review=RD.review(P,people['reviewer'],'disposable independently reviewed original story source')
                def ref(name,b):
                    f=d/name;b=b if type(b) is bytes else W.canon(b);f.write_bytes(b);m.register('src:'+name,'data',str(f),draft=False);return dict(path=str(f),sha256=W.sha(b))
                spec=dict(format=PF.FORMAT,name=m.project,source=dict(format='typed-text',ref=ref('source.txt',text.encode())),fps=[24,48,60],derive_plan=True,reader_pair=dict(first=ref('first.json',files[0]),second=ref('second.json',files[1]),register=ref('register.json',reg)),reading_review=ref('review.json',review),typed_scene_source_authority=True)
                att=RA.create(m,'src:source.txt','src:register.json',['src:first.json','src:second.json'],'src:review.json',[people['reader-a'],people['reader-b']],people['reviewer']);spec['reader_attestations']=ref('attest.json',att)
                raw=W.canon(spec);report=PF.create(raw,W.sha(raw),d);project=report['project'];stages={s['id']:s for s in project['stages']}
                self.assertEqual(project['source']['origin'],OS.ORIGIN);self.assertEqual(report['capability']['source_design_work_stage'],S.WORK)
                self.assertTrue(report['production_blocking']);self.assertNotIn('plan',stages)
                self.assertFalse(stages[S.SOURCE]['diagnostic']);self.assertFalse(stages[S.WORK]['diagnostic'])
                path=d/'project.json';path.write_bytes(W.canon(project));PF.RUN.load(path,out);studio_app.verify_data_graph(project)
                # Original typed source grant covers the exact current roots.
                m.source(OS.ORIGIN,True,people['owner']);original=copy.deepcopy(m.d['source'])
                records={}
                for sid,mode in [('source-normalization','normalize-source'),('reading-normalization','normalize-reading'),(S.SOURCE,S.SOURCE),(S.WORK,S.WORK)]:
                    st=stages[sid];o=st['makes'][0];folder=out/'.staging'/('fixture-'+str(os.getpid()))/(sid+'-1');folder.mkdir(parents=True)
                    if sid in ('source-normalization','reading-normalization'):SN.stage(m,ROOT,project,st['inputs'],[],folder,o,mode=mode,diagnostic=False)
                    else:
                        got=PF.RUN.coordinator_call(mode,m,project,st['inputs'],[],folder,declared=o);self.assertFalse(got['production_release'])
                    b=(folder/o['path']).read_bytes();f=out/o['path'];f.parent.mkdir(parents=True,exist_ok=True);f.write_bytes(b);m.register(o['id'],o['kind'],str(f.relative_to(out)),parents=st['inputs'],draft=False);c=GS.Ctx(ROOT,project,f,m=m,id=o['id'])
                    result=GS.run_gates(m,o['id'],PL.POLICY,c);self.assertTrue(result and all(v=='PASS' for v in result.values()),result)
                    records[sid]=(o,b,f)
                self.assertEqual(m.d['source'],original)
                z=W.exact_json(records[S.SOURCE][1],'source authority');j=W.exact_json(records[S.WORK][1],'design work')
                self.assertEqual(z['source_scope']['entities'][0]['authority'],'EXACT_TYPED_SOURCE_IDENTITY_ONLY')
                self.assertEqual({x['subject']['source_entity'] for x in j['jobs']},{e['id'] for e in R['entities']})
                self.assertEqual(len(j['jobs']),len(R['entities']))
                for q in j['jobs']:
                    self.assertFalse(q['provider_authorized']);self.assertFalse(q['design_approved']);self.assertFalse(q['production_ready'])
                    self.assertIn('INDEPENDENT_SOURCE_DESIGN_AND_METRIC_CALIBRATION_REQUIRED',q['holds'])
                self.assertFalse(j['art_approved']);self.assertFalse(j['metric_calibrated']);self.assertFalse(j['production_release'])
                # Tamper work roster, current exact source authority prevents
                # resealed new entity/asset claims and stale source scope.
                o,b,f=records[S.WORK];bad=copy.deepcopy(j);bad['jobs'][0]['subject']['canonical_entity']='foreign-canonical';f.write_bytes(W.canon(bad)+b'\n');m.register(o['id'],o['kind'],str(f.relative_to(out)),parents=stages[S.WORK]['inputs'],draft=False)
                self.assertEqual(S.gate(GS.Ctx(ROOT,project,f,m=m,id=o['id']))[0]['verdict'],'FAIL')
                # Same output/source bytes but source authority draft or
                # wrong source owner scope cannot become approved.
                o,b,f=records[S.SOURCE];m.register(o['id'],o['kind'],str(f.relative_to(out)),parents=stages[S.SOURCE]['inputs'],draft=True)
                self.assertEqual(S.gate(GS.Ctx(ROOT,project,f,m=m,id=o['id']))[0]['verdict'],'FAIL')
                m.register(o['id'],o['kind'],str(f.relative_to(out)),parents=stages[S.SOURCE]['inputs'],draft=False)
                m.source('ordinary source approval not original-text rights',True,people['owner'])
                self.assertEqual(S.gate(GS.Ctx(ROOT,project,f,m=m,id=o['id']))[0]['verdict'],'FAIL')
if __name__=='__main__':unittest.main(verbosity=2)
