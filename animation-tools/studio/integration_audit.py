"""Read-only cross-department integration audit. Code and metadata only.

    python3 studio/integration_audit.py [--json] [--cast a,b]

Imports the real policy, gate routes, production contract (every valid
profile combination), regression registry, department graph, automatic
metadata composer and runner mode tables, then reports mechanically:

  front_door        what the single studio command dispatches to, whether any
                    front-door path can reach the release guard, and whether
                    the front door accepts what the project factory emits
  profiles          per profile: required roles by how they can be declared
                    (owed source/supplied input, automatic, manual work order,
                    not declarable), and kinds that carry a not-built gate
  roles             contract roles naming a missing worker file or a mode the
                    runner does not know
  gates             policy kind/gate pairs: routed, human, not-built hold, or
                    unanswerable (no route, no person, no hold)
  optional_roles    optional roles whose gates nobody else in the profile owes
                    and which a required role lists as a hard predecessor
  orphan_modes      runner worker modes no contract role uses
  receipt_binding   modes whose execution class has a class-level receipt
                    checker that never names the mode (static, inferred)
  department_order  role dependencies that run against the stated order
  sample_literals   sample-story names in production paths outside the fence
  suites            regression files the registry does not know

Nothing is run, rendered, signed, approved or written. A count of zero is a
statement about this inventory only. Missing coverage is reported as missing;
nothing here is a gate verdict or a readiness claim. Exit 1 while anything is
unresolved, 2 if the audit itself could not complete.
"""
import argparse,ast,collections,importlib,inspect,itertools,json,re,sys,textwrap
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
for _p in (ROOT/'studio',ROOT):
    if str(_p) not in sys.path:sys.path.insert(0,str(_p))
FORMAT='integration-audit-1'
# Dependency order stated for the studio. Contract departments mapped onto it.
DEPARTMENT_ORDER=('intake','planning','character-design','layout','motion','animation','camera','world','background','drawing','effects','lighting','render','compositing','finishing','sound','visual-qc','quality','final')
PRODUCTION_DIRS=('studio','plan','series','character','assets','design','motion','world','render','finish','narration','observer','qa','gates','film','grey3d')
GENERIC_SAMPLE=re.compile(r'(?i:shots34|scene34|\bch34\b|ch34[-_]|chapter[ _-]?34|last[-_]step)|The Last Step')
SOURCES=('typed-text','chapter-package');AUDIO=('spoken','wordless');SOUND=('procedural','local-sfx');CHARACTER=('supplied','native-generated','native-reuse')

def _mods():
    from studio import production_contract as PC,run as RUN,department_graph as DG,optical_profile as OPT,next_metadata as NM,studio_app as APP,lineage as LN,legacy_fence as LF
    import policy as PL,gateset as GS,registry as REG
    return dict(PC=PC,RUN=RUN,DG=DG,OPT=OPT,NM=NM,APP=APP,LN=LN,LF=LF,PL=PL,GS=GS,REG=REG)

def runner_workers(RUN):
    """The closed worker -> modes table inside run.coordinator_mode, read from its source."""
    tree=ast.parse(inspect.getsource(RUN.coordinator_mode))
    node=next(n.value for n in ast.walk(tree) if isinstance(n,ast.Assign) and any(isinstance(t,ast.Name) and t.id=='workers' for t in n.targets))
    return eval(compile(ast.Expression(node),'coordinator_mode.workers','eval'),vars(RUN))

def effective_mode(RUN,worker,arg):
    """Mirror of the renaming run.coordinator_mode applies to a command argument."""
    if worker==getattr(RUN,'LOCAL_SFX_WORKER',None):return 'local-sfx-plan'
    if worker==getattr(RUN,'REVIEWED_SOUND_WORKER',None):return 'reviewed-sfx-binding'
    if worker==getattr(RUN,'NARRATOR_BODY_WORKER',None):return RUN.NARRATOR_BODY_MODE if arg=='build' else RUN.NARRATOR_BODY_CANDIDATE
    return arg

def profiles(PC,OPT,cast,rates=(24,48,60)):
    out=[];refused=[]
    for c in itertools.product(SOURCES,AUDIO,SOUND,CHARACTER,OPT.MODES):
        try:out.append((c,PC.requirements(c[0],c[1],list(cast),list(rates),c[2],c[3],c[4])))
        except ValueError as e:refused.append(dict(profile='/'.join(c),why=str(e)[:120]))
    return out,refused

def expected(PC,role,c):
    try:return PC.expected_coordinator(role,c[2],c[1],c[3],c[0],c[4])
    except (ValueError,KeyError,TypeError,ImportError) as e:return 'ERROR:'+type(e).__name__

def declarable(DG,mode,cache={}):
    """Can `studio_app compose` (department_graph) declare this mode at all?"""
    if mode not in cache:
        try:DG.declaration(mode,'probe',{'output_id':'probe'});cache[mode]=True
        except ValueError as e:cache[mode]='unknown fixed production department mode' not in str(e)
        except (KeyError,TypeError,AttributeError,ImportError):cache[mode]=True
    return cache[mode]

def front_door(M):
    APP,RUN=M['APP'],M['RUN'];out={}
    tree=ast.parse(inspect.getsource(APP.main));sub=[]
    for n in ast.walk(tree):
        if isinstance(n,ast.Compare) and isinstance(n.comparators[0],ast.List) and len(n.comparators[0].elts)==1 and isinstance(n.comparators[0].elts[0],ast.Constant):sub.append(n.comparators[0].elts[0].value)
        if isinstance(n,ast.Call) and getattr(n.func,'attr','')=='add_parser' and n.args and isinstance(n.args[0],ast.Constant):sub.append(n.args[0].value)
    out['command']='python3 studio/studio_app.py <subcommand>';out['subcommands']=sorted(set(sub))
    # Every call of the runner made from a front-door module, with its release argument.
    calls=[]
    for name in ('studio.studio_app','studio.production_launch','studio.production_desk','studio.next_metadata','studio.department_graph','studio.retake_report'):
        try:src=inspect.getsource(importlib.import_module(name))
        except (ImportError,OSError):continue
        for n in ast.walk(ast.parse(src)):
            if isinstance(n,ast.Call) and getattr(n.func,'attr','')=='run' and isinstance(getattr(n.func,'value',None),ast.Name) and n.func.value.id in ('RUN','R'):
                kw={k.arg:k.value for k in n.keywords};rel=kw.get('release')
                calls.append(dict(module=name,line=n.lineno,release=('None' if isinstance(rel,ast.Constant) and rel.value is None else 'absent' if rel is None else 'set')))
    out['runner_calls']=calls;out['release_reachable_from_front_door']=any(c['release']=='set' for c in calls)
    # Does the front door accept the first executable stage the factory emits
    # for a source nobody has signed yet (diagnostic normalization)?
    st=dict(id='source-normalization',department='intake',needs=['src'],diagnostic=True,inputs=['src:story.txt'],run=['{py}','studio/source_normalization.py','normalize-source'],makes=[dict(id='story-source',kind='story-source',path='story-source.json')])
    try:runner=RUN.coordinator_mode(st)
    except (ValueError,TypeError,KeyError) as e:runner='REFUSED: '+str(e)[:120]
    try:APP.verify_data_graph(dict(stages=[st]));app='ACCEPTED'
    except ValueError as e:app='REFUSED: '+str(e)[:120]
    out['factory_diagnostic_normalization']=dict(runner_mode=runner,front_door=app,conflict=(runner=='normalize-source' and app!='ACCEPTED'))
    return out

def gate_inventory(M):
    PL,GS=M['PL'],M['GS'];P=PL.POLICY;human=P.get('human',{});rows=collections.Counter();unanswerable=[];held=collections.defaultdict(list)
    for kind,gates in P['gates'].items():
        for g,rv in (gates or {}).items():
            if str(rv).startswith('not-'):rows['not_built_hold']+=1;held[kind].append(g)
            elif GS.routed(kind,g):rows['routed']+=1
            elif g in human:rows['human']+=1
            else:rows['unanswerable']+=1;unanswerable.append(kind+'/'+g)
    dead=sorted(k+'/'+g for k,gs in GS.ROUTES.items() for g in gs if g not in (P['gates'].get(k) or {}))
    return dict(counts=dict(rows),unanswerable=sorted(unanswerable),routes_without_policy=dead,not_built={k:sorted(v) for k,v in sorted(held.items())})

def receipt_binding(M,modes_by_worker):
    """Static: class-level receipt checkers and the modes they never name."""
    RUN,LN=M['RUN'],M['LN'];checkers={'in-process-visual-finish':'visual_finish_matches','in-process-preview-visual':'preview_visual_matches','in-process-preview-media':'preview_media_matches','in-process-environment-metadata':'environment_matches','in-process-sound':'sound_proof_matches','in-process-depth-rank':'depth_rank_matches','in-process-design-view':'design_view_matches','in-process-component-materialization':'component_materialization_matches','in-process-design-return':'design_return_matches'}
    try:owns=importlib.import_module('studio.receipt_binding').owns
    except (ImportError,AttributeError):owns=None
    out={}
    for cls,fn in checkers.items():
        f=getattr(LN,fn,None)
        if f is None:out[cls]=dict(checker=fn,error='checker missing');continue
        try:tree=ast.parse(textwrap.dedent(inspect.getsource(f)))
        except (OSError,SyntaxError,TypeError):out[cls]=dict(checker='studio/lineage.py:'+fn,error='checker source unreadable');continue
        known=set();scope=dict(vars(LN))
        for n in ast.walk(tree):
            if isinstance(n,ast.ImportFrom):
                for a in n.names:
                    try:scope[a.asname or a.name]=importlib.import_module(n.module+'.'+a.name)
                    except ImportError:
                        try:scope[a.asname or a.name]=getattr(importlib.import_module(n.module),a.name)
                        except (ImportError,AttributeError):pass
        for n in ast.walk(tree):
            if isinstance(n,ast.Constant) and isinstance(n.value,str):known.add(n.value)
            elif isinstance(n,ast.Attribute) and isinstance(n.value,ast.Name) and n.value.id in scope:
                v=getattr(scope[n.value.id],n.attr,None)
                if isinstance(v,str):known.add(v)
                elif isinstance(v,(tuple,list,set,frozenset,dict)):known.update(x for x in v if isinstance(x,str))
        mine=sorted(m for ms in modes_by_worker.values() for m in ms if RUN.coordinator_execution(m)==cls)
        exact={m for m in mine if owns and owns(m)}      # bound per mode by studio/receipt_binding.py where that module exists
        out[cls]=dict(checker='studio/lineage.py:'+fn,modes=len(mine),exactly_bound=len(exact),unnamed=sorted(set(mine)-known-exact))
    return out

def sample_literals(M,generic_limit=15):
    """Sample names are read from the sample's own cast and project files at
    run time, never listed here. A cast id that occurs as a word in more than
    `generic_limit` unfenced files is ordinary vocabulary, not a name: it is
    skipped and reported as skipped."""
    LF=M['LF'];fenced=set(LF.LEGACY);words=set();phrases=set()
    try:
        for row in json.loads((ROOT/'cast-ch34.json').read_text()):
            if isinstance(row.get('id'),str) and len(row['id'])>=5 and row.get('level',9)<=2:words.add(row['id'].lower())
            phrases|={t.strip().lower() for t in row.get('match',[]) if isinstance(t,str) and ' ' in t.strip() and len(t.strip())>=6}
    except (OSError,ValueError,AttributeError):pass
    if (ROOT/'projects').is_dir():phrases|={p.stem.lower() for p in (ROOT/'projects').glob('*.json')}
    me=Path(__file__).resolve().relative_to(ROOT).as_posix();texts={}
    for d in PRODUCTION_DIRS:
        for f in sorted((ROOT/d).rglob('*.py')) if (ROOT/d).is_dir() else []:
            rel=f.relative_to(ROOT).as_posix()
            if '__pycache__' in rel or rel in (me,'studio/legacy_fence.py'):continue
            try:texts[rel]=f.read_text(errors='replace').splitlines()
            except OSError:continue
    spread={w:sum(1 for rel,lines in texts.items() if rel not in fenced and any(re.search(r'(?i)\b'+re.escape(w)+r'\b',l) for l in lines)) for w in words}
    skipped=sorted(w for w,n in spread.items() if n>generic_limit);words-=set(skipped)
    parts=[r'\b'+re.escape(w)+r'\b' for w in sorted(words)]+[re.escape(t).replace('\\-','[-_ ]').replace('\\ ','[-_ ]') for t in sorted(phrases)]
    named=re.compile('(?i)('+'|'.join(parts)+')') if parts else None
    hits=[];fenced_hits=collections.Counter()
    for rel,lines in texts.items():
        for n,line in enumerate(lines,1):
            m=GENERIC_SAMPLE.search(line) or (named.search(line) if named else None)
            if not m:continue
            if rel in fenced:fenced_hits[rel]+=1
            else:hits.append(dict(file=rel,line=n,token=m.group(0).lower()))
    by=collections.Counter(h['file'] for h in hits)
    return dict(tokens_from_sample_files=len(words)+len(phrases),skipped_generic_tokens=skipped,fenced_files=dict(sorted(fenced_hits.items())),unfenced_files=dict(sorted(by.items())),unfenced=hits)

def suites(M):
    REG=M['REG'];S=REG.SUITES;known={Path(v).name for v in S.values() if isinstance(v,str)}
    files=sorted(p.name for p in (ROOT/'regress').glob('*.py'))
    tests=[f for f in files if re.search(r'^\s*(class \w+\(.*TestCase\)|def test_)',(ROOT/'regress'/f).read_text(errors='replace'),re.M)]
    return dict(registered=len(S),regress_files=len(files),test_files=len(tests),unregistered_test_files=sorted(set(tests)-known),registered_missing=sorted(v for v in S.values() if isinstance(v,str) and not (ROOT/v).is_file()))

def audit(cast=('alpha','beta')):
    M=_mods();PC,RUN,DG,OPT,NM,PL,GS=(M[k] for k in ('PC','RUN','DG','OPT','NM','PL','GS'))
    P=PL.POLICY;raw=set(P.get('raw',()));workers=runner_workers(RUN)
    modes_by_worker={w:tuple(ms) for w,ms in workers.items()}
    runner_modes={effective_mode(RUN,w,a) for w,ms in workers.items() for a in ms}
    profs,refused=profiles(PC,OPT,cast);gates=gate_inventory(M);held=gates['not_built']
    rank={d:i for i,d in enumerate(DEPARTMENT_ORDER)};used=set()
    missing_files=set();unknown_modes=set();undeclarable=set();unknown_kinds=set();unnamed=set();unknown_departments=set()
    optional_candidates={};order=collections.Counter();order_examples={};dept_edges=collections.defaultdict(set);per=[]
    for c,Q in profs:
        name='/'.join(c);how=collections.Counter();by_dept=collections.defaultdict(collections.Counter);blocked=collections.defaultdict(set)
        produced=collections.Counter(k for r in Q.values() if not r.optional for k,_ in r.kinds)
        for rid,r in Q.items():
            base=rid.split('@',1)[0];mode=expected(PC,rid,c)
            if mode:used.add(mode)
            if r.department not in rank:unknown_departments.add(r.department)
            for w in r.workers:
                if not (ROOT/w).is_file():missing_files.add(base+' -> '+w)
            for k,_ in r.kinds:
                if k not in P['gates'] and k not in raw:unknown_kinds.add(base+' -> '+k)
                if k in held and not r.optional:blocked[k].add(base)
            if r.optional:status='optional'
            elif r.mode in ('source','supplied'):status='owed_input'
            elif mode and mode.startswith('ERROR:'):status='contract_error'
            elif mode and mode not in runner_modes:status='unknown_mode';unknown_modes.add(base+' -> '+mode)
            elif mode and not declarable(DG,mode):status='not_declarable';undeclarable.add(base+' -> '+mode)
            elif mode and mode in NM.FIXED and not r.many and r.rate is None:status='automatic'
            elif mode:status='manual_work_order'
            elif r.workers:status='direct_worker_manual'
            else:status='no_worker_named';unnamed.add(base)
            how[status]+=1;by_dept[r.department][status]+=1
            deps=set(r.direct+r.ancestors+r.guard_direct+r.any_direct+r.any_ancestors)
            for d in deps:
                a,b=Q[d].department,r.department
                if a!=b:dept_edges[b].add(a)
                if rank.get(a,-1)>rank.get(b,10**6):
                    order[(a,b)]+=1;order_examples.setdefault((a,b),d.split('@',1)[0]+' -> '+base)
            if r.optional:
                gs={g for k,_ in r.kinds for g,rv in (P['gates'].get(k) or {}).items() if not str(rv).startswith('not-')}
                owed=any(produced[k] for k,_ in r.kinds)
                hard=sorted({x.split('@',1)[0] for x,v in Q.items() if not v.optional and rid in v.direct+v.guard_direct+v.ancestors})
                if gs and not owed and hard:optional_candidates.setdefault(base,dict(gates=sorted(gs),required_dependants=hard,profiles=0))['profiles']+=1
        per.append(dict(profile=name,roles=len(Q),how=dict(how),departments={d:dict(v) for d,v in sorted(by_dept.items())},not_built_kinds={k:sorted(v)[:6] for k,v in sorted(blocked.items())}))
    orphans=sorted(runner_modes-used)
    # Department-level cycles: no linear department order can satisfy these.
    def reach(a,seen=None):
        seen=set() if seen is None else seen
        for b in dept_edges.get(a,()):
            if b not in seen:seen.add(b);reach(b,seen)
        return seen
    mutual=sorted({tuple(sorted((a,b))) for a in dept_edges for b in reach(a) if a!=b and a in reach(b)})
    fd=front_door(M);rb=receipt_binding(M,modes_by_worker);sl=sample_literals(M);su=suites(M)
    agg=collections.Counter()
    for p in per:agg.update(p['how'])
    findings=[]
    def add(severity,code,count,detail):
        if count:findings.append(dict(severity=severity,code=code,count=count,detail=detail))
    add('must-fix','FRONT_DOOR_REFUSES_FACTORY_GRAPH',int(fd['factory_diagnostic_normalization']['conflict']),'studio_app.verify_data_graph refuses the diagnostic normalize-source stage the project factory emits for an unsigned source; the runner itself accepts it')
    add('must-fix','ROLE_MODE_UNKNOWN_TO_RUNNER',len(unknown_modes),'contract roles expect a coordinator mode the runner table does not contain')
    add('must-fix','ROLE_WORKER_FILE_MISSING',len(missing_files),'contract roles name a worker file that is not in the tree')
    add('must-fix','ROLE_KIND_WITHOUT_POLICY',len(unknown_kinds),'contract role output kinds with no policy gate entry')
    add('must-fix','GATE_UNANSWERABLE',len(gates['unanswerable']),'policy gates with no route, no human role and no not-built hold: nothing can ever record a verdict')
    add('should-fix','NO_RELEASE_PATH_FROM_FRONT_DOOR',int(not fd['release_reachable_from_front_door']),'every runner call made by the front door passes release=None; the release guard is reachable only through studio/run.py --release')
    add('should-fix','ROLE_NOT_DECLARABLE',len(undeclarable),'required roles whose mode department_graph cannot declare; only a hand-written project stage reaches them')
    add('should-fix','RECEIPT_CHECKER_DOES_NOT_NAME_MODE',sum(len(v.get('unnamed',())) for v in rb.values())+sum(1 for v in rb.values() if v.get('error')),'modes whose execution class is checked by a class-level receipt matcher that never names them (static reading; confirm per mode)')
    add('should-fix','OPTIONAL_ROLE_CAN_DISAPPEAR',len(optional_candidates),'optional roles with blocking gates that no required role owes and that a required role lists as a hard predecessor')
    add('should-fix','SAMPLE_LITERAL_OUTSIDE_FENCE',len(sl['unfenced_files']),'production-path files outside studio/legacy_fence.LEGACY that name the sample stories')
    add('should-fix','UNREGISTERED_TEST_FILES',len(su['unregistered_test_files']),'regress test files that registry.SUITES does not name')
    add('owed','NOT_BUILT_HOLDS',gates['counts'].get('not_built_hold',0),'policy gates deliberately held as not-built; nothing of these kinds can be released')
    add('owed','MANUAL_WORK_ORDER_ROLES',agg['manual_work_order']+agg['direct_worker_manual']+agg['no_worker_named'],'required role instances (summed over profiles) the automatic composer cannot declare: an exact work order or hand-written stage is needed')
    add('info','DEPARTMENT_ORDER_AGAINST_STATED',sum(order.values()),'role dependency instances where a later department in the stated order feeds an earlier one; '+str(len(mutual))+' department pairs depend on each other, so order is enforced per role, not per department')
    add('info','ORPHAN_RUNNER_MODES',len(orphans),'runner worker modes no contract role in any profile uses')
    add('info','NO_WORKER_NAMED_ROLES',len(unnamed),'required roles with neither a coordinator mode nor a named worker; bound by output kind only')
    return dict(format=FORMAT,cast=list(cast),media_or_provider_invoked=False,readiness_claim=None,
        front_door=fd,profiles=dict(valid=len(profs),refused=refused,totals=dict(agg),rows=per),
        roles=dict(unknown_modes=sorted(unknown_modes),missing_worker_files=sorted(missing_files),unknown_kinds=sorted(unknown_kinds),not_declarable=sorted(undeclarable),no_worker_named=sorted(unnamed),unknown_departments=sorted(unknown_departments)),
        gates=gates,optional_roles=dict(sorted(optional_candidates.items())),
        orphan_modes=dict(count=len(orphans),declarable=[m for m in orphans if declarable(DG,m)],not_declarable=[m for m in orphans if not declarable(DG,m)]),
        runner=dict(workers=len(workers),modes=len(runner_modes),media_modes=len(RUN.MEDIA_MODES),automatic_modes=len(NM.FIXED)),
        receipt_binding=rb,
        department_order=dict(stated=list(DEPARTMENT_ORDER),against=[dict(feeds=a,consumer=b,count=n,example=order_examples[(a,b)]) for (a,b),n in sorted(order.items(),key=lambda x:-x[1])],mutual_dependence=[list(x) for x in mutual]),
        sample_literals=sl,suites=su,findings=findings,
        unresolved=sum(1 for f in findings if f['severity'] in ('must-fix','should-fix','owed')))

def table(r):
    L=['integration audit ('+r['format']+'): '+str(r['profiles']['valid'])+' valid profiles, '+str(r['runner']['modes'])+' runner modes, '+str(r['runner']['automatic_modes'])+' automatic','']
    L.append(f"{'severity':<11}{'count':>7}  finding")
    for f in r['findings']:L.append(f"{f['severity']:<11}{f['count']:>7}  {f['code']}: {f['detail']}")
    L+=['','role instances over all profiles: '+', '.join(f'{k}={v}' for k,v in sorted(r['profiles']['totals'].items())),'gates: '+', '.join(f'{k}={v}' for k,v in sorted(r['gates']['counts'].items())),'no readiness claim is made; unresolved='+str(r['unresolved'])]
    return '\n'.join(L)

def main(argv=None):
    a=argparse.ArgumentParser(description=__doc__,formatter_class=argparse.RawDescriptionHelpFormatter);a.add_argument('--json',action='store_true');a.add_argument('--cast',default='alpha,beta')
    n=a.parse_args(argv)
    try:r=audit(tuple(x for x in n.cast.split(',') if x))
    except Exception as e:
        print(json.dumps(dict(format=FORMAT,status='AUDIT_DID_NOT_COMPLETE',reason=type(e).__name__+': '+str(e)[:300])),file=sys.stderr);return 2
    print(json.dumps(r,indent=1,sort_keys=True) if n.json else table(r));return 1 if r['unresolved'] else 0
if __name__=='__main__':raise SystemExit(main())
