"""Native lighting for an ordinary chapter scene.

Plan only existing workers. A static stage cannot supply a light value or
stand in for an independently signed answer on the exact current request.
"""
from studio import department_graph as DG, run as RUN, role_output as RO
from studio import scene_pipeline_requests as SP
from render import native_light_authoring as NL, environment_frame_plan as E
from world import native_layout_authoring as NLA, environment_art_jobs as EJ, source_proof as WSP
from motion import worker as W

need = SP.need


def _typed_packet(graph,evidence,key):
    """Only the source proof's own selected private response may occupy slot six."""
    from studio import typed_directive_intake as I
    parents = evidence[:6]+evidence[7:]
    q = I.replay(graph,parents)
    need(q and q['needs'][5]=='src-'+key and q['id']==evidence[6],
         'foreign, stale or missing typed directive response')
    return parents


def extend_local_requests(add, local, work, environment, by, owners, selected, guards, requests,
                          *,typed_graph=None):
    """Use the same continuation add/reuse function and exact local layout.

    Inspect resolved selections for registered stages, closed requests for
    pending stages. A wind proof or a chapter-wide common ancestor is not
    the proof selected by these particular world directives.
    """
    def result(roles, holds):
        return dict(roles=roles, holds=holds, can_execute=False, production_release=False)

    keys = ('plan','stage','motion','camera','picture','background_layout_request',
            'background_layout_result','background_layout')
    missing = [k for k in keys if not local.get(k)]
    if not environment.get('world-directives'):
        missing.append('world-directives')
    if missing:
        return result({}, ['missing local lighting inputs: '+', '.join(missing)])
    scene = local['scene']
    p,s,m,c,picture,lq,lr,layout = [local[k] for k in keys]
    directive = environment['world-directives']
    source,reading,authority = [work[k]['id'] for k in ('normalized','reading','source_authority')]
    need(local.get('world_directives',directive)==directive
         and environment.get('picture-plan')==picture,'foreign lighting scene inputs')
    pending = {q['id']:q for q in requests}

    def parents(i, mode):
        sid,_ = owners[i]
        if sid in by:
            st = by[sid]
            need(not st.get('diagnostic') and RUN.coordinator_mode(st)==mode
                 and len(st['makes'])==1 and st['makes'][0]['id']==i,
                 'wrong local lighting producer for '+i)
            return list(selected[sid]), list(guards[sid])
        q = pending[sid]
        need(q['mode']==mode and q['params']['output_id']==i, 'wrong pending local lighting role')
        ids = q['inputs']
        siblings = [x for x,(owner,_) in owners.items() if owner in q['needs'] and x not in ids]
        return ids,siblings

    need(parents(layout,EJ.LAYOUT_MODE)==([m,c,picture,lq,lr],[])
         and parents(lr,NLA.RESULT)==([lq],[])
         and parents(lq,NLA.REQUEST)==([source,authority,p,s,m,c,picture,directive],[]),
         'background layout does not select the exact chapter scene')
    d,protected = parents(directive,RUN.APPROVED_DIRECTIVES_MODE)
    need(len(d)==5 and d[:3]==[p,s,m] and len(protected)==1
         and owners[protected[0]][1]['kind']=='approved-continuity-compile'
         and local.get('continuity_compile',protected[0])==protected[0],
         'wrong scene or missing continuity guard for lighting')
    raw,proof = d[3:]
    need(local.get('world_evidence',proof)==proof and proof!=local.get('wind_evidence')
         and owners[proof][1]['kind']==WSP.KIND, 'wrong lighting world evidence')
    evidence,turn = parents(proof,WSP.MODE)
    need(len(evidence)>=7 and evidence[:6]==[source,reading,p,s,m,raw]
         and owners[raw][1]['kind']=='data'
         and len(turn)<=1 and all(owners[i][1]['kind']=='grounded-turn-force-authority' for i in turn),
         'lighting proof does not bind the original story, reading, local geometry and raw directive')
    if owners[evidence[6]][1]['kind']!='data':
        from studio import typed_directive_intake as I
        from series import scene_asset_source as SAS
        need(typed_graph is not None and owners[evidence[6]][1]['kind']==I.KIND
             and typed_graph[0]==by and typed_graph[4:]==(selected,guards)
             and work['source_authority']['kind']==SAS.SOURCE,
             'non-original or unverified private lighting input')
        _typed_packet(typed_graph,evidence,I.WORLD)
    refs = sorted([source,proof])
    need(owners[source][1]['kind']=='story-source' and len(set([layout,*refs]))==3,
         'lighting requires the exact normalized story and world evidence')

    def declare(key,suffix,mode,ids):
        # Never silently add a second light on the same layout merely
        # because one declaration selected a stale or guard-only source.
        hits = [i for i,(sid,o) in owners.items() if o['kind']==mode and sid in by
                and (layout in selected[sid] or layout in guards[sid])]
        need(len(hits)<=1, 'ambiguous lighting declarations on one scene layout')
        params = {'scoped':True} if mode==E.LIGHT else {}
        if hits:
            i = hits[0]
            sid = owners[i][0]
            _,dept,outputs = DG.declaration(mode,sid,dict(params,output_id=i))
            need(parents(i,mode)==(ids,[]) and by[sid]['makes']==outputs
                 and by[sid]['department']==dept,'foreign or unscoped lighting declaration')
        i = add(scene,suffix,mode,ids,params=params)
        need((not hits or hits==[i]) and i not in ids and local.get(key,i)==i,
             'lighting declaration collision')
        return i

    request = declare('light_request','light-request',NL.REQUEST,[layout,*refs])
    light = declare('light','light',E.LIGHT,[layout,request,*refs])
    roles = dict(light_request=request, light=light, light_world_evidence=proof)
    missing = [k for k in (layout,request,light) if owners[k][0] not in by]
    return result(roles, ['lighting declarations require a current signed layout, owner light packet, '
                          'independent light review and measured physical evidence'] if missing else [])


def native_receipt(st,w,files,inputs=None,guards=None):
    """Exact native chapter branch of lineage.environment_matches.

    Only the existing worker's scoped output and original ordered source
    roles qualify. Preserve the separate legacy intent branch in lineage.
    """
    try:
        from studio import lineage as LN, receipt_binding as RB
        o = st['makes'][0]
        expected = dict(id=o['id'],kind=E.LIGHT,path=RO.scoped(o['id'],E.LIGHT_PATH))
        if (RUN.coordinator_mode(st)!=E.LIGHT or st.get('guard_inputs') or o!=expected
                or set(files)!={o['path']}):
            return False
        record = LN.exact_file_evidence(files,o['path'])
        selected = w['selected']
        ids = [p['id'] for p in selected]
        if not (len(ids)==len(set(ids))==4 and ids==st['inputs'] and ids[2:]==sorted(ids[2:])
                and [p['kind'] for p in selected[:2]]==['background-layout',NL.REQUEST]
                and {p['kind'] for p in selected[2:]}=={'story-source',WSP.KIND}):
            return False
        _,guard_pins = LN.exact_receipt_inputs(st,w,inputs,guards)
        if any(p['kind']!='code' for p in guard_pins.values()):
            return False
        return (type(w['states']) is int and w['states']>0 and RB.same(w,dict(
            format=E.RULES, mode=E.LIGHT, output=dict(o,sha256=record['sha256']),
            selected=selected, guards=w['guards'], states=w['states'], source_intent=selected[1],
            physical_light_approved=False, production_eligible=False,
            authority='SIGNED_AUTHOR_LIGHT_DESIGN_ONLY')))
    except (ValueError,KeyError,TypeError,IndexError,AttributeError):
        return False


def request_scope(z, work, pins, request, grant):
    """Compare a witnessed request with its exact local source projection."""
    def current(i,kind):
        p = SP.pin_shape(pins[i],kind)
        need(p['id']==i,'wrong registered lighting identity')
        return p
    scene = z['scene']
    item = [x for x in work['scene_scope']['scenes'] if x['scene']==scene]
    need(len(item)==1,'missing or duplicate canonical lighting scene')
    origin = item[0]
    need(request['format']==NL.RULES and request['layout']==current(z['background_layout'],'background-layout')
         and request['authority']=='CURRENT_LAYOUT_AUTHORING_REQUIREMENTS_ONLY'
         and request['physical_light_verified'] is False and request['production_release'] is False,
         'foreign layout or wrong lighting authority')
    sources = [work['normalized'],current(z['light_world_evidence'],WSP.KIND)]
    need(request['sources']==sorted(sources,key=lambda p:p['id'])
         and request['source_grant']==grant and grant['event']==work['source_event'],
         'wrong lighting evidence, source order or grant')
    p = request['source_projection']
    need(p['origin']=='canonical-chapter-panels' and p['scene']==scene
         and p['runtime']==current(z['runtime_plan'],RUN.CHAPTER_RUNTIME_MODES[1])
         and p['metric_return']==current(z['local_metric'],RUN.CHAPTER_LOCAL_METRIC_MODES[1])
         and p['source_event']==work['source_event'] and p['source']==work['normalized']
         and p['reading']==work['reading'] and p['chapter_source']==work['source']
         and p['chapter_record']==work['chapter_record'] and p['source_units']==origin['source_units']
         and p['source_panels']==origin['panel_ids'] and p['source_panel_roles']==origin['panel_roles'],
         'foreign chapter lighting projection or panel evidence')
    for value in (p['source'],p['reading'],p['chapter_source'],p['chapter_record']):
        SP.exact_pin(pins,value)
    need(type(request['source_claim_count']) is int and request['source_claim_count']>0
         and W.ishex(request['source_claims_sha256']), 'missing exact layout light/material claims')
    states = request['states']
    need(type(states) is list and states and len({(v['location'],v['state']) for v in states})==len(states),
         'empty or duplicate light states')


def _signed_packet(m, request, pin):
    """Read the two decisions on the existing request. Never issue either."""
    from studio.reader_attestation import principal_identity
    a = m.d['artifacts'][pin['id']]
    need(NL.PC.pin(a)==pin and a['draft'] is False,'stale native light request')
    owner = NL.signed(m,a,NL.OWNER,NL.OWNER_RULE,'owner')
    reviewer = NL.signed(m,a,NL.REVIEW,NL.REVIEW_RULE,'reviewer')
    scope = m.d['source']
    packet = NL.packet_shape(owner['evidence'][0]['packet'],request,pin)
    need(owner['evidence']==NL.owner_evidence(packet) and reviewer['evidence']==NL.reviewer_evidence(packet)
         and packet['author']==owner['by']==scope['by'] and scope['key_id']==owner['key_id']
         and reviewer['key_id']!=owner['key_id']
         and principal_identity(reviewer['by'])!=principal_identity(owner['by']),
         'wrong light response, source owner or independent reviewer')
    def observed(v):
        return dict(signer=v['by'],key_id=v['key_id'],event=v['event'],
                    evidence_sha256=W.sha(W.canon(v['evidence'])))
    return packet, observed(owner), observed(reviewer)


def registered(m, project, continuation, work, pins, envelope):
    """Called only inside authorized registered chapter discovery.

    An unsigned or absent item can never become evidence because a static
    proposal exists. Use the existing same-process approval and lineage
    resolver for each metadata envelope, then bind its actual contents.
    """
    from studio import media_authority as MA
    need(continuation['can_execute'] is False and continuation['production_release'] is False,
         'static chapter continuation required')
    reports,holds = {},[]
    seen = set()
    for z in continuation['scenes']:
        key = z['scene']
        need(key not in reports,'duplicate lighting scene')
        report = reports[key] = dict(status='HELD',production_release=False)
        try:
            for item in ('background_layout','light_request','light'):
                if item not in z:
                    raise SP.Missing('missing local lighting declaration '+item)
                need(z[item] not in seen,'repeated local lighting declaration '+item)
                seen.add(z[item])
            request_id,light_id = z['light_request'],z['light']
            if request_id not in pins:
                raise SP.Missing('current approved layout and independently signed light request required')
            WSP.require_local_scope(m,project,[request_id])
            e,req = envelope(request_id,NL.REQUEST,NL.REQUEST)
            pin,doc = SP.document(e,NL.REQUEST,pins)
            need(pin['id']==request_id and doc==req,'foreign current lighting request')
            request_scope(z,work,pins,req,NLA.grant(m))
            need(req['source_projection']['work']==pins[continuation['global_roles']['metric_work']],
                 'lighting came from another chapter work order')
            packet,owner,reviewer = _signed_packet(m,req,pin)
            report['signed_request'] = pin
            if light_id not in pins:
                raise SP.Missing('current registered light design and physical measurement required')
            ed,d = envelope(light_id,E.LIGHT,E.LIGHT)
            light,doc = SP.document(ed,E.LIGHT,pins)
            need(light['id']==light_id and doc==d and d['format']==NL.LOCAL_FORMAT
                 and d['authority']=='AUTHOR_DECLARED_DIRECTIONAL_CANDIDATE'
                 and d['source_request']==pin and d['states']==packet['states']
                 and d['physical']==packet['physical'] and d['owner']==owner and d['reviewer']==reviewer
                 and all(d[k]==req[k] for k in ('layout','sources','source_projection',
                                                'source_claims_sha256','source_claim_count')),
                 'wrong chapter design, state roster or signed light packet')
            report.update(status='CURRENT_REGISTERED_LIGHT',light=light)
        except (KeyError,IndexError,TypeError,AttributeError,ValueError,OSError,MA.Refused) as e:
            report['reason'] = str(e)[:200]
            holds.append(dict(scope=key,reason='lighting held: '+report['reason']))
            need(z.get('scene_completion') not in pins,
                 'scene completion cannot substitute for missing lighting evidence')
    return dict(continuation, lighting=reports, holds=continuation['holds']+holds)
