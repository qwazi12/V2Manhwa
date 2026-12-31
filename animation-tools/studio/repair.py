"""REPAIR LOOP. Turns failures into repair orders, has the right department redo the smallest thing that can cure each one, and checks again.

  order = dict(id, key, rule, fault, entity, shot, rate, frames, observed, artifact, version, source, cause, department, stage, invalidates, voids, gates, attempts, status, why, broke)
  cause       from the rule's registered data for this kind of fault; 'unknown' when none is registered. Never guessed.
  department  from the same place, or the rule's own department.
  stage       of the stages the failed file was made by or from, the one of that department that throws away the least when redone. A stage says its department in the
              project file ("department": "drawing"). When no stage belongs to it the order goes to a person; it is not sent to somebody else.
  status      OPEN, REPAIRED, ESCALATED (an independent reviewer takes it), PLANNED (dry run)

This file never edits a tolerance or a verdict. The registered rules, the policy and the code of the checkers are fingerprinted before a worker is called and again
after: if they moved, the order is ESCALATED and the result does not count. A repair counts only when the check, run again, gives a PASS for the rule on that entity
and no other failure is new. The number of tries is limited, two tries in a row that make nothing better end it, and tries are kept in OUT/logs/repair.json, so
starting the loop again does not start the count again. Workers and the judge are functions passed in: worker(order) changes the work; judge(order or None) -> findings.
NEEDS REVIEW findings are not repaired: a person settles them. A finding about an older version of a file never starts a repair (an idea from
dot/takeover-local-20261227 f6b214e, studio/repair_tasks.py)."""
import sys,os,copy,json,hashlib
from pathlib import Path
HERE=Path(__file__).resolve().parent
if str(HERE) not in sys.path: sys.path.insert(0,str(HERE))
import policy as PL, lineage as LN, run as RUN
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
        s.file=Path(project); s.P,s.home,s.out,s.need,_=LN.required(project,out); s.stages={st['id']:st for st in s.P['stages']}
        s.made={sid:[i for i,q in s.need.items() if q['stage']==sid] for sid in s.stages}
    def above(s,i):
        out=set(); todo=[i]
        while todo:
            for p in s.need.get(todo.pop(),{}).get('inputs',()):
                if p not in out: out.add(p); todo.append(p)
        return out
    def below(s,ids):
        out=set(ids)
        while True:
            more={i for i,q in s.need.items() if q['inputs']&out}-out
            if not more: return out-set(ids)
            out|=more
    def smallest(s,artifact,department):
        """the stage of this department, at or above the artifact, that throws away least. None if there is none."""
        near={artifact}|s.above(artifact); C=[(len(s.below(s.made[sid])),k,sid) for k,(sid,st) in enumerate(s.stages.items()) if st.get('department')==department and set(s.made[sid])&near]
        return min(C)[2] if C else None
    def record(s):
        f=s.out/'manifest.json'; return Manifest(f,project=s.P['name']) if f.is_file() else None

def make_order(f,G,registry):
    rule=next((r for r in registry if r['id']==f['rule']),{}); c=(rule.get('causes') or {}).get(f.get('fault')) or {}; dep=c.get('department') or rule.get('department')
    o=dict(id=hashlib.sha256(key(f).encode()).hexdigest()[:12],key=key(f),**{k:f.get(k) for k in('rule','fault','entity','shot','rate','frames','observed','artifact','version')},source=[],cause=c.get('cause','unknown'),department=dep,stage=None,invalidates=[],voids=[],gates=[],attempts=0,status='OPEN',why='',broke=[])
    m=G.record(); a=m.d['artifacts'].get(f.get('artifact')) if m else None
    if not rule: o.update(status='ESCALATED',why='the rule is not registered, so nothing says who repairs it'); return o
    if a and f.get('version') not in(None,a['version']): o.update(status='ESCALATED',why=f"the finding is about version {f['version']} and the file is now version {a['version']}: check it again first"); return o
    o['stage']=G.smallest(f.get('artifact'),dep)
    if not o['stage']: o.update(status='ESCALATED',why=f"no stage that {f.get('artifact')} is made by or from belongs to the department {dep}"); return o
    o['source']=G.made[o['stage']]; o['invalidates']=sorted(G.below(o['source'])|{i for i in o['source'] if G.need[i]['inputs']})
    fall=set(o['invalidates'])|set(o['source']); o['gates']=sorted(f'{i}:{g}' for i in fall for g in (PL.POLICY['gates'].get(G.need[i]['kind']) or {}))
    if m: o['voids']=sorted({f'{i}:{g}' for i,g,_,_ in LN.approvals(m) if i in fall})      # approvals that fall with this repair
    return o
def orders(F,G,registry):
    """one order for every kind of failure of one entity in one shot at one rate, over the whole range of frames it covers"""
    out={}
    for f in failing(F):
        if key(f) not in out: out[key(f)]=make_order(f,G,registry)
        elif f.get('frames') and out[key(f)]['frames']: w=out[key(f)]; w['frames']=[min(w['frames'][0],f['frames'][0]),max(w['frames'][1],f['frames'][1])]
    return list(out.values())
def proved(o,F,registry):
    """No failure of it is left, and a PASS names it: as the entity, or among the units judged. Only a thing that should not exist (the faults a rule lists under
    `vanish`: an extra part, a sound heard twice) is cured by being gone; then the rule must still pass on something."""
    same=[f for f in F if f['rule']==o['rule'] and f.get('artifact')==o['artifact'] and f.get('rate')==o['rate']]; mine=[f for f in same if f.get('entity')==o['entity']]
    if failing(mine): return False
    gone=o['fault'] in next((r.get('vanish',[]) for r in registry if r['id']==o['rule']),[])
    return any(f['verdict']=='PASS' and (gone or f.get('entity')==o['entity'] or o['entity'] in (f.get('units') or [])) for f in same)

class Book:
    """tries and outcomes, kept on disk so that starting again does not start the count again"""
    def __init__(s,path,write): s.path=Path(path); s.write=write; s.d=json.loads(s.path.read_text()) if s.path.is_file() else {}
    def keep(s,o):
        s.d[o['key']]=dict(attempts=o['attempts'],status=o['status'],why=o['why'])
        if s.write: s.path.parent.mkdir(parents=True,exist_ok=True); t=s.path.with_name(f'{s.path.name}.{os.getpid()}.tmp'); t.write_text(json.dumps(s.d,indent=1)); os.replace(t,s.path)

def work(o,F,judge,worker,registry,book,max_attempts):
    """try one order until it is repaired or given up. Returns the findings of the last check."""
    start=bulk(F); best=start.get(o['key'],0); stuck=0
    while o['status']=='OPEN':
        if o['attempts']>=max_attempts: o.update(status='ESCALATED',why=f"{o['attempts']} tries did not repair it. "+o['why']); break
        mark=rules_print(registry); o['attempts']+=1; book.keep(o); stopped=''
        try: worker(copy.deepcopy(o))
        except Exception as x: stopped=f'the worker stopped: {type(x).__name__}: {x}'[:200]
        if rules_print(registry)==mark: F=judge(o)
        if rules_print(registry)!=mark: o.update(status='ESCALATED',why='the rules, limits, policy or checkers were changed during the repair; its result does not count'); break
        now=bulk(F); left=now.get(o['key'],0); o['broke']=sorted(k for k,n in now.items() if k!=o['key'] and n>start.get(k,0))
        if not left and not o['broke'] and proved(o,F,registry): o.update(status='REPAIRED',why=''); break
        o['why']=stopped or ('the repair broke something else: '+'; '.join(o['broke'][:4]) if o['broke'] else f'still failing on {left} frame(s), {best} at best before' if left else 'the failure is gone, but no check says that the rule now passes there')
        if left<best and not o['broke']: best=left; stuck=0
        else: stuck+=1
        if stuck>=NO_PROGRESS: o.update(status='ESCALATED',why=f'no progress in {NO_PROGRESS} tries. '+o['why'])
        book.keep(o)
    return F
def repair(judge,workers,G,registry,max_attempts=MAX_ATTEMPTS,dry_run=False,ledger=None):
    """-> dict(status, orders, findings, why). judge(order) runs the affected gates again and returns every finding of the project; judge(None) runs them all.
    dry_run: the orders that would be given, with what each would undo; no worker is called and nothing is written by this file."""
    book=Book(ledger or G.out/'logs'/'repair.json',not dry_run); F=judge(None); done=[]; seen=set()
    if not F: return dict(status='ESCALATED',orders=[],findings=F,why='the check returned nothing; no evidence is not a pass')
    if dry_run:
        O=orders(F,G,registry)
        for o in O:
            if o['status']=='OPEN': o['status']='PLANNED'
        return dict(status='PLANNED',orders=O,findings=F,why='')
    while len(done)<MAX_ORDERS:
        o=next((x for x in orders(F,G,registry) if x['key'] not in seen),None)
        if o is None: break
        seen.add(o['key']); done.append(o); was=book.d.get(o['key'],{})
        if was.get('status')!='REPAIRED': o['attempts']=was.get('attempts',0)
        if was.get('status')=='ESCALATED': o.update(status='ESCALATED',why='already with an independent reviewer. '+was.get('why','').replace('already with an independent reviewer. ',''))
        if o['status']=='OPEN' and o['department'] not in workers: o.update(status='ESCALATED',why=f"no worker for the department {o['department']}")
        if o['status']=='OPEN': F=work(o,F,judge,workers[o['department']],registry,book,max_attempts)
        book.keep(o)
    left=len(failing(F)); given=sum(o['status']=='ESCALATED' for o in done); good=not left and not given and any(f['verdict']=='PASS' for f in F)
    return dict(status='REPAIRED' if good else 'ESCALATED',orders=done,findings=F,why='' if good else f'{left} failure(s) left; {given} order(s) for an independent reviewer')

def through_runner(G,also=()):
    """a judge that runs the project through studio/run.py, which makes again only the stages whose inputs changed and runs every gate. Every finding carries the
    artifact and version it is about. also: more checks, as functions of no arguments that return findings (lineage, for one)."""
    def judge(order):
        rep,code=RUN.run(str(G.file),str(G.out),quiet=True); F=[]
        if code==2: return [dict(PL.rec('RUN','FAIL','the project file is not valid'),entity='project',artifact=None)]
        for st in rep['stages']:
            if st['state'] in('FAILED','BLOCKED'): F.append(dict(PL.rec('RUN','FAIL',f"stage {st['stage']} {st['state']}: "+'; '.join(st['why'])),entity=st['stage'],artifact=(G.made.get(st['stage']) or [None])[0],fault=st['state'].lower()))
        m=G.record()
        for i,a in m.d['artifacts'].items():
            for g,rv in (PL.POLICY['gates'].get(a['kind']) or {}).items():
                v=m.verdict(i,g,rv); F+=[dict(e,artifact=i,version=a['version'],gate=g) for e in (v['evidence'] if v else [])]
        for x in also: F+=x()
        return F
    return judge
