"""Exact guard refs in ordinary snapshot, never selected source substitution."""
import sys,tempfile,unittest,json
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from motion import worker as W
class Tests(unittest.TestCase):
 def test_exact_and_invalid_guard_refs(self):
    with tempfile.TemporaryDirectory() as d:
      p=Path(d).resolve();a=p/'a.json';b=p/'b.json';a.write_text('{}');b.write_text('{}')
      rec=lambda f:dict(version=1,fingerprint='a'*64,sha256=W.sha(f.read_bytes()),path=str(f),kind='data',draft=True,draws=None,parents=[])
      dct={'a':rec(a),'b':rec(b)};ref=dict(id='a',version=1,fp=dct['a']['fingerprint'],sha256=dct['a']['sha256']);dct['b']['guard_parents']=[ref]
      f=p/'snapshot.json';f.write_text(json.dumps(dct));_,_,rows=W.snapshot(f)
      with self.assertRaises(W.Refused):W.parent(rows,'b','a')
      for fault in ('duplicate','wrong','bad'):
        q=json.loads(json.dumps(dct))
        if fault=='duplicate':q['b']['parents']=[ref]
        elif fault=='wrong':q['b']['guard_parents'][0]['version']=2
        else:q['b']['guard_parents'][0]['unexpected']='bad'
        f.write_text(json.dumps(q))
        with self.assertRaises(W.Refused):W.snapshot(f)
if __name__=='__main__':unittest.main()
