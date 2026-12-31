"""Independent acquisition lane: authorized final PNG bytes -> review-only observation receipt.

Only the acquisition wrapper sees independently provided identity/time/hash metadata.
Pixel diagnostics receive decoded BGR ndarray, never expected coordinates, masks or labels.
Exact scheduled ticks are validated against MotionClock, NOT measured video timestamps.
No registration, signatures, approvals or production-gate integration.
"""
import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import struct
import sys
import tempfile
import zlib

import cv2
import numpy as np

if __package__ in (None, ''):
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from grey3d import motion3_clock as MC
from observer import pixel_diagnostics as PD

VERSION = 'observer-acquisition-2'
REQUEST = 'pixel-acquisition-request-1'
RECEIPT = 'pixel-observation-receipt-2'
MAX_BYTES = 64 * 1024 * 1024
MAX_PIXELS = 8192 * 8192
MAX_REQUEST_FRAMES = 100_000
MAX_NATIVE_SAMPLES = 2**63-1
MAX_CLOCK_RATE = 1_000_000
PNG = b'\x89PNG\r\n\x1a\n'
HEX = re.compile(r'[a-f0-9]{64}\Z')
ID = re.compile(r'[a-zA-Z0-9][a-zA-Z0-9_.:-]{0,127}\Z')
REQ_KEYS = {'format','artifact_id','artifact_version','clock','fps','start_frame','end_frame','frames'}
FRAME_KEYS = {'frame','i','source_sha256','width','height','decoded_bgr_sha256'}
INPUT_KEYS = {'frame','file'}


class AcquisitionError(ValueError):
    pass


def sha(data):
    return hashlib.sha256(data).hexdigest()


def canonical(data):
    return (json.dumps(data, sort_keys=True, separators=(',', ':'), ensure_ascii=True, allow_nan=False)+'\n').encode('utf-8')


def strict_keys(obj, required, optional=()):
    if not isinstance(obj, dict) or set(obj)-set(required)-set(optional) or set(required)-set(obj):
        raise AcquisitionError('missing or unexpected metadata fields')
    return obj


def hash_text(value):
    if not isinstance(value,str) or not HEX.fullmatch(value):
        raise AcquisitionError('expected lowercase SHA-256')
    return value


def identity(value):
    if not isinstance(value,str) or not ID.fullmatch(value):
        raise AcquisitionError('invalid artifact identity')
    return value


def integer(value,label,minimum=0):
    try: return MC.integer(value,label,minimum)
    except MC.ClockError as e: raise AcquisitionError(str(e)) from e


def dim(w,h):
    w,h=integer(w,'width',16),integer(h,'height',16)
    if w*h > MAX_PIXELS or max(w,h)>8192:
        raise AcquisitionError('image exceeds acquisition safety bound')
    return w,h


def ratio(q):
    return [q.numerator,q.denominator]


def validate_request(req):
    strict_keys(req, REQ_KEYS)
    if req['format']!=REQUEST: raise AcquisitionError('unknown acquisition request format')
    identity(req['artifact_id']);integer(req['artifact_version'],'artifact_version',1)
    strict_keys(req['clock'], {'hz','samples_n'})
    try:
        clock=MC.MotionClock(req['clock']['hz'],req['clock']['samples_n'])
        fps=MC.export_rate(req['fps'])
        if clock.samples_n > MAX_NATIVE_SAMPLES or clock.hz > MAX_CLOCK_RATE:
            raise AcquisitionError('native clock exceeds acquisition safety bound')
        step=clock.export_step(fps)
        total=clock.terminal_i//step
    except MC.ClockError as e: raise AcquisitionError(str(e)) from e
    start,end=integer(req['start_frame'],'start_frame'),integer(req['end_frame'],'end_frame')
    if not 0<=start<end<=total:
        raise AcquisitionError('invalid half-open requested frame range')
    if end-start>MAX_REQUEST_FRAMES:
        raise AcquisitionError('requested frame count exceeds acquisition safety bound')
    if not isinstance(req['frames'],list) or len(req['frames'])>end-start:
        raise AcquisitionError('frames must be a list')
    rows={}
    for row in req['frames']:
        strict_keys(row, FRAME_KEYS-{'decoded_bgr_sha256'}, {'decoded_bgr_sha256'})
        n=integer(row['frame'],'frame');i=integer(row['i'],'i')
        if not start<=n<end or n in rows or i!=n*step:
            raise AcquisitionError('out-of-scope, duplicate or wrong native tick')
        hash_text(row['source_sha256']);dim(row['width'],row['height'])
        if 'decoded_bgr_sha256' in row: hash_text(row['decoded_bgr_sha256'])
        rows[n]=dict(row)
    return clock,fps,start,end,rows


def validate_inputs(sources,start,end):
    if not isinstance(sources,dict):raise AcquisitionError('sources must map integer frame to image bytes')
    for n,b in sources.items():
        integer(n,'source frame')
        if not start<=n<end or not isinstance(b,bytes):
            raise AcquisitionError('source frame out of scope or not bytes')


def png_header(data):
    """Validate PNG structure/CRC/dimensions BEFORE decoder; reject animation and suffix."""
    if len(data)>MAX_BYTES or not data.startswith(PNG):raise AcquisitionError('not authorized bounded PNG data')
    off=8; count=0; header=None; idat=False; end=False; palette=False
    stream=zlib.decompressobj(); produced=0; expected=None; stride=None
    # Narrow audited profile: only core chunks plus optional truecolor PLTE.
    # Reject ancillary extensions instead of trusting libpng to interpret them.
    # Inflate in small bounded pieces, never retain the whole filtered payload.
    while off<len(data):
        if off+12>len(data):raise AcquisitionError('truncated PNG chunk header')
        n=struct.unpack_from('>I',data,off)[0];tag=data[off+4:off+8]
        if n>len(data)-off-12:raise AcquisitionError('truncated PNG chunk')
        v=memoryview(data)[off+8:off+8+n];crc=struct.unpack_from('>I',data,off+8+n)[0]
        if zlib.crc32(v,zlib.crc32(tag))&0xffffffff != crc:raise AcquisitionError('PNG chunk CRC differs')
        if count==0:
            if tag!=b'IHDR' or n!=13:raise AcquisitionError('invalid PNG IHDR')
            w,h,depth,col,compress,flt,interlace=struct.unpack('>IIBBBBB',v)
            dim(w,h)
            if depth!=8 or col not in (2,6) or compress!=0 or flt!=0 or interlace!=0:
                raise AcquisitionError('only noninterlaced 8-bit RGB/opaque RGBA final PNG supported')
            header=(w,h); stride=1+w*(3 if col==2 else 4); expected=h*stride
        elif tag==b'IHDR':raise AcquisitionError('duplicated IHDR')
        elif tag==b'PLTE':
            if idat or palette or not 0<n<=768 or n%3:
                raise AcquisitionError('invalid PNG PLTE order, multiplicity or length')
            palette=True
        elif tag==b'IDAT':
            idat=True
            # Slice even compressed input to bounded buffers: unconsumed_tail
            # can otherwise copy the entire remaining compressed chunk.
            for pos in range(0,n,65536):
                pending=v[pos:pos+65536]
                while len(pending):
                    if stream.eof:raise AcquisitionError('trailing or multiple PNG zlib streams')
                    try:raw=stream.decompress(pending,min(65536,expected-produced+1))
                    except zlib.error as e:raise AcquisitionError('invalid PNG zlib stream') from e
                    if stream.unused_data:raise AcquisitionError('trailing or multiple PNG zlib streams')
                    if produced+len(raw)>expected:raise AcquisitionError('PNG inflated data exceeds exact scanline count')
                    first=(-produced)%stride
                    if any(x>4 for x in raw[first::stride]):raise AcquisitionError('invalid PNG scanline filter')
                    produced+=len(raw)
                    pending=stream.unconsumed_tail
        elif tag==b'IEND':
            if n!=0 or off+n+12!=len(data) or not idat:raise AcquisitionError('invalid PNG ending')
            if not stream.eof or produced!=expected:raise AcquisitionError('PNG zlib stream truncated or wrong exact scanline count')
            end=True;break
        else:
            raise AcquisitionError('unsupported PNG chunk or nonconsecutive IDAT: '+repr(tag))
        off+=n+12;count+=1
    if not end:raise AcquisitionError('missing PNG ending')
    return header


def acquire_frame(data,row):
    """Read exact bytes, verify independently specified identity, then observe decoded pixels."""
    got=sha(data)
    if got!=row['source_sha256']:raise AcquisitionError('source SHA-256 does not match expected bytes')
    w,h=png_header(data)
    if (w,h)!=(row['width'],row['height']):raise AcquisitionError('PNG dimensions differ from expected')
    try: img=cv2.imdecode(np.frombuffer(data,np.uint8),cv2.IMREAD_UNCHANGED)
    except cv2.error as e:raise AcquisitionError('PNG decoder failed') from e
    if img is None or img.dtype!=np.uint8 or img.ndim!=3 or img.shape[:2]!=(h,w) or img.shape[2] not in (3,4):
        raise AcquisitionError('decoded shape/type inconsistent with final 8-bit RGB PNG')
    if img.shape[2]==4:
        if not np.all(img[:,:,3]==255): raise AcquisitionError('final frame contains nonopaque alpha')
        img=img[:,:,:3]
    bgr=np.ascontiguousarray(img)
    pixels=sha(bgr.tobytes(order='C'))
    if 'decoded_bgr_sha256' in row and pixels!=row['decoded_bgr_sha256']:
        raise AcquisitionError('decoded BGR SHA-256 differs from independently expected pixels')
    observed=PD.observe(bgr)
    return dict(source_sha256=got,decoded_bgr_sha256=pixels,shape=list(bgr.shape),dtype='uint8',channels='BGR',
                expected_decoded_hash_checked='decoded_bgr_sha256' in row,diagnostics=observed)


def _implementation_paths():
    return {mod.__name__.split('.')[-1]+'.py':Path(mod.__file__).resolve() for mod in (MC,PD)} | {'acquisition.py':Path(__file__).resolve()}


_LOADED_PATHS=_implementation_paths()
_LOADED_SHA256={name:sha(p.read_bytes()) for name,p in _LOADED_PATHS.items()}


def code_identity():
    # Snapshot at wrapper load, reject subsequent source/path drift. External
    # runner must also register trusted code; this is not executable attestation.
    try:
        paths=_implementation_paths()
        unchanged=paths==_LOADED_PATHS and all(sha(p.read_bytes())==_LOADED_SHA256[n] for n,p in paths.items())
    except OSError as e:
        raise AcquisitionError('loaded implementation source unavailable; fresh trusted process required') from e
    if not unchanged:
        raise AcquisitionError('loaded implementation source changed; fresh trusted process required')
    sources=dict(_LOADED_SHA256)
    return {'version':VERSION,'diagnostic_method':PD.VERSION,'module_sha256':sources,
            'code_digest_sha256':sha(canonical(sources)),
            'decoder':'opencv.imdecode(IMREAD_UNCHANGED); contiguous BGR; opaque RGB/RGBA only','decoder_version':cv2.__version__,
            'numpy_version':np.__version__,'cv2_build_sha256':sha(cv2.getBuildInformation().encode('utf-8'))}


def run(req,sources):
    """Produce deterministic review-only evidence. No observation called for failed inputs.

    Missing frames and expected rows are recorded distinctly. Request and pixels are
    caller-supplied authorized artifacts. We cannot establish ownership or authenticity
    of the independent expected hash itself: caller must bind it in trusted manifest.
    """
    implementation=code_identity()
    clock,fps,start,end,expected=validate_request(req)
    validate_inputs(sources,start,end)
    # No caller-supplied expected observations are accepted by schema, and only img
    # enters PD.observe. Preserve labels separately as provenance after pixel observation.
    frames=[];missing_expected=[];missing_source=[];failed=[]
    step=clock.export_step(fps)
    for n in range(start,end):
        row=expected.get(n); data=sources.get(n)
        item={'frame':n,'i':n*step,'scheduled_pts':ratio(clock.time(n*step)),
              'video_pts_verified':False}
        if row is None:missing_expected.append(n)
        if data is None:missing_source.append(n)
        if row is None or data is None:
            issues=[]
            if row is None:issues.append('missing expected hash/dimensions record')
            else:item['expected']=row
            if data is None:issues.append('missing authorized final image bytes')
            item.update(status='REVIEW',issue='; '.join(issues))
        else:
            try:
                obs=acquire_frame(data,row)
                item.update(status='REVIEW',integrity='VERIFIED',expected=row,observation=obs)
            except AcquisitionError as e:
                failed.append(n)
                item.update(status='REVIEW',integrity='FAILED',expected=row,source_sha256=sha(data),issue=str(e))
        frames.append(item)
    if code_identity()!=implementation:raise AcquisitionError('implementation changed during acquisition')
    complete=not (missing_expected or missing_source or failed)
    return {'format':RECEIPT,'status':'REVIEW','approval':False,'production_pass':False,'signature':None,
            'input_artifact':{'id':req['artifact_id'],'version':req['artifact_version'],'request_sha256':sha(canonical(req))},
            'clock':{'hz':ratio(clock.hz),'samples_n':clock.samples_n,'fps':ratio(fps),'start_frame':start,'end_frame':end,
                     'timing_basis':'scheduled MotionClock ticks only; no measured PNG/video PTS','video_pts_verified':False},
            'implementation':implementation,
            'coverage':{'required':end-start,'observed':sum('observation' in row for row in frames),'complete':complete,
                        'missing_expected':missing_expected,'missing_source':missing_source,'integrity_failed':failed},
            'integrity':'FAILED' if failed else 'VERIFIED' if complete else 'INCOMPLETE',
            'frames':frames,
            'limits':'No semantic anatomy, identity, hidden geometry, temporal video PTS, physical contact or approval claim.'}


def write_immutable(receipt,output_dir,*,trusted_request=None,trusted_sources=None):
    """Exclusive write only after exact independent-input recomputation.

    Caller supplies the separately trusted request and source bytes, not refs
    derived from the candidate receipt. Byte comparison verifies full schema,
    nested no-approval, counts, hashes and deterministic observations.
    External authority must establish the trust in those inputs/code.
    """
    if trusted_request is None or trusted_sources is None:
        raise AcquisitionError('trusted request and source bytes required for receipt replay')
    expected=run(trusted_request,trusted_sources)
    try:
        if canonical(receipt)!=canonical(expected):
            raise AcquisitionError('receipt differs from exact trusted-input replay')
    except (TypeError,ValueError) as e:
        raise AcquisitionError('invalid or mismatching receipt schema/replay') from e
    payload=canonical(receipt); name=sha(payload)+'.json'; root=Path(output_dir)
    root.mkdir(parents=True,exist_ok=True)
    path=root/name
    fd,tmp=tempfile.mkstemp(dir=root,prefix='.observation-')
    try:
        with os.fdopen(fd,'wb') as f:
            f.write(payload);f.flush();os.fsync(f.fileno())
        try: os.link(tmp,path)
        except FileExistsError:
            if path.is_symlink() or not path.is_file() or path.read_bytes()!=payload:
                raise AcquisitionError('content-addressed receipt exists but bytes differ')
    finally:
        os.unlink(tmp)
    return path


def unique_json(path):
    def pairs(items):
        d={}
        for k,v in items:
            if k in d:raise AcquisitionError('duplicate JSON metadata key')
            d[k]=v
        return d
    def invalid(v):raise AcquisitionError('nonfinite JSON metadata')
    return json.loads(Path(path).read_text(),object_pairs_hook=pairs,parse_constant=invalid)


def input_files(path,start,end):
    # Only explicit file list; never scan directories or discover additional input.
    p=Path(path);rows=unique_json(p)
    if not isinstance(rows,list):raise AcquisitionError('input file list must be a list')
    sources={};seen=set()
    for row in rows:
        strict_keys(row,INPUT_KEYS)
        n=integer(row['frame'],'input file frame')
        if n in seen or not start<=n<end or not isinstance(row['file'],str) or not row['file']:
            raise AcquisitionError('duplicate/out-of-scope frame or invalid file field')
        seen.add(n)
        f=p.parent/row['file']
        try:
            with f.open('rb') as inp:
                data=inp.read(MAX_BYTES+1)
        except FileNotFoundError:
            # Absent explicitly listed file: run() records missing_source REVIEW.
            continue
        if len(data)>MAX_BYTES:raise AcquisitionError('input file exceeds acquisition byte safety bound')
        sources[n]=data
    return sources


def main(argv=None):
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('request');parser.add_argument('input_files');parser.add_argument('output_dir')
    args=parser.parse_args(argv)
    try:
        req=unique_json(args.request);_,_,start,end,_=validate_request(req)
        sources=input_files(args.input_files,start,end)
        receipt=run(req,sources)
        dest=write_immutable(receipt,args.output_dir,trusted_request=req,trusted_sources=sources)
        print(json.dumps({'receipt':str(dest),'integrity':receipt['integrity'],'status':'REVIEW','coverage':receipt['coverage']},sort_keys=True))
        return 0 if receipt['integrity']=='VERIFIED' else 2
    except (AcquisitionError, OSError, ValueError) as e:
        print(f'observer acquisition error: {e}',file=sys.stderr);return 2


if __name__=='__main__':raise SystemExit(main())
