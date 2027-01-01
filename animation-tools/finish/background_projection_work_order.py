"""Legacy supplied-art background projection work order, metadata only.

Distinct from the draft numerical preflight. It does not run the rasterizer,
open plate/image files or accept a source/observer/owner signature. Every
required output remains owed until a separately registered actual proof.
"""
import argparse,hashlib,json,math,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT),str(ROOT/'studio')]
from manifest import Manifest,record_fingerprint,dependency_refs
from studio import manager as MG
from render import request as RQ
from world import background_plan as B,background_gate as BG
from grey3d.motion3_clock import MotionClock,export_rate

KIND='legacy-background-projection-work-order'
RULES=KIND+'-1';WORKER='finish/background_projection_work_order.py'
MAX_BYTES=32*1024*1024;MAX_FRAMES=150000
TYPES={'request':'renderrequest','layout':'background-layout','catalog':'background-plate-catalog'}
COMMON={'motion':('movement','motion'),'camera':('camera','camera'),'plan':('layerplan','picture-plan')}
REQUIRED=('current source permission and registered exact owner/reviewer source art',
          'actual source plate decoded opaque RGB/alpha, independently measured source surface ownership and material/light',
          'actual target background raster and exact projected source texel/opacity mapping, full target canvas',
          'independent finite receiver depth/occlusion and unknown/disocclusion masks, no invented hidden paint',
          'separate actor/prop foreground and incident-light review, actual renderer-consumed layer scope')
def need(ok,m):
    if not ok:raise ValueError(m)
def pin(a):
    return {k:a[k] for k in ('id','kind','version','fp','sha256')}
def requestpin(a):
    p=pin(a);p['fingerprint']=p.pop('fp');return p
def snapshot(m,ids):
    """Only manifest record identity and parent refs: never open parent media."""
    A=m.d['artifacts'];out={};visiting=set()
    def visit(i):
        need(i not in visiting,'manifest dependency cycle')
        if i in out:return
        a=A.get(i);need(a and a['id']==i and a['fp']==record_fingerprint(a),'missing/changed registered metadata '+i)
        visiting.add(i)
        for p in dependency_refs(a):
            visit(p['id']);r=A[p['id']]
            need(all(p[k]==r[k] for k in ('id','version','fp','sha256')),'stale registered dependency '+p['id'])
        visiting.remove(i);out[i]=pin(a)
    for i in ids:visit(i)
    return out
def body(m,i):
    p=m.file(i);need(p.suffix.lower()=='.json' and p.stat().st_size<=MAX_BYTES,'exact bounded JSON metadata required')
    ref=MG.fresh_ref(m,i);raw=p.read_bytes();need(hashlib.sha256(raw).hexdigest()==ref.sha256,'metadata changed during read')
    return MG.strict(raw)
def selected(a,A):
    return {p['id'] for p in a['parents'] if A[p['id']]['kind']!='code'}
def require_inputs(m,ids):
    A=m.d['artifacts'];need(set(ids)==set(TYPES),'exact request/layout/catalog selected roles required')
    need(len(set(ids.values()))==3 and all(A.get(i,{}).get('kind')==TYPES[k] for k,i in ids.items()),'wrong or duplicate registered role')
    return A
def derive(m,ids,profile):
    need(profile in ('bloodshot','optical'),'explicit supported supplied legacy render profile')
    A=require_inputs(m,ids);before=snapshot(m,ids.values());qa,la,ca=(A[ids[k]] for k in TYPES)
    need(not qa.get('draft') and not la.get('draft') and not ca.get('draft'),'draft source metadata cannot establish current production work scope')
    q,l,cat=(body(m,ids[k]) for k in TYPES)
    need(q.get('format')==RQ.FORMAT and q.get('version')==RQ.VERSION and q.get('project')==m.project and q.get('id')==RQ.digest({k:v for k,v in q.items() if k not in ('manifest_rev','id')})[:24],'foreign or edited render request metadata')
    inp=q.get('inputs',{});need(set(inp)==set(RQ.ROLES)|{'designs'} and isinstance(inp['designs'],list),'render request input roster differs')
    rr=[inp[k] for k in RQ.ROLES]+inp['designs'];need(len(rr)==len({v['id'] for v in rr}) and all(v==requestpin(A[v['id']]) for v in rr),'stale/foreign request input identity')
    need({v['id'] for v in rr}<=selected(qa,A),'request lacks exact selected input refs')
    common={}
    for k,(r,kind) in COMMON.items():
        z=inp[r]['id'];need(A[z]['kind']==kind,'wrong common native role '+k);common[k]=z
    parents={k:BG.pin(A[i]) for k,i in common.items()}
    need(l.get('format')==B.LAYOUT and l.get('parents')==parents and set(common.values())<=selected(la,A),'layout from foreign native request')
    need(set(common.values())|{la['id']}<=selected(ca,A),'catalog lacks exact selected current layout/native roles')
    need(isinstance(cat,dict) and set(cat)=={'format','plates'} and cat['format']==B.PLATES and isinstance(cat['plates'],list),'invalid exact plate catalog')
    pic=body(m,common['plan']);cam=body(m,common['camera']);clock=MotionClock.from_motion(body(m,common['motion']));xsheet=body(m,inp['xsheet']['id'])
    need(pic.get('format')==RQ.ROLES['layerplan'] and cam.get('format')==RQ.ROLES['camera'] and xsheet.get('format')==RQ.ROLES['xsheet'] and q.get('may')==RQ.MAY and q.get('may_not')==RQ.MAY_NOT,'wrong native metadata format or request authority')
    need(q.get('size')==pic.get('size') and q.get('layers')==[v['id'] for v in pic['layers']] and isinstance(q['size'],list) and len(q['size'])==2 and all(type(v) is int and v>0 for v in q['size']),'foreign canvas or layer roster')
    cameras={(s,v['i']):v['matrix'] for s,rows in cam['samples'].items() for v in rows}
    need(len(cameras)==sum(len(v) for v in cam['samples'].values()),'duplicate camera tick')
    need(all(isinstance(mat,list) and len(mat)==3 and all(isinstance(r,list) and len(r)==4 and all(type(x) in (int,float) and math.isfinite(x) for x in r) for r in mat) for mat in cameras.values()),'malformed camera matrix metadata')
    # Plate catalog entries are candidate metadata, not proof of available
    # pixels, source art, signature or visibility. Do not open plate paths.
    plates={};roster={i for i in selected(ca,A) if A[i]['kind']=='plate'}
    for p in cat['plates']:
        i=p.get('id');need(i in roster and i not in plates and p['asset']==BG.pin(A[i]) and p['version']==A[i]['version'],'foreign/stale/duplicate plate metadata')
        need(p['parents']==dict(parents,layout=BG.pin(la)) and set(common.values())|{la['id']}<=selected(A[i],A),'stale/foreign plate geometry')
        need(p['size']==q['size'] and p['role']=='background-only' and p['actor_placeholders'] is False and (p['guide_shot'],p['guide_i']) in cameras,'plate not exact declared actor-free guide view')
        plates[i]=dict(artifact=pin(A[i]),guide_shot=p['guide_shot'],guide_i=p['guide_i'],declared_state=p['state'],declared_location=p['location'],draft=bool(A[i].get('draft')),actual_source_verified=False)
    need(set(plates)==roster,'omitted catalog plate metadata')
    rates=q.get('rates');picture_rates=[str(export_rate(v)) for v in pic.get('fps',[])]
    need(isinstance(rates,dict) and rates and set(rates)==set(pic.get('expected',{}))==set(xsheet.get('rates',{}))==set(picture_rates) and len(picture_rates)==len(rates),'exact requested rate roster differs')
    frames=[];total=sum(len(r['frames']) for r in rates.values());need(0<total<=MAX_FRAMES,'bounded complete projection work roster required')
    for rate,R in sorted(rates.items(),key=lambda x:int(x[0])):
        fps=int(rate);X=xsheet['rates'][rate];ticks=clock.full_export(R['fps'])
        need(fps in (24,48,60) and rate==str(fps) and R['fps']==[fps,1]==X['fps'] and R['frames_n']==X['frames_n']==len(R['frames'])==len(pic['expected'][rate])==len(X['frames'])==len(ticks),'exact export frame clock required')
        for n,(f,p,x,i) in enumerate(zip(R['frames'],pic['expected'][rate],X['frames'],ticks)):
            need(f=={k:p[k] for k in ('n','i','shot')}=={k:x[k] for k in ('n','i','shot')} and type(f['n']) is int and type(f['i']) is int and f['n']==n and f['i']==i and (f['shot'],f['i']) in cameras,'foreign/missing native frame or wrong clock')
            same=[i for i,v in plates.items() if (v['guide_shot'],v['guide_i'])==(f['shot'],f['i']) and not v['draft']]
            other=[i for i,v in plates.items() if i not in same and not v['draft']]
            scope=dict(rate=rate,frame=n,native_i=f['i'],shot=f['shot'],size=q['size'],camera_sha256=MG.digest(cameras[f['shot'],f['i']]))
            # Cross-view candidates cannot be selected by metadata alone:
            # actual projected ownership/depth/light and disocclusion matter.
            frames.append(dict(id='projection-'+MG.digest(dict(scope=scope,inputs={k:before[v] for k,v in ids.items()})),scope=scope,
              same_view_candidates=sorted(same),other_view_candidates=sorted(other),disposition='SAME_VIEW_SOURCE_BYTES_AND_OBSERVER_REQUIRED' if same else 'ACTUAL_REPROJECTION_OR_NEW_APPROVED_SOURCE_ART_REQUIRED' if other else 'NO_REGISTERED_NON_DRAFT_PLATE_CANDIDATE',
              required_evidence=list(REQUIRED),independent_layer_observation_kind='environment-layer-observation',independent_occlusion_kind='native-occlusion-observation',actual_raster_proof=False))
    again=Manifest(m.path,project=m.project,trust=m.trust);need(snapshot(again,ids.values())==before and again.d==m.d,'registered metadata changed while compiling work order')
    return dict(format=RULES,project=m.project,scope_id=m.d.get('scope_id'),profile=profile,inputs={k:before[i] for k,i in ids.items()},registered_dependency_metadata_sha256=MG.digest(before),plate_candidates=plates,frames=frames,
      required_successor={'selected_source_roles':['renderrequest','background-layout','background-plate-catalog'],'actual_layers':['environment-layer-rgba','environment-layer-measurement','environment-layer-observation','native-occlusion-observation'],'ordinary_bloodshot_consumer':'INDEPENDENT_REPROJECTED_LAYER_CONSUMER_REQUIRED_NOT_SAME_VIEW_COPY' if profile=='bloodshot' else 'CURRENT_OPTICAL_ACTUAL_SOURCE_AND_OBSERVER_ROUTE_REQUIRED'},
      status='NEEDS REVIEW',authority='EXACT_METADATA_WORK_ORDER_ONLY',source_permission_verified=False,source_media_verified=False,observer_verified=False,production_eligible=False)
def gate(c):
    """Standalone exact work-order replay, never a production gate successor."""
    def finding(rule,verdict,message):
        return dict(rule=rule,verdict=verdict,observed=message,expected='exact current metadata request/layout/catalog scope and all actual raster/observer evidence kept owed',entity=c.id,unit='studio',units=[c.id] if verdict=='PASS' else [],evidence=dict(kind='measured' if verdict!='NEEDS REVIEW' else 'declared',checker=WORKER,checker_version=RULES))
    try:
        m=Manifest(c.m.path,project=c.m.project,trust=c.m.trust);a=m.d['artifacts'][c.id];A=m.d['artifacts']
        need(a['kind']==KIND and a.get('draft') is True and m.file(c.id).resolve()==Path(c.file).resolve(),'exact registered diagnostic work-order artifact required')
        need(all(A[p['id']]['kind']=='code' for p in a.get('guard_parents',[])),'unexpected noncode guard')
        z=selected(a,A);ids={k:[i for i in z if A[i]['kind']==kind] for k,kind in TYPES.items()}
        need(len(z)==3 and all(len(v)==1 for v in ids.values()),'missing/extra selected source role')
        ids={k:v[0] for k,v in ids.items()};doc=body(m,c.id)
        need(doc==derive(m,ids,doc.get('profile')),'registered work order differs from exact current derived metadata')
        return [finding('LBPW-01','PASS','exact work order covers every current requested native export frame; metadata only'),finding('LBPW-02','NEEDS REVIEW','actual source, owner/reviewer, projection/occlusion pixels and renderer-consumed evidence still owed')]
    except (ValueError,TypeError,KeyError,OSError,AttributeError) as e:return [finding('LBPW-01','FAIL',str(e)[:240])]

def main(argv=None):
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('manifest',type=Path);p.add_argument('--project',required=True);p.add_argument('--request',required=True);p.add_argument('--layout',required=True);p.add_argument('--catalog',required=True);p.add_argument('--profile',choices=('bloodshot','optical'),required=True);a=p.parse_args(argv)
    try:print(json.dumps(derive(Manifest(a.manifest,project=a.project),dict(request=a.request,layout=a.layout,catalog=a.catalog),a.profile),indent=2));return 0
    except (ValueError,TypeError,KeyError,OSError) as e:print(json.dumps(dict(format=RULES,status='HOLD',reason=str(e),production_eligible=False)));return 1
if __name__=='__main__':sys.exit(main())
