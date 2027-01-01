"""Independent numerical invariants for actual native AIR track bytes.

Source/material/exposure authority and final pixel review are distinct. This
checks kinematic constraints and admissible support/relift, not empirical
aerodynamics, cloth topology, skinning or measured forces.
"""
import math
from world import motion3_air as A,state_gate as WG,source_proof as WSP
from grey3d.motion3_clock import MotionClock
RULES='air-invariants-2'; INITIAL_RADIAL_TOL=1e-5; RADIAL_TOL=1e-8
def need(ok,msg):
    if not ok:raise ValueError(msg)
def upstream_max(w0,w1,e0,e1):
    """Max of product linear velocity*linear exposure over one native tick."""
    dw=w1-w0;de=e1-e0;a=dw*de;b=w0*de+e0*dw
    t=[0.,1.]
    if a<0:
        x=-b/(2*a)
        if 0<x<1:t.append(x)
    return max((w0+dw*x)*(e0+de*x) for x in t)
def check_invariants(motion,spec,tracks):
    C,g,wind,entities=A.canonical(motion,spec);actual={}
    for t in tracks.get('tracks',[]):
        i=t['id'];need(i not in actual,'duplicate AIR track');actual[i]=t
    need(set(actual)=={e['id'] for e in entities},'missing/extra AIR track')
    out=[];dt=float(1/C.hz)
    for e in entities:
        i=e['id'];t=actual[i];rows=t['samples'];C.require_ticks(rows);need(t['mode']==e['mode'] and t['kind']==e['kind'],'AIR track role changed')
        for k,r in enumerate(rows):
            p,v=[A.vector(x,i+' point') for x in r['points_m']],[A.vector(x,i+' velocity') for x in r['velocities_mps']]
            if e['mode']=='tether':
                need(len(p)==len(v)==2 and r['state']=='attached',f'{i} tether point/state {k}')
                a=e['anchor'];av=A.mul(A.sub(a[1],a[0]),1/dt) if k==0 else A.mul(A.sub(a[k],a[k-1]),1/dt)
                need(A.norm(A.sub(p[0],a[k]))<=A.EPS and A.norm(A.sub(v[0],av))<=A.EPS*max(1.,A.norm(av)),f'{i} detached or wrong actual root derivative at {k}')
                direction=A.sub(p[1],p[0]);need(abs(A.norm(direction)-e['L'])<=A.LENGTH_TOL,f'{i} tether length changed at {k}')
                rel=A.sub(v[1],v[0]);rad=abs(A.dot(rel,A.unit(direction,'segment')))
                tol=INITIAL_RADIAL_TOL if k==0 else RADIAL_TOL*max(1.,A.norm(rel))
                need(math.isfinite(rad) and rad<=tol,f'{i} radial velocity violates fixed-length constraint at {k}')
            elif e['mode']=='rigid':
                need(len(p)==len(v)==1 and r['state']=='rigid' and A.norm(A.sub(p[0],e['p']))<=A.EPS and A.norm(v[0])<=A.EPS,f'{i} rigid object moved at {k}')
            else:
                need(len(p)==len(v)==1 and r['state'] in ('settled','airborne'),f'{i} particle state {k}')
                if r['state']=='settled':
                    floor=e['floor'];need(floor and abs(p[0][1]-floor[0])<=A.EPS and A.inside(p[0],floor) and A.norm(v[0])<=A.EPS,f'{i} settled on invalid finite support at {k}')
                if k and rows[k-1]['state']=='settled' and r['state']=='airborne':
                    up=upstream_max(wind[k-1][1],wind[k][1],e['exposure'][k-1],e['exposure'][k])*e['drag']+e['m']*g[1]
                    need(math.isfinite(up) and up>0,f'{i} relift without admissible upward drag versus gravity at {k}')
        out.append(dict(entity=i,samples_n=C.samples_n,mode=e['mode']))
    return out
def gate(c):
    def row(v,who,msg,units,kind='measured'):
        q=WG.record(c,'AIR-INVARIANTS',v,who,msg,units,kind=kind,unit='sample' if kind=='measured' else 'item');q['evidence'].update(checker='world/air_invariants.py',checker_version=RULES);return q
    try:
        m,S=WG.snapshot(c);a=S[c.id][0];need(a['kind']=='air-tracks','wrong typed AIR track')
        mi,M=WG.one(m,S,a,('motion',),'motion-3');si,P=WG.one(m,S,a,('air-spec',),A.INPUT);ri,R=WG.one(m,S,a,('air-roster',),'air-roster-1');sti,stage=WG.one(m,S,a,('stage',),'stage-1')
        need(sti in m._upstream(mi) and ri in m._upstream(si) and sti in m._upstream(ri),'AIR source roster/stage lineage incomplete')
        need({x['id'] for x in R['entities']}=={x['id'] for x in P['entities']},'independent effect roster differs')
        T=WG.read(c.file);res=A.check(M,P,T);need(bool(res) and all(x['verdict']=='PASS' for x in res),'native AIR deterministic replay not clear')
        inv=check_invariants(M,P,T);need(bool(inv),'no independent AIR invariant scope')
        F=[row('PASS',q['entity'],f"{q['mode']} exact native geometry/velocity/support invariants over {q['samples_n']} samples",[[0,q['samples_n']]]) for q in inv]
        from gateset import Ctx
        proof=[]
        for i in (si,ri):
            cc=Ctx(c.root,c.project,m.file(i),m=m,id=i);f=WSP.gate(cc);need(not any(x['verdict']=='FAIL' for x in f),'invalid independently registered source/material evidence '+i);proof.append(any(x['rule']=='WSP-01' and x['verdict']=='PASS' for x in f))
        from world import air_model_qualification as AQ
        model=[x['id'] for x in a['parents'] if S[x['id']][0]['kind']==AQ.KIND]
        if model and a.get('draft') is False:
            from finish import production_cels as PC
            try:
                d=AQ.qualified_track(c,m,PC.exact(m,c,c.id),a,c.file)
                q=row('PASS',c.id,'independently calibrated documented numeric AIR model and exact source/invariant track; actual constraint/impact force, material topology and final pixels not certified',[[0,WG.MotionClock.from_motion(M).samples_n]])
                q['evidence']['model_calibration']=dict(sha256=d['calibration']['review_scope_sha256'],physical_instrument_verified=False,visual_verified=False);F.append(q)
            except (PC.Hold,WSP.Hold) as e:F.append(row('NEEDS REVIEW',c.id,str(e),[c.id],'declared'))
        else:F.append(row('NEEDS REVIEW',c.id,'numeric model invariants verified; signed source/material authority missing' if not all(proof) else 'source/material provenance verified; measured physical force, load, cloth topology and final pixels not certified',[c.id],'declared'))
        need(WG.snapshot(c)[1]==S,'AIR inputs changed during independent invariant check')
        return F
    except (ValueError,KeyError,TypeError,AttributeError,OSError) as e:return [row('FAIL',c.id,str(e),[c.id])]
REGISTRY=[dict(id='AIR-INVARIANTS',family='world',purpose='independent actual AIR tether velocity/support and rigid invariants',applies_to=['studio'],inputs=['motion-3','motion3-air-1','air-roster-1','motion3-air-tracks-1'],unit='sample',tolerance='exact root, SI length, positive upward force for settled relift; relative radial tolerance 1e-5 initial /1e-8 scaled',tolerance_source='explicit fixed-length segment and drag/gravity model',department='world',severity='blocking',checker='world/air_invariants.py',controls=['air_invariants:test_actual_air_invariants'],faults=['air_invariants:test_radial_and_rigid_faults','air_invariants:test_relift_force_fault'])]
