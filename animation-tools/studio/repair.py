"""REPAIR LOOP. Turns failures into repair orders, has the right department redo the smallest thing that can cure each one, and checks again.

  order = dict(id, key, rule, fault, entity, shot, rate, frames, observed, artifact, version, source, cause, department, stage, invalidates, voids, gates, attempts, status, why, broke)
  cause       from the rule's registered data for this kind of fault; 'unknown' when none is registered. Never guessed.
  department  from the same place, or the rule's own department.
  stage       of the stages the failed file was made by or from, the one of that department that throws away the least when redone. A stage says its department in the
              project file ("department": "drawing"). When no stage belongs to it the order goes to a person; it is not sent to somebody else.
  status      OPEN, REPAIRED, ESCALATED (an independent reviewer takes it), PLANNED (dry run)

This file never edits a tolerance or a verdict. The registered rules, the policy and the code of the checkers are fingerprinted before a worker is called and again
after: if they moved, the order is ESCALATED and the result does not count. A repair counts only when unproved() has nothing left to say: a PASS of the same rule, for the
same file, entity and rate, over EVERY unit that failed, on a new version of the file, by the code of the checker as it is now, from a run after the repair; and every gate of everything
the repair undid was run again in that run. No other failure may be new. The number of tries is limited, two tries in a row that make nothing better end it, and tries are kept in OUT/logs/repair.json, so
starting the loop again does not start the count again. Workers and the judge are functions passed in: worker(order) changes the work; judge(order or None) -> findings.
REPAIRED IS NOT READY. An order says REPAIRED for its one finding. repair() as a whole says READY only when nothing fails, nothing was given up and nothing waits for a person;
with a NEEDS REVIEW left it says NOT READY and lists what is open.
NEEDS REVIEW findings are not repaired: a person settles them. A finding about an older version of a file never starts a repair (an idea from
dot/takeover-local-20261227 f6b214e, studio/repair_tasks.py)."""
import sys,os,ast,copy,json,hashlib
from pathlib import Path
HERE=Path(__file__).resolve().parent
if str(HERE) not in sys.path: sys.path.insert(0,str(HERE))
import policy as PL, lineage as LN, run as RUN, gateset as GS, observer as OB
from manifest import Manifest

MAX_ATTEMPTS=3                    # tries for one order (engineering choice)
NO_PROGRESS=2                     # tries in a row that make nothing better before it is given up (engineering choice)
MAX_ORDERS=50                     # orders worked on in one call

def key(f): return '/'.join(str(f.get(k) or '-') for k in('artifact','rule','fault','entity','shot','rate'))
def failing(F): return [f for f in F if f['verdict']=='FAIL']
def bulk(F):
    """{key: how many frames fail}, a failure with no frames counting as one"""
    out={}
    for f in failing(F): r=f.get('frames'); out[key(f)]=out.get(key(f),0)+(r[1]-r[0]+1 if r else 1)
    return out
def rules_print(registry):
    """fingerprint of everything that decides a verdict: registered rules, policy, and the code of the gates and the studio"""
    h=hashlib.sha256(json.dumps([registry,PL.POLICY],sort_keys=True,default=str).encode())
    for d in ('gates','studio','grey3d','world','finish','character','qa'):
        for f in sorted((RUN.R/d).glob('*.py')): h.update(f.name.encode()); h.update(f.read_bytes())
    return h.hexdigest()

class Project:
    """what can be redone in a project, and what falls when it is"""
    def __init__(s,project,out=None):
        s.file=Path(project); s.project_bytes=s.file.read_bytes(); s.P,s.home,s.out,s.need,_=LN.required(project,out); s.stages={st['id']:st for st in s.P['stages']}
        if not s.graph_current():raise ValueError('project changed while reading repair graph')
        s.made={sid:[i for i,q in s.need.items() if q['stage']==sid] for sid in s.stages}
        # Guard-only code/source/approval evidence is still a dependency.
        # Build the reverse graph once from this exact loaded project.
        s.kids={}
        for i,q in s.need.items():
            for u in q['inputs']|q.get('guards',set()):s.kids.setdefault(u,set()).add(i)
    def graph_current(s):
        try:return s.file.read_bytes()==s.project_bytes
        except OSError:return False
    def above(s,i):
        out=set(); todo=[i]
        while todo:
            q=s.need.get(todo.pop(),{}); edges=set(q.get('inputs',()))|set(q.get('guards',()))
            for p in edges:
                if p not in out: out.add(p); todo.append(p)
        return out
    def below(s,ids):
        out=set(ids);todo=list(out)
        while todo:
            for i in s.kids.get(todo.pop(),set())-out:out.add(i);todo.append(i)
        return out-set(ids)
    def smallest(s,artifact,department):
        """the stage of this department, at or above the artifact, that throws away least. None if there is none."""
        near={artifact}|s.above(artifact); C=[(len(s.below(s.made[sid])),k,sid) for k,(sid,st) in enumerate(s.stages.items()) if st.get('department')==department and set(s.made[sid])&near]
        return min(C)[2] if C else None
    def record(s):
        f=s.out/'manifest.json'; return Manifest(f,project=s.P['name']) if f.is_file() else None

def make_order(f,G,registry,_batch=None):
    rule=next((r for r in registry if r['id']==f['rule']),{}); c=(rule.get('causes') or {}).get(f.get('fault')) or {}; dep=c.get('department') or rule.get('department')
    o=dict(id=hashlib.sha256(key(f).encode()).hexdigest()[:12],key=key(f),**{k:f.get(k) for k in('rule','fault','entity','shot','rate','frames','observed','artifact','version')},source=[],cause=c.get('cause','unknown'),department=dep,stage=None,invalidates=[],voids=[],gates=[],attempts=0,status='OPEN',why='',broke=[],units=sorted(units_of(f),key=str),unit=f.get('unit'),was={})
    m=_batch['manifest'] if _batch is not None else G.record(); a=m.d['artifacts'].get(f.get('artifact')) if m else None
    o['was']=dict(run=f.get('run'),**({k:a[k] for k in('version','fp','sha256')} if a else {}))
    if not G.graph_current(): o.update(status='ESCALATED',why='project changed since repair graph was loaded; rerun the current studio before repair'); return o
    if not rule: o.update(status='ESCALATED',why='the rule is not registered, so nothing says who repairs it'); return o
    if a and f.get('version') not in(None,a['version']): o.update(status='ESCALATED',why=f"the finding is about version {f['version']} and the file is now version {a['version']}: check it again first"); return o
    k=(f.get('artifact'),dep)
    if _batch is None:o['stage']=G.smallest(*k)
    else:
        if k not in _batch['stage']: _batch['stage'][k]=G.smallest(*k)
        o['stage']=_batch['stage'][k]
    if not o['stage']: o.update(status='ESCALATED',why=f"no stage that {f.get('artifact')} is made by or from belongs to the department {dep}"); return o
    o['source']=G.made[o['stage']]
    if _batch is None or o['stage'] not in _batch['falls']:
        invalidates=sorted(G.below(o['source'])|{i for i in o['source'] if G.need[i]['inputs'] or G.need[i].get('guards')})
        fall=set(invalidates)|set(o['source']);gates=sorted(f'{i}:{g}' for i in fall for g in (PL.POLICY['gates'].get(G.need[i]['kind']) or {}))
        if m and _batch is not None:
            if _batch['approvals'] is None:_batch['approvals']=LN.approvals(m)
            approvals=_batch['approvals']
        else:approvals=LN.approvals(m) if m else []
        voids=sorted({f'{i}:{g}' for i,g,_,_ in approvals if i in fall})
        if _batch is not None:_batch['falls'][o['stage']]=(invalidates,gates,voids)
    else:invalidates,gates,voids=_batch['falls'][o['stage']]
    o['invalidates']=list(invalidates);o['gates']=list(gates);o['voids']=list(voids)
    return o
def orders(F,G,registry):
    """one order for every kind of failure of one entity in one shot at one rate, over the whole range of frames it covers"""
    out={}; failures=failing(F)
    if not failures:return []
    # Each batch is read-only, never reused across repairs or approvals. A
    # concurrent manifest/project change invalidates the entire planning batch.
    project_bytes=G.file.read_bytes();m=G.record();batch=dict(manifest=m,stage={},falls={},approvals=None)
    for f in failures:
        if key(f) not in out: out[key(f)]=make_order(f,G,registry,_batch=batch); continue
        w=out[key(f)]; w['units']=sorted(set(w['units'])|units_of(f),key=str)
        if f.get('frames') and w['frames']: w['frames']=[min(w['frames'][0],f['frames'][0]),max(w['frames'][1],f['frames'][1])]
    current=G.record()
    if not G.graph_current() or G.file.read_bytes()!=project_bytes or (m is None)!=(current is None) or (m is not None and m.d!=current.d):
        for o in out.values():o.update(status='ESCALATED',why='project or manifest changed during repair planning; rerun the current studio before repair')
    return list(out.values())
def units_of(f): return OB.spread_out(f.get('units'))|OB.spread_out(f.get('missing_units') or f.get('missing'))
def waiting(F):
    """what is open for a person: NEEDS REVIEW that no signed decision has settled"""
    return [f for f in F if f['verdict']=='NEEDS REVIEW' and not f.get('settled')]
def stated(checker):
    """the version the file of a checker gives itself now, or None"""
    f=RUN.R/str(checker)
    if not f.is_file(): return None
    for x in ast.parse(f.read_text()).body:
        if isinstance(x,ast.Assign) and isinstance(x.value,ast.Constant) and any(getattr(t,'id','') in('VERSION','RULES') for t in x.targets): return x.value.value
def unproved(o,F,registry,G):
    """why the findings F do not show that the order is carried out, or ''. Only a thing that should not exist (the faults a rule lists under `vanish`: an extra
    part, a sound heard twice) is cured by being gone; then the rule must still pass, for anything, on every unit where it had failed."""
    same=[f for f in F if f['rule']==o['rule'] and f.get('artifact')==o['artifact'] and f.get('rate')==o['rate'] and (f.get('shot')==o.get('shot') or (f.get('shot')=='all' and f['rule'].startswith('RND-') and f.get('rate') not in (None,'plan')))]; its=[f for f in same if f.get('entity')==o['entity'] or o['entity'] in (f.get('units') or [])]
    if failing([f for f in same if f.get('entity')==o['entity']]): return 'it still fails'
    registered=next((r for r in registry if r['id']==o['rule']),{}); gone=o['fault'] in registered.get('vanish',[]); m=G.record(); a=m.d['artifacts'].get(o['artifact']) if m else None; was=o['was']
    if a is None: return f"{o['artifact']} is not on record"
    if (a['version'],a['fp'])==(was.get('version'),was.get('fp')): return f"{o['artifact']} is still the version that failed ({a['version']})"
    good=set(); no=[]
    for f in (same if gone else its):
        if f['verdict']!='PASS': continue
        e=f.get('evidence') if isinstance(f.get('evidence'),dict) else {}; c=str(e.get('checker')); known=(RUN.R/c).is_file() and bool(e.get('checker'))
        why='it is not measured or reviewed' if e.get('kind') not in('measured','reviewed') or f.get('missing_units') else \
            'it is about another version of the file' if (e.get('version'),e.get('fingerprint'),e.get('sha256'))!=(a['version'],a['fp'],a['sha256']) else \
            'it does not come from a run after the repair' if not f.get('run') or f['run']==was.get('run') else \
            'it is not the checker registered for this rule' if c!=registered.get('checker') else \
            'it does not say which code judged it' if not known or not e.get('checker_sha256') else \
            'the check has changed since' if e['checker_sha256']!=OB.code_digest(RUN.R/c) or e.get('checker_version')!=stated(c) else \
            'it is not a live routed finding from this run' if not hasattr(G,'_live_findings') or f['run']!=G._last_run or OB.digest(f) not in G._live_findings else ''
        if why: no.append(why)
        else: good|=units_of(f)
    left=set(o['units'])-good-({o['entity']} if gone else set())
    if not good: return no[0] if no else 'no check passes it'
    if left: return f"nothing passes for {len(left)} of the {len(o['units'])} {o['unit'] or 'unit'}(s) that failed: {', '.join(map(str,sorted(left,key=str)[:8]))}"+(f' ({no[0]})' if no else '')
    doubt=set().union(*(units_of(f) for f in waiting(its)))&set(o['units'])
    if doubt and not gone: return f"a person still has to look at {len(doubt)} of the units that failed"
    ran={f"{f.get('artifact')}:{f.get('gate')}" for f in F if f.get('run') and f['run']!=was.get('run')}
    undone=[g for g in o['gates'] if g.split(':')[-1] in GS.ROUTES.get(G.need[g.rsplit(':',1)[0]]['kind'],{}) and g not in ran]
    return f"not checked again after the repair: {', '.join(undone[:4])}" if undone else ''

class Book:
    """tries and outcomes, kept on disk so that starting again does not start the count again"""
    def __init__(s,path,write): s.path=Path(path); s.write=write; s.d=json.loads(s.path.read_text()) if s.path.is_file() else {}
    def keep(s,o):
        s.d[o['key']]=dict(attempts=o['attempts'],status=o['status'],why=o['why'])
        if s.write: s.path.parent.mkdir(parents=True,exist_ok=True); t=s.path.with_name(f'{s.path.name}.{os.getpid()}.tmp'); t.write_text(json.dumps(s.d,indent=1)); os.replace(t,s.path)

def work(o,F,judge,worker,registry,book,max_attempts,G):
    """try one order until it is repaired or given up. Returns the findings of the last check."""
    start=bulk(F); best=start.get(o['key'],0); stuck=0
    while o['status']=='OPEN':
        if not G.graph_current():o.update(status='ESCALATED',why='project changed before repair worker; rerun the studio');break
        if o['attempts']>=max_attempts: o.update(status='ESCALATED',why=f"{o['attempts']} tries did not repair it. "+o['why']); break
        mark=rules_print(registry); o['attempts']+=1; book.keep(o); stopped=''
        try: worker(copy.deepcopy(o))
        except Exception as x: stopped=f'the worker stopped: {type(x).__name__}: {x}'[:200]
        if not G.graph_current():o.update(status='ESCALATED',why='project graph changed during repair; result does not count');break
        if rules_print(registry)==mark: F=judge(o)
        if not G.graph_current():o.update(status='ESCALATED',why='project graph changed during recheck; result does not count');break
        if rules_print(registry)!=mark: o.update(status='ESCALATED',why='the rules, limits, policy or checkers were changed during the repair; its result does not count'); break
        now=bulk(F); left=now.get(o['key'],0); o['broke']=sorted(k for k,n in now.items() if k!=o['key'] and n>start.get(k,0))
        open_=unproved(o,F,registry,G)
        if not left and not o['broke'] and not open_: o.update(status='REPAIRED',why=''); break
        o['why']=stopped or ('the repair broke something else: '+'; '.join(o['broke'][:4]) if o['broke'] else f'still failing on {left} frame(s), {best} at best before' if left else 'the failure is gone, and that it is repaired is not shown: '+open_)
        if left<best and not o['broke']: best=left; stuck=0
        else: stuck+=1
        if stuck>=NO_PROGRESS: o.update(status='ESCALATED',why=f'no progress in {NO_PROGRESS} tries. '+o['why'])
        book.keep(o)
    return F
def repair(judge,workers,G,registry,max_attempts=MAX_ATTEMPTS,dry_run=False,ledger=None):
    """-> dict(status: READY | NOT READY | ESCALATED | PLANNED, ready, orders, findings, open, why). judge(order) runs the affected gates again and returns every finding of the project; judge(None) runs them all.
    dry_run: the orders that would be given, with what each would undo; no worker is called and nothing is written by this file."""
    book=Book(ledger or G.out/'logs'/'repair.json',not dry_run); F=judge(None); done=[]; seen=set()
    if not F: return dict(status='ESCALATED',ready=False,orders=[],findings=F,open=[],why='the check returned nothing; no evidence is not a pass')
    if dry_run:
        O=orders(F,G,registry)
        for o in O:
            if o['status']=='OPEN': o['status']='PLANNED'
        return dict(status='PLANNED',ready=False,orders=O,findings=F,open=waiting(F),why='')
    met={}                                                          # every failure met on the way, as it was then
    while len(done)<MAX_ORDERS:
        O=orders(F,G,registry); met={**{x['key']:x for x in O},**met}; o=next((x for x in O if x['key'] not in seen),None)
        if o is None: break
        seen.add(o['key']); done.append(o); was=book.d.get(o['key'],{})
        if was.get('status')!='REPAIRED': o['attempts']=was.get('attempts',0)
        if was.get('status')=='ESCALATED': o.update(status='ESCALATED',why='already with an independent reviewer. '+was.get('why','').replace('already with an independent reviewer. ',''))
        if o['status']=='OPEN' and o['department'] not in workers: o.update(status='ESCALATED',why=f"no worker for the department {o['department']}")
        if o['status']=='OPEN': F=work(o,F,judge,workers[o['department']],registry,book,max_attempts,G)
        book.keep(o)
    for o in met.values():                                          # a failure that went away while another was being repaired has to be shown to be repaired too
        if o['key'] in seen or len(done)>=MAX_ORDERS: continue
        why=unproved(o,F,registry,G); o.update(status='ESCALATED' if why else 'REPAIRED',why='it stopped being reported while something else was repaired: '+why if why else ''); done.append(o); book.keep(o)
    left=len(failing(F)); given=sum(o['status']=='ESCALATED' for o in done); wait=waiting(F); some=any(f['verdict']=='PASS' for f in F)
    if not getattr(G,'_run_clear',False) and not any(f.get('rule')=='RUN-STATUS' for f in wait):
        wait=wait+[dict(PL.rec('RUN-STATUS','NEEDS REVIEW','no clear current studio run was witnessed'),entity='project',artifact=None)]
    status='ESCALATED' if left or given or not some else 'NOT READY' if wait else 'READY'
    why={'ESCALATED':f'{left} failure(s) left; {given} order(s) for an independent reviewer','NOT READY':f"nothing fails; {len(wait)} line(s) wait for a person: "+', '.join(sorted({str(f['rule']) for f in wait})[:8]),'READY':''}[status]
    return dict(status=status,ready=status=='READY',orders=done,findings=F,open=wait,why=why)

def through_runner(G,also=()):
    """a judge that runs the project through studio/run.py, which makes again only the stages whose inputs changed and runs every gate. Every finding carries the
    artifact and version it is about. also: more checks, as functions of no arguments that return findings (lineage, for one)."""
    def judge(order):
        rep,code=RUN.run(str(G.file),str(G.out),quiet=True); F=[]; G._live_findings=set(); G._last_run=rep.get('runId'); G._run_clear=code==0 and (rep.get('release') or {}).get('blocked') is False and (rep.get('release') or {}).get('source_authorised') is True
        if code==2: return [dict(PL.rec('RUN','FAIL','the project file is not valid'),entity='project',artifact=None)]
        for st in rep['stages']:
            if st['state'] in('FAILED','BLOCKED'): F.append(dict(PL.rec('RUN','FAIL',f"stage {st['stage']} {st['state']}: "+'; '.join(st['why'])),entity=st['stage'],artifact=(G.made.get(st['stage']) or [None])[0],fault=st['state'].lower()))
        m=G.record()
        if m is None: return [dict(PL.rec('RUN','FAIL','the runner produced no manifest'),entity='project',artifact=None)]
        ran={(i,g) for st in rep['stages'] for i,D in st['gates'].items() for g,v in D.items() if not str(v).startswith('NOT RUN')}
        for i,a in m.d['artifacts'].items():
            for g,rv in (PL.POLICY['gates'].get(a['kind']) or {}).items():
                v=m.verdict(i,g,rv); at=dict(artifact=i,version=a['version'],gate=g,run=rep['runId'] if (i,g) in ran else None)
                if v is None: F.append(dict(PL.rec(g.upper(),'NEEDS REVIEW','nobody has answered this gate for this version'),entity=i,**at)); continue
                role=PL.POLICY.get('human',{}).get(g)
                evidence=v['evidence']
                if role:
                    why=m._signed(v,role,action='verdict',i=i,gate=g,rule_version=v['rule_version'],finding='',decision=v['verdict'],evidence=v['evidence'])
                    if why:
                        F.append(dict(PL.rec(g.upper(),'NEEDS REVIEW',f'approval is not valid: {why}'),entity=i,**at)); continue
                else:
                    # Actual fresh, canonical rows (not a matching aggregate
                    # verdict or a manifest assertion) are the repair proof.
                    evidence=GS.witness_rows(m,i,a['version'],a['fp'],g,rv) if (i,g) in ran else None
                    if evidence is None:
                        F.append(dict(PL.rec(g.upper(),'NEEDS REVIEW','the current runner has not witnessed these exact gate findings'),entity=i,**at)); continue
                rows=[dict(e,**at,settled=e['verdict']=='NEEDS REVIEW' and m._resolved(i,v,e)) for e in evidence]
                F+=rows
                if (i,g) in ran and role is None: G._live_findings.update(OB.digest(e) for e in rows)
        # Repair readiness is never a more permissive release decision.
        # The original failing findings remain repairable; release blockers
        # are separate non-waivable prerequisites, not synthetic repair jobs.
        rel=rep.get('release') or {}; probs=rel.get('problems') or []
        for q in probs:
            F.append(dict(PL.rec('RUN-RELEASE','NEEDS REVIEW',f"{q.get('code')} {q.get('artifact')}: {q.get('detail')}",shot='all'),entity=str(q.get('artifact') or 'project'),artifact=q.get('artifact'),gate=q.get('gate'),fault=q.get('code'),run=G._last_run))
        if rel.get('source_authorised') is not True:
            F.append(dict(PL.rec('RUN-SOURCE','NEEDS REVIEW','no signed source release permission'),entity='source',artifact=None,run=G._last_run))
        if code or rel.get('blocked') is not False:
            F.append(dict(PL.rec('RUN-STATUS','NEEDS REVIEW',f"current runner not clear (exit {code})"),entity='project',artifact=None,run=G._last_run))
        for x in also: F+=[dict(f,artifact=f.get('artifact') or f['evidence']['artifact'] or None,run=None,settled=False) for f in x()]
        return F
    return judge
