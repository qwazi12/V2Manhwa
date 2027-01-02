"""Prepare or resume an ordinary typed story with separate scene plans.

The entry, report and current continuation are independently pinned.
Metadata planning does not launch a worker. Only an explicitly selected
registered output can resume work under its existing owner authority.
"""
import argparse
import json
from pathlib import Path

from studio import chapter_advance as CA, chapter_advance_entry as AE
from studio import media_authority as MA, next_metadata as NM, production_launch as L
from studio import studio_app as APP, typed_return_requests as TR

PC,RUN,need = NM.PC,APP.RUN,APP.need
FORMAT = 'typed-story-advance-1'


def _result(reason,**values):
    return dict(format=FORMAT,status='HELD',reason=reason,production_ready=False,
                release_authorized=False,provider_authorized=False,executed_next_graph=False,
                production_release=False,**values)


def _destination(path,pin,name):
    from studio import typed_choice_resume as C
    return C.output_name(name,pin) if Path(path).name=='choice-entry-'+pin+'.json' else name


def _entry(path,pin,report_pin,*,reviewed=False):
    p,raw = L.pinned(path,pin)
    home = p.parent
    spec = APP.ENTRY.parse(raw,'entry spec')
    need(spec['mode']=='typed-text' and spec['format']==APP.ENTRY.FORMAT
         and APP.ENTRY.ID.fullmatch(spec['name']) and spec['seconds']=='natural'
         and spec['factory'].get('typed_scene_source_authority') is True,
         'Natural typed story with an original scene source required.')
    need(('reader_prefix' in spec)==reviewed,'Resume staged reading from the pinned original entry.')
    suffix = '-reviewed-entry-report.json' if reviewed else '-entry-report.json'
    destination = _destination(p,pin,spec['name'])
    successor = destination!=spec['name']
    if successor:
        need('typed_scene_design_choices' in spec['factory'] and raw==APP.FACTORY.canon(spec),
             'Expected a canonical choice entry.')
    report = home/(destination+suffix)
    if report_pin is None:
        need(not report.exists() and not report.is_symlink(),
             'Resume with the saved entry report SHA-256. Existing metadata is never overwritten.')
        fresh = APP.ENTRY.entry(raw,pin,home,choice_outputs=successor)
        report_pin = PC.sha(APP.FACTORY.canon(fresh))
    _,data = L.pinned(report,report_pin,home)
    row = APP.ENTRY.parse(data,'entry report')
    need(row['format']=='chapter-project-entry-report-1' and row['entry_spec_sha256']==pin
         and row['production_blocking'] is True and row['name']==spec['name']
         and row['source']['sha256']==spec['source']['ref']['sha256'],
         'Report belongs to another source or entry.')
    APP.ref(spec['source']['ref'],home)
    ref = dict(path=str(report),sha256=report_pin)
    if row['project'] is None:
        return home,ref,row,None
    verified,base,current = APP.prepared(p,pin,report,report_pin)
    need(row==verified and current['production_blocking'] is True
         and row['project']==row['outputs']['project.json']
         and row['project']['path']==str(home/(destination+'-project.json')),
         'Prepared factory graph differs from the entry.')
    return home,ref,row,base


def _setup(home,row,base,*,resume=False):
    refs = row['outputs']
    orders = PC.strict(APP.ref(refs['department-orders.json'],home))
    need(type(orders['scenes']) is list and orders['scenes'] and orders['production_blocking'] is True and
         orders['production_release'] is orders['execution_authorized'] is orders['provider_authorized'] is False,
         'Original scenes with nonauthorizing department orders required.')
    raw = APP.ref(row['project'],home)
    ref = refs['production-scope.json']
    scope = APP.ref(ref,home)
    basis = PC.scope_data(scope,ref['sha256'],raw,base)
    need(basis['source_sha256']==row['source']['sha256'] and
         basis['source_mode']=='typed-text' and basis['rates']==[24,48,60]
         and basis['render_mode']==base['render_mode']=='ordinary-prop'
         and basis['character_mode']=='native-generated' and basis['sound_mode']=='procedural'
         and basis['audio_mode']=='wordless','Expected a wordless native original at 24, 48 and 60 fps.')
    result = NM.compose_ready(raw,scope,ref['sha256'],home,limit=128)
    need(result['execution_authorized'] is result['media_authorized'] is result['release_authorized'] is False
         and not result['limit_reached'],'Incomplete declaration closure, no execution authorized.')
    project = result['project']
    APP.verify_data_graph(project)
    need(not any(RUN.media_stage(s) for s in project['stages'] if 'run' in s),
         'A private stage cannot be run as story setup.')
    local = None
    if len(orders['scenes'])>1:
        from studio import typed_multi_setup as MS
        local = MS.prepare(home,row,orders,result)
    path = CA.store_next(row['project']['path'],project,row['project']['sha256'],existing_only=resume)
    return project,path,result['remaining'],dict(result['scope'],project_sha256=path['sha256']),local


def _append_only(base,project):
    n = len(base['stages'])
    need(isinstance(project.get('stages'),list) and len(project['stages'])>=n
         and PC.canon(dict(project,stages=project['stages'][:n]))==PC.canon(base),
         'The project changed the original source, design, rights, profile or setup stages.')
    tail = project['stages'][n:]
    if tail:
        need(TR.applies(base) and tail[0]['id'].startswith(TR.SOURCE+'-')
             and RUN.coordinator_mode(tail[0])==TR.DR.SOURCE_KIND
             and all('run' in s and 'files' not in s and not s.get('diagnostic') for s in tail),
             'Only a current typed continuation may extend the original setup.')
    return bool(tail)


def _data_manifest(project,home,target):
    """Verify the actual registered source and code paths before data work."""
    from manifest import Manifest
    from studio import production_desk as desk
    manifest = target/'manifest.json'
    need(manifest.is_file() and manifest.resolve(strict=True)==manifest and manifest.stat().st_nlink==1,
         'Current registered owner-signed source manifest required.')
    m = Manifest(manifest,project=project['name'],trust=APP.SG.PINNED)
    src = m.d['source']
    need(src.get('authorised') is True and src['origin']==project['source']['origin'],
         'Missing original owner source permission.')
    _,_,paths,issues = desk.actual_paths(project,home)
    roots = {r['id']:r for r in src['scope']['inputs']}
    registered = m.d['artifacts']
    actual = {i for i,a in registered.items() if not a['parents'] or i.startswith('src:') or a['kind']=='panel'}
    need(not issues and actual<=set(roots)==set(paths)
         and all(not ({r['id'] for k in ('parents','guard_parents')
                      for r in registered[i].get(k,())}-set(roots)) for i in roots)
         and all(roots[i]['kind']==kind and roots[i]['path']==str(path)
                 and (sha is None or roots[i]['sha256']==sha)
                 and m.file(i).resolve()==path for i,(path,kind,sha) in paths.items()),
         'Signed source inventory differs from the current data graph.')
    need(m.source_ok(),'Current owner signature for this exact original source required.')
    return m


def _data(project,home,ref,target,*,single=False):
    """The initial metadata-only project has no eligible media authorization.

    Only the real in-process runner can populate witnesses for the first
    private design return. Never load saved runner reports as evidence.
    """
    before = _data_manifest(project,home,target)
    result,code = RUN.run(ref['path'],target,quiet=True,release=None,dag=None,approved_media=False,
                          expected_project_sha=ref['sha256'])
    need(result.get('released') is None,'Unexpected release during story setup.')
    blocked = AE.blocked_stages(project,result.get('stages',[]))
    release = result.get('release',{})
    hold = CA.held('Current data-stage gates and owner source approval required.')
    if not release.get('source_authorised'):
        return code,hold,blocked
    decisions = False
    if single and blocked:
        from studio import typed_actor_owner_requests as owner
        decisions = owner.held_run(project,code,result,blocked)
    if (code not in (0,3) or blocked) and not decisions:
        return code,hold,blocked
    live = _data_manifest(project,home,target)
    need(live.d['source']==before.d['source'] and result['manifest_rev']==live.d['rev']
         and result['project']==project['name'] and result['stages']
         and L.pinned(ref['path'],ref['sha256'],home)[1]==APP.FACTORY.canon(project),
         'Story setup changed during current runner replay.')
    if decisions:
        try:
            summary = owner.pending(live,project,home,result['stages'])
            if summary and L.pinned(ref['path'],ref['sha256'],home)[1]==APP.FACTORY.canon(project):
                hold['owner_request'] = summary
        except (Exception,SystemExit):
            # Only the hold reason is public. No partial roster or private diagnostics.
            hold['holds'].append(dict(scope='original-design',reason='Current original design evidence and the complete owner decision group are required.'))
        return code,hold,blocked
    return code,TR.after_run(live,project,home,ref['path'],ref['sha256'],result['stages']),blocked


def _review(path,pin,home):
    """Check only the envelope here. The signed runner verifies the evidence."""
    from studio import independent_reviewer as R
    request = PC.strict(L.pinned(path,pin,home)[1])
    diagnosis = None
    if type(request) is dict and request.get('format')=='typed-review-diagnosis-1':
        R._exact(request,'format review desk')
        from studio import typed_review_desk as RD
        diagnosis = request['desk']
        RD.validate(diagnosis)
        request = request['review']
        need(type(request) is dict and request.get('reply') is not None,
             'A separate signed review reply is required before diagnosis.')
    R._exact(request,'proof reply')
    proof,reply = request['proof'],request['reply']
    R._exact(proof,'qualification assignment')
    R._exact(proof['qualification'],'commitment result')
    def packet(value,keys):
        R._exact(value,'body signed')
        R._exact(value['body'],keys)
        R.signed(value['signed'])
    packet(proof['qualification']['commitment'],'reviewer hidden_set_sha256 planted clean minimum_correct')
    packet(proof['qualification']['result'],'commitment_sha256 started planted_correct clean_correct')
    packet(proof['assignment'],'reviewer makers qualification_sha256 request_sha256 scope_id expires')
    body = proof['assignment']['body']
    R._identity(body['reviewer'])
    need(type(body['makers']) is list and body['makers'],'Missing attested maker roster.')
    for maker in body['makers']:
        R._identity(maker)
    if reply is not None:
        packet(reply,'assignment_sha256 payload_sha256 answers')
    return request if diagnosis is None else dict(request,diagnosis=diagnosis)


def _reader_proposal(initial,home,ref,target,common,envelope,proposal_pin,manifest_pin,*,prefix=None):
    """Read commitment pins only after the live order and its receipts replay."""
    from studio import typed_reader_resume as RR, typed_reader_commitments as RC
    m = _data_manifest(initial,home,target)
    manifest_before = RR._local(m.path)
    args = initial,home,ref,target
    if prefix is None:
        current = RR.checked(*args,m)
        need(current['missing']==RC.ROLE,'Current signed reader work orders required first.')
    else:
        from studio import typed_reader_pair as pair
        args = (*args,*prefix)
        current = pair.checked(*args)
        need(current['missing']==pair.REVEALS and current['pair_accepted'] is True,
             'A durably accepted commitment pair must precede any reader disclosures.')
    path,raw = L.pinned(*envelope,home)
    need(path.parent==home and path.suffix=='.json' and RR._local(path)[1]==envelope[1],
         'Separate local reader index required.')
    protocol = PC.strict(raw)
    if prefix is None:
        candidate,hold = RC.propose(*args,protocol)
    else:
        from studio import typed_reader_reveals as phase
        candidate,hold = phase.propose(*args,protocol)
    if prefix is None:
        need(hold['code']=='READER_COMMITMENT_SOURCE_CONSENT_REQUIRED'
             and hold['pair_accepted'] is hold['reveal_authorized'] is False
             and RR.checked(*args,m)==current,'Changed or already accepted reader commitments.')
    else:
        need(hold['code']=='READER_REVEAL_SOURCE_CONSENT_REQUIRED'
             and hold['commitment_set']==current['commitment_set']
             and hold['pair_sha256']==current['pair_sha256']
             and hold['reveal_accepted'] is hold['semantic_approved'] is False
             and pair.checked(*args)==current,'Changed pair or premature disclosure acceptance.')
    need(hold['scope_identity_sha256']==current['scope_identity_sha256']
         and hold['work_order']==current['work_order']
         and hold['roots_registered'] is hold['execution_authorized'] is hold['release_authorized'] is False
         and L.pinned(*envelope,home)[1]==raw,'Changed reader subjects or premature acceptance.')
    registering = proposal_pin is not None
    need(RR._local(m.path)==manifest_before and (not registering or
         (proposal_pin==hold['project_sha256'] and manifest_pin==manifest_before[1])),
         'Select the current project proposal and its unchanged manifest.')
    saved = CA.store_next(ref['path'],candidate,ref['sha256'],existing_only=registering)
    need(saved['sha256']==hold['project_sha256'] and saved['requires_fresh_exact_scope'] is True,
         'Different reader proposal.')
    if registering:
        from studio import typed_reader_registration as REG
        need(RR._local(Path(saved['path']))[1]==proposal_pin and L.pinned(*envelope,home)[1]==raw,
             'Changed reader index or saved proposal.')
        register = REG.register if prefix is None else REG.register_reveals
        registered,inventory = register(*args,protocol,
                                 prior_manifest_sha256=manifest_pin,proposal_sha256=proposal_pin)
        need(PC.canon(registered)==PC.canon(candidate) and inventory['roots_registered'] is True
             and inventory['expanded_source_authorized'] is False,'Changed reader inventory.')
        return _result('Current owner source permission for the expanded reader inventory required.',
                       source_inventory=inventory,reader_proposal=saved,**common)
    return _result(hold['reason'],reader_step=hold,reader_proposal=saved,
                   prior_manifest_sha256=manifest_before[1],**common)


def _reader_chain(current,home,ref,target,initial,prefix_ref):
    pair_project = dict(current,stages=current['stages'][:6])
    pair_ref = CA.store_next(prefix_ref['path'],pair_project,prefix_ref['sha256'],existing_only=True)
    return current,home,ref,target,initial,prefix_ref,pair_project,pair_ref


def _accountability_proposal(project,home,ref,target,initial,prefix_ref,common,document,proposal_pin,manifest_pin):
    """A review or attestation cannot be substituted for a reader's response."""
    from studio import typed_reader_disclosure as D, typed_reader_accountability as A
    from studio import typed_reader_registration as REG, typed_reader_resume as RR
    args = _reader_chain(project,home,ref,target,initial,prefix_ref)
    reviewing = len(project['stages'])==12
    check = D.checked if reviewing else D.checked_prefix
    register = REG.register_review if reviewing else REG.register_attestations
    code = ('READER_REVIEW_SOURCE_CONSENT_REQUIRED' if reviewing
            else 'READER_ATTESTATION_SOURCE_CONSENT_REQUIRED')
    stamp = RR._local(target/RR.SI.NAME)
    current = check(*args)
    need(current['status']=='HELD' and current['protocol_verified'] is True,
         'Complete current independent comparison required.')
    candidate,hold = A.propose(*args,document)
    need(hold['code']==code and all(PC.canon(hold[k])==PC.canon(current[k])
         for k in ('scope_identity_sha256','work_order','commitment_set','pair_sha256'))
         and hold['execution_authorized'] is hold['release_authorized'] is False
         and check(*args)==current and RR._local(target/RR.SI.NAME)==stamp,
         'Changed reader comparison or unauthorized successor.')
    installing = proposal_pin is not None
    need(not installing or (proposal_pin==hold['project_sha256'] and manifest_pin==stamp[1]),
         'Different reader proposal or prior manifest.')
    saved = CA.store_next(ref['path'],candidate,ref['sha256'],existing_only=installing)
    need(saved['sha256']==hold['project_sha256'] and saved['requires_fresh_exact_scope'] is True
         and RR._local(Path(saved['path']))[1]==saved['sha256'],'Changed accountability proposal.')
    if not installing:
        return _result(hold['reason'],reader_step=hold,reader_proposal=saved,
                       prior_manifest_sha256=stamp[1],**common)
    registered,inventory = register(*args,document,prior_manifest_sha256=manifest_pin,
                                    proposal_sha256=proposal_pin)
    need(PC.canon(registered)==PC.canon(candidate) and inventory['roots_registered'] is True
         and inventory['expanded_source_authorized'] is False,'Changed reader inventory.')
    return _result(inventory['reason'],source_inventory=inventory,reader_proposal=saved,**common)


def _setup_hold(project,remaining,common,entry):
    """Keep the registration offer and the resumed setup on the same boundary."""
    if TR.applies(project):
        return None
    missing = [{k:r[k] for k in ('role','status','blocker','detail','missing') if k in r}
               for r in remaining if r['role'].startswith(('scene-design','reader-','design-tool-'))]
    # A declaration scope can exist without creative choices. Preserve the
    # exact questions independently recomputed by APP.prepared on both routes.
    questions = entry['character_setup']['questions']
    if questions:
        from studio import typed_choice_resume as C
        template = C.worksheet(project,entry)
        if template is not None:
            common = dict(common,design_choices_template=template)
        return _result('Character setup questions remain before design work can proceed.',
                       questions=questions,holds=missing,**common)
    return _result('The shared design and provider setup is incomplete.',holds=missing,**common)


def _full_proposal(args,original,common,report_pin,proposal_pin,manifest_pin,answers=None):
    """Use the completed native reading on the same project. Never grant rights."""
    from studio import typed_reader_entry as X, typed_reader_expansion as E
    project,home,ref,target = args[:4]
    checked = X.D.checked_prefix(*args)
    X._ready(checked,ref)
    stamp = X.R._local(target/X.SI.NAME)
    installing = proposal_pin is not None
    need(not installing or (report_pin and manifest_pin==stamp[1]),
         'Registration needs the saved reviewed report and current manifest.')
    entry = X.prepare(*args,**original)
    if answers is not None:
        from studio import typed_choice_resume as C
        entry = C.prepare(home,entry,*answers,reviewed=True,resume=report_pin is not None)
    folder,report,row,base = _entry(entry['path'],entry['sha256'],report_pin,reviewed=True)
    need(folder==home and checked==X.D.checked_prefix(*args),
         'Different original evidence after reader handoff.')
    common.update(reviewed_entry=entry,reviewed_report=report)
    if base is None or not {'department-orders.json','production-scope.json'}<=row['outputs'].keys():
        return _result('Reviewed story still needs character or department inputs.',
                       holds=row['holds'],questions=row.get('character_setup',{}).get('questions',[]),**common)
    orders = PC.strict(APP.ref(row['outputs']['department-orders.json'],home))
    need(len(orders['scenes'])==1,'Reviewed factory expansion requires one scene.')
    full,saved,remaining,_,local = _setup(home,row,base,resume=installing)
    E._extension(project,ref,full)
    need(local is None and checked==X.D.checked_prefix(*args) and X.R._local(target/X.SI.NAME)==stamp,
         'Reading changed during factory preparation.')
    if installing:
        need(saved['sha256']==proposal_pin,'Wrong full setup proposal.')
    hold = _setup_hold(full,remaining,common,row)
    if hold is not None:
        return hold
    common['reader_proposal'] = saved
    if not installing:
        return _result('Register the full setup before renewing source permission.',
                       prior_manifest_sha256=stamp[1],**common)
    registered,inventory = E.register(*args,entry_spec=entry['path'],entry_sha256=entry['sha256'],
                    report_sha256=report_pin,proposal_sha256=proposal_pin,prior_manifest_sha256=manifest_pin)
    need(PC.canon(registered)==PC.canon(full) and inventory['roots_registered'] is True
         and inventory['expanded_source_authorized'] is False,'Different full setup registration.')
    return _result(inventory['reason'],source_inventory=inventory,**common)


def _full_resume(current,home,ref,target,initial,prefix_ref,spec,report_pin,common,authority=None,answers=None):
    """Derive the completed entry pin without opening the raw response files."""
    from studio import typed_reader_entry as X
    reviewed,_ = X.D._marker(current,initial,home)
    pair = dict(initial,stages=reviewed['stages'][:6])
    pair_ref = CA.store_next(prefix_ref['path'],pair,prefix_ref['sha256'],existing_only=True)
    args = current,home,ref,target,initial,prefix_ref,pair,pair_ref
    register, = [s for s in current['stages'] if s['id']=='src-reader-register']
    path, = register['files']
    derived = X.expected(reviewed,home,spec,register['assets'][path]['sha256'])
    need(path==derived['reader_pair']['register']['path'],'Expected the native register copy.')
    entry = X._pin(home,'reader-entry-',PC.sha(APP.FACTORY.canon(derived)))
    original = entry
    if answers is not None:
        from studio import typed_choice_resume as C
        entry = C.entry_ref(home,C.expected(home,derived,answers[1]))
    pins = dict(entry_spec=entry['path'],entry_sha256=entry['sha256'],report_sha256=report_pin)
    checked = X.D.checked_expanded(*args,**pins,before=True,authority=authority)
    need(checked['protocol_verified'] is True and checked['project_sha256']==ref['sha256']
         and checked['missing']=='current-setup-replay','Current normalized reader history required.')
    if answers is not None:
        need(C.prepare(home,original,*answers,reviewed=True,resume=True)==entry,
             'Choice continuation differs from the completed reading.')
    folder,report,row,base = _entry(entry['path'],entry['sha256'],report_pin,reviewed=True)
    need(folder==home and base is not None,'Different reviewed project.')
    common.update(reviewed_entry=entry,reviewed_report=report,tool_holds=checked['tool_holds'])
    def recheck():
        if answers is not None:
            need(C.prepare(home,original,*answers,reviewed=True,resume=True)==entry,
                 'Changed character choice continuation.')
        now = X.D.checked_expanded(*args,**pins,authority=authority)
        need(now['owner_event_pending'] is False and all(PC.canon(now[k])==PC.canon(checked[k])
             for k in ('work_order','commitment_set','pair_sha256','scope_identity_sha256',
                       'source_scope_sha256','project_sha256','normalized_reading','tool_holds')),
             'Changed reader evidence after full setup.')
    return row,base,recheck


def _accountability_step(project,home,ref,target,initial,prefix_ref,common):
    from studio import typed_reader_disclosure as D, typed_reader_registration as REG
    args = _reader_chain(project,home,ref,target,initial,prefix_ref)
    prior = D.checked_prefix(*args,before=True)
    need(prior['protocol_verified'] is True and prior['status']=='HELD',
         'Independent disclosures must replay before reading review.')
    m = _data_manifest(project,home,target)
    result = {}
    if len(project['stages'])==13:
        # The signed review is a new input only. There is no new worker.
        # Persist just the already verified owner renewal on first resume.
        if prior['owner_event_pending']:
            saved = PC.canon(m.d)
            event = m.d['source']['event']
            disk = m.d.get('events',{})
            need(event not in disk and m.ledger().keys()==disk.keys()|{event}
                 and D.checked_prefix(*args,before=True)==prior,
                 'Only the verified owner renewal may be pending.')
            REG._scratch(m.path)
            with m._tx():
                REG._scratch(m.path)
                need(saved==PC.canon(m.d) and m.source_ok() and
                     m.ledger().keys()==disk.keys()|{event},'Reader scope changed before renewal.')
    else:
        need(len(project['stages'])==15,'Unexpected accountability continuation.')
        run,code = RUN.run(ref['path'],target,quiet=True,release=None,dag=None,approved_media=False,
                           expected_project_sha=ref['sha256'])
        need(run.get('released') is None,'Unexpected release during reading normalization.')
        blocked = AE.blocked_stages(project,run.get('stages',[]))
        if code not in (0,3) or blocked or not run.get('release',{}).get('source_authorised'):
            return _result('Independent accountability or normalization gates still open.',
                           blocked_stages=blocked,runner_exit=code,**common)
        result.update(runner_exit=code)
    now = D.checked_prefix(*args)
    live = _data_manifest(project,home,target)
    need(now['owner_event_pending'] is False and PC.canon(live.d['source'])==PC.canon(m.d['source'])
         and all(PC.canon(now[k])==PC.canon(prior[k]) for k in
                 ('work_order','commitment_set','pair_sha256','scope_identity_sha256','source_scope_sha256'))
         and (not result or (run['manifest_rev']==live.d['rev'] and run['project']==project['name']
                             and run['stages'])),'Changed accountability replay.')
    return _result(now['reason'],reader_step=now,**result,**common)


def _disclosure_step(current,home,ref,target,initial,prefix_ref,common):
    """Verify independent seals before any scan of the expanded inventory."""
    from studio import typed_reader_disclosure as disclosure
    args = _reader_chain(current,home,ref,target,initial,prefix_ref)
    # _data_manifest and RUN.load may hash responses. The disclosure
    # preflight must replay both signatures before either of those calls.
    first = disclosure.preflight(*args)
    need(first['status']=='HELD' and first['semantic_approved'] is False
         and first['pair_accepted'] is True,'Unverified independent responses.')
    if first['protocol_verified']:
        step = disclosure.checked(*args)
        need(PC.canon(step)==PC.canon(first),'Changed reader protocol.')
        return _result(step['reason'],reader_step=step,**common)
    need(first['missing'] in disclosure.PRODUCTS,'Incomplete reader phase.')
    m = _data_manifest(current,home,target)
    result,code = RUN.run(ref['path'],target,quiet=True,release=None,dag=None,approved_media=False,
                          expected_project_sha=ref['sha256'])
    need(result.get('released') is None,'Unexpected release during reader comparison.')
    blocked = AE.blocked_stages(current,result.get('stages',[]))
    if code not in (0,3) or blocked or not result.get('release',{}).get('source_authorised'):
        return _result('Independent reader comparison held by current gates.',
                       runner_exit=code,blocked_stages=blocked,**common)
    step = disclosure.checked(*args)
    live = _data_manifest(current,home,target)
    need(step['protocol_verified'] is step['reveal_accepted'] is True and step['semantic_approved'] is False
         and all(PC.canon(step[k])==PC.canon(first[k]) for k in
                 ('work_order','commitment_set','pair_sha256','scope_identity_sha256','source_scope_sha256'))
         and result['manifest_rev']==live.d['rev'] and result['project']==current['name']
         and result['stages'] and PC.canon(m.d['source'])==PC.canon(live.d['source']),
         'Changed registered responses or missing independent comparison.')
    return _result(step['reason'],reader_step=step,runner_exit=code,**common)


def _pair_step(current,home,ref,target,initial,prefix_ref,common):
    """Resume only the exact saved commitment graph on its original manifest."""
    from studio import typed_reader_pair as pair
    pair._graph(current,home,target,initial)
    m = _data_manifest(current,home,target)
    args = current,home,ref,target,initial,prefix_ref
    if pair.PAIR in m.d['artifacts']:
        step = pair.checked(*args)
        need(step['pair_accepted'] is True,'Invalid reader commitment replay.')
        return _result(step['reason'],reader_step=step,**common)
    first = pair.preflight(*args)
    need(first['missing']==pair.PAIR and first['pair_accepted'] is False,
         'Only initial acceptance of an exact reader commitment pair is eligible.')
    result,code = RUN.run(ref['path'],target,quiet=True,release=None,dag=None,approved_media=False,
                          expected_project_sha=ref['sha256'])
    need(result.get('released') is None,'Unexpected release during reader acceptance.')
    blocked = AE.blocked_stages(current,result.get('stages',[]))
    if code not in (0,3) or blocked or not result.get('release',{}).get('source_authorised'):
        return _result('Independent reader commitment acceptance held by current gates.',
                       runner_exit=code,blocked_stages=blocked,**common)
    step = pair.checked(*args)
    live = _data_manifest(current,home,target)
    need(step['pair_accepted'] is True and step['work_order']==first['work_order']
         and step['scope_identity_sha256']==first['scope_identity_sha256']
         and result['manifest_rev']==live.d['rev'] and result['project']==current['name']
         and result['stages'] and PC.canon(m.d['source'])==PC.canon(live.d['source']),
         'Changed reader source or missing accepted pair.')
    return _result(step['reason'],reader_step=step,runner_exit=code,**common)


def _reader_step(initial,home,ref,target,common):
    """Run only the reconstructed initial normalization and reader order graph."""
    before = _data_manifest(initial,home,target)
    from studio import typed_reader_resume as RR
    if before.d.get('events'):
        preflight = RR.checked(initial,home,ref,target,before)
        need(preflight['status']=='HELD','Unexpected reader authority before order replay.')
    else:
        # Manifest.source signs the exact original inventory. The first
        # runner persists the verified owner event with keep_events().
        _,_,paths,issues = RR.SI.PD.actual_paths(initial,home)
        need(not issues and set(before.d['artifacts'])==set(paths)
             and not any(before.d[k] for k in ('verdicts','resolutions','releases'))
             and set(before.ledger())=={before.d['source']['event']},
             'Only an untouched owner-signed inventory may start reader setup.')
        RR._saved(initial,home,ref)
        RR._inventory(before,paths,target)
    need(APP.verify_data_graph(initial) and not TR.applies(initial)
         and not MA.ordinary_scene_stages(initial),'Only the original data reader prefix is eligible.')
    result,code = RUN.run(ref['path'],target,quiet=True,release=None,dag=None,approved_media=False,
                          expected_project_sha=ref['sha256'])
    need(result.get('released') is None,'Unexpected release during reader setup.')
    blocked = AE.blocked_stages(initial,result.get('stages',[]))
    if code not in (0,3) or blocked or not result.get('release',{}).get('source_authorised'):
        return _result('Original reader work orders require current data gates and source approval.',
                       runner_exit=code,blocked_stages=blocked,**common)
    live = _data_manifest(initial,home,target)
    need(live.d['source']==before.d['source'] and result['manifest_rev']==live.d['rev']
         and result['project']==initial['name'] and result['stages']
         and L.pinned(ref['path'],ref['sha256'],home)[1]==APP.FACTORY.canon(initial),
         'Reader setup changed during runner replay.')
    step = RR.checked(initial,home,ref,target,live)
    need(step['status']=='HELD','Unexpected reader authorization.')
    return _result(step['reason'],reader_step=step,runner_exit=code,**common)


def advance(entry_spec,entry_sha256,report_sha256=None,project=None,project_sha256=None,
            out=None,authorization=None,authorization_sha256=None,tool_pins=None,tool_pins_sha256=None,
            review_request=None,review_request_sha256=None,retake_request=None,retake_request_sha256=None,
            prepare_source=False,reader_commitments=None,reader_commitments_sha256=None,
            register_reader_proposal_sha256=None,prior_manifest_sha256=None,
            reader_reveals=None,reader_reveals_sha256=None,
            reader_evidence=None,reader_evidence_sha256=None,reviewed_report_sha256=None,
            design_choices=None,design_choices_sha256=None,prior_setup_report_sha256=None):
    reviewed = reviewed_report_sha256 is not None
    private_reviewed = reviewed and authorization is not None
    need(Path(entry_spec).name!='choice-entry-'+entry_sha256+'.json',
         'Resume character choices through the pinned original entry.')
    answers = None
    if any(v is not None for v in (design_choices,design_choices_sha256,prior_setup_report_sha256)):
        need(type(design_choices) is str and bool(design_choices) and PC.hash_ok(design_choices_sha256)
             and PC.hash_ok(prior_setup_report_sha256) and reader_commitments is None
             and reader_reveals is None and reader_evidence is None,
             'Character choices require their path, SHA-256 and the prior unanswered setup report pin.')
        answers = prior_setup_report_sha256,dict(path=design_choices,sha256=design_choices_sha256)
    authority = None
    if reviewed:
        need(PC.hash_ok(reviewed_report_sha256) and project is not None and out is not None
             and not prepare_source and all(x is None for x in (reader_commitments,reader_reveals,
                 reader_evidence,retake_request)) and
             (not private_reviewed or register_reader_proposal_sha256 is None),
             'Use the saved reviewed report only with the original reading or full setup.')
    need((reader_evidence is None)==(reader_evidence_sha256 is None)
         and (reader_evidence is None or (reader_commitments is None and reader_reveals is None
              and PC.hash_ok(reader_evidence_sha256))),
         'Supply one pinned reading review or attestation bundle in its own phase.')
    need((reader_reveals is None)==(reader_reveals_sha256 is None)
         and (reader_reveals is None or reader_commitments is None),
         'Supply a pinned reveal index only in the separate disclosure phase.')
    reader_index = any(v is not None for v in (reader_commitments,reader_reveals,reader_evidence))
    need((register_reader_proposal_sha256 is None and prior_manifest_sha256 is None) or
         ((reader_index or reviewed) and PC.hash_ok(register_reader_proposal_sha256)
          and PC.hash_ok(prior_manifest_sha256)),
         'Registration requires the reader input and both proposal and prior manifest pins.')
    need((reader_commitments is None)==(reader_commitments_sha256 is None),
         'An independent commitment index and exact pin are required together.')
    if reader_index or reviewed:
        need(not prepare_source and project is not None and report_sha256 is not None
             and out is not None and retake_request is None
             and (private_reviewed or (authorization is None and review_request is None and tool_pins is None)),
             'Reader inputs require only the saved reader setup and original registered output.')
        start = APP.ENTRY.parse(L.pinned(entry_spec,entry_sha256)[1],'entry spec')
        need('reader_roster' in start and not {'reader_pair','reader_protocol','reading_review',
             'reader_attestations','prior_chapter'}.intersection(start),
             'Commitments must precede any reader replies.')
    need(type(prepare_source) is bool and (not prepare_source or
         (project is not None and report_sha256 is not None and out is not None and authorization is None
          and tool_pins is None and retake_request is None and review_request is None)),
         'Source preparation requires the original setup, saved report and dedicated output only.')
    need((retake_request is None)==(retake_request_sha256 is None)
         and (retake_request is None or (project is not None and out is not None and authorization is None
             and review_request is None and tool_pins is None)),
         'Retakes require a pinned existing data project and separate coordination request.')
    need((review_request is None)==(review_request_sha256 is None) and
         (review_request is None or (authorization is not None and project is not None and out is not None)),
         'Independent review requires the pinned assignment and a signed private continuation.')
    request = None
    need((project is None)==(project_sha256 is None) and
         (authorization is None)==(authorization_sha256 is None) and
         (tool_pins is None)==(tool_pins_sha256 is None) and
         (tool_pins is None or authorization is not None),
         'Project, authorization and tool documents require their own exact pins.')
    need((out is None and authorization is None and project is None) or
         (report_sha256 is not None and project is not None),
         'Select the saved report and exact project before resuming.')
    if project is not None:
        # An appended private graph must never use the original setup as
        # permission for an early read. Validate the signed roster first.
        directory = Path(entry_spec).absolute().parent
        path,raw = L.pinned(project,project_sha256,directory)
        current = PC.strict(raw)
        need(path.parent==directory and raw==APP.FACTORY.canon(current),
             'Expected exact saved project bytes.')
        if review_request is not None:
            request = (review_request,review_request_sha256)
            need(RUN.coordinator_mode(current['stages'][-1]) in
                 (RUN.GLOBAL_VISUAL_MODES[2],RUN.GLOBAL_FINAL_PLAYBACK_MODES[0],RUN.PREVIEW_TECH_MODES[2]),
                 'Independent review requires the exact pending visual or playback stage or preview roster.')
        if MA.ordinary_scene_stages(current) or any(
                RUN.media_stage(s) for s in current['stages'] if 'run' in s):
            if authorization is None or out is None:
                return _result('Fresh exact owner authorization and dedicated output required before private work.')
            auth = PC.strict(L.pinned(authorization,authorization_sha256,directory)[1])
            tools = PC.strict(L.pinned(tool_pins,tool_pins_sha256,directory)[1]) if tool_pins else None
            grant = MA.ordinary_scene_graph_before_read(current,raw,auth,tools,RUN.coordinator_mode,RUN.MEDIA_MODES)
            need(grant is not None,'Missing signed original design return before private setup.')
            if private_reviewed:
                authority = auth,tools
            if request is not None:
                from studio import typed_review_handoff as H
                if H.is_preview(current):
                    H.preview_frontier(current)
                    H.preview_grant(current,grant)
    need(not private_reviewed or (authority and 'reader_prefix' in current),
         'A reviewed private continuation requires the exact signed original graph.')
    # Resolve choices only after the private read fence. Staged readers
    # retain their original intake until the comparison is checked.
    direct = None
    if answers is not None:
        source = APP.ENTRY.parse(L.pinned(entry_spec,entry_sha256)[1],'entry spec')
        if 'reader_pair' in source:
            from studio import typed_choice_resume as C
            need(not reviewed and 'reader_prefix' not in source,'Start with the original reading.')
            path0 = Path(entry_spec).absolute()
            direct = C.prepare(path0.parent,dict(path=str(path0),sha256=entry_sha256),*answers,
                               resume=report_sha256 is not None)
            entry_spec,entry_sha256 = direct['path'],direct['sha256']
        else:
            need('reader_roster' in source and project is not None and out is not None
                 and len(current['stages'])>=15 and not prepare_source and retake_request is None,
                 'Complete the original reading before answering character questions.')
    home,report,row,base = _entry(entry_spec,entry_sha256,report_sha256)
    need(not reviewed or (base is None and len(current['stages'])>=15),
         'A reviewed report requires the complete original reader project.')
    common = dict(entry_sha256=entry_sha256,report=report)
    if direct is not None:
        common['choice_entry'] = direct
    if base is None:
        spec = APP.ENTRY.parse(L.pinned(entry_spec,entry_sha256,home)[1],'entry spec')
        completed = {'reader_pair','reader_protocol','reading_review','reader_attestations','prior_chapter'}
        if 'reader_roster' in spec and not completed.intersection(spec):
            from studio import typed_source_inventory as SI
            need((private_reviewed or (authorization is None and review_request is None))
                 and retake_request is None,
                 'No private work or review is eligible before original reader setup.')
            initial,ref = SI.reader_project(entry_spec,entry_sha256,report,home,resume=project is not None)
            if project is not None and project_sha256!=ref['sha256']:
                need(not prepare_source and reader_commitments is None and out is not None,
                     'Resume only the exact registered commitment proposal.')
                target = Path(out).absolute()
                need(target.is_dir() and target.resolve(strict=True)==target and target!=home
                     and target.is_relative_to(home),'Expected the original reader output.')
                if 'reader_prefix' in current:
                    need(reviewed and not reader_index and register_reader_proposal_sha256 is None,
                         'Use the reviewed report with the registered full setup.')
                    full_ref = dict(path=str(path),sha256=project_sha256,requires_fresh_exact_scope=True)
                    row,base,recheck = _full_resume(current,home,full_ref,target,initial,ref,spec,
                                                   reviewed_report_sha256,common,authority,answers)
                    return _resume_setup(home,row,base,common,project,project_sha256,path,raw,current,out,
                                         authorization,authorization_sha256,tool_pins,tool_pins_sha256,
                                         request,recheck=recheck)
                saved = CA.store_next(ref['path'],current,ref['sha256'],existing_only=True)
                need(saved['path']==str(path) and saved['sha256']==project_sha256
                     and L.pinned(project,project_sha256,home)[1]==raw,'Changed reader proposal.')
                common.update(project=saved)
                n = len(current['stages'])
                if reader_evidence is not None:
                    need(n in (12,13),'Complete signed reader comparison required before accountability.')
                    return _accountability_proposal(current,home,saved,target,initial,ref,common,
                               dict(path=reader_evidence,sha256=reader_evidence_sha256),
                               register_reader_proposal_sha256,prior_manifest_sha256)
                if n in (13,15):
                    need(reader_reveals is None,'Disclosure phase already complete.')
                    if not reviewed:
                        step = _accountability_step(current,home,saved,target,initial,ref,common)
                        if n!=15 or step.get('reader_step',{}).get('missing')!='compile-plan':
                            return step
                        common['reader_step'] = step['reader_step']
                        common['runner_exit'] = step['runner_exit']
                    original = dict(entry_spec=entry_spec,entry_sha256=entry_sha256,report_sha256=report_sha256)
                    return _full_proposal(_reader_chain(current,home,saved,target,initial,ref),original,
                            common,reviewed_report_sha256,register_reader_proposal_sha256,prior_manifest_sha256,answers)
                if n==12:
                    need(reader_reveals is None,'No duplicate disclosure after registration.')
                    return _disclosure_step(current,home,saved,target,initial,ref,common)
                if reader_reveals is not None:
                    from studio import typed_reader_pair as pair
                    pair._graph(current,home,target,initial)
                    return _reader_proposal(current,home,saved,target,common,
                            (reader_reveals,reader_reveals_sha256),
                            register_reader_proposal_sha256,prior_manifest_sha256,prefix=(initial,ref))
                return _pair_step(current,home,saved,target,initial,ref,common)
            need(reader_reveals is None and reader_evidence is None,'Current accepted reader commitment project required.')
            if project is not None:
                need((str(path),project_sha256)==(ref['path'],ref['sha256']) and
                     L.pinned(project,project_sha256,home)[1]==raw==APP.FACTORY.canon(initial),
                     'Select the exact original reader setup.')
            common.update(project=ref,holds=row['holds'],
                          questions=row.get('character_setup',{}).get('questions',[]))
            reason = 'Current owner-signed source permission required before independent reader work orders.'
            if out is None:
                return _result(reason,**common)
            target = Path(out).absolute()
            need(target.is_dir() and target.resolve(strict=True)==target and target!=home and target.is_relative_to(home),
                 'Expected an existing dedicated output inside this story project.')
            if prepare_source:
                inventory = SI.prepare_readers(entry_spec,entry_sha256,report,home,ref,target)
                return _result(reason,source_inventory=inventory,**common)
            if not (target/'manifest.json').is_file():
                return _result(reason,**common)
            if reader_commitments is not None:
                return _reader_proposal(initial,home,ref,target,common,
                                        (reader_commitments,reader_commitments_sha256),
                                        register_reader_proposal_sha256,prior_manifest_sha256)
            return _reader_step(initial,home,ref,target,common)
    need(not reader_index,'Original reader setup required before commitments.')
    if base is None or not {'department-orders.json','production-scope.json'}<=row['outputs'].keys():
        return _result('Original reader evidence, character choices or department setup required.',
                       holds=row['holds'],questions=row.get('character_setup',{}).get('questions',[]),**common)
    if project is None:
        path = raw = current = None
    return _resume_setup(home,row,base,common,project,project_sha256,path,raw,current,out,authorization,
                         authorization_sha256,tool_pins,tool_pins_sha256,request,retake_request,
                         retake_request_sha256,prepare_source)


def _resume_setup(home,row,base,common,project,project_sha256,path,raw,current,out,authorization=None,
                  authorization_sha256=None,tool_pins=None,tool_pins_sha256=None,request=None,
                  retake_request=None,retake_request_sha256=None,prepare_source=False,*,recheck=None):
    initial,ref,remaining,setup_scope,local = _setup(home,row,base,resume=project is not None)
    private = False
    if project is None:
        current = initial
    else:
        need(L.pinned(project,project_sha256,home)[1]==raw,'Changed project during setup.')
        private = _append_only(initial,current)
        need(private or (str(path),project_sha256)==(ref['path'],ref['sha256']),
             'Select the exact composed setup, not another project.')
        ref = dict(path=str(path),sha256=project_sha256,requires_fresh_exact_scope=True)
    common['project'] = ref
    if local is not None:
        common['setup_local_plan'] = local
    else:
        from studio import typed_multi_setup as MS
        common['setup_layout_missing'] = MS.layout_missing(home,row,initial)
    hold = _setup_hold(initial,remaining,common,row)
    if hold is not None:
        return hold
    if not private:
        common['holds'] = [dict(scope=r['role'],code=r['blocker'],reason=r['detail'])
                           for r in remaining if r['role']==TR.SOURCE and 'blocker' in r]
        if local is not None:
            common['holds'].append(dict(scope='plan',code=local['status'],
                                        reason=local['detail'],missing=local['missing']))
        else:
            # The original factory scope predates composition. Only expose
            # the declaration map for the exact saved data graph. Its pin is
            # over PC.canon bytes, distinct from the signed source inventory.
            encoded = PC.canon(setup_scope)
            digest = PC.sha(encoded)
            saved = L.pinned(ref['path'],ref['sha256'],home)[1]
            need(saved==APP.FACTORY.canon(initial) and 'local_plans' not in setup_scope
                 and setup_scope['source_sha256']==row['source']['sha256'],
                 'Expected the original composed data scope.')
            common.update(setup_scope=PC.scope_data(encoded,digest,saved,initial),
                          setup_scope_sha256=digest)
        need(authorization is None,'A media grant cannot substitute for original source approval.')
        from finish import art_execution
        if not art_execution.EXECUTOR_ENROLLED:
            common['holds'].append(dict(scope=TR.SOURCE,code='DESIGN_EXECUTOR_NOT_ENROLLED',
                reason='No enrolled design executor. A current completed job and independently verified settlement are required.'))
    elif not authorization:
        return _result('Fresh exact owner authorization required before the private continuation.',**common)
    if out is None:
        return _result('Current owner-signed source manifest and dedicated project output required.',**common)
    target = Path(out).absolute()
    need(target.is_dir() and target.resolve(strict=True)==target and target!=home and target.is_relative_to(home),
         'Expected an existing dedicated output inside this story project.')
    if prepare_source:
        from studio import typed_source_inventory
        need(not private,'Only the original metadata setup can prepare source rights.')
        inventory = typed_source_inventory.prepare(initial,home,ref,target)
        reason = 'Current owner-signed source permission required.'
        if inventory['reader_hold']['code']=='READER_SCOPE_MISMATCH':
            reason = ('The reader commitments belong to a different project identity. '
                      'Prepare the original story and reader roster before collecting independent '
                      'commitments. No owner-signed source permission was granted.')
        return _result(reason,source_inventory=inventory,**common)
    if retake_request is not None:
        from studio import typed_story_retake as RT
        need(not private and local is None,'Retake reporting requires the original one-scene data setup.')
        params = PC.strict(L.pinned(retake_request,retake_request_sha256,home)[1])
        keys = {'scope','scope_sha256','config','config_sha256','head'}
        need(type(params) is dict and keys<=params.keys()<=keys|{'artifact','stage','task_id'}
             and params['scope_sha256']==common['setup_scope_sha256']
             and L.pinned(params['scope'],params['scope_sha256'],home)[1]==PC.canon(setup_scope),
             'Current setup scope and exact retake selectors required.')
        return _result('Retake coordination only.',retake=RT.report(initial,home,ref,target,**params),**common)
    if not (target/'manifest.json').is_file():
        return _result('Current registered owner-signed source manifest required.',**common)
    if private:
        # The ordinary signed runner retains its pre-read fences, tools,
        # stage roster, source checks, approvals and independent witnesses.
        replay = AE.advance(ref['path'],ref['sha256'],target,authorization,authorization_sha256,
                            tool_pins,tool_pins_sha256,**({'review_ref':request} if request is not None else {}))
        if recheck is not None:
            recheck()
        return _private_result(home,initial,current,common,replay,request)
    data = _data(current,home,ref,target,single=local is None)
    if recheck is not None:
        recheck()
    return _finish(home,initial,current,common,*data)


def _private_result(home,initial,current,common,replay,request):
    code,next_step,blocked = replay['runner_exit'],replay['continuation'],replay['blocked_stages']
    common = dict(common,problems=replay['release']['problems'])
    if next_step is None:
        return _result('Private runner held before continuation.',runner_exit=code,
                       blocked_stages=blocked,**common)
    if request is not None:
        need(next_step['status']=='HELD' and 'review' in next_step and next_step.get('next_project') is None
             and next_step['production_ready'] is next_step['release_authorized']
             is next_step['execution_authorized'] is next_step['provider_authorized'] is False,
             'Unexpected authority or successor in review exchange.')
        return _result('Review exchange only. Current independent gate replay still required.',
                       runner_exit=code,blocked_stages=blocked,continuation=next_step,**common)
    return _finish(home,initial,current,common,code,next_step,blocked)


def _finish(home,initial,current,common,code,next_step,blocked):
    need(next_step['production_ready'] is next_step['release_authorized']
         is next_step['executed_next_graph'] is False,'Unsafe continuation flags.')
    successor = next_step['next_project']
    if successor is not None:
        need(not blocked and code in (0,3),'A failed run cannot supply a successor.')
        common.pop('holds',None)
        child,raw = L.pinned(successor['path'],successor['sha256'],home)
        updated = PC.strict(raw)
        need(child.parent==home and successor['requires_fresh_exact_scope'] is True
             and _append_only(initial,updated) and len(updated['stages'])>len(current['stages'])
             and PC.canon(updated['stages'][:len(current['stages'])])==PC.canon(current['stages']),
             'Unbound successor project.')
    return _result('Next graph requires its own signed scope.' if successor else 'Current runner held.',
                   runner_exit=code,blocked_stages=blocked,continuation=next_step,**common)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ('entry-spec','entry-sha256','report-sha256','project','project-sha256','out',
                 'authorization','authorization-sha256','tool-pins','tool-pins-sha256',
                 'reader-commitments','reader-commitments-sha256',
                 'reader-reveals','reader-reveals-sha256','reader-evidence','reader-evidence-sha256',
                 'register-reader-proposal-sha256','prior-manifest-sha256','reviewed-report-sha256',
                 'design-choices','design-choices-sha256','prior-setup-report-sha256',
                 'review-request','review-request-sha256','retake-request','retake-request-sha256'):
        parser.add_argument('--'+name,required=name.startswith('entry-'))
    parser.add_argument('--prepare-source',action='store_true',
                        help='Prepare the unsigned source inventory for the selected original setup.')
    args = parser.parse_args(argv)
    try:
        result = advance(**vars(args))
    except SystemExit:
        result = _result('Invalid or obsolete project metadata. No continuation accepted.')
    except (ValueError,OSError,KeyError,TypeError,IndexError,AttributeError,RUN.Invalid) as exc:
        result = _result(str(exc)[:300])
    print(json.dumps(result,indent=2))
    return 3
