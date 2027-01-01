"""Independent per-character mouth component calibration contract.

The current C2/C3 catalogue has no approved mouth components. A new record
cannot waive acquisition: it must identify an exact future approved
component role, selected rights/pack metadata, actual local RGBA and its
independent source observations. No performer/renderer can self-certify.
"""
import math,hashlib
import numpy as np
from motion import worker as W
from finish import speech_performance as SP,sound_master as SM
from narration import source_review as SR
from studio.manifest import Manifest
KIND='mouth-component-calibration';RULES='mouth-component-calibration-1';REVIEW='mouth-component-review';REVIEW_RULE='mouth-component-review-1'
MARKS=('left_corner','right_corner','upper_lip','lower_lip')
VIEWS={'front','side','threequarter'} # rear-view lips are not visible

def need(ok,msg):
    if not ok:raise ValueError(msg)

def pin(m,i):return SR.pin(m,i)

def validate_metadata(d,pack,link,multi,entry,rgba):
    """Pure structure + measured actual RGBA; external approval is separately
    verified by registered(). Never infer geometry or source from pixels.
    """
    need(set(d)=={'format','inputs','actor','view','expression','viseme','role','view_yaw','source_view','source_expression','component_sources','decoded_pixel_sha256','landmarks','mouth_plane','head_geometry','observation'} and d['format']==RULES,'exact calibration metadata shape required')
    a,v,e,vis=(d[k] for k in ('actor','view','expression','viseme'));need(a==pack['actor']==link['actor']==multi['actor'] and v in VIEWS and vis in set(SP.PHONE.values()),'foreign actor, unsupported view or viseme')
    need(d['role']=='mouth:'+v+':'+e+':'+vis and entry['role']==d['role'] and entry['view']==v and entry['side']=='C' and entry['state']==pack['active_state']==link['state']==multi['state'],'foreign mouth view/expression/viseme/state')
    refs=pack['source_views'];need(v in refs['turnarounds'] and e in refs['expressions'] and d['source_view']==refs['turnarounds'][v] and d['source_expression']==refs['expressions'][e],'missing exact approved source character view/expression; no fallback')
    yaw=d['view_yaw'];need(type(yaw) in (int,float) and math.isfinite(yaw) and yaw==d['source_view']['yaw'] and -180<=yaw<=180,'actual signed directional view yaw required; do not mirror an opposite view')
    need(entry['art']['sources']==d['component_sources'] and type(d['component_sources']) is list and bool(d['component_sources']),'component original source provenance missing')
    src={(z['id'],z['sha256']) for z in d['component_sources']};need({(d[k]['id'],d[k]['sha256']) for k in ('source_view','source_expression')}<=src,'component must cite exact approved view and expression source roles')
    h=[x for x in pack['body'] if x['part']=='head' and x['side']=='C' and x['actor']==a];need(len(h)==1 and h[0]['geometry']==d['head_geometry'] and d['head_geometry']['frame']=='head','exact canonical head-local geometry missing')
    need(d['decoded_pixel_sha256']==entry['decoded_pixel_sha256']==hashlib.sha256(np.ascontiguousarray(rgba).tobytes()).hexdigest(),'actual mouth pixels differ from independent component observation')
    need(rgba.dtype==np.uint8 and rgba.ndim==3 and rgba.shape[2]==4 and [rgba.shape[1],rgba.shape[0]]==entry['art']['size'] and np.any(rgba[...,3]>0),'mouth component must have actual visible RGBA')
    need(type(d['observation']) is str and len(d['observation'].strip())>=20,'independent role, source and mouth anchor observation required')
    need(set(d['landmarks'])==set(MARKS),'complete exact lip/corner landmarks required')
    plane=d['mouth_plane'];need(set(plane)=={'basis','origin_m','normal','left','up','max_planar_error_m'} and plane['basis']=='canonical-head-local-m','explicit actor-specific head-local plane required')
    def vec(x,n):
        need(type(x) is list and len(x)==n and all(type(k) in (int,float) and math.isfinite(k) for k in x),'nonfinite or missing measured coordinates');return np.array(x,float)
    o=vec(plane['origin_m'],3);normal,left,up=[vec(plane[k],3) for k in ('normal','left','up')];B=np.stack([left,up,normal],axis=1)
    need(np.max(np.abs(B.T@B-np.eye(3)))<=1e-6 and abs(np.linalg.det(B)-1)<=1e-6,'nonorthonormal or mirrored mouth plane')
    eps=plane['max_planar_error_m'];need(type(eps) in (int,float) and math.isfinite(eps) and 0<=eps<=.005,'explicit bounded measured mouth plane residual required')
    g=d['head_geometry'];start,end=vec(g['a'],3),vec(g['b'],3);radius=g['radius'];need(type(radius) in (int,float) and math.isfinite(radius) and radius>0,'missing exact head radius')
    axis=end-start;den=float(axis@axis);need(den>0,'collapsed head part')
    local={};xy={}
    for name,z in d['landmarks'].items():
        need(set(z)=={'head_local_m','component_px','source_view_px','source_expression_px'},'incomplete independent source landmarks')
        q=vec(z['head_local_m'],3);near=start+axis*np.clip(float((q-start)@axis)/den,0,1);need(np.linalg.norm(q-near)<=radius+eps,'mouth landmark outside exact head envelope');need(abs((q-o)@normal)<=eps,'landmark lies outside declared calibrated mouth plane');local[name]=B.T@(q-o)
        p=vec(z['component_px'],2);x,y=np.rint(p).astype(int);need(0<=p[0]<rgba.shape[1] and 0<=p[1]<rgba.shape[0] and 0<=x<rgba.shape[1] and 0<=y<rgba.shape[0] and rgba[y,x,3]>0,'landmark has no actual painted support');xy[name]=p
        for k,ref in (('source_view_px',d['source_view']),('source_expression_px',d['source_expression'])):
            p=vec(z[k],2);need(0<=p[0]<ref['size'][0] and 0<=p[1]<ref['size'][1],'source landmark outside exact approved source view')
    need(local['left_corner'][0]>local['right_corner'][0] and local['upper_lip'][1]>=local['lower_lip'][1],'swapped or inverted mouth landmarks')
    need(np.linalg.norm(xy['right_corner']-xy['left_corner'])>0,'collapsed component lip corners')
    return True


def registered(m,id,*,review=True):
    """Current exact future reviewed calibration. No new PNGs; actual bytes
    decoded only if a complete independently approved C3 mouth role exists.
    Current C3 cannot reach this branch, and metadata flags cannot waive it.
    """
    from assets import design_adoption as DA,component_catalog as CC
    from studio.art_terminal_verifier import signed
    A=m.d['artifacts'];a=A[id];need(a['kind']==KIND and not a['draft'] and m.source_ok(),'current exact source permission and calibration required')
    SM.security_closure(m,[id]);d=W.exact_json(SM.read(m.file(id),a['sha256']),'mouth calibration')
    types={'pack':'asset-pack','link':CC.LINK_KIND,'multiview':CC.MULTI_KIND,'component':'component-materialized'}
    need(set(d['inputs'])==set(types),'calibration needs exact four direct roles')
    ids={k:v['id'] for k,v in d['inputs'].items()};need(len(set(ids.values()))==4 and set(ids.values())=={p['id'] for p in a['parents'] if A[p['id']]['kind']!='code'},'calibration has missing/foreign selected role')
    for k,i in ids.items():need(A[i]['kind']==types[k] and not A[i]['draft'] and d['inputs'][k]==pin(m,i),'stale/foreign calibration '+k)
    need(all(DA.approved_live(m,ids[k],gate) for k,gate in [('pack','pack'),('pack','visual-art'),('link','approved-multiview-link'),('multiview','multiview-component-data'),('component','component-materialized')]),'current independently approved C2/C3 component proof missing')
    signed(m,A[ids['multiview']],'multiview-component-owner','owner-multiview-component-1','owner')
    docs={k:W.exact_json(SM.read(m.file(i),A[i]['sha256']),'calibration '+k) for k,i in ids.items() if k!='component'}
    pack,link,multi=(docs[k] for k in ('pack','link','multiview'))
    from finish import production_cels as PC
    need(link['asset_pack']==PC.pin(A[ids['pack']]) and link['multiview']==PC.pin(A[ids['multiview']]),'approved directional source link differs')
    hit=[x for x in multi['entries'] if x['role']==d['role']];need(len(hit)==1,'C2/C3 lacks exact independently approved mouth role; acquisition required')
    x=hit[0];i=ids['component'];need(i in m._upstream(ids['multiview']) and x['art']['sha256']==A[i]['sha256'] and (m.root/x['art']['file']).resolve()==m.file(i).resolve(),'component not exact materialized approved directional source')
    # Source view/expression bytes must be registered ancestry, not only hash
    # strings in a request. The pack gate independently checks actual images.
    for k in ('source_view','source_expression'):
        need(sum(A[j]['sha256']==d[k]['sha256'] for j in m._upstream(ids['pack']))==1,'exact source view/expression bytes not uniquely registered')
    import cv2
    raw=SM.read(m.file(i),A[i]['sha256']);rgba=cv2.imdecode(np.frombuffer(raw,dtype=np.uint8),cv2.IMREAD_UNCHANGED)
    need(rgba is not None,'component decode failed');validate_metadata(d,pack,link,multi,x,rgba)
    if review:
        need(DA.approved_live(m,id,'mouth-calibration'),'independent current calibration machine witness missing');signed(m,a,REVIEW,REVIEW_RULE,'reviewer')
    need(Manifest(m.path,project=m.project,trust=m.trust).d==m.d,'calibration changed during replay')
    return d


def gate(c):
    from world import state_gate as WG
    from finish import performance_record as PR
    def row(v,msg):
        r=PR.row(c,'MOUTH-CAL-01',v,msg);r['evidence'].update(checker='finish/mouth_calibration.py',checker_version=RULES);return r
    try:
        m,S=WG.snapshot(c);registered(m,c.id,review=False);need(WG.snapshot(c)[1]==S,'mouth calibration lineage changed')
        return [row('PASS','exact existing component bytes, source references and measured landmark geometry; independent mouth review separate')]
    except (Exception,SystemExit) as e:return [row('FAIL',str(e))]
REGISTRY=[dict(id='MOUTH-CAL-01',family='mouth-calibration',purpose='exact character/source view, expression, viseme, existing component bytes and head-local landmark geometry',applies_to=['studio'],inputs=['asset-pack','approved-multiview-asset-pack','component-materialized',KIND],unit='item',tolerance='exact role/source/bytes/landmark scope; separate independent reviewer',tolerance_source='current independently approved C2/C3 source and component observation',department='assets',severity='blocking',checker='finish/mouth_calibration.py:gate',controls=['mouth_calibration:test_numeric_contract'],faults=['mouth_calibration:test_wrong_role_geometry_source','mouth_calibration:test_actual_missing_artwork_gate'])]
