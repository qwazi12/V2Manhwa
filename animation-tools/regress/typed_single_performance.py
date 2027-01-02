"""Inert order and graph checks only. No runtime work, grants or actor evidence."""
from copy import deepcopy
from pathlib import Path
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT),str(ROOT/'studio')]
from studio import run as RUN
from studio import chapter_department_orders as DO, department_work_roster as DW
from studio import typed_performance_requests as T, typed_wind_requests as TW

P,R,DG,PC = T.P,T.R,TW.DG,T.PC
PROFILE = dict(source_mode='typed-text',audio_mode='wordless',sound_mode='procedural',
               character_mode='native-generated',render_mode='ordinary-prop',rates=[24,48,60])


def fixture(home):
    """Label only the relevant predecessors. The runtime placeholder is inert."""
    plan = dict(characters=[dict(id='actor')],places=[dict(id='room')],props=[],
                actions=[],timing=dict(frames=2),opening=dict(people={}),reader=dict(events=[]),
                source=dict(units=[dict(id='unit')]),
                shots=[dict(id='shot',f=[0,2],units=['unit'],focus='actor',extra=[])])
    plan['plan_sha256'] = DW.X.sha(plan)
    scene = DO._scene(DW.local(plan,PROFILE,'local',{},offset=0),plan,PROFILE)
    stages = []
    def inert(sid,kind,parents=()):
        stages.append(dict(id=sid,department='layout',needs=list(parents),
                      makes=[dict(id=sid,kind=kind,path=sid+'.json')],
                      run=['{py}','studio/project_factory.py','fixture']))
    inert(T.ROOTS[0],'story-source')
    inert(T.ROOTS[1],'story-reading',[T.ROOTS[0]])
    inert(T.ROOTS[2],'audio-intent')
    inert('design','plan-2',T.ROOTS[:2])
    inert('placeholder','data',T.ROOTS[:2])
    stages.append(dict(id='ordinary',department='planning',needs=['placeholder'],
                  inputs=['placeholder'],guard_inputs=[],run=['{py}',T.OP.WORKER,T.OP.MODE],
                  makes=[T.OP.declaration('projected')],retries=0))
    inert('stage','stage',['ordinary'])
    inert('motion','motion',['ordinary','stage'])
    inert('rig','skeleton')
    inert('visibility','actor-visibility',['motion','rig'])
    inert('actors','actor-state-plan',['ordinary','stage','motion'])
    inert('tracks','actor-state-tracks',['ordinary','stage','motion','actors','visibility'])
    project = dict(name='inert',fps=PROFILE['rates'],render_mode='ordinary-prop',stages=stages)
    roots = ['design',*T.ROOTS]
    q = dict(id=T.ORIGINAL,mode=P.KIND,needs=roots,inputs=roots,params=dict(output_id=T.ORIGINAL))
    row = dict(scene='local',plan='projected',stage='stage',motion='motion',actors=['actor'],
               source_plan_sha256=plan['plan_sha256'],location='room',native_range=[0,20],
               stages=dict(plan='ordinary',stage='stage',motion='motion'))
    return DG.extend(project,[q],home)['project'],row,scene


class Tests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.home = Path(tmp.name).resolve()
        self.doc,self.row,self.scene = fixture(self.home)

    def graph(self,p):
        return PC.project_structure(p,RUN.PL.POLICY,ROOT,self.home)

    def propose(self,p):
        g = self.graph(p)
        q = T._orders(g,self.row,self.scene,PROFILE,{'skeleton@actor':['rig']})
        return TW._replay(p,self.home,g,q,[])

    def test_projected_order_partial_resume_and_unsigned_stop(self):
        doc,q,holds = self.propose(self.doc)
        self.assertFalse(holds)
        perf,react = q
        self.assertEqual([p['mode'] for p in q],[P.KIND,R.MODE])
        self.assertEqual(perf['inputs'],['projected',*T.ROOTS])
        self.assertEqual(react['inputs'],[*perf['inputs'],perf['id'],'stage','motion',
                                          'actors','tracks','visibility','rig'])
        self.assertEqual(T.local_stage(self.graph(doc)[0]),perf['id'])
        self.assertEqual(self.propose(dict(doc,stages=doc['stages'][:-1])),(doc,[react],[]))
        self.assertEqual(self.propose(doc),(doc,[],[]))
        saved,pending,held = T.after_plates(None,doc,self.home,PC.digest(doc),[],
                                             self.graph(doc),{},{},{})
        self.assertEqual((saved,pending),(doc,[]))
        self.assertIn('signed',held[0]['reason'])

    def test_swaps_duplicates_stale_state_and_orders(self):
        doc,_,_ = self.propose(self.doc)
        for fault in ('design','stale','wrong-performance','duplicate','visibility','omitted-rig'):
            p = deepcopy(doc)
            perf,react = p['stages'][-2:]
            if fault=='design':
                perf['needs'][0] = perf['inputs'][0] = 'design'
            elif fault=='stale':
                perf['makes'][0]['path'] = 'stale.json'
            elif fault=='wrong-performance':
                react['needs'][4] = react['inputs'][4] = T.ORIGINAL
            elif fault=='duplicate':
                p['stages'].append(dict(perf,id='alternate',makes=[P.declaration(P.KIND,'alternate')]))
            elif fault=='visibility':
                next(s for s in p['stages'] if s['id']=='tracks')['needs'].remove('visibility')
            else:
                react['needs'].pop()
                react['inputs'].pop()
            with self.subTest(fault=fault),self.assertRaises((ValueError,T.RUN.Invalid)):
                self.propose(p)
        self.row['native_range'][1] -= 1
        with self.assertRaises(ValueError):
            self.propose(doc)


if __name__=='__main__':
    unittest.main(verbosity=2)
