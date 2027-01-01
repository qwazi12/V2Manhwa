"""Trusted same-process design work-order metadata coordinator.

No provider calls, media, character approval, signing or alternate art
transport. A non-draft job set means the *inputs and work scope* were checked,
not that the listed future artwork has been approved.
"""
import sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(ROOT),str(ROOT/'studio')]
from finish import production_cels as PC,production_cel_worker as CW
from motion import worker as W
from assets import design_jobs as D

RULES='design-job-worker-1';FILE='design-jobs.json';MODE='design-jobs'
class Refused(ValueError):pass
def need(ok,msg):
    if not ok:raise Refused(msg)

def select(m,selected,guards,rec):
    """Resolve exact typed role descriptor; no hidden selected guard roles."""
    need(len([*selected,*guards])==len(set([*selected,*guards])),'duplicate selected/guard identity')
    found=[]
    for i in selected:
        p,a=rec[i]
        if a['kind']!='data':continue
        # Only JSON records, no source text/PNG read for discriminator.
        if p.suffix.lower()!='.json':continue
        try:d=W.exact_json(p.read_bytes(),'selected design metadata')
        except ValueError:continue
        if type(d) is dict and d.get('format')==D.SELECTION:found.append((i,d))
    need(len(found)==1,'exactly one selected design role descriptor required')
    i,d=found[0];need(set(d)=={'format','source_mode','roles'} and d['source_mode'] in ('chapter-package','typed-text'),'non-draft design work needs current chapter source authority')
    r=d['roles'];need(type(r) is dict and set(r) in ({'plan','source','source_record','readers','candidates','intent'},{'plan','source','source_record','readers','candidates','intent','original_intent'}),'exact source/design role set required')
    need(type(r['readers']) is list and len(r['readers']) in (3,4) and type(r['candidates']) is list,'two independent reader records and register required')
    need(all(type(r[k]) is str and r[k] for k in ('plan','source','source_record','intent')),'missing current source, plan or future tool/model intent')
    ids=[i,r['plan'],r['source'],r['source_record'],*r['readers'],*r['candidates'],r['intent']]
    if r.get('original_intent'):ids.append(r['original_intent'])
    need(len(ids)==len(set(ids)) and set(ids)=={j for j in selected if rec[j][1]['kind']!='code'},'selected design roles incomplete, duplicated or substituted')
    need(not (set(ids)&set(guards)),'guard-only input cannot act as selected design role')
    need(rec[r['plan']][1]['kind']=='plan-2' and rec[r['source_record']][1]['kind']==('chapter-source-record' if d['source_mode']=='chapter-package' else 'original-story-source-record') and all(rec[j][1]['kind']=='asset-pack' for j in r['candidates']),'wrong typed role kind')
    # Position of the standard register is part of the descriptor. A typed
    # register must descend directly from exactly one current revealed pair,
    # not a similarly named supplied JSON or a guard-only receipt.
    from studio import reader_commit_reveal as CR
    rr=r['readers'];need(all(rec[j][1]['kind']=='data' for j in [*rr[:2],*rr[3:]]) and rec[rr[2]][1]['kind'] in ('data',CR.REGISTER_KIND),'wrong exact design reader/register/review kinds')
    if rec[rr[2]][1]['kind']==CR.REGISTER_KIND:
        a=rec[rr[2]][1];need(all(x['id'] in rec for x in a['parents']),'typed register ancestry missing from selected tree');direct=[x['id'] for x in a['parents'] if rec[x['id']][1]['kind']!='code'];need(len(direct)==1 and rec[direct[0]][1]['kind']==CR.REVEAL_SET and not a['draft'],'typed design register needs exact direct current revealed pair parent')
    return i,d

def prepare(m,root,project,selected,guards):
    live,c,rec=CW.selected_tree(m,root,project,selected,guards)
    need(all(not a.get('draft') for _,a in rec.values()),'draft ancestor cannot become approved work-order metadata')
    i,s=select(live,selected,guards,rec);r=s['roles']
    PC.approved(c,live,[*selected,*guards])
    doc=D.build(live,r['plan'],r['source'],source_mode=s['source_mode'],source_record_id=r['source_record'],reader_ids=r['readers'],candidate_ids=r['candidates'],intent_id=r['intent'],selection_id=i,guard_ids=guards,original_intent_id=r.get('original_intent'),context=c)
    from studio import design_work_inputs as DWI
    DWI.verify_live(live,project,rec,doc)
    need(doc['source_authorized'] and doc['plan_reviewed'] and doc['jobs'],'current independent source and reading approval absent')
    need({x['id'] for x in doc['inputs']}=={j for j in selected if rec[j][1]['kind']!='code'} and {x['id'] for x in doc['guard_inputs']}==set(guards),'work order selected/guard source roster differs')
    CW.snapshot_same(live,c,rec,selected,guards)
    return live,c,rec,doc

def run_jobs(m,root,project,selected,guards=(),output=None,*,declared=None,code_only=True):
    need(type(code_only) is bool,'explicit code-only flag required')
    if code_only:
        need(output is None,'code-only preview must not stage files')
        return dict(format=RULES,mode=MODE,authority='CODE_ONLY_NO_WORK_ORDER_ARTIFACT',provider_authorized=False,production_eligible=False)
    from studio import role_output as RO
    need(type(declared) is dict and type(declared.get('id')) is str and declared['id'] and RO.matches(declared,dict(id=declared['id'],kind=D.KIND,path=FILE)),'exact design job output declaration required')
    p=CW.attempt_folder(m,output);live,c,rec,doc=prepare(m,root,project,selected,guards)
    CW.attempt_folder(live,p);raw=W.canon(doc)+b'\n';W.atomic_output(p,{declared['path']:raw})
    f=p/declared['path']
    try:
        CW.snapshot_same(live,c,rec,selected,guards)
        need(p.is_dir() and not p.is_symlink() and [x.relative_to(p).as_posix() for x in p.rglob('*') if x.is_file()]==[declared['path']] and f.is_file() and not f.is_symlink() and W.sha(f.read_bytes())==W.sha(raw),'staged job metadata changed')
    except Exception:
        if p.resolve()==p and f.is_file() and not f.is_symlink() and W.sha(f.read_bytes())==W.sha(raw):f.unlink()
        raise
    return dict(format=RULES,mode=MODE,output=dict(id=declared['id'],kind=D.KIND,path=declared['path'],sha256=W.sha(raw),items=len(doc['jobs'])),
                selected=[PC.pin(rec[i][1]) for i in selected],guards=[PC.pin(rec[i][1]) for i in guards],
                provider_authorized=False,production_release=False,authority='NEW_PREPRODUCTION_METADATA_ONLY_NO_ART_APPROVAL')
