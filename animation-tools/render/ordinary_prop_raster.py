"""Actual future whole-prop raster copy stage, never an actor cel.
Only current owner-approved/independently observed isolated same-view source
art and independently rederived finite prism projection are accepted.
No renderer or provider invocation. Actual final contact/depth independent
observer remains a separate gate.
"""
from pathlib import Path
from types import SimpleNamespace as NS
import numpy as np
from finish import production_cels as PC,production_cel_worker as CW,cel_on_record as CEL
from render import prop_raster_requests as PR,prop_render_work as PW,raster_provenance as RPV,request as RQ,environment_visual as EV
from world import environment_art_returns as EAR,background_plan as BG
from motion import worker as W
from studio import media_authority as MA
from assets import historical_character_archive as HA
MODE='ordinary-prop-raster';KIND=PR.ORDINARY_RAW
RULES='ordinary-prop-raster-1';WORKER='render/ordinary_prop_raster.py'
need=PC.need;wait=PC.wait;same=PC.same

def match(doc,o,request):
    need(doc['format']==PR.RULES and doc['profile']=='bloodshot' and doc['inputs']['request']==request and doc['production_release'] is False,'foreign ordinary prop raster request')
    hits=[u for f in doc['frames'] if (f['clock']['rate'],f['clock']['shot'],f['clock']['i'])==(str(o['fps']),o['shot'],o['frames'][0]) for u in f['props'] if u['logical']==o['logical']]
    need(len(hits)==1,'missing/duplicate exact current ordinary prop raster use')
    u=hits[0];need(same(u['ordinary']['declaration'],o) and o in doc['declarations'] and u['scope_sha256']==PC.digest(u['scope']),'foreign/edited ordinary prop output declaration')
    wait(not u['ordinary']['holds'] and not u['holds'] and u['scope']['source'] is not None,'ambiguous native prop/held grip/source occlusion: no copy')
    return u

def expected_geometry(L,clock,object_id,faces):
    loc=L.shotloc[clock['shot']]['location'];geo={k:v for k,v in L.geometry(loc,clock['i']).items() if v['role']=='prop' and v['object']==object_id}
    need(set(geo)==set(faces) and geo,'foreign or incomplete independently projected prop shell')
    # No other objects and no invented hidden color. Independent ray-plane
    # intersection implementation is EV.independent_depth, not renderer.
    proxy=NS(w=L.w,h=L.h,cams=L.cams,shotloc=L.shotloc,locations={loc:{**L.locations[loc],'sky':None}},geometry=lambda *_:geo)
    g=EV.independent_depth(proxy,clock['shot'],clock['i'])
    wait(not np.any(g['tie']),'ambiguous isolated source prop depth edge; independent region needed')
    mask=g['front']>=0;wait(mask.any(),'offscreen/empty source requires separate explicit transparent proof')
    ids=sorted({g['ids'][j] for j in np.unique(g['front'][mask])})
    return mask,ids

def measure_pixels(arr,mask,ids,owed,size):
    w,h=size
    need(isinstance(arr,np.ndarray) and arr.dtype==np.uint8 and arr.shape==(h,w,4),'exact full canvas BGRA source required')
    need(mask.shape==(h,w) and mask.dtype==bool and mask.any(),'missing independent projected prop support')
    need(ids==sorted(owed),'isolated observed prop-face ownership differs from approved source')
    need(np.all(arr[mask,3]==255) and not np.any(arr[~mask]),'source prop alpha/color outside exact independently projected support or missing opaque source')
    return dict(decoded_bgra_sha256=W.sha(np.ascontiguousarray(arr).tobytes()),mask_sha256=W.sha(np.ascontiguousarray(mask).tobytes()),visible_pixels=int(mask.sum()),observed_faces=ids,authority='TECHNICAL_EXACT_SOURCE_ALPHA_COPY_ONLY')

def derive(m,c,rec,selected,guards,o):
    MA.active(MODE,'ordinary-prop-ledger');ids=[i for i in selected if rec[i][1]['kind']!='code'];by={rec[i][1]['kind']:i for i in ids}
    need(len(ids)==3 and set(by)=={'renderrequest',PR.KIND,EAR.PROP_KIND},'exact selected native request, prop raster request and approved isolated source art')
    qi,ri,ai=(by[k] for k in ('renderrequest',PR.KIND,EAR.PROP_KIND));PC.approved(c,m,[*selected,*guards])
    q=RPV.jd(rec,qi);from policy import POLICY
    need(not RQ.verify(m,POLICY,q) and not RQ.permitted(m,POLICY,qi),'stale approved native request')
    doc=RPV.jd(rec,ri);u=match(doc,o,PC.pin(rec[qi][1]));scope=u['scope']
    need(scope['source']==PC.pin(rec[ai][1]),'same hash but foreign prop source artifact')
    row=EAR.native_prop_row(rec,ai,c,m);need(row['prop']['id']==scope['prop'] and (row['use']['rate'],row['use']['frame'],row['use']['shot'],row['use']['i'])==(scope['clock']['rate'],scope['clock']['n'],scope['clock']['shot'],scope['clock']['i']),'source prop art wrong native rate/shot/use')
    # The work artifact must actually bind current native geometry and source
    # art. No source-only file lookup or stale in-memory claim.
    wi=doc['inputs']['work']['id'];need(wi in PC.selected(rec[ri][1]) and doc['inputs']['work']==PC.pin(rec[wi][1]),'foreign prop work artifact')
    work=RPV.jd(rec,wi);li=work['inputs']['layout']['id'];need(li in PC.selected(rec[wi][1]) and work['inputs']['layout']==PC.pin(rec[li][1]),'foreign current native layout')
    F={k:RPV.jd(rec,q['inputs'][k]['id']) for k in RQ.ROLES};L=BG.Layout(F['movement'],RPV.jd(rec,li),F['layerplan'],F['camera'],PW.MotionClock.from_motion(F['movement']),BG.export_rate(int(scope['clock']['rate'])),*q['size'])
    need(same(L.ledger(scope['clock']['i'])[scope['prop']]['transform'],scope['native_transform']),'current prop transform differs from raster request')
    mask,faces=expected_geometry(L,scope['clock'],scope['prop'],scope['faces'])
    # Exact registered bytes from current signed media scope; never synthesize
    # paint for uncovered or unknown parts. Writer copies approved PNG bytes.
    raw=RPV.stable(rec,ai,RPV.P.MAX_PNG);arr=RPV.decode_image(raw,q['size'],'raster')
    d=measure_pixels(arr,mask,faces,row['surface_ids'],q['size'])
    return raw,dict(format=RULES,request=PC.pin(rec[qi][1]),request_set=PC.pin(rec[ri][1]),source=PC.pin(rec[ai][1]),scope_sha256=u['scope_sha256'],output=o,measurements=d,source_sha256=W.sha(raw),production_release=False)

def stage(m,root,project,selected,guards,output,declared,*,approved_media=False):
    need(approved_media is True,'ordinary prop raster is material media; current explicit signed scope required')
    MA.active(MODE);MA.require(m,project,MODE,declared)
    p=CW.attempt_folder(m,output);live,c,rec=CW.selected_tree(m,root,project,selected,guards);raw,d=derive(live,c,rec,selected,guards,declared);CW.snapshot_same(live,c,rec,selected,guards)
    W.atomic_output(p,{declared['path']:raw});f=p/declared['path']
    try:CW.snapshot_same(live,c,rec,selected,guards);need(W.sha(f.read_bytes())==d['source_sha256'],'staged source copy changed')
    except Exception:
        if f.is_file() and not f.is_symlink() and W.sha(f.read_bytes())==d['source_sha256']:f.unlink()
        raise
    return dict(d,mode=MODE,output=declared|{'sha256':d['source_sha256']})
def inspect(c):
    # Current producer authorization before any byte hash/decode.
    MA.active(MODE,'ordinary-prop-ledger');o=HA.require_read_scope(c.m,c.project,c.id,WORKER,MODE)
    a=c.m.d['artifacts'][c.id];m,ctx,rec=CW.selected_tree(c.m,c.root,c.project,PC.selected(a),PC.guarded(a))
    raw,d=derive(m,ctx,rec,PC.selected(a),PC.guarded(a),o)
    need(Path(c.file).resolve()==m.file(c.id).resolve() and W.sha(Path(c.file).read_bytes())==a['sha256']==W.sha(raw),'actual prop raster copy differs from exact approved source bytes')
    CW.snapshot_same(m,ctx,rec,PC.selected(a),PC.guarded(a));d['artifact']=PC.pin(a);return d
def gate(c):
    a=c.m.d['artifacts'][c.id]
    def f(v,msg):return [dict(rule='OPR-01',verdict=v,entity=c.id,unit='prop-raster',shot=a.get('shot') or 'all',frames=a.get('frames'),units=[c.id] if v=='PASS' else [],missing=[c.id] if v!='PASS' else [],observed=msg,expected='exact signed current source-copy pixels and independent projected support; no final visual authority',evidence=dict(kind='declared' if v=='NEEDS REVIEW' else 'measured',checker=WORKER,checker_version=RULES,artifact=c.id,version=a['version'],fingerprint=a['fp'],sha256=a['sha256']))]
    try:d=inspect(c);return f('PASS','actual exact isolated approved source PNG copy and independently projected opaque support; no final art/contact approval')
    except (PC.Hold,MA.Refused,HA.Hold,EAR.Hold) as e:return f('NEEDS REVIEW',str(e)[:250])
    except (Exception,SystemExit) as e:return f('FAIL',str(e)[:250])
REGISTRY=[dict(id='OPR-01',family='prop-render',department='render',purpose='actual exact isolated source prop RGBA copy and independent finite silhouette',applies_to=['prop','frame'],checker=WORKER+':gate',inputs=['renderrequest',PR.KIND,EAR.PROP_KIND],unit='prop-raster',tolerance='exact all pixels and independently projected opaque support',tolerance_source='current owner/source-approved isolated prop view and camera',severity='blocking',controls=['f_ordinary_prop_consumer:test_two_sources_and_exact_alpha'],faults=['f_ordinary_prop_consumer:test_wrong_alpha_or_stale_source','f_ordinary_prop_consumer:test_no_media_scope'])]
