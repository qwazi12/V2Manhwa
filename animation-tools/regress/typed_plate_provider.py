"""Inert graph checks only, no files, media, signatures or authority."""
from copy import deepcopy
from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT),str(ROOT/'studio'),str(ROOT/'regress')]
from studio import typed_plate_provider as P

C,PC,E = P.C,P.PC,P.E
RUN,DG = C.RUN,C.DG


def graph(project):
    return PC.project_structure(project,RUN.PL.POLICY,ROOT,ROOT)


def fixture(count=2):
    """Original controls with absent files, no actual actor or layout approval."""
    project = dict(name='plate-test',fps=[24,48,60],render_mode='ordinary-prop',
                   environment_mode='native-generated',stages=[])
    scope = dict(environment_mode=project['environment_mode'],render_mode=project['render_mode'],
                 bindings={'source':['story']},auxiliary=[])
    req = PC.requirements('typed-text','wordless',['actor'],project['fps'],
                          character_mode='native-generated',render_mode=project['render_mode'])
    def source(sid,dept,kind):
        path = str(ROOT/('absent-'+sid+'.json'))
        st = dict(id=sid,department=dept,kind=kind,files=[path],
                  assets={path:{'is':'inert source declaration','sha256':PC.digest(sid)}})
        project['stages'].append(st)
        return RUN.stage_artifact_ids(st,ROOT)[0]
    def declare(sid,mode,needs,inputs,**params):
        worker,department,makes = DG.declaration(mode,sid,dict(output_id=sid,**params))
        project['stages'].append(dict(id=sid,department=department,needs=needs,inputs=inputs,
            guard_inputs=[],run=['{py}',worker,mode],makes=makes,retries=0))
        scope['auxiliary'].append(sid)
    def inert(sid,kind,parent,i):
        project['stages'].append(dict(id=sid,department='background',needs=[parent],inputs=[i],
            run=['{py}','inert-test-only.py'],makes=[dict(id=sid,kind=kind,path=sid+'.json')]))
        scope['auxiliary'].append(sid)
    ref = source('story','intake','data')
    inert('normalized','story-source','story',ref)
    inert('work',C.EJ.KIND,'normalized','normalized')
    inert('partition-request',C.NEI.REQUEST,'work','work')
    for n in range(count):
        ii = 'intent-'+str(n)
        declare(ii,C.NEI.INTENT,['partition-request'],['partition-request'],partition=f'{n+1:064x}')
        declare('job-'+str(n),C.JOBS,['work',ii,'normalized','story'],
                ['work',ii,'normalized',ref],scoped=True)
    for key in P.TOOLS:
        root = P.PTI.ROOTS[key]
        source(root,*P.PTI.V.ROLES[key])
        q = P.PS._proof(key,[root],graph(project)[1])
        project = DG.extend(project,[q],ROOT)['project']
        scope['bindings'][key+'-input'] = [root]
        scope['bindings'][key] = [q['id']]
    return project,scope,req


def checked(project,scope,req):
    g = graph(project)
    bound = P.context(project,scope,req,g,ROOT,scope['bindings'])
    E._validate(req,bound,g,ROOT,scope)
    return g,bound


def advance(project,scope,req):
    g,bound = checked(project,scope,req)
    batch = P._next(project,ROOT,g,scope,req,bound,P.jobs(g),manifest=None)
    if not batch:
        return project,scope,[]
    updated = DG.extend(project,batch,ROOT)['project']
    current = dict(scope,auxiliary=scope['auxiliary']+[q['id'] for q in batch])
    return updated,current,batch


class Tests(unittest.TestCase):
    def test_two_partitions_need_distinct_declarations_at_every_step(self):
        p,s,r = fixture()
        original = deepcopy(s['bindings'])
        issued = []
        for n in range(2):
            for kind in (P.PRQ.KIND,*E.KINDS):
                p,s,batch = advance(p,s,r)
                q, = batch
                st = p['stages'][-1]
                self.assertEqual(st['id'],q['id'])
                self.assertEqual(s['bindings'],original)
                self.assertEqual(st['makes'][0]['kind'],kind)
                self.assertFalse(RUN.media_stage(st))
                self.assertFalse(st.get('diagnostic'))
                if kind==P.PRQ.KIND:
                    issued.append(q['id'])
                    self.assertEqual(st['inputs'][:3],['job-'+str(n),'work','intent-'+str(n)])
                    self.assertEqual(st['guard_inputs'],sorted(original[k][0] for k in P.TOOLS))
                else:
                    self.assertEqual(st['makes'][0]['request_role'],P.ROLE)
                self.assertEqual(P.prefix(graph(p)),
                                 (['job-0','job-1'],issued,n+int(kind==E.PBS.SETTLEMENT)))
        self.assertEqual(advance(p,s,r)[2],[])
        self.assertNotIn(P.AUTH,s['bindings'])

    def test_fresh_position_before_each_live_request(self):
        P.live_partition(['single'])
        for jobs in ([],['a','b'],['a','a']):
            with self.assertRaisesRegex(ValueError,'fresh journal position'):
                P.live_partition(jobs)
        quote = dict(position=dict(store_head=PC.digest('current')))
        P._position(quote,PC.digest('current'))
        for head in (PC.digest('stale'),None,''):
            with self.assertRaises(ValueError):
                P._position(quote,head)
        p,s,r = fixture()
        for _ in range(1+len(E.KINDS)):
            p,s,_ = advance(p,s,r)
        g,bound = checked(p,s,r)
        # The whole first chain of declarations still cannot authorize job two.
        with self.assertRaisesRegex(ValueError,'current independent partition records'):
            P._next(p,ROOT,g,s,r,bound,P.jobs(g),manifest=object())
        with self.assertRaisesRegex(ValueError,'independently authorized current stage'):
            P._decision(None,p,g,r,bound,{},{})

    def test_missing_swapped_repeated_or_guard_only(self):
        p,s,r = fixture()
        for _ in range(2+len(E.KINDS)):
            p,s,_ = advance(p,s,r)
        # Complete first chain, second request only. Removing any predecessor
        # must prevent the second request from becoming the active partition.
        start = len(p['stages'])-2-len(E.KINDS)
        def reject(bad):
            with self.assertRaises((ValueError,KeyError,RUN.Invalid)):
                checked(bad,s,r)
        for index in range(start,len(p['stages'])-1):
            bad = deepcopy(p)
            bad['stages'].pop(index)
            reject(bad)
        bad = deepcopy(p)
        bad['stages'].insert(start+1,bad['stages'].pop())
        reject(bad)
        bad = deepcopy(p)
        rows = bad['stages']
        rows[start],rows[-1] = rows[-1],rows[start]
        reject(bad)
        bad = deepcopy(p)
        a,b = bad['stages'][start],bad['stages'][-1]
        b['inputs'],b['needs'] = a['inputs'],a['needs']
        reject(bad)
        bad = deepcopy(p)
        q = bad['stages'][-1]
        q['guard_inputs'] = sorted([*q['guard_inputs'],q['inputs'].pop(2)])
        reject(bad)
        bad = deepcopy(p)
        q = bad['stages'][-1]
        q['inputs'][-1],q['guard_inputs'][0] = q['guard_inputs'][0],q['inputs'][-1]
        reject(bad)
        bad = deepcopy(p)
        next(st for st in bad['stages'] if st['id']=='intent-1')['makes'][0]['partition']=f'{1:064x}'
        reject(bad)
        for _ in range(2):
            p,s,_ = advance(p,s,r)
        bad = deepcopy(p)
        bad['stages'][-2:] = reversed(bad['stages'][-2:])
        reject(bad)
        bad = deepcopy(p)
        bad['stages'].pop(-2)
        reject(bad)
        bad = deepcopy(p)
        bad['stages'][-1]['retries'] = 1
        reject(bad)
        bad = deepcopy(p)
        bad['stages'][-1]['needs'] = bad['stages'][-1]['inputs'] = [p['stages'][start]['id']]
        reject(bad)

    def test_single_partition_pin_and_complete_exact_selection(self):
        p,s,r = fixture(1)
        p,s,batch = advance(p,s,r)
        self.assertEqual(checked(p,s,r)[1][P.ROLE],[batch[0]['id']])
        pin = dict(id='job-0',kind=C.DD.JOB_KIND,version=1,fp=PC.digest(1),sha256=PC.digest(2))
        doc = dict(authority=C.EP.AUTHORITY,
                   jobs=[dict(id=k,environment_art=True) for k in ('a','b')])
        body = dict(job_set=pin,jobs=['a','b'])
        self.assertEqual(P._identity(body,pin,doc),['a','b'])
        for bad in ([],['a'],['a','a'],['b','a'],['a','foreign']):
            with self.assertRaises(ValueError):
                P._identity(dict(body,jobs=bad),pin,doc)
        with self.assertRaises(ValueError):
            P._identity(body,dict(pin,version=2),doc)
        with self.assertRaises(ValueError):
            P._identity(body,pin,dict(doc,authority='foreign'))


if __name__=='__main__':
    unittest.main(verbosity=2)
