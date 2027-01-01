"""Independent native effect material provenance and calibration obligation.

The existing AIR and weather solvers own exact kinematics. This gate joins
each effect to current independently reviewed world material/source fields,
not actor capsules, a material-name string, or rendered pixels. A signed
author engineering model is not a measured physical material calibration.
Diagnostic work remains diagnostic and cannot satisfy production visuals.
"""
from pathlib import Path
from types import MappingProxyType
from finish import native_effect_work as NW,production_cels as PC
from world import source_proof as WSP,background_gate as G,background_plan as B,precipitation_record as PR,precipitation as PREC,wind_worker as WW
from render import raster_provenance as RPV
from motion import worker as MW
RULES='native-effect-material-1';WORKER='finish/native_effect_material.py'
PROVENANCE='NEM-01';CALIBRATION='NEM-02'
# No independently calibrated physical material instrument/evidence adapter
# has been validated/enrolled; signed source claims may not enroll one.
CALIBRATIONS=MappingProxyType({})
need=PC.need
PHYSICAL={'tether':{'mass_kg','drag_kg_s','length_m','rest_world','stiffness_N_m','damping_kg_s','initial_tip_offset_m','initial_tip_velocity_mps','exposure','anchor'},
          'free':{'mass_kg','drag_kg_s','initial_position_m','initial_velocity_mps','settle_surface','exposure'},
          'rigid':{'position_m'}}
# Explicit material properties owed to independently calibrated material
# evidence. Native positions/velocity/attachment/direction are motion
# obligations, not material measurements.
MEASURED={'tether':['mass_kg','drag_kg_s','length_m','stiffness_N_m','damping_kg_s'],
          'free':['mass_kg','drag_kg_s'],'rigid':[]}
WEATHER_FIELDS=['drop.material','drop.material_source','drop.representative_mass_kg','drop.drag_kg_s','receiver_material.name','receiver_material.source','receiver_material.model','emitter.bounds_xz_m','emitter.height_above_receiver_m','emitter.initial_velocity_mps','schedule.rate_kg_m2_s']

def indexed(rows,label):
    need(isinstance(rows,list) and all(isinstance(x,dict) and isinstance(x.get('id'),str) and x['id'] for x in rows),'invalid '+label+' identity roster')
    out={x['id']:(i,x) for i,x in enumerate(rows)}
    need(len(out)==len(rows),'duplicate '+label+' entity');return out

def exact_claim(path,value,expected,claims,i,*,require_current=True):
    row=claims.get(path);want=expected.get(path);PC.wait(row is not None and want is not None,'missing exact independent material field '+path)
    need(row['path']==path and row['scope']==want['scope'] and row['value_sha256']==want['value_sha256']==WSP.digest(value),'changed current independently reviewed material field '+path)
    if require_current:need(row['scope'][0]<=i<=row['scope'][1],'material claim from different native source scope '+path)
    need(row['relation'] in ('source-quote','panel-description','approved-design','engineering-assumption','artifact-hash'),'unsupported material evidence relation')
    ref=row['evidence']['artifact'];need(isinstance(ref,dict) and set(ref)=={'id','kind','version','fp','sha256'} and PC.hx(ref['sha256']) and PC.hx(ref['fp']),'invalid exact material evidence pin')
    return row

def air_materials(world,roster,spec,tracks,work,ledger,expected,i):
    """Pure exact per-entity join after actual WSP independent source
    verification. No claim of calibration or visual appearance follows from
    these field comparisons; authored assumptions remain labelled."""
    need(world['format']=='world-directives-1' and roster['format']=='air-roster-1' and spec['format']=='motion3-air-1' and type(i) is int and i>=0 and work['i']==i,'foreign current AIR source/clock')
    air=world['air'];scope=indexed(air['scope'],'world material scope');entries=indexed(air['entities'],'world source effect');rs=indexed(roster['entities'],'native AIR roster');ss=indexed(spec['entities'],'AIR spec');ts=indexed(tracks['tracks'],'AIR native tracks');ws=indexed(work['orders'],'effect work')
    need(set(scope)==set(entries)==set(rs)==set(ss)==set(ts)==set(ws) and bool(scope),'missing/foreign exact native material entity')
    need(spec['gravity_mps2']==air['gravity_mps2'] and spec['field']==air['field'],'native wind/gravity source differs from exact approved world')
    claims={r['path']:r for r in ledger['claims']};need(len(claims)==len(ledger['claims']),'duplicate independent material field claim')
    out={}
    for eid in sorted(scope):
        si,s=scope[eid];ei,e=entries[eid];r=rs[eid][1];a=ss[eid][1];t=ts[eid][1];w=ws[eid][1]
        need(PC.same(a,e) and all(s.get(k)==e.get(k) for k in ('kind','mode','anchor')) and e.get('material_source')==s['source'],'native derived material source/geometry differs from exact world field')
        need(r==dict(id=eid,kind=s['kind'],mode=s['mode'],anchor=s.get('anchor'),source=s['source'],source_sha256=s['source_sha256']),'native AIR roster material identity/hash differs')
        mode=e['mode'];need(mode in PHYSICAL and PHYSICAL[mode]<=set(e),'unsupported/incomplete exact source material model')
        need((t['kind'],t['mode'],t['provenance']['material_source'])==(e['kind'],mode,e['material_source']) and w['kind']==e['kind'] and w['source']==t['provenance'],'foreign effect material track/work identity')
        z=t['samples'][i];need(z['i']==i and w['state']==z['state'],'effect material track from different native tick')
        if mode=='rigid':need(w['status']=='RIGID_NOT_EFFECT','rigid world material cannot be emitted as particles')
        else:
            need(w['mode']==mode and w['points_m']==z['points_m'] and w['velocities_mps']==z['velocities_mps'],'material/kinematics or frame work differs')
            if mode=='tether':need(w['attachment']==t['provenance']['anchor']==e['anchor'],'source clothing/hair tether belongs to different actor/joint')
            else:need(w['settle_surface']==e['settle_surface']==t['provenance']['settle_surface'],'source settling material receiver differs')
        # The material hash is the existing independent WSP asset claim,
        # not a free source-note string. Its exact ID/version/fingerprint
        # are checked again by the registered wrapper.
        path=f'/air/scope/{si}/source_sha256';q=exact_claim(path,s['source_sha256'],expected,claims,i)
        need(q['relation']=='artifact-hash' and q['evidence']['artifact']['sha256']==s['source_sha256'],'wrong independent exact material asset hash')
        epath=f'/air/entities/{ei}';spath=f'/air/scope/{si}'
        fields={}
        for path0,want in expected.items():
            if not (path0.startswith(epath+'/') or path0.startswith(spath+'/')):continue
            value=WSP.pointer(world,path0);row=exact_claim(path0,value,expected,claims,i,require_current=False)
            if want['scope'][0]<=i<=want['scope'][1]:
                fields[path0]=dict(relation=row['relation'],value_sha256=row['value_sha256'],scope=row['scope'],evidence=row['evidence']['artifact'])
        need(fields,'missing current per-entity source field obligations')
        for prop in PHYSICAL[mode]|{'material_source','id','kind','mode'}:
            # Nested exposure/attachment properties use scoped leaf claims.
            prefix=epath+'/'+prop;PC.wait(any(p==prefix or p.startswith(prefix+'/') for p in fields),'current material field absent '+prop)
        out[eid]=dict(kind=e['kind'],mode=mode,source=e['material_source'],source_asset=q['evidence']['artifact'],material_claim=q['path'],fields=fields,
                     calibration_required={k:e[k] for k in MEASURED[mode]},physical_authority='SOURCE_AUTHORED_MODEL_NOT_MEASURED' if mode!='rigid' else 'RIGID_NOT_EFFECT',
                     attachment=e.get('anchor'),native_i=i)
    return out

def weather_material(spec,transport,work,source_obligations,i):
    """Source event/weighted parcel identity and exact authored receiver/drop
    fields. This is NOT measured real droplets, actual runoff or wetness."""
    need(spec['format']=='precipitation-spec-1' and spec['authority']=='AUTHOR_INFERRED_CANDIDATE' and transport['format']==PREC.VERSION and transport['diagnostic_only'] is True,'foreign precipitation authority or source material')
    row=transport['rows'][i];need(row['i']==i and work['i']==i,'foreign exact weather material native clock')
    w=work['precipitation'];PC.wait(w is not None,'weather source material without exact authored transport')
    need(w['source_event_schedule']==transport['event_schedule'],'weather source event schedule changed')
    need(w['collector_surface']==spec['receiver_surface']==transport['receiver_surface'] and w['outlet_m']==transport['outlet_m'] and w['state']=={k:v for k,v in row.items() if k!='particles'},'receiver/drop state or source transport changed')
    events={x['event']:x for x in transport['event_schedule']};need(len(events)==len(transport['event_schedule']) and {x['event'] for x in spec['schedule']}==set(events),'missing/foreign source weather material events')
    required={x['event'] for x in source_obligations if x['field'] in ('precipitation','residual_water')}
    need(required<=set(events),'missing exact source rain/runoff material event')
    births={x['id']:x for x in transport['births']};need(len(births)==len(transport['births']),'duplicate weighted precipitation parcel')
    source_rows=indexed(row['particles'],'transport parcel');work_rows=indexed(w['weighted_parcels'],'work parcel');need(set(source_rows)==set(work_rows),'omitted/invented weather material parcel')
    for k,(_,p) in source_rows.items():
        q=work_rows[k][1];b=births.get(k);need(b is not None and q['born_i']==b['born_i']<=i and q['source_event']==b['source_event'] in events and events[b['source_event']]['verb']=='rain' and q['mass_kg']==p['mass_kg']==b['mass_kg'] and all(q[x]==v for x,v in p.items()),'weather parcel material/source event identity differs')
    need(spec['drop']['material']=='liquid-water' and spec['drop']['material_source'] and spec['receiver_material']['source'] and spec['receiver_material']['name'],'missing explicit authored weather/receiver material')
    return dict(native_i=i,source_events=sorted(events),receiver=spec['receiver_surface'],drop=spec['drop'],receiver_material=spec['receiver_material'],emitter=spec['emitter'],drain=spec['drain'],weighted_parcels=len(work_rows),calibration_required=WEATHER_FIELDS,physical_authority='AUTHOR_MODELED_WATER_NOT_MEASURED')

def one(rec,ids,kind):
    k=[x for x in ids if rec[x][1]['kind']==kind];PC.wait(len(k)==1,'missing exact selected '+kind);return k[0]

def current_source_witness(m,rec,j,gate):
    """Only the current in-process WSP source-provenance finding qualifies;
    do not waive its distinct physical REVIEW or any FAIL."""
    from gateset import witness_rows
    from policy import POLICY
    a=rec[j][1];rv=POLICY['gates'][a['kind']][gate];rows=witness_rows(m,j,a['version'],a['fp'],gate,rv)
    PC.wait(rows is not None,'current exact independent source material witness missing '+a['kind'])
    need(not any(x['verdict']=='FAIL' for x in rows),'independent source material evidence failed')
    PC.wait(any(x['rule']=='WSP-01' and x['verdict']=='PASS' for x in rows),'independent source/material claim remains unresolved '+a['kind'])
    return rows

def derive(c):
    from gateset import Ctx
    m=G.Manifest(c.m.path,project=c.m.project,trust=c.m.trust);rec=G.closure(m,c.id,G.declared_paths(c));p,a=rec[c.id]
    need(a['kind']==NW.KIND and a['draft'] is True and p==Path(c.file).resolve() and all(c.m.d['artifacts'].get(x)==b for x,(_,b) in rec.items()),'stale/non-diagnostic native effect work')
    rows=[(s,o) for s in c.project['stages'] for o in s.get('makes',[]) if o['id']==c.id]
    need(len(rows)==1 and rows[0][0].get('run')==['{py}','finish/native_effect_work.py',NW.KIND] and rows[0][0].get('diagnostic') is True,'foreign native effect work producer')
    o=NW.declaration(rows[0][1]);need(a['frames']==o['frames'] and a['shot']==o['shot'],'foreign registered effect work native scope')
    ids=PC.selected(a);guards=PC.guarded(a);need([rec[x][1]['kind'] for x in ids] in NW.ROLE_SETS,'foreign selected effect work inputs')
    work=NW.derive(m,c.root,c.project,ids,guards,str(o['fps']),o['shot'],o['frames'][0]);need(PC.same(work,RPV.jd(rec,c.id)),'registered native effect work differs from independent replay')
    need(not any(x.get('verdict')=='FAIL' for x in work['source_findings']),'contradictory native source-effect material/state evidence')
    ai,ti,wi=ids[2:5];ap=PC.selected(rec[ai][1]);ri=one(rec,ap,'air-roster');di=one(rec,ap,'world-directives')
    need(di in PC.selected(rec[ri][1]) and {ai,ri}<=set(PC.selected(rec[ti][1])),'AIR source material lacks exact selected typed world/roster/track ancestry')
    li=one(rec,PC.selected(rec[di][1]),WSP.KIND)
    for j,gate in [(di,'source-proof'),(ri,'material-proof'),(ai,'material-proof'),(wi,'source-proof'),(li,'source-evidence')]:
        current_source_witness(m,rec,j,gate)
    # Independent WSP source replay verifies literal field/source span,
    # signer scope, reader horizon and exact original source material.
    child=lambda x:Ctx(c.root,c.project,rec[x][0],m=m,id=x)
    source=WSP.ledger_inspect(child(li));PC.wait(not source['missing'],'current independent source ledger material fields unresolved')
    ledger=source['ledger'];world=RPV.jd(rec,di)
    need(ledger['raw']['id'] in PC.selected(rec[di][1]) and ledger['raw']['sha256']==rec[di][1]['sha256'],'world directives are not exact reviewed original')
    air=air_materials(world,RPV.jd(rec,ri),RPV.jd(rec,ai),RPV.jd(rec,ti),work,ledger,source['expected'],o['frames'][0])
    for r in air.values():
        for ref in [r['source_asset'],*[x['evidence'] for x in r['fields'].values()]]:
            j=ref['id'];need(j in PC.selected(rec[li][1]) and j in rec and ref==PC.pin(rec[j][1]) and not rec[j][1]['draft'],'foreign/stale/future/non-selected material evidence')
    weather=None;pending=[];missing=[]
    if len(ids)>=7:
        _,_,raw,pins=PR.context(child(ids[6]),PR.TRACK)
        transport=RPV.jd(rec,ids[6]);need(PREC.verify(raw,pins,transport)=='NEEDS REVIEW','weather material transport differs from exact independent native replay')
        import json
        spec=json.loads(raw['spec']);weather=weather_material(spec,transport,work,work['source_obligations'],o['frames'][0])
        pending.append('weather authored drop/receiver/emitter/runoff material source not independently registered or calibrated; exact event/parcel model only');missing.append('weather')
    elif any(x['field'] in ('precipitation','residual_water') for x in work['source_obligations']):pending.append('source rain/runoff material without exact authored native transport');missing.append('weather')
    nonrigid=[k for k,r in air.items() if r['calibration_required']]
    if nonrigid:pending.append('independently measured per-entity mass/drag/tether material properties not enrolled; approved source engineering model only');missing.extend(nonrigid)
    need(G.closure(G.Manifest(m.path,project=m.project,trust=m.trust),c.id,G.declared_paths(c))==rec,'native material proof source changed')
    return dict(air=air,weather=weather,pending=pending,uncalibrated_units=sorted(set(missing)),ledger=PC.pin(rec[li][1]),authority='INDEPENDENT_SOURCE_MODEL_PROVENANCE_ONLY',production_eligible=False)

def finding(c,r,v,msg,units,obs=None):
    a=c.m.d['artifacts'][c.id]
    return dict(rule=r,verdict=v,entity=c.id,shot=a.get('shot') or 'all',frames=a.get('frames'),unit='environment-frame',units=units if v=='PASS' else [],missing=[] if v=='PASS' else units,observed=str(msg)[:400],expected='exact independently reviewed source material fields, no inferred measured physical or visual authority',evidence=dict(kind='declared' if v=='NEEDS REVIEW' else 'measured',checker=WORKER,checker_version=RULES,artifact=c.id,version=a['version'],fingerprint=a['fp'],sha256=a['sha256'],**({'source_model_sha256':B.digest(obs)} if obs is not None else {})))

def gate(c):
    try:
        d=derive(c);units=sorted(d['air'])
        out=[finding(c,PROVENANCE,'PASS',f'{len(d["air"])} independent current AIR source material field sets; authored physical model only',units,d)]
        if d['pending']:out.append(finding(c,CALIBRATION,'NEEDS REVIEW','; '.join(d['pending']),d['uncalibrated_units'],d))
        else:out.append(finding(c,CALIBRATION,'PASS','exact rigid non-effect source material only; no physical effect calibration claimed',units,d))
        return out
    except (PC.Hold,WSP.Hold) as e:return [finding(c,PROVENANCE,'NEEDS REVIEW',e,[c.id])]
    except (Exception,SystemExit) as e:return [finding(c,PROVENANCE,'FAIL',e,[c.id])]

REGISTRY=[
 dict(id=PROVENANCE,token='PROVENANCE',family='world',department='effects',purpose='exact independently reviewed native AIR/material fields and precipitation source identity',applies_to=['environment','material','character','frame'],checker=WORKER+':gate',inputs=[NW.KIND,'world-source-evidence','air-roster','air-spec','air-tracks',PR.TRACK],unit='environment-frame',tolerance='exact per-entity source fields, current source/clock/identity and approved model provenance',tolerance_source='independent WSP field claims and native AIR/weather replay',severity='blocking',controls=['native_effect_material:test_two_unrelated_models'],faults=['native_effect_material:test_changed_material','native_effect_material:test_wrong_weather_source']),
 dict(id=CALIBRATION,token='CALIBRATION',family='world',department='effects',purpose='source-authored parameter fields are not independently measured material physics or source silhouette',applies_to=['material','frame'],checker=WORKER+':gate',inputs=[NW.KIND,'world-source-evidence'],unit='environment-frame',tolerance='actual calibrated material evidence required for physical response, no source-provenance substitution',tolerance_source='independent calibrated material/receiver measurements, unavailable currently',severity='blocking',controls=[],note='No independently measured live material calibration enrolled',faults=['native_effect_material:test_calibration_not_enrolled','native_effect_material:test_missing_registered'])]

