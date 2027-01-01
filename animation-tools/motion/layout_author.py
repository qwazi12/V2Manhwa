"""Adaptive metric staging candidate from an independently authored set kit.

The story supplies its dynamic cast/actions and source identities; the reusable
set supplies finite calibrated regions, material surfaces and facing options.
No per-story actor coordinates are hand-coded. Bounded exact placement search
chooses compatible declared regions and uses the real metric solver. It never
invents metre scale, unseen geometry or grip targets. Output is draft planning
only; source/material and artistic approval are separate.
"""
import itertools,copy,hashlib
from motion import layout as ML,worker as W,stage as ST
from plan import schema as X
FORMAT='set-layout-kit-1';RULE='adaptive-layout-author-1';MAX_CANDIDATES=256
class Hold(ValueError):pass
def need(x,why):
    if not x:raise Hold(why)
def exact(o,fields,label):need(type(o) is dict and set(o)==set(fields.split()),'bad '+label+' schema')
def compile(plan_raw,kit_raw,*,pins,skeletons,rig_bindings,prop_assets):
    """Return actual constraints, numeric layout, and explicit draft receipt.
    All inputs are exact supplied bytes; approvals are not conveyed by pins.
    Rig/prop geometry is independent of this optimizer, not inferred from names.
    """
    exact(pins,'plan kit','source pins');need(W.sha(plan_raw)==pins['plan'] and W.sha(kit_raw)==pins['kit'],'stale source/layout kit bytes')
    P=W.exact_json(plan_raw,'plan');K=W.exact_json(kit_raw,'kit');need(P['format']=='plan-2' and P['plan_sha256']==X.sha({k:v for k,v in P.items() if k!='plan_sha256'}),'unsealed plan')
    need(P['status']=='COMPLETE' and not P['unresolved'],'unresolved source plan cannot be metric-authored')
    exact(K,'format source clearance_m objects surfaces anchors routes default_facing action_bindings','set kit')
    need(K['format']==FORMAT and isinstance(K['source'],str) and K['source'].strip(),'missing independent set-kit origin')
    cast={r['id'] for r in P['characters']};props={r['id'] for r in P['props']};need(cast==set(rig_bindings) and props==set(prop_assets),'source cast/prop roster differs from geometry assets')
    need(set(skeletons)==set(rig_bindings.values()),'foreign or missing exact rig bytes');A=K['anchors'];need(type(A) is dict and A,'set has no finite placement regions')
    need(set(K['default_facing'])<=set(A),'foreign facing anchor')
    actions={a['id']:a for a in P['actions']};need(set(K['action_bindings'])<=set(actions),'foreign action geometry binding')
    held={v for row in P['opening']['people'].values() for v in row.get('hands',{}).values() if v};pools={}
    # No reuse of the same role-specific placement region by independent
    # objects unless the optimizer can actually separate them (conservatively
    # choose distinct regions for this first narrow authoring implementation).
    for who in sorted(cast):
        state=P['opening']['people'][who];need(state['present'] and state.get('support'),'unknown initial actor support')
        r=[i for i,a in A.items() if a['surface']==state['support'] and a['role'] in ('entry','stand','idle','actor placement')]
        need(r,'no approved named spawn region for '+who);pools[who]=sorted(r)
    for p in sorted(props):
        if p in held:continue
        r=[i for i,a in A.items() if a['role']=='prop placement'];need(r,'missing reusable prop placement region for '+p);pools[p]=sorted(r)
    count=0;recent=[]
    for vals in itertools.product(*(pools[k] for k in pools)):
        if count>=MAX_CANDIDATES:raise Hold('bounded region assignment exhausted; review set capacity and placements')
        count+=1
        if len(set(vals))!=len(vals):continue
        chosen=dict(zip(pools,vals));actors={};things={};invalid=False
        for who in sorted(cast):
            sk=rig_bindings[who];S=W.exact_json(skeletons[sk],sk);a=chosen[who]
            # Source-driven attention / movement uses a finite registered goal
            # or prop region. Otherwise the set's declared default facing is
            # an explicit staging decision, not a guessed source fact.
            focus=None
            for act in P['actions']:
                if act['actor']!=who:continue
                t=act.get('target');v=ST.VERB.get(act['verb'])
                if v in ('walk','run','plant') and t in K['routes']:focus=K['routes'][t]['goal_anchor'];break
                if v in ('look','reach','grab','turn') and t in chosen:focus=chosen[t];break
            if focus is not None and focus!=a:facing={'toward':focus};why='source action target region '+focus
            elif a in K['default_facing']:facing=copy.deepcopy(K['default_facing'][a]);why='declared reusable set facing option '+a
            else:invalid=True;break
            actors[who]=dict(skeleton=sk,skeleton_sha256=W.sha(skeletons[sk]),character_id=S['character'],anchor=a,facing=facing,source='adaptive source role placement, '+why)
        if invalid:continue
        for pid in sorted(props):
            x=prop_assets[pid];exact(x,'shape mass source','prop geometry');things[pid]=dict(copy.deepcopy(x),anchor=None if pid in held else chosen[pid])
        c=dict(format=ML.CONTRACT,basis='rh-yup-m',unit='m',units=W.UNITS,plan_sha256=pins['plan'],plan_semantic_sha256=P['plan_sha256'],source=K['source']+'; '+RULE+'; exact kit '+pins['kit'],placement_policy='nearest-region-centroid',clearance_m=K['clearance_m'],objects=K['objects'],surfaces=K['surfaces'],anchors=A,actors=actors,props=things,relations=[],routes=K['routes'],action_constraints=K['action_bindings'])
        try:layout=ML.generate(plan_raw,c,skeletons)
        except (ValueError,KeyError,TypeError) as e:recent.append(str(e)[:180]);continue
        receipt=dict(format=RULE,plan_sha256=pins['plan'],kit_sha256=pins['kit'],rig_sha256={k:W.sha(v) for k,v in sorted(skeletons.items())},prop_geometry_sha256=W.sha(W.canon(prop_assets)),selected_regions=chosen,candidates_checked=count,constraints_sha256=W.sha(W.canon(c)),layout_sha256=W.sha(W.canon(layout)),status='DRAFT_LAYOUT',production_eligible=False,source_geometry_approved=False)
        return c,layout,receipt
    raise Hold('no exact reusable metric layout for source roles; '+('; '.join(recent[-3:]) or 'insufficient distinct region capacity'))
