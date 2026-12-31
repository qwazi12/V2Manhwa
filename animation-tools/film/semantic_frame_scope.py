"""Exact native per-frame semantic obligations from independent picture plan.

This is not an observer or a renderer. It derives the units an independent
observer/reviewer owes in the actual decoded image, using current native pose,
projection and visibility records. Off-camera parts are explicitly accounted
for as world-state obligations; no visual pass is inferred from absence.
"""
import math,sys,hashlib,json
from pathlib import Path
import numpy as np
ROOT=Path(__file__).resolve().parent.parent
sys.path[:0]=[str(ROOT),str(ROOT/'gates'),str(ROOT/'grey3d'),str(ROOT/'film')]
import rendered as RD
from grey3d.motion3_clock import MotionClock
RULES='semantic-frame-scope-1'
class Refused(ValueError):pass
def need(ok,why):
    if not ok:raise Refused(why)
def dig(x):return hashlib.sha256(json.dumps(x,sort_keys=True,separators=(',',':'),allow_nan=False).encode()).hexdigest()
def project_box(g,w,h):
    if not g or 'p' not in g and 'poly' not in g:return None
    points=np.asarray(g.get('p',g.get('poly')),float)
    need(points.ndim==2 and points.shape[1]==2 and np.isfinite(points).all(),'invalid independent part projection')
    margin=float(g.get('w',0))/2;need(math.isfinite(margin) and margin>=0,'bad projection width')
    a=np.maximum([0,0],np.floor(points.min(0)-margin).astype(int))
    b=np.minimum([w,h],np.ceil(points.max(0)+margin).astype(int))
    return [int(a[0]),int(a[1]),int(b[0]),int(b[1])] if b[0]>a[0] and b[1]>a[1] else None
def prepare(plan,motion,camera):
    need(plan.get('format')=='picture-plan-2' and motion.get('format')=='motion-3' and camera.get('format')=='camera-1','wrong typed source inputs')
    C=MotionClock.from_motion(motion);w,h=plan['size']
    need(type(w) is int and type(h) is int and 16<=w<=3840 and 16<=h<=2160,'bounded frame size')
    parts={}
    for actor,A in plan['actors'].items():
        for z in A['parts']:
            need(z['id'] not in parts and z['side'] in ('L','R','C'),'duplicate/invalid canonical part')
            parts[z['id']]=(actor,z)
    need(set(plan['actors'])==set(motion['skeletons']),'actor roster differs from actual native rigs')
    frame_index={}
    for rate,frames in plan['expected'].items():
        need(rate in ('24','48','60'),'unsupported rate')
        expected=list(C.full_export(int(rate)))
        need([f['i'] for f in frames]==expected and all(type(f['n']) is int and f['n']==n for n,f in enumerate(frames)),'missing or duplicate frame roster')
        for f in frames:
            k=(rate,f['n']);need(k not in frame_index,'duplicate frame')
            frame_index[k]=f
    return dict(plan=plan,motion=motion,camera=camera,parts=parts,index=frame_index,projection=RD.Plan(plan,motion,camera),size=[w,h])
def frame_scope(P,rate,n):
    rate=str(rate);f=P['index'][rate,n];i=f['i'];shot=f['shot'];w,h=P['size'];J=P['projection'];M=J.camera(J.shot(i),i)
    need(type(i) is int and i>=0,'invalid native index')
    expected={z['id']:z for z in f['parts']};need(len(expected)==len(f['parts']) and set(expected)<=set(P['parts']),'foreign or duplicate expected part')
    owed=[];held=[];off=[];scope_base=dict(rate=rate,frame=n,i=i,shot=shot,canvas=[w,h])
    def obligation(part,q,box,state):
        ident=part+'/'+q
        if len(ident)>128:ident='unit-'+dig([part,q])[:40]
        owed.append(dict(id=ident,question=q,place={'box':box},state=state))
    for pid,(actor,p) in sorted(P['parts'].items()):
        q=expected.get(pid)
        if q is None:
            current=P['motion']['samples'][i]['actors'].get(actor)
            if current is None:
                off.append(dict(part=pid,actor=actor,status='actor-absent',note='native lifecycle gate must account for existence'))
            else:
                g=J.geometry(pid,M,current['joints']);box=project_box(g,w,h)
                # Refuse missing visible parts; explicit out/absent proof is
                # separate from renderer claims and never visual approval.
                if g.get('out') or ('p' in g and box is None):
                    off.append(dict(part=pid,actor=actor,status='independent-outside-frame',box=box))
                else:
                    held.append(dict(part=pid,actor=actor,box=box,reason='expected record omits present actor part; exact visual evidence missing'))
            continue
        need(q['actor']==actor and q['side']==p['side'] and q['state'] in ('visible','partial','occluded','out'),'expected actor or side differs from independent canonical part')
        k=q['drawn_i'];need(type(k) is int and 0<=k<=i,'invalid held drawing index')
        pose=P['motion']['samples'][k]['actors'].get(actor)
        need(pose is not None,'planned displayed part lacks exact held actor pose')
        g=J.geometry(pid,M,pose['joints']);box=project_box(g,w,h)
        state=q['state'];info=dict(part=pid,actor=actor,side=p['side'],state=state,drawn_i=k,box=box)
        if state=='out' and box is None:off.append(info);continue
        if box is None:
            held.append(dict(info,reason='no independent projected visual region; cannot judge art'));continue
        qs=['distinct-region','part-identity','landmark']
        if p['side'] in ('L','R'):qs.append('side')
        name=p['name'].lower()
        if name.endswith('hand') or name.endswith('palm'):qs.append('finger-count')
        if any(x in name for x in ('hand','foot','thumb','finger')):qs.append('contact')
        for kind in qs:obligation(pid,kind,box,state)
    need(len({x['id'] for x in owed})==len(owed),'duplicate semantic obligation')
    return dict(**scope_base,owed=owed,unresolved_geometry=held,explicit_offscreen=off,
                scope_sha256=dig([scope_base,owed,held,off]))

def aggregate(P,rate):
    """Group exact per-frame obligations by shot and semantic unit.
    Each group records all native ticks/frame indices and a canonical digest
    of its independently derived boxes/state. Missing geometry is never
    included as a measured group.
    """
    rate=str(rate);groups={};held=[];off=0
    for r,n in sorted(P['index'],key=lambda k:(int(k[0]),k[1])):
        if r!=rate:continue
        f=frame_scope(P,r,n);off+=len(f['explicit_offscreen'])
        for q in f['owed']:
            k=(f['shot'],q['id']);groups.setdefault(k,[]).append(dict(n=n,i=f['i'],scope=q))
        for q in f['unresolved_geometry']:
            held.append(dict(shot=f['shot'],n=n,i=f['i'],detail=q,scope_sha256=f['scope_sha256']))
    out=[]
    for (shot,u),rows in sorted(groups.items()):
        out.append(dict(id=shot+'/'+u,shot=shot,rate=int(rate),entity=u,
            frames=[rows[0]['n'],rows[-1]['n']+1],frame_ids=[q['n'] for q in rows],
            native_ticks=[q['i'] for q in rows],coverage_sha256=dig(rows),count=len(rows),
            question=rows[0]['scope']['question'],
            states=sorted(set(q['scope']['state'] for q in rows))))
    return dict(groups=out,unresolved=held,explicit_offscreen_count=off)
