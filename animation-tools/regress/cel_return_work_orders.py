"""Declaration-only controls, no provider, media or live authority."""
import copy,sys,unittest,tempfile,runpy
from pathlib import Path
R=Path(__file__).resolve().parents[1];sys.path[:0]=[str(R),str(R/'studio'),str(R/'regress')]
from studio import cel_return_work_orders as A,department_graph as DG
from finish import production_cels as P,production_cel_delivery as D,cel_independent_observer as O
from manifest import Manifest
data=runpy.run_path(str(R/'regress'/'production_cels.py'))['data']

def fixture():
    _,_,_,o,x,d,t,h=data()
    pins={k:dict(d[k] if k!='job_set' else x['job_set'],kind=D.EVIDENCE[k]) for k in A.ROLE}
    sw=dict(format='provider-art-settlement-witness-1',project=x['project'],identity={'project':x['project']},authorization_sha256=x['authorization_sha256'],attempt_id=d['attempt_id'],reservation_event_sha256=d['reservation_event_sha256'],terminal_event_sha256=d['terminal_event_sha256'],terminal_attestation=pins['terminal_attestation'],charge_evidence=pins['charge_evidence'],terminal_evidence=pins['terminal_evidence'])
    return o,x,t,h,sw,pins,{k:'stage-'+k.replace('_','-') for k in pins}
class Tests(unittest.TestCase):
    def test_declares_exact_complete_attempt_without_approval(self):
        v=fixture();cap=dict(id='observer',kind=O.CAP,version=1,fp='1'*64,sha256='2'*64)
        z=A.propose(*v,observer=(cap,'independent-observer'))
        self.assertEqual([q['mode'] for q in z['requests']],[D.RAW,D.DELIVERY,O.OBS,D.PAINT])
        self.assertEqual(len(z['requests'][0]['inputs']),6)
        self.assertEqual(len(z['requests'][1]['inputs']),7);self.assertEqual(len(z['requests'][2]['inputs']),4);self.assertEqual(len(z['requests'][3]['inputs']),3)
        self.assertEqual(z,A.propose(*v,observer=(cap,'independent-observer')))
        self.assertFalse(z['media_authorized']);self.assertFalse(z['execution_authorized']);self.assertFalse(z['art_approved'])
        self.assertEqual(z['authority'],'STRUCTURAL_UNEXECUTED_DECLARATIONS_ONLY')
        import run
        for q in z['requests']:
            w,dep,makes=DG.declaration(q['mode'],q['id'],q['params'])
            self.assertEqual(run.coordinator_mode(dict(run=['{py}',w,q['mode']],inputs=q['inputs'],makes=makes)),q['mode'])
        for cp in (v[6]['job_set'],v[6]['authorization']):
            with self.assertRaisesRegex(ValueError,'separate producer'):A.propose(*v,observer=(cap,cp))
        a=A.propose(*v);self.assertTrue(a['observer_followup_required']);self.assertEqual(len(a['requests']),2)
    def test_substitution_and_roster_attacks(self):
        for idx,fn in [(2,lambda t:t['files'].clear()),(2,lambda t:t['files'][0].update(bytes=0)),(2,lambda t:t['files'][0].update(canvas=[1,1])),(3,lambda h:h.update(charged_micro=101)),(4,lambda sw:sw.update(terminal_event_sha256=sw['reservation_event_sha256'])),(5,lambda p:p['terminal_attestation'].update(sha256='0'*64)),(5,lambda p:p['job_set'].update(id='other'))]:
            v=list(fixture());fn(v[idx])
            with self.subTest(which=idx),self.assertRaises(ValueError):A.propose(*v)
    def test_no_live_trust_no_proposals(self):
        from studio import production_contract as C
        with tempfile.TemporaryDirectory() as t:
            h=Path(t).resolve()/'project';h.mkdir();m=Manifest(h/'manifest.json','original-test',trust=h.parent/'fixture-trust')
            p=dict(name=m.project,fps=[24,48,60],render_mode='bloodshot',stages=[])
            s=dict(format=C.FORMAT,project=m.project,project_sha256=C.sha(C.canon(p)),source_mode='typed-text',source_sha256='a'*64,audio_mode='wordless',cast=['person'],rates=[24,48,60],bindings={},auxiliary=[],render_mode='bloodshot')
            b=C.canon(s)
            with self.assertRaises(ValueError):A.prepare(C.canon(p),b,C.sha(b),m,h,'settlement','1'*64)
if __name__=='__main__':unittest.main()
