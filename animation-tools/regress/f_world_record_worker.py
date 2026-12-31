"""Actual subprocess + normal gate readback, data only, no provider/media."""
import copy,json,sys,tempfile,subprocess,unittest
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT),str(ROOT/'studio'),str(ROOT/'regress')]
from manifest import Manifest
from world import record_worker as W,prop_continuity as PCW,source_state_effects as SSE
import gateset as GS,policy as PL
from f6_plan_world import data,compile,numeric_skeleton,S
from plan import story,planner
def read_story(text):
    src=story.text_source(text);r=story.OfflineReader().read(src);return src,planner.make(src,seconds=5,reading=r),r
def entries(m,ids):
    return {i:dict(path=str(m.file(i).resolve()),kind=m.d['artifacts'][i]['kind'],version=m.d['artifacts'][i]['version'],fingerprint=m.d['artifacts'][i]['fp'],sha256=m.d['artifacts'][i]['sha256'],draws=None,draft=bool(m.d['artifacts'][i]['draft']),parents=m.d['artifacts'][i]['parents']) for i in ids}
def register(m,i,k,d,parents=(),draft=False,guards=()):
    p=m.root/(i+'.json');p.write_bytes(W.W.canon(d)+b'\n');m.register(i,k,p.name,parents=parents,draft=draft,guard_parents=guards);return p
def emit(m,ids,mode,h):
    snap=h/'inputs.json';snap.write_bytes(W.W.canon(entries(m,ids)))
    folder=h/'worker'
    r=subprocess.run([sys.executable,str(ROOT/'world/record_worker.py'),'--inputs',str(snap),'--mode',mode,'--output',str(folder),'--diagnostic'],cwd=ROOT,capture_output=True,text=True,timeout=90)
    if r.returncode:raise AssertionError(r.stdout+r.stderr)
    return next(folder.glob('*.json'))
class Tests(unittest.TestCase):
    def test_actual_source_worker_and_gate(self):
        with tempfile.TemporaryDirectory() as t:
            h=Path(t).resolve();m=Manifest(h/'manifest.json',project='source-record-worker')
            src,p,r=read_story('Rain falls. The rain stops. Water drips. A guard waits.')
            register(m,'source','data',src);register(m,'reading','data',r,['source']);register(m,'plan','plan-2',p,['source','reading'])
            ids=['source','reading','plan'];out=emit(m,ids,'source-state',h);m.register('record','source-state-effects',str(out.relative_to(h)),ids,draft=True)
            g=GS.run_gates(m,'record',PL.POLICY,GS.Ctx(ROOT,{},out,m=m,id='record'))
            self.assertEqual(g['source-state-effects'],'NEEDS REVIEW');self.assertTrue(any(x['rule']=='SSE-01' and x['verdict']=='PASS' for x in m.verdict('record','source-state-effects')['evidence']))
            self.assertTrue(any(x['evidence']['kind']=='declared' for x in m.verdict('record','source-state-effects')['evidence'] if x['verdict']=='NEEDS REVIEW'))
            with self.assertRaises(ValueError):W.build(entries(m,['source','plan']), 'source-state',diagnostic=False)
            m.register('plan','plan-2','plan.json',parents=['source'],guard_parents=['reading'])
            with self.assertRaisesRegex(ValueError,'ancestry'):W.build(entries(m,ids),'source-state',diagnostic=True)
    def test_actual_prop_worker_and_gate(self):
        with tempfile.TemporaryDirectory() as t:
            h=Path(t).resolve();m=Manifest(h/'manifest.json',project='prop-record-worker')
            p,s,d=data(1);M,_,why=S.solve_bundle(s,{'small':numeric_skeleton(h,'small')});self.assertIsNotNone(M,why)
            who=p['characters'][0]['id'];a=M['samples'][0]['actors'][who]['joints']['head'];b=M['samples'][1]['actors'][who]['joints']['head'];d['air']['entities'][0]['initial_tip_velocity_mps']=[(y-x)*240 for x,y in zip(a,b)]
            w=compile(p,s,d,M,diagnostic=True);self.assertIsNotNone(w['actor_state_plan'],w['unresolved'])
            rows=[('plan','plan-2',p,[]),('stage','stage',s,['plan']),('motion','motion',M,['stage']),('ap','actor-state-plan',w['actor_state_plan'],['plan','stage']),('at','actor-state-tracks',w['tracks']['actor'],['plan','stage','motion','ap']),('ar','air-roster',w['air_roster'],['stage']),('as','air-spec',w['air_spec'],['ar']),('aa','air-tracks',w['tracks']['air'],['stage','motion','ar','as'])]
            for i,k,v,parents in rows:register(m,i,k,v,parents)
            ids=[r[0] for r in rows];out=emit(m,ids,'props',h);m.register('record','prop-continuity',str(out.relative_to(h)),ids,draft=True)
            g=GS.run_gates(m,'record',PL.POLICY,GS.Ctx(ROOT,{},out,m=m,id='record'))
            ev=m.verdict('record','prop-continuity')['evidence'];self.assertEqual(g['prop-continuity'],'NEEDS REVIEW',ev);self.assertTrue(any(x['rule']=='PCW-02' and x['verdict']=='PASS' for x in ev),ev)
            with self.assertRaisesRegex(ValueError,'exact one selected'):W.build(entries(m,ids[:-1]),'props',diagnostic=True)
            m.register('at','actor-state-tracks','at.json',parents=['plan','stage','motion'],guard_parents=['ap'])
            with self.assertRaisesRegex(ValueError,'ancestry'):W.build(entries(m,ids),'props',diagnostic=True)
if __name__=='__main__':unittest.main(verbosity=2)
