"""Data-only guard ancestry checker coverage. Guard evidence is not a selected role."""
import json,sys,tempfile,unittest
from pathlib import Path
from types import SimpleNamespace
R=Path(__file__).resolve().parents[1];sys.path[:0]=[str(R/'studio'),str(R)]
from manifest import Manifest
from assets import pack_gate as PG,reuse as REUSE
from world import state_gate as WG,background_gate as BG
class Tests(unittest.TestCase):
    def test_selected_roles_separate_and_guard_recursive_freshness(self):
        with tempfile.TemporaryDirectory() as td:
            h=Path(td).resolve();m=Manifest(h/'manifest.json','guard-closure')
            def reg(i,k='data',parents=(),guard=()):
                p=h/(i+'.json');p.write_text(json.dumps({'id':i,'format':'fixture'}));m.register(i,k,p.name,parents=parents,guard_parents=guard);return p
            a=reg('selected');g=reg('guard-parent');g2=reg('guard',guard=['guard-parent']);x=reg('output',parents=['selected'],guard=['guard'])
            c=SimpleNamespace(m=m,id='output',file=x,root=R,project={})
            full={'output','selected','guard','guard-parent'}
            closures=lambda:[PG._closure(m,'output',PG.Declared()),WG.snapshot(c)[1], BG.closure(m,'output',set()),REUSE.exact_ancestry(m,'output')]
            for v in closures():self.assertEqual(set(v),full)
            re=PG._closure(m,'output',PG.Declared());self.assertEqual(PG._only(m,re['output'][1],re,'data')[0],'selected')
            ss=WG.snapshot(c)[1];self.assertEqual(WG.one(m,ss,ss['output'][0],('data',),'fixture')[0],'selected')
            self.assertEqual(m._upstream('output'),{'selected'})
            old=g.read_bytes();g.write_text('{}')
            for f in [lambda:PG._closure(m,'output',PG.Declared()),lambda:WG.snapshot(c),lambda:BG.closure(m,'output',set()),lambda:REUSE.exact_ancestry(m,'output')]:
                with self.assertRaises(ValueError):f()
            g.write_bytes(old)
            m.register('guard-parent','data',g.name,parents=['selected'])
            for f in [lambda:PG._closure(m,'output',PG.Declared()),lambda:WG.snapshot(c),lambda:BG.closure(m,'output',set()),lambda:REUSE.exact_ancestry(m,'output')]:
                with self.assertRaises(ValueError):f()
if __name__=='__main__':unittest.main(verbosity=2)
