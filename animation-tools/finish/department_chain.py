"""The finishing department as one view: exposure to delivery, link by link.

Nothing here makes, renders, decodes, signs, schedules or releases anything,
and nothing here is a gate. It is a read-only roll-up over the authorities
that already exist:

    studio/production_contract.py   the canonical role graph (requirements)
    studio/policy.py                which gates each kind owes, and who signs
    studio/gateset.py               which checker answers each gate
    studio/manifest.py              record fingerprints and dependency pins

The stage list of a project is already held to the canonical graph by
production_contract.examine, and a registered file is already held to its
gates by Manifest.own. What neither gives is the department answer: for the
finishing links in order, what the contract owes, what the records on hand
actually show, what blocks delivery, and what a retake has to repeat.

    canonical(profile)      the chain the contract declares, grouped by link
    registration(profile)   kinds, gates and routes the chain owes (static)
    owed_qc(profile)        independent checks owed before and at delivery
    assess(profile, ...)    recorded evidence, link by link, for one project

A link is never reported clear while a required role is unbound, a record is
missing, changed, draft or stale, an owed verdict is absent, or anything it
was made from is in that state. The best verdict is EVIDENCE ON RECORD, and
that is a statement about rows on record only: machine verdicts are not
re-run here, signatures are not verified here, and a release goes through
studio/run.py --release and nowhere else.
"""
import argparse,json,sys
from collections import Counter
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
for _p in (str(ROOT/'gates'),str(ROOT/'studio'),str(ROOT)):
    if _p not in sys.path:sys.path.insert(0,_p)
from studio import production_contract as PC
from manifest import record_fingerprint,dependency_refs,gates_for

FORMAT='finishing-department-report-1'
RULES='finishing-department-1'
AUTHORITY='DEPARTMENT_INVENTORY_ONLY_NOT_GATE_PASS_OR_RELEASE'
BLOCKED,REVIEW,RECORDED,UNDECLARED='BLOCKED','NEEDS REVIEW','EVIDENCE ON RECORD','NOT DECLARED'
# The finishing links, in working order, as the contract's own department
# names. A role's department is read from the contract, never typed here.
LINKS=(('exposure',('animation',)),('camera',('camera',)),('drawing',('drawing',)),('background',('background',)),
       ('lighting',('lighting',)),('effects',('effects',)),('layers',('compositing',)),('sound',('sound',)),
       ('render',('render',)),('quality-control',('visual-qc','quality')),('delivery',('final','finishing')))
# The contract names the delivery department 'final' in two render profiles and
# 'finishing' in the third; both are read as the one delivery link.
INPUTS='inputs'                      # approved movement, drawing and rig inputs made by other departments
FINISHING={d for _,ds in LINKS for d in ds}
LINK_OF={d:name for name,ds in LINKS for d in ds}
QC_DEPARTMENTS=set(dict(LINKS)['quality-control'])
DELIVERY_DEPARTMENTS=set(dict(LINKS)['delivery'])
# What the owner asked the department to cover, as words to look for in the
# kinds the contract declares. Only used to say whether a profile declares a
# required role for it, an optional one, or none. Never used to pass anything.
CAPABILITIES=(('exposure sheet',('xsheet','exposure')),('ordered layers',('picture-plan','layers','ledger')),
              ('drawing',('cel',)),('background',('background','plate','environment')),('camera',('camera',)),
              ('effects',('effect','auxiliary','precipitation')),('lighting',('light','shadow')),
              ('occlusion',('occlusion','amodal','depth')),('renderer backend',('backend','executable','runtime')),
              ('render',('render-candidate','execution','rendered')),('encode',('video',)),
              ('audio mix interface',('sound-master','mix','mux')),('delivery',('film','master-decoded')))
class Refused(ValueError):pass
def need(ok,why):
    if not ok:raise Refused(why)
def _policy(policy):
    if policy is None:
        import policy as PL
        policy=PL.POLICY
    return policy
def _routes(routes):
    if routes is None:
        import gateset as GS
        routes=GS.ROUTES
    return routes

PROFILE_KEYS=('source_mode','audio_mode','cast','rates','sound_mode','character_mode','render_mode')
def roles(profile):
    """The canonical role graph for one profile, from the contract itself."""
    need(isinstance(profile,dict) and set(profile)==set(PROFILE_KEYS),'a profile names exactly: '+', '.join(PROFILE_KEYS))
    try:return PC.requirements(*[profile[k] for k in PROFILE_KEYS])
    except (PC.ContractError,ValueError) as e:raise Refused('the production contract refuses this profile: '+str(e)) from e
def deps(v):return v.direct+v.ancestors+v.any_direct+v.any_ancestors+v.guard_direct
def closure(Q):return PC.closure(Q,{i:set(deps(v)) for i,v in Q.items()})
def link_of(v):return LINK_OF.get(v.department,INPUTS)
def required(v):return not v.optional and v.mode!='diagnostic'
def depth(Q):
    """Longest distance from a root, so roles can be listed in working order."""
    memo={}
    def d(i):
        if i not in memo:memo[i]=1+max((d(j) for j in deps(Q[i])),default=-1)
        return memo[i]
    return {i:d(i) for i in Q}

def canonical(profile):
    """The declared chain: every finishing role by link, the upstream roles it
    is made from, and what the contract leaves undeclared or optional."""
    Q=roles(profile);C=closure(Q);D=depth(Q)
    fin=[i for i,v in Q.items() if v.department in FINISHING]
    boundary=sorted({j for i in fin for j in deps(Q[i]) if Q[j].department not in FINISHING},key=lambda i:(D[i],i))
    def row(i):
        v=Q[i];return dict(role=i,department=v.department,mode=v.mode,required=required(v),rate=v.rate,kinds=dict(v.kinds),
                           made_from=sorted(set(deps(v))),known_workers=list(v.workers),depth=D[i])
    links=[dict(link=INPUTS,departments=sorted({Q[i].department for i in boundary}),roles=[row(i) for i in boundary])]
    for name,ds in LINKS:
        L=sorted((i for i in fin if Q[i].department in ds),key=lambda i:(D[i],i))
        links.append(dict(link=name,departments=list(ds),roles=[row(i) for i in L]))
    for l in links:
        l['required_roles']=sum(1 for r in l['roles'] if r['required']);l['declared']=bool(l['required_roles'])
    caps=[]
    for name,words in CAPABILITIES:
        hit=[i for i in fin if any(w in k for k,_ in Q[i].kinds for w in words)]
        req=sorted(i for i in hit if required(Q[i]));opt=sorted(set(hit)-set(req))
        caps.append(dict(capability=name,required_roles=req,optional_or_diagnostic_roles=opt,
                         state='REQUIRED' if req else 'OPTIONAL ONLY' if opt else UNDECLARED))
    # A production role the contract lets stand on a diagnostic one is named,
    # so nobody has to find it by reading the graph.
    mixed=sorted((i,j) for i in fin if Q[i].mode=='production' for j in deps(Q[i]) if Q[j].mode=='diagnostic')
    sinks=sorted(i for i in fin if required(Q[i]) and not any(i in C[j] for j in Q if j!=i and required(Q[j])))
    return dict(format=FORMAT,version=RULES,authority=AUTHORITY,profile=profile,links=links,capabilities=caps,
                undeclared_links=[l['link'] for l in links if not l['declared']],
                production_on_diagnostic=[dict(role=i,diagnostic_input=j) for i,j in mixed],
                terminal_required_roles=sinks,delivery_roles=sorted(i for i in fin if Q[i].department in DELIVERY_DEPARTMENTS and required(Q[i])))

def registration(profile,policy=None,routes=None):
    """Static: for every kind a finishing role makes, the gates the policy
    owes and whether a checker or a signer answers each. Code inventory only."""
    policy=_policy(policy);routes=_routes(routes);Q=roles(profile);H=policy.get('human',{});raw=set(policy.get('raw',[]));rows=[];gaps=[]
    for i,v in Q.items():
        if v.department not in FINISHING:continue
        for k,_ in v.kinds:
            if k in raw:
                rows.append(dict(role=i,kind=k,gate=None,rule_version=None,answered_by='RAW INPUT'));continue
            G,bad=gates_for(policy,k)
            if bad:
                rows.append(dict(role=i,kind=k,gate=None,rule_version=None,answered_by=bad[0]));gaps.append(rows[-1]);continue
            for g,rv in G.items():
                by='NOT BUILT' if str(rv).startswith('not-') else 'SIGNER:'+H[g] if g in H else 'CHECKER' if routes.get(k,{}).get(g) else 'NO ROUTE'
                rows.append(dict(role=i,kind=k,gate=g,rule_version=rv,answered_by=by))
                if by in ('NOT BUILT','NO ROUTE'):gaps.append(rows[-1])
    return dict(format=FORMAT,version=RULES,authority=AUTHORITY,profile=profile,pairs=rows,unanswered=gaps,complete=not gaps)

def _qc_classes():
    import bodies
    body=bodies.RULES
    return (('final frame',lambda g,rv:'decoded' in g),('edit timeline',lambda g,rv:g in ('timeline','delivered')),
            ('sequence',lambda g,rv:'sequence' in g),('shot',lambda g,rv:g=='shot'),('anatomy',lambda g,rv:body in str(rv).split('+')),
            ('continuity',lambda g,rv:'continuity' in g),('audiovisual',lambda g,rv:'audiovisual' in g),
            ('sound',lambda g,rv:'listening' in g or 'acoustic' in g),('owner playback',lambda g,rv:'playback' in g))
def owed_qc(profile,policy=None):
    """Which independent checks the contract and policy actually owe on the
    way to delivery. A class with nothing owed is a gap, and is reported as one."""
    policy=_policy(policy);Q=roles(profile);C=closure(Q);H=policy.get('human',{})
    ends=[i for i,v in Q.items() if v.department in DELIVERY_DEPARTMENTS and required(v)]
    scope=set(ends)|{j for i in ends for j in C[i]}
    scope|={i for i,v in Q.items() if v.department in QC_DEPARTMENTS|DELIVERY_DEPARTMENTS and set(ends)&C[i]}
    out=[]
    for name,test in _qc_classes():
        owed=[]
        for i in sorted(scope):
            for k,_ in Q[i].kinds:
                for g,rv in gates_for(policy,k)[0].items():
                    if test(g,rv):owed.append(dict(role=i,kind=k,gate=g,rule_version=rv,signer=H.get(g),role_required=required(Q[i]),built=not str(rv).startswith('not-')))
        firm=[x for x in owed if x['role_required'] and x['built']]
        out.append(dict(check=name,owed=owed,state='OWED' if firm else 'OWED ONLY ON OPTIONAL OR UNBUILT' if owed else UNDECLARED))
    return dict(format=FORMAT,version=RULES,authority=AUTHORITY,profile=profile,delivery_roles=sorted(ends),checks=out,
                undeclared=[x['check'] for x in out if x['state']!='OWED'])

def _verdict(verdicts,a,g,rv=None):
    v=[x for x in verdicts if x.get('artifact')==a['id'] and x.get('gate')==g and x.get('version')==a['version'] and x.get('fp')==a['fp'] and (rv is None or x.get('rule_version')==rv)]
    return v[-1] if v else None
def record_state(a,artifacts,verdicts,policy,routes):
    """(faults, reviews) of one registered record, from data alone. The same
    questions Manifest.own asks, minus the two it needs the files and the trust
    list for: file bytes are not re-hashed and no signature is verified, so a
    gate only a person answers is at best a review item here."""
    F=[];R=[];i=a.get('id')
    def f(code,detail,gate=None):F.append(dict(code=code,artifact=i,gate=gate,detail=detail))
    def r(code,detail,gate=None):R.append(dict(code=code,artifact=i,gate=gate,detail=detail))
    try:refs=dependency_refs(a);fp=record_fingerprint(a)
    except (ValueError,TypeError,KeyError,AttributeError):f('RECORD CHANGED','selected or guard dependency references are malformed');return F,R
    if fp!=a.get('fp') or type(a.get('version')) is not int:f('RECORD CHANGED','the record does not match its own fingerprint');return F,R
    if a.get('draft'):f('DRAFT','made in draft mode; a draft is not approved evidence')
    for p in refs:
        q=artifacts.get(p['id'])
        if not q:f('STALE INPUT',f"input {p['id']} is not on record")
        elif q.get('sha256')!=p['sha256'] or q.get('fp')!=p['fp'] or q.get('version')!=p['version']:f('STALE INPUT',f"input {p['id']} changed after this was made; make it again and check it again")
        elif q.get('draft'):f('DRAFT INPUT',f"input {p['id']} is a draft")
    G,bad=gates_for(policy,a['kind'])
    if bad:f(*bad)
    H=policy.get('human',{})
    for g,rv in G.items():
        if str(rv).startswith('not-'):f('NOT BUILT',f'no check answers this gate yet ({rv})',g);continue
        if g not in H and not routes.get(a['kind'],{}).get(g):f('NO ROUTE','the policy owes this gate and no checker is routed to it',g);continue
        v=_verdict(verdicts,a,g,rv)
        if v is None:
            f('STALE VERDICT' if any(x.get('artifact')==i and x.get('gate')==g for x in verdicts) else 'NO VERDICT','no verdict for this version under the current rules',g);continue
        E=v.get('evidence') or [];lines=[e.get('verdict') for e in E if isinstance(e,dict)]
        if v.get('verdict')=='FAIL':f('FAIL','recorded as FAIL',g)
        elif v.get('verdict')=='PASS':
            if 'PASS' not in lines or len(lines)!=len(E) or any(x in ('FAIL','NEEDS REVIEW') for x in lines):f('NO EVIDENCE','recorded as PASS without evidence that is itself a pass',g)
            elif g in H:r('SIGNATURE UNVERIFIED',f"only a person ({H[g]}) answers this gate; the signature is verified by the runner, not here",g)
        elif v.get('verdict')=='NEEDS REVIEW':r('NEEDS REVIEW','open findings for a person to decide',g)
        elif v.get('verdict')=='NOT APPLICABLE':r('NOT APPLICABLE','a claim, not a pass',g)
        else:f('BAD RECORD','unknown verdict on record',g)
    return F,R

def assess(profile,stages,bindings,artifacts,verdicts,*,policy=None,routes=None):
    """Recorded evidence for one project, link by link.

    stages     the project's stage list (id, department, makes or files, needs)
    bindings   role id -> stage ids, as in an independently pinned production scope
    artifacts  the manifest's artifacts, by id
    verdicts   the manifest's verdict rows
    """
    policy=_policy(policy);routes=_routes(routes);Q=roles(profile);C=closure(Q);D=depth(Q);raw=set(policy.get('raw',[]))
    need(isinstance(stages,list) and isinstance(bindings,dict) and isinstance(artifacts,dict) and isinstance(verdicts,list),'stage list, role bindings, artifact records and verdict rows required')
    by={};order={}
    for n,st in enumerate(stages):
        need(isinstance(st,dict) and isinstance(st.get('id'),str) and st['id'] not in by,'duplicate or invalid stage');by[st['id']]=st;order[st['id']]=n
    outs={i:PC.source_outputs(st,ROOT,policy,ROOT) for i,st in by.items()}
    need(all(isinstance(a,dict) and a.get('id')==i for i,a in artifacts.items()),'every artifact record carries its own id')
    stage_role={};faults={i:[] for i in Q};reviews={i:[] for i in Q};made={i:[] for i in Q};project=[]
    def f(role,code,detail,artifact=None,gate=None,stage=None):faults[role].append(dict(code=code,role=role,stage=stage,artifact=artifact,gate=gate,detail=detail))
    for role,L in bindings.items():
        if role not in Q:project.append(dict(code='FOREIGN ROLE',role=role,detail='not a role of this profile'));continue
        if not isinstance(L,list) or not L or len(set(L))!=len(L):f(role,'BAD BINDING','a nonempty list of distinct stages is required');continue
        if not Q[role].many and len(L)!=1:f(role,'BAD BINDING','one role, one stage')
        for s in L:
            if s not in by:f(role,'MISSING LINK','the bound stage is not in the project',stage=s)
            elif s in stage_role:f(role,'BAD BINDING','stage already bound as '+stage_role[s],stage=s)
            else:stage_role[s]=role
    bound={i:[s for s,r in stage_role.items() if r==i] for i in Q}
    producer={}
    for s,role in stage_role.items():
        for o in outs[s]:producer[o['id']]=role
    refs_of={}
    def refs(i):
        if i not in refs_of:
            try:refs_of[i]=[p['id'] for p in dependency_refs(artifacts[i])]
            except (ValueError,TypeError,KeyError,AttributeError):refs_of[i]=[]
        return refs_of[i]
    up={}
    def upstream(i):
        """Everything record i was made from, by its recorded pins. A loop in
        the pins is cut, and is reported where it is found, as WRONG ORDER."""
        if i in up:return up[i]
        seen=set();todo=list(refs(i))
        while todo:
            j=todo.pop()
            if j in seen:continue
            seen.add(j)
            if j in up:seen|=up[j]
            else:todo+=refs(j)
        up[i]=seen;return seen
    for i,v in Q.items():
        if not bound[i]:
            if required(v):f(i,'MISSING LINK','the contract requires this role and no stage is bound to it')
            continue
        have=Counter()
        for s in bound[i]:
            st=by[s]
            if st.get('department')!=v.department:f(i,'WRONG DEPARTMENT',f"expected {v.department}, found {st.get('department')}",stage=s)
            if v.mode=='production' and st.get('diagnostic'):f(i,'DIAGNOSTIC STAGE','a stage declared diagnostic cannot fill a production role',stage=s)
            for o in outs[s]:
                have[o['kind']]+=1
                if o['kind'] not in dict(v.kinds):
                    if o['kind'] not in raw:f(i,'FOREIGN OUTPUT','undeclared typed output '+o['kind'],artifact=o['id'],stage=s)
                    continue
                a=artifacts.get(o['id'])
                if a is None:f(i,'UNREGISTERED','declared output is not on record; there is no evidence for it',artifact=o['id'],stage=s);continue
                if a.get('kind')!=o['kind']:f(i,'RECORD CHANGED','the record is of another kind than the stage declares',artifact=o['id'],stage=s);continue
                made[i].append(o['id']);F,R=record_state(a,artifacts,verdicts,policy,routes)
                faults[i]+=[dict(x,role=i,stage=s) for x in F];reviews[i]+=[dict(x,role=i,stage=s) for x in R]
        for k,n in v.kinds:
            if have[k]<n*(1 if v.many else len(bound[i])):f(i,'WRONG KIND',f'needs {n} {k}, found {have[k]}')
            elif not v.many and have[k]>n:f(i,'WRONG KIND',f'exactly {n} {k} expected, found {have[k]}')
    # What each record was really made from, held to what the contract says
    # the role is made from. A declared order that the records do not follow
    # is not an order.
    for i,v in Q.items():
        if v.mode not in ('production','diagnostic') or not made[i]:continue
        direct=set();allup=set()
        for a in made[i]:direct|=set(refs(a));allup|=upstream(a)
        first=min(order[s] for s in bound[i]);declared=set(deps(v))
        for j in v.direct+v.guard_direct:
            if bound[j] and made[j] and not direct&set(made[j]):f(i,'MISSING PARENT',f'the contract makes this directly from {j}; no record of {j} is among its recorded inputs')
        for j in v.ancestors:
            if bound[j] and made[j] and not allup&set(made[j]):f(i,'MISSING PARENT',f'the contract puts {j} upstream; no record of {j} is in its recorded ancestry')
        for j in v.any_direct:
            if made[j] and not direct&set(made[j]):f(i,'MISSING PARENT',f'at least one record of {j} must be a recorded input')
        for j in v.any_ancestors:
            if made[j] and not allup&set(made[j]):f(i,'MISSING PARENT',f'at least one record of {j} must be in its recorded ancestry')
        for j in declared:
            if any(order[s]>=first for s in bound[j]):f(i,'WRONG ORDER',f'{j} is declared upstream and its stage does not come first')
            if any(a in upstream(b) for a in made[i] for b in made[j]):f(i,'WRONG ORDER',f'{j} is declared upstream and its record was made from this one')
        for p in sorted(direct):
            q=artifacts.get(p)
            if q is None or q.get('kind') in raw:continue
            pr=producer.get(p)
            if pr is None:f(i,'UNDECLARED INPUT','made from a typed record that no role of this profile accounts for',artifact=p)
            elif pr==i:continue
            elif Q[pr].mode=='diagnostic' and v.mode=='production' and pr not in declared:f(i,'DIAGNOSTIC INPUT',f'a production record was made from the diagnostic role {pr}',artifact=p)
            elif pr not in C[i]:f(i,'UNDECLARED INPUT',f'made from {pr}, which the contract does not put upstream of this role',artifact=p)
    own={i for i in Q if faults[i]}
    def held(i):return sorted((j for j in C[i] if j in own),key=lambda j:(D[j],j))
    rows={}
    shown={i for i,v in Q.items() if v.department in FINISHING}
    shown|={j for i in list(shown) for j in deps(Q[i])}
    for i,v in Q.items():
        if i not in shown:continue
        h=held(i);qc=[j for j in h if Q[j].department in QC_DEPARTMENTS]
        if not bound[i] and not required(v):state='NOT BOUND'
        elif faults[i] or h:state=BLOCKED
        elif reviews[i]:state=REVIEW
        else:state=RECORDED
        rows[i]=dict(role=i,link=link_of(v),department=v.department,mode=v.mode,required=required(v),stages=sorted(bound[i],key=order.get),records=made[i],
                     state=state,faults=faults[i],reviews=reviews[i],blocked_by=h,
                     independent_checks_owed_first=qc if v.department in DELIVERY_DEPARTMENTS else [])
    links=[]
    for name in (INPUTS,)+tuple(n for n,_ in LINKS):
        L=sorted((r for r in rows.values() if r['link']==name),key=lambda r:(D[r['role']],r['role']));req=[r for r in L if r['required']]
        states={r['state'] for r in L if r['state']!='NOT BOUND'}
        if not req and not states:verdict=UNDECLARED
        elif BLOCKED in states:verdict=BLOCKED
        elif REVIEW in states:verdict=REVIEW
        else:verdict=RECORDED
        links.append(dict(link=name,verdict=verdict,required_roles=len(req),bound_roles=sum(1 for r in L if r['stages']),
                          own_faults=sum(len(r['faults']) for r in L),review_items=sum(len(r['reviews']) for r in L),
                          blocked_by=sorted({j for r in L for j in r['blocked_by']}),roles=L))
    qc=owed_qc(profile,policy)
    for l in links:
        if l['link']=='delivery' and l['verdict']!=UNDECLARED and qc['undeclared']:
            l['undeclared_independent_checks']=qc['undeclared']
    # A retake repeats the roles whose own records are at fault, and whatever
    # was made from them. Everything else on record stays as it is.
    roots=sorted((i for i in own if not held(i)),key=lambda i:(D[i],i));again=set(own)
    for i in Q:
        if bound[i] and set(C[i])&own:again.add(i)
    keep=sorted((i for i in Q if made[i] and i not in again),key=lambda i:(D[i],i))
    V={l['verdict'] for l in links}
    overall=BLOCKED if BLOCKED in V or project else REVIEW if REVIEW in V else RECORDED
    return dict(format=FORMAT,version=RULES,authority=AUTHORITY,profile=profile,verdict=overall,links=links,project_faults=project,
                independent_checks=qc['checks'],undeclared_independent_checks=qc['undeclared'],
                retake=dict(roots=roots,repeat=sorted(again,key=lambda i:(D[i],i)),untouched=keep),
                witnessed=False,signatures_verified=False,production_ready=False,
                limits=['Rows on record only: no checker was run and no file was read.','No signature is verified here; a gate only a person answers is at best a review item.',
                        'A link reported as '+RECORDED+' is not approved and not released. Release is studio/run.py --release only.'])

def main(argv=None):
    p=argparse.ArgumentParser(description='Read-only finishing department inventory. Prints JSON. Exit 0 only for a static inventory with nothing unanswered; 3 for anything held; 2 for wrong use.')
    p.add_argument('view',choices=('chain','registration','checks','assess'));p.add_argument('--profile',type=Path,required=True,help='JSON with exactly: '+' '.join(PROFILE_KEYS))
    p.add_argument('--project',type=Path);p.add_argument('--scope',type=Path);p.add_argument('--manifest',type=Path)
    a=p.parse_args(argv)
    try:
        profile=json.loads(a.profile.read_text())
        if a.view=='chain':r=canonical(profile);ok=not r['undeclared_links']
        elif a.view=='registration':r=registration(profile);ok=r['complete']
        elif a.view=='checks':r=owed_qc(profile);ok=not r['undeclared']
        else:
            need(a.project and a.scope and a.manifest,'assess needs --project, --scope and --manifest')
            m=json.loads(a.manifest.read_text());r=assess(profile,json.loads(a.project.read_text())['stages'],json.loads(a.scope.read_text())['bindings'],m['artifacts'],m['verdicts']);ok=False
        print(json.dumps(r,indent=1,sort_keys=True));return 0 if ok else 3
    except (Refused,ValueError,TypeError,KeyError,OSError) as e:
        print('REFUSED:',e,file=sys.stderr);return 2
if __name__=='__main__':sys.exit(main())
