"""Exact live raster ledger gate for the Bloodshot scene exporter.

Technical checks measure decoded actual pixels. They do not know a fictional
character's identity, hidden paint, anatomy or whether occlusion is artistically
correct. Each exact shot/rate remains NEEDS REVIEW for an independent human
review of actual layers against the source and movement; owner approval remains
separate. No observer is enrolled by this module. No rendering/execution.
"""
import json,stat,sys
from collections import defaultdict
from pathlib import Path
import cv2,numpy as np
HERE=Path(__file__).resolve().parent
if str(HERE) not in sys.path: sys.path.insert(0,str(HERE))
import bloodshot_scene as BS
import request as RQ
from rendered import steady
RULES='bs-layers-5'; RASTER_RULES='bs-raster-4'; FORMAT=BS.FORMAT

def req(ok,text): BS.require(ok,text)
def hash_json(o): return BS.sha(json.dumps(o,sort_keys=True,separators=(',',':'),allow_nan=False).encode())
def read_file(m,i,max_bytes=BS.MAX_BYTES):
    p=m.file(i); root=Path(m.root).resolve(); real=p.resolve()
    rel=p.absolute().relative_to(Path(m.root).absolute()); current=root
    for part in rel.parts:
        req(part not in ('..','.'),'artifact path escaped')
        current=current/part; req(not current.is_symlink(),'artifact traversed symlink')
    req(root in real.parents and current==real,'artifact path escaped')
    st=p.stat(); req(stat.S_ISREG(st.st_mode) and st.st_size<=max_bytes and not getattr(st,'st_flags',0)&0x40000000,'artifact unavailable or exceeds safe local bound')
    b=steady(p); req(BS.sha(b)==m.d['artifacts'][i]['sha256'],'registered artifact byte mismatch'); return b

def raster_roles(m,v,qid=None):
    """Closed selected parent shapes. Legacy technical-only rasters cannot
    satisfy separate provenance gate. Guard refs never supply a selected role."""
    from manifest import dependency_refs,record_fingerprint
    req(v.get('kind')=='bloodshot-raster','wrong raster kind')
    refs=dependency_refs(v);req(v.get('fp')==record_fingerprint(v),'raster fingerprint changed')
    for ref in refs:
        a=m.d['artifacts'].get(ref['id']) or {}
        req(all(a.get(k)==ref[k] for k in ('sha256','fp','version')),'stale raster source/guard parent')
    parents=v['parents']; by={m.d['artifacts'][p['id']]['kind']:p['id'] for p in parents}
    req(len(by)==len(parents) and set(by) in ({'renderrequest'},{'renderrequest','cel-candidate','cel-return-set'},{'renderrequest','production-cel','production-cel-return-set'},{'renderrequest','plate','background-plate-catalog'},{'renderrequest','ordinary-auxiliary-recipe','ordinary-auxiliary-paint'}),'raster requires exact direct request and approved source role pair, or legacy diagnostic request only')
    req(qid is None or by['renderrequest']==qid,'raster belongs to another renderrequest')
    return by

def raster_request(m,policy,rid,qid=None):
    v=m.d['artifacts'].get(rid) or {}; by=raster_roles(m,v,qid);i=by['renderrequest']
    q=json.loads(read_file(m,i,64*1024*1024)); reasons=RQ.verify(m,policy,q); req(not reasons,'raster request does not stand: '+'; '.join(reasons)[:400]); return q

def raster_pixels(b,q):
    W,H=q['size']; req(type(W) is int and type(H) is int and 16<=W<=3840 and W*9==H*16,'bounded exact 16:9 raster required')
    req(b[:8]==b'\x89PNG\r\n\x1a\n' and len(b)>=33 and b[12:16]==b'IHDR' and int.from_bytes(b[16:20],'big')==W and int.from_bytes(b[20:24],'big')==H,'raster PNG dimensions wrong')
    pic=cv2.imdecode(np.frombuffer(b,np.uint8),cv2.IMREAD_UNCHANGED); req(pic is not None and pic.shape==(H,W,4) and pic.dtype==np.uint8,'raster pixel format wrong')
    alpha=pic[:,:,3]; ys,xs=np.nonzero(alpha)
    return dict(sha256=BS.sha(b),decoded_bgra_sha256=BS.sha(pic.tobytes()),visible_pixels=len(xs),opaque_pixels=int(np.count_nonzero(alpha==255)),bbox=None if not len(xs) else [int(xs.min()),int(ys.min()),int(xs.max()+1),int(ys.max()+1)])

def raster_findings(m,policy,i):
    try:
        roles=raster_roles(m,m.d['artifacts'][i])
        if 'ordinary-auxiliary-paint' in roles:
            from studio import media_authority as MA
            MA.active('raster','ledger','candidate')
        q=raster_request(m,policy,i); d=raster_pixels(read_file(m,i,32*1024*1024),q)
        return [dict(rule='BSR-01',verdict='PASS',shot='all',frames=None,observed=f"Technical raster only ({'legacy sole request: no artwork provenance' if len(roles)==1 else 'typed source roles, ledger provenance gate still required'}): exact request {q['id']}; BGRA {d['decoded_bgra_sha256']}; nonzero/opaque alpha {d['visible_pixels']}/{d['opaque_pixels']}, bbox {d['bbox']}",expected='exact registered request dimensions and pixel bytes; NOT artistic/owner approval')]
    except (RQ.Refused,KeyError,IndexError,TypeError,ValueError,OSError,AttributeError,OverflowError) as e:
        return [dict(rule='BSR-01',verdict='FAIL',shot='all',frames=None,observed=str(e)[:500],expected='exact registered RGBA and direct renderrequest parent')]

def raster_gate(c):
    import policy as PL
    from render import raster_source_evidence as NRS
    from studio import media_authority as MA
    from assets import historical_character_archive as HA
    try:NRS.raster_scope(c.m,c.project,c.id)
    except (MA.Refused,HA.Hold) as e:return [dict(rule='BSR-01',verdict='NEEDS REVIEW',shot='all',frames=None,observed=str(e),expected='exact signed source read scope')]
    return raster_findings(c.m,PL.POLICY,c.id)

def inspect(m,policy,i):
    """Recheck exact registered bytes, expected scopes, and actual raster alpha.
    Never issues approval; returns reusable inputs and deterministic measurements.
    """
    a=m.d['artifacts'].get(i) or {}; req(a.get('kind')=='bloodshotlayers','wrong ledger kind')
    A=m.d['artifacts']
    if any(A.get(p['id'],{}).get('kind')=='bloodshot-raster' and any(A.get(q['id'],{}).get('kind')=='ordinary-auxiliary-paint' for q in A[p['id']]['parents']) for p in a['parents']):
        from studio import media_authority as MA
        MA.active('ledger','candidate')
    ledger=json.loads(read_file(m,i,64*1024*1024)); parents=a['parents']; par={p['id']:p for p in parents}; req(len(par)==len(parents),'duplicate registered parent')
    for rid,p in par.items():
        v=m.d['artifacts'].get(rid) or {}; req(all(v.get(k)==p.get(k) for k in ('sha256','fp','version')),'stale parent snapshot')
    qids=[rid for rid in par if m.d['artifacts'][rid]['kind']=='renderrequest']; req(len(qids)==1,'one exact registered renderrequest required'); qid=qids[0]
    q=json.loads(read_file(m,qid,64*1024*1024)); reasons=RQ.verify(m,policy,q); req(not reasons,'render request no longer stands: '+'; '.join(reasons)[:400])
    # Re-read the exact current parent bytes through the safe path as well as RQ.
    F={r:json.loads(read_file(m,q['inputs'][r]['id'],64*1024*1024)) for r in RQ.ROLES}
    for d in q['inputs']['designs']: read_file(m,d['id'],64*1024*1024)
    used=set(); actual={}; raster_bytes=0; decoded_bytes=0
    def read(ref):
        nonlocal raster_bytes,decoded_bytes
        rid=ref['id']; req(rid in par and rid!=qid,'raster is not direct registered parent'); v=m.d['artifacts'][rid]
        req(v['kind']=='bloodshot-raster' and v['sha256']==ref['sha256'],'wrong raster kind/hash')
        req(RQ.gates_for(policy,v['kind'])[0].get('bloodshot-raster')==RASTER_RULES,'typed raster gate missing/stale')
        req(not m.problems([rid],policy),'raster has a manifest problem')
        # The exact request already stands; typed sources are separate selected roles.
        raster_roles(m,v,qid)
        used.add(rid); b=read_file(m,rid,32*1024*1024); raster_bytes+=len(b)
        W,H=q['size']; decoded_bytes+=W*H*4; req(raster_bytes<=BS.MAX_BYTES and decoded_bytes<=2_000_000_000,'raster budget exceeded')
        actual[rid]=raster_pixels(b,q)
        return b
    scenes,cache=BS.plan(q,F,ledger,read); req(set(par)==used|{qid},'unused/foreign ledger parents')
    rows=defaultdict(list)
    for r,R in ledger['rates'].items():
        for f in R:
            rows[(r,f['shot'])].append(dict(n=f['n'],i=f['i'],show=f['show'],layers=[dict(layer=v['id'],raster=v['raster']['id'],drawn_i=v.get('drawn_i'),pixels=actual[v['raster']['id']]) for v in f['layers']]))
    return dict(request=qid,request_identity=q['id'],ledger_sha256=a['sha256'],groups=[dict(rate=r,shot=s,frames=[f['n'] for f in v],uses=sum(len(f['layers']) for f in v),measurements_sha256=hash_json(v)) for (r,s),v in rows.items()],rasters=len(actual),asset_measurements_sha256=hash_json(actual),authority='TECHNICAL_PIXEL_MEASUREMENTS_ONLY')

def findings(m,policy,i):
    try:
        d=inspect(m,policy,i)
    except (RQ.Refused,KeyError,IndexError,TypeError,ValueError,OSError,AttributeError,OverflowError) as e:
        return [dict(rule='BSL-01',verdict='FAIL',shot='all',frames=None,observed=str(e)[:500],expected='exact trusted request and actual complete registered raster layers')]
    F=[dict(rule='BSL-01',verdict='PASS',shot='all',frames=None,observed=f"{d['rasters']} exact BGRA rasters; live decoded alpha, bounds and bytes {d['asset_measurements_sha256']}; ledger {d['ledger_sha256']}",expected='exact layer/clock/exposure/camera lineage and actual measured raster pixels')]
    for g in d['groups']:
        F.append(dict(rule='BSL-02',verdict='NEEDS REVIEW',shot=g['shot'],frames=g['frames'],observed=f"{g['rate']}fps {g['uses']} exact layer uses, measured digest {g['measurements_sha256']}; ledger {d['ledger_sha256']}. Identity, pose, ownership, prematting and occlusion need independent actual-art review; no enrolled pixel observer.",expected='independent reviewer looks at these actual layers, geometry, source identity and mattes; not an inferred or renderer-provided claim'))
    return F

def gate(c):
    import policy as PL
    from render import raster_source_evidence as NRS
    from studio import media_authority as MA
    from assets import historical_character_archive as HA
    try:NRS.ledger_scope(c.m,c.project,c.id)
    except (MA.Refused,HA.Hold) as e:return [dict(rule=r,verdict='NEEDS REVIEW',shot='all',frames=None,observed=str(e),expected='exact signed source read scope') for r in ('BSL-01','BSL-02')]
    return findings(c.m,PL.POLICY,c.id)


def _registry(id,purpose,controls,faults):
    return dict(id=id,family='bloodshot-technical-layer',purpose=purpose,applies_to=['artifact','layer','frame'],inputs=['render-1','bloodshot-raster','bloodshot-layer-assets-1'],unit='native-layer-use',tolerance='exact bytes/clock/role/visible alpha',tolerance_source='full-canvas prematted layer and exact native request',department='render',severity='blocking',checker='render/bloodshot_layers.py',controls=['e5_bloodshot_registry:'+x for x in controls],faults=['e5_bloodshot_registry:'+x for x in faults])
REGISTRY=[
    _registry('BSR-01','actual bounded decoded RGBA and exact selected request/typed source role identity; technical only',['test_raster_live'],['test_raster_changed']),
    _registry('BSL-01','complete native layer roster, current source bytes, exact alpha/state and source drawing ticks',['test_layer_live'],['test_layer_missing_source','test_layer_actual_raster_stale','test_layer_wrong_source_tick','test_layer_missing_active_depth','test_scene_duplicate_active_depth','test_layer_visible_out']),
    _registry('BSL-02','actual layer identity/pose/occlusion/matting review remains independent of technical gate',['test_layer_live'],['test_layer_fake_review_refused'])]
