"""Owner-supplied original background source, not a provider return.

Request derivation is metadata-only. A future trusted media stage must replay
the exact independent source-work gate, current owner source grant, separate
owner/reviewer decisions and actual decoded source before consuming the
observation. Neither the request nor submitted measurements authorize a plate.
"""
import unicodedata
from pathlib import Path
from finish import production_cels as PC
from motion import worker as W
from world import environment_art_jobs as J, environment_art_returns as EAR
from studio import media_authority as MA, role_output as RO
from studio.manifest import Manifest, record_fingerprint, dependency_refs
from studio.art_terminal_verifier import signed
from studio import signer as SG
from assets import historical_character_archive as HA

SOURCE='supplied-background-source'
REQUEST='supplied-background-adoption-request'
OBS='supplied-background-source-observation'
ADOPT='supplied-background-adoption'
PLATE='supplied-background-plate-materialize'
PLATE_OWNER='environment-supplied-owner-plate-1'
PLATE_RULES='supplied-background-plate-1'
MEDIA_MODES=(OBS,ADOPT)
PLATE_ROLES=[ADOPT,OBS,REQUEST,SOURCE,J.KIND,'background-layout','motion','camera','picture-plan']
OBS_RULES='supplied-background-observation-1'
ADOPT_RULES='supplied-background-observation-adoption-1'
ADOPT_OWNER='supplied-background-observed-owner'
WORKER='world/supplied_background_adoption.py'
RULES='supplied-background-adoption-1'
REVIEW='supplied-background-source-review'
OWNER='supplied-background-source-owner'
need=PC.need; wait=PC.wait

def record(A,i,kind):
    a=A[i]
    need(a['id']==i and a['kind']==kind and not a['draft'] and record_fingerprint(a)==a['fp'],'foreign, draft or invalid registered '+kind)
    return a

def metadata_closure(A,i,active=(),seen=None):
    """Exact record version/guard closure only; no source files opened."""
    if seen is None:seen=set()
    need(i not in active,'source record ancestry cycle')
    if i in seen:return seen
    a=record(A,i,A[i]['kind'])
    refs=dependency_refs(a);need(len({r['id'] for r in refs})==len(refs),'duplicate source/guard reference')
    for r in refs:
        p=record(A,r['id'],A[r['id']]['kind'])
        need(all(r[k]==p[k] for k in ('version','fp','sha256')),'stale source/guard reference')
        metadata_closure(A,p['id'],active+(i,),seen)
    seen.add(i);return seen

def declaration(mode,id,job=None):
    need(mode in (REQUEST,OBS,ADOPT) and PC.AD.ident(id),'invalid supplied background declaration')
    o=dict(id=id,kind=mode,path=RO.scoped(id,mode+'.json'))
    if mode==REQUEST:
        need(W.ishex(job),'exact environment work job id required');o['job']=job
    else:need(job is None,'foreign observation job declaration')
    return o

def request(m,source,work,job_id):
    """No media data, rights grant, reviewer or independent replay implied."""
    live=Manifest(m.path,project=m.project,trust=m.trust);need(m.project==m.d['project'] and live.d==m.d,'stale request manifest metadata');A=live.d['artifacts'];a=record(A,source,SOURCE);b=record(A,work,J.KIND)
    need(not PC.selected(a) and not PC.guarded(a) and source!=work,'supplied image must be an original root, not a provider-derived result')
    closure=metadata_closure(A,work);metadata_closure(A,source)
    # Work order is JSON metadata, not a provider capability or a plate.
    raw=m.file(work).read_bytes();d=W.exact_json(raw,'supplied source work metadata')
    need(W.sha(raw)==b['sha256'],'current work document bytes changed')
    need(d['format']==J.FORMAT and d['version']==J.RULES and d['authority']=='SOURCE_GEOMETRY_ART_WORK_ONLY_NO_ART_OR_PROVIDER_APPROVAL' and d['production_release'] is False and d['jobs_sha256']==W.sha(W.canon({k:v for k,v in d.items() if k!='jobs_sha256'})),'foreign exact environment work contract')
    need(all(p['id'] in closure and p==PC.pin(A[p['id']]) for p in d['inputs'].values()) and {p['id'] for p in d['inputs'].values()}=={i for i in PC.selected(b) if A[i]['kind']!='code'} and
         {'background-layout','motion','camera','picture-plan'}<=set(d['inputs']),'missing/stale exact geometry inputs')
    jobs=d['jobs'];need(type(jobs) is list and 0<len(jobs)<=J.MAX_JOBS and len({j['id'] for j in jobs})==len(jobs),'invalid work roster')
    hits=[j for j in jobs if j['id']==job_id];need(len(hits)==1,'foreign supplied background job')
    j=hits[0];g=j['scope'];uses=j['uses']
    need(j['id']==W.sha(W.canon({k:v for k,v in j.items() if k!='id'})) and j['scope_sha256']==W.sha(W.canon(g)) and g['role']=='background' and g['prop'] is None and g['actor_placeholders'] is False and g['transparent_outside_prop'] is False,'supplied background cannot adopt prop/actor paint')
    need(type(uses) is list and uses and len({(x['rate'],x['frame'],x['shot'],x['i']) for x in uses})==len(uses) and all(x['rate'] in d['rates'] for x in uses),'invalid supplied background native use roster')
    need(Manifest(m.path,project=m.project,trust=m.trust).d==live.d,'source work metadata changed during request')
    return dict(format=REQUEST+'-1',project=m.project,scope_id=m.d['scope_id'],source=PC.pin(a),work=PC.pin(b),job=job_id,guide=g,uses=uses,geometry=d['inputs'],
        authority='SUPPLIED_SOURCE_METADATA_REQUEST_ONLY',provider_return=False,actual_pixels_verified=False,production_release=False)

def review_evidence(packet):
    need(len(W.canon(packet))<=32*1024*1024,'bounded independent supplied-background annotation')
    return [dict(rule=REVIEW,verdict='PASS',observed='Independent reviewer submitted exact supplied source measurements; actual replay and owner adoption separate',packet=packet)]

def packet_shape(p,d,ref):
    PC.keys(p,'format request source job use surface_runs rgba_sha256 surface_rgba source_refs review landmarks','independent supplied background packet')
    need(p['format']==REVIEW+'-1' and p['request']==ref and p['source']==d['source'] and p['job']==d['job'] and p['use'] in d['uses'] and p['source_refs']==d['guide']['source_refs'] and W.ishex(p['rgba_sha256']),'foreign supplied source/guide/use observation')
    r=p['review'];need(type(r) is dict and set(r)=={'source_design','palette_and_light','actor_prop_free','visible_surface_ownership'} and all(v in ('OBSERVED_MATCH','UNKNOWN','MISMATCH') for v in r.values()),'invalid independent source review fields')
    need('MISMATCH' not in r.values(),'independent supplied source mismatch')
    wait('UNKNOWN' not in r.values(),'independent supplied source art remains unresolved')
    # Full measurement shape and labels, not just a digest/assurance.
    w,h=d['guide']['canvas'];need(type(w) is int and type(h) is int and 0<w*h<=2_100_000,'bounded native canvas')
    ids={s['id'] for s in d['guide']['surfaces']}
    if d['guide']['sky'] is not None: ids.add(d['guide']['sky']['id'])
    runs=p['surface_runs'];need(type(runs) is list and runs and len(runs)<=w*h,'missing independently reported surface coverage')
    counts={}
    for x in runs:
        need(type(x) is list and len(x)==2 and type(x[0]) is int and x[0]>0 and x[1] in ids,'unknown/foreign observed source surface')
        counts[x[1]]=counts.get(x[1],0)+x[0]
    wait(sum(counts.values())==w*h,'incomplete independent full canvas observation')
    v=p['surface_rgba'];need(type(v) is dict and set(v)==set(counts) and all(type(x) is dict and set(x)=={'pixels','rgba_sha256'} and type(x['pixels']) is int and x['pixels']==counts[k] and W.ishex(x['rgba_sha256']) for k,x in v.items()),'independent source ownership/pixel digest scope differs')
    from world import set_landmark_continuity as SLC
    SLC.check(d['guide'],p['landmarks'])
    return p

def owner_evidence(d,ref,packet):
    return [dict(rule=OWNER,verdict='PASS',observed='Owner chose these exact separately reviewed supplied source bytes and native guide; no provider, renderer or release authority',
        scope=dict(request=ref,source=d['source'],work=d['work'],job=d['job'],review_packet_sha256=W.sha(W.canon(packet))))]

def principal(s):
    return unicodedata.normalize('NFKC',s).strip().casefold()

def decisions(m,a,d):
    """No signing here. Manifest decisions must be current and independent."""
    ref=PC.pin(a)
    wait(m.verdict(a['id'],REVIEW,RULES) is not None and m.verdict(a['id'],OWNER,RULES) is not None,'independent reviewer and separate current owner source adoption decisions required')
    rv=signed(m,a,REVIEW,RULES,'reviewer');ov=signed(m,a,OWNER,RULES,'owner')
    e=rv['evidence'];need(type(e) is list and len(e)==1 and 'packet' in e[0] and e==review_evidence(e[0]['packet']),'exact independently signed source observation packet required')
    p=packet_shape(e[0]['packet'],d,ref)
    source=m.d['source']
    need(ov['evidence']==owner_evidence(d,ref,p) and ov['by']==source['by'] and ov['key_id']==source['key_id'] and rv['key_id']!=ov['key_id'] and principal(rv['by'])!=principal(ov['by']),'signed source owner/reviewer scope or independence differs')
    return p,rv,ov

def verify_observation(m,c,request_id,declared):
    """Future trusted read/verify only; no standalone source decoder access.

    A runner must explicitly enroll OBS in its signed media stage modes, with
    current pinned production trust and exact declared selected source/work/
    request roles, before this function can open any actual source bytes.
    Returns a non-draft observation payload only after actual replay.
    """
    MA.active(OBS);need(declared==declaration(OBS,declared['id']),'exact supplied observation declaration')
    MA.require(m,c.project,OBS,declared)
    need(Path(m.trust).resolve()==Path(SG.PINNED).resolve(),'actual supplied observation requires current enrolled production trust')
    a=record(m.d['artifacts'],request_id,REQUEST);rec=PC.exact(m,c,request_id)
    s=PC.noncode(a,rec);need(len(s)==2 and [rec[i][1]['kind'] for i in s]==[SOURCE,J.KIND] and all(rec[i][1]['kind']=='code' for i in PC.guarded(a)),'wrong supplied request selected roles')
    source,work=s
    hits=[z for z in c.project['stages'] if z.get('makes')==[declared] and z.get('run')==['{py}',WORKER,OBS]]
    need(len(hits)==1 and not hits[0].get('diagnostic') and hits[0].get('inputs')==[request_id,source,work],'exact supplied observation producer/selected roles required')
    old=W.exact_json(rec[request_id][0].read_bytes(),'current supplied request')
    d=request(m,source,work,old['job']);need(PC.same(old,d),'current request differs from exact source/work metadata')
    need(m.source_ok(),'current exact authorized supplied source root required')
    scope={r['id']:r for r in m.d['source']['scope']['inputs']};need(source in scope and all(scope[source][k]==rec[source][1][k] for k in ('version','fp','sha256')),'source root outside current owner grant')
    PC.approved(c,m,[request_id,source,work,*PC.guarded(a)])
    p,rv,ov=decisions(m,a,d)
    # Re-use the actual returned-environment pixel arithmetic; no invented
    # observer or source approval. Source itself is user supplied, not DD.RAW.
    from render import raster_provenance as RPV,proof_on_record as P
    from world import background_plan as B
    geo=d['geometry'];M,C,Q,L=(W.exact_json(rec[geo[k]['id']][0].read_bytes(),'exact source work geometry') for k in ('motion','camera','picture-plan','background-layout'))
    use=p['use'];layout=B.Layout(M,L,Q,C,B.MotionClock.from_motion(M),B.export_rate(int(use['rate'])),*Q['size'])
    MA.active(OBS);raw=RPV.stable(rec,source,P.MAX_PNG)
    rgba=RPV.decode_image(raw,d['guide']['canvas'],'plate')[:,:,[2,1,0,3]].copy()
    surfaces=EAR.visual_readback({'guide':d['guide']},p,rgba,layout)
    MA.active(OBS);need(rec==PC.exact(m,c,request_id),'source or request changed during actual readback')
    p2,r2,o2=decisions(m,a,d);need((p,rv,ov)==(p2,r2,o2),'source review changed during readback')
    return dict(format=OBS+'-1',request=PC.pin(a),source=d['source'],work=d['work'],job=d['job'],guide=d['guide'],uses=d['uses'],observation=p,
        source_event=m.d['source']['event'],review_event=rv['event'],owner_event=ov['event'],surface_ids=surfaces,
        actual_source_pixels_verified=True,provider_return=False,authority='EXACT_SUPPLIED_SOURCE_OBSERVATION_ONLY',production_release=False)

def request_gate(c):
    """Future structural role callback, no source/media access whatsoever."""
    a=c.m.d['artifacts'][c.id]
    def row(v,msg):
        return dict(rule='SBA-REQUEST-01',verdict=v,entity=c.id,shot='all',unit='artifact',units=[c.id] if v=='PASS' else [],missing=[] if v=='PASS' else [c.id],observed=str(msg),
                    expected='exact current original supplied source and geometry work request, not actual observed pixels or art authority',
                    evidence=dict(kind='measured' if v=='PASS' else 'declared',source='registered metadata only',checker=WORKER,checker_version=RULES,artifact=c.id,version=a['version'],fingerprint=a['fp'],sha256=a['sha256']))
    try:
        A=c.m.d['artifacts'];record(A,c.id,REQUEST);metadata_closure(A,c.id)
        need(c.file.resolve()==c.m.file(c.id).resolve(),'foreign registered request path')
        ids=PC.selected(a);need(len(ids)==2 and [A[i]['kind'] for i in ids]==[SOURCE,J.KIND] and all(A[i]['kind']=='code' for i in PC.guarded(a)),'exact supplied source/work selected roles')
        raw=c.file.read_bytes();need(W.sha(raw)==a['sha256'],'current request bytes changed')
        d=W.exact_json(raw,'supplied adoption request')
        want=declaration(REQUEST,c.id,d['job'])
        if hasattr(c,'project'):
            hits=[z for z in c.project['stages'] if z.get('makes')==[want] and z.get('run')==['{py}',WORKER,REQUEST]]
            need(len(hits)==1 and not hits[0].get('diagnostic') and hits[0].get('inputs')==ids,'exact supplied metadata request producer')
            from types import SimpleNamespace
            sc=SimpleNamespace(m=c.m,id=ids[0],file=c.m.file(ids[0]),project=c.project,root=c.root)
            need(source_gate(sc)[0]['verdict']=='PASS','exact project-declared supplied source root required')
        need(PC.same(d,request(c.m,*ids,d['job'])),'actual supplied request not exact current replay')
        return [row('PASS','metadata request only; actual separate current source grant, independent pixel observation and owner adoption mandatory')]
    except (PC.Hold,MA.Refused) as e:return [row('NEEDS REVIEW',e)]
    except (Exception,SystemExit) as e:return [row('FAIL',e)]

def source_gate(c):
    """Registered original source identity only, no decoding/approval."""
    a=c.m.d['artifacts'][c.id]
    def row(v,msg):
        return [dict(rule='SBA-SOURCE-01',verdict=v,entity=c.id,shot='all',unit='artifact',units=[c.id] if v=='PASS' else [],missing=[] if v=='PASS' else [c.id],observed=str(msg),expected='exact explicitly supplied original source root; no pixels or art approval',evidence=dict(kind='declared',source='current source-roster registration only',checker=WORKER,checker_version=RULES,artifact=c.id,version=a['version'],fingerprint=a['fp'],sha256=a['sha256']))]
    try:
        need(Manifest(c.m.path,project=c.m.project,trust=c.m.trust).d==c.m.d,'stale source root manifest metadata');record(c.m.d['artifacts'],c.id,SOURCE);need(not PC.selected(a) and not PC.guarded(a),'original root only, no derived provider return')
        path=c.m.file(c.id);need(c.file.resolve()==path.resolve(),'foreign supplied source registered path')
        hits=[(z,f) for z in c.project['stages'] if 'run' not in z and z.get('kind')==SOURCE for f in z.get('files',[]) if (c.root/f).resolve()==path.resolve()]
        need(len(hits)==1 and c.id==SOURCE+':'+path.stem and path.suffix=='.png','explicit typed supplied PNG source stage required')
        z,f=hits[0];v=z.get('assets',{}).get(f,{})
        need(v.get('sha256')==a['sha256'] and isinstance(v.get('is'),str) and v['is'].strip(),'exact declared original asset digest/description required')
        return row('PASS','registered typed original source identity only; no actual pixels or adoption authority')
    except (Exception,SystemExit) as e:return row('FAIL',e)

def stage_metadata(m,root,project,selected,guards,output,declared):
    """Trusted metadata stage. Reads only work JSON and manifest records."""
    from finish import production_cel_worker as CW
    d=declaration(REQUEST,declared['id'],declared['job']);need(d==declared,'exact request declaration')
    hits=[z for z in project['stages'] if z.get('makes')==[d] and z.get('run')==['{py}',WORKER,REQUEST]]
    need(len(hits)==1 and not hits[0].get('diagnostic') and hits[0]['inputs']==list(selected) and len(selected)==2,'exact request producer and selected roles')
    A=m.d['artifacts'];need(all(A[i]['kind']=='code' for i in guards),'code-only closure guards')
    from types import SimpleNamespace
    sc=SimpleNamespace(m=m,id=selected[0],file=m.file(selected[0]),project=project,root=root)
    need(source_gate(sc)[0]['verdict']=='PASS','exact project-declared supplied source root required')
    for i in guards:metadata_closure(A,i)
    data=request(m,*selected,d['job']);p=CW.attempt_folder(m,output);raw=W.canon(data)+b'\n'
    W.atomic_output(p,{d['path']:raw});f=p/d['path']
    try:need(request(m,*selected,d['job'])==data and W.sha(f.read_bytes())==W.sha(raw),'supplied request source changed during staging')
    except Exception:
        if f.is_file() and not f.is_symlink() and W.sha(f.read_bytes())==W.sha(raw):f.unlink()
        raise
    return dict(format=RULES,mode=REQUEST,output=dict(d,sha256=W.sha(raw)),selected=[PC.pin(A[i]) for i in selected],guards=[PC.pin(A[i]) for i in guards],authority=data['authority'],actual_pixels_verified=False,production_release=False)

def main(argv=None):
    """Read-only operator preview; no approval or file output."""
    import argparse,json
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('manifest');p.add_argument('--project',required=True);p.add_argument('--source',required=True);p.add_argument('--work',required=True);p.add_argument('--job',required=True);a=p.parse_args(argv)
    try:print(json.dumps(request(Manifest(Path(a.manifest),project=a.project),a.source,a.work,a.job),indent=2));return 0
    except (ValueError,KeyError,TypeError,OSError) as e:print(json.dumps({'status':'HOLD','reason':str(e)}));return 1

REGISTRY=[
 dict(id='SBA-SOURCE-01',family='world',department='background',purpose='explicit supplied original background root identity; no pixel verification',applies_to=['studio'],checker=WORKER+':source_gate',inputs=[SOURCE],unit='artifact',tolerance='exact declared original supplied path/digest and zero provider ancestry',tolerance_source='registered source roster',severity='blocking',controls=['supplied_background_adoption:test_registered_route_and_source_root'],faults=['supplied_background_adoption:test_registered_route_and_source_root']),
 dict(id='SBA-REQUEST-01',family='world',department='background',purpose='exact reusable supplied environment source and native job request metadata',applies_to=['studio'],checker=WORKER+':request_gate',inputs=[SOURCE,J.KIND,REQUEST],unit='artifact',tolerance='exact current selected source/work identity and native guide; no inferred source pixel or art approval',tolerance_source='current typed source and environment work record',severity='blocking',controls=['supplied_background_adoption:test_two_current_registered_requests_and_stale_source','supplied_background_adoption:test_registered_route_and_source_root'],faults=['supplied_background_adoption:test_two_current_registered_requests_and_stale_source','supplied_background_adoption:test_registered_route_and_source_root'])]

def media_roles(mode,kinds):
    need(mode in MEDIA_MODES and kinds==([REQUEST,SOURCE,J.KIND] if mode==OBS else [OBS,REQUEST,SOURCE,J.KIND]),'exact supplied source observation/adoption selected roles')
    return True

def producer(project,mode,declared,selected):
    need(mode in MEDIA_MODES and declared==declaration(mode,declared['id']),'exact supplied observation/adoption declaration')
    hits=[z for z in project['stages'] if z.get('makes')==[declared] and z.get('run')==['{py}',WORKER,mode]]
    need(len(hits)==1 and not hits[0].get('diagnostic') and not hits[0].get('guard_inputs') and hits[0].get('inputs')==list(selected),'exact supplied observation/adoption producer and selected roles')
    return hits[0]

def observed_shape(d,r,request_doc,source_event,rv,ov):
    """Independent structural checks on actual observed successor. This is
    NOT a pixel proof; caller must obtain current independent OBS gate."""
    PC.keys(d,'format request source work job guide uses observation source_event review_event owner_event surface_ids actual_source_pixels_verified provider_return authority production_release','supplied observation')
    need(d['format']==OBS+'-1' and d['request']==r and all(d[k]==request_doc[k] for k in ('source','work','job','guide','uses')) and d['source_event']==source_event and d['review_event']==rv and d['owner_event']==ov and d['actual_source_pixels_verified'] is True and d['provider_return'] is False and d['production_release'] is False and d['authority']=='EXACT_SUPPLIED_SOURCE_OBSERVATION_ONLY','foreign/stale actual source observation scope')
    p=packet_shape(d['observation'],request_doc,r)
    need(type(d['surface_ids']) is list and d['surface_ids']==sorted(p['surface_rgba']),'actual observed source surface roster differs')
    return d

def observed_owner_evidence(d,obs):
    return [dict(rule=ADOPT_OWNER,verdict='PASS',observed='Owner separately adopted exact independently verified supplied source observation; no plate emission, all-rate coverage or final pixel approval',
        scope=dict(observation=obs,source=d['source'],request=d['request'],work=d['work'],job=d['job'],observation_sha256=W.sha(W.canon(d)),source_event=d['source_event']))]

def verify_adoption(m,c,ids,declared):
    """Current source adoption metadata only, dependent on real OBS witness."""
    MA.active(ADOPT);MA.require(m,c.project,ADOPT,declared)
    need(Path(m.trust).resolve()==Path(SG.PINNED).resolve(),'current enrolled production trust required')
    A=m.d['artifacts'];media_roles(ADOPT,[A[i]['kind'] for i in ids]);producer(c.project,ADOPT,declared,ids)
    out=adoption_doc(m,c,ids)
    MA.active(ADOPT);return out

def adoption_doc(m,c,ids,*,adoption_id=None):
    # Exact separately signed scope before any source closure is opened.
    if adoption_id is None:MA.active(ADOPT)
    else:
        a=record(m.d['artifacts'],adoption_id,ADOPT)
        need([i for i in PC.selected(a) if m.d['artifacts'][i]['kind']!='code']==list(ids),'foreign adoption selected record scope')
        o=HA.require_read_scope(m,c.project,adoption_id,WORKER,ADOPT)
        producer(c.project,ADOPT,o,ids)
    obs,req,source,work=ids;a=record(A,obs,OBS);rec=PC.exact(m,c,obs)
    need(PC.noncode(a,rec)==[req,source,work] and all(rec[i][1]['kind']=='code' for i in PC.guarded(a)),'observation exact source ancestry differs')
    PC.approved(c,m,[obs,req,source,work])
    from gateset import witness_rows
    w=witness_rows(m,obs,a['version'],a['fp'],'supplied-background-observation',OBS_RULES)
    wait(w and len(w)==1 and w[0]['rule']=='SBA-OBS-01' and w[0]['verdict']=='PASS','actual independently replayed current source observation witness missing')
    rd=W.exact_json(rec[req][0].read_bytes(),'current supplied request');d=request(m,source,work,rd['job']);need(PC.same(rd,d),'current supplied request changed')
    p,rv,ov=decisions(m,rec[req][1],d)
    need(m.source_ok(),'current exact source grant missing')
    z=W.exact_json(rec[obs][0].read_bytes(),'actual supplied-source observation')
    observed_shape(z,PC.pin(rec[req][1]),d,m.d['source']['event'],rv['event'],ov['event']);need(z['observation']==p,'source observation packet no longer exact')
    wait(m.verdict(obs,ADOPT_OWNER,ADOPT_RULES) is not None,'separate current owner observation adoption required')
    v=signed(m,a,ADOPT_OWNER,ADOPT_RULES,'owner');need(v['evidence']==observed_owner_evidence(z,PC.pin(a)) and v['key_id']==m.d['source']['key_id']==ov['key_id'] and v['by']==m.d['source']['by']==ov['by'] and v['key_id']!=rv['key_id'] and principal(v['by'])!=principal(rv['by']),'foreign owner adopted source scope or reviewer independence differs')
    need(rec==PC.exact(m,c,obs),'actual source observation changed during adoption')
    need(signed(m,a,ADOPT_OWNER,ADOPT_RULES,'owner')==v,'owner adopted scope changed during replay')
    return dict(format=ADOPT+'-1',observation=PC.pin(a),request=z['request'],source=z['source'],work=z['work'],job=z['job'],guide=z['guide'],uses=z['uses'],surface_ids=z['surface_ids'],source_event=z['source_event'],review_event=z['review_event'],owner_observation_event=v['event'],actual_source_pixels_verified=True,
                provider_return=False,plate_emitted=False,all_rate_coverage_verified=False,production_release=False,authority='EXACT_SUPPLIED_SOURCE_ADOPTION_ONLY')

def stage_media(m,root,project,selected,guards,output,declared,*,mode,approved_media=False):
    """Shipped future path. Explicit signed scope before any source read."""
    need(approved_media is True and mode in MEDIA_MODES,'explicit signed supplied source media stage required')
    MA.active(mode);MA.require(m,project,mode,declared)
    A=m.d['artifacts'];media_roles(mode,[A[i]['kind'] for i in selected]);producer(project,mode,declared,selected);need(all(A[i]['kind']=='code' for i in guards),'code-only source observation/adoption guards')
    from gateset import Ctx
    from finish import production_cel_worker as CW
    c=Ctx(root,project,m.file(selected[0]),m=m,id=selected[0])
    def derive():
        return verify_observation(m,c,selected[0],declared) if mode==OBS else verify_adoption(m,c,selected,declared)
    p=CW.attempt_folder(m,output);data=derive();raw=W.canon(data)+b'\n'
    MA.active(mode);W.atomic_output(p,{declared['path']:raw});f=p/declared['path']
    try:
        MA.active(mode);need(PC.same(derive(),data) and W.sha(f.read_bytes())==W.sha(raw),'supplied source evidence changed during staging')
    except Exception:
        if f.is_file() and not f.is_symlink() and W.sha(f.read_bytes())==W.sha(raw):f.unlink()
        raise
    return dict(format=OBS_RULES if mode==OBS else ADOPT_RULES,mode=mode,output=dict(declared,sha256=W.sha(raw)),selected=[PC.pin(A[i]) for i in selected],guards=[PC.pin(A[i]) for i in guards],authority=data['authority'],production_release=False,actual_source_pixels_verified=True,plate_emitted=False,all_rate_coverage_verified=False)

def media_gate(c):
    """Replays on-record actual source under its own exact current stage."""
    a=c.m.d['artifacts'][c.id];mode=a['kind'];rule='SBA-OBS-01' if mode==OBS else 'SBA-ADOPT-01';version=OBS_RULES if mode==OBS else ADOPT_RULES
    def row(v,msg):return [dict(rule=rule,verdict=v,entity=c.id,shot='all',unit='artifact',units=[c.id] if v=='PASS' else [],missing=[] if v=='PASS' else [c.id],observed=str(msg),expected='actual independently reviewed current supplied source only; not a raster, all-rate source coverage, or release',evidence=dict(kind='measured' if v=='PASS' else 'declared',source='exact registered source, guide, signed owner/reviewer and independently replayed pixel evidence',checker=WORKER,checker_version=version,artifact=c.id,version=a['version'],fingerprint=a['fp'],sha256=a['sha256']))]
    try:
        need(mode in MEDIA_MODES,'wrong supplied source gate kind')
        # Fail before *any* file reads or hashing outside signed media scope.
        MA.active(mode)
        o=HA.require_read_scope(c.m,c.project,c.id,WORKER,mode)
        m=Manifest(c.m.path,project=c.m.project,trust=c.m.trust);record(m.d['artifacts'],c.id,mode)
        rec=PC.exact(m,c,c.id);s=PC.noncode(a,rec);media_roles(mode,[rec[i][1]['kind'] for i in s]);producer(c.project,mode,o,s)
        need(all(rec[i][1]['kind']=='code' for i in PC.guarded(a)) and rec[c.id][0]==Path(c.file).resolve(),'wrong current supplied evidence artifact/guards')
        d=verify_observation(m,c,s[0],o) if mode==OBS else verify_adoption(m,c,s,o)
        need(PC.same(d,W.exact_json(c.file.read_bytes(),'current actual supplied source evidence')),'recorded supplied source evidence differs from current replay')
        MA.active(mode);need(rec==PC.exact(m,c,c.id),'source evidence changed during gate replay')
        return row('PASS','actual independently replayed supplied source evidence only; no plate, all-rate coverage or release')
    except (PC.Hold,MA.Refused,HA.Hold) as e:return row('NEEDS REVIEW',e)
    except (Exception,SystemExit) as e:return row('FAIL',e)
REGISTRY.extend([
 dict(id='SBA-OBS-01',family='world',department='background',purpose='actual independently reviewed supplied source pixels and source/native geometry readback',applies_to=['studio'],checker=WORKER+':media_gate',inputs=[SOURCE,J.KIND,REQUEST,OBS],unit='artifact',tolerance='exact actual PNG, full independent ownership and landmark review; no raster or release approval',tolerance_source='original registered source and exact current independent owner/reviewer and native work',severity='blocking',controls=[],no_control_reason='actual independently reviewed supplied source and signed current media scope unavailable; no fabricated positive',faults=['supplied_background_adoption:test_observation_adoption_routes_refuse_before_access']),
 dict(id='SBA-ADOPT-01',family='world',department='background',purpose='exact owner adoption of current independently replayed actual supplied observation',applies_to=['studio'],checker=WORKER+':media_gate',inputs=[OBS,REQUEST,SOURCE,J.KIND,ADOPT],unit='artifact',tolerance='exact current live observation witness and separate current source owner adoption; no all-rate coverage or raster',tolerance_source='registered independently replayed actual source observation and enrolled source owner',severity='blocking',controls=[],no_control_reason='actual independently reviewed observation and actual owner decision unavailable',faults=['supplied_background_adoption:test_observation_adoption_routes_refuse_before_access'])])

def plate_declaration(id,job,use):
    from world import environment_art_returns as EAR
    # Reuse exact native use validation; distinct typed producer and path.
    x=EAR.declaration(EAR.PLATE,id,job,use)
    return dict(x,path=RO.scoped(id,'supplied-plate-'+job+'-'+W.sha(W.canon(use))+'.png'))

def supplied_plate(a,A):
    return a['kind']=='plate' and any(A[p['id']]['kind']==ADOPT for p in a['parents'])

def plate_inputs(m,c,rec,ids,o):
    need(o==plate_declaration(o['id'],o['job'],o['use']) and [rec[i][1]['kind'] for i in ids]==PLATE_ROLES,'exact supplied plate selected roles and job/use')
    hits=[z for z in c.project['stages'] if z.get('makes')==[o] and z.get('run')==['{py}',WORKER,PLATE]]
    need(len(hits)==1 and not hits[0].get('diagnostic') and not hits[0].get('guard_inputs') and hits[0]['inputs']==list(ids),'exact supplied plate producer')
    MA.require(m,c.project,PLATE,o)
    ad,ob,r,s,w,*geo=ids;a=rec[ad][1]
    need(PC.noncode(a,rec)==[ob,r,s,w] and all(rec[i][1]['kind']=='code' for i in PC.guarded(a)),'foreign supplied adoption inputs')
    PC.approved(c,m,ids)
    from gateset import witness_rows
    v=witness_rows(m,ad,a['version'],a['fp'],'supplied-background-adoption',ADOPT_RULES)
    wait(v and len(v)==1 and v[0]['rule']=='SBA-ADOPT-01' and v[0]['verdict']=='PASS','actual current supplied adoption witness missing')
    d=adoption_doc(m,c,[ob,r,s,w],adoption_id=ad);need(d==W.exact_json(rec[ad][0].read_bytes(),'current supplied adoption'),'actual supplied adoption changed')
    job=o['job'];u=o['use'];need(job==d['job'] and u in d['uses'],'supplied plate requested another job or native view')
    req=W.exact_json(rec[r][0].read_bytes(),'exact supplied request');need(all(req['geometry'][k]==PC.pin(rec[i][1]) for k,i in zip(('background-layout','motion','camera','picture-plan'),geo)),'plate exact geometry differs from reviewed source')
    # Same job/use reuse was derived from complete work guide; no cross-view
    # projection or additional clock row. Pixel owner decisions remain exact.
    z=W.exact_json(rec[ob][0].read_bytes(),'exact actual supplied observation')
    packet,review,owner=decisions(m,rec[r][1],req)
    need(packet==z['observation'],'supplied observation packet differs')
    return dict(adoption=d,observation=z,source=PC.pin(rec[s][1]),adoption_pin=PC.pin(a),observation_pin=PC.pin(rec[ob][1]),reviewer=dict(event=review['event'],reviewer_key_id=review['key_id'],reviewer=review['by']),use=u,work=PC.pin(rec[w][1]))

def plate_stage(m,root,project,selected,guards,output,o,*,approved_media=False):
    need(approved_media is True,'current signed supplied plate materialization required')
    MA.active(PLATE);MA.require(m,project,PLATE,o)
    from finish import production_cel_worker as CW
    from render import raster_provenance as RPV,proof_on_record as P
    p=CW.attempt_folder(m,output);live,c,rec=CW.selected_tree(m,root,project,selected,guards)
    need(all(rec[i][1]['kind']=='code' for i in guards),'supplied plate code-only guards')
    d=plate_inputs(live,c,rec,selected,o)
    raw=RPV.stable(rec,d['source']['id'],P.MAX_PNG);need(W.sha(raw)==d['source']['sha256'],'exact original source changed')
    MA.active(PLATE);W.atomic_output(p,{o['path']:raw});f=p/o['path']
    try:
        MA.active(PLATE);CW.snapshot_same(live,c,rec,selected,guards);need(plate_inputs(live,c,rec,selected,o)==d and W.sha(f.read_bytes())==W.sha(raw),'supplied original bytes or adoption changed')
    except Exception:
        if f.is_file() and not f.is_symlink() and W.sha(f.read_bytes())==W.sha(raw):f.unlink()
        raise
    return dict(format=PLATE_RULES,mode=PLATE,output=dict(o,sha256=W.sha(raw)),selected=[PC.pin(rec[i][1]) for i in selected],guards=[PC.pin(rec[i][1]) for i in guards],source=d['source'],adoption=d['adoption_pin'],authority='EXACT_SUPPLIED_SAME_VIEW_ORIGINAL_BYTES_ONLY',all_rate_coverage_verified=False,production_release=False)

def plate_unsigned(rec,i,c,m):
    """Exact current supplied materialization, independent source evidence.
    No provider receipt, no legacy detached owner record."""
    a=rec[i][1];need(supplied_plate(a,m.d['artifacts']),'not supplied plate')
    o=HA.require_read_scope(m,c.project,i,WORKER,PLATE)
    s=PC.noncode(a,rec);d=plate_inputs(m,c,rec,s,o);u=o['use'];g=d['adoption']['guide'];z=d['observation']
    need(a['sha256']==d['source']['sha256'] and a.get('shot')==u['shot'] and a.get('frames')==[u['i'],u['i']],'materialized supplied source bytes/native scope differ')
    from world import background_gate as BG
    parents={k:BG.pin(rec[j][1]) for k,j in zip(('layout','motion','camera','plan'),s[-4:])}
    row=dict(id=i,version=a['version'],asset=BG.pin(a),parents=parents,scene=g['scene'],location=g['location'],state=g['state']['id'],guide_shot=u['shot'],guide_i=u['i'],size=g['canvas'],surfaces=z['surface_ids'],role='background-only',actor_placeholders=False)
    D=dict(guide=g,uses=d['adoption']['uses'],work_orders=d['work'],observation=z['observation'],surface_ids=z['surface_ids'],review=d['reviewer'],source_kind=SOURCE,source=d['source'],adoption=d['adoption_pin'])
    return row,d['observation_pin'],D,u

def plate_row(rec,i,c,m):
    row,op,D,_=plate_unsigned(rec,i,c,m);a=rec[i][1];v=signed(m,a,EAR.OWNER,EAR.OWNER_RULE,'owner')
    need(v['evidence']==EAR.owner_evidence(row,op) and v['key_id']==m.d['source']['key_id'] and v['by']==m.d['source']['by'] and v['key_id']!=D['review']['reviewer_key_id'] and principal(v['by'])!=principal(D['review']['reviewer']),'supplied materialized plate owner/reviewer scope differs')
    return dict(row,approval=dict(format=PLATE_OWNER,artifact=PC.pin(a),owner_event=v['event'],reviewer_observation=op,source=D['source'],adoption=D['adoption'],evidence_sha256=W.sha(W.canon(v['evidence']))))

def plate_gate(c):
    a=c.m.d['artifacts'][c.id]
    def row(v,msg):return [dict(rule='SBA-PLATE-01',verdict=v,entity=c.id,shot=a.get('shot') or 'all',unit='artifact',units=[c.id] if v=='PASS' else [],missing=[] if v=='PASS' else [c.id],observed=str(msg),expected='exact previously independently verified supplied source bytes for one source view; not all-rate projection/occlusion',evidence=dict(kind='measured' if v=='PASS' else 'declared',source='current supplied original source adoption and exact registered output bytes',checker=WORKER,checker_version=PLATE_RULES,artifact=c.id,version=a['version'],fingerprint=a['fp'],sha256=a['sha256']))]
    try:
        MA.active(PLATE);HA.require_read_scope(c.m,c.project,c.id,WORKER,PLATE)
        m=Manifest(c.m.path,project=c.m.project,trust=c.m.trust);rec=PC.exact(m,c,c.id)
        need(rec[c.id][0]==Path(c.file).resolve(),'foreign supplied plate output')
        base,op,D,u=plate_unsigned(rec,c.id,c,m)
        from render import raster_provenance as RPV,proof_on_record as P
        raw=RPV.stable(rec,D['source']['id'],P.MAX_PNG);out=RPV.stable(rec,c.id,P.MAX_PNG)
        need(raw==out and W.sha(out)==a['sha256'],'supplied plate is not exact original source bytes')
        MA.active(PLATE);need(rec==PC.exact(m,c,c.id),'supplied materialized source changed')
        return row('PASS','exact source view original bytes only, independent owner plate decision separate')
    except (PC.Hold,MA.Refused,HA.Hold) as e:return row('NEEDS REVIEW',e)
    except (Exception,SystemExit) as e:return row('FAIL',e)
REGISTRY.append(dict(id='SBA-PLATE-01',family='world',department='background',purpose='exact supplied original plate bytes at a reviewed native source view',applies_to=['studio'],checker=WORKER+':plate_gate',inputs=[ADOPT,OBS,REQUEST,SOURCE,J.KIND,'plate'],unit='artifact',tolerance='exact unchanged original bytes and approved source view; no reprojection or all-rate coverage',tolerance_source='current independently observed and owner-adopted supplied source only',severity='blocking',controls=[],no_control_reason='no actual authorized source plate materialization executed',faults=['supplied_background_adoption:test_supplied_plate_route_and_missing_coverage']))
