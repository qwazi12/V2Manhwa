"""Text and JSON only, using the real prepare and next-metadata fronts.

Temporary tool pins are inert non-executable text. Reader markers are
unverifiable. No worker, signature, reservation or provider is invoked.
"""
from copy import deepcopy
from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT),str(ROOT/'studio')]
from assets import scene_actor_intrinsic as A
from regress import character_setup as F, provider_tool_inputs as T
from regress import reader_stage_requests as R, typed_stage_requests as S
from studio import provider_attestation as PA, provider_stage_requests as PS
from studio import typed_design_requests as TD

DD,PC,PRQ,SAS,SI = TD.DD,TD.PC,TD.PRQ,TD.SAS,TD.SI


def design_document(project,home,scope,*,with_inputs=False):
    """Build the candidate metadata from the exact source reading."""
    from studio import typed_single_design as TSD
    graph = PC.project_structure(project,S.RUN.PL.POLICY,ROOT,home)
    src,reading = S.TS._scene_required(project,scope,home,graph,documents=True)
    by,out = graph[:2]

    def pin(i,kind,digest):
        return dict(id=i,kind=kind,version=1,fp='b'*64,sha256=digest)

    def root(sid):
        item, = out[sid]
        return pin(item['id'],item['kind'],item['hash'])

    raw = root(TD.STORY)
    scope = SAS.source_scope(src,reading,raw['sha256'])
    common = dict(source=raw,normalized=pin('story-source','story-source',PC.sha(PC.canon(src)+b'\n')),
                  reading=pin('story-reading','story-reading',PC.sha(PC.canon(reading)+b'\n')),
                  source_event='inert-event',
                  source_artwork=False,provider_authorized=False,art_approved=False,metric_calibrated=False,
                  production_release=False)
    source = dict(format=SAS.SOURCE_RULE,source_scope=scope,
                  authority=TSD.MULTI if SAS.SA.requires_scene_assembly(reading) else TSD.SINGLE,**common)
    ap = pin(SAS.SOURCE,SAS.SOURCE,PC.digest(source))
    work = dict(format=SAS.WORK_RULE,source_authority=ap,jobs=SAS.design_jobs(scope),
                authority='SOURCE_BOUND_DESIGN_WORK_ORDERS_ONLY_NO_CURRENT_ART_OR_INTRINSIC_CALIBRATION',**common)
    wp = pin(SAS.WORK,SAS.WORK,PC.digest(work))

    def data(sid):
        return PC.strict(Path(by[sid]['files'][0]).read_bytes())

    owner = SI.compile_choices(work,source,A.auth(raw),A.auth(wp),A.auth(ap),
                               A.auth(root(TD.CHOICE)),data(TD.CHOICE))
    ip = pin(SI.MODE,TD.OA.KIND,PC.digest(owner))
    jobs = DD.scene_recipe(work,wp,owner,ip,raw,data(TD.DISPATCH),root(TD.DISPATCH))
    if with_inputs:
        return jobs,dict(source_authority=dict(pin=ap,raw=PC.canon(source)),
                         source_work=dict(pin=wp,raw=PC.canon(work)),
                         owner_intent=dict(pin=ip,raw=PC.canon(owner)))
    return jobs


class Tests(unittest.TestCase):
    home = F.Tests.home
    prepare = F.Tests.prepare
    next_metadata = T.Tests.next_metadata
    compose = S.Tests.compose

    def prepared(self,scenes=F.A,keys=TD.TOOLS,*,pending=False):
        home,spec = T.Tests.fixture(self,scenes,keys)
        roots,protocol = R.fixture(home,given=spec,pending=pending)
        for k in ('reader_roster','reader_pair','reading_review','reader_attestations'):
            spec[k] = roots[k]
        spec['reader_protocol'] = protocol
        report,args = self.prepare(home,spec)
        _,project,current = F.APP.prepared(*args)
        self.assertTrue(current['production_blocking'])
        return home,project,F.load(report['outputs']['production-scope.json'])

    def test_shared_request_and_observations(self):
        h,p,s = self.prepared()
        closed = self.compose(h,p,s,128)
        p,s = closed['project'],closed['scope']
        b = s['bindings']
        self.assertEqual(len(s['cast']),2)
        self.assertEqual([st['id'] for st in p['stages'] if
                          any(o['kind']==DD.JOB_KIND for o in st.get('makes',()))],[TD.JOB])
        self.assertFalse({TD.ROLE,TD.JOB,'plan','original-plan','character-source-context',
                          'original-design-intent','design-work-orders'}.intersection(b))
        self.assertFalse(any(k.startswith(('design-art-jobs@','design-provider-request@',TD.PREFIX))
                             for k in b))
        self.assertEqual(next(r for r in closed['remaining'] if r['role']=='plan')['status'],'WAIT_LOCAL_PLAN')
        added = {d['role']:d['stage'] for d in closed['added']}
        job = R.stage(p,TD.JOB)
        st = R.stage(p,added[TD.ROLE])
        self.assertEqual(st['inputs'][:5],[TD.JOB,*job['inputs']])
        self.assertEqual(st['inputs'][-4:],[R.stage(p,b[k][0])['inputs'][0] for k in TD.TOOLS])
        self.assertEqual(st['guard_inputs'],sorted(R.stage(p,b[k][0])['makes'][0]['id'] for k in TD.TOOLS))
        self.assertEqual(st['needs'][-8:],[b[k+'-input'][0] for k in TD.TOOLS]+[b[k][0] for k in TD.TOOLS])
        self.assertIn(st['id'],s['auxiliary'])
        self.assertTrue(TD.verify_declaration(p,st))
        for kind in PA.KINDS:
            o = R.stage(p,added[TD.PREFIX+kind])
            self.assertIn(o['id'],s['auxiliary'])
            self.assertEqual(o['inputs'],[st['makes'][0]['id']])
            self.assertEqual(o['needs'],[st['id']])
            self.assertEqual(o['makes'],[PA.declaration(o['id'],TD.ROLE,kind)])
            self.assertTrue(TD.verify_declaration(p,o))
        graph = PC.project_structure(p,S.RUN.PL.POLICY,ROOT,h)
        req = PC.requirements('typed-text',s['audio_mode'],s['cast'],s['rates'],s['sound_mode'],
                              s['character_mode'],s['render_mode'],s['environment_mode'])
        from studio import provider_readiness_stage as RD
        for role,kind in zip(RD.roles(TD.ROLE),RD.KINDS):
            record = R.stage(p,added[role])
            self.assertEqual(record['inputs'],RD.proposal(st,kind)['inputs'])
            self.assertIn(record['id'],s['auxiliary'])
            self.assertNotIn(role,b)
            self.assertTrue(RD.verify_declaration(p,record))
        preflight = R.stage(p,added[TD.PREFLIGHT])
        self.assertEqual(preflight['needs'],[st['id'],*(added[TD.PREFIX+k] for k in PA.KINDS)])
        self.assertIn(preflight['id'],s['auxiliary'])
        self.assertTrue(TD.verify_declaration(p,preflight))
        budget,ledger=[R.stage(p,added[k]) for k in TD.POSITIONS]
        self.assertEqual(budget['inputs'],[st['id']])
        self.assertEqual(ledger['inputs'],[st['id'],budget['id']])
        for stage in (budget,ledger):
            self.assertTrue(TD.verify_declaration(p,stage))
            self.assertIn(stage['id'],s['auxiliary'])
        before = deepcopy(s)
        rules,checked = TD.context(p,s,req,graph,h)
        self.assertFalse(list(PS.request_faults(rules,checked,graph,h)))
        self.assertFalse(list(PS.attestation_faults(rules,checked,graph,h)))
        self.assertFalse(list(TD.PP.faults(rules,checked,graph,h)))
        self.assertFalse(list(TD.PF.faults(rules,checked,graph,h)))
        self.assertFalse(list(RD.faults(rules,checked,graph,h,scope=s)))
        self.assertTrue(list(RD.faults(rules,checked,graph,h,scope={})))
        self.assertTrue(list(PS.request_faults(req,b,graph,h)))
        self.assertTrue(list(PS.attestation_faults(req,b,graph,h)))
        self.assertEqual(s,before)
        self.assertNotIn(TD.ROLE,req)
        from studio import character_stage_requests as CSR, next_metadata as NM
        current=CSR._current(s,p['character_order_scope'])
        rebuilt=NM.prepared_scope(PC.canon(p),current,h)
        self.assertEqual(rebuilt['bindings'],b)
        self.assertCountEqual(rebuilt['auxiliary'],s['auxiliary'])
        self.assertEqual(self.compose(h,p,rebuilt,128)['added'],[])
        self.assertEqual(self.compose(h,p,s,128)['added'],[])

    def test_missing_original_or_reader_and_single_world(self):
        for missing in TD.TOOLS:
            with self.subTest(missing=missing):
                h,p,s = self.prepared(keys=[k for k in TD.TOOLS if k!=missing])
                row, = [r for r in self.next_metadata(h,p,s)['roles'] if r['role']==TD.ROLE]
                self.assertIn(missing+'-input',row['missing'])
                self.assertIn(missing,row['missing'])
                self.assertIsNone(row['proposal'])
                self.assertFalse(row.get('proposals') or row['provider_authorized'])
        for scenes,pending in ((F.B,False),(F.A,True)):
            h,p,s = self.prepared(scenes,pending=pending)
            self.assertNotIn(TD.ROLE,[r['role'] for r in self.next_metadata(h,p,s)['roles']])

    def test_unbound_substituted_and_duplicate_inputs(self):
        h,p,s = self.prepared()
        result = self.compose(h,p,s,128)
        added = {d['role']:d['stage'] for d in result['added']}
        for case in ('wrong-parent','swapped-tools','removed-proof','substituted-proof',
                     'substituted-source','wrong-observation','wrong-budget','wrong-ledger','wrong-preflight','wrong-readiness','duplicate','singleton','hidden'):
            with self.subTest(case=case):
                p,s = deepcopy((result['project'],result['scope']))
                st = R.stage(p,added[TD.ROLE])
                if case=='wrong-parent':
                    st['inputs'][1:3] = reversed(st['inputs'][1:3])
                elif case=='swapped-tools':
                    st['inputs'][-2:] = reversed(st['inputs'][-2:])
                elif case=='removed-proof':
                    drop = st['guard_inputs'].pop()
                    st['needs'].remove(drop)
                elif case=='substituted-proof':
                    st['guard_inputs'][0],st['inputs'][-1] = st['inputs'][-1],st['guard_inputs'][0]
                elif case=='substituted-source':
                    R.stage(p,TD.JOB)['inputs'][2:] = reversed(st['inputs'][3:5])
                elif case=='wrong-observation':
                    R.stage(p,added[TD.PREFIX+PA.AUTH])['makes'][0]['request_role'] = 'art-provider-request'
                elif case=='wrong-readiness':
                    R.stage(p,added['scene-design-readiness'])['inputs'].reverse()
                elif case=='wrong-preflight':
                    R.stage(p,added[TD.PREFLIGHT])['inputs'].reverse()
                elif case=='wrong-budget':
                    R.stage(p,added['scene-design-budget'])['makes'][0]['request_role']='art-provider-request'
                elif case=='wrong-ledger':
                    R.stage(p,added['scene-design-ledger'])['inputs'].reverse()
                elif case=='duplicate':
                    clone = deepcopy(st)
                    clone['id'] = 'duplicate-request'
                    clone['makes'] = [PRQ.declaration(clone['id'],TD.ROLE)]
                    p['stages'].append(clone)
                    s['auxiliary'].append(clone['id'])
                elif case=='singleton':
                    st['makes'][0]['role'] = 'design-provider-request@'+s['cast'][0]
                elif case=='hidden':
                    s['auxiliary'].remove(st['id'])
                self.next_metadata(h,p,s,status=3)

    def test_complete_cast_and_exact_job_selection(self):
        h,p,s = self.prepared()
        doc = design_document(p,h,s)
        jobs = [j['id'] for j in doc['jobs']]
        PRQ._subject(TD.ROLE,p,doc,jobs)
        for invalid in (jobs[1:],list(reversed(jobs)),jobs+[jobs[0]]):
            with self.assertRaises(ValueError):
                PRQ._subject(TD.ROLE,p,doc,invalid)
        for case in ('wrong-job','missing-actor','foreign-identity','stale-story'):
            with self.subTest(case=case):
                bad = deepcopy(doc)
                row = bad['jobs'][0]
                who = row['subject']['plan_subject']
                if case=='wrong-job':
                    other, = [actor for actor in s['cast'] if actor!=who]
                    row['work_job'] = p['character_order_scope']['actors'][other]['canonical_job']
                elif case=='missing-actor':
                    bad['jobs'] = [r for r in bad['jobs'] if r['subject']['plan_subject']!=who]
                elif case=='foreign-identity':
                    row['subject']['canonical_entity'] += '-changed'
                elif case=='stale-story':
                    next(r for r in bad['references'] if r['kind']=='data')['sha256'] = 'f'*64
                row['id'] = DD.AD.digest({k:v for k,v in row.items() if k!='id'})
                bad['jobs'].sort(key=lambda j:j['id'])
                bad['jobs_sha256'] = DD.AD.digest({k:v for k,v in bad.items() if k!='jobs_sha256'})
                with self.assertRaises(ValueError):
                    PRQ._subject(TD.ROLE,p,bad,[j['id'] for j in bad['jobs']])


if __name__=='__main__':
    unittest.main()
