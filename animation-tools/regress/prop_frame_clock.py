"""Inert graph only. No files beyond a temporary text source for the observer role."""
from pathlib import Path
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT),str(ROOT/'studio')]
from studio import chapter_frame_requests as F, production_contract as PC, run as RUN


def cut(key,start,stop):
    return dict(id=key, native_range=[start,stop], editorial_native_range=[40+start,40+stop],
                exports={str(r):[(40+i)//(240//r) for i in (start,stop)] for r in PC.RATES})


class FrameMetadata(unittest.TestCase):
    def setUp(self):
        temp=tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.home=Path(temp.name)
        self.scene=dict(shots=[cut('left',0,20),cut('right',20,40)],
                        clock=dict(editorial_offset_native=40,native_samples=41,rates=list(PC.RATES)))

    def test_local_rate_order_and_cuts(self):
        for r,block in F.clocks(self.scene).items():
            self.assertEqual(block,[dict(rate=r,n=n,i=i,shot='left' if i<20 else 'right')
                                    for n,i in enumerate(range(0,40,240//int(r)))])
        for bad in (cut('right',18,40),cut('left',20,40),cut('right',20,60)):
            with self.assertRaises(ValueError):
                F.clocks(dict(self.scene,shots=[cut('left',0,20),bad]))

    def test_production_declaration_exact_reuse_and_repair(self):
        stages=[]
        ids=[]
        for j,k in enumerate(F.KINDS[:-1]):
            i='parent'+str(j)
            ids.append(i)
            stages.append(dict(id=i,department='layout',needs=[],
                               run=['{py}','studio/project_factory.py','fixture'],
                               makes=[dict(id=i,kind=k,path=i+'.json')]))
        f=self.home/'observer.json'
        f.write_text('{}')
        root=dict(id='observer',kind=F.KINDS[-1],department='intake',files=[str(f)],
                  assets={str(f):{'sha256':PC.sha(b'{}'),'is':'inert'}})
        stages.append(root)
        ids.append(PC.source_outputs(root,self.home,F.PL.POLICY,F.DG.ROOT)[0]['id'])
        project=dict(name='inert',stages=stages,render_mode='ordinary-prop',fps=list(PC.RATES))
        from studio import optical_profile as OPT
        self.assertTrue(OPT.profile_issues(project))
        # Supply the actual guarded request declaration. All predecessor
        # descriptors are inert, and the graph is never executed.
        stages.pop(0)
        selected=[ids[1],ids[2],'exposure',ids[3],'pack']
        guards=['proof','state','perf','reaction','intent','returns','back','chapter']
        for i,k in zip(['exposure','pack']+guards,
                ['xsheet','asset-pack','prop-continuity-production','approved-native-state-join',
                 'source-performance-requirements','source-reaction-scope','native-obligation-intent',
                 F.SB.PC.RETURN_KIND,'background-observation','approved-chapter-global-source-scope']):
            stages.append(dict(id=i,department='layout',needs=[],
                run=['{py}','studio/project_factory.py','fixture'],
                makes=[dict(id=i,kind=k,path=i+'.json')]))
        project=F.DG.extend(project,[dict(id=ids[0],mode=F.RP.MODE,needs=selected+guards,
            inputs=selected,params=dict(output_id=ids[0],scoped=True))],self.home)['project']
        mode=F.SB.ACQ
        row=dict(id='one:'+mode,role=mode,coordinator=mode,department='visual-qc',many=True,
                 applicable=True,kinds={mode:1},order_sha256=PC.digest(self.scene))
        frames=sum(F.clocks(self.scene).values(),[])
        def declare(p):
            return F._declare(p,self.home,row,ids,frames)
        graph,pending,outputs=declare(project)
        self.assertEqual([r['params']['clock'] for r in pending],frames)
        self.assertEqual(len(set(outputs)),22)
        self.assertEqual(declare(graph),(graph,[],outputs))
        for st in graph['stages'][-22:]:
            self.assertEqual(RUN.coordinator_mode(st),mode)
            self.assertEqual(st['inputs'],ids)
        del graph['stages'][-5]
        repaired,missing,reused=declare(graph)
        self.assertEqual((missing,reused),([pending[-5]],outputs))
        repaired['stages'][-1]['makes'][0]['shot']='foreign'
        with self.assertRaises(ValueError):
            declare(repaired)

    def test_missing_local_prop_cannot_inherit_other_scene(self):
        with self.assertRaisesRegex(ValueError,'actual local source props'):
            F._parents(({}, {}, {}, {}),dict(prop_count=0),None,None,{}, {})


if __name__=='__main__':
    unittest.main(verbosity=2)
