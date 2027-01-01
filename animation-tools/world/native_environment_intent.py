"""Late environment dispatch partition intent, derived from already approved
work and pre-registered exact design tool records. No new raw source roots.
Owner signs partition roster on current request; distinct reviewer verifies
same metadata. This does not sign budget, authorize disclosure or execute."""
from pathlib import Path
from world import environment_art_jobs as EJ,native_layout_authoring as NLA
from finish import production_cels as PC,production_cel_worker as CW,cel_on_record as CEL,art_dispatch as AD
from motion import worker as W
from studio import role_output as RO,provider_guard as G
from studio.art_terminal_verifier import signed
from manifest import Manifest
WORKER='world/native_environment_intent.py'
REQUEST='environment-art-intent-request';INTENT='environment-art-dispatch-intent';MODES=(REQUEST,INTENT)
RULES='native-environment-intent-1';PACKET='environment-intent-partitions-1';MODEL='provider-art-model-record-1'
OWNER='environment-intent-owner';REVIEW='environment-intent-review';OWNER_RULE=OWNER+'-1';REVIEW_RULE=REVIEW+'-1'
TOOL=('provider-executable','provider-config','provider-command','provider-model')
class Hold(ValueError):pass
def need(ok,msg):
    if not ok:raise ValueError(msg)
def wait(ok,msg):
    if not ok:raise Hold(msg)
def one(rec,s,k):return EJ.one(rec,s,k)
def data(rec,i):return CEL.read(rec[i][0])
def declaration(mode,id,partition=None):
    need(mode in MODES and AD.ident(id),'exact typed environment intent output')
    if mode==REQUEST:return dict(id=id,kind=mode,path=RO.scoped(id,mode+'.json'))
    need(W.ishex(partition),'exact independently reviewed partition ID required')
    return dict(id=id,kind=mode,path=mode+'-'+partition+'.json',partition=partition)
def model_scope(model,command,pins):
    """Only exact explicitly authored design command/model metadata.
    No executable invocation, provider enrollment or billing claim."""
    from assets import design_dispatch as DD
    need(type(model) is dict and set(model)=={'format','provider','model','version','adapter','tool','executable_sha256'} and model['format']==MODEL,'typed design model record required')
    want={k:v for k,v in model.items() if k!='format'}
    need(all(AD.ident(model[k]) for k in ('provider','model','version','adapter','tool')) and model['provider'] in G.PROVIDERS and model['adapter'] not in ('dry_run','not_enrolled') and W.ishex(model['executable_sha256']),'unknown/diagnostic design model role')
    need(type(command) is dict and set(command)=={'format','provider','operation','model','executable','executable_sha256','executable_version','config_sha256','auth_channel','environment','input_contract','input_format','input_rule','output_contract','transport','shell'},'exact fixed declarative design command required')
    need(command['format']=='provider-art-command-1' and command['provider']==model['provider'] and command['operation']=='generate-image' and command['model']==model['model'] and command['executable_version']==model['version'] and command['executable_sha256']==model['executable_sha256']==pins['provider-executable']['sha256'] and command['config_sha256']==pins['provider-config']['sha256'],'foreign model/version/executable/config role')
    need(command['auth_channel']==G.PROVIDERS[model['provider']] and command['environment']==G.ENV and command['transport']=='enrolled-fixed-art-transport' and command['shell'] is False,'not exact fixed approved design command')
    need((command['input_contract'],command['input_format'],command['input_rule'],command['output_contract'])==(DD.JOB_KIND,DD.FORMAT,DD.RULES,DD.RAW_KIND),'drawing command is not exact design-art job/returned bytes contract; CEL schema cannot substitute')
    need(isinstance(command['executable'],str) and Path(command['executable']).is_absolute() and str(Path(command['executable']))==command['executable'] and '..' not in Path(command['executable']).parts,'invalid declarative executable identity')
    return want
def work_roster(work):
    from world import environment_art_partition as EP
    by=EP.work_shape(work);out=[]
    for i,j in sorted(by.items()):
        s=j['scope'];need(s['role'] in ('background','prop') and s['source_refs'] and s['actor_placeholders'] is False,'wrong exact current environment source artwork role')
        out.append(dict(id=i,role=s['role'],scope_sha256=j['scope_sha256'],source_refs=s['source_refs'],source_view_sha256=EP.source_view(s),uses_n=len(j['uses'])))
    need(len({r['source_view_sha256'] for r in out})==len(out),'same exact source artwork repeated in work order')
    return out
def require_validations(rec,guards,pins):
    """Only current approved tool checks for these four original pins."""
    from studio import provider_tool_inputs as PTI
    roles=PTI.environment_roles()
    pending={role:pins[k] for k,role in roles.items()}
    for i in guards:
        a=rec[i][1]
        if a['kind']=='code':continue
        need(a['kind']==PTI.V.KIND,'unexpected environment guard')
        proof=data(rec,i)
        role=proof.get('role')
        need(role in pending and proof.get('format')==PTI.V.RULES
             and proof.get('provider_authorized') is False and proof.get('production_release') is False
             and proof.get('tool')==pending[role] and PC.selected(a)==[pending[role]['id']],
             'repeated or unrelated tool validation')
        del pending[role]
    need(not pending,'missing environment tool validation')


def context(m,c,rec,selected,guards):
    g=NLA.grant(m);s=[i for i in selected if rec[i][1]['kind']!='code'];ids={k:one(rec,s,k) for k in (EJ.KIND,*TOOL)}
    need(set(s)==set(ids.values()),'exact selected current work plus four approved design tools required')
    PC.approved(c,m,[*selected,*guards]);pins={k:PC.pin(rec[i][1]) for k,i in ids.items()}
    require_validations(rec,guards,pins)
    roots={i['id']:i for i in m.d['source']['scope']['inputs']}
    for k in TOOL:
        p=pins[k];need(p['id'] in roots and all(p[t]==roots[p['id']][t] for t in ('id','kind','version','fp','sha256')),'tool not in already authorized exact source grant')
    work=data(rec,ids[EJ.KIND]);rows=work_roster(work)
    for j in rows:
        for ref in j['source_refs']:
            i=ref['id'];need(i in rec and ref==PC.pin(rec[i][1]) and i in m._upstream(ids[EJ.KIND]),'foreign/stale/guard-only environment art source')
    model=model_scope(data(rec,ids['provider-model']),data(rec,ids['provider-command']),pins)
    return dict(format=REQUEST+'-1',work_order=pins[EJ.KIND],tools={k:pins[k] for k in TOOL},source_grant=g,model=model,jobs=rows,authority='CURRENT_SOURCE_ENVIRONMENT_PARTITION_REQUEST_ONLY',provider_authorized=False,production_release=False)
def partition_id(w,ids):return W.sha(W.canon(dict(work_order=w,work_jobs=ids)))
def partitions(packet,req,request_pin):
    need(type(packet) is dict and set(packet)=={'format','request','author','partitions'} and packet['format']==PACKET and packet['request']==request_pin and isinstance(packet['author'],str) and bool(packet['author'].strip()) and len(packet['author'])<=256,'wrong exact owner environment partition packet')
    rows=packet['partitions'];need(type(rows) is list and rows and len(rows)<=len(req['jobs']),'missing/oversized exact work partition roster')
    alljobs={j['id'] for j in req['jobs']};seen=set();ids=set()
    out={}
    for p in rows:
        need(type(p) is dict and set(p)=={'id','work_jobs'} and type(p['work_jobs']) is list and p['work_jobs'] and p['work_jobs']==sorted(set(p['work_jobs'])) and all(W.ishex(i) for i in p['work_jobs']),'invalid exact ordered partition work IDs')
        need(p['id']==partition_id(req['work_order'],p['work_jobs']) and p['id'] not in ids and set(p['work_jobs'])<=alljobs and not (seen&set(p['work_jobs'])),'duplicate/foreign environment art work partition')
        ids.add(p['id']);seen.update(p['work_jobs']);out[p['id']]=p['work_jobs']
    need(seen==alljobs,'complete explicitly reviewed environment job partition required')
    return out
def owner_evidence(packet):
    need(len(W.canon(packet))<=8*1024*1024,'bounded exact environment partition response')
    return [dict(rule=OWNER,verdict='PASS',observed='Owner approved exact source-bound environment art partition planning only; not budget, provider invocation or release',packet=packet)]
def reviewer_evidence(packet):
    return [dict(rule=REVIEW,verdict='PASS',observed='Independent reviewer verified exact work scope, complete disjoint partition and typed design tool identity',packet_sha256=W.sha(W.canon(packet)))]
def result(m,c,rec,selected,guards,partition):
    from world import environment_art_dispatch as ED
    NLA.grant(m);s=[i for i in selected if rec[i][1]['kind']!='code'];ri=one(rec,s,REQUEST);need(set(s)=={ri},'exact selected current intent request only')
    PC.approved(c,m,[*selected,*guards]);a=rec[ri][1];req=data(rec,ri)
    need(req==context(m,c,rec,PC.selected(a),PC.guarded(a)),'current environment intent request differs')
    ov=signed(m,a,OWNER,OWNER_RULE,'owner');rv=signed(m,a,REVIEW,REVIEW_RULE,'reviewer');e=ov['evidence']
    need(type(e) is list and len(e)==1 and 'packet' in e[0] and e==owner_evidence(e[0]['packet']),'exact owner partition packet missing')
    p=e[0]['packet'];need(p['author']==ov['by'] and rv['evidence']==reviewer_evidence(p) and rv['by']!=ov['by'] and rv['key_id']!=ov['key_id'],'owner/reviewer must be independent on exact current intent partition')
    by=partitions(p,req,PC.pin(a));need(partition in by,'partition not authorized by exact owner/reviewer roster')
    return dict(format=INTENT+'-2',request=PC.pin(a),work_order=req['work_order'],source_grant=req['source_grant'],tools=req['tools'],partition=partition,
        intent=dict(format=ED.INTENT,model=req['model'],work_jobs=by[partition]),owner_event=ov['event'],reviewer_event=rv['event'],packet_sha256=W.sha(W.canon(p)),
        authority='CURRENT_EXPLICIT_REVIEWED_ENVIRONMENT_PARTITION_INTENT_ONLY',provider_authorized=False,production_release=False)
def replay(m,c,rec,i):
    a=rec[i][1];need(a['kind']==INTENT,'exact typed independently approved environment intent required')
    d=data(rec,i);need(Path(a['path']).name==declaration(INTENT,i,d['partition'])['path'],'typed intent registered artifact path differs from exact partition');need(d==result(m,c,rec,PC.selected(a),PC.guarded(a),d['partition']),'stale current independently reviewed environment intent')
    return d
def stage(m,root,project,selected,guards,output,declared,*,mode,code_only=True):
    need(mode in MODES and type(code_only) is bool,'invalid typed metadata intent mode')
    if code_only:need(output is None,'code-only preview cannot publish');return dict(mode=mode,authority='CODE_ONLY_NO_ENVIRONMENT_INTENT_PUBLICATION')
    NLA.grant(m);need(RO.matches(declared,declaration(mode,declared['id'],declared.get('partition'))),'wrong typed intent declaration')
    tmp=CW.attempt_folder(m,output);live,c,rec=CW.selected_tree(m,root,project,selected,guards)
    d=context(live,c,rec,selected,guards) if mode==REQUEST else result(live,c,rec,selected,guards,declared['partition'])
    CW.snapshot_same(live,c,rec,selected,guards);raw=W.canon(d)+b'\n';W.atomic_output(tmp,{declared['path']:raw});f=tmp/declared['path']
    try:CW.snapshot_same(live,c,rec,selected,guards);need(W.sha(f.read_bytes())==W.sha(raw),'typed environment intent changed')
    except Exception:
        if f.is_file() and not f.is_symlink() and W.sha(f.read_bytes())==W.sha(raw):f.unlink()
        raise
    return dict(mode=mode,output={**declared,'sha256':W.sha(raw)},provider_authorized=False,production_release=False)
def gate(c):
    a=c.m.d['artifacts'][c.id];mode=a['kind'];rule='NEI-01' if mode==REQUEST else 'NEI-02'
    def row(v,msg):return [dict(rule=rule,verdict=v,entity=c.id,shot='all',unit='artifact',units=[c.id] if v=='PASS' else [],missing=[] if v=='PASS' else [c.id],observed=msg,expected='exact current approved source work scope and separate typed design command; distinct current owner/reviewer intent only',evidence=dict(kind='declared' if v=='NEEDS REVIEW' else 'measured',source='actual current source work/tool pins and scoped independent partition intent',checker=WORKER,checker_version=RULES,artifact=c.id,version=a['version'],fingerprint=a['fp'],sha256=a['sha256']))]
    try:
        NLA.grant(c.m);m=Manifest(c.m.path,project=c.m.project,trust=c.m.trust);rec=PC.exact(m,c,c.id)
        if mode==REQUEST:need(data(rec,c.id)==context(m,c,rec,PC.selected(a),PC.guarded(a)),'wrong exact environment intent request')
        else:replay(m,c,rec,c.id)
        need(rec==PC.exact(Manifest(m.path,project=m.project,trust=m.trust),c,c.id),'environment source/tool scope changed')
        return row('PASS','exact typed environment partition metadata only; no provider disclosure/authorization')
    except (Hold,NLA.Hold,PC.Hold) as e:return row('NEEDS REVIEW',str(e)[:240])
    except Exception as e:return row('FAIL',str(e)[:240])

REGISTRY=[dict(id=i,family='native-environment-intent',department='background',purpose=p,applies_to=['studio'],checker=WORKER+':gate',inputs=[EJ.KIND,*TOOL,REQUEST,INTENT],unit='artifact',tolerance='exact current source and distinct design command/tool/owner/reviewer scope',tolerance_source='immutable authorized current work and signed partition roster',severity='blocking',controls=[],no_control_reason='actual source owner/reviewer and provider enrollment not authorized; data-only tests not live evidence',faults=f) for i,p,f in [('NEI-01','exact current source work and design-specific tool request',['f_native_environment_intent:test_exact_design_command_never_cel','f_native_environment_intent:test_no_new_source_root_and_exact_native_profile']),('NEI-02','complete disjoint independently scoped environment dispatch intent',['f_native_environment_intent:test_complete_disjoint_partition_and_alias_refusal','f_native_environment_intent:test_current_response_exact_owner_review_and_partition','f_native_environment_intent:test_legacy_raw_intent_actual_dispatch_refused','f_native_environment_intent:test_typed_intent_work_order_exact_replay'])]]
