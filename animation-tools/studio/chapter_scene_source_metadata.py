"""Current exact canonical chapter source/work are metadata, not drawings.

A closed, private, independently replayed source/work record has its own
policy gate. Never assign per-picture source/assembly/art checklists to its
metadata identity. Only its exact actual measured PASS is removed from the
legacy scene-entity reconciler, with the raw finding retained for audit.
Real source failures, drafts, unknown records and actual artwork unchanged.
"""
from series import chapter_scene_asset_source as C
from motion import worker as W
from finish import production_cels as PC
from studio import media_authority as MA

MODES={C.SOURCE:('chapter-scene-source-context','CSAS-01'),C.WORK:('chapter-scene-design-work','CSAS-02')}

def need(ok,why):
    if not ok:raise ValueError(why)

def witnesses(m,root,project,policy,registry,findings,files,*,inputs=None):
    import gateset as GS
    from studio import lineage,run as RUN
    from manifest import Manifest
    A=m.d['artifacts'];far=set(A) if inputs is None else set(inputs).union(*[m._all_upstream(i) for i in inputs])
    out=[]
    for st in project.get('stages',[]):
        try:
            mode=RUN.coordinator_mode(st)
            if mode not in MODES:continue
            o=st['makes'][0];i=o['id'];gate,rid=MODES[mode]
            if i not in far:continue
            a=A[i];need(i in files and not files[i]['stale'] and files[i]['kind']==mode and a['kind']==mode and a['draft'] is False and not st.get('diagnostic') and o==C.declaration(mode,i),'wrong typed current chapter metadata role')
            need(set(st['inputs'])=={x for x in PC.selected(a) if A[x]['kind']!='code'} and not st.get('guard_inputs') and all(A[x]['kind']=='code' for x in PC.guarded(a)) and lineage.proven(m,i,st),'current exact source metadata producer/receipt differs')
            need(m.source_ok() and policy.get('gates',{}).get(mode)=={gate:C.rules(mode)},'current signed source grant or exact policy gate missing')
            route=GS.routed(mode,gate);need(route and route[0] is C.gate and C.WORKER in route[1],'foreign typed source metadata gate')
            rule=registry.qualify(rid,gate);need(rule is not None and registry.by_id[rule].get('checker')==C.WORKER+':gate','unregistered exact source metadata rule')
            allrows=[f for f in findings if f.get('entity')==i or f.get('evidence',{}).get('artifact')==i]
            need(len(allrows)==1,'missing, duplicate or additional raw source metadata finding')
            f=allrows[0];need(f.get('rule')==rid and f.get('gate')==gate and f.get('entity')==i and f.get('verdict')=='PASS' and not f.get('not_run') and f.get('evidence',{}).get('kind')=='measured' and f.get('units')==[i],'actual measured current source metadata PASS required')
            witness=GS.witness_rows(m,i,a['version'],a['fp'],gate,C.rules(mode));need(witness==[{k:v for k,v in f.items() if k not in ('gate','not_run')}],'stored or unrelated source metadata gate not live')
            # Do not read any private source-work bytes without the actual
            # current signed stage scope. The gate invokes exact registered
            # source context and independent reader replay again.
            with MA.stage_scope(m,project,mode,o):
                live=GS.shaped(route[0](GS.Ctx(root,project,m.file(i),m=m,id=i)),dict(artifact=i,version=a['version'],fingerprint=a['fp'],sha256=a['sha256']),route[1][0],C.rules(mode),allowed_checkers=route[1])
                need(live==witness and [r['verdict'] for r in live]==['PASS'],'current exact private source metadata independent replay refused')
                d=W.exact_json(m.file(i).read_bytes(),'current exact source-identity metadata')
                need(d['format']==C.rules(mode) and d['source_event']==m.d['source']['event'] and d['source_artwork_approved'] is False and d['provider_authorized'] is False and d['production_release'] is False,'record enlarges source metadata authority or differs from grant')
                need(Manifest(m.path,project=m.project,trust=m.trust).d==m.d,'current source metadata ancestry changed')
            out.append(dict(artifact=i,kind=mode,record=PC.pin(a),raw=f,authority='EXACT_CURRENT_CHAPTER_SOURCE_METADATA_IDENTITY_ONLY_NOT_ART_OR_FILM_COVERAGE'))
        except (Exception,SystemExit):continue
    return out

def project(pack,findings,verified):
    """Remove only independently verified metadata identity, retain raw rows."""
    exact=[]
    for x in verified:
        try:
            i=x['artifact'];p=pack['files'][i];k=x['kind'];gate,rid=MODES[k];f=x['raw']
            need(p['kind']==k and not p['stale'] and x['record']==dict(id=i,kind=k,version=p['version'],fp=p['fingerprint'],sha256=p['sha256']),'foreign or stale metadata projection record')
            need(x['authority']=='EXACT_CURRENT_CHAPTER_SOURCE_METADATA_IDENTITY_ONLY_NOT_ART_OR_FILM_COVERAGE' and f['entity']==i and f['rule']==rid and f['gate']==gate and f['verdict']=='PASS' and not f.get('not_run') and f['evidence']['kind']=='measured' and f['units']==[i],'wrong raw source metadata row')
            relevant=[r for r in findings if r.get('entity')==i or r.get('evidence',{}).get('artifact')==i]
            need(relevant==[f],'missing, competing or duplicate raw source metadata projection')
            exact.append(x)
        except (ValueError,KeyError,TypeError,AttributeError):continue
    ids={x['artifact'] for x in exact}
    return dict(pack,assets=[a for a in pack.get('assets',[]) if a.get('id') not in ids]),[f for f in findings if not any(f==x['raw'] for x in exact)],exact
