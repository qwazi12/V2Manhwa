"""Exact guard-role boundary metadata only, no actual pose verdict or pixels."""
import json,sys,tempfile,unittest
from pathlib import Path
R=Path(__file__).resolve().parents[1];sys.path[:0]=[str(R/'studio'),str(R)]
import run as RUN,policy as PL,bodies as B
from manifest import Manifest

class Controls(unittest.TestCase):
    def make(self):
        t=tempfile.TemporaryDirectory();self.addCleanup(t.cleanup);p=Path(t.name).resolve();m=Manifest(p/'manifest.json',project='guard-test')
        def put(i,kind,d,parents=(),guards=(),draft=False):
            q=p/(i+'.json');q.write_text(json.dumps(d));m.register(i,kind,q.name,parents=parents,guard_parents=guards,draft=draft);return q
        put('rig','skeleton',{'actor':'a'});put('alias','skeleton',{'actor':'a'});self.assertEqual(m.d['artifacts']['rig']['sha256'],m.d['artifacts']['alias']['sha256'])
        def art(i,rig='rig',parent=True,draft=False,fmt='articulation-2'):
            d={'format':fmt,'skeleton':{k:m.d['artifacts'][rig][k] for k in ('id','kind','version','fp','sha256')}}
            q=put(i,'articulation',d,[rig] if parent else [],[] if parent else [rig],draft=draft)
            # This disposable unit fixture tests ONLY the boundary shape, by
            # simulating a gate witness callback. Real production witnesses
            # still require the actual independently assessed 45 pose suite.
            m.record(i,'articulation','PASS',[{'rule':'fixture-only','verdict':'PASS','observed':'simulated boundary callback only'}],PL.POLICY['gates']['articulation']['articulation']);return q
        return m,art
    def test_current_exact_guard_shape_with_simulated_witness(self):
        m,art=self.make();art('a');f=lambda i,g:'PASS' if i=='a' else None
        for worker,kinds in B.GUARDED_RIG_OUTPUTS.items():
            self.assertFalse(B.not_ready(m,['rig'],list(kinds),f,guards=['a'],guarded_worker=worker))
        self.assertTrue(B.not_ready(m,['rig'],['motion'],f,guards=['a'],guarded_worker='camera'))
        self.assertTrue(B.not_ready(m,['rig'],['camera','report'],f,guards=['a']))
        self.assertTrue(B.not_ready(m,['rig'],['camera','report'],lambda *_:None,guards=['a'],guarded_worker='camera'))
        self.assertFalse(B.not_ready(m,['rig','a'],['motion'],f)) # unchanged direct contract
    def test_foreign_alias_stale_draft_wrong_data_guard_only(self):
        m,art=self.make();f=lambda *_:'PASS'
        for name,kwargs in [('alias-art',{'rig':'alias'}),('guard-art',{'parent':False}),('draft-art',{'draft':True}),('legacy-art',{'fmt':'articulation-1'})]:
            art(name,**kwargs);self.assertTrue(B.not_ready(m,['rig'],['camera','report'],f,guards=[name],guarded_worker='camera'),name)
        a=art('a');art('dup');self.assertTrue(B.not_ready(m,['rig'],['camera','report'],f,guards=['a','dup'],guarded_worker='camera'))
        a.write_text('{}');self.assertTrue(B.not_ready(m,['rig'],['camera','report'],f,guards=['a'],guarded_worker='camera'))
        art('b');m.file('rig').write_text('{"actor":"changed"}');self.assertTrue(B.not_ready(m,['rig'],['camera','report'],f,guards=['b'],guarded_worker='camera'))
    def test_exact_selected_inputs_isolation_production_shape(self):
        st={'id':'camera','needs':['rig','art'],'inputs':['r'],'guard_inputs':['a'],'run':['{py}','motion/worker.py','--inputs','{inputs}','--mode','camera','--output','{stage}/camera'],'makes':[{'kind':'camera','path':'camera/camera.json'},{'kind':'report','path':'camera/receipt.json'}]}
        made={'rig':['r'],'art':['a']};self.assertEqual(RUN.articulation_guard_worker(st),'camera');self.assertEqual(RUN.selected_inputs(st,made),['r'])
        for o in ({'run':['{py}','motion/worker.py','--inputs','{inputs}','--mode','motion']},{'run':['{py}','other.py','--mode','camera','--inputs','{inputs}']},{'cwd':'sub'},{'makes':[{'kind':'motion'},{'kind':'report'}]},{'guard_inputs':[]},{'run':['{py}','motion/worker.py','--inputs','foreign.json','--mode','camera','--output','{stage}/camera']}):
            with self.assertRaises(ValueError):RUN.selected_inputs(dict(st,**o),made)
if __name__=='__main__':unittest.main(verbosity=2)
