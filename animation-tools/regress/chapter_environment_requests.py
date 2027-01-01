"""Two distinct source-local environment metadata declaration controls."""
import sys,unittest
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT),str(ROOT/'studio')]
from studio import chapter_environment_requests as E,department_graph as DG,run as RUN
from world import native_layout_authoring as NLA,environment_art_jobs as EJ
from studio import chapter_scene_ordinary as CRO
from series import chapter_scene_asset_source as C

class Tests(unittest.TestCase):
    def test_two_local_exact_ordinary_declarations(self):
        for scene in ('gallery','orchard'):
            rows=[];stages=[]
            local=dict(scene=scene,plan=scene+'-plan',stage=scene+'-stage',motion=scene+'-motion',camera=scene+'-camera')
            source='story-source';ca='chapter-source-authority';evidence={k:scene+'-'+k for k in E.EVIDENCE_ROLES}
            def given(i,k,mode=None,worker=None,inputs=None):
                st=dict(id=i,makes=[dict(id=i,kind=k,path=i+'.json')]);stages.append(st)
                if mode:st.update(run=['{py}',worker,mode],inputs=inputs or [])
            given(source,'story-source');given(ca,C.SOURCE,C.SOURCE,C.WORKER,['source-package','chapter-record','source','reading','research']);stages[-1]['makes']=[C.declaration(C.SOURCE,ca)]
            given(local['plan'],'plan-2',CRO.PLAN,CRO.WORKER,['runtime-plan']);stages[-1]['makes']=[CRO.declaration(CRO.PLAN,local['plan'])]
            given(local['stage'],'stage',CRO.STAGE,CRO.WORKER,[local['plan'],'layout','runtime-stage']);stages[-1]['makes']=[CRO.declaration(CRO.STAGE,local['stage'])];given(local['motion'],'motion');given(local['camera'],'camera')
            for k,i in evidence.items():given(i,k)
            def add(scope,suffix,mode,ids):
                i=scope+'-'+suffix;worker,dept,makes=DG.declaration(mode,i,{'output_id':i});st=dict(id=i,run=['{py}',worker,mode],needs=ids,inputs=ids,makes=makes)
                self.assertEqual(RUN.coordinator_mode(st),mode)
                if mode==NLA.REQUEST:self.assertTrue(RUN.native_layout_source_inputs(st,stages,ids,ROOT))
                stages.append(st);rows.append((mode,ids,makes));return i
            out=E.extend_local_requests(add,scene,source,ca,local,evidence)
            self.assertEqual([x[0] for x in rows],[NLA.REQUEST,NLA.RESULT,EJ.LAYOUT_MODE,EJ.KIND]);self.assertEqual(len({r[2][0]['path'] for r in rows}),4)
            self.assertEqual(rows[-1][1][-2],evidence['actor-state-tracks']);self.assertFalse(out['production_release']);self.assertTrue(out['holds'])
    def test_missing_foreign_alias_roles(self):
        local=dict(scene='a',plan='p',stage='s',motion='m',camera='c');calls=[]
        def add(*args):calls.append(args);return args[1]
        out=E.extend_local_requests(add,'a','story','authority',local,{'picture-plan':'pic'});self.assertEqual(calls,[]);self.assertIn('world-directives',out['holds'][0])
        out=E.extend_local_requests(add,'a','story','authority',local,{'picture-plan':'pic','world-directives':'wd'});self.assertEqual(len(calls),3);self.assertNotIn('environment_art_work',out['roles'])
        for scene,evidence in [('b',{}),('a',{'picture-plan':'m'}),('a',{'plate':'foreign'}),('a',{'picture-plan':'../invalid'})]:
            with self.assertRaises(ValueError):E.extend_local_requests(add,scene,'story','authority',local,evidence)
if __name__=='__main__':unittest.main()
