"""LAYER STACK CHECKER AND FRAME EXPORT. A finished picture is separate layers put on top of each other in a fixed order.
A layer stack says, for one shot, which picture every layer uses on every frame. This tool checks the stack, composites it the same
way every time, writes the frames as numbered PNG files, and can tell later whether an export is still what its inputs produce.
Findings {rule, verdict, shot, frames, expected, observed}. Rules version: see RULES.
LAY-01 well formed    the stack can be read, 24 frames a second, sRGB8, layers bottom to top in the allowed order of kinds
LAY-02 files          every file is there, is a PNG that decodes, is exactly the canvas size and has the declared sha256;
                      every layer above the bottom has an alpha channel
LAY-03 no holes       the bottom layer is fully opaque on every frame, so nothing can show through the finished picture
LAY-04 repeatable     every frame can be composited, and compositing it twice gives the same pixels byte for byte
LAY-05 shown          a character or effects layer is not fully transparent where its exposure sheet shows a drawing;
                      a layer that never puts a visible pixel in the picture is looked at by a person
EXPORT-01 export      the export folder holds exactly the frames its manifest lists, unchanged, and no input has changed since
No video is encoded and no outside program is run: frames only. The format (layers-1), the settings and the choices are in finish/README.md.
python3 finish/layers.py check STACK.json | export STACK.json OUT_DIR | verify OUT_DIR/export.json     exit 0 PASS, 1 FAIL, 3 NEEDS REVIEW, 2 wrong use"""
import sys,os,json,shutil,tempfile,posixpath
from collections import OrderedDict
from pathlib import Path
import numpy as np,cv2
sys.path.insert(0,str(Path(__file__).resolve().parent))
import exposure as E
from exposure import rec,Malformed,Unreadable,isint,ishash,sha256,span,some,inside

RULES='lay-3'
FORMAT='layers-1'
EXPORT_FORMAT='export-1'
FPS=24
COLOUR='sRGB8'
KINDS=('background','background-overlay','character','effects','foreground')      # the only order allowed, bottom to top
# the kind an exposure sheet layer must have to be used by a stack layer of each kind
SHEET_KIND={'background':('background','camera'),'background-overlay':('background','camera'),'character':('character',),'effects':('effects',),'foreground':('background','camera')}
MAX_SIDE=16384                  # the widest or tallest canvas accepted, in pixels
KEEP=16                         # decoded pictures kept in memory at once
PNG_LEVEL=3                     # compression of exported frames (lossless at any level; fixed so the same pixels give the same file)
MANIFEST='export.json'          # the name of the export's manifest (manifest.json is the studio runner's own name)
NAME='frame_{:05d}.png'

class StackError(ValueError): pass
PLACE_SCALE=(0.25,4.0)          # the smallest and largest scale a placement may give a picture
def place_ok(q): return q is None or (isinstance(q,list) and len(q)==3 and all(isinstance(v,(int,float)) and not isinstance(v,bool) and v==v and abs(v)<1e6 for v in q) and PLACE_SCALE[0]<=q[0]<=PLACE_SCALE[1])
def placed(a,q):
    """a picture (BGRA, straight alpha) moved for the camera: x' = s*x + tx, y' = s*y + ty with q = [s, tx, ty]. Colour is carried
    weighted by alpha, so a soft edge does not pick up a dark fringe. The picture itself is not changed: this is where the camera puts it."""
    if q is None or (q[0]==1 and q[1]==0 and q[2]==0): return a
    h,w=a.shape[:2]; M=np.array([[q[0],0,q[1]],[0,q[0],q[2]]],np.float64); al=a[...,3].astype(np.float32); pm=a[...,:3].astype(np.float32)*(al[...,None]/255.0)
    al2=cv2.warpAffine(al,M,(w,h),flags=cv2.INTER_LINEAR,borderMode=cv2.BORDER_CONSTANT,borderValue=0); pm2=cv2.warpAffine(pm,M,(w,h),flags=cv2.INTER_LINEAR,borderMode=cv2.BORDER_CONSTANT,borderValue=0)
    out=np.zeros_like(a); A=np.clip(np.rint(al2),0,255).astype(np.uint8); nz=al2>0.5; out[...,3]=np.where(nz,A,0)
    out[...,:3][nz]=np.clip(np.rint(pm2[nz]*(255.0/al2[nz][:,None])),0,255).astype(np.uint8); return out

def over(dst,src):
    """plain "over" with straight alpha, in whole numbers: out = (src * a + dst * (255 - a) + 127) // 255. dst is an opaque
    picture (h,w,3), src has four channels, the last is alpha. Done on the stored sRGB values, with no conversion."""
    a=src[...,3:4].astype(np.uint32)
    return ((src[...,:3].astype(np.uint32)*a+dst.astype(np.uint32)*(255-a)+127)//255).astype(np.uint8)

class Stack:
    """a layer stack read from disk. bad: [(rule, what is wrong)] found while reading it and the exposure sheets it points to.
    When bad is empty, lookup[layer][frame] is (file, sha256) of the picture that layer uses on that frame."""
    def __init__(s,path):
        s.path=Path(path); s.base=s.path.parent
        try: raw=s.path.read_bytes()
        except OSError: raise Malformed('the file is missing or cannot be opened')
        try: s.d=E.parse_json(raw.decode('utf-8'))
        except UnicodeDecodeError: raise Malformed('it is not text')
        s.sha=sha256(raw); s.cache=OrderedDict(); s.lookup=[]; s.drawing=[]; s.sheets={}; s.place={}; s.bad=[('LAY-01',p) for p in s._form()]
        if not s.bad: s._sheets()
        if not s.bad: s.shot=s.d['shot']; s.frames=s.d['frames']; s.w,s.h=s.d['canvas']; s.names=[l['name'] for l in s.d['layers']]; s.kinds=[l['kind'] for l in s.d['layers']]
    def _form(s):
        d=s.d; P=[]
        if not isinstance(d,dict): return ['the stack is not a block of named values']
        if d.get('format')!=FORMAT: P.append(f'the format is {d.get("format")!r}, not {FORMAT!r}')
        if not isinstance(d.get('shot'),str) or not d['shot'].strip(): P.append('the shot id is missing')
        c=d.get('canvas')
        if not (isinstance(c,list) and len(c)==2 and all(isint(v) and 0<v<=MAX_SIDE for v in c)): P.append(f'the canvas is {c!r}, not [width, height] in whole pixels from 1 to {MAX_SIDE}')
        if d.get('colour')!=COLOUR: P.append(f'the colour is {d.get("colour")!r}; only {COLOUR} is handled')
        if not isint(d.get('fps')) or d['fps']!=FPS: P.append(f'fps is {d.get("fps")!r}; finished film is always {FPS}')
        N=d.get('frames')
        if not isint(N) or not 1<=N<=E.MAX_FRAMES: P.append(f'the frame count is {N!r}, not a whole number from 1 to {E.MAX_FRAMES}'); N=None
        H=d.get('files',{})
        if not isinstance(H,dict) or not all(ishash(v) for v in H.values()): P.append('the files table does not give every file a sha256 of 64 small hex letters'); H={}
        L=d.get('layers'); names=set()
        if not isinstance(L,list) or not L: return P+['there are no layers']
        for k,l in enumerate(L):
            if not isinstance(l,dict) or not isinstance(l.get('name'),str) or not l['name'].strip(): P.append(f'layer number {k+1} from the bottom has no name'); continue
            n=l['name']
            if n in names: P.append(f'the layer name {n} is used twice')
            names.add(n)
            if l.get('kind') not in KINDS: P.append(f'layer {n} has the kind {l.get("kind")!r}; known kinds are {", ".join(KINDS)}')
            if 'place' in l and (l.get('kind') not in ('character','effects') or not isinstance(l['place'],list) or (N is not None and len(l['place'])!=N) or not all(place_ok(q) for q in l['place'])): P.append(f'layer {n}: place must be a list with one entry a frame, each null or [scale, x, y] with a scale from {PLACE_SCALE[0]} to {PLACE_SCALE[1]}, and only a character or effects layer may have one')
            if ('images' in l)==('exposure' in l): P.append(f'layer {n} must have either a list of images, one a frame, or a reference to an exposure sheet layer, and not both'); continue
            if 'images' in l:
                I=l['images']
                if not isinstance(I,list) or (N is not None and len(I)!=N): P.append(f'layer {n} lists {len(I) if isinstance(I,list) else "no"} images; the shot has {N} frames and every frame needs one'); continue
                for f in sorted({str(f) for f in I if inside(f) is None}): P.append(f'layer {n}: the path {f} is not a path inside the folder of the stack')
                for f in sorted({f for f in I if inside(f) is not None and f not in H}): P.append(f'layer {n}: the file {f} has no sha256 in the files table')
            else:
                x=l['exposure']
                if not isinstance(x,dict) or inside(x.get('sheet')) is None or not ishash(x.get('sha256')) or not isinstance(x.get('layer'),str): P.append(f'layer {n}: the exposure reference needs sheet (a path inside the folder of the stack), sha256 of that sheet, and layer (a layer name in it)')
        K=[l.get('kind') for l in L if isinstance(l,dict)]
        if all(k in KINDS for k in K) and len(K)==len(L):
            if K[0]!='background': P.append(f'the bottom layer is {L[0].get("name")}, kind {K[0]}; the bottom layer must be the background')
            if K.count('background')>1: P.append(f'{K.count("background")} layers are of kind background; there is one background, and what lies over it is a background-overlay')
            for a,b in zip(L,L[1:]):
                if KINDS.index(b['kind'])<KINDS.index(a['kind']): P.append(f'layer {b.get("name")} ({b["kind"]}) lies above layer {a.get("name")} ({a["kind"]}); the order from the bottom is {", then ".join(KINDS)}')
        return P
    def _sheets(s):
        d=s.d; N=d['frames']
        for l in d['layers']:
            n=l['name']
            s.place[n]=l.get('place')
            if 'images' in l: s.lookup.append([(inside(f),d['files'][f]) for f in l['images']]); s.drawing.append(None); continue
            x=l['exposure']; rel=inside(x['sheet']); here=posixpath.dirname(rel)
            if rel not in s.sheets:
                try: raw=(s.base/rel).read_bytes()
                except OSError: s.bad.append(('LAY-02',f'layer {n}: the exposure sheet {rel} is missing or cannot be opened')); continue
                if sha256(raw)!=x['sha256']: s.bad.append(('LAY-02',f'layer {n}: the exposure sheet {rel} is not the one the stack was written for (its sha256 starts {sha256(raw)[:12]}, the stack says {x["sha256"][:12]})')); continue
                try: sheet=E.parse_json(raw.decode('utf-8'))
                except (Malformed,UnicodeDecodeError) as e: s.bad.append(('LAY-01',f'layer {n}: the exposure sheet {rel} cannot be read: {e}')); continue
                P=E.problems(sheet)
                if P: s.bad.append(('LAY-01',f'layer {n}: the exposure sheet {rel} is malformed: {P[0]}')); continue
                s.sheets[rel]=(sheet,x['sha256'])
            sheet,h=s.sheets[rel]
            if h!=x['sha256']: s.bad.append(('LAY-01',f'layer {n}: the stack gives the sheet {rel} two different sha256 values')); continue
            if sheet['shot']!=d['shot'] or sheet['frames']!=N: s.bad.append(('LAY-01',f'layer {n}: the exposure sheet {rel} is for shot {sheet["shot"]} with {sheet["frames"]} frames; the stack is shot {d["shot"]} with {N} frames')); continue
            sl=next((q for q in sheet['layers'] if q['name']==x['layer']),None)
            if sl is None: s.bad.append(('LAY-01',f'layer {n}: the exposure sheet {rel} has no layer named {x["layer"]}')); continue
            if sl['kind'] not in SHEET_KIND[l['kind']]: s.bad.append(('LAY-01',f'layer {n} is a {l["kind"]} layer but takes its drawings from the sheet layer {sl["name"]}, which is of kind {sl["kind"]}')); continue
            D,_=E.layout(sl,N); T={q['id']:q for q in sheet['drawings']}; OFF=E.off_frames(sl,N); none=E.stretches([q is None and k not in OFF for k,q in enumerate(D)])
            if OFF and l['kind'] not in ('character','effects'): s.bad.append(('LAY-01',f'layer {n} is a {l["kind"]} layer; only a character or effects layer can be out of the picture, and the sheet layer {sl["name"]} is on {len(OFF)} frame(s)')); continue
            if none: s.bad.append(('LAY-01',f'layer {n}: the sheet layer {sl["name"]} does not show exactly one drawing on {E.said(none)}')); continue
            files=['' if q is None else inside(posixpath.join(here,T[q]['file'])) if inside(T[q]['file']) else None for q in D]      # '' = out of the picture on that frame
            if None in files: s.bad.append(('LAY-01',f'layer {n}: drawing {D[files.index(None)]} in the sheet is named by a path that is absolute or leaves its folder')); continue
            s.lookup.append([None if q is None else (f,T[q]['sha256']) for f,q in zip(files,D)]); s.drawing.append(D)
    def inputs(s):
        """every file the frames are made from: the exposure sheets and every picture any frame uses -> sorted [(file, sha256)]"""
        return sorted({(r,h) for r,(_,h) in s.sheets.items()}|{k for L in s.lookup for k in L if k is not None})
    def picture(s,rel,sha):
        """the decoded picture (BGRA, whether the file has alpha). Refuses a file that is not the one named, or not the canvas size."""
        k=(rel,sha)
        if k in s.cache: s.cache.move_to_end(k); return s.cache[k]
        a,alpha,got=E.read_picture(s.base/rel)
        if got!=sha: raise Unreadable(f'{rel} is not the file that was named: its sha256 starts {got[:12]}, the one named starts {sha[:12]}')
        if (a.shape[1],a.shape[0])!=(s.w,s.h): raise Unreadable(f'{rel} is {a.shape[1]} by {a.shape[0]} pixels, the canvas is {s.w} by {s.h}')
        s.cache[k]=(a,alpha)
        if len(s.cache)>KEEP: s.cache.popitem(last=False)
        return a,alpha
    def frame(s,n):
        """frame n composited bottom to top -> uint8 (h,w,3) in blue, green, red order (the order the PNG writer wants)"""
        if s.bad: raise StackError(s.bad[0][1])
        if not isint(n) or not 0<=n<s.frames: raise StackError(f'there is no frame {n}; the shot has frames 0 to {s.frames-1}')
        out=np.zeros((s.h,s.w,3),np.uint8)
        for li,L in enumerate(s.lookup):
            if L[n] is None: continue                                # this layer is out of the picture on this frame
            a,alpha=s.picture(*L[n]); q=s.place.get(s.names[li])
            if q and q[n] is not None: a=placed(a,q[n])
            if li and not alpha: raise Unreadable(f'layer {s.names[li]}: {L[n][0]} has no alpha channel, so it would cover everything under it')
            out=over(out,a)
        return out
    def seen(s,n):
        """which layers put a visible pixel in frame n: a pixel that is not fully transparent and not behind a fully opaque pixel of a layer above"""
        hid=np.zeros((s.h,s.w),bool); out=[False]*len(s.lookup)
        for li in range(len(s.lookup)-1,-1,-1):
            if s.lookup[li][n] is None: continue
            q=s.place.get(s.names[li]); a=s.picture(*s.lookup[li][n])[0]; a=(placed(a,q[n]) if q and q[n] is not None else a)[...,3]; out[li]=bool(((a>0)&~hid).any()); hid|=a==255
        return out

def composite(stack_path,n):
    """frame n of a stack -> numpy uint8 array (h,w,3), red, green, blue. Plain "over" compositing bottom to top with straight alpha;
    the same inputs always give the same bytes. Raises StackError, Malformed or Unreadable (all ValueError) when the stack or a file is not usable."""
    return np.ascontiguousarray(Stack(stack_path).frame(n)[...,::-1])

def check(stack_path):
    """Judge one layer stack -> findings."""
    sid='?'; W=[0,0]
    try: S=Stack(stack_path)
    except Malformed as x: return [rec('LAY-01','FAIL',sid,W,'a layer stack that can be read',f'the stack cannot be read: {x}')]
    d=S.d
    if isinstance(d,dict) and isinstance(d.get('shot'),str): sid=d['shot']
    if isinstance(d,dict) and isint(d.get('frames')) and 0<d['frames']<=E.MAX_FRAMES: W=[0,d['frames']-1]
    E1=f'a well formed stack: format {FORMAT}, {FPS} frames a second, {COLOUR}, layers from the bottom in the order {", ".join(KINDS)}'; E2='every file is there, is a PNG that decodes, is exactly the canvas size and has the declared sha256; every layer above the bottom has an alpha channel'
    if S.bad: return [rec(r,'FAIL',sid,W,E1 if r=='LAY-01' else E2,t) for r,t in S.bad]
    N=S.frames; F=[rec('LAY-01','PASS',sid,W,E1,f'{len(S.names)} layers from the bottom: '+', '.join(f'{n} ({k})' for n,k in zip(S.names,S.kinds))+f'; canvas {S.w} by {S.h}, {N} frames')]
    # LAY-02: every picture, once
    use={}                                                       # (file, sha256) -> {layer index: [first frame, last frame]}
    for li,L in enumerate(S.lookup):
        for n,k in enumerate(L):
            if k is None: continue
            u=use.setdefault(k,{}).setdefault(li,[n,n]); u[1]=n
    info={}; G=[]
    for k in sorted(use):
        rel,sha=k; who=', '.join(f'layer {S.names[li]} on {span(*fr)}' for li,fr in use[k].items()); fr=[min(a for a,_ in use[k].values()),max(b for _,b in use[k].values())]; info[k]=None
        try: a,alpha,got=E.read_picture(S.base/rel)
        except Unreadable as x: G.append(rec('LAY-02','FAIL',sid,fr,E2,f'{rel} ({who}): {x}')); continue
        bad=[]
        if got!=sha: bad.append(f'its sha256 starts {got[:12]}, the one declared starts {sha[:12]}: the file is not the one the stack was written for')
        if (a.shape[1],a.shape[0])!=(S.w,S.h): bad.append(f'it is {a.shape[1]} by {a.shape[0]} pixels, the canvas is {S.w} by {S.h}')
        if any(li for li in use[k]) and not alpha: bad.append('it has no alpha channel, and it is used above the bottom layer')
        if bad: G.append(rec('LAY-02','FAIL',sid,fr,E2,f'{rel} ({who}): '+'; '.join(bad))); continue
        info[k]=dict(holes=int((a[...,3]<255).sum()),empty=bool(a[...,3].max()==0))
    F+=G or [rec('LAY-02','PASS',sid,W,E2,f'{len(use)} picture(s) and {len(S.sheets)} exposure sheet(s) read; every one is the declared file at {S.w} by {S.h}')]
    # LAY-03: the bottom layer has no hole
    E3='the bottom layer is fully opaque on every frame, so no hole can show through the finished picture'; B=S.lookup[0]
    unknown=E.stretches([info[k] is None for k in B]); holes=E.stretches([info[k] is not None and info[k]['holes']>0 for k in B]); G=[]
    if unknown: G.append(rec('LAY-03','FAIL',sid,[unknown[0][0],unknown[-1][1]],E3,f'layer {S.names[0]} has no usable picture on {E.said(unknown)} (see LAY-02), so a hole cannot be ruled out'))
    if holes: n=holes[0][0]; G.append(rec('LAY-03','FAIL',sid,[holes[0][0],holes[-1][1]],E3,f'layer {S.names[0]} is not fully opaque on {E.said(holes)}; on frame {n} ({B[n][0]}) {info[B[n]]["holes"]} of {S.w*S.h} pixels let what is behind show through'))
    F+=G or [rec('LAY-03','PASS',sid,W,E3,f'layer {S.names[0]}: every pixel of every one of the {N} frames is fully opaque')]
    # LAY-04: every frame composites, and does so the same way twice. Each pass reads the stack and its files again from disk.
    E4='every frame from 0 to the last can be composited, and compositing it twice gives the same pixels byte for byte'; digest=[{},{}]; fault={}; shown=[False]*len(S.names); memo={}; blind=0
    for p in (0,1):
        try: T=Stack(stack_path)
        except Malformed as x: T=None; lost=f'the stack can no longer be read: {x}'
        for n in range(N):
            try:
                if T is None: raise StackError(lost)
                digest[p][n]=sha256(T.frame(n).tobytes())
                if p==0:
                    key=(tuple(L[n] for L in T.lookup),tuple(tuple(q[n]) if q and q[n] is not None else None for q in (T.place.get(nm) for nm in T.names)))
                    if key not in memo: memo[key]=T.seen(n)
                    shown=[a or b for a,b in zip(shown,memo[key])]
            except (Unreadable,StackError) as x: fault.setdefault(n,str(x))
    G=[]
    if fault: R=E.stretches([n in fault for n in range(N)]); blind=len(fault); G.append(rec('LAY-04','FAIL',sid,[R[0][0],R[-1][1]],E4,f'{len(fault)} of {N} frames cannot be composited: {E.said(R)}; frame {min(fault)}: {fault[min(fault)]}'))
    differ=[n for n in range(N) if n not in fault and digest[0].get(n)!=digest[1].get(n)]
    if differ: R=E.stretches([n in differ for n in range(N)]); G.append(rec('LAY-04','FAIL',sid,[R[0][0],R[-1][1]],E4,f'{len(differ)} of {N} frames came out different the second time: {E.said(R)}'))
    F+=G or [rec('LAY-04','PASS',sid,W,E4,f'{N} frames composited twice from disk; every one came out the same both times')]
    # LAY-05: what the sheet says is shown is shown, and every layer is seen at some point
    E5='a character or effects layer is not fully transparent on a frame where its exposure sheet shows a drawing'; G=[]
    for li,L in enumerate(S.lookup):
        if S.drawing[li] is not None and S.kinds[li] in ('character','effects'):
            R=E.stretches([k is not None and info[k] is not None and info[k]['empty'] for k in L])
            if R: n=R[0][0]; G.append(rec('LAY-05','FAIL',sid,[R[0][0],R[-1][1]],E5,f'layer {S.names[li]} is fully transparent on {E.said(R)}; on frame {n} the sheet shows drawing {S.drawing[li][n]} ({L[n][0]}), which has no visible pixel'))
        if not shown[li]: G.append(rec('LAY-05','NEEDS REVIEW',sid,W,'every layer puts a visible pixel in the picture on some frame',f'layer {S.names[li]} ({S.kinds[li]}) never puts a visible pixel in the picture'+(f' on the {N-blind} of {N} frames that could be read' if blind else f' on any of the {N} frames')+': it is fully transparent, or always behind fully opaque pixels of the layers above'))
    if blind and not G: G.append(rec('LAY-05','NEEDS REVIEW',sid,W,E5,f'{blind} of {N} frames could not be read (see LAY-04), so what the layers show there is not known'))
    return F+(G or [rec('LAY-05','PASS',sid,W,E5+'; every layer is seen on some frame',f'all {len(S.names)} layers put visible pixels in the picture; no sheet drawing is an empty picture')])

def export(stack_path,out_dir):
    """Write every frame as a numbered PNG and a manifest (export.json) into out_dir -> the manifest. The stack is checked first:
    a stack that FAILs is not exported. out_dir must be new or empty; nothing is ever written over. The frames are made in a folder
    beside out_dir and moved into place only when all of them and the manifest are written. Raises StackError when nothing was exported."""
    out=Path(out_dir)
    if out.exists() and (not out.is_dir() or any(out.iterdir())): raise StackError(f'the export folder {out.name} already holds files; nothing was written')
    F=check(stack_path); v=E.verdict(F)
    if v=='FAIL': f=next(f for f in F if f['verdict']=='FAIL'); raise StackError(f'the stack fails its check, so nothing was exported: {f["rule"]} {f["observed"]}')
    S=Stack(stack_path)
    if S.bad: raise StackError(f'the stack changed while it was being exported: {S.bad[0][1]}')
    out.parent.mkdir(parents=True,exist_ok=True); stage=Path(tempfile.mkdtemp(prefix='.export-',dir=out.parent))
    try:
        rows=[]
        for n in range(S.frames):
            try: px=S.frame(n)
            except Unreadable as x: raise StackError(f'frame {n} could not be composited, so nothing was exported: {x}')
            ok,buf=cv2.imencode('.png',px,[cv2.IMWRITE_PNG_COMPRESSION,PNG_LEVEL])
            if not ok: raise StackError(f'frame {n} could not be written as a PNG')
            raw=buf.tobytes(); name=NAME.format(n); (stage/name).write_bytes(raw)
            rows.append(dict(n=n,file=name,sha256=sha256(raw),bytes=len(raw),pixels=sha256(np.ascontiguousarray(px[...,::-1]).tobytes())))
        if sha256(S.path.read_bytes())!=S.sha: raise StackError('the stack file changed while it was being exported; nothing was exported')
        man=dict(format=EXPORT_FORMAT,rules=RULES,shot=S.shot,frames=S.frames,canvas=[S.w,S.h],fps=FPS,colour=COLOUR,check=v,
                 stack=dict(file=Path(os.path.relpath(S.path.resolve(),out.resolve())).as_posix(),sha256=S.sha),
                 inputs=[dict(file=f,sha256=h) for f,h in S.inputs()],frame_files=rows,
                 note='stack.file is relative to this folder; inputs are relative to the folder of the stack; pixels is the sha256 of the frame as raw red, green, blue bytes')
        (stage/MANIFEST).write_text(json.dumps(man,indent=1)+'\n',encoding='utf-8')
        if out.exists(): out.rmdir()
        os.replace(stage,out)
    except BaseException: shutil.rmtree(stage,ignore_errors=True); raise
    return man

def verify(manifest_path):
    """Is an export still exactly what its manifest says, and are its inputs unchanged? -> findings, all under EXPORT-01."""
    mp=Path(manifest_path); folder=mp.parent; sid='?'; R='EXPORT-01'; X='the export folder holds exactly the frames its manifest lists, each the right size and hash, and no input has changed since the export'
    try: m=E.read_json(mp)
    except Malformed as x: return [rec(R,'FAIL',sid,[0,0],'an export manifest that can be read',f'the manifest cannot be read: {x}')]
    rows=m.get('frame_files') if isinstance(m,dict) else None; c=m.get('canvas') if isinstance(m,dict) else None
    ok=isinstance(m,dict) and m.get('format')==EXPORT_FORMAT and isint(m.get('frames')) and 1<=m['frames']<=E.MAX_FRAMES and isinstance(c,list) and len(c)==2 and all(isint(v) and v>0 for v in c) and m.get('fps')==FPS \
       and isinstance(rows,list) and all(isinstance(r,dict) and isint(r.get('n')) and isinstance(r.get('file'),str) and ishash(r.get('sha256')) and isint(r.get('bytes')) for r in rows) \
       and isinstance(m.get('stack'),dict) and isinstance(m['stack'].get('file'),str) and ishash(m['stack'].get('sha256')) \
       and isinstance(m.get('inputs'),list) and all(isinstance(i,dict) and inside(i.get('file')) is not None and ishash(i.get('sha256')) for i in m['inputs'])
    if not ok: return [rec(R,'FAIL',sid,[0,0],f'a well formed export manifest, format {EXPORT_FORMAT}','the manifest is malformed: a field is missing or of the wrong kind')]
    sid=m.get('shot','?'); N=m['frames']; W=[0,N-1]; F=[]
    if [(r['n'],r['file']) for r in rows]!=[(n,NAME.format(n)) for n in range(N)]: F.append(rec(R,'FAIL',sid,W,f'the manifest lists frames 0 to {N-1} in order, named {NAME.format(0)} and so on',f'the manifest lists {len(rows)} frame(s) and they are not exactly frames 0 to {N-1} under their own names'))
    want={r['file']:r for r in rows}; have={p.name for p in folder.iterdir()}-{mp.name}; gone=sorted(set(want)-have); extra=sorted(have-set(want))
    if gone: F.append(rec(R,'FAIL',sid,[want[gone[0]]['n'],want[gone[-1]]['n']],X,f'{len(gone)} frame(s) the manifest lists are missing from the folder: {some(gone)}'))
    if extra: F.append(rec(R,'FAIL',sid,W,X,f'the folder holds {len(extra)} thing(s) the manifest does not list: {some(extra)}'))
    for r in rows:
        if r['file'] not in have: continue
        try: a,_,got=E.read_picture(folder/r['file'])
        except Unreadable as x: F.append(rec(R,'FAIL',sid,[r['n'],r['n']],X,f'{r["file"]}: {x}')); continue
        bad=[]
        if got!=r['sha256']: bad.append(f'it was changed after the export (its sha256 starts {got[:12]}, the manifest says {r["sha256"][:12]})')
        if (folder/r['file']).stat().st_size!=r['bytes']: bad.append(f'it is {(folder/r["file"]).stat().st_size} bytes, the manifest says {r["bytes"]}')
        if [a.shape[1],a.shape[0]]!=c: bad.append(f'it is {a.shape[1]} by {a.shape[0]} pixels, the canvas is {c[0]} by {c[1]}')
        if bad: F.append(rec(R,'FAIL',sid,[r['n'],r['n']],X,f'{r["file"]}: '+'; '.join(bad)))
    sp=folder/m['stack']['file']; stale=[]
    try: now=sha256(sp.read_bytes())
    except OSError: now=None
    if now is None: stale.append(f'the stack file cannot be found where the manifest says it is ({Path(m["stack"]["file"]).name})')
    elif now!=m['stack']['sha256']: stale.append(f'the stack file {sp.name} was changed after the export')
    for i in m['inputs']:
        try: h=sha256((sp.parent/i['file']).read_bytes())
        except OSError: h=None
        if h is None: stale.append(f'the input {i["file"]} cannot be found')
        elif h!=i['sha256']: stale.append(f'the input {i["file"]} was changed after the export')
    if stale: F.append(rec(R,'FAIL',sid,W,X,f'the export is stale, {len(stale)} input(s) are not what the frames were made from: '+'; '.join(stale[:6])+(f' and {len(stale)-6} more' if len(stale)>6 else '')))
    return F or [rec(R,'PASS',sid,W,X,f'{N} frames present and unchanged at {c[0]} by {c[1]}, nothing extra in the folder; the stack and its {len(m["inputs"])} input(s) are the ones the frames were made from')]

if __name__=='__main__':
    A=sys.argv[1:]; use='usage: python3 finish/layers.py check STACK.json   |   export STACK.json OUT_DIR   |   verify OUT_DIR/'+MANIFEST
    if len(A)==2 and A[0]=='check' and Path(A[1]).is_file(): sys.exit(E.show(check(A[1]),RULES))
    if len(A)==2 and A[0]=='verify' and Path(A[1]).is_file(): sys.exit(E.show(verify(A[1]),RULES))
    if len(A)==3 and A[0]=='export' and Path(A[1]).is_file():
        try: m=export(A[1],A[2])
        except ValueError as x: print(f'not exported: {x}'); sys.exit(1)
        print(f'exported {m["frames"]} frames of shot {m["shot"]} at {m["canvas"][0]} by {m["canvas"][1]}, with {MANIFEST}; the stack checked {m["check"]}'); sys.exit(0 if m['check']=='PASS' else 3)
    print(use); sys.exit(2)
