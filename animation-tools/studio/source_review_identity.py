"""Exact enrolled role and actual signing-key independence for source review.

Generic signing allows an owner to exercise reviewer authority; independent
source observation is narrower. A second owner key is still not a reviewer.
No enrollment, image read, observation invocation or signature creation.
"""
from studio import signer as SG
from finish import production_cels as PC
need=PC.need

def role(m,sig,expected,ledger=None):
    """Caller must check exact signed source facts. We independently verify
    cryptographic identity, enrollment and replay on those same facts."""
    need(expected in ('owner','reviewer') and type(sig) is dict and set(sig)==set(SG.FORM)|{'sig'},'exact signed enrolled source identity required')
    facts={k:sig[k] for k in SG.FORM}
    need(not SG.counts(facts,sig['sig'],m.trust,expected,m.ledger() if ledger is None else ledger),'current source signature untrusted or replayed')
    need(SG.verify(facts,sig['sig'],m.trust,expected)==expected,'independent source reviewer must be enrolled reviewer, not owner')
    return sig['key_id']

def apart(reviewer,*owners):
    need(isinstance(reviewer,str) and reviewer.startswith('SHA256:') and owners and all(isinstance(x,str) and x.startswith('SHA256:') and x!=reviewer for x in owners),'independent source reviewer aliases or unknown owner signing key')
    return reviewer

def plate_owner(m,asset,plate):
    """Resolve owner identity from verified current native or legacy record,
    never from an absent key_id or a free-text author field."""
    from world import background_plan as B
    a=plate['approval']
    need(type(a) is dict,'missing exact approved plate owner identity')
    if a.get('format') in ('environment-native-owner-plate-1','environment-supplied-owner-plate-1','environment-projected-owner-plate-1'):
        from world import environment_art_returns as EAR
        from studio.art_terminal_verifier import signed
        from motion import worker as W
        v=signed(m,asset,EAR.OWNER,EAR.OWNER_RULE,'owner')
        need(a['artifact']==PC.pin(asset) and a['owner_event']==v['event'] and a['evidence_sha256']==W.sha(W.canon(v['evidence'])),'native plate owner event or exact evidence changed')
        # Independently signed owner record is the authority, not the catalog
        # wrapper's optional labels or claimed key.
        return v['key_id']
    need(plate.get('id')==asset['id'] and plate.get('version')==asset['version'] and all(plate.get('asset',{}).get(k)==asset[k] for k in ('id','version','sha256')),'legacy plate owner refers to a different source asset')
    expected=B.plate_facts(plate)
    need(type(a) is dict and all(a.get(k)==v for k,v in expected.items() if k not in ('signer','key_id','event','time')),'legacy plate approval exact source scope differs')
    return role(m,a,'owner')
