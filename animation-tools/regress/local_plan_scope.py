"""Local chapter ancestry using temporary registered JSON metadata only.

These records represent graph links, never source authority, worker results,
physical evidence or approvals. The public check must still deny access.
"""
import copy
from pathlib import Path
import sys
import tempfile
import unittest
from types import SimpleNamespace

ROOT=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(ROOT/'studio'),str(ROOT)]
from manifest import Manifest
from world import source_proof as SP
from studio import chapter_global_source_scope as C, scene_ordinary_plan as OP
from studio import media_authority as MA, role_output as RO
from finish import chapter_local_audio_intent as L, native_picture_record as NP


def fixture(home,n=2,fault=None):
    m=Manifest(home/'manifest.json',project='local-scope')
    stages=[];source_stages={}
    def source(name,kind):
        p=home/(name+'.json')
        p.write_text('{}')
        key='audio-intent:'+name if kind=='audio-intent' else 'src:'+p.name
        source_stages[key]='given-'+name
        stages.append(dict(id=source_stages[key],kind=kind,files=[str(p)]))
        m.register(key,kind,p.name)
        return key

    def add(i,parents,run,o,guards=(),implicit=False):
        st=dict(id=i,run=run,makes=[o],needs=[source_stages.get(j,j) for j in [*parents,*guards]])
        if not implicit:st['inputs']=list(parents)
        if guards:st['guard_inputs']=list(guards)
        stages.append(st)
        f=Path('.store')/i/'inert'/o['path']
        (home/f).parent.mkdir(parents=True,exist_ok=True)
        (home/f).write_text('{}')
        m.register(i,o['kind'],str(f),parents,guard_parents=list(guards))
        return i

    def base(i,k,parents):
        # Inert stand-ins for roles outside the graph selector under test.
        return add(i,parents,['{py}','studio/project_factory.py','adopt'],
                   dict(id=i,kind=k,path=i+'.json'))

    def stage(module,mode,i,parents):
        output=module.declaration(i) if module in (C,C.M,L) else module.declaration(mode,i)
        return add(i,parents,['{py}',module.WORKER,mode],output)

    with m._tx():
        given=source('original','audio-intent')
        raw=source('packet','data')
        for i,k in (('work',C.M.C.WORK),('actor',C.M.A.BIND),('env',C.M.E.BIND),
                    ('rig','skeleton'),('joint','articulation')):
            base(i,k,[raw])
        metric=stage(C.M,C.M.MODE,'metric',['work','actor','env'])
        shared=[metric]
        for j in range(n):
            k=str(j)
            item=base('metric-return'+k,C.LM.RETURN,[metric])
            rev=stage(C.RT,C.RT.REVIEW,'review'+k,[item])
            rt=stage(C.RT,C.RT.PLAN,'runtime'+k,[rev])
            pi=stage(C.OP,C.OP.PLAN,'plan'+k,[rt])
            shared.extend([rt,pi])
        ci=stage(C,C.MODE,'chapter',shared[:-2] if fault=='incomplete' else shared)
        for j in range(n):
            k=str(j)
            pi='plan'+k
            local='plan1' if j==0 and fault=='wrong-audio' else pi
            ai=stage(L,L.MODE,'intent'+k,[ci,local,given])
            st=base('stage'+k,'stage',[pi])
            mo=base('motion'+k,'motion',[pi,st,'rig'])
            cam=base('camera'+k,'camera',[mo])
            shot='shot'+k
            add(shot,[pi,st,mo,ai],['{py}','finish/shot_plan.py','--inputs','{inputs}',
                '--output','{stage}','--output-id',shot],dict(id=shot,kind='shot-plan',
                path=RO.scoped(shot,'shots.json')),implicit=True)
            for i,mode in zip(('exposure'+k,'picture'+k),NP.MODES):
                exposure=mode==NP.MODES[0]
                chosen=[pi,mo,shot] if exposure else [mo,cam,'exposure'+k,'rig']
                guards=[] if exposure else ['joint']
                if j==0 and not exposure:
                    if fault=='foreign-parent':chosen.append('plan1')
                    if fault=='foreign-guard':guards.append('plan1')
                    if fault=='runtime-guard':guards.append('runtime1')
                    if fault=='direct-global':chosen.append(ci)
                    if fault=='global-guard':guards.append(ci)
                add(i,chosen,['{py}',NP.WORKER,'--mode',mode,'--inputs','{inputs}',
                    '--output','{stage}','--output-id',i],NP.declaration(mode,i,True),guards,exposure)
    return m,dict(name=m.project,stages=stages)


class Tests(unittest.TestCase):
    def test_only_exact_audio_boundary_is_shared(self):
        for count in (1,2):
            with tempfile.TemporaryDirectory() as t:
                m,p=fixture(Path(t).resolve(),count)
                for j in range(count):
                    k=str(j)
                    self.assertEqual({i for i in m._upstream('picture'+k) if i.startswith('plan')},
                                     {'plan'+str(z) for z in range(count)})
                    self.assertEqual(SP._chapter_local_scope(m,p,['picture'+k]),
                                     ('plan'+k,{('intent'+k,'chapter')}))
                    self.assertEqual(SP._chapter_local_scope(m,p,['motion'+k]),('plan'+k,set()))
                    with self.assertRaises(MA.Refused):
                        SP.require_local_scope(m,p,['picture'+k])
                with self.assertRaises(ValueError):
                    SP._chapter_local_scope(m,p,['chapter'])
                if count>1:
                    with self.assertRaises(ValueError):
                        SP._chapter_local_scope(m,p,['picture0','picture1'])

    def test_matched_extra_parents_and_guards_are_not_local(self):
        for fault in ('foreign-parent','foreign-guard','runtime-guard','global-guard',
                      'direct-global','incomplete','wrong-audio'):
            with self.subTest(fault=fault), tempfile.TemporaryDirectory() as t:
                m,p=fixture(Path(t).resolve(),fault=fault)
                with self.assertRaises(ValueError):
                    SP._chapter_local_scope(m,p,['picture0'])

    def test_foreign_or_missing_declarations_and_stale_manifest(self):
        with tempfile.TemporaryDirectory() as t:
            m,p=fixture(Path(t).resolve())
            for target in ('intent0','chapter','plan0','runtime0','review1','metric'):
                q=copy.deepcopy(p)
                next(s for s in q['stages'] if s['id']==target)['run'][1]='foreign.py'
                with self.subTest(foreign=target), self.assertRaises(ValueError):
                    SP._chapter_local_scope(m,q,['picture0'])
            for target in ('plan1','review1','exposure0','joint','given-original'):
                q=dict(p,stages=[s for s in p['stages'] if s['id']!=target])
                with self.subTest(missing=target), self.assertRaises(ValueError):
                    SP._chapter_local_scope(m,q,['picture0'])
            for fault in ('lost-guard','stale-guard','foreign-authority','wrong-project'):
                q=copy.deepcopy(p)
                by={s['id']:s for s in q['stages']}
                if fault=='lost-guard':
                    by['picture0']['needs'].remove('joint')
                    by['picture0'].pop('guard_inputs')
                elif fault=='stale-guard':
                    by['picture0']['guard_inputs']=['plan1']
                elif fault=='foreign-authority':
                    by['chapter']['makes'][0]['path']=RO.scoped('alias',C.KIND+'.json')
                else:
                    q['name']='unrelated'
                with self.subTest(change=fault), self.assertRaises(ValueError):
                    SP._chapter_local_scope(m,q,['picture0'])
            with self.assertRaises(MA.Refused):
                SP.require_local_scope(SimpleNamespace(d=m.d),p,['picture0'])
            stale=Manifest(m.path,project=m.project)
            with m._tx():
                m.d['artifacts']['plan1']['version']+=1
            with self.assertRaises(ValueError):
                SP._chapter_local_scope(stale,p,['picture0'])
            with self.assertRaises(ValueError):
                SP._chapter_local_scope(m,p,['picture0'])

    def test_legacy_and_typed_do_not_gain_a_shared_boundary(self):
        with tempfile.TemporaryDirectory() as t:
            m=Manifest(Path(t).resolve()/'manifest.json',project='typed')
            m.save()
            SP.require_local_scope(m,dict(name=m.project,stages=[]),['legacy'])
            stages=[dict(id=i,run=['{py}',OP.WORKER,OP.MODE],makes=[OP.declaration(i)])
                    for i in ('one','two')]
            p=dict(name=m.project,stages=stages)
            with self.assertRaises(MA.Refused):
                SP.require_local_scope(m,p,['one'])
            with self.assertRaises(SP.Invalid):
                SP.require_local_scope(m,p,['one','two'])


if __name__=='__main__':
    unittest.main()
