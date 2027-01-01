"""Independent source-stage physical light qualification, before any render.

The author signs the candidate direction and source evidence, NOT the physics.
Only a separately enrolled instrument can attest the supplied radiometric
probes/material reflectance. Replay uses finite source geometry, not renderer
RGB, masks, derived light values or downstream optical proof. Actor-caster
and whole-picture shadow/occlusion remain distinct downstream obligations.
"""
from pathlib import Path
from types import MappingProxyType
from finish import production_cels as PC
from world import background_gate as G,background_plan as B
from render import environment_frame_plan as E,optical_physical_light as O,raster_provenance as RPV
RULES='environment-source-physical-light-1'
RULE='ELC-01'
WORKER='render/environment_light_calibration.py'
# Deliberately empty: existing subscriptions are not radiometric instruments.
# Future entries require independently reviewed immutable code and actual
# calibration receipt verification, not a supplied capability ID or magic text.
ENROLLED=MappingProxyType({})
MAX_TICKS=150000
MAX_GEOMETRY=20000
MAX_UNITS=20000
need=PC.need
wait=PC.wait

def packet_shape(p):
    PC.keys(p,'format capability samples instrument_receipt','independent source calibration')
    need(p['format']==RULES and isinstance(p['capability'],str) and p['capability'] and isinstance(p['samples'],list) and 0<len(p['samples'])<=MAX_UNITS,'wrong independent light packet format/scope')
    need(isinstance(p['instrument_receipt'],dict),'independent instrument receipt required')
    for x in p['samples']:
        PC.keys(x,'location state geometry_sha256 light materials receivers','independent source light sample')
        need(all(isinstance(x[k],str) and x[k] for k in ('location','state')) and PC.hx(x['geometry_sha256']) and isinstance(x['materials'],dict) and isinstance(x['receivers'],dict),'incomplete independent source sample')
    return p

def geometry_pin(g):
    return B.digest({k:dict(world=v['world'].tolist(),normal=v['normal'].tolist(),object=v['object'],role=v['role']) for k,v in sorted(g.items())})

def expected_scope(L,states):
    """Exact source state and unique finite geometry across *all* native ticks.
    Repeat identical static geometry only once; no camera-visible-only sample.
    """
    out={};n=0
    for loc,data in sorted(L.locations.items()):
        n+=len(data['states'])
        wait(n<=MAX_TICKS,'native source lighting exceeds bounded independent calibration replay')
        for i,src in enumerate(data['states']):
            key=(loc,src['id']);wait(key in states,'missing authored light state in complete native source timeline')
            state=states[key];g=L.geometry(loc,i);wait(0<len(g)<=MAX_GEOMETRY,'finite source receiver geometry unavailable or too large')
            wait(not any(r['location']==loc and not any(a['object']==k for a in g.values()) for k,r in L.roles.items()),'world object lacks finite calibrated caster surface')
            need(set(state['casters'])==set(g),'authored material roster differs from current finite geometry')
            wait(all(x['opacity']=='opaque' for x in state['casters'].values()),'unknown or nonopaque source caster material requires different physical calibration')
            need(set(state['receivers'])<=set(g) and bool(state['receivers']),'missing finite source receiver')
            scope=(*key,geometry_pin(g))
            if scope not in out:
                wait(len(out)<MAX_UNITS,'too many independent source geometry calibration units')
                out[scope]=(state,g)
    need(set(states)=={k[:2] for k in out},'foreign authored lighting state')
    return out

def replay(L,states,packet,source_pin):
    p=packet_shape(packet);want=expected_scope(L,states);seen={}
    for row in p['samples']:
        k=(row['location'],row['state'],row['geometry_sha256'])
        need(k in want and k not in seen,'foreign or duplicate physical source geometry sample')
        state,g=want[k]
        # Materials bound to exact current layout and surface, not arbitrary
        # named color or RGB. OPL also checks energy/transmission bounds.
        src={sid:dict(material=L.mat[sid],surface=sid,layout=source_pin,geometry_sha256=k[2]) for sid in g}
        seen[k]=O.assess(row['light'],row['materials'],row['receivers'],g,{},state['receivers'],src,state['toward_world'])
    wait(set(seen)==set(want),'independent calibration missing source light state/geometry sample')
    return dict(samples=len(seen),receiver_samples=sum(len(v) for v in seen.values()),scope_sha256=B.digest([list(k) for k in sorted(seen)]))

def verify_instrument(m,d,summary):
    p=d['physical'];enrolled=ENROLLED.get(p['capability'])
    wait(enrolled is not None,'independent source radiometric/material calibration instrument not enrolled')
    # Enrollment is implementation-owned, never input-provided. A future
    # verifier must authenticate actual receipts and independent acquisition.
    result=enrolled(m,d,p['instrument_receipt'])
    want=dict(project=m.project,layout=d['layout'],sources=d['sources'],samples_sha256=B.digest(p['samples']),scope_sha256=summary['scope_sha256'])
    need(isinstance(result,dict) and set(result)=={'facts','principal','key_id','verified'} and result['verified'] is True and result['facts']==want,'unverified or foreign instrument measurement receipt')
    for role in ('owner','reviewer'):
        need(result['principal']!=d[role]['signer'] and result['key_id']!=d[role]['key_id'],'instrument must be independent of author/owner/reviewer')
    return result

def finding(c,v,msg):
    a=c.m.d['artifacts'][c.id]
    return [dict(rule=RULE,verdict=v,entity=c.id,shot='all',frames=None,unit='item',units=[c.id] if v=='PASS' else [],missing=[] if v=='PASS' else [c.id],observed=msg,expected='independent calibrated source light/receiver/material replay only; no actor shadow or final-picture approval',evidence=dict(kind='declared' if v=='NEEDS REVIEW' else 'measured',checker=WORKER,checker_version=RULES,artifact=c.id,version=a['version'],fingerprint=a['fp'],sha256=a['sha256']))]
def gate(c):
    try:
        m=G.Manifest(c.m.path,project=c.m.project,trust=c.m.trust);rec=G.closure(m,c.id,G.declared_paths(c));p,a=rec[c.id]
        need(a['kind']==E.LIGHT and not a.get('draft') and p==Path(c.file).resolve() and all(c.m.d['artifacts'].get(j)==b for j,(_,b) in rec.items()),'wrong/stale light-design calibration artifact')
        ids=G.direct(a,rec,'background-layout');need(len(ids)==1,'exact selected layout required');lid=ids[0]
        from world import background_contracts as BC
        lp,la=rec[lid];ids,data=BC.geometry(rec,la);L,_=BC.layout_data(rec,la,lp,ids,data)
        states=E.checked_light(c,m,rec,lid,c.id,L);d=RPV.jd(rec,c.id)
        from render import native_light_authoring as NL
        wait(d.get('format') in (E.LIGHT+'-2',NL.FORMAT) and isinstance(d.get('physical'),dict),'author light direction alone is not independently calibrated physical light')
        summary=replay(L,states,d['physical'],E.pin(la));verify_instrument(m,d,summary)
        need(G.closure(G.Manifest(m.path,project=m.project,trust=m.trust),c.id,G.declared_paths(c))==rec,'source/calibration evidence changed during replay')
        return finding(c,'PASS',f"{summary['samples']} independent source state/geometry calibrations, {summary['receiver_samples']} receiver probes; actor/full frame separate")
    except (PC.Hold,RPV.Hold) as e:return finding(c,'NEEDS REVIEW',str(e)[:300])
    except (Exception,SystemExit) as e:return finding(c,'FAIL',str(e)[:300])
REGISTRY=[dict(id=RULE,token='RULE',family='world',department='lighting',purpose='independent source-stage calibrated directional light, receiver and material evidence',applies_to=['studio','environment'],checker=WORKER+':finding',inputs=[E.LIGHT,'background-layout','world-source-evidence'],unit='item',tolerance='exact native source scope; six opposed calibrated probes; opaque material energy and finite receiver irradiance/radiance bounds',tolerance_source='independently enrolled instrument and finite source geometry; no renderer measurements',severity='blocking',controls=['environment_light_calibration:test_two_numerical_source_worlds'],no_control_reason='actual independently enrolled source light instrument and calibrated permitted material absent',faults=['environment_light_calibration:test_missing_and_duplicate_geometry','environment_light_calibration:test_false_probe_and_material','environment_light_calibration:test_no_instrument_or_author_only'])]
