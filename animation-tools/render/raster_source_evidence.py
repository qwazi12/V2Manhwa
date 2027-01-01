"""Independent exact individual raster source replay (copy identity, not art).
No caller-provided measurements or recipe, no media permission creation.
"""
from pathlib import Path
from finish import production_cels as PC, production_cel_worker as CW
from render import native_raster_worker as NW, raster_provenance as RPV, native_raster_materialize as M, proof_on_record as P
from studio import media_authority as MA
from manifest import Manifest
RULES='native-raster-source-1'
WORKER='render/native_raster_worker.py'
CHECKER='render/raster_source_evidence.py'
ROLES=(
    ('renderrequest',PC.CEL_KIND,PC.RETURN_KIND),
    ('renderrequest','plate','background-plate-catalog'),
    ('renderrequest','ordinary-auxiliary-recipe','ordinary-auxiliary-paint'))
need=PC.need

def scope(m,project,i,mode):
    from assets import historical_character_archive as HA
    MA.active('raster','ledger','candidate','ordinary-prop-ledger')
    out=HA.require_read_scope(m,project,i,WORKER,mode)
    rows=[s for s in project["stages"] if s.get("makes")==[out] and s.get("run")==["{py}",WORKER,mode]]
    a=m.d["artifacts"][i]
    need(len(rows)==1 and rows[0].get("inputs")==PC.selected(a),"producer selected identities/order differs from exact registered ancestry")
    need(set(rows[0].get("guard_inputs",[]))<=set(PC.guarded(a)),"producer required guard absent from registered ancestry")
    return out

def raster_scope(m,project,i):
    return scope(m,project,i,'raster')

def ledger_scope(m,project,i):
    scope(m,project,i,'ledger')
    a=m.d['artifacts'][i]
    for ref in a['parents']:
        if m.d['artifacts'][ref['id']]['kind']=='bloodshot-raster':raster_scope(m,project,ref['id'])

def selected(m,a):
    ids=PC.selected(a);guards=PC.guarded(a);A=m.d['artifacts']
    kinds=tuple(A[i]['kind'] for i in ids)
    PC.wait(kinds in ROLES,'legacy/unsupported raster has no current production source pair')
    need(len(set(ids+guards))==len(ids+guards) and all(A[i]['kind']=='code' for i in guards),'foreign or repeated raster guard/source')
    need(a['kind']=='bloodshot-raster' and not a['draft'],'wrong raster identity')
    return ids,guards

def match_spec(a,s,rec,ids):
    need(a['id']==s['id'] and [RPV.pin(rec[i][1]) for i in ids]==s['parents'] and s['uses'],'foreign source recipe raster/parent/use')
    need(s['recipe_id']==M.digest(s['recipe']),'wrong source recipe digest')
    need(len({(u['rate'],u['n'],u['layer']) for u in s['uses']})==len(s['uses']),'duplicate raster use')

def exact_hash(expected_sha,actual_sha):
    # Hidden RGB is not artwork approval, but a deterministic copy operation
    # must preserve all four source channels, even alpha-zero texels.
    need(PC.hx(expected_sha) and PC.hx(actual_sha) and expected_sha==actual_sha,'full decoded BGRA differs from registered approved source copy')
    return actual_sha

def inspect(c):
    raster_scope(c.m,c.project,c.id)
    m=Manifest(c.m.path,project=c.m.project,trust=c.m.trust)
    rec=RPV.closure(m,c.id,c.project,c.root);path,a=rec[c.id]
    need(path==Path(c.file).resolve() and not a['draft'] and all(c.m.d['artifacts'].get(i)==v and not v['draft'] for i,(_,v) in rec.items()),'stale/foreign/draft raster ancestry')
    ids,guards=selected(m,a)
    PC.approved(c,m,[*ids,*guards])
    qid,q,F=NW.request_scope(m,c,rec,ids)
    s=NW.derive_recipe(m,c,rec,ids,qid,q,F)
    match_spec(a,s,rec,ids)
    source=s['recipe']['source'];kind=source['kind'];ref=source['cel'] if kind=='part' else source['plate'] if kind=='background' else source['auxiliary_paint']
    raster_scope(m,c.project,c.id)
    expected=M.pixels(s['recipe'],RPV.decode_image(RPV.stable(rec,ref['id'],P.MAX_PNG),q['size'],'plate' if kind=='background' else 'raster'),q['size'])
    raster_scope(m,c.project,c.id)
    actual=RPV.decode_image(RPV.stable(rec,c.id,P.MAX_PNG),q['size'],'raster')
    h=exact_hash(P.sha(expected.tobytes()),P.sha(actual.tobytes()))
    fresh=Manifest(m.path,project=m.project,trust=m.trust)
    raster_scope(fresh,c.project,c.id)
    need(RPV.closure(fresh,c.id,c.project,c.root)==rec,'source or raster lineage changed during replay')
    for i in (ref['id'],c.id):RPV.stable(rec,i,P.MAX_PNG)
    return dict(raster=RPV.pin(a),source=ref,recipe_sha256=M.digest(s),decoded_bgra_sha256=h,uses=s['uses'],authority='DETERMINISTIC_COPY_IDENTITY_ONLY')
def gate(c):
    from assets import historical_character_archive as HA
    a=c.m.d['artifacts'][c.id]
    try:
        d=inspect(c);v='PASS';u=[f"{x['rate']}:{x['n']}:{x['layer']}" for x in d['uses']];msg=f"exact independent source copy {d['decoded_bgra_sha256']}; no artistic approval"
    except (PC.Hold,RPV.Hold,MA.Refused,HA.Hold) as e:v='NEEDS REVIEW';u=[];msg=str(e)
    except (Exception,SystemExit) as e:v='FAIL';u=[];msg=str(e)
    return [dict(rule='NRS-01',verdict=v,entity=c.id,shot='all',frames=None,unit='native-layer-use',units=u,missing_units=[] if u else [c.id],observed=msg[:500],expected='current independently replayed exact approved source recipe and full decoded BGRA',evidence=dict(kind='declared' if v=='NEEDS REVIEW' else 'measured',artifact=c.id,version=a['version'],fingerprint=a['fp'],sha256=a['sha256'],checker=CHECKER,checker_version=RULES))]

REGISTRY=[dict(id='NRS-01',family='raster-source',department='render',purpose='independent current individual source copy identity',applies_to=['asset','layer','frame'],checker=CHECKER+':gate',inputs=['bloodshot-raster','renderrequest','production-cel','plate','ordinary-auxiliary-paint'],unit='native-layer-use',tolerance='exact full decoded BGRA, approved current recipe/use and signed media scope',tolerance_source='registered approved source and native clock',severity='blocking',controls=['raster_source_evidence:test_exact'],faults=['raster_source_evidence:test_foreign','raster_source_evidence:test_no_scope','raster_source_evidence:test_source_roles','raster_source_evidence:test_wrong_producer'])]
