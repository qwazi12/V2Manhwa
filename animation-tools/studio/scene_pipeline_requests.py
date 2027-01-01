"""Closed static continuation of the source-local runtime department graph.

Consumes already supplied current registered *metadata envelopes* and pin
roster. No source/path/PCM/art reads, signing, provider, execution, or claims
of authority. Actual ordinary DG, RUN, MA and independent gates are still
mandatory. Missing prerequisites return explicit hold and no partial graph.
"""
import copy,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT),str(ROOT/'studio')]
from studio import department_graph as DG,production_contract as PC,policy as PL
from motion import scene_runtime as RT,scene_local_metric as LM,scene_runtime_motion as N,scene_runtime_camera as C,scene_runtime_physical_work as F,worker as W
from plan import scene_metric_work as M,scene_intrinsic_binding as I,story_scene_assembly as SA
from world import scene_environment_input as E,scene_environment_views as V,scene_environment_roster as ER
from assets import scene_actor_drawing_work as D,scene_actor_view_work as A,scene_actor_global_work as AG
from finish import scene_runtime_sound as S,scene_runtime_sound_roster as SR,scene_runtime_acoustic_work as AC
from narration import scene_local_timing as L
from studio import scene_department_join as J
RULES='scene-pipeline-continuation-request-1'
def need(ok,msg):
    if not ok:raise ValueError(msg)
class Missing(ValueError):pass

def pin_shape(p,kind=None):
    need(type(p) is dict and set(p)=={'id','kind','version','fp','sha256'} and type(p['id']) is str and p['id'] and type(p['kind']) is str and p['kind'] and type(p['version']) is int and p['version']>=1 and W.ishex(p['fp']) and W.ishex(p['sha256']) and (kind is None or p['kind']==kind),'malformed or foreign current artifact pin')
    return p

def document(envelope,kind,current):
    if envelope is None:raise Missing('missing exact '+kind+' metadata envelope')
    need(type(envelope) is dict and set(envelope)=={'pin','raw'} and type(envelope['raw']) is bytes,'exact provided metadata bytes and full current pin required')
    p=pin_shape(envelope['pin'],kind);need(W.sha(envelope['raw'])==p['sha256'],'stale or changed exact supplied metadata bytes')
    exact_pin(current,p)
    return p,W.exact_json(envelope['raw'],'provided source-only metadata envelope')

def exact_pin(current,p):
    pin_shape(p)
    if p['id'] not in current:raise Missing('current registered artifact pin missing: '+p['id'])
    need(current[p['id']]==p,'foreign or stale current artifact pin: '+p['id'])
    return p['id']

def continuation(project,home,inputs,current_pins,*,root=ROOT):
    """Return a static proposal and explicit holds; does not run/authorize it.

    inputs exact fields: metric_work/intrinsic/audio_intent/narrator_timing
    supplied metadata envelopes, segment_model current full pin,
    metric_returns ordered list of {scene,record} envelopes. Actor roles come
    only from actual intrinsic/metric work, never hand-picked same-kind IDs.
    current_pins is the supplied current registered pin snapshot (not a grant).
    Missing input roles return a held proposal, no partial append.
    """
    need(type(inputs) is dict and set(inputs)=={'metric_work','intrinsic','metric_returns','segment_model','audio_intent','narrator_timing'},'exact continuation input shape required')
    need(type(current_pins) is dict and all(k==pin_shape(v)['id'] for k,v in current_pins.items()),'exact supplied current artifact pin roster required')
    root,home=Path(root).resolve(),Path(home).resolve()
    by,out,edges,anc,selected,guards=PC.project_structure(project,PL.POLICY,root,home)
    owners={o['id']:(sid,o) for sid,rows in out.items() for o in rows}
    requests=[];bindings=[]
    hold=lambda msg:dict(format=RULES,status='HOLD_MISSING_EXACT_PREREQUISITES',holds=[str(msg)],requests=[],project=None,can_execute=False,production_release=False)
    def role(p,draft=False,source=False):
        i=exact_pin(current_pins,p)
        if i not in owners:raise Missing('current exact artifact lacks graph declaration: '+i)
        sid,o=owners[i];st=by[sid]
        need(o['kind']==p['kind'] and bool(st.get('diagnostic'))==draft and (not source or o.get('source') is True),'foreign declared role or draft/source state: '+i)
        if source and o.get('hash') is not None:need(o['hash']==p['sha256'],'source declaration hash differs from current supplied pin: '+i)
        return i
    def producer(i,module,mode=None):
        sid,_=owners[i];st=by[sid];mode=module.MODE if mode is None else mode
        want=module.declaration(mode,i) if module in (RT,LM) else module.declaration(i)
        need(st.get('run')==['{py}',module.WORKER,mode] and st.get('makes')==[want] and not guards[sid],'wrong exact trusted producer: '+i)
        return sid
    def upstream(a,b):
        need(owners[b][0] in anc[owners[a][0]],'foreign declared ancestry: '+a+' / '+b)
    try:
        wp,w=document(inputs['metric_work'],M.KIND,current_pins);ip,I0=document(inputs['intrinsic'],I.KIND,current_pins)
        wi,ii=role(wp),role(ip);ms=producer(wi,M);producer(ii,I)
        need(w['format']==M.RULES and w==SA.seal({k:v for k,v in w.items() if k!='work_sha256'},'work_sha256') and w['intrinsic']==ip and w['source_event']==I0['source_event'] and w['source_work']==I0['source_work'] and w['raw_source']==I0['source'] and w['actor_binding']==I0['actor_binding'],'foreign sealed source metric/intrinsic scope')
        need(w['authority']=='EXACT_SOURCE_INTRINSIC_TO_LOCAL_METRIC_PROCUREMENT_ONLY' and I0['format']==I.RULES and I0['asset_identity_authority']=='EXACT_CURRENT_INTRINSIC_SOURCE_BINDINGS_ONLY' and all(w[k] is False for k in ('metric_placement','physical_state_verified','provider_authorized','production_release')),'metadata cannot grant physical/art/source approval')
        si,ri=role(w['source']),role(w['reading']);need(set(selected[ms])=={ii,si,ri},'current metric source/reading/intrinsic role mismatch')
        ai,audio=document(inputs['audio_intent'],'audio-intent',current_pins);aid=role(ai,source=True)
        need([i for i,(sid,o) in owners.items() if o['kind']=='audio-intent']==[aid] and audio.get('format')=='audio-intent-1' and audio.get('narration') in ('wordless','spoken') and audio.get('effects') is True and isinstance(audio.get('reason'),str) and audio['reason'].strip() and 'mix_requirements' not in audio,'exact original global audio intent required; no inferred wordless or global mix scope')
        narrator=inputs['narrator_timing'];nid=None
        if audio['narration']=='spoken':
            np,nt=document(narrator,L.KIND,current_pins);nid=role(np,draft=True);ls=producer(nid,L)
            ji=role(nt['local_source_jobs'],draft=True);gi=role(nt['reviewed_global'],draft=True)
            need(set(selected[ls])=={ji,gi},'foreign exact local narration predecessor pins')
            upstream(nid,si);upstream(nid,ri);upstream(nid,aid)
            need(nt['format']==L.RULES and nt['source_event']==w['source_event'] and nt['independent_global_narrator_review_replayed'] is True and nt['production_blocking'] is True and nt['production_release'] is False,'foreign reviewed global narrator timing handoff')
            ts=nt['source_timing'];need(ts['retimed'] is False and ts['original_global_samples']==[0,w['clock']['plan_frames']*2000] and [q['scene'] for q in ts['scenes']]==[q['scene'] for q in w['scenes']],'foreign original narrator clock or source scene roster')
            for j,t in zip(w['scenes'],ts['scenes']):
                need(t['location']==j['source_location'] and t['job_sha256']==j['scene_job_sha256'] and t['source_plan_sha256']==j['source_plan_sha256'] and t['source_units']==j['source_units'] and t['original_samples']==[x*200 for x in j['native_range']],'foreign local original narrator source/timing')
        else:need(narrator is None,'wordless source cannot select spoken narrator handoff')
        model=inputs['segment_model']
        if model is None:raise Missing('exact shipped anatomical segment model source role required')
        modelid=role(model,source=True);need(model['kind']=='data' and Path(owners[modelid][1]['path']).resolve()==W.MODEL.resolve(),'foreign anatomical segment model declaration')
        scenes=w['scenes'];actors={q['source_entity']:q for q in I0['actors']}
        need(scenes and len({q['scene'] for q in scenes})==len(scenes) and len(actors)==len(I0['actors']),'empty or duplicate canonical local scene/actor roster')
        returned=inputs['metric_returns']
        if returned is None:raise Missing('exact local metric returns are required for all source scenes')
        need(type(returned) is list and all(type(q) is dict and set(q)=={'scene','record'} for q in returned),'exact ordered scene metric return envelopes required')
        got=[q['scene'] for q in returned];want=[q['scene'] for q in scenes]
        need(len(got)==len(set(got)) and set(got)<=set(want),'duplicate or foreign metric-return scene')
        if set(got)!=set(want):raise Missing('local metric return missing for canonical scenes: '+','.join(x for x in want if x not in got))
        need(got==want,'canonical scene metric returns reordered')
        cursor=0;units=[];events=[]
        for j in scenes:
            a,b=j['native_range'];need(a==cursor and b>a and j['global_frames']==[a//10,b//10] and a%10==b%10==0,'noncanonical source scene native/edit clock')
            cursor=b;units.extend(j['source_units']);events.extend(j['source_events'])
        need(cursor==w['clock']['native_samples']-1==w['clock']['plan_frames']*10 and len(units)==len(set(units)) and len(events)==len(set(events)),'missing, duplicated or noncanonical source scene clock')
        used_returns=set();local=[]
        for j,q in zip(scenes,returned):
            mp,ret=document(q['record'],LM.RETURN,current_pins);mi=role(mp);rs=producer(mi,LM,LM.RETURN)
            need(mi not in used_returns and ret['format']==LM.AR and ret['work']==wp and ret['source_event']==w['source_event'] and ret['authority']=='CURRENT_SIGNED_LOCAL_DOCUMENTARY_NUMERIC_SCOPE_ONLY' and all(ret[k] is False for k in ('physical_state_verified','physical_support_verified','production_release')),'foreign or duplicate local metric return')
            used_returns.add(mi);proof=ret['proof']
            need(proof['scene']==j['scene'] and proof['intent']==LM.intent(w,j) and proof['source_plan']['plan_sha256']==j['source_plan_sha256'] and proof['stage']['samples_n']==j['native_range'][1]-j['native_range'][0]+1,'wrong source scene/metric intent/native clock')
            rev=role(ret['review']);rr=producer(rev,LM,LM.REVIEW)
            need(set(selected[rs])=={rev} and wi in selected[rr],'foreign selected local metric review/current metric work')
            roles=[]
            for x in j['actor_intrinsics']:
                i=x['source_entity'];need(i in actors,'missing exact source intrinsic actor')
                z=actors[i];need(x['canonical_entity']==z['canonical_entity'] and x['asset_actor']==z['asset_actor'] and x['rig']==z['rig'],'source actor intrinsic identity mismatch')
                rp,arp,pkp=z['rig'],z['articulation'],z['pack']
                need([rp['kind'],arp['kind'],pkp['kind']]==['skeleton','articulation','asset-pack'],'foreign local rig/articulation/pack kind')
                ids=[role(v) for v in (rp,arp,pkp)]
                for a in ids:upstream(ii,a)
                roles.append(dict(actor=i,rig=ids[0],articulation=ids[1],pack=ids[2]))
            need(roles and len({x['actor'] for x in roles})==len(roles) and all(len({x[k] for x in roles})==len(roles) for k in ('rig','articulation','pack')),'missing, aliased or duplicate local actor/asset scope')
            need({i for i,o in selected[rr].items() if o[1]['kind']=='skeleton'}=={x['rig'] for x in roles} and {i for i,o in selected[rr].items() if o[1]['kind']=='articulation'}=={x['articulation'] for x in roles},'metric review selects foreign actor rigs/articulations')
            local.append((j,mi,roles))
    except Missing as e:return hold(e)
    # Deterministic stable names depend on project/source work identity, not
    # caller-selected arbitrary file paths. Existing matching scope is reused.
    seed=W.sha(W.canon([project['name'],wi]))[:12]
    def add(scope,suffix,mode,ids):
        sid='sp-'+seed+'-'+scope+'-'+suffix
        need(len(ids)==len(set(ids)),'duplicate exact selected role request')
        deps=list(dict.fromkeys(owners[i][0] for i in ids))
        # DG disallows omitted non-code siblings for these trusted workers.
        for dep in deps:
            need({x['id'] for x in out[dep]}<={*ids},'dependency exposes an unselected sibling: '+dep)
        q=dict(id=sid,mode=mode,needs=deps,inputs=ids,params={'output_id':sid})
        worker,dept,makes=DG.declaration(mode,sid,q['params']);need(len(makes)==1 and makes[0]['id']==sid,'unexpected continuation output')
        draft=mode not in RT.MODES
        if sid in by:
            st=by[sid];need(st.get('run')==['{py}',worker,mode] and st['department']==dept and st.get('needs')==deps and st.get('inputs')==ids and st.get('makes')==makes and bool(st.get('diagnostic'))==draft and not st.get('guard_inputs'),'existing continuation stage differs: '+sid)
        else:
            need(sid not in owners,'continuation artifact ID collision')
            requests.append(q);out[sid]=makes;owners[sid]=(sid,makes[0])
        return sid
    for idx,(j,mi,roles) in enumerate(local,1):
        tag=f's{idx:03d}';rig=[x['rig'] for x in roles];art=[x['articulation'] for x in roles];pack=[x['pack'] for x in roles]
        rv=add(tag,'review',RT.REVIEW,[mi]);p=add(tag,'plan',RT.PLAN,[rv]);st=add(tag,'stage',RT.STAGE,[p,mi])
        n=add(tag,'motion',N.MODE,[p,st,*rig,*art,modelid]);c=add(tag,'camera',C.MODE,[p,st,n,*rig,*art])
        e=add(tag,'env',E.MODE,[p,st,mi]);v=add(tag,'env-view',V.MODE,[e,c])
        d=add(tag,'drawing',D.MODE,[p,st,n,ii,*rig,*pack]);av=add(tag,'actor-view',A.MODE,[d,c])
        s=add(tag,'sound',S.MODE,[p,st,aid,*([nid] if nid is not None else [])]);f=add(tag,'physical',F.MODE,[n])
        join=add(tag,'join',J.MODE,[p,st,n,c,d,av,v,s,f]);bindings.append(dict(scene=j['scene'],location=j['source_location'],metric_return=mi,actors=roles,runtime_review=rv,plan=p,stage=st,motion=n,camera=c,environment=e,environment_view=v,actor_drawing=d,actor_view=av,sound=s,physical=f,department_join=join,global_native_range=j['native_range'],required_approval=['CURRENT_LOCAL_RUNTIME_SOURCE_OWNER_AND_INDEPENDENT_REVIEWER','CURRENT_INDEPENDENT_PHYSICAL_ART_ACOUSTIC_AND_VISUAL_PROOF']))
    ag=add('all','actor',AG.MODE,[wi,*[x['actor_view'] for x in bindings]])
    er=add('all','env',ER.MODE,[wi,*[i for x in bindings for i in (x['environment'],x['environment_view'])]])
    sr=add('all','sound',SR.MODE,[x['sound'] for x in bindings]);ac=add('all','acoustic',AC.MODE,[sr])
    # Global physical roster and global department join are separate exact
    # mandatory successors. Never fall back to an older incomplete global G.
    global_rosters=dict(actor=ag,environment=er,sound=sr,acoustic=ac)
    downstream=['HOLD_CURRENT_INDEPENDENT_SOURCE_RUNTIME_REVIEWS_AND_MEDIA_SCOPE','HOLD_ACTUAL_PHYSICAL_ART_ACOUSTIC_AND_FINAL_VISUAL_APPROVAL']
    # Only use the actual closed canonical successor if it now requires the
    # physical roster (do not fall back to an older partial global join).
    try:
        from motion import scene_global_physical_work as GP
        from studio import scene_global_department_join as G
    except ImportError:GP=G=None
    ready=GP is not None and GP.roles([M.KIND]+[F.KIND]*len(bindings))
    if ready:
        # Probe declared fixed mode availability, not subprocess/runtime.
        try:
            DG.declaration(GP.MODE,'scope-probe',{'output_id':'scope-probe'})
        except ValueError:ready=False
    if ready:
        ph=add('all','physical',GP.MODE,[wi,*[x['physical'] for x in bindings]])
        global_rosters['physical']=ph
        # Existing older G accepts only the pre-physical roster; never
        # declare that incomplete aggregate as the final global work.
        final=G is not None and G.roles([M.KIND,SR.KIND,AC.KIND,AG.KIND,ER.KIND,GP.KIND]+[J.KIND]*len(bindings))
        if final:
            try:DG.declaration(G.MODE,'scope-probe',{'output_id':'scope-probe'})
            except ValueError:final=False
        if final:
            gj=add('all','join',G.MODE,[wi,*[x['department_join'] for x in bindings],sr,ac,ag,er,ph])
            global_rosters['department_join']=gj
            # Every canonical source scene has its own ordinary numerical
            # finishing candidate, pinned to the complete global proof and
            # its exact local department join. No media or worker runs here.
            from finish import scene_finishing_work as FW
            need(FW.roles([G.KIND,J.KIND]),'exact source-local finishing roles unavailable')
            for idx,b in enumerate(bindings,1):
                b['finishing_work']=add(f's{idx:03d}','finishing',FW.MODE,[gj,b['department_join']])
        else:downstream.append('HOLD_CURRENT_MANDATORY_PHYSICAL_GLOBAL_DEPARTMENT_JOIN_ROUTE_REQUIRED')
    else:downstream.append('HOLD_GLOBAL_PHYSICAL_ROSTER_AND_FINAL_DEPARTMENT_JOIN_CURRENT_ROUTES_REQUIRED')
    try:
        doc=DG.extend(project,requests,home,root=root)['project'] if requests else copy.deepcopy(project)
    except (ValueError,KeyError,TypeError,AttributeError) as e:raise ValueError('ordinary department graph continuation refused: '+str(e)) from e
    return dict(format=RULES,status='STATIC_CONTINUATION_REQUESTED_NO_EXECUTION',metric_work=wp,intrinsic=ip,audio_intent=ai,narrator_timing=inputs['narrator_timing']['pin'] if nid else None,scene_bindings=bindings,global_rosters=global_rosters,requests=requests,project=doc,holds=downstream,can_execute=False,production_release=False)

def _planner(project,inputs):
    from series import scene_asset_source as SAS
    source=project.get('source')
    if isinstance(source,dict) and source.get('origin')==SAS.OS.ORIGIN:
        from studio import typed_metric_requests as TM
        if type(inputs) is dict and set(inputs)==TM.FIELDS:return TM.continuation
        from studio import typed_layout_requests as TL
        if type(inputs) is dict and set(inputs)==TL.FIELDS:return TL.continuation
        from studio import typed_local_requests
        return typed_local_requests.continuation
    return continuation


def from_manifest(m,project,home,inputs,*,root=ROOT):
    """In-process static handoff from the current manifest pin snapshot.
    No m.file()/source hashing/private reads; caller supplies metadata bytes.
    The recorded source grant identity is not a verified signature or media
    permission. Actual next-stage gates recheck it under current MA scope.
    """
    need(m.project==project['name'],'foreign manifest/project')
    current={i:pin_shape({k:a[k] for k in ('id','kind','version','fp','sha256')}) for i,a in m.d['artifacts'].items()}
    d=_planner(project,inputs)(project,home,inputs,current,root=root)
    if d['project'] is not None:
        if 'source_work' in inputs:
            from series import scene_asset_source as SAS
            _,w=document(inputs['source_work'],SAS.WORK,current)
        else:_,w=document(inputs['metric_work'],M.KIND,current)
        if not m.d.get('source') or m.d['source'].get('event')!=w['source_event']:
            return dict(format=RULES,status='HOLD_MISSING_EXACT_PREREQUISITES',holds=['CURRENT_RECORDED_SOURCE_GRANT_EVENT_REQUIRED'],requests=[],project=None,can_execute=False,production_release=False)
    return d

# Explicit hash-pinned metadata-only graph declaration, like DG.write_project.
# JSON packet carries already supplied UTF-8 metadata bytes, not paths to any
# source, PCM, image, model, manifest, trust store, or external service.
REQUEST_FORMAT='scene-pipeline-continuation-envelope-1'

def decode_request(q):
    need(type(q) is dict and set(q)=={'format','source_event','inputs','current_pins'} and q['format']==REQUEST_FORMAT and isinstance(q['source_event'],str) and q['source_event'],'exact current source continuation request envelope')
    d=q['inputs']
    def decode(e):
        if e is None:return None
        need(type(e) is dict and set(e)=={'pin','raw_utf8'} and type(e['raw_utf8']) is str,'exact supplied metadata envelope; paths and media are not accepted')
        return dict(pin=e['pin'],raw=e['raw_utf8'].encode('utf-8'))
    from studio import typed_metric_requests as TM
    if type(d) is dict and set(d)==TM.FIELDS:return TM.decode_inputs(q,decode)
    from studio import typed_layout_requests as TL
    if type(d) is dict and set(d)==TL.FIELDS:return TL.decode_inputs(q,decode)
    need(type(d) is dict and set(d)=={'metric_work','intrinsic','metric_returns','segment_model','audio_intent','narrator_timing'},'exact continuation inputs')
    out={k:decode(d[k]) for k in ('metric_work','intrinsic','audio_intent','narrator_timing')}
    rows=d['metric_returns']
    if rows is not None:
        need(type(rows) is list and all(type(r) is dict and set(r)=={'scene','record'} for r in rows),'exact source ordered metric-return metadata envelopes')
        rows=[dict(scene=r['scene'],record=decode(r['record'])) for r in rows]
    out.update(metric_returns=rows,segment_model=d['segment_model'])
    if out['metric_work'] is not None:
        _,w=document(out['metric_work'],M.KIND,q['current_pins'])
        need(w['source_event']==q['source_event'],'supplied registered source event changed')
    return out,q['current_pins']

def write_project(project_file,project_sha,request_file,request_sha,output_file):
    """Create one new same-folder project JSON from explicitly pinned inputs.

    No raw source bytes queried. No output overwrite, no source registration,
    no signature, no executor. DG.extend and RUN.load validate ordinary graph
    declarations only. Exclusive atomic hardlink publishes fresh metadata;
    if the pinned input changes, remove only our exact newly created inode.
    """
    import os,tempfile,stat
    from studio import run as RUN
    a=Path(project_file).absolute();b=Path(request_file).absolute();c=Path(output_file).absolute()
    need(a.resolve(strict=True)==a and b.resolve(strict=True)==b and c.resolve()==c and a.parent==b.parent==c.parent and len({a,b,c})==3 and all(p.suffix=='.json' for p in (a,b,c)) and a.is_file() and b.is_file() and not c.exists() and not c.is_symlink(),'new exact JSON project must be in the same folder, with no overwrite or symlink')
    need(W.ishex(project_sha) and W.ishex(request_sha),'explicit exact input metadata SHA256 required')
    x=a.read_bytes();y=b.read_bytes();need(W.sha(x)==project_sha and W.sha(y)==request_sha,'project or request changed since exact metadata declaration approval')
    p=W.exact_json(x,'source continuation project');q=W.exact_json(y,'source continuation envelope')
    try:inputs,current=decode_request(q)
    except Missing as e:return dict(format=RULES,status='HOLD_MISSING_EXACT_PREREQUISITES',holds=[str(e)],project_path=None,requests=0,media_authorized=False,release_authorized=False)
    d=_planner(p,inputs)(p,a.parent,inputs,current)
    if d['project'] is None or not d['requests']:
        return dict(format=RULES,status=d['status'] if d['project'] is None else 'NO_NEW_CONTINUATION_REQUESTS',holds=d['holds'],project_path=None,requests=0,media_authorized=False,release_authorized=False)
    payload=W.canon(d['project'])+b'\n';digest=W.sha(payload)
    tmp=None;published=False;identity=None
    def fresh():need(a.read_bytes()==x and b.read_bytes()==y,'source continuation project/request changed during declaration')
    try:
        with tempfile.NamedTemporaryFile(prefix='.scene-pipeline-',suffix='.json',dir=a.parent,delete=False) as f:
            tmp=Path(f.name);f.write(payload);f.flush();os.fsync(f.fileno())
        # Actual ordinary static declaration loader: reads only graph JSON,
        # verifies closed worker roles and source paths, never source bytes.
        try:RUN.load(tmp,None,expected_project_sha=digest)
        except RUN.Invalid as e:raise ValueError('ordinary static continuation graph refused: '+str(e)) from e
        fresh()
        os.link(tmp,c,follow_symlinks=False);published=True
        st=c.lstat();identity=(st.st_dev,st.st_ino)
        need(stat.S_ISREG(st.st_mode) and not c.is_symlink() and c.read_bytes()==payload,'new continuation graph publication changed')
        fresh()
    except BaseException:
        if published and identity is not None:
            try:
                st=c.lstat()
                if (st.st_dev,st.st_ino)==identity and stat.S_ISREG(st.st_mode) and not c.is_symlink() and c.read_bytes()==payload:c.unlink()
            except OSError:pass
        raise
    finally:
        if tmp is not None:tmp.unlink(missing_ok=True)
    return dict(format=RULES,status='UNEXECUTED_IMMUTABLE_CONTINUATION_PROJECT',project_path=str(c),project_sha256=digest,requests=len(d['requests']),holds=d['holds'],media_authorized=False,release_authorized=False)

def main(argv=None):
    import argparse,json
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--project',required=True);p.add_argument('--project-sha256',required=True)
    p.add_argument('--request',required=True);p.add_argument('--request-sha256',required=True);p.add_argument('--output',required=True)
    q=p.parse_args(argv)
    try:
        d=write_project(q.project,q.project_sha256,q.request,q.request_sha256,q.output)
        print(json.dumps(d,indent=2));return 0 if d['project_path'] is not None else 3
    except (ValueError,TypeError,KeyError,OSError,UnicodeError) as e:
        print('REFUSED:',str(e)[:300],file=sys.stderr);return 2
if __name__=='__main__':raise SystemExit(main())
