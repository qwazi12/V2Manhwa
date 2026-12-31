"""obs-2 picture-only protocol adapter for controlled silhouette diagnostics.

This is an abstaining, unenrolled worker: no semantic part IDs or ownership can
be established by this method. The strict launcher answer contains only empty
parts. Pixel measurements are separate deterministic stdout REVIEW evidence;
current obs-2 does not register that log and must not use it as a semantic
parts or approval receipt. No expected joints, masks, IDs or clock are inputs.
"""
import hashlib
import json
import os
from pathlib import Path
import stat
import struct
import sys
import tempfile

import cv2
import numpy as np

# Explicit direct module names also allow obs-2's current static dependency
# scanner to identify these exact files. Acquisition supplies strict PNG
# framing/scanline validator and source-drift checks, not metadata acquisition.
if __package__ in (None, ''):
    import acquisition as A
    import pixel_diagnostics as PD
else:
    from . import acquisition as A
    from . import pixel_diagnostics as PD

# Explicit imported clock identity for the launcher dependency-closure rule;
# although no clock/time metadata is used, acquisition imports this module.
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'grey3d'))
import motion3_clock as MC
VERSION='observer-diagnostic-worker-1'
_SELF_PATH=Path(__file__).resolve()
_SELF_SHA=hashlib.sha256(_SELF_PATH.read_bytes()).hexdigest()
MAX_WORKER_PIXELS=1920*1080  # controlled diagnostic, bounded decoded work

class Refused(ValueError):
    pass

def sha(raw):return hashlib.sha256(raw).hexdigest()
def canon(obj):return (json.dumps(obj,sort_keys=True,ensure_ascii=True,separators=(',',':'),allow_nan=False)+'\n').encode()

def _path(arg,root,leaf):
    p=Path(arg)
    if not p.is_absolute():p=root/p
    if p!=root/leaf or p.is_symlink():raise Refused('only exact local protocol filename permitted')
    return p

def _read(path):
    # No links, pipes/devices, directories or arbitrary external source paths.
    fd=os.open(path,os.O_RDONLY|os.O_NONBLOCK|getattr(os,'O_NOFOLLOW',0))
    with os.fdopen(fd,'rb') as f:
        st=os.fstat(f.fileno())
        if not stat.S_ISREG(st.st_mode) or st.st_nlink!=1 or st.st_size>A.MAX_BYTES:
            raise Refused('picture must be one bounded regular rewritten PNG file')
        raw=f.read(A.MAX_BYTES+1)
    if len(raw)>A.MAX_BYTES:raise Refused('picture exceeds byte safety bound')
    return raw

def observe(raw):
    """Exactly one immutable picture byte buffer -> answer and review log."""
    if sha(_SELF_PATH.read_bytes())!=_SELF_SHA:raise Refused('worker source changed after loading')
    implementation=A.code_identity()
    if Path(PD.__file__).resolve()!=Path(A.PD.__file__).resolve() or Path(MC.__file__).resolve()!=Path(A.MC.__file__).resolve():
        raise Refused('unexpected pixel diagnostic implementation')
    # Validate geometry before requesting decoder buffers.
    if len(raw)<24 or not raw.startswith(A.PNG):raise Refused('not PNG bytes')
    w0,h0=struct.unpack_from('>II',raw,16)
    if w0*h0>MAX_WORKER_PIXELS:raise Refused('picture exceeds diagnostic pixel safety bound')
    w,h=A.png_header(raw)
    if w*h>MAX_WORKER_PIXELS:raise Refused('picture exceeds diagnostic pixel safety bound')
    img=cv2.imdecode(np.frombuffer(raw,dtype=np.uint8),cv2.IMREAD_UNCHANGED)
    if img is None or img.dtype!=np.uint8 or img.ndim!=3 or img.shape[:2]!=(h,w) or img.shape[2] not in (3,4):
        raise Refused('invalid decoded RGB/RGBA picture')
    if img.shape[2]==4:
        if not np.all(img[:,:,3]==255):raise Refused('nonopaque picture refused')
        img=img[:,:,:3]
    bgr=np.ascontiguousarray(img)
    diagnostics=PD.observe(bgr)
    if diagnostics['approval'] is not False or diagnostics['review_required'] is not True:
        raise Refused('diagnostic escaped review-only contract')
    if A.code_identity()!=implementation or sha(_SELF_PATH.read_bytes())!=_SELF_SHA:raise Refused('implementation drift')
    # No landmarks, no labels inferred from silhouette/proximity. The separate
    # log is not included in seen.json or in obs-2 trusted parts.
    answer={'parts':[]}
    log=dict(format=VERSION,status='REVIEW',semantic_parts_status='UNKNOWN_NOT_OBSERVED',
             reason='silhouette diagnostic cannot observe semantic ownership or landmarks',
             picture_sha256=sha(raw),decoded_bgr_sha256=sha(bgr.tobytes(order='C')),
             decoded_shape=list(bgr.shape),answer_sha256=sha(canon(answer)),
             diagnostics_sha256=sha(canon(diagnostics)),diagnostics=diagnostics,
             implementation=implementation,worker_sha256=_SELF_SHA,approval=False,production_pass=False,
             enrolled=False,semantic_receipt=False)
    return answer,log

def run(picture,output):
    root=Path.cwd().resolve()
    src=_path(picture,root,'picture.png'); dest=_path(output,root,'seen.json')
    # Launcher contract: only rewritten pixel file, no preexisting answer,
    # guide, metadata, prior result, source sidecar or extra file.
    if set(os.listdir(root))!={'picture.png'}:
        raise Refused('worker folder must contain only rewritten picture.png')
    raw=_read(src)
    answer,log=observe(raw)
    if set(os.listdir(root))!={'picture.png'} or _read(src)!=raw:
        raise Refused('worker input/folder changed during observation')
    fd,tmp=tempfile.mkstemp(prefix='.seen-',dir=root)
    try:
        with os.fdopen(fd,'wb') as f:
            f.write(canon(answer));f.flush();os.fsync(f.fileno())
        # Never replace any pre-existing answer, hardlink or symlink.
        os.link(tmp,dest)
    finally:os.unlink(tmp)
    return log

def main(argv=None):
    argv=sys.argv[1:] if argv is None else argv
    if len(argv)!=2:
        print('diagnostic worker requires exactly picture.png seen.json',file=sys.stderr);return 2
    try:
        log=run(*argv)
        print(canon(log).decode().rstrip('\n'))
        return 0  # execution success, NOT a semantic PASS
    except (Refused,A.AcquisitionError,ValueError,OSError,cv2.error) as e:
        print('diagnostic worker refused: '+str(e),file=sys.stderr)
        return 2
if __name__=='__main__':raise SystemExit(main())
