"""Inert observations and recorded graph metadata only. No signatures or media."""
import sys
import tempfile
import unittest
from copy import deepcopy
from pathlib import Path
from types import SimpleNamespace

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT),str(ROOT/'studio')]
from regress import independent_reviewer as IR
from manifest import Manifest
from studio import repair, review_retake as Q
from studio import typed_review_retake as T


def history(tmp):
    """Small independent current graph of text records only."""
    m = Manifest(Path(tmp)/'manifest.json',project='inert')
    graph = SimpleNamespace(need={},stages={},made={},kids={})
    graph.below = lambda ids: repair.Project.below(graph,ids)
    def add(i,kind,inputs=(),guards=(),*,stage=None,shot=None,frames=None):
        sid = stage or 'stage-'+i
        path = m.root/(i+'.json')
        path.write_text('{}')
        m.register(i,kind,path.name,parents=inputs,guard_parents=guards,shot=shot,frames=frames)
        graph.need[i] = dict(stage=sid,kind=kind,inputs=set(inputs),guards=set(guards))
        st = graph.stages.setdefault(sid,dict(id=sid,department='sound' if stage else 'drawing',
                                              run=['inert'],makes=[]))
        st['makes'].append(dict(id=i,kind=kind,shot=shot,frames=frames))
        graph.made.setdefault(sid,[]).append(i)
        for parent in (*inputs,*guards):
            graph.kids.setdefault(parent,set()).add(i)
    for actor,shot in (('clerk','s0'),('porter','s1'),('guest','s0'),('guard','s0')):
        add(actor+'-cel','production-cel',shot=shot,frames=[10,11])
    add('sound-report','sound-worker-report',stage='sound-worker')
    add('sound-mix','sound-worker-pcm',stage='sound-worker')
    add('visual','ordinary-prop-rendered',('clerk-cel','guest-cel','porter-cel'),('guard-cel',))
    add('master','global-av-mux-decoded',('visual','sound-report','sound-mix'))
    add('review-job','global-final-playback-review',('master',))
    add('later-owner','data',('review-job',))
    add('unrelated','production-cel')
    return m,graph,Q.pin(m.d['artifacts']['master'])


class Tests(unittest.TestCase):
    def synthetic(self):
        case = IR.Tests()
        self.addCleanup(case.doCleanups)
        case.setUp()
        return case

    def test_exact_negative_units_only(self):
        c = self.synthetic()
        for worker in (IR.visual,IR.final):
            for rate in (24,48,60):
                c.scope(worker,rate)
                checked = lambda reply:T.checked(c.m,c.req,c.proof,reply)
                self.assertNotIn('retake',checked(c.reply()))
                for a,n in zip(c.answers,(1,7)):
                    a['observation'].update(verdict='FAIL',
                        defects=[dict(frame=n,observed='Private synthetic observation.')])
                first = checked(c.reply())
                self.assertEqual(first['status'],'RETAKE_REQUIRED')
                report = first['retake']
                self.assertEqual(report['job'],c.req['master' if worker is IR.visual else 'decoded'])
                self.assertFalse(report['actionable'] or report['execution_authorized']
                                 or report['approved'] or report['release'] or report['provider_authorized'])
                self.assertNotIn('Private synthetic',str(report))
                self.assertEqual([(d['unit'],d['frame'],d['native_i']) for d in report['defects']],
                                 [('interval',1,240//rate),('return',7,7*(240//rate))])
                for d in report['defects']:
                    self.assertEqual(d['status'],'INDEPENDENT_DIAGNOSIS_REQUIRED')
                    self.assertNotIn('department',d)
                self.assertEqual(c.m.d['verdicts'],[])

    def test_refuse_forged_answers_and_private_history(self):
        c = self.synthetic()
        c.answers[0]['observation'].update(verdict='FAIL',
            defects=[dict(frame=1,observed='Synthetic independent defect.')])
        reply = c.reply()
        def send(r,**kwargs):
            return T.checked(c.m,c.req,c.proof,r,**kwargs)
        forged = deepcopy(reply)
        forged['body']['answers'][0]['observation']['defects'][0]['frame'] = 2
        self.assertRaises(ValueError,send,forged)
        self.assertRaises(ValueError,send,c.reply(at=22))
        self.assertRaises(ValueError,send,reply,desk=dict(head='a'*64,ordinals={}))
        self.assertRaises(ValueError,send,reply,diagnoses=[dict(stage='fake')])
        c.answers[1]['observation'].update(verdict='FAIL',
            defects=[dict(frame=4,observed='Unreviewed frame in the gap.')])
        self.assertRaises(ValueError,send,c.reply())
        c.m.d['artifacts']['technical']['version'] += 1
        self.assertRaises(ValueError,send,reply)

    def test_review_envelope_separates_diagnosis_from_blind_reply(self):
        from unittest.mock import patch
        from studio import typed_story_advance as A, typed_review_desk as RD
        c = self.synthetic()
        okay = deepcopy(c.reply())
        c.answers[0]['observation'].update(verdict='FAIL',
            defects=[dict(frame=1,observed='Synthetic independent defect.')])
        reply = c.reply()
        symptom, = T.checked(c.m,c.req,c.proof,reply)['retake']['defects']
        with tempfile.TemporaryDirectory() as root:
            home = Path(root).resolve()
            path = home/'request.json'
            params = dict(scope=str(home/'scope.json'),config=str(home/'config.json'),
                          scope_sha256='a'*64,config_sha256='b'*64,head='c'*64,
                          diagnoses=[dict(category='camera',diagnosis=None,
                                          defect_sha256=symptom['defect_sha256'])])
            review = dict(proof=c.proof,reply=reply)
            packet = dict(format='typed-review-diagnosis-1',desk=params,review=review)
            def load(value):
                raw = A.PC.canon(value)
                path.write_bytes(raw)
                return A._review(path,A.PC.sha(raw),home)
            self.assertEqual(load(review),review)
            self.assertEqual(load(packet),dict(review,diagnosis=params))
            for bad in (dict(packet,review=dict(review,reply=None)),
                        dict(packet,format='stale'),dict(packet,approved=True),
                        dict(packet,desk=dict(params,report={})),dict(packet,desk=None),
                        dict(review,diagnosis=params)):
                self.assertRaises(ValueError,load,bad)
            reference = (home/'project.json',home/'out','d'*64,params)
            def send(answer,ref=reference):
                return T.checked(c.m,c.req,c.proof,answer,reference=ref)
            forged = deepcopy(reply)
            forged['body']['answers'][0]['observation']['defects'][0]['frame'] = 7
            wrong = deepcopy(reference)
            wrong[-1]['diagnoses'][0]['defect_sha256'] = '0'*64
            with patch.object(RD,'open_current',side_effect=ValueError('Journal unavailable')) as opened:
                self.assertRaises(ValueError,send,okay)
                self.assertRaises(ValueError,send,forged)
                self.assertRaises(ValueError,send,reply,wrong)
                opened.assert_not_called()
                self.assertRaisesRegex(ValueError,'Journal unavailable',send,reply)
                opened.assert_called_once_with(*reference[:3],c.m,params)
            self.assertEqual(c.m.d['verdicts'],[])

    def test_challenge_scope_and_atomic_descendants(self):
        with tempfile.TemporaryDirectory() as tmp:
            m,G,root = history(tmp)
            A = m.d['artifacts']
            T._graph(A,G,root['id'])
            result = dict(reply_sha256='c'*64)
            symptom = dict(unit='one',shot='s0',rate=24,frame=1,native_i=10,defect_sha256='f'*64)
            def row(category,head='a'*64):
                return T._row(A,G,root,symptom,category,head,result)
            d = row('anatomy')
            self.assertFalse(d['actionable'])
            for other in (row('anatomy','b'*64),row('contact')):
                self.assertNotEqual(d['defect']['defect_sha256'],other['defect']['defect_sha256'])
            self.assertRaises(ValueError,row,'inferred-from-text')
            targets = {t['target']['id']:t for t in d['candidates']}
            self.assertIn('clerk-cel',targets)
            self.assertFalse({'sound-report','guard-cel','porter-cel','unrelated'}&set(targets))
            reason = 'Inert visual diagnosis exercise.'
            facts = Q.diagnosis_facts(m,d,targets['clerk-cel'],reason)
            stale = dict(target=targets['clerk-cel'],reason=reason,signature=dict(facts,sig='invalid'))
            self.assertRaisesRegex(ValueError,'foreign source/defect',Q.selected_order,
                                   A,G,m,row('anatomy','b'*64),stale,[])
            impact = Q.impact(A,G,targets['clerk-cel'],root['id'])
            self.assertTrue({'visual','master','review-job','later-owner'}<=set(impact['invalidates']))
            self.assertFalse({'guest-cel','sound-report','unrelated'}&set(impact['invalidates']))
            sound, = [t for t in row('audibility-quality-levels')['candidates']
                      if t['target']['id']=='sound-report']
            audio = Q.impact(A,G,sound,root['id'])
            self.assertEqual(set(audio['atomic_output_ids']),{'sound-report','sound-mix'})
            self.assertNotIn('visual',audio['invalidates'])
            G.need['visual']['guards'].clear()
            self.assertRaises(ValueError,T._graph,A,G,root['id'])
            G.need['visual']['guards'].add('guard-cel')
            A['clerk-cel']['version'] += 1
            self.assertRaises(ValueError,T._graph,A,G,root['id'])

    def test_existing_limit_and_no_fourth_retake(self):
        sid = 'worker'
        spec = SimpleNamespace(max_attempts=9)
        q = dict(jobs={sid:(spec,{})},claims={},ordinals={},latest={})
        for ordinal in range(1,5):
            k = str(ordinal)
            q['claims'][k] = dict(claim_id=k,ordinal=ordinal,stage=sid,status='COMPLETE')
            q['latest'][sid] = k
            q['ordinals'][sid] = ordinal
            self.assertEqual(T._remaining(q,sid),4-ordinal)
            spec.max_attempts = ordinal
            self.assertEqual(T._remaining(q,sid),0)
            spec.max_attempts = 9
        q['latest'][sid] = '3'
        self.assertRaises(ValueError,T._remaining,q,sid)
        q['latest'][sid] = '4'
        del q['claims']['2']
        self.assertRaises(ValueError,T._remaining,q,sid)


if __name__=='__main__':
    unittest.main()
