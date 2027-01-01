"""Source-first metric procurement work order, before adaptive geometry.

An independently compared plan supplies identities and exact source evidence,
not an arbitrary default room or a calibrated set. The work order enumerates
missing documentary inputs by source role. A bounded source phrase extractor
recognizes only explicit metric adjective phrases and exact material adjectives;
uncertain/multiple/local-coordinate/relative facts remain review obligations.
The existing adaptive optimizer and independent geometry approval remain the
authority for a numerical candidate. No provider, media or approval here.
"""
import copy, math, re
from decimal import Decimal, InvalidOperation
from plan import schema as X, story
from motion import worker as W,layout_author as LA,layout_author_record as LR,stage as ST
from character import skeleton as SK

FORMAT='metric-source-work-order-1'
RESULT='metric-source-candidate-review-1'
METHOD='source-procurement-1'
class Hold(ValueError):pass
def need(ok,why):
    if not ok:raise Hold(why)
def sha(o):return W.sha(W.canon(o))
def source_plan(source_raw,plan_raw):
    S=W.exact_json(source_raw,'exact story source');P=W.exact_json(plan_raw,'exact source plan')
    need(S.get('format')=='story-source-1' and S.get('sha256')==X.sha(S['units']),'stale canonical story source')
    need(P.get('format')=='plan-2' and P.get('plan_sha256')==X.sha({k:v for k,v in P.items() if k!='plan_sha256'}) and P.get('source')==S,'stale/foreign exact plan source')
    U={u['id']:u for u in S['units']};need(len(U)==len(S['units']),'duplicate source unit')
    return S,P,U

def quote(prov,U):
    need(isinstance(prov,dict) and prov.get('kind')=='source','missing exact source identity evidence')
    u=prov.get('unit');s=prov.get('span');q=prov.get('quote')
    need(u in U and isinstance(s,list) and len(s)==2 and all(type(i) is int for i in s) and 0<=s[0]<s[1]<=len(U[u]['text']) and U[u]['text'][slice(*s)]==q and isinstance(q,str) and q.strip(),'source identity quote/span differs')
    return dict(unit=u,span=list(s),quote=q)

# These are explicit local dimensions, NOT a world bearing. In particular
# "long", "large", "left", "across", "about" and compound dimensions do not
# create exact metric facts automatically.
DIM=re.compile(r'(?<![\w.])(?P<num>\d+(?:\.\d+)?)\s*(?P<unit>centimet(?:er|re)s?|cm|millimet(?:er|re)s?|mm|met(?:er|re)s?|m)(?:\s+|-)\s*(?P<axis>tall|high|wide|deep)\b',re.I)
UNITS={'cm':Decimal('.01'),'mm':Decimal('.001'),'m':Decimal(1)}
METRIC_CUE=re.compile(r'(?<![\w.])\d+(?:\.\d+)?\s*(?:centimet(?:er|re)s?|cm|millimet(?:er|re)s?|mm|met(?:er|re)s?|m|feet|foot|ft|inches?|inch|kg|kilograms?)(?!\w)',re.I)
REL_CUE=re.compile(r'\b(?:(?:to the )?(?:left|right) of|in front of|next to)\b',re.I)
AMBIG=re.compile(r'\b(?:about|around|roughly|approximately|almost|nearly|at least|at most|less than|more than|not|between|or|estimated)\b',re.I)
MATERIALS=set(X.LEX['materials'])
RELATIONS={'left','right','left of','right of','to the left of','to the right of','in front of','behind','beside','near','next to','opposite','between','by','under','over','above','below'}
def scale(unit):
    if unit in UNITS:return UNITS[unit]
    return Decimal('.001') if unit.startswith('milli') else Decimal('.01') if unit.startswith('centi') else Decimal(1)

def facts(row,kind,prov):
    q=prov['quote'];out=[];holds=[]
    evidence=lambda a,b:dict(unit=prov['unit'],span=[prov['span'][0]+a,prov['span'][0]+b],quote=q[a:b])
    for m in DIM.finditer(q):
        if AMBIG.search(q):holds.append(dict(reason='source metric expression is qualified/ambiguous',evidence=evidence(*m.span())));continue
        try:v=Decimal(m['num'])*scale(m['unit'].lower());n=float(v)
        except (InvalidOperation,OverflowError):holds.append(dict(reason='nonfinite source metric expression',evidence=evidence(*m.span())));continue
        if not math.isfinite(n) or n<=0:holds.append(dict(reason='nonpositive/nonfinite source dimension',evidence=evidence(*m.span())));continue
        field={'tall':'height_m','high':'height_m','wide':'width_m','deep':'depth_m'}[m['axis'].lower()]
        out.append(dict(field=field,unit='m',value=n,source=evidence(*m.span()),scope='entity-local'))
    # Other metric-looking prose is not silently omitted. It cannot supply
    # shape axes, units, a range or a bodily origin without separate review.
    for m in METRIC_CUE.finditer(q):
        if not any(x.start()<=m.start() and m.end()<=x.end() for x in DIM.finditer(q)):
            holds.append(dict(reason='source metric quantity lacks supported unambiguous typed dimension/mass relation',evidence=evidence(*m.span())))
    tokens=story.tokens(q)
    # Direct material adjective plus a following noun in the exact physical
    # entity mention. A noun 'a glass' without explicit trait is not material
    # calibration, nor is a character named Steel.
    mats=[t for j,t in enumerate(tokens) if t.k=='w' and t.l in MATERIALS and
          (t.l in row.get('traits',[]) or kind in ('prop','surface','place') and j+1<len(tokens) and tokens[j+1].k=='w')]
    if len(mats)>1 or mats and (AMBIG.search(q) or re.search(r'\b(?:with|coated|plated|painted|covered|lined|trimmed)\b',q,re.I)):
        holds.append(dict(reason='source material is ambiguous, composite or scoped to a component',evidence=prov))
    elif len(mats)==1:
        t=mats[0];out.append(dict(field='material',unit='identity',value='wood' if t.l=='wooden' else t.l,source=evidence(t.s,t.e),scope='entity-local'))
    by={}
    for r in out:by.setdefault(r['field'],set()).add(r['value'])
    for f,v in by.items():
        if len(v)>1:holds.append(dict(reason='conflicting exact source '+f,evidence=prov))
    return out,holds

def request(source_raw,plan_raw):
    S,P,U=source_plan(source_raw,plan_raw);R=[];holds=[]
    if P.get('status')!='COMPLETE' or P.get('unresolved'):
        holds.append(dict(reason='source comprehension or physical action unresolved; not a metric authoring approval',source_unresolved=copy.deepcopy(P.get('unresolved',[]))))
    E={x['id']:x for x in P['characters']+P['props']+P['places']}
    need(len(E)==len(P['characters'])+len(P['props'])+len(P['places']),'duplicate source actor/prop/location')
    kinds={x['id']:'actor' for x in P['characters']}|{x['id']:'prop' for x in P['props']}|{x['id']:'place' for x in P['places']}
    need(set(P['opening']['people'])=={i for i in E if kinds[i]=='actor'} and set(P['opening']['things'])=={i for i in E if kinds[i]=='prop'},'opening identity roster differs')
    fields={'actor':['independently calibrated rig identity','height_m','body footprint and anatomy','initial support and finite region','facing basis and bearing'],'prop':['shape and all dimensions','mass_kg','material','finite support/initial hand ownership','finite placement region'],'place':['scene-local world basis and orientation','finite geometry and dimensions','actual support roster','surface material and friction','safe region and route geometry']}
    def measurements(kind,source_values):
        # Stable machine field IDs, exact no-default documentary scope. A
        # literal source value narrows the request, never supplies calibration.
        names={'actor':['rig_identity','height_m','body_geometry','initial_support','placement_region','facing_basis_bearing'],
               'prop':['shape_dimensions','height_m','width_m','depth_m','mass_kg','material','initial_support_ownership','placement_region'],
               'place':['local_basis_orientation','finite_geometry','height_m','width_m','depth_m','support_roster','surface_material_friction','placement_route_regions'],
               'surface':['surface_object_transform','finite_support_polygon','height_m','width_m','depth_m','material','friction','load_capacity']}[kind]
        return [dict(field=i,status='SOURCE_VALUE_DOCUMENTARY_CALIBRATION_REQUIRED' if any(j['field']==i for j in source_values) else 'DOCUMENTARY_VALUE_REQUIRED',source_values=[j for j in source_values if j['field']==i],documentary_value=None) for i in names]
    for i in sorted(E):
        row=E[i];kind=kinds[i];p=row.get('prov',{})
        if p.get('kind')!='source':
            holds.append(dict(entity=i,reason='source location/identity not explicitly named; no default room authorized'))
            prov=None;fs=[];fh=[]
        else:
            prov=quote(p,U);fs,fh=facts(row,kind,prov)
        for x in fh:holds.append(dict(entity=i,**x))
        for x in fs:
            if kind=='place' or (kind=='actor' and x['field']!='height_m'):
                holds.append(dict(entity=i,reason='exact source value needs a separately calibrated matching geometric role (not invented floor/body/material mapping)',evidence=x['source'],field=x['field']))
        R.append(dict(id=i,name=row['name'],role=kind,source=prov,source_kind=row.get('kind'),source_facts=fs,documentary_required=fields[kind],measurements=measurements(kind,fs),
            opening=copy.deepcopy(P['opening']['people' if kind=='actor' else 'things'][i]) if kind in ('actor','prop') else None))
        if kind=='place':
            for s in row['surfaces']:
                spr=s.get('prov',{});sp=quote(spr,U) if spr.get('kind')=='source' else None
                sf,sh=facts(s,'surface',sp) if sp else ([],[])
                for x in sh:holds.append(dict(entity=s['id'],**x))
                for f in sf:holds.append(dict(entity=s['id'],reason='exact named surface source value requires independently bound metric material/dimension reference; current set schema cannot certify this field',field=f['field'],evidence=f['source']))
                R.append(dict(id=s['id'],name=s['name'],role='surface',parent=i,source=sp,source_kind=spr.get('kind'),source_facts=sf,documentary_required=['actual finite support polygon and object transform','surface material identity and calibrated friction','extent/height and load capacity'],measurements=measurements('surface',sf),opening=None))
    needs={r['id']:r for r in R};need(len(needs)==len(R),'duplicate metric role identity')
    relations=[]
    for e in P['reader']['events']:
        for desc in e['manner']:
            words=desc.split();target=words[-1] if words else None;prep=' '.join(words[:-1])
            if target not in needs or prep not in RELATIONS:continue
            # The agreed event + word ledger supplies the exact relation,
            # not its camera/world axis or a numerical gap. Distinct actor,
            # object and action are retained even when another event moves it.
            scopes=[a['span'] for a in P['reader']['account'] if a['unit']==e['unit'] and a['event']==e['id'] and a['how']=='manner' and a.get('entity')==target]
            need(scopes and e['actor'] in needs and e['actor']!=target,'source relation lacks exact independently accounted participants/words')
            spans=sorted(set(tuple(s) for s in scopes));ev=[dict(unit=e['unit'],span=list(s),quote=U[e['unit']]['text'][slice(*s)]) for s in spans]
            relations.append(dict(event=e['id'],actor=e['actor'],target=target,relation=prep,evidence=ev,world_axis=None,required='independent reference frame, exact initial/temporal scope, feasible metric region and physical distance bounds'))
    if relations:
        for r in relations:holds.append(dict(entity=r['actor'],relation=r['event'],reason='source relation needs exact calibrated frame, temporal scope and measured geometry; no implicit screen/body/world left-right'))
    # Unit-wide completeness: measurements outside the introducing entity
    # quote must not disappear merely because the reader named the entity in
    # a different sentence. A later metric statement needs exact resolved
    # entity/axis/source state independently authored.
    scopes=[f['source'] for r in R for f in r['source_facts']]+[h['evidence'] for h in holds if isinstance(h.get('evidence'),dict)]
    for u in U.values():
        for m in METRIC_CUE.finditer(u['text']):
            if not any(z['unit']==u['id'] and z['span'][0]<=m.start() and m.end()<=z['span'][1] for z in scopes):
                holds.append(dict(reason='unbound source metric quantity, exact entity/axis/documentary scope needed',evidence=dict(unit=u['id'],span=list(m.span()),quote=m[0])))
        for m in REL_CUE.finditer(u['text']):
            if not any(r['evidence'][0]['unit']==u['id'] and min(z['span'][0] for z in r['evidence'])<=m.start() and m.end()<=max(z['span'][1] for z in r['evidence']) for r in relations):
                holds.append(dict(reason='unbound source side/relative geometry cue',evidence=dict(unit=u['id'],span=list(m.span()),quote=m[0])))
    D=dict(format=FORMAT,version=METHOD,source_sha256=W.sha(source_raw),plan_sha256=W.sha(plan_raw),semantic_plan_sha256=P['plan_sha256'],source_semantic_sha256=S['sha256'],reading_subject_sha256=X.review_subject(P),roles=R,relations=relations,holds=holds,
           authority='SOURCE_DOCUMENTARY_PROCUREMENT_ONLY',production_eligible=False)
    return dict(D,work_order_sha256=sha(D))

MATERIAL_DOC='scene-environment-material-document-1'
def material_scope(want,P,K,document,scene_intent):
    """Explicit independent documentary mapping of exact literal source
    material to a named finite face. No material from color, no inferred
    friction, no unknown surface fill. Registered LM separately verifies
    the document is an authorized independent root and signed reviewer scope."""
    raw,pin=document;d=W.exact_json(raw,'exact source material document')
    need(type(pin) is dict and set(pin)=={'id','kind','version','fp','sha256'} and pin['kind']=='data' and isinstance(pin['id'],str) and bool(pin['id']) and type(pin['version']) is int and pin['version']>0 and W.ishex(pin['fp']) and W.sha(raw)==pin['sha256'],'stale exact documentary material bytes')
    need(type(d) is dict and set(d)=={'format','scene_intent','plan_sha256','kit_sha256','faces'} and d['format']==MATERIAL_DOC and isinstance(scene_intent,dict) and scene_intent.get('local_plan_sha256')==P['plan_sha256'] and d['scene_intent']==scene_intent and d['plan_sha256']==P['plan_sha256'] and d['kit_sha256']==sha(K),'foreign exact local material scene, plan or finite kit')
    faces={s['id']:(pl['id'],s) for pl in P['places'] for s in pl['surfaces']};need(len(faces)==sum(len(pl['surfaces']) for pl in P['places']),'duplicate named source faces')
    facts0={(r['id'],f['field']):f for r in want['roles'] if r['role'] in ('place','surface') for f in r['source_facts'] if f['field']=='material'}
    need(bool(facts0) and type(d['faces']) is list and len(d['faces'])==len(faces),'exact observed named material face roster required; unknown material needs separate scope')
    out={};bindings=[];seen=set()
    for row in d['faces']:
        need(type(row) is dict and set(row)=={'surface','material','geometry_sha256','method','reference_locator','source_facts'} and row['surface'] in faces and row['surface'] not in out,'foreign or duplicate source material face')
        sid=row['surface'];loc,s=faces[sid];mat=s.get('material');g=K['surfaces'][sid];objs=[o for o in K['objects'] if o['id']==g['object']]
        need(len(objs)==1 and mat in MATERIALS and row['material']==mat and row['geometry_sha256']==sha(dict(surface=sid,polygon=g['local'],object=objs[0])),'material contradicts literal source or calibrated finite face')
        need(row['method'] in ('surveyed-material','calibrated-material-reference') and isinstance(row['reference_locator'],str) and len(row['reference_locator'].strip())>=12,'independent documentary material reference required')
        need(type(row['source_facts']) is list and row['source_facts'],'named material face has no exact source fact binding')
        for f in row['source_facts']:
            need(type(f) is dict,'invalid exact material source fact');key=(f.get('role'),'material');need(set(f)=={'role','source'} and key in facts0 and key not in seen and f['role'] in (sid,loc) and f['source']==facts0[key]['source'] and ('wood' if mat=='wooden' else mat)==facts0[key]['value'],'foreign/stale source material quote, place/face or duplicate role')
            seen.add(key);bindings.append(dict(role=key[0],field='material',actual=facts0[key]['value'],source=f['source'],surface=sid,document=pin))
        out[sid]=ST.prop_material(dict(id=mat,source=row['reference_locator'],sha256=pin['sha256']))
    need(set(out)==set(faces) and seen==set(facts0),'omitted exact named face/material source fact')
    return dict(document=pin,surface_materials=out,bindings=sorted(bindings,key=lambda x:x['role']),authority='DOCUMENTARY_LITERAL_MATERIAL_IDENTITY_ONLY',physical_verified=False,visual_verified=False,production_release=False)

def compare_candidate(work_order,source_raw,plan_raw,kit_raw,binding_raw,prop_raw,skeletons,*,material_document=None,scene_intent=None):
    """Revalidate exact work order, actual metric candidate and explicit
    source values. The data report still owes current independent scope
    and signed documentary calibration gates. Does not sign anything."""
    want=request(source_raw,plan_raw);need(work_order==want,'missing/stale/forged exact source metric procurement work order')
    P=W.exact_json(plan_raw,'source plan');K=W.exact_json(kit_raw,'metric set kit');B=W.exact_json(binding_raw,'metric rig binding');Pr=W.exact_json(prop_raw,'metric props')
    materials=material_scope(want,P,K,material_document,scene_intent) if material_document is not None else None
    allowed={(x['role'],x['field'],sha(x['source'])) for x in materials['bindings']} if materials else set()
    exact_reasons={'exact source value needs a separately calibrated matching geometric role (not invented floor/body/material mapping)','exact named surface source value requires independently bound metric material/dimension reference; current set schema cannot certify this field'}
    holds=[h for h in want['holds'] if not (h.get('reason') in exact_reasons and (h.get('entity'),h.get('field'),sha(h.get('evidence'))) in allowed)]
    need(not holds,'source metric work order remains unresolved: '+str(holds[:2]))
    need(Pr.get('format')=='metric-prop-geometry-1' and set(Pr)=={'format','props'},'wrong exact prop geometry roster')
    mapping=LR.bindings(binding_raw,skeletons)
    expected={r['id']:r for r in want['roles']}
    need(set(mapping)=={i for i,r in expected.items() if r['role']=='actor'} and set(Pr['props'])=={i for i,r in expected.items() if r['role']=='prop'} and set(K['surfaces'])=={i for i,r in expected.items() if r['role']=='surface'},'metric candidate location/actor/prop roster differs from exact source')
    proven=list(materials['bindings']) if materials else [];missing=[]
    for i,r in expected.items():
        kind=r['role']
        if kind=='actor':
            sk=SK.Skeleton(W.exact_json(skeletons[mapping[i]],'current source rig'))
            values={'height_m':float(sk.height)}
        elif kind=='prop':
            p=Pr['props'][i];sh=p.get('shape',{});mat=p.get('material')
            if p.get('fixed_support') is not None:
                values={};missing.append(dict(role=i,field='fixed support complete geometry/material calibration'))
            else:
                if mat is not None:ST.prop_material(mat)
                else:missing.append(dict(role=i,field='material identity and calibration'))
                values={'material':mat['id'] if mat else None}
                if sh.get('kind')=='box':
                    d=sh.get('size',[]);need(len(d)==3,'wrong finite box dimensions');values.update(width_m=d[0],height_m=d[1],depth_m=d[2])
                elif sh.get('kind')=='prism':values['height_m']=sh.get('height')
        else:continue
        for f in r['source_facts']:
            v=values.get(f['field']);truth=f['value']
            need(v is not None,'exact source fact lacks corresponding calibrated metric field '+i+'/'+f['field'])
            if f['unit']=='m':need(type(v) in (int,float) and math.isfinite(v) and abs(v-truth)<=1e-6,'metric candidate contradicts exact source dimension '+i+'/'+f['field'])
            else:need(v==truth,'metric candidate contradicts exact source material '+i+'/'+f['field'])
            proven.append(dict(role=i,field=f['field'],actual=v,source=f['source']))
    need(not missing,'metric documentary inputs remain missing: '+str(missing))
    C,L,old=LA.compile(plan_raw,kit_raw,pins={'plan':W.sha(plan_raw),'kit':W.sha(kit_raw)},skeletons=skeletons,rig_bindings=mapping,prop_assets=Pr['props'])
    return dict(format=RESULT,work_order_sha256=want['work_order_sha256'],source_values_compared=proven,inputs={'kit':W.sha(kit_raw),'bindings':W.sha(binding_raw),'props':W.sha(prop_raw),'rigs':{k:W.sha(v) for k,v in sorted(skeletons.items())}},constraints_sha256=sha(C),layout_sha256=sha(L),
                **({'environment_materials':materials} if materials else {}),authority='NUMERICAL_CANDIDATE_ONLY_SEPARATE_DOCUMENTARY_AND_SOURCE_REVIEW_REQUIRED',production_eligible=False),C,L

def main():
    """Standalone metadata inspection only: exact local source and plan pins."""
    import argparse
    from pathlib import Path
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--source',required=True,type=Path);ap.add_argument('--source-sha256',required=True)
    ap.add_argument('--plan',required=True,type=Path);ap.add_argument('--plan-sha256',required=True)
    a=ap.parse_args();s=a.source.read_bytes();p=a.plan.read_bytes()
    need(W.sha(s)==a.source_sha256 and W.sha(p)==a.plan_sha256,'stale exact local source or plan pin')
    print(W.canon(request(s,p)).decode('utf-8'))
if __name__=='__main__':main()
