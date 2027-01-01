"""Exact actor source-palette role and authored scene lighting binding.

No colour transform, BRDF or guessed palette interpolation. The per-use
approved C3 workorder and source-bound background workorder are prerequisites.
A named lighting missing from the approved material palette is unresolved,
not an instruction to use neutral or a nearest named lighting.
"""
import math,re
from finish import production_cels as PC
from render import raster_provenance as RPV

def need(v,msg):
    if not v:raise ValueError(msg)
def label(k):
    need(isinstance(k,str) and k.strip(),'missing exact approved material role');return re.sub(r'[^a-z0-9]+','-',k.casefold()).strip('-')
def source(appearance,part,lighting):
    need(appearance['part']['id']==part,'foreign approved body material role')
    materials=[appearance['part']['material']]
    from assets import pack as PK
    side=appearance['part']['side'];plain=PK.palette_name(part)
    for x in appearance['costume']:
        if plain in x['joins'] and (plain in ('head','neck','torso','pelvis') or x['side']==side):materials.append(x['material'])
    h=appearance['hair']
    if h['status']=='present' and part=='head':materials.append(h['material'])
    exact={};missing=[];declared={}
    for m in materials:
        k=label(m['palette_key']);need(k,'missing approved material role')
        # Distinct independently drawn physical parts may share one exact
        # approved palette key (bilateral costume joins on a centre owner,
        # or hair explicitly using head material). Deduplicate colour roles,
        # never art/geometry or identity. A normalized alias or conflicting
        # light variant under the same key remains an ambiguity.
        if k in declared:
            need(PC.same(m,declared[k]),'ambiguous conflicting approved material role or light variants');continue
        declared[k]=m
        rgb=m['rgb_by_light'].get(lighting)
        if rgb is None:missing.append(k);exact[k]=None;continue
        need(type(rgb) is list and len(rgb)==3 and all(type(x) in (int,float) and math.isfinite(x) and 0<=x<=255 for x in rgb),'invalid approved source RGB palette')
        # Source palette is RGB; existing rendered checker consumes BGR.
        exact[k]=[int(round(x)) for x in rgb]
    return dict(lighting=lighting,materials=exact,colours=None if missing else [list(reversed(x)) for x in exact.values()],unknown=missing,authority='EXACT_APPROVED_NAMED_SOURCE_PALETTE_REFERENCE_ONLY_NOT_CALIBRATED_LIGHTING')

def frame_lighting(work,r,n,i,shot):
    hits=[j for j in work['jobs'] if j['scope']['role']=='background' and any((u['rate'],u['frame'],u['i'],u['shot'])==(r,n,i,shot) for u in j['uses'])]
    need(len(hits)==1,'missing/duplicate exact approved background lighting source use')
    j=hits[0];s=j['scope']['state'];k=s['lighting'];need(type(k) is str and k.strip(),'missing exact declared scene lighting')
    return k,j['id']

def bind(q,M,scopes,rec,request_id):
    """Use the exact source background guard already independently verified
    by approved render request, and the exact source C3 cel workorder.
    Legacy diagnostic supplied packs do not establish native appearance.
    """
    if not any('character' in z for z in M['skeletons'].values()) and not any('source_appearance' in l for s in scopes.values() for l in s['logical'].values()):return scopes
    a=rec[request_id][1];gs=[i for i in PC.guarded(a) if rec[i][1]['kind']=='background-observation']
    need(len(gs)==1,'exact current independent background observation guard required for native actor palette')
    from world import native_background_coverage as NBC
    bg=RPV.jd(rec,gs[0]);need(bg['format']==NBC.OBS+'-2' and bg['authority']=='EXACT_BACKGROUND_SOURCE_ART_PIXELS_ONLY_NOT_FINAL_COMPOSITE' and not rec[gs[0]][1]['draft'],'foreign native background source observation')
    from world import environment_art_jobs as EJ
    ws=[i for i in PC.selected(rec[gs[0]][1]) if rec[i][1]['kind']==EJ.KIND];need(len(ws)==1,'exact background lighting work-order source absent')
    wi=ws[0];work=RPV.jd(rec,wi);need(work['format']==EJ.FORMAT and work['version']==EJ.RULES and bg['inputs'][EJ.KIND]==RPV.pin(rec[wi][1]) and not rec[wi][1]['draft'],'foreign background lighting work-order source')
    for role,k in [('motion','movement'),('camera','camera'),('picture-plan','layerplan')]:need(work['inputs'][role]==RPV.pin(rec[q['inputs'][k]['id']][1]),'foreign source palette native geometry')
    designs={x['id'] for x in q['inputs']['designs']}
    index={}
    for j in work['jobs']:
        if j['scope']['role']!='background':continue
        k=j['scope']['state']['lighting'];need(type(k) is str and k.strip(),'missing exact declared scene lighting')
        for u in j['uses']:
            key=(u['rate'],u['frame'],u['i'],u['shot']);need(key not in index,'duplicate exact approved background lighting use');index[key]=(k,j['id'])
    for (r,n),f in scopes.items():
        key=(r,n,f['i'],f['shot']);need(key in index,'missing exact approved background lighting source use');lighting,job=index[key];out={}
        for k,l in f['logical'].items():
            if l['kind']!='part' or l['state'] in ('out','absent'):continue
            ap=l.get('source_appearance');need(ap is not None and ap['actor']==l['actor'] and ap['part']['id']==l['part'] and ap['pack']['id'] in designs and ap['pack']==RPV.pin(rec[ap['pack']['id']][1]),'foreign or missing exact native C3 source palette')
            out[k]=dict(source(ap,l['part'],lighting),pack=ap['pack'],background=RPV.pin(rec[gs[0]][1]),work=RPV.pin(rec[wi][1]),lighting_job=job)
        f['actor_palette']=out
    return scopes
