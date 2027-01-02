"""Inert prefix and inventory checks. No signed files or worker execution."""
from copy import deepcopy
from pathlib import Path
import sys
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT),str(ROOT/'studio')]
from regress import typed_reader_registration as F
from studio import typed_reader_expansion as E


class Tests(unittest.TestCase):
    def inventory(self):
        home = Path('/inert')
        old = dict(id='src:old.json',kind='data',path=str(home/'old.json'),sha256='a'*64,
                   filesystem=dict(device=1,inode=1))
        paths = {old['id']:(Path(old['path']),'data',old['sha256']),
                 'src:work.json':(home/'work.json','data','b'*64),
                 'audio-intent:intent':(home/'intent.json','audio-intent','c'*64),
                 'src:implementation.py':(ROOT/'implementation.py','code',None)}
        meta = {i:(False,None) for i in list(paths)[:3]}
        hashes = {i:h or 'd'*64 for i,(_,_,h) in paths.items()}
        physical = {i:dict(device=1,inode=n) for n,i in enumerate(paths,1)}
        prior = dict(source=dict(scope=dict(inputs=[old])),artifacts={old['id']:{},'derived':{}})
        return prior,home/'out',(paths,meta,hashes,physical)

    def test_only_new_sources_and_runner_code_keep_native_kinds(self):
        rows = E._rows(*self.inventory())
        self.assertEqual({i:k for i,k,_ in rows},{'src:work.json':'data',
                         'audio-intent:intent':'audio-intent','src:implementation.py':'code'})
        for fault in ('draft','draws','stale','physical','missing','alias','prior_output',
                      'inside_output','changed_kind','unbound','given_id','stale_pin'):
            prior,target,intake = self.inventory()
            paths,meta,hashes,physical = intake
            new,old = 'src:work.json','src:old.json'
            if fault=='draft':meta[new] = True,None
            if fault=='draws':meta[new] = False,dict(actor='inert')
            if fault=='stale':hashes[old] = 'f'*64
            if fault=='physical':physical[old]['inode'] = 19
            if fault=='missing':
                for d in intake:del d[old]
            if fault=='alias':physical[new] = physical[old]
            if fault=='prior_output':prior['artifacts'][new] = {}
            if fault=='inside_output':paths[new] = target/'work.json','data',hashes[new]
            if fault=='changed_kind':paths[new] = paths[new][0],'code',hashes[new]
            if fault=='unbound':del meta[new]
            if fault=='given_id':paths['audio-intent:intent'] = target.parent/'other.json','audio-intent','c'*64
            if fault=='stale_pin':hashes[new] = 'f'*64
            with self.subTest(fault=fault),self.assertRaises(ValueError):
                E._rows(prior,target,intake)


class ReadingTests(unittest.TestCase):
    setUp = F.DisclosureTests.setUp

    def reading(self):
        _,_,reading,_,_,_ = F.DisclosureTests.accountability(self)[-1]
        pair_ref = F.B.A.T.CA.store_next(self.ref['path'],self.expanded,self.ref['sha256'])
        ref = F.B.A.T.CA.store_next(pair_ref['path'],reading,pair_ref['sha256'])
        return reading,ref,pair_ref

    def test_bound_prefix_is_exact(self):
        reading,ref,_ = self.reading()
        marker = dict(path=ref['path'],sha256=ref['sha256'])
        full = dict(reading,reader_prefix=marker,stages=[*reading['stages'],dict(id='inert')])
        E._extension(reading,ref,full)
        for fault in ('missing','stale','wrong_project','role','order','first','reading',
                      'rate','empty','foreign_key','origin'):
            bad = deepcopy(full)
            if fault=='missing':del bad['reader_prefix']
            if fault=='stale':bad['reader_prefix']['sha256'] = 'c'*64
            if fault=='wrong_project':bad['name'] = 'other'
            if fault=='role':bad['stages'][6]['kind'] = 'other'
            if fault=='order':bad['stages'][7:9] = reversed(bad['stages'][7:9])
            if fault=='first':bad['stages'][0]['id'] = 'different'
            if fault=='reading':bad['stages'][14]['inputs'].pop()
            if fault=='rate':bad['fps'] = [24]
            if fault=='empty':bad['stages'].pop()
            if fault=='foreign_key':bad['reader_prefix']['extra'] = True
            if fault=='origin':bad['source']['origin'] = 'different'
            with self.subTest(fault=fault),self.assertRaises(ValueError):
                E._extension(reading,ref,bad)

    def test_no_factory_or_response_access_before_signed_reading(self):
        reading,ref,pair_ref = self.reading()
        path = self.out/E.SI.NAME
        F.B.A.F.ref(self.out,E.SI.NAME,E.SI.Manifest(path,project=reading['name']).d)
        before = E.R._local(path)
        args = reading,self.home,ref,self.out,self.project,self.ref,self.expanded,pair_ref
        pins = dict(entry_spec=self.home/'absent-entry.json',entry_sha256='a'*64,
                    report_sha256='b'*64,proposal_sha256='c'*64,prior_manifest_sha256=before[1])
        with patch.object(E.SI.Manifest,'_tx',side_effect=AssertionError('no transaction')), \
             patch.object(E,'_rebuild',side_effect=AssertionError('no factory access')), \
             patch.object(self.verifier,'_read',side_effect=AssertionError('no response access')):
            with self.assertRaisesRegex(ValueError,'unsigned disclosure'):
                E.register(*args,**pins)
            for key in ('entry_sha256','report_sha256','prior_manifest_sha256','proposal_sha256'):
                with self.subTest(key=key),self.assertRaisesRegex(ValueError,'Pinned normalized'):
                    E.register(*args,**{**pins,key:None})
        self.assertEqual(E.R._local(path),before)
        self.assertEqual(list(self.out.iterdir()),[path])


if __name__=='__main__':
    unittest.main()
