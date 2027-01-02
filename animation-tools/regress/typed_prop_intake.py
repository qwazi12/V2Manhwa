"""Inert zero-prop declaration metadata. No signers or live reviews."""
from copy import deepcopy
from pathlib import Path
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT),str(ROOT/'studio'),str(ROOT/'character')]
from regress.source_fixture_helpers import pin, write_text
from studio import typed_prop_intake as I

PC = I.PC


def fixture():
    """The eleven native roles in the ordinary chapter-state order."""
    by,out,selected,guards = {},{},{},{}
    graph = by,out,{},{},selected,guards
    ids = list(I.PP.ROLES)
    deps = ['local-'+i for i in ids]
    row = {i:i for i in ids[:4]}
    for s,i,k in zip(deps,ids,I.KINDS,strict=True):
        by[s] = dict(id=s)
        out[s] = [dict(id=i,kind=k,path=i+'.json',fps=None)]
        selected[s],guards[s] = {},{}
    p,s,m,c,ap,at,v,ar,spec,air,wd = ids
    for role,parents in ((s,[p]),(m,[p,s]),(c,[p,s,m]),(v,[m,c]),(wd,[p,s,m]),
                         (ap,[p,s,m,wd]),(at,[p,s,m,ap,v]),(ar,[p,s,m,wd]),
                         (spec,[p,s,m,wd,ar]),(air,[m,s,spec,ar])):
        for parent in parents:
            stage = 'local-'+parent
            selected['local-'+role][parent] = (stage,out[stage][0])
    return graph,row,ids,deps


def declare(graph,ids,deps):
    q = I.proposal('a'*64,'b'*64,ids,graph)
    sid = q['id']
    o = I.declaration(sid,'a'*64,'b'*64)
    by,out,_,_,selected,guards = graph
    by[sid] = dict(id=sid,department='world',run=['{py}',I.WORKER,I.MODE],
                   inputs=ids,needs=deps,guard_inputs=[],retries=0,makes=[o])
    out[sid] = [dict(o,fps=None)]
    selected[sid] = {i:(s,out[s][0]) for i,s in zip(ids,deps,strict=True)}
    guards[sid] = {}
    return q


class Tests(unittest.TestCase):
    def test_empty_only(self):
        p = dict(props=[],opening=dict(things={}))
        s = dict(things=[],samples_n=241)
        frames = [0,240]
        I.empty_clock(p,s,frames)
        for bad in ((dict(p,props=[{}]),s,frames),(dict(p,opening=dict(things={'prop':{}})),s,frames),
                    (p,dict(s,things=[{}]),frames),(p,s,[0,239]),(p,s,[False,240])):
            with self.assertRaises(ValueError):
                I.empty_clock(*bad)
        roles = {i:pin(i,k) for i,k in I.PP.ROLES.items()}
        body = dict(mode=I.MODE,source_event='inert',source_scope_sha256='a'*64,
                    project_identity=dict(project='fixture'),roles=roles,frames=frames)
        doc = dict(format=I.PP.FORMAT,project_identity=body['project_identity'],roles=roles,
                   source_event=body['source_event'],source_scope_sha256=body['source_scope_sha256'],
                   measurements={},art={},author='inert',author_statement=None,approval=None)
        raw = PC.canon(doc)
        pair = PC.digest(body),I.W.sha(raw)
        o = I.declaration(I.identity(*pair),*pair)
        self.assertEqual(I.identity_from_file(dict(o,sha256=pair[1])),o['id'])
        with self.assertRaises(ValueError):
            I.identity_from_file(dict(o,sha256='f'*64))
        with self.assertRaisesRegex(ValueError,'signed prop'):
            I._decode(body,o,raw)
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp).resolve()/o['path']
            write_text(path,raw)
            entries = {o['id']:dict(kind=o['kind'],path=str(path),sha256=pair[1],draft=False,draws=None)}
            with self.assertRaisesRegex(ValueError,'signed prop'):
                I.PP.build(entries)
        for field in ('measurements','art'):
            with self.assertRaisesRegex(ValueError,'empty prop'):
                I.envelope(dict(doc,**{field:{'extra':[]}}))
        for altered in (dict(body,source_event='later'),dict(body,frames=[0,239]),
                        dict(body,source_scope_sha256='f'*64)):
            with self.assertRaisesRegex(ValueError,'changed prop'):
                I._decode(altered,o,raw)
        for role in roles:
            stale = deepcopy(body)
            stale['roles'][role]['version'] += 1
            with self.assertRaisesRegex(ValueError,'changed prop'):
                I._decode(stale,o,raw)
        with self.assertRaisesRegex(ValueError,'signed private'):
            I.stage(None,None,None,[],[],None,None)
        with self.assertRaises(I.MA.Refused):
            I._private(None,None,o)

    def test_relabelled_grant(self):
        roles = {i:pin(i,k) for i,k in I.PP.ROLES.items()}
        body = dict(mode=I.MODE,source_event='inert',source_scope_sha256='a'*64,
                    project_identity=dict(project='fixture'),roles=roles,frames=[0,240])
        doc = dict(format=I.PP.FORMAT,project_identity=body['project_identity'],roles=roles,
                   source_event=body['source_event'],source_scope_sha256=body['source_scope_sha256'],
                   measurements={},art={},author='inert',author_statement=None,approval=None)
        # Digest-only stand-ins, never passed to a signer or a live verifier.
        def statement(facts,d):
            return dict(evidence=facts(d,'fixture',roles['motion'])['evidence'],sig='unsigned-fixture')
        doc['author_statement'] = statement(I.PP.author_facts,doc)
        doc['approval'] = statement(I.PP.facts,doc)
        def decode(scope,d):
            raw = PC.canon(d)
            pair = PC.digest(scope),I.W.sha(raw)
            return I._decode(scope,I.declaration(I.identity(*pair),*pair),raw)
        self.assertEqual(decode(body,doc),doc)
        legacy = {k:doc[k] for k in I.PP.FIELDS}
        with self.assertRaisesRegex(ValueError,'empty prop'):
            decode(body,legacy)
        for patch in (dict(source_event='renewal'),dict(source_scope_sha256='b'*64)):
            fresh = dict(body,**patch)
            # Recompute the filename, then the packet too. Neither can move
            # one or both prior decisions to this grant.
            with self.assertRaisesRegex(ValueError,'foreign prop grant'):
                decode(fresh,doc)
            altered = dict(doc,**patch)
            with self.assertRaisesRegex(ValueError,'author_statement evidence'):
                decode(fresh,altered)
            altered['author_statement'] = statement(I.PP.author_facts,altered)
            with self.assertRaisesRegex(ValueError,'approval evidence'):
                decode(fresh,altered)

    def test_replay(self):
        graph,row,ids,deps = fixture()
        self.assertEqual(I.inputs(graph,row),ids)
        self.assertIsNone(I.replay(graph,ids))
        q = declare(graph,ids,deps)
        sid = q['id']
        self.assertEqual(q['needs'],deps)
        self.assertEqual(I.replay(graph,ids),q)
        for n in range(len(ids)):
            with self.assertRaises(ValueError):
                I.replay(graph,ids[:n]+ids[n+1:])
        for altered in (ids[::-1],ids+['other'],ids[:3]+[ids[0]]+ids[4:]):
            with self.assertRaises(ValueError):
                I.replay(graph,altered)
        for patch in (dict(diagnostic=True),dict(guard_inputs=['extra']),dict(inputs=deps),
                      dict(needs=ids),dict(retries=False),dict(run=['{py}','other.py',I.MODE])):
            g = deepcopy(graph)
            g[0][sid].update(patch)
            with self.assertRaises(ValueError):
                I.replay(g,ids)
        g = deepcopy(graph)
        del g[4]['local-air_tracks']['air_spec']
        with self.assertRaisesRegex(ValueError,'ancestry'):
            I.replay(g,ids)
        g = deepcopy(graph)
        g[0]['src-'+I.REVIEW] = dict(id='src-'+I.REVIEW)
        g[1]['src-'+I.REVIEW] = []
        with self.assertRaisesRegex(ValueError,'competing'):
            I.replay(g,ids)
        graph[0]['another'] = dict(graph[0][sid],id='another')
        graph[1]['another'] = graph[1][sid]
        with self.assertRaisesRegex(ValueError,'duplicate'):
            I.replay(graph,ids)

    def test_each_private_worker_has_one_route(self):
        from studio import run as RUN, receipt_binding as RB
        from studio import typed_continuity_intake as C, typed_directive_intake as D, typed_air_intake as A
        workers = (C,D,A,I)
        self.assertEqual(len({w.MODE for w in workers}),4)
        for w in workers:
            with self.subTest(mode=w.MODE):
                for roster in (RUN.MEDIA_MODES,RUN.CODE_GUARD_MODES,RUN.PRIVATE_GATE_READ_MODES):
                    self.assertEqual(roster.count(w.MODE),1)
                self.assertEqual(RUN._COORDINATOR_MODES[w.WORKER],(w.MODE,))
                self.assertEqual(w.MA.ORDINARY_SCENE_PRIVATE[w.MODE],(w.WORKER,w.KIND))
                self.assertIn(RUN.coordinator_execution(w.MODE),RB.PRIVATE)
                self.assertEqual(RUN.PL.POLICY['gates'][w.KIND],{w.GATE:w.RULES})

    def test_receipt(self):
        from studio import department_graph as DG, receipt_binding as RB, run as RUN
        graph,row,ids,deps = fixture()
        q = declare(graph,ids,deps)
        st = graph[0][q['id']]
        self.assertEqual(DG.declaration(I.MODE,q['id'],q['params']),(I.WORKER,'world',st['makes']))
        self.assertTrue(RUN.media_stage(st))
        self.assertIn(I.MODE,RUN.PRIVATE_GATE_READ_MODES)
        self.assertIn(I.MODE,RUN.CODE_GUARD_MODES)
        self.assertEqual(I.MA.ordinary_scene_stages(dict(stages=[st])),[st])
        guards = [pin('implementation','code')]
        inputs = [pin(i,k) for i,k in zip(ids,I.KINDS,strict=True)]
        output = dict(st['makes'][0],sha256='b'*64)
        files = {output['path']:dict(sha256=output['sha256'])}
        proof = dict(mode=I.MODE,output=output,provider_authorized=False,production_release=False)
        self.assertTrue(RB.matches(st,proof,files,inputs,guards))
        self.assertFalse(RB.matches(st,proof,files,inputs,[]))
        self.assertFalse(RB.matches(st,proof,files,inputs[:-1],guards))
        self.assertFalse(RB.matches(st,dict(proof,provider_authorized=True),files,inputs,guards))
        wrong = dict(output,sha256='f'*64)
        self.assertFalse(RB.matches(st,dict(proof,output=wrong),
                         {output['path']:dict(sha256=wrong['sha256'])},inputs,guards))


if __name__=='__main__':
    unittest.main()
