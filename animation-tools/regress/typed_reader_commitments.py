"""Check phase-one declarations and refusals. Markers have no signing authority."""
from copy import deepcopy
from pathlib import Path
import sys
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT),str(ROOT/'studio')]
from regress import typed_reader_bootstrap as B, reader_stage_requests as F
from studio import typed_reader_commitments as C


def documents(home):
    current = dict(scope=dict(project='original',scope_id='b'*32,manifest='inert',root='inert',
                              root_dev=1,root_ino=2),
                   work_order=F.pin(C.RO.KIND),source=dict(F.pin('src:source.txt'),kind='data'),
                   request_sha256='c'*64,request_seal='d'*64,source_sha256='e'*64)
    jobs,pairs = [],[]
    for n,name in enumerate(('reader-a','reader-b'),1):
        job = dict(id=str(n)*64,reader=name,kind='person')
        jobs.append(job)
        doc = dict(C.CR.commit_body(current,job,str(n+2)*64),signed=F.marker(name,n))
        ref = B.A.F.ref(home,'pending-'+str(n)+'.json',doc)
        pairs.append((ref,doc))
    return current,dict(jobs=jobs),pairs


class Tests(unittest.TestCase):
    setUp = B.Tests.setUp

    def test_native_shape_only(self):
        current,orders,pairs = documents(self.home)
        refs = [r for r,d,b in C._subjects(current,orders,list(reversed(pairs)))]
        self.assertEqual(refs,[r for r,d in pairs])
        before = deepcopy(self.project)
        candidate,ids = C._declarations(self.project,self.home,refs)
        self.assertEqual(self.project,before)
        self.assertEqual(candidate['stages'][:-2],before['stages'])
        root,stage = candidate['stages'][-2:]
        self.assertEqual(root['files'],[r['path'] for r in refs])
        self.assertEqual(root['id'],'src-'+C.ROLE)
        self.assertEqual(ids,['src:pending-1.json','src:pending-2.json'])
        self.assertEqual(stage['needs'],[C.RO.KIND,root['id']])
        self.assertEqual(stage['inputs'],[C.RO.KIND,*ids])
        self.assertFalse(stage.get('guard_inputs'))
        self.assertFalse(stage.get('diagnostic'))
        self.assertEqual(C.RUN.coordinator_mode(stage),C.CR.COMMIT_SET)
        self.assertTrue(B.A.APP.verify_data_graph(candidate))
        self.assertFalse(list(self.out.iterdir()))

    def test_wrong_subjects(self):
        current,orders,pairs = documents(self.home)
        for fault in ('duplicate','key_id','event','by','scope','work_order','job_id',
                      'source','request_sha256','request_seal','source_sha256','response_sha256',
                      'reader','reader_kind','wrong_phase','extra','unsigned','numeric_alias'):
            rows = deepcopy(pairs)
            first,doc = (d for r,d in rows)
            if fault=='duplicate':rows[1] = rows[0]
            elif fault in ('key_id','event','by'):doc['signed'][fault] = first['signed'][fault]
            elif fault in ('scope','work_order','source'):doc[fault]['foreign'] = True
            elif fault=='wrong_phase':doc['format'] = C.CR.REVEAL
            elif fault=='extra':doc['extra'] = True
            elif fault=='unsigned':del doc['signed']
            elif fault=='numeric_alias':doc['work_order']['version'] = True
            elif fault in ('job_id','reader','response_sha256'):doc[fault] = first[fault]
            else:doc[fault] = 'f'*64
            with self.subTest(fault=fault),self.assertRaises(ValueError):
                C._subjects(current,orders,rows)

    def test_refuse_missing_repeated_or_noncommitment_inputs(self):
        _,_,pairs = documents(self.home)
        a,b = [r for r,d in pairs]
        for wrong in ([],[a],[a,a],[a,b,a],[a,dict(b,path=a['path'])],
                      [a,dict(b,sha256=a['sha256'])],[a,dict(b,extra=True)]):
            with self.assertRaises(ValueError):
                C._refs(dict(commitments=wrong))
        for field in ('responses','reveals','accepted_at','ledger','scope'):
            with self.assertRaises(ValueError):
                C._refs(dict(commitments=[a,b],**{field:[]}))

    def test_registration_and_replay_require_signed_original(self):
        from studio import typed_story_advance as T
        B.Tests.prepare(self)
        _,_,pairs = documents(self.home)
        refs = [r for r,d in pairs]
        index = B.A.F.ref(self.home,'subjects.json',dict(commitments=refs))
        candidate,_ = C._declarations(self.project,self.home,refs)
        saved = T.CA.store_next(self.ref['path'],candidate,self.ref['sha256'])
        manifest = self.out/C.SI.NAME
        before = manifest.read_bytes()
        def args(ref):
            return ['--report-sha256',self.args[2]['sha256'],'--project',ref['path'],
                    '--project-sha256',ref['sha256'],'--out',str(self.out)]
        opts = ['--reader-commitments',index['path'],'--reader-commitments-sha256',index['sha256']]
        pins = ['--register-reader-proposal-sha256',saved['sha256'],
                '--prior-manifest-sha256',C.PC.sha(before)]
        for extra in (pins,opts+pins[:2],opts+pins[2:]):
            result = B.A.Tests.command(self,self.entry,*args(self.ref),*extra)
            self.assertIn('Registration requires',result['reason'])
        for selected,extra in ((self.ref,opts+pins),(saved,[])):
            result = B.A.Tests.command(self,self.entry,*args(selected),*extra)
            self.assertIn('owner source permission',result['reason'])
            self.assertNotIn('reader_step',result)
            self.assertNotIn('source_inventory',result)
        self.assertEqual(manifest.read_bytes(),before)

    def test_unsigned_stop_before_opening_documents(self):
        B.Tests.prepare(self)
        p = self.out/C.SI.NAME
        before = p.read_bytes()
        refs = [dict(path=str(self.home/('absent-'+str(i)+'.json')),sha256=str(i)*64)
                for i in (1,2)]
        with patch.object(C.CR,'verify_doc',side_effect=AssertionError('no signature attempts')), \
             self.assertRaisesRegex(ValueError,'Missing original owner source permission'):
            C.propose(self.project,self.home,self.ref,self.out,dict(commitments=refs))
        args = ['--report-sha256',self.args[2]['sha256'],'--project',self.ref['path'],
                '--project-sha256',self.ref['sha256'],'--out',str(self.out),
                '--reader-commitments',str(self.home/'unreadable.json')]
        cmd = B.A.Tests.command
        invalid = cmd(self,self.entry,*args)
        self.assertIn('pin',invalid['reason'])
        args.extend(['--reader-commitments-sha256','1'*64])
        self.assertIn('only the saved reader',cmd(self,self.entry,*args,'--prepare-source')['reason'])
        with patch.object(C,'propose',side_effect=AssertionError('no preflight before consent')):
            result = cmd(self,self.entry,*args)
        self.assertIn('owner source permission',result['reason'])
        self.assertNotIn('reader_proposal',result)
        self.assertFalse(list(self.home.glob('project.next-*')))
        self.assertEqual(list(self.out.iterdir()),[p])
        self.assertEqual(p.read_bytes(),before)


if __name__=='__main__':
    unittest.main()
