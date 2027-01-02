"""Metadata-only actor views. The reviewed flags are test inputs to a pure
function, never signatures or live approvals. No media or job execution.
"""
from copy import deepcopy
from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT),str(ROOT/'studio'),str(ROOT/'character'),str(ROOT/'regress')]
from assets import design_jobs as DJ
from plan import planner
from regress import typed_actor_requests as F
from regress.source_fixture_helpers import pin
from regress.single_source_fixture import one_source
from studio import character_setup as CS, typed_actor_views as V

TA,TD,PC = F.T,F.TD,F.PC
SAS,SI,DD,W,auth = TA.SAS,TA.SI,TA.DD,TA.W,TA.A.auth


def digest(doc):
    return PC.sha(W.canon(doc)+b'\n')


def fixture(n=1,*,originals=None):
    """One source, one scene, a single shared batch, separate plan and scene jobs."""
    text,src,reading,*_ = one_source(*{1:('Ivo','conservatory','clock'),
                                      2:('Nia','greenhouse','terrarium','Sol')}[n])
    raw = pin('src:story.txt','data',PC.sha(text.encode()))
    scope = SAS.source_scope(src,reading,raw['sha256'])
    source_jobs = SAS.design_jobs(scope)
    subjects = []
    for job in source_jobs:
        s = job['subject']
        actor = s['kind']=='character'
        subjects.append(dict(plan_subject=s['source_entity'],kind=s['kind'],
            canonical_entity=s['canonical_entity'],style='test only',palette={'ink':[30,40,50]},
            metric={'height_m':1.7} if actor else {'width_m':1.,'height_m':2.,'depth_m':1.},
            state='coat' if actor else None,costume='test coat' if actor else None,
            hair=dict(status='absent',description='shaved') if actor else None))
    choices = dict(format=SI.CHOICES,source_sha256=raw['sha256'],subjects=subjects)
    model = dict(provider='fixture',model='metadata',version='v1',adapter='fixture',
                 tool='fixture',executable_sha256=PC.digest('inert'))
    profile = dict(audio_mode='wordless',sound_mode='procedural',character_mode='native-generated',
                   render_mode='ordinary-prop',environment_mode='native-generated')
    rates = [24,48,60]
    setup,dispatch = CS.typed(text,raw['sha256'],reading,choices,
                            dict(model=model,canvas=[128,128],production=profile),rates=rates)
    binding = TA.CSR.bind(setup['character_work'])
    orders = TA.CSR._current(dict(source_mode='typed-text',source_sha256=raw['sha256'],
                                  cast=sorted(binding['actors']),rates=rates,**profile),binding)
    common = dict(source=raw,source_event='TEST_ONLY',normalized=pin('story-source','story-source',digest(src)),
                  reading=pin('story-reading','story-reading',digest(reading)),source_artwork=False,
                  art_approved=False,provider_authorized=False,metric_calibrated=False,production_release=False)
    authority = dict(format=SAS.SOURCE_RULE,source_scope=scope,
                     authority='ORIGINAL_TYPED_SINGLE_SCENE_SOURCE_IDENTITY_AUTHORITY_ONLY',**common)
    ap = pin(SAS.SOURCE,SAS.SOURCE,digest(authority))
    work = dict(format=SAS.WORK_RULE,source_authority=ap,jobs=source_jobs,
                authority='SOURCE_BOUND_DESIGN_WORK_ORDERS_ONLY_NO_CURRENT_ART_OR_INTRINSIC_CALIBRATION',**common)
    wp = pin(SAS.WORK,SAS.WORK,digest(work))
    owner = SI.compile_choices(work,authority,auth(raw),auth(wp),auth(ap),
                               auth(pin('src:choices.json','data',digest(choices))),choices)
    ip = pin(SI.MODE,TA.OA.KIND,digest(owner))
    jobs = DD.scene_recipe(work,wp,owner,ip,raw,dispatch,pin('src:dispatch.json','data',digest(dispatch)))
    pack,pins = F._data(jobs)
    pins[SAS.SOURCE] = ap

    # Build the independent planning side with the actual planner spans.
    # These use absolute text offsets. The shared job uses source mentions.
    plan = planner.make(src,reading=reading,delivery_rates=tuple(rates))
    pp = pin('auto-plan','plan-2',digest(plan))
    record = pin('auto-character-source-context',SAS.OS.KIND,PC.digest(['test',raw,pp]))
    original = dict(format=TA.OA.FORMAT,source=auth(raw),plan=auth(pp),
                    source_record=auth(record),subjects=subjects)
    op = pin('planned-intent',TA.OA.KIND,digest(original))
    authors = TA.OA.validate(original,plan,auth(raw),auth(record))
    roles = dict(source=raw['id'],source_record=record['id'],original_intent=op['id'],plan=pp['id'])
    for p in (pp,record,op):
        pins[p['id']] = p
    planned = []
    for row in plan['characters']:
        author = authors[row['id']]
        spans = DJ._source_spans(row,plan,None)
        req = DJ._requirements('character',row,plan,None,[])
        req['original_authoring'] = dict(intent=auth(op),subject=author,
                                        authority='OWNER_AUTHORED_NOT_CANON_OR_SOURCE_IMAGE')
        req['costume_variants'] = [dict(fact_id=author['state'],value_sha256=PC.digest(author['costume']),
                                        source_spans=spans)]
        entity = author['canonical_entity']
        item = dict(scope=dict(series_id=None,chapter=None,plan_subject=row['id'],
                               canonical_entity=entity,kind='character'),source_spans=spans,
                    identity_candidates=[entity],requirements=req,status='NEW_DESIGN_REQUIRED',
                    holds=[],reusable_pack=None,dispatch_authorized=False,
                    future_authoring=dict(tool=model['tool'],model=model['model'],
                                          tool_sha256=model['executable_sha256']))
        planned.append(dict(item,job_id='design:'+PC.digest(item)))
    design = dict(format=DJ.FORMAT,version=DJ.RULES,source_mode='typed-text',roles=roles,
                  authority='PREPRODUCTION_WORK_ORDERS_ONLY_NO_ART_OR_RELEASE',
                  inputs=[auth(pins[i]) for i in sorted(roles.values())],guard_inputs=[],
                  source_authorized=True,plan_reviewed=True,plan_sha256=plan['plan_sha256'],
                  dispatch_authorized=False,jobs=planned,status='NEEDS REVIEW')
    design['jobs_sha256'] = PC.digest(design)
    pins['planned-jobs'] = pin('planned-jobs',DJ.KIND,digest(design))
    if originals is not None:
        originals.update({SI.MODE:owner,op['id']:original})
    return work,design,orders,jobs,pack,pins,dispatch


class Tests(unittest.TestCase):
    def test_complete_partition_of_one_shared_return(self):
        for n in (1,2):
            args = fixture(n)
            work,design,orders,jobs,pack,pins,dispatch = args
            before = deepcopy(args)
            views = V.derive(*args)
            V.verify(views,*args)
            self.assertEqual(args,before)
            self.assertEqual(len(views),n)
            self.assertEqual(set(views),set(orders['actors']))
            by_job = {r['job']:r['raw'] for r in pack['items']}
            planned = {r['scope']['plan_subject']:r['job_id'] for r in design['jobs']}
            combined = []
            for who,v in views.items():
                ids = sorted(j['id'] for j in jobs['jobs'] if j['subject']['plan_subject']==who)
                self.assertEqual(v['source_entity'],who)
                self.assertEqual(v['plan_job'],planned[who])
                self.assertEqual(v['scene_job'],orders['actors'][who]['canonical_job'])
                self.assertNotEqual(v['plan_job'],v['scene_job'])
                self.assertEqual(v['shared_job_set'],pins[TD.JOB])
                self.assertTrue(ids)
                self.assertEqual(v['jobs'],ids)
                self.assertEqual(v['raw'],[by_job[i] for i in ids])
                combined.extend(ids)
                for key in ('execution_authorized','provider_authorized','production_release'):
                    self.assertIs(v[key],False)
            self.assertEqual(sorted(combined),sorted(by_job))

    def test_view_edits_do_not_replay(self):
        args = fixture(2)
        expected = V.derive(*args)
        a,b = sorted(expected)
        for fault in ('omit','duplicate','other-actor','swapped','unrelated-raw','order','plan','grant'):
            views = deepcopy(expected)
            left,right = views[a],views[b]
            if fault=='omit':
                views.pop(b)
            elif fault=='duplicate':
                left['jobs'].append(left['jobs'][0])
                left['raw'].append(left['raw'][0])
            elif fault=='other-actor':
                for k in ('jobs','raw'):
                    left[k][0] = right[k][0]
            elif fault=='swapped':
                views[a],views[b] = right,left
            elif fault=='unrelated-raw':
                left['raw'][0] = right['raw'][0]
            elif fault=='order':
                left['raw'].reverse()
                left['jobs'].reverse()
            elif fault=='plan':
                left['plan_job'] = left['scene_job']
            else:
                left['provider_authorized'] = True
            with self.subTest(fault=fault),self.assertRaises(ValueError):
                V.verify(views,*args)

    def test_independent_current_inputs_required(self):
        args = fixture(2)
        for fault in ('missing-actor','wrong-order','source','plan','owner','design','duplicate-design',
                      'dispatch','intent','work','pack','candidate','partial','model','role','unreviewed'):
            bad = deepcopy(args)
            work,design,orders,jobs,pack,pins,dispatch = bad
            a,b = sorted(orders['actors'])
            if fault=='missing-actor':
                orders['actors'].pop(a)
            elif fault=='wrong-order':
                orders['actors'][a]['canonical_job'] = orders['actors'][b]['canonical_job']
            elif fault in ('source','plan','owner'):
                i = design['roles']['original_intent' if fault=='owner' else fault]
                pins[i] = dict(pins[i],version=2)
            elif fault=='design':
                pins['planned-jobs'] = dict(pins['planned-jobs'],sha256=PC.digest('other'))
            elif fault=='duplicate-design':
                pins['other'] = dict(pins['planned-jobs'],id='other')
            elif fault=='dispatch':
                dispatch['work_jobs'] = dispatch['work_jobs'][:1]
            elif fault=='intent':
                i = jobs['intent']['id']
                pins[i] = dict(pins[i],version=2)
            elif fault=='work':
                work['source_event'] = 'other'
            elif fault=='pack':
                pack['items'].pop()
            elif fault=='candidate':
                i = pack['items'][0]['raw']['id']
                pins[i] = dict(pins[i],version=2)
            else:
                # Internally re-sealed plan, still incompatible with the dispatch.
                row = design['jobs'][0]
                if fault=='partial':
                    design['jobs'].pop()
                elif fault=='model':
                    row['future_authoring']['model'] = 'another'
                elif fault=='role':
                    row['requirements']['views'].pop()
                else:
                    design['plan_reviewed'] = False
                row['job_id'] = 'design:'+PC.digest({k:v for k,v in row.items() if k!='job_id'})
                design['jobs_sha256'] = PC.digest({k:v for k,v in design.items() if k!='jobs_sha256'})
                pins['planned-jobs'] = dict(pins['planned-jobs'],sha256=digest(design))
            with self.subTest(fault=fault),self.assertRaises(ValueError):
                V.derive(*bad)


if __name__=='__main__':
    unittest.main(verbosity=2)
