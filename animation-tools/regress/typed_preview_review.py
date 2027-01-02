"""Unsigned preview review metadata. Nothing is registered or approved.

These synthetic frame references do not name files. The acceptance paths
only see rejection histories and must refuse them before opening any file.
"""
from copy import deepcopy
from pathlib import Path
import sys
from types import SimpleNamespace
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT),str(ROOT/'studio')]
from studio import typed_preview_review as R
from motion import preview_technical as T, preview_visual as PV
from regress.source_fixture_helpers import pin


def fixture(rate,pose,*,shift=False):
    pins = {}
    def ref(i,kind,doc=None):
        name = f'inert-{rate}-{pose}-{i}'
        digest = T.W.sha(T.W.canon(doc)+b'\n') if doc is not None else T.BP.digest([name,kind])
        pins[name] = pin(name,kind,digest)
        return deepcopy(pins[name])

    guide = ref('guide',T.NG.NUMERICAL_KIND)
    frames = [dict(n=n,i=tick,shot='fixture-shot') for n,tick in enumerate(range(0,20,240//rate))]
    if shift:
        # Bind every dependent digest to the same wrong tick. Metadata
        # agreement alone must not replace the independent 240 Hz clock.
        frames[-1]['i'] += 1
    scene = dict(rate=rate,pose=pose,guide=guide,frames=frames)
    plan = dict(format=T.FORMAT,version=T.RULES,authority='NONRELEASE_TECHNICAL_PREVIEW_PLAN_ONLY',
                scene=scene,alignment_scope=[dict(f,geometry_sha256=T.BP.digest(f)) for f in frames],
                provider_authorized=False,production_release=False)
    tech = ref('plan',T.KIND,plan)
    visuals,alignments,judgements = [],[],[]
    for f in frames:
        n = f['n']
        clock = dict(frame=n,i=f['i'],fps=rate,shot=f['shot'])
        visual = dict(format=PV.JUDGE_RULE,authority='INDEPENDENT_VISUAL_PREVIEW_ONLY',
                      production_release=False,plan=tech,guide=guide,scope=clock,
                      picture=ref('picture-'+str(n),T.RGBA),measurement=dict(verdict='PASS'))
        visuals.append(visual)
        alignments.append(dict(n=n,artifact=ref('alignment-'+str(n),T.ALIGN)))
        judgements.append(dict(n=n,artifact=ref('visual-'+str(n),PV.JUDGE,visual)))
    acceptance = dict(format='native-preview-acceptance-1',plan=tech,guide=guide,
                      rate=rate,pose=pose,alignments=alignments,visuals=judgements,
                      authority='PRIVATE_MEASURED_PREVIEW_ALIGNMENT_ONLY',production_release=False)
    scope = dict(artifact=ref('acceptance',T.ACCEPT,acceptance),plan=tech,guide=guide,rate=rate,pose=pose,
                 alignment_scope_sha256=T.BP.digest(alignments),visual_scope_sha256=T.BP.digest(judgements),
                 frames=list(range(len(frames))),authority=acceptance['authority'],production_release=False)
    return deepcopy(scope),deepcopy(plan),deepcopy(acceptance),deepcopy(visuals),pins


class Tests(unittest.TestCase):
    def test_rejection_cannot_be_hidden_by_a_later_verdict(self):
        class History:
            # Use the actual latest-verdict lookup on inert data, without a
            # path, trust registry, reviewer, witness or signed decision.
            verdict = T.NG.CEL.Manifest.verdict

        m = History()
        for rate in (24,48,60):
            scope,*_ = fixture(rate,'physical')
            a = scope['artifact']
            i = a['id']
            m.d = dict(artifacts={i:a},verdicts=[])
            context = SimpleNamespace(id=i,m=m)
            common = dict(artifact=i,version=a['version'],fp=a['fp'],sha256=a['sha256'],
                          gate=T.REVIEW,rule_version=T.REVIEW_RULE)
            passed = dict(common,verdict='PASS',evidence=[dict(verdict='PASS')])
            failed = dict(common,verdict='FAIL',evidence=[dict(verdict='FAIL')])
            self.assertIsNone(T.review_decision(m,i))
            for earlier in (failed,dict(failed,rule_version='prior-rule'),
                            dict(failed,sha256='0'*64),dict(failed,verdict='PASS')):
                with self.subTest(rate=rate,earlier=earlier):
                    m.d['verdicts'] = [earlier,passed]
                    self.assertIs(m.verdict(i,T.REVIEW,T.REVIEW_RULE),passed)
                    with self.assertRaisesRegex(ValueError,'prior preview rejection'):
                        R.A._review(m,None,i,None,None)
                    row, = T.acceptance_gate(context)
                    self.assertEqual(row['verdict'],'FAIL')
                    self.assertIn('prior preview rejection',row['observed'])
            # The lookup alone conveys no approval. A different work version,
            # fingerprint, artifact or gate cannot reject the selected review.
            for earlier in (dict(failed,version=a['version']+1),dict(failed,fp='0'*64),
                            dict(failed,artifact='other'),dict(failed,gate='other')):
                m.d['verdicts'] = [earlier]
                self.assertIsNone(T.review_decision(m,i))
                m.d['verdicts'].append(passed)
                self.assertIs(T.review_decision(m,i),passed)
            # Changing rule versions must not conceal a later rejection either.
            m.d['verdicts'] = [passed,dict(failed,rule_version='different-rule')]
            with self.assertRaisesRegex(ValueError,'prior preview rejection'):
                T.review_decision(m,i)

    def test_unsigned_and_unqualified(self):
        with self.assertRaises(ValueError):
            R.stage(None,None)

    def test_only_current_frames_and_pictures(self):
        for rate in (24,48,60):
            for pose in ('physical','drawing'):
                with self.subTest(rate=rate,pose=pose):
                    args = fixture(rate,pose)
                    scope,plan,acceptance,visuals,pins = args
                    units = R.units(*args)
                    from studio import independent_reviewer as IR
                    packet = IR._payload(dict(format=R.HUMAN_RULE,rate=rate,units=units,
                        frames_n=len(units),acceptance=scope['artifact'],source_work=scope['plan']))
                    self.assertEqual(packet['approved_plan'],scope['plan'])
                    self.assertEqual(packet['work'],scope['artifact'])
                    self.assertEqual([q['picture'] for q in packet['units']],[v['picture'] for v in visuals])
                    for q in packet['units']:
                        self.assertEqual(set(q),{'id','question','frames','frame_ids','frame_ids_sha256',
                                                 'scope_sha256','picture'})
                    self.assertEqual(len(units),len(scope['frames']))
                    self.assertEqual([q['scope']['picture'] for q in units],[v['picture'] for v in visuals])
                    self.assertEqual(len({q['id'] for q in units}),len(units))
                    with self.assertRaises(ValueError):
                        R.units(*fixture(rate,pose,shift=True))
                    for q in units:
                        for key in ('measurement','verdict','approved','reviewer'):
                            self.assertNotIn(key,q)
                            self.assertNotIn(key,q['scope'])
                    for fault in ('wrong-rate','wrong-pose','missing','reversed','duplicate','tick',
                                  'shot','geometry','alignment','judgement','stale-image','uncertain'):
                        with self.subTest(fault=fault):
                            s,p,a,v,current = deepcopy(args)
                            if fault=='wrong-rate':
                                s['rate'] = 60 if rate==24 else 24
                            if fault=='wrong-pose':
                                s['pose'] = 'physical' if pose=='drawing' else 'drawing'
                            if fault=='missing':
                                v.pop()
                            if fault=='reversed':
                                v.reverse()
                            if fault=='duplicate':
                                s['frames'][-1] = s['frames'][0]
                            if fault=='tick':
                                p['alignment_scope'][-1]['i'] += 1
                            if fault=='shot':
                                v[-1]['scope']['shot'] = 'foreign-shot'
                            if fault=='geometry':
                                p['alignment_scope'][0]['geometry_sha256'] = '0'*64
                            if fault=='alignment':
                                a['alignments'].pop()
                            if fault=='judgement':
                                a['visuals'].reverse()
                            if fault=='stale-image':
                                current[v[0]['picture']['id']]['version'] += 1
                            if fault=='uncertain':
                                v[0]['measurement']['verdict'] = 'NEEDS REVIEW'
                            with self.assertRaises(ValueError):
                                R.units(s,p,a,v,current)

    def test_only_current_measured_alignment_with_pending_review(self):
        scope,*_ = fixture(48,'drawing')
        artifact = scope['artifact']
        i = artifact['id']
        # T.rows only needs immutable artifact fields for its JSON projection.
        context = SimpleNamespace(id=i,m=SimpleNamespace(d=dict(artifacts={i:artifact})))
        rows = T.rows(context,'PVT-ACCEPT-01','PASS','inert measurement row',
                      units=[str(n) for n in scope['frames']],version=T.ACCEPT_RULE)
        rows += T.rows(context,'PVT-ACCEPT-02','NEEDS REVIEW','unsigned',
                       version=T.ACCEPT_RULE,kind='declared')
        R.measurement(scope,rows)
        for fault in ('missing','duplicate','incomplete','reordered','stale','failed'):
            with self.subTest(fault=fault):
                changed = deepcopy(rows)
                if fault=='missing':changed.pop()
                if fault=='duplicate':changed.append(changed[0])
                if fault=='incomplete':changed[0]['units'].pop()
                if fault=='reordered':changed[0]['units'].reverse()
                if fault=='stale':changed[0]['evidence']['version']+=1
                if fault=='failed':changed[0]['verdict']='FAIL'
                with self.assertRaises(ValueError):
                    R.measurement(scope,changed)


if __name__=='__main__':
    unittest.main()
