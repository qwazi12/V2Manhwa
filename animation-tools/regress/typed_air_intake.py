"""Unsigned AIR declarations and refused packets. No worker or calibration execution."""
from copy import deepcopy
from pathlib import Path
import sys
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT),str(ROOT/'studio'),str(ROOT/'character')]
from regress import typed_single_wind as single
from regress.source_fixture_helpers import pin
from studio import typed_air_intake as I, typed_wind_requests as T

PC = I.PC
graph_for,repin = single.R.graph_for,single.repin


def packet(body,d):
    raw = PC.canon(d)
    pair = PC.digest(body),I.W.sha(raw)
    return I.declaration(I.identity(*pair),*pair),raw


class Tests(unittest.TestCase):
    def test_stale_subject(self):
        req = pin('tw-original',I.AQ.REQUEST)
        refs = [pin(k,'data',PC.digest(k)) for k in ('field','material-1','material-2')]
        body = dict(mode=I.MODE,project_identity=dict(project='fixture'),source_event='inert',
                    source_scope_sha256='1'*64,inputs=[req,*refs])
        unsigned = dict(format=I.AQ.PACKET,request=req,references=refs,signature=None,
                        project_identity=body['project_identity'])
        o,raw = packet(body,unsigned)
        with self.assertRaisesRegex(ValueError,'independent signed AIR'):
            I._decode(body,o,raw)
        with self.assertRaisesRegex(ValueError,'changed AIR'):
            I._decode(body,o,raw+b' ')
        for edit in (dict(source_event='later'),dict(source_scope_sha256='2'*64),
                     dict(inputs=[req,*refs[::-1]]),dict(inputs=[req,*refs[:-1]])):
            with self.assertRaisesRegex(ValueError,'changed AIR'):
                I._decode(dict(body,**edit),o,raw)
        for edit in (dict(request=dict(req,version=True)),dict(request=dict(req,id='tw-other')),
                     dict(project_identity=dict(project='other')),dict(references=refs[::-1]),
                     dict(references=refs[:-1]),dict(references=[refs[0],refs[1],refs[1]]),
                     dict(references=[refs[0],dict(refs[1],fp='c'*64),refs[2]])):
            with self.assertRaisesRegex(ValueError,'foreign AIR'):
                I._decode(body,*packet(body,dict(unsigned,**edit)))
        with self.assertRaises(I.MA.Refused):
            I._private(None,None,o)
        with self.assertRaisesRegex(ValueError,'signed private AIR'):
            I.stage(None,None,None,[],[],None,None)

    def test_recomputed_name_cannot_renew_private_review(self):
        req = pin('tw-original',I.AQ.REQUEST)
        field,a,b = [pin(k,'data',PC.digest(k)) for k in ('field','material-1','material-2')]
        body = dict(mode=I.MODE,project_identity=dict(project='fixture'),source_event='inert',
                    source_scope_sha256='1'*64,inputs=[req,field,a,b])
        unsigned = dict(format=I.AQ.PACKET,request=req,references=[field,a,b],
                        project_identity=body['project_identity'])
        stamp = dict(signer='inert',key_id='inert',event='fixture',time='2026-12-31T00:00:00Z')
        scope = PC.digest(body)
        facts = I.AQ.review_facts(unsigned,stamp,private_scope_sha256=scope)
        original = I.AQ.review_facts(unsigned,stamp)
        self.assertEqual(original['evidence'],PC.digest(unsigned))
        self.assertNotEqual(original['evidence'],facts['evidence'])
        # Inert format checks only. No signer, enrolled reviewer or approval.
        old = dict(unsigned,signature=dict(facts,sig='unsigned-test-only'))
        legacy = dict(unsigned,signature=dict(original,sig='unsigned-test-only'))
        self.assertEqual(I._decode(body,*packet(body,old)),old)
        with self.assertRaisesRegex(ValueError,'private AIR review evidence'):
            I._decode(body,*packet(body,legacy))
        with patch.object(I.AQ.SRI,'role',side_effect=AssertionError('stale facts reached reviewer')):
            with self.assertRaisesRegex(ValueError,'signature facts'):
                I.AQ.verify_review(None,legacy,private_scope_sha256=scope)
            with self.assertRaisesRegex(ValueError,'signature facts'):
                I.AQ.verify_review(None,old)
            for edit in (dict(source_event='renewed'),dict(source_scope_sha256='2'*64),
                         dict(inputs=[req,field,b,a])):
                current = dict(body,**edit)
                # Recompute the entire declaration using current inputs and
                # unchanged packet bytes. The native references remain sorted.
                with self.assertRaisesRegex(ValueError,'private AIR review evidence'):
                    I._decode(current,*packet(current,old))
                with self.assertRaisesRegex(ValueError,'signature facts'):
                    I.AQ.verify_review(None,old,private_scope_sha256=PC.digest(current))

    def test_four_holds(self):
        from regress import typed_wind_intake as late
        home,p,scope,orders = late.prepared(self,late=True)
        row, = scope[T.TP.FIELD]
        seen = []
        for slot,worker in ((T.REVIEW,late.I),(T.DIRECTIVE,late.D),(T.TRANSITION,late.D),(T.AIR,I)):
            graph = graph_for(p,home)
            current = repin(p,scope)
            doc,requests,holds = T.batch(p,home,graph,current,orders)
            self.assertEqual((doc,requests),(p,[]))
            self.assertIn(slot,holds[0]['reason'])
            review = T._deferred(graph,row,T.roots(graph,home))[-1]
            self.assertEqual((review.slot,review.worker,review.proposal),(slot,worker,None))
            self.assertTrue(set([*seen,*review.parents])<=set(T.continuity_inputs(graph,current)))
            q = worker.proposal(PC.digest([slot,'scope']),PC.digest([slot,'unsigned']),review.parents,graph)
            seen.append(q['id'])
            draft = T.DG.extend(p,[q],home)['project']
            p,requests,holds = T.batch(draft,home,graph_for(draft,home),repin(draft,scope),orders)
            self.assertTrue(requests)
        self.assertFalse(holds)
        self.assertEqual(len(set(seen)),4)
        g = graph_for(p,home)
        current = repin(p,scope)
        self.assertTrue(set(seen)<=set(T.continuity_inputs(g,current)))
        self.assertEqual(T.batch(p,home,g,current,orders),(p,[],[]))
        self.assertEqual(set(T.bindings(g,[row])[row['scene']]),set(T.WIND))
        with self.assertRaises(I.MA.Refused):
            T.resume(None,p,home,g,current,orders,(p,[],[]))

    def test_replay(self):
        original = single.documents
        def deferred(home):
            docs = original(home)
            del docs[T.FIELD][T.AIR]
            return docs
        with patch.object(single,'documents',deferred):
            home,project,scope,orders = single.prepared(self)
        prefix,requests,waiting = T.batch(project,home,graph_for(project,home),scope,orders)
        self.assertEqual(requests[-1]['mode'],I.AQ.REQUEST)
        self.assertIn(T.AIR,waiting[0]['reason'])
        graph = graph_for(prefix,home)
        ids = T.continuity_inputs(graph,repin(prefix,scope))
        self.assertEqual(ids,[requests[-1]['id'],graph[1]['src-'+I.FIELD][0]['id'],
                              graph[1]['src-'+I.MATERIAL+'-0001'][0]['id']])
        self.assertIsNone(I.replay(graph,ids))
        pair = PC.digest(ids),PC.digest(['inert',ids])
        for wrong in (ids[:2],ids+[ids[-1]],ids[:1]+ids[:0:-1],[requests[-2]['id'],*ids[1:]]):
            with self.assertRaises(ValueError):
                I.proposal(*pair,wrong,graph)
        q = I.proposal(*pair,ids,graph)
        sid = q['id']
        draft = T.DG.extend(prefix,[q],home)['project']
        g = graph_for(draft,home)
        current = repin(draft,scope)
        self.assertEqual(I.replay(g,ids),q)
        self.assertEqual(T.continuity_inputs(g,current),[*ids,sid])
        self.assertNotIn(T.AIR,T.roots(g,home))
        self.assertEqual(g[1][sid][0]['kind'],I.KIND)
        self.assertFalse(g[1][sid][0].get('source'))
        result = T.batch(draft,home,g,current,orders)
        full,requests,holds = result
        self.assertFalse(holds)
        self.assertEqual([r['mode'] for r in requests],[I.AQ.KIND,'air-tracks','approved-wind-field'])
        self.assertEqual(requests[0]['inputs'],[ids[0],sid,*ids[1:]])
        self.assertEqual(full['stages'][:len(draft['stages'])],draft['stages'])
        with self.assertRaises(I.MA.Refused):
            T.resume(None,draft,home,g,current,orders,result)
        ref = single.F.ref(home,'unsigned-air-declarations.json',full)
        loaded,*_ = T.RUN.load(ref['path'],None,expected_project_sha=ref['sha256'])
        self.assertEqual(loaded,full)
        row, = scope[T.TP.FIELD]
        self.assertEqual(set(T.bindings(graph_for(full,home),[row])[row['scene']]),set(T.WIND))
        for fault in ('mixed','field-material-swap','foreign-request','repeated','wrong-kind',
                      'foreign-calibration','retries','missing-reference'):
            bad = deepcopy(full)
            stages = bad['stages']
            by = {st['id']:st for st in stages}
            st = by[sid]
            if fault=='mixed':
                doc = single.F.ref(home,'competing-air.json',dict(approved=False))
                path = doc['path']
                stages.insert(0,dict(id='src-'+T.AIR,department='world',kind='data',files=[path],
                    assets={path:{'sha256':doc['sha256'],'is':'exact caller-pinned '+T.AIR}}))
            elif fault=='field-material-swap':
                for key in ('inputs','needs'):
                    st[key][1],st[key][2] = st[key][2],st[key][1]
            elif fault=='foreign-request':
                st['needs'][0] = st['inputs'][0] = prefix['stages'][-2]['id']
            elif fault=='repeated':
                extra = I.proposal(pair[0],'3'*64,ids,graph)
                stages.insert(stages.index(st),T.DG.extend(prefix,[extra],home)['project']['stages'][-1])
            elif fault=='wrong-kind':
                st['makes'][0]['kind'] = 'data'
            elif fault=='foreign-calibration':
                consumer = by[requests[0]['id']]
                for key in ('inputs','needs'):
                    consumer[key][1],consumer[key][2] = consumer[key][2],consumer[key][1]
            elif fault=='retries':
                st['retries'] = 1
            else:
                stages.remove(by['src-'+I.MATERIAL+'-0001'])
            with self.subTest(fault=fault),self.assertRaises((ValueError,T.RUN.Invalid)):
                T.bindings(graph_for(bad,home),[row])


if __name__=='__main__':
    unittest.main()
