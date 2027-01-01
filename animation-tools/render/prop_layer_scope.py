"""Closed per-frame prop-layer work, no pixels/approval or guessed depth.

Current approved PRW + actual selected request and native inputs derive
whole-prop logical work and optical per-face obligations. Independent source
alpha, actual metric depth and rendered contact/occlusion remain mandatory.
"""
import collections
from pathlib import Path
import numpy as np
from finish import production_cels as PC,production_cel_worker as CW,cel_on_record as CEL
from render import prop_render_work as PW,raster_provenance as RPV,request as RQ
from world import prop_continuity as CONT
from studio import media_authority as MA
from assets import historical_character_archive as HA
from motion import worker as W
KIND=MODE='prop-layer-scope'
RULES='prop-layer-scope-1'
WORKER='render/prop_layer_scope.py'
need=PC.need;wait=PC.wait;same=PC.same

def unique(rows,k):
    q={v[k]:v for v in rows};need(len(q)==len(rows),'duplicate source prop/layer identity');return q

def source_pin(p):
    need(type(p) is dict and set(p)=={'id','kind','version','fp','sha256'} and PC.hx(p['sha256']) and PC.hx(p['fp']),'invalid exact prop work pin')
    return p

def grip_scope(r,M,X,frame,objects,grips):
    p=r['clock']['prop'];i=frame['i'];st=r['owner_state'];actual=grips[p][i]
    if st['mode']=='rest':
        need(st['owner'] is None and st['attachment'] is None and not actual,'rest/source ownership contradicts native grip')
        return dict(mode='rest',contact=None,held_drawn_i=None,hold=None,required=['visible-finite-support-and-prop-contact'])
    a=st['owner'];att=st['attachment'];need(st['mode']=='attached' and att['actor']==a and att['joint'] in ('Lwrist','Rwrist','Lhand','Rhand') and a in frame['show'],'foreign source prop attachment actor or side')
    side=att['joint'][0];need(len(actual)==1 and actual[0][:2]==(a,side),'source prop grip absent, competing or wrong actor/hand')
    cid=actual[0][2];d=[d for d in X['drawings'][a] if d['id']==frame['show'][a] and d['shot']==frame['shot'] and d['i']<=i<d['until']]
    need(len(d)==1,'actor held drawing missing/MOVED contact source');drawn=d[0]['i']
    # Native prop transform follows actual native wrist, not held picture.
    # Don't shift the prop to repair stale actor art. If that relation would
    # change in the displayed hold, require a new independently proved part.
    row=M['samples'][i]['actors'][a];old=M['samples'][drawn]['actors'][a]
    wrist=side+'wrist';R,p0=CONT.transform(objects[p],i);F=CONT.wrist_frame(row,wrist);G=CONT.wrist_frame(old,wrist)
    rel=(F.T@(p0-CONT.xyz(row['joints'][wrist])),F.T@R)
    shown=(G.T@(p0-CONT.xyz(old['joints'][wrist])),G.T@R)
    stale=not CONT.rigid_attachment_unchanged(rel,shown) or (a,side,cid) not in grips[p][drawn]
    return dict(mode='attached',actor=a,hand=side+'hand',wrist=wrist,contact=cid,held_drawn_i=drawn,hold='held drawing conflicts with exact native hand-to-prop transform' if stale else None,required=['actual-hand-prop-visible-contact','independent-occluded-fingers-and-prop-amodal-boundary'])

def plan(work,q,F,work_pin,request_pin):
    need(work['format']==PW.RULES and work['authority']=='SOURCE_BOUND_NUMERIC_PROP_WORK_NO_RASTER' and work['production_release'] is False,'foreign prop work authority')
    need(source_pin(work_pin)['kind']==PW.KIND and source_pin(request_pin)['kind']=='renderrequest','foreign typed prop work/request')
    need(work['inputs']['request']==request_pin,'foreign exact current prop render request')
    for a,b in [('motion','movement'),('camera','camera'),('picture','layerplan'),('xsheet','xsheet')]:
        v=q['inputs'][b];need(work['inputs'][a]==dict(id=v['id'],kind=v['kind'],version=v['version'],fp=v['fingerprint'],sha256=v['sha256']),'foreign exact prop native role '+a)
    M,X,P,L=F['movement'],F['xsheet'],F['layerplan'],F['layout'];clock=PW.MotionClock.from_motion(M)
    objects=unique(M['objects'],'id');surfaces=unique(M['surfaces'],'id')
    rowindex={};groups=collections.defaultdict(list)
    for r in work['rows']:
        k=r['clock'];key=(k['rate'],k['frame'],k['shot'],k['i'],k['prop'])
        need(key not in rowindex and r['job']==PC.digest({k:v for k,v in r.items() if k!='job'}),'edited/duplicate native prop work row')
        rowindex[key]=r;groups[key[:4]].append(r)
    source_props={r['id']:r for r in L['objects'] if r['role']=='prop'};locations={r['id']:r['location'] for r in L['shots']}
    ids=set(source_props);need(ids<=set(objects) and {k[-1] for k in rowindex}<=ids,'native prop work names unknown object')
    grips=CONT.contact_roster(M,objects,surfaces,ids,clock)
    approved_arts={p['id']:p for p in work['inputs']['art']};used=set();frames=[]
    need(set(q['rates'])==set(X['rates'])==set(P['expected']),'missing exact native rate coverage')
    for rate,Q in sorted(q['rates'].items(),key=lambda v:int(v[0])):
        need(len(Q['frames'])==len(X['rates'][rate]['frames'])==len(P['expected'][rate]),'incomplete native prop layer frame coverage')
        for e,x,pic in zip(Q['frames'],X['rates'][rate]['frames'],P['expected'][rate]):
            need(all(v['i']==e['i'] and v['shot']==e['shot'] and v['n']==e['n'] for v in (x,pic)),'native prop layer frame/shot mismatch')
            pref=(rate,e['n'],e['shot'],e['i']);rows=groups[pref]
            need({v['clock']['prop'] for v in rows}=={pid for pid,v in source_props.items() if v['location']==locations[e['shot']]},'missing or foreign current prop layer roster')
            units=[];holds=[];layers={l['id'] for l in P['layers']}
            for r in sorted(rows,key=lambda v:v['clock']['prop']):
                pid=r['clock']['prop'];i=e['i'];used.add((*pref,pid));logical='prop.'+pid
                need(logical not in layers and logical not in {u['logical_id'] for u in units},'prop logical role collides with native layer')
                o=objects[pid];transform=o['transforms'][0 if o['static'] else i]
                need(same(r['transform']['transform'],transform) and r['owner_state']['id']==pid,'source prop transform or owner state swapped')
                faces={s for s,v in surfaces.items() if v['object']==pid};need(set(r['surface_ids'])==faces and len(r['surface_ids'])==len(faces),'foreign prop face roster')
                expected={part['id']:part for part in pic['parts']};order=unique(r['order'],'id')
                need({k for k,v in order.items() if v['kind']=='actor-part'}==set(expected),'missing or foreign actor occluder roster')
                for k,v in order.items():
                    if v['kind']=='actor-part':need(v['drawn_i']==expected[k]['drawn_i'],'foreign actor held-pose occluder')
                art=r['source'];reasons=list(r['holds'])
                if art is not None:
                    ref=source_pin(art['asset'])
                    need(ref['kind']==PW.EAR.PROP_KIND and approved_arts.get(ref['id'])==ref and set(art['observed_surface_ids'])<=faces and art['observed_surface_ids'],'foreign or swapped exact prop artwork source')
                else:reasons.append('exact approved prop source alpha unavailable')
                # Current own source art row cannot identify hidden world
                # faces as already measured. Independent layer scope owes
                # full roster (visible or authoritatively not visible).
                contact=grip_scope(r,M,X,x,objects,grips)
                if contact['hold']:reasons.append(contact['hold'])
                relations={k:v['relation'] for k,v in order.items()}
                ahead=sorted(k for k,v in relations.items() if v=='PROP_IN_FRONT');behind=sorted(k for k,v in relations.items() if v=='PROP_BEHIND')
                unknown=[k for k,v in relations.items() if v.startswith('UNKNOWN')]
                if unknown:reasons.append('unresolved region-depth ordering '+','.join(sorted(unknown)))
                obligations=dict(source_alpha='independent exact same-view prop asset and transparent remainder',visible_and_amodal='independent observer over actual final assembled prop',range_depth='independent metric per-region actor/prop/set depth and occlusion order',faces=sorted(faces),contact=contact['required'],each_native_use=True)
                u=dict(logical_id=logical,object=pid,work_job=r['job'],source=art,clock=r['clock'],native_transform=transform,owner_state=r['owner_state'],contact=contact,faces=sorted(faces),
                       ordinary=dict(must_be_after=ahead,must_be_before=behind,unknown=sorted(unknown),source_operation='COPY_APPROVED_FULL_CANVAS_PROP_RGBA_NO_WARP',actual_raster_role_available=False),
                       optical=dict(face_ids=sorted(faces),source_operation='EXACT_SAME_VIEW_PER_FACE_SOURCE_REGION_ONLY',observed_source_faces=art['observed_surface_ids'] if art else [],actual_independent_depth_required=True),
                       holds=sorted(set(reasons)),obligations=obligations)
                u['scope_sha256']=PC.digest(u);units.append(u)
                holds.extend(u['holds'])
            frames.append(dict(rate=rate,n=e['n'],i=e['i'],shot=e['shot'],units=units,holds=sorted(set(holds))))
    need(used==set(rowindex),'foreign/missing native prop work frame coverage')
    return dict(format=RULES,work=work_pin,request=request_pin,frames=frames,authority='PROP_LAYER_WORK_SCOPE_ONLY_NO_PIXEL_OR_RELEASE_APPROVAL',production_release=False)

def frame(doc,rate,n,shot,i):
    need(doc['format']==RULES and doc['production_release'] is False,'wrong prop layer scope authority')
    rows=[v for v in doc['frames'] if (v['rate'],v['n'],v['shot'],v['i'])==(str(rate),n,shot,i)]
    need(len(rows)==1,'missing/duplicate exact prop layer scope frame')
    for u in rows[0]['units']:need(u['scope_sha256']==PC.digest({k:v for k,v in u.items() if k!='scope_sha256'}),'edited prop scope row')
    return rows[0]

def optical(frame_scope,package_rows,expected_faces,lineage):
    """Pure source binding, actual masks/depth/alpha checked independently
    by EV and NOC. Never relabel a different prop, view or actor layer."""
    unit=frame_scope['units'];by={sid:u for u in unit for sid in u['faces']};need(len(by)==sum(len(u['faces']) for u in unit),'prop face identity alias')
    need(set(expected_faces)<=set(by),'unexpected optical prop face')
    srcs={r['asset']['id']:r for r in package_rows};need(len(srcs)==len(package_rows),'duplicate package source asset')
    for sid in expected_faces:
        u=by[sid];wait(u['source'] is not None,'missing independently approved optical prop art')
        ref=u['source']['asset'];row=srcs.get(ref['id']);need(row is not None and row['asset']==ref and (row['rate'],row['shot'],row['i'])==(frame_scope['rate'],frame_scope['shot'],frame_scope['i']),'wrong optical same-view prop source asset/rate/shot/tick')
        wait(sid in u['optical']['observed_source_faces'] and sid in row['surface_ids'],'actual source prop face alpha missing')
        need(lineage.get(sid)==ref,'optical face was sourced from a different prop/camera/use')
    need(set(lineage)==set(expected_faces),'new or omitted optical face source lineage')
    # Overlap and actual contact remain independent obligations. Do not
    # reinterpret conservative AABB as a measured region.
    return frame_scope['holds']

def ordinary_recipe(frame_scope,base_order,logical_id):
    """Future exact copy + insertion recipe only. Current ordinary ledger has
    no actual prop role; caller cannot execute/admit this work as raster."""
    rows=[v for v in frame_scope['units'] if v['logical_id']==logical_id]
    need(len(rows)==1 and len(base_order)==len(set(base_order)),'missing or duplicate current prop layer job')
    u=rows[0];wait(not u['holds'] and u['source'] is not None,'ambiguous prop overlap/contact/source alpha; cannot make ordinary raster recipe')
    a,b=set(u['ordinary']['must_be_after']),set(u['ordinary']['must_be_before'])
    need(not a&b,'contradictory whole-layer order')
    wait((a|b)<=set(base_order),'ordinary layer lacks required prop/set/actor region role')
    lo=max([base_order.index(k)+1 for k in a]+[0]);hi=min([base_order.index(k) for k in b]+[len(base_order)])
    wait(lo<=hi,'ordinary layer depth ordering is cyclic/rank-crossing')
    return dict(format=RULES,clock=u['clock'],logical=logical_id,source=u['source']['asset'],scope_sha256=u['scope_sha256'],
        operation='COPY_APPROVED_FULL_CANVAS_PROP_RGBA_NO_WARP',allowed_insertion=[lo,hi],insertion_index=lo,independent_observation=u['obligations'],
        actual_raster_role_available=False,production_release=False,authority='NUMERIC_ORDINARY_PROP_RASTER_JOB_ONLY')

def declaration(id):
    need(PC.AD.ident(id),'invalid prop-layer scope ID');return dict(id=id,kind=KIND,path=id+'/prop-layer-scope.json')
def derive(m,c,rec,selected,guards):
    MA.active(MODE);ids=[i for i in selected if rec[i][1]['kind']!='code'];by={rec[i][1]['kind']:i for i in ids}
    need(len(ids)==2 and set(by)=={PW.KIND,'renderrequest'},'exact selected current prop work and native request required')
    wi,qi=by[PW.KIND],by['renderrequest'];PC.approved(c,m,[*selected,*guards])
    q=RPV.jd(rec,qi);from policy import POLICY
    need(not RQ.verify(m,POLICY,q) and not RQ.permitted(m,POLICY,qi),'current native request not approved')
    need(qi in PC.selected(rec[wi][1]),'prop work has foreign request parent')
    d=RPV.jd(rec,wi);F={k:RPV.jd(rec,q['inputs'][k]['id']) for k in RQ.ROLES}
    li=d['inputs']['layout']['id'];need(li in PC.selected(rec[wi][1]) and d['inputs']['layout']==PC.pin(rec[li][1]),'foreign exact selected world layout')
    F['layout']=RPV.jd(rec,li)
    return plan(d,q,F,PC.pin(rec[wi][1]),PC.pin(rec[qi][1]))
def stage(m,root,project,selected,guards,output,declared,*,approved_media=False):
    need(approved_media is True,'signed private prop source read required before metadata work');MA.active(MODE);MA.require(m,project,MODE,declared)
    need(declared==declaration(declared['id']),'wrong prop layer scope declaration')
    p=CW.attempt_folder(m,output);live,c,rec=CW.selected_tree(m,root,project,selected,guards);d=derive(live,c,rec,selected,guards);CW.snapshot_same(live,c,rec,selected,guards)
    raw=W.canon(d)+b'\n';W.atomic_output(p,{declared['path']:raw});f=p/declared['path']
    try:CW.snapshot_same(live,c,rec,selected,guards);need(f.read_bytes()==raw,'prop layer scope output changed')
    except Exception:
        if f.is_file() and not f.is_symlink() and f.read_bytes()==raw:f.unlink()
        raise
    return dict(format=RULES,mode=MODE,output={**declared,'sha256':W.sha(raw)},production_release=False)
def gate(c):
    a=c.m.d['artifacts'][c.id]
    def f(v,msg,rule='PLS-01'):return [dict(rule=rule,verdict=v,entity=c.id,shot='all',unit='prop-layer-use',units=[c.id] if v=='PASS' else [],missing=[c.id] if v!='PASS' else [],observed=msg,expected='exact selected current native prop work and per-use source/held contact/face proof scope, never actual raster approval',evidence=dict(kind='declared' if v=='NEEDS REVIEW' else 'measured',checker=WORKER,checker_version=RULES,artifact=c.id,version=a['version'],fingerprint=a['fp'],sha256=a['sha256']))]
    try:
        MA.active(MODE);HA.require_read_scope(c.m,c.project,c.id,WORKER,MODE)
        m,ctx,rec=CW.selected_tree(c.m,c.root,c.project,PC.selected(a),PC.guarded(a));d=derive(m,ctx,rec,PC.selected(a),PC.guarded(a))
        need(Path(c.file).resolve()==m.file(c.id).resolve() and W.sha(Path(c.file).read_bytes())==a['sha256'] and same(d,CEL.read(c.file)),'edited current prop layer scope')
        CW.snapshot_same(m,ctx,rec,PC.selected(a),PC.guarded(a));out=f('PASS','exact production prop layer work/independent-observation obligations; no visual, raster or contact approval')
        if any(r['holds'] for r in d['frames']):out+=f('NEEDS REVIEW','actual source/overlapping region/held grip order unresolved; no raster admission','PLS-02')
        return out
    except (PC.Hold,MA.Refused,HA.Hold) as e:return f('NEEDS REVIEW',str(e)[:250])
    except (Exception,SystemExit) as e:return f('FAIL',str(e)[:250])

REGISTRY=[dict(id='PLS-01',family='prop-render',department='render',purpose='bind exact native prop layer work and independent region/contact obligations',applies_to=['prop','frame','layer'],checker=WORKER+':gate',inputs=[PW.KIND,'renderrequest'],unit='prop-layer-use',tolerance='exact source and native hold scope; unresolved contact/visibility cannot be promoted',tolerance_source='current source-approved prop work and actual native grip/held exposure',severity='blocking',controls=['f_prop_layer_scope:test_two_native_props'],faults=['f_prop_layer_scope:test_swap_or_stale_prop_sources','f_prop_layer_scope:test_held_grip_and_independent_region_scope'])]

REGISTRY.append(dict(REGISTRY[0],id='PLS-02',purpose='hold actual stale held grip and unresolved source/overlap order',controls=[],no_control_reason='actual held prop visual proof remains unacquired',faults=['f_prop_layer_scope:test_held_grip_and_independent_region_scope']))
