"""Actual project validation for exact native cel job binding; no stage run/media."""
import copy,json,sys,tempfile,unittest
from pathlib import Path
from unittest.mock import patch
ROOT=Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT/'studio'),str(ROOT)]
import run as RUN,policy as P
class Tests(unittest.TestCase):
    def test_exact_job_item_and_legacy_shape(self):
        with tempfile.TemporaryDirectory() as tmp:
            d=Path(tmp);p=d/'project.json'
            stage=dict(id='cel',diagnostic=True,run=['{py}','finish/art_worker.py'],makes=[
                dict(id='part-cel',kind='cel-candidate',path='part.png',shot='one',frames=[5,6],draws=dict(actor='person',side='L',part='thumb',item='a'*64))])
            base=dict(name='fixture',stages=[stage],source=dict(origin='metadata only'))
            def attempt(obj):p.write_text(json.dumps(obj));return RUN.load(p,d/'out')
            attempt(base)
            with patch.dict(P.POLICY['gates'],{'production-cel':{'visual-art':'not-built'}}):
                q=copy.deepcopy(base);q['stages'][0]['makes'][0]['kind']='production-cel';attempt(q)
            for err in ('item-missing','item-wrong','wrong-side','no-frames','wide-frame','negative-frame','missing-draws','missing-shot'):
                q=copy.deepcopy(base);o=q['stages'][0]['makes'][0]
                if err=='item-missing':o['draws'].pop('item')
                elif err=='item-wrong':o['draws']['item']='not job'
                elif err=='wrong-side':o['draws']['side']='bad'
                elif err=='no-frames':o.pop('frames')
                elif err=='wide-frame':o['frames']=[5,7]
                elif err=='negative-frame':o['frames']=[-1,0]
                elif err=='missing-draws':o.pop('draws')
                else:o.pop('shot')
                with self.assertRaises(RUN.Invalid,msg=err):attempt(q)
            q=copy.deepcopy(base);q['stages'][0]['makes'][0]['kind']='cel';q['stages'][0]['makes'][0]['draws'].pop('item')
            attempt(q)
            q['stages'][0]['makes'][0]['draws']['item']='a'*64
            with self.assertRaises(RUN.Invalid):attempt(q)
if __name__=='__main__':unittest.main(verbosity=2)
