"""Natural vs reviewed chapter successor native gate unit boundary.
Actual independent source/retime semantics use original fixture source;
reviewed timing/guard authority mocked *only* to isolate exact dispatch.
Ordinary signed runner integration is a separate inert source-only fixture.
"""
import copy,sys,unittest
from pathlib import Path
from unittest.mock import patch
ROOT=Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT/'regress'),str(ROOT/'studio'),str(ROOT)]
from regress.f5_chapter_narration import Tests as F,metadata,compile
from studio import native_gates as NG,native_chapter_coverage as NC
from narration import reviewed_coordinator as RC,source_review as SR
from motion import worker as W
import signer
class Tests(unittest.TestCase):
    def test_exact_original_vs_reviewed_successor_dispatch(self):
        f=F();f.setUp();self.addCleanup(f.doCleanups)
        with patch.object(signer,'TRUST',f.trust):
            for args in [('cedar','Mira','walks','garden',['cup','crate']),('elm','Niko','runs','orchard',['basket','lamp'])]:
                req,p=f.plan(args);d,_=compile(p,metadata(p))
                files={};A={}
                def put(i,kind,obj,draft=False,parents=(),guards=()):
                    raw=W.canon(obj);path=f.home/(args[0]+'-'+i+'.json');path.write_bytes(raw);files[i]=path
                    A[i]=dict(id=i,kind=kind,draft=draft,version=1,fp=W.sha(raw),sha256=W.sha(raw),parents=[dict(id=j,version=A[j]['version'],fp=A[j]['fp'],sha256=A[j]['sha256']) for j in parents],guard_parents=[dict(id=j,version=A[j]['version'],fp=A[j]['fp'],sha256=A[j]['sha256']) for j in guards])
                put('original','plan-2',p);put('proof','approved-chapter-coverage',{})
                put('timing',SR.KIND,dict(format='reviewed-narration-timing-1',inputs=dict(original_plan=dict(id='original'))))
                put('final','plan-2',d,parents=['timing'],guards=['proof'])
                class M:
                    def file(self,i):return files[i]
                    def _upstream(self,i):return {'timing','original'}
                m=M();m.d=dict(artifacts=A)
                c=type('Context',(),{})();c.m=m;c.id='final';c.project=dict(stages=[dict(id='stage',run=['{py}',RC.COMMAND,'reviewed-narration-plan'],inputs=['timing'],guard_inputs=['proof'],makes=[dict(id='final')])])
                # Exact actual natural source-adaptive plan accepted, and
                # retimed successor cannot be admitted by natural gate alone.
                c.id='original';NG.chapter_plan(c,p,req)
                with self.assertRaises(ValueError):NG.chapter_plan(c,d,req)
                c.id='final'
                with patch.object(RC,'document',return_value=d) as doc,patch.object(NC,'check_retime_guard',return_value='proof') as guard:
                    self.assertEqual(NG.chapter_plan(c,d,req),d);doc.assert_called_once_with(m,'reviewed-narration-plan',['timing']);guard.assert_called_once_with(m,c,'reviewed-narration-plan',['timing'],['proof'],d)
                    bad=copy.deepcopy(d);bad['timing']['frames']+=2
                    with self.assertRaises(ValueError):NG.chapter_plan(c,bad,req)
                with patch.object(RC,'document',return_value=d),patch.object(NC,'check_retime_guard',side_effect=ValueError('missing current approval')):
                    with self.assertRaisesRegex(ValueError,'missing current approval'):NG.chapter_plan(c,d,req)
                with patch.object(RC,'document',return_value=d),patch.object(NC,'check_retime_guard',return_value='proof'):
                    A['final']['draft']=True
                    with self.assertRaises(ValueError):NG.chapter_plan(c,d,req)
                    A['final']['draft']=False
                    c.project['stages'][0]['guard_inputs']=[]
                    with self.assertRaises(ValueError):NG.chapter_plan(c,d,req)
                    c.project['stages'][0]['guard_inputs']=['proof']
                    files['original'].write_bytes(b'foreign')
                    with self.assertRaisesRegex(ValueError,'bytes changed'):NG.chapter_plan(c,d,req)
if __name__=='__main__':unittest.main(verbosity=2)
