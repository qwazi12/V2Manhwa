"""Cross-check one exact native wind field against actual independent AIR inputs
and derived tracks. Numerical engineering proof, not measured real wind,
approved material/exposure, or independent rendered pixel proof.
"""
import json,math
from world import wind_adapter as W,motion3_air as A
from grey3d.motion3_clock import MotionClock
from studio import native_gates as N
from rendered import finding,on_record
RULES='wind-cross-record-2'
def need(ok,msg):
    if not ok:raise ValueError(msg)
def gate(c):
    def row(v,msg,kind='measured'):
        return finding('WIND-CROSS',v,msg,'exact registered native source, same full field used by AIR and actual model replay',entity=c.id,units=[c.id] if v=='PASS' else [],required=[c.id],unit='artifact',kind=kind,source='independent registered cross-system replay',checker=('world/wind_physical.py',RULES),artifact=on_record(c.m,c.id,c.file),fault='input' if v=='FAIL' else '')
    try:
        from world import source_proof as SP
        SP.require_local_scope(c.m,c.project,[c.id]);mi,_,M=N.one(c,'motion-3');wi,wp,_=N.one(c,'wind-1');_,_,pin=N.one(c,'wind-adapter-pin-1');_,_,contract=N.one(c,W.CONTRACT)
        actual=json.loads(c.file.read_text());p=pin['pin'];a=c.m.d['artifacts'][wi]
        # Source's internal self-label must be independently matched to the
        # actual registered artifact (not only repeated in pin and contract).
        need(p['source']['id']==wi and p['source']['version']==str(a['version']) and p['source']['sha256']==a['sha256'],'wind provenance names different registered source id/version/hash')
        f=W.adapt(M,wp.read_bytes(),p,contract);need(W.digest(actual)==W.digest(f),'wind field differs from exact adapter output')
        spec=N.one(c,A.INPUT,True);tracks=N.one(c,A.OUTPUT,True)
        if spec is None or tracks is None:return [row('NEEDS REVIEW','independent registered air spec and actual native tracks both required; no inferred physical proof','declared')]
        si,_,S=spec;ti,_,T=tracks;types=c.m.d['artifacts'];need(types[mi]['kind']=='motion' and types[si]['kind']=='air-spec' and types[ti]['kind']=='air-tracks','wrong typed AIR inputs')
        need({mi,si}<=set(x['id'] for x in types[ti]['parents']),'AIR tracks lack actual current spec and motion lineage')
        C=MotionClock.from_motion(M)
        def velocities(field):
            rows=field.get('samples');C.require_ticks(rows);out=[]
            for i,x in enumerate(rows):
                v=x.get('velocity_mps');need(type(v) is list and len(v)==3 and all(type(y) in (int,float) and math.isfinite(y) for y in v),'invalid native wind vector')
                out.append(tuple(v))
            return out
        v,w=velocities(actual),velocities(S['field']);need(all(math.hypot(*(a-b for a,b in zip(x,y)))<=W.RAMP_TOL*max(1.,math.hypot(*x)) for x,y in zip(v,w)),'AIR used different native wind samples beyond finite-vector engineering tolerance')
        res=A.check(M,S,T);bad=[x for x in res if x['verdict']!='PASS'];need(not bad,'AIR deterministic numerical replay not clear: '+str(bad[:2]))
        F=[row('PASS',f'{C.samples_n} exact native wind samples shared by actual registered AIR model; {len(T["tracks"])} responsive entity tracks replayed')]
        from world import air_model_qualification as AQ
        from finish import production_cels as PC
        model=[x['id'] for x in types[ti]['parents'] if types[x['id']]['kind']==AQ.KIND]
        if model and types[c.id].get('draft') is False and types[ti].get('draft') is False:
            from gateset import Ctx
            from world import source_proof as SP,approved_wind as AW
            try:
                m,rec,a,pth=SP.assert_live(c)
                AW.field_replay(c,m,rec,a,pth)
                tc=Ctx(c.root,c.project,rec[ti][0],m=m,id=ti)
                d=AQ.qualified_track(tc,m,PC.exact(m,tc,ti),rec[ti][1],rec[ti][0])
                need(d['scope']['field']['adapted_field_sha256']==AQ.digest(actual),'field differs from exact independently calibrated model')
                # Same exact registered predecessor source pins, not only
                # matching velocity samples in a different source artifact.
                ids={k:[x['id'] for x in a['parents'] if rec[x['id']][1]['kind']==v] for k,v in [('wind','wind-source'),('contract','wind-contract'),('pin','wind-pin')]}
                need(all(len(v)==1 and d['roles'][k]==PC.pin(rec[v[0]][1]) for k,v in ids.items()),'field calibration belongs to another wind source chain')
                q=row('PASS','exact independently documented calibrated wind/AIR model and numeric cross-check; actual measured wind, material forces and rendering remain separate')
                q['evidence']['model_calibration']=dict(sha256=d['calibration']['review_scope_sha256'],physical_instrument_verified=False,visual_verified=False);F.append(q)
                SP.unchanged(c,m,rec)
            except (PC.Hold,SP.Hold) as e:F.append(row('NEEDS REVIEW',str(e),'declared'))
        else:F.append(row('NEEDS REVIEW','source/material/exposure/physical force authority and independent final rendering unproved','declared'))
        return F
    except N.Missing as e:return [row('NEEDS REVIEW',str(e),'declared')]
    except (ValueError,KeyError,TypeError,AttributeError,OSError) as e:return [row('FAIL',str(e))]
REGISTRY=[dict(id='WIND-CROSS',family='world',purpose='one native wind field across actual AIR material tracks, no inferred force proof',applies_to=['studio'],inputs=['wind-1','wind-field','air-spec','air-tracks','motion-3'],unit='artifact',tolerance='exact velocity per native sample and deterministic AIR replay',tolerance_source='wind adapter and AIR numerical models',department='world',severity='blocking',checker='world/wind_physical.py',controls=['wind_physical:test_registered_shared_field'],faults=['wind_physical:test_registered_shared_field'])]
