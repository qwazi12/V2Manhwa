"""No audio. Actual two native source walks and exact planted lifecycle faults."""
import copy,json,sys,tempfile,unittest
from pathlib import Path
R=Path(__file__).resolve().parents[1];sys.path[:0]=[str(R/'regress'),str(R/'studio'),str(R)]
from f6_motion import fixture,numeric_skeleton,S
from finish import sound_editorial as E,sound_spatial_context as SSC

class Tests(unittest.TestCase):
    def test_two_native_source_reappearance(self):
        with tempfile.TemporaryDirectory() as d:
            for text,name in [('A guard walks along a stone corridor.','tall'),('A clerk walks in a concrete room.','small')]:
                with self.subTest(source=text):
                    P,L,st=fixture(0,text);who=P['characters'][0]['id'];L['people'][who]['skeleton']=name
                    from motion import stage as ST
                    st=ST.from_plan(P,L);path=numeric_skeleton(Path(d),name);M,why=S.solve(st,{name:path});self.assertIsNotNone(M,why)
                    sk={who:json.loads(Path(path).read_bytes())}
                    A=dict(format='audio-intent-1',narration='wordless',effects=True,reason='original diagnostic')
                    def ledger(m):
                        sh=E.SH.derive(P,st,m,A);ms=E.W.sha(E.W.canon(m));sp=E.SP.build(m,sh,None,sk,ms)
                        return E.build_ledger(P['source'],P,None,st,m,sh,A,sp,ms,None,sk)
                    D=ledger(M);q=next(c for c in D['cues'] if c['kind']=='footstep' and c['status']=='CANDIDATE_EXACT_CAUSE')
                    i=q['native_i'];N=M['samples_n']-1
                    self.assertGreater(i,1);self.assertTrue(q['source_spatial_context']['native_contact_lifecycle'][0]['preceding_present'])
                    # Same exact pose samples, source/action/cut and cue ID,
                    # but actor physically absent just before acquisition.
                    bad=copy.deepcopy(M)
                    def life(a,b):return [dict(i=[0,a-1],state='present',reason='fixture'),dict(i=[a,b],state='absent',reason='fixture fault'),dict(i=[b+1,N],state='present',reason='fixture')]
                    bad['presence'][who]=life(i-1,i-1)
                    out=next(c for c in ledger(bad)['cues'] if c['id']==q['id'])
                    self.assertEqual(out['samples'],q['samples']);self.assertEqual(out['cause'],q['cause'])
                    self.assertEqual(out['status'],'HOLD')
                    self.assertTrue(any('reappearance' in r for r in out['reasons']))
                    self.assertFalse(out['source_spatial_context']['native_contact_lifecycle'][0]['preceding_present'])
                    # Later physical exit does NOT erase an already emitted
                    # one-shot decay: only sustained contact spans are held.
                    ct=next(c for c in M['contacts'] if c['id']==q['cause']['id'])
                    self.assertGreater(ct['i']['hold'][1],i+1)
                    bad['presence'][who]=life(i+1,i+1)
                    row,reasons=SSC.contact_presence_context(bad,ct,'footstep');self.assertFalse(reasons)
                    row,reasons=SSC.contact_presence_context(bad,ct,'slide');self.assertTrue(any('persistent contact' in r for r in reasons));self.assertEqual(row[0]['slide_absent_native_ranges'],[[i+1,i+1]])
                    bad['presence'][who]=life(i,i)
                    with self.assertRaisesRegex(ValueError,'contact actor absent'):SSC.contact_presence_context(bad,ct,'footstep')

if __name__=='__main__':unittest.main(verbosity=2)
