"""Independent current source-approved wind metadata chain.

Uses the existing exact numerical adapter. Signed documentary source and
calibrated-model inputs do not establish real force, material exposure,
perception or final images. No provider, media, signature issuance or process.
"""
from pathlib import Path
from world import wind_worker as WW,wind_adapter as W,motion3_air as AIR,source_proof as SP,air_invariants as AINV
from finish import production_cels as PC,production_cel_worker as CW
from motion import worker as MW
from studio import role_output as RO
WORKER='world/approved_wind.py';RULES='approved-wind-source-model-2'
MODES=('approved-wind-source','approved-wind-contract','approved-wind-pin','approved-wind-field')
KINDS={m:m.removeprefix('approved-') for m in MODES}
PATHS={'wind-source':'wind.json','wind-contract':'wind-contract.json','wind-pin':'wind-pin.json','wind-field':'wind-field.json'}
COMMON={'motion':'motion','spec':'air-spec','author':'data','evidence':SP.KIND}
need=PC.need;wait=PC.wait
def declaration(mode,i):
    need(mode in MODES and PC.AD.ident(i),'exact approved wind source mode')
    k=KINDS[mode];return dict(id=i,kind=k,path=PATHS[k])
def doc(rec,i):return SP.CEL.read(rec[i][0])
def pick(rec,ids,roles):
    s=[i for i in ids if rec[i][1]['kind']!='code']
    r={k:next((i for i in s if rec[i][1]['kind']==v),None) for k,v in roles.items()}
    need(None not in r.values() and len(s)==len(set(s))==len(roles) and set(r.values())==set(s),'exact approved wind selected source/transition roles')
    return r
def role_set(kind):
    need(kind in PATHS or kind=='wind-field','unsupported approved wind kind')
    return {**COMMON,**({'source':'wind-source'} if kind!='wind-source' else {}),**({'contract':'wind-contract'} if kind in ('wind-pin','wind-field') else {}),**({'pin':'wind-pin','tracks':'air-tracks'} if kind=='wind-field' else {})}
def authorized_source_fields(M,S,A,proof,raw_pin,records):
    """Pure audit of already independently verified exact transition fields.
    Source proof may be documentary/explicit engineering-model; no actual
    measurements are generated. Bind all transition paths and their exact
    native scopes, including deliberately empty event lists.
    """
    wait(not proof['missing'],'independent wind source transition evidence incomplete')
    need(proof['raw']==raw_pin or PC.pin(proof['raw'])==raw_pin,'wind transition ledger names another exact author source')
    C,V=WW.field_rows(M,S,A);slots,missing=SP.slots(A,C.terminal_i,{})
    need(not missing and set(proof['claims'])==set(slots)==set(proof['expected']),'missing or foreign authored wind field/transition claim')
    for k,r in slots.items():
        q=proof['claims'][k];need(q['path']==k and q['scope']==r['scope'] and q['value_sha256']==r['value_sha256'] and proof['expected'][k]==r,'stale/wrong authored wind transition fact or native scope')
        ep=q['evidence']['artifact'];i=ep['id']
        need(i in records and PC.pin(records[i][1])==ep and records[i][1].get('draft') is False and i!=raw_pin['id'],'foreign/stale independent wind transition evidence')
    # Reuse the exact existing transition kernel; no inferred calm, onset or
    # velocity, even across cuts or native terminal sample.
    return WW.raw_wind(M,S,A)

def numeric(M,S,A,kind,source=None,contract=None,pin=None,tracks=None):
    """Actual deterministic data replay, not an authorization entrypoint.
    All predecessor documents are independently compared to the same source.
    """
    R=WW.raw_wind(M,S,A)
    if kind=='wind-source':return MW.canon(R)+b'\n'
    sr,rb=source;need(rb==MW.canon(R)+b'\n' and sr['sha256']==MW.sha(rb),'foreign or stale registered raw wind source')
    C=WW.contract(M,S,A,R,dict(id=sr['id'],version=str(sr['version']),sha256=sr['sha256'],commit=A['commit']))
    if kind=='wind-contract':return MW.canon(C)+b'\n'
    cp,cb=contract;need(cb==MW.canon(C)+b'\n' and cp['sha256']==MW.sha(cb),'foreign or stale registered wind contract')
    P=dict(format='wind-adapter-pin-1',pin=dict(source=C['source'],contract_sha256=W.digest(C)))
    if kind=='wind-pin':return MW.canon(P)+b'\n'
    pp,pb=pin;need(pb==MW.canon(P)+b'\n' and pp['sha256']==MW.sha(pb),'foreign or stale registered wind pin')
    need(kind=='wind-field' and tracks is not None,'exact numeric AIR track replay required')
    F=W.adapt(M,rb,P['pin'],C);WW.same_field(WW.field_rows(M,S,A)[1],F['samples'])
    # No independent approval of material/force: just actual native model
    # replay and a separate invariant implementation, no track waiver.
    results=AIR.check(M,S,tracks);need(results and all(r['verdict']=='PASS' for r in results),'actual native AIR numeric replay contradiction')
    need(AINV.check_invariants(M,S,tracks),'no actual finite AIR numeric invariant scope')
    return MW.canon(F)+b'\n'

def derive(m,c,rec,selected,guards,kind):
    from gateset import Ctx
    from world import approved_world_compile as AWC
    r=pick(rec,selected,role_set(kind))
    need(not [i for i in guards if rec[i][1]['kind']!='code'],'noncode guard cannot replace selected independent wind source')
    # Actual air tracks remain own physical review. We may independently
    # measure their numeric value, never bootstrap a signed approval or
    # relabel held track bytes as an approved physical witness.
    s=[i for i in selected if i!=r.get('tracks')]
    need(all(rec[i][1].get('draft') is False for i in s),'draft wind/source parent cannot supply approved source model')
    wait(m.source_ok(),'current owner source scope required')
    PC.approved(c,m,[*s,*guards])
    si=r['spec'];mi=r['motion'];sp,sa=rec[si]
    sc=Ctx(c.root,c.project,sp,m=m,id=si);spec_records=PC.exact(m,sc,si)
    need(all(rec.get(i)==v for i,v in spec_records.items()),'AIR exact source ancestry changed')
    material=AWC.approved_replay(sc,m,spec_records,sa,sp)
    ctx=material['ledger']['context']
    need(mi in PC.selected(sa) and ('motion' not in ctx or ctx['motion']==PC.pin(rec[mi][1])),'AIR source model belongs to another exact native motion')
    wi=r['evidence'];proof=SP.ledger_inspect(Ctx(c.root,c.project,rec[wi][0],m=m,id=wi))
    raw=PC.pin(rec[r['author']][1]);C=proof['ledger']['context']
    need(all(C[k]==ctx[k] for k in ('story','plan','stage')) and C.get('motion')==PC.pin(rec[mi][1]) and raw['id'] in PC.selected(rec[wi][1]),'foreign exact wind source story/stage/motion or raw author evidence')
    M,S,A=[doc(rec,r[k]) for k in ('motion','spec','author')]
    authorized_source_fields(M,S,A,proof,raw,rec)
    # Every predecessor is from the same complete current selected source
    # chain, not merely semantically identical bytes imported from elsewhere.
    for k in ('source','contract','pin'):
        if k not in r:continue
        i=r[k];pk='wind-'+k;want=role_set(pk)
        actual={j for j in PC.selected(rec[i][1]) if rec[j][1]['kind']!='code'}
        need(actual=={r[z] for z in want},'foreign exact approved wind predecessor selected source scope')
        stage_declared(c,rec[i][1],pk)
    def pair(k):
        i=r[k];p,a=rec[i];b=Path(p).read_bytes();need(MW.sha(b)==a['sha256'],'wind predecessor bytes changed');return PC.pin(a),b
    tracks=None
    if 'tracks' in r:
        ti=r['tracks'];t=rec[ti][1];stage=ctx['stage']['id'];ro=[j for j in PC.selected(sa) if rec[j][1]['kind']=='air-roster']
        from world import air_model_qualification as AQ
        quals=[j for j in PC.selected(t) if rec[j][1]['kind']==AQ.KIND]
        need(len(ro)==1 and len(quals)<=1 and {j for j in PC.selected(t) if rec[j][1]['kind']!='code'}=={mi,si,stage,ro[0],*quals},'AIR track numeric proof belongs to another motion/spec/stage/roster/calibration')
        tracks=doc(rec,ti)
    b=numeric(M,S,A,kind,**{k:pair(k) for k in ('source','contract','pin') if k in r},tracks=tracks)
    return b,dict(expected={**{'air:'+k:v for k,v in material['expected'].items()},**{'transition:'+k:v for k,v in proof['expected'].items()}},missing=[])
def source_stage_present(c,a,kind):
    return any(s.get('run')==['{py}',WORKER,'approved-'+kind] and a['id'] in [o.get('id') for o in s.get('makes',[])] for s in c.project.get('stages',[]))
def field_source_present(c,a,rec=None):
    A=c.m.d['artifacts']
    hits=[A[r['id']] for r in a['parents'] if A[r['id']]['kind']=='wind-source']
    return len(hits)==1 and source_stage_present(c,hits[0],'wind-source')
def stage_declared(c,a,kind):
    hits=[s for s in c.project['stages'] if a['id'] in [o['id'] for o in s.get('makes',[])]]
    m='approved-'+kind
    need(len(hits)==1 and m in MODES and hits[0].get('diagnostic',False) is False and hits[0].get('run')==['{py}',WORKER,m] and hits[0].get('makes')==[declaration(m,a['id'])],'exact trusted approved wind source coordinator stage required')
    return hits[0]
def approved_replay(c,m,rec,a,p):
    k=a['kind'];need(k in PATHS and a.get('draft') is False,'draft/foreign approved wind role')
    st=stage_declared(c,a,k);s=PC.selected(a);g=PC.guarded(a)
    need(set(st['inputs'])=={i for i in s if rec[i][1]['kind']!='code'},'approved wind selected input declaration changed')
    b,proof=derive(m,c,rec,s,g,k);need(Path(p).read_bytes()==b,'approved wind output differs from independent source model')
    from manifest import Manifest
    now=Manifest(m.path,project=m.project,trust=m.trust);wait(now.source_ok() and now.d['source']==m.d['source'],'current wind source authorization changed during replay')
    PC.approved(c,now,[*s,*g])
    return proof
def field_replay(c,m,rec,a,p):
    """Numerical source proof for current field and actual AIR tracks.
    Does not require or supply full physical AIR track approval.
    Caller keeps physical/visual review independent and diagnostic output
    cannot be promoted to non-draft by this function.
    """
    need(a['kind']=='wind-field','wrong wind field kind')
    if a.get('draft') is False:
        st=stage_declared(c,a,'wind-field');need(set(st['inputs'])=={i for i in PC.selected(a) if rec[i][1]['kind']!='code'},'approved wind-field exact selected declaration differs')
    b,proof=derive(m,c,rec,PC.selected(a),PC.guarded(a),'wind-field')
    need(Path(p).read_bytes()==b,'actual wind field differs from exact current approved source / AIR numeric replay')
    from manifest import Manifest
    now=Manifest(m.path,project=m.project,trust=m.trust);wait(now.source_ok() and now.d['source']==m.d['source'],'current field source authorization changed during replay')
    ss=[i for i in PC.selected(a) if rec[i][1]['kind']!='air-tracks'];PC.approved(c,now,[*ss,*PC.guarded(a)])
    return proof
def stage_metadata(m,root,project,selected,guards,output,declared,*,mode,code_only=True):
    need(mode in MODES and type(code_only) is bool,'exact approved wind mode')
    if code_only:
        need(output is None,'code-only cannot write approved wind source');return dict(mode=mode,production_release=False)
    kind=KINDS[mode];need(RO.matches(declared,declaration(mode,declared['id'])),'wrong approved wind output declaration')
    p=CW.attempt_folder(m,output);live,c,rec=CW.selected_tree(m,root,project,selected,guards)
    st=stage_declared(c,declared,kind);need(set(st['inputs'])=={i for i in selected if rec[i][1]['kind']!='code'},'approved wind selected input mismatch')
    if kind=='wind-field':
        # Actual final writer is admitted only after independent source-model
        # qualification of the actual current track. Numeric field replay
        # alone does not bootstrap that tracked material/physics decision.
        from world import air_model_qualification as AQ
        from gateset import Ctx
        r=pick(rec,selected,role_set(kind));i=r['tracks'];tp,ta=rec[i]
        PC.approved(c,live,[*selected,*guards]);tc=Ctx(c.root,c.project,tp,m=live,id=i)
        q=AQ.qualified_track(tc,live,PC.exact(live,tc,i),ta,tp)
        need(all(q['roles'][k]==PC.pin(rec[r[z]][1]) for k,z in [('wind','source'),('contract','contract'),('pin','pin'),('motion','motion'),('spec','spec')]),'calibrated AIR track belongs to another wind source chain')
    b,_=derive(live,c,rec,selected,guards,kind)
    CW.snapshot_same(live,c,rec,selected,guards);MW.atomic_output(p,{declared['path']:b});f=p/declared['path']
    try:CW.snapshot_same(live,c,rec,selected,guards);need(MW.sha(f.read_bytes())==MW.sha(b),'staged approved wind source changed')
    except Exception:
        if f.is_file() and not f.is_symlink() and MW.sha(f.read_bytes())==MW.sha(b):f.unlink()
        raise
    return dict(format=RULES,mode=mode,output={**declared,'sha256':MW.sha(b)},physical_verified=False,visual_verified=False,production_release=False)
