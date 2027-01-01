"""Actual in-process metadata workers for production cel jobs and returns.

A runner snapshot or detached command cannot recreate machine gate witnesses
(they are in process). These entry points are therefore intended for the
trusted ordinary coordinator, not arbitrary subprocess/manifest mutation.
No art/provider/render/copy/PNG writer, no signoff; the ordinary runner must
publish as a new version, register exactly the selected/guard roles, and run
PC3 gates including all independent return joins. Code-only mode writes no
artifact and cannot return a production-format document for promotion.
"""
import os,re,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(ROOT),str(ROOT/'studio')]
from finish import production_cels as PC,cel_on_record as CEL
from motion import worker as MW
from manifest import Manifest
RULES='production-cel-worker-1'
JOBS_FILE='production-cel-jobs.json'
RETURNS_FILE='production-cel-returns.json'
class Invalid(ValueError):pass
def need(ok,msg):
    if not ok:raise Invalid(msg)
def exact(a,b):return PC.same(a,b)

def selected_tree(m,root,project,selected,guards):
    """Exact live selected and guard ancestry; never a caller file map."""
    from gateset import Ctx
    need(isinstance(m,Manifest) and isinstance(project,dict) and project.get('name')==m.project,'ordinary live manifest/project required')
    need(isinstance(selected,(list,tuple)) and isinstance(guards,(list,tuple)) and selected and all(isinstance(x,str) and x for x in [*selected,*guards]),'invalid selected/guard IDs')
    ids=[*selected,*guards];need(len(ids)==len(set(ids)),'duplicate selected/guard IDs')
    live=Manifest(m.path,project=m.project,trust=m.trust)
    ctx=Ctx(root,project,live.path,m=live,id=None);rec={}
    for i in ids:rec.update(PC.exact(live,ctx,i))
    need(all(m.d['artifacts'].get(i)==a for i,(_,a) in rec.items()),'stale caller manifest snapshot')
    return live,ctx,rec

def snapshot_same(live,ctx,rec,selected,guards):
    again=Manifest(live.path,project=live.project,trust=live.trust)
    now={}
    for i in [*selected,*guards]:now.update(PC.exact(again,ctx,i))
    need(now==rec and again.source_ok(),'source or selected/guard ancestry changed')
    # Do not accept a stale file-only snapshot after approval revoked.
    PC.approved(ctx,again,[*selected,*guards])
    return again

def return_document(jobset,jobpin,rows):
    """Pure canonical complete metadata recipe, NOT acceptance of supplied
    dictionaries. Actual worker never takes fictitious measurements from a
    caller; all rows below must come from PC.inspect_cel."""
    need(jobset['format']==PC.JOB_FORMAT and jobset['version']==PC.RULES and jobpin['kind']==PC.JOB_KIND,'wrong production job-set')
    PC.numeric_view(jobset)
    js={j['id']:j for j in jobset['jobs']};need(js and len(js)==len(jobset['jobs']),'invalid planned job roster')
    result={};ids=set();pix={}
    for jid,(j,a,measure,p) in rows.items():
        need(jid in js and exact(j,js[jid]) and j['id']==jid,'foreign returned job')
        need(a['kind']==PC.CEL_KIND and a.get('draft') is False and a['id'] not in ids,'draft/duplicate/foreign returned cel')
        need(a.get('draws')==dict(actor=j['actor'],side=j['side'],part=j['part'],item=jid) and a.get('shot')==j['shot'] and a.get('frames')==[j['i'],j['i']+1],'wrong actor/part/native tick return')
        need(PC.hx(measure.get('decoded_bgra_sha256')) and type(measure.get('visible_pixels')) is int and measure['visible_pixels']>=0,'actual measured cel identity missing')
        if j['disposition']=='TRANSPARENT_ONLY':need(measure['visible_pixels']==0,'paint in transparent native sentinel')
        if j['state'] in ('visible','partial'):need(measure['visible_pixels']>0,'missing visible art')
        if measure['visible_pixels']:
            h=measure['decoded_bgra_sha256'];scope={k:j[k] for k in ('actor','side','part','shot','drawn_i','drawing','state','geometry','camera','expected','design')}
            need(h not in pix or exact(pix[h],scope),'nonempty cel reused across native source scope')
            pix[h]=scope
        ids.add(a['id']);result[jid]=dict(job=jid,cel=PC.pin(a))
    need(set(result)==set(js),'complete return set required, including exact transparent sentinels')
    return dict(format=PC.RETURN_FORMAT,version=PC.RULES,job_set=jobpin,returns=[result[k] for k in sorted(result)],
                art_approved=False,production_release=False)

def prepare_return_metadata(m,root,project,selected,guards=()):
    """Independent exact current input replay prior to return-set publication.
    Full joins are checked on the resulting registered artifact by PC3's
    unchanged inspect_returns; this worker does not sign/waive them."""
    from gateset import Ctx,witness_rows
    from policy import POLICY
    live,c,rec=selected_tree(m,root,project,selected,guards)
    need(all(not b.get('draft') and b['kind'] not in ('cel-job-set','cel-candidate','cel-return-set') for _,b in rec.values()),'draft/diagnostic return ancestry')
    roles=[i for i in selected if rec[i][1]['kind']!='code']
    jobs=[i for i in roles if rec[i][1]['kind']==PC.JOB_KIND]
    cels=[i for i in roles if rec[i][1]['kind']==PC.CEL_KIND]
    from finish import cel_independent_observer as IO
    seq=[i for i in roles if rec[i][1]['kind']==IO.SEQ]
    need(len(jobs)==len(seq)==1 and cels and len(roles)==len(cels)+2,'exact job set, independent sequence and selected production cels required')
    jid=jobs[0];jobset=CEL.read(rec[jid][0]);need(exact(jobset,PC.make_jobs(Ctx(root,project,rec[jid][0],m=live,id=jid))),'edited/stale job set')
    PC.approved(c,live,[*selected,*guards])
    q=CEL.read(rec[seq[0]][0]);IO.sequence_review(live,rec[seq[0]][1],q);need(q['job_set']==PC.pin(rec[jid][1]) and {p['id'] for p in q['cels']}==set(cels) and q['comparison']['complete'] and not q['comparison']['faults'],'wrong current independent sequence scope')
    rv=POLICY['gates'].get(PC.CEL_KIND,{}).get('visual-art');PC.wait(rv==PC.RULES,'production CELV gate not connected')
    rows={}
    for i in cels:
        need(jid in PC.selected(rec[i][1]),'returned cel from other job-set')
        j,b,measure,p=PC.inspect_cel(Ctx(root,project,rec[i][0],m=live,id=i))
        need(b==rec[i][1] and j['id'] not in rows,'duplicate or stale returned cel')
        evidence=witness_rows(live,i,b['version'],b['fp'],'visual-art',rv)
        PC.wait(evidence and not any(x['verdict']=='FAIL' for x in evidence) and not live.findings(i,'visual-art',rule_version=rv) and any(x['rule']=='CELV-01' and x['verdict']=='PASS' for x in evidence),'individual current independent visual cel evidence unresolved')
        rows[j['id']]=(j,b,measure,p)
    doc=return_document(jobset,PC.pin(rec[jid][1]),rows)
    snapshot_same(live,c,rec,selected,guards)
    return doc

def attempt_folder(m,output):
    """Only the current coordinator's actual empty staging child. No arbitrary
    filesystem path, symlink, stale attempt or existing destination overwrite."""
    p=Path(output);root=Path(m.root).resolve()/'.staging'
    need(p.is_absolute() and p.resolve()==p and p.parent.parent==root and root.resolve()==root,'target must be exact ordinary staging attempt')
    need(p.parent.name.endswith('-'+str(os.getpid())) and re.fullmatch(r'[A-Za-z0-9_.-]+-[1-9][0-9]*',p.name) is not None,'attempt belongs to another coordinator or invalid stage')
    need(p.is_dir() and not p.is_symlink() and not any(p.iterdir()),'staging attempt must be new and empty')
    return p

def declaration(mode,o):
    from studio import role_output as RO
    need(mode in ('jobs','returns') and isinstance(o,dict) and PC.AD.ident(o.get('id')),'invalid production cel metadata identity')
    kind,name=(PC.JOB_KIND,JOBS_FILE) if mode=='jobs' else (PC.RETURN_KIND,RETURNS_FILE)
    need(RO.matches(o,dict(id=o['id'],kind=kind,path=name)),'wrong exact scoped production cel metadata declaration')
    return o

def receipt_output(mode,declared,kind,name,digest,count):
    row=dict(kind=kind,path=name,sha256=digest,items=count)
    # The metadata floor binds jobs by ID. Private returns use the
    # strict return receipt contract, which binds by path and hash.
    if mode=='jobs' and declared is not None:
        row['id']=declaration(mode,declared)['id']
    return row

def worker(m,root,project,selected,guards,output,*,mode,code_only=True,declared=None):
    """Production metadata stage callback. code_only=True returns a *summary*
    only, never production document or new file. False is explicit generation
    of metadata but NOT provider authorization, image production or approval."""
    need(type(code_only) is bool and mode in ('jobs','returns'),'explicit mode/code_only flag required')
    if declared is not None:declaration(mode,declared)
    if code_only:
        need(output is None,'code-only preview cannot target staging')
        # No source access, no fake computed job count or approval.
        return dict(format='production-cel-worker-preview-1',mode=mode,authority='CODE_ONLY_NO_PRODUCTION_ARTIFACT',production_eligible=False,provider_authorized=False)
    if mode=='returns':
        from studio import media_authority as MA
        MA.active('returns')
    p=attempt_folder(m,output)
    live,c,rec=selected_tree(m,root,project,selected,guards)
    if mode=='jobs':
        doc=PC.prepare(live,selected,root,project,guards);name=JOBS_FILE
        # Exact existing builder selected/guard pins (including repository
        # registered code) are the direct parents the runner must publish.
        need(doc['selected_inputs']==sorted((PC.pin(rec[i][1]) for i in selected),key=lambda x:x['id']) and doc['guard_inputs']==sorted((PC.pin(rec[i][1]) for i in guards),key=lambda x:x['id']),'computed job input roster differs')
        kind=PC.JOB_KIND;count=len(doc['jobs'])
    else:
        doc=prepare_return_metadata(live,root,project,selected,guards);name=RETURNS_FILE;kind=PC.RETURN_KIND;count=len(doc['returns'])
    if declared is not None:name=declared['path']
    need(count>0,'empty output')
    snapshot_same(live,c,rec,selected,guards)
    attempt_folder(live,p);raw=MW.canon(doc)+b'\n'
    MW.atomic_output(p,{name:raw})
    # Runner rechecks input versions under lock at publication. This explicit
    # re-read additionally refuses stale/changed approval before returning.
    try:
        snapshot_same(live,c,rec,selected,guards)
        f=p/name
        expected={f,*f.parents}-set(p.parents)-{p}
        need(p.is_dir() and p.resolve()==p and f.resolve()==f and f.is_file() and
             set(p.rglob('*'))==expected and MW.sha(f.read_bytes())==MW.sha(raw),'staged metadata changed')
    except Exception:
        # Remove only this exact staged file, never a changed/foreign path.
        f=p/name
        if f.resolve()==f and f.is_file() and MW.sha(f.read_bytes())==MW.sha(raw):
            f.unlink()
        raise
    return dict(format=RULES,mode=mode,output=receipt_output(mode,declared,kind,name,MW.sha(raw),count),
        selected=[PC.pin(rec[i][1]) for i in selected],guards=[PC.pin(rec[i][1]) for i in guards],
        provider_authorized=False,production_release=False,requires_existing_pc_gate=True,
        authority='NEW_METADATA_ONLY_UNAPPROVED')

def run_jobs(m,root,project,selected,guards=(),output=None,*,code_only=True,declared=None):
    return worker(m,root,project,selected,guards,output,mode='jobs',code_only=code_only,declared=declared)
def run_returns(m,root,project,selected,guards=(),output=None,*,code_only=True,declared=None):
    return worker(m,root,project,selected,guards,output,mode='returns',code_only=code_only,declared=declared)
