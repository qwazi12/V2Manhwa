"""Two unrelated original source/AIR numerical controls. No audio."""
import copy,sys,unittest
from pathlib import Path
sys.path[:0]=[str(Path(__file__).resolve().parents[1]),str(Path(__file__).resolve().parent)]
from source_ambient_response import setup
from world import source_ambient_response as R,motion3_air as A
from finish import sound_loose_material as S

def fresh(kind):
    args,r=setup(kind)
    amb=R.derive(*args,r,A.digest(r))
    return (*args,r,A.digest(r),amb)

class Tests(unittest.TestCase):
    def test_two_original_sources(self):
        for kind,n in [('dust',1),('leaf',2)]:
            args=fresh(kind);out=S.derive(*args)
            group=out['groups'][0]
            self.assertEqual(len(group['parcels']),n)
            for p in group['parcels']:
                self.assertEqual(p['status'],'HOLD_MODEL_ARRIVAL_NOT_ACOUSTIC')
                self.assertEqual(len(p['arrival_brackets']),1)
                b=p['arrival_brackets'][0];self.assertEqual(b['samples'][1]-b['samples'][0],400)
                self.assertGreater(b['native_ticks'][1],p['departure_i'])
            self.assertEqual(group['cues'],[])
            self.assertEqual(out['unattributed'],[])
            self.assertEqual(S.check(*args,receipt=out)['verdict'],'NEEDS REVIEW')
            print(kind,[(p['departure_i'],p['arrival_brackets'][0]['native_ticks']) for p in group['parcels']])
    def test_faults(self):
        args=fresh('leaf');out=S.derive(*args)
        for k,mutate in [(5,lambda x:x['tracks'][0]['samples'][500].update(state='airborne')),
                         (4,lambda x:x['entities'][0].update(material_source='foreign')),
                         (11,lambda x:x['rows'][0].update(numeric='UNBOUND_OR_UNSUPPORTED'))]:
            bad=list(copy.deepcopy(args));mutate(bad[k])
            self.assertEqual(S.check(*bad,receipt=out)['verdict'],'FAIL')
        forged=copy.deepcopy(out);forged['groups'][0]['acoustic_onset']=0
        self.assertEqual(S.check(*args,receipt=forged)['verdict'],'FAIL')
    def test_frozen_not_sound(self):
        args,r=setup(frozen=True);amb=R.derive(*args,r,A.digest(r));q=S.derive(*args,r,A.digest(r),amb)
        self.assertEqual(q['groups'][0]['status'],'HOLD_NO_BOUND_MODEL_RESPONSE')
        self.assertEqual(q['groups'][0]['cues'],[])
        self.assertEqual(S.check(*args,r,A.digest(r),amb,receipt=q)['verdict'],'FAIL')

if __name__=='__main__':unittest.main()
