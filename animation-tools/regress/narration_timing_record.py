"""No generated WAV/image/video. Pure numerical retiming and actual absent/invalid sources."""
import sys,tempfile,unittest
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT/'regress'),str(ROOT/'studio'),str(ROOT)]
from manifest import Manifest
from narration import timing_record as N
from motion import worker as W
from f5_narration_plan_timing import fixture
from f_world_record_worker import entries
import gateset as GS,policy as PL
class Tests(unittest.TestCase):
    def test_invalid_audio_source(self):
        with tempfile.TemporaryDirectory() as t:
            h=Path(t);m=Manifest(h/'manifest.json','fixture');f=h/'malformed.wav';f.write_text('not PCM; no generated audio')
            m.register('audio',N.AUDIO,f.name)
            self.assertEqual(GS.run_gates(m,'audio',PL.POLICY,GS.Ctx(ROOT,{},f,m=m,id='audio'))['source-audio'],'FAIL')
            self.assertNotIn(N.AUDIO,PL.POLICY['raw'])
    def test_guard_only_or_missing_audio(self):
        with tempfile.TemporaryDirectory() as t:
            h=Path(t);m=Manifest(h/'manifest.json','fixture');P,A=fixture()
            def put(i,k,b,parents=(),guards=(),draft=False):
                f=h/(i+'.json');f.write_bytes(b if type(b) is bytes else W.canon(b));m.register(i,k,f.name,parents=parents,guard_parents=guards,draft=draft)
            put('source','data',P['source']);put('plan','plan-2',P,['source'])
            ids=[]
            for role in N.ROLES:
                i='narration-'+role;ids.append(i);put(i,N.AUDIO if role=='audio' else 'data',{'role':role,'not_audio':True})
            hashes={k:m.d['artifacts'][i]['sha256'] for k,i in zip(N.ROLES,ids)};put('narration','narration',dict(format='narration-set-1',**hashes),ids)
            E=entries(m,['source','plan','narration',*ids])
            with self.assertRaises(Exception):N.derive(E,plan_id='plan',source_id='source',nset_id='narration') # invalid actual bytes never synthesized
            m.register('narration','narration','narration.json',parents=[i for i in ids if i!='narration-audio'],guard_parents=['narration-audio'])
            E=entries(m,['source','plan','narration',*ids])
            with self.assertRaisesRegex(ValueError,'directly selected original audio'):N.derive(E,plan_id='plan',source_id='source',nset_id='narration')
            selected={'original_plan':{'id':'plan'},'source':{'id':'source'},'narration_set':{'id':'narration'},**{k:{'id':i} for k,i in zip(N.ROLES,ids)}}
            put('timing',N.KIND,dict(format=N.KIND+'-record-1',selected=selected,plan=P),['source','plan','narration',*ids],draft=True)
            self.assertEqual(GS.run_gates(m,'timing',PL.POLICY,GS.Ctx(ROOT,{},m.file('timing'),m=m,id='timing'))['timing'],'FAIL')
if __name__=='__main__':unittest.main(verbosity=2)
