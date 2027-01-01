"""Original authored source evidence, never a fabricated manhwa crop.
A standalone design document can describe authored lineage but cannot prove it;
only the current registered source/intent/independent observation replay supplies
verification to C2. No signing or candidate rendering occurs here.
"""
from assets import original_authoring as OA
from motion import worker as W
from finish import production_cels as PC
import math

def need(ok,msg):
    if not ok:raise ValueError(msg)

def pin_shape(p):
    return type(p) is dict and set(p)=={'id','kind','version','fingerprint','sha256'} and type(p['id']) is str and bool(p['id']) and type(p['version']) is int and p['version']>0 and W.ishex(p['fingerprint']) and W.ishex(p['sha256'])

def shape(p):
    return type(p) is dict and set(p)=={'format','source_record','source','intent','canonical_entity','role','raw'} and p['format']=='authored-design-provenance-1' and all(pin_shape(p[k]) for k in ('source_record','source','intent')) and type(p['canonical_entity']) is str and p['canonical_entity'].startswith('original:') and type(p['role']) is str and bool(p['role']) and type(p['raw']) is dict and W.ishex(p['raw'].get('sha256'))

def role_ref(source,role,raw,entity):
    p=dict(format='authored-design-provenance-1',source_record=source['source_record'],source=source['source'],intent=source['intent'],canonical_entity=entity,role=role,raw=raw)
    need(shape(p),'exact original authored source reference required');return p

def subject(source,entity,state):
    hit=[x for x in source['subjects'] if x['canonical_entity']==entity and x['kind']=='character' and x['state']==state]
    need(len(hit)==1,'exact owner-authored character/state absent');return hit[0]

def check_asset(a,verified):
    p=a.get('authored')
    if not shape(p) or a.get('sources') or a.get('inferred') is not False or p['raw']['sha256']!=a.get('sha256'):return 'FAIL','invalid or mixed authored provenance'
    if verified is None:return 'NEEDS REVIEW','original authored intent and actual observed candidate ancestry not independently verified'
    if verified.get(a['id'])!=p:return 'FAIL','different original candidate role or current authored intent'
    return 'PASS','exact independently replayed original authored intent, observed candidate evidence and registered bytes; not source artwork'

def current_context(c,sheet_id):
    """Actual registered production gate scope, never accepted from sheet JSON."""
    from manifest import Manifest
    from assets import design_adoption as DA,design_jobs as DJ
    m=Manifest(c.m.path,project=c.m.project,trust=c.m.trust)
    rec=PC.exact(m,c,sheet_id);a=rec[sheet_id][1];S=W.exact_json(rec[sheet_id][0].read_bytes(),'character sheet')
    from assets.design_paths import scoped_base,normalized_design,normalized_sheet,resolve,SCOPE
    base=scoped_base(S,rec[sheet_id][0].parent,m.root);dp=(base/S['design_set']['file']).resolve();need(dp.is_relative_to(base.resolve()),'design set path escapes sheet root')
    D=W.exact_json(dp.read_bytes(),'approved design set');assets=D['assets']+S['hands'];authored=[x for x in assets if 'authored' in x]
    if S.get('path_scope') is not None:
        from assets.c2_package import verify_sheet_scope
        verify_sheet_scope(c,m,rec,sheet_id,S,D)
    if not authored:return None
    selected=m._upstream(sheet_id);hits=[i for i,(p,b) in rec.items() if i in selected and p==dp and b['sha256']==S['design_set']['sha256']];need(len(hits)==1,'actual authored sheet design-set unregistered')
    need(len(authored)==len(assets) and not S['uneven'],'mixed chapter/original provenance or unsupported inferred unequal geometry')
    direct={p['id'] for p in a['parents']};ri=[i for i in direct if rec[i][1]['kind']==DA.RECIPE_KIND];need(len(ri)==1 and DA.approved_live(m,ri[0],'design-recipe'),'missing current registered original design recipe')
    PC.approved(c,m,ri)
    R=W.exact_json(rec[ri[0]][0].read_bytes(),'original prospective recipe');need(R['actor']==S['character'] and not R['holds'],'wrong or held original design recipe')
    need(normalized_design(D)==R['design_set'],'current approved design differs from exact observed recipe')
    want=dict(R['character_sheet'],design_set=S['design_set'],model_sheet=S['model_sheet']);need(normalized_sheet(S)==want,'current approved sheet differs from original measured recipe')
    # Verify exact model/each materialized view, all must retain raw lineage.
    mp=(base/S['model_sheet']['file']).resolve();mh=[i for i,(p,b) in rec.items() if i in selected and p==mp and b['sha256']==S['model_sheet']['sha256']];need(len(mh)==1 and W.exact_json(mp.read_bytes(),'approved model')==R['model_sheet'],'wrong original model bytes/identity')
    result={}
    for z in authored:
        path=(base if S.get('path_scope')==SCOPE else (dp.parent if z in D['assets'] else base))/z['file'];ids=[i for i,(p,b) in rec.items() if i in selected and b['kind']=='design-view-materialized' and p==path.resolve() and b['sha256']==z['sha256']];need(len(ids)==1 and z['authored']['raw']['id'] in m._upstream(ids[0]) and DA.approved_live(m,ids[0],'view-materialized'),'original candidate bytes not retained in registered selected typed derived view with current witness')
        need(ri[0] in {p['id'] for p in rec[ids[0]][1]['parents']},'derived view belongs to another independently observed recipe')
        ref=z['authored'];need(shape(ref) and all(DJ.pin(m,ref[k]['id'])[0]==ref[k] for k in ('source','source_record','intent')) and OA.authorized(m,ref['intent']['id']) and DA.approved_live(m,ref['source_record']['id'],'source-context'),'authored source/intent stale, unapproved or foreign')
        need(z['id'] not in result,'duplicate authored asset identity');result[z['id']]=ref
    need(PC.exact(Manifest(m.path,project=m.project,trust=m.trust),c,sheet_id)==rec,'original design scope changed during replay')
    return result
