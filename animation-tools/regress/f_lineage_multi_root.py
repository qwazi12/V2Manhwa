"""Pure metadata lineage path/reader order; no stage/media execution."""
import sys, tempfile,unittest,os,copy
from pathlib import Path
from unittest.mock import patch
from contextlib import ExitStack
R=Path(__file__).resolve().parents[1];sys.path[:0]=[str(R),str(R/'studio')]
from studio import lineage as L
from studio.code_closure import ClosureChanged

class Tests(unittest.TestCase):
    def test_two_sources_named_dynamic_exact(self):
        for title in ('station','garden'):
            with self.subTest(title=title),tempfile.TemporaryDirectory() as t:
                h=Path(t).resolve();out=h/'out';out.mkdir()
                a=h/'a.py';b=h/'b.py';common=h/'common.py';data=h/'declared.txt';extra=h/'new-note.txt'
                data.write_text(title);common.write_text('TOKEN="declared.txt"\nOTHER="new-note.txt"\n');a.write_text('import common\n');b.write_text('import common\n')
                st=[dict(id='source',files=['declared.txt'],kind='data'),
                    dict(id='first',run=['{py}','a.py','declared.txt'],needs=['source'],inputs=['src:declared.txt'],makes=[dict(id='a',kind='data',path='a.json')]),
                    dict(id='second',run=['{py}','b.py','{out}/a.json'],needs=['first','source'],inputs=['a','src:declared.txt'],makes=[dict(id='b',kind='data',path='b.json')])]
                P={'stages':st}
                with ExitStack() as ctx:
                    ctx.enter_context(patch.object(L,'R',h));ctx.enter_context(patch.object(L.RUN,'R',h));ctx.enter_context(patch.object(L.RUN,'load',return_value=(P,h,out)))
                    _,_,_,need,loose=L.required('inert')
                    self.assertFalse(loose)
                    self.assertEqual(need['a']['inputs'],{'src:a.py','src:common.py','src:declared.txt'})
                    self.assertEqual(need['b']['inputs'],{'src:b.py','src:common.py','src:declared.txt','a'})
                    self.assertEqual(need['b']['guards'],set())
                    extra.write_text('new local named metadata')
                    _,_,_,got,loose=L.required('inert');self.assertEqual(got,need)
                    self.assertEqual([x[:2] for x in loose],[('first','NEEDS REVIEW'),('second','NEEDS REVIEW')])
                    self.assertTrue(all('new-note.txt' in x[2] for x in loose))
                    # Keep declaration order and current output refs; wrong
                    # selected ID must still diagnose the command read.
                    extra.unlink();st[2]['inputs']=['src:declared.txt'];st[2]['needs']=['source']
                    _,_,_,_,loose=L.required('inert');self.assertTrue(any(x[0]=='second' and x[1]=='FAIL' and 'a.json' in x[2] for x in loose))
                    st[2]['inputs']=['a','src:declared.txt'];st[2]['needs']=['first','source']
                    # Source edits/reverts occurring after the grouped
                    # analysis but during named-data discovery are refused.
                    old=L.files_named;calls=[]
                    def mutate(*args,**kw):
                        if not calls:
                            raw=common.read_bytes();st0=common.stat();common.write_bytes(raw+b'# edit');common.write_bytes(raw);os.utime(common,ns=(st0.st_atime_ns,st0.st_mtime_ns))
                        calls.append(True);return old(*args,**kw)
                    with patch.object(L,'files_named',side_effect=mutate):
                        with self.assertRaises(ClosureChanged):L.required('inert')
                    self.assertEqual(L.required('inert')[3],need)
if __name__=='__main__':unittest.main(verbosity=2)
