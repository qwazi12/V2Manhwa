"""Exact registered background layout and plate catalog technical contracts.
Does not draw art, infer missing materials or claim visual source fidelity.
"""
import os
from pathlib import Path
from world import background_gate as G,background_plan as B
from grey3d.motion3_clock import MotionClock,export_rate
RULES='background-contract-1'
def source(c):
    m=G.Manifest(c.m.path,project=c.m.project,trust=c.m.trust);D=G.closure(m,c.id,G.declared_paths(c));G.need(all(c.m.d['artifacts'].get(i)==a for i,(p,a) in D.items()),'manifest snapshot changed')
    p,a=D[c.id];G.need(p==Path(c.file).resolve(),'foreign current artifact')
    return m,D,a,p
def geometry(D,a):
    ids={}
    for role,(kind,fmt) in G.KINDS.items():
        if role not in ('motion','camera','plan'):continue
        j=G.direct(a,D,kind);G.need(len(j)==1,'exactly one direct '+kind+' required');ids[role]=j[0]
    data={k:B.read(D[i][0]) for k,i in ids.items()}
    for k,v in data.items():G.need(v.get('format')==G.KINDS[k][1],'wrong registered '+k+' format')
    return ids,data
def layout_data(D,a,p,ids,data):
    l=B.read(p);parents={k:G.pin(D[i][1]) for k,i in ids.items()};G.need(l.get('parents')==parents,'layout stale world/camera/picture parents')
    M,C,P=(data[k] for k in ('motion','camera','plan'));clock=MotionClock.from_motion(M);w,h=B.size(P['size'],'picture-plan size')
    rates=[export_rate(x) for x in P.get('fps',[])];G.need(bool(rates) and len(set(rates))==len(rates),'missing/duplicate picture rates')
    layouts=[B.Layout(M,l,P,C,clock,r,w,h) for r in rates]
    return layouts[0],parents
def rows(c,rule,msg,review=None,fail=False):
    def row(v,text,kind):
        a=c.m.d['artifacts'][c.id]
        return dict(rule=rule,verdict=v,entity=c.id,unit='artifact',shot=a.get('shot') or 'all',frames=a.get('frames'),units=[c.id] if v=='PASS' else [],missing=[] if v=='PASS' else [c.id],observed=text,expected='exact registered world/material/plate identity and current source proof',evidence=dict(kind=kind,source='live registered background contract replay',artifact=c.id,version=a['version'],fingerprint=a['fp'],sha256=a['sha256'],checker='world/background_contracts.py',checker_version=RULES))
    if fail:return [row('FAIL',msg,'measured')]
    result=[row('PASS',msg,'measured')]
    if review:result.append(row('NEEDS REVIEW',review,'declared'))
    return result
def layout(c):
    try:
        m,D,a,p=source(c);G.need(a['kind']=='background-layout','wrong registered layout kind');ids,data=geometry(D,a);L,_=layout_data(D,a,p,ids,data)
        G.need(G.closure(G.Manifest(m.path,project=m.project,trust=m.trust),c.id,G.declared_paths(c))==D,'background sources changed while checking')
        # Existing source-proof remains independently required. For exact
        # typed current WSP-approved raw adoption only, geometry is a
        # technical PASS; no visual/art approval claim.
        native=not a.get('draft') and any(D[i][1]['kind'] in ('world-source-evidence','background-layout-authoring-result') for i in [x['id'] for x in a['parents']])
        if native:
            from world import source_proof as SP
            F=SP.gate(c);native=bool(F) and all(x['verdict']=='PASS' for x in F)
        return rows(c,'BG-CONTRACT-LAYOUT',f'{len(L.locations)} locations, {len(L.objects)} objects, {len(L.surfaces)} material-bound surfaces and all shot/rate camera ticks verified',None if native else 'authored layout palette/material/lighting requires independent source verification')
    except (ValueError,KeyError,TypeError,AttributeError,OSError) as e:return rows(c,'BG-CONTRACT-LAYOUT',str(e),fail=True)
def catalog(c):
    try:
        a0=c.m.d['artifacts'][c.id];A=c.m.d['artifacts']
        native0=any(A[x['id']]['kind']=='plate' and any(A[y['id']]['kind'] in ('environment-art-observation','supplied-background-adoption','supplied-background-projection-observation') for y in A[x['id']]['parents']) for x in a0['parents'])
        if native0:
            from world import environment_art_returns as ER
            from assets import historical_character_archive as HA
            try:HA.require_read_scope(c.m,c.project,c.id,ER.WORKER,ER.CATALOG)
            except HA.Hold as e:return rows(c,'BG-CONTRACT-CATALOG','not measured',str(e))[-1:]
        m,D,a,p=source(c);G.need(a['kind']=='background-plate-catalog','wrong registered catalog kind');ids,data=geometry(D,a)
        lay=G.direct(a,D,'background-layout');G.need(len(lay)==1,'exact one direct background-layout required')
        lp,la=D[lay[0]];G.need(set(ids.values())<=set(x['id'] for x in la['parents']),'layout lacks exact common source lineage')
        L,parents=layout_data(D,la,lp,ids,data);parents['layout']=G.pin(la)
        cd=B.read(p);plate_ids=G.direct(a,D,'plate');seen=[]
        for q in cd.get('plates',[]):
            i=q['asset']['id'];G.need(i in plate_ids and i not in seen,'plate not exact/unique registered catalog parent');seen.append(i);z=D[i][1]
            G.need(q['asset']==G.pin(z),'stale plate identity')
            G.need(set(ids.values())|set(lay)<=set(x['id'] for x in z['parents']),'plate lacks exact layout/world/shot parents')
            G.need(not (z.get('draft') and q.get('approval') is not None),'draft plate cannot carry owner approval')
        G.need(set(seen)==set(plate_ids),'foreign or omitted registered plate')
        if not plate_ids:
            G.need(cd.get('format')==B.PLATES and set(cd)=={'format','plates'} and cd['plates']==[],'malformed empty catalog')
            return rows(c,'BG-CONTRACT-CATALOG','explicit empty catalog has no hidden substituted plate','missing independent approved background plates')
        members=[*ids.values(),*lay,*plate_ids];base=Path(os.path.commonpath([str(D[i][0].parent) for i in members]));reg={}
        for name,i in ids.items():
            f,z=D[i];reg[i]=dict(kind=G.KINDS[name][1],version=z['version'],sha256=z['sha256'],path=str(f.relative_to(base)))
        f,z=D[lay[0]];reg[lay[0]]=dict(kind=B.LAYOUT,version=z['version'],sha256=z['sha256'],path=str(f.relative_to(base)))
        for i in plate_ids:
            f,z=D[i];reg[i]=dict(kind='background-plate',version=z['version'],sha256=z['sha256'],path=str(f.relative_to(base)))
        native=None
        if any(isinstance(q.get('approval'),dict) and q['approval'].get('format') in ('environment-native-owner-plate-1','environment-supplied-owner-plate-1','environment-projected-owner-plate-1') for q in cd['plates']):
            from world import environment_art_returns as ER
            native=ER.catalog_native(c,m,D,a)
        approved,issues=B.approved_plates(cd,parents,L,reg,base,m.trust,verified_native=native)
        G.need(G.closure(G.Manifest(m.path,project=m.project,trust=m.trust),c.id,G.declared_paths(c))==D,'background sources changed while checking')
        review=None if native is not None and not issues and set(native)==set(plate_ids) else f'{len(issues)} plates lack exact owner approval; independent actor-free pixels, source style and lighting still unverified' if issues else 'exact owner plate signatures not independent source/style/actor-free pixel proof'
        return rows(c,'BG-CONTRACT-CATALOG',f'{len(plate_ids)} registered plate assets and exact catalog/world/guide ancestry verified; {len(approved)} exact signed owner entries',review)
    except (ValueError,KeyError,TypeError,AttributeError,OSError) as e:return rows(c,'BG-CONTRACT-CATALOG',str(e),fail=True)

REGISTRY=[dict(id=r,family='background-contract',purpose='exact registered background geometry or source catalog',applies_to=['studio'],inputs=['motion-3','camera-1','picture-plan-2','background-layout','background-plate-catalog'],unit='artifact',tolerance='exact native geometry, source registration and owner signatures',tolerance_source='background_plan exact technical contract',department='background',severity='blocking',checker='world/background_contracts.py',controls=['background_contracts:test_registered_layout_and_empty_catalog'],faults=['background_contracts:test_registered_layout_and_empty_catalog']) for r in ('BG-CONTRACT-LAYOUT','BG-CONTRACT-CATALOG')]
