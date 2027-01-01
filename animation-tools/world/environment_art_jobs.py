"""Source-authorized environment art planning before any plate catalog.

No image, model, provider or source invention. Exact same view, material,
state and geometry may share one candidate across rate/native uses; each
requested tick remains explicit. Prop art is separate and needs exact current
ownership, attachment, shape and material. Unknown is a blocker.
"""
from pathlib import Path
from world import background_plan as B,background_contracts as BC,source_proof as SP,set_landmark_continuity as SLC
from finish import production_cels as PC,production_cel_worker as CW,cel_on_record as CEL
from motion import worker as W
from studio import role_output as RO,media_authority as MA
from manifest import Manifest
LAYOUT_MODE='background-layout-adopt';KIND='environment-art-work-orders';FORMAT=KIND+'-2';RULES='environment-art-work-orders-5'
WORKER='world/environment_art_jobs.py';MODES=(LAYOUT_MODE,KIND);MAX_JOBS=20000;MAX_USES=150000
class Hold(ValueError):pass
def need(ok,msg):
    if not ok:raise ValueError(msg)
def wait(ok,msg):
    if not ok:raise Hold(msg)
def one(rec,ids,kind):
    hit=[i for i in ids if rec[i][1]['kind']==kind];need(len(hit)==1,'exact selected '+kind+' required');return hit[0]
def data(rec,i):return CEL.read(rec[i][0])
def declaration(mode,id):
    need(mode in MODES and PC.AD.ident(id),'exact environment metadata work')
    kind,name=('background-layout','background-layout.json') if mode==LAYOUT_MODE else (KIND,KIND+'.json')
    return dict(id=id,kind=kind,path=RO.scoped(id,name))
def layout_adopt(m,c,rec,selected,guards):
    SP.require_local_scope(m,c.project,selected);s=[i for i in selected if rec[i][1]['kind']!='code']
    from world import native_layout_authoring as NLA
    if any(rec[i][1]['kind']==NLA.RESULT for i in s):
        ids={k:one(rec,s,k) for k in ('motion','camera','picture-plan',NLA.REQUEST,NLA.RESULT)}
        need(set(s)==set(ids.values()),'exact derived reviewed layout/request adopted geometry only')
        PC.approved(c,m,[*selected,*guards]);out=NLA.proof(c,m,rec,ids[NLA.RESULT]);d=out['ledger']
        need(d['request']==PC.pin(rec[ids[NLA.REQUEST]][1]),'foreign native layout authoring request')
        need(d['layout']['parents']=={k:BC.G.pin(rec[ids[v]][1]) for k,v in (('motion','motion'),('camera','camera'),('plan','picture-plan'))},'changed exact adopted native layout geometry')
        return B.canon(d['layout'])
    ids={k:one(rec,s,k) for k in ('motion','camera','picture-plan','world-source-evidence','data')}
    need(set(s)==set(ids.values()),'exact independent layout source/direct geometry only')
    PC.approved(c,m,[*selected,*guards]);from gateset import Ctx
    li=ids['world-source-evidence'];proof=SP.ledger_inspect(Ctx(c.root,c.project,rec[li][0],m=m,id=li));wait(not proof['missing'],'independent layout authored source evidence incomplete')
    ri=ids['data'];need(proof['raw']['id']==ri and proof['raw']['sha256']==rec[ri][1]['sha256'],'raw layout not exact independently reviewed source')
    d=data(rec,ri);parents={k:BC.G.pin(rec[ids[v]][1]) for k,v in (('motion','motion'),('camera','camera'),('plan','picture-plan'))}
    need(d.get('format')==B.LAYOUT and d['parents']==parents,'stale exact layout parents')
    need(proof['ledger']['context']['motion']['id']==ids['motion'],'source layout proof belongs to other native motion')
    M,C,P=(data(rec,ids[k]) for k in ('motion','camera','picture-plan'));clock=B.MotionClock.from_motion(M)
    for rate in P['fps']:B.Layout(M,d,P,C,clock,B.export_rate(rate),*P['size'])
    # Exact immutable raw copy, never a rewritten or self-approved layout.
    return rec[ri][0].read_bytes()
def surface_row(L,sid,g):
    return dict(id=sid,object=g['object'],role=g['role'],world_m=g['world'].tolist(),normal=g['normal'].tolist(),material=L.mat[sid],rgb=L.locations[L.roles[g['object']]['location']]['palette'][L.mat[sid]])
class SourceClaims:
    """Exact reviewed fields needed by this location, shot, surface and state.
    Partition once, so unrelated panel references cannot leak into art packets.
    """
    def __init__(self,layout,proof,end,shots):
        from world import native_layout_authoring as NLA
        from bisect import bisect_right
        self.bisect=bisect_right
        if proof.get('ledger',{}).get('format')==NLA.RESULT+'-2':
            expected,_=NLA.expected(layout,end,shots)
        else:
            expected,missing=SP.slots(layout,end,shots)
            wait(not missing,'incomplete exact layout sourced fields')
        self.proof=proof;self.expected=expected
        need(set(proof['claims'])<=set(expected),'foreign exact environment source claim')
        self.fixed={};self.states={};self.state_ranges={}
        for path,w in expected.items():
            bits=path.split('/');head=bits[1]
            if head=='locations' and len(bits)>4 and bits[3]=='states':
                self.states.setdefault(int(bits[2]),{}).setdefault(tuple(w['scope']),[]).append(path)
            else:
                key=(head,bits[2]) if len(bits)>2 else (head,None)
                self.fixed.setdefault(key,[]).append(path)
        for n,d in self.states.items():
            ranges=sorted(d);need(ranges and ranges[0][0]==0 and ranges[-1][1]==end and all(x[1]+1==y[0] for x,y in zip(ranges,ranges[1:])),'incomplete state source interval coverage')
            self.state_ranges[n]=ranges
        self.loc={r['id']:n for n,r in enumerate(layout['locations'])}
        self.obj={r['id']:n for n,r in enumerate(layout['objects'])}
        self.shot={r['id']:n for n,r in enumerate(layout['shots'])}
        self.anchor_surfaces={}
        for n,r in enumerate(layout['anchors']):self.anchor_surfaces.setdefault(r['surface'],[]).append(n)
    def select(self,loc,objects,surfaces,shot,i):
        n=self.loc[loc];keys=[('scene',None),('locations',str(n)),('shots',str(self.shot[shot]))]
        keys.extend(('objects',str(self.obj[o])) for o in sorted(objects))
        keys.extend(('surface_materials',SP.esc(s)) for s in sorted(surfaces))
        keys.extend(('anchors',str(a)) for s in sorted(surfaces) for a in self.anchor_surfaces.get(s,[]))
        paths=[]
        for k in keys:
            wait(k in self.fixed,'exact current independently sourced environment field absent '+str(k))
            paths.extend(self.fixed[k])
        ranges=self.state_ranges.get(n,[]);at=self.bisect(ranges,(i,float('inf')))-1
        wait(at>=0 and ranges[at][0]<=i<=ranges[at][1],'current exact independently sourced environment state absent')
        paths.extend(self.states[n][ranges[at]])
        claims=[];refs={}
        for k in sorted(set(paths)):
            v=self.proof['claims'].get(k);w=self.expected[k]
            wait(v is not None,'exact current independently sourced environment field missing '+k)
            need(v['scope']==w['scope'] and w['scope'][0]<=i<=w['scope'][1] and v['value_sha256']==w['value_sha256'],'stale or out-of-scope environment source field '+k)
            r=v['evidence']['artifact'];unit=v['evidence']['unit']
            for z in [r,*self.proof.get('art_source_units',{}).get(unit,[])]:
                need(refs.setdefault(z['id'],z)==z,'contradictory exact environment source artifact version')
            claims.append(dict(path=k,value_sha256=v['value_sha256'],relation=v['relation'],source=r,unit=unit))
        return sorted(refs.values(),key=lambda x:x['id']),W.sha(W.canon(claims))
def prop_data(stage,tracks,oid,i,geometry):
    wait(stage is not None and tracks is not None,'current approved prop ownership/attachment/metric source tracks absent')
    q=[r for r in stage['things'] if r['id']==oid];t=[r for r in tracks['props'] if r['id']==oid]
    wait(len(q)==len(t)==1,'unknown prop metric/owner identity')
    x=q[0];rows=t[0]['samples'];need(0<=i<len(rows) and rows[i]['i']==i,'prop state wrong native tick')
    s=rows[i]['state'];need(s['mode'] in ('attached','free','rest') and ('owner' in s and 'attachment' in s) and (s['owner'] is not None and s['attachment'] is not None if s['mode']=='attached' else s['owner'] is None and s['attachment'] is None),'incomplete exact prop owner/grip')
    wait(x.get('material') not in (None,'not stated','unknown') and x.get('shape') and geometry,'unknown prop material/metric shape or source faces')
    return dict(id=oid,shape=x['shape'],material=x['material'],owner=s['owner'],mode=s['mode'],attachment=s['attachment'],source=s.get('source'))
def prop_role_roster(M,L,stage,tracks,*,require_native=False):
    """Classify each exact source prop independently of the layout's labels.
    A movable or passive prop may have static transforms; motion state is
    not proof it belongs to a painted background. The canonical current
    stage/native motion/actor tracks must agree before any drawing order.
    """
    def ids(rows,label):
        need(isinstance(rows,list) and all(isinstance(x,dict) and isinstance(x.get('id'),str) and x['id'] for x in rows),'malformed '+label+' roster')
        v={x['id'] for x in rows};need(len(v)==len(rows),'duplicate '+label+' identity');return v
    all_roles=ids(L['objects'],'layout objects')
    named={x['id'] for x in L['objects'] if x.get('role')=='prop'}
    native=M.get('things')
    if require_native:need(isinstance(native,dict),'missing canonical motion prop identity roster')
    if native is not None:need(isinstance(native,dict) and all(isinstance(x,str) and x for x in native),'malformed native motion prop identity roster')
    if stage is None:
        wait(not named and not native and tracks is None,'actual current stage and ownership tracks required for every source prop')
        return []
    source=ids(stage.get('things'),'source stage prop')
    wait((tracks is not None) or not source,'current independently measured ownership tracks absent')
    tracked=ids(tracks.get('props'),'current prop track') if tracks is not None else set()
    need(source==tracked,'source stage/ownership prop identity roster differs')
    if native is not None:need(source==set(native),'source stage/native motion prop identity roster differs')
    need(source<=all_roles and source==named,'source prop missing or reclassified into background/set artwork')
    return sorted(source)

def recipe(M,C,P,L,proof,pins,*,stage=None,tracks=None):
    clock=B.MotionClock.from_motion(M);w,h=B.size(P['size'],'environment canvas');rates=sorted(P['fps'],key=int)
    need(len(set(rates))==len(rates) and rates,'exact requested rates')
    props=prop_role_roster(M,L,stage,tracks);groups={};uses_n=0
    source_index=SourceClaims(L,proof,clock.terminal_i,{s["id"]:[s["i"][0],s["i"][1] if s["i"][1]==clock.terminal_i else s["i"][1]-1] for s in P["shots"]})
    for rate in rates:
        R=B.Layout(M,L,P,C,clock,B.export_rate(rate),w,h);step=clock.export_step(B.export_rate(rate))
        for shot in R.shots.values():
            sid=shot['id'];loc=R.shotloc[sid]['location']
            for i in range(*shot['i'],step):
                geo=R.geometry(loc,i);state=R.state(loc,i);cam=R.cams[sid][i][0].tolist()
                bg=[surface_row(R,k,v) for k,v in sorted(geo.items()) if v['role']!='prop']
                sky=R.locations[loc]['sky'];wait(bg or sky is not None,'empty environment geometry has no explicit background/sky')
                loc_objects=[o for o,r in R.roles.items() if r['location']==loc and r['role']!='prop']
                # No actor/prop shadows prepainted; those follow independent
                # runtime lighting/depth. Reject unexplained object without faces.
                wait(all(any(g['object']==o for g in geo.values()) for o in loc_objects),'located set object has no exact source geometry')
                items=[('background',loc,bg,None,loc_objects,sky)]
                for oid,r in sorted(R.roles.items()):
                    if r['location']!=loc or r['role']!='prop':continue
                    faces=[surface_row(R,k,v) for k,v in sorted(geo.items()) if v['object']==oid]
                    prop=prop_data(stage,tracks,oid,i,faces);items.append(('prop',oid,faces,prop,[oid],None))
                for kind,identity,faces,prop,objects,sky in items:
                    refs,claim_digest=source_index.select(loc,set(objects),{f["id"] for f in faces},sid,i)
                    anchors=SLC.expected(R,L,proof,sid,i,objects,role=kind)
                    scope=dict(landmark_checks=anchors,role=kind,identity=identity,scene=R.scene,location=loc,state={k:state[k] for k in ('id','weather','lighting')},camera=cam,canvas=[w,h],surfaces=faces,sky=sky,palette=R.locations[loc]['palette'],prop=prop,source_refs=refs,actor_placeholders=False,transparent_outside_prop=kind=='prop')
                    # Camera/tick/shot identity remains in uses. Reuse only
                    # when exact world/material/light/view/owner all match.
                    key=W.sha(W.canon(scope));g=groups.setdefault(key,dict(scope=scope,uses=[]))
                    g['uses'].append(dict(rate=str(rate),frame=i//step,i=i,shot=sid,source_claims_sha256=claim_digest));uses_n+=1
                    wait(len(groups)<=MAX_JOBS and uses_n<=MAX_USES,'exact environment art workload exceeds bound; partition source ranges, never silently sample')
    rows=[]
    for k,v in sorted(groups.items()):
        v['uses'].sort(key=lambda x:(int(x['rate']),x['frame']));need(len({(u['rate'],u['frame'],u['shot']) for u in v['uses']})==len(v['uses']),'duplicate environment art native use')
        v.update(scope_sha256=k);v['id']=W.sha(W.canon(v));rows.append(v)
    need(rows and sum(len(v['uses']) for v in rows)==uses_n,'incomplete environment art roster')
    loc={x['id']:x['location'] for x in L['objects']};shot_locations={x['location'] for x in L['shots']}
    # Explicit prop coverage per named source identity; an object outside
    # every shot remains tracked, not falsely approved or painted into bg.
    prop_uses={i:sum(len(j['uses']) for j in rows if j['scope']['role']=='prop' and j['scope']['identity']==i) for i in props}
    need(all(prop_uses[i]>0 if loc[i] in shot_locations else prop_uses[i]==0 for i in props),'source prop work completeness differs from active shot locations')
    roster=[dict(id=i,location=loc[i],uses=prop_uses[i],disposition='SEPARATE_PROP_ART_WORK_REQUIRED' if prop_uses[i] else 'OUTSIDE_ALL_CURRENT_SHOT_LOCATIONS_NO_PAINT_APPROVAL') for i in props]
    d=dict(format=FORMAT,version=RULES,inputs=pins,rates=[str(r) for r in rates],jobs=rows,uses_n=uses_n,prop_role_roster=roster,authority='SOURCE_GEOMETRY_ART_WORK_ONLY_NO_ART_OR_PROVIDER_APPROVAL',production_release=False)
    d['jobs_sha256']=W.sha(W.canon(d));return d
def local_original_art_reference(m,rec,li,proof,rq,ctx,src,unit):
    """Return only the actual current authorized global original text root;
    no projected/normalized source bytes as substitute art source."""
    projection=proof['ledger'].get('source_projection');need(projection and projection==data(rec,rq).get('source_projection') and src['source_event']==projection['source_event']==m.d['source']['event'] and ctx==PC.pin(rec[ctx['id']][1]) and src['normalized']==projection['source']==proof['ledger']['context']['story'] and src['reading']==projection['reading'] and unit in projection['source_units'],'foreign original source-local art claim projection')
    raw=src['source'];rid=raw['id'];need(rid in rec and raw==PC.pin(rec[rid][1]) and raw['kind']=='data' and rid in m._upstream(li) and rid in m._upstream(ctx['id']),'foreign exact current original typed text authority')
    return [raw]

def derive(m,c,rec,selected,guards):
    SP.require_local_scope(m,c.project,selected);s=[i for i in selected if rec[i][1]['kind']!='code'];from world import native_layout_authoring as NLA
    source_kind=NLA.RESULT if any(rec[i][1]['kind']==NLA.RESULT for i in s) else 'world-source-evidence'
    ids={k:one(rec,s,k) for k in ('background-layout','motion','camera','picture-plan',source_kind)}
    extras=set(s)-set(ids.values());props={}
    if extras:
        need(len(extras)==2,'prop work needs exact stage and state tracks pair')
        props={k:one(rec,list(extras),k) for k in ('stage','actor-state-tracks')}
    PC.approved(c,m,[*selected,*guards]);from gateset import Ctx
    li=ids['background-layout'];proof=SP.authored(Ctx(c.root,c.project,rec[li][0],m=m,id=li),m,rec,rec[li][1],rec[li][0]);wait(not proof['missing'],'current source proof is incomplete')
    need(ids[source_kind] in PC.selected(rec[li][1]) and proof['ledger']==data(rec,ids[source_kind]),'foreign selected independent layout evidence')
    # For chapter units, exact authorized actual source crop must be a
    # selected ancestor of the actual reviewed analysis record. Never infer
    # a crop from names or substitute a text summary for visual source.
    story=data(rec,proof['ledger']['context']['story']['id']);units={u['id']:u for u in story['units']};art_source_units={}
    for claim in proof['claims'].values():
        unit=claim['evidence']['unit'];u=units[unit]
        if unit in art_source_units:continue
        if source_kind==NLA.RESULT and unit in proof['ledger'].get('panel_units',{}):
            # Exact current CSR package unit->canonical-panel mapping
            # from the independently replayed native layout source proof.
            r=proof['ledger']['panel_units'][unit];pins=[r['record'],r['panel']]
            need(all(p==PC.pin(rec[p['id']][1]) and p['id'] in m._upstream(li) for p in pins) and [p['kind'] for p in pins]==['data','panel'],'stale/foreign exact chapter visual source refs')
            art_source_units[unit]=pins;continue
        if u.get('kind')!='panel':
            if source_kind==NLA.RESULT:
                rq=proof['ledger']['request']['id'];ctx=data(rec,rq)['inputs']['source-record'];src=data(rec,ctx['id'])
                # The typed original story record already binds the actual
                # owner-authorized original text. No new source file or
                # normalized-record-only provider disclosure.
                if rec[ctx['id']][1]['kind']=='original-story-source-record':
                    raw=src['source'];rid=raw['id'];actual=PC.pin(rec[rid][1]);need(raw=={('fingerprint' if k=='fp' else k):v for k,v in actual.items()} and rec[rid][1]['kind']=='data' and rid in m._upstream(li) and rid in m._upstream(ctx['id']),'foreign actual original typed source text')
                    art_source_units[unit]=[actual]
                elif rec[ctx['id']][1]['kind']=='typed-scene-asset-source-authority':
                    art_source_units[unit]=local_original_art_reference(m,rec,li,proof,rq,ctx,src,unit)
                else:raise Hold('current chapter text unit lacks independently mapped actual panel source')
            continue
        hits=[i for i in m._upstream(li) if i in rec and rec[i][1]['kind']=='data' and rec[i][1]['sha256']==u.get('record_sha256')];wait(len(hits)==1,'current exact chapter analysis record for environment source art missing')
        panels=[i for i in m._upstream(hits[0]) if i in rec and rec[i][1]['kind']=='panel'];wait(len(panels)==1,'current exact authorized source panel ancestor missing; no generic substitute')
        art_source_units[unit]=[PC.pin(rec[hits[0]][1]),PC.pin(rec[panels[0]][1])]
    proof=dict(proof,art_source_units=art_source_units)
    L,M,C,P=(data(rec,ids[k]) for k in ('background-layout','motion','camera','picture-plan'))
    # Stage/track versions are part of actual source selection; no diagnostic
    # or source-absent prop track may be treated as approved physical art scope.
    # The approved layout proof always carries an exact source stage. A
    # caller omitting optional prop inputs cannot hide source props by
    # classifying them as background geometry. In production the motion
    # artifact also independently declares the complete native prop roster.
    sid=proof['ledger']['context']['stage']['id']
    need(sid in rec and sid in m._upstream(li) and rec[sid][1]['kind']=='stage','current exact independently selected source stage missing from layout ancestry')
    S=data(rec,sid);T=None
    if props:
        T=data(rec,props['actor-state-tracks']);need(props['stage']==sid and T['samples_n']==M['samples_n'] and T['hz']==M['hz'] and T['inputs']['motion_sha256']==W.sha(W.canon(M)),'current exact prop state not bound to source/native motion')
    prop_role_roster(M,L,S,T,require_native=True)
    pins={k:PC.pin(rec[i][1]) for k,i in {**ids,**props}.items()}
    return recipe(M,C,P,L,proof,pins,stage=S,tracks=T)
def stage(m,root,project,selected,guards,output,declared,*,mode,code_only=True):
    need(mode in MODES and type(code_only) is bool,'exact environment metadata mode')
    if code_only:need(output is None,'code-only cannot write scoped environment work');return dict(mode=mode,authority='CODE_ONLY_NO_ENVIRONMENT_ART')
    need(RO.matches(declared,declaration(mode,declared['id'])),'wrong exact environment output')
    SP.require_local_scope(m,project,selected);p=CW.attempt_folder(m,output);live,c,rec=CW.selected_tree(m,root,project,selected,guards)
    raw=layout_adopt(live,c,rec,selected,guards) if mode==LAYOUT_MODE else W.canon(derive(live,c,rec,selected,guards))+b'\n'
    CW.snapshot_same(live,c,rec,selected,guards);W.atomic_output(p,{declared['path']:raw});f=p/declared['path']
    try:CW.snapshot_same(live,c,rec,selected,guards);need(W.sha(f.read_bytes())==W.sha(raw),'staged source/work order changed')
    except Exception:
        if f.is_file() and not f.is_symlink() and W.sha(f.read_bytes())==W.sha(raw):f.unlink()
        raise
    return dict(mode=mode,output={**declared,'sha256':W.sha(raw)},provider_authorized=False,production_release=False)
def gate(c):
    a=c.m.d['artifacts'][c.id]
    def row(v,why):return [dict(rule='EAJ-01',verdict=v,entity=c.id,shot='all',unit='item',units=[c.id] if v=='PASS' else [],missing_units=[] if v=='PASS' else [c.id],observed=why,expected='current exact source geometry material/owner scoped art work order only',evidence=dict(kind='declared' if v=='NEEDS REVIEW' else 'measured',source='independently verified world fields and native frame scope',checker=WORKER,checker_version=RULES,artifact=c.id,sha256=a['sha256'],version=a['version'],fingerprint=a['fp']))]
    try:
        SP.require_local_scope(c.m,c.project,[c.id]);m=Manifest(c.m.path,project=c.m.project,trust=c.m.trust);rec=PC.exact(m,c,c.id);d=derive(m,c,rec,PC.selected(a),PC.guarded(a));need(d==CEL.read(c.file),'wrong exact environment job roster')
        return row('PASS','complete exact source-approved art work scope and native use roster; no artwork approval')
    except (Hold,PC.Hold,SP.Hold,MA.Refused) as e:return row('NEEDS REVIEW',str(e)[:250])
    except (Exception,SystemExit) as e:return row('FAIL',str(e)[:250])

# Only actual data-level controls named here. No actual live/visual positive receipt exists yet.
REGISTRY=[{'id': 'EAJ-01', 'family': 'world', 'department': 'background', 'purpose': 'exact scoped background/prop work jobs', 'applies_to': ['studio'], 'checker': 'world/environment_art_jobs.py:gate', 'inputs': ['background-layout', 'environment-art-work-orders', 'environment-art-observation', 'plate'], 'unit': 'artifact', 'tolerance': 'exact current registered source/geometry and independent stage/motion/track/layout prop roster; unresolved evidence blocks', 'tolerance_source': 'native background source contract', 'severity': 'blocking', 'controls': ['f_environment_art_jobs:test_work_exact_reuse','f_environment_art_jobs:test_exact_source_disclosure','f_environment_art_jobs:test_exact_state_interval_scope','f_environment_art_role_roster:test_two_source_props_exact_art_scope'], 'faults': ['f_environment_art_jobs:test_missing_source','f_environment_art_jobs:test_missing_current_surface_or_state_fields','f_environment_art_jobs:test_stale_and_foreign_field','set_landmark_continuity:test_wrong_or_missing_source','f_environment_art_role_roster:test_actual_reclassification_omission_refused','f_environment_art_role_roster:test_stage_or_motion_or_tracking_prop_missing','f_environment_art_role_roster:test_omitting_optional_selected_prop_scope_cannot_hide_source_props','f_environment_art_role_roster:test_no_prop_scene_background_and_unknown_object']}]
