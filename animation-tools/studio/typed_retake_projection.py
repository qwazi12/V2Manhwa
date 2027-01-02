"""Compare a proposed one-scene Desk extension with its pinned Manager history.

Structural preview only. The caller supplies independently verified Desk files,
current owner source and successor grant digests, and a trusted journal head.
This never verifies a signature, witnesses a gate or changes an admission.
"""
from copy import deepcopy

from studio import production_desk as PD, typed_retake_history as TH
from studio import typed_review_desk as TD
from motion import worker as W

M,PC,need = PD.MG,PD.PC,TH.need


def _prefix(old,new,conf,next_conf):
    n = len(old['stages'])
    tail = new['stages'][n:]
    need(tail and M.canonical(dict(new,stages=new['stages'][:n]))==M.canonical(old)
         and all('run' in s and 'files' not in s and not s.get('diagnostic') for s in tail),
         'Only a strict production command suffix of the original project is eligible.')
    # Credits, work mode, estimates and priority are outside Manager's raw key.
    keep = {k:v for k,v in next_conf['jobs'].items() if k in conf['jobs']}
    prefix = dict(next_conf,jobs=keep,scope_sha256=conf['scope_sha256'],
                  project_sha256=conf['project_sha256'])
    need(M.canonical(prefix)==M.canonical(conf),'Changed prior Desk settings or job metadata.')


def _files(desks,head):
    first = desks[0]
    home,out = first.home,first.out
    need(home.resolve(strict=True)==home and out.resolve(strict=True)==out
         and out!=home and out.is_relative_to(home),'Dedicated local Desk output required.')
    files = [out/'manifest.json',out/'manager.json']
    for d in desks:
        need(d.home==home and d.out==out and d.manifest_path==files[0] and d.journal==files[1]
             and type(d.manager) is M.Manager and d.manager.path==files[1]
             and d.manager.manifest_path==files[0] and d.manager.trusted_head==head,
             'Foreign Desk or different pinned Manager head.')
        files.extend([d.project_file,d.scope_path,d.config_path])
    stamps = [TD._stamp(p,home) for p in files]
    need(len({s[:2] for s in stamps})==len(files),'Aliased or repeated Desk metadata.')
    return stamps


def _roots(d,pin):
    # Compare physical source data only. No source_ok(), enrollment or writes.
    path = d.manifest_path
    raw = W.regular(path,'current manifest',capture=True)[1]
    m = M.Manifest(path,project=d.P['name'])
    need(M.canonical(m.d)==M.canonical(M.strict(raw)),'Changed manifest during preview.')
    source = m.d['source']
    need(M.digest(source)==pin and source.get('authorised') is True
         and source.get('event') in m.d.get('events',{})
         and source['origin']==d.P['source']['origin'],'Different original source record.')
    roots = {r['id']:r for r in source['scope']['inputs']}
    artifacts = m.d['artifacts']
    actual = {i for i,a in artifacts.items() if not a['parents'] or i.startswith('src:')
              or a['kind']=='panel'}
    need(actual<=set(roots)==set(d.paths)
         and all(m.file(i).resolve(strict=True)==d.paths[i][0]
                 and all(p['id'] in roots for k in ('parents','guard_parents')
                         for p in artifacts[i].get(k,())) for i in roots)
         and M.canonical(m.source_scope())==M.canonical(source['scope']),
         'Changed original paths, contents, physical identity or roster.')
    return roots


def _generation(d,roots):
    d.fresh()
    p,conf = M.strict(d.project_raw),M.strict(d.config_raw)
    need(M.canonical(d.P)==M.canonical(p) and M.canonical(d.conf)==M.canonical(conf)
         and PD.sha(d.config_raw)==d.config_sha and not d.static_issues,
         'Changed Desk definition or missing executable closure.')
    scope = PC.scope_data(d.scope_raw,d.scope_sha,d.project_raw,p)
    need(set(d.paths)==set(roots) and all(
        (roots[i]['path'],roots[i]['kind'])==(str(path),kind)
        and (roots[i]['sha256']==pin if pin is not None else kind=='code')
        for i,(path,kind,pin) in d.paths.items()),'Different pinned source or code inventory.')
    graph = PC.project_structure(p,PD.PL.POLICY,PC.ROOT,d.home)
    exact,_ = TD._declarations(p,d.project_raw,d.home,graph)
    need(M.canonical(scope)==M.canonical(exact),'Changed one-scene role map.')
    req,meta = PD.configuration(p,d.scope_sha,d.project_raw,conf)
    need(M.canonical([req,meta])==M.canonical([d.requirements,d.meta]),
         'Changed loaded Desk requirements.')
    raw = M.plan_from_validated_project(p,PD.PL.POLICY,source_ids=d.source_ids,
        code_ids=d.code_ids,requirements=req,workers=conf['workers'],departments=conf['departments'],
        quotas=conf['quotas'],budget=conf['budget'],required_stages=[s['id'] for s in p['stages']])
    pins = dict(project_sha256=PD.sha(d.project_raw),scope_sha256=d.scope_sha,
                config_sha256=d.config_sha,stage_count=len(p['stages']),job_count=len(raw['jobs']))
    wrapped = deepcopy(raw)
    for row in wrapped['jobs']:
        stage = row['stage']
        stage['definition_sha256'] = M.digest([stage['definition_sha256'],d.config_sha,d.scope_sha])
    need(M.canonical(wrapped)==M.canonical(d.plan),'Different loaded Desk plan.')
    return pins,raw,wrapped


def _truncate(plan,n):
    return dict(plan,jobs=plan['jobs'][:n],required_stages=plan['required_stages'][:n])


def _proposal(generations,journal,head,source,grant):
    q = M.replay(journal,typed_head=head)
    history = q.get('typed_history',())
    need(len(generations)==1+(len(history) or 1),'All historical Desks required in original order.')
    previous = None
    for k,(pins,raw,wrapped) in enumerate(generations):
        # Reconstruct each generation with the wrappers at each job's birth.
        # Prefix comparison includes inputs, quota, policy and ordered jobs.
        candidate = deepcopy(wrapped)
        if previous is not None:
            n = len(previous['jobs'])
            need(pins['job_count']>n and M.canonical(_truncate(raw,n))==
                 M.canonical(generations[k-1][1]),'Changed historical Manager job or policy.')
            candidate['jobs'][:n] = deepcopy(previous['jobs'])
        if k==len(generations)-1:break
        expected = _truncate(q['plan'],pins['job_count'])
        need(M.canonical(expected)==M.canonical(candidate),'Prior Desk differs from pinned Manager plan.')
        if history:
            h = history[k]
            need(all(h[key]==v for key,v in pins.items()) and h['source_sha256']==source
                 and h['plan_sha256']==M.digest(candidate),'Wrong historical Desk generation.')
        previous = candidate
    need(M.canonical(previous)==M.canonical(q['plan']),'Incomplete prior Desk plan.')
    body = dict(format=TH.FORMAT,prior_head=head,prior_plan_sha256=M.digest(previous),
                next_plan_sha256=M.digest(candidate),source_sha256=source,grant_sha256=grant,
                before=generations[-2][0],after=pins,
                definitions=[r['stage']['definition_sha256'] for r in raw['jobs']],
                jobs=candidate['jobs'][n:])
    # Includes verify_definitions and receipt/ordinal checks for every prefix.
    projected = TH.preview(journal,head,body,source_sha256=source,grant_sha256=grant)
    need(M.canonical(projected)==M.canonical(candidate),'Different complete successor plan.')
    return deepcopy(body)


def preview(prior,successor,*,head,source_sha256,grant_sha256):
    """Return only an uninstalled append proposal, never a claim or approval.

    Supply each original Desk in order, then the proposed successor, all
    independently loaded at the same current pinned head. source_sha256 is
    Manager.digest of the authenticated manifest source record. The caller
    must verify the exact grant, receipts and live witnesses independently.
    """
    need(type(prior) in (list,tuple) and prior and type(successor) is PD.Desk
         and all(type(d) is PD.Desk for d in prior)
         and all(M.hash_ok(x) for x in (head,source_sha256,grant_sha256)),
         'Independent head, source, grant and validated Desk generations required.')
    desks = (*prior,successor)
    before = _files(desks,head)
    journal = M.strict(W.regular(successor.journal,'Manager journal',capture=True)[1])
    need(journal['head']==head,'Different Manager head.')
    for a,b in zip(desks,desks[1:]):
        _prefix(a.P,b.P,a.conf,b.conf)
    roots = _roots(desks[0],source_sha256)
    generations = [_generation(d,roots) for d in desks]
    body = _proposal(generations,journal,head,source_sha256,grant_sha256)
    need(_roots(successor,source_sha256)==roots and _files(desks,head)==before,
         'Changed Desk, journal, manifest or source during projection.')
    return body
