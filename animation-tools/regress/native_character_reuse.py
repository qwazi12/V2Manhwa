"""Current reuse contract controls; no real historical archive or art."""
import copy,json,sys,tempfile,unittest
from pathlib import Path
R=Path(__file__).resolve().parents[1];sys.path[:0]=[str(R/'studio'),str(R)]
import policy,gateset,run,department_graph,studio_app
from assets import native_character_reuse as N
from studio import native_character_contract as NC,role_output as RO
from manifest import Manifest

class Controls(unittest.TestCase):
    def fixture(self):
        def pin(i):return dict(id=i,kind=i,version=1,fp=N.W.sha(i.encode()),sha256=N.W.sha((i+'bytes').encode()))
        pins={k:pin(k) for k in ('sheet','skeleton','pack')};S=dict(path_scope='registered-project-root',fixture=False,approval={},character='hero')
        K=dict(character='hero',sheet={'sha256':pins['sheet']['sha256']})
        P=dict(actor='hero',active_state='coat',sheet={'sha256':pins['sheet']['sha256']},skeleton={'sha256':pins['skeleton']['sha256']})
        A=dict(authority='LINK_ONLY_EXISTING_CURRENT_APPROVED_C2_C3_ASSETS',actor='hero',canonical_entity='canonical-hero',state='coat',sheet=pins['sheet'],skeleton=pins['skeleton'],asset_pack=pins['pack'])
        T=dict(format='articulation-2',sheet=pins['sheet'],skeleton=pins['skeleton'],poses=[dict(item=k,job=N.W.sha(k.encode()),picture={'sha256':N.W.sha((k+'picture').encode())}) for k in NC.pose_slots()])
        current=dict(status='SOURCE_REPLAY_MATCH',series_id='series',chapter=3);prior=dict(current,chapter=1)
        pack=dict(id='pack',kind='asset-pack',version=1,fingerprint=pins['pack']['fp'],sha256=pins['pack']['sha256'])
        row=dict(scope=dict(kind='character',canonical_entity='canonical-hero'),status='REUSE_APPROVED_EXACT_PACK',reusable_pack=pack,holds=[],dispatch_authorized=False)
        row['job_id']='design:'+N.W.sha(N.W.canon(row));D=dict(source_mode='chapter-package',source_authorized=True,plan_reviewed=True,jobs=[row])
        return S,K,P,A,T,current,prior,pins,D,pack
    def test_exact_pure_choice_and_prior_scope(self):
        S,K,P,A,T,current,prior,pins,D,pack=self.fixture();entity=N.package_contract(S,K,P,A,T,current,prior,pins)
        self.assertEqual(entity,'canonical-hero');self.assertEqual(N.selection(D,pack,entity),D['jobs'][0])
        # No actual historical import/owner/observer or provider is claimed.
    def test_foreign_future_legacy_and_missing_pose_refused(self):
        f=self.fixture()
        for i,k,v in ((0,'path_scope','adjacent'),(4,'format','articulation-1'),(5,'series_id','foreign'),(6,'chapter',4),(3,'state','other')):
            args=copy.deepcopy(f[:8]);args[i][k]=v
            with self.assertRaises(ValueError):N.package_contract(*args)
        args=copy.deepcopy(f[:8]);args[4]['poses'].pop()
        with self.assertRaises(ValueError):N.package_contract(*args)
        D,pack=copy.deepcopy(f[8:]);D['jobs'][0]['status']='NEW_DESIGN_REQUIRED'
        with self.assertRaises(ValueError):N.selection(D,pack,'canonical-hero')
        D,pack=copy.deepcopy(f[8:]);pack['sha256']='a'*64
        with self.assertRaises(ValueError):N.selection(D,pack,'canonical-hero')
    def test_actual_missing_registered_scope_refused(self):
        with tempfile.TemporaryDirectory() as folder:
            p=Path(folder).resolve();m=Manifest(p/'manifest.json',project='reuse');f=p/'reuse.json';f.write_text('{}');m.register('reuse',N.KIND,f.name)
            row=N.gate(gateset.Ctx(p,{},f,m=m,id='reuse'))
            self.assertEqual(row[0]['rule'],'NCR-01');self.assertEqual(row[0]['verdict'],'FAIL')
    def test_exact_metadata_mode_and_no_media(self):
        o=N.declaration('reuse-actor');o['path']=RO.scoped(o['id'],o['path'])
        s=dict(id='reuse',run=['{py}',run.CHAR_REUSE_WORKER,N.MODE],makes=[o],inputs=['current'])
        self.assertEqual(run.coordinator_mode(s),N.MODE);self.assertTrue(studio_app.verify_data_graph({'stages':[s]}))
        self.assertEqual(department_graph.declaration(N.MODE,'s',{'output_id':o['id'],'scoped':True})[2],[o])
        self.assertNotIn(N.MODE,run.MEDIA_MODES);self.assertEqual(policy.POLICY['gates'][N.KIND]['current-reuse'],N.RULES)
        with self.assertRaises(ValueError):run.coordinator_mode(dict(s,diagnostic=True))

if __name__=='__main__':unittest.main(verbosity=2)
