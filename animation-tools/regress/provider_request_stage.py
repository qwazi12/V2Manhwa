"""Static project declarations and refusal cases only.

Absent source names are never opened. No media, provider, credentials, signing,
manifest, journal, activation or worker execution is used by these controls.
"""
from copy import deepcopy
from pathlib import Path
from types import SimpleNamespace
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT),str(ROOT/'studio'),str(ROOT/'character'),str(ROOT/'regress')]
import gateset as GS
from studio import department_graph as DG, production_contract as PC, run as RUN, receipt_binding as RB
from studio import provider_request_stage as S
from assets import design_adoption as DA

ROLE = 'design-provider-request@actor'
ROLES = (ROLE,'component-provider-request@actor','environment-provider-request','art-provider-request')
V = S.V


def fixture(role=ROLE):
    """One approved-shape metadata declaration, no actual files or approval evidence."""
    profile = S.profile(role)
    stages = []
    def source(name,dept,kind):
        f = 'absent-'+name
        st = dict(id=name,kind=kind,department=dept,files=[f],
                  assets={f:{'is':'absent metadata test declaration','sha256':PC.digest(name)}})
        stages.append(st)
        return RUN.stage_artifact_ids(st,ROOT)[0]
    intent = source('intent','intake','data')
    # Only the outer job and tool declarations are under test. The ordinary
    # runner still needs genuine departments, signed sources and receipt trees.
    modes = ('design-jobs',) if role.startswith('design-') else (
        ('c2-sheet-approved','canonical-skeleton','character-sheet-recipe') if role.startswith('component-')
        else ())
    parents = []
    for n,mode in enumerate(modes):
        sid = 'parent-'+str(n)
        worker,dept,makes = DG.declaration(mode,sid,dict(output_id=sid))
        stages.append(dict(id=sid,department=dept,needs=['intent'],inputs=[intent],guard_inputs=[],
                           makes=makes,run=['{py}',worker,mode]))
        parents.append(sid)
    if not parents:
        raise ValueError('fixture only supplies design or component declarations')
    worker,dept,makes = DG.declaration('design-art-jobs','job',dict(output_id='job'))
    stages.append(dict(id='job',department=dept,needs=[*parents,'intent'],inputs=[*parents,intent],
                       guard_inputs=[],makes=makes,run=['{py}',worker,'design-art-jobs']))
    bound = {profile.job:['job']}
    for n,key in enumerate(profile.tools):
        d,k = V.ROLES[key]
        src,sid = 'original-'+str(n),'proof-'+str(n)
        i = source(src,d,k)
        stages.append(dict(id=sid,department=d,needs=[src],inputs=[i],guard_inputs=[],
                           run=['{py}',V.WORKER,V.MODE],makes=[V.declaration(sid,key)]))
        bound[key+'-input'],bound[key] = [src],[sid]
    project = dict(name='metadata',fps=[24,48,60],stages=stages)
    req = PC.requirements('typed-text','wordless',['actor'],project['fps'],character_mode='native-generated')
    graph = PC.project_structure(project,RUN.PL.POLICY,ROOT,ROOT)
    return project,S.proposal(role,req,bound,graph,output_id='request')


def pin(i,kind):
    return dict(id=i,kind=kind,version=1,fp=PC.digest([i]),sha256=PC.digest([i,kind]))


class Tests(unittest.TestCase):
    def test_roles_and_gates(self):
        req = PC.requirements('typed-text','wordless',['actor'],[24,48,60],character_mode='native-generated')
        self.assertIn('jobs',RUN.CODE_GUARD_MODES)
        self.assertIs(GS.routed(S.KIND,'source-record')[0],S.PSR.request_gate)
        self.assertIs(GS.routed(S.KIND,S.GATE)[0],S.gate)
        self.assertEqual(RUN.PL.POLICY['gates'][S.KIND]['source-record'],S.PSR.RULES)
        self.assertEqual(RUN.PL.POLICY['gates'][S.KIND][S.GATE],S.RULES)
        for role in ROLES:
            p = S.profile(role)
            self.assertEqual(set(req[role].guard_direct),set(p.tools))
            self.assertEqual(req[role].workers,(S.WORKER,))
            self.assertEqual(PC.expected_coordinator(role),S.MODE)
            self.assertTrue({k+'-input' for k in p.tools}<=set(req[role].direct))
            self.assertIn(p.job,req[role].direct+req[role].any_direct)
            self.assertEqual(p.department,req[role].department)
            self.assertEqual(DG.declaration(S.MODE,'request',dict(output_id='request',role=role)),
                             (S.WORKER,p.department,[S.declaration('request',role)]))
        self.assertEqual(S.profile(ROLES[2]).tools,('art-provider-executable','art-provider-config',
                           'environment-tool-provider-command','environment-tool-provider-model'))
        for bad in ('design-provider-request','component-provider-request@','art-provider-request@actor',
                    'environment-provider-request@actor','design-provider-request@actor@other','other'):
            with self.assertRaises(ValueError):S.declaration('request',bad)

    def test_closed_declarations(self):
        for role in ROLES[:2]:
            p,q = fixture(role)
            before = deepcopy(p)
            doc = DG.extend(p,[q],ROOT)['project']
            self.assertEqual(p,before)
            st = doc['stages'][-1]
            self.assertEqual(RUN.coordinator_mode(st),S.MODE)
            self.assertFalse(RUN.media_stage(st))
            self.assertIn(S.MODE,RUN.CODE_GUARD_MODES)
            self.assertEqual(RUN.coordinator_execution(S.MODE),'in-process-metadata')
            graph = PC.project_structure(doc,RUN.PL.POLICY,ROOT,ROOT)
            by,out,_,_,selected,guards = graph
            originals = [out['original-'+str(n)][0]['id'] for n in range(4)]
            self.assertEqual(list(selected['request']),['job',*selected['job'],*originals])
            self.assertEqual(set(guards['request']),{'proof-'+str(n) for n in range(4)})
            self.assertTrue(S.validate_inputs(st,by,selected['request'],ROOT))
            bound = {S.profile(role).job:['job']}
            for n,key in enumerate(S.profile(role).tools):
                bound[key] = ['proof-'+str(n)]
                bound[key+'-input'] = ['original-'+str(n)]
            req = PC.requirements('typed-text','wordless',['actor'],p['fps'],character_mode='native-generated')
            self.assertTrue(S.validate_binding(role,st,req,bound,graph,ROOT))
            from studio import provider_stage_requests as PS
            base=PC.project_structure(p,RUN.PL.POLICY,ROOT,ROOT)
            row,=PS.enrich(p,dict(bindings=bound),req,base,[dict(role=role)],home=ROOT)
            self.assertEqual(row['status'],'DECLARATION_SET_READY_NOT_APPROVED')
            self.assertEqual(row['proposals'][0]['inputs'],q['inputs'])
            self.assertFalse(row['provider_authorized'] or row['execution_authorized'])
            self.assertTrue(list(PS.request_faults(req,bound,graph,ROOT)))
            self.assertFalse(list(PS.request_faults(req,dict(bound,**{role:['request']}),graph,ROOT)))
            bound[S.profile(role).tools[0]] = ['proof-3']
            with self.assertRaises(ValueError):S.validate_binding(role,st,req,bound,graph,ROOT)

    def test_wrong_parent_refused(self):
        project,q = fixture()
        for changes in (dict(inputs=q['inputs'][1:]),dict(inputs=q['inputs'][:1]+q['inputs'][2:]),
                        dict(inputs=[q['inputs'][0],*reversed(q['inputs'][1:3]),*q['inputs'][3:]]),
                        dict(inputs=q['inputs']+['proof-0']),dict(needs=q['needs'][:-1]),
                        dict(params=dict(q['params'],role=ROLES[1])),
                        dict(params=dict(q['params'],quote_micro=0))):
            with self.subTest(changes=changes), self.assertRaises(ValueError):
                DG.extend(project,[dict(q,**changes)],ROOT)
        first = DG.extend(project,[q],ROOT)['project']
        repeated = dict(q,id='again',params=dict(q['params'],output_id='again'))
        with self.assertRaises(ValueError):DG.extend(first,[repeated],ROOT)
        for role,mode,valid in (
            (ROLES[2],'design-art-jobs',['environment-art-work-orders','environment-art-dispatch-intent','data']),
            (ROLES[3],'jobs',['motion','camera','xsheet','picture-plan','shot-plan','data'])):
            S._job_profile(role,mode,valid)
            for bad in (valid[:-1],valid[1:],valid+['code'],valid+[V.KIND]):
                with self.assertRaises(ValueError):S._job_profile(role,mode,bad)

    def test_substituted_guards_refused(self):
        for change in ('foreign','selected','missing','duplicate','wrong-role','draft','swapped'):
            project,q = fixture()
            by = {st['id']:st for st in project['stages']}
            a = by['proof-0']
            if change=='foreign':
                a['makes'][0] = V.declaration('proof-0','art-provider-executable')
            elif change=='selected':
                q['inputs'][-4] = a['id']
            elif change=='missing':
                q['needs'].remove('proof-2')
            elif change=='duplicate':
                project['stages'].append(dict(a,id='copy',makes=[V.declaration('copy',a['makes'][0]['role'])]))
            elif change=='wrong-role':
                by['proof-1']['makes'][0]['role'] = a['makes'][0]['role']
            elif change=='draft':
                by['original-0']['diagnostic'] = True
            else:
                a['needs'],a['inputs'] = ['original-1'],by['proof-1']['inputs']
            with self.subTest(change=change), self.assertRaises(ValueError):
                DG.extend(project,[q],ROOT)

    def test_subject_swap_refused(self):
        entity = 'source-entity'
        subject = dict(kind='character',canonical_entity=entity,source_entity='actor',
                       asset_actor=DA.stable_actor(entity))
        p = dict(character_order_scope=dict(actors={'actor':dict(subject=subject)}))
        j = dict(id='item',subject=dict(plan_subject='actor',kind='character',canonical_entity=entity))
        S._subject(ROLE,p,dict(jobs=[j]),['item'])
        for patch in (dict(plan_subject='other'),dict(canonical_entity='different'),dict(kind='prop')):
            with self.assertRaises(ValueError):
                S._subject(ROLE,p,dict(jobs=[dict(j,subject=dict(j['subject'],**patch))]),['item'])
        component = dict(j,independent_component_art=True,subject=dict(kind='character',canonical_entity=entity,
                                                                        actor=subject['asset_actor']))
        S._subject(ROLES[1],p,dict(jobs=[component]),['item'])
        component['subject']['actor'] = 'actor'
        with self.assertRaises(ValueError):S._subject(ROLES[1],p,dict(jobs=[component]),['item'])

    def test_receipt_replay(self):
        project,q = fixture()
        doc = DG.extend(project,[q],ROOT)['project']
        st = doc['stages'][-1]
        o, = st['makes']
        graph = PC.project_structure(doc,RUN.PL.POLICY,ROOT,ROOT)
        inputs = [pin(i,v['kind']) for i,(_,v) in graph[4]['request'].items()]
        guards = [pin(i,V.KIND) for i in st['guard_inputs']]+[pin('src:'+S.WORKER,'code')]
        h,d = PC.digest('request bytes'),PC.digest('decision')
        files = {o['path']:dict(sha256=h,bytes=1)}
        proof = S._receipt(o,h,d,inputs,guards)
        ordered = sorted(inputs,key=lambda x:x['id'])
        self.assertTrue(S.receipt_matches(st,proof,files,ordered,guards))
        self.assertTrue(RB.floor(st,proof,files,ordered,guards))
        for changes in (dict(provider_authorized=True),dict(production_release=0),dict(extra=True),
                        dict(output=dict(proof['output'],role=ROLES[1])),dict(input_sha256=None),
                        dict(selected=ordered),dict(guards=guards[1:])):
            self.assertFalse(S.receipt_matches(st,dict(proof,**changes),files,ordered,guards))
        wrong_kind = [dict(guards[0],kind='data'),*guards[1:]]
        for wrong in (guards[1:],guards[:-1],wrong_kind,guards+[guards[0]]):
            self.assertFalse(S.receipt_matches(st,S._receipt(o,h,d,inputs,wrong),files,ordered,wrong))
        stale = deepcopy(inputs)
        stale[0]['version'] += 1
        self.assertFalse(S.receipt_matches(st,proof,files,stale,guards))

    def test_changed_request_bytes_refused(self):
        q = dict(ordinal=1,timeout_ms=8,quote_micro=9,credit_units=0,quota_units=1)
        raw = S.G.canon(q)
        h = S.G.sha(raw)
        proof = S._receipt(S.declaration('request',ROLE),h,PC.digest('item'),[],[])
        S._check_replay(raw,raw,proof,deepcopy(proof))
        for key in q:
            with self.subTest(key=key), self.assertRaises(ValueError):
                S._check_replay(raw,S.G.canon(dict(q,**{key:q[key]+1})),proof,proof)
        with self.assertRaises(ValueError):
            S._check_replay(raw,raw+b'\n',proof,proof)
        with self.assertRaises(ValueError):
            S._check_replay(raw,raw,proof,dict(proof,input_sha256=PC.digest('other decision')))

    def test_unverified_request_refused(self):
        project,q = fixture()
        doc = DG.extend(project,[q],ROOT)['project']
        st = doc['stages'][-1]
        o, = st['makes']
        result = S.stage(None,ROOT,{},[],[],None,o,mode=S.MODE)
        self.assertIs(result['provider_authorized'],False)
        self.assertIs(result['production_release'],False)
        self.assertNotIn('output',result)
        with self.assertRaises(ValueError):S.stage(None,ROOT,{},[],[],ROOT,o,mode=S.MODE,code_only=True)
        a = dict(pin(o['id'],S.KIND),parents=[dict(id=i) for i in st['inputs']],
                 guard_parents=[dict(id=i) for i in st['guard_inputs']])
        m = SimpleNamespace(d={'artifacts':{o['id']:a}},file=lambda i:ROOT)
        with self.assertRaises(ValueError):S.verified(m,doc,o['id'])
        c = SimpleNamespace(m=m,id=o['id'],root=ROOT,project=doc,file=ROOT)
        row, = S.gate(c)
        self.assertEqual((row['rule'],row['verdict'],row['missing_units']),('PRQ-01','FAIL',[o['id']]))


if __name__=='__main__':
    unittest.main()
