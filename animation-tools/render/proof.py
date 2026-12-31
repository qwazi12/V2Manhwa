"""RENDER PROOF (render-proof-1). What a render worker must hand in with its frames, and the check of it.

A proof says, in data alone, which approved request a set of output files was made for, from which inputs, by which program, on which
native samples. verify() takes none of that on trust: it works out what had to come back from OTHER places and compares.

  WHAT IS EXPECTED COMES FROM            WHAT IS OBSERVED COMES FROM
  the clock (grey3d/motion3_clock.py)    the proof's frame rows
  the request as read from the record    the proof's request, inputs, size, rates
  the layer ledger as read from record   the proof's cels on every frame
  the authority: the manifest as it      the proof's approval states, scene hashes,
    stands NOW (authority(), below)        backend identity
  the bytes kept under each hash         the proof's output hashes and sizes
  an independent decoder, when given     the proof's decoded-pixel slot

render-proof-1 {format, version, request:{id, artifact, sha256, fingerprint, version}, authority_at:{manifest_rev},
   inputs:[{role, id, kind, version, fingerprint, sha256, approval}],        every layer ledger, plate and cel too; approval as it stood at render time
   scene:{"24":{sha256}}, backend:{name, version, exe_sha256}, settings:{shutter_samples, shutter_deg, dither, audio}, size:[w,h],
   native:{hz:[num,den], samples_n},
   rates:{"24":{fps:[24,1], sampled_from:"native", frames_n, frames:[{n, i, shot, time:[num,den],
          cels:[{layer, raster, sha256, drawn_i}], output:{ref:"im:frame:<sha256>", sha256, bytes, width, height}, decoded:{sha256, by:{name, version}} or null}]}},
   seal}                                                                      sha256 of everything else, in canonical JSON
The key sets are CLOSED. A proof that carries anything else (landmarks, labels, masks, a verdict of its own) is refused: what a backend
says about its own picture is not evidence. Outputs are named by hash only (render/intermediate.py): a proof never says where a file is.

RULES
  PP-01 the proof is whole, sealed, and for this request and exactly its rates          (reused for another request or rate; edited)
  PP-02 its inputs are exactly the request's, the ledger bound to it and that ledger's cels   (missing; not in the request; twice)
  PP-03 every input was approved at render time and is that same approved file now      (unapproved; stale)
  PP-04 every rate's scene description is the approved one                              (scene changed after approval)
  PP-05 the backend is the named program: name, version, executable hash                (other executable)
  PP-06 every rate has exactly the clock's frames: none missing, added, twice or re-timed
  PP-07 every frame is on its own native sample with the ledger's cels for that frame; every rate is sampled from native, none from another rate
  PP-08 every output is there under its hash, unchanged, of the request's size          (swapped after the proof)
  PP-09 one picture never stands for two different sets of cels, and one set of cels never gives two pictures   (frames repeated to fake a rate)
  PP-10 the proof carries nothing self-reported: closed keys, no private location
  PP-11 the deterministic settings are the declared ones                                (declared by the worker: NEEDS REVIEW at best)
  PP-12 the decoded pixels of every frame were read by an independent decoder           (NEEDS REVIEW until then)
  PP-13 picture correctness                                                              ALWAYS NEEDS REVIEW here

WHAT A VALID PROOF GIVES. At most DELIVERED AS REQUESTED: these files are the ones a named program returned for this approved request,
on the clock's samples. It does not say the pictures are right. PP-13 is NEEDS REVIEW on every proof, valid or not, until the picture
gate (gates/rendered.py, with an independent observer of the decoded frames) has judged them. status() never returns a pass.
WHAT IT DOES NOT PROVE. The seal is a hash, not a signature: whoever can write the proof and the store can make a new sealed proof with
new hashes that agree with each other. Such a proof still has to match the request, the clock, the ledger and the authority, which it
cannot rewrite from here. That the program really ran, and drew what the scene says, is not shown by any record it wrote."""
import sys,json,hashlib,re
from collections import Counter,defaultdict
from fractions import Fraction
from pathlib import Path
ROOT=Path(__file__).resolve().parent.parent
for _d in('studio','gates','grey3d','render'):
    if str(ROOT/_d) not in sys.path: sys.path.insert(0,str(ROOT/_d))
from rendered import finding as _finding,stamp_all,digest
from motion3_clock import MotionClock,ShotClock,ClockError,validate_partition
import intermediate as IM

VERSION=RULES='pp-1.0'; FORMAT='render-proof-1'; RATES=('24','48','60'); HEX=re.compile(r'[0-9a-f]{64}')
SETTINGS=dict(shutter_samples=1,shutter_deg=0,dither=False,audio=False)      # what render/worker.py asks of the tool on every call: one sample per frame, no blur, no dither, no sound
REQUEST_ROLES=('movement','xsheet','layerplan','camera')                     # render/request.py ROLES; designs are a list
BOUND_ROLES=('ledger','cel','plate')                                         # inputs the request does not list itself: they count only through the authority, bound to this request
KEYS=dict(proof={'format','version','request','authority_at','inputs','scene','backend','settings','size','native','rates','seal'},request={'id','artifact','sha256','fingerprint','version'},authority_at={'manifest_rev'},
          input={'role','id','kind','version','fingerprint','sha256','approval'},scene={'sha256'},backend={'name','version','exe_sha256'},native={'hz','samples_n'},rate={'fps','sampled_from','frames_n','frames'},
          frame={'n','i','shot','time','cels','output','decoded'},cel={'layer','raster','sha256','drawn_i'},output={'ref','sha256','bytes','width','height'},decoded={'sha256','by'},by={'name','version'})
SELF=('landmark','label','mask','part','verdict','approved','pass','evidence','observ','pixels','claim','score','check')       # names under which a backend reports on its own picture
WHAT={'PP-01':'a whole, sealed proof for this request and exactly its rates','PP-02':'exactly the inputs of the request, its ledger and that ledger\'s cels','PP-03':'every input approved at render time and the same approved file now',
      'PP-04':'the approved scene description for every rate','PP-05':'the named backend: name, version and executable hash','PP-06':'exactly the frames of the clock: none missing, added, twice or re-timed',
      'PP-07':'every frame on its own native sample with the ledger\'s cels; every rate sampled from native','PP-08':'every output there under its hash, unchanged, of the request\'s size',
      'PP-09':'one picture for one set of cels, at every rate','PP-10':'nothing self-reported in the proof: closed keys, no private location','PP-11':'the declared deterministic settings',
      'PP-12':'decoded pixels read by an independent decoder','PP-13':'picture correctness, judged on the decoded frames by an independent observer'}
DELIVERY=('PP-01','PP-02','PP-03','PP-04','PP-05','PP-06','PP-07','PP-08','PP-09','PP-10')
class Refused(ValueError):
    """the proof is not made. reasons: every exact reason"""
    def __init__(s,reasons): s.reasons=list(reasons); super().__init__('render proof refused:\n'+'\n'.join('  '+r for r in s.reasons))

def enc(o): return json.dumps(o,sort_keys=True,separators=(',',':'),allow_nan=False).encode()
def sha(b): return hashlib.sha256(b).hexdigest()
def seal(p): return sha(enc({k:v for k,v in p.items() if k!='seal'}))
def _hex(v): return isinstance(v,str) and HEX.fullmatch(v) is not None
def _frac(q): return [q.numerator,q.denominator]

# ================================================================ the shape of a proof
def shape(p):
    """[(where, what)] for every key a proof may not have or lacks. The key sets are closed."""
    out=[]
    def keys(d,kind,at):
        if not isinstance(d,dict): out.append((at,f'is not a {kind} record')); return False
        for k in sorted(set(map(str,d))-KEYS[kind]): out.append((at,f"carries '{k}', "+('which a backend reports about its own picture: not evidence' if any(w in k.lower() for w in SELF) else 'which no proof holds')))
        for k in sorted(KEYS[kind]-set(d)): out.append((at,f"lacks '{k}'"))
        return True
    if not keys(p,'proof','proof'): return out
    keys(p.get('request'),'request','request'); keys(p.get('authority_at'),'authority_at','authority_at'); keys(p.get('backend'),'backend','backend'); keys(p.get('native'),'native','native')
    for n,x in enumerate(p.get('inputs') if isinstance(p.get('inputs'),list) else [None]): keys(x,'input',f'inputs[{n}]')
    for r,x in (p.get('scene') if isinstance(p.get('scene'),dict) else {'?':None}).items(): keys(x,'scene',f'scene {r}')
    for r,R in (p.get('rates') if isinstance(p.get('rates'),dict) else {'?':None}).items():
        if not keys(R,'rate',f'rate {r}'): continue
        for n,x in enumerate(R.get('frames') if isinstance(R.get('frames'),list) else [None]):
            at=f'rate {r} frame row {n}'
            if not keys(x,'frame',at): continue
            keys(x.get('output'),'output',at+' output')
            for c in (x.get('cels') if isinstance(x.get('cels'),list) else [None]): keys(c,'cel',at+' cel')
            if x.get('decoded') is not None and keys(x['decoded'],'decoded',at+' decoded'): keys(x['decoded'].get('by'),'by',at+' decoded by')
    return out

# ================================================================ what a worker hands in
def cels_of(ledger,rate,n):
    """the cels the ledger on record puts on frame n of a rate, in its order: [{layer, raster, sha256, drawn_i}]"""
    return [dict(layer=l['id'],raster=l['raster']['id'],sha256=l['raster']['sha256'],drawn_i=l.get('drawn_i')) for l in ledger['rates'][rate][n]['layers']]
def frame_row(n,i,shot,fps,cels,out_sha256,out_bytes,size,decoded=None):
    """one frame of a proof. The output is named by hash only."""
    return dict(n=n,i=i,shot=shot,time=_frac(Fraction(n,fps)),cels=cels,output=dict(ref=IM.ref('frame',out_sha256),sha256=out_sha256,bytes=out_bytes,width=size[0],height=size[1]),decoded=decoded)
def emit(request,request_ref,inputs,scene,backend,native,rates,manifest_rev,settings=None):
    """-> a sealed render-proof-1, or Refused. request: the render-1 the worker was given; request_ref: {artifact, sha256, fingerprint, version} of it on record;
    inputs: [{role, id, kind, version, fingerprint, sha256, approval}]; scene: {rate: sha256}; rates: {rate: [frame_row(), ...]}."""
    p=dict(format=FORMAT,version=VERSION,request=dict(id=request['id'],**request_ref),authority_at=dict(manifest_rev=manifest_rev),inputs=[dict(x) for x in inputs],scene={r:dict(sha256=h) for r,h in scene.items()},backend=dict(backend),
           settings=dict(SETTINGS if settings is None else settings),size=list(request['size']),native=dict(native),rates={r:dict(fps=[int(r),1],sampled_from='native',frames_n=len(F),frames=list(F)) for r,F in rates.items()})
    bad=[f'{a} {b}' for a,b in shape(dict(p,seal=''))]+[f'{a} holds {b}' for a,b in IM.private_strings(p)]
    if bad: raise Refused(bad)
    p['seal']=seal(p); return p
def from_candidate(receipt,request,request_ref,inputs,scene,backend_name,backend_version,ledger,native,manifest_rev):
    """a proof from what render/worker.py returns (bloodshot-render-candidate-1). The worker does not say which rasters the tool read: the cels are the
    ledger's own rows, so PP-07's cel comparison is empty for a proof made this way and rests on the scene hash (PP-04). Its decoded hashes were made by
    the worker's own decoder: they fill the slot and are held to an independent decoder by PP-12."""
    by=dict(name='render/worker.py',version=str(receipt['version']))
    rates={r:[frame_row(x['n'],x['i'],x['shot'],int(r),cels_of(ledger,r,x['n']),x['image_sha256'],x['bytes'],[x['width'],x['height']],dict(sha256=x['decoded_bgr_sha256'],by=by)) for x in rows] for r,rows in receipt['rates'].items()}
    return emit(request,request_ref,inputs,scene,dict(name=backend_name,version=backend_version,exe_sha256=receipt['exe_sha256']),native,rates,manifest_rev)
def scene_identity(scenes,cache):
    """{rate: sha256} of a compiled scene with no location in it: the hashes of its rasters in slot order and its draw rows. scenes, cache: render/bloodshot_scene.py plan()."""
    return {r:sha(enc([r,[cache[rid][0] for rid in slots],list(rows)])) for r,(slots,rows) in scenes.items()}

# ================================================================ what had to come back, from the clock alone
def expected_frames(motion,rates,shots=None):
    """{rate: [{n, i, time, shot}]} from the native clock of the movement and nothing else. shot is None unless a shot list is given
    ([{id, start_i, end_i}], covering the whole clock). Raises ClockError when a rate cannot be exported exactly."""
    C=MotionClock.from_motion(motion); out={}; S=None
    if shots is not None: S=[(s['id'],ShotClock(C,C,s['start_i'],s['end_i'],s['start_i'])) for s in shots]
    for r in rates:
        if r not in RATES: raise ClockError(f'{r!r} is not a rate that is exported: 24, 48 or 60')
        fps=int(r); step=C.export_step(fps); rows=[dict(n=n,i=n*step,time=_frac(C.time(n*step)),shot=None) for n in range(len(C.full_export(fps)))]
        if any(Fraction(*x['time'])!=Fraction(x['n'],fps) for x in rows): raise ClockError('native time differs from frame time')
        if S is not None:
            validate_partition(C,[c for _,c in S],fps)
            for i,c in S:
                for n in c.frame_range(fps): rows[n]['shot']=i
        out[r]=rows
    return C,out

# ================================================================ the check
def verify(proof,request,motion,ledger,authority,*,read=None,observed=None,exe_sha256=None,shots=None,artifact=None,size_of=None):
    """findings (contract 2.1) on a proof.
    request, motion, ledger   as read from the record by the caller: the render-1, the movement it names (for the clock) and the layer ledger bound to it
    authority                 the manifest as it stands now, not the proof: {request:{artifact, sha256, fingerprint, version, problems:[]},
                              inputs:{id:{role, kind, version, fingerprint, sha256, problems:[]}}, scene:{rate:{sha256, problems:[]}}, backend:{name, version, exe_sha256}, settings?}
    read                      sha256 -> the bytes kept under it, or None (render/intermediate.py Store.reader()). Not given: outputs are not judged, and nothing is delivered
    observed                  an independent decoder's reading: {observer:{name, version}, frames:{rate:[{n, file_sha256, decoded_sha256, width, height}]}}
    exe_sha256                the hash of the executable as it is now, measured by the caller, when it should still be the same program
    size_of                   bytes -> (width, height) without trusting the record; default reads a PNG header"""
    art=artifact or ('render-proof',proof.get('seal','') if isinstance(proof,dict) else '','','')
    def f(rule,v,o,units=(),required=None,unit='proof',kind='measured',fault='',at=''):
        return _finding(rule,v,o,WHAT[rule],entity='proof',units=list(units) if (units or required is not None) else ['proof'],required=required,unit=unit,kind=kind,source='the proof against the clock, the request, the ledger, the manifest as it stands and the bytes kept',checker=('render/proof.py',VERSION),artifact=art,fault=fault,at=at or fault or rule)
    try: return stamp_all(_verify(proof,request,motion,ledger,authority,read,observed,exe_sha256,shots,size_of or png_size,f),art)
    except (KeyError,TypeError,IndexError,AttributeError,ValueError,OSError,StopIteration,ClockError,IM.Unsafe) as x: return stamp_all([f('PP-01','FAIL',f'the proof could not be checked: {type(x).__name__}: {str(x)[:200]}',fault='input')],art)
def png_size(b):
    """(width, height) from the header of a PNG, or None. No decoding."""
    return (int.from_bytes(b[16:20],'big'),int.from_bytes(b[20:24],'big')) if len(b)>=33 and b[:8]==b'\x89PNG\r\n\x1a\n' and b[12:16]==b'IHDR' else None

def _verify(p,q,M,L,A,read,observed,exe_now,shots,size_of,f):
    F=[]; MAXN=12
    def fails(rule,reasons,fault,unit='proof',units=(),at=''):
        for n,r in enumerate(reasons[:MAXN]): F.append(f(rule,'FAIL',r+(f' (and {len(reasons)-MAXN} more)' if n==MAXN-1 and len(reasons)>MAXN else ''),units=units,unit=unit,fault=fault,at=f'{at or rule}/{n}'))
        return bool(reasons)
    # ---- PP-10 and the frame of PP-01: nothing can be read from a proof of another shape
    odd=shape(p)
    if not isinstance(p,dict) or p.get('format')!=FORMAT or p.get('version')!=VERSION: return [f('PP-01','FAIL','this is not a render-proof-1 of this version',fault='format')]
    extra=[(a,b) for a,b in odd if 'carries' in b]; lack=[(a,b) for a,b in odd if 'carries' not in b]
    private=IM.private_strings(p)
    if not fails('PP-10',[f'{a} {b}' for a,b in extra]+[f'{a} holds {b}: a proof names files by hash only' for a,b in private],'self-reported' if extra else 'location'): F.append(f('PP-10','PASS','only the keys of a render-proof-1; no location',units=['keys','locations'],unit='checks'))
    if lack: return F+[f('PP-01','FAIL',f'{a} {b}',fault='incomplete',at=f'incomplete/{n}') for n,(a,b) in enumerate(lack[:MAXN])]
    # ---- PP-01 bound to this request
    R=[]; ar=A['request']; pr=p['request']
    if p['seal']!=seal(p): R.append('the proof was changed after it was sealed')
    if digest({k:v for k,v in q.items() if k not in('id','manifest_rev')})[:24]!=q.get('id'): R.append('the request handed in is not the request its id names (it was edited)')
    if pr['id']!=q.get('id'): R.append(f"the proof is for request {str(pr['id'])[:24]}, not {q.get('id')}")
    for k in ('artifact','sha256','fingerprint','version'):
        if pr[k]!=ar.get(k): R.append(f'the proof names another {k} of the request than the one on record')
    if set(p['rates'])!=set(q['rates']) or set(p['scene'])!=set(q['rates']): R.append(f"the proof covers the rates {sorted(p['rates'])} with scenes for {sorted(p['scene'])}; the request asks for {sorted(q['rates'])}")
    if not set(q['rates'])<=set(RATES) or not q['rates']: R.append(f"the request asks for rates that are not exported: {sorted(q['rates'])}")
    if p['size']!=q['size']: R.append(f"the proof is for {p['size']}; the request asks for {q['size']}")
    R+=[f'the request does not stand now: {x}'[:300] for x in ar.get('problems',['the authority does not say whether the request stands'])]
    if fails('PP-01',R,'other-request'): return F
    F.append(f('PP-01','PASS',f"sealed, for request {q['id']} as on record, rates {sorted(q['rates'])}, {q['size'][0]} x {q['size'][1]}",units=sorted(q['rates']),unit='rates'))
    rates=sorted(q['rates'],key=int)
    # ---- PP-02 exactly the inputs; PP-03 each approved then and now
    AI=A['inputs']; want={q['inputs'][r]['id']:(r,q['inputs'][r]) for r in REQUEST_ROLES}; want.update({d['id']:('design',d) for d in q['inputs']['designs']})
    bound={i:a for i,a in AI.items() if a.get('role') in BOUND_ROLES}; R=[]
    if L.get('request')!=q['id'] or enc(L.get('inputs'))!=enc(q['inputs']): R.append('the layer ledger is for another request or other inputs')
    led=[i for i,a in bound.items() if a['role']=='ledger']
    if len(led)!=1: R.append(f'{len(led)} layer ledgers are bound to this request on record; exactly one is needed')
    rasters={(l['raster']['id'],l['raster']['sha256']) for r in rates for x in L['rates'][r] for l in x['layers']}
    for i,h in sorted(rasters):
        if i not in bound or bound[i].get('sha256')!=h or bound[i].get('role') not in('cel','plate'): R.append(f'{i}: the ledger names a cel that is not on record with that hash')
    need=set(want)|set(bound); have=[x['id'] for x in p['inputs']]; twice=sorted(i for i,n in Counter(have).items() if n>1)
    R+=[f'{i}: named twice in the proof' for i in twice]+[f'{i}: an input the request needs ({(want.get(i) or (bound[i]["role"],))[0]}) is not in the proof' for i in sorted(need-set(have))]
    R+=[f"{i}: used by the render and not an input of the request ({next(x['role'] for x in p['inputs'] if x['id']==i)})" for i in sorted(set(have)-need)]
    if not fails('PP-02',R,'inputs',unit='inputs'): F.append(f('PP-02','PASS',f'{len(need)} inputs: {len(want)} of the request, the ledger and {len(bound)-1} cels and plates',units=sorted(have),required=sorted(need),unit='inputs'))
    R=[]
    for x in p['inputs']:
        i=x['id']; a=AI.get(i)
        if i not in need: continue
        if a is None: R.append(f'{i}: the manifest holds no such file now'); continue
        if x['approval']!='approved': R.append(f"{i}: it was {x['approval']!r} when the render ran, not approved")
        role,named=want.get(i,(a.get('role'),None)); now=dict(role=role,kind=a.get('kind'),version=a.get('version'),fingerprint=a.get('fingerprint'),sha256=a.get('sha256'))
        diff=[k for k in now if x[k]!=now[k]]+([k for k in ('kind','version','fingerprint','sha256') if named[k]!=now[k]] if named else [])
        if diff: R.append(f"{i}: stale: the render used another {', '.join(sorted(set(diff)))} than the file on record now")
        R+=[f'{i}: not approved now: {y}'[:300] for y in a.get('problems',['the authority does not say whether it is approved'])]
    if not fails('PP-03',R,'unapproved',unit='inputs'): F.append(f('PP-03','PASS',f"{len(need)} inputs approved at manifest revision {p['authority_at']['manifest_rev']} and the same approved files now",units=sorted(set(have)&need),required=sorted(need),unit='inputs'))
    # ---- PP-04 scene
    R=[]; judged=[]
    for r in rates:
        a=(A.get('scene') or {}).get(r)
        if a is None: continue
        judged.append(r)
        if p['scene'][r]['sha256']!=a.get('sha256') or not _hex(a.get('sha256')): R.append(f'[{r}] the scene rendered is not the approved scene: it changed after approval')
        R+=[f'[{r}] the scene is not approved now: {y}'[:300] for y in a.get('problems',['the authority does not say whether it is approved'])]
    if not fails('PP-04',R,'scene',unit='rates'): F.append(f('PP-04','PASS',f'the scene of {len(judged)} of {len(rates)} rates is the approved one'+('' if judged==rates else ': no approved scene is on record for the rest'),units=judged,required=rates,unit='rates'))
    # ---- PP-05 backend
    R=[]; b=p['backend']; ab=A['backend']; U=['name','version','executable on record']
    for k in ('name','version','exe_sha256'):
        if b[k]!=ab.get(k) or not b[k]: R.append(f"the backend's {k} in the proof is not the one named for this render")
    if not _hex(b['exe_sha256']): R.append('the proof gives no executable hash')
    if exe_now is not None:
        U.append('executable now')
        if exe_now!=b['exe_sha256']: R.append('the executable is not the one the proof records: its hash differs')
    if not fails('PP-05',R,'backend',unit='checks'): F.append(f('PP-05','PASS',f"{b['name']} {b['version']}, executable {b['exe_sha256'][:12]}",units=U,unit='checks'))
    # ---- PP-06 the clock's frames; PP-07 each on its sample with its cels
    C,E=expected_frames(M,rates,shots); R=[]
    if p['native']!=dict(hz=_frac(C.hz),samples_n=C.samples_n): R.append(f"the proof was made on another native clock ({p['native']}) than the movement's ({_frac(C.hz)}, {C.samples_n} samples)")
    if fails('PP-06',R,'clock'): return F
    pics={}; keyof={}; good={}
    for r in rates:
        fps=int(r); want_rows=E[r]; Q=q['rates'][r]; P=p['rates'][r]; got=P['frames']; R6=[]; R7=[]
        if Q.get('fps')!=[fps,1] or Q.get('frames_n')!=len(want_rows) or [(x['n'],x['i']) for x in Q['frames']]!=[(x['n'],x['i']) for x in want_rows]: R6.append('the request itself does not hold the frames of the clock')
        if any(w['shot'] is not None and w['shot']!=x.get('shot') for w,x in zip(want_rows,Q['frames'])): R6.append('the request puts frames in other shots than the shot list')
        if P['fps']!=[fps,1]: R6.append(f"the proof gives {P['fps']} frames a second for this rate")
        if P['sampled_from']!='native': R7.append(f"the rate was made from {P['sampled_from']!r}, not sampled from the native movement: no rate is made from another")
        ns=[x['n'] for x in got]; wn=[x['n'] for x in want_rows]; cnt=Counter(map(repr,ns))
        if not all(type(n) is int for n in ns): R6.append('a frame number is not a whole number')
        miss=sorted(set(wn)-set(ns)); more=sorted(set(n for n in ns if type(n) is int)-set(wn)); dup=sorted(n for n in set(ns) if cnt[repr(n)]>1)
        if miss: R6.append(f'{len(miss)} frames of the clock are missing: {miss[:8]}')
        if more: R6.append(f'{len(more)} frames are in the proof that the clock does not have: {more[:8]}')
        if dup: R6.append(f'{len(dup)} frames are in the proof more than once: {dup[:8]}')
        if P['frames_n']!=len(got) or (not (miss or more or dup) and ns!=wn): R6.append('the frames are out of order, or their count is not the count stated')
        if not R6:
            for x,w,qf,lf in zip(got,want_rows,Q['frames'],L['rates'][r]):
                n=w['n']
                if x['i']!=w['i']: R7.append(f"frame {n} was rendered from sample {x['i']}; the clock puts it on sample {w['i']}"); continue
                if x['time']!=w['time']: R6.append(f"frame {n} is timed at {x['time']}; the clock puts it at {w['time']}"); continue
                if x['shot']!=qf['shot']: R7.append(f"frame {n} is given to shot {x['shot']!r}; the request puts it in {qf['shot']!r}"); continue
                if (lf.get('n'),lf.get('i'))!=(n,w['i']): R7.append(f'frame {n}: the ledger on record holds another frame or sample there'); continue
                if enc(x['cels'])!=enc(cels_of(L,r,n)): R7.append(f'frame {n} was put together from other cels, or cels drawn for another sample, than the ledger gives it'); continue
                keyof[r,n]=sha(enc([[c['layer'],c['sha256']] for c in cels_of(L,r,n)])); pics[r,n]=x['output']['sha256']
            if len(L['rates'][r])!=len(want_rows): R7.append('the ledger on record does not cover the frames of the clock')
        good[r]=not (R6 or R7)
        if not fails('PP-06',[f'[{r}] {x}' for x in R6],'frames',unit='frames',at=f'{r}:frames'): F.append(f('PP-06','PASS',f'{len(wn)} frames, each at its time on the clock [{r}]',units=[n for n in ns if type(n) is int],required=wn,unit='frames',at=r))
        if not fails('PP-07',[f'[{r}] {x}' for x in R7],'sample',unit='frames',at=f'{r}:samples') and not R6: F.append(f('PP-07','PASS',f'{len(wn)} frames, each on its native sample (every {C.export_step(fps)} of {_frac(C.hz)}) with the ledger\'s cels [{r}]',units=ns,required=wn,unit='frames',at=r))
    # ---- PP-08 outputs
    W,H=q['size']; labels=lambda K:sorted(f'{r}:{n}' for r,n in K)
    R=[]; read_ok=[]
    for r in rates:
        for x in p['rates'][r]['frames']:
            o=x['output']; n=x['n']
            if not _hex(o['sha256']) or o['ref']!=f"im:frame:{o['sha256']}": R.append(f'[{r}] frame {n}: the output is not named by its hash'); continue
            if (o['width'],o['height'])!=(W,H) or type(o['bytes']) is not int or o['bytes']<=0: R.append(f"[{r}] frame {n}: the output is recorded as {o['width']} x {o['height']}, {o['bytes']} bytes; the request asks for {W} x {H}"); continue
            if read is None: continue
            try: raw=read(o['sha256'])
            except (OSError,ValueError) as e: R.append(f'[{r}] frame {n}: the output could not be read safely: {str(e)[:120]}'); continue
            if raw is None: R.append(f'[{r}] frame {n}: no output is kept under its hash'); continue
            if sha(raw)!=o['sha256']: R.append(f'[{r}] frame {n}: the output kept is not the file the proof was made for: it was changed or swapped after the proof'); continue
            if len(raw)!=o['bytes'] or size_of(raw)!=(W,H): R.append(f'[{r}] frame {n}: the file itself is {size_of(raw)} and {len(raw)} bytes, not what is recorded and asked for'); continue
            read_ok.append((r,n))
    allf=[(r,x['n']) for r in rates for x in E[r]]
    if not fails('PP-08',R,'output',unit='frames'): F.append(f('PP-08','PASS',f'{len(read_ok)} of {len(allf)} outputs read back under their hash, unchanged, {W} x {H}'+('' if read is not None else ': the bytes were not given, so none was judged'),units=labels(read_ok),required=labels(allf),unit='frames'))
    # ---- PP-12 the decoded slot, and an independent reading of it
    R=[]; seen=[]; dec={}
    for r in rates:
        for x in p['rates'][r]['frames']:
            d=x['decoded']
            if d is not None and (not _hex(d['sha256']) or d['by']['name']==p['backend']['name']): R.append(f"[{r}] frame {x['n']}: the decoded-pixel slot is filled by the backend itself, or with no hash: self-reported")
    if observed is not None:
        ob=observed.get('observer') or {}
        if not ob.get('name') or not ob.get('version') or ob.get('name')==p['backend']['name']: R.append('the decoded frames were read by nobody named, or by the backend itself: not independent')
        for r in rates:
            rows={x['n']:x for x in p['rates'][r]['frames'] if type(x['n']) is int}
            for o in (observed.get('frames') or {}).get(r,[]):
                x=rows.get(o.get('n'))
                if x is None: R.append(f"[{r}] frame {o.get('n')}: a reading of a frame the proof does not have"); continue
                if o.get('file_sha256')!=x['output']['sha256']: R.append(f"[{r}] frame {o['n']}: the decoder read another file than the proof's output"); continue
                if (o.get('width'),o.get('height'))!=(W,H) or not _hex(o.get('decoded_sha256')): R.append(f"[{r}] frame {o['n']}: decoded as {o.get('width')} x {o.get('height')}, not {W} x {H}, or with no pixel hash"); continue
                if x['decoded'] is not None and x['decoded']['sha256']!=o['decoded_sha256']: R.append(f"[{r}] frame {o['n']}: the worker's decoded-pixel hash is not what the independent decoder read"); continue
                seen.append((r,o['n'])); dec[r,o['n']]=o['decoded_sha256']
    full=observed is not None and not R and set(seen)==set(allf) and len(seen)==len(allf)
    if not fails('PP-12',R,'decoded',unit='frames'): F.append(f('PP-12','PASS' if full else 'NEEDS REVIEW',f'{len(seen)} of {len(allf)} frames decoded by an independent decoder'+('' if full else ': until all are, the decoded-pixel slot is a claim'),units=labels(seen),required=labels(allf),unit='frames'))
    # ---- PP-09 one picture for one set of cels
    if all(good.values()):
        pic=dec if full else pics; by_pic=defaultdict(set); by_key=defaultdict(set)
        for k,h in pic.items(): by_pic[h].add(keyof[k]); by_key[keyof[k]].add(h)
        same=sorted(k for k,h in pic.items() if len(by_pic[h])>1); split=sorted(k for k,h in pic.items() if len(by_key[keyof[k]])>1)
        if same: fails('PP-09',[f"{len(same)} frames share one picture although the ledger gives them different cels: frames were repeated, or drawn from another sample: {labels(same)[:10]}"],'duplicate',unit='frames',units=labels(same))
        if split and full: fails('PP-09',[f"{len(split)} frames have the same cels and different decoded pictures: not the same render of the same sample at every rate: {labels(split)[:10]}"],'split',unit='frames',units=labels(split))
        elif split: F.append(f('PP-09','NEEDS REVIEW',f'{len(split)} frames have the same cels and different output bytes; whether the pictures differ needs the decoded frames: {labels(split)[:10]}',units=labels(split),unit='frames',fault='split-bytes'))
        if not same and not split: F.append(f('PP-09','PASS',f"{len(pic)} frames, {len(by_key)} different sets of cels, {len(by_pic)} different {'decoded pictures' if full else 'output files'}: one for each",units=labels(pic),required=labels(allf),unit='frames'))
    # ---- PP-11 settings (declared), PP-13 the picture
    need_s=A.get('settings') or SETTINGS
    if p['settings']!=need_s or any(type(p['settings'].get(k)) is not type(v) for k,v in need_s.items()): fails('PP-11',[f"the worker declares the settings {p['settings']}; this render needs {need_s}"],'settings')
    else: F.append(f('PP-11','NEEDS REVIEW',f'the worker declares the settings this render needs ({len(need_s)}); a declaration is not a measurement',units=sorted(need_s),unit='settings',kind='declared'))
    F.append(f('PP-13','NEEDS REVIEW','not judged here: a proof shows which files came back for which request, never what they show. The picture gate must judge the decoded frames with an independent observer',units=[],required=labels(allf),unit='frames',kind='proxy'))
    return F

def status(F):
    """what a set of findings of verify() amounts to. There is no pass: the best is delivery, with the picture still to be reviewed."""
    if not F or any(x['verdict']=='FAIL' for x in F): return 'REFUSED'
    ok={r for r in DELIVERY if any(x['rule']==r for x in F) and all(x['verdict']=='PASS' for x in F if x['rule']==r)}
    return 'DELIVERED AS REQUESTED; PICTURE NEEDS REVIEW' if ok==set(DELIVERY) else 'NOT PROVEN; NEEDS REVIEW'

# ================================================================ the authority, from the manifest as it stands
def authority(m,policy,request_id,ledger_id,backend,scene=None,settings=None):
    """what verify() holds a proof to, read from the manifest now and from nothing the worker wrote.
    backend: {name, version, exe_sha256} as the trusted caller names it (render/worker.py takes the executable hash the same way).
    scene: {rate: sha256} worked out again from the approved ledger (scene_identity(*bloodshot_scene.plan(...))), or None: PP-04 is then not judged."""
    import request as RQ
    a=m.d['artifacts']; q=RQ._read(m,request_id); name=lambda i,role,problems:dict(role=role,kind=a[i]['kind'],version=a[i]['version'],fingerprint=a[i]['fp'],sha256=a[i]['sha256'],problems=list(problems))
    if request_id not in a or ledger_id not in a or not isinstance(q,dict): raise Refused(['the request or the ledger is not on record'])
    I={q['inputs'][r]['id']:name(q['inputs'][r]['id'],r,RQ._approved(m,policy,r,q['inputs'][r]['id'])) for r in RQ.ROLES}
    for d in q['inputs']['designs']: I[d['id']]=name(d['id'],'design',RQ._approved(m,policy,'design',d['id'],owner=True))
    par=[x['id'] for x in a[ledger_id]['parents']]; bound=request_id in par
    I[ledger_id]=name(ledger_id,'ledger',RQ._approved(m,policy,'layer artwork',ledger_id,owner=True)+([] if bound else ['the ledger is not made from this request']))
    for i in par:
        if i!=request_id: I[i]=name(i,'cel',RQ._approved(m,policy,'cel',i)+([] if any(x['id']==request_id for x in a[i]['parents']) else ['the cel is not made for this request']))
    ok=RQ.permitted(m,policy,request_id)
    return dict(manifest_rev=m.d.get('rev'),request=dict(artifact=request_id,sha256=a[request_id]['sha256'],fingerprint=a[request_id]['fp'],version=a[request_id]['version'],problems=list(ok)),inputs=I,
                scene=None if scene is None else {r:dict(sha256=h,problems=list(I[ledger_id]['problems'])) for r,h in scene.items()},backend=dict(backend),settings=settings)

def _r(id,controls,faults,unit='frames'): return dict(id=id,family='render-proof',purpose=WHAT[id],applies_to=['frame','layer'] if unit=='frames' else ['studio'],inputs=['render-proof-1','render-1','motion-3','bloodshot-layer-assets-1','manifest','private store'],unit=unit,tolerance='exact',
                                tolerance_source='exact comparison; contract 2.1 items 1 and 4',department='render',severity='blocking',controls=['e5_render_proof:'+x for x in controls],faults=['e5_render_proof:'+x for x in faults],checker='render/proof.py')
OK='test_control_delivered'
REGISTRY=[_r('PP-01',[OK],['test_reused_for_another_request','test_reused_for_another_rate','test_edited_after_seal','test_request_edited'],'proof'),
          _r('PP-02',[OK],['test_input_not_in_request','test_input_missing','test_input_twice'],'inputs'),
          _r('PP-03',[OK,'test_authority_control'],['test_unapproved_at_render','test_unapproved_now','test_stale_input','test_authority_unapproved'],'inputs'),
          _r('PP-04',[OK],['test_scene_changed_after_approval','test_scene_not_on_record'],'rates'),
          _r('PP-05',[OK],['test_other_executable','test_executable_changed_now'],'checks'),
          _r('PP-06',[OK,'test_control_shots'],['test_frame_missing','test_frame_extra','test_frame_twice','test_frame_retimed','test_other_native_clock']),
          _r('PP-07',[OK],['test_other_sample','test_rate_made_from_another','test_other_cels','test_cel_drawn_for_other_sample']),
          _r('PP-08',[OK],['test_output_swapped_after_proof','test_output_missing','test_output_wrong_size','test_outputs_not_given']),
          _r('PP-09',[OK,'test_control_holds'],['test_frames_duplicated_to_fake_rate','test_same_cels_other_pixels']),
          _r('PP-10',[OK],['test_self_reported_landmarks','test_self_reported_labels','test_private_path_in_proof','test_emit_refuses_landmarks'],'checks'),
          _r('PP-11',[OK],['test_other_settings'],'settings'),
          _r('PP-12',['test_control_observed'],['test_backend_fills_decoded_slot','test_observer_is_backend','test_decoded_differs','test_observed_partly']),
          _r('PP-13',[OK,'test_control_observed'],['test_picture_never_passes'])]
