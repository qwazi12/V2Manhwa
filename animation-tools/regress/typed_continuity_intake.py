"""Inert continuity response metadata. No signers, approvals or execution."""
from copy import deepcopy
from pathlib import Path
import sys
import tempfile
from types import SimpleNamespace
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT),str(ROOT/'studio'),str(ROOT/'character')]
from regress.source_fixture_helpers import pin, write_text
from studio import typed_continuity_intake as I

PC = I.PC


def fixture():
    """The original file ID differs from its stage ID."""
    stages = ['plan','stage','ledger',I.RAW,'local-obligations']
    inputs = ['plan','stage','ledger','src:authored/current.json']
    kinds = [*I.KINDS,I.CA.CR.SOURCE_REQUIREMENTS]
    ids = [*inputs,'requirements']
    by = {s:dict(id=s) for s in stages}
    out = {s:[dict(id=i,kind=k,fps=None,path=i+'.json')] for s,i,k in zip(stages,ids,kinds,strict=True)}
    path = 'authored/current.json'
    out[I.RAW][0].update(path=path,source=True,hash='e'*64)
    by[I.RAW].update(department='world',kind='data',files=[path],
                     assets={path:{'sha256':'e'*64,'is':'exact caller-pinned '+I.RAW[4:]}})
    selected,guards = {s:{} for s in stages},{s:{} for s in stages}
    graph = by,out,{}, {},selected,guards
    for n,j in ((1,0),(2,0),(2,4)):
        selected[stages[n]][ids[j]] = (stages[j],out[stages[j]][0])
    return graph,inputs,stages[:4]


def packet(body,doc):
    raw = PC.canon(doc)
    pair = PC.digest(body),I.W.sha(raw)
    return I.declaration(I.identity(*pair),*pair),raw


class Tests(unittest.TestCase):
    def test_unsigned_and_stale(self):
        _,inputs,_ = fixture()
        pins = [pin(i,k) for i,k in zip(inputs,I.KINDS,strict=True)]
        roles = dict(zip(('plan','stage','ledger','raw'),pins,strict=True))
        roles['requirements'] = pin('requirements',I.CA.CR.SOURCE_REQUIREMENTS)
        body = dict(format=I.CA.APPROVED_FORMAT,project_identity=dict(project='fixture'),roles=roles,
                    source_event='original',scope=dict(material_physical_visual_owed=True))
        doc = dict(subject=body,author=None,reviewer=None)
        o,raw = packet(body,doc)
        ledger = {'existing':'a'*64}
        m = SimpleNamespace(project='fixture',trust=None,ledger=lambda:ledger)
        with self.assertRaisesRegex(I.CA.Hold,'signed'):
            I._checked(m,body,o,raw)
        changes = [dict(body,source_event='different'),dict(body,scope={})]
        for key in roles:
            stale = deepcopy(body)
            stale['roles'][key]['version'] += 1
            changes.append(stale)
        for change in changes:
            with self.assertRaisesRegex(ValueError,'stale continuity'):
                I._checked(m,change,o,raw)
        with self.assertRaisesRegex(ValueError,'stale continuity'):
            I._checked(m,body,o,raw+b'\n')
        alias = deepcopy(body)
        alias['roles']['raw']['version'] = True
        with self.assertRaisesRegex(ValueError,'inexact'):
            I._checked(m,body,*packet(body,dict(doc,subject=alias)))
        stamp = dict(by='same',key_id='inert',event='example',time='inert',sig='')
        with self.assertRaisesRegex(ValueError,'same author'):
            I._checked(m,body,*packet(body,dict(doc,author=stamp,reviewer=stamp)))
        other = dict(stamp,by='other',key_id='second',event='second')
        with self.assertRaisesRegex(ValueError,'signature rejected'):
            I._checked(m,body,*packet(body,dict(doc,author=stamp,reviewer=other)))
        self.assertEqual(ledger,{'existing':'a'*64})
        with self.assertRaisesRegex(ValueError,'signed private'):
            I.stage(None,None,None,[],[],None,None)
        with self.assertRaises(I.MA.Refused):
            I._private(None,None,o)

    def test_wrong_producer(self):
        graph,ids,deps = fixture()
        self.assertIsNone(I.replay(graph,ids))
        q = I.proposal('a'*64,'b'*64,ids,graph)
        self.assertEqual(q['needs'],deps)
        sid = q['id']
        o = I.declaration(sid,'a'*64,'b'*64)
        by,out,_,_,selected,guards = graph
        by[sid] = dict(id=sid,run=['{py}',I.WORKER,I.MODE],department='world',
                       inputs=list(ids),needs=deps,guard_inputs=[],retries=0,makes=[o])
        out[sid] = [dict(o,fps=None)]
        selected[sid] = {i:(s,out[s][0]) for s,i in zip(deps,ids,strict=True)}
        guards[sid] = {}
        self.assertEqual(I.replay(graph,ids),q)
        for wrong in (ids[:-1],ids[::-1],ids+['extra'],ids[:3]+[ids[0]],ids[:3]+['other']):
            with self.assertRaises(ValueError):
                I.replay(graph,wrong)
        for patch in (dict(diagnostic=True),dict(retries=False),dict(guard_inputs=['other']),
                      dict(makes=[dict(o,kind='data')]),dict(makes=[dict(o,path='other.json')]),
                      dict(needs=ids),dict(inputs=deps),dict(run=['{py}','other.py',I.MODE])):
            altered = deepcopy(graph)
            altered[0][sid].update(patch)
            with self.assertRaises(ValueError):
                I.replay(altered,ids)
        mixed = deepcopy(graph)
        mixed[0][I.REVIEW] = dict(id=I.REVIEW)
        mixed[1][I.REVIEW] = []
        with self.assertRaisesRegex(ValueError,'competing'):
            I.replay(mixed,ids)
        duplicate = deepcopy(graph)
        duplicate[0]['second'] = dict(by[sid],id='second')
        duplicate[1]['second'] = out[sid]
        with self.assertRaisesRegex(ValueError,'ambiguous'):
            I.replay(duplicate,ids)

    def test_exact_private_receipt(self):
        from studio import department_graph as DG, receipt_binding as RB, run as RUN
        graph,ids,deps = fixture()
        q = I.proposal('a'*64,'b'*64,ids,graph)
        sid = q['id']
        worker,dept,makes = DG.declaration(I.MODE,sid,q['params'])
        st = dict(id=sid,department=dept,run=['{py}',worker,I.MODE],retries=0,
                  makes=makes,inputs=ids,needs=deps,guard_inputs=[])
        self.assertEqual((worker,dept),(I.WORKER,I.DEPARTMENT))
        self.assertTrue(RUN.media_stage(st))
        self.assertIn(I.MODE,RUN.CODE_GUARD_MODES)
        self.assertIn(I.MODE,RUN.PRIVATE_GATE_READ_MODES)
        self.assertEqual(I.MA.ordinary_scene_stages(dict(stages=[st])),[st])
        inputs = [pin(i,k) for i,k in zip(ids,I.KINDS,strict=True)]
        guards = [pin('implementation','code')]
        output = dict(makes[0],sha256='b'*64)
        files = {output['path']:dict(sha256=output['sha256'])}
        proof = dict(mode=I.MODE,output=output,provider_authorized=False,production_release=False)
        self.assertTrue(RB.matches(st,proof,files,inputs,guards))
        self.assertFalse(RB.matches(st,proof,files,inputs,[]))
        self.assertFalse(RB.matches(st,proof,files,inputs,[pin('other','data')]))
        self.assertFalse(RB.matches(st,proof,files,inputs[:-1],guards))
        self.assertFalse(RB.matches(st,dict(proof,production_release=True),files,inputs,guards))
        changed = dict(output,sha256='c'*64)
        self.assertFalse(RB.matches(st,dict(proof,output=changed),
                         {output['path']:dict(sha256=changed['sha256'])},inputs,guards))

    def test_private_selector(self):
        with tempfile.TemporaryDirectory() as tmp:
            m = SimpleNamespace(root=Path(tmp).resolve())
            folder = I._folder(m)
            folder.mkdir(mode=0o700)
            scope = 'a'*64
            self.assertIsNone(I._match(m,scope))
            p = folder/(scope+'-'+'b'*64+'.json')
            write_text(p,b'{}')
            p.chmod(0o600)
            self.assertEqual(I._match(m,scope),p)
            p.chmod(0o640)
            with self.assertRaisesRegex(ValueError,'private'):
                I._match(m,scope)
            p.chmod(0o600)
            write_text(folder/(scope+'-'+'c'*64+'.json'),b'{}')
            with self.assertRaisesRegex(ValueError,'ambiguous'):
                I._match(m,scope)
            m.root.chmod(0o750)
            with self.assertRaisesRegex(ValueError,'owner-private'):
                I._match(m,scope)


if __name__=='__main__':
    unittest.main()
