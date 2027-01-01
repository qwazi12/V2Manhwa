"""Pre-load private graph checks only; no source bytes, actual keys, media,
observer, provider or execution. Cryptographic verifier is explicitly mocked
only for positive envelope-shape control, never a production signature."""
import copy,datetime,json,sys,tempfile,unittest
from pathlib import Path
from unittest.mock import patch
ROOT=Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT),str(ROOT/'studio')]
from studio import run as RUN,media_authority as MA,signer as SG
from motion import scene_ordinary_geometry as G,worker as W
from studio import scene_ordinary_plan as P
from finish import scene_local_audio_intent as A

def st(mode,n,o,id='local'):
    return dict(id=id,run=['{py}',MA.ORDINARY_SCENE_PRIVATE[mode][0],mode],makes=[o],inputs=['input'+str(i) for i in range(n)])
def envelope(p,tools=None,stage_ids=None):
    raw=W.canon(p)
    pay=dict(format=MA.RULES,project=p['name'],project_sha256=MA.sha(raw),graph_sha256=SG.digest(p),source_scope_sha256='a'*64,source_event='explicit-inert-event',stages=MA.roster(p,stage_ids or [x['id'] for x in p['stages']],RUN.coordinator_mode,RUN.MEDIA_MODES),tools_sha256=SG.digest(tools) if tools is not None else None,issued_at='2027-01-01T00:00:00Z',expires_at='2027-01-01T01:00:00Z')
    return dict(payload=pay,by='owner',key_id='fixture-only-not-real-key',event='fixture-only',time=pay['issued_at'],sig='fixture-only-not-real-signature')
NOW=datetime.datetime(2027,1,1,0,30,tzinfo=datetime.timezone.utc)

class Tests(unittest.TestCase):
    def test_all_modes_refuse_before_any_load_or_source_read(self):
        # Future motion/camera entries also protected before their route
        # is installed. Distinct workers detected independently of kind.
        with tempfile.TemporaryDirectory() as tmp:
            h=Path(tmp)
            for mode,(worker,kind) in MA.ORDINARY_SCENE_PRIVATE.items():
                for disguised in (False,True):
                    s=st(mode,1,dict(id='out',kind=kind,path='inert.json'))
                    if disguised:s['run']=['{py}',worker,'invalid-mode'];s['diagnostic']=True
                    for name in ('gallery','station'):
                        p=h/'project.json';p.write_bytes(W.canon(dict(name=name,stages=[dict(id='source',files=['never-read-private-source.bin'],kind='data'),s])))
                        with patch.object(RUN,'load',side_effect=AssertionError('source load before scope')) as read:
                            for flag in (False,True):
                                x,status=RUN.run(p,h/'out',approved_media=flag);self.assertEqual(status,3);self.assertEqual(x['release']['problems'][0]['code'],'MEDIA_AUTHORITY_BLOCKED')
                            read.assert_not_called()
    def test_exact_existing_roster_and_signature_envelope(self):
        stages=[st(P.MODE,1,P.declaration('plan'),'plan'),st(G.LAYOUT,2,G.declaration(G.LAYOUT,'layout'),'layout'),st(G.STAGE,3,G.declaration(G.STAGE,'stage'),'stage'),st(A.MODE,2,A.declaration('audio'),'audio')]
        for name in ('gallery','station'):
            p=dict(name=name,stages=stages);raw=W.canon(p);d=envelope(p);call=lambda d:MA.ordinary_scene_graph_before_read(p,raw,d,None,RUN.coordinator_mode,RUN.MEDIA_MODES,now=NOW)
            with patch.object(SG,'verify',return_value='owner') as check:
                self.assertEqual(call(d),d['payload']);check.assert_called_once()
                for k,val in [('source_scope_sha256','not-sha'),('source_event',''),('project_sha256','b'*64),('tools_sha256','b'*64),('expires_at','2027-01-03T00:00:00Z')]:
                    fault=copy.deepcopy(d);fault['payload'][k]=val;self.assertRaises(MA.Refused,call,fault)
                self.assertRaises(MA.Refused,call,envelope(p,stage_ids=['plan','layout','stage']))
            with patch.object(SG,'verify',return_value='reviewer'):
                self.assertRaises(MA.Refused,call,d)
            with patch.object(SG,'verify',side_effect=ValueError('invalid signature')):
                self.assertRaises(MA.Refused,call,d)
        # Legacy ordinary artifact names alone never impose this new scope.
        legacy=dict(name='legacy',stages=[dict(id='motion',run=['{py}','motion/worker.py','motion'],makes=[dict(id='x',kind='motion',path='x.json')])])
        self.assertEqual(MA.ordinary_scene_stages(legacy),[]);self.assertIsNone(MA.ordinary_scene_graph_before_read(legacy,W.canon(legacy),None,None,RUN.coordinator_mode,RUN.MEDIA_MODES))
if __name__=='__main__':unittest.main(verbosity=2)
