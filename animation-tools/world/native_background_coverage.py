"""Exact native all-rate background plan and independent source pixel proof.
Preserves legacy diagnostic sampled BGR/BVO; no rendering/provider invocation.
"""
from pathlib import Path
from world import environment_art_returns as A,environment_art_jobs as J,background_plan as B
from assets import historical_character_archive as HA
from finish import production_cels as PC,production_cel_worker as CW,cel_on_record as CEL
from motion import worker as W
from studio import media_authority as MA,role_output as RO
from manifest import Manifest
WORKER='world/native_background_coverage.py';PLAN='native-background-requests';OBS='native-background-observation';MODES=(PLAN,OBS)
RULES='native-background-coverage-2'
need=PC.need;wait=PC.wait
def declaration(mode,id):
    need(mode in MODES,'invalid native background mode')
    kind='background-requests' if mode==PLAN else 'background-observation'
    return dict(id=id,kind=kind,path=RO.scoped(id,kind+'.json'))
def native(c):
    a=c.m.d['artifacts'][c.id]
    return any(c.m.d['artifacts'][r['id']]['kind']==J.KIND for r in a['parents'])
def roster(work,plates):
    """Pure exact native use roster. One source plate per shot/tick; no
    duplicate tick or missing requested export use, no extra source artwork."""
    jobs={j['id']:j for j in work['jobs'] if j['scope']['role']=='background'}
    need(jobs and len(jobs)==sum(j['scope']['role']=='background' for j in work['jobs']),'missing/duplicate background job')
    keys={}
    for jid,j in jobs.items():
        for u in j['uses']:
            k=(u['shot'],u['i']);prior=keys.setdefault(k,{'job':jid,'uses':[]})
            need(prior['job']==jid,'ambiguous background view identity at same tick')
            prior['uses'].append(u)
    got={};same_view={}
    for p in plates:
        k=(p['shot'],p['i']);need(k in keys and k not in got,'duplicate/foreign native background plate tick')
        j=jobs[keys[k]['job']]
        need(p['scope']==j['scope'] and p['uses']==j['uses'],'plate does not match exact current source work geometry and all uses')
        need(p['use'] in keys[k]['uses'],'plate own exact source rate/tick differs')
        pin=(p['plate'].get('sha256'),p['observation'])
        need(W.ishex(pin[0]),'native source plate must bind actual bytes')
        need(same_view.setdefault(keys[k]['job'],pin)==pin,'independently observed identical source-view job changed artwork or reviewer between uses')
        got[k]=p
    wait(set(got)==set(keys),'native background source coverage incomplete')
    return [dict(plate=got[k]['plate'],observation=got[k]['observation'],job=keys[k]['job'],shot=k[0],i=k[1],uses=sorted(keys[k]['uses'],key=lambda u:int(u['rate']))) for k in sorted(keys,key=lambda k:k[1])]
def build(m,c,rec,selected,guards,mode):
    from policy import POLICY
    from render import raster_provenance as RPV
    s=[i for i in selected if rec[i][1]['kind']!='code'];common={k:A.one(rec,s,k) for k in ('background-layout','motion','camera','picture-plan','background-plate-catalog',J.KIND)}
    if mode==OBS:
        pi=A.one(rec,s,'background-requests')
        need(set(s)=={*common.values(),pi},'exact native independent observation selected roles')
    else:need(set(s)==set(common.values()),'exact native source plan selected roles')
    PC.approved(c,m,[*selected,*guards]);work=A.data(rec,common[J.KIND]);geo=tuple(common[k] for k in ('background-layout','motion','camera','picture-plan'))
    need(all(work['inputs'][k]==PC.pin(rec[i][1]) for k,i in zip(('background-layout','motion','camera','picture-plan'),geo)),'changed exact source work geometry')
    cat,ids=RPV.plate_catalog(m,rec,common['background-plate-catalog'],RPV.Context(c,POLICY))
    from world import supplied_background_adoption as SBA,supplied_background_projection as SBP
    need(all(v['approval']['format'] in (A.NATIVE_OWNER,SBA.PLATE_OWNER,SBP.PLATE_OWNER) for v in cat.values()),'not current native source art')
    plates=[];source_evidence={}
    for i,v in cat.items():
        base,op,D,u=A.plate_evidence(rec,i,c,m);source_evidence[i]=D
        need(D['work_orders']==PC.pin(rec[common[J.KIND]][1]),'foreign native artwork work set')
        plates.append(dict(plate=PC.pin(rec[i][1]),observation=op,scope=D['guide'],uses=D['uses'],use=u,shot=base['guide_shot'],i=base['guide_i']))
    rows=roster(work,plates)
    plan=dict(format=PLAN+'-1',inputs={k:PC.pin(rec[i][1]) for k,i in common.items()},rows=rows,rates=work['rates'],authority='EXACT_CURRENT_SOURCE_VIEW_ROSTER_NO_FINAL_FILM_AUTHORITY')
    if mode==PLAN:return plan
    need(A.data(rec,pi)==plan,'native background plan changed')
    # Actual independent source-pixel verification over every exact view.
    # One source image may have identical bytes but distinct geometry uses;
    # no missing frame, unknown background, alpha holes or same-camera guess.
    import cv2,numpy as np
    Ld,M,C,P=(A.data(rec,i) for i in geo);clock=B.MotionClock.from_motion(M)
    byrate={r:B.Layout(M,Ld,P,C,clock,B.export_rate(int(r)),*P['size']) for r in work['rates']}
    wait(P['size'][0]*P['size'][1]<=2_100_000,'single source view exceeds full-resolution pixel cap')
    from world import set_landmark_continuity as SLC
    results=[];cache={};measured={};landmark_measures={};continuity_rows=[]
    for r in rows:
        i=r['plate']['id'];D=source_evidence[i]
        p=rec[i][0];key=rec[i][1]['sha256']
        if r['job'] not in measured and key not in cache:
            raw=CEL.RD.steady(p);need(W.sha(raw)==key,'native background bytes changed')
            a=cv2.imdecode(np.frombuffer(raw,np.uint8),cv2.IMREAD_UNCHANGED);need(a is not None and a.ndim==3 and a.shape[2] in (3,4),'native background actual raster invalid')
            # Cache only hashes/bytes for repeated exact source, not unrelated
            # large array sets (resource bounded by one full frame).
            cache={key:cv2.cvtColor(a,cv2.COLOR_BGR2RGBA if a.shape[2]==3 else cv2.COLOR_BGRA2RGBA)}
        # Complete work roster is independently rederived from actual
        # geometry/camera/state/material and checked by current witness;
        # identical scope and same raw/observation pins are required by
        # roster(). Measure once per identical native source job, not once
        # per delivery rate or duplicated static camera tick.
        if r['job'] not in measured:
            rgba=cache[key]
            u=r['uses'][0];obs={**D['observation'],'use':u}
            surfaces=A.visual_readback({'guide':D['guide']},obs,rgba,byrate[u['rate']])
            need(surfaces==D['surface_ids'],'source surface roster differs at exact target')
            measured[r['job']]=dict(surface_ids=surfaces,rgba_sha256=obs['rgba_sha256'],known=int(rgba.shape[0]*rgba.shape[1]),unknown=0)
            landmark_measures[r['job']]=SLC.check(D['guide'],obs.get('landmarks'),surfaces)
        for u in r['uses']:
            results.append(dict(use=u,plate=r['plate'],observation=r['observation'],**measured[r['job']]))
            continuity_rows.append((u,D['guide']['landmark_checks'],landmark_measures[r['job']]))
    return dict(format=OBS+'-2',plan=PC.pin(rec[pi][1]),inputs=plan['inputs'],rates=plan['rates'],frames=results,landmark_continuity=SLC.sequence_summary(continuity_rows),authority='EXACT_BACKGROUND_SOURCE_ART_PIXELS_ONLY_NOT_FINAL_COMPOSITE',production_release=False)
def stage(m,root,project,selected,guards,output,declared,*,mode,approved_media=False):
    need(approved_media is True and mode in MODES,'signed current background source scope required');MA.active(mode)
    need(RO.matches(declared,declaration(mode,declared['id'])),'wrong native coverage declaration')
    p=CW.attempt_folder(m,output);live,c,rec=CW.selected_tree(m,root,project,selected,guards);d=build(live,c,rec,selected,guards,mode)
    CW.snapshot_same(live,c,rec,selected,guards);raw=W.canon(d)+b'\n';W.atomic_output(p,{declared['path']:raw});f=p/declared['path']
    try:CW.snapshot_same(live,c,rec,selected,guards);need(W.sha(f.read_bytes())==W.sha(raw),'native background receipt changed')
    except Exception:
        if f.is_file() and not f.is_symlink() and W.sha(f.read_bytes())==W.sha(raw):f.unlink()
        raise
    return dict(mode=mode,output={**declared,'sha256':W.sha(raw)},provider_authorized=False,production_release=False)
def gate(c):
    a=c.m.d['artifacts'][c.id];mode=PLAN if a['kind']=='background-requests' else OBS;rule='NBC-01' if mode==PLAN else 'NBC-02'
    def row(v,msg):return [dict(rule=rule,verdict=v,entity=c.id,shot='all',unit='artifact',units=[c.id] if v=='PASS' else [],missing=[] if v=='PASS' else [c.id],observed=msg,expected='complete exact all-rate independently approved native background source views only',evidence=dict(kind='declared' if v=='NEEDS REVIEW' else 'measured',source='actual current owner-approved source and independent geometry/pixel review',checker=WORKER,checker_version=RULES,artifact=c.id,version=a['version'],fingerprint=a['fp'],sha256=a['sha256']))]
    try:
        if not native(c):raise PC.Hold('legacy sampled background proof cannot certify native source art')
        HA.require_read_scope(c.m,c.project,c.id,WORKER,mode);MA.active(mode)
        m=Manifest(c.m.path,project=c.m.project,trust=c.m.trust);rec=PC.exact(m,c,c.id)
        d=build(m,c,rec,PC.selected(a),PC.guarded(a),mode);need(d==CEL.read(c.file),'current exact native background proof differs')
        need(rec==PC.exact(Manifest(m.path,project=m.project,trust=m.trust),c,c.id),'background source ancestry changed')
        return row('PASS','exact current native background source roster'+(' and all source pixels, not final composed film' if mode==OBS else '; measured visual source pixels required separately'))
    except (PC.Hold,HA.Hold,A.Hold,MA.Refused) as e:return row('NEEDS REVIEW',str(e)[:240])
    except Exception as e:return row('FAIL',str(e)[:240])
def plan_gate(c):
    if native(c):return gate(c)
    from world import background_gate as G
    return G.gate(c)
def obs_gate(c):
    if native(c):return gate(c)
    from finish import background_observation as O
    return O.gate(c)

# Only actual data-level controls named here. No actual live/visual positive receipt exists yet.
REGISTRY=[{'id': 'NBC-01', 'family': 'world', 'department': 'background', 'purpose': 'exact all-rate native background source view roster', 'applies_to': ['studio'], 'checker': 'world/native_background_coverage.py:gate', 'inputs': ['background-layout', 'environment-art-work-orders', 'environment-art-observation', 'plate'], 'unit': 'artifact', 'tolerance': 'exact current registered source/geometry and independent scope; unresolved evidence blocks', 'tolerance_source': 'native background source contract', 'severity': 'blocking', 'controls': ['f_native_environment:test_all_rates_and_exact_view_roster'], 'faults': ['f_native_environment:test_missing_duplicate_foreign_view','set_landmark_continuity:test_cross_cut_actual_displacement_summary']}, {'id': 'NBC-02', 'family': 'world', 'department': 'background', 'purpose': 'full native source pixel coverage from current independent artwork', 'applies_to': ['studio'], 'checker': 'world/native_background_coverage.py:gate', 'inputs': ['background-layout', 'environment-art-work-orders', 'environment-art-observation', 'plate'], 'unit': 'artifact', 'tolerance': 'exact current registered source/geometry and independent scope; unresolved evidence blocks', 'tolerance_source': 'native background source contract', 'severity': 'blocking', 'controls': [], 'faults': []}]
