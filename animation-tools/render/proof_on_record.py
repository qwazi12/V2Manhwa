"""Independent technical pixel proof of a *registered* Bloodshot candidate.
No renderer, network, generated art, semantic observer or release. Reconstruct
the exact native roster and independent full-canvas order from registered
motion/camera/xsheet/layerplan, then straight sRGB-alpha composition from
actual immutable raster bytes. Output labels and hashes are claims until read
back. Fully hidden/transparent or identically painted cels may legitimately
produce identical pixels at different ticks. Never require an injective map
from asset hashes to image hashes (legacy PP-09 is insufficient).

Opaque source pixels with no translucent layers in front are exact, binary
evidence. An actual mismatch there FAILS. Differences in the uncalibrated
translucent blend region are REVIEW, not assumed to be either correct or
incorrect. Current raster sole-renderrequest lineage does not prove returned
approved art/plate provenance; this seam and semantic/renderer authority
always remain HOLD/REVIEW separately from a technical pixel match.
"""
import hashlib,json,math,os,re,stat,sys
from collections import OrderedDict,defaultdict
from pathlib import Path,PurePosixPath
from fractions import Fraction
import numpy as np, cv2

HERE=Path(__file__).resolve().parent;ROOT=HERE.parent
for _d in ('studio','gates','grey3d','finish','render'):
    if str(ROOT/_d) not in sys.path:sys.path.insert(0,str(ROOT/_d))
from motion3_clock import MotionClock,ShotClock,validate_partition
from rendered import finding,stamp_all
from manifest import Manifest,fingerprint,gates_for,record_fingerprint,dependency_refs
import request as RQ
import bloodshot_layers as BL
import layerplan as LP
import xsheet as XS

RULES=VERSION='rpo-1.1'
FORMAT='bloodshot-render-candidate-1'
CANDIDATE_VERSION='bloodshot-render-worker-1'
CA='CANDIDATE_ONLY_NO_ART_OBSERVER_OR_RELEASE'
MODE='FULL_CANVAS_PREMATTED'
RATES=('24','48','60')
HEX=re.compile(r'[0-9a-f]{64}')
MAX_JSON=64*1024*1024; MAX_PNG=32*1024*1024; MAX_DECODE_CACHE=128*1024*1024; MAX_OUTPUT=1_000_000_000
MAX_RASTERS=4096; MAX_RASTER_BYTES=500_000_000; MAX_FRAMES=15000
WHAT={
 'RPO-01':'current registered request, candidate, source and approved ledger/input authority',
 'RPO-02':'exact native frame, exposure and independently derived full-canvas depth/order',
 'RPO-03':'actual output bytes, dimensions and decoded pixel identity',
 'RPO-04':'actual opaque source pixels agree exactly with the independently composited raster layers',
 'RPO-05':'same native tick has the same visible picture and actual per-actor layer geometry across export rates; distinct raster IDs may have identical pixels',
 'RPO-06':'typed approved returned art/plate lineage, semantic observation and calibrated renderer execution remain unproven'
}
class Refused(ValueError):
    def __init__(self,rule,why):self.rule=rule;super().__init__(why)
def need(ok,rule,msg):
    if not ok:raise Refused(rule,msg)
def sha(b):return hashlib.sha256(b).hexdigest()
def canonical(x):return json.dumps(x,sort_keys=True,separators=(',',':'),allow_nan=False).encode()
def exact(a,b):return canonical(a)==canonical(b)
def validhex(v):return isinstance(v,str) and HEX.fullmatch(v) is not None
def fields(row,keys,rule,label):
    need(isinstance(row,dict) and set(row)==set(keys),rule,label+' fields incomplete/foreign')
def json_bytes(b):
    def pairs(items):
        d={}
        for k,v in items:
            if k in d:raise ValueError('duplicate JSON key')
            d[k]=v
        return d
    def bad(v):raise ValueError('nonfinite JSON')
    return json.loads(b,object_pairs_hook=pairs,parse_constant=bad)
def one(kind,a,m):
    ids=[p['id'] for p in a['parents'] if m.d['artifacts'][p['id']]['kind']==kind]
    need(len(ids)==1,'RPO-01','exactly one direct '+kind+' parent required');return ids[0]

def stamp(rule,verdict,text,artifact,units=None,required=None,at=''):
    U=['candidate'] if units is None else units
    return finding(rule,verdict,text,WHAT[rule],entity='render-candidate',units=U,required=required,unit='frame' if rule in ('RPO-03','RPO-04','RPO-05') else 'record',
                   kind='measured' if verdict!='NEEDS REVIEW' else 'proxy',source='independent registered source/clock/actual byte and pixel comparison',artifact=artifact,checker=('render/proof_on_record.py',VERSION),at=at or rule)

def decode_png(raw,size,role):
    """Actual local PNG decode only. Test doubles use a trusted explicit callback,
    unavailable to candidate data and the production gate."""
    W,H=size;need(isinstance(raw,bytes) and 33<=len(raw)<=MAX_PNG and raw[:8]==b'\x89PNG\r\n\x1a\n' and raw[12:16]==b'IHDR','RPO-03','not a bounded actual PNG')
    need((int.from_bytes(raw[16:20],'big'),int.from_bytes(raw[20:24],'big'))==(W,H),'RPO-03','actual PNG header dimensions differ')
    a=cv2.imdecode(np.frombuffer(raw,np.uint8),cv2.IMREAD_UNCHANGED)
    return image(a,size,role)
def image(a,size,role):
    W,H=size
    need(isinstance(a,np.ndarray) and a.dtype==np.uint8 and a.ndim==3 and a.shape[:2]==(H,W),'RPO-03','decoded image dimensions/depth differ')
    if role=='raster':
        need(a.shape[2]==4,'RPO-02','raster is not full-canvas straight BGRA'); return a
    need(a.shape[2] in (3,4),'RPO-03','candidate is not BGR(A)')
    if a.shape[2]==4:need(bool((a[:,:,3]==255).all()),'RPO-03','candidate final output is transparent')
    return np.ascontiguousarray(a[:,:,:3])

def over(dst,src):
    """Independent implementation of finish/layers.py's exact stored-sRGB
    straight-alpha convention: nearest integer over opaque background."""
    a=src[:,:,3:4].astype(np.uint32)
    return ((src[:,:,:3].astype(np.uint32)*a+dst.astype(np.uint32)*(255-a)+127)//255).astype(np.uint8)

def composite(ordered):
    """(reference BGR, known-exact opaque mask).
    Hidden RGB of alpha-zero cels has no bearing. Later opaque pixels restore
    an exact binary witness after an earlier partially transparent layer."""
    iterator=iter(ordered);bg=next(iterator,None);need(bg is not None,'RPO-02','empty composition');need(bool((bg[:,:,3]==255).all()),'RPO-02','background must be opaque')
    dst=bg[:,:,:3].copy();known=np.ones(bg.shape[:2],bool)
    for src in iterator:
        a=src[:,:,3]
        if not np.any(a):continue
        dst=over(dst,src);known=(a==255)|((a==0)&known)
    return np.ascontiguousarray(dst),known

def native(q,M,X,P,L):
    """Cross-check full exact native roster from movement and shot partition.
    The actual LP/XS geometry check against registered skeletons/shot plan is
    additional at the on_record boundary; this pure data phase cannot approve."""
    c=MotionClock.from_motion(M);rates=sorted(q['rates'],key=int);need(set(rates)<=set(RATES) and rates,'RPO-02','unsupported export rate')
    shots=X['shots'];need(isinstance(shots,list) and bool(shots) and len({s['id'] for s in shots})==len(shots),'RPO-02','invalid shot identity')
    clocks=[ShotClock(c,c,s['i'][0],s['i'][1],s['i'][0]) for s in shots]
    need(exact(P.get('shots'),shots),'RPO-02','picture plan has other shot ranges')
    need(set(L['rates'])==set(rates) and set(X['rates'])==set(P['expected'])==set(rates),'RPO-02','request, sheet, plan or ledger rate coverage differs')
    groups=defaultdict(list)
    for r in rates:
        fps=int(r);validate_partition(c,clocks,fps);Q=q['rates'][r];S=X['rates'][r];E=P['expected'][r];A=L['rates'][r]
        exp=[dict(n=x['frame'],i=x['i'],shot=s['id']) for s,k in zip(shots,clocks) for x in k.frames(fps)]
        need(0<len(exp)<=MAX_FRAMES and exact(Q['fps'],[fps,1]) and exact(S['fps'],[fps,1]) and type(Q['frames_n']) is int and type(S['frames_n']) is int and Q['frames_n']==S['frames_n']==len(exp),'RPO-02','wrong native rate/count')
        need(exact(Q['frames'],exp) and len(S['frames'])==len(E)==len(A)==len(exp),'RPO-02','native frame roster mismatch')
        for w,s,e,a in zip(exp,S['frames'],E,A):
            need(all(exact({k:v.get(k) for k in w},w) for v in (s,e,a)),'RPO-02','wrong shot/frame/native tick')
            need(isinstance(s['show'],dict) and exact(a.get('show'),s['show']),'RPO-02','ledger exposure differs from native sheet')
            t=c.time(w['i']);need(t==Fraction(w['n'],fps),'RPO-02','export time not native')
            groups[w['i']].append(dict(**w,rate=r,time=[t.numerator,t.denominator],t_ns=w['n']*1_000_000_000//fps,s=s,e=e,a=a))
    return groups

def expected_order(q,X,P,entry):
    """Native geometry order, never a renderer label. At the live boundary LP
    is independently rederived from actual source joints/camera/skeletons.
    Transparent/absent out layers have no visible effect."""
    layers=P['layers'];ids=[l['id'] for l in layers]
    need(ids==q['layers'] and ids and len(ids)==len(set(ids)) and all(isinstance(i,str) and i for i in ids),'RPO-02','layer IDs incomplete/duplicate')
    need(layers[0]['kind']=='background' and sum(l['kind']=='background' for l in layers)==1 and all(l['kind'] in ('background','shadow','set','part','effects') for l in layers),'RPO-02','unsupported layer-kind order')
    ledger=entry['a']['layers'];need([l['id'] for l in ledger]==ids,'RPO-02','ledger names wrong/missing/duplicate layer')
    part_ids={l['id'] for l in layers if l['kind']=='part'}
    expected=entry['e']['parts'];by={p['layer']:p for p in expected}
    need(len(by)==len(expected) and set(by)<=part_ids,'RPO-02','foreign/duplicate expected part')
    draws={}
    for actor,D in X['drawings'].items():
        for d in D:
            need(d['id'] not in draws and type(d['i']) is int,'RPO-02','duplicate/invalid exposure drawing')
            draws[d['id']]=(actor,d['i'])
    active=[];blank=[];rank=[]
    for l in layers:
        if l['kind']!='part':continue
        i=l['id'];p=by.get(i);actor=l.get('actor');show=entry['s']['show'].get(actor)
        need(actor in entry['s']['show'],'RPO-02','part has no native actor exposure')
        if p:
            need(p.get('actor')==actor and p.get('side')==l.get('side') and p.get('name')==l.get('part'),'RPO-02','part identity/side differs')
            need(show in draws and draws[show]==(actor,p.get('drawn_i')),'RPO-02','part source drawing does not belong to exposure actor/tick')
            need(p.get('state') in ('out','visible','partial','occluded'),'RPO-02','unknown geometry visibility')
        else:need(show is None,'RPO-02','shown actor part missing from geometry')
        if not p or p['state']=='out':
            blank.append(i);continue
        d=p.get('depth');o=p.get('order')
        need(type(o) is int and o>=0 and isinstance(d,list) and len(d)==2 and all(type(v) in (int,float) and math.isfinite(v) for v in d) and 0<d[0]<=d[1],'RPO-02','invalid native part depth')
        rank.append((o,i,sum(d)/2))
    rank.sort();need(len({x[0] for x in rank})==len(rank),'RPO-02','duplicate native part depth order')
    need(all(a[2]+.0002>=b[2] for a,b in zip(rank,rank[1:])),'RPO-02','depth order contradicts native camera projection')
    active=[i for _,i,_ in rank]
    return [l['id'] for l in layers if l['kind'] in ('background','shadow','set')]+blank+active+[l['id'] for l in layers if l['kind']=='effects'],by,set(blank)

def receipt_roster(d,q,groups,pin):
    fields(d,('format','version','authority','request','exe_sha256','size','rates','complete_three_rates','timing','batches','lints'),'RPO-01','candidate')
    need(d['format']==FORMAT and d['version']==CANDIDATE_VERSION and d['authority']==CA and exact(d['request'],pin) and exact(d['size'],q['size']) and validhex(d['exe_sha256']),'RPO-01','candidate is not bound to current exact authority/request')
    rates=sorted(q['rates']);need(set(d['rates'])==set(d['lints'])==set(rates) and type(d['complete_three_rates']) is bool and d['complete_three_rates']==(set(rates)==set(RATES)),'RPO-02','candidate rate coverage')
    need(isinstance(d['batches'],list) and all(isinstance(b,dict) and b.get('rate') in rates for b in d['batches']),'RPO-03','foreign batch receipt')
    by=defaultdict(list)
    for _,vv in sorted(groups.items()):
        for w in vv:by[w['rate']].append(w)
    for r,rows in by.items():
        need(len(d['rates'][r])==len(rows),'RPO-03','missing or extra output roster')
        lint=d['lints'][r];fields(lint,('scene_sha256','receipt'),'RPO-03','lint claim')
        need(validhex(lint['scene_sha256']) and lint['receipt'].get('clean') is True and type(lint['receipt'].get('frames')) is int and lint['receipt']['frames']==len(rows),'RPO-03','incomplete lint claim')
        b_rows=[]
        for b in d['batches']:
            if b['rate']!=r:continue
            fields(b,('rate','frames','cli_sha256','cli_receipt','scene_sha256'),'RPO-03','batch claim')
            S=b['cli_receipt'];need(b['scene_sha256']==lint['scene_sha256'] and b['cli_sha256']==sha(canonical(S)),'RPO-03','batch/lint hash claim mismatch')
            pics=S.get('pictures');need(isinstance(pics,list) and all(type(x.get('frame')) is int and type(x.get('t_ns')) is int for x in pics) and exact(b['frames'],[x['frame'] for x in pics]),'RPO-03','invalid batch frame/timestamp claim')
            b_rows.extend((x['frame'],x['t_ns']) for x in pics)
        need(b_rows==[(w['n'],w['t_ns']) for w in rows],'RPO-03','batch roster/time claim differs from native')
        for w,x in zip(rows,d['rates'][r]):
            fields(x,('n','i','shot','time','t_ns','image_sha256','decoded_bgr_sha256','width','height','bytes','path'),'RPO-03','candidate frame')
            need(all(exact(x.get(k),w[k]) for k in ('n','i','shot','time','t_ns')) and x['path']==f'{r}/f{w["n"]}.png','RPO-03','candidate frame identity/path differs from exact native roster')
            need(validhex(x['image_sha256']) and validhex(x['decoded_bgr_sha256']) and type(x['bytes']) is int and 0<x['bytes']<=MAX_PNG and exact([x['width'],x['height']],q['size']),'RPO-03','invalid candidate hash/size claim')

def compare(q,F,L,d,pin,read_raster,read_output,*,decoder=decode_png,artifact=('candidate','','','')):
    """Pure pixel proof. Callbacks are trusted local readback capabilities.
    read_raster receives registered ID+hash; read_output receives *derived*
    (rate,n), never a path supplied by candidate. This does not itself grant
    live authority; on_record() supplies and rechecks it."""
    findings=[];byid={};cache=OrderedDict();mem=0;total=0;out_total=0
    labels=[];binary_bad=[];blend_bad=[];shared_bad=[];shared_part_bad=[];shared_review=[];shared=[];exact_count=0;hidden_equal=0;identities={}
    try:
        W,H=q['size'];need(type(W) is int and type(H) is int and 16<=W<=3840 and W*9==H*16,'RPO-02','bounded exact 16:9 canvas required')
        fields(L,('format','request','inputs','mode','rates'),'RPO-02','ledger')
        need(L['format']=='bloodshot-layer-assets-1' and L['request']==q['id'] and exact(L['inputs'],q['inputs']) and L['mode']==MODE,'RPO-02','foreign/stale ledger or not full-canvas prematted')
        X,P=F['xsheet'],F['layerplan'];groups=native(q,F['movement'],X,P,L);receipt_roster(d,q,groups,pin)
        findings.append(stamp('RPO-01','NEEDS REVIEW','pure comparison has no direct live manifest authority; caller must establish it',artifact))
        def raster(ref):
            nonlocal mem,total
            fields(ref,('id','sha256'),'RPO-02','raster reference')
            rid,h=ref['id'],ref['sha256'];need(isinstance(rid,str) and rid and validhex(h),'RPO-02','invalid raster id/hash')
            if rid in cache:
                need(byid[rid]==h,'RPO-02','raster id reused with another hash');cache.move_to_end(rid);return cache[rid]
            raw=read_raster(dict(ref));need(isinstance(raw,bytes) and 0<len(raw)<=MAX_PNG and sha(raw)==h,'RPO-02','actual registered raster bytes/hash mismatch')
            if rid not in byid:byid[rid]=h;total+=len(raw)
            need(byid[rid]==h and len(byid)<=MAX_RASTERS and total<=MAX_RASTER_BYTES,'RPO-02','raster identity or budget exceeded')
            ar=image(decoder(raw,(W,H),'raster'),(W,H),'raster')
            while cache and mem+ar.nbytes>MAX_DECODE_CACHE:
                _,old=cache.popitem(last=False);mem-=old.nbytes
            cache[rid]=ar;mem+=ar.nbytes;return ar
        for tick,rows in sorted(groups.items()):
            reference=None
            for w in rows:
                r,n=w['rate'],w['n'];label=f'{r}:{n}';labels.append(label)
                order,expected,blank=expected_order(q,X,P,w);by={x['id']:x for x in w['a']['layers']}
                part_actors={l['id']:l['actor'] for l in P['layers'] if l['kind']=='part'}
                part_pixels={}
                def sources():
                    for i in order:
                        v=by[i];ar=raster(v['raster'])
                        if i in part_actors:
                            p=expected.get(i);need(exact(v.get('drawn_i'),p['drawn_i'] if p else None),'RPO-02','wrong native held drawing sample')
                            live=bool(np.any(ar[:,:,3]))
                            need(not live if i in blank else (live or p['state']=='occluded'),'RPO-02','raster visibility conflicts with native part')
                            # An opaque foreground can conceal a changed
                            # body layer entirely. Compare actual independent
                            # decoded actor layer bytes and source exposure
                            # at the same native tick even when not visible.
                            # Distinct raster artifact identities are okay.
                            actor=part_actors[i]
                            part_pixels[i]=(w['s']['show'][actor],v.get('drawn_i'),p['state'] if p else None,sha(np.ascontiguousarray(ar).tobytes()))
                        yield ar
                exp,known=composite(sources())
                x=d['rates'][r][n];raw=read_output(r,n)
                need(isinstance(raw,bytes) and 0<len(raw)<=MAX_PNG and len(raw)==x['bytes'] and sha(raw)==x['image_sha256'],'RPO-03','actual candidate output bytes differ from recorded hash/size')
                out_total+=len(raw);need(out_total<=MAX_OUTPUT,'RPO-03','candidate readback budget exceeded')
                got=image(decoder(raw,(W,H),'output'),(W,H),'output')
                decoded=sha(got.tobytes());need(decoded==x['decoded_bgr_sha256'],'RPO-03','candidate self-reported decoded hash differs from actual independent decode')
                diff=np.any(got!=exp,axis=2);bad=int(np.count_nonzero(diff&known));soft=int(np.count_nonzero(diff&~known))
                if bad:binary_bad.append(f'{label} ({bad} exact pixels)')
                if soft:blend_bad.append(f'{label} ({soft} uncalibrated blend pixels)')
                if not bad and not soft:exact_count+=1
                pixkey=sha(exp.tobytes());celkey=sha(canonical([[i,by[i]['raster']['id'],by[i]['raster']['sha256']] for i in order]))
                seen=identities.setdefault(pixkey,celkey)
                if seen!=celkey and not bad and not soft:hidden_equal+=1
                if reference is None:reference=(label,exp,known,got,part_pixels)
                else:
                    old,e0,k0,g0,parts0=reference;pair=f'{old}/{label}@{tick}';shared.append(pair)
                    changed=[k for k in sorted(set(parts0)|set(part_pixels)) if parts0.get(k)!=part_pixels.get(k)]
                    if changed:shared_part_bad.append(f"{pair}:{','.join(changed)}")
                    e_diff=np.any(e0!=exp,axis=2);g_diff=np.any(g0!=got,axis=2);strict=k0&known
                    if bool(np.any((e_diff|g_diff)&strict)):shared_bad.append(pair)
                    elif bool(np.any(e_diff|g_diff)):shared_review.append(pair)
        findings.append(stamp('RPO-02','PASS',f'{len(labels)} native frames; exact exposure, part visibility, far-to-near order and layer source bytes',artifact,labels))
        findings.append(stamp('RPO-03','PASS',f'{len(labels)} actual local output files decoded independently; all hashes, dimensions, clock claim rows checked',artifact,labels))
        findings.append(stamp('RPO-04','FAIL' if binary_bad else 'NEEDS REVIEW' if blend_bad else 'PASS',
                              f'{exact_count}/{len(labels)} exact straight-alpha reference matches; binary mismatch: {binary_bad[:6]}; uncalibrated blend mismatch: {blend_bad[:6]}',artifact,labels))
        findings.append(stamp('RPO-05','FAIL' if shared_bad or shared_part_bad else 'NEEDS REVIEW' if shared_review or not shared else 'PASS',
                              f'{len(shared)} shared native cross-rate comparisons; binary mismatch {shared_bad[:5]}; body layer mismatch {shared_part_bad[:5]}; blend review {shared_review[:5]}; {hidden_equal} legitimate identical reference pictures with different cel identities',artifact,shared,shared))
    except Refused as e:findings.append(stamp(e.rule,'FAIL',str(e),artifact))
    except (ValueError,KeyError,TypeError,ArithmeticError,IndexError,AttributeError,OSError) as e:findings.append(stamp('RPO-02','FAIL',f'malformed or unsafe source/receipt: {type(e).__name__}: {str(e)[:200]}',artifact))
    findings.append(stamp('RPO-06','NEEDS REVIEW','HOLD: raster sole renderrequest parent is not approved returned cel/plate provenance. No calibrated blend semantics, independent semantic observation or proof executable ran. This is not a production render result.',artifact,[] ,['typed art/plate lineage','semantic observer','execution and blend calibration']))
    return stamp_all(findings,artifact)

def safe_bytes(path,max_bytes):
    """Read stable local regular bytes without following a final symlink, hard
    link, FIFO or device. Caller already confined the canonical path."""
    p=Path(path);st=os.lstat(p);need(stat.S_ISREG(st.st_mode) and st.st_nlink==1 and 0<st.st_size<=max_bytes and not getattr(st,'st_flags',0)&0x40000000,'RPO-01','unsafe/unavailable local readback file')
    mark=lambda q:(q.st_dev,q.st_ino,q.st_size,q.st_mtime_ns,q.st_ctime_ns)
    fd=os.open(p,os.O_RDONLY|getattr(os,'O_NOFOLLOW',0)|getattr(os,'O_NONBLOCK',0))
    with os.fdopen(fd,'rb') as f:
        before=os.fstat(f.fileno());need(mark(before)==mark(st),'RPO-01','file changed when opened');b=f.read(max_bytes+1);after=os.fstat(f.fileno())
    need(mark(after)==mark(st)==mark(os.lstat(p)) and len(b)==st.st_size,'RPO-01','file changed during readback');return b

def confined(path,root,allowed=()):
    """Only exact canonical project/declared source paths. Walk from the trusted
    canonical project root without following any subordinate symbolic link."""
    root=Path(root).resolve();p=Path(path);real=p.resolve(strict=True)
    if real in allowed:
        need(not p.is_symlink(),'RPO-01','declared source is a symlink');return real
    need(root in real.parents,'RPO-01','artifact leaves approved project/source scope')
    # Check lexical root-relative path, not just resolved destination.
    lexical=Path(os.path.abspath(p));need(root in lexical.parents,'RPO-01','artifact path leaves lexical scope')
    cur=root
    for part in lexical.relative_to(root).parts:
        cur=cur/part;need(not cur.is_symlink(),'RPO-01','artifact traverses symlink')
    need(cur.resolve()==real,'RPO-01','artifact path changed');return real

def source_paths(project,repo,record):
    """Exact external project-declared sources and repository code files only.
    The candidate cannot supply paths; project and manifest are caller authority."""
    allowed=set();repo=Path(repo).resolve()
    if isinstance(project,dict):
        for st in project.get('stages',[]):
            for f in st.get('files',[]):
                if isinstance(f,str):
                    p=(repo/f).resolve()
                    if p.is_file():allowed.add(p)
    for i,a in record.d['artifacts'].items():
        if i.startswith('src:') and a.get('kind') in ('code','data','report','panel'):
            p=Path(record.file(i)).resolve()
            if repo in p.parents:allowed.add(p)
    return allowed

def parents_current(m,i):
    a=m.d['artifacts'][i];p=dependency_refs(a)
    need(a.get('fp')==record_fingerprint(a),'RPO-01','registered artifact fingerprint changed')
    for q in p:
        x=m.d['artifacts'].get(q['id']) or {}
        need(all(q.get(k)==x.get(k) for k in ('sha256','fp','version')),'RPO-01','stale direct registered parent')
    return p

def on_record(m,policy,candidate,*,project=None,repo=ROOT.parent,reload=True,decoder=decode_png,check_geometry=True):
    """Live authority wrapper. Production gate always reloads Manifest and
    runs real geometry checks with the actual decoder. Test fixtures may
    inject a readback decoder/geometry stub only through this Python API,
    never via candidate JSON or a gate argument."""
    art=(candidate,'','','')
    try:
        def current():return Manifest(m.path,project=m.project,trust=m.trust) if reload else m
        live=current();root=Path(live.root).resolve();allowed=source_paths(project,repo,live);rev=live.d.get('rev')
        cache={};obsfiles={};A=live.d['artifacts']
        a=A[candidate];art=(candidate,a['sha256'],a['version'],a['fp'])
        need(a['kind']=='bloodshot-render-candidate','RPO-01','wrong candidate artifact kind')
        def registered(i,limit=MAX_JSON):
            v=A[i];p=confined(live.file(i),root,allowed)
            raw=safe_bytes(p,limit);need(sha(raw)==v['sha256'],'RPO-01','registered source bytes changed')
            obsfiles[p]=(v['sha256'],limit);return raw
        # Scope every ancestor prior to calling manifest approval checks,
        # which themselves open exact registered input bytes.
        seen=set();stack=[candidate]
        while stack:
            i=stack.pop()
            if i in seen:continue
            seen.add(i);need(len(seen)<=100000,'RPO-01','too many lineage records')
            p=parents_current(live,i);confined(live.file(i),root,allowed);stack.extend(x['id'] for x in p)
        qid=one('renderrequest',a,live);lid=one('bloodshotlayers',a,live)
        la=A[lid];q=json_bytes(registered(qid));L=json_bytes(registered(lid));d=json_bytes(registered(candidate))
        qrefs=[q['inputs'][r]['id'] for r in RQ.ROLES]+[x['id'] for x in q['inputs']['designs']]
        qparents={p['id'] for p in A[qid]['parents']}
        need(len(qrefs)==len(set(qrefs)) and set(qrefs)<=qparents,'RPO-01','request input IDs must be exact direct registered parents before readback')
        need(not RQ.permitted(live,policy,qid),'RPO-01','request/source approval missing or stale')
        need(not RQ._approved(live,policy,'layer artwork',lid,owner=True),'RPO-01','layer approval missing or stale')
        need(len([p for p in la['parents'] if p['id']==qid])==1,'RPO-01','ledger not direct parent of exact request')
        used={r['raster']['id'] for rows in L['rates'].values() for f in rows for r in f['layers']}
        par={p['id'] for p in la['parents']};rasters={i for i in par if A[i]['kind']=='bloodshot-raster'}
        need(used==rasters and all(i==qid or A[i]['kind'] in ('bloodshot-raster','code','data') for i in par),'RPO-01','ledger has missing or unused/foreign raster parents')
        need(RQ.gates_for(policy,'bloodshotlayers')[0].get('bloodshot-pixels')==BL.RULES and 'bloodshot-art' in RQ.gates_for(policy,'bloodshotlayers')[0] and policy.get('human',{}).get('bloodshot-art')=='owner','RPO-01','required typed ledger approval gates absent')
        # A prior machine PASS cannot replace live, matching reviewed findings.
        now=BL.findings(live,policy,lid);old=live.verdict(lid,'bloodshot-pixels',BL.RULES)
        strip=lambda rows:[{k:v for k,v in x.items() if k!='finding'} for x in rows]
        need(old is not None and old['verdict']=='NEEDS REVIEW' and all(x['verdict']!='FAIL' for x in now) and exact(strip(old['evidence']),strip(now)),'RPO-01','live layer findings differ from reviewed evidence')
        F={r:json_bytes(registered(q['inputs'][r]['id'])) for r in RQ.ROLES}
        for des in q['inputs']['designs']:registered(des['id'])
        if check_geometry:
            X,P,M,C=F['xsheet'],F['layerplan'],F['movement'],F['camera']
            xi=q['inputs']['xsheet']['id'];pi=q['inputs']['layerplan']['id'];skel={};skhash={}
            shotid=one('shot-plan',A[xi],live);shots=json_bytes(registered(shotid))
            for who,r in M['skeletons'].items():
                choices=[p['id'] for p in A[pi]['parents'] if A[p['id']]['kind']=='skeleton' and A[p['id']]['sha256']==r['sha256']]
                need(len(choices)==1,'RPO-02','exact registered skeleton parent required per actor');sid=choices[0]
                skel[who]=json_bytes(registered(sid));skhash[who]=A[sid]['sha256']
            h=dict(motion=q['inputs']['movement']['sha256'],camera=q['inputs']['camera']['sha256'],xsheet=q['inputs']['xsheet']['sha256'],skeletons=skhash)
            source_plan=None
            if 'source_semantics' in X:
                planid=one('plan-2',A[xi],live)
                need(planid==one('plan-2',A[q['inputs']['movement']['id']],live),'RPO-02','foreign source plan for native semantic exposure')
                source_plan=json_bytes(registered(planid))
            vx=XS.check(X,M,shots,h['motion'],source_plan=source_plan);vp=LP.check(P,M,C,X,skel,h)
            need(vx and vp and all(x['verdict']=='PASS' for x in vx+vp),'RPO-02','native geometry/exposure independent source rederivation did not fully pass')
        pin=dict(request_id=qid,ledger_id=lid,source_sha256=sha(canonical(live.d['source'])),request_sha256=A[qid]['sha256'],request_fp=A[qid]['fp'],ledger_sha256=la['sha256'],ledger_fp=la['fp'],input_sha256=sha(canonical(q['inputs'])))
        def rr(ref):
            rid=ref['id'];v=A[rid];need(rid in rasters and v['sha256']==ref['sha256'] and not live.problems([rid],policy),'RPO-01','raster current registered authority missing')
            # Legacy request-only or closed selected source pair; neither
            # certifies art by itself. Separate RPV independently checks uses.
            BL.raster_roles(live,v,qid)
            return registered(rid,MAX_PNG)
        base=confined(live.file(candidate),root).parent
        for r,rows in q['rates'].items():
            folder=base/r;need(folder.is_dir() and not folder.is_symlink() and root in folder.resolve().parents,'RPO-03','candidate rate folder not confined')
            need({v.name for v in folder.iterdir()}=={f'f{x["n"]}.png' for x in rows['frames']},'RPO-03','candidate rate has extra/missing file')
        def ro(r,n):
            p=confined(base/r/f'f{n}.png',root);raw=safe_bytes(p,MAX_PNG);obsfiles[p]=(sha(raw),MAX_PNG);return raw
        result=compare(q,F,L,d,pin,rr,ro,decoder=decoder,artifact=art)
        if not any(f['verdict']=='FAIL' for f in result):
            fresh=current();need(fresh.d.get('rev')==rev and exact(fresh.d['source'],live.d['source']) and all(exact(fresh.d['artifacts'].get(i),A[i]) for i in seen),'RPO-01','live authority changed during candidate proof')
            need(not RQ.permitted(fresh,policy,qid) and not RQ._approved(fresh,policy,'layer artwork',lid,owner=True),'RPO-01','source/input approval changed during proof')
            for p,(h,cap) in obsfiles.items():
                need(sha(safe_bytes(confined(p,root,allowed),cap))==h,'RPO-01','readback bytes changed during proof')
            if reload and check_geometry and decoder is decode_png and isinstance(m,Manifest):
                result=[stamp('RPO-01','PASS','exact live authority/current registered files and independent geometry revalidated; candidate readback stable',art) if f['rule']=='RPO-01' else f for f in result]
            else:
                # A test or diagnostic caller cannot manufacture the production
                # gate's measured geometry status by choosing a bypass flag.
                result=[stamp('RPO-01','NEEDS REVIEW','mocked geometry/readback path; no live gate authority',art) if f['rule']=='RPO-01' else f for f in result]
        return stamp_all(result,art)
    except Refused as e:return stamp_all([stamp(e.rule,'FAIL',str(e),art),stamp('RPO-06','NEEDS REVIEW','HOLD: no production authority',art)],art)
    except (ValueError,KeyError,TypeError,ArithmeticError,IndexError,AttributeError,OSError,RQ.Refused) as e:
        return stamp_all([stamp('RPO-01','FAIL',f'live proof refused: {type(e).__name__}: {str(e)[:200]}',art),stamp('RPO-06','NEEDS REVIEW','HOLD: no production authority',art)],art)

def gate(c):
    import policy as PL
    return on_record(c.m,PL.POLICY,c.id,project=c.project,repo=c.root)

def _reg(rule,controls,faults,unit='frame'):
    return dict(id=rule,family='render-proof-on-record',purpose=WHAT[rule],applies_to=['frame','layer'] if unit=='frame' else ['studio'],inputs=['bloodshot-render-candidate-1','render-1','motion-3','xsheet-2','picture-plan-2','bloodshot-layer-assets-1','registered raster/output bytes','manifest'],unit=unit,tolerance='exact binary opaque; translucent reference differences REVIEW',tolerance_source='finish/layers.py stored sRGB over, independent native geometry/clock and current registered bytes',department='render',severity='blocking',controls=['e5_render_on_record:'+c for c in controls],faults=['e5_render_on_record:'+f for f in faults],checker='render/proof_on_record.py')
REGISTRY=[
 _reg('RPO-01',['test_pure_no_authority','test_mock_live_boundary'],['test_candidate_pin_fault','test_stale_mock_authority','test_path_scope'],'record'),
 _reg('RPO-02',['test_exact_native_opaque','test_hidden_and_different_cels_same_pixels'],['test_wrong_depth_order','test_wrong_native_tick','test_wrong_drawing','test_raster_hash_fault'],'record'),
 _reg('RPO-03',['test_exact_native_opaque'],['test_output_hash_fault','test_wrong_decoded_hash','test_wrong_batch_clock','test_candidate_path_fault']),
 _reg('RPO-04',['test_exact_native_opaque','test_soft_blend_review'],['test_visible_layer_swapped','test_repeated_wrong_frame','test_soft_under_opaque_exact']),
 _reg('RPO-05',['test_hidden_and_different_cels_same_pixels','test_exact_native_opaque'],['test_shared_tick_wrong_visible_source','test_shared_tick_hidden_body_layer_changed']),
 _reg('RPO-06',['test_pure_no_authority','test_mock_live_boundary'],['test_production_never_approved'],'record')]
