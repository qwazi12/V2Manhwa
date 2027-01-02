"""Original nonmusical procedural SFX from exact source-event sound plan.
Trusted in-process runner only; standalone build retired.
No speech synthesis, music, external audio, resampling or automatic ducking.
"""
if __name__=='__main__':raise SystemExit('Standalone sound build is retired; use the signed trusted runner.')
import io,json,math,sys,wave,hashlib
from fractions import Fraction
from pathlib import Path
import numpy as np
HERE=Path(__file__).resolve().parent; ROOT=HERE.parent
for d in (HERE,ROOT/'gates',ROOT/'narration',ROOT/'studio',ROOT):
    if str(d) not in sys.path:sys.path.insert(0,str(d))
from studio import media_authority as MA
from finish import narrator_inputs as NI
import soundplan as SP, soundtrack as ST, align as AL
from rendered import steady
RATE=48000; VERSION='sound-worker-2'; RULES='sound-worker-7'; MAX_SAMPLES=RATE*900; MAX_CUES=5000
PCM_RULES='sound-worker-pcm-4'
class Refused(ValueError):pass

def need(ok,why):
    if not ok:raise Refused(why)
def sha(b):return hashlib.sha256(b).hexdigest()
def enc(o):return json.dumps(o,sort_keys=True,separators=(',',':'),allow_nan=False).encode()
def at(t):
    x=Fraction(t)*RATE; need(x.denominator==1,'native time is not an exact 48k sample');return x.numerator

def wav_bytes(x):
    f=io.BytesIO()
    with wave.open(f,'wb') as w:w.setnchannels(2);w.setsampwidth(2);w.setframerate(RATE);w.writeframes(np.asarray(x,dtype='<i2').tobytes())
    return f.getvalue()
def wav_read(b,N):
    need(AL.wav_duration(b)==Fraction(N,RATE),'supplied PCM duration differs from exact movement')
    with wave.open(io.BytesIO(b),'rb') as w:
        need(w.getframerate()==RATE and w.getsampwidth()==2 and w.getnchannels() in (1,2) and w.getnframes()==N,'supplied voice must be complete 48k PCM16 mono/stereo')
        x=np.frombuffer(w.readframes(N),dtype='<i2').reshape(N,w.getnchannels());return np.repeat(x,2,axis=1) if x.shape[1]==1 else x.copy()

MATERIAL={'stone':(.20,.20),'concrete':(.22,.21),'wood':(.30,.17),'earth':(.07,.17),'dirt':(.07,.17),'sand':(.09,.13),'metal':(.55,.14),'cloth':(.36,.09)}
def profile(c):
    k=c['kind']; mat=str(c.get('material') or '').lower(); speed=c.get('speed')
    if k in ('grip','breath'):return None,'grip alone is not measured impact; exertion does not establish recorded breath/voice'
    if k=='cloth':return None,'no independently measured garment/material sound event'
    if k in ('footstep','slide','pushoff','impact','bodyfall'):
        if type(speed) not in (int,float) or not math.isfinite(speed) or speed<0:return None,'closing/event speed missing'
        if k in ('footstep','slide') and mat not in MATERIAL:return None,'surface material unknown or unsupported'
        if k=='impact' and c['cause']['type']=='contact' and speed<SP.SET['impact']:return None,'contact below impact threshold'
        if k in ('impact','bodyfall','pushoff') and speed<=0:return None,'zero measured event speed: no acoustic onset justified'
        cut,gain=MATERIAL.get(mat,(.13,.22)); gain*=.70+min(speed,5)*.06
        return (cut,gain),None
    if k=='wind' and c['cause']['type']=='wind' and c.get('bed_i') and type(speed) in (int,float) and speed>0:return (.025,min(.10,.035+.008*speed)),None
    return None,'no supported exact material/event profile'
def noise(c,n,pr):
    seed=int.from_bytes(hashlib.sha256(enc([VERSION,c['cause'],c['kind'],c.get('material')])).digest()[:8],'big');rng=np.random.default_rng(seed)
    white=rng.uniform(-1,1,n); cut,gain=pr
    width=max(2,int(round(1/cut)));kernel=np.ones(width)/width; x=np.convolve(white,kernel,'full')[:n]; k=c['kind']; t=np.arange(n)/RATE
    if k in ('wind','slide'):
        envelope=np.minimum(1,np.minimum((np.arange(n)+1)/max(1,min(n//4,240)),(n-np.arange(n))/max(1,min(n//4,240))))
    else:
        envelope=np.exp(-t/max(.015,n/RATE*.16))*np.minimum(1,(np.arange(n)+1)/24)*np.minimum(1,(n-np.arange(n))/120)
        if k in ('bodyfall','impact'):x=.8*x+.2*white
    peak=max(np.max(np.abs(x*envelope)),1e-12); y=np.rint(x*envelope/peak*gain*32767).astype(np.int32)
    return y,seed

def compute(plan,motion,shots,motion_sha,wind=None,skeletons=None,intent=None,voice=None):
    """Live rederive plan, then render deterministic separate draft stems.
    voice must already be independently source-bound exact full-film PCM."""
    expected=SP.build(motion,shots,wind,skeletons or {},motion_sha)
    need(enc(plan)==enc(expected),'sound plan is not exact current source/event rederivation')
    F=SP.check(plan,motion,shots,wind,skeletons or {},motion_sha);need(not any(f['verdict']!='PASS' for f in F),'sound plan unresolved or failed')
    M=SP.XS.Motion(motion);N=at(M.clock.duration);need(0<N<=MAX_SAMPLES and len(plan['cues'])<=MAX_CUES,'bounded worker duration/cue budget exceeded')
    from finish import local_audio_scope as LA
    try:has_voice=LA.voice_required(intent,samples=N)
    except ValueError as e:raise Refused(str(e)) from e
    need(shots.get('local_audio_scope')==LA.marker(intent) if LA.local(intent) else 'local_audio_scope' not in shots,'wrong source local effects scope in shots')
    slots=[]; protected=np.zeros(N,bool)
    for s in plan['slots']:
        a,b=(at(M.clock.time(i)) for i in s['i']);need(0<=a<b<=N and not protected[a:b].any(),'invalid/overlapping speech slot');protected[a:b]=True;slots.append(dict(id=s['id'],kind=s['kind'],samples=[a,b]))
    if not has_voice:need(not slots and voice is None,'effects-only intent conflicts with supplied local voice/slots')
    else:need(bool(slots),'spoken intent has no exact speech slot')
    V=np.zeros((N,2),np.int16) if voice is None else np.asarray(voice,dtype=np.int16)
    need(V.shape==(N,2),'voice shape differs from exact sample clock')
    unresolved=[]
    if has_voice and voice is None:unresolved.append(dict(id='voice',reason='exact source narration absent; no speech generated'))
    if voice is not None and np.any(V[~protected]):unresolved.append(dict(id='voice-outside-slot',reason='supplied original samples outside plan speech slots; no automatic alteration'))
    if np.any(np.abs(V.astype(np.int32))>=32767):unresolved.append(dict(id='voice-peak',reason='source voice at full scale; no automatic normalization'))
    fx=np.zeros(N,np.int32);safe=np.zeros(N,np.int32);rows=[]
    for c in plan['cues']:
        id=c['id'];a=at(M.clock.time(c['i']));b=at(M.clock.time(c['bed_i'][1])) if c.get('bed_i') else a+math.ceil(Fraction(str(c['source']['seconds_min']))*RATE)
        pr,why=profile(c); r=dict(id=id,cause=c['cause'],kind=c['kind'],requested_samples=[a,b])
        if not pr or not 0<=a<b<=N or b-a<24:
            reason=why or 'cue cannot fit exact film/event interval; no truncation';r.update(status='UNRESOLVED',reason=reason);unresolved.append(dict(id=id,reason=reason));rows.append(r);continue
        y,seed=noise(c,b-a,pr);fx[a:b]+=y;over=bool(protected[a:b].any()) or (voice is not None and bool(np.any(V[a:b])))
        r.update(status='PROPOSED_PROCEDURAL',samples=[a,b],asset_offset_samples=0,seed=seed,gain_peak=pr[1],asset_pcm_sha256=sha(np.asarray(y,dtype='<i2').tobytes()),mix='WITHHELD_PROTECTED_VOICE' if over else 'INCLUDED_DRAFT')
        if over:unresolved.append(dict(id=id,reason='overlaps protected supplied narration/slot: effect stem only, no automatic ducking'))
        else:safe[a:b]+=y
        rows.append(r)
    for s in plan.get('cloth_review',[]):unresolved.append(dict(id=f"cloth:{s['actor']}:{s['wind_event']}",reason=s['reason']))
    need(np.max(np.abs(fx.astype(np.int64)))<32767,'effects sum clips; revise explicit gain plan')
    mixed=V.astype(np.int32)+safe[:,None];need(np.max(np.abs(mixed.astype(np.int64)))<32767 or np.array_equal(mixed,V),'mix clips; revise cue levels')
    E=np.repeat(fx.astype(np.int16)[:,None],2,axis=1); Y=mixed.astype(np.int16)
    need(np.array_equal(Y[protected],V[protected]),'protected voice changed')
    return dict(effects=E,voice=V,mix=Y),dict(format='sound-worker-report-1',version=VERSION,samples_per_channel=N,sample_rate=RATE,channels=2,rates=plan['rates'],motion_sha256=motion_sha,plan_sha256=sha(enc(plan)),voice_slots=slots,cues=rows,unheard=plan['unheard'],unresolved=unresolved,authority='DRAFT_PROCEDURAL_EFFECTS_NO_MUSIC_NO_SPEECH_GENERATION_NO_RELEASE',status='NEEDS REVIEW',peaks={k:int(np.max(np.abs(x.astype(np.int32)))) for k,x in [('effects',E),('voice',V),('mix',Y)]})

def from_inputs(snapshot,*,production=False):
    """Reverify exact runner input snapshots, their internal lineage, source voice.
    No scanning, no hidden defaults, no downloading missing files."""
    need(isinstance(snapshot,dict) and snapshot,'missing runner input snapshot'); B={}; D={}
    source_proof=None;source_ids=set()
    if production:
        from finish import procedural_sound_source as PS
        source_proof=PS.preflight(snapshot);source_ids=set(source_proof['parents'])
    for i,v in snapshot.items():
        p=Path(v['path']);need(p.is_file() and not p.is_symlink() and p.stat().st_size<=MAX_SAMPLES*4+64*1024*1024,'unavailable or oversized exact input')
        b=steady(p);need(sha(b)==v['sha256'],'changed input '+i);B[i]=b
        if p.suffix=='.json':
            try:D[i]=json.loads(b)
            except ValueError:raise Refused('invalid JSON '+i)
    def pick(fmt,optional=False):
        ids=[i for i,v in D.items() if isinstance(v,dict) and v.get('format')==fmt];need(len(ids)==1 or optional and not ids,'expected one '+fmt);return ids[0] if ids else None
    from finish import local_audio_scope as LA
    p,m,s=(pick(f) for f in ('sound-plan-2','motion-3','shots-1'));orig=pick('audio-intent-1',True);local_ids=[i for i,v in D.items() if LA.local(v)];need(len(local_ids)<=1,'ambiguous local audio scope');loc=local_ids[0] if local_ids else None;need(bool(orig)!=bool(loc),'exact original OR scene-local audio intent required');a=orig or loc
    need(snapshot[p]['kind'] in ('sound-plan','soundplan') and snapshot[m]['kind']=='motion' and snapshot[a]['kind']==(LA.kind_for(D[a]) if loc else 'audio-intent'),'wrong input kinds')
    if loc:need(not snapshot[a].get('draft') and D[s].get('local_audio_scope')==LA.marker(D[a]) and D[s]['registered']['roles']['intent']['id']==a and D[s]['registered']['roles']['intent']['sha256']==snapshot[a]['sha256'],'foreign local effects-only scope in native shots')
    by_parent={x['id']:x for x in snapshot[p]['parents']}
    for i in by_parent:
        need(i in snapshot and all(by_parent[i].get(k)==snapshot[i].get(z) for k,z in [('sha256','sha256'),('version','version'),('fp','fingerprint')]),'stale/missing direct sound plan parent '+i)
    need({m,s}<=set(by_parent),'motion/shots are not exact sound plan direct parents')
    raw=pick('wind-1',True); pin=pick('wind-adapter-pin-1',True);contract=pick(SP.WA.CONTRACT,True);wind=None
    if any((raw,pin,contract)):
        need(all((raw,pin,contract)) and {raw,pin,contract}<=set(by_parent),'canonical wind source/contract/pin incomplete');wind=dict(raw=B[raw],pin=D[pin]['pin'],contract=D[contract])
    sk={a:D[i] for a,x in D[m].get('skeletons',{}).items() for i in by_parent if isinstance(D.get(i),dict) and D[i].get('format')=='skeleton-1' and snapshot[i]['sha256']==x.get('sha256')}
    N=at(SP.XS.Motion(D[m]).clock.duration);v=pick('narration-set-1',True);voice=None;voice_ref=None
    if v:
        need(snapshot[s]['kind']=='shot-plan' and snapshot[v]['kind']=='narration' and not snapshot[v].get('draft') and LA.voice_required(D[a]) and D[a].get('source_speech')!='diegetic_dialogue','foreign narration set/intent or unsupported actor dialogue');q=D[v];keys=NI.KEYS
        refs=NI.select(q,snapshot[v]['parents'],snapshot,snapshot,need=need)
        aligned=AL.align(*(B[refs[k]] for k in keys),{k:q[k] for k in keys},D[m]['hz'])
        need(aligned['duration']==D[p]['seconds_exact'],'narration clock differs from sound plan')
        # A word-containment-only check allowed changed full-shot slot
        # protection. Independently replay exact aligned archive cut ownership
        # before opening any source PCM or invoking effect synthesis.
        from finish import shot_plan as SH
        try:SH.verify_sound_narration(D[s],D[p],aligned,SH.MotionClock.from_motion(D[m]))
        except (ValueError,TypeError,KeyError,AttributeError,ArithmeticError) as x:raise Refused(str(x)) from x
        voice=wav_read(B[refs['audio']],N);voice_ref=dict(set=v,source_audio=refs['audio'],sha256=q['audio'],aligned_sha256=sha(enc(aligned)))
    # The ordinary runner also supplies its static code closure. Code is hash-
    # verified above, never interpreted as source/audio data or a cue.
    codes={i for i,z in snapshot.items() if z['kind']=='code' and Path(z['path']).suffix=='.py'}
    recognized={p,a,m,s}|set(by_parent)|codes|source_ids|({v}|set(refs.values()) if v else set());need(recognized==set(snapshot),'unexpected direct input: '+','.join(sorted(set(snapshot)-recognized)))
    stems,report=compute(D[p],D[m],D[s],snapshot[m]['sha256'],wind,sk,D[a],voice)
    report.update(input_sha256={i:z['sha256'] for i,z in snapshot.items()},source_voice=voice_ref)
    if production:report['source_cause_preflight']=source_proof
    return stems,report,D[p],D[m]

def prepare_local_mix(m,bindings_id,reviews):
    """Metadata route for local SFX instead of procedural synthesis. Exact
    independently signed rights/listening required; no media I/O beyond
    existing source metadata/provenance. The procedural route stays untouched."""
    from finish import local_sfx_mix as L
    return L.derive(m,bindings_id,reviews)

def compute_local(c,m,plan_id,*,approved_media=False):
    """Future trusted worker route: no implicit procedural fallback. Current
    ordinary report/mux gates intentionally do not accept unproved local mix."""
    from finish import local_sfx_mix as L
    return L.execute_authorized(c,m,plan_id,approved_media=approved_media)

def write(snapshot,out):
    MA.active('sound-stems') # signed current trusted stage; before any input or output I/O
    out=Path(out);need(out.is_dir() and not any(out.iterdir()),'runner must supply empty attempt folder')
    stems,R,P,M=from_inputs(snapshot,production=True);refs={}
    for k,x in stems.items():
        b=wav_bytes(x);name=k+'.wav';(out/name).write_bytes(b);refs[k]=dict(path=name,sha256=sha(b),pcm_sha256=sha(x.astype('<i2').tobytes()))
    bundle=dict(format='soundtrack-1',mix={k:v for k,v in refs['mix'].items() if k!='pcm_sha256'},files=[dict(rate=r,path='mix.wav',sha256=refs['mix']['sha256']) for r in P['rates']])
    (out/'soundtrack.json').write_bytes(enc(bundle)); R['stems']=refs;R['soundtrack_sha256']=sha(enc(bundle))
    # Existing gate is independently called on actual decoded WAV. Its findings
    # (including missing sound/intent, voice onset, silence and listening review)
    # are not rewritten or downgraded to PASS by this worker.
    F=ST.check(bundle,P,M,out,R['motion_sha256'],verified_stems=stems,native_exact=True);R['soundtrack_findings']=[dict(rule=f['rule'],verdict=f['verdict'],entity=f.get('entity'),observed=f['observed']) for f in F];R['status']='FAIL' if any(f['verdict']=='FAIL' for f in F) else 'NEEDS REVIEW'
    (out/'sound-worker-report.json').write_bytes(enc(R));return R

def _snapshot(c):
    m=c.m;A=m.d['artifacts'];parents=list(A[c.id]['parents']);D={}
    plans=[p for p in parents if A[p['id']]['kind'] in ('sound-plan','soundplan')]
    need(len(plans)==1,'exact sound plan direct parent required')
    guards={p['id']:p for p in A[c.id].get('guard_parents',[])}
    direct={p['id'] for p in parents}
    for p in A[plans[0]['id']]['parents']:
        i=p['id']
        if i not in direct:
            need(i in guards and guards[i]==p and A[i]['kind']=='code','missing exact guarded sound plan code '+i)
            parents.append(p)
    for p in parents:
        i=p['id'];a=A[i];need(all(a[k]==p[k] for k in ('sha256','version','fp')),'stale registered parent '+i);D[i]=dict(path=str(m.file(i).resolve()),sha256=a['sha256'],version=a['version'],fingerprint=a['fp'],kind=a['kind'],parents=a['parents'],guard_parents=a.get('guard_parents',[]),draft=a.get('draft',False),draws=a.get('draws'))
    from finish import procedural_sound_source as PS
    return PS.attach_runtime_ancestry(D,A)

def _f(rule,v,o):return dict(rule=rule,verdict=v,shot='all',frames=None,observed=o,expected='exact current source-event plan and deterministic actual PCM, draft only')
def pcm_gate(c):
    try:
        from finish import local_audio_scope as LA
        LA.report_read_scope(c)
        S,R,_,_=from_inputs(_snapshot(c),production=True);k=Path(c.file).stem;need(k in S,'unknown sound worker stem');b=steady(c.file);need(b==wav_bytes(S[k]),'PCM differs from deterministic exact source/event replay');return [_f('SWP-01','PASS',f'{k}: {R["samples_per_channel"]} exact 48k stereo samples, {sha(b)}; technical intermediate only')]
    except Exception as x:return [_f('SWP-01','FAIL',str(x)[:500])]
def listening_successor(c,R,P,F):
    """Exact structural handoff, never a hearing verdict. The actual report
    remains independently gated by SML-02 on its own current version."""
    try:
        from finish import sound_master as SM
        import gateset as GS,policy as PL
        from manifest import gates_for
        if R['unresolved'] or any(x['verdict']=='FAIL' for x in F):return None
        route=GS.routed('sound-worker-report','listening')
        if gates_for(PL.POLICY,'sound-worker-report')[0].get('listening')!=SM.LISTEN_RULES or not route or route[0] is not SM.listening_gate:return None
        master=GS.routed('sound-master','sound-master')
        if gates_for(PL.POLICY,'sound-master')[0].get('sound-master')!=SM.RULES or not master or master[0] is not SM.gate:return None
        roles,D=SM.listening_scope(c.m,c.id)
        if roles.get('report')!=c.id or D['roles']['report']!=SM.pin(c.id,c.m.d['artifacts'][c.id]):return None
        if D['clock']['samples_per_channel']!=R['samples_per_channel'] or D['pcm']['pcm_sha256']!={k:R['stems'][k]['pcm_sha256'] for k in ('effects','voice','mix')}:return None
        if D['voice_slots']!=R['voice_slots'] or D['cue_scope']!=[dict(id=z['id'],cause=z['cause'],samples=z['samples'],asset_pcm_sha256=z['asset_pcm_sha256']) for z in R['cues']]:return None
        # Delegate SND-10 only when the separately registered soundtrack
        # confirms that every cue is measured in time and handed off to this
        # same report. Other REVIEW (e.g. unknown onset) remains SW-02.
        interests=[x for x in F if x['rule']=='SND-10']
        if interests:
            from types import SimpleNamespace
            sid=roles['soundtrack'];ctx=SimpleNamespace(m=c.m,id=sid,file=c.m.file(sid))
            delegated=ST.handoff_listening(ctx,P,F)
            rows=[x for x in delegated if x['rule']=='SND-10']
            if len(rows)!=len(interests) or any(x['verdict']!='NOT APPLICABLE' or x.get('listening_successor',{}).get('report')!=D['roles']['report'] for x in rows):return None
        review=SM.listening_rows(D)[1]
        return {'report':D['roles']['report'],'gate':'listening','rule':'SML-02','rule_version':SM.LISTEN_RULES,**{k:review[k] for k in ('sample_scope','sample_rate','channels','pcm_sha256','cue_scope_sha256','voice_slots_sha256','source_roles_sha256')}}
    except Exception:return None

def worker_findings(c,R,P,F):
    E=[_f('SW-01','PASS',f'{R["samples_per_channel"]} samples, 3 exact stems, {len(R["cues"])} exact cue dispositions')]
    successor=listening_successor(c,R,P,F)
    E.extend(_f('SW-02','FAIL' if f['verdict']=='FAIL' else 'NEEDS REVIEW',f"{f['rule']}: {f['observed']}") for f in F if f['verdict']!='PASS' and not (successor and f['rule']=='SND-10' and f['verdict']=='NEEDS REVIEW'))
    E.extend(_f('SW-03','NEEDS REVIEW',f"{u['id']}: {u['reason']}") for u in R['unresolved'])
    if successor:
        # It is the *registration* of the exact routed obligation that passes,
        # not the subjective quality of the sound itself.
        from rendered import finding
        q=finding('SW-04','PASS','Exact mandatory independent SML-02 listening scope and successor registered; no listening judgment made','Current exact source/PCM listening handoff only',entity='all',units=[c.id],unit='registered listening scope',kind='measured',source='independent current source and PCM scope',checker=('finish/sound_worker.py',RULES),listening_successor=successor)
        E.append(q)
    else:E.append(_f('SW-04','NEEDS REVIEW','original procedural effects require independent listening, acoustic/voice and picture review; exact independent successor not established'))
    return E

def gate(c):
    try:
        from finish import local_audio_scope as LA
        LA.report_read_scope(c)
        snap=_snapshot(c);S,R,P,M=from_inputs(snap,production=True);base=Path(c.file).resolve().parent;got=json.loads(steady(c.file));refs={}
        for k,x in S.items():
            b=steady(base/(k+'.wav'));need(b==wav_bytes(x),'changed/mismatched actual '+k+' PCM');refs[k]=dict(path=k+'.wav',sha256=sha(b),pcm_sha256=sha(x.astype('<i2').tobytes()))
        bundle=dict(format='soundtrack-1',mix={k:v for k,v in refs['mix'].items() if k!='pcm_sha256'},files=[dict(rate=r,path='mix.wav',sha256=refs['mix']['sha256']) for r in P['rates']]);need(steady(base/'soundtrack.json')==enc(bundle),'stale soundtrack bundle');R['stems']=refs;R['soundtrack_sha256']=sha(enc(bundle));F=ST.check(bundle,P,M,base,R['motion_sha256'],verified_stems=S,native_exact=True);R['soundtrack_findings']=[dict(rule=f['rule'],verdict=f['verdict'],entity=f.get('entity'),observed=f['observed']) for f in F];R['status']='FAIL' if any(f['verdict']=='FAIL' for f in F) else 'NEEDS REVIEW';need(enc(R)==enc(got),'report differs from independent source/PCM replay')
        return worker_findings(c,R,P,F)
    except Exception as x:return [_f('SW-01','FAIL',str(x)[:500])]
# Rule registry mirrors actual callbacks. Technical PCM/replay equality does
# not establish acoustic quality; the independent listening gate is separate.
def _registry(id,purpose,unit,tolerance,checker,controls,faults,severity='blocking'):
    return dict(id=id,family='sound-worker',purpose=purpose,applies_to=['studio','sound-cue'],inputs=['sound-plan-2','motion-3','shots-1','audio-intent-1','sound-worker-report-1','soundtrack-1','PCM'],unit=unit,tolerance=tolerance,tolerance_source='exact worker/source/event replay; separate independent listening',department='sound',severity=severity,checker='finish/sound_worker.py:'+checker,controls=controls,faults=faults)
REGISTRY=[
    _registry('SWP-01','exact registered intermediate PCM stem independently rederived from source/event inputs','stem','byte equality','pcm_gate',['sound_worker_registry:test_pcm_callback_match'],['sound_worker_registry:test_pcm_callback_mismatch']),
    _registry('SW-01','exact source/event worker report, three stems and soundtrack bundle independently replayed','report','byte and metadata equality','gate',['sound_worker_registry:test_report_callback_match','narration_cut_sound:test_worker_exact_aligned_cut_entry','procedural_sound_source:test_actual_two_source_controls'],['procedural_sound_source:test_explicit_unknown_and_missing_foreign_refused_before_compute','narration_cut_sound:test_worker_refuses_shifted_or_cross_cut_before_audio','sound_worker_registry:test_report_callback_mismatch','f8_sound_worker:test_forged_cue','f8_sound_worker:test_stale_plan','f8_sound_worker:test_standalone_build_retired']),
    _registry('SW-02','propagate every nonpassing soundtrack finding, except exact duplicate SND-10 handoff; never downgrade FAIL','soundtrack finding','exact verdict retention except separately registered duplicate','worker_findings',['sound_worker_registry:test_soundtrack_review_preserved','sound_worker_registry:test_exact_registered_successor_handoff'],['sound_worker_registry:test_soundtrack_fail_preserved','sound_worker_registry:test_exact_registered_successor_handoff']),
    _registry('SW-03','every unresolved effect/voice input explicitly requires review','unresolved input','no unresolved disposition is PASS','worker_findings',['sound_worker_registry:test_unresolved_report_review'],['sound_worker_registry:test_unresolved_report_review','f8_sound_worker:test_missing_voice']),
    _registry('SW-04','verify exact mandatory independent listening successor registration, not hearing quality','registered listening scope','exact scope or REVIEW, no audible judgment','worker_findings',['sound_worker_registry:test_report_callback_match','sound_worker_registry:test_exact_registered_successor_handoff'],['sound_worker_registry:test_unresolved_report_review','sound_worker_registry:test_exact_registered_successor_handoff'],severity='review'),
]
