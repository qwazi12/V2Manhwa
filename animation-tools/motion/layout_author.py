"""Adaptive metric staging candidate from an independently authored set kit.

The story supplies its dynamic cast/actions and source identities; the reusable
set supplies finite calibrated regions, material surfaces and facing options.
No per-story actor coordinates are hand-coded. Bounded exact placement search
chooses compatible declared regions and uses the real metric solver. It never
invents metre scale, unseen geometry or grip targets. Output is draft planning
only; source/material and artistic approval are separate.
"""
import itertools,copy,hashlib,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:sys.path.insert(0,str(ROOT))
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
    required=set('format source clearance_m objects surfaces anchors routes default_facing action_bindings'.split())
    need(type(K) is dict and required<=set(K)<=required|{'supported_surfaces','passive_supports'},'bad reusable set kit schema')
    from motion import adaptive_support as AS
    from motion import passive_support as PP
    passive=PP.scope(P,K.get(PP.PARAM,{}));supported=K.get('supported_surfaces',{});need(not passive or not supported,'mixed passive and supported transport needs independent coupled geometry')
    witness=AS.scope(P,supported);fixed=set(supported)|set(passive);passive_targets={q['claim']['target']:q['top']['id'] for q in passive.values()}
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
        if p in fixed:
            row=prop_assets[p];need(type(row) is dict and set(row)=={'fixed_support','source'} and row['fixed_support']==(passive[p]['top']['id'] if p in passive else supported[p]['id']) and isinstance(row['source'],str) and row['source'].strip(),'fixed source support lacks explicit metric surface role '+p)
            continue
        if p in held:continue
        source_top=passive_targets.get(p) or (supported[witness['source_support']]['id'] if witness is not None and witness['target']==p else None)
        tops={x['id'] for x in supported.values()}|set(passive_targets.values())
        r=[i for i,a in A.items() if a['role']=='prop placement' and (a['surface']==source_top if source_top else a['surface'] not in tops)]
        need(r,'missing source-bound reusable prop placement region for '+p);pools[p]=sorted(r)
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
            if witness is not None and witness['actor']==who:
                # Calibrated source hand/plane contact requires the actual
                # reviewed holder bearing, not a guessed look-at-the-cup yaw.
                if a not in K['default_facing'] or set(K['default_facing'][a])!={'bearing_deg'}:invalid=True;break
                facing=copy.deepcopy(K['default_facing'][a]);why='explicit reviewed supported-hand holder bearing '+a
            elif focus is not None and focus!=a:facing={'toward':focus};why='source action target region '+focus
            elif a in K['default_facing']:facing=copy.deepcopy(K['default_facing'][a]);why='declared reusable set facing option '+a
            else:invalid=True;break
            actors[who]=dict(skeleton=sk,skeleton_sha256=W.sha(skeletons[sk]),character_id=S['character'],anchor=a,facing=facing,source='adaptive source role placement, '+why)
        if invalid:continue
        for pid in sorted(props):
            if pid in fixed:things[pid]=copy.deepcopy(prop_assets[pid]);continue
            x=prop_assets[pid];need(isinstance(x,dict) and set(x) in ({'shape','mass','source'},{'shape','mass','source','material'}),'bad prop geometry schema')
            if 'material' in x:ST.prop_material(x['material'])
            things[pid]=dict(copy.deepcopy(x),anchor=None if pid in held else chosen[pid])
        c=dict(format=ML.CONTRACT,basis='rh-yup-m',unit='m',units=W.UNITS,plan_sha256=pins['plan'],plan_semantic_sha256=P['plan_sha256'],source=K['source']+'; '+RULE+'; exact kit '+pins['kit'],placement_policy='nearest-region-centroid',clearance_m=K['clearance_m'],objects=K['objects'],surfaces=K['surfaces'],anchors=A,actors=actors,props=things,relations=[],routes=K['routes'],action_constraints=K['action_bindings'])
        if supported:c['supported_surfaces']=copy.deepcopy(supported)
        if passive:c[PP.PARAM]=copy.deepcopy(passive)
        try:layout=ML.generate(plan_raw,c,skeletons)
        except (ValueError,KeyError,TypeError) as e:recent.append(str(e)[:180]);continue
        receipt=dict(format=RULE,plan_sha256=pins['plan'],kit_sha256=pins['kit'],rig_sha256={k:W.sha(v) for k,v in sorted(skeletons.items())},prop_geometry_sha256=W.sha(W.canon(prop_assets)),selected_regions=chosen,candidates_checked=count,constraints_sha256=W.sha(W.canon(c)),layout_sha256=W.sha(W.canon(layout)),status='DRAFT_LAYOUT',production_eligible=False,source_geometry_approved=False)
        return c,layout,receipt
    raise Hold('no exact reusable metric layout for source roles; '+('; '.join(recent[-3:]) or 'insufficient distinct region capacity'))

def run(inputs,plan_id,kit_id,rigs,prop_id,output,*,diagnostic=True):
    """Actual registered data worker. Never writes art/film or authorizes a set."""
    from pathlib import Path
    need(diagnostic is True,'adaptive layout is draft until independent set/source approval')
    root=Path(__file__).resolve().parent.parent;snap,h,entries=W.snapshot(inputs)
    W.registered_code(entries,root/'motion/layout_author.py',root/'motion/layout.py',root/'motion/worker.py',root/'motion/stage.py',root/'character/skeleton.py')
    _,pr=W.read_json(entries,plan_id,{'data','plan-2'});_,kr=W.read_json(entries,kit_id,{'data','world'});prop,_=W.read_json(entries,prop_id,{'data'})
    exact(prop,'format props','prop asset roster');need(prop['format']=='metric-prop-geometry-1','wrong prop asset roster')
    skeletons={};mapping={}
    for who,(key,aid) in sorted(rigs.items()):
        d,b=W.read_json(entries,aid,{'data','skeleton'});need(entries[aid]['kind']=='skeleton' or d.get('fixture') is True,'raw skeleton only for numeric fixture');need(key not in skeletons or skeletons[key]==b,'same rig key resolves to foreign bytes');skeletons[key]=b;mapping[who]=key
    c,l,r=compile(pr,kr,pins={'plan':entries[plan_id]['sha256'],'kit':entries[kit_id]['sha256']},skeletons=skeletons,rig_bindings=mapping,prop_assets=prop['props'])
    W.fresh(snap,h,entries);cr=W.canon(c)+b'\n';lr=W.canon(l)+b'\n';r.update(snapshot_sha256=h,registered_inputs=W.refs(entries),outputs={'constraints.json':W.sha(cr),'layout.json':W.sha(lr)})
    W.atomic_output(Path(output),{'constraints.json':cr,'layout.json':lr,'receipt.json':W.canon(r)+b'\n'});return r

def main():
    import argparse,json,sys
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--inputs',required=True);p.add_argument('--plan',required=True);p.add_argument('--kit',required=True);p.add_argument('--props',required=True);p.add_argument('--rig',action='append',required=True);p.add_argument('--output',required=True);p.add_argument('--diagnostic',action='store_true');a=p.parse_args()
    try:
        mapping={}
        for x in a.rig:
            actor,key,aid=x.split('=',2);need(actor not in mapping and key and aid,'invalid/duplicate actor rig mapping');mapping[actor]=(key,aid)
        r=run(a.inputs,a.plan,a.kit,mapping,a.props,a.output,diagnostic=a.diagnostic);print(json.dumps({'status':'WRITTEN-DRAFT','outputs':r['outputs'],'production_eligible':False}));return 0
    except (ValueError,KeyError,TypeError,AttributeError,OSError,ArithmeticError) as e:print(json.dumps({'status':'BLOCKED','reason':str(e)[:300]}),file=sys.stderr);return 2
if __name__=='__main__':
    import sys
    sys.exit(main())
