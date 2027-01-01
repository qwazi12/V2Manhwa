"""Independent native cel human review identity, never a generic self-review.

Only current registered *metadata* is read; no source image or decoded art is
read here. Technical/source/pixel evidence remains the existing separate
producer gates' job. A signer alias must not turn the owner into a reviewer.
"""
from manifest import record_fingerprint
from motion import worker as W
from finish import production_cels as PC,art_dispatch as AD
from assets import pack as PK
from studio.art_terminal_verifier import signed,read
from studio.reader_attestation import principal_identity


def need(ok,msg):
    if not ok:raise ValueError(msg)

def distinct(m,v,owners):
    """The caller already verified the exact review signature and scope."""
    who=v.get('by');key=v.get('key_id');n=principal_identity(who) if isinstance(who,str) else ''
    need(n and isinstance(key,str) and key and read(m.trust/'roles.json').get(who)=='reviewer','a distinct enrolled reviewer is required')
    for owner,owner_key in owners:
        need(isinstance(owner,str) and principal_identity(owner) and isinstance(owner_key,str) and owner_key,'exact current owner principal/key scope required')
        need(n!=principal_identity(owner) and key!=owner_key,'independent cel reviewer aliases an owner principal or shares an owner key')
    return v

def source_owner(m):
    need(m.source_ok(),'current exact source owner authorization required for independent cel review')
    s=m.d['source'];return (s['by'],s['key_id'])

def current(m,i,kind):
    A=m.d['artifacts'];a=A.get(i)
    need(a and a['id']==i and a['kind']==kind and a['draft'] is False and record_fingerprint(a)==a['fp'],'foreign, stale or draft exact '+kind+' metadata')
    return a

def only(m,a,kind):
    A=m.d['artifacts'];rows=[p for p in a['parents'] if A[p['id']]['kind']==kind]
    need(len(rows)==1,'exact selected '+kind+' parent required')
    p=rows[0];b=current(m,p['id'],kind)
    need(all(p[k]==b[k] for k in ('id','version','fp','sha256')),'stale selected '+kind+' metadata')
    return b

def metadata(m,a):
    p=m.file(a['id']);need(p.suffix.lower()=='.json' and p.is_file() and not p.is_symlink() and p.absolute()==p.resolve() and p.stat().st_size<=64*1024*1024,'exact bounded registered JSON metadata required')
    raw=p.read_bytes();need(W.sha(raw)==a['sha256'],'changed registered review metadata')
    return W.exact_json(raw,'current independent cel owner metadata')

def owners(m,a,job_set=None,job=None):
    """Derive owner identities from selected exact jobset and asset lineage;
    no inferred actor, raw evidence labels, or guard-only owner substitutions."""
    o=[source_owner(m)];a0=current(m,a['id'],a['kind']);need(a0==a,'stale current cel review artifact')
    j=only(m,a,PC.JOB_KIND);need(job_set is None or job_set==PC.pin(j),'foreign exact sequence job set')
    D=metadata(m,j);need(D['format']==PC.JOB_FORMAT and D['version']==PC.RULES,'wrong current production job set format/version')
    d=signed(m,j,AD.AUTH_GATE,AD.AUTH_RULES,'owner');o.append((d['by'],d['key_id']))
    roster=D['packs'];need(isinstance(roster,dict) and roster,'current exact job-set source packs required')
    refs=[p for p in j['parents'] if m.d['artifacts'][p['id']]['kind']=='asset-pack']
    need(len(refs)==len(roster) and {p['id'] for p in refs}=={p['id'] for p in roster.values()},'foreign/omitted/guard-only job-set source pack')
    if job is not None:
        actual=[q for q in D['jobs'] if q['id']==job['id']]
        need(len(actual)==1 and actual[0]==job and roster[job['actor']]==job['design'],'foreign exact cel review job/design')
    ledger=dict(m.ledger())
    for p in refs:
        pack=current(m,p['id'],'asset-pack');need(all(p[k]==pack[k] for k in ('id','version','fp','sha256')) and PC.pin(pack) in roster.values(),'stale source pack pin')
        s=only(m,pack,'character-sheet');k=only(m,pack,'skeleton');c=only(m,pack,'asset-catalog');need(only(m,c,'character-sheet')==s and only(m,c,'skeleton')==k and only(m,k,'character-sheet')==s,'foreign exact source catalog sheet/rig')
        P,S,C=[metadata(m,z) for z in (pack,s,c)]
        need(P['format']==PK.PACK and P['actor']==S['character']==C['actor'] and S['fixture'] is False and P['sheet']['sha256']==s['sha256']==C['sheet_sha256'] and P['catalog']['sha256']==c['sha256'] and P['skeleton']['sha256']==k['sha256']==C['skeleton_sha256'],'foreign current embedded source owner metadata')
        for Z,f in ((S,PK.SH.approval_facts),(C,PK.approval_facts)):
            a0=Z['approval'];need(PK.decision_matches(a0,f(Z)) and not PK.CM.signature_problem(a0,'owner',m.trust,ledger),'invalid current embedded owner approval')
            o.append((a0['signer'],a0['key_id']))
    return o

def review(m,a,gate,rule,*,job_set=None,job=None):
    v=signed(m,a,gate,rule,'reviewer')
    return distinct(m,v,owners(m,a,job_set,job))
