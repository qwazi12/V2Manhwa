"""Inert JSON ancestry only. No gate receipts, signatures or media.
Even a structurally correct chapter must be refused without live authority.
"""
import copy
from pathlib import Path
import sys
import tempfile
from types import SimpleNamespace
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT/'studio'),str(ROOT)]
from manifest import Manifest
from regress import local_plan_scope as F
from studio import prop_plan_scope as PS, role_output as RO
from motion import scene_ordinary_motion as SOM, worker as W
from finish import native_picture_record as NP, production_cels as PC
from render import request_production as RP, prop_render_work as PW


def fixture(home,n=2,index=0,fault=None):
    m,project = F.fixture(home,n,fault if fault in ('incomplete','wrong-audio') else None)
    project['render_mode'] = 'ordinary-prop'
    k = str(index)
    plan,stage,audio = 'plan'+k,'stage'+k,'intent'+k
    def add(i,kind,parents,guards=(),worker=None,mode=None,out=None,doc=None):
        command = ['{py}',worker,mode] if worker else ['{py}','studio/project_factory.py','fixture']
        o = out or dict(id=i,kind=kind,path=i+'.json')
        needs = ['given-packet' if p=='src:packet.json' else p for p in [*parents,*guards]]
        st = dict(id=i,run=command,needs=needs,makes=[o],inputs=list(parents))
        if guards:st['guard_inputs'] = list(guards)
        project['stages'].append(st)
        path = Path('.store')/i/'inert'/o['path']
        (home/path).parent.mkdir(parents=True,exist_ok=True)
        (home/path).write_bytes(W.canon(doc or {}))
        m.register(i,kind,str(path),parents,guard_parents=list(guards))
        return i

    with m._tx():
        bind = add('binding',SOM.CHAPTER_ACTOR,[plan,stage])
        metric = add('layout','metric-layout',[plan,'metric-return'+k])
        sheet = add('sheet','character-sheet',['actor'])
        mov = add('move','motion',[plan,metric,stage,bind,'rig',sheet,'joint','src:packet.json'],
                  worker=SOM.WORKER,mode=SOM.MOTION,out=SOM.declaration(SOM.MOTION,'move'))
        cam = add('cam','camera',[plan,stage,mov,bind,'rig'],
                  ['plan1' if fault=='foreign-guard' else 'joint'],SOM.WORKER,SOM.CAMERA,
                  SOM.declaration(SOM.CAMERA,'cam'))
        shot = add('shots','shot-plan',[plan,stage,mov,'intent1' if fault=='wrong-shot' else audio])
        x = add('xsheet','xsheet',[plan,mov,shot],out=NP.declaration(NP.MODES[0],'xsheet',True))
        pic = add('pic','picture-plan',[mov,cam,x,'rig'],out=NP.declaration(NP.MODES[1],'pic',True))
        pack = add('pack','asset-pack',['actor'])
        tracks = add('tracks','actor-state-tracks',[plan,stage,mov])
        proof = add('physics',PW.PPP.KIND,[mov,cam,stage,tracks])
        layout = add('background','background-layout',[mov,cam,pic])
        art = add('art',PW.EAR.PROP_KIND,[layout]+(['plan1'] if fault=='foreign-selected' else []))
        extra = {'hidden-global':['chapter'],'extra-audio':['intent1'],
                 'hidden-runtime':['runtime1']}.get(fault,[])
        perf = add('perf','source-performance-requirements',[plan,*extra])
        join = add('join','approved-native-state-join',[plan,stage,mov,cam,proof])
        reaction = add('reaction','source-reaction-scope',[plan,stage,mov,tracks,perf])
        intent = add('native','native-obligation-intent',[plan,mov,x,pic])
        cels = add('returns',PC.RETURN_KIND,[pic])
        bg = add('observation','background-observation',[layout,mov,cam,pic])
        guards = [proof,join,perf,reaction,intent,cels,bg,'chapter']
        if fault=='missing-scope':guards.pop()
        if fault=='missing-return':guards.remove(cels)
        selected = [mov,cam,x,pic,pack]
        if fault=='selected-scope':
            guards.remove('chapter')
            selected.append('chapter')
        qi = add('request',RP.KIND,selected,guards,RP.WORKER,RP.MODE,
                 dict(id='request',kind=RP.KIND,path=RO.scoped('request',RP.PATH)))
        refs = dict(request=qi,layout=layout,physics=proof,stage=stage,tracks=tracks,
                    motion=mov,camera=cam,xsheet=x,picture=pic)
        refs = {key:PC.pin(m.d['artifacts'][i]) for key,i in refs.items()}
        refs['art'] = [PC.pin(m.d['artifacts'][art])]
        work = dict(format=PW.RULES,inputs=refs,production_release=False)
        wi = add('prop',PW.KIND,[qi,layout,proof,stage,tracks,art],
                 ['chapter'] if fault=='extra-global-guard' else [],PW.WORKER,PW.MODE,
                 PW.declaration('prop'),work)
    rec = {i:(m.file(i),a) for i,a in m.d['artifacts'].items()}
    return m,SimpleNamespace(project=project,root=ROOT),rec,wi,qi,work


class PropScope(unittest.TestCase):
    def test_exact_shot_audio_and_request_guard(self):
        for n,index in ((1,0),(2,0),(2,1)):
            with self.subTest(scenes=n,index=index),tempfile.TemporaryDirectory() as t:
                args = fixture(Path(t).resolve(),n,index)
                m,c,rec,wi,qi,work = args
                self.assertEqual({i for i in m._upstream(wi) if rec[i][1]['kind']=='plan-2'},
                                 {'plan'+str(k) for k in range(n)})
                pi,ci,roots,_,_ = PS._chapter(*args)
                self.assertEqual((pi,ci),('plan'+str(index),'chapter'))
                self.assertNotIn(ci,roots)
                self.assertTrue({'perf','returns','physics','observation','art'}<=set(roots))
                with self.assertRaises(PS.MA.Refused):
                    PS.source_plan_id(*args)

    def test_matched_foreign_edges_are_not_exempted(self):
        for fault in ('incomplete','wrong-audio','foreign-guard','wrong-shot','foreign-selected',
                      'hidden-global','extra-audio','hidden-runtime','missing-scope',
                      'missing-return','selected-scope','extra-global-guard'):
            with self.subTest(fault=fault),tempfile.TemporaryDirectory() as t:
                args = fixture(Path(t).resolve(),fault=fault)
                with self.assertRaises(ValueError):
                    PS._chapter(*args)

    def test_manifest_and_declarations_must_agree(self):
        with tempfile.TemporaryDirectory() as t:
            args = fixture(Path(t).resolve())
            m,c,rec,wi,qi,work = args
            for name in ('prop','request','chapter','intent0','plan0','move','cam'):
                changed = copy.deepcopy(c)
                next(st for st in changed.project['stages'] if st['id']==name)['run'][1]='foreign.py'
                with self.subTest(name=name),self.assertRaises(ValueError):
                    PS._chapter(m,changed,rec,wi,qi,work)
            swapped = copy.deepcopy(c)
            q = next(st for st in swapped.project['stages'] if st['id']==qi)
            q['guard_inputs'].remove('chapter')
            q['needs'].remove('chapter')
            with self.assertRaises(ValueError):
                PS._chapter(m,swapped,rec,wi,qi,work)
            stale = copy.deepcopy(work)
            stale['inputs']['motion']['version']+=1
            with self.assertRaises(ValueError):
                PS._chapter(m,c,rec,wi,qi,stale)
            stale = copy.deepcopy(rec)
            stale['plan0'][1]['version']+=1
            with self.assertRaises(ValueError):
                PS._chapter(m,c,stale,wi,qi,work)
            stale = dict(rec)
            stale['plan0'] = (rec['plan1'][0],rec['plan0'][1])
            with self.assertRaises(ValueError):
                PS._chapter(m,c,stale,wi,qi,work)
            with m._tx():
                m.d['artifacts']['plan1']['version']+=1
            with self.assertRaises(ValueError):
                PS._chapter(*args)

    def test_no_shared_boundary_for_ordinary_nonchapter_work(self):
        with tempfile.TemporaryDirectory() as t:
            home = Path(t).resolve()
            m = Manifest(home/'manifest.json',project='ordinary')
            with m._tx():
                for name,parents in [('one',[]),('two',[]),('single',['one']),('both',['one','two'])]:
                    f = home/(name+'.json')
                    f.write_text('{}')
                    m.register(name,PW.KIND if parents else 'plan-2',f.name,parents)
            rec = {i:(m.file(i),a) for i,a in m.d['artifacts'].items()}
            c = SimpleNamespace(project=dict(name=m.project,stages=[]))
            self.assertEqual(PS.source_plan_id(m,c,rec,'single',None,{}),'one')
            with self.assertRaises(PC.Hold):
                PS.source_plan_id(m,c,rec,'both',None,{})
            c.project['stages'] = [dict(id='one',run=['{py}',F.OP.WORKER,F.OP.MODE],
                                         makes=[F.OP.declaration('one')])]
            with self.assertRaises(PS.MA.Refused):
                PS.source_plan_id(m,c,rec,'single',None,{})


if __name__=='__main__':
    unittest.main(verbosity=2)
