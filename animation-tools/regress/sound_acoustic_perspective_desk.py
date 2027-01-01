"""Actual registered source-native desk execution, metadata only."""
import json,sys,tempfile,unittest,io,contextlib
from pathlib import Path
R=Path(__file__).resolve().parents[1];sys.path[:0]=[str(R/'regress'),str(R/'studio'),str(R)]
from sound_event_reuse import actual
from finish import sound_acoustic_perspective as A
from studio import sound_reuse_desk as D
from unittest.mock import patch
class Test(unittest.TestCase):
    def test_actual_metadata_cli(self):
        with tempfile.TemporaryDirectory() as t:
            m,snap,idx,ed=actual(Path(t).resolve()/'original','A guard walks along a stone corridor.',3)
            motion=json.loads(m.file('motion').read_bytes());stage=json.loads(m.file('stage').read_bytes())
            cam=A.CAM.solve_camera(stage,motion,width=160,height=120);p=m.path.parent/'camera.json';p.write_bytes(A.W.canon(cam));m.register('camera','camera',p.name,parents=['stage','motion','skeleton'])
            # Inert existing nonaudio reference must never be selected/read.
            blob=m.path.parent/'inert.txt';blob.write_text('not audio');m.register('blob','local-sfx-source',blob.name)
            args=['--manifest',str(m.path),'--manifest-sha256',A.W.sha(m.path.read_bytes()),'--project-name',m.project,'acoustic-perspective','--camera-id','camera','--cue-id',ed['cues'][0]['id'],'--listener-purpose','original numeric fixture']
            for i in snap:args.extend(['--native-id',i])
            op=Path.open
            def checked(p,*a,**k):
                if p.resolve()==blob:raise AssertionError('no audio read permitted')
                return op(p,*a,**k)
            def go(a):
                with contextlib.redirect_stdout(io.StringIO()) as b,patch.object(Path,'open',checked):status=D.main(a)
                return status,json.loads(b.getvalue())
            status,data=go(args);self.assertEqual(status,0,data);self.assertFalse(data['media_authorized']);self.assertEqual(len(data['metadata']['perspective']['rows']),1);self.assertFalse(data['metadata']['audio_bytes_read'])
            status,data=go(args+['--native-id','blob']);self.assertEqual(status,3,data)
            p.write_bytes(p.read_bytes()+b' ');status,data=go(args);self.assertEqual(status,3,data)
if __name__=='__main__':unittest.main()
