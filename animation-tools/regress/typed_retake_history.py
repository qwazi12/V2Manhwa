"""Inert data only. No Manager writes, execution, authorization or live proof."""
from copy import deepcopy
from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT),str(ROOT/'studio')]
from studio import typed_retake_history as H

M,D = H.M,H.M.D
SOURCE = M.digest('inert source descriptor')


def pins(n):
    return dict(project_sha256=M.digest(['project',n]),scope_sha256=M.digest(['scope',n]),
                config_sha256=M.digest(['config',n]),stage_count=n+1,job_count=n)


def raw(sid):
    return M.digest(['definition',sid])


def job(sid,n,*deps):
    gen = pins(n)
    key = M.digest([raw(sid),gen['config_sha256'],gen['scope_sha256']])
    spec = D.Stage(sid,deps,(D.Output(sid+'.out',sid+'.json'),),(('cpu',1),),key,1,30)
    return dict(stage=spec.record(),department='motion',inputs=['source'],
                output_kinds={sid+'.out':'data'},capabilities=['python'],quote_micro=0)


def add(journal,kind,body):
    n = len(journal['events'])
    e = dict(seq=n,time_ns=n+1,type=kind,body=body,prev=journal['head'])
    e['sha256'] = M.event_hash(e)
    journal['events'].append(e)
    journal['head'] = e['sha256']
    return e


def initial(plan=None):
    if plan is None:
        worker = dict(departments=['motion'],capabilities=['python'],slots=1,no_paid=True)
        plan = dict(format=M.PLAN,project='inert',policy_sha256=M.digest('policy'),
                    budget=dict(cap_micro=0,wall_ns=10**9),quotas=dict(workers=1,cpu=1),
                    departments=dict(motion=1),workers=dict(w=worker),required_stages=['a'],
                    release_requested=False,jobs=[job('a',1)])
    journal = dict(format=M.FORMAT,events=[],head='0'*64)
    add(journal,'INIT',dict(plan=plan))
    return journal,plan


def finish(journal,row,parents=(),*,claimed=False,blocked=False):
    spec = M.stage_from(row['stage'])
    sid = spec.id
    source = D.Ref('source',1,M.digest('source fp'),M.digest('source bytes'))
    snap = D.Snapshot((source,*parents),M.digest(['policy',sid]))
    key = D.key(spec,snap)
    ref = D.Ref(sid+'.out',1,M.digest([sid,'fp']),M.digest([sid,'bytes']))
    attempt = 'attempt-'+sid
    claim = dict(claim_id='claim-'+sid,stage=sid)
    add(journal,'CLAIM',dict(claim,worker='w',department='motion',snapshot=snap.record(),
        key=key,target_ids=[ref.id],expires_ns=1000,reserved_micro=0,ordinal=1))
    if claimed:
        return
    add(journal,'BEGIN',dict(claim,worker='w',attempt=attempt,definition_sha256=spec.definition_sha256,
                             snapshot_sha256=M.digest(snap.record()),deadline_ns=900))
    receipt = D.Receipt(sid,key,attempt,1,snap,(ref,),blocked)
    add(journal,'FINISH',dict(claim,outcome='COMPLETE',receipt=receipt.record(),error='',
        cost=dict(exact_micro=0,measured_micro=0,refs=[],pins=[]),terminal_evidence=None))
    return ref


def proposal(journal,plan,sid):
    n = len(plan['jobs'])
    row = job(sid,n+1,plan['required_stages'][-1])
    new = dict(plan,jobs=[*plan['jobs'],row],required_stages=[*plan['required_stages'],sid])
    body = dict(format=H.FORMAT,prior_head=journal['head'],prior_plan_sha256=M.digest(plan),
                next_plan_sha256=M.digest(new),source_sha256=SOURCE,grant_sha256=M.digest(['grant',n]),
                before=pins(n),after=pins(n+1),definitions=list(map(raw,new['required_stages'])),
                jobs=[deepcopy(row)])
    return body,new


def preview(j,b):
    return H.preview(j,j['head'],b,source_sha256=SOURCE,grant_sha256=M.digest(['grant',1]))


def replay(j,b,history=()):
    q = M.replay(j)
    event = add(deepcopy(j),H.EVENT,b)
    return H.replay(q['plan'],q['claims'],q['latest'],q['receipts'],q['ordinals'],history,event)


class Tests(unittest.TestCase):
    def test_preview_preserves_every_prior_byte_and_creates_no_claim(self):
        j,p = initial()
        finish(j,p['jobs'][0])
        body,new = proposal(j,p,'b')
        old = M.canonical([j,body])
        plan = preview(j,body)
        self.assertEqual(plan,new)
        plan['jobs'][0]['stage']['timeout'] = 2
        plan['jobs'][1]['inputs'].clear()
        self.assertEqual(old,M.canonical([j,body]))
        self.assertEqual(M.replay(j)['ordinals'],{'a':1})

    def test_pinned_structural_replay_only(self):
        j,p = initial()
        a = finish(j,p['jobs'][0])
        before = deepcopy(j)
        body,second = proposal(j,p,'b')
        add(j,H.EVENT,body)
        self.assertRaises(M.ManagerError,M.replay,j)
        self.assertRaises(M.ManagerError,M.replay,j,typed_head=before['head'])
        q = M.replay(j,typed_head=j['head'])
        self.assertEqual(q['plan'],second)
        self.assertEqual(q['ordinals'],{'a':1})
        self.assertEqual(q['receipts']['a'].outputs,(a,))
        self.assertEqual(len(q['typed_history']),2)
        finish(j,second['jobs'][1],(a,))
        body,third = proposal(j,second,'c')
        self.assertEqual(H.preview(j,j['head'],body,source_sha256=SOURCE,
                                   grant_sha256=body['grant_sha256']),third)
        add(j,H.EVENT,body)
        self.assertRaises(M.ManagerError,M.replay,j)
        saved = deepcopy(j)
        r = M.replay(j,typed_head=j['head'])
        self.assertEqual(j,saved)
        self.assertEqual(r['plan'],third)
        self.assertEqual(r['ordinals'],{'a':1,'b':1})
        self.assertEqual(r['typed_history'][:-1],q['typed_history'])
        self.assertEqual(j['events'][:len(before['events'])],before['events'])
        j['events'][-1]['body']['jobs'][0]['stage']['max_attempts'] = 2
        self.assertRaises(M.ManagerError,M.replay,j,typed_head=j['head'])

    def test_waits_for_genuine_history(self):
        for state in ('absent','claimed','blocked'):
            j,p = initial()
            if state!='absent':
                finish(j,p['jobs'][0],claimed=state=='claimed',blocked=state=='blocked')
            body,_ = proposal(j,p,'b')
            with self.subTest(state=state),self.assertRaises(
                    H.MissingHistory if state!='claimed' else M.ManagerError):
                preview(j,body)

    def test_clearing_a_blocked_bit_without_a_rewitness_is_refused(self):
        j,p = initial()
        finish(j,p['jobs'][0],blocked=True)
        body,_ = proposal(j,p,'b')
        q = M.replay(j)
        event = add(deepcopy(j),H.EVENT,body)
        altered = dict(q['receipts']['a'].record(),blocked=False)
        with self.assertRaises(M.ManagerError):
            H.replay(p,q['claims'],q['latest'],{'a':D.Receipt.from_dict(altered)},
                     q['ordinals'],(),event)

    def test_rejects_stale_pins_history_and_changed_policy(self):
        j,p = initial()
        finish(j,p['jobs'][0])
        b,new = proposal(j,p,'b')
        changed = M.digest('different')
        with self.assertRaises(M.ManagerError):
            H.preview(j,changed,b,source_sha256=SOURCE,grant_sha256=b['grant_sha256'])
        for k in ('prior_head','source_sha256','grant_sha256','prior_plan_sha256','next_plan_sha256'):
            with self.subTest(pin=k),self.assertRaises(M.ManagerError):
                preview(j,dict(b,**{k:changed}))
        for bad in (dict(b,release_requested=True),dict(b,before=dict(b['before'],stage_count=True)),
                    dict(b,after=dict(b['after'],stage_count=9)),dict(b,jobs=[]),
                    dict(b,definitions=b['definitions'][1:]),dict(b,definitions=b['definitions'][::-1]),
                    dict(b,next_plan_sha256=M.digest(dict(new,policy_sha256=changed))),
                    dict(b,next_plan_sha256=M.digest(dict(new,budget=dict(p['budget'],cap_micro=1))))):
            with self.assertRaises(M.ManagerError):
                preview(j,bad)
        stale = deepcopy(j)
        stale['events'][0]['body']['plan']['budget']['cap_micro'] = 1
        with self.assertRaises(M.ManagerError):
            preview(stale,b)

    def test_even_repinned_suffix_cannot_alias_overwrite_or_raise_command_retries(self):
        j,p = initial()
        finish(j,p['jobs'][0])
        b,new = proposal(j,p,'b')
        for change in (dict(max_attempts=2),dict(diagnostic=True),dict(id='a'),
                       dict(outputs=[dict(id='b.out',path='A.json')]),
                       dict(definition_sha256=M.digest('changed'))):
            bad = deepcopy(b)
            bad['jobs'][0]['stage'].update(change)
            candidate = dict(new,jobs=p['jobs']+bad['jobs'],
                             required_stages=['a',bad['jobs'][0]['stage']['id']])
            bad['next_plan_sha256'] = M.digest(candidate)
            with self.subTest(change=change),self.assertRaises(ValueError):
                preview(j,bad)

    def test_generation_pins_cover_all_prior_plans_and_exact_dependencies(self):
        j,p = initial()
        finish(j,p['jobs'][0])
        b,expected = proposal(j,p,'b')
        plan,history = replay(j,b)
        self.assertEqual(plan,expected)
        self.assertEqual(len(history),2)
        # Separate in-memory input to the pure helper, no persistent event or
        # Manager integration. Only Manager parses these synthetic receipts.
        for missing in (True,False):
            data,_ = initial(deepcopy(plan))
            parent = finish(data,plan['jobs'][0])
            finish(data,plan['jobs'][1],() if missing else (parent,))
            body,new = proposal(data,plan,'c')
            if missing:
                with self.assertRaises(D.ScheduleError):
                    replay(data,body,history)
                continue
            actual,scopes = replay(data,body,history)
            self.assertEqual(actual,new)
            self.assertEqual(scopes[:-1],history)
            H.verify_definitions(actual,scopes,body['definitions'])
            for bad in (dict(body,source_sha256=M.digest('other source')),
                        dict(body,grant_sha256=b['grant_sha256']),
                        dict(body,before=dict(body['before'],project_sha256=M.digest('foreign'))),
                        dict(body,after=dict(body['after'],scope_sha256=pins(1)['scope_sha256']))):
                with self.assertRaises(M.ManagerError):
                    replay(data,bad,history)
            altered = deepcopy(actual)
            altered['jobs'][0]['inputs'].append('unexpected')
            with self.assertRaises(M.ManagerError):
                H.verify_definitions(altered,scopes,body['definitions'])


if __name__=='__main__':
    unittest.main()
