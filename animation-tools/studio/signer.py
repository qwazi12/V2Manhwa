"""SIGNED DECISIONS. A person's decision counts only if it carries a signature that verifies, made with a key that person holds,
by someone enrolled in the trust registry with a role that may take that decision. A name typed by a caller is not an identity.

TOOL      OpenSSH: /usr/bin/ssh-keygen -Y sign / -Y verify, Ed25519 keys. No other crypto, nothing home-made. Called by absolute
          path with an argument list (no shell). If it is missing, fails, or times out, nothing is accepted.
NAMESPACE every signature is made and checked under NS, so a signature made for anything else (git, another tool) never verifies here.
REGISTRY  three files in one folder: allowed_signers (OpenSSH format: NAME namespaces="NS" ssh-ed25519 KEY), roles.json ({NAME: role}),
          revoked (public keys, one per line). The registry that counts is PINNED beside this file. A project cannot supply its own:
          a registry inside a project folder is refused. Tests point TRUST at a folder of keys they make and throw away.
ROLES     owner     the owner's playback, artistic acceptance and the source's release permission. Also anything a reviewer may do.
          reviewer  resolves NEEDS REVIEW findings and records a reviewer's look. Never overrides a FAIL, never grants release.
          Checking tools have no role and no key: they cannot sign a person's decision.
WHAT IS SIGNED  the canonical JSON (sorted keys, no spaces) of ONE form, FORM below, whatever is decided: a verdict, a finding, the source, a
          coverage review or excuse, a review of a drawn character, a character sheet. facts() makes it; every field is always there, and
          one that does not apply is empty. So a decision always says which file, version, fingerprint and units it is limited to.
          Verification rebuilds those facts from the record as it stands NOW, so a decision copied to another file, version, gate,
          finding or rule version, or one whose evidence was edited, no longer verifies. The same event id twice is a replay.
REPLAY    every event id stands for one decision for ever. counts() keeps what each accepted event was used for in a ledger ({event: digest of the
          signed facts}): the manifest's own for a project (Manifest.ledger), this process's for a checker called by itself. The same decision read
          again is the same digest. An event that comes back with other facts is refused, in this call or any later one.
ORDER     1. the signature verifies against the enrolled key for that name (and the key is not revoked);
          2. the key that signed is the key the record names, and it is Ed25519;
          3. separately, the name holds a role that may take this decision.
The private key is only ever passed to ssh-keygen as a path. This code does not open it, log it or copy it.
The shipped registry enrols nobody. Enrolling the owner is the owner's own act and is not done by any tool here."""
import json,hashlib,subprocess,tempfile,re,os,sys; from pathlib import Path
# Single live authority object for historical CLI and package imports.
if __name__ in ('signer','studio.signer'):
    _authority_module=sys.modules[__name__]
    for _authority_alias in ('signer','studio.signer'):
        if _authority_alias in sys.modules and sys.modules[_authority_alias] is not _authority_module:
            raise RuntimeError('duplicate studio authority module: '+_authority_alias)
        sys.modules[_authority_alias]=_authority_module
NS='studio-decision-v1@v2manhwa'; BIN='/usr/bin/ssh-keygen'; PINNED=Path(__file__).resolve().parent/'trust'; TRUST=PINNED
MAY=dict(reviewer=('reviewer','owner'),owner=('owner',),reader=('reader',))          # role a decision needs -> roles that may take it
class Refused(ValueError): pass
FORM=('ns','action','project','artifact','shot','version','fingerprint','sha256','gate','rule','rule_version','checker_version','entity','unit','units','finding','decision','evidence','signer','key_id','event','time')
def facts(action,**k):
    """the one form of a decision. A field nobody knows is refused, so nothing can be signed beside the form."""
    odd=set(k)-set(FORM)
    if odd: raise ValueError(f"not in the form of a decision: {', '.join(sorted(odd))}")
    return {f:k.get(f,'') for f in FORM}|dict(ns=NS,action=action)
canon=lambda o:json.dumps(o,sort_keys=True,separators=(',',':'),ensure_ascii=True).encode()
digest=lambda o:hashlib.sha256(canon(o)).hexdigest()
def _run(args,data=None):
    if not (os.path.isfile(BIN) and os.access(BIN,os.X_OK)): raise Refused(f'{BIN} is missing: no signature can be made or checked, so nothing is accepted')
    try: return subprocess.run([BIN,*args],input=data,capture_output=True,timeout=30,env={'PATH':'/usr/bin:/bin','LC_ALL':'C'})
    except Exception as x: raise Refused(f'the signature tool could not be run ({type(x).__name__}); nothing is accepted')
def key_id(pub):
    p=_run(['-l','-E','sha256','-f',str(pub)]); o=p.stdout.decode(errors='replace').split()
    if p.returncode or len(o)<2 or not o[1].startswith('SHA256:'): raise Refused('that is not a readable public key')
    return o[1]
class Signer:
    """a person's key and the name they are enrolled under"""
    def __init__(s,key,principal): s.key=Path(key).resolve(); s.principal=str(principal); s.id=key_id(str(s.key)+'.pub')
    def sign(s,data):
        p=_run(['-Y','sign','-f',str(s.key),'-n',NS],data); sig=p.stdout.decode(errors='replace')
        if p.returncode or 'BEGIN SSH SIGNATURE' not in sig: raise Refused('the key could not sign')
        return sig
def stamp(trust):
    h=hashlib.sha256()
    for n in('allowed_signers','roles.json','revoked'): f=Path(trust)/n; h.update(f.read_bytes() if f.is_file() else b'-'); h.update(b'|')
    return h.hexdigest()
_seen={}
def verify(facts,sig,trust,need):
    """the signer's role if the signature verifies and the role may take this decision. Raises Refused otherwise."""
    k=(digest(facts),hashlib.sha256(str(sig).encode()).hexdigest(),str(trust),stamp(trust),need)
    if k not in _seen: _seen[k]=_verify(facts,sig,Path(trust),need)
    if isinstance(_seen[k],Refused): raise _seen[k]
    return _seen[k]
def _verify(facts,sig,trust,need):
    try:
        allowed,rolef,revoked=trust/'allowed_signers',trust/'roles.json',trust/'revoked'
        if not allowed.is_file() or not rolef.is_file(): return Refused('there is no trust registry: nobody is enrolled')
        roles=json.loads(rolef.read_text()); who=str(facts.get('signer',''))
        if not isinstance(roles,dict): return Refused('the role list is not readable')
        if not re.fullmatch(r'[A-Za-z0-9][A-Za-z0-9._@-]{0,63}',who): return Refused('the signer is not a plain enrolled name')
        if facts.get('ns')!=NS: return Refused('signed for something else')
        with tempfile.TemporaryDirectory() as d:
            f=Path(d)/'sig'; f.write_text(str(sig)); args=['-Y','verify','-f',str(allowed),'-I',who,'-n',NS,'-s',str(f)]
            if revoked.is_file() and revoked.read_text().strip(): args+=['-r',str(revoked)]
            p=_run(args,canon(facts))
        out=p.stdout.decode(errors='replace')
        if p.returncode!=0 or not out.startswith('Good '): return Refused('the signature does not verify for that name against the enrolled keys: the key is unknown or revoked, or the signed facts are not these facts')
        g=re.search(r'with (\S+) key (SHA256:\S+)',out)
        if not g or g.group(1)!='ED25519' or g.group(2)!=facts.get('key_id'): return Refused('signed with a different key than the one the record names')
        role=roles.get(who)
        if need not in MAY or role not in MAY[need]: return Refused(f"{who} is enrolled as {role or 'nothing'}; this decision needs {' or '.join(MAY.get(need,())) or 'a role nobody holds'}")
        return role
    except Refused as x: return x
    except Exception as x: return Refused(f'verification could not be completed ({type(x).__name__}); nothing is accepted')
USED={}                                                          # the ledger of this process, for a checker that is called without a project
def counts(F,sig,trust,need,ledger=None):
    """'' if this is a valid decision by somebody who may take it and its event id was never used for another one, else why it does not count"""
    ledger=USED if ledger is None else ledger
    if not sig: return 'it is not signed: a typed name is not a decision'
    if not F.get('event'): return 'it carries no event id, so a replay could not be told from the first use'
    try: verify(F,sig,Path(trust or TRUST),need)
    except (Refused,TypeError,ValueError) as x: return str(x)
    if ledger.setdefault(str(F['event']),digest(F))!=digest(F): return 'its event id was used for another decision before (a replay)'
    return ''
