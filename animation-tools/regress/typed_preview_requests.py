"""Unsigned typed prepare, declaration replay and live refusal. Metadata only.

No executable, observer, current authority, output or approval is supplied.
The two descriptor headers below cannot satisfy any runtime source gate.
"""
from copy import deepcopy
from pathlib import Path
import sys
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT),str(ROOT/'studio')]
from regress import typed_audio_intent as A, typed_picture_requests as P, typed_layout_inputs as I
from studio import typed_preview_requests as V, chapter_advance as CA, typed_plan_bindings as TP

F,PC = A.F,V.PC
B,C = V.BACKEND,V.CAPABILITY


def add(home,spec,roles):
    if roles:
        spec['factory'][V.FIELD] = {
            k:F.ref(home,k+'.json',dict(format=V.ROLES[k][2],fixture='unsigned metadata only'))
            for k in roles}
    return spec


class Tests(unittest.TestCase):
    home = F.Tests.home
    prepare = F.Tests.prepare
    next_metadata = A.Tests.next_metadata

    def fixture(self,story=F.A,roles=(B,C)):
        h,spec = A.Tests.fixture(self,story)
        return h,add(h,spec,roles)

    def test_exact_original_sources_and_missing_inputs(self):
        for story,roles in ((F.A,(B,C)),(F.B,(C,)),(F.B,())):
            with self.subTest(roles=roles):
                h,spec = self.fixture(story,roles)
                refs = spec['factory'].get(V.FIELD,{})
                report,args = self.prepare(h,spec)
                _,p,current = F.APP.prepared(*args)
                s = F.load(report['outputs']['production-scope.json'])
                self.assertEqual(F.load(report['outputs']['factory-spec.json']).get(V.FIELD,{}),refs)
                graph = PC.project_structure(p,P.RUN.PL.POLICY,ROOT,h)
                by,out = graph[:2]
                actual = V.bindings(p,by,out,h)
                self.assertEqual(actual,{k:[V.ROOTS[k]] for k in roles})
                self.assertEqual({k:v for k,v in s['bindings'].items() if k in V.ROLES},actual)
                for k in roles:
                    sid, = actual[k]
                    dept,kind,_ = V.ROLES[k]
                    self.assertEqual(by[sid]['department'],dept)
                    self.assertEqual(current['inputs'][k],dict(refs[k],stage=sid,id=kind+':'+k))
                    self.assertTrue(out[sid][0]['source'])
                    self.assertFalse(Path(refs[k]['path']).stat().st_mode & 0o111)
                    for scene in report['department_stage_setup']['scenes']:
                        self.assertEqual(scene['roles'][k]['stages'],[sid])
                        self.assertEqual(scene['roles'][k]['status'],'DECLARED_NOT_APPROVED')
                proposed = self.next_metadata(h,p,s)
                self.assertFalse(proposed['media_authorized'] or proposed['release_authorized'])
                if set(roles)==set(V.ROLES):
                    roots = V.sources(p,h,graph,s)
                    expected = V.DB.preview_documents([24,48,60])
                    self.assertEqual(set(roots),expected.keys()|V.ROLES.keys())
                    self.assertEqual(len(roots),len(set(roots.values())))
                    for key,d in expected.items():
                        self.assertEqual(F.load(out[s['bindings'][key][0]][0]),d)
                else:
                    with self.assertRaisesRegex(V.DB.SP.Missing,B):
                        V.sources(p,h,graph,s)

    def test_replacement_or_stale_original_refused(self):
        for fault in ('alias','wrong-format','unknown-role','wrong-digest','extra-key','symlink'):
            with self.subTest(fault=fault):
                h,spec = self.fixture(F.B)
                refs = spec['factory'][V.FIELD]
                if fault=='alias':refs[B] = refs[C]
                elif fault=='wrong-format':refs[B],refs[C] = refs[C],refs[B]
                elif fault=='unknown-role':refs['preview-worker'] = refs.pop(B)
                elif fault=='wrong-digest':refs[C]['sha256'] = '0'*64
                elif fault=='extra-key':refs[B]['approved'] = True
                else:
                    link = h/'linked.json'
                    link.symlink_to(refs[C]['path'])
                    refs[C]['path'] = str(link)
                self.prepare(h,spec,expected=2)
        h,spec = self.fixture(F.B)
        report,args = self.prepare(h,spec)
        _,project,_ = F.APP.prepared(*args)
        s = F.load(report['outputs']['production-scope.json'])
        wrong = deepcopy(s)
        wrong['auxiliary'] += wrong['bindings'].pop(C)
        self.next_metadata(h,project,wrong,3)
        changed = deepcopy(spec)
        del changed['factory'][V.FIELD]
        entry = F.ref(h,'other-entry.json',changed)
        report2 = F.ref(h,'other-report.json',dict(report,entry_spec_sha256=entry['sha256']))
        with self.assertRaisesRegex(ValueError,'preview inputs differ'):
            F.APP.prepared(entry['path'],entry['sha256'],report2['path'],report2['sha256'])
        F.ref(h,C+'.json',dict(format=V.ROLES[C][2],fixture='changed'))
        self.next_metadata(h,project,s,3)

    def test_two_local_guides_require_private_review_before_proposal(self):
        # Add only the two source descriptors to the original fixture builder.
        # Every prepare, verification and declaration method remains unchanged.
        original = I.entry
        def entry(h,*args,**kwargs):
            return add(h,original(h,*args,**kwargs),(B,C))
        with patch.object(I,'entry',entry):
            h,p,s,orders,report = P.fixture(self)
        batch = P.requests(report)
        doc,scope = P.S.successor(h,p,s,batch)
        graph = PC.project_structure(doc,P.RUN.PL.POLICY,ROOT,h)
        rows = scope[TP.FIELD]
        ids = V.guide_ids(graph,rows)
        self.assertEqual(ids,[q['id'] for q in batch if q['mode']==V.DB.GW.NUMERICAL_MODE])
        self.assertEqual(len(ids),2)
        # Descriptor roots alone contain no private stage. They must be
        # registered in the run with this exact metric work and its grant.
        from studio import typed_layout_discovery as D
        target,_ = D._target(doc)
        roots = set(V.ROOTS.values())
        roster = [dict(stage=k,makes=[o['id'] for o in graph[1][k]],draft=False,
                       state='CURRENT' if k==target else 'REGISTERED') for k in sorted(roots|{target})]
        grant = dict(stages=D.MA.roster(doc,[target],D.RUN.coordinator_mode,D.RUN.MEDIA_MODES))
        self.assertEqual(V._source_roster(graph,target,roster,grant),roots)
        for sid in roots|{target}:
            with self.assertRaises(ValueError):
                V._source_roster(graph,target,[r for r in roster if r['stage']!=sid],grant)
        with self.assertRaises(ValueError):
            V._source_roster(graph,target,roster,dict(stages=[]))
        with self.assertRaises(ValueError):
            V._source_roster(graph,target,roster+[roster[0]],grant)
        self.assertEqual(len(V.sources(doc,h,graph,scope)),8)
        wrong = deepcopy(rows)
        wrong[1]['camera'] = wrong[0]['camera']
        with self.assertRaises(ValueError):
            V.guide_ids(graph,wrong)
        wrong = deepcopy(scope)
        a,b = list(V.DB.preview_documents(scope['rates']))[:2]
        wrong['bindings'][a],wrong['bindings'][b] = wrong['bindings'][b],wrong['bindings'][a]
        with self.assertRaises(ValueError):
            V.sources(doc,h,graph,wrong)
        ref = F.ref(h,'unsigned.json',doc)
        with patch.object(CA,'store_next',side_effect=AssertionError('wrote an unsigned graph')), \
             patch.object(V.DB,'preview',side_effect=AssertionError('unapproved guide consumed')):
            held = V.after_guides(None,doc,h,ref['path'],ref['sha256'],[],graph,scope,orders)
        self.assertEqual(held['status'],'HELD')
        self.assertFalse(held['executed_next_graph'] or held['next_project'] or held['release_authorized'])


if __name__=='__main__':
    unittest.main()
