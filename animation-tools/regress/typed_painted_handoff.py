"""Inert declaration metadata. No workers, media, signatures or private authority."""
from copy import deepcopy
from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT),str(ROOT/'studio'),str(ROOT/'regress')]
from regress import provider_terminal_stage as F, production_cels as E
from studio import provider_settlement_stage as PS, typed_cel_returns as R

P,CD,DG,PC,RUN = R.P,R.CD,R.DG,R.PC,R.RUN
ROLE = 'art-provider-request'
CAP = 'src-typed-candidate-cel-observer-capability'


def graph(project):
    return PC.project_structure(project,RUN.PL.POLICY,ROOT,ROOT)


def fixture():
    """Actual proposal builders over absent source declarations and an inert job."""
    _,_,_,jobs,sample,_,_,_ = E.data()
    project = dict(name='original-test',fps=[24,48,60],render_mode='ordinary-prop',stages=[])
    profile = F.PR.profile(ROLE)
    req = PC.requirements('typed-text','wordless',['person'],project['fps'],character_mode='native-generated')
    bound = {profile.job:['jobs']}

    def source(sid,kind):
        path = str(ROOT/('absent-'+sid+'.json'))
        st = dict(id=sid,kind=kind,department='drawing',files=[path],
                  assets={path:{'sha256':PC.digest(sid),'is':'exact caller-pinned '+sid[4:]}})
        project['stages'].append(st)
        return RUN.stage_artifact_ids(st,ROOT)[0]

    def append(q):
        nonlocal project
        project = DG.extend(project,[q],ROOT)['project']
        return project['stages'][-1]

    source(CAP,R.IO.CAP)
    numeric = P.numeric_view(jobs)
    selected = [dict(pin,kind='shot-plan') if pin['id']=='shots' else pin for pin in jobs['selected_inputs']]
    numeric['shots'], = [pin for pin in selected if pin['kind']=='shot-plan']
    numeric['inputs']['plan'], = [pin for pin in selected if pin['kind']=='picture-plan']
    jobs = P.recipe(numeric,selected,jobs['guard_inputs'])
    parents = []
    for pin in selected+jobs['guard_inputs']:
        sid,kind = pin['id'],pin['kind']
        project['stages'].append(dict(id=sid,department='drawing',needs=[],inputs=[],
            run=['{py}','inert-test-only.py'],makes=[dict(id=sid,kind=kind,path=sid+'.json')]))
        parents.append(sid)
    append(dict(id='jobs',mode='jobs',needs=parents,inputs=[pin['id'] for pin in selected],
                params=dict(output_id='jobs',scoped=True)))
    for n,key in enumerate(profile.tools):
        _,kind = F.PR.V.ROLES[key]
        orig,proof = 'original-'+str(n),'proof-'+str(n)
        i = source(orig,kind)
        append(dict(id=proof,mode=F.PR.V.MODE,needs=[orig],inputs=[i],params=dict(output_id=proof,role=key)))
        bound[key+'-input'],bound[key] = [orig],[proof]
    request = append(F.PR.proposal(ROLE,req,bound,graph(project),output_id='request'))
    observations = [append(F.PA.proposal(request,k)) for k in F.PA.KINDS]
    flight = append(F.PF.proposal(request,observations))
    budget = append(F.PP.proposal(request,F.PP.BUDGET))
    ledger = append(F.PP.proposal(request,F.PP.LEDGER,budget))
    ex,_,ready = [append(F.RD.proposal(request,k)) for k in F.RD.KINDS]
    auth = append(F.AE.proposal(request,[budget,flight,ready,ledger]))
    start = append(F.RT.proposal(auth,ex))
    _,terminal = [append(F.T.proposal(auth,start,k)) for k in F.T.KINDS]
    for k in PS.KINDS:
        append(PS.proposal(auth,terminal,k))
    names = PS._ids(ROLE,'request')
    names[P.JOB_KIND] = sample['job_set']['id']
    ids = {k:names[kind] for k,kind in CD.EVIDENCE.items()}
    return project,graph(project),jobs,ids


def metadata(g,jobs,ids):
    """Adapt the existing unsigned receipt schema example to these declaration IDs."""
    _,_,_,_,auth,delivery,content,charge = E.data()
    pins = {i:dict(auth[k] if k=='job_set' else delivery[k],id=i,kind=CD.EVIDENCE[k])
            for k,i in ids.items()}
    settled = dict(format='provider-art-settlement-witness-1',project=auth['project'],
                   identity=dict(project=auth['project']),attempt_id=delivery['attempt_id'],
                   reservation_event_sha256=delivery['reservation_event_sha256'],
                   terminal_event_sha256=delivery['terminal_event_sha256'])
    cap = g[1][CAP][0]
    pins[cap['id']] = dict(F.R.pin(cap['id'],R.IO.CAP),sha256=cap['hash'])
    auth['inputs'] = deepcopy(jobs['selected_inputs'])
    auth['authorization_sha256'] = P.digest({k:v for k,v in auth.items() if k!='authorization_sha256'})
    for doc in (content,charge,settled):
        doc['authorization_sha256'] = auth['authorization_sha256']
    for k in ('terminal_evidence','terminal_attestation','charge_evidence'):
        settled[k] = deepcopy(pins[ids[k]])
    return pins,auth,content,charge,settled


class Tests(unittest.TestCase):
    def test_exact_unsigned_declarations(self):
        p,g,jobs,ids = fixture()
        args = metadata(g,jobs,ids)
        jid = ids['job_set']
        scope = dict(auxiliary=[CAP],bindings={})
        def propose(doc,inputs=args):
            return R.painted_batch(doc,ROOT,graph(doc),scope,jid,jobs,*inputs)
        result,requests,found = propose(p)
        self.assertEqual([q['mode'] for q in requests],[CD.RAW,CD.DELIVERY,R.IO.OBS,CD.PAINT])
        self.assertEqual(result['stages'][:-4],p['stages'])
        raw,delivery,observed,paint = result['stages'][-4:]
        cap,_ = R.observer_source(g,scope)
        for other in (dict(scope,auxiliary=[]),dict(scope,bindings={'cel-observer-capability':[CAP]})):
            with self.assertRaises(ValueError):
                R.observer_source(g,other)
        self.assertEqual(raw['inputs'],[ids[k] for k in R.cel_return_work_orders.ROLE])
        self.assertEqual(delivery['inputs'],[*raw['inputs'],raw['id']])
        self.assertEqual(observed['inputs'],[jid,cap,delivery['id'],raw['id']])
        self.assertEqual(paint['inputs'],[jid,delivery['id'],observed['id']])
        self.assertEqual(found['cels'],{jobs['jobs'][0]['id']:paint['id']})
        self.assertFalse(found['sequence'] or found['returns'])
        self.assertEqual(propose(result),(result,[],found))
        for n in (2,3):
            partial = dict(p,stages=result['stages'][:len(p['stages'])+n])
            self.assertEqual(propose(partial),(result,requests[n:],found))
        saved,extra,holds = R.after_jobs(None,p,ROOT,PC.digest(p),[],g,scope,{},[])
        self.assertEqual((saved,extra),(p,[]))
        self.assertIn('signed',holds[0]['reason'])

        for fault in ('raw-only','observer','foreign','swap','repeated','guard','terminal','paint'):
            bad = deepcopy(result)
            stages = bad['stages']
            if fault=='raw-only':
                del stages[-3:]
            elif fault=='observer':
                stages[0]['kind']='data'
            elif fault=='foreign':
                stages[-5]['makes'][0]['request_role']='scene-design-provider-request'
            elif fault=='swap':
                stages[-4]['inputs'][1:3] = reversed(stages[-4]['inputs'][1:3])
            elif fault=='repeated':
                stages.append(deepcopy(stages[-2]))
            elif fault=='guard':
                next(s for s in stages if s['id']==ids['terminal_attestation'])['guard_inputs'].clear()
            elif fault=='terminal':
                stages[-3]['inputs'].pop()
            else:
                stages[-1]['makes'][0]['draws']['item']='0'*64
            with self.subTest(fault=fault),self.assertRaises((ValueError,RUN.Invalid)):
                propose(bad)

        for fault in ('cap','source','missing','attempt','settlement','charge','pin'):
            changed = deepcopy(args)
            pins,x,t,h,sw = changed
            if fault=='cap':
                pins[cap]['sha256']='0'*64
            elif fault=='source':
                x['inputs'].pop()
            elif fault=='missing':
                t['files'].clear()
            elif fault=='attempt':
                t['attempt_id']='another'
            elif fault=='settlement':
                sw['terminal_event_sha256']=sw['reservation_event_sha256']
            elif fault=='charge':
                h['charged_micro']=x['reservation']['reserved_micro']+1
            else:
                pins[ids['charge_evidence']]['version'] += 1
            with self.subTest(fault=fault),self.assertRaises(ValueError):
                propose(p,changed)


if __name__=='__main__':
    unittest.main(verbosity=2)
