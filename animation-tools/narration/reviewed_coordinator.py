"""Trusted runner metadata stages; no ASR, codec, media or reviewer signing."""
from pathlib import Path
from narration import source_review as SR,timing_record as T
from motion import worker as W
from finish import sound_master as SM,production_cel_worker as CW,production_cels as PC
from plan import schema as X

COMMAND='narration/reviewed_coordinator.py'
MODES={'narration-set':('narration','narration-set.json'),'reviewed-narration-timing':(SR.KIND,'reviewed-narration-timing.json'),'reviewed-narration-plan':('plan-2','reviewed-narration-plan.json')}
# Source-narration formation has no semantic guard. The five immutable
# tool tables are literal reads in its import closure and may be explicit
# source-only dependencies, never substitute for narrative or chapter proof.
STATIC_TOOL_GUARDS=frozenset('src:'+x for x in ('grey3d/run_table.json','plan/actions.json','plan/camera.json','plan/lexicon.json','world/anatomical_segment_model_v1.json'))

need=SR.need
def declaration(mode,o):
    need(mode in MODES and type(o) is dict and set(o)=={'id','kind','path'} and (o['kind'],o['path'])==MODES[mode],'wrong exact narration metadata output')
def document(m,mode,ids):
    A=m.d['artifacts'];need(len(set(ids))==len(ids) and all(i in A for i in ids),'missing/duplicate roles')
    def kind(k):
        hits=[i for i in ids if A[i]['kind']==k];need(len(hits)==1,'missing/ambiguous selected '+k);return hits[0]
    if mode=='narration-set':
        need(len(ids)==5 and sum(A[i]['kind']=='data' for i in ids)==4,'five exact original roles required')
        a=kind(T.AUDIO);roles={'audio':a}
        # Inspect typed small metadata, not speech. Text is the one remaining
        # original role, never guessed from filenames or a second raw set.
        remaining=[]
        for i in ids:
            if i==a:continue
            try:d=W.exact_json(SM.read(m.file(i),A[i]['sha256']),'supplied narration metadata')
            except (ValueError,UnicodeError):remaining.append(i);continue
            k={'narration-words-1':'words','narration-semantic-plan-1':'plan','narration-source-scope-1':'scope'}.get(d.get('format') if isinstance(d,dict) else None)
            if k:need(k not in roles,'ambiguous narration metadata role');roles[k]=i
            else:remaining.append(i)
        need(len(remaining)==1 and set(roles)=={'audio','words','scope','plan'},'missing/ambiguous exact transcript role')
        roles['text']=remaining[0];return dict(format='narration-set-1',**{k:A[i]['sha256'] for k,i in roles.items()})
    if mode=='reviewed-narration-timing':
        out=SR.derive(m,kind('narration'),kind('plan-2'),kind('story-source'),kind('story-reading'))
        need(set(ids)=={x['id'] for x in out['inputs'].values()},'exact nine directly selected roles required')
        return out
    need(mode=='reviewed-narration-plan','unknown trusted mode')
    tid=kind(SR.KIND);d=W.exact_json(SM.read(m.file(tid),A[tid]['sha256']),'reviewed timing')
    refs=d['inputs'];want=SR.derive(m,*(refs[k]['id'] for k in ('nset','original_plan','source','reader')))
    need(W.canon(want)==W.canon(d),'exact reviewed successor replay failed')
    original=refs['original_plan']['id'];prior={r['id'] for r in A[original]['parents'] if A[r['id']]['kind']!='code'}
    need(set(ids)==prior|{tid},'canonical reviewed plan must retain exact original selected source/reader roles')
    return d['plan']
def stage(m,root,project,selected,guards,output,declared,*,mode,code_only=True):
    declaration(mode,declared)
    if code_only:
        need(output is None,'preview cannot target output');return dict(format='narration-coordinator-preview-1',mode=mode,release=False)
    import mux_coordinator as MC
    hit=[s for s in project['stages'] if declared['id'] in [o['id'] for o in s.get('makes',[])]]
    need(len(hit)==1,'exact stage declaration absent');s=hit[0]
    need(s.get('run')==['{py}',COMMAND,mode] and s.get('cwd','.')=='.' and s.get('makes')==[declared] and not s.get('diagnostic'),'wrong exact trusted metadata stage')
    p=CW.attempt_folder(m,output);live,c,rec=CW.selected_tree(m,root,project,selected,guards)
    direct=[i for i in selected if rec[i][1]['kind']!='code'];need(set(direct)==set(s['inputs']),'selected source roles differ')
    paths={Path(rec[i][0]).resolve() for i in [*selected,*guards] if rec[i][1]['kind']=='code'}
    need({Path(root).resolve()/z for z in (COMMAND,'narration/source_review.py','narration/timing_record.py','narration/plan_timing.py','narration/align.py')}<=paths,'missing exact narration coordinator/checker code')
    if mode=='narration-set':
        for i in guards:
            path,a=rec[i]
            if a['kind']=='code':continue
            need(i in STATIC_TOOL_GUARDS and a['kind']=='data' and Path(path).resolve()==(Path(root)/i[4:]).resolve() and not a.get('parents') and not a.get('guard_parents'),'only exact immutable source tool table guards permitted')
    PC.approved(c,live,[*selected,*guards]);D=document(live,mode,direct)
    if mode in ('reviewed-narration-timing','reviewed-narration-plan'):
        from studio import native_chapter_coverage as NC
        NC.check_retime_guard(live,c,mode,direct,guards,D['plan'] if mode=='reviewed-narration-timing' else D)
    CW.snapshot_same(live,c,rec,selected,guards);CW.attempt_folder(live,p);q=MC.target(p,declared)
    raw=X.canon(D).encode() if mode=='reviewed-narration-plan' else W.canon(D)+b'\n'
    MC.create_parent(p,q)
    try:
        with q.open('xb') as f:f.write(raw)
        MC.assert_only(p,q);need(W.sha(q.read_bytes())==W.sha(raw),'staged narration metadata changed')
        fresh=CW.snapshot_same(live,c,rec,selected,guards);need(document(fresh,mode,direct)==D,'live narration witness changed before commit')
        if mode in ('reviewed-narration-timing','reviewed-narration-plan'):
            NC.check_retime_guard(fresh,c,mode,direct,guards,D['plan'] if mode=='reviewed-narration-timing' else D)
    except Exception:
        MC.cleanup_exact(p,q,W.sha(raw));raise
    return dict(format='narration-coordinator-1',authority='STAGED_SOURCE_NARRATION_METADATA_ONLY',mode=mode,release=False,selected=MC.selected_pins(rec,selected),guards=MC.selected_pins(rec,guards),outputs={declared['id']:dict(path=declared['path'],kind=declared['kind'],sha256=W.sha(raw),bytes=len(raw))})
if __name__=='__main__':raise SystemExit('trusted in-process narration coordinator only')
