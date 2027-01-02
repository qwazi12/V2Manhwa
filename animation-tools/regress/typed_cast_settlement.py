"""Text-only prepared stories and invented, unsigned settlement metadata.

These rows cannot pass the independent journal, delivery or signing gates.
No provider, media, executor or approval is invoked.
"""
from copy import deepcopy
from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT),str(ROOT/'studio'),str(ROOT/'character'),str(ROOT/'regress')]
from regress import inert_receipt_inputs as C, typed_return_requests as R
from regress import typed_single_actor_setup as S, typed_actor_requests as A
from studio import typed_cast_settlement as CS

TR,TD,DD,DR,PC,AT = CS.TR,CS.TD,CS.DD,CS.DR,CS.PC,CS.AT


def _pin(pins,i,kind,value,*,line=False):
    p = C.pin(i,kind)
    p['sha256'] = PC.sha(PC.canon(value)+(b'\n' if line else b''))
    pins[i] = p
    return deepcopy(p)


def _attempt(p,jobs,base,pins,rows,n,*,reuse=None,fault=None):
    """Use the actual selected roles first. Additional inert attempts model retakes."""
    ids = {k:(i if n==1 or k=='job_set' else i+'-'+str(n)) for k,i in base.items()}
    bid = TR.BATCH if n==1 else TR.BATCH+'-'+str(n)
    auth,content,charge = C.records(p['name'],deepcopy(pins[TD.JOB]),rows)
    auth['reservation'].update(attempt_id='attempt-'+str(n),ordinal=n)
    auth['provider_request_sha256'] = PC.digest(['inert-request',n])
    auth['authorization_sha256'] = PC.digest({k:v for k,v in auth.items() if k!='authorization_sha256'})
    for doc in (content,charge):
        doc.update(attempt_id=auth['reservation']['attempt_id'],authorization_sha256=auth['authorization_sha256'],
                   provider_request_sha256=auth['provider_request_sha256'])
    if reuse:
        content['files'][0]['sha256'] = reuse
    for item in content['files']:
        pins[TR.raw_id(item['job'])]['sha256'] = item['sha256']
    returned = [dict(x,raw=deepcopy(pins[TR.raw_id(x['job'])])) for x in content['files']]
    if fault=='missing':
        content['files'].pop()
    elif fault=='extra':
        content['files'].append(dict(content['files'][-1],job=PC.digest('unrequested')))

    def pin(key,value):
        return _pin(pins,ids[key],DR.EVIDENCE[key],value)

    ap = pin('authorization',auth)
    cp = pin('terminal_evidence',content)
    terminal = dict(format=AT.TERMINAL,**AT.common(auth),delivery_evidence=cp,
                    outcome='completed',group_reaped=True,observed_ns=8,independent_reconciliation=False,
                    process_sha256=PC.digest(['no process',n]),lease_sha256=PC.digest(['no lease',n]),
                    backend='inert')
    if fault=='terminal':
        terminal['outcome'] = 'failed'
    tp = pin('terminal_attestation',terminal)
    charge.update(budget_key=AT.budget_key(auth),terminal_evidence_sha256=tp['sha256'])
    hp = pin('charge_evidence',charge)
    events = dict(reservation_event_sha256=PC.digest(['no reserve',n]),
                  terminal_event_sha256=PC.digest(['no settlement',n]))
    settled = dict(format=AT.SETTLEMENT,project=p['name'],identity=dict(project=p['name'],scope_id='inert'),
                   authorization_sha256=auth['authorization_sha256'],attempt_id=content['attempt_id'],
                   **events,terminal_attestation=tp,charge_evidence=hp,terminal_evidence=cp)
    if fault=='partial':
        del settled['charge_evidence']
    sp = pin('settlement_attestation',settled)
    batch = dict(format=DD.RETURN_FORMAT,version=DD.RETURN_RULES,job_set=deepcopy(pins[TD.JOB]),
                 authorization=ap,authorization_sha256=auth['authorization_sha256'],
                 attempt_id=content['attempt_id'],scope_sha256=auth['scope_sha256'],**events,
                 store_head_sha256=events['terminal_event_sha256'],terminal_evidence=cp,terminal_attestation=tp,
                 settlement_attestation=sp,charge_evidence=hp,charged_micro=charge['charged_micro'],
                 fixture=False,art_approved=False,files=returned)
    _pin(pins,bid,DD.RETURN_KIND,batch,line=True)
    return dict(ids=ids,auth=auth,content=content,terminal=terminal,charge=charge,
                settled=settled,batch=batch,batch_id=bid)


def _inputs(p,jobs,base,groups,*,reuse=False):
    _,pins = A._data(jobs)
    del pins[TR.PACK]
    attempts = []
    for n,rows in enumerate(groups,1):
        repeated = attempts[0]['content']['files'][0]['sha256'] if n==2 and reuse else None
        attempts.append(_attempt(p,jobs,base,pins,rows,n,reuse=repeated))
    return pins,attempts


def _pack(jobs,pins,attempts):
    groups = []
    for row in attempts:
        rows = []
        for x in row['batch']['files']:
            j = DR.job_for(jobs,x['job'])
            measurement = dict(canvas=j['canvas'],bytes=x['bytes'],sha256=x['sha256'],
                               decoded_pixel_sha256=PC.digest(['inert',j['id']]))
            rows.append((j,deepcopy(x['raw']),measurement))
        groups.append((deepcopy(pins[row['batch_id']]),rows))
    pack = DR.complete_document(deepcopy(pins[TD.JOB]),jobs,groups)
    _pin(pins,TR.PACK,DR.PACK_KIND,pack,line=True)
    return pack


class Tests(unittest.TestCase):
    home = S.Tests.home
    prepare = S.Tests.prepare
    next_metadata = S.Tests.next_metadata
    compose = S.Tests.compose

    def test_whole_before_views(self):
        for count in (1,2):
            with self.subTest(actors=count):
                h,p,s,jobs = R._base(self,projection=S.projection(self) if count==1 else None)
                ids,_,_ = TR._selection(p,TR._graph(p,h))
                groups = [[j for j in jobs['jobs'] if j['subject']['plan_subject']==who]
                          for who in sorted(s['cast'])]
                expected = {who:[j['id'] for j in rows] for who,rows in zip(sorted(s['cast']),groups)}
                self.assertEqual(len(expected),count)
                pins,attempts = _inputs(p,jobs,ids,[jobs['jobs']])
                ordinary = [{k:v for k,v in attempts[0].items() if k!='batch_id'}]
                self.assertEqual(CS.validate(p,jobs,pins,ordinary),expected)
                pack = _pack(jobs,pins,attempts)
                self.assertEqual(CS.validate(p,jobs,pins,ordinary,pack=pack),expected)
                if count==2:
                    self._negative(p,jobs,ids,pins,attempts,pack,groups)
                    parts,split = _inputs(p,jobs,ids,groups)
                    combined = _pack(jobs,parts,split)
                    self.assertEqual(CS.validate(p,jobs,parts,split,pack=combined),expected)

    def _negative(self,p,jobs,ids,pins,attempts,pack,groups):
        with self.assertRaises(ValueError):
            CS.validate(p,jobs,pins,[],pack=pack)
        for fault in ('missing','extra','terminal','partial'):
            ps = deepcopy(pins)
            del ps[TR.PACK]
            broken = _attempt(p,jobs,ids,ps,jobs['jobs'],1,fault=fault)
            with self.subTest(fault=fault),self.assertRaises(ValueError):
                CS.validate(p,jobs,ps,[broken])
        for label in ('swapped','raw','unsettled','stale','bytes'):
            with self.subTest(fault=label),self.assertRaises(ValueError):
                project,ps,rows,doc = deepcopy((p,pins,attempts,pack))
                row, = rows
                if label=='swapped':
                    cast = project['character_order_scope']['actors']
                    a,b = sorted(cast)
                    cast[a],cast[b] = cast[b],cast[a]
                elif label=='raw':
                    items = {x['job']:x for x in doc['items']}
                    a,b = [items[g[0]['id']] for g in groups]
                    b['raw'] = deepcopy(a['raw'])
                    _pin(ps,TR.PACK,DR.PACK_KIND,doc,line=True)
                elif label=='unsettled':
                    del ps[row['ids']['settlement_attestation']]
                elif label=='stale':
                    ps[TD.JOB]['version'] += 1
                else:
                    doc['items'][0]['measurement']['bytes'] += 1
                    _pin(ps,TR.PACK,DR.PACK_KIND,doc,line=True)
                CS.validate(project,jobs,ps,rows,pack=doc)
        # Fully consistent individual receipts must also fail in combination.
        for rows,reuse in (([groups[0],groups[1][:-1]],False),
                           ([groups[0],groups[1],groups[0]],False),(groups,True)):
            ps,split = _inputs(p,jobs,ids,rows,reuse=reuse)
            with self.assertRaisesRegex(ValueError,'incomplete or extra cast delivery|reused cast job'):
                CS.validate(p,jobs,ps,split)


if __name__=='__main__':
    unittest.main()
