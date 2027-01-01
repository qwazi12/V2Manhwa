"""Independent exact actor/prop contact-force obligations, source-native.
Passive finite resting props owe no actor load-transfer witness. Actual
touch/brace/grip/transfer is not discharged by a pose/pixel or mass alone.
Only the existing independently calibrated upright solver is admitted;
other force families remain HOLD, never guessed from visual pressure.
"""
from pathlib import Path
from fractions import Fraction
import numpy as np
from finish import production_cels as PC,production_cel_worker as CW
from world import prop_continuity as CONT,prop_production as PPP,prop_calibration as CAL,actor_state as ACT
from plan import schema as PS
from motion import worker as W
from studio import media_authority as MA,signer as SG
from assets import historical_character_archive as HA
from manifest import Manifest
KIND=MODE='native-prop-contact-force-proof';RULES=KIND+'-1';WORKER='world/native_prop_contact_force.py'
need=PC.need;wait=PC.wait;same=PC.same
# Exact target-as-object source actions distinct from a directional look.
NONCONTACT={'walk','run','step','enter','leave','crawl','jump','stumble','lunge','reach','dodge','point','wait','look','notice','flinch','crouch','kneel','refuse','listen'}
CONTACT={'touch','grip','hold','pull','push','lift','carry','give','take','hit','open','close','work_on','climb','brace','lean','sit','lie','drink','eat','offer'}
TRANSITION={'put_down','drop','throw','release','forced_release'}
OTHER_PHYSICAL={'break','roll','effect','runoff'}
PRIMARY_PATCHES={'palm','thumb_pad','index_pad','middle_pad','ring_pad','little_pad'}

def used_ticks(r,clock):
    a,b=ACT.span(clock,r['i']['hold'],'native prop contact')
    return a,b

def span_mask(n,a,b):
    x=np.zeros(n,bool);x[a:b+1]=True;return x

def spans(x):
    ids=np.flatnonzero(x)
    if not len(ids):return []
    cuts=np.where(np.diff(ids)>1)[0];return [[int(a[0]),int(a[-1])] for a in np.split(ids,cuts+1)]

def assign_groups(pid,rows,material,surf):
    """Exact native grip/material load members and separately typed
    nonbearing transition/edge contacts (no duplicated force credit)."""
    groups=[];unsupported=[]
    def no_claim(z):
        return z['load'] is None or type(z['load']) is dict and z['load'].get('claim') is None
    def same_hand(z,g):
        return z['actor']==g['actor'] and z['side']==g['side'] and isinstance(z['patch'],str) and z['patch'][1:] in PRIMARY_PATCHES
    for z in rows:
        if z['mode']!='grip':continue
        x=material.get(z['id']);tr=(x or {}).get('transport');rel=(x or {}).get('support',{}).get('source_relation',{})
        if not tr or rel.get('format')!='supported-lift-source-1' or tr.get('format')!=CAL.PT.FORMAT or 'angular' in tr:unsupported.append(z['id']);continue
        need(x['actor']==z['actor'] and x['object']==pid and x['side']==z['side'],'wrong exact supported prop grip identity')
        groups.append(dict(grip=z['id'],actor=z['actor'],prop=pid,side=z['side'],span=z['span'],source_relation=rel,contact_ids=[z['id']],nonbearing_contact_ids=[]))
    for z in rows:
        if z['mode']=='grip' or z['contact_kind'] is not None:continue
        hits=[g for g in groups if z['mode']=='touch' and same_hand(z,g) and no_claim(z) and g['span'][0]<=z['span'][0] and z['span'][1]<=g['span'][1]]
        if len(hits)==1:hits[0]['contact_ids'].append(z['id'])
        else:unsupported.append(z['id'])
    for z in rows:
        kind=z['contact_kind']
        if kind is None:continue
        hits=[]
        if z['mode']=='touch' and no_claim(z):
            for g in groups:
                if not same_hand(z,g):continue
                if kind=='grasp_transition':
                    x=material[g['grip']];life=x.get('close_i') if z['phase']=='close' else x.get('open_i') if z['phase']=='open' else None
                    if z['contact_parent']==g['grip'] and isinstance(life,list) and len(life)==2 and life[0]<=z['span'][0]<=z['span'][1]<=life[1] and (z['span'][1]<g['span'][0] or z['span'][0]>g['span'][1]):hits.append(g)
                elif kind=='edge_brush':
                    lo,hi=z['span'];coverage=np.zeros(hi-lo+1,bool);V={tuple(np.round(v,6)) for v in surf[z['surface']]['local']}
                    for q in rows:
                        if q['id'] not in g['contact_ids'] or q['patch']!=z['patch'] or q['surface']==z['surface']:continue
                        U={tuple(np.round(v,6)) for v in surf[q['surface']]['local']};a,b=max(lo,q['span'][0]),min(hi,q['span'][1])
                        if len(V&U)>=2 and a<=b:coverage[a-lo:b-lo+1]=True
                    if coverage.all():hits.append(g)
        if len(hits)==1:hits[0]['nonbearing_contact_ids'].append(z['id'])
        else:unsupported.append(z['id'])
    return groups,unsupported

def classify(P,S,M,T):
    """Data only actual native contact universe and finite rest geometry.
    Omitting a native contact cannot erase source-authored contact/load need."""
    C=ACT.MotionClock.from_motion(M);C.require_ticks(M['samples']);n=C.samples_n
    need(P['plan_sha256']==PS.sha({k:v for k,v in P.items() if k!='plan_sha256'}) and S['source']['plan_sha256']==P['plan_sha256'] and M['parents']['stage']==ACT.digest(S),'foreign exact source/stage/native seal')
    need((CONT.ST.clock(S).hz,CONT.ST.clock(S).samples_n)==(C.hz,n) and not CONT.ST.problems(S),'invalid exact native stage clock')
    need(T['samples_n']==n and T['hz']==M['hz'] and T['inputs']['motion_sha256']==W.sha(W.canon(M)),'foreign source actor state track/native clock')
    per=C.hz/Fraction(*P['timing']['hz']);need(per.denominator==1 and P['timing']['frames']*int(per)==C.terminal_i,'foreign source/native time grid');step=int(per)
    props=ACT.ids(S['things'],'native props');actors=ACT.ids(S['people'],'native actors');objects=ACT.ids(M['objects'],'native objects');surf=ACT.ids(M['surfaces'],'native surfaces');state=ACT.ids(T['props'],'native prop track')
    need(set(props)==set(state)<=set(objects) and set(actors)=={x['id'] for x in P['characters']},'foreign object/actor source identity')
    objects0,fixed0=PPP.static_geometry(M,S);fixed={k:(v[0],v[1]) for k,v in fixed0.items()};need(objects0.keys()==objects.keys(),'foreign static world source')
    grips=CONT.contact_roster(M,objects,surf,props,C);cs=ACT.ids(M.get('contacts'),'native contacts')
    actual={k:[] for k in props};holds=[]
    for id,c in cs.items():
        for a,b in ((c['a'],c['b']),(c['b'],c['a'])):
            pid=b.get('object')
            if pid not in props:continue
            need(b['surface'] in surf and surf[b['surface']]['object']==pid,'native contact names foreign prop surface')
            if 'actor' not in a:
                holds.append(dict(prop=pid,contact=id,reason='unsupported object-object collision/contact force'));continue
            who=a['actor'];need(who in actors,'foreign actor prop contact')
            lo,hi=used_ticks(c,C);need(all(who in M['samples'][k]['actors'] for k in range(lo,hi+1)),'absent actor claims native prop contact')
            mode=c['mode'];need(mode in ('grip','touch','plant','rest','slide'),'unknown actor/prop contact mode')
            part=a.get('part');patch=a.get('patch');side=part[0] if isinstance(part,str) and part.startswith(('L','R')) else None
            actual[pid].append(dict(id=id,actor=who,side=side,part=part,patch=patch,mode=mode,surface=b['surface'],span=[lo,hi],load=c.get('load'),contact_kind=c.get('contact_kind'),contact_parent=c.get('contact_parent'),phase=c.get('phase')))
    # Exact planned contact ownership + source half-open clock. Canonical
    # native hand geometry may consolidate repeated source action contacts,
    # but must cover every required tick with the same owner/mode/side.
    source={k:[] for k in props};source_actions={k:[] for k in props};actions=ACT.ids(P['actions'],'source actions')
    for row in P['contacts']:
        for a,b in ((row['a'],row['b']),(row['b'],row['a'])):
            pid=b.get('object')
            if pid not in props or 'actor' not in a:continue
            who=a['actor'];part=a.get('part');need(who in actors and row['action'] in actions,'foreign source contact actor/action')
            h=row['f']['hold'];need(type(h) is list and len(h)==2 and all(type(x) is int for x in h) and 0<=h[0]<=h[1]<=P['timing']['frames'],'invalid source contact clock')
            lo=h[0]*step;hi=h[1]*step-(1 if h[1]>h[0] else 0)
            # If the planned hold has no release and reaches terminal, retain
            # its exact final native endpoint as well.
            if h[1]==P['timing']['frames'] and row['f'].get('release') is None:hi=C.terminal_i
            need(lo<=hi<=C.terminal_i,'invalid native source contact interval')
            mode=row['mode'];m=np.zeros(n,bool)
            for z in actual[pid]:
                if z['actor']==who and z['mode']==mode and (part==z['part'] or part in ('hands','hand') and z['side'] in ('L','R')):m|=span_mask(n,*z['span'])
            wanted=span_mask(n,lo,hi);missing=spans(wanted&~m)
            source[pid].append(dict(id=row['id'],action=row['action'],actor=who,part=part,mode=mode,span=[lo,hi],missing=missing))
            if missing:holds.append(dict(prop=pid,action=row['action'],contact=row['id'],spans=missing,reason='source-authored native prop contact missing/wrong actor or side'))
    for id,a in actions.items():
        pid=a.get('target');who=a.get('actor')
        if pid not in props:continue
        verb=a['verb'];f=P['timing']['actions'][id];effect=f['effect']*step;lo,hi=f['f'][0]*step,min(C.terminal_i,f['f'][1]*step)
        if verb in NONCONTACT or verb=='turn' and a.get('hand') is None and any(z in ('toward '+pid,'towards '+pid) for z in a.get('manner',[])):kind='directional-noncontact'
        elif verb in CONTACT or verb in TRANSITION or verb in OTHER_PHYSICAL or verb=='turn':kind='contact-or-physical-transition'
        else:kind='unresolved'
        source_actions[pid].append(dict(id=id,verb=verb,actor=who,effect=effect,span=[lo,hi],classification=kind))
        if kind!='directional-noncontact':
            if verb in OTHER_PHYSICAL or kind=='unresolved':
                holds.append(dict(prop=pid,action=id,reason='unqualified contact/physical source action '+verb))
            # The source effect must have an actual actor/object contact at
            # that exact tick; release may terminate one native tick earlier.
            elif not any(z['actor']==who and z['span'][0]<=(effect-1 if verb in TRANSITION else effect)<=z['span'][1] for z in actual[pid]):
                holds.append(dict(prop=pid,action=id,span=[lo,hi],reason='source physical target lacks exact native actor/prop contact at effect'))
    view=PS.View(P);current=P['opening'];at=0;sem=[]
    for k in range(n):
        while at<len(view.order) and P['timing']['actions'][view.order[at]]['effect']*step<=k:
            current=view.after[view.order[at]];at+=1
        sem.append(current)
    result={}
    for pid,t in props.items():
        faces=[z for z in M['surfaces'] if z['object']==pid];V,_=CONT.hull_shape(t,faces);o=objects[pid]
        need(len(o['transforms'])==(1 if o['static'] else n),'wrong actual native transform roster')
        track=state[pid]['samples'];need(len(track)==n and [z['i'] for z in track]==list(range(n)),'missing native prop state ticks')
        attached=np.zeros(n,bool);rest=np.zeros(n,bool);unsupported=np.zeros(n,bool);contact=np.zeros(n,bool);support_rows=[];old=None
        for z in actual[pid]:contact|=span_mask(n,*z['span'])
        for k in range(n):
            s=track[k]['state'];wan=sem[k]['things'][pid];owner=wan.get('held_by');owner=owner[0] if isinstance(owner,(list,tuple)) else owner
            want='attached' if owner else 'rest' if wan.get('motion')=='still' else 'free'
            need(s['mode']==want and s.get('owner')==owner,'source owner/mode differs from native prop track')
            R,p=CONT.transform(o,k);vertices=V@R.T+p
            supports,penetrates=CONT.support(vertices,fixed);need(not penetrates,'native prop penetrates finite support')
            if want=='rest':
                rest[k]=True
                if len(supports)!=1:unsupported[k]=True
                if old is not None and rest[k-1]:need(np.linalg.norm(old[0]-p)<=CONT.EPS and np.max(abs(old[1]-R))<=CONT.EPS,'resting native prop drifts')
                need(not grips[pid][k],'source-resting prop has active native grip')
            elif want=='attached':
                attached[k]=True
                if len(grips[pid][k])!=1 or grips[pid][k][0][0]!=owner:unsupported[k]=True
            else:unsupported[k]=True
            old=(p,R);support_rows.append(dict(i=k,ids=supports))
        if unsupported.any():holds.append(dict(prop=pid,spans=spans(unsupported),reason='unresolved finite support/shared grip/free-motion force'))
        if (attached&~contact).any():holds.append(dict(prop=pid,spans=spans(attached&~contact),reason='source held prop lacks actual contact'))
        required=bool(contact.any() or attached.any() or any(x['classification']!='directional-noncontact' for x in source_actions[pid]) or source[pid])
        mode='ACTOR_PROP_CONTACT_FORCE_REQUIRED' if required else 'PASSIVE_REST_NO_ACTOR_CONTACT_FORCE_OWED'
        if not required and (not rest.all() or unsupported.any() or not same(o['transforms'][0],o['transforms'][-1])):
            mode='PASSIVE_PROP_GEOMETRY_UNRESOLVED';holds.append(dict(prop=pid,reason='no-contact prop lacks stable finite rest; no physical exemption'))
        groups,unsupported_contacts=assign_groups(pid,actual[pid],M.get('supported_grips',{}),surf)
        if unsupported_contacts:holds.append(dict(prop=pid,contacts=sorted(set(unsupported_contacts)),reason='braced/touched/rotational/shared or unsupported prop contact force needs its own independently measured coupling'))
        if required and not groups:holds.append(dict(prop=pid,reason='no calibrated source-supported body/prop load-transfer route'))
        result[pid]=dict(mode=mode,contact_spans=spans(contact),attached_spans=spans(attached),rest_spans=spans(rest),supports_sha256=PC.digest(support_rows),support_ids=sorted({x for r in support_rows for x in r['ids']}),native_contacts=actual[pid],source_contacts=source[pid],source_actions=source_actions[pid],groups=groups,unmeasured_actor_force=required)
    return dict(format=RULES,clock=dict(hz=M['hz'],samples_n=n,terminal_i=C.terminal_i),props=result,holds=holds,authority='EXACT_SOURCE_NATIVE_CONTACT_FORCE_OBLIGATIONS_ONLY',production_release=False)

def qualified_scope(scope,report,authority_sha,group):
    """Pure proof-shape/coverage comparison, not production authentication.
    Actual caller independently obtains report through CAL.live_review+numeric.
    """
    n=scope['clock']['samples_n'];row=scope['props'][group['prop']]
    need(group in row['groups'] and row['mode']=='ACTOR_PROP_CONTACT_FORCE_REQUIRED','foreign native prop load group')
    wait(PC.hx(authority_sha) and report['source_kind']=='INDEPENDENT_MEASURED','missing actual independent source-calibrated contact/load data')
    need(report['format']==CAL.REPORT and report['scope']==[0,n-1] and report['samples_n']==n,'wrong force report clock or partial sample scope')
    wait(report['full_numeric_coverage'] is True and report['checked']==n and not report['failures'],'actual independently calibrated native wrench not feasible at every tick')
    need(PC.hx(report['work_order_sha256']) and PC.hx(report['calibration_sha256']),'missing exact calibrated source identities')
    # Numerical finite bounds only, no claim of actual observed pressure.
    for a in (report['pressure_peak_Pa'],report['ground_peak_N']):
        need(type(a) is dict and a and all(type(x) in (int,float) and np.isfinite(x) and x>=0 for x in a.values()),'invalid independently calibrated numerical force output')
    return dict(actor=group['actor'],prop=group['prop'],side=group['side'],grip=group['grip'],native_span=group['span'],covered_contact_ids=sorted(group['contact_ids']),nonbearing_geometry_only_contact_ids=sorted(group.get('nonbearing_contact_ids',[])),native_samples=[0,n-1],review_sha256=authority_sha,report_sha256=PC.digest(report),work_order_sha256=report['work_order_sha256'],calibration_sha256=report['calibration_sha256'],pressure_bound_Pa=report['pressure_peak_Pa'],ground_peak_bound_N=report['ground_peak_N'],authority='CURRENT_INDEPENDENT_SOURCE_CALIBRATED_NUMERICAL_WRENCH_FEASIBILITY_NOT_OBSERVED_TISSUE_PRESSURE')

def current_force(m,c,rec,motion_id,scope,P,S):
    """Exact independently signed, current actual native source force replay."""
    from gateset import Ctx,witness_rows
    import bodies
    from policy import POLICY
    a=rec[motion_id][1];groups=[g for r in scope['props'].values() for g in r['groups']]
    wait(len(groups)==1 and not scope['holds'],'unsupported or ambiguous contact load groups')
    g=groups[0];need(sorted(g['contact_ids']+g['nonbearing_contact_ids'])==sorted(z['id'] for z in scope['props'][g['prop']]['native_contacts']),'uncovered actual force-bearing or explicitly nonbearing prop contact')
    wait(all(not r['unmeasured_actor_force'] or pid==g['prop'] for pid,r in scope['props'].items()),'additional unqualified actor/prop contact')
    wait(m.trust.resolve()==SG.PINNED.resolve() and m.source_ok(),'actual enrolled independent force-source trust required')
    ctx=Ctx(c.root,c.project,rec[motion_id][0],m=m,id=motion_id);auth=CAL.live_review(ctx)
    wait(auth is not None,'missing exact independently measured pre-motion prop/holder calibration')
    need(same(auth['plan'],P) and same(auth['stage'],S),'foreign source force calibration plan/stage')
    work=CAL.work_order(P,S,auth['rig_sha']);need(len(work['contacts'])==1,'ambiguous actual source force work order')
    w=work['contacts'][0];need((w['actor'],w['object'],w['side'],w['grip'])==(g['actor'],g['prop'],g['side'],g['grip']) and same(w['source_relation'],g['source_relation']),'wrong actor/hand/prop/source transfer calibration')
    # Current motion's own actual support witness must be independent/signed
    # and cover exact same rigid grip and whole native angular/load lane.
    rv=POLICY['gates']['motion']['support'];rows=witness_rows(m,motion_id,a['version'],a['fp'],'support',rv)
    wait(rows and all(r['verdict'] in ('PASS','NOT APPLICABLE') for r in rows),'actual current native support witness incomplete')
    entity=g['actor']+'|'+g['prop'];h=auth['review_sha256'];matches=[r for r in rows if r['rule']=='SUP-11' and r['entity']==entity and r['verdict']=='PASS' and r['evidence'].get('kind')=='measured' and r['evidence'].get('source')=='current signed calibration '+h]
    # Independently recompute original reviewed pressure/whole-body solver
    # from exact authenticated relative rig bytes, never a copied report.
    report=bodies.checked_motion(ctx,lambda d,base:CAL.numeric(P,S,d,base,auth['calibration'],rig_sha=auth['rig_sha']))
    out=qualified_scope(scope,report,h,g)
    # The public finding shaper replaces internal lane keys, so compare
    # exact measured unit spans and freshly recomputed report digest instead.
    from render import raster_provenance as RV
    motion=RV.jd(rec,motion_id);n=scope['clock']['samples_n'];present=np.ones(n,bool)
    for r in motion.get('presence',{}).get(g['actor'],[]):
        if r['state']=='absent':present[r['i'][0]:r['i'][1]+1]=False
    lo,hi=g['span'];owed=[spans(span_mask(n,lo,hi)&present),spans(present)];digest=out['report_sha256'][:16]
    available=[r for r in matches if r['unit']=='sample' and not r['missing'] and digest in r['observed']]
    for unit in owed:
        hit=next((i for i,x in enumerate(available) if x['units']==unit),None)
        wait(hit is not None,'exact calibrated actual native pressure/angular support witness missing')
        available.pop(hit)
    again=CAL.live_review(ctx);need(again is not None and again['review_sha256']==h and again['record_scope']==auth['record_scope'],'current calibration/source lineage changed')
    return out

def declaration(id):
    need(PC.AD.ident(id),'invalid native prop force output ID')
    return dict(id=id,kind=KIND,path=id+'/'+KIND+'.json')

def derive(m,c,rec,selected,guards):
    MA.active(MODE);by={rec[i][1]['kind']:i for i in selected}
    required={'plan-2','stage','motion','actor-state-tracks',PPP.KIND}
    need(len(by)==len(selected) and set(by)==required,'exact native plan/stage/motion/state and independently approved material/geometry prop role required')
    PC.approved(c,m,[*selected,*guards]);pi,si,mi,ti,qi=(by[k] for k in ('plan-2','stage','motion','actor-state-tracks',PPP.KIND))
    for j,anc in [(si,[pi]),(mi,[pi,si]),(ti,[mi,si,pi]),(qi,[pi,si,mi,ti])]:
        need(set(anc)<=m._upstream(j),'foreign exact selected native force role ancestry')
    from render import raster_provenance as RV
    P,S,M,T,Q=(RV.jd(rec,k) for k in (pi,si,mi,ti,qi))
    need(Q['format']==PPP.FORMAT and all(Q['roles'][k]==PC.pin(rec[i][1]) for k,i in [('plan',pi),('stage',si),('motion',mi),('actor_tracks',ti)]),'foreign current material/geometry prop proof')
    d=classify(P,S,M,T);holds=list(d['holds']);force=[]
    if not holds and any(r['unmeasured_actor_force'] for r in d['props'].values()):
        try:force.append(current_force(m,c,rec,mi,d,P,S))
        except (PC.Hold,CAL.Hold) as e:holds.append(dict(reason=str(e)))
    covered=set()
    for v in force:covered.add(v['prop'])
    need(covered<={pid for pid,x in d['props'].items() if x['unmeasured_actor_force']},'force proof supplied for passive prop')
    required={pid for pid,x in d['props'].items() if x['unmeasured_actor_force']}
    if required-covered:holds.append(dict(props=sorted(required-covered),reason='exact current native actor/prop contact force not independently qualified'))
    status='NEEDS REVIEW' if holds else 'PASS'
    return dict(format=RULES,roles={k:PC.pin(rec[i][1]) for k,i in by.items()},scope=d,force=force,holds=holds,status=status,authority='ACTOR_PROP_FORCE_OBLIGATION_AND_CALIBRATED_NATIVE_FEASIBILITY_ONLY',material_capacity_claim=False,visual_verified=False,production_release=False)

def stage(m,root,project,selected,guards,output,declared,*,approved_media=False):
    need(approved_media is True,'current signed private ancestry read scope required for native prop force')
    MA.active(MODE);MA.require(m,project,MODE,declared);need(declared==declaration(declared['id']),'wrong native prop force declaration')
    p=CW.attempt_folder(m,output);live,c,rec=CW.selected_tree(m,root,project,selected,guards);d=derive(live,c,rec,selected,guards);CW.snapshot_same(live,c,rec,selected,guards)
    raw=W.canon(d)+b'\n';W.atomic_output(p,{declared['path']:raw});f=p/declared['path']
    try:CW.snapshot_same(live,c,rec,selected,guards);need(f.read_bytes()==raw,'native actor force report changed')
    except Exception:
        if f.is_file() and not f.is_symlink() and f.read_bytes()==raw:f.unlink()
        raise
    return dict(format=RULES,mode=MODE,output={**declared,'sha256':W.sha(raw)},production_release=False)

def gate(c):
    a=c.m.d['artifacts'][c.id]
    def row(rule,v,msg):
        return dict(rule=rule,verdict=v,entity=c.id,unit='native-prop-contact-force',shot='all',units=[c.id] if v=='PASS' else [],missing=[c.id] if v!='PASS' else [],observed=str(msg)[:300],expected='exact source/native contact roster and current independently calibrated full native force/pressure feasibility; no pressure from pictures',evidence=dict(kind='measured' if v=='PASS' else 'declared',checker=WORKER,checker_version=RULES,artifact=c.id,sha256=a['sha256'],version=a['version'],fingerprint=a['fp']))
    try:
        MA.active(MODE);HA.require_read_scope(c.m,c.project,c.id,WORKER,MODE);m,ctx,rec=CW.selected_tree(c.m,c.root,c.project,PC.selected(a),PC.guarded(a))
        d=derive(m,ctx,rec,PC.selected(a),PC.guarded(a));need(Path(c.file).resolve()==m.file(c.id).resolve() and W.sha(Path(c.file).read_bytes())==a['sha256'] and same(d,PC.CEL.read(c.file)),'edited/stale native prop force report');CW.snapshot_same(m,ctx,rec,PC.selected(a),PC.guarded(a))
        out=[row('NPCF-01','PASS','current exact native/source contact obligation roster and finite passive support geometry')]
        out.append(row('NPCF-02',d['status'],str(d['holds'])[:250] if d['holds'] else 'passive rest owes no actor load; every actual source-qualified actor/prop force required has full calibrated numerical native wrench feasibility'))
        return out
    except (PC.Hold,MA.Refused,HA.Hold,CAL.Hold) as e:return [row('NPCF-01','NEEDS REVIEW',e)]
    except Exception as e:return [row('NPCF-01','FAIL',e)]
REGISTRY=[dict(id=r,family='native-prop-contact-force',department='world',purpose=p,applies_to=['prop','character','attachment','support'],checker=WORKER+':gate',inputs=['plan-2','stage','motion','actor-state-tracks',PPP.KIND],unit='native-prop-contact-force',tolerance='exact source/native contact span and measured calibrated whole native load feasibility; no visual pressure estimate',tolerance_source='source/native finite geometry and existing independently calibrated pressure/wrench kernel',severity='blocking',controls=['native_prop_contact_force:test_actual_two_noncontact_props'] if r=='NPCF-01' else ['native_prop_contact_force:test_actual_registered_passive_force_exemption_only'],control_scope='conditional passive rest no actor contact force owed only; independent upstream authority mocked for numeric fixtures; actual calibrated actor-contact force positive still unavailable' if r=='NPCF-02' else '',no_control_reason='actual independently measured source force and enrolled author/reviewer not supplied; synthetic wrench is not authority' if r=='NPCF-02' else '',faults=['native_prop_contact_force:test_actual_registered_passive_force_exemption_only','native_prop_contact_force:test_braced_or_touched_prop_never_passive','native_prop_contact_force:test_missing_source_contact_cannot_get_exemption','native_prop_contact_force:test_floating_and_stale_source','native_prop_contact_force:test_calibration_numeric_not_authority']) for r,p in [('NPCF-01','exact independently derived source/native contact obligations and passive rest geometry'),('NPCF-02','current exact independently calibrated native actor force feasibility where contact is owed')]]
