"""Manual supplemental decisions: real disposable signatures, no media.
The pinned producer/observed scope in the signing-unit control is mocked;
production route and actual source geometry are separately tested.
"""
import copy,sys,tempfile,unittest
from pathlib import Path
from unittest.mock import patch
ROOT=Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT/'studio'),str(ROOT),str(ROOT/'regress')]
from studio import performance_reference_review as R
from assets import performance_reference_assets as A
from finish import production_cels as PC,art_dispatch as AD
from motion import worker as W
from manifest import Manifest
from regress import keys
class Tests(unittest.TestCase):
    def test_two_actual_owner_signed_metadata_rosters(self):
        for actor in ('pilot','baker'):
            with tempfile.TemporaryDirectory() as t:
                h=Path(t).resolve();p=h/'p';p.mkdir();trust,who=keys.make(h/'keys',{'owner':'owner','other':'owner','reviewer':'reviewer'})
                m=Manifest(p/'manifest.json','source-'+actor,trust=trust)
                def put(i,k,d,parents=()):
                    f=p/(i+'.json');f.write_bytes(W.canon(d));m.register(i,k,f.name,parents=parents);return m.d['artifacts'][i]
                put('source','data',{'actor':actor})
                m.source('inert source metadata',True,who['owner'])
                app=dict(actor=actor,existing_reference=None);aid=A.digest(app)
                d={'rows':[{'appearance_sha256':aid,'appearance':app}]}
                a=put('request',A.REQUEST,d,['source']);p0=p/'project.json';p0.write_text('{}');raw=p0.read_bytes()
                req=dict(phase='intent',role='owner',artifact=PC.pin(a),detail={'request':d},gate=A.INTENT_GATE,rule_version=A.INTENT_RULE)
                sub=dict(appearance_ids=[aid],canvas=[128,128],note='Approve exact inert fixture role')
                with patch.object(R,'request',return_value=req),patch.object(R,'target',return_value=(p0,raw,{}, {},{}, {},[],[])):
                    for k in ('other','reviewer'):
                        with self.assertRaisesRegex(ValueError,'exact current source owner'):R.submit(m,p0,'test','request','intent',req,sub,R.decision_for(req,sub),who[k])
                    bad=copy.deepcopy(req);bad['artifact']['sha256']='0'*64
                    with self.assertRaisesRegex(ValueError,'stale/foreign'):R.submit(m,p0,'test','request','intent',bad,sub,R.decision_for(bad,sub),who['owner'])
                    dec=R.decision_for(req,sub);dec['approved']=False
                    with self.assertRaisesRegex(ValueError,'stale/foreign'):R.submit(m,p0,'test','request','intent',req,sub,dec,who['owner'])
                    self.assertIsNone(m.verdict('request',A.INTENT_GATE,A.INTENT_RULE))
                    out=R.submit(m,p0,'test','request','intent',req,sub,R.decision_for(req,sub),who['owner'])
                    self.assertFalse(out['provider_invoked']);self.assertFalse(out['art_approved'])
                    v=R.DI.source_owner(m,a,A.INTENT_GATE,A.INTENT_RULE);self.assertEqual(v['evidence'],R.evidence(req,sub))
                    bad=copy.deepcopy(sub);bad['appearance_ids']=['0'*64]
                    with self.assertRaises(ValueError):R.evidence(req,bad)
                    m.source('inert source metadata',False,'owner')
                    with self.assertRaises(ValueError):R.submit(m,p0,'test','request','intent',req,sub,R.decision_for(req,sub),who['owner'])
    def test_raw_packet_and_complete_intake_shapes(self):
        for actor in ('pilot','baker'):
            raw=dict(id='raw-'+actor,kind=A.DD.RAW_KIND,sha256='a'*64,version=1,fp='b'*64)
            appearance=dict(role='expression:smile',source_material={'rgb':[1,2,3]});j=dict(id='j-'+actor,component=dict(appearance=appearance,appearance_sha256=A.digest(appearance),source_roles=['inert-'+actor]))
            packet=dict(job=j['id'],appearance_sha256=j['component']['appearance_sha256'],raw=raw,decoded_pixel_sha256='c'*64,source_roles=j['component']['source_roles'],source_material=appearance['source_material'],identity_observed='Inert synthetic identity metadata only',role_observed='Inert synthetic expression metadata only',palette_observed='Inert synthetic palette metadata only',landmarks={'left_eye':[1,2],'right_eye':[3,2],'mouth_center':[2,4]},mouth_plane=None)
            req={'phase':'raw-review','gate':A.RAW_REVIEW,'detail':dict(job=j,raw=raw,measurement={'decoded_pixel_sha256':'c'*64,'channels':4})}
            self.assertEqual(R.evidence(req,packet)[0]['packet'],packet)
            for k in ('raw','appearance_sha256','source_roles','source_material'):
                q=copy.deepcopy(packet);q[k]='foreign'
                with self.assertRaises(ValueError):R.evidence(req,q)
            intake=[dict(rule=A.GO.GATE if hasattr(A,'GO') else 'design-measurement-intake',verdict='PASS',scope={'inert':'complete'})]
            self.assertEqual(R.evidence(dict(phase='intake',detail=dict(intake=intake)),{'note':'explicit inert roster inspection'}),intake)
    def test_no_private_access_and_no_implicit_dispatch(self):
        with patch.object(R.LA,'pinned',return_value=(Path('/tmp/inert.json'),b'{}')),patch.object(R.RUN,'load',return_value=({'name':'p','stages':[{'makes':[A.declaration(A.REQUEST,'r')]}]},None,Path('/tmp'))),patch.object(R.RUN,'coordinator_mode',return_value=A.REQUEST),patch.object(R.MA,'active',side_effect=R.MA.Refused('absent signed scope')),patch.object(R.Q,'current_scope') as read:
            from types import SimpleNamespace as NS
            with self.assertRaises(R.MA.Refused):R.target(NS(root=Path('/tmp'),project='p'),'/tmp/inert.json','x','r','intent')
            read.assert_not_called()
if __name__=='__main__':unittest.main(verbosity=2)
