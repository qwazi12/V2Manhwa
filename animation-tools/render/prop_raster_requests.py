"""Exact native prop layer/raster declarations, no media or rendering.

Ordinary path: a global order of all current known prop/actor/set layers is
only a numeric future copy recipe, not an admitted native raster type.
Optical path: per-face existing OMW declarations activate only when independent
finite source geometry actually requires that surface. All face visibility,
source alpha/depth and actual rendered contact remain independently owed.
"""
import collections,heapq
from pathlib import Path
from finish import production_cels as PC,production_cel_worker as CW,cel_on_record as CEL
from render import prop_render_work as PW,prop_layer_scope as PLS,raster_provenance as RPV,request as RQ,proof_on_record as RPO,environment_visual as EV,optical_metric_worker as OMW
from studio import media_authority as MA
from assets import historical_character_archive as HA
from motion import worker as W
KIND=MODE='prop-raster-request-set'
RULES='prop-raster-requests-3'
WORKER='render/prop_raster_requests.py'
ORDINARY_RAW='prop-layer-rgba'
ASSEMBLED_PROOF_REQUEST='prop-rendered-region-proof-request'
MAX_DECLARATIONS=150000
need=PC.need;wait=PC.wait;same=PC.same

def output(kind,id,clock,logical):
    need(PC.AD.ident(id),'invalid prop output identity')
    o=dict(id=id,kind=kind,fps=int(clock['rate']),shot=clock['shot'],frames=[clock['i'],clock['i']],logical=logical)
    if kind in (EV.RAW_KIND,EV.OBS_KIND):
        o['path']=f'optical-metric/{id}'+('.png' if kind==EV.RAW_KIND else '.json')
        return OMW.declaration(kind,o)
    need(kind in (ORDINARY_RAW,ASSEMBLED_PROOF_REQUEST),'foreign future prop output role')
    o['path']=f'props/{id}'+('.png' if kind==ORDINARY_RAW else '.json')
    return o

def job_output(kind,scope,clock,logical):
    id='prop-'+PC.digest(dict(kind=kind,scope=scope,clock=clock,logical=logical))
    return output(kind,id,clock,logical)

def base_order(q,F,e):
    X=F['xsheet'];P=F['layerplan'];r=e['rate'];n=e['n']
    # Shell only contains immutable current native layer IDs. No raster IDs or
    # renderer order labels supplied. Independent source geometry LP decides.
    core={k:e[k] for k in ('n','i','shot')};x=X['rates'][r]['frames'][n];p=P['expected'][r][n]
    need(all({k:z[k] for k in core}==core for z in (x,p)),'foreign native frame/held exposure')
    entry=dict(e,s=x,e=p,a=dict(core,layers=[dict(id=k) for k in q['layers']]))
    order,_,_=RPO.expected_order(q,X,P,entry)
    need(len(order)==len(set(order)) and set(order)==set(q['layers']),'incomplete native base layer order')
    return order

def topo(base,units):
    """All props simultaneously, preserve independently derived actor layer
    order. Exact pair constraints; a cycle or unknown depth does not become
    arbitrary static painter order. Disjoint ties are deterministic only."""
    props={u['logical_id']:u for u in units};need(len(props)==len(units) and not set(props)&set(base),'duplicate prop/native layer identity')
    nodes=set(base)|set(props);edges=set(zip(base,base[1:]));holds=[]
    if props:
        need(base and base[0]=='background','exact ordinary opaque background order')
    for lid,u in props.items():
        holds.extend(u['holds'])
        if u['source'] is None:holds.append(lid+': independently approved prop alpha missing')
        a,b=set(u['ordinary']['must_be_after']),set(u['ordinary']['must_be_before'])
        if u['ordinary']['unknown']:holds.append(lid+': uncertain region ordering')
        if (a|b)-nodes:holds.append(lid+': current compositor lacks owed receiver/actor/prop layer')
        if a&b:holds.append(lid+': contradictory prop order')
        edges|={(k,lid) for k in a&nodes};edges|={(lid,k) for k in b&nodes}
        edges.add((base[0],lid))
    if holds:return None,sorted(set(holds))
    following=collections.defaultdict(set);degree={k:0 for k in nodes}
    for a,b in edges:
        need(a!=b,'self ordering prop layer')
        following[a].add(b);degree[b]+=1
    ready=[k for k in degree if degree[k]==0];heapq.heapify(ready);ordered=[]
    while ready:
        a=heapq.heappop(ready);ordered.append(a)
        for b in sorted(following[a]):
            degree[b]-=1
            if not degree[b]:heapq.heappush(ready,b)
    if len(ordered)!=len(nodes):return None,['cyclic/rank-crossing prop/actor/set depth constraints require independent region composition']
    return ordered,[]

def observation_scope(u,clock,request,work,layer_scope,camera,canvas):
    return dict(clock=clock,request=request,work=work,layer_scope=layer_scope,prop=u['object'],logical=u['logical_id'],scope_sha256=u['scope_sha256'],
        source=u['source']['asset'] if u['source'] else None,native_transform=u['native_transform'],owner=u['owner_state'],held_contact=u['contact'],faces=u['faces'],
        camera=camera,canvas=canvas,required=u['obligations'],independent_expected_not_renderer_labels=True)

def plan(work,scope,q,F,refs,profile):
    need(profile in ('bloodshot','optical'),'explicit current render profile required')
    need(set(refs)=={'request','work','layer_scope'} and PLS.source_pin(refs['layer_scope'])['kind']==PLS.KIND,'exact typed current prop request inputs')
    # Rebuild the current PLS from its PRW + native source rather than trusting
    # an internally consistent edited row/hold digest.
    need(same(scope,PLS.plan(work,q,F,refs['work'],refs['request'])),'stale/forged prop layer work dependency or source order')
    need(scope['work']==refs['work'] and scope['request']==refs['request'],'foreign current prop work/request')
    need(q['size']==F['layerplan']['size'],'foreign native canvas')
    cameras={(s,x['i']):x['matrix'] for s,rs in F['camera']['samples'].items() for x in rs}
    need(len(cameras)==sum(map(len,F['camera']['samples'].values())),'duplicate native camera sample')
    frames=[];used=set();decls={}
    indexed={(f['rate'],f['n'],f['shot'],f['i']):f for f in scope['frames']};need(len(indexed)==len(scope['frames']),'duplicate current prop-layer scope frame')
    for rate,Q in sorted(q['rates'].items(),key=lambda v:int(v[0])):
        for e0 in Q['frames']:
            e=dict(rate=rate,**e0);f=indexed.get((rate,e['n'],e['shot'],e['i']));need(f is not None,'missing current prop-layer scope frame');key=(rate,e['n'])
            need(key not in used,'duplicate prop raster request frame');used.add(key)
            order=base_order(q,F,e);combined,holds=topo(order,f['units']);rows=[]
            deferred=[]
            if f['units'] and any(v['kind'] in ('shadow','effects') for v in F['layerplan']['layers']):
                deferred=['actual auxiliary effect/shadow/prop regional ordering not independently supplied; only independently approved exact zero layers permit ordinary composition'];combined=None
            for u in f['units']:
                clock={k:e[k] for k in ('rate','n','i','shot')}
                bind=observation_scope(u,clock,refs['request'],refs['work'],refs['layer_scope'],cameras[e['shot'],e['i']],q['size'])
                h=PC.digest(bind)
                # Future ordinary whole-layer copy never admitted to existing
                # bloodshot layer schema. Optical source faces use actual
                # OMW declaration shape but activate only for visible geometry.
                ordinary=job_output(ORDINARY_RAW,h,clock,u['logical_id']) if u['source'] is not None else None
                faces=[]
                for sid in u['faces']:
                    supplied=sid in u['optical']['observed_source_faces'] and u['source'] is not None
                    raw=job_output(EV.RAW_KIND,h,clock,sid) if supplied else None
                    obs=job_output(EV.OBS_KIND,h,clock,sid) if supplied else None
                    faces.append(dict(face=sid,source=bind['source'] if supplied else None,raw_declaration=raw,measure_declaration=obs,
                        activation='ONLY_IF_ACTUAL_INDEPENDENT_NATIVE_FINITE_RECEIVER_VISIBLE' if supplied else 'INDEPENDENT_VISIBILITY_OR_NEW_APPROVED_SOURCE_ART_REQUIRED',
                        independent_depth_required=True,approved=False))
                proof=job_output(ASSEMBLED_PROOF_REQUEST,h,clock,u['logical_id'])
                row=dict(logical=u['logical_id'],scope=bind,scope_sha256=h,ordinary=dict(declaration=ordinary,
                   insertion_index=combined.index(u['logical_id']) if combined is not None else None,operation='COPY_EXACT_CURRENT_SOURCE_NO_WARP',
                   actual_raster_role_available=False,constraints=u['ordinary'],deferred_auxiliary=deferred,holds=sorted(set(holds+u['holds']))),
                   optical=dict(faces=faces,independently_owed_full_face_roster=u['faces']),
                   assembled_region=dict(declaration=proof,measure=['actual-source-color-and-alpha','independently-captured-visible-and-amodal-region','metric-near-far-per-region','actual-owner-hand-prop-contact-or-rest-support'],
                      expected_observer_enrolled=False,approval=False),holds=u['holds'])
                for o in [ordinary,proof,*[v[k] for v in faces for k in ('raw_declaration','measure_declaration')]]:
                    if o is None:continue
                    need(o['id'] not in decls,'duplicate future declared prop raster/observation output');decls[o['id']]=o
                    wait(len(decls)<=MAX_DECLARATIONS,'exact prop request roster exceeds bounded size; partition, no silent partial work')
                rows.append(row)
            frames.append(dict(clock={k:e[k] for k in ('rate','n','i','shot')},base_order=order,ordinary_numeric_order=combined,ordinary_holds=holds,ordinary_deferred_auxiliary=deferred,props=rows))
    need(len(used)==len(scope['frames']),'omitted/foreign native prop layer scope frame')
    return dict(format=RULES,inputs=refs,profile=profile,frames=frames,declarations=sorted(decls.values(),key=lambda x:x['id']),
        authority='PROP_RASTER_REQUESTS_ONLY_NO_MEDIA_RENDER_OR_READBACK_APPROVAL',production_release=False,provider_authorized=False)

def match_optical(doc,o,request_pin):
    """Existing OMW future authorized optical consumer. Structure only:
    EV independent expected source visibility/alpha/depth and actual gates run
    separately. No caller may substitute a subtly different same-view asset."""
    need(o.get('kind') in (EV.RAW_KIND,EV.OBS_KIND),'foreign optical prop declaration kind');OMW.declaration(o['kind'],o)
    need(doc['format']==RULES and doc['profile']=='optical' and doc['inputs']['request']==request_pin and not doc['production_release'],'foreign current optical prop raster request')
    found=[]
    for f in doc['frames']:
        k=f['clock']
        if (k['rate'],k['shot'],k['i'])!=(str(o['fps']),o['shot'],o['frames'][0]):continue
        for row in f['props']:
            for face in row['optical']['faces']:
                if face['face']!=o['logical']:continue
                d=face['raw_declaration' if o['kind']==EV.RAW_KIND else 'measure_declaration']
                wait(d is not None,'unmeasured prop face visibility/source alpha; exact source art first')
                need(same(d,o) and d in doc['declarations'],'foreign or swapped optical prop request declaration')
                need(face['source']==row['scope']['source'] and row['scope_sha256']==PC.digest(row['scope']),'foreign prop artwork payload')
                found.append(dict(scope=row['scope'],face=face))
    need(len(found)==1,'missing/duplicate current exact optical prop face request')
    return found[0]

def review_scope(doc,request,raw,frame_receipt,readback):
    """Future independent actual final rendered region receipt structure only.
    No signing/observer enrollment here; never returns a production PASS."""
    need(request['kind']==ASSEMBLED_PROOF_REQUEST and request in doc['declarations'],'foreign rendered prop proof request')
    rows=[u for f in doc['frames'] for u in f['props'] if u['assembled_region']['declaration']==request]
    need(len(rows)==1,'foreign rendered prop observation scope');r=rows[0]
    PC.keys(readback,'format request scope_sha256 source assembled_pixels assembled_frame observer actual_units authority','rendered prop review receipt')
    PC.keys(frame_receipt,'clock candidate image_sha256 decoded_rgba_sha256 canvas','actual current assembled frame identity')
    need(frame_receipt['clock']==r['scope']['clock'] and frame_receipt['candidate']==raw and frame_receipt['canvas']==r['scope']['canvas'] and PC.hx(frame_receipt['image_sha256']) and PC.hx(frame_receipt['decoded_rgba_sha256']),'foreign current actual assembled prop frame receipt')
    need(readback['format']=='prop-rendered-region-observation-1' and readback['request']==request and readback['scope_sha256']==r['scope_sha256'] and readback['source']==r['scope']['source'] and readback['assembled_pixels']==raw and same(readback['assembled_frame'],frame_receipt),'stale source/frame/rendered picture identity')
    need(raw['kind'] in ('bloodshot-render-candidate','production-optical-render-execution') and PC.hx(raw['sha256']) and PC.hx(raw['fp']),'actual final candidate pin required')
    need(readback['authority']=='INDEPENDENT_ACTUAL_RENDERED_REGION_ONLY' and type(readback['observer']) is dict and readback['observer'].get('receipt') is not None,'renderer self report cannot supply independent region evidence')
    units=readback['actual_units'];wanted=set(r['assembled_region']['measure'])
    need(len(units)==len(wanted) and {z.get('unit') for z in units}==wanted and all(z.get('status') in ('OBSERVED','UNKNOWN','MISMATCH') and PC.hx(z.get('evidence_sha256')) for z in units),'missing/duplicate independent actual region/contact evidence')
    # Deliberately no enrollment, signature or decoded pixels authorizing
    # this structure. Existing actual observer gate must acquire and verify.
    return dict(authority='STRUCTURE_ONLY_NOT_ACTUAL_OBSERVATION',verdict='NEEDS REVIEW',reason='actual separately enrolled independent rendered prop observer/metric/contact verification required')

def declaration(id):
    need(PC.AD.ident(id),'invalid prop raster request set ID');return dict(id=id,kind=KIND,path=id+'/prop-raster-requests.json')
def request_profile(project):
    """Choose the request schema without changing the authorized project profile.

    The distinct ordinary-prop compositor consumes the ordinary layer packet.
    Its worker roster, independent observations and release holds remain distinct.
    """
    from studio import optical_profile as OP
    profile=project.get('render_mode')
    need(profile in OP.MODES and not OP.profile_issues(project),'mixed or missing project render profile')
    packet={'ordinary-prop':'bloodshot','bloodshot':'bloodshot','optical':'optical'}[profile]
    return packet

def project_plan(project,work,scope,q,F,refs):
    return plan(work,scope,q,F,refs,request_profile(project))

def derive(m,c,rec,selected,guards):
    MA.active(MODE);ids=[i for i in selected if rec[i][1]['kind']!='code'];by={rec[i][1]['kind']:i for i in ids}
    need(len(ids)==3 and set(by)=={'renderrequest',PW.KIND,PLS.KIND},'exact selected current prop render work/layer scope/native request required')
    qi,wi,li=(by[k] for k in ('renderrequest',PW.KIND,PLS.KIND));PC.approved(c,m,[*selected,*guards])
    need({qi,wi}<=set(PC.selected(rec[li][1])) and qi in PC.selected(rec[wi][1]),'foreign or guard-only prop layer work ancestry')
    q=RPV.jd(rec,qi);from policy import POLICY
    need(not RQ.verify(m,POLICY,q) and not RQ.permitted(m,POLICY,qi),'unapproved current native request')
    work=RPV.jd(rec,wi);scope=RPV.jd(rec,li);layout=work['inputs']['layout']['id']
    need(layout in PC.selected(rec[wi][1]) and work['inputs']['layout']==PC.pin(rec[layout][1]),'foreign current native prop layout')
    F={k:RPV.jd(rec,q['inputs'][k]['id']) for k in RQ.ROLES};F['layout']=RPV.jd(rec,layout)
    refs={k:PC.pin(rec[i][1]) for k,i in [('request',qi),('work',wi),('layer_scope',li)]}
    return project_plan(c.project,work,scope,q,F,refs)

def stage(m,root,project,selected,guards,output_folder,declared,*,approved_media=False):
    need(approved_media is True,'signed current private source-read scope required, code-only cannot read media ancestry')
    MA.active(MODE);MA.require(m,project,MODE,declared);need(declared==declaration(declared['id']),'wrong typed prop request set declaration')
    p=CW.attempt_folder(m,output_folder);live,c,rec=CW.selected_tree(m,root,project,selected,guards);d=derive(live,c,rec,selected,guards);CW.snapshot_same(live,c,rec,selected,guards)
    raw=W.canon(d)+b'\n';W.atomic_output(p,{declared['path']:raw});f=p/declared['path']
    try:CW.snapshot_same(live,c,rec,selected,guards);need(f.read_bytes()==raw,'prop request set changed')
    except Exception:
        if f.is_file() and not f.is_symlink() and f.read_bytes()==raw:f.unlink()
        raise
    return dict(format=RULES,mode=MODE,output={**declared,'sha256':W.sha(raw)},production_release=False)
def gate(c):
    a=c.m.d['artifacts'][c.id]
    def f(v,msg,rule='PRRS-01'):
        return dict(rule=rule,verdict=v,entity=c.id,shot='all',unit='prop-raster-use',units=[c.id] if v=='PASS' else [],missing=[c.id] if v!='PASS' else [],observed=msg,expected='exact current native prop source/raster/region observation request declarations, not rendered pixels or approval',evidence=dict(kind='declared' if v=='NEEDS REVIEW' else 'measured',checker=WORKER,checker_version=RULES,artifact=c.id,version=a['version'],fingerprint=a['fp'],sha256=a['sha256']))
    try:
        MA.active(MODE);HA.require_read_scope(c.m,c.project,c.id,WORKER,MODE)
        m,ctx,rec=CW.selected_tree(c.m,c.root,c.project,PC.selected(a),PC.guarded(a));d=derive(m,ctx,rec,PC.selected(a),PC.guarded(a))
        need(Path(c.file).resolve()==m.file(c.id).resolve() and W.sha(Path(c.file).read_bytes())==a['sha256'] and same(d,CEL.read(c.file)),'edited/stale current prop raster requests')
        CW.snapshot_same(m,ctx,rec,PC.selected(a),PC.guarded(a))
        out=[f('PASS','exact current native prop raster/independent region job declarations only')]
        if any(x['ordinary_holds'] if d['profile']=='bloodshot' else any(u['holds'] for u in x['props']) for x in d['frames']):out.append(f('NEEDS REVIEW','unresolved actual prop layer/held contact/region-depth source scope','PRRS-02'))
        return out
    except (PC.Hold,MA.Refused,HA.Hold) as e:return [f('NEEDS REVIEW',str(e)[:250])]
    except (Exception,SystemExit) as e:return [f('FAIL',str(e)[:250])]
REGISTRY=[dict(id=r,family='prop-render',department='render',purpose=p,applies_to=['prop','frame','layer'],checker=WORKER+':gate',inputs=[PW.KIND,PLS.KIND,'renderrequest'],unit='prop-raster-use',tolerance='exact native scope; unknown region/held grip/ordering holds',tolerance_source='current approved PRW/PLS and independent native source geometry',severity='blocking',controls=['f_prop_raster_requests:test_two_numerical_worlds'],faults=['f_prop_raster_requests:test_forged_stale_or_omitted_work','f_prop_raster_requests:test_unknown_or_cycle_held','f_prop_raster_requests:test_exact_optical_declaration_and_readback']) for r,p in [('PRRS-01','derive exact future prop raster/region observation requests'),('PRRS-02','unresolved held prop/contact/order cannot dispatch')]]
