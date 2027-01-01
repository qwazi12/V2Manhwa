"""SOUNDTRACK GATE. The sounds the plan asks for against the sound that is really in every delivered file.

INPUTS
  soundtrack-1  {format, files:[{rate, path, sha256}], mix:{path,sha256}}      every delivered file, and the one mix they should all carry (paths relative to the file)
  sound-plan-2  {format, motion:{sha256}, seconds, sample_rate, rates:[24,48,60],
                 cues:[{id, kind, t, source, tolerance, event?, bed?:[a,b], min_db?}],        t and tolerance in seconds. bed: a lasting sound (wind) heard from a to b
                 unheard:[{event, reason}],                    events of the movement that are meant to make no sound
                 silences:[{t:[a,b], reason}], loudness:{lufs, tolerance}}
  motion-3      the movement. Every impact, fall and jump in its events (kinds in LOUD) needs a cue, or a line in `unheard` with a reason. An event is named by its `id`.

RULES
  SND-01 every delivered file is there, unchanged, and has a sound track that decodes
  SND-02 length and sample rate are the plan's
  SND-03 every event that makes a noise has a cue, or a reason to be unheard; silences have reasons
  SND-04 every cue is heard, at its time and loud enough
  SND-05 no cue is heard twice, and no other sharp sound is there
  SND-06 no silence but the authored ones, and those are silent
  SND-07 no clipping
  SND-08 loudness is what the plan asks for
  SND-09 every file carries the intended mix, all the way through
  SND-10 it sounds like what it should be: a person listens (always NEEDS REVIEW here)
Limits are in TOL: engineering choices to be reviewed. An onset in a loud bed of music can be missed: the cue then fails and a person listens to it."""
import sys,json,math,re,subprocess,os,time,stat
from contextvars import ContextVar
from contextlib import contextmanager
from pathlib import Path
import numpy as np
HERE=Path(__file__).resolve().parent
if str(HERE) not in sys.path: sys.path.insert(0,str(HERE))
if str(HERE.parent) not in sys.path:sys.path.insert(0,str(HERE.parent))
from rendered import finding as _finding,stamp_all,sha,digest,on_record,parent,rate_of,Bad

VERSION=RULES='snd-2.7'
def finding(rule,verdict,observed,expected='',*,entity='film',units=(),required=None,unit='files',evidence='measured',rate='plan',fault='',times=None):
    """one line of evidence. units: exactly what was judged (cue ids, 5 ms readings, pieces of the mix, files); required: what had to be"""
    at=':'.join([str(rate)]+[f'{t:g}' for t in times or []])
    return _finding(rule,verdict,observed,expected,entity=entity,units=units,required=required,unit=unit,kind=evidence,source='decoded sound against the sound plan and the movement',checker=('gates/soundtrack.py',VERSION),at=at,rate=str(rate),fault=fault,times=times)
LOUD=('impact','fall','jump')
TOL=dict(
 hop=.005,                    # seconds between level readings
 rise=8.,                     # dB: a sound starts where the level rises this much within 20 ms
 floor=-55.,                  # dBFS: below this nothing is heard
 cue_db=-45.,                 # dBFS: a cue is at least this loud at its peak reading, unless the plan says otherwise (min_db)
 tolerance=.040,              # seconds: used when a cue gives none (about one frame at 24 a second)
 tolerance_max=.120,          # seconds: a cue may not ask for a wider one
 late=.5,                     # seconds: a start this near an unheard cue is reported as that cue, early or late
 apart=.060,                  # seconds: two cues nearer than this cannot be told apart
 double=.80,                  # likeness (0 to 1) at which an extra sound is the same sound again
 gap=.5,                      # seconds of silence that need a reason
 start=.03,                   # seconds: the sound track may start this far from the start of the film (the padding of compressed formats is about .02)
 length=.05,                  # seconds between the length of the sound and of the film (audio frames of compressed formats are about .02)
 clip=.999, clip_run=3,       # full scale, and how many samples in a row at it are clipping
 mix_lag=.030, mix_like=.90, mix_db=1.5, mix_block=.1)      # start offset in s, likeness (compressed noise reaches about .94), level difference in dB, and the length of the pieces compared
db=lambda x:20*np.log10(np.maximum(x,1e-9))

# The trusted caller supplies actual executable identities and an absolute
# monotonic deadline. Context-local, not a mutable module-wide override, so
# parallel independent projects cannot change each other's codec route.
_CODEC=ContextVar('soundtrack_codec_scope',default=None)
LEGACY_TIMEOUT=120.0
_NO_CODEC=object()

def _pin(name,pin):
    if type(pin) is not dict or set(pin)!={'path','sha256'} or type(pin['path']) is not str or type(pin['sha256']) is not str or not re.fullmatch('[a-f0-9]{64}',pin['sha256']):raise Bad('invalid trusted '+name+' pin')
    p=Path(pin['path'])
    try:
        if not p.is_absolute() or p.resolve()!=p or not stat.S_ISREG(p.stat().st_mode) or not os.access(p,os.X_OK) or sha(p)!=pin['sha256']:raise Bad('changed or unsafe trusted '+name+' executable')
    except OSError as e:raise Bad('unavailable trusted '+name+' executable') from e
    return str(p)

@contextmanager
def codec_scope(tools,deadline):
    """Trusted production path: exact binaries, shared bounded deadline.
    Legacy standalone diagnostic calls remain locally bounded by default."""
    if type(tools) is not dict or set(tools)!={'ffmpeg','ffprobe'} or type(deadline) not in (int,float) or not math.isfinite(deadline) or deadline<=time.monotonic():raise Bad('invalid trusted codec scope/deadline')
    for k,v in tools.items():_pin(k,v)
    pins={k:dict(v) for k,v in tools.items()}
    prior=_CODEC.get()
    if prior is _NO_CODEC:raise Bad('code-only studio cannot enable a codec')
    if prior is not None:
        if prior[0]!=pins:raise Bad('nested codec identity differs')
        deadline=min(deadline,prior[1])
    token=_CODEC.set((pins,deadline))
    try:yield
    finally:_CODEC.reset(token)

@contextmanager
def no_codec_scope():
    token=_CODEC.set(_NO_CODEC)
    try:yield
    finally:_CODEC.reset(token)

def _codec(name,args,*,text=False):
    if name not in ('ffmpeg','ffprobe'):raise Bad('unsupported codec command')
    ctx=_CODEC.get();exe=name;timeout=LEGACY_TIMEOUT
    if ctx is _NO_CODEC:raise Bad('code-only studio cannot invoke a codec')
    if ctx is not None:
        pins,deadline=ctx;exe=_pin(name,pins[name]);timeout=deadline-time.monotonic()
        if timeout<=0:raise Bad('trusted codec deadline expired')
    try:
        p=subprocess.run([exe,*args],capture_output=True,text=text,timeout=timeout,stdin=subprocess.DEVNULL)
    except subprocess.TimeoutExpired as e:raise Bad(name+' exceeded bounded codec timeout') from e
    except OSError as e:raise Bad(name+' invocation failed') from e
    if ctx is not None:
        _pin(name,pins[name])
        if time.monotonic()>deadline:raise Bad('trusted codec deadline expired')
    if p.returncode:raise Bad(name+' failed decoding or measuring audio')
    return p

def decode(path):
    """-> (samples as float, one column a channel; sample rate). Raises Bad with the reason."""
    p=_codec('ffprobe',['-v','error','-select_streams','a','-show_entries','stream=sample_rate,channels,start_time','-of','json',str(path)],text=True)
    try: S=json.loads(p.stdout or '{}').get('streams',[])
    except ValueError: S=[]
    if not S: raise Bad('it has no sound track')
    if len(S)>1: raise Bad(f'it has {len(S)} sound tracks; which one is heard depends on the player')
    late=float(S[0].get('start_time') or 0)
    if abs(late)>TOL['start']: raise Bad(f'its sound starts at {late:+.3f} s and not with the film')
    r,c=int(S[0]['sample_rate']),int(S[0]['channels']); q=_codec('ffmpeg',['-nostdin','-v','error','-i',str(path),'-map','0:a:0','-f','f32le','-'])
    if q.returncode or not q.stdout: raise Bad('its sound track does not decode')
    return np.frombuffer(q.stdout,np.float32).reshape(-1,c),r
def levels(x,r):
    """level of every 5 ms, in dBFS, over all channels together (two channels that cancel each other are still heard)"""
    h=max(1,int(round(TOL['hop']*r))); n=len(x)//h; return db(np.sqrt((x[:n*h].astype(np.float64)**2).reshape(n,h*x.shape[1]).mean(1))) if n else np.array([-180.])
def onsets(L):
    """times at which a sound starts (a steady sound that is there from the first moment has no start): [(seconds, peak dBFS in the next 60 ms)]"""
    k=4; P=np.concatenate([np.full(k,max(-90.,L[:20].min())),np.maximum(L,-90.)]); base=np.array([P[i:i+k].max() for i in range(len(L))]); up=(L-base>=TOL['rise'])&(L>TOL['floor']); out=[]; quiet=-10**9
    for i in np.nonzero(up)[0]:
        if i-quiet>int(.050/TOL['hop']): out.append((i*TOL['hop'],float(L[i:i+12].max())))
        quiet=i
    return out
def like(x,r,a,b,width=.12):
    """how alike two moments of the sound are, 0 to 1, whatever their loudness"""
    n=int(width*r); m=x.mean(1) if np.abs(x.mean(1)).max()>1e-4 else x[:,0]; u=m[int(a*r):int(a*r)+n]; pad=int(.012*r); s=max(0,int(b*r)-pad); v=m[s:s+n+2*pad]
    if len(u)<n//2 or len(v)<len(u): return 0.
    from scipy.signal import correlate
    c=np.abs(correlate(v,u,'valid')); e=np.sqrt(np.convolve(v**2,np.ones(len(u)),'valid').clip(1e-12)*(u**2).sum()); return float((c/np.maximum(e,1e-9)).max())
def lufs(path):
    p=_codec('ffmpeg',['-nostdin','-nostats','-i',str(path),'-map','0:a:0','-af','ebur128','-f','null','-'],text=True); g=re.findall(r'\bI:\s+(-?[\d.]+|-inf|nan) LUFS',p.stderr); return float(g[-1]) if g and g[-1] not in('-inf','nan') else -70.

def plan_faults(P,motion):
    F=[]; f=lambda v,o,ent='film',fault='plan',**k:F.append(finding('SND-03',v,o,WHAT['SND-03'],entity=ent,fault=fault,**k)); C=P.get('cues',[]); ids=[c.get('id') for c in C]; have={c.get('event') for c in C}; un={u.get('event'):u.get('reason') for u in P.get('unheard',[])}
    for i in sorted({i for i in ids if ids.count(i)>1 or not i},key=str): f('FAIL',f'the cue id {i!r} is missing or used twice',str(i))
    for c in C:
        miss=[k for k in('kind','source') if not c.get(k)]
        if miss or not (isinstance(c.get('t'),(int,float)) or c.get('bed')): f('FAIL',f"the cue does not say its {', '.join(miss) or 'time'}",str(c.get('id')))
        elif c.get('tolerance',0)>TOL['tolerance_max']: f('FAIL',f"the cue allows itself {c['tolerance']} s; the most is {TOL['tolerance_max']}",c['id'])
        elif not c.get('bed') and not 0<=c['t']<P['seconds']: f('FAIL',f"the cue is at {c['t']} s, outside the film",c['id'])
    for u in P.get('unheard',[])+P.get('silences',[]):
        if not str(u.get('reason','')).strip(): f('FAIL',f"a silence is authored with no reason ({u.get('event') or u.get('t')})")
    if motion is None: f('NEEDS REVIEW','the movement was not given, so nothing shows that every noisy event has a cue',evidence='declared',required=['movement'],unit='files'); return F
    hz=rate_of(motion['hz']); long=(motion['samples_n']-1)/hz
    if abs(P['seconds']-long)>1e-6: f('FAIL',f"the sound plan is {P['seconds']} s long and the movement {float(long)} s",fault='length')
    E=[dict(e,t=[float(i/hz) for i in e['i']]) for e in motion.get('events',[]) if e.get('kind') in LOUD]; at={c.get('event'):c for c in C}
    for e in E:
        n=str(e.get('id'))
        if n not in have and n not in un: f('FAIL',f"{e['kind']} of {e.get('actor')} at {e['t'][0]} s has no cue, and no reason to be unheard",n,'no-cue')
        elif n in have and at[n].get('t') is not None and not e['t'][0]-TOL['tolerance_max']<=at[n]['t']<=e['t'][1]+TOL['tolerance_max']: f('FAIL',f"the cue {at[n]['id']} is at {at[n]['t']} s and its event is at {e['t'][0]} to {e['t'][1]} s",n,'no-cue')
    if not F: f('PASS',f'{len(E)} noisy events and {len(C)} cues: each event has a cue or a reason',units=['plan']+[str(e.get('id')) for e in E],unit='events and the plan')
    return F
def protected_split(P,motion,stems,x,r):
    """Exact arithmetic over independently supplied/replayed PCM stems.
    Never derive SFX by detecting, subtracting or masking guessed speech.
    Caller must establish actual source PCM identity; this validates clock,
    exact mix transfer and zero effect/voice leakage across protected slots."""
    from fractions import Fraction
    from grey3d.motion3_clock import MotionClock
    C=MotionClock.from_motion(motion);N=C.duration*48000
    if N.denominator!=1 or r!=48000 or set(stems)!={'effects','voice','mix'}:raise Bad('invalid exact protected voice stem clock')
    N=N.numerator
    E,V,Y=(stems[k] for k in ('effects','voice','mix'))
    if any(not isinstance(z,np.ndarray) or z.dtype!=np.dtype('<i2') or z.shape!=(N,2) for z in (E,V,Y)) or not np.array_equal(x,Y.astype(np.float32)/32768):raise Bad('decoded mix differs from exact protected PCM')
    if not np.array_equal(E.astype(np.int32)+V.astype(np.int32),Y.astype(np.int32)):raise Bad('exact protected stem sum differs')
    protected=np.zeros(N,bool)
    for s in P['slots']:
        if s['kind']!='narration' or s.get('speaker'):raise Bad('foreign diegetic voice slot')
        a,b=(C.time(i)*48000 for i in s['i'])
        if a.denominator!=1 or b.denominator!=1 or not 0<=a<b<=N or protected[a.numerator:b.numerator].any():raise Bad('invalid protected narration sample scope')
        protected[a.numerator:b.numerator]=True
    if not protected.any() or np.any(E[protected]) or np.any(V[~protected]):raise Bad('effect or voice leaks across exact protected narration scope')
    if np.any(np.abs(Y.astype(np.int32))>=32767):raise Bad('exact protected PCM clips')
    return E.astype(np.float32)/32768,protected

def heard(P,x,r,tag,*,protected=None,effects=None):
    """SND-04 to SND-07 for one file"""
    F=[]; C=P.get('cues',[]); L=levels(x,r); Lfx=levels(effects,r) if effects is not None else L; O=onsets(Lfx); free=set(range(len(O))); hop=TOL['hop']; T=P['seconds']
    f=lambda rule,v,o,ent='film',fault='',t=None,**k:F.append(finding(rule,v,f'{o} [{tag}]',WHAT[rule],entity=ent,fault=fault,times=t,rate=tag,**k)); every=range(len(L))
    hits=[c for c in C if not c.get('bed')]; got={}; bad4=len(F)
    for d,k,j in sorted((abs(O[j][0]-c['t']),k,j) for k,c in enumerate(hits) for j in range(len(O))):            # the nearest start goes to each cue, one each
        if d<=hits[k].get('tolerance',TOL['tolerance']) and k not in got and j in free: got[k]=j; free.discard(j)
    for k,c in enumerate(hits):
        if k in got:
            pk=O[got[k]][1]
            if pk<c.get('min_db',TOL['cue_db']): f('SND-04','FAIL',f"the cue at {c['t']} s is there but only {pk:.0f} dB at its loudest",c['id'],'faint',[c['t']]*2)
            continue
        twin=next((h for q,h in enumerate(hits) if q!=k and abs(h['t']-c['t'])<TOL['apart'] and q in got),None)
        if twin: f('SND-04','NEEDS REVIEW',f"it cannot be told apart from {twin['id']}, {abs(twin['t']-c['t'])*1000:.0f} ms away",c['id'],'merged',[c['t']]*2); continue
        near=min((j for j in free if abs(O[j][0]-c['t'])<=TOL['late']),key=lambda j:abs(O[j][0]-c['t']),default=None)
        if near is None: f('SND-04','FAIL',f"nothing starts at {c['t']} s or near it",c['id'],'missing-cue',[c['t']]*2)
        else: free.discard(near); q=O[near][0]-c['t']; f('SND-04','FAIL',f"it is heard at {O[near][0]:.3f} s, {abs(q)*1000:.0f} ms {'late' if q>0 else 'early'}; {c.get('tolerance',TOL['tolerance'])*1000:.0f} ms is allowed",c['id'],'late-cue',[c['t'],round(O[near][0],3)])
    for c in C:
        if c.get('bed'):
            a,b=c['bed']; Z=Lfx[int(a/hop):int(b/hop)]; low=(Z<c.get('min_db',TOL['floor'])).mean() if len(Z) else 1.
            if low>.1: f('SND-04','FAIL',f'the lasting sound is not there for {low:.0%} of {a} to {b} s',c['id'],'missing-cue',[a,b])
    if C and not any(x_['rule']=='SND-04' for x_ in F): f('SND-04','PASS',f'all {len(C)} cues are heard in time',units=[c['id'] for c in C],unit='cues')
    if not C:
        if effects is not None and not np.any(effects):f('SND-04','PASS','no effect cues required, exact verified narrator and zero effects stem',units=['plan'],unit='plan')
        else:f('SND-04','PASS' if P.get('silences') else 'NEEDS REVIEW','the plan asks for no sound at all, with a reason' if P.get('silences') else 'the plan lists no cue and authors no silence',units=['plan'],unit='plan')
    for j in sorted(free):
        t=O[j][0]; twin=max(((like(effects if effects is not None else x,r,O[q][0],t),hits[k]['id']) for k,q in got.items()),default=(0,''))
        if twin[0]>=TOL['double']: f('SND-05','FAIL',f'{twin[1]} is heard again at {t:.3f} s',twin[1],'double-cue',[round(t,3)]*2)
        else: f('SND-05','NEEDS REVIEW',f'a sharp sound at {t:.3f} s that the plan does not list','film','extra-sound',[round(t,3)]*2)
    if not free: f('SND-05','PASS',f'{len(O)} sharp sounds, each one a cue',units=every,unit='5 ms readings')
    # silence
    A=np.zeros(len(L),bool); at=np.arange(len(L))*hop
    for q in P.get('silences',[]):
        z=(at>=q['t'][0]-1e-9)&(at<q['t'][1]-1e-9); A|=z; loud=z&(L>TOL['floor'])
        if loud.any(): f('SND-06','FAIL',f"the authored silence from {q['t'][0]} to {q['t'][1]} s ({q.get('reason')}) is not silent: {L[loud].max():.0f} dB at {at[loud][0]:.2f} s",fault='noise-in-silence',t=q['t'])
    q=(L<=TOL['floor'])&~A; k=0
    if protected is not None:
        h=max(1,int(round(hop*r))); n=len(protected)//h
        if n==len(q):q &= ~protected[:n*h].reshape(n,h).all(axis=1) # preserved original source voice pauses, not authored silence
    while k<len(q):
        e=k
        while e<len(q) and q[e]: e+=1
        if (e-k)*hop>TOL['gap']+1e-9: f('SND-06','FAIL',f'nothing is heard from {k*hop:.2f} to {e*hop:.2f} s and the plan gives no reason',fault='silence',t=[round(k*hop,3),round(e*hop,3)])
        k=max(e,k+1)
    if not any(x_['rule']=='SND-06' for x_ in F): f('SND-06','PASS','every unexplained silence outside exact protected source voice is within the limit' if protected is not None else 'every silence longer than the limit is an authored one',units=every,unit='5 ms readings')
    worst=0; when=0
    for c in range(x.shape[1]):
        h=np.concatenate([[0],(np.abs(x[:,c])>=TOL['clip']).astype(np.int8),[0]]); a,b=np.nonzero(np.diff(h)==1)[0],np.nonzero(np.diff(h)==-1)[0]
        if len(a) and (b-a).max()>worst: worst=int((b-a).max()); when=a[(b-a).argmax()]/r
    if worst>=TOL['clip_run']: f('SND-07','FAIL',f'{worst} samples in a row are at full scale at {when:.3f} s',fault='clipping',t=[round(when,3)]*2)
    else: f('SND-07','PASS',f'the highest peak is {np.abs(x).max():.3f} of full scale',units=every,unit='5 ms readings')
    return F
def same_mix(ref,x,r,tag):
    from scipy.signal import correlate
    f=lambda v,o,**k:finding('SND-09',v,f'{o} [{tag}]',WHAT['SND-09'],rate=tag,**k)
    if ref.shape[1]!=x.shape[1]: return f('FAIL',f'it has {x.shape[1]} channels; the mix has {ref.shape[1]}',fault='other-mix')
    if np.abs(ref).max()<1e-4: return f('PASS' if np.abs(x).max()<1e-4 else 'FAIL','both are silent, as the mix is' if np.abs(x).max()<1e-4 else 'the mix is silent and this file is not',fault='other-mix',units=[tag],unit='files')
    if np.abs(x).max()<1e-4: return f('FAIL','it is silent and the mix is not',fault='other-mix')
    k=int(TOL['mix_lag']*r); n=min(len(ref),len(x)); c=int(np.argmax(np.abs(ref).max(0))); u,v=ref[:n,c],x[:n,c]; m=n-2*k
    if m<k: return f('FAIL','it is too short to compare',fault='other-mix')
    lag=int(np.argmax(correlate(v,u[k:k+m],'valid')))-k; a,b=max(0,-lag),max(0,lag); z=min(len(ref)-a,len(x)-b); U,V=ref[a:a+z],x[b:b+z]; h=int(TOL['mix_block']*r); worst=None
    for i in range(0,z-h//2,h):                                       # piece by piece, so one missing sound is not lost in the average
        p,q=U[i:i+h].astype(np.float64),V[i:i+h].astype(np.float64); P,Q=(float(db(np.sqrt((y**2).mean()))) for y in(p,q))
        if max(P,Q)<TOL['floor']: continue
        l=float((p*q).sum()/max(np.sqrt((p**2).sum()*(q**2).sum()),1e-12)); d=abs(P-Q)
        if (l<TOL['mix_like'] or d>TOL['mix_db']) and (worst is None or l-d/20<worst[0]): worst=(l-d/20,i/r,l,d)
    if worst: return f('FAIL',f'from {worst[1]:.2f} s it is not the intended mix: likeness {worst[2]:.2f}, {worst[3]:.1f} dB apart',fault='other-mix',times=[round(worst[1],3),round(worst[1]+TOL['mix_block'],3)])
    return f('PASS',f'the intended mix, {lag/r*1000:+.1f} ms',units=range(0,z,h),unit='first samples of the pieces')

def exact_native_mix_roster(bundle,plan,motion):
    """Current lossless source-worker package: one exact PCM source shared by
    the exact requested 24/48/60 delivery roster (nonempty subset allowed), never a compressed approximation."""
    from fractions import Fraction
    from grey3d.motion3_clock import MotionClock
    C=MotionClock.from_motion(motion);N=C.duration*48000
    rates=plan['rates']
    if type(rates) is not list or not rates or any(type(r) is not int or r not in (24,48,60) for r in rates) or len(set(rates))!=len(rates):raise Bad('invalid exact requested native rate roster')
    if N.denominator!=1 or N<=0 or plan['seconds_exact']!=[C.duration.numerator,C.duration.denominator] or plan['sample_rate']!=48000:raise Bad('invalid exact native PCM clock')
    # Ensure actual delivery sampling is supported at every rate, not just
    # the rate being decoded.
    for rate in rates:C.export_step(rate);C.full_export(rate)
    ref=bundle.get('mix')
    if type(ref) is not dict or set(ref)!={'path','sha256'} or ref['path']!='mix.wav' or not isinstance(ref['sha256'],str) or not re.fullmatch('[a-f0-9]{64}',ref['sha256']):raise Bad('invalid exact registered common mix source')
    if bundle.get('files')!=[dict(rate=r,**ref) for r in rates]:raise Bad('native delivery rates do not reference one exact common mix path/hash')
    return N.numerator

def exact_native_mix(ref,x,ref_rate,r,tag,N):
    """Exact sample identity, valid even below the legacy correlation window.
    This measures the source mix only, never subjective quality/listening."""
    ok=(ref_rate==r==48000 and isinstance(ref,np.ndarray) and isinstance(x,np.ndarray) and ref.shape==x.shape==(N,2) and ref.dtype==x.dtype==np.float32 and np.all(np.isfinite(ref)) and np.array_equal(ref,x))
    # The manifest already hashes the exact registered PCM16 WAV. Refuse a
    # decoder result not on the PCM16 grid, even when both floats agree.
    if ok:ok=bool(np.all(np.abs(ref)<=1) and np.all(ref*32768==np.rint(ref*32768)) and np.max(ref)<1)
    return finding('SND-09','PASS' if ok else 'FAIL',f'{N} exact common stereo PCM16 samples/channel at 48k [{tag}]' if ok else f'exact common mix PCM shape/rate/sample identity differs [{tag}]',WHAT['SND-09'],rate=tag,units=[tag] if ok else [],required=[tag],unit='files',fault='' if ok else 'other-mix')

def measured_loudness_decision(plan,value):
    """Judge an already measured integrated LUFS value, not a target/gain solver."""
    W=plan.get('loudness')
    if type(value) not in (int,float) or not math.isfinite(value):return 'FAIL','nonfinite measured LUFS','measured'
    if not W or 'lufs' not in W:return 'NEEDS REVIEW',f'{value:.1f} LUFS; the plan gives no loudness to hold it to','declared'
    target,tolerance=W['lufs'],W.get('tolerance',1.)
    if any(type(x) not in (int,float) or not math.isfinite(x) for x in (target,tolerance)) or tolerance<=0:return 'FAIL','invalid authored loudness target/tolerance','measured'
    far=abs(value-target)>tolerance
    return 'FAIL' if far else 'PASS',f'{value:.1f} LUFS; the plan asks for {target} within {tolerance}','measured'

def check(bundle,plan,motion,base,movement_sha=None,artifact=None,*,verified_stems=None,native_exact=False):
    artifact=artifact or ('soundtrack',digest(bundle))
    if not isinstance(bundle,dict) or bundle.get('format')!='soundtrack-1': return [finding('SND-01','FAIL','the file is not in the format soundtrack-1',fault='input')]
    if not isinstance(plan,dict) or plan.get('format')!='sound-plan-2' or not plan.get('seconds'): return [finding('SND-03','FAIL','the sound plan is not in the format sound-plan-2',fault='input')]
    if isinstance(plan['seconds'],list): plan=dict(plan,seconds=float(rate_of(plan['seconds'])))
    N=None
    if native_exact:
        try:N=exact_native_mix_roster(bundle,plan,motion)
        except (Bad,ValueError,TypeError,KeyError,ArithmeticError) as e:return [finding('SND-09','FAIL',str(e),fault='native-common-mix')]
    base=Path(base); m=(plan.get('motion') or {}).get('sha256'); F=plan_faults(plan,motion); say=lambda rule,v,o,tag,**k:F.append(finding(rule,v,f'{o} [{tag}]',WHAT[rule],rate=tag,**k))
    if motion is not None and movement_sha and m!=movement_sha: F.append(finding('SND-03','FAIL' if m else 'NEEDS REVIEW','the sound plan was made for another movement file' if m else 'the sound plan does not say which movement it was made for',fault='binding'))
    files={}; mix=None
    for q in bundle.get('files',[]): files.setdefault(str(rate_of(q.get('rate') or 0)),[]).append(q)
    want=[str(rate_of(r)) for r in plan.get('rates',[])]
    if not want: F.append(finding('SND-01','FAIL','the plan names no delivered file',fault='file'))
    for t in sorted(set(files)-set(want)): say('SND-01','FAIL','the plan does not deliver this file',t,fault='file')
    def get(q):
        p=base/q['path']
        if not p.is_file(): raise Bad('the file is missing')
        if sha(p)!=q.get('sha256'): raise Bad('it is not the file on record')
        return (p,)+decode(p)
    try: mix=get(bundle['mix']) if bundle.get('mix') else None
    except Bad as x: say('SND-09','FAIL',f'the intended mix cannot be used: {x}','mix',fault='other-mix')
    if not bundle.get('mix'): say('SND-09','NEEDS REVIEW','no intended mix is named; files that agree with each other may all be wrong','mix',evidence='proxy',fault='no-mix')
    for t in want:
        Q=files.get(t,[])
        try:
            if len(Q)!=1: raise Bad(f'{len(Q)} files are listed for this rate; exactly one is needed')
            p,x,r=get(Q[0])
        except (Bad,KeyError) as e: say('SND-01','FAIL',str(e),t,fault='file'); continue
        say('SND-01','PASS',f'{x.shape[1]} channels, {len(x)/r:.3f} s at {r} Hz',t,units=[t],unit='files'); bad=[]
        if r!=plan.get('sample_rate'): bad.append(f"{r} samples a second; the plan says {plan.get('sample_rate')}")
        if N is not None and x.shape!=(N,2):bad.append(f'{x.shape} decoded samples/channels; exact native {(N,2)} required')
        if N is None and abs(len(x)/r-plan['seconds'])>TOL['length']: bad.append(f"{len(x)/r:.3f} s of sound for {plan['seconds']} s of film")
        say('SND-02','FAIL' if bad else 'PASS','; '.join(bad) or f'{len(x)/r:.3f} s at {r} Hz',t,units=[t],unit='files',fault='length' if bad else '')
        if verified_stems is not None and plan.get('slots'):
            try:effects,voice_mask=protected_split(plan,motion,verified_stems,x,r)
            except (Bad,ValueError,TypeError,KeyError) as e:say('SND-04','FAIL',str(e),t,fault='protected-voice');continue
            F+=heard(plan,x,r,t,protected=voice_mask,effects=effects)
        else:F+=heard(plan,x,r,t)
        W=plan.get('loudness')
        from finish import mix_requirements as MIX
        authored=MIX.whole_authored_silence(plan)
        if authored: say('SND-08','PASS' if np.abs(x).max()<1e-3 else 'FAIL','the whole track is an authored silence',t,units=[t],unit='files')
        else:
            try:v=lufs(p)
            except Bad as e:say('SND-08','FAIL',str(e),t,fault='loudness');continue
            verdict,msg,evidence=measured_loudness_decision(plan,v)
            say('SND-08',verdict,msg,t,evidence=evidence,units=[t] if verdict=='PASS' else [],unit='files',fault='' if verdict=='PASS' else 'loudness')
        if mix is not None and N is not None:F.append(exact_native_mix(mix[1],x,mix[2],r,t,N))
        elif mix is not None: F.append(same_mix(mix[1],x,r,t) if mix[2]==r else finding('SND-09','FAIL',f'its sample rate is not the one of the mix [{t}]',WHAT['SND-09'],fault='other-mix',rate=t))
    for k in sorted({c.get('kind') for c in plan.get('cues',[])},key=str): F.append(finding('SND-10','NEEDS REVIEW',f"whether {', '.join(c['id'] for c in plan['cues'] if c.get('kind')==k)} sounds like {k} is for a person to hear",WHAT['SND-10'],entity=str(k),evidence='declared',required=[c['id'] for c in plan['cues'] if c.get('kind')==k],unit='cues listened to',fault='listen'))
    return stamp_all(F,artifact)
def handoff_listening(c,plan,findings):
    """Move only the duplicate subjective obligation to its exact mandatory
    independently judged sibling. Never assert that audio was listened to.
    The standalone checker retains SND-10 REVIEW. Any absent, ambiguous,
    unsupported or incomplete registered successor retains the same hold.
    """
    try:
        import gateset as GS,policy as PL
        from manifest import gates_for
        from finish import sound_master as SM
        if gates_for(PL.POLICY,'sound-worker-report')[0].get('listening')!=SM.LISTEN_RULES:return findings
        route=GS.routed('sound-worker-report','listening')
        if not route or route[0] is not SM.listening_gate:return findings
        if gates_for(PL.POLICY,'sound-master')[0].get('sound-master')!=SM.RULES:return findings
        master=GS.routed('sound-master','sound-master')
        if not master or master[0] is not SM.gate:return findings
        cues=plan['cues'];ids={x['id'] for x in cues}
        if not cues or len(ids)!=len(cues) or any(x['kind'] not in ('footstep','slide') for x in cues):return findings
        if any(f['verdict']=='FAIL' for f in findings):return findings
        # A missing or ambiguous measured onset must not be delegated as
        # merely subjective. All delivered rates must cover every exact cue.
        for r in (24,48,60):
            for rule in ('SND-01','SND-02','SND-04','SND-07','SND-09'):
                rows=[f for f in findings if f['rule']==rule and f.get('rate')==str(r)]
                if not rows or any(f['verdict']!='PASS' for f in rows):return findings
                if rule=='SND-04' and {u for f in rows for u in f['units']}!=ids:return findings
        if not any(f['rule']=='SND-03' and f['verdict']=='PASS' for f in findings):return findings
        A=c.m.d['artifacts'];a=A[c.id];base=Path(c.file).resolve().parent
        reports=[i for i,v in A.items() if v['kind']=='sound-worker-report' and
                 Path(c.m.file(i)).resolve()==base/'sound-worker-report.json' and
                 v['parents']==a['parents'] and v.get('guard_parents',[])==a.get('guard_parents',[])]
        if len(reports)!=1:return findings
        rid=reports[0];roles,D=SM.listening_scope(c.m,rid)
        if roles.get('soundtrack')!=c.id or roles.get('report')!=rid:return findings
        if D['roles']['soundtrack']!=SM.pin(c.id,a) or D['roles']['report']!=SM.pin(rid,A[rid]):return findings
        # The scope was independently re-derived from current original source,
        # registered plan, descriptor and PCM. Confirm that it is this plan,
        # exact cue/cause/sample roster, not any other sibling package.
        if D['roles']['sound_plan']['id']!=roles['sound_plan'] or SM.sha(SM.enc(plan))!=SM.sha(SM.enc(json.loads(SM.read(c.m.file(roles['sound_plan']),A[roles['sound_plan']]['sha256'])))):return findings
        scope=D['cue_scope']
        if len(scope)!=len(cues) or [(x['id'],x['cause']) for x in scope]!=[(x['id'],x['cause']) for x in cues]:return findings
        from fractions import Fraction
        N=Fraction(*plan['seconds_exact'])*48000
        if N.denominator!=1 or D['clock']['samples_per_channel']!=N:return findings
        for q,x in zip(cues,scope):
            a0=Fraction(*q['t_exact'])*48000
            if a0.denominator!=1 or x['samples'][0]!=a0 or not 0<=a0<x['samples'][1]<=N:return findings
        listening=SM._f('SML-02','NEEDS REVIEW','Independent exact listening still required',D)
        pins={k:listening[k] for k in ('sample_scope','sample_rate','channels','pcm_sha256','cue_scope_sha256','voice_slots_sha256','source_roles_sha256')}
        if pins['sample_rate']!=48000 or pins['channels']!=2 or set(pins['pcm_sha256'])!={'effects','voice','mix'}:return findings
        out=[]
        for f in findings:
            if f['rule']!='SND-10':out.append(f);continue
            k=f['entity'];required={x['id'] for x in cues if x['kind']==k}
            if not required or set(f['missing_units'])!=required:return findings
            q=finding('SND-10','NOT APPLICABLE','Duplicate hearing judgment belongs to the exact mandatory independent SML-02 successor; listening remains unresolved until independently reviewed',WHAT['SND-10'],entity=k,units=required,unit='cue IDs delegated, not heard',fault='listening-successor')
            q.update(reason={'type':'exact-independent-listening-successor','text':'Separate registered SML-02 judgment remains mandatory for sound master and delivery, not waived'},listening_successor={'report':SM.pin(rid,A[rid]),'gate':'listening','rule':'SML-02','rule_version':SM.LISTEN_RULES,**pins})
            out.append(q)
        return stamp_all(out,on_record(c.m,c.id,c.file))
    except Exception:
        return findings

def gate(c):
    """for studio/gateset.py: judge the soundtrack-1 file c.file against the sound plan and the movement ON RECORD as its inputs"""
    try: (_,plan),(mf,motion)=parent(c,'sound-plan-2'),parent(c,'motion-3')
    except Bad as x: return [finding('SND-03','FAIL',str(x),'the sound plan and the movement are inputs on record',fault='input')]
    stems=None;missing=None;A=c.m.d['artifacts'];a=A[c.id];base=Path(c.file).resolve().parent
    reports=[i for i,v in A.items() if v['kind']=='sound-worker-report' and Path(c.m.file(i)).resolve()==base/'sound-worker-report.json' and v['parents']==a['parents'] and v.get('guard_parents',[])==a.get('guard_parents',[])]
    if plan.get('slots'):
        try:
            from finish import sound_master as SM
            if len(reports)!=1:raise Bad('no exact registered narrator/effects/mix proof')
            ids,D=SM.listening_scope(c.m,reports[0])
            if ids.get('soundtrack')!=c.id:raise Bad('foreign exact registered soundtrack proof')
            N=D['clock']['samples_per_channel'];stems={k:SM.pcm(SM.read(c.m.file(ids[k]),A[ids[k]]['sha256']),N) for k in ('effects','voice','mix')}
            if {k:SM.pcm_hash(v) for k,v in stems.items()}!=D['pcm']['pcm_sha256']:raise Bad('registered protected stem samples changed')
        except (Exception,SystemExit) as e:stems=None;missing=finding('SND-04','NEEDS REVIEW','exact independently rederived narrator and separate effects source PCM proof missing: '+str(e),evidence='declared',fault='protected-voice')
    F=check(json.loads(Path(c.file).read_text()),plan,motion,Path(c.file).resolve().parent,sha(mf),on_record(c.m,c.id,c.file),verified_stems=stems,native_exact=bool(reports))
    if missing is not None:F.append(missing)
    return handoff_listening(c,plan,F)

def _r(id,purpose,tol,unit,controls,faults,causes={}): return dict(id=id,family='sound',purpose=purpose,applies_to=['export'] if id in('SND-01','SND-02','SND-07','SND-08','SND-09') else ['sound-cue'],inputs=['soundtrack-1','sound-plan-2','motion-3'],unit=unit,tolerance={k:TOL[k] for k in tol} or 'exact; limits are given in the sound plan where there are any',tolerance_source='engineering choice, needs review',department='sound',severity='block',controls=controls,faults=faults,causes=causes,checker='gates/soundtrack.py')
_c=lambda cause,department='sound':dict(cause=cause,department=department)
OK=['f4:SND-OK','f4:SND-OK-SILENT']
REGISTRY=[
 _r('SND-01','every delivered file has a sound track that decodes',['start'],'files',OK,['f4:SND-NO-TRACK','f4:SND-ORIGIN'],{'file':_c('the video was put together without its sound, or was not delivered','assembly')}),
 _r('SND-02','length and sample rate are the plan\'s',['length'],'files',OK,['f4:SND-SHORT'],{'length':_c('the mix was cut or exported with other settings')}),
 _r('SND-03','every noisy event has a cue or a reason to be unheard',['tolerance_max'],'events',OK,['f4:SND-EVENT'],{'no-cue':_c('the sound plan leaves an event out','planning')}),
 _r('SND-04','every cue is heard at its time',['hop','rise','cue_db','tolerance','late','apart'],'cues',OK+['sound_worker_registry:test_exact_protected_voice_onset_separation'],['f4:SND-MISSING','f4:SND-LATE','sound_worker_registry:test_exact_protected_voice_onset_separation'],{'missing-cue':_c('the cue was not put in the mix'),'late-cue':_c('the cue was placed at the wrong time in the mix'),'faint':_c('the cue is too low in the mix')}),
 _r('SND-05','no cue is heard twice and nothing else is',['double'],'5 ms readings',OK+['sound_worker_registry:test_exact_protected_voice_onset_separation'],['f4:SND-DOUBLE','sound_worker_registry:test_exact_protected_voice_onset_separation'],{'double-cue':_c('the cue was put in the mix twice')}),
 _r('SND-06','no silence but the authored ones',['floor','gap'],'5 ms readings',OK,['f4:SND-SILENT','f4:SND-NOISE'],{'noise-in-silence':_c('something plays through an authored silence')}),
 _r('SND-07','no clipping',['clip','clip_run'],'samples',OK,['f4:SND-CLIP'],{'clipping':_c('the mix is over full scale')}),
 _r('SND-08','loudness is what the plan asks for',[],'files',OK,['f4:SND-LOUD'],{'loudness':_c('the mix was not brought to the loudness of the plan')}),
 _r('SND-09','every file carries the intended mix',['mix_lag','mix_like','mix_db','mix_block'],'pieces',OK+['sound_worker_registry:test_exact_native_mix_all_rates_short_and_long','sound_worker_registry:test_exact_native_mix_requested_rate_subsets_and_order'],['f4:SND-OTHER-MIX','f4:SND-SILENT','sound_worker_registry:test_exact_native_mix_all_rates_short_and_long','sound_worker_registry:test_exact_native_mix_requested_rate_subsets_and_order'],{'other-mix':_c('a file was put together with another mix','assembly')}),
 _r('SND-10','it sounds like what it should be',[],'listening',OK+['sound_master:test_registered_listening_successor'],['f4:SND-NOT-LISTENED','sound_master:test_listening_successor_refuses_incomplete'],{}),
]
REGISTRY[-1].update(severity='review',human='reviewer')        # only a person can answer it; exact registered delegation is not a hearing verdict
next(r for r in REGISTRY if r['id']=='SND-05')['vanish']=['double-cue']      # cured by being gone (studio/repair.py)
WHAT={r['id']:r['purpose'] for r in REGISTRY}
if __name__=='__main__':
    if len(sys.argv)!=4: sys.exit('python3 gates/soundtrack.py SOUNDTRACK.json SOUND-PLAN.json MOVEMENT.json')
    b,p,m=map(Path,sys.argv[1:]); E=check(json.loads(b.read_text()),json.loads(p.read_text()),json.loads(m.read_text()),b.resolve().parent,sha(m))
    for f in E: print(f"{f['verdict']:13}{f['rule']} {f['entity']} {f['observed']}")
    sys.exit(1 if any(f['verdict']=='FAIL' for f in E) else 3 if any(f['verdict']!='PASS' for f in E) else 0)
