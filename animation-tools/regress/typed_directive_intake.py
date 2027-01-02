"""Data-only, unsigned world and wind intake. No live reviews or adoption."""
from copy import deepcopy
from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT),str(ROOT/'studio'),str(ROOT/'character')]
from regress.source_fixture_helpers import pin
from studio import typed_directive_intake as I

PC = I.PC


def fixture():
    """Two original source groups with separate document slots and order."""
    by,out,selected,guards = {},{},{},{}
    graph = by,out,{},{},selected,guards
    common = ['story-source','story-reading','plan','stage','motion']
    base = ['source-normalization','reading-normalization','local-plan','local-stage','local-motion']
    for s,i,k in zip(base,common,I.KINDS[:5],strict=True):
        by[s] = dict(id=s)
        out[s] = [dict(id=i,kind=k,path=i+'.json',fps=None)]
        selected[s],guards[s] = {},{}
    for n,j in ((1,0),(3,2),(4,3)):
        selected[base[n]][common[j]] = (base[j],out[base[j]][0])
    groups = {}
    for key,count in ((I.WORLD,2),(I.WIND,0)):
        ids = list(common)
        deps = list(base)
        for label in [key,*[I.TARGETS[key][0]+'-%04d'%(j+1) for j in range(count)]]:
            path = 'inputs/'+label+'.json'
            sid,i = 'src-'+label,'src:'+path
            h = PC.digest(label)
            out[sid] = [dict(id=i,kind='data',path=path,fps=None,source=True,hash=h)]
            by[sid] = dict(id=sid,kind='data',department='world',files=[path],
                           assets={path:{'is':'exact caller-pinned '+label,'sha256':h}})
            selected[sid],guards[sid] = {},{}
            deps.append(sid)
            ids.append(i)
        groups[key] = ids,deps
    return graph,groups


def declare(graph,ids,deps,nonce):
    by,out,_,_,selected,guards = graph
    pair = PC.digest([nonce,ids]),PC.digest([nonce,deps])
    q = I.proposal(*pair,ids,graph)
    sid = q['id']
    o = I.declaration(sid,*pair)
    by[sid] = dict(id=sid,run=['{py}',I.WORKER,I.MODE],department='world',
                   inputs=list(ids),needs=list(deps),guard_inputs=[],retries=0,makes=[o])
    out[sid] = [dict(o,fps=None)]
    selected[sid] = {i:(s,out[s][0]) for s,i in zip(deps,ids,strict=True)}
    guards[sid] = {}
    return q


def packet(body,doc):
    raw = PC.canon(doc)
    pair = PC.digest(body),I.W.sha(raw)
    return I.declaration(I.identity(*pair),*pair),raw


class Tests(unittest.TestCase):
    def test_stale_subject(self):
        _,groups = fixture()
        for key,(ids,deps) in groups.items():
            pins = [pin(i,k) for i,k in zip(ids,[*I.KINDS,*(['data']*(len(ids)-6))],strict=True)]
            body = dict(mode=I.MODE,target=key,source_event='inert',source_scope_sha256='a'*64,
                        project_identity=dict(project='fixture'),inputs=pins)
            doc = dict(format=I.SP.NATIVE_FORMAT,project_identity=body['project_identity'],
                       context=dict(story=pins[0],plan=pins[2],stage=pins[3],motion=pins[4]),
                       raw=pins[5],reading=pins[1],author='inert',approval=None,claims=[])
            o,raw = packet(body,doc)
            with self.assertRaisesRegex(ValueError,'independent signed'):
                I._decode(body,o,raw)
            with self.assertRaises(I.MA.Refused):
                I._private(None,None,o)
            for changed in (dict(body,source_event='later'),dict(body,source_scope_sha256='b'*64),
                            dict(body,target='foreign'),dict(body,inputs=pins[:-1])):
                with self.assertRaisesRegex(ValueError,'changed directive'):
                    I._decode(changed,o,raw)
            with self.assertRaisesRegex(ValueError,'changed directive'):
                I._decode(body,o,raw+b'\n')
            for field in doc['context']:
                stale = deepcopy(doc)
                stale['context'][field]['version'] = True
                with self.assertRaisesRegex(ValueError,'foreign directive'):
                    I._decode(body,*packet(body,stale))
            for stale in (dict(doc,format=I.SP.FORMAT),dict(doc,reading=pins[0]),dict(doc,raw=pins[4])):
                with self.assertRaisesRegex(ValueError,'foreign directive'):
                    I._decode(body,*packet(body,stale))
        with self.assertRaisesRegex(ValueError,'signed private'):
            I.stage(None,None,None,[],[],None,None)

    def test_renamed_response_cannot_reuse_grant(self):
        _,groups = fixture()
        for key,(ids,_) in groups.items():
            pins = [pin(i,k) for i,k in zip(ids,[*I.KINDS,*(['data']*(len(ids)-6))],strict=True)]
            body = dict(mode=I.MODE,target=key,source_event='first',source_scope_sha256='a'*64,
                        project_identity=dict(project='fixture'),inputs=pins)
            doc = dict(format=I.SP.NATIVE_FORMAT,project_identity=body['project_identity'],
                       context=dict(story=pins[0],plan=pins[2],stage=pins[3],motion=pins[4]),
                       raw=pins[5],reading=pins[1],author='inert',claims=[])
            # Compare facts only. No signatures are created or accepted.
            original = I.SP.approval_facts(doc)
            self.assertEqual(original['evidence'],I.SP.digest(doc))
            facts = I.SP.approval_facts(doc,private_scope_sha256=PC.digest(body))
            self.assertEqual(facts['evidence'],I.SP.digest(dict(private_scope_sha256=PC.digest(body),ledger=doc)))
            self.assertEqual(dict(original,evidence=facts['evidence']),facts)
            old = dict(doc,approval=facts)
            o,raw = packet(body,old)
            with self.assertRaisesRegex(ValueError,'independent signed'):
                I._decode(body,o,raw)
            with self.assertRaisesRegex(ValueError,'current directive subject'):
                I._decode(body,*packet(body,dict(doc,approval=original)))
            for changed in (dict(body,source_event='renewed'),dict(body,source_scope_sha256='b'*64),
                            dict(body,inputs=pins+[pin('other-support','data')])):
                renamed,unchanged = packet(changed,old)
                self.assertEqual(unchanged,raw)
                self.assertNotEqual(o['id'],renamed['id'])
                self.assertNotEqual(facts,I.SP.approval_facts(doc,private_scope_sha256=PC.digest(changed)))
                with self.assertRaisesRegex(ValueError,'current directive subject'):
                    I._decode(changed,renamed,unchanged)
            with self.assertRaisesRegex(ValueError,'current directive subject'):
                I._decode(body,*packet(body,dict(old,author='other')))
            with self.assertRaisesRegex(ValueError,'cannot supply its own'):
                I.SP._inspect_fields(None,None,{},None,old,'registered',private_scope_sha256=PC.digest(body))
            with self.assertRaisesRegex(ValueError,'private directive subject'):
                I.SP.approval_facts(doc,private_scope_sha256='')
            with self.assertRaisesRegex(ValueError,'private directive subject'):
                I.SP.approval_facts(dict(doc,format=I.SP.FORMAT),private_scope_sha256=PC.digest(body))

    def test_replay(self):
        graph,groups = fixture()
        ids,deps = groups[I.WORLD]
        wind,wind_deps = groups[I.WIND]
        self.assertIsNone(I.replay(graph,ids))
        q = declare(graph,ids,deps,'first')
        self.assertEqual(q['needs'],deps)
        self.assertIsNone(I.replay(graph,wind))
        second = declare(graph,wind,wind_deps,'second')
        self.assertEqual(I.replay(graph,ids),q)
        self.assertEqual(I.replay(graph,wind),second)
        for changed in (ids[:-1],ids[:6]+ids[6:][::-1],ids[:5]+wind[5:]+ids[6:],
                        ids[:6]+ids[:1],ids[:4]+ids[5:],ids[:3]+ids[3:5][::-1]+ids[5:]):
            with self.assertRaises(ValueError):
                I.replay(graph,changed)
        sid = q['id']
        for patch in (dict(diagnostic=True),dict(needs=ids),dict(inputs=deps),
                      dict(guard_inputs=['extra']),dict(retries=1),dict(run=['{py}','other.py',I.MODE])):
            changed = deepcopy(graph)
            changed[0][sid].update(patch)
            with self.assertRaises(ValueError):
                I.replay(changed,ids)
        mixed = deepcopy(graph)
        mixed[0][deps[-1]]['assets'][mixed[1][deps[-1]][0]['path']]['is'] = 'foreign'
        with self.assertRaises(ValueError):
            I.replay(mixed,ids)
        declare(graph,ids,deps,'repeat')
        with self.assertRaisesRegex(ValueError,'duplicate'):
            I.replay(graph,wind)

    def test_receipts(self):
        from studio import department_graph as DG, receipt_binding as RB, run as RUN
        graph,groups = fixture()
        for target,(ids,deps) in groups.items():
            q = declare(graph,ids,deps,target)
            sid = q['id']
            st = graph[0][sid]
            self.assertEqual(DG.declaration(I.MODE,sid,q['params']),(I.WORKER,'world',st['makes']))
            self.assertTrue(RUN.media_stage(st))
            self.assertIn(I.MODE,RUN.PRIVATE_GATE_READ_MODES)
            self.assertIn(I.MODE,RUN.CODE_GUARD_MODES)
            self.assertEqual(I.MA.ordinary_scene_stages(dict(stages=[st])),[st])
            guards = [pin('implementation','code')]
            inputs = [pin(i,graph[1][s][0]['kind']) for i,s in zip(ids,deps,strict=True)]
            output = dict(st['makes'][0],sha256=q['params']['packet_sha256'])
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
