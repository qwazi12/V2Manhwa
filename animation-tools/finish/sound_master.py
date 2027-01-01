"""Read-only sound master packaging. Existing approved PCM is linked, never
regenerated, copied, resampled, encoded, or automatically ducked. No FFmpeg.

The sound worker's same-stage soundtrack-1 is a diagnostic descriptor. This
new typed sound-master-1 joins its actual registered mix/effects/voice artifacts,
source event plan, native clock, original narration and exact listening review.
The existing soundtrack-1 remains at its original path: no ../ escape or
pretending a new descriptor's relative WAVs exist beside it.
"""
import hashlib,io,json,math,stat,sys,wave
from fractions import Fraction
from pathlib import Path
import numpy as np
ROOT=Path(__file__).resolve().parent.parent
for d in ('.','studio','gates','narration','grey3d','finish'):
    if str(ROOT/d) not in sys.path:sys.path.insert(0,str(ROOT/d))
from rendered import steady,finding
from motion3_clock import MotionClock
from manifest import Manifest,gates_for,record_fingerprint,dependency_refs,_stable_source_sha
import align as AL
from finish import narrator_inputs as NI
FORMAT='sound-master-1'; RULES=VERSION='sound-master-9'; LISTEN_RULES='sound-master-listening-9'; RATE=48000; MAX_N=RATE*900
BASE={'motion':'motion','shots':'shot-plan','sound_plan':'sound-plan','report':'sound-worker-report','effects':'sound-worker-pcm','voice':'sound-worker-pcm','mix':'sound-worker-pcm','soundtrack':'soundtrack','audio_intent':'audio-intent'}
NARR={'narration':'narration'}|{'narration_'+k:v for k,v in NI.KINDS.items()}
class Refused(ValueError):pass

def need(ok,msg):
    if not ok:raise Refused(msg)
def sha(b):return hashlib.sha256(b).hexdigest()
def enc(o):return json.dumps(o,sort_keys=True,separators=(',',':'),allow_nan=False).encode()
def at(t):
    v=Fraction(t)*RATE;need(v.denominator==1,'not exact 48k sample');return v.numerator
def pin(i,a):return dict(id=i,version=a['version'],fingerprint=a['fingerprint'] if 'fingerprint' in a else a['fp'],sha256=a['sha256'])
def read(path,expected,limit=MAX_N*4+1024*1024):
    p=Path(path);s=p.lstat();need(stat.S_ISREG(s.st_mode) and not p.is_symlink() and s.st_size<=limit,'unsafe/missing/oversized local input');b=steady(p);need(sha(b)==expected,'input bytes changed '+p.name);return b

def security_closure(m,ids):
    """Independent full byte/record/guard security closure. This is not a
    typed data-parent selector, and never supplies missing audio roles.
    Stream hashes (possibly large existing media), refuse cycles and stale
    direct or indirect guards before any independent audio/codec work.
    """
    A=m.d['artifacts'];seen={};active=set()
    def walk(i):
        need(i not in active,'cycle in sound security closure '+i)
        if i in seen:return
        a=A[i];need(a.get('id')==i and record_fingerprint(a)==a['fp'],'invalid current artifact/guard fingerprint '+i)
        real,h,_=_stable_source_sha(Path(m.root).resolve()/a['path']);need(h==a['sha256'],'registered source/guard bytes changed '+i)
        active.add(i)
        for r in dependency_refs(a):
            q=A.get(r['id']) or {};need(all(q.get(k)==r[k] for k in ('version','fp','sha256')),'stale selected/guard dependency '+r['id'])
            walk(r['id'])
        active.remove(i)
        seen[i]=dict(id=i,kind=a['kind'],version=a['version'],fp=a['fp'],sha256=h,path=real,parents=a['parents'],guard_parents=a.get('guard_parents',[]),draft=a.get('draft',False))
    for i in ids:walk(i)
    current=Manifest(m.path,project=m.project,trust=m.trust)
    need(all(current.d['artifacts'].get(i)==A[i] for i in seen),'current sound security manifest closure changed')
    return seen

def snapshot_guard_refs(snapshot):
    """A selected role snapshot may cite guard-only refs not in its data
    input set. Validate these references and any overlapping live rows, but
    the ordinary runner and live gate must verify the full omitted closure.
    """
    for i,a in snapshot.items():
        d=dict(parents=a.get('parents',[]),guard_parents=a.get('guard_parents',[]),draft=a.get('draft',False))
        for p in dependency_refs(d):
            if p['id'] in snapshot:
                q=snapshot[p['id']]
                need(all(p[k]==q[v] for k,v in (('version','version'),('sha256','sha256'),('fp','fingerprint'))),'stale selected/guard snapshot reference '+p['id'])

def pcm(b,N,mono=False):
    """Existing WAV decode by standard PCM reader; no codec process."""
    need(AL.wav_duration(b)==Fraction(N,RATE),'WAV header/length differs from exact sample clock')
    with wave.open(io.BytesIO(b),'rb') as w:
        need(w.getframerate()==RATE and w.getsampwidth()==2 and w.getnframes()==N and w.getnchannels() in ((1,2) if mono else (2,)),'source must be exact uncompressed PCM16 48k')
        a=np.frombuffer(w.readframes(N),'<i2').reshape(N,w.getnchannels());return np.repeat(a,2,axis=1) if a.shape[1]==1 else a

def report_scope(M,P,R,A):
    """Independent exact event/slot identity and sample ownership. No signal
    synthesis or inferred acoustic events."""
    C=MotionClock.from_motion(M);N=at(C.duration);need(0<N<=MAX_N,'bounded PCM clock exceeded')
    need(P['format']=='sound-plan-2' and P['sample_rate']==RATE and P['rates']==[24,48,60] and P['seconds_exact']==[C.duration.numerator,C.duration.denominator],'sound plan clock/rates differ')
    need(R['format']=='sound-worker-report-1' and R['status']=='NEEDS REVIEW' and R.get('authority')=='DRAFT_PROCEDURAL_EFFECTS_NO_MUSIC_NO_SPEECH_GENERATION_NO_RELEASE' and R['unresolved']==[] and R.get('plan_sha256')==sha(enc(P)) and R.get('motion_sha256')==P['motion']['sha256'],'sound report incomplete/failed/foreign')
    need(R['samples_per_channel']==N and R['sample_rate']==RATE and R['channels']==2 and R['rates']==[24,48,60] and R['unheard']==P['unheard'],'report clock or unheard dispositions differ')
    F=R.get('soundtrack_findings',[]);need(F and not any(f.get('verdict')=='FAIL' for f in F),'soundtrack technical evidence missing or failed')
    for rule in ('SND-01','SND-02','SND-07','SND-09'):
        for r in (24,48,60):need(any(f.get('rule')==rule and f.get('verdict')=='PASS' and f'[{r}]' in f.get('observed','') for f in F),'missing actual soundtrack technical evidence '+rule+' at '+str(r))
    need(any(f.get('rule')=='SND-03' and f.get('verdict')=='PASS' for f in F),'missing exact native cue evidence')
    from finish import local_audio_scope as LA
    try:has_voice=LA.voice_required(A,samples=N)
    except ValueError as e:raise Refused(str(e)) from e
    from finish import mix_requirements as MIX
    req=MIX.declared(A.get('mix_requirements'),C)
    need(P.get('mix_requirements')==req,'sound master authored mix requirements differ from exact audio intent')
    loud,silences=MIX.plan_fields(req,C,None,P['cues'],P['slots'])
    need(P.get('loudness')==loud and P.get('silences',[])==silences,'sound master authored targets/silences differ from exact intent')
    slots=[];end=0
    for s in P['slots']:
        a,b=(at(C.time(i)) for i in s['i']);need(0<=a<b<=N and a>=end and s['kind']=='narration','overlapping/foreign dialogue/voice slot');end=b;slots.append(dict(id=s['id'],kind=s['kind'],samples=[a,b]))
    need(R['voice_slots']==slots and bool(slots)==has_voice,'report voice intent or exact slots differ')
    cues=[];causes=set();ids=set();need(len(P['cues'])==len(R['cues']),'cue disposition incomplete')
    for c,z in zip(P['cues'],R['cues']):
        cause=c['cause'];k=(cause['type'],cause['id']);need(c['id'] not in ids and k not in causes,'duplicate cue/cause');ids.add(c['id']);causes.add(k)
        i=C.sample_i(c['i']);a=at(C.time(i));need(c['t_exact']==[C.time(i).numerator,C.time(i).denominator] and cause['i']==i and c['event']==cause['id'],'cue not on exact native cause')
        b=at(C.time(c['bed_i'][1])) if c.get('bed_i') else a+math.ceil(Fraction(str(c['source']['seconds_min']))*RATE)
        need(0<=a<b<=N and z['id']==c['id'] and z['kind']==c['kind'] and z['cause']==cause and z['requested_samples']==z['samples']==[a,b] and z['status']=='PROPOSED_PROCEDURAL' and z['mix']=='INCLUDED_DRAFT' and z['asset_offset_samples']==0,'missing/shifted/suppressed or unapproved cue')
        need(isinstance(z.get('asset_pcm_sha256'),str) and len(z['asset_pcm_sha256'])==64 and all(x in '0123456789abcdef' for x in z['asset_pcm_sha256']),'cue lacks exact PCM identity')
        need(not any(a<s['samples'][1] and b>s['samples'][0] for s in slots),'cue overlaps protected narration; no automatic ducking')
        # Exact native cause still exists, even if report is copied from a prior plan.
        if cause['type']=='contact':need(any(x['id']==cause['id'] and x['i']['acquire']==i for x in M.get('contacts',[])),'contact cause absent or moved')
        elif cause['type']=='event':need(any(x['id']==cause['id'] and x['i'][1 if x['kind']=='fall' else 0]==i for x in M.get('events',[])),'native event absent or moved')
        elif cause['type']=='wind':need(bool(P.get('wind_binding')) and bool(c.get('bed_i')),'canonical field absent')
        else:raise Refused('unsupported sound cause '+str(cause['type']))
        cues.append(dict(id=c['id'],cause=cause,samples=[a,b],asset_pcm_sha256=z['asset_pcm_sha256']))
    return N,slots,cues

def pcm_hash(x):
    h=hashlib.sha256()
    for a in range(0,len(x),RATE*5):h.update(x[a:a+RATE*5].astype('<i2',copy=False).tobytes())
    return h.hexdigest()

def pcm_evidence(N,slots,cues,E,V,Y,original=None):
    """Read-only exact sample-level verification, bounded 5-second chunks.
    No synthesis, normalization or multi-minute temporary float buffers."""
    for k,x in [('effects',E),('voice',V),('mix',Y)]:need(x.dtype==np.dtype('<i2') and x.shape==(N,2),'wrong exact PCM buffer '+k)
    if slots:need(original is not None and original.shape==(N,2) and original.dtype==np.dtype('<i2'),'missing original user-supplied PCM')
    else:need(original is None,'unexpected voice in wordless film')
    peak=0;protected_samples=0
    for off in range(0,N,RATE*5):
        b=min(N,off+RATE*5);e,v,y=E[off:b],V[off:b],Y[off:b];expected=v.astype(np.int32)+e.astype(np.int32)
        need(np.max(np.abs(expected))<32767 and np.array_equal(expected,y),'mix is not exact unclipped original voice + causal effects')
        need(np.max(np.abs(e.astype(np.int32)))<32767 and np.max(np.abs(v.astype(np.int32)))<32767,'source stem clips');peak=max(peak,int(np.max(np.abs(expected))))
        allow=np.zeros(b-off,bool);protected=np.zeros(b-off,bool)
        for c in cues:
            a_,b_=c['samples'];a1,b1=max(off,a_),min(b,b_)
            if a1<b1:allow[a1-off:b1-off]=True
        for s in slots:
            a_,b_=s['samples'];a1,b1=max(off,a_),min(b,b_)
            if a1<b1:protected[a1-off:b1-off]=True
        need(not np.any(e[~allow]),'phantom effect outside exact authored cue windows');need(not np.any(e[protected]),'effect changed protected narration');need(not np.any(v[~protected]),'voice outside exact authorized narration slots');protected_samples+=int(np.count_nonzero(protected))
        if original is not None:need(np.array_equal(v,original[off:b]),'voice stem differs from original user-supplied PCM')
    isolated=0
    for c in cues:
        a,b=c['samples'];need(bool(np.any(E[a:b])),'silent/missing scheduled effect '+c['id']);over=any(x is not c and a<x['samples'][1] and b>x['samples'][0] for x in cues)
        if not over:
            need(np.array_equal(E[a:b,0],E[a:b,1]) and pcm_hash(E[a:b,0])==c['asset_pcm_sha256'],'isolated cue PCM differs from exact source asset');isolated+=1
    return dict(samples_per_channel=N,isolated_cue_assets=isolated,overlap_cue_assets=len(cues)-isolated,pcm_sha256={k:pcm_hash(x) for k,x in [('effects',E),('voice',V),('mix',Y)]},peak=peak,protected_samples=protected_samples)

def _narration(D,B,refs,M,P,R,N,slots):
    """Rebind original archive text/word timing/audio. No generated dialogue or
    forced alignment/voice synthesis; existing authorized exact timings only."""
    if not slots:need(R.get('source_voice') is None and not set(NARR)&set(D),'foreign narration in wordless intent');return None,None
    need(set(NARR)<=set(refs) and (set(NARR)-{'narration'})<=set(B) and 'narration' in D,'missing original narration records');Q=D['narration'];need(Q.get('format')=='narration-set-1','wrong narrator set')
    keys=('text','audio','words','scope','plan'); hashes={k:refs['narration_'+k]['sha256'] for k in keys};need(all(Q[k]==hashes[k] for k in keys),'stale original narrator parent')
    aligned=AL.align(*(B['narration_'+k] for k in keys),hashes,M['hz']);need(aligned['duration']==P['seconds_exact'],'archived narration clock differs')
    from finish import shot_plan as SH
    try:SH.verify_sound_narration(D['shots'],P,aligned,SH.MotionClock.from_motion(M))
    except (ValueError,TypeError,KeyError,AttributeError,ArithmeticError) as x:raise Refused(str(x)) from x
    voice=dict(set=refs['narration']['id'],source_audio=refs['narration_audio']['id'],sha256=hashes['audio'],aligned_sha256=sha(enc(aligned)));need(voice==R['source_voice'],'report source narrator differs from exact archive')
    return pcm(B['narration_audio'],N,mono=True),voice

def assemble(D,B,refs,paths):
    """Pure metadata descriptor + readback from already existing exact WAVs.
    `D` JSON roles; `B` exact role bytes; no output creation."""
    M,P,R,A=(D[k] for k in ('motion','sound_plan','report','audio_intent'));N,slots,cues=report_scope(M,P,R,A)
    need(D['shots']['format']=='shots-1' and P['motion']['sha256']==refs['motion']['sha256'] and R['input_sha256'].get(refs['sound_plan']['id'])==refs['sound_plan']['sha256'] and R['input_sha256'].get(refs['shots']['id'])==refs['shots']['sha256'] and R['input_sha256'].get(refs['audio_intent']['id'])==refs['audio_intent']['sha256'],'sound report source clock/intent lineage differs')
    # Exactly same already generated and independently checked descriptor.
    S=D['soundtrack'];st=R['stems'];need(S['format']=='soundtrack-1' and R['soundtrack_sha256']==refs['soundtrack']['sha256'],'foreign soundtrack descriptor')
    need(S['mix']==dict(path='mix.wav',sha256=refs['mix']['sha256']) and S['files']==[dict(rate=r,path='mix.wav',sha256=refs['mix']['sha256']) for r in (24,48,60)],'delivery rates do not reference same exact mix')
    base=Path(paths['soundtrack']).resolve().parent
    need(Path(paths['report']).resolve().parent==base,'sound report and original soundtrack not same registered package')
    arrays={}
    for k in ('effects','voice','mix'):
        need(Path(paths[k]).resolve()==base/(k+'.wav') and st[k]['path']==k+'.wav' and st[k]['sha256']==refs[k]['sha256'],'registered stem path or bytes differ '+k);arrays[k]=pcm(B[k],N);need(pcm_hash(arrays[k])==st[k]['pcm_sha256'],'actual source PCM hash differs '+k)
    original,voice=_narration(D,B,refs,M,P,R,N,slots);e=pcm_evidence(N,slots,cues,arrays['effects'],arrays['voice'],arrays['mix'],original)
    from finish import local_audio_scope as LA
    return dict(format=FORMAT,version=VERSION,authority='EXACT_EXISTING_SOUND_MASTER_INPUT_ONLY_NO_FILM_OR_RELEASE',roles=refs,soundtrack_ref=refs['soundtrack'],soundtrack=S,clock=dict(sample_rate=RATE,channels=2,samples_per_channel=N,rates=[24,48,60],seconds_exact=P['seconds_exact']),source_voice=voice,cue_scope=cues,voice_slots=slots,pcm=e,**({'local_audio_scope':LA.marker(A),'global_mix_authorized':False} if LA.local(A) else {}))

def from_snapshot(snapshot,ids):
    """Read exact provided source-role snapshots; does not sign/approve."""
    need(set(ids)==set(BASE) or set(ids)==set(BASE)|set(NARR),'missing or extra sound master roles');need(len(set(ids.values()))==len(ids),'aliased sound role IDs')
    snapshot_guard_refs(snapshot)
    refs={};D={};B={};paths={}
    for k,i in ids.items():
        a=snapshot.get(i) or {};kind=(BASE|NARR)[k]
        from finish import local_audio_scope as LA
        need(kind is None or a.get('kind')==kind or (k=='audio_intent' and a.get('kind') in LA.KINDS and not a.get('draft')),'wrong typed role '+k);need(a.get('kind') is not None,'missing source role '+k)
        paths[k]=a['path'];refs[k]=pin(i,a);B[k]=read(a['path'],a['sha256']);
        if k not in ('effects','voice','mix','narration_text','narration_audio'):D[k]=json.loads(B[k])
    # Exact role and independently registered same-generation siblings. Code
    # closure may be direct runner input, but can never serve as voice or SFX.
    need(all(snapshot[i]['kind']=='code' for i in set(snapshot)-set(ids.values())),'unexpected non-code input')
    for i in set(snapshot)-set(ids.values()):read(snapshot[i]['path'],snapshot[i]['sha256'])
    R=D['report'];p=snapshot[ids['report']]['parents'];parents={x['id']:x for x in p};need(len(parents)==len(p),'duplicate report source parents');direct_hashes={i:x['sha256'] for i,x in parents.items()};guard_refs={x['id']:x for x in snapshot[ids['report']].get('guard_parents',[])};omitted={x['id']:x for x in snapshot[ids['sound_plan']]['parents'] if x['id'] not in direct_hashes};need(all(guard_refs.get(i)==v for i,v in omitted.items()) and R['input_sha256']==(direct_hashes|{i:v['sha256'] for i,v in omitted.items()}),'report source snapshots differ')
    for k in ('motion','shots','sound_plan','audio_intent'):
        i=ids[k];need(i in parents and all(parents[i][x]==snapshot[i][y] for x,y in [('sha256','sha256'),('version','version'),('fp','fingerprint')]),'report source parent stale '+k)
    for k in ('effects','voice','mix','soundtrack'):
        need(enc(snapshot[ids[k]]['parents'])==enc(p) and enc(snapshot[ids[k]].get('guard_parents',[]))==enc(snapshot[ids['report']].get('guard_parents',[])),'stem/descriptor has different selected/guard source generation '+k)
    if 'narration' in ids:
        i=ids['narration'];need(i in parents and all(parents[i][x]==snapshot[i][y] for x,y in [('sha256','sha256'),('version','version'),('fp','fingerprint')]),'report narrator set stale')
        Q={x['id']:x for x in snapshot[i]['parents']};roles=NI.select(D['narration'],snapshot[i]['parents'],snapshot,set(ids.values()),need=need);need(all(ids['narration_'+k]==v for k,v in roles.items()),'narrator set direct exact source role differs')
        for k in NARR:
            i=ids[k];need(i in parents and all(parents[i][x]==snapshot[i][y] for x,y in [('sha256','sha256'),('version','version'),('fp','fingerprint')]),'report narrator source stale '+k)
            if k!='narration':need(all(Q[i][x]==snapshot[i][y] for x,y in [('sha256','sha256'),('version','version'),('fp','fingerprint')]),'narrator archive parent stale '+k)
    from finish import local_audio_scope as LA
    if snapshot[ids['audio_intent']]['kind'] in LA.KINDS:
        need(LA.kind_for(D['audio_intent'])==snapshot[ids['audio_intent']]['kind'] and 'narration' not in ids and D['shots'].get('local_audio_scope')==LA.marker(D['audio_intent']) and D['shots']['registered']['roles']['intent']==refs['audio_intent'],'exact local effects-only master source scope differs')
    else:need(not LA.local(D['audio_intent']),'local audio scope cannot alias ordinary audio intent')
    return assemble(D,B,refs,paths)

def _snap(m,i):
    a=m.d['artifacts'][i];return dict(kind=a['kind'],path=str(m.file(i).resolve()),sha256=a['sha256'],version=a['version'],fingerprint=a['fp'],parents=a['parents'],guard_parents=a.get('guard_parents',[]),draft=a.get('draft',False))
def _f(rule,v,msg,D=None):
    """Typed scope without allocating one object per PCM sample. Inclusive
    compact units cover every exact sample per channel; explicit half-open
    scope and channel count are included in the signed finding identity."""
    rv=LISTEN_RULES if rule.startswith('SML-') else RULES
    if D is None:
        return finding(rule,v,msg,'exact existing causal source, PCM and independent listening; no fabricated sound',entity='all',units=(),required=('valid exact scope',),unit='stereo samples per channel',kind='measured',source='registered existing sound scope could not be verified',checker=('finish/sound_master.py',rv),at='invalid-scope')
    N=D['clock']['samples_per_channel'];need(type(N) is int and 0<N<=MAX_N,'invalid measured sample clock');scope=dict(sample_scope=[0,N],sample_rate=RATE,channels=2,pcm_sha256=D['pcm']['pcm_sha256'],cue_scope_sha256=sha(enc(D['cue_scope'])),voice_slots_sha256=sha(enc(D['voice_slots'])),source_roles_sha256=sha(enc(D.get('roles',{}))))
    K='proxy' if rule=='SML-02' else 'measured';source='complete actual registered PCM scope measured; independent human listening not performed' if K=='proxy' else 'current exact registered PCM, cue and original source readback'
    f=finding(rule,v,msg,'exact existing causal source, PCM and independent listening; no fabricated sound',entity='all',units=((0,N-1),),unit='stereo samples per channel (inclusive range)',kind=K,source=source,checker=('finish/sound_master.py',rv),at=f'samples:0:{N}',**scope);f['units']=[[0,N-1]];return f


def _listening_ids(m,report_id):
    A=m.d['artifacts'];a=A[report_id];security_closure(m,[report_id]);need(a['kind']=='sound-worker-report','wrong report kind');R=json.loads(read(m.file(report_id),a['sha256']));base=Path(m.file(report_id)).resolve().parent;ids={'report':report_id}
    for k,kind,filename,h in [(x,'sound-worker-pcm',x+'.wav',R['stems'][x]['sha256']) for x in ('effects','voice','mix')]+[('soundtrack','soundtrack','soundtrack.json',R['soundtrack_sha256'])]:
        got=[i for i,v in A.items() if v['kind']==kind and v['sha256']==h and Path(m.file(i)).resolve()==base/filename and enc(v['parents'])==enc(a['parents']) and enc(v.get('guard_parents',[]))==enc(a.get('guard_parents',[]))];need(len(got)==1,'missing/ambiguous registered sibling '+k);ids[k]=got[0]
    par={x['id']:x for x in a['parents']}
    for i,p in par.items():
        v=A[i];need(all(v[x]==p[x] for x in ('sha256','fp','version')),'stale report source snapshot');read(m.file(i),v['sha256'])
    # Reverify exact source/cue completeness independently at the current
    # registered report boundary, before listening or master PCM readback.
    from finish import procedural_sound_source as PS,sound_worker as SW
    from types import SimpleNamespace
    snap_full=SW._snapshot(SimpleNamespace(m=m,id=report_id))
    PS.verify_worker_report(snap_full,R)
    fmt={'motion':'motion-3','shots':'shots-1','sound_plan':'sound-plan-2','audio_intent':'audio-intent-1','narration':'narration-set-1'}
    for k,f in fmt.items():
        got=[]
        for i,p in par.items():
            v=A[i];need(all(v[x]==p[x] for x in ('sha256','fp','version')),'stale report input')
            if m.file(i).suffix=='.json':
                d=json.loads(read(m.file(i),v['sha256']));
                from finish import local_audio_scope as LA
                if isinstance(d,dict) and (d.get('format')==f or (k=='audio_intent' and v['kind'] in LA.KINDS and LA.kind_for(d)==v['kind'])):got.append(i)
        need(len(got)==1 or k=='narration' and not got,'missing/ambiguous report source '+k)
        if got:ids[k]=got[0]
    if 'narration' in ids:
        Q=json.loads(read(m.file(ids['narration']),A[ids['narration']]['sha256']));parents=A[ids['narration']]['parents']
        roles=NI.select(Q,parents,A,par,need=need);ids.update({'narration_'+k:i for k,i in roles.items()})
    security_closure(m,ids.values());snap={i:_snap(m,i) for i in ids.values()};return ids,snap

def listening_scope(m,report_id):
    """Re-derive exact current report/PCM scope, without a listening judgment."""
    ids,snap=_listening_ids(m,report_id);D=from_snapshot(snap,ids)
    if ids:security_closure(m,ids.values())
    return ids,D

def listening_rows(D):
    N=D['clock']['samples_per_channel'];return [_f('SML-01','PASS',f"Exact current registered sound sources and three PCM stems, {N} samples/channel, digest {D['pcm']['pcm_sha256']['mix']}",D),_f('SML-02','NEEDS REVIEW',f"Review full exact half-open stereo samples [0,{N}) at 48k; {len(D['cue_scope'])} exact cue dispositions {sha(enc(D['cue_scope']))}, voice slots {sha(enc(D['voice_slots']))}; mix/effects/voice identities {D['pcm']['pcm_sha256']}; independent listening and semantic synchronization, not automatic approval",D)]

def listening_gate(c):
    """Exact scoped independent listening obligation; no claimed audition."""
    try:
        from finish import local_audio_scope as LA
        LA.report_read_scope(c)
        ids,D=listening_scope(c.m,c.id);return listening_rows(D)
    except Exception as e:return [_f('SML-01','FAIL',str(e)[:500])]

def independent_resolution(m,rid,rv,rows,measurement_rule,review_rule):
    """Require exact current canonical listening gate and one enrolled
    reviewer distinct in both principal and signing key from source owner.
    Generic reviewer-role resolution may include owners; it is insufficient.
    Rows must come from a live independent replay/witness at the caller.
    """
    import signer as SG
    from manifest import reviewable
    stamp=SG.stamp(m.trust)
    need(m.source_ok(),'current exact source owner approval required')
    source=m.d['source'];owner=source.get('by');owner_key=source.get('key_id')
    need(owner and owner_key,'missing exact source owner identity')
    a=m.d['artifacts'][rid];v=m.verdict(rid,'listening',rv)
    need(v and v['verdict']=='NEEDS REVIEW' and enc(rows)==enc(v['evidence']) and
         [(x['rule'],x['verdict']) for x in rows]==[(measurement_rule,'PASS'),(review_rule,'NEEDS REVIEW')], 'current complete independent listening scope missing')
    e=rows[1];need(reviewable(e) and not e.get('legacy'),'exact reviewable listening finding missing')
    roles=json.loads((m.trust/'roles.json').read_text())
    ok=[]
    for r in m.d['resolutions']:
        if (r['artifact'],r['gate'],r['version'],r['fp'],r['rule_version'],r['finding'])!=(rid,'listening',a['version'],a['fp'],rv,e['finding']):continue
        if roles.get(r['by'])!='reviewer' or r['by']==owner or r['key_id']==owner_key:continue
        if m._signed(r,'reviewer',action='resolve',i=rid,gate='listening',rule_version=rv,finding=e['finding'],decision='resolved',evidence=dict(reason=r.get('reason'),evidence=r.get('evidence')))=='':
            ok.append(dict(signer=r['by'],event=r['event'],finding=r['finding'],key_id=r['key_id']))
    need(len(ok)==1,'one actual independent reviewer distinct from source owner principal and key required')
    current=Manifest(m.path,project=m.project,trust=m.trust)
    need(current.d==m.d and current.source_ok() and SG.stamp(m.trust)==stamp,'source owner, review or trust changed during listening verification')
    return ok[0]

def independent_listening(m,rid,D):
    """Canonical rederivation (not reliance on a recorded witness alone).
    D has already been replayed from exact current report and PCM."""
    import gateset as GS
    from manifest import finding_id
    a=m.d['artifacts'][rid];route=GS.routed(a['kind'],'listening')
    need(route and route[0] is listening_gate,'current independent listening route missing')
    files=route[1];need('finish/sound_master.py' in files,'listening route lacks exact checker')
    rows=GS.shaped(listening_rows(D),dict(artifact=rid,version=a['version'],fingerprint=a['fp'],sha256=a['sha256']),files[0],LISTEN_RULES,allowed_checkers=files,verified_transforms={})
    for x in rows:
        if x['verdict'] in ('FAIL','NEEDS REVIEW'):x['finding']=finding_id(x)
    v=m.verdict(rid,'listening',LISTEN_RULES)
    need(v and v.get('tool')==f'listening@{GS.ident(files)}','current exact listening checker missing/stale')
    return independent_resolution(m,rid,LISTEN_RULES,rows,'SML-01','SML-02')

def master_findings(m,policy,id):
    """Read current registered exact parents and approvals; independently
    rederive package, PCM and source voice. Internal master, never final film."""
    try:
        from finish import local_audio_scope as LA
        A=m.d['artifacts'];need(not any(A[r['id']]['kind'] in LA.KINDS for r in A[id]['parents']),'scene-local effects-only package requires distinct signed master role, not global sound-master')
        need(m.source_ok(),'source permission missing');before=security_closure(m,[id]);a=A[id];need(a['kind']=='sound-master','wrong sound master kind');G=json.loads(read(m.file(id),a['sha256']));ids={k:v['id'] for k,v in G['roles'].items()};par={p['id']:p for p in a['parents']};need(set(ids.values())<=set(par),'missing exact direct registered roles');need(all(m.d['artifacts'][i]['kind']=='code' for i in set(par)-set(ids.values())),'foreign non-code parent')
        for i,p in par.items():need(all(m.d['artifacts'][i][x]==p[x] for x in ('sha256','fp','version')),'stale sound master parent')
        # Explicit actual listening gate must be wired and current, not a generic
        # owner approval or a report string claiming someone listened.
        q=m.d['artifacts'][ids['report']];need(gates_for(policy,q['kind'])[0].get('listening')==LISTEN_RULES,'exact independent listening gate missing/stale')
        for r in dependency_refs(a):need(not m.problems([r['id']],policy),'blocked/unapproved sound master selected or guard input '+r['id'])
        actual,_=_listening_ids(m,ids['report']);need(actual==ids,'master does not name exact independently rederived source report roles')
        D=from_snapshot({i:_snap(m,i) for i in par},ids);need(enc(D)==enc(G),'sound master not exact current source/PCM replay');independent_listening(m,ids['report'],D);need(security_closure(m,[id])==before and m.source_ok(),'sound master sources/guards or source approval changed during replay');need(not m.problems([r['id'] for r in dependency_refs(a)],policy),'sound master selected/guard approval changed during replay');return [_f('SM-01','PASS',f"{D['clock']['samples_per_channel']} exact approved samples/channel at 48k, {len(D['cue_scope'])} causal cues and exact original voice/master lineage; internal only",D)]
    except Exception as e:return [_f('SM-01','FAIL',str(e)[:500])]

def gate(c):
    import policy as PL
    return master_findings(c.m,PL.POLICY,c.id)

REGISTRY=[dict(id='SM-01',family='sound-master',purpose='exact registered existing PCM, source cues and original narration after independent approval',applies_to=['studio'],inputs=['sound-master-1','sound-plan-2','sound-worker-report-1','soundtrack-1','motion-3'],unit='master',tolerance='exact source clock and PCM identity',tolerance_source='internal lossless master contract',department='sound',severity='blocking',checker='finish/sound_master.py:master_findings',controls=['sound_master:test_wordless_exact_control','sound_master:test_mock_descriptor_identity','sound_master:test_exact_authored_mix_requirements_metadata'],faults=['sound_master:test_exact_authored_mix_requirements_metadata','sound_master:test_unresolved_and_clock_faults','sound_master:test_missing_phantom_and_clipping_buffers','sound_master:test_unapproved_gate_no_pass']),dict(id='SML-01',family='sound-master',purpose='exact current existing sound stems and complete cue scope before listening',applies_to=['studio'],inputs=['sound-worker-report-1','soundtrack-1','PCM'],unit='listening scope',tolerance='exact sample/byte identity',tolerance_source='internal sound master contract',department='sound',severity='blocking',checker='finish/sound_master.py:listening_gate',controls=['sound_master:test_original_voice_exact_control'],faults=['sound_master:test_wordless_and_speech_overlap','sound_master:test_unresolved_and_clock_faults']),dict(id='SML-02',family='sound-master',purpose='independent full listening evidence for exact source PCM and cue scope',applies_to=['studio'],inputs=['sound-worker-report-1','soundtrack-1','PCM'],unit='listening scope',tolerance='signed exact scope',tolerance_source='independent reviewer requirement',department='sound',severity='review',checker='finish/sound_master.py:listening_rows',controls=['sound_master:test_listening_review_only','sound_master:test_independent_listening_signed_identity'],faults=['sound_master:test_listening_unresolved_fail','sound_master:test_independent_listening_signed_identity'])]

if __name__=='__main__':
    try:
        argv=sys.argv[1:];need(len(argv)>=12 and argv[0]=='build','python finish/sound_master.py build INPUTS OUTPUT role=id ...');snap=json.loads(Path(argv[1]).read_text());out=Path(argv[2]);need(out.suffix=='.json' and not out.exists(),'fresh metadata output required');ids={}
        for x in argv[3:]:
            k,sep,i=x.partition('=');need(sep and k not in ids and i,'bad role');ids[k]=i
        out.write_bytes(enc(from_snapshot(snap,ids)));print('metadata-only sound master written; existing PCM not copied or generated')
    except Exception as e:print('REFUSED:',e);sys.exit(2)
