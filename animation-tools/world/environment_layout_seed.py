"""Prepare geometry/identity fields for the existing native layout author.

This is an actual metadata producer, not a background-layout or approval.
Unknown source appearance, place, state, material, hidden art and lighting
remain author/reviewer obligations. Source bytes may be hashed for immutable
lineage; no source imagery is decoded or rasterized.
"""
from pathlib import Path
from collections import defaultdict
import copy
from world import native_layout_authoring as NLA,background_plan as B,source_fixed_support as FS,source_proof as SP
from finish import production_cels as PC,production_cel_worker as CW
from motion import worker as W
from plan import schema as PS,continuity_obligations as CO
from grey3d.motion3_clock import MotionClock,exact_index,rational
from studio import role_output as RO

KIND='background-layout-seed';RULES=KIND+'-1';WORKER='world/environment_layout_seed.py'
ROLES=(NLA.REQUEST,)
need=PC.need;wait=PC.wait
def digest(x):return W.sha(W.canon(x))
def keyed(rows,label):
    d={r['id']:r for r in rows};need(len(d)==len(rows),'duplicate '+label);return d
def anchor(prov,units,first):
    if prov.get('kind')!='source':return None
    u=prov.get('unit');span=prov.get('span');q=prov.get('quote')
    need(u in units and type(span) is list and len(span)==2 and all(type(x) is int for x in span) and 0<=span[0]<span[1]<=len(units[u]['text']) and units[u]['text'][slice(*span)]==q,'invalid exact source place/prop anchor')
    if u not in first:return None
    return dict(unit=u,span=span,quote=q,first_native_i=first[u])
def material(x):return x if isinstance(x,str) and x.strip() and x.lower() not in ('unknown','not stated','unresolved') else None

def prepare(P,S,M,C,Pic,*,units,first,panel_sources,request_pin,request_sha256,parents):
    """Exact numerical source-view input, no inferred appearance or role."""
    L=CO.derive(P);V=PS.View(P);clock=MotionClock.from_motion(M)
    step=exact_index(clock.hz/rational(P['timing']['hz'],positive=True),'source/native frame')
    need(step>0 and L['frames']*step==clock.terminal_i and MotionClock(S['hz'],S['samples_n'])==clock and S['source']['plan_sha256']==P['plan_sha256'] and M['parents']['stage']==digest(S),'wrong current source geometry/clock')
    need(C['format']=='camera-1' and Pic['format']=='picture-plan-2' and C['parents']['stage_sha256']==digest(S) and C['parents']['motion_sha256']==digest(M),'foreign native camera/current source motion')
    bounds=[(q['id'],[a*step for a in q['f']]) for q in P['shots']]
    for d in (S,C,Pic):need([(q['id'],q['i']) for q in d['shots']]==bounds,'different current shot clock')
    need(Pic['size']==[C['width'],C['height']] and MotionClock(C['hz'],C['samples_n'])==clock,'foreign picture/camera canvas/clock')
    w,h=B.size(Pic['size'],'layout seed canvas');rates=Pic['fps'];need(rates and len(set(rates))==len(rates),'missing or duplicate delivery rate')
    need(set(C['samples'])=={i for i,_ in bounds},'foreign view sample roster')
    places=keyed(P['places'],'source place');props=keyed(P['props'],'source prop');cast=keyed(P['characters'],'source actor')
    fixed=FS.derive(P,S);st=keyed(S['objects'],'stage object');pt=keyed(S['things'],'stage prop');ob=keyed(M['objects'],'native object');sf=keyed(M['surfaces'],'native surface');sts=keyed(S['surfaces'],'stage surface')
    need(set(ob)==set(st)|set(pt) and not (set(ob)&set(cast)) and set(M['things'])==set(pt)==set(fixed['movable']),'foreign native object/prop/actor roster')
    need(all(i in sf and sf[i]==d for i,d in sts.items()),'stage surface changed in native motion');need(all(s['object'] in ob and (i in sts or s['object'] in pt) for i,s in sf.items()),'foreign native face ownership')
    FS.verify_native_supports(S,M,fixed)
    holds=[];known_places={};surfloc={}
    for loc,r in sorted(places.items()):
        a=anchor(r['prov'],units,first)
        if not a:holds.append(dict(role='location',id=loc,why='no exact independently grounded named source location'))
        else:known_places[loc]=a
        for face in r['surfaces']:
            sid=face['id'];need(sid not in surfloc,'ambiguous source surface location');surfloc[sid]=loc
    def place_for_surface(sid):
        q=surfloc.get(sid)
        return q if q in known_places else None
    # Bind actual finite set geometry to the source only via an exact
    # surface id. Additional authored surfaces stay geometry-only evidence.
    object_loc={};rows=[]
    for oid,o in sorted(ob.items()):
        need(type(o['static']) is bool and len(o['transforms'])==(1 if o['static'] else clock.samples_n),'incomplete native object transform '+oid)
        for t in o['transforms']:B.rot(t['q']);B.array(t['p'],(3,),'object origin')
        faces=sorted(i for i,s in sf.items() if s['object']==oid)
        if oid in st:
            need(o['static'] and o['transforms']==[dict(p=st[oid]['p'],q=st[oid]['q'])],'stage fixed set changed')
            named={surfloc[i] for i in faces if i in surfloc}
            loc=next(iter(named)) if len(named)==1 and next(iter(named)) in known_places else None
            role='set-static'
        else:loc=None;role='prop'
        object_loc[oid]=loc
        rows.append(dict(id=oid,role=role,location_candidate=loc,location_evidence='EXACT_SOURCE_SURFACE_ID_LINK' if loc else None,
                         source_identity=anchor(props[oid]['prov'],units,first) if oid in props else None,
                         finite_faces=faces,static=o['static'],native_transforms_sha256=digest(o['transforms']),
                         metric_source_shape=pt[oid].get('shape') if oid in pt else None,
                         fixed_source_support=fixed['fixed'].get(oid),
                         source_prop_state_intervals=[dict(native_i=[i*step for i in r['f']],state=r['state'],holders=r['holders'],authority='SOURCE_SYMBOLIC_ONLY') for r in L['props'].get(oid,[])],clean_art_required=True))
    # Symbolic support/ownership only. An unknown or changing location is
    # never assigned by object name or camera focus.
    def actor_loc(state,who):
        q=state['people'][who]
        return place_for_surface(q.get('support')) if q['present'] else None
    def prop_loc(state,oid):
        q=state['things'][oid];a=q.get('at')
        if isinstance(a,str) and a in cast:return actor_loc(state,a)
        if isinstance(a,str) and a in object_loc:return object_loc[a]
        return place_for_surface(a) if isinstance(a,str) else None
    states=[P['opening'],*(V.after[i] for i in V.order)]
    for row in rows:
        oid=row['id']
        if oid in pt:
            at=pt[oid]['at'];initial=place_for_surface(at.get('surface')) if 'surface' in at else actor_loc(P['opening'],at['held_by']) if at.get('held_by') in cast else None
            symbolic={prop_loc(r,oid) for r in states}
            if initial and symbolic=={initial}:
                row.update(location_candidate=initial,location_evidence='EXACT_STAGE_OPENING_AND_SOURCE_SYMBOLIC_SUPPORT_ACROSS_ALL_STATES');object_loc[oid]=initial
        if row['location_candidate'] is None:holds.append(dict(role='object-location',id=oid,why='no exact stable source location binding; native finite geometry is not a place name'))
        if not row['finite_faces']:holds.append(dict(role='object-geometry',id=oid,why='no finite native face geometry'))
    faces=[];anchors=[]
    for sid,f in sorted(sf.items()):
        v,n=B.polygon(f['local'],sid);local=v.mean(axis=0)
        need(B.inside(v,n,local),'derived finite face guide anchor outside polygon')
        # This is a reproducible native geometry landmark, not an observed
        # source-art landmark or approval of an unseen object side.
        a=dict(id='seed-anchor-'+digest(sid)[:24],surface=sid,local=local.tolist())
        anchors.append(dict(**a,authority='NATIVE_POLYGON_CENTROID_ONLY'))
        mat=material(f.get('material'))
        faces.append(dict(id=sid,object=f['object'],native_local_vertices=f['local'],native_local_normal=n.tolist(),native_material_candidate=mat,
                          palette_rgb=None,source_surface_location=place_for_surface(sid),authority='CURRENT_NATIVE_NUMERIC_GEOMETRY_ONLY'))
        holds.append(dict(role='surface-material-art',id=sid,why='documentary source material/texture/palette requires independent review' if mat else 'material identity unresolved; no RGB inferred'))
    # Retain per-source symbolic world state spans with explicit provenance;
    # default calm/clear/steady is NOT verified weather, sky or light.
    timeline=[]
    for k in sorted({0,L['frames'],*[P['timing']['actions'][i]['effect'] for i in V.order]}):
        q=copy.deepcopy(V.state_at(k)['world'])
        row=dict(start_native_i=k*step,symbolic_state=q,authority='SOURCE_PLAN_SYMBOLIC_STATE_NOT_OBSERVED_WEATHER_OR_LIGHT')
        if not timeline or timeline[-1]['symbolic_state']!=q:timeline.append(row)
    views=[]
    for q in P['shots']:
        sid=q['id'];lo,hi=[i*step for i in q['f']];camera=C['samples'][sid]
        need([r['i'] for r in camera]==list(range(lo,hi)),'missing or duplicate native camera sample')
        for r in camera:B.projection(r['matrix'],w,h)
        for rate in rates:need(lo%clock.export_step(rate)==hi%clock.export_step(rate)==0,'shot not exact delivery-rate slice')
        subjects=[q['focus'],*q.get('extra',[])];locations=set()
        # Symbolic source state only changes at exact effect boundaries.
        for k in sorted({q['f'][0],*[P['timing']['actions'][i]['effect'] for i in V.order if q['f'][0]<=P['timing']['actions'][i]['effect']<q['f'][1]]}):
            st0=V.state_at(k)
            for who in subjects:
                locations.add(actor_loc(st0,who) if who in cast else prop_loc(st0,who) if who in props else who if who in known_places else None)
        candidate=next(iter(locations)) if len(locations)==1 and None not in locations else None
        if candidate and known_places[candidate]['first_native_i']>lo:candidate=None
        if candidate is None:holds.append(dict(role='shot-location',id=sid,why='no exact common source location across shot horizon/subjects'))
        scoped=[dict(unit=u,first_native_i=first[u],eligible_at_guide=first[u]<=lo,panel_source=panel_sources.get(u) if first[u]<=lo else None) for u in q['units'] if u in first]
        views.append(dict(id=sid,native_i=[lo,hi],location_candidate=candidate,camera_sample_sha256=digest(camera),guide_i=lo,camera_matrix=camera[0]['matrix'],
                          delivery_uses={str(rate):(hi-lo)//clock.export_step(rate) for rate in rates},
                          source_units=scoped,source_view_authority='CURRENT_NATIVE_NUMERIC_CAMERA_NOT_SOURCE_PIXEL_VISIBILITY'))
    locations=[]
    for loc,r in sorted(places.items()):
        locations.append(dict(id=loc if loc in known_places else None,source_role=loc,source_name=r['name'] if loc in known_places else None,
                              source_identity=known_places.get(loc),palette_rgb=None,sky=None,sky_status='UNKNOWN_NOT_ABSENCE',weather=None,lighting=None))
        holds.extend(dict(role=kind,id=loc,why='independent source/author evidence required; not automatically inferred') for kind in ('palette','sky','weather','lighting'))
    # Actual editable partial author input keyed exactly like the target
    # layout. The separate seed format deliberately cannot pass B.Layout or
    # be adopted as a source-reviewed response. Nulls are missing, never
    # inferred absence; all authored state spans require full native clock.
    layout_parents={k:{z:parents[v][z] for z in ('id','version','sha256')} for k,v in (('motion','motion'),('camera','camera'),('plan','picture-plan'))} if parents else {}
    template=dict(target_format=B.LAYOUT,scene=None,parents=layout_parents,
                  locations=[dict(id=r['id'],palette=None,sky={'status':'UNKNOWN_NOT_ABSENCE'},states=None) for r in locations],
                  objects=[dict(id=r['id'],location=r['location_candidate'],role=r['role']) for r in rows],
                  surface_materials={r['id']:r['native_material_candidate'] for r in faces},
                  anchors=[{k:r[k] for k in ('id','surface','local')} for r in anchors],
                  shots=[dict(id=r['id'],location=r['location_candidate']) for r in views])
    unknown=['/scene']
    for i,r in enumerate(template['locations']):
        unknown.extend(f'/locations/{i}/{k}' for k in ('palette','sky','states'))
        if r['id'] is None:unknown.append(f'/locations/{i}/id')
    unknown.extend(f'/objects/{i}/location' for i,r in enumerate(template['objects']) if r['location'] is None)
    unknown.extend('/surface_materials/'+SP.esc(k) for k,v in template['surface_materials'].items() if v is None)
    unknown.extend(f'/shots/{i}/location' for i,r in enumerate(template['shots']) if r['location'] is None)
    return dict(format=RULES,request=request_pin,request_sha256=request_sha256,parents=parents,clock=dict(hz=M['hz'],samples_n=clock.samples_n,rates=rates,size=Pic['size']),
                source_plan_sha256=P['plan_sha256'],scene_candidate=None,locations=locations,objects=rows,surfaces=faces,anchor_candidates=anchors,shots=views,symbolic_world_timeline=timeline,
                authoring_template=template,unresolved_field_paths=unknown,
                holds=holds+[dict(role='scene-and-source-art',id='all',why='independent authored scene identity, source appearance, hidden art, occlusion and field-by-field review required')],
                complete_layout=False,source_approval=False,provider_authorized=False,production_release=False)

def declaration(id):
    need(PC.AD.ident(id),'exact seed output id');return dict(id=id,kind=KIND,path=RO.scoped(id,KIND+'.json'))

def derive(m,c,rec,s,g):
    need(len(s)==1 and rec[s[0]][1]['kind']==NLA.REQUEST and not rec[s[0]][1]['draft'] and all(rec[i][1]['kind']=='code' for i in g),'exact current layout authoring request only')
    ri=s[0];a=rec[ri][1];selected=PC.selected(a);guards=PC.guarded(a)
    # The owner/reviewer response is deliberately NOT required to prepare
    # author input. All current context standing remains mandatory.
    req=NLA.request(m,c,rec,selected,guards);need(req==NLA.data(rec,ri),'current exact native layout request replay differs')
    ctx,C,values,clock,units,first,shots,M,Cam,Pic,by=NLA.numeric_context(m,c,rec,selected,guards)
    d=prepare(values['plan'],values['stage'],M,Cam,Pic,units=units,first=first,panel_sources=by,request_pin=PC.pin(a),request_sha256=digest(req),parents={k:PC.pin(rec[i][1]) for k,i in ctx.items()})
    return d

def stage_metadata(m,root,project,s,g,output,declared,*,mode=KIND,code_only=True):
    need(mode==KIND and type(code_only) is bool,'exact layout seed mode')
    if code_only:need(output is None,'code-only cannot stage seed');return dict(format=RULES,production_release=False)
    need(RO.matches(declared,declaration(declared['id'])),'wrong exact seed output')
    hits=[z for z in project['stages'] if z.get('makes')==[declared]]
    need(len(hits)==1 and hits[0].get('diagnostic') is True and hits[0].get('run')==['{py}',WORKER,KIND] and hits[0].get('inputs')==s and not hits[0].get('guard_inputs'),'exact diagnostic seed declaration')
    p=CW.attempt_folder(m,output);live,c,rec=CW.selected_tree(m,root,project,s,g);d=derive(live,c,rec,s,g);raw=W.canon(d)+b'\n';W.atomic_output(p,{declared['path']:raw});f=p/declared['path']
    try:
        now,cc,fresh=CW.selected_tree(live,root,project,s,g);need(fresh==rec and now.d['source']==live.d['source'] and W.sha(f.read_bytes())==W.sha(raw) and PC.same(derive(now,cc,fresh,s,g),d),'layout seed current source changed')
    except Exception:
        if f.is_file() and not f.is_symlink() and W.sha(f.read_bytes())==W.sha(raw):f.unlink()
        raise
    return dict(format=RULES,mode=mode,output={**declared,'sha256':W.sha(raw)},must_register_draft=True,production_release=False)

def gate(c):
    def row(rule,v,msg):
        a=c.m.d['artifacts'][c.id];return dict(rule=rule,verdict=v,entity=c.id,shot='all',unit='artifact',units=[c.id] if v=='PASS' else [],missing_units=[] if v=='PASS' else [c.id],observed=str(msg)[:300],expected='exact source-first finite layout authoring input only; unresolved art and state remain held',evidence=dict(kind='measured' if v=='PASS' else 'declared',source='current independently replayed native layout request and finite source/native geometry',checker=WORKER,checker_version=RULES,artifact=c.id,version=a['version'],fingerprint=a['fp'],sha256=a['sha256']))
    try:
        m,rec,a,p=SP.assert_live(c,KIND);need(a['draft'],'layout seed must remain diagnostic')
        hits=[z for z in c.project['stages'] if z.get('makes')==[declaration(a['id'])]]
        need(len(hits)==1 and hits[0].get('diagnostic') is True and hits[0].get('run')==['{py}',WORKER,KIND] and hits[0].get('inputs')==PC.selected(a) and not hits[0].get('guard_inputs'),'exact current diagnostic seed declaration required')
        d=derive(m,c,rec,PC.selected(a),PC.guarded(a));need(PC.same(d,NLA.CEL.read(p)),'layout seed differs from current exact replay');SP.unchanged(c,m,rec)
        return [row('ENV-SEED-01','PASS','exact current source geometry/identity prefill, unknowns retained'),row('ENV-SEED-02','NEEDS REVIEW','independent author/reviewer layout, palette/light/environment state and art required')]
    except (PC.Hold,NLA.Hold,SP.Hold) as e:return [row('ENV-SEED-01','NEEDS REVIEW',e)]
    except (Exception,SystemExit) as e:return [row('ENV-SEED-01','FAIL',e)]

REGISTRY=[dict(id=i,family='environment-layout-seed',department='background',purpose=p,applies_to=['environment','studio'],checker=WORKER+':gate',inputs=[NLA.REQUEST],unit='artifact',tolerance='exact source/current numerical geometry and unknown appearance withheld',tolerance_source='native stage, motion, camera, picture and source plan replay',severity='blocking',controls=['environment_layout_seed:test_two_registered_native_sources'],faults=['environment_layout_seed:test_two_registered_native_sources','environment_layout_seed:test_numeric_faults']) for i,p in [('ENV-SEED-01','current exact source-first partial layout input'),('ENV-SEED-02','independent actual source/art/layout remains held')]]
