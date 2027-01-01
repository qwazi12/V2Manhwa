"""Native generated design approval identities; no signing or pixel access."""
from studio.art_terminal_verifier import signed
from finish import cel_review_identity as RI,art_dispatch as AD
from character import common as CM,sheet as SH

def need(ok,msg):
    if not ok:raise ValueError(msg)

def source_owner(m,a,gate,rule):
    v=signed(m,a,gate,rule,'owner')
    need((v['by'],v['key_id'])==RI.source_owner(m),'native design/catalog approval requires exact current source owner principal and signing key')
    return v

def independent_generated(m,v,rec,selected,job_id,*,sheet_id=None):
    """Actual source + design dispatch owner and, for C3, embedded C2 owner.

    The historical re-adoption path has its own prior/current source scope.
    This helper applies only to actual generated native candidate ancestry.
    """
    from assets import design_dispatch as DD
    need(job_id in selected and job_id in rec and rec[job_id][1]['kind']==DD.JOB_KIND,'exact current selected generated design job set required')
    j=rec[job_id][1];d=signed(m,j,AD.AUTH_GATE,AD.AUTH_RULES,'owner')
    owners=[RI.source_owner(m),(d['by'],d['key_id'])]
    if sheet_id is not None:
        need(sheet_id in selected and sheet_id in rec and rec[sheet_id][1]['kind']=='character-sheet','exact current selected source sheet required')
        s=RI.metadata(m,rec[sheet_id][1]);a=s.get('approval')
        need(isinstance(a,dict) and a.get('signer') and a.get('key_id') and all(a.get(k)==v for k,v in SH.approval_facts({k:v for k,v in s.items() if k!='approval'}).items()) and not CM.signature_problem(a,'owner',m.trust,m.ledger()),'current exact independently verified source sheet owner missing')
        owners.append((a['signer'],a['key_id']))
    return RI.distinct(m,v,owners)
