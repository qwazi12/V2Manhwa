"""Path/digest contract only. Dummy non-media bytes; no image decode or output."""
import base64,hashlib,sys,tempfile,unittest
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT/'studio'),str(ROOT)]
import observer as O
class Tests(unittest.TestCase):
    def test_exact_registered_mask_mapping_no_writes(self):
        with tempfile.TemporaryDirectory() as t:
            root=Path(t).resolve();p=root/'registered'/'dummy.bin';p.parent.mkdir();raw=b'pure dummy bytes not a bitmap';p.write_bytes(raw);h=hashlib.sha256(raw).hexdigest();r={'path':'registered/dummy.bin','sha256':h};answer={'parts':[{'id':'actor.L.hand','visible_png':base64.b64encode(raw).decode(),'landmarks':{}}]}
            self.assertEqual(O.parts_of(answer,root,registered_masks={'actor.L.hand':r})[0]['visible'],r);self.assertFalse((root/'seen').exists())
            for bad in ({}, {'actor.R.hand':r}, {'actor.L.hand':dict(r,sha256='0'*64)}, {'actor.L.hand':dict(r,path='../escape.bin')}, {'actor.L.hand':r,'extra':r}):
                with self.assertRaises(ValueError):O.parts_of(answer,root,registered_masks=bad)
            p.write_bytes(b'changed dummy')
            with self.assertRaises(ValueError):O.parts_of(answer,root,registered_masks={'actor.L.hand':r})
if __name__=='__main__':unittest.main()
