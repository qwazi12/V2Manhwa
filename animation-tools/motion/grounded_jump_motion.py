"""Exact native stationary-jump numerical receipt, never physical approval.

A current independently reviewed pre-motion source calibration authorizes
only the source geometry. Actual native FK/contact/flight and provisional
wrench existence are independently remeasured. Missing physical pressure,
whole-body angular dynamics and unreviewed physiology remain mandatory
nonwaivable gate findings on the registered movement.
"""
import math,tempfile
import numpy as np
from pathlib import Path
from motion import grounded_jump as J,grounded_jump_authority as GJA,stage as ST,worker as W,layout_approved as AAG
from finish import production_cels as PC
from manifest import Manifest
from gates import rendered as RD
WORKER='motion/grounded_jump_motion.py';RULES='grounded-jump-native-scope-1';FORMAT='grounded-jump-native-numeric-receipt-1';RECEIPT='grounded_jump_source_receipt'
need=PC.need
def source_context(m,c,rec,p,l,s,S):
    ids=[i for i in PC.selected(rec[s][1]) if rec[i][1]['kind']==GJA.KIND]
    jumps=[q for q in S['requests'] if q['verb']=='grounded_jump']
    need(len(ids)==int(bool(jumps)),'exact selected current source grounded-jump authority required')
    if not ids:return None
    q=GJA.current(m,c,rec,ids[0],p,l)
    need(q['scope']['stage_sha256']==W.sha(W.canon(S)) and set(q['scope']['jumps'])=={a['id'] for a in jumps},'source calibration authority not exact registered native jump stage')
    return dict(id=ids[0],pin=PC.pin(rec[ids[0]][1]),value=q,stage=PC.pin(rec[s][1]),plan=PC.pin(rec[p][1]),layout=PC.pin(rec[l][1]))
def unique(rows):
    need(type(rows) is list and all(type(q) is dict and isinstance(q.get('field'),str) and q['field'] for q in rows),'invalid solver declaration/unknown roster')
    out={q['field']:q for q in rows};need(len(out)==len(rows),'duplicate solver declaration/unknown field');return out
def uncovered(S,actor):
    n=S['samples_n'];busy=[False]*n
    for q in S['requests']:
        if q['actor']==actor:
            a,b=q['i']
            for i in range(a,b+1):busy[i]=True
    rows=[];i=0
    while i<n:
        if busy[i]:i+=1;continue
        a=i
        while i<n and not busy[i]:i+=1
        rows.append((a,i-1))
    return rows
def declaration_scope(S,M):
    """Only the source jump declaration is exact measured geometry.
    Other admitted residuals are deliberately unreviewed and remain holds.
    No additional unrecognized solver assumptions become publishable.
    """
    actual=unique(M.get('declared',[]));initial=unique(S.get('declared',[]))
    need(all(actual.get(k)==v for k,v in initial.items()),'native motion dropped or changed exact reviewed stage declarations')
    jumps=[q for q in S['requests'] if q['verb']=='grounded_jump'];actors={q['actor'] for q in jumps}
    exact={}
    for q in jumps:
        a,b=q['phases']['flight'];d=q['params']['grounded_jump'];key='requests.'+q['id']+'.grounded_jump'
        exact[key]=dict(field=key,value=dict(takeoff_i=a,landing_i=b,compression_m=d['compression_m']),reason='source-bound unloaded same-plane jump; exact native FK/contact/flight force proof still mandatory')
    need(all(actual.get(k)==v for k,v in exact.items()),'actual grounded jump declaration differs from exact source phase/compression')
    extra=[actual[k] for k in sorted(set(actual)-set(initial)-set(exact))]
    allowed={}
    for who in actors:
        for a,b in uncovered(S,who):
            k=f'people.{who}.unplanned_interval.{a}-{b}'
            allowed[k]=dict(field=k,value='idle',reason='no authored action covers these samples; diagnostic hold only, actor-state review required')
        z=next(p for p in S['people'] if p['id']==who)
        k=f'people.{who}.living_continuity_basis'
        if z.get('source_living') is not None:allowed[k]=dict(field=k,value=z['source_living'],reason='exact source-plan/ledger continuity proof mapped to diagnostic motion; independent actor condition, attention, physical and visual review still owed')
    for q in extra:
        k=q['field']
        if k in allowed:need(q==allowed[k],'source idle residual differs from exact native interval')
        else:
            who=next((w for w in actors if k==f'people.{w}.idle_weight_breathing'),None)
            need(who is not None,'unrecognized additional native motion declaration: '+k)
            v=q.get('value');need(type(v) is dict and set(v)=={'spans','torso_m','crouch_amplitude_m','period_s','phase_rad'} and type(v['spans']) is list and v['spans'],'malformed unreviewed idle physiology declaration')
            need(all(type(v[x]) in (int,float) and math.isfinite(v[x]) for x in ('torso_m','crouch_amplitude_m','period_s','phase_rad')),'non-finite idle physiology declaration')
            for i in v['spans']:
                need(type(i) is list and len(i)==2 and all(type(x) is int for x in i) and 0<=i[0]<=i[1]<S['samples_n'] and not any(max(i[0],j['i'][0])<=min(i[1],j['i'][1]) for j in jumps if j['actor']==who),'unreviewed idle proxy overlaps active source jump')
            need(q.get('reason')=='source-plan living continuity or authored idle/look within unobstructed stationary interval: diagnostic rig-scaled relaxed knee/torso and COM proxy; no measured respiratory tissue, consciousness or acting approval','idle physiology is not an explicit diagnostic proxy')
    unknown=unique(M.get('unknown',[]))
    want={f'people.{who}.idle_weight_breathing':dict(field=f'people.{who}.idle_weight_breathing',why='no unencumbered stationary authored interval long enough; breathing/condition remains review') for who in actors}
    need(all(want.get(k)==v for k,v in unknown.items()),'unrecognized native unknown: '+str(sorted(set(unknown)-set(want)))[:250])
    return dict(exact_jump_declarations=[exact[k] for k in sorted(exact)],unreviewed_declarations=extra,unreviewed_unknowns=[unknown[k] for k in sorted(unknown)])
def f3(M,base):
    from gates import temporal,support,grasp
    out={}
    for name,fn in (('temporal',temporal.check),('support',support.check),('grasp',grasp.check)):
        rows=fn(M,base);bad=[v for v in rows if v['verdict']=='FAIL']
        need(not bad,'actual '+name+' native F3 refused: '+str([(q['rule'],q['observed']) for q in bad])[:300])
        out[name]={v:sum(q['verdict']==v for q in rows) for v in sorted({q['verdict'] for q in rows})}
    return out
def semantic_motion(M):
    out={k:v for k,v in M.items() if k!='solver'}
    out['solver']={k:v for k,v in M['solver'].items() if k!=RECEIPT}
    return W.sha(W.canon(out))
def source_support_geometry(M,context,jumps,measured,base):
    """Read actual native fixed bearing geometry independently of producer
    labels. Every planted native sole vertex must match the source anchor,
    facing, calibrated foot and stationary finite ground transform.
    """
    from gates import temporal as T
    from character import skeleton as SK
    from motion.actions import left_of,heading
    obs=T.Motion(M,base);surfaces={q['id']:q for q in M['surfaces']};objects={q['id']:q for q in M['objects']}
    need(len(surfaces)==len(M['surfaces']) and len(objects)==len(M['objects']),'ambiguous native ground geometry')
    out={}
    for aid,q in jumps.items():
        who=q['actor'];bound=context['value']['scope']['jumps'][aid];ground=bound['ground'];surface=ground['surface'];o=ground['object'];z=ground['initial_actor']
        need(surfaces.get(surface['id'])==surface and objects.get(o['id'])==dict(id=o['id'],static=True,transforms=[dict(p=o['p'],q=o['q'])]),'actual native finite ground geometry or static transform differs from reviewed source')
        r=SK.from_quaternion(o['q']);Y=np.asarray(surface['local'],float)@r.T+np.asarray(o['p'],float)
        need(np.ptp(Y[:,1])<=1e-6,'source jump support no longer exact horizontal plane')
        ground_y=float(Y[0,1]);yaw=z['facing'];ref=SK.root_matrix(yaw);hip_half=abs(float(obs.skeleton[who].offsets['Lhip'][0]))
        sole=bound['body']['sole_patches'];ankle_h=-float(sole['Lsole']['center'][1]);sole_fwd=float(sole['Lsole']['center'][2]);center=np.array([z['at'][0],ground_y,z['at'][1]])
        ticks=[v['i'] for v in measured[aid]['support_wrench']];errs={}
        for side in 'LR':
            name=side+'sole';patch=obs.patch(who,name);corners=np.asarray(sole[name]['points'],float)
            need(patch and W.canon(patch['points'])==W.canon(sole[name]['points']),'actual calibrated source sole patch differs')
            ankle=center+left_of(yaw)*hip_half*(1 if side=='L' else -1)-heading(yaw)*sole_fwd+np.array([0.,ankle_h,0.])
            expected=ankle+corners@ref.T;actual=obs.place(who,patch,patch['points'])[ticks]
            err=float(np.linalg.norm(actual-expected,axis=2).max())
            need(math.isfinite(err) and err<=max(1e-5,3*obs.q),'actual native source-ground sole vertices drift or differ from exact initial stationary source placement: '+who+'/'+side+' '+str(err))
            errs[side]=err
        out[aid]=dict(surface_sha256=W.sha(W.canon(surface)),object_sha256=W.sha(W.canon(o)),initial_actor_sha256=W.sha(W.canon(z)),max_sole_vertex_error_m=errs,measured_support_ticks=len(ticks))
    return out

def receipt(S,M,context,base,rig_refs,model,checks=None):
    need(context and context['value']['physical_force_approved'] is False and not context['value']['production_release'],'actual source scope must remain explicitly not physical approval')
    need(M.get('format')=='motion-3' and M['parents']['stage']==W.sha(W.canon(S)) and (M['hz'],M['samples_n'])==(S['hz'],S['samples_n']),'current motion differs from source stage and native clock')
    need(M['solver'].get('diagnostic_only') is True and M['solver'].get('independent_native_checks',{}).get('failed')==0,'existing strict independent numerical solver checks required')
    need(set(rig_refs)==set(M['skeletons']) and all(rig_refs[a]['sha256']==M['skeletons'][a]['sha256'] for a in rig_refs),'actual current selected rig roster differs')
    dec=declaration_scope(S,M)
    measured=J.measure(M,S,base);need(measured==M['solver'].get('grounded_jump_witness'),'actual independently remeasured jump ground/flight/wrench differs from producer witness')
    jumps={q['id']:q for q in S['requests'] if q['verb']=='grounded_jump'}
    need(set(measured)==set(jumps) and set(context['value']['scope']['jumps'])==set(jumps),'actual source jump measurement roster differs')
    support_geometry=source_support_geometry(M,context,jumps,measured,base)
    units={};holds=[]
    for aid,v in measured.items():
        q=jumps[aid];i,j=q['i'];take,land=q['phases']['flight'];who=q['actor'];bound=context['value']['scope']['jumps'][aid]
        need(v['takeoff_i']==take and v['landing_i']==land and v['production_eligible'] is False and v['status']=='PROVISIONAL_NUMERIC_JUMP' and bound['native_phases']==q['phases'],'exact source takeoff/landing or provisional authority differs')
        need([r['i'] for r in v['support_wrench']]==list(range(i,take+1))+list(range(land,j+1)),'missing exact measured native support-wrench tick')
        need(all(math.isfinite(float(r['normal_N'])) and r['normal_N']>=0 for r in v['support_wrench']),'nonfinite or negative actual vertical support wrench')
        units[aid]=dict(actor=who,native_i=[i,j],takeoff_i=take,landing_i=land,measured_air_i=v['measured_air_i'],support_samples=len(v['support_wrench']),measurement_sha256=W.sha(W.canon(v)),source_support_geometry=support_geometry[aid])
        holds.extend(f'{who}/{aid}/{k}' for k in ('independent_ground_contact_pressure_distribution','independent_dynamic_material_force_calibration','whole_body_angular_inertia_momentum_and_contact_torque'))
    holds.extend('unreviewed-declaration/'+q['field'] for q in dec['unreviewed_declarations'])
    holds.extend('unreviewed-unknown/'+q['field'] for q in dec['unreviewed_unknowns'])
    return dict(format=FORMAT,authority='EXACT_SOURCE_CALIBRATION_AND_NUMERICAL_NATIVE_SCOPE_ONLY',source_authority=context['pin'],stage=context['stage'],plan=context['plan'],layout=context['layout'],rigs=rig_refs,model=model,motion_semantic_sha256=semantic_motion(M),native_clock={'hz':S['hz'],'samples_n':S['samples_n']},jumps=units,native_f3=checks if checks is not None else f3(M,base),declarations=dec,missing_physical_units=sorted(set(holds)),physical_force_approved=False,visual_approval=False,production_release=False)
def bound(c):
    """Independent current registered motion replay; never producer self-pass."""
    from motion import approved_native as AN
    def row(rule,v,why,entity,unit,units=(),required=None,kind='measured',**kw):
        return RD.finding(rule,v,why,'exact current numerical source native proof only; independent physical and visual authority separate',entity=entity,unit=unit,units=units,required=required,kind=kind,source='registered source calibration and actual independently remeasured FK/contact/flight/wrench',artifact=RD.on_record(c.m,c.id,c.file),checker=(WORKER,RULES),**kw)
    try:
        a=c.m.d['artifacts'][c.id];m=Manifest(c.m.path,project=c.m.project,trust=c.m.trust);rec=PC.exact(m,c,c.id);need(a==rec[c.id][1] and not a['draft'],'wrong current approved native motion artifact')
        ids,r=AN.roles(rec,PC.selected(a),('plan-2','metric-layout','stage'));p,l,s=(r[k] for k in ('plan-2','metric-layout','stage'))
        S=AN.stage_context(m,c,rec,p,l,s);context=source_context(m,c,rec,p,l,s,S);M=AAG.CEL.read(c.file)
        if context is None:need(RECEIPT not in M['solver'],'foreign source jump receipt on non-jump motion');return []
        actual=M.get('solver',{}).get(RECEIPT)
        need(type(actual) is dict and actual.get('source_authority')==context['pin'] and actual.get('stage')==context['stage'] and actual.get('plan')==context['plan'] and actual.get('layout')==context['layout'],'foreign or absent exact native source receipt pins')
        AAG.approved_inputs(m,c,rec,PC.selected(a),PC.guarded(a))
        by={rec[i][1]['sha256']:i for i in ids if rec[i][1]['kind']=='skeleton'}
        need(set(by)=={v['sha256'] for v in M['skeletons'].values()},'exact selected current jump rig roster')
        model=[i for i in ids if rec[i][1]['kind']=='data' and rec[i][0].resolve()==W.MODEL.resolve()];need(len(model)==1,'exact selected current anatomical segment model')
        refs={w:PC.pin(rec[by[v['sha256']]][1]) for w,v in M['skeletons'].items()}
        with tempfile.TemporaryDirectory(prefix='native-jump-independent-readback-') as t:
            base=Path(t)
            for who,q in M['skeletons'].items():
                path=rec[by[q['sha256']]][0];need(q['path']==path.name,'foreign registered native rig path')
                raw=path.read_bytes();dest=base/path.name
                need(not dest.exists() or dest.read_bytes()==raw,'native rig basename alias');dest.write_bytes(raw)
            d=receipt(S,M,context,base,refs,PC.pin(rec[model[0]][1]))
        need(M['solver'].get(RECEIPT)==d,'actual native numeric proof receipt differs from independent registered readback')
        need(rec==PC.exact(Manifest(m.path,project=m.project,trust=m.trust),c,c.id),'actual source jump scope changed during verification')
        F=[]
        for aid,q in sorted(d['jumps'].items()):
            units=range(q['native_i'][0],q['native_i'][1]+1)
            F.append(row('GJP-01','PASS','actual source-exact finite ground, simultaneous takeoff/landing, measured ballistic COM and provisional native support wrench reproduced; no physical source approval',q['actor']+'/'+aid,'sample',units,units,proof=q))
        F.append(row('GJP-02','NEEDS REVIEW','independent distributed ground pressure, calibrated dynamic forces and body angular dynamics, and any residual idle/physiology work remain unproved; visual approval separate',c.id,'item',[],d['missing_physical_units'],kind='declared'))
        return F
    except (Exception,SystemExit) as e:return [row('GJP-01','FAIL',str(e),c.id,'item',[],[c.id])]
REGISTRY=[dict(id=r,family='grounded-jump-native-scope',purpose=p,applies_to=['studio'],inputs=['motion','stage','grounded-jump-source-authority','skeleton'],unit='sample' if r=='GJP-01' else 'item',tolerance='actual source native clock, complete measured numerical geometry/wrench scope; no missing physical evidence waiver',tolerance_source='independent current native FK/contact/flight replay plus signed pre-motion metric source only',department='movement',severity='blocking',checker=WORKER+':bound',controls=['grounded_jump_native_motion:test_two_source_native_numeric_receipts_and_mandatory_holds'],faults=['grounded_jump_native_motion:test_foreign_lifecycle_and_generic_review_refused']) for r,p in [('GJP-01','actual current native grounded jump geometry and provisional numerical wrench'),('GJP-02','unwaivable missing independent physical measurements')]]
