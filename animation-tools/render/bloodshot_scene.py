"""Bloodshot hybrid2 full-canvas approved raster compositor (not an art generator).

A layer ledger must be independently pixel/ownership/occlusion reviewed, registered
as bloodshotlayers and owner-approved. Each raster is a direct registered parent.
No such production policy is installed by this module. Do not use design packs as
frame artwork. This module exports a scene only; a separate independently observed
render-result gate must validate output pixels. The existing generic hybrid2 binary
uses a 960x540 logical canvas; exact 16:9 output can be requested at other sizes.
"""
import hashlib,json,math,os,re,sys
from pathlib import Path
import cv2,numpy as np
HERE=Path(__file__).resolve().parent
if str(HERE) not in sys.path: sys.path.insert(0,str(HERE))
import request as RQ

FORMAT='bloodshot-layer-assets-1'; VERSION='bs-scene-1'; MAX_FRAMES=15000; MAX_IMAGES=4096; MAX_BYTES=500_000_000

def sha(b): return hashlib.sha256(b).hexdigest()
def exact(a,b): return json.dumps(a,sort_keys=True,separators=(',',':'),allow_nan=False)==json.dumps(b,sort_keys=True,separators=(',',':'),allow_nan=False)
def require(ok,reason):
    if not ok: raise RQ.Refused([reason])

def plan(q,F,ledger,read,*,prop_requests=None):
    """Pure scene compilation. `read` resolves exact registered raster refs.
    No authority at this boundary; production callers must use export().
    Layers are already camera-projected, including holds and pixel-level mattes.
    This adapter never shifts art to a joint or guesses hidden paint.
    """
    if ledger.get('format')=='bloodshot-prop-layer-assets-1':
        require(prop_requests is not None,'exact distinct current ordinary prop request context required')
        from render import ordinary_prop_ledger as OPL
        return OPL.compile_scene(q,F,ledger,prop_requests,read)
    require(prop_requests is None,'foreign prop request on legacy ordinary ledger')
    W,H=q['size']; require(type(W) is int and type(H) is int and W*9==H*16 and 16<=W<=3840,'only bounded exact 16:9 hybrid2 canvas supported')
    require(ledger.get('format')==FORMAT and ledger.get('request')==q['id'] and exact(ledger.get('inputs'),q['inputs']),'stale/other request or input lineage')
    require(ledger.get('mode')=='FULL_CANVAS_PREMATTED','independently approved full canvas prematted layers required')
    X,P=F['xsheet'],F['layerplan']; L=P['layers']; ids=[l['id'] for l in L]
    require(ids==q['layers'] and len(ids)==len(set(ids)) and L[0]['kind']=='background','wrong layer set')
    require(set(ledger['rates'])==set(q['rates']),'rate coverage mismatch')
    cache={}; total=0; scenes={}
    for r,Q in q['rates'].items():
        require(r in ('24','48','60') and exact(Q['fps'],[int(r),1]),'unsupported rate')
        frames=Q['frames']; art=ledger['rates'][r]; E=P['expected'][r]; S=X['rates'][r]['frames']
        require(0<len(frames)<=MAX_FRAMES and len(frames)==len(art)==len(E)==len(S)==Q['frames_n'],'frame coverage mismatch')
        rows=[]; image_slots={}; slots=[]
        for k,(f,e,x,a) in enumerate(zip(frames,E,S,art)):
            key={j:f[j] for j in ('n','i','shot')}; require(all(exact({j:v.get(j) for j in key},key) for v in (e,x,a)),'frame/clock/shot mismatch')
            require(exact(a.get('show'),x['show']),'wrong exposure on rendered frame')
            A=a['layers']; require([v['id'] for v in A]==ids,'layer coverage/order mismatch')
            parts={p['layer']:p for p in e['parts']}; require(len(parts)==len(e['parts']),'duplicate expected part')
            # All set occlusion is already matted into approved full-canvas cels.
            # Sort dynamic actor parts by native depth; other layers retain plan order.
            def depth(l):
                p=parts.get(l['id'])
                if p is None or p.get('state')=='out':return -1
                value=p.get('order');require(type(value) is int and value>=0,'active part has no exact integer depth order')
                return value
            ranks=[(depth(l),l) for l in L if l['kind']=='part'];rank=[n for n,_ in ranks if n>=0]
            require(len(rank)==len(set(rank)),'duplicate active part depth')
            order=[l for l in L if l['kind'] in ('background','shadow','set')]+[l for _,l in sorted(ranks,key=lambda x:x[0])]+[l for l in L if l['kind']=='effects']
            require(len(order)==len(L),'unknown layer kind')
            by={v['id']:v for v in A}; row=[]
            for l in order:
                v=by[l['id']]; ref=v.get('raster'); require(isinstance(ref,dict) and set(ref)=={'id','sha256'},'invalid raster ref')
                rid,h=ref['id'],ref['sha256']; require(isinstance(rid,str) and isinstance(h,str) and re.fullmatch('[0-9a-f]{64}',h),'invalid raster identity')
                if rid not in cache:
                    raw=read(ref); require(sha(raw)==h,'raster bytes changed'); total+=len(raw)
                    require(total<=MAX_BYTES and len(cache)<MAX_IMAGES,'bounded asset budget exceeded')
                    require(raw[:8]==b'\x89PNG\r\n\x1a\n' and len(raw)>=33 and raw[12:16]==b'IHDR' and int.from_bytes(raw[16:20],'big')==W and int.from_bytes(raw[20:24],'big')==H,'raster not exact PNG canvas')
                    im=cv2.imdecode(np.frombuffer(raw,np.uint8),cv2.IMREAD_UNCHANGED)
                    require(im is not None and im.shape==(H,W,4) and im.dtype==np.uint8,'raster not exact 8-bit RGBA')
                    alpha=im[:,:,3]; cache[rid]=(h,raw,int(np.count_nonzero(alpha)),bool((alpha==255).all()))
                hh,raw,count,opaque=cache[rid]; require(hh==h,'raster ID reused with another hash')
                if l['kind']=='background': require(opaque,'transparent/missing background')
                if l['kind']=='part':
                    p=parts.get(l['id']); present=p is not None and p['state']!='out'
                    require((count==0) if not present else (count>0 or p['state']=='occluded'),'part visibility contradicts expected pose')
                    require(v.get('drawn_i')==(p['drawn_i'] if p is not None else None),'wrong source drawing sample')
                # no silent layer removal; fully transparent cels can be omitted from draw commands.
                if count:
                    if rid not in image_slots:
                        image_slots[rid]=len(slots)+1; slots.append(rid)
                    row.extend([1,image_slots[rid],960,540,0,0,1,0,1,0])
            require(row,'empty frame'); rows.append(' '.join(map(str,row)))
        scenes[r]=(slots,rows)
    return scenes,cache

def export(m,policy,request_id,ledger_id,out,exe,exe_sha):
    """Approved-only export. Does not call Bloodshot or manufacture landmarks.
    Commands are immutable review instructions, not release authority. Recheck
    permissions, exact input hashes and executable identity before any invocation.
    """
    require(not RQ.permitted(m,policy,request_id),'render request not currently permitted')
    a=m.d['artifacts'].get(ledger_id) or {}; require(a.get('kind')=='bloodshotlayers','approved bloodshotlayers ledger missing')
    require('bloodshot-art' in RQ.gates_for(policy,a['kind'])[0] and policy.get('human',{}).get('bloodshot-art')=='owner','explicit owner art gate missing')
    require(not RQ._approved(m,policy,'layer artwork',ledger_id,owner=True),'layer artwork not currently approved')
    from bloodshot_layers import RULES as LR, findings as live_findings
    require(RQ.gates_for(policy,a['kind'])[0].get('bloodshot-pixels')==LR,'independent pixel gate missing/stale')
    actual=live_findings(m,policy,ledger_id); old=m.verdict(ledger_id,'bloodshot-pixels',LR)
    # Never reuse a historical or fabricated machine PASS in place of this live measurement.
    require(old is not None and old['verdict']=='NEEDS REVIEW' and all(x['verdict']!='FAIL' for x in actual),'live raster evidence missing or failed')
    strip=lambda rows:[{k:v for k,v in x.items() if k!='finding'} for x in rows]
    require(exact(strip(old['evidence']),strip(actual)),'registered pixel findings differ from live decoded evidence')
    par={p['id'] for p in a['parents']}; require(request_id in par,'request not ledger parent')
    q=RQ._read(m,request_id); F=RQ.files(m,q); ledger=RQ._read(m,ledger_id); used=set()
    def read(ref):
        rid=ref['id']; require(rid in par and rid!=request_id,'raster is not direct ledger parent')
        p=m.d['artifacts'].get(rid) or {}; require(p.get('kind')=='bloodshot-raster' and p.get('sha256')==ref['sha256'],'wrong registered raster identity')
        require(not m.problems([rid],policy),'raster registry problem')
        used.add(rid); return m.file(rid).read_bytes()
    scenes,cache=plan(q,F,ledger,read); require(par==used|{request_id},'unused/foreign ledger parents')
    exe=Path(exe).resolve(); require(exe.is_file() and os.access(exe,os.X_OK) and sha(exe.read_bytes())==exe_sha,'unverified executable')
    out=Path(out).absolute(); require(not out.exists() and not out.is_symlink() and '\n' not in str(out) and '\r' not in str(out),'new safe output path required')
    require(not RQ.permitted(m,policy,request_id) and not RQ._approved(m,policy,'layer artwork',ledger_id,owner=True),'authority changed during export')
    out.mkdir(); C=[]; records=[]
    for rid,(h,b,_,_) in cache.items():
        name=f'{h}.png'; p=out/name
        if not p.exists(): p.write_bytes(b)
        records.append(dict(id=rid,sha256=h,path=name))
    for r,(slots,rows) in scenes.items():
        s=out/f'scene-{r}.txt'; b=scene_text(r,slots,rows,lambda rid:out/f'{cache[rid][0]}.png'); s.write_bytes(b)
        C.append(dict(rate=r,scene=s.name,sha256=sha(b),env={'HYBRID_SCENE':str(s)},argv=[str(exe),'--lint','--json','--size',f"{q['size'][0]}x{q['size'][1]}",'--shutter-samples','1']))
    receipt=dict(format=VERSION,request=q['id'],request_artifact=request_id,ledger=ledger_id,ledger_sha256=a['sha256'],exe_sha256=exe_sha,rasters=records,commands=C,authority='EXPORT_ONLY_NO_RENDER_OR_PIXEL_APPROVAL')
    (out/'scene-export.json').write_text(json.dumps(receipt,sort_keys=True)); return receipt

def scene_text(rate,slots,rows,path):
    paths=[str(path(rid)) for rid in slots]; require(all('\n' not in p and '\r' not in p for p in paths),'newline in scene path')
    return '\n'.join([f'hybrid2 {len(rows)} {int(rate)} {len(paths)} 0',*paths,*rows]).encode()
