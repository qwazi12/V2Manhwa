"""Independent pre-render prop continuity admission, never film/pixel approval.

Recompute the existing PCW numeric analysis from *current approved* roles.
The diagnostic PCW artifact is deliberately not an ancestor. Source design,
measured material/geometry and separately signed physical review are required;
a synthetic calibration or merely signed incomplete evidence cannot pass.
Only stationary rest and bounded upright straight transport are implemented.
"""
import json,math,sys
from pathlib import Path
import numpy as np
ROOT=Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT),str(ROOT/'studio'),str(ROOT/'character')]
from world import prop_continuity as PC,source_fixed_support as SFS,source_proof as SP,prop_transport as PT,background_gate as G
from finish import cel_on_record as CEL
from manifest import Manifest,guard,Blocked,dependency_refs
from studio import signer as SG

KIND='prop-continuity-production';FORMAT=KIND+'-2';RULES='prop-production-2'
FIELDS={'format','project_identity','roles','measurements','art','author','author_statement','approval'}
PRIVATE_FIELDS=FIELDS|{'source_event','source_scope_sha256'}
MEAS='prop-calibration-evidence-1';OBS='prop-measurement-observation-1'
ROLES={'plan':'plan-2','stage':'stage','motion':'motion','camera':'camera','actor_plan':'actor-state-plan','actor_tracks':'actor-state-tracks','visibility':'actor-visibility','air_roster':'air-roster','air_spec':'air-spec','air_tracks':'air-tracks','directives':'world-directives'}
class Invalid(ValueError):pass
class Hold(Invalid):pass
def need(v,msg):
    if not v:raise Invalid(msg)
def wait(v,msg):
    if not v:raise Hold(msg)
def pin(a):return CEL.pin(a)
def same(a,b):return CEL.same(a,b)
def digest(a):return CEL.digest(a)
def named(rows,label):return PC.ACT.ids(rows,label)

def static_geometry(M,S):
    objects=named(M['objects'],'native objects');out={}
    for f in S['surfaces']:
        # Only exact finite planar native world geometry is accepted here.
        o=objects[f['object']];need(o['static'],'movable object represented as support world')
        V,n=PC.B.polygon(f['local'],f['id']);R,p=PC.transform(o,0)
        out[f['id']]=(V@R.T+p,R@n,f)
    return objects,out

def sweep_axis(V,route,static,siblings):
    """Conservative closed AABB over monotone analytic translation segments.
    A positive clearance proof is valid; potential intersection stays HOLD.
    No unknown angular orbit, interpolation, or world solid thickness assumed.
    Exact upward support base contact may occur without penetration.
    """
    for a,b in zip(route,route[1:]):
        lo=V.min(0)+np.minimum(a,b);hi=V.max(0)+np.maximum(a,b)
        for sid,(poly,n,f) in static.items():
            if n[1] < .999999:
                # Nonhorizontal surfaces: only disjoint AABB proves clearance.
                if np.any(hi<poly.min(0)-PC.EPS) or np.any(lo>poly.max(0)+PC.EPS):continue
                raise Hold('swept interval near nonhorizontal world surface '+sid)
            if np.any(hi[[0,2]]<poly.min(0)[[0,2]]-PC.EPS) or np.any(lo[[0,2]]>poly.max(0)[[0,2]]+PC.EPS):continue
            y=poly[0,1]
            if lo[1]>=y-PC.EPS or hi[1]<y-PC.EPS:continue
            raise Hold('swept volume may cross world support '+sid)
        for pid,(slo,shi) in siblings.items():
            if not (np.any(hi<=slo+PC.EPS) or np.any(lo>=shi-PC.EPS)):
                raise Hold('swept volume may overlap prop '+pid)

def prop_geometry(P,S,M,numeric):
    """Independently derive exact per-prop supported path classification.
    Native grip/timing is inherited only from PCW and exact transport replay;
    source-calibrated forces are checked by existing actual support gate.
    """
    need(numeric['samples_n']==PC.ACT.MotionClock.from_motion(M).samples_n,'wrong numeric receipt clock')
    wait(numeric['scope']['camera_measured'] and not numeric['unknown_world_geometry'],'missing native camera or fixed geometry')
    roles=SFS.derive(P,S);props=named(S['things'],'stage props');objs,static=static_geometry(M,S)
    SFS.verify_native_supports(S,M,roles)
    result={};solids={};bounds={}
    for pid,t in props.items():
        wait(t.get('material') not in (None,'not stated','unknown') and t['mass'].get('value') is not None and t.get('material_source') is not None,'unmeasured prop mass/material '+pid)
        need(PC.ST.prop_material(t['material_source'])['id']==t['material'],'source material identity changed')
        o=objs[pid];faces=[x for x in M['surfaces'] if x['object']==pid]
        V,F=PC.hull_shape(t,faces)
        solids[pid]=(V,F,faces)
        if not o['static'] and len(o['transforms'])!=numeric['samples_n']:raise Invalid('missing native prop path '+pid)
        allpts=np.concatenate([V@PC.B.rot(q['q']).T+np.asarray(q['p']) for q in o['transforms']])
        bounds[pid]=(allpts.min(0),allpts.max(0))
    for pid,t in props.items():
        q=numeric['props'][pid];sc=numeric['scope']['props'][pid];o=objs[pid];V,F,faces=solids[pid]
        wait(sc['source_anchor'] is not None,'unobserved source prop '+pid)
        wait(not any(q[k] for k in ('free','unknown_support','shared_grip','rotation_review')),'unsupported native prop rest/contact/transfer '+pid)
        start=o['transforms'][0];shape=digest([dict(id=f['id'],local=f['local'],material=f.get('material')) for f in sorted(faces,key=lambda x:x['id'])])
        exact=dict(id=pid,source_anchor=sc['source_anchor'],shape=t['shape'],material=t['material'],mass_kg=t['mass']['value'],geometry_sha256=shape,
            material_source=t['material_source'],scope=[0,numeric['samples_n']-1],support_surfaces=sorted({s for x in sc['segments'] for s in x['measured_supports']}),transport=None)
        wait(exact['support_surfaces'],'no finite measured prop support '+pid)
        # Non-canonical holds stay unwaivable. The first two are intentionally
        # broad diagnostic placeholders; following scope logic supplies the
        # actual material/continuous evidence, final pixels stay separate.
        allowed=('independently approved original prop design/source material, hidden geometry and actual visual/contact evidence missing',
                 'native sample geometry does not establish swept collision, load or contact force',
                 'ownership/mode transition needs independent actual contact/force and visible performance evidence')
        wait(all(x['reason'] in allowed for x in sc['holds']),'unresolved native prop constraint '+pid+': '+str([x['reason'] for x in sc['holds'] if x['reason'] not in allowed])[:150])
        if q['attached']==0:
            need(q['rest']==numeric['samples_n'] and all(same(t0,start) for t0 in o['transforms']),'stationary prop transform drift')
            R,p=PC.transform(o,0);VV=V@R.T+p;route=[np.zeros(3),np.zeros(3)]
            sweep_axis(VV,route,static,{k:v for k,v in bounds.items() if k!=pid})
            exact['mode']='STATIONARY_REST'
        else:
            grips=[x for x in M.get('supported_grips',{}).values() if x.get('object')==pid]
            wait(len(grips)==1 and grips[0].get('transport'),'only exact supported straight transport currently implemented')
            g=grips[0];tr=g['transport'];rel=g['support'].get('source_relation',{})
            wait(rel.get('format')=='supported-lift-source-1' and tr.get('format')==PT.FORMAT and 'angular' not in tr,'unsupported rotational/shared transport')
            wait(tr['calibration']['evidence']['kind']=='calibration','synthetic transport calibration is not production')
            need(all(same(x['q'],start['q']) for x in o['transforms']) and same(start['q'],[1,0,0,0]),'straight transport rotates')
            C=PC.ACT.MotionClock.from_motion(M)
            trace=PT.trajectory(C,tr['source_m'],tr['destination_m'],tr['lift_height_m'],tr['phases'],t['mass']['value'],route=tr.get('route'))
            need(np.max(abs(np.asarray([x['p'] for x in o['transforms']])-trace['pos']))<=3e-6,'actual native transport does not reproduce continuous analytic path')
            # Every phase is a straight monotone displacement (or constant).
            # The existing analytic planner defines the between-native-tick
            # curve; enclosing phase endpoint boxes prove swept-world clearance.
            knots=sorted({0,C.terminal_i,*[k for a in tr['phases'].values() for k in a]});route=[trace['pos'][k] for k in knots]
            sweep_axis(V,route,static,{k:v for k,v in bounds.items() if k!=pid})
            exact['mode']='UPRIGHT_STRAIGHT_TRANSPORT';exact['transport']=dict(calibration=tr['calibration'],source_relation=rel,hold=g['hold'],release=g['release'],phases=tr['phases'])
        result[pid]=exact
    return dict(scope=[0,numeric['samples_n']-1],props=result,fixed_source_supports=roles['fixed'],native_numeric_sha256=digest(numeric),
        final_visual_review_required=True,production_release=False)

def measurement(row,raw,raw_pin):
    """Exact independent calibration source values. Transport raw calibration
    excludes its self-referential evidence field; native CAL pins raw bytes."""
    need(isinstance(raw,dict) and set(raw)=={'format','prop','method','measured','geometry_sha256','material','mass_kg','shape','support_surfaces','transport_measurements','source_observations'} and raw['format']==MEAS,'invalid calibration source record')
    need(raw['prop']==row['id'] and raw['geometry_sha256']==row['geometry_sha256'] and same(raw['shape'],row['shape']) and raw['material']==row['material'] and raw['mass_kg']==row['mass_kg'] and same(raw['support_surfaces'],row['support_surfaces']),'material/metric measurement differs from native prop')
    wait(raw['measured'] is True and isinstance(raw['method'],str) and raw['method'].strip() and isinstance(raw['source_observations'],list) and raw['source_observations'],'actual independent material and geometry measurements missing')
    need(row['material_source']['sha256']==raw_pin['sha256'],'native material source pin differs from calibration bytes')
    if row['transport']:
        cal=row['transport']['calibration']
        need(cal['evidence']['kind']=='calibration' and cal['evidence']['sha256']==raw_pin['sha256'] and same(raw['transport_measurements'],{k:v for k,v in cal.items() if k!='evidence'}),'transport calibration raw bytes/values differ')
    else:need(raw['transport_measurements'] is None,'foreign transport calibration for static prop')

def observation(raw,observations):
    """A source quote or approved visual design is not a material
    measurement. Exact independent observations must cover actual typed
    calibration fields, with their measured value and units."""
    fields={'shape':('m',raw['shape']),'material':('material-id',raw['material']),'mass_kg':('kg',raw['mass_kg']),'geometry_sha256':('sha256',raw['geometry_sha256']),'support_surfaces':('surface-id-set',raw['support_surfaces'])}
    if raw['transport_measurements'] is not None:
        unit={'object_mass_kg':'kg','object_com_m':'m','holder_mass_kg':'kg','material_mu':'dimensionless','digit_normal_capacity_N':'N','ground_normal_capacity_N':'N','source_support_capacity_N':'N','destination_support_capacity_N':'N','geometry_sha256':'sha256','skeleton_sha256':'sha256'}
        for k,u in unit.items():fields['transport/'+k]=(u,raw['transport_measurements'][k])
    seen=set()
    for x in observations:
        need(isinstance(x,dict) and set(x)=={'format','prop','field','unit','measured_value','instrument','source_identity'} and x['format']==OBS and x['prop']==raw['prop'],'wrong independent measurement scope')
        k=x['field'];need(k in fields and k not in seen,'missing/duplicate/foreign actual measurement field')
        need(x['unit']==fields[k][0] and same(x['measured_value'],fields[k][1]),'independently measured value/units differ')
        need(isinstance(x['instrument'],str) and x['instrument'].strip() and isinstance(x['source_identity'],str) and x['source_identity'].strip(),'actual measuring method/source missing')
        seen.add(k)
    wait(seen==set(fields),'independent physical measurement fields incomplete')


def author_facts(doc,project,record):
    """An accountable author signs the exact evidence payload before review.
    The two signatures cannot sign each other recursively: only the reviewer
    signs the author's exact signed statement along with the payload.
    Private packets include the original event and source scope digest in
    both signed payloads. Original root packets keep their exact fields."""
    return SG.facts(action='author-prop-production-evidence',project=project,artifact=record['id'],version=record['version'],fingerprint=record['fp'],sha256=record['sha256'],gate='prop-production',rule_version=RULES,unit='prop',units=sorted(doc['measurements']),decision='authored-source-measurement-roster',evidence=digest({k:v for k,v in doc.items() if k not in ('author_statement','approval')}))

def facts(doc,project,record):
    return SG.facts(action='approve-prop-production-evidence',project=project,artifact=record['id'],version=record['version'],fingerprint=record['fp'],sha256=record['sha256'],gate='prop-production',rule_version=RULES,unit='prop',units=sorted(doc['measurements']),decision='production-native-continuity-reviewed',evidence=digest({k:v for k,v in doc.items() if k!='approval'}))

def verify_signers(doc,project,record,trust,ledger):
    """Two exact independently verifiable decisions. A free-text author,
    a reviewer signing with a different alias of the same key, or a copied
    prior author signature cannot satisfy separation of duties."""
    from character.common import signature_problem
    author=doc.get('author_statement');reviewer=doc.get('approval')
    wait(isinstance(author,dict),'missing signed accountable prop evidence author')
    wait(isinstance(reviewer,dict),'missing independent exact source/native physical reviewer')
    def checked(sig,f,label):
        need(set(sig)==set(SG.FORM)|{'sig'} and all(same(sig.get(k),v) for k,v in f.items() if k not in ('signer','key_id','event','time')),'stale/foreign '+label+' facts')
        need(not signature_problem(sig,'reviewer',trust,ledger),'invalid independently enrolled '+label+' signature')
        return SG.verify({k:v for k,v in sig.items() if k!='sig'},sig['sig'],trust,'reviewer')
    checked(author,author_facts(doc,project,record),'author')
    need(author['signer']==doc['author'],'signed author identity differs from declared author')
    role=checked(reviewer,facts(doc,project,record),'reviewer')
    need(role=='reviewer','independent enrolled reviewer required, owner alone not substitute')
    need(reviewer['signer']!=author['signer'] and reviewer['key_id']!=author['key_id'] and reviewer['event']!=author['event'],'self-authored calibration review or shared signing key')
    return True


def _review(c,m,rec,a,d):
    """Current exact native scope. Only the final consumer records the events."""
    from studio import typed_prop_intake as intake
    private=a['kind']==intake.KIND or any(rec[r['id']][1]['kind']==intake.KIND for r in a['parents'])
    wait(a.get('draft') is False,'draft prop production packet cannot authorize native work')
    need(set(d)==(PRIVATE_FIELDS if private else FIELDS) and d['format']==FORMAT and isinstance(d['author'],str) and d['author'].strip(),'invalid prop production packet')
    need(set(d['roles'])==set(ROLES),'incomplete exact native role roster')
    need(same(d['project_identity'],m.source_scope()['identity']),'foreign cloned project review scope')
    if private:
        need(m.source_ok() and d['source_event']==m.d['source']['event']
             and d['source_scope_sha256']==SG.digest(m.source_scope()),'foreign private prop grant')
    if a['kind']==intake.KIND:
        need(a['id'] not in rec and d['measurements']=={} and d['art']=={},
             'only preflight for a new empty prop review is supported')
        packets=[]
    else:
        need(a['kind']==KIND,'unknown prop review target')
        packets=[r['id'] for r in a['parents'] if rec[r['id']][1]['kind'] in ('data',intake.KIND)
                 and rec[r['id']][0].suffix=='.json' and CEL.read(rec[r['id']][0]).get('format')==FORMAT]
        need(len(packets)==1 and same(CEL.read(rec[packets[0]][0]),d),'exact independent supplied review packet missing or changed')
        if rec[packets[0]][1]['kind']==intake.KIND:
            intake.require_packet(m,c,rec,a,packets[0],d)
    ids={};vals={}
    def exact(r,kinds):
        p,b=SP.selected(rec,r,kinds,'prop production evidence');SP.require_direct(a,[b['id']],'prop production');return p,b
    for role,kind in ROLES.items():
        p,b=exact(d['roles'][role],{kind});ids[role]=b['id'];vals[role]=CEL.read(p)
    require=[*ids.values(),*packets]
    # Exact selected (not guard-only) typed roles, same canonical native ancestry.
    for role,parents in [('stage',['plan']),('motion',['plan','stage']),('camera',['plan','stage','motion']),('actor_plan',['plan','stage','directives']),('actor_tracks',['actor_plan','motion','visibility']),('air_roster',['stage','directives']),('air_spec',['air_roster','directives']),('air_tracks',['motion','air_roster','air_spec'])]:
        need({ids[x] for x in parents}<=m._upstream(ids[role]),'foreign exact native role ancestry '+role)
    P,S,M=vals['plan'],vals['stage'],vals['motion']
    numeric=PC.analyze(P,S,M,vals['actor_plan'],vals['actor_tracks'],vals['air_roster'],vals['air_spec'],vals['air_tracks'],vals['visibility'],vals['camera'])
    need(a.get('shot') in (None,'all') and a.get('frames')==[0,numeric['samples_n']-1],'prop production native scope differs')
    # Direct artifact cannot be a diagnostic PCW ancestor. All actual
    # source/native/current witnesses and independent source grant required.
    try:
        from policy import POLICY
        from gateset import witness
        guard(m,require,POLICY,'release',witness(m))
    except Blocked as e:raise Hold('upstream approved source/native witnesses incomplete: '+str(e)[:150])
    semantic=prop_geometry(P,S,M,numeric);props=semantic['props']
    need(set(d['measurements'])==set(d['art'])==set(props),'missing/extra prop calibration or design art')
    for pid,row in props.items():
        p,b=exact(d['measurements'][pid],{'data'});require.append(b['id']);raw=CEL.read(p);measurement(row,raw,pin(b))
        # Raw observation source refs are exact separate direct artifacts,
        # independent of the native output and the signed packet.
        measured=[]
        for r in raw['source_observations']:
            ep,er=exact(r,{'data'})
            need(er['id']!=b['id'] and ids['motion'] not in m._all_upstream(er['id']),'calibration observation derived from native result')
            require.append(er['id']);measured.append(CEL.read(ep))
        observation(raw,measured)
        arts=d['art'][pid];wait(isinstance(arts,list) and arts,'missing exact visual source asset')
        matched=False
        for ar in arts:
            ep,er=exact(ar,{'asset-pack','environment-prop-rgba'});require.append(er['id'])
            if er['kind']=='asset-pack':
                source=CEL.read(ep);rows=[p for p in source['props'] if p['id']==pid]
                need(len(rows)==1,'asset pack names wrong prop');matched=True
                if row['transport']:
                    w=row['transport']['source_relation'];need(rows[0]['owner']==w['actor'] and rows[0]['side']==w['hand'][0],'asset source prop owner/side differs')
            else:
                from world import environment_art_returns as EAR
                rr=EAR.native_prop_row(rec,er['id'],c,m)
                need(rr['prop']['id']==pid and same(rr['prop']['shape'],row['shape']) and rr['prop']['material']==row['material'] and rr['parents']['motion']['id']==ids['motion'] and rr['parents']['camera']['id']==ids['camera'],'foreign exact environment prop art')
                matched=True
        wait(matched,'independent source visual prop asset missing')
    # No unselected or invented role. Guard-only code remains separate.
    used=set(require);actual={r['id'] for r in a['parents'] if rec[r['id']][1]['kind']!='code'}
    need(used==actual,'undeclared/unused prop production evidence parent')
    try:guard(m,[*used,*[r['id'] for r in a.get('guard_parents',[])]],POLICY,'release',witness(m))
    except Blocked as e:raise Hold('approved calibration/art/source proof missing: '+str(e)[:150])
    events=m.ledger()
    verify_signers(d,m.d['project'],rec[ids['motion']][1],m.trust,events if packets else dict(events))
    return props


def gate(c):
    """Supplied signed evidence packet. Never accept draft ancestor as authority.
    The signed facts bind the current exact motion parent (no self hash cycle)."""
    def line(v,msg):
        a=c.m.d['artifacts'][c.id]
        return [dict(rule='PPP-01',verdict=v,entity=c.id,unit='item',units=[c.id] if v=='PASS' else [],missing=[] if v=='PASS' else [c.id],observed=msg,expected='complete exact approved native/material/source prop continuity; final visual independent',evidence=dict(kind='measured' if v!='NEEDS REVIEW' else 'declared',source='registered source-native-material review',checker='world/prop_production.py',checker_version=RULES,artifact=c.id,version=a['version'],fingerprint=a['fp'],sha256=a['sha256']))]
    try:
        m=Manifest(c.m.path,project=c.m.project,trust=c.m.trust);rec=G.closure(m,c.id,G.declared_paths(c));a=rec[c.id][1];d=CEL.read(rec[c.id][0])
        need(a['kind']==KIND and rec[c.id][0]==Path(c.file).resolve() and all(c.m.d['artifacts'].get(i)==r for i,(_,r) in rec.items()),'stale registered prop production packet')
        props=_review(c,m,rec,a,d)
        current=Manifest(m.path,project=m.project,trust=m.trust)
        need(current.d==m.d and current.source_ok() and G.closure(current,c.id,G.declared_paths(c))==rec,
             'source/native evidence changed during production admission')
        from studio import source_normalization as SN
        SN._merge_ledger(c,m)
        return line('PASS',f'{len(props)} exact source/native calibrated prop roles, full native scope; actual rendered visual/contact still mandatory downstream')
    except Hold as e:return line('NEEDS REVIEW',str(e)[:250])
    except (Exception,SystemExit) as e:return line('FAIL',str(e)[:250])

REGISTRY=[dict(id='PPP-01',family='world',department='world',purpose='exact independently calibrated and reviewed pre-render source-native prop continuity; no final film visibility',applies_to=['prop','attachment','material'],checker='world/prop_production.py:gate',inputs=[*ROLES.values(),'asset-pack','environment-prop-rgba','data'],unit='item',tolerance='exact typed identities, conservative analytic swept clearance, native serialization rounding only',tolerance_source='approved measured source and actual current native prop trajectory',severity='blocking',controls=['prop_production:test_bounded_static_and_swept_clearance','prop_production:test_independent_signed_author_and_reviewer'],faults=['prop_production:test_incomplete_calibration_and_wrong_units','prop_production:test_missing_exact_gate_roles','prop_production:test_unsigned_stale_and_same_key_author_rejected'])]

def build(entries):
    """Metadata-only worker: preserve exact independently supplied signed
    packet, no sign/approval or source acquisition. Gate independently replays
    all current parents, not this worker's claims."""
    from motion import worker as W
    from world import record_worker as RW
    from studio import typed_prop_intake as intake
    i,d=RW.pick(entries,('data',intake.KIND),(FORMAT,))
    fields=PRIVATE_FIELDS if entries[i]['kind']==intake.KIND else FIELDS
    need(isinstance(d,dict) and set(d)==fields and set(d['roles'])==set(ROLES),'exact signed prop review packet roles missing')
    if entries[i]['kind']==intake.KIND:
        intake.envelope(d)
        need(len([j for j,q in entries.items() if q['kind']!='code'])==len(ROLES)+1
             and intake.identity_from_file(entries[i])==i,'wrong private prop review or selected evidence')
    used={i}
    def select(r,kinds):
        j=r['id'];need(j in entries and entries[j]['kind'] in kinds and same(RW.pin(j,entries),r),'stale/foreign selected prop proof input')
        need(not entries[j].get('draft'),'draft input cannot authorize successor')
        used.add(j);return j
    for role,kind in ROLES.items():select(d['roles'][role],{kind})
    for r in d['measurements'].values():
        j=select(r,{'data'});raw,_=W.read_json(entries,j,{'data'})
        for obs in raw['source_observations']:select(obs,{'data'})
    for arts in d['art'].values():
        for r in arts:select(r,{'asset-pack','environment-prop-rgba'})
    need(not entries[i].get('draft') and all(k in used or r['kind'] in ('code',) for k,r in entries.items()),'extra/unselected production proof evidence')
    return {'prop-continuity-production.json':W.canon(d)+b'\n'}

def main():
    import argparse
    from motion import worker as W
    ap=argparse.ArgumentParser(description=__doc__);ap.add_argument('--inputs',required=True);ap.add_argument('--output',required=True);ap.add_argument('--output-id');args=ap.parse_args()
    try:
        path,h,E=W.snapshot(args.inputs);out=build(E);W.fresh(path,h,E)
        if args.output_id is not None:
            from studio import role_output as RO
            out={RO.scoped(args.output_id,k):v for k,v in out.items()}
        W.atomic_output(Path(args.output),out)
    except (ValueError,TypeError,KeyError,AttributeError,OSError,ArithmeticError) as e:print('REFUSED:',str(e)[:300]);return 2
    return 0
if __name__=='__main__':raise SystemExit(main())
