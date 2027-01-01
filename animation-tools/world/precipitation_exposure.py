"""Replay exact native rain transport against finite actual scene geometry.

No collision response is invented: an intersecting swept numeric envelope is
a possible interception (HOLD), not a measured droplet-body contact, and the
collector model may not be adopted as physical truth in that case. Retained
mass is a lumped reservoir, not a spatial wetness field. Support/grip contacts
are preserved as potential water exposure, never converted into friction/load.
"""
import argparse,math,sys
from pathlib import Path
import numpy as np
ROOT=Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:sys.path.insert(0,str(ROOT))
from world import precipitation as P,precipitation_record as PR,visibility_worker as VIS,state_gate as WG,actor_state as ACT,motion3_air as AIR
from motion import worker as W
from grey3d.motion3_clock import MotionClock
KIND='precipitation-exposure';FORMAT=KIND+'-1';RULES=FORMAT
EPS=1e-6;MAX_TESTS=8000000
need=PR.need

def bounds(points):
    a=np.asarray(points,dtype=float);need(a.ndim==2 and a.shape[1]==3 and len(a)>0 and np.isfinite(a).all(),'finite 3D geometry required')
    return np.stack((a.min(0),a.max(0)))
def intersect(a,b):
    return bool(np.all(a[0]<=b[1]+EPS) and np.all(b[0]<=a[1]+EPS))
def merged(a,b):return np.stack((np.minimum(a[0],b[0]),np.maximum(a[1],b[1])))
def pin_ids(rows):
    ids={r['id']:r for r in rows};need(len(ids)==len(rows),'duplicate geometry identity');return ids

def derive(raw,pins,transport,stage,rigs,*,source_projection=None):
    need(P.verify(raw,pins,transport,source_projection=source_projection)=='NEEDS REVIEW','current transport exact replay required')
    plan=W.exact_json(raw['plan'],'source plan');m=W.exact_json(raw['motion'],'motion');spec=W.exact_json(raw['spec'],'weather specification');clock=MotionClock.from_motion(m)
    need(stage.get('format')=='stage-1' and stage['source']['plan_sha256']==plan['plan_sha256'] and m['parents']['stage']==ACT.digest(stage) and stage['samples_n']==clock.samples_n and stage['hz']==m['hz'],'exact stage/source/native motion scope differs')
    cast=pin_ids(stage['people']);props=pin_ids(stage['things']);objects=pin_ids(m['objects']);surfaces=pin_ids(m['surfaces']);ss=pin_ids(stage['surfaces'])
    need(set(cast)=={x['id'] for x in plan['characters']}==set(m['skeletons'])==set(m['presence']),'actual source/native cast omitted or substituted')
    need(set(props)=={x['id'] for x in plan['props']}==set(m['things']),'actual source/native props omitted or substituted')
    need(set(objects)==set(props)|{x['id'] for x in stage['objects']},'actual world object roster omitted or substituted')
    need(all(k in surfaces and surfaces[k]['object']==v['object'] and surfaces[k]['local']==v['local'] and surfaces[k].get('material')==v.get('material') for k,v in ss.items()),'stage finite surfaces differ from motion')
    wanted={v['sha256'] for v in m['skeletons'].values()};need(set(rigs)==wanted,'exact registered native skeleton bytes required')
    rg={h:VIS.skeleton(x) for h,x in rigs.items()};need(all(W.sha(x)==h for h,x in rigs.items()),'stale native skeleton bytes')
    receiver=transport['receiver_surface'];need(receiver in ss,'collector absent from independently selected stage')
    collector=surfaces[receiver];need(objects[collector['object']]['static'] is True,'moving collector not supported')
    if source_projection and source_projection.get('origin')=='canonical-chapter-panels':
        need(collector==ss[receiver] and collector.get('material_source') is not None,'chapter collector loses exact documentary stage/material source')
    reasons=[]
    if collector.get('material')!=spec['receiver_material']['name']:reasons.append('collector material not independently established in actual source geometry')
    unknown=set(objects)-{r['object'] for r in surfaces.values()}
    reasons+=['unknown unmodelled object geometry: '+x for x in sorted(unknown)]
    # Finite actual surface polygons grouped into object bounds. For rotating
    # or translating props, whole local envelope radius is retained across
    # adjacent root samples, rather than relying on endpoint orientation.
    geom={}
    for oid,o in objects.items():
        need(type(o['static']) is bool and len(o['transforms'])==(1 if o['static'] else clock.samples_n),'native transform roster differs')
        polys=[s for s in surfaces.values() if s['object']==oid and s['id']!=receiver]
        if oid in props:need(len(polys)>=4,'missing closed native prop geometry')
        if not polys:continue
        local=np.asarray([p for s in polys for p in s['local']],float);b=bounds(local)
        radius=float(np.linalg.norm(local,axis=1).max())
        geom[oid]=(local,radius)
    contacts=pin_ids(m['contacts']);hold={}
    for c in contacts.values():
        a,b=c['i']['hold'];need(type(a) is int and type(b) is int and 0<=a<=b<=clock.terminal_i,'invalid actual contact interval')
        for v in (c['a'],c['b']):
            if 'actor' in v:need(v['actor'] in cast,'contact foreign source actor')
            else:need(v.get('object') in objects and v.get('surface') in surfaces and surfaces[v['surface']]['object']==v['object'],'contact foreign finite surface')
        if any(v.get('surface')==receiver for v in (c['a'],c['b'])):hold[c['id']]=c
    # Every native tick, including terminal lifecycle. Per actor capsule
    # envelopes are sampled, not a continuous certified garment or skin.
    clock.require_ticks(m['samples']);cache=[]
    for i,row in enumerate(m['samples']):
        current={};A=row['actors']
        for actor,r in m['presence'].items():
            active=[x for x in r if x['i'][0]<=i<=x['i'][1]]
            need(len(active)==1 and active[0]['state'] in ('present','absent') and (actor in A)==(active[0]['state']=='present'),'actor lifecycle differs from native samples')
            if actor in A:
                q,_=VIS.actor_box(A[actor],rg[m['skeletons'][actor]['sha256']]);current['actor:'+actor]=bounds(q)
        need(set(A)<=set(cast),'foreign actor in native sample')
        for oid,(local,r) in geom.items():
            o=objects[oid];t=o['transforms'][0 if o['static'] else i];p=VIS.finite(t['p'],(3,),'object position');R=VIS.rotation(t['q'])
            current[('prop:' if oid in props else 'surface:')+oid]=bounds(local@R.T+p) if o['static'] else np.stack((p-r,p+r))
        cache.append(current)
    wind=AIR.field(clock,W.exact_json(raw['wind-field'],'wind'));g=np.asarray(spec['gravity_mps2'],float);dt=float(1/clock.hz)
    # Linear drag component velocity stays in convex extrema of initial
    # velocity and ambient velocities plus bounded gravity over one native step.
    # Use a deliberately conservative path box, not a ray/contact solve.
    arrivals={};exits={}
    for e in transport['collector_arrivals']:arrivals.setdefault(e['step_i'],[]).append(e)
    for e in transport['open_boundary_exits']:exits.setdefault(e['step_i'],[]).append(e)
    events=[];water=[];count=0;possible=0;total=0
    floor=AIR.finite_floor(m,receiver);floor_box=bounds(floor[1])
    for i,row in enumerate(transport['rows']):
        need(row['i']==i,'wrong native precipitation row')
        active={k:cached for k,cached in cache[i].items()}
        if i<clock.terminal_i:
            for k,b in cache[i+1].items():active[k]=merged(active[k],b) if k in active else b
        # Presence change within a sample interval cannot establish no
        # continuous collision. Treat any candidate overlap conservatively.
        # Body motion between ticks is not independently certified.
        live_contacts={k:c for k,c in contacts.items() if c['i']['hold'][0]<=i<=c['i']['hold'][1]}
        for parcel in row['particles']:
            count+=len(active);need(count<=MAX_TESTS,'bounded precipitation exposure comparison cap exceeded')
            p=np.asarray(parcel['position_m'],float);v=np.asarray(parcel['velocity_mps'],float)
            if i<clock.terminal_i:
                vmax=np.maximum.reduce((np.abs(v),np.abs(wind[i]),np.abs(wind[i+1])))+np.abs(g)*dt
                b=np.stack((p-vmax*dt,p+vmax*dt))
            else:b=np.stack((p,p))
            hits=sorted(k for k,q in active.items() if intersect(b,q))
            total+=1
            if hits:
                possible+=1
                native_contacts=[]
                identities={x.split(':',1)[1] for x in hits}
                for cid,c in live_contacts.items():
                    if any(v.get('actor',v.get('object')) in identities for v in (c['a'],c['b'])):
                        native_contacts.append(dict(id=cid,mode=c['mode'],a=c['a'],b=c['b']))
                events.append(dict(i=i,parcel=parcel['id'],mass_kg=parcel['mass_kg'],possible_interceptors=hits,actual_active_contacts=native_contacts,status='POSSIBLE_INTERCEPTION_UNSOLVED'))
        if row['retained_kg']>0 or arrivals.get(i):
            # No spatial wetness/footprint or material absorption model: every
            # contact on the receiver when mass is stored/arriving is owed.
            touching=sorted(k for k,c in hold.items() if c['i']['hold'][0]<=i<=c['i']['hold'][1])
            resting=[]
            for oid in props:
                o=objects[oid];t=o['transforms'][0 if o['static'] else i]
                # Actual prop state, not guessed from its original at:
                # base footprint intersection with finite collector plane.
                base=surfaces.get(oid+'_base')
                if base:
                    pts=np.asarray(base['local'])@VIS.rotation(t['q']).T+np.asarray(t['p'])
                    if np.min(np.abs(pts[:,1]-floor[0]))<EPS and intersect(bounds(pts),floor_box):resting.append(oid)
            if touching or resting:water.append(dict(i=i,retained_kg=row['retained_kg'],arrival_count=len(arrivals.get(i,[])),contacts=touching,possible_prop_support=sorted(resting),status='RECEIVER_WETNESS_AND_CONTACT_RESPONSE_UNSOLVED'))
    if possible:reasons.append('actual native geometry admits possible parcel interception; collector transport cannot represent actual wetting or re-routed water')
    if water:reasons.append('actual receiver-contact scope overlaps retained/arriving mass; spatial wetness/friction/load/material response not solved')
    reasons+=['author inference and independent source/material approval required','native sampled envelopes are not continuous garment/skin interception; splash, absorption, drainage geometry and visual/acoustic proof absent']
    return dict(format=FORMAT,scope=[0,clock.samples_n],parents=pins,transport_sha256=ACT.digest(transport),stage_sha256=ACT.digest(stage),rigs=sorted(rigs),source_events=transport['event_schedule'],receiver=receiver,receiver_material=collector.get('material'),weighted_parcel_samples=total,possible_interception_samples=possible,possible_interceptions=events,receiver_contacts=water,holds=reasons,production_eligible=False,status='NEEDS REVIEW')

def selected(E):
    extra={i:v for i,v in E.items() if v['kind'] not in ('stage','skeleton',PR.TRACK)}
    raw,pins,ids=PR.selected(extra)
    sti,stage=PR.REC.pick(E,('stage',),('stage-1',));ti,track=PR.REC.pick(E,(PR.TRACK,),(P.VERSION,))
    need({x['id'] for x in E[ti]['parents'] if x['id'] in ids.values()}==set(ids.values()),'transport lacks exact selected source roles')
    need(sti in {x['id'] for x in E[ids['motion']]['parents']},'motion lacks exact selected stage')
    need(ids['plan'] in {x['id'] for x in E[sti]['parents']},'stage lacks exact selected source plan')
    rigs={};ri=[]
    for i,x in E.items():
        if x['kind']=='skeleton':
            data=W.read_json(E,i,{'skeleton'})[1];need(W.sha(data) not in rigs,'duplicate selected skeleton bytes');rigs[W.sha(data)]=data;ri.append(i)
    need(bool(ri),'missing actual selected skeleton role')
    out=derive(raw,pins,track,stage,rigs)
    out['selected']={i:PR.REC.pin(i,E) for i in sorted({sti,ti,*ri,*ids.values()})}
    return out

def build(E,diagnostic=False):
    need(diagnostic is True,'precipitation exposure is explicitly diagnostic; no physical approval')
    return {'precipitation-exposure.json':W.canon(selected(E))+b'\n'}
def gate(c):
    def line(rule,v,detail,units,kind='measured'):
        a=c.m.d['artifacts'][c.id]
        return dict(rule=rule,verdict=v,entity=c.id,shot='all',unit='item',units=units if v=='PASS' else [],missing_units=[] if v=='PASS' else units,observed=str(detail)[:500],expected='exact selected native precipitation/geometry exposure replay, no physical or art approval',evidence=dict(kind=kind,source='independent registered source, collector transport and actual native stage/skeleton geometry',checker='world/precipitation_exposure.py',checker_version=RULES,artifact=c.id,version=a['version'],fingerprint=a['fp'],sha256=a['sha256']))
    try:
        m,S=WG.snapshot(c);a=S[c.id][0];need(a['kind']==KIND and a.get('draft') is True,'exact diagnostic exposure kind')
        E={i:dict(path=p,kind=b['kind'],version=b['version'],fingerprint=b['fp'],sha256=b['sha256'],parents=b['parents'],draft=bool(b.get('draft')),draws=b.get('draws')) for q in a['parents'] for i in [q['id']] for b,p in [S[i]]}
        from gateset import Ctx
        spec_id=next(i for i,x in E.items() if x['kind']==PR.SPEC)
        sv=PR.spec_gate(Ctx(c.root,c.project,m.file(spec_id),m=m,id=spec_id))
        need(any(x['rule']=='PPT-01' and x['verdict']=='PASS' for x in sv) and not any(x['verdict']=='FAIL' for x in sv),'current precipitation specification source replay failed')
        d=selected(E);need(P.exact(d,WG.read(c.file)) and WG.snapshot(c)[1]==S,'stale or changed exposure record')
        need(a.get('shot') in (None,'all') and a.get('frames') in (None,[0,d['scope'][1]-1]),'foreign native exposure record clock')
        return [line('PPE-01','PASS','exact numerical envelope and native contact roster independently replayed; possible intersections retained',[c.id]),line('PPE-02','NEEDS REVIEW','; '.join(d['holds']),[c.id],'declared')]
    except (Exception,SystemExit) as e:return [line('PPE-01','FAIL',e,[c.id])]
REGISTRY=[dict(id=i,family='precipitation-exposure',purpose=p,applies_to=['studio'],inputs=[KIND,PR.TRACK,'stage-1','motion-3','skeleton-1'],unit='item',tolerance='bounded native sampled conservative envelope comparisons, exact selected source and current contact identity; no empirical wetness claim',tolerance_source='finite authored receiver and actual native rigid/capsule model',department='world',severity='blocking',checker='world/precipitation_exposure.py:gate',controls=['precipitation_exposure:test_two_actual_source_native'],faults=['precipitation_exposure:test_foreign_and_forged_scope']) for i,p in [('PPE-01','independent numerical exposure and native contact roster replay'),('PPE-02','possible interception, source material, wetness and actual weather remains held')]]
def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--inputs',required=True);p.add_argument('--output',required=True);p.add_argument('--diagnostic',action='store_true');a=p.parse_args()
    try:
        path,h,E=W.snapshot(a.inputs);out=build(E,a.diagnostic);W.fresh(path,h,E);W.atomic_output(Path(a.output),out)
    except (Exception,SystemExit) as e:print('REFUSED:',str(e)[:300]);return 2
    return 0
if __name__=='__main__':raise SystemExit(main())
