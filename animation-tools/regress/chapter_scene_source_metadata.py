"""Exact chapter metadata identity projection; not artwork approval."""
import copy,tempfile,sys,unittest
from pathlib import Path
from unittest.mock import patch
ROOT=Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT/'regress'),str(ROOT/'studio'),str(ROOT)]
from studio import chapter_scene_source_metadata as M,run as RUN,obligations as O,policy as POL,lineage
from series import chapter_scene_asset_source as C
from manifest import Manifest
from types import SimpleNamespace as NS
import keys
class Tests(unittest.TestCase):
    def test_exact_projection_only_keeps_actual_art_and_negative_source_rows(self):
        p={k:dict(kind=kind,version=1,fingerprint='a'*64,sha256='b'*64,stale='') for k,kind in [('source-meta',C.SOURCE),('work-meta',C.WORK),('actual-art','character-sheet'),('actual-frame','rendered')]}
        pack=dict(files=p,assets=[dict(id=i) for i in p]);rows=[];verified=[]
        for i,k in [('source-meta',C.SOURCE),('work-meta',C.WORK)]:
            g,r=M.MODES[k];f=dict(entity=i,rule=r,gate=g,verdict='PASS',not_run='',units=[i],evidence=dict(kind='measured',artifact=i));rows.append(f);verified.append(dict(artifact=i,kind=k,record=dict(id=i,kind=k,version=1,fp='a'*64,sha256='b'*64),raw=f,authority='EXACT_CURRENT_CHAPTER_SOURCE_METADATA_IDENTITY_ONLY_NOT_ART_OR_FILM_COVERAGE'))
        # Pure transformation fixture only; actual live witness qualification
        # is exercised in ordinary signed chapter source regression.
        actual=dict(entity='actual-art',rule='DSN-01',gate='design',verdict='FAIL',evidence=dict(kind='measured',artifact='actual-art'));rows.append(actual)
        q,r,a=M.project(pack,rows,verified);self.assertEqual(q['assets'],[dict(id='actual-art'),dict(id='actual-frame')]);self.assertEqual(r,[actual]);self.assertEqual(a,verified);self.assertEqual(len(pack['assets']),4)
        for fault in ('stale','wrong-kind','wrong-version','failed','unknown','not-run','foreign-art','duplicate','missing'):
            pp,rr,v=copy.deepcopy(pack),copy.deepcopy(rows),copy.deepcopy(verified);i='source-meta'
            if fault=='stale':pp['files'][i]['stale']='changed'
            elif fault=='wrong-kind':pp['files'][i]['kind']='asset-pack'
            elif fault=='wrong-version':pp['files'][i]['version']=2
            elif fault=='failed':rr[0]['verdict']='FAIL';v[0]['raw']=rr[0]
            elif fault=='unknown':rr[0]['rule']='unknown';v[0]['raw']=rr[0]
            elif fault=='not-run':rr[0]['not_run']='old';v[0]['raw']=rr[0]
            elif fault=='foreign-art':v[0]['artifact']='actual-art'
            elif fault=='duplicate':rr.append(copy.deepcopy(rr[0]))
            else:rr=rr[1:]
            with self.subTest(fault=fault):
                q,r,a=M.project(pp,rr,v);self.assertIn(dict(id=i),q['assets']);self.assertIn(dict(id='actual-art'),q['assets']);self.assertIn(dict(id='actual-frame'),q['assets']);self.assertIn(actual,r)
    def test_registered_fake_source_work_never_metadata_authority(self):
        with tempfile.TemporaryDirectory() as t:
            h=Path(t).resolve();trust,people=keys.make(h/'keys',{'owner':'owner'});d=h/'project';d.mkdir();m=Manifest(d/'manifest.json',project='chapter-fake-metadata',trust=trust)
            p=d/'source.json';p.write_text('{}');m.register('source','data',p.name,draft=False);m.source('synthetic only',True,people['owner'])
            o=C.declaration(C.SOURCE,'forged');q=d/o['path'];q.parent.mkdir(parents=True);q.write_text('{}');m.register('forged',C.SOURCE,o['path'],parents=['source'],draft=False)
            st=dict(id='forged',run=['{py}',C.WORKER,C.SOURCE],inputs=['source','a','b','c','d'],makes=[o])
            fake=dict(entity='forged',rule='CSAS-01',gate='chapter-scene-source-context',verdict='PASS',not_run='',units=['forged'],evidence=dict(kind='measured',artifact='forged'))
            project=dict(name=m.project,stages=[st])
            # No receipt and wrong direct lineage. Even a syntactically
            # correct producer-looking stage and fabricated PASS cannot
            # acquire metadata identity or invoke source private gate.
            with patch.object(M.MA,'stage_scope',side_effect=AssertionError('forged source read')) as read:
                self.assertEqual(M.witnesses(m,ROOT,project,POL.POLICY,NS(),[fake],O.files_now(m)),[]);read.assert_not_called()
            st['run']=['{py}','unrelated.py','fake']
            self.assertEqual(M.witnesses(m,ROOT,project,POL.POLICY,NS(),[fake],O.files_now(m)),[])
if __name__=='__main__':unittest.main(verbosity=2)
