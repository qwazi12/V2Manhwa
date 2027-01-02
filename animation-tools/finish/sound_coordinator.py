"""Trusted in-process sound production handoffs, not a new mixer or release.

Stems use the existing procedural nonmusical worker only after explicit media
enable, signed source permission, exact current native/plan/voice witnesses
and verified local probe/codec pins. Sound master is metadata over EXISTING
independently approved stems and original supplied narration, never new audio.
No standalone executor, provider, speech generation, music or playback approval.
"""
import os,sys,json,stat,math,time
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
for d in (ROOT,ROOT/'studio',ROOT/'film',ROOT/'finish'):
    if str(d) not in sys.path:sys.path.insert(0,str(d))
from studio import media_authority as MA
from finish import production_cel_worker as CW,production_cels as PC,sound_master as SM,narrator_inputs as NI
import mux_coordinator as MC
import sound_worker as SW
RULES='sound-coordinator-4';COMMAND='finish/sound_coordinator.py'
STEMS={'sound/worker/effects.wav':'sound-worker-pcm','sound/worker/voice.wav':'sound-worker-pcm','sound/worker/mix.wav':'sound-worker-pcm','sound/worker/soundtrack.json':'soundtrack','sound/worker/sound-worker-report.json':'sound-worker-report'}
MASTER='sound/master/sound-master.json'
BASE={'motion':'motion','shots':'shot-plan','sound_plan':'sound-plan','audio_intent':'audio-intent'}
NARR_KEYS=NI.KEYS
class Refused(ValueError):pass
def need(ok,why):
    if not ok:raise Refused(why)
def stem_declarations(output_ids,*,scoped=False):
    """All five siblings stay in one artifact-addressed folder."""
    from studio import role_output as RO
    need(type(output_ids) is dict and set(output_ids)==set(STEMS) and type(scoped) is bool,'exact sound output IDs')
    anchor=output_ids['sound/worker/sound-worker-report.json']
    return [dict(id=output_ids[p],kind=k,path=RO.scoped(anchor,Path(p).name) if scoped else p) for p,k in STEMS.items()]

def stem_folder(L):
    report=[o for o in L if o['kind']=='sound-worker-report'];need(len(report)==1,'exact sound worker report')
    anchor=report[0]['id'];from studio import role_output as RO
    legacy=dict(STEMS);scoped={RO.scoped(anchor,Path(p).name):k for p,k in STEMS.items()}
    paths={o['path']:o['kind'] for o in L}
    need(paths in (legacy,scoped),'wrong exact sound output kinds/paths or split siblings')
    return Path(report[0]['path']).parent

def declaration(mode,project,declared):
    expected=STEMS if mode=='sound-stems' else {MASTER:'sound-master'}
    need(mode in ('sound-stems','sound-master'),'wrong trusted sound mode')
    L=declared if isinstance(declared,list) else [declared]
    need(len(L)==len(expected) and all(type(o) is dict and set(o)=={'id','kind','path'} and isinstance(o['id'],str) and o['id'] for o in L),'exact output declaration roster required')
    need(len({o['id'] for o in L})==len(L),'duplicate sound output IDs')
    if mode=='sound-stems':stem_folder(L)
    else:need({o['path']:o['kind'] for o in L}==expected,'wrong exact sound output kinds/paths')
    ids={o['id'] for o in L};hits=[s for s in project['stages'] if ids&{o.get('id') for o in s.get('makes',[])}]
    need(len(hits)==1,'missing/split/duplicate sound coordinator stage')
    s=hits[0];need(s.get('run')==['{py}',COMMAND,mode] and s.get('cwd','.')=='.' and not s.get('diagnostic') and s.get('makes')==L and isinstance(s.get('inputs'),list) and len(set(s['inputs']))==len(s['inputs']),'ordinary exact non-diagnostic selected sound stage required')
    return s,L
def read_doc(rec,i):
    p,a=rec[i];return json.loads(SM.read(p,a['sha256']))
def one(rec,selected,kind,optional=False):
    a=[i for i in selected if rec[i][1]['kind']==kind]
    need(len(a)==1 or optional and not a,'missing/duplicate selected '+kind)
    return a[0] if a else None
def narration_roles(rec,selected,intent):
    from finish import local_audio_scope as LA
    A=read_doc(rec,intent);has_voice=LA.voice_required(A)
    n=one(rec,selected,'narration',True)
    if not has_voice:
        need(n is None,'foreign narrator in explicit wordless project');return {}
    need(n is not None,'spoken audio requires exact approved original narrator')
    d=read_doc(rec,n);need(d.get('format')=='narration-set-1','wrong original narrator format')
    need(A.get('source_speech')!='diegetic_dialogue','separate actor dialogue sound route unsupported; no narrator substitution')
    roles=NI.select(d,rec[n][1]['parents'],{i:x[1] for i,x in rec.items()},selected,need=need)
    out={'narration':n}|{'narration_'+k:i for k,i in roles.items()}
    need(len(set(out.values()))==6,'aliased narrator role');return out
def roles(rec,selected,stage,mode,guards=()):
    from finish import local_audio_scope as LA
    from motion import scene_runtime as RT
    local_ids=[i for i in selected if rec[i][1]['kind'] in LA.KINDS];need(len(local_ids)<=1,'ambiguous local effects intent');local=local_ids[0] if local_ids else None;orig=one(rec,selected,'audio-intent',True);need(bool(local)!=bool(orig),'exact original OR local effects-only intent required')
    ids={r:one(rec,selected,k) for r,k in BASE.items() if r!='audio_intent'};ids['audio_intent']=local or orig;narr=narration_roles(rec,selected,ids['audio_intent']);ids.update(narr)
    P=read_doc(rec,ids['sound_plan']);M=read_doc(rec,ids['motion']);S=read_doc(rec,ids['shots'])
    need(P.get('format')=='sound-plan-2' and M.get('format')=='motion-3' and S.get('format')=='shots-1','wrong native source/plan roles')
    need(P.get('motion',{}).get('sha256')==rec[ids['motion']][1]['sha256'],'sound plan belongs to different movement')
    plan_par={p['id']:p for p in rec[ids['sound_plan']][1]['parents']}
    need({ids['motion'],ids['shots']}<=set(plan_par),'exact sound plan native parents missing')
    if mode=='sound-stems':
        # Existing sound worker requires all of the sound plan's real direct
        # inputs, including exact wind/skeleton and code records.
        need(set(plan_par)<=set(selected)|set(guards),'sound-plan direct input missing')
        need(all(i in selected or rec[i][1]['kind']=='code' for i in plan_par),'sound-plan noncode direct input hidden in guards')
        kinds={rec[i][1]['kind'] for i in plan_par}
        need(kinds<={'motion','shot-plan','wind-source','wind-contract','wind-pin','wind-field','skeleton','code'},'unexpected sound-plan production parent kind')
        wid=one(rec,list(plan_par),'wind-source');cid=one(rec,list(plan_par),'wind-contract');pid=one(rec,list(plan_par),'wind-pin');fid=one(rec,list(plan_par),'wind-field')
        wrec=rec[wid][1];wp=read_doc(rec,pid);need(wp.get('format')=='wind-adapter-pin-1','wrong exact wind pin')
        wpin=wp['pin'];source=wpin['source']
        need(source['id']==wid and source['version']==str(wrec['version']) and source['sha256']==wrec['sha256'],'wind pin does not name exact current selected raw source')
        raw=SM.read(rec[wid][0],wrec['sha256'])
        from world import wind_adapter as WA
        field=WA.adapt(M,raw,wpin,read_doc(rec,cid));need(WA.digest(field)==WA.digest(read_doc(rec,fid)),'selected native wind field differs from exact canonical replay')
        want={r['sha256'] for r in M['skeletons'].values()};got=[rec[i][1]['sha256'] for i in plan_par if rec[i][1]['kind']=='skeleton']
        need(set(got)==want and len(got)==len(want),'sound plan lacks exact current native skeleton roster')
        from finish import procedural_sound_source as PS
        runtime=LA.runtime_kind(rec[local][1]['kind']) if local else None
        source_roles={one(rec,selected,k) for k in PS.EXTRA|({runtime} if local else set())}
        expected=set(ids.values())|set(plan_par)|source_roles
        PS.preflight(snap(rec,[i for i in selected if rec[i][1]['kind'] in PS.KINDS|({rec[local][1]['kind'],runtime} if local else set())]))
    else:
        ids['report']=one(rec,selected,'sound-worker-report');ids['soundtrack']=one(rec,selected,'soundtrack')
        stems=[i for i in selected if rec[i][1]['kind']=='sound-worker-pcm'];need(len(stems)==3,'exact three approved PCM stem records required')
        for name in ('effects','voice','mix'):
            got=[i for i in stems if Path(rec[i][0]).name==name+'.wav'];need(len(got)==1,'missing/duplicate exact '+name+' stem');ids[name]=got[0]
        need(set(ids)==set(SM.BASE)|set(narr),'sound master role roster differs')
        report=rec[ids['report']][1];base=Path(rec[ids['report']][0]).parent
        need(Path(rec[ids['report']][0]).name=='sound-worker-report.json' and Path(rec[ids['soundtrack']][0])==base/'soundtrack.json','foreign package descriptor/report location')
        for k in ('soundtrack','effects','voice','mix'):
            a=rec[ids[k]][1];need(a['parents']==report['parents'] and a.get('guard_parents',[])==report.get('guard_parents',[]) and Path(rec[ids[k]][0]).parent==base,'stem/descriptor not from same exact registered generation')
        expected=set(ids.values())
    declared={i for i in expected if rec[i][1]['kind']!='code'}
    selected_noncode={i for i in selected if rec[i][1]['kind']!='code'}
    need(declared==selected_noncode==set(stage['inputs']),'exact selected source/voice/sound roles differ from declaration; guard-only cannot substitute')
    return ids,P,M
def code_inputs(rec,selected,guards,root):
    paths={Path(rec[i][0]).resolve() for i in [*selected,*guards] if rec[i][1]['kind']=='code'}
    want={Path(root).resolve()/p for p in (COMMAND,'finish/sound_worker.py','finish/sound_master.py','finish/narrator_inputs.py','gates/soundtrack.py','finish/procedural_sound_source.py','finish/sound_editorial.py')}
    need(want<=paths,'exact sound coordinator/mixer/master/independent checker direct code required')
def snap(rec,selected):
    from finish import procedural_sound_source as PS
    data={i:dict(path=str(rec[i][0]),kind=rec[i][1]['kind'],version=rec[i][1]['version'],fingerprint=rec[i][1]['fp'],sha256=rec[i][1]['sha256'],parents=rec[i][1]['parents'],guard_parents=rec[i][1].get('guard_parents',[]),draft=rec[i][1].get('draft',False),draws=rec[i][1].get('draws')) for i in selected}
    return PS.attach_runtime_ancestry(data,{i:a for i,(_,a) in rec.items()})
def prepare(m,root,project,selected,guards,declared,mode):
    s,L=declaration(mode,project,declared)
    from finish import local_audio_scope as LA
    A=m.d['artifacts'];loc=[i for i in selected if A[i]['kind'] in LA.KINDS]
    if loc:
        need(mode=='sound-stems','scene-local effects master requires distinct signed scoped metadata mode, never existing global sound-master')
        need(len(loc)==1,'duplicate local audio scope')
        # The master selects shots, not raw plan. Both must name precisely
        # the same approved local plan and audio intent used to build shots.
        shot=[i for i in selected if A[i]['kind']=='shot-plan'];need(len(shot)==1,'missing scene-local native shot plan')
        ps=[p['id'] for p in A[shot[0]]['parents'] if A[p['id']]['kind']=='plan-2']
        need(len(ps)==1 and loc[0] in [p['id'] for p in A[shot[0]]['parents']],'foreign scene-local native shot scope')
        LA.current_scope(m,root,project,loc[0],ps[0])
    live,c,rec=CW.selected_tree(m,root,project,selected,guards)
    code_inputs(rec,selected,guards,root)
    ids,P,M=roles(rec,selected,s,mode,guards)
    PC.approved(c,live,[*selected,*guards])
    return live,c,rec,ids,P,M,L,s
def assert_package(p,declared):
    expected={p/o['path'] for o in declared};files={x for x in p.rglob('*') if not x.is_dir() or x.is_symlink()};dirs={x for x in p.rglob('*') if x.is_dir() and not x.is_symlink()}
    want_dirs={d for q in expected for d in q.parents if p in d.parents}
    need(files==expected and dirs==want_dirs,'missing/extra/symbolic staged sound package')
    out={}
    for o in declared:
        q=p/o['path'];s=q.lstat();need(q.resolve()==q and not q.is_symlink() and stat.S_ISREG(s.st_mode) and s.st_nlink==1 and s.st_size>0,'unsafe staged sound file')
        out[o['id']]=dict(kind=o['kind'],path=o['path'],**MC.MW._file_identity(q))
    return out
def receipt(mode,rec,selected,guards,outputs,**more):
    return dict(format=RULES,mode=mode,authority='STAGED_UNAPPROVED_SOUND_METADATA_OR_STEMS_ONLY',provider_authorized=False,release=False,selected=MC.selected_pins(rec,selected),guards=MC.selected_pins(rec,guards),outputs=outputs,**more)
def readback_stems(p,L,R,rec,selected,P,M,ids):
    """Exact staged bytes and already-existing PCM re-read, not synthesis."""
    outputs=assert_package(p,L);rel=stem_folder(L);base=p/rel;N=SM.at(SM.MotionClock.from_motion(M).duration)
    need(R.get('format')=='sound-worker-report-1' and R.get('version')==SW.VERSION and R.get('authority')=='DRAFT_PROCEDURAL_EFFECTS_NO_MUSIC_NO_SPEECH_GENERATION_NO_RELEASE' and R.get('status')=='NEEDS REVIEW' and R.get('samples_per_channel')==N and R.get('sample_rate')==48000 and R.get('channels')==2 and R.get('rates')==P['rates'],'wrong/failed staged worker report or clock')
    need(R['input_sha256']=={i:rec[i][1]['sha256'] for i in selected} and R['motion_sha256']==rec[ids['motion']][1]['sha256'] and R['plan_sha256']==SW.sha(SW.enc(P)),'staged sound input lineage differs')
    from finish import procedural_sound_source as PS
    PS.verify_worker_report(snap(rec,selected),R)
    need(not any(f.get('verdict')=='FAIL' for f in R['soundtrack_findings']),'independent soundtrack checker FAIL')
    if 'narration' in ids:
        v=R.get('source_voice') or {};need(v.get('set')==ids['narration'] and v.get('source_audio')==ids['narration_audio'] and v.get('sha256')==rec[ids['narration_audio']][1]['sha256'],'worker output narrator not exact supplied archive')
    else:need(R.get('source_voice') is None,'foreign voice in wordless sound output')
    bypath={v['path']:v for v in outputs.values()}
    need(SW.enc(R)==(base/'sound-worker-report.json').read_bytes(),'staged report differs from actual worker return')
    B=json.loads((base/'soundtrack.json').read_bytes());need(R['soundtrack_sha256']==bypath[str(rel/'soundtrack.json')]['sha256'] and B['format']=='soundtrack-1','descriptor hash differs')
    st=R['stems'];need(set(st)=={'effects','voice','mix'},'missing exact staged three stems')
    for k in st:
        raw=(base/(k+'.wav')).read_bytes();ref=st[k];need(ref['path']==k+'.wav' and ref['sha256']==bypath[str(rel/(k+'.wav'))]['sha256']==SM.sha(raw),'staged stem identity differs')
        data=SM.pcm(raw,N);need(SM.pcm_hash(data)==ref['pcm_sha256'],'staged actual PCM identity differs')
    mix=dict(path='mix.wav',sha256=st['mix']['sha256']);need(B['mix']==mix and B['files']==[dict(rate=r,**mix) for r in P['rates']],'exact common PCM across delivery rates missing')
    return outputs,N
def run_stems(m,root,project,selected,guards=(),output=None,*,declared=None,approved_media=False,tools=None,timeout=1800):
    need(approved_media is True,'code-only hold: actual nonmusical sound generation not authorized')
    MA.active('sound-stems')
    need(type(timeout) in (int,float) and math.isfinite(timeout) and 0<timeout<=1800,'invalid trusted sound timeout')
    p=CW.attempt_folder(m,output);live,c,rec,ids,P,M,L,s=prepare(m,root,project,selected,guards,declared,'sound-stems')
    limit=s.get('timeout',1800);need(type(limit) in (int,float) and math.isfinite(limit) and limit>0,'invalid stage sound time limit');deadline=time.monotonic()+min(timeout,limit)
    tools=MC.tool_pins(tools);CW.snapshot_same(live,c,rec,selected,guards);CW.attempt_folder(live,p)
    q=MC.target(p,next(o for o in L if o['kind']=='sound-worker-report'));MC.create_parent(p,q)
    # Plan-required code dependencies may be immutable guard records. They
    # are passed only for exact worker input verification, never as audio data.
    worker_inputs=list(dict.fromkeys([*selected,*[r['id'] for r in rec[ids['sound_plan']][1]['parents']]]))
    with SW.ST.codec_scope(tools,deadline):
        R=SW.write(snap(rec,worker_inputs),q.parent)
    need(time.monotonic()<=deadline,'sound stage exceeded elapsed budget; staged result not published')
    outputs,N=readback_stems(p,L,R,rec,worker_inputs,P,M,ids)
    CW.snapshot_same(live,c,rec,selected,guards);MC.tool_pins(tools)
    need(time.monotonic()<=deadline,'sound verification exceeded elapsed budget')
    return receipt('sound-stems',rec,selected,guards,outputs,tools=tools,samples_per_channel=N,report_sha256=outputs[next(o['id'] for o in L if o['kind']=='sound-worker-report')]['sha256'],unresolved=R['unresolved'],requires_independent_listening=True,production_approved=False,codec_supervision='exact pinned executable before/after each invocation; shared monotonic child-process deadline')
def run_master(m,root,project,selected,guards=(),output=None,*,declared=None,code_only=True):
    need(type(code_only) is bool,'explicit metadata generation flag')
    if code_only:
        need(output is None,'code-only preview cannot target staging')
        return dict(format='sound-coordinator-preview-1',mode='sound-master',authority='CODE_ONLY_NO_ARTIFACT',release=False,provider_authorized=False)
    p=CW.attempt_folder(m,output);live,c,rec,ids,P,M,L,s=prepare(m,root,project,selected,guards,declared,'sound-master')
    # Verify exact already-registered package and independently listened
    # source before deriving the new descriptor; no additional audio bytes.
    actual,_=SM._listening_ids(live,ids['report']);need(actual==ids,'approved registered listening scope differs from selected master roles')
    D=SM.from_snapshot(snap(rec,selected),ids)
    need(D.get('format')==SM.FORMAT and D.get('version')==SM.VERSION and D.get('authority')=='EXACT_EXISTING_SOUND_MASTER_INPUT_ONLY_NO_FILM_OR_RELEASE' and D['roles']=={k:SM.pin(i,rec[i][1]) for k,i in ids.items()},'wrong exact source/master descriptor')
    CW.snapshot_same(live,c,rec,selected,guards);CW.attempt_folder(live,p)
    q=MC.target(p,L[0]);raw=SM.enc(D);MC.create_parent(p,q)
    try:
        with q.open('xb') as f:f.write(raw);f.flush();os.fsync(f.fileno())
        outputs=assert_package(p,L);need(next(iter(outputs.values()))['sha256']==SM.sha(raw),'staged sound master differs')
        CW.snapshot_same(live,c,rec,selected,guards)
    except Exception:
        MC.cleanup_exact(p,q,SM.sha(raw));raise
    return receipt('sound-master',rec,selected,guards,outputs,samples_per_channel=D['clock']['samples_per_channel'],requires_gate=SM.RULES,production_approved=False)
def procurement_stage(m,root,project,selected,guards,output,declared,*,code_only=True):
    from finish import sound_procurement as SPQ
    return SPQ.stage(m,root,project,selected,guards,output,declared,code_only=code_only)
if __name__=='__main__':raise SystemExit('trusted in-process sound coordinator only; no standalone audio execution switch')
