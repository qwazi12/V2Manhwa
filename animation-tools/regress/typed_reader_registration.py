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


if __name__=='__main__':
    unittest.main()
