"""Pure declaration shapes and metadata refusals. No signatures or raw returns."""
from copy import deepcopy
from pathlib import Path
import sys
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT),str(ROOT/'studio')]
from regress import typed_reader_commitments as F
from studio import typed_reader_reveals as V


class Tests(unittest.TestCase):
    def setUp(self):
        F.B.Tests.setUp(self)
        current,_,pairs = F.documents(self.home)
        self.expanded,_ = F.C._declarations(self.project,self.home,[r for r,_ in pairs])
        self.pin = F.F.pin(V.P.PAIR)
        self.pair = dict(current,accepted_at='2027-01-01T06:03:00Z',pair_sha256='8'*64,
                         commitments=[dict(commitment=d) for r,d in pairs])
        self.registered = '2027-01-01T06:04:00Z'
        self.now = V.CR.moment('2027-01-01T06:07:00Z')
        self.docs = [dict(V.CR.reveal_body(self.pin,self.pair,d),signed=F.F.marker(d['reader'],i+5))
                     for i,(r,d) in enumerate(pairs)]
        self.protocol = dict(
            reveals=[dict(path=str(self.home/f'seal-{n}.json'),sha256=str(n+6)*64)
                     for n in range(2)],
            responses=[dict(path=str(self.home/f'reply-{n}.json'),sha256=d['response_sha256'])
                       for n,d in enumerate(self.docs)])

    def test_frozen_pins_do_not_open_resolve_or_stat(self):
        with patch.object(Path,'resolve',side_effect=AssertionError('no resolution')), \
             patch.object(Path,'stat',side_effect=AssertionError('no stat')), \
             patch.object(Path,'read_bytes',side_effect=AssertionError('no reads')):
            reveals,responses = V._pins(self.protocol,self.home,self.out)
            V._partition(self.pair,reveals,responses)
            with self.assertRaises(ValueError):
                V._partition(self.pair,responses,reveals)
            self.protocol['responses'][0]['path'] = 'changed'
            self.assertEqual(responses[0].path,str(self.home/'reply-0.json'))
            for fault in ('duplicate','case','sha','numeric','relative','wrong_root','extra','short'):
                wrong = dict(reveals=[vars(r).copy() for r in reveals],
                             responses=[vars(r).copy() for r in responses])
                row = wrong['responses'][1]
                if fault=='duplicate':row['path'] = reveals[0].path
                if fault=='case':row['path'] = str(self.home/'SEAL-0.json')
                if fault=='sha':row['sha256'] = responses[0].sha256
                if fault=='numeric':row['sha256'] = 1
                if fault=='relative':row['path'] = 'relative.json'
                if fault=='wrong_root':row['path'] = str(self.out/'other.json')
                if fault=='extra':row['accepted'] = True
                if fault=='short':wrong['reveals'].pop()
                with self.subTest(fault=fault),self.assertRaises(ValueError):
                    V._pins(wrong,self.home,self.out)

    def test_wrong_disclosures_fail_before_any_response_access(self):
        _,pins = V._pins(self.protocol,self.home,self.out)
        args = self.pin,self.pair,self.registered,self.now
        with patch.object(Path,'resolve',side_effect=AssertionError('no response path')), \
             patch.object(Path,'read_bytes',side_effect=AssertionError('no response')):
            rows,after = V._subjects(*args,self.docs,pins)
            self.assertEqual(after,V.CR.moment(self.registered))
            self.assertEqual([r['reader'] for r in rows],['reader-a','reader-b'])
            for fault in ('swap','duplicate','early','late','key','event','replay','principal',
                          'job','body','scope','work','pin','digest','phase','unsigned'):
                docs = deepcopy(self.docs)
                d = docs[1]
                s = d['signed']
                if fault=='swap':docs.reverse()
                if fault=='duplicate':docs[1] = docs[0]
                if fault=='early':s['time'] = self.registered
                if fault=='late':s['time'] = '2027-01-01T06:07:01Z'
                if fault=='key':s['key_id'] = docs[0]['signed']['key_id']
                if fault=='event':s['event'] = docs[0]['signed']['event']
                if fault=='replay':s['event'] = self.pair['commitments'][0]['commitment']['signed']['event']
                if fault=='principal':s['by'] = 'foreign'
                if fault=='job':d['job_id'] = '9'*64
                if fault=='body':d['extra'] = False
                if fault=='scope':d['scope']['root_dev'] = True
                if fault=='work':d['work_order']['version'] = True
                if fault=='pin':d['commitment_set']['sha256'] = '9'*64
                if fault=='digest':d['pair_sha256'] = '9'*64
                if fault=='phase':d['format'] = V.CR.COMMIT
                if fault=='unsigned':del d['signed']
                with self.subTest(fault=fault),self.assertRaises(ValueError):
                    V._subjects(*args,docs,pins)

    def test_native_declaration_shape_only(self):
        reveals,replies = V._pins(self.protocol,self.home,self.out)
        before = deepcopy(self.expanded)
        candidate,ids = V._declarations(self.expanded,self.home,reveals,replies)
        self.assertEqual(before,self.expanded)
        self.assertEqual(candidate['stages'][:6],before['stages'])
        roots = candidate['stages'][6:9]
        self.assertEqual([r['id'] for r in roots],['src-reader-reveal-documents',
                         'src-reader-first','src-reader-second'])
        reveal,register,compare = candidate['stages'][9:]
        self.assertEqual(ids,['src:seal-0.json','src:seal-1.json','src:reply-0.json','src:reply-1.json'])
        self.assertEqual(reveal['inputs'],[V.P.PAIR,*ids])
        self.assertEqual(reveal['needs'],[V.P.PAIR,*[r['id'] for r in roots]])
        for stage,kind in zip((reveal,register,compare),V.CR.BIND_KINDS):
            self.assertEqual(V.RUN.coordinator_mode(stage),kind)
            self.assertFalse(stage.get('guard_inputs'))
            self.assertFalse(stage.get('diagnostic'))
            if stage is not reveal:
                self.assertEqual(stage['inputs'],[V.CR.REVEAL_SET])
        self.assertTrue(F.B.A.APP.verify_data_graph(candidate))
        self.assertTrue(all(not Path(r.path).exists() for r in (*reveals,*replies)))
        self.assertFalse(list(self.out.iterdir()))

    def test_public_reveal_requires_current_pair_and_independent_pins(self):
        T = F.B.A.T
        saved = T.CA.store_next(self.ref['path'],self.expanded,self.ref['sha256'])
        rows = V._pins(self.protocol,self.home,self.out)
        full,_ = V._declarations(self.expanded,self.home,*rows)
        child = T.CA.store_next(saved['path'],full,saved['sha256'])
        p = self.out/V.SI.NAME
        F.B.A.F.ref(self.out,V.SI.NAME,V.SI.Manifest(p,project=self.project['name']).d)
        before = p.read_bytes()
        opts = ['--reader-reveals',str(self.home/'missing.json'),'--reader-reveals-sha256','3'*64]
        def command(ref,*extra):
            return F.B.A.Tests.command(self,self.entry,'--report-sha256',self.args[2]['sha256'],
                      '--project',ref['path'],'--project-sha256',ref['sha256'],'--out',str(self.out),*extra)
        with patch.object(V,'_read',side_effect=AssertionError('no early disclosure')), \
             patch.object(V,'propose',side_effect=AssertionError('no unsigned proposal')):
            self.assertIn('accepted reader commitment',command(self.ref,*opts)['reason'])
            self.assertIn('pinned reveal',command(saved,*opts[:2])['reason'])
            self.assertIn('pinned reveal',command(saved,*opts,'--reader-commitments',opts[1],
                                                   '--reader-commitments-sha256',opts[3])['reason'])
            self.assertIn('owner source permission',command(saved,*opts)['reason'])
            self.assertIn('duplicate disclosure',command(child,*opts)['reason'])
            with patch.object(T,'_data_manifest',side_effect=AssertionError('no early inventory scan')):
                result = command(child)
            self.assertIn('unsigned disclosure scope',result['reason'])
            self.assertNotIn('reader_step',result)
            self.assertNotIn('reader_proposal',result)
        self.assertEqual(p.read_bytes(),before)
        self.assertEqual(list(self.out.iterdir()),[p])

    def test_public_accountability_cannot_skip_pair_or_disclosure(self):
        from studio import typed_reader_accountability as A
        T = F.B.A.T
        pair = T.CA.store_next(self.ref['path'],self.expanded,self.ref['sha256'])
        items = V._pins(self.protocol,self.home,self.out)
        graph,_ = V._declarations(self.expanded,self.home,*items)
        child = T.CA.store_next(pair['path'],graph,pair['sha256'])
        p = self.out/V.SI.NAME
        F.B.A.F.ref(self.out,V.SI.NAME,V.SI.Manifest(p,project=self.project['name']).d)
        before = p.read_bytes()
        def command(ref,*extra):
            return F.B.A.Tests.command(self,self.entry,'--report-sha256',self.args[2]['sha256'],
                      '--project',ref['path'],'--project-sha256',ref['sha256'],'--out',str(self.out),*extra)
        def opts(doc):
            return ['--reader-evidence',doc['path'],'--reader-evidence-sha256',doc['sha256']]
        review = dict(path=str(self.home/'review.json'),sha256='7'*64)
        bundle = dict(path=str(self.home/'accountability.json'),sha256='8'*64)
        reviewed,_ = A._declarations(graph,self.home,review)
        reviewed_ref = T.CA.store_next(child['path'],reviewed,child['sha256'])
        final,_ = A._declarations(reviewed,self.home,bundle)
        final_ref = T.CA.store_next(reviewed_ref['path'],final,reviewed_ref['sha256'])
        from studio import typed_reader_entry as E, typed_reader_expansion as X
        extra = ['--reviewed-report-sha256','4'*64]
        complete = E.expected(final,self.home,self.spec,'5'*64)
        r = complete['reader_pair']['register']
        root = dict(id='src-reader-register',files=[r['path']],assets={r['path']:dict(sha256=r['sha256'])})
        full = dict(final,reader_prefix=complete['reader_prefix'],stages=final['stages']+[root])
        path = F.B.A.F.ref(self.home,'inert-setup.json',T.APP.FACTORY.canon(full))
        with patch.object(E,'prepare',side_effect=AssertionError('no handoff')), \
             patch.object(X,'rebuild',side_effect=AssertionError('no full inventory read')), \
             patch.object(X,'register',side_effect=AssertionError('no factory registration')), \
             patch.object(V,'_read',side_effect=AssertionError('no unsealed response')):
            self.assertIn('complete original reader',command(reviewed_ref,*extra)['reason'])
            self.assertIn('registered full setup',command(path)['reason'])
            for item in (path,final_ref):
                result = command(item,*extra)
                self.assertIn('unsigned disclosure scope',result['reason'])
                self.assertNotIn('reviewed_entry',result)
            pins = ['--register-reader-proposal-sha256',path['sha256'],'--prior-manifest-sha256',T.PC.sha(before)]
            self.assertIn('unsigned disclosure scope',command(final_ref,*extra,*pins)['reason'])
            self.assertIn('registered full setup',command(path,*extra,*pins)['reason'])
            self.assertIn('saved reviewed report',command(final_ref,*extra,*opts(review))['reason'])
            auth = F.B.A.F.ref(self.home,'unsigned-owner.json',{})
            flags = ['--authorization',auth['path'],'--authorization-sha256',auth['sha256']]
            self.assertIn('exact signed original graph',command(path,*extra,*flags)['reason'])
            mode = T.TR.DR.SOURCE_KIND
            worker,kind = T.MA.ORDINARY_SCENE_PRIVATE[mode]
            private = dict(id=T.TR.SOURCE+'-placeholder',run=['{py}',worker,mode],
                           makes=[dict(id='placeholder',kind=kind)])
            changed = dict(full,stages=full['stages']+[private])
            later = F.B.A.F.ref(self.home,'unsigned-private.json',T.APP.FACTORY.canon(changed))
            with patch.object(T,'_entry',side_effect=AssertionError('no early setup replay')):
                self.assertIn('Fresh exact owner',command(later,*extra)['reason'])
                self.assertIn('separate signed owner scope',command(later,*extra,*flags)['reason'])
                self.assertIn('saved reviewed report',command(later,*extra,*flags,*pins)['reason'])
        with patch.object(T,'_data_manifest',side_effect=AssertionError('no unsigned inventory scan')), \
             patch.object(A,'propose',side_effect=AssertionError('no review before signed comparison')):
            self.assertIn('own phase',command(child,*opts(review)[:2])['reason'])
            self.assertIn('own phase',command(child,*opts(review),'--reader-commitments',review['path'])['reason'])
            self.assertIn('comparison required',command(pair,*opts(review))['reason'])
            for ref,extra in ((child,opts(review)),(reviewed_ref,opts(bundle)),(reviewed_ref,[]),(final_ref,[])):
                held = command(ref,*extra)
                self.assertNotIn('reader_step',held)
                self.assertNotIn('reader_proposal',held)
                self.assertNotIn('source_inventory',held)
        self.assertEqual(p.read_bytes(),before)
        self.assertEqual(list(self.out.iterdir()),[p])

    def test_no_signed_pair_or_changed_response(self):
        saved = F.B.A.T.CA.store_next(self.ref['path'],self.expanded,self.ref['sha256'])
        p = self.out/V.SI.NAME
        F.B.A.F.ref(self.out,V.SI.NAME,V.SI.Manifest(p,project=self.project['name']).d)
        before = p.read_bytes()
        with patch.object(V,'_read',side_effect=AssertionError('no disclosure or reply read')), \
             self.assertRaisesRegex(ValueError,'Missing original owner source permission'):
            V.propose(self.expanded,self.home,saved,self.out,self.project,self.ref,self.protocol)
        self.assertEqual(p.read_bytes(),before)
        with self.assertRaisesRegex(ValueError,'Wrong sealed'):
            V._response(b'inert',self.docs[0],{},self.registered,self.registered)


if __name__=='__main__':
    unittest.main()
