"""Exact source receiver metadata; no audio access or generation."""
import copy,json,sys,tempfile,unittest
from pathlib import Path
R=Path(__file__).resolve().parents[1];sys.path[:0]=[str(R/'regress'),str(R/'studio'),str(R)]
from f6_motion import fixture,numeric_skeleton,S
from finish import sound_editorial as E

class Tests(unittest.TestCase):
    def test_two_exact_source_receivers(self):
        with tempfile.TemporaryDirectory() as d:
            for story,name in [('A guard walks along a stone corridor.','tall'),('A clerk walks in a concrete room.','small')]:
                with self.subTest(story=story):
                    P,L,st=fixture(0,story)
                    who=P['characters'][0]['id'];L['people'][who]['skeleton']=name
                    from motion import stage as ST
                    st=ST.from_plan(P,L)
                    path=numeric_skeleton(Path(d),name);M,why=S.solve(st,{name:path});self.assertIsNotNone(M,why)
                    sk={who:json.loads(Path(path).read_bytes())}
                    A=dict(format='audio-intent-1',narration='wordless',effects=True,reason='original diagnostic')
                    def ledger(m):
                        sh=E.SH.derive(P,st,m,A);ms=E.W.sha(E.W.canon(m));sp=E.SP.build(m,sh,None,sk,ms)
                        return E.build_ledger(P['source'],P,None,st,m,sh,A,sp,ms,None,sk)
                    D=ledger(M);steps=[c for c in D['cues'] if c['kind']=='footstep']
                    self.assertTrue(steps);self.assertTrue(any(c['status']=='CANDIDATE_EXACT_CAUSE' for c in steps))
                    self.assertFalse(D['production_eligible'])
                    sf=st['surfaces'][0]
                    for bad in ('material','unknown','foreign-object'):
                        m=copy.deepcopy(M);v=m['surfaces'][0]
                        if bad=='material':v['material']='wood' if sf['material']=='stone' else 'metal'
                        elif bad=='unknown':v['material']=None
                        else:
                            v['object']='foreign'
                            for c in m['contacts']:
                                if c['b'].get('surface')==v['id']:c['b']['object']='foreign'
                        with self.assertRaisesRegex(ValueError,'exact staged surface'):ledger(m)

    def test_generated_prop_face_material(self):
        for mat in ('wood','not stated'):
            st=dict(surfaces=[],things=[dict(id='held-object',material=mat)])
            m=dict(surfaces=[dict(id='held-object_side0',object='held-object',material=mat)],
                   contacts=[dict(id='touch',b=dict(surface='held-object_side0',object='held-object'))])
            cues=[dict(cause=dict(type='contact',id='touch'),material=mat)]
            E.staged_receiver_material(st,m,cues)
            for bad in ('material','foreign','duplicate'):
                n=copy.deepcopy(m);q=copy.deepcopy(cues)
                if bad=='material':n['surfaces'][0]['material']=q[0]['material']='metal'
                elif bad=='foreign':n['surfaces'][0]['object']=n['contacts'][0]['b']['object']='other'
                else:n['surfaces'].append(copy.deepcopy(n['surfaces'][0]))
                with self.assertRaises(ValueError):E.staged_receiver_material(st,n,q)

if __name__=='__main__':unittest.main(verbosity=2)
