"""Current source-authorized symbolic/native actor compilation, never visual proof.

The approved ledger and authoring are distinct, non-draft artifacts. Actual
motion is replayed, every native actor sample and prop ownership contradiction
is checked. Air/material, independent source/world and visible evidence remain
separate duties. No provider, media dispatch, key enrollment or signing.
"""
from pathlib import Path
from studio import role_output as RO
from world import continuity_directives as CD,continuity_record as CR,state_gate as WG,plan_world as PW
from finish import production_cels as PC,production_cel_worker as CW
from motion import worker as W
KIND='approved-continuity-compile';RULES='approved-continuity-compile-4';PATH=KIND+'.json'
ROLES={'plan':'plan-2','stage':'stage','motion':'motion','ledger':'approved-source-continuity','author':'approved-continuity-authoring'}
def need(ok,msg):
    if not ok:raise ValueError(msg)
# These are explicitly outside this source/numerical department. Nothing
# that says coverage is missing, unsupported, or not distinguishing motion is
# in the allowlist. Every other/unknown REVIEW prevents the numeric gate PASS.
DEFERRED_EXACT={
 ('ACT-05','inert-body external force/load is not independently verified here'),
 ('ACT-05','condition has source record but is not independently diagnosed by joints'),
 ('ACT-05','action semantics not independently demonstrated by this module'),
 ('ACT-PROP','ownership/anchor transition is recorded; actual hand/material contact and force not proved here'),
 ('ACT-VIS','visibility witness recorded but visibility geometry is not judged by this department')}
def numeric_review_scope(d):
    allrows=[f for k,v in d['world']['tracks'].items() if k.endswith('_findings') and isinstance(v,list) for f in v]
    need(bool(allrows) and all(f['verdict'] in ('PASS','NOT APPLICABLE','NEEDS REVIEW') for f in allrows),'actual native coverage failed or unknown verdict')
    missing=[];deferred=[]
    for f in allrows:
        if f['verdict']!='NEEDS REVIEW':continue
        r,o=f.get('rule'),f.get('observed','')
        separate=(r,o) in DEFERRED_EXACT or r=='ACT-04' and o.endswith(' lifecycle transition explicit; entry/exit visual causality not witnessed') or r=='ACT-03' and o.endswith(' deliberate nonresponse has authored reason; causality not measured')
        (deferred if separate else missing).append(f)
    return dict(numeric_coverage_holds=missing,separate_physical_semantic_visual_review=deferred,authority='NUMERIC_COVERAGE_REQUIRED; NO PHYSICAL_OR_VISUAL_WAIVER')
def compile_approved(raw,pins):
    d=CD.compile(*(raw[k] for k in ROLES),pins,diagnostic=False)
    w=d['world'];need(not d['holds'] and w['actor_state_plan'] is not None and not any(q['lane'] in ('actor','all') for q in w['unresolved']),'source actor native coverage/intent/condition/attention incomplete')
    need(not w.get('native_prop_owner_conflicts'),'actual native prop ownership contradicts source')
    fs=[f for k,v in w['tracks'].items() if k.endswith('_findings') and isinstance(v,list) for f in v]
    need(fs and not any(f['verdict']=='FAIL' for f in fs),'actual native continuity checker failed')
    need(d['production_eligible'] is False and d['production_blocking'] is True,'numeric continuity cannot certify physical/material/visual scope')
    return d
def derive(m,root,project,ids,guards=()):
    from world import source_proof as SP
    SP.require_local_scope(m,project,[*ids,*guards]);live,c,rec=CW.selected_tree(m,root,project,ids,guards)
    r=CR.roles(live,ids,ROLES)
    from motion import grounded_turn_force_authority as GTRF
    qualified=GTRF.frontier_qualification_guards(live,ids,guards)
    need(not [i for i in guards if rec[i][1]['kind']!='code' and i not in qualified],'noncode guard cannot replace exact continuity input')
    need(all(a.get('draft') is False for _,a in rec.values()),'draft lineage cannot supply approved continuity')
    PC.wait(live.source_ok(),'approved current source scope required')
    source_event=live.d['source'].get('event');source_scope_sha256=W.sha(PW.canon(live.source_scope()))
    PC.approved(c,live,[*ids,*guards])
    def direct(k,parents):
        a=rec[r[k]][1];need({r[x] for x in parents}<={v['id'] for v in a['parents']},'foreign or missing selected current '+k+' ancestry')
    direct('stage',['plan']);direct('motion',['stage']);direct('ledger',['plan']);direct('author',['plan','stage','ledger'])
    if SP.local_plan_record(rec,r['plan']):SP.continuity_projection(c,live,rec,r['plan'])
    raw={k:Path(rec[i][0]).read_bytes() for k,i in r.items()}
    pins={k:rec[i][1]['sha256'] for k,i in r.items()};need(all(W.sha(raw[k])==pins[k] for k in r),'registered continuity bytes changed')
    d=compile_approved(raw,pins);reviews=numeric_review_scope(d)
    after=CW.snapshot_same(live,c,rec,ids,guards);need(after.d['source'].get('event')==source_event and W.sha(PW.canon(after.source_scope()))==source_scope_sha256,'current continuity source grant changed')
    return dict(format=RULES,source_event=source_event,source_scope_sha256=source_scope_sha256,roles={k:PC.pin(rec[i][1]) for k,i in r.items()},compiled=d,numeric_review=reviews,authority='SOURCE_AUTHORIZED_NATIVE_ACTOR_REQUIREMENTS_ONLY',physical_material_verified=False,visual_verified=False,production_release=False)
def gate(c):
    def row(v,why):
        q=CR.row(c,'CONT-COMPILE-APPROVED',v,why);q['expected']='approved source/native actor coverage and exact derived directives; separate physical/material/visual requirements mandatory';q['evidence'].update(checker='world/approved_continuity_compile.py',checker_version=RULES);return [q]
    try:
        from world import source_proof as SP
        SP.require_local_scope(c.m,c.project,[c.id]);m,S=WG.snapshot(c);a=S[c.id][0];need(a['kind']==KIND and a.get('draft') is False,'approved continuity must be a distinct non-draft source metadata record')
        want=derive(m,c.root,c.project,PC.selected(a),PC.guarded(a));need(PW.canon(want)==PW.canon(WG.read(c.file)),'compiled continuity differs from exact current source/native replay')
        need(WG.snapshot(c)[1]==S,'continuity scope changed during replay')
        if want['numeric_review']['numeric_coverage_holds']:
            return row('NEEDS REVIEW','native numeric coverage is unresolved: '+str([(x['rule'],x['entity'],x['observed']) for x in want['numeric_review']['numeric_coverage_holds'][:3]]))
        return row('PASS','exact source-authorized native actor requirements, actual measured actor checks and current prop ownership; independent material/physical and visual proof not supplied')
    except PC.Hold as e:return row('NEEDS REVIEW',str(e))
    except (Exception,SystemExit) as e:return row('FAIL',str(e))
def stage_metadata(m,root,project,selected,guards,output,declared,*,code_only=True):
    if code_only:
        need(output is None,'code-only preview cannot target output');return dict(format=RULES,production_release=False)
    need(type(declared) is dict and set(declared)=={'id','kind','path'} and RO.matches(declared,dict(id=declared['id'],kind=KIND,path=PATH)),'exact approved continuity declaration required')
    hits=[x for x in project['stages'] if declared['id'] in [o['id'] for o in x.get('makes',[])]]
    need(len(hits)==1 and hits[0].get('diagnostic') is not True and hits[0].get('run')==['{py}','world/approved_continuity_compile.py',KIND] and hits[0]['makes']==[declared],'approved continuity coordinator scope differs')
    p=CW.attempt_folder(m,output);d=derive(m,root,project,selected,guards);raw=PW.canon(d)
    W.atomic_output(p,{declared['path']:raw})
    try:need(PW.canon(derive(m,root,project,selected,guards))==raw and W.sha((p/declared['path']).read_bytes())==W.sha(raw),'approved continuity changed during staging')
    except Exception:
        if (p/declared['path']).is_file() and not (p/declared['path']).is_symlink() and W.sha((p/declared['path']).read_bytes())==W.sha(raw):(p/declared['path']).unlink()
        raise
    return dict(format=RULES,output=dict(id=declared['id'],kind=KIND,path=declared['path'],sha256=W.sha(raw)),production_release=False)
def check_directives(c,m,rec,a,p):
    """Production world evidence still owns material and source claims.
    When approved compile is declared, its exact generated directives must
    also be the reviewed authored world directive bytes (a guard, not source).
    """
    ids=[q['id'] for q in a.get('guard_parents',[]) if rec[q['id']][1]['kind']==KIND]
    # Native typed-source ledger or native approved coordinator declarations
    # are enough to enforce the guard even outside full production preflight.
    native_ledger=any(rec[q['id']][1]['kind']=='world-source-evidence' and WG.read(rec[q['id']][0]).get('context',{}).get('story',{}).get('kind')=='story-source' for q in a['parents'])
    native_stage=any(st.get('run',[None,None])[:2] in (['{py}','motion/approved_native.py'],['{py}','world/approved_world_compile.py']) for st in c.project.get('stages',[]))
    required=native_ledger or native_stage or any(o.get('kind')==KIND for st in c.project.get('stages',[]) for o in st.get('makes',[]))
    if not ids and not required:return
    need(len(ids)==1,'exact approved symbolic/native continuity guard required')
    from gateset import Ctx
    i=ids[0];f,b=rec[i];v=WG.read(f);F=gate(Ctx(c.root,c.project,f,m=m,id=i));need(F and all(x['verdict']=='PASS' for x in F),'current approved continuity guard does not pass')
    need(v['compiled']['directives_sha256']==W.sha(Path(p).read_bytes()),'world directives do not match exact source-authorized compiled directives')
    upstream={q['id'] for q in a['parents']}
    need(v['roles']['plan']['id'] in upstream and v['roles']['stage']['id'] in upstream,'world directive continuity guard bound to wrong plan/stage')
REGISTRY=[dict(id='CONT-COMPILE-APPROVED',family='continuity-record',purpose='exact approved source actor/native requirement compilation without physical or visual permission',applies_to=['studio'],inputs=list(ROLES.values()),unit='item',tolerance='exact full deterministic replay; zero native actor/source contradictions',tolerance_source='approved current source and native motion',department='world',severity='blocking',checker='world/approved_continuity_compile.py:gate',controls=['approved_continuity_compile:test_two_real_numeric_sources'],faults=['approved_continuity_compile:test_frozen_actor_and_missing_author'])]
