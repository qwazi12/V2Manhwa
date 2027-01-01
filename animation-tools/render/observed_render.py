"""Assemble exact independently observed native parts-2 frames.
No observer is manufactured by assembly, and no renderer labels are accepted.
Actual acquisition remains separately held until an independent enrolled observer
and independently registered mask/plate sources exist.
"""
from studio import role_output as RO
from pathlib import Path
from fractions import Fraction
from finish import production_cels as PC,production_cel_worker as CW
from film import mux_coordinator as MC
from render import native_layer_provenance as NL,native_render_assets as NA,proof_on_record as RPO
from studio import media_authority as MA,semantic_witness as SW
import rendered as RD
MODE='observed-render';KIND='native-render-frame-observation';RULES='observed-render-5'
def need(ok,msg):
    if not ok:raise ValueError(msg)
def declaration(o):
    need(isinstance(o,dict) and PC.AD.ident(o.get('id')) and RO.matches(o,dict(id=o['id'],kind='rendered',path='observed-render.json')),'exact observed-render output');return o
def group(rec,ids):
    D={}
    for i in ids:D.setdefault(rec[i][1]['kind'],[]).append(i)
    required={'bloodshot-render-candidate','motion','camera','picture-plan','bloodshotlayers','video',KIND}
    need(required<=set(D)<=required|set(NA.KINDS),'exact observed render selected scope')
    need(all(len(D[k])==1 for k in required-{'video',KIND}),'duplicate selected role')
    return D
def assemble(candidate,plan,motion,camera,frames,videos,candidate_folder,native=None):
    P=RD.Plan(plan,motion,camera);rate_keys={str(RD.rate_of(r)) for r in plan['fps']}
    need(set(candidate['rates'])==rate_keys==set(videos),'incomplete/foreign visual clips')
    out={r:dict(frames=[],video=videos[r]) for r in rate_keys}
    fs={}
    for f in frames:
        rate=str(RD.rate_of(f['fps']));n=f['frame'];need(type(n) is int and (rate,n) not in fs,'duplicate or invalid observation frame');fs[rate,n]=f
    for r in sorted(rate_keys):
        step=P.hz/Fraction(r);need(step.denominator==1,'off native grid')
        N=int(Fraction(P.last)/step)
        need(len(candidate['rates'][r])==N,'candidate frame roster mismatch')
        for n,z in enumerate(candidate['rates'][r]):
            f=fs.pop((r,n),None);i=n*int(step);shot=P.shot(i)['id'];need(f is not None and f['format']=='parts-2' and f['i']==i and f['shot']==shot and z['n']==n and z['i']==i and z['shot']==shot,'missing/foreign native observed frame')
            image=dict(path=(candidate_folder/r/f'f{n}.png').as_posix(),sha256=z['image_sha256'],width=z['width'],height=z['height'])
            need(f['image']==image and f['observed'].get('source')=='observer','observation is not independently bound to actual candidate frame')
            owed=[u for u in P.parts if P.actor[u]=='set' or not P.absent(P.actor[u],i)]
            if native is not None:
                scope=native[(r,n)];need(not scope.get('nonactor_holds'),'source nonactor coverage remains unresolved')
                owed=list(dict.fromkeys([*owed,*scope.get('nonactors',{})]))
            elif f.get('nonactor_scope_sha256') is not None:raise PC.Hold('independent native nonactor roster not supplied')
            bound=f['bound_to'];clock=dict(shot=shot,frame=n,i=i,fps=[int(r),1])
            ok,why=SW.current_trust(f['observed'],dict(picture_sha256=image['sha256'],pixels_sha256=z['decoded_bgr_sha256']),clock,bound,owed)
            if not ok:raise PC.Hold('actual independent native observation missing: '+why)
            out[r]['frames'].append(f)
    need(not fs,'foreign observation frames')
    return dict(format='rendered-2',path_scope=NA.SCOPE,rates=out)
def mouth_guard(m,rec,ci,guards):
    # This actual native source lineage—not arbitrary other project stages—
    # determines whether the independent mouth coverage guard is mandatory.
    # Supplied legacy character path is not reclassified as native generated.
    from finish import mouth_coverage as MCV
    A=m.d['artifacts'];anc=m._upstream(ci)
    native=any(A[i]['kind'] in ('c2-unsigned-package','native-character-reuse-proof') for i in anc)
    spoken=any(A[i]['kind']=='narration' for i in anc)
    ids=[i for i in guards if rec[i][1]['kind']==MCV.KIND]
    need(len(ids)<=1,'duplicate actual mouth coverage guard')
    if native and spoken:PC.wait(len(ids)==1,'current native spoken production requires complete separate mouth coverage guard')
    return ids

def face_hand_guard(m,rec,ci,guards):
    from finish import face_hand_coverage as FC
    A=m.d['artifacts'];native=any(A[i]['kind'] in ('c2-unsigned-package','native-character-reuse-proof') for i in m._upstream(ci))
    ids=[i for i in guards if rec[i][1]['kind']==FC.KIND]
    need(len(ids)<=1,'duplicate actual face-hand coverage guard')
    if native:PC.wait(len(ids)==1,'current native production requires exact complete separate face-hand coverage guard')
    return ids

def clip_declarations(c,m,rec,ids,ci):
    from film import visual_video as VV
    videos={}
    for i in ids:
        a=rec[i][1];d=VV.declaration(RO.declared_output(c.project,i,'video'));r=str(d['fps']);need(a['kind']=='video' and r not in videos and ci in PC.selected(a),'foreign/duplicate visual clip')
        videos[r]=dict(path=rec[i][0].relative_to(m.root).as_posix(),sha256=a['sha256'])
    return videos

def exact_frame_asset_roster(root,rec,frame_rows,aggregate_ids):
    """Every observed frame already has its own independent gate. Aggregate
    must directly select the SAME exact current mask/plate artifacts, not
    rely on an ancestor or guard-only mask and not carry unused extras.
    Metadata only; actual bytes/witness validation is separate and mandatory.
    """
    selected={i for i in aggregate_ids if rec[i][1]['kind'] in NA.KINDS};used=set()
    for fid,f in frame_rows:
        a=rec[fid][1];need(a['kind']==KIND and not a.get('draft'),'foreign/draft observed frame')
        parent_masks={i for i in PC.selected(a) if rec[i][1]['kind'] in NA.KINDS};refs=[]
        for p in f['observed']['parts']:
            for field,kind in (('visible',NA.VISIBLE),('amodal',NA.AMODAL)):
                if p.get(field) is not None:refs.append((kind,p[field]))
        z=f.get('plate');need(isinstance(z,dict) and 'path' in z and 'sha256' in z,'independent empty plate owed on every observed frame')
        refs.append((NA.PLATE,dict(path=z['path'],sha256=z['sha256'])))
        found=set()
        for kind,v in refs:
            need(isinstance(v,dict) and set(v)=={'path','sha256'},'wrong exact independently observed asset reference')
            hit=[i for i in parent_masks if rec[i][1]['kind']==kind and not rec[i][1].get('draft') and rec[i][1]['sha256']==v['sha256'] and rec[i][0].relative_to(root).as_posix()==v['path']]
            need(len(hit)==1 and hit[0] not in found and hit[0] not in used,'missing, foreign or aliased native mask/plate frame parent')
            found.add(hit[0])
        need(found==parent_masks and found<=selected,'frame evidence missing/extra or absent from direct observed-render selection');used|=found
    need(used==selected,'unused native mask/plate aggregate input')
    return used
def derive(c,m,rec,ids,guards):
    g=group(rec,ids);ci=g['bloodshot-render-candidate'][0];mouth=mouth_guard(m,rec,ci,guards);facehand=face_hand_guard(m,rec,ci,guards)
    PC.approved(c,m,[*ids,*guards]);read=lambda i:RPO.json_bytes(rec[i][0].read_bytes());C=read(ci)
    if mouth:
        from finish import mouth_coverage as MCV
        from narration import source_review as SR
        d=read(mouth[0]);need(d['format']==MCV.RULES and d['inputs']['candidate']==SR.pin(m,ci) and d['rates']==sorted(int(k) for k in C['rates']) and d['production_release'] is False,'foreign actual mouth coverage candidate/rates')
    if facehand:
        from finish import face_hand_coverage as FC
        from narration import source_review as SR
        d=read(facehand[0]);need(d['format']==FC.RULES and d['candidate']==SR.pin(m,ci) and d['coverage']['rates']==sorted(int(k) for k in C['rates']) and d['production_release'] is False,'foreign actual face-hand candidate/rate coverage')
    videos=clip_declarations(c,m,rec,g['video'],ci)
    pi,mi,ca,li=[g[k][0] for k in ('picture-plan','motion','camera','bloodshotlayers')]
    native=NL.live_scope(c,m,rec,[ci,mi,ca,pi,li],rec[pi][0],rec[mi][0],rec[ca][0])
    frame_rows=[(i,read(i)) for i in g[KIND]]
    exact_frame_asset_roster(m.root,rec,frame_rows,ids)
    return assemble(C,read(pi),read(mi),read(ca),[f for i,f in frame_rows],videos,rec[ci][0].parent.relative_to(m.root),native)
def stage(m,root,project,selected,guards,output,declared,*,approved_media=False):
    MA.active(MODE);need(approved_media is True,'code-only hold')
    d=declaration(declared);p=CW.attempt_folder(m,output);live,c,rec=CW.selected_tree(m,root,project,selected,guards)
    result=derive(c,live,rec,selected,guards)
    CW.snapshot_same(live,c,rec,selected,guards);MA.active(MODE)
    out=MC.target(p,d);MC.create_parent(p,out);raw=RPO.canonical(result)
    with out.open('xb') as f:f.write(raw)
    MC.assert_only(p,out)
    return dict(format=RULES,mode=MODE,release=False,provider_authorized=False,selected=MC.selected_pins(rec,selected),guards=MC.selected_pins(rec,guards),output=dict(declared,sha256=RPO.sha(raw),bytes=len(raw)))
def gate(c):
    a=c.m.d['artifacts'][c.id];art=(c.id,a['sha256'],a['version'],a['fp'])
    def row(v,msg,kind='measured'):
        return RD.finding('OR-01',v,msg,'exact complete native independent observation and clip roster',entity=c.id,artifact=art,units=[c.id] if v=='PASS' else [],required=[c.id],unit='record',checker=('render/observed_render.py',RULES),kind=kind)
    try:
        MA.active(MODE)
        from gateset import Ctx
        rec=PC.exact(c.m,c,c.id);ids=[i for i in PC.selected(a) if rec[i][1]['kind']!='code'];gs=PC.guarded(a)
        want=derive(c,c.m,rec,ids,gs);need(RPO.exact(want,RPO.json_bytes(c.file.read_bytes())),'observed render aggregate changed')
        # final independent RND/BND gates separately check full native raster and mask scope.
        return [row('PASS','complete current independently witnessed native observations and visual-only videos')]
    except Exception as e:return [row('NEEDS REVIEW' if isinstance(e,PC.Hold) or 'authorized' in str(e) else 'FAIL',str(e),'declared' if isinstance(e,PC.Hold) or 'authorized' in str(e) else 'measured')]
if __name__=='__main__':raise SystemExit('trusted signed ordinary runner only')

def check_native(c):
    # Legacy rendered-2 stays on its own compatibility route; exact native
    # lineage cannot opt out of the registered successor.
    import bodies
    A=c.m.d['artifacts'];a=A[c.id]
    native=any(A[i]['kind']=='bloodshot-render-candidate' for i in PC.selected(a) if i in A)
    if not native:return bodies.pictures(c)
    F=gate(c)
    return F+bodies.pictures(c) if all(r['verdict']=='PASS' for r in F) else F
REGISTRY=[dict(id='OR-01',family='observed-render',purpose='exact complete independently observed native frame roster',applies_to=['studio'],inputs=['rendered-2','native-render-frame-observation','video'],unit='record',tolerance='exact source and same process witness',tolerance_source='actual registered candidate and independent observation',department='visual-qc',severity='blocking',checker='render/observed_render.py:gate',controls=[],no_control_reason='production independent observer and masks not yet enrolled or authorized',faults=['visual_video:test_no_authority','visual_video:test_forged_observation'])]

REGISTRY[0]['faults'].append('native_mask_applicability:test_aggregate_requires_exact_direct_frame_masks_and_plate')
