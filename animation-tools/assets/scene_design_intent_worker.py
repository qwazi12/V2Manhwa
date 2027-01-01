"""Source-first unsigned owner creative choices materializer. No source images,
provider, signature or fabricated metrics. The separate owner gate still owes
an exact approval of these already supplied choices and source scope.
"""
from pathlib import Path
from assets import original_authoring as OA,design_jobs as DJ
from finish import production_cels as PC,production_cel_worker as CW
from motion import worker as W
from studio import role_output as RO
from world import precipitation_coordinator as TREE
MODE='typed-scene-original-design-intent';WORKER='assets/scene_design_intent_worker.py';CHOICES='scene-design-authoring-choices-1'
need=PC.need

def declaration(i):
    need(PC.AD.ident(i),'invalid original design intent id');return dict(id=i,kind=OA.KIND,path=RO.scoped(i,'original-design-intent.json'))
def roles(kinds):
    from collections import Counter
    return Counter(kinds)==Counter({'data':2,OA.SCENE_SOURCE:1,OA.SCENE_WORK:1})
def compile_choices(work,authority,source,workpin,record,choicepin,choices):
    need(type(choices) is dict and set(choices)=={'format','source_sha256','subjects'} and choices['format']==CHOICES and choices['source_sha256']==source['sha256'],'explicit authored source-only design choices absent or foreign')
    need(authority['source_artwork'] is False and authority['metric_calibrated'] is False and authority['art_approved'] is False,'source authority cannot assert art or metric calibration')
    d=dict(format=OA.SCENE_FORMAT,source=source,source_record=record,work_order=workpin,choices=choicepin,subjects=choices['subjects']);OA.scene_validate(d,work,source,record,workpin);return d

def derive(m,c,rec,selected,guards):
    ids=[i for i in selected if rec[i][1]['kind']!='code'];need(roles(rec[i][1]['kind'] for i in ids) and not [i for i in guards if rec[i][1]['kind']!='code'],'exact current source-first design intent input roles required')
    def one(k):return next(i for i in ids if rec[i][1]['kind']==k)
    r,w=one(OA.SCENE_SOURCE),one(OA.SCENE_WORK);a=W.exact_json(rec[r][0].read_bytes(),'current approved source asset authority');work=W.exact_json(rec[w][0].read_bytes(),'current approved source design work')
    s=a['source']['id'];ch=next(i for i in ids if i not in (r,w,s));need(s in ids and rec[s][1]['kind']==rec[ch][1]['kind']=='data','foreign raw source or authored choices')
    need(m.source_ok() and a['source_event']==work['source_event']==m.d['source']['event'] and a['source']==PC.pin(rec[s][1]) and work['source_authority']==PC.pin(rec[r][1]) and work['source']==PC.pin(rec[s][1]) and r in PC.selected(rec[w][1]),'foreign or stale current source work authority')
    need({s,ch}<={x['id'] for x in m.source_scope()['inputs']} and all(not PC.selected(rec[i][1]) and not PC.guarded(rec[i][1]) for i in (s,ch)),'owner authored choices must already belong to current signed source root scope')
    need(all(not v['draft'] for _,v in rec.values()) and DJ.live(m,r,'source-context') and DJ.live(m,w,'source-design-work'),'current independently replayed source authority/work absent')
    PC.approved(c,m,ids)
    choices=W.exact_json(rec[ch][0].read_bytes(),'explicit authored original creative choices')
    return compile_choices(work,a,DJ.pin(m,s)[0],DJ.pin(m,w)[0],DJ.pin(m,r)[0],DJ.pin(m,ch)[0],choices)

def declared_scope(project,o,rec,selected,guards):
    hits=[st for st in project.get('stages',[]) if st.get('makes')==[o] and st.get('run')==['{py}',WORKER,MODE]]
    need(len(hits)==1 and not hits[0].get('diagnostic') and set(hits[0]['inputs'])=={i for i in selected if rec[i][1]['kind']!='code'} and not hits[0].get('guard_inputs') and not [i for i in guards if rec[i][1]['kind']!='code'],'exact ordinary source-first owner choices producer scope required')
    return hits[0]

def stage_metadata(m,root,project,selected,guards,output,declared,*,code_only=True):
    need(type(code_only) is bool,'explicit metadata-only execution flag');need(RO.matches(declared,declaration(declared['id'])),'foreign original source-first design intent declaration')
    if code_only:need(output is None,'code-only cannot stage');return dict(mode=MODE,authority='CODE_ONLY_NO_OWNER_AUTHORITY')
    p=CW.attempt_folder(m,output);live,c,rec=TREE.selected_tree(m,root,project,selected,guards);declared_scope(project,declared,rec,selected,guards);d=derive(live,c,rec,selected,guards);raw=W.canon(d)+b'\n';W.atomic_output(p,{declared['path']:raw});f=p/declared['path']
    try:CW.snapshot_same(live,c,rec,selected,guards);need(f.read_bytes()==raw,'owner choices metadata changed')
    except Exception:
        if f.is_file() and not f.is_symlink() and f.read_bytes()==raw:f.unlink()
        raise
    return dict(mode=MODE,output={**declared,'sha256':W.sha(raw)},owner_approved=False,production_release=False)
