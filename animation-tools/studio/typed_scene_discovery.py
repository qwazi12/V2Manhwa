"""Continue the signed typed advance after every local layout has returned.

The source roster is fixed before signing. Discovery inspects only selected
JSON under current authority. An existing diagnostic narrator handoff remains
diagnostic. No worker, PCM operation, signature or release is requested.
"""
import os
from pathlib import Path

from manifest import Blocked, Manifest, dependency_refs, record_fingerprint
from gateset import witness, witness_rows
from studio import typed_audio_intent as audio, typed_layout_discovery as D

SP, W, RUN, CA, MA, CEL, LN = D.SP, D.W, D.RUN, D.CA, D.MA, D.CEL, D.LN
LM, L, need = SP.LM, SP.L, SP.need
MODEL = 'src-segment-model'
MODEL_ROLE = 'native-segment-model'
# The repository's anatomical_segment_model_v1.json engineering envelope.
MODEL_SHA256 = '2f7ae4124965ddb5714e786b7e392b8a562873c6e94ec30cb13ca0a2a4645bf1'


def attach_model(spec,source_stage):
    """Called once by the original factory. Never extend a signed grant."""
    if D.intake.FIELD in spec:
        D.intake.check_spec(spec)
        need(W.MODEL.resolve(strict=True)==W.MODEL,'expected the original shipped segment model')
        source_stage('segment-model',dict(path=str(W.MODEL),sha256=MODEL_SHA256),department='motion')


def _model_id(home,by,out):
    """Match the sole shipped source to the factory stage and runner artifact."""
    path = str(W.MODEL)
    expected = dict(id=MODEL,department='motion',kind='data',files=[path],
                    assets={path:{'sha256':MODEL_SHA256,'is':'exact caller-pinned segment-model'}})
    models = [(sid,o) for sid,items in out.items() for o in items if o.get('source')
              and (o['path']==path or o.get('hash')==MODEL_SHA256)]
    need(len(models)==1 and models[0][0]==MODEL and len(out[MODEL])==1
         and by[MODEL]==expected and models[0][1]['kind']=='data'
         and models[0][1]['path']==path and models[0][1]['hash']==MODEL_SHA256
         and [models[0][1]['id']]==RUN.stage_artifact_ids(expected,home),
         'one exact locked segment model required')
    return models[0][1]['id']


def model_bindings(project,home,by,out,rules):
    """Only the typed factory's existing layout roots can claim this model."""
    from studio import production_contract as PC
    layout = [s for s in by if s.startswith('src-'+D.intake.PREFIX)]
    if not layout and MODEL not in by:
        return {}
    need(layout and project.get('source',{}).get('origin')==D.layout.SAS.OS.ORIGIN
         and rules.get(MODEL_ROLE)==PC.Role(MODEL_ROLE,'motion',(('data',1),),mode='supplied'),
         'original typed layout and supplied segment model role required')
    for sid in layout:
        item, = out[sid]
        need(item.get('source') and item['kind']=='data' and PC.hash_ok(item['hash'])
             and by[sid]['department']=='layout' and not by[sid].get('diagnostic')
             and sid=='src-'+D.intake._label(item['id']),
             'foreign typed layout root')
    _model_id(home,by,out)
    need(W.MODEL.resolve(strict=True)==W.MODEL and W.MODEL.stat().st_nlink==1
         and W.regular(str(W.MODEL),'shipped segment model')[0]==MODEL_SHA256,
         'changed or aliased shipped segment model')
    return {MODEL_ROLE:[MODEL]}


def verify_model(project,scope,home,by,out,rules):
    if 'character_order_scope' not in project or scope['source_mode']!='typed-text':
        return
    expected = model_bindings(project,home,by,out,rules)
    bound = scope['bindings']
    need({k:v for k,v in bound.items() if k==MODEL_ROLE}==expected
         and MODEL not in scope['auxiliary']
         and not any(MODEL in ids for k,ids in bound.items() if k!=MODEL_ROLE),
         'changed, missing or reused typed segment model binding')


def selection(project,home,graph,fields,plan,work):
    """Accept only the replayed source-ordered layout bindings, no ID choices."""
    by,out,_,anc,selected,guards = graph
    owners = {o['id']:sid for sid,items in out.items() for o in items}
    need(not plan['requests'] and plan['project']==project and plan['can_execute'] is False
         and plan['production_release'] is False,'layout declarations still pending')
    rows = plan['scene_bindings']
    need(rows and [r['scene'] for r in rows]==[j['scene'] for j in work['scenes']]
         and len({r['scene'] for r in rows})==len(rows),'incomplete or reordered layout scenes')
    expected = set()
    for row in rows:
        rev,result = row['metric_review'],row['metric_return']
        for i,mode in ((rev,LM.REVIEW),(result,LM.RETURN)):
            sid = owners[i]
            need(i not in expected and by[sid]['run']==['{py}',LM.WORKER,mode]
                 and by[sid]['makes']==[LM.declaration(mode,i)]
                 and not by[sid].get('diagnostic') and not guards[sid],'foreign local layout producer')
            expected.add(i)
        need(list(selected[owners[result]])==[rev] and fields['metric_work'] in selected[owners[rev]],
             'layout return does not select its original review')
    need(expected=={o['id'] for items in out.values() for o in items if o['kind'] in LM.MODES},
         'extra or omitted local layout producer')
    audio.exact_stage(project,home)
    intent, = out[audio.ROOTS[0]]
    need(out[audio.ROOTS[2]][0]['id']==work['raw_source']['id']
         and out[audio.ROOTS[2]][0]['hash']==work['raw_source']['sha256'],
         'audio check does not select the original story')
    model = _model_id(home,by,out)
    extra = [audio.KIND,model,*[r['metric_return'] for r in rows]]
    sids = {owners[i] for i in extra}
    sids.update(set().union(*(anc[s] for s in sids)))
    need({owners[i] for i in fields['metric_documents']}<=sids,'layout intake omitted from review')
    return rows,intent['id'],model,extra,sids


def timing_id(graph,mode):
    by,out,_,_,selected,guards = graph
    hits = [(s,o) for s,items in out.items() for o in items if o['kind']==L.KIND]
    if mode=='wordless':
        need(not hits and not any(o['kind']==L.G.KIND for items in out.values() for o in items),
             'wordless source cannot select a narrator')
        return None
    need(mode=='spoken' and len(hits)==1,'one existing reviewed original narrator timing required')
    sid,o = hits[0]
    need(by[sid].get('diagnostic') is True and by[sid]['run']==['{py}',L.WORKER,L.MODE]
         and by[sid]['makes']==[L.declaration(o['id'])] and not guards[sid]
         and L.roles(v['kind'] for _,v in selected[sid].values()),'foreign local narration producer')
    for (i,(producer,_)),module in zip(selected[sid].items(),(L.G,L.JR)):
        need(by[producer].get('diagnostic') is True and not guards[producer]
             and by[producer]['run']==['{py}',module.WORKER,module.MODE]
             and by[producer]['makes']==[module.declaration(i)],'wrong reviewed narrator inputs')
    need(sum(o['kind']==L.G.KIND for items in out.values() for o in items)==1,
         'ambiguous reviewed global narrator')
    return sid


def _read(m,i,pin,*modes):
    MA.active(*modes)
    need(CEL.pin(m.d['artifacts'][i])==pin and pin['id']==i,'stale selected metadata pin')
    path = Path(os.path.abspath(m.file(i)))
    need(path.suffix.lower()=='.json','selected JSON metadata required')
    digest,raw = W.regular(str(path),'current typed scene metadata',capture=True)
    need(digest==pin['sha256'],'selected metadata changed')
    return dict(pin=pin,raw=raw)


def _timing(m,project,graph,stages,grant,sid,intent,work):
    """Use only the existing independently reviewed diagnostic clock.

    The current runner already checked the original audio. Check its exact
    same-process findings and the separate enrolled review again here.
    """
    by,out,_,anc,selected,guards = graph
    rows = {r['stage']:r for r in stages}
    required = anc[sid]|{sid}
    private = [s for s in required if 'run' in by[s] and RUN.media_stage(by[s])]
    need(all(r in grant['stages'] for r in MA.roster(project,private,RUN.coordinator_mode,RUN.MEDIA_MODES)),
         'narration ancestry outside current scope')
    for s in required:
        states = ('REGISTERED',) if 'files' in by[s] else ('RAN','CURRENT')
        need(rows[s]['state'] in states and rows[s]['makes']==[o['id'] for o in out[s]],
             'incomplete current narration stage')
    o, = by[sid]['makes']
    i = o['id']
    records = m.d['artifacts']
    def pin(j):
        return CEL.pin(records[j])
    def findings(j,module,prefix):
        a = records[j]
        rows = witness_rows(m,j,a['version'],a['fp'],module.KIND,module.RULES)
        need(a['draft'] is True and rows and [(r['rule'],r['verdict']) for r in rows]==
             [(prefix+'-01','PASS'),(prefix+'-02','NEEDS REVIEW')], 'unwitnessed diagnostic clock')
    with MA.stage_scope(m,project,L.MODE,o):
        L.authorized(m,project,o,list(selected[sid]))
        # These artifacts are intentionally diagnostic, so they cannot be
        # passed to CEL.approved or promoted to ordinary layout evidence.
        scope = m._all_upstream(i)|{i}
        owners = {v['id']:(s,v) for s in required for v in out[s] if v['kind']!='code'}
        need({j for j in scope if records[j]['kind']!='code'}==set(owners),'foreign narrator ancestry')
        for j,(s,v) in owners.items():
            a = records[j]
            need(a['kind']==v['kind'] and a['id']==j and a['fp']==record_fingerprint(a)
                 and a['draft'] is bool(by[s].get('diagnostic'))
                 and all(all(records[r['id']][k]==value for k,value in r.items()) for r in dependency_refs(a))
                 and [k for k in CEL.selected(a) if records[k]['kind']!='code']==
                     [k for k,(_,q) in selected[s].items() if q['kind']!='code']
                 and {k for k in CEL.guarded(a) if records[k]['kind']!='code'}==
                     {k for k,(_,q) in guards[s].items() if q['kind']!='code'},
                 'stale or misclassified narration dependency')
        need(not m.unwitnessed([i],RUN.PL.POLICY,witness(m))
             and not LN.unproven(m,[i],project['stages']),'current narrator witness or receipt missing')
        findings(i,L,'SNL')
        env = _read(m,i,pin(i),L.MODE)
        t = W.exact_json(env['raw'],'current narrator timing')
        gi,ji = selected[sid]
        gs = selected[sid][gi][0]
        need(t['reviewed_global']==pin(gi) and t['local_source_jobs']==pin(ji)
             and t['source_scope_sha256']==W.sha(W.canon(m.source_scope()))
             and not t['source_timing']['gap_ownership']['missing_local_source_fragments']
             and t['source_event']==work['source_event'] and not guards[gs],
             'wrong narrator source grant or local jobs')
        jobs = W.exact_json(_read(m,ji,pin(ji),L.MODE)['raw'],'narrator source jobs')
        need(all(jobs[k]==work[k] for k in ('source','reading')),'foreign narrator original or reading')
        with MA.stage_scope(m,project,L.G.MODE,L.G.declaration(gi)):
            L.G.authorized(m,project,L.G.declaration(gi),list(selected[gs]))
            findings(gi,L.G,'SNRG')
            def doc(j):
                need(j in owners and records[j]['kind']!=L.G.AUDIO,'foreign or non-metadata narrator record')
                return W.exact_json(_read(m,j,pin(j),L.G.MODE)['raw'],'reviewed narrator metadata')
            global_doc = doc(gi)
            ri,ai = selected[gs]
            need(global_doc['requirements']==pin(ri) and global_doc['original_audio']==pin(ai)
                 and global_doc['source_event']==work['source_event']
                 and global_doc['source_scope_sha256']==t['source_scope_sha256'],'foreign global clock')
            req = doc(ri)
            if 'scene_sound' in req:
                need(req['scene_sound']==pin(req['scene_sound']['id']),'foreign scene sound predecessor')
            audio_source = req if 'scene_sound' not in req else doc(req['scene_sound']['id'])
            md = req['original_metadata']
            need(audio_source['global_audio_intent']==intent and md==pin(md['id'])
                 and req['source_event']==work['source_event'],'foreign reviewed narration inputs')
            review = m.verdict(ri,L.G.REVIEW,L.G.RULES)
            w = review['evidence'][0]['witness']
            expected = L.G.reviewer_row(req,pin(ri),pin(ai),doc(md['id'])['text'],w['original_pcm'],
                                        w['word_gap_source_meaning']['review'],w['speaker_treatment'])
            v = L.G.independent(m,ri,expected)
            need(global_doc['independent_review']['event']==v['event']
                 and global_doc['independent_review']['evidence_sha256']==W.sha(W.canon(expected)),
                 'changed independent narrator review')
        return env


def _returns(m,project,graph,rows,owners,pins,work_pin):
    result = []
    for r in rows:
        review,i = r['metric_review'],r['metric_return']
        with MA.stage_scope(m,project,LM.REVIEW,graph[0][owners[review][0]]['makes']):
            d = W.exact_json(_read(m,review,pins[review],LM.REVIEW)['raw'],'layout review')
            decisions = LM.verify_reviews(m,m.d['artifacts'][review],d)
        with MA.stage_scope(m,project,LM.RETURN,graph[0][owners[i][0]]['makes']):
            e = _read(m,i,pins[i],LM.RETURN)
            returned = W.exact_json(e['raw'],'layout return')
            need(returned['review']==pins[review] and returned['work']==work_pin
                 and returned['proof']['scene']==r['scene'] and returned['reviews']==decisions
                 and returned['proof']==d['proof'],'layout review or return changed')
        result.append(dict(scene=r['scene'],record=e))
    return result


def after_layout(m,project,home,project_path,base_sha,stages,graph,fields,inputs,plan,*,review=None):
    """Called inside typed_layout_discovery after complete layout declaration replay."""
    phase = 'current signed typed source and exact private scope required'
    try:
        MA.active(SP.M.MODE)
        need(type(m) is Manifest and m.trust==MA.SG.PINNED.resolve() and m.project==project['name'],phase)
        target,declared = D._target(project)
        grant = MA.require(m,project,SP.M.MODE,declared)
        need(grant['project_sha256']==base_sha and m.source_ok(),phase)
        phase = 'all current local layout declarations, original audio check and locked segment model required'
        need(graph[0]=={s['id']:s for s in project['stages']} and D.selection(graph,target)[0]==fields,phase)
        work = W.exact_json(inputs['metric_work']['raw'],'metric work')
        rows,aid,model,extra,sids = selection(project,home,graph,fields,plan,work)
        phase = 'current signed layout reviews and returns for every scene, audio and model evidence required'
        D._roster(graph,sids,stages,grant)
        pins,products,owners = D._records(graph,sids,fields,m.d['artifacts'],m.d['source'],extra=extra)
        def replay():
            MA.active(SP.M.MODE)
            need(Manifest(m.path,project=m.project,trust=m.trust).d==m.d and m.source_ok()
                 and all(LN.proven(m,i,graph[0][owners[i][0]]) for i in products),phase)
            audio._replay(m,project)
            CEL.approved(None,m,extra)
        replay()
        wp,actual = SP.document(inputs['metric_work'],SP.M.KIND,pins)
        ip,_ = SP.document(inputs['intrinsic'],SP.I.KIND,pins)
        need(wp==pins[fields['metric_work']] and ip==work['intrinsic'] and actual==work
             and work['source_event']==m.d['source']['event'],phase)
        returned = _returns(m,project,graph,rows,owners,pins,wp)
        intent = _read(m,aid,pins[aid],SP.M.MODE)
        mode = W.exact_json(intent['raw'],'original audio choice')['narration']
        phase = 'exact original audio choice and matching independently reviewed narrator timing required'
        sid = timing_id(graph,mode)
        timing = _timing(m,project,graph,stages,grant,sid,pins[aid],work) if sid else None
        phase = 'current scene returns, original clock or ordinary scene prerequisites do not agree'
        packet = dict(metric_work=inputs['metric_work'],intrinsic=inputs['intrinsic'],metric_returns=returned,
                      audio_intent=intent,segment_model=pins[model],narrator_timing=timing)
        successor = SP.from_manifest(m,project,home,packet)
        need(successor.get('can_execute') is False and successor.get('production_release') is False
             and [r['scene'] for r in successor['ordinary_scenes']]==[r['scene'] for r in rows],phase)
        local_plans = []
        if rows and 'character_order_scope' in project:
            from studio import typed_plan_bindings as TP
            current = {i:CEL.pin(a) for i,a in m.d['artifacts'].items()}
            local_plans = TP.from_result(project,home,packet,current,successor)
        phase = 'layout, audio or original source scope changed during continuation'
        replay()
        if sid:
            need(_timing(m,project,graph,stages,grant,sid,pins[aid],work)==timing,phase)
        MA.active(SP.M.MODE)
        if not successor['requests']:
            if local_plans:
                from studio import typed_scene_successor as TSS
                return TSS.after_scenes(m,project,home,project_path,base_sha,stages,
                                        graph,packet,successor,local_plans,review=review)
            return CA.held('ordinary scene stages already declared; current independent scene review required')
        phase = 'changed graph or append-only scene proposal unavailable'
        need(review is None,'review cannot write any successor')
        path = CA.store_next(project_path,successor['project'],base_sha)
        holds = [dict(scope='typed-scenes',reason=x) for x in successor['holds']]
        if timing is not None:
            holds.append(dict(scope='SNL-02',reason='Narrator timing is diagnostic. Local speech and native action review remain required.'))
        return dict(format=CA.FORMAT,status='NEXT_EXACT_GRAPH_PREPARED_NOT_EXECUTED',
                    holds=holds,local_plans=local_plans,
                    request_count=len(successor['requests']),next_project=path,provider_authorized=False,
                    production_ready=False,release_authorized=False,executed_next_graph=False)
    except (ValueError,KeyError,TypeError,AttributeError,IndexError,OSError,Blocked,RUN.Invalid):
        return CA.held(phase)
