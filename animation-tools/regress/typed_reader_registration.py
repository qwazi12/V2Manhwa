"""Only inert metadata and unsigned stops. No registration of commitments."""
from copy import deepcopy
from pathlib import Path
import sys
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT),str(ROOT/'studio')]
from regress import typed_reader_bootstrap as B
from studio import typed_reader_registration as G


class Tests(unittest.TestCase):
    setUp = B.Tests.setUp

    def refs(self):
        return [dict(path=str(self.home/('absent-'+str(i)+'.json')),sha256=str(i)*64)
                for i in (1,2)]

    def test_unsigned_and_stale_pins_never_open_transaction(self):
        B.Tests.prepare(self)
        path = self.out/G.SI.NAME
        before = G.R._local(path)
        refs = self.refs()
        protocol = dict(commitments=refs)
        def call(pin=before[1],proposal='b'*64,docs=protocol):
            return G.register(self.project,self.home,self.ref,self.out,docs,
                              prior_manifest_sha256=pin,proposal_sha256=proposal)
        with patch.object(G.SI.Manifest,'_tx',side_effect=AssertionError('no transaction')), \
             patch.object(G.C.CR,'verify_doc',side_effect=AssertionError('no signature attempt')):
            with self.assertRaisesRegex(ValueError,'Missing original owner source permission'):
                call()
            with self.assertRaisesRegex(ValueError,'Prior reader manifest pin changed'):
                call(pin='a'*64)
            for pin in (None,True,42,'a'*63,'?'*64):
                with self.assertRaisesRegex(ValueError,'Exact prior manifest'):
                    call(pin=pin)
                with self.assertRaisesRegex(ValueError,'Exact prior manifest'):
                    call(proposal=pin)
            for docs in (dict(protocol,reveals=refs),dict(commitments=refs*2),
                         dict(commitments=[refs[0],refs[0]])):
                with self.assertRaises(ValueError):
                    call(docs=docs)
        self.assertEqual(G.R._local(path),before)
        self.assertEqual(list(self.out.iterdir()),[path])

    def test_candidate_pin(self):
        candidate,_ = G.C._declarations(self.project,self.home,self.refs())
        pin = G.PC.sha(G.C.RS.PF.canon(candidate))
        step = dict(project_sha256=pin)
        G._proposal(candidate,step,pin)
        changed = deepcopy(candidate)
        changed['stages'][-1]['inputs'].reverse()
        for p,s,h in ((changed,step,pin),(candidate,step,self.ref['sha256']),
                      (candidate,dict(project_sha256='a'*64),pin)):
            with self.assertRaises(ValueError):
                G._proposal(p,s,h)

    def delta(self):
        # Shape-only values, never submitted to Manifest or to a verifier.
        ids = ['src:absent-1.json','src:absent-2.json']
        code,old = 'src:closure.py','src:source.txt'
        paths = {i:(Path(r['path']),'data',r['sha256']) for i,r in zip(ids,self.refs())}
        paths[code] = ROOT/'closure.py','code',None
        paths[old] = self.home/'source.txt','data',self.story['sha256']
        meta = {i:(False,None) for i in (*ids,old)}
        hashes = {i:h or 'f'*64 for i,(_,_,h) in paths.items()}
        physical = {i:dict(inode=n) for n,i in enumerate(paths)}
        intake = paths,meta,hashes,physical
        roots = [dict(id=i,kind=paths[i][1],version=7 if i==old else 1,path=str(paths[i][0]),fp='marker',
                      sha256=hashes[i],filesystem=physical[i]) for i in sorted(paths)]
        scope = dict(identity='metadata only',inputs=roots)
        prior = dict(rev=1,events={},verdicts=[],resolutions=[],releases=[],
                     artifacts={old:dict(version=7),'derived':dict(version=3)},
                     source=dict(authorised=False,scope=dict(scope,inputs=[r for r in roots if r['id']==old])))
        rows = G._rows(prior,self.out,ids,intake)
        self.assertEqual({i for i,_,_ in rows},{*ids,code})
        after = deepcopy(prior)
        for i,kind,path in rows:
            after['artifacts'][i] = dict(id=i,kind=kind,path=path,version=1,fp='marker',
                                         sha256=hashes[i],draft=False,parents=[])
        return prior,after,deepcopy(scope),rows,intake,ids

    def test_one_new_input_and_only_normalization_may_add_code(self):
        prior,_,_,_,intake,ids = self.delta()
        for role in (G.REVIEW,G.ATTESTATIONS):
            with self.assertRaises(ValueError):
                G._rows(prior,self.out,ids,intake,role=role)
            with self.assertRaises(ValueError):
                G._rows(prior,self.out,ids[:1],intake,role=role)
        for mapping in intake:del mapping[ids[1]]
        with self.assertRaises(ValueError):
            G._rows(prior,self.out,ids[:1],intake,role=G.REVIEW)
        rows = G._rows(prior,self.out,ids[:1],intake,role=G.ATTESTATIONS)
        self.assertEqual({r[0] for r in rows},{ids[0],'src:closure.py'})
        for mapping in intake:mapping.pop('src:closure.py',None)
        rows = G._rows(prior,self.out,ids[:1],intake,role=G.REVIEW)
        self.assertEqual([r[0] for r in rows],ids[:1])
        prior['artifacts'][ids[0]] = {}
        for role in (G.REVIEW,G.ATTESTATIONS):
            with self.assertRaises(ValueError):
                G._rows(prior,self.out,ids[:1],intake,role=role)

    def test_no_replacement_or_extra_roles(self):
        for fault in ('old','collision','repeated','draft','third','alias','missing'):
            prior,_,_,_,intake,ids = self.delta()
            paths,meta,hashes,physical = intake
            if fault=='old':hashes['src:source.txt'] = 'd'*64
            if fault=='collision':prior['artifacts'][ids[0]] = {}
            if fault=='repeated':ids[1] = ids[0]
            if fault=='draft':meta[ids[0]] = True,None
            if fault=='third':paths['src:third.json'] = paths[ids[1]]
            if fault=='alias':paths[ids[0]] = self.out/'x.json','data',hashes[ids[0]]
            if fault=='missing':del paths[ids[1]]
            with self.subTest(fault=fault),self.assertRaises(ValueError):
                G._rows(prior,self.out,ids,intake)

    def test_only_the_exact_append_is_permitted(self):
        for fault in ('event','permission','verdict','derived','extra','version','parent',
                      'guard','scope','physical','hash','omitted'):
            prior,after,scope,rows,intake,ids = self.delta()
            G._check_delta(prior,after,scope,rows,intake)
            a = after['artifacts'][ids[0]]
            if fault=='event':after['events']['other'] = 'marker'
            if fault=='permission':after['source']['note'] = 'changed'
            if fault=='verdict':after['verdicts'].append({})
            if fault=='derived':after['artifacts']['derived']['version'] = 4
            if fault=='extra':after['artifacts']['other'] = {}
            if fault=='version':a['version'] = True
            if fault=='parent':a['parents'].append('other')
            if fault=='guard':a['guard_parents'] = ['other']
            if fault=='scope':scope['identity'] = 'foreign'
            if fault=='physical':scope['inputs'][0]['filesystem'] = {}
            if fault=='hash':a['sha256'] = 'e'*64
            if fault=='omitted':scope['inputs'].pop()
            with self.subTest(fault=fault),self.assertRaises(ValueError):
                G._check_delta(prior,after,scope,rows,intake)


class DisclosureTests(unittest.TestCase):
    def setUp(self):
        from regress import typed_reader_reveals as D
        D.Tests.setUp(self)
        self.verifier = D.V

    def test_unsigned_stops_before_response_or_transaction(self):
        ref = B.A.T.CA.store_next(self.ref['path'],self.expanded,self.ref['sha256'])
        path = self.out/G.SI.NAME
        unsigned = G.SI.Manifest(path,project=self.project['name'])
        B.A.F.ref(self.out,G.SI.NAME,unsigned.d)
        before = G.R._local(path)
        args = self.expanded,self.home,ref,self.out,self.project,self.ref
        def call(protocol,prior=before[1]):
            return G.register_reveals(*args,protocol,prior_manifest_sha256=prior,
                                      proposal_sha256='a'*64)
        with patch.object(G.SI.Manifest,'_tx',side_effect=AssertionError('no transaction')), \
             patch.object(self.verifier,'_read',side_effect=AssertionError('no document reads')), \
             patch.object(G.SI,'collect',side_effect=AssertionError('no inventory expansion')):
            with self.assertRaisesRegex(ValueError,'Missing original owner source permission'):
                call(self.protocol)
            with self.assertRaisesRegex(ValueError,'Prior reader manifest pin changed'):
                call(self.protocol,prior='f'*64)
            with self.assertRaises(ValueError):
                call(dict(self.protocol,approved=True))
            with self.assertRaises(ValueError):
                call(dict(self.protocol,responses=self.protocol['reveals']))
            with self.assertRaises(ValueError):
                G._accepted(unsigned,{})
        self.assertEqual(G.R._local(path),before)
        self.assertEqual(list(self.out.iterdir()),[path])

    def accountability(self):
        from studio import typed_reader_accountability as A
        V = self.verifier
        pins = V._pins(self.protocol,self.home,self.out)
        project,_ = V._declarations(self.expanded,self.home,*pins)
        review = dict(path=str(self.home/'review.json'),sha256='a'*64)
        attest = dict(path=str(self.home/'attest.json'),sha256='b'*64)
        reviewed,rid = A._declarations(project,self.home,review)
        ready,aid = A._declarations(reviewed,self.home,attest)
        return [(G.REVIEW,project,reviewed,review,rid,G.register_review),
                (G.ATTESTATIONS,reviewed,ready,attest,aid,G.register_attestations)]

    def test_exact_single_document_declarations(self):
        for role,prior,candidate,doc,i,_ in self.accountability():
            def ids(graph):
                return G._accountability_ids(prior,graph,self.home,self.out,role,doc)
            self.assertEqual(ids(candidate),[i])
            for fault in ('prior','extra','role','pin','missing'):
                graph = deepcopy(candidate)
                stages = graph['stages']
                root = stages[len(prior['stages'])]
                if fault=='prior':stages[0]['department'] = 'other'
                if fault=='extra':stages.append(deepcopy(root))
                if fault=='role':root['id'] = 'src-other'
                if fault=='pin':root['assets'][doc['path']]['sha256'] = 'c'*64
                if fault=='missing':root['files'].clear()
                with self.subTest(role=role,fault=fault),self.assertRaises(ValueError):
                    ids(graph)
            if role==G.ATTESTATIONS:
                graph = deepcopy(candidate)
                graph['stages'][-1]['inputs'].remove(i)
                with self.assertRaises(ValueError):
                    ids(graph)

    def test_no_accountability_registration_on_unsigned_disclosure(self):
        pair_ref = B.A.T.CA.store_next(self.ref['path'],self.expanded,self.ref['sha256'])
        prior_ref = pair_ref
        path = self.out/G.SI.NAME
        B.A.F.ref(self.out,G.SI.NAME,G.SI.Manifest(path,project=self.project['name']).d)
        before = G.R._local(path)
        for role,prior,candidate,doc,_,register in self.accountability():
            prior_ref = B.A.T.CA.store_next(prior_ref['path'],prior,prior_ref['sha256'])
            args = (prior,self.home,prior_ref,self.out,self.project,self.ref,self.expanded,pair_ref,doc)
            proposal = G.PC.sha(G.C.RS.PF.canon(candidate))
            other = G.register_review if role==G.ATTESTATIONS else G.register_attestations
            with patch.object(G.SI.Manifest,'_tx',side_effect=AssertionError('no transaction')), \
                 patch.object(self.verifier,'_read',side_effect=AssertionError('no response reads')):
                with self.assertRaises(ValueError):
                    register(*args,prior_manifest_sha256=before[1],proposal_sha256=proposal)
                with self.assertRaisesRegex(ValueError,'Prior reader manifest pin changed'):
                    register(*args,prior_manifest_sha256='f'*64,proposal_sha256=proposal)
                with self.assertRaisesRegex(ValueError,'Current disclosure or registered review'):
                    other(*args,prior_manifest_sha256=before[1],proposal_sha256=proposal)
            self.assertEqual(G.R._local(path),before)
            self.assertEqual(list(self.out.iterdir()),[path])

    def test_only_four_exact_roles(self):
        V = self.verifier
        pins = V._pins(self.protocol,self.home,self.out)
        candidate,ids = V._declarations(self.expanded,self.home,*pins)
        self.assertEqual(G._reveal_ids(candidate,self.home),ids)
        for fault in ('omit','swap','repeat','kind','guard_only','wrong_pair','register','extra'):
            bad = deepcopy(candidate)
            s = bad['stages']
            if fault=='omit':s[6]['files'].pop()
            if fault=='swap':s[7],s[8] = s[8],s[7]
            if fault=='repeat':s[8]['files'] = s[7]['files']
            if fault=='kind':s[8]['kind'] = 'report'
            if fault=='guard_only':s[9]['inputs'].pop()
            if fault=='wrong_pair':s[9]['inputs'][0] = 'foreign'
            if fault=='register':s[10]['inputs'] = [G.C.CR.COMMIT_SET]
            if fault=='extra':s.append(s[-1])
            with self.subTest(fault=fault),self.assertRaises(ValueError):
                G._reveal_ids(bad,self.home)

        # Inert rows only. No raw response paths are opened.
        old = dict(id='src:source.txt',sha256=self.story['sha256'],filesystem={})
        prior = dict(artifacts={old['id']:{}},source=dict(scope=dict(inputs=[old])))
        refs = {old['id']:self.story,**{i:vars(r) for i,r in zip(ids,[*pins[0],*pins[1]])}}
        intake = ({i:(Path(r['path']),'data',r['sha256']) for i,r in refs.items()},
                  {i:(False,None) for i in refs},{i:r['sha256'] for i,r in refs.items()},
                  {i:{} for i in refs})
        rows = G._rows(prior,self.out,ids,intake,role=G.REVEALS)
        self.assertEqual({i for i,kind,_ in rows if kind=='data'},set(ids))
        with self.assertRaises(ValueError):
            G._rows(prior,self.out,ids,intake)
        for bad in (ids[:2],ids[:-1],ids[:3]+[ids[0]],ids+['other']):
            with self.assertRaises(ValueError):
                G._rows(prior,self.out,bad,intake,role=G.REVEALS)
        prior['artifacts'][ids[-1]] = {}
        with self.assertRaises(ValueError):
            G._rows(prior,self.out,ids,intake,role=G.REVEALS)


if __name__=='__main__':
    unittest.main()
