"""Exact chapter-bounded research metadata, signed fixture source only."""
import copy,sys,unittest
from pathlib import Path
R=Path(__file__).resolve().parents[1];sys.path[:0]=[str(R/'regress'),str(R/'studio'),str(R)]
from f_chapter_source_record import Tests as Fixture
from f_chapter_project_entry import j
from series import research_record as SR
from finish import production_cels as PC
from gateset import Ctx
class Tests(Fixture):
    def research(self):
        self.build();A=self.m.d['artifacts'];p=self.m.file('package')
        package=p.read_bytes()
        r=SR.data(package,self.dout,PC.pin(A['record']),PC.pin(A['package']))
        ref=j(self.d/'series-research.json',r);self.m.register('research',SR.KIND,'series-research.json',parents=['record','package'],draft=True)
        return r,Ctx(R,{},self.m.file('research'),m=self.m,id='research')
    def test_exact_authorized_research(self):
        r,c=self.research()
        self.assertEqual(r['chapter'],self.dout['chapter']);self.assertFalse(r['production_release']);self.assertEqual(SR.gate(c)[0]['verdict'],'PASS',SR.gate(c))
        self.assertEqual(r['source']['id'],'record');self.assertEqual(r['package']['id'],'package')
    def test_actual_closed_metadata_stage(self):
        self.build()
        from studio import run as RUN
        from manifest import Manifest as LiveManifest
        self.m=LiveManifest(self.m.path,project=self.m.project,trust=self.m.trust)
        selected=['record','package'];made=dict(id='candidate',kind=SR.KIND,path=SR.PATH)
        st=dict(id='research',run=['{py}','series/research_record.py',SR.MODE],diagnostic=True,inputs=selected,guard_inputs=[],makes=[made])
        project=dict(name=self.m.project,stages=[st]);out=self.d/'.staging'/('run-'+str(__import__('os').getpid()))/'research-1';out.mkdir(parents=True)
        self.assertEqual(RUN.coordinator_mode(st),SR.MODE);self.assertNotIn(SR.MODE,RUN.MEDIA_MODES)
        receipt=RUN.coordinator_call(SR.MODE,self.m,project,selected,[],out,declared=made)
        self.assertFalse(receipt['production_release']);self.assertTrue((out/SR.PATH).is_file())
        # Same exact source fixture is not a production approval.
        st['diagnostic']=False
        with self.assertRaises(ValueError):RUN.coordinator_call(SR.MODE,self.m,project,selected,[],out.parent/'wrong',declared=made)
    def test_future_source_or_forged_context_refused(self):
        r,c=self.research()
        a=self.m.d['artifacts']['package'];raw=self.m.file('package').read_bytes()
        bad=copy.deepcopy(self.dout);bad['chapter']+=1
        with self.assertRaises(ValueError):SR.data(raw,bad,PC.pin(self.m.d['artifacts']['record']),PC.pin(a))
        bad=copy.deepcopy(self.dout);bad['context_sha256']='0'*64
        with self.assertRaises(ValueError):SR.data(raw,bad,PC.pin(self.m.d['artifacts']['record']),PC.pin(a))
        self.m.register('research',SR.KIND,'series-research.json',parents=['record'],draft=True)
        self.assertEqual(SR.gate(c)[0]['verdict'],'FAIL')
if __name__=='__main__':unittest.main(verbosity=2)
