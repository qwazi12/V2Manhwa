"""Trusted adoption of exact independently reviewed current native directives.

This is a byte-copy source department, never an author, physical measurement,
or renderer. Signed WSP must cover the raw bytes, and current numeric continuity
guard independently rederives those bytes. No new source approval/signing.
"""
from pathlib import Path
from studio import role_output as RO
from world import source_proof as SP,approved_continuity_compile as ACC,state_gate as WG,plan_world as PW
from finish import production_cels as PC,production_cel_worker as CW
from motion import worker as W
KIND='world-directives';MODE='approved-world-directives';WORKER='world/approved_world_directives.py';PATH=KIND+'.json';RULES='approved-world-directives-1'
ROLES={'plan':'plan-2','stage':'stage','motion':'motion','raw':'data','ledger':SP.KIND}
def need(ok,msg):
    if not ok:raise ValueError(msg)
def declaration(mode,i):
    need(mode==MODE and PC.AD.ident(i),'exact approved native world directives mode')
    return dict(id=i,kind=KIND,path=PATH)
def derive(m,root,project,selected,guards):
    from gateset import Ctx
    SP.require_local_scope(m,project,[*selected,*guards]);live,c,rec=CW.selected_tree(m,root,project,selected,guards)
    ids=[i for i in selected if rec[i][1]['kind']!='code'];gid=[i for i in guards if rec[i][1]['kind']!='code']
    r={k:next((i for i in ids if rec[i][1]['kind']==kind),None) for k,kind in ROLES.items()}
    need(None not in r.values() and len(ids)==len(set(ids))==len(r) and set(r.values())==set(ids),'exact current raw directive and signed WSP/plan/stage/motion selected only')
    need(len(gid)==1 and rec[gid[0]][1]['kind']==ACC.KIND,'exact approved source/native continuity guard required')
    need(all(a.get('draft') is False for _,a in rec.values()),'draft lineage cannot supply approved world directive')
    PC.wait(live.source_ok(),'current source authorization required');PC.approved(c,live,[*selected,*guards])
    q=r['ledger'];lp,la=rec[q];src=SP.ledger_inspect(Ctx(root,project,lp,m=live,id=q))
    PC.wait(not src['missing'],'independent world source ledger unresolved')
    need(src['ledger']['format']==SP.NATIVE_FORMAT,'legacy signed source cannot supply current native directives')
    raw=Path(rec[r['raw']][0]).read_bytes();need(W.sha(raw)==rec[r['raw']][1]['sha256'] and PC.pin(src['raw'])==PC.pin(rec[r['raw']][1]),'foreign raw directive on signed source proof')
    ctx=src['ledger']['context'];need(all(ctx[k]==PC.pin(rec[r[k]][1]) for k in ('plan','stage','motion')),'foreign reviewed source plan/stage/motion')
    gp,ga=rec[gid[0]];g=WG.read(gp);F=ACC.gate(Ctx(root,project,gp,m=live,id=gid[0]))
    PC.wait(F and all(x['verdict']=='PASS' for x in F),'current approved continuity numeric coverage missing')
    need(g['compiled']['directives_sha256']==W.sha(raw) and all(g['roles'][k]==PC.pin(rec[r[k]][1]) for k in ('plan','stage','motion')),'raw directive differs from actual current source-authorized compiled bytes')
    need(WG.read(rec[r['raw']][0]).get('format')==SP.TARGETS[KIND],'wrong exact native directive format')
    now=CW.snapshot_same(live,c,rec,selected,guards);need(now.d['source']==live.d['source'],'source grant changed during approved directives')
    return raw
def stage_metadata(m,root,project,selected,guards,output,declared,*,mode,code_only=True):
    need(mode==MODE and type(code_only) is bool,'exact approved directive mode required')
    if code_only:
        need(output is None,'code-only scope cannot write directives');return dict(format=RULES,production_release=False)
    need(RO.matches(declared,declaration(mode,declared['id'])),'wrong exact approved directive output')
    hits=[s for s in project.get('stages',[]) if declared['id'] in [o['id'] for o in s.get('makes',[])]]
    need(len(hits)==1 and hits[0].get('diagnostic',False) is False and hits[0].get('run')==['{py}',WORKER,MODE] and hits[0]['makes']==[declared],'fixed approved world directive coordinator required')
    p=CW.attempt_folder(m,output);raw=derive(m,root,project,selected,guards);W.atomic_output(p,{declared['path']:raw});f=p/declared['path']
    try:need(derive(m,root,project,selected,guards)==raw and W.sha(f.read_bytes())==W.sha(raw),'approved directive source changed during publication')
    except Exception:
        if f.is_file() and not f.is_symlink() and W.sha(f.read_bytes())==W.sha(raw):f.unlink()
        raise
    return dict(format=RULES,output={**declared,'sha256':W.sha(raw)},physical_verified=False,visual_verified=False,production_release=False)
