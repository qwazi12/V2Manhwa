"""In-memory declarations and refusal cases. No real tools, provider data,
signatures, grants, machine witnesses, media, or executable stage runs.
"""
from copy import deepcopy
from pathlib import Path
import sys
from types import SimpleNamespace
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT),str(ROOT/'studio'),str(ROOT/'character'),str(ROOT/'regress')]
import gateset as GS
from studio import department_graph as DG, production_contract as PC, run as RUN
from studio import provider_tool_validation as V, receipt_binding as RB

ROLE = 'design-tool-provider-command'


def declarations(role=ROLE):
    department,kind = V.ROLES[role]
    name = 'absent-tool-declaration'
    src = dict(id='original',department=department,kind=kind,files=[name],
               assets={name:{'is':'declaration only','sha256':PC.digest([role])}})
    q = dict(id='validate',mode=V.MODE,needs=[src['id']],inputs=[kind+':'+name],
             params=dict(output_id='proof',role=role))
    worker,dept,makes = V.dg_declaration(q['mode'],q['id'],q['params'])
    st = dict(id=q['id'],department=dept,needs=q['needs'],inputs=q['inputs'],guard_inputs=[],
              run=['{py}',worker,q['mode']],makes=makes,retries=0)
    return src,q,st


def pin(i,kind):
    return dict(id=i,kind=kind,version=1,fp=PC.digest(['pin',i]),sha256=PC.digest(['bytes',i]))


class ToolValidation(unittest.TestCase):
    def test_declarations_preserve_original(self):
        roles = {prefix+k for prefix in ('design-tool-','art-') for k in V.PDR.TOOL}
        roles.update(('environment-tool-provider-command','environment-tool-provider-model'))
        self.assertEqual(set(V.ROLES),roles)
        self.assertIn(V.MODE,RUN.CODE_GUARD_MODES)
        self.assertEqual(RUN.coordinator_execution(V.MODE),'in-process-metadata')
        self.assertIn(V.KIND,RUN.PL.POLICY['internal'])
        self.assertNotIn(V.KIND,RUN.PL.POLICY['given'])
        self.assertNotIn(V.KIND,RUN.PL.POLICY['raw'])
        self.assertEqual(RUN.PL.POLICY['gates'][V.KIND][V.GATE],V.RULES)
        self.assertIs(GS.routed(V.KIND,V.GATE)[0],V.gate)
        for role in sorted(roles):
            with self.subTest(role=role):
                src,q,st = declarations(role)
                self.assertIn(src['kind'],RUN.PL.POLICY['given'])
                self.assertIs(GS.routed(src['kind'],'source-record')[0],V.PDR.source)
                project = dict(name='metadata',fps=[24],stages=[src])
                doc = DG.extend(project,[q],ROOT)['project']
                self.assertEqual(doc['stages'],[src,st])
                self.assertEqual(project['stages'],[src])
                self.assertEqual(RUN.coordinator_mode(st),V.MODE)
                self.assertFalse(RUN.media_stage(st))
                by,out,_,_,selected,guards = PC.project_structure(doc,RUN.PL.POLICY,ROOT,ROOT)
                self.assertTrue(V.validate_inputs(st,by,selected[st['id']],ROOT))
                self.assertEqual(list(selected[st['id']]),q['inputs'])
                self.assertFalse(guards[st['id']])
                self.assertTrue(out[src['id']][0]['source'])
                self.assertEqual(out[st['id']][0]['kind'],V.KIND)
                self.assertNotIn('source',out[st['id']][0])

    def test_wrong_source_refused(self):
        src,q,st = declarations()
        f, = src['files']
        for changes in (dict(kind='provider-model'),dict(department='drawing'),dict(diagnostic=True),
                        dict(assets={}),dict(assets={f:{'is':'absent','sha256':'broken'}}),
                        dict(files=[f,'extra']),dict(needs=['earlier']),dict(inputs=[]),
                        dict(run=st['run']),dict(id='other')):
            with self.subTest(changes=changes), self.assertRaises(ValueError):
                V.validate_inputs(st,[dict(src,**changes)],st['inputs'],ROOT)
        for extra in (dict(src),dict(src,id='copy'),dict(src,id='alias',files=['subdir/'+f])):
            with self.assertRaises(ValueError):
                V.validate_inputs(st,[src,extra],st['inputs'],ROOT)
        for chosen in ([],['proof'],st['inputs']*2,['provider-command:wrong'],['provider-model:'+f]):
            with self.assertRaises(ValueError):
                V.validate_inputs(st,[src],chosen,ROOT)
        with self.assertRaises(ValueError):
            DG.extend(dict(name='metadata',stages=[dict(src,department='drawing')]),[q],ROOT)

    def test_wrong_stage_refused(self):
        src,q,st = declarations()
        o, = st['makes']
        for change in (dict(diagnostic=True),dict(cwd='other'),dict(department='background'),
                       dict(guard_inputs=st['inputs']),dict(needs=[]),dict(needs=['original','other']),
                       dict(run=st['run']+['extra']),dict(makes=[o,o]),dict(makes=[dict(o,kind=src['kind'])]),
                       dict(makes=[dict(o,path='elsewhere.json')]),dict(makes=[dict(o,role='art-provider-command')]),
                       dict(inputs=['provider-model:wrong']),dict(inputs=[],guard_inputs=st['inputs'])):
            with self.subTest(change=change), self.assertRaises(ValueError):
                V.validate_inputs(dict(st,**change),[src],st['inputs'],ROOT)
        for params in (dict(q['params'],role='design-tool-provider-auth-attestation'),
                       dict(q['params'],role='environment-tool-provider-config'),
                       dict(q['params'],output_id='../wrong'),dict(q['params'],allow=True),dict(output_id='proof')):
            with self.assertRaises(ValueError):
                V.dg_declaration(V.MODE,st['id'],params)

    def test_missing_witness_refused(self):
        src,_,st = declarations()
        i, = st['inputs']
        a = pin(i,src['kind'])
        unresolved = dict(rule='PDR-01',verdict='NEEDS REVIEW',evidence={})
        for rows in (None,[],[None],[{}],[unresolved],[unresolved,unresolved],
                     [dict(unresolved,verdict='FAIL')]):
            with self.assertRaises(ValueError):
                V._witness(a,rows)
        # A structural stand-in has neither a registered manifest nor a witness.
        o, = st['makes']
        proof = dict(pin(o['id'],V.KIND),parents=[a],guard_parents=[])
        m = SimpleNamespace(d={'artifacts':{o['id']:proof,i:a}})
        c = SimpleNamespace(m=m,id=o['id'],root=ROOT,project=dict(name='metadata',stages=[src,st]))
        row, = V.gate(c)
        self.assertEqual((row['rule'],row['verdict']),('PTV-01','FAIL'))
        self.assertEqual(row['missing_units'],[o['id']])
        self.assertEqual(row['units'],[])

    def test_substituted_receipt_refused(self):
        src,_,st = declarations()
        o, = st['makes']
        h = PC.digest('structural metadata only')
        files = {o['path']:dict(sha256=h,bytes=1)}
        inputs = [pin(st['inputs'][0],src['kind'])]
        guards = [pin('src:'+V.WORKER,'code'),pin('src:studio/role_output.py','code')]
        # Structural receipt comparison only. No receipt is registered or witnessed.
        w = V._receipt(o,h,inputs,guards)
        self.assertTrue(V.receipt_matches(st,w,files,inputs,guards))
        self.assertTrue(RB.floor(st,w,files,inputs,guards))
        for change in (dict(output=dict(w['output'],role='art-provider-command')),
                       dict(output=dict(w['output'],sha256=PC.digest('wrong'))),
                       dict(provider_authorized=True),dict(production_release=0),dict(guards=[]),
                       dict(selected=[]),dict(mode='other'),dict(extra=True)):
            with self.subTest(change=change):
                self.assertFalse(V.receipt_matches(st,dict(w,**change),files,inputs,guards))
        stale = deepcopy(w)
        stale['selected'][0]['version'] += 1
        self.assertFalse(V.receipt_matches(st,stale,files,inputs,guards))
        self.assertFalse(V.receipt_matches(st,w,dict(files,other={}),inputs,guards))
        for xs,gs in (([],guards),(inputs,[]),(inputs,guards[1:]),(inputs,guards*2),
                      ([dict(inputs[0],version=True)],guards),([dict(inputs[0],kind='provider-config')],guards),
                      (inputs,[*guards,pin('src:bad','data')])):
            changed = V._receipt(o,h,xs,gs)
            self.assertFalse(V.receipt_matches(st,changed,files,xs,gs))

    def test_preview_has_no_authority(self):
        _,_,st = declarations()
        o, = st['makes']
        result = V.stage(None,ROOT,{},[],[],None,o,mode=V.MODE)
        self.assertIs(result['provider_authorized'],False)
        self.assertIs(result['production_release'],False)
        self.assertNotIn('output',result)
        with self.assertRaises(ValueError):
            V.stage(None,ROOT,{},[],[],ROOT,o,mode=V.MODE,code_only=True)


if __name__=='__main__':
    unittest.main()
