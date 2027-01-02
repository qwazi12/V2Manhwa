"""Metadata shapes only. Markers cannot sign or authorize any operation."""
from copy import deepcopy
from pathlib import Path
import sys
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT),str(ROOT/'studio')]
from regress import typed_reader_reveals as F, reader_stage_requests as M
from studio import typed_reader_accountability as A


class Tests(unittest.TestCase):
    def setUp(self):
        F.Tests.setUp(self)
        pins = A.V._pins(self.protocol,self.home,self.out)
        self.disclosed,_ = A.V._declarations(self.expanded,self.home,*pins)
        self.review = dict(path=str(self.home/'review.json'),sha256='a'*64)
        self.bundle = dict(path=str(self.home/'accountability.json'),sha256='b'*64)

    def test_separate_root_then_exact_normalization(self):
        original = deepcopy(self.disclosed)
        reviewed,rid = A._declarations(self.disclosed,self.home,self.review)
        self.assertEqual(self.disclosed,original)
        self.assertEqual(reviewed['stages'][:-1],original['stages'])
        self.assertEqual(reviewed['stages'][-1]['id'],'src-reading-review')
        self.assertEqual(rid,'src:review.json')
        prior = deepcopy(reviewed)
        candidate,aid = A._declarations(reviewed,self.home,self.bundle)
        self.assertEqual(reviewed,prior)
        self.assertEqual(candidate['stages'][:-2],prior['stages'])
        data,stage = candidate['stages'][-2:]
        self.assertEqual(data['id'],'src-reader-attestations')
        self.assertEqual(aid,'src:accountability.json')
        self.assertEqual(stage['id'],'reading-normalization')
        self.assertEqual(A.RUN.coordinator_mode(stage),'normalize-reading')
        self.assertEqual(A.RUN.stage_artifact_ids(stage,self.home),['story-reading'])
        self.assertEqual(stage['needs'],['src-story','source-normalization','src-reader-first',
                         'src-reader-second','src-reading-review','src-reader-attestations',
                         A.RO.KIND,*A.CR.BIND_KINDS])
        self.assertEqual(stage['inputs'],['src:source.txt','story-source','src:reply-0.json',
                         'src:reply-1.json',rid,aid,A.RO.KIND,*A.CR.BIND_KINDS])
        self.assertFalse(stage.get('diagnostic'))
        self.assertFalse(stage.get('guard_inputs'))
        self.assertTrue(F.F.B.A.APP.verify_data_graph(candidate))
        for project,pin in ((candidate,self.review),(reviewed,self.review),(self.expanded,self.review)):
            with self.assertRaises(ValueError):
                A._declarations(project,self.home,pin)
        self.assertFalse(list(self.out.iterdir()))
        self.assertTrue(all(not Path(p['path']).exists() for p in (self.review,self.bundle)))

    def test_unsigned_prefix_refused_before_proposal_reads(self):
        T = F.F.B.A.T
        pair = T.CA.store_next(self.ref['path'],self.expanded,self.ref['sha256'])
        child = T.CA.store_next(pair['path'],self.disclosed,pair['sha256'])
        p = self.out/A.SI.NAME
        F.F.B.A.F.ref(self.out,p.name,A.SI.Manifest(p,project=self.project['name']).d)
        before = p.read_bytes()
        args = self.disclosed,self.home,child,self.out,self.project,self.ref,self.expanded,pair
        with patch.object(A.V,'_read',side_effect=AssertionError('no early document access')), \
             patch.object(T,'_data_manifest',side_effect=AssertionError('no early inventory scan')):
            with self.assertRaisesRegex(ValueError,'unsigned disclosure scope'):
                A.propose(*args,self.review)
            for wrong in (dict(self.review,approved=True),dict(self.review,sha256=1),
                          dict(self.review,path='other.json'),dict(self.review,path=str(p)),
                          dict(self.review,path=str(self.home/'..'/'outside.json'))):
                with self.assertRaises(ValueError):
                    A.propose(*args,wrong)
        self.assertEqual(p.read_bytes(),before)
        self.assertEqual(list(self.out.iterdir()),[p])


class Shapes(unittest.TestCase):
    def setUp(self):
        self.review = dict(format='reading-review-1',decision='accept',reason='inert test marker',
                           signed=dict(M.marker('independent',8),time='2027-01-01T06:08:00+00:00'))
        self.start,self.registered,self.now = [A.CR.moment(M.marker('clock',n)['time']) for n in (7,9,15)]

    def test_reviewer_and_clock(self):
        owner = M.marker('owner',1)
        pair = [dict(signed=M.marker(name,n)) for n,name in enumerate(('reader-a','reader-b'),2)]
        args = owner,pair,self.start,self.now
        A._semantic(self.review,*args)
        z = self.review['signed']
        for other in (owner,*(r['signed'] for r in pair)):
            for key in ('by','key_id','event'):
                with self.assertRaises(ValueError):
                    A._semantic(dict(self.review,signed=dict(z,**{key:other[key]})),*args)
        for wrong in (dict(self.review,signed=dict(z,by='Reader_A')),dict(self.review,decision='unsure'),
                      dict(self.review,reason=''),dict(self.review,extra=True),
                      dict(self.review,signed=M.marker('independent',6)),
                      dict(self.review,signed=M.marker('independent',16))):
            with self.assertRaises(ValueError):
                A._semantic(wrong,*args)

    def test_native_subject_order_and_replay_refusals(self):
        rows = [dict(name='reader-'+name,input=M.pin('src:'+name+'.json'),
                     job_id=str(n)*64,request_sha256='f'*64) for n,name in enumerate('ab',1)]
        context = dict(scope=dict(root_dev=1),review=M.pin('src:review.json'),
                       protocol=dict(pair_sha256='a'*64),work_order=M.pin(A.RO.KIND))
        recipe = dict(context=context,readers=list(reversed(rows)))
        doc = dict(format=A.RA.FORMAT,**context,
                   readers=[dict(r,signed=M.marker(r['name'],i+10)) for i,r in enumerate(rows)],
                   reviewer=dict(name='independent',signed=M.marker('independent',12)))
        args = recipe,self.review,self.start,self.registered,self.now
        A._accountability_shape(doc,*args)
        for fault in ('missing','duplicate','order','old_pair','numeric','foreign','job','reader',
                      'key','event','same_semantic','early','late','extra','wrong_subject'):
            d = deepcopy(doc)
            a,b = d['readers']
            z = d['reviewer']['signed']
            if fault=='missing':d['readers'].pop()
            if fault=='duplicate':d['readers'][1] = a
            if fault=='order':d['readers'].reverse()
            if fault=='old_pair':d['protocol']['pair_sha256'] = 'b'*64
            if fault=='numeric':d['scope']['root_dev'] = True
            if fault=='foreign':a['input']['id'] = b['input']['id']
            if fault=='job':a['job_id'] = b['job_id']
            if fault=='reader':a['signed']['by'] = b['name']
            if fault=='key':z['key_id'] = b['signed']['key_id']
            if fault=='event':a['signed']['event'] = b['signed']['event']
            if fault=='same_semantic':z['event'] = self.review['signed']['event']
            if fault=='early':z['time'] = a['signed']['time']
            if fault=='late':z['time'] = M.marker('clock',16)['time']
            if fault=='extra':d['approved'] = True
            if fault=='wrong_subject':d['reviewer']['name'] = a['name']
            with self.subTest(fault=fault),self.assertRaises(ValueError):
                A._accountability_shape(d,*args)


if __name__=='__main__':
    unittest.main()
