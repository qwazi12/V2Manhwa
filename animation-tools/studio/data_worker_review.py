"""Cryptographically accountable admission of a reviewed standalone data worker.

No process is started and no signer is enrolled. Approval binds exact current
project, capability and standalone script, not a callable self-certification.
The separate runtime isolation check and scheduler lease remain required.
"""
from pathlib import Path
from dataclasses import asdict
from studio import signer as SG, manager as M
import dag_scheduler as D
from manifest import Manifest

FORMAT='data-worker-review-1'
RULES='data-worker-independent-review-1'

def need(ok,why):
    if not ok:raise ValueError(why)

def fact(project,body,stamp):
    return SG.facts(action='review-data-worker',project=project,artifact=body['capability']['id'],
        version=body['capability']['version'],fingerprint=body['capability']['fingerprint'],sha256=body['capability']['sha256'],
        gate='data-worker-independent-review',rule_version=RULES,decision='PASS',evidence=body,
        signer=stamp['by'],key_id=stamp['key_id'],event=stamp['event'],time=stamp['time'])

def subject(m,pin,cap):
    import dag_process_worker as W
    need(isinstance(pin,D.Ref) and M.fresh_ref(m,pin.id)==pin,'stale exact registered capability pin')
    a=m.d['artifacts'][pin.id]
    need(a['kind']=='data' and a.get('draft') is False,'capability must be exact non-draft data')
    ref,outputs=W.cap_fields(cap)
    need(M.strict(m.file(pin.id).read_bytes())==cap,'capability bytes do not match current parsed record')
    need(M.fresh_ref(m,ref.id)==ref and m.d['artifacts'][ref.id]['kind']=='code' and m.d['artifacts'][ref.id].get('draft') is False,'wrong current standalone script')
    need({x['id'] for x in a['parents']}=={ref.id} and not a.get('guard_parents'),'capability must be directly bound to its sole exact script')
    need(M.read_tree(m,[pin.id])[ref.id]==ref,'stale capability code ancestry')
    # Even an approved document cannot authorize another scope root.
    return dict(format=FORMAT,project_identity=m.source_scope()['identity'],capability=asdict(pin),script=asdict(ref),
        stage_id=cap['stage_id'],definition_sha256=cap['definition_sha256'],authority='STANDALONE_DATA_ONLY_NO_MEDIA_NO_PROVIDER')

def verify(m,pin,cap,review_pin,*,fixture=False):
    need(fixture or m.trust.resolve()==SG.PINNED.resolve(),'actual worker requires pinned enrolled production trust')
    live=Manifest(m.path,project=m.project,trust=m.trust)
    need(live.d==m.d and live.source_ok(),'owner source scope not current')
    body=subject(live,pin,cap)
    need(isinstance(review_pin,D.Ref) and M.fresh_ref(live,review_pin.id)==review_pin,'stale independent review pin')
    ar=live.d['artifacts'][review_pin.id]
    need(ar['kind']=='data' and ar.get('draft') is False and review_pin.id!=pin.id,'review not independently registered non-draft data')
    d=M.strict(live.file(review_pin.id).read_bytes())
    need(type(d) is dict and set(d)=={'subject','signed'} and d['subject']==body,'independent review subject changed')
    stamp=d['signed'];need(type(stamp) is dict and set(stamp)=={'by','key_id','event','time','sig'},'exact reviewer signature required')
    source=live.d['source'];need(stamp['by']!=source.get('by') and stamp['key_id']!=source.get('key_id') and stamp['event']!=source.get('event'),'reviewer must differ from source owner principal/key/event')
    f=fact(live.project,body,stamp)
    need(SG.verify(f,stamp['sig'],live.trust,'reviewer')=='reviewer' and not SG.counts(f,stamp['sig'],live.trust,'reviewer',live.ledger()),'actual enrolled independent reviewer or current event required')
    need(Manifest(m.path,project=m.project,trust=m.trust).d==live.d,'manifest changed during capability review')
    live.keep_events()
    return True

class ReviewedCapability:
    """Fixed verifier callable; cannot enroll a worker or read another job."""
    def __init__(self,reviews):
        need(type(reviews) is dict and reviews and all(D.token(k) and isinstance(v,D.Ref) for k,v in reviews.items()),'exact stage review roster required')
        self.reviews=dict(reviews)
    def __call__(self,m,pin,cap):
        return verify(m,pin,cap,self.reviews[cap['stage_id']])
