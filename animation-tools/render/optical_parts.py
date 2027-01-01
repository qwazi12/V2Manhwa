"""Distinct optical part-observation, exact native source and RND reuse.

No optical admission is a rendered-2 artifact. This record contains actual
independent mask/landmark evidence and the independently derived expected
native actor/part roster. RND's original numerical tolerances/rules run
against the actual optical output. Missing foreground geometry, plate, video
or independent observer remains unwaivable, never a waiver or a fake label.
"""
import sys,tempfile,base64
from pathlib import Path
from types import MappingProxyType
from finish import production_cels as PC,production_cel_worker as CW,cel_visual_review as CVR,cel_on_record as CEL
from render import optical_qualification as Q,optical_production as OP,optical_review as OR,native_layer_provenance as NL,raster_provenance as RPV,proof_on_record as P,worker as RW
from studio import media_authority as MA,observer as OB,signer as SG
from world import background_plan as B
ROOT=Path(__file__).resolve().parents[1]
if str(ROOT/'gates') not in sys.path:sys.path.insert(0,str(ROOT/'gates'))
import rendered as RD
RULES='production-optical-parts-2'
KIND='production-optical-part-observation'
INTENT='production-optical-part-intent'
MASK='production-optical-observed-mask'
DELIVERY='production-optical-mask-delivery'
PLATE='production-optical-empty-plate'
VIDEO='production-optical-visual-video'
PATH='production-optical-part-observation.json'
FRAME_FORMAT='optical-parts-1'
CAPABILITIES=MappingProxyType({})
need=PC.need
BASE_ROLES=['renderrequest','bloodshotlayers',Q.SOURCE,Q.EXECUTION,Q.REVIEW,INTENT]

def declaration(o):
    need(isinstance(o,dict) and set(o)=={'id','kind','path'} and o['kind']==KIND and isinstance(o['id'],str) and o['id'] and o['path']==PATH,'exact optical part observation declaration')
def auth(m,project,o):
    MA.active(KIND);MA.require(m,project,KIND,o);declaration(o)

def expected_scope(plan,motion,camera,rate,n,i,shot,frame):
    """Exact independent LP expected parts and original RD plan scope. No
    geometry inferred for actual optical effects or set masks."""
    P0=RD.Plan(plan,motion,camera);q=P0.shot(i);need(q['id']==shot and (frame['n'],frame['i'],frame['shot'])==(n,i,shot),'foreign expected optical native scope')
    owed=[p for p in P0.parts if P0.actor[p]=='set' or not P0.absent(P0.actor[p],i)]
    actors=[p for p in owed if P0.actor[p]!='set'];by={r['id']:r for r in frame['parts']}
    need(len(by)==len(frame['parts']) and set(by)==set(actors),'independent LP actor part roster incomplete')
    out=[]
    for part in actors:
        r=by[part];p=P0.parts[part];need((r['actor'],r['name'],r['side'],r['layer'])==(P0.actor[part],p['name'],p['side'],p['layer']) and r['state'] in ('visible','partial','occluded','out'),'foreign part/actor/side or visibility')
        occ=[x['id'] for x in r['occluded_by']];need(len(occ)==len(set(occ)) and set(occ)<=set(owed)-{part},'foreign occluder or missing foreground geometry')
        out.append(dict(id=part,actor=r['actor'],name=r['name'],side=r['side'],state=r['state'],occluded_by=occ))
    # LP expected lists only actor parts. Reuse RND's existing projected
    # finite set geometry and conservative depth intervals for set pieces;
    # never guess near-plane or ambiguous overlap from a flattened picture.
    missing=[];sets=[p for p in owed if P0.actor[p]=='set']
    if sets:
        import numpy as np
        M=P0.camera(q,i);geometry={};support={}
        for part in owed:
            actor=P0.actor[part];J=None if actor=='set' else (motion['samples'][by[part]['drawn_i']]['actors'].get(actor) or {}).get('joints')
            g=P0.geometry(part,M,J);geometry[part]=g
            if not g.get('unknown') and not g.get('out'):support[part]=RD.stamp((P0.h,P0.w),g)
        for part in sets:
            g=geometry[part];p=P0.parts[part];state=None;occ=[]
            if g.get('out'):state='out'
            elif g.get('unknown') or any(h.get('unknown') for h in geometry.values()):missing.append(part)
            else:
                F=support[part];full=RD.full_area(g);inside=int(F.sum());cover=np.zeros_like(F);uncertain=False
                if full<=0:missing.append(part);continue
                if inside<=RD.TOL['out']*full:state='out'
                else:
                    for other,H in support.items():
                        if other==part:continue
                        overlap=F&H
                        if not overlap.any():continue
                        order=RD.nearer(geometry[other],g,overlap)
                        if order==0:uncertain=True;break
                        if order==1:cover|=overlap;occ.append(other)
                    if uncertain:missing.append(part);continue
                    cov=float(cover.sum())/inside
                    state='occluded' if cov>=RD.TOL['hidden_claim'] else 'partial' if max(cov,1-inside/full)>RD.TOL['visible_claim'] else 'visible'
            if state is not None:out.append(dict(id=part,actor='set',name=p.get('name',part),side=p.get('side','C'),state=state,occluded_by=sorted(occ)))
    effects=sorted(k for k,v in P0.effects.items() if RD.inside(v,i))
    return dict(clock=dict(rate=rate,n=n,i=i,shot=shot),parts=out,foreground=effects,missing_set_geometry=missing,owed=sorted(owed+effects),projection=P0.camera(q,i).tolist())

def frame_shape(d,scope,image,bound):
    PC.keys(d,'format rate frame i shot fps image bound_to expected projection observed plate capability','optical part frame')
    c=scope['clock'];need(d['format']==FRAME_FORMAT and (d['rate'],d['frame'],d['i'],d['shot'],d['fps'])==(c['rate'],c['n'],c['i'],c['shot'],[int(c['rate']),1]) and d['image']==image and d['bound_to']==bound,'foreign exact optical frame/camera/source')
    PC.wait(not scope['missing_set_geometry'],'unresolved set/foreground native geometry; no expected state invented')
    need(d['expected']==dict(source='plan+projection',parts=scope['parts']) and d['projection']==dict(matrix=scope['projection']),'renderer-inferred expected/foreign projection')
    ob=d['observed'];need(isinstance(ob,dict) and ob.get('source')=='observer' and isinstance(ob.get('parts'),list) and [p.get('id') for p in ob['parts']]==scope['owed'],'missing/duplicate/foreign independent observed part/foreground')
    for p in ob['parts']:
        PC.keys(p,'id visible amodal landmarks','actual optical part observation')
        need(isinstance(p['landmarks'],dict),'invalid raw independent landmarks')
        for x in ('visible','amodal'):
            if p[x] is not None:
                PC.keys(p[x],'path sha256','observed mask');need(isinstance(p[x]['path'],str) and PC.hx(p[x]['sha256']),'invalid actual observed mask pin')
    need(isinstance(d['capability'],str) and d['capability'],'missing independent part observation capability')
    return scope['owed']

def mask_scope(a,scope,logical,role,execution):
    c=scope['clock'];need(a['kind']==MASK and a.get('draft') is False and a.get('shot')==c['shot'] and a.get('frames')==[c['i'],c['i']],'foreign observed native mask')
    item=B.digest(dict(format=RULES,execution=execution,clock=c,part=logical,role=role))
    part=next((p for p in scope['parts'] if p['id']==logical),None)
    expected=dict(actor=part['actor'] if part else 'set',side=part['side'] if part else 'C',part=part['name'] if part else logical,item=item)
    need(a.get('draws')==expected,'observed mask from another part/side/rate/frame/role')

def facts(m,d,role):
    a=d['execution'];units=[f"{f['rate']}:{f['frame']}" for rate in sorted(d['rates'],key=int) for f in d['rates'][rate]['frames']]
    return SG.facts(action='production-optical-part-observation',project=m.project,artifact=a['id'],version=a['version'],fingerprint=a['fp'],sha256=a['sha256'],gate='optical-parts-'+role,rule='OPART-01',rule_version=RULES,entity=a['id'],unit='optical-part-frame',units=units,decision='PASS',evidence=B.digest({k:v for k,v in d.items() if k not in ('owner','reviewer')}))

def witnessed_frame(m,d,scope,path,paths):
    MA.active(KIND);name=CAPABILITIES.get(d['capability'])
    PC.wait(name is not None and OB.enrollment(name)['origin']=='real','actual independent optical part observer not enrolled')
    r=d['observed'];c=scope['clock'];clock=dict(shot=c['shot'],frame=c['n'],i=c['i'],fps=int(c['rate']))
    need(r.get('receipt',{}).get('observer')==name,'foreign independent optical observer name')
    units=scope['owed'];ok,why=OB.trusted(r,d['image']['sha256'],clock,d['bound_to'],units)
    if not ok:
        # Actual future blinded observer rerun. Independent raw output mask
        # bytes must exactly match selected immutable registered masks;
        # independently bound scope is never passed to the observer.
        job=OB.begin(name);b,im=RW.read_png(path,d['image']['width'],d['image']['height'])
        need(P.sha(b)==d['image']['sha256'],'actual optical picture changed')
        import cv2
        with tempfile.TemporaryDirectory(prefix='optical-part-observer-') as tmp:
            folder=Path(tmp);need(cv2.imwrite(str(folder/'picture.png'),im),'neutral observer image failed')
            answer,pid=OR.observer_process([sys.executable,'-I',job['script'],*job['command'],'picture.png','observed.json'],folder,mode=KIND)
        PC.keys(answer,'parts','actual optical observer output');raw=answer['parts']
        need([x['id'] for x in raw]==units,'actual observer omitted/added part')
        observed=[]
        for x,p in zip(raw,r['parts']):
            PC.keys(x,'id visible_png amodal_png landmarks','actual independent part output');v=dict(id=x['id'],visible=None,amodal=None,landmarks=x['landmarks'])
            for k in ('visible','amodal'):
                if x[k+'_png'] is not None:
                    ref=p[k];need(ref is not None,'observer returned new unregistered mask')
                    rb=base64.b64decode(x[k+'_png'],validate=True);need(P.sha(rb)==ref['sha256'] and rb==P.safe_bytes(paths[ref['path'],ref['sha256']],P.MAX_PNG),'actual observer mask differs from exact registered immutable pixels')
                    v[k]=ref
                else:need(p[k] is None,'observer no longer sees recorded mask')
            observed.append(v)
        need(observed==r['parts'],'actual observer output differs from signed record')
        OB.finish(job,b,im.tobytes(),clock,d['bound_to'],units,observed,pid,0)
        ok,why=OB.trusted(r,d['image']['sha256'],clock,d['bound_to'],units)
    PC.wait(ok,'actual independent optical mask outcome unavailable: '+why)

def source_scopes(m,c,rec,qi,li,ei):
    q,F=Q.D.verified_request(m,c,rec,qi);exe=RPV.jd(rec,ei);L=RPV.jd(rec,li);A=m.d['artifacts'];cache={}
    need(exe['request']==PC.pin(A[qi]) and qi in PC.selected(A[li]),'foreign optical source/native baseline request')
    def lookup(cid,ret):
        if ret not in cache:
            jid=RPV.one(A[ret],m,PC.JOB_KIND);cache[ret]=RPV.jd(rec,jid)
            from finish.semantic_raster_binding import Exposure
            Exposure(F['xsheet']).workorder(q,cache[ret])
        return CVR.job_for(A[cid],dict(format=CEL.JOBS,jobs=cache[ret]['jobs']))
    scoped=NL.scopes(q,F['movement'],F['xsheet'],F['layerplan'],L,A,li,qi,lookup)
    from render import actor_material_palette as AMP
    AMP.bind(q,F['movement'],scoped,rec,qi)
    by={(x['clock']['rate'],x['clock']['n']):x for x in exe['frames']};need(len(by)==len(exe['frames']) and set(by)==set(scoped),'incomplete optical execution/native source scope')
    out={}
    for k,z in scoped.items():
        rate,n=k;e=by[k];need((e['clock']['i'],e['clock']['shot'])==(z['i'],z['shot']) and e['path']==f'{rate}/f{n}.png','foreign actual optical image clock')
        path=rec[ei][0].parent/e['path'];need(path.resolve()==path and path.is_relative_to(m.root.resolve()) and path.is_file() and not path.is_symlink(),'optical source image escape')
        image=dict(path=path.relative_to(m.root.resolve()).as_posix(),sha256=e['image_sha256'],width=e['width'],height=e['height'])
        f=F['layerplan']['expected'][rate][n]
        ex=expected_scope(F['layerplan'],F['movement'],F['camera'],rate,n,z['i'],z['shot'],f)
        z.update(candidate_image=image,optical_execution=PC.pin(A[ei]))
        out[k]=(ex,z,image,path)
    return q,F,out

def mask_decl(o):
    need(isinstance(o,dict) and set(o)=={'id','kind','path','shot','frames','fps','draws'} and o['kind']==MASK and isinstance(o['id'],str) and o['id'] and type(o['fps']) is int and o['fps'] in (24,48,60) and isinstance(o['frames'],list) and len(o['frames'])==2 and type(o['frames'][0]) is int and o['frames'][0]>=0 and o['frames'][0]==o['frames'][1] and isinstance(o['shot'],str) and o['shot'] and o['path']==f'optical-observer-masks/{o["id"]}-{o["fps"]}-{o["frames"][0]}.png','exact optical observer mask declaration')
    PC.keys(o['draws'],'actor side part item','optical mask scope')
    need(PC.hx(o['draws']['item']),'wrong optical part role digest')

def prepare_mask(m,root,project,ids,guards,o):
    MA.active(MASK);MA.require(m,project,MASK,o);mask_decl(o)
    stages=[s for s in project['stages'] if s.get('makes')==[o] and s.get('run')==['{py}','render/optical_parts.py',MASK] and not s.get('diagnostic')];need(len(stages)==1 and stages[0]['inputs']==list(ids),'foreign signed optical mask stage selection')
    live,c,rec=CW.selected_tree(m,root,project,ids,guards);Q.no_drafts(rec)
    need([rec[i][1]['kind'] for i in ids]==['renderrequest','bloodshotlayers',Q.EXECUTION,DELIVERY] and all(rec[i][1]['kind']=='code' for i in guards),'exact optical mask delivery/native source roles')
    PC.approved(c,live,[*ids,*guards]);qi,li,ei,di=ids
    q,F,scopes=source_scopes(live,c,rec,qi,li,ei)
    matches=[x for k,x in scopes.items() if k[0]==str(o['fps']) and (x[0]['clock']['shot'],x[0]['clock']['i'])==(o['shot'],o['frames'][0])]
    need(len(matches)==1,'mask belongs to other rate/native frame')
    scope=matches[0][0];a=dict(o,draft=False);valid=[]
    for p in scope['owed']:
        for r in ('visible','amodal'):
            try:mask_scope(a,scope,p,r,PC.pin(rec[ei][1]));valid.append((p,r))
            except PC.Invalid:continue
    need(len(valid)==1,'mask draw identifier does not uniquely bind actual part/role')
    # Exact binary independently supplied mask bytes, not their meaning.
    # Actual blind observer must reproduce bytes in the subsequent part gate.
    import cv2,numpy as np
    b=P.safe_bytes(rec[di][0],P.MAX_PNG);need(P.sha(b)==rec[di][1]['sha256'],'mask delivery bytes changed')
    im=cv2.imdecode(np.frombuffer(b,np.uint8),cv2.IMREAD_UNCHANGED);need(im is not None and im.dtype==np.uint8 and im.shape==(q['size'][1],q['size'][0]) and np.all((im==0)|(im==255)),'mask must be exact native binary grayscale PNG')
    MA.active(MASK);CW.snapshot_same(live,c,rec,ids,guards)
    return live,rec,b,valid[0]

def stage_mask(m,root,project,ids,guards,output,o,*,approved_media=False):
    need(approved_media is True,'no approved optical mask input access')
    live,rec,b,scope=prepare_mask(m,root,project,ids,guards,o)
    from render import native_raster_worker as W
    MA.active(MASK);f=W.atomic_stage(live,output,o['path'],b)
    _,again,data,sc=prepare_mask(live,root,project,ids,guards,o);need(again==rec and b==data and sc==scope and P.sha(f.read_bytes())==P.sha(b),'mask delivery changed')
    return dict(format=RULES,mode=MASK,output=o|{'sha256':P.sha(b)},selected=[PC.pin(rec[i][1]) for i in ids],guards=[PC.pin(rec[i][1]) for i in guards],scope=list(scope),production_eligible=False,authority='EXACT_SUPPLIED_MASK_BYTES_NOT_INDEPENDENT_AUTHORITY')

def part_roles(kinds):
    need(kinds[:len(BASE_ROLES)]==BASE_ROLES and all(x in (MASK,PLATE,VIDEO) for x in kinds[len(BASE_ROLES):]),'wrong optical part/source/evidence role roster')
def prepare(m,root,project,ids,guards,o):
    auth(m,project,o);stages=[s for s in project['stages'] if s.get('makes')==[o] and s.get('run')==['{py}','render/optical_parts.py',KIND] and not s.get('diagnostic')];need(len(stages)==1 and stages[0]['inputs']==list(ids),'foreign signed optical observation stage selection')
    live,c,rec=CW.selected_tree(m,root,project,ids,guards);Q.no_drafts(rec)
    part_roles([rec[i][1]['kind'] for i in ids]);need(all(rec[i][1]['kind']=='code' for i in guards),'wrong optical implementation guard')
    PC.approved(c,live,[*ids,*guards]);qi,li,si,ei,vi,ii=ids[:6];refs=[PC.pin(rec[i][1]) for i in ids[:5]]
    src=RPV.jd(rec,si);exe=RPV.jd(rec,ei);review=RPV.jd(rec,vi);intent=RPV.jd(rec,ii)
    need(exe['source']==refs[2] and review['execution']==refs[3] and src['baseline']==refs[1] and review['source']==refs[2] and src['request']==refs[0],'foreign optical source/execution/review')
    PC.keys(intent,'format request baseline source execution review rates owner reviewer authority','optical independent part intent')
    need(intent['format']==INTENT+'-1' and [intent[k] for k in ('request','baseline','source','execution','review')]==refs and intent['authority']=='INDEPENDENT_ACTUAL_OPTICAL_PART_OBSERVATION_ONLY','foreign optical part intent')
    OP.signatures(live,intent,facts)
    q,F,scopes=source_scopes(live,c,rec,qi,li,ei);raw_rates=intent['rates'];need(set(raw_rates)==set(q['rates']),'missing optical observation rate')
    paths={};visible={};used=set();verified_videos=set();frames={};plates={}
    # Exact current source assets; no registered path outside source ancestry.
    def asset(ref,kind):
        path=live.root/Path(ref['path']);need(path.resolve()==path and path.is_relative_to(live.root.resolve()) and path.is_file() and not path.is_symlink(),'optical evidence path escape')
        hit=[i for i in ids[6:] if rec[i][1]['kind']==kind and rec[i][0]==path and rec[i][1]['sha256']==ref['sha256']]
        need(len(hit)==1 and hit[0] not in used,'foreign/duplicate optical evidence asset');i=hit[0];used.add(i);paths[ref['path'],ref['sha256']]=path;return i
    for rate,data in sorted(raw_rates.items(),key=lambda x:int(x[0])):
        PC.keys(data,'frames video','optical observation rate')
        rd=data['frames'];need(len(rd)==q['rates'][rate]['frames_n'],'missing per-rate independent optical frames')
        for n,d in enumerate(rd):
            scope,z,image,path=scopes[rate,n]
            bound=dict(motion=q['inputs']['movement']['sha256'],camera=q['inputs']['camera']['sha256'],plan=q['inputs']['layerplan']['sha256'],skeleton={a:x['sha256'] for a,x in F['movement']['skeletons'].items()},layers=z['layers'],optical_source=refs[2],optical_execution=refs[3],optical_review=refs[4],story_plan=src['plan'])
            frame_shape(d,scope,image,bound);paths[image['path'],image['sha256']]=path;vm={}
            for p in d['observed']['parts']:
                for role in ('visible','amodal'):
                    ref=p[role]
                    if ref is None:continue
                    j=asset(ref,MASK);mask_scope(rec[j][1],scope,p['id'],role,refs[3]);need(PC.selected(rec[j][1])[:3]==[qi,li,ei],'observed mask from other actual optical execution')
                    if role=='visible':vm[p['id']]=ref
            if d['plate'] is not None:
                p=d['plate'];j=asset({k:p[k] for k in ('path','sha256')},PLATE)
                from render import optical_auxiliary as AUX
                a=rec[j][1];need(PC.selected(a)[:4]==[qi,li,si,ei] and a['shot']==scope['clock']['shot'] and a['frames']==[scope['clock']['i'],scope['clock']['i']],'foreign optical empty plate')
                desc=AUX.plate_reference(c,live,rec,j)
                need(PC.same(desc,p) and desc['made_from']['clock']==scope['clock'],'foreign optical plate exact evidence/camera')
                plates[rate,n]=(j,desc)
            witnessed_frame(live,d,scope,path,paths);visible[rate,n]=vm;frames[rate,n]=z
        if data['video'] is not None:
            j=asset(data['video'],VIDEO);need(PC.selected(rec[j][1])==[qi,ei],'foreign optical visual-only video')
            # Require exact rate and actual independent video witness.
            from studio import gateset as GS,policy as PL
            from render import optical_auxiliary as AUX
            need(AUX.declared(c,j)['fps']==int(rate),'foreign optical clip rate')
            gate='optical-visual-video';rv=PL.POLICY['gates'][VIDEO][gate];a=rec[j][1]
            rr=GS.witness_rows(live,j,a['version'],a['fp'],gate,rv);PC.wait(rr and all(x['verdict']=='PASS' for x in rr),'independent optical visual-only video not witnessed')
            verified_videos.add((rate,data['video']['path'],data['video']['sha256']))
    need(used==set(ids[6:]),'unused/foreign selected optical evidence')
    auth(live,project,o);CW.snapshot_same(live,c,rec,ids,guards)
    doc=dict(format=KIND+'-1',request=refs[0],baseline=refs[1],source=refs[2],execution=refs[3],review=refs[4],rates=raw_rates,authority='INDEPENDENT_ACTUAL_OPTICAL_PART_OBSERVATION_ONLY')
    return live,rec,doc,q,F,frames,dict(paths=paths,visible=visible,verified_videos=verified_videos,plates=plates)

def stage(m,root,project,ids,guards,output,o,*,approved_media=False,mode=KIND):
    if mode in (PLATE,VIDEO):
        from render import optical_auxiliary as AUX
        return AUX.stage(m,root,project,ids,guards,output,o,mode=mode,approved_media=approved_media)
    if mode==MASK:return stage_mask(m,root,project,ids,guards,output,o,approved_media=approved_media)
    need(mode==KIND and approved_media is True,'no exact owner-approved optical part source access')
    live,rec,d,*_=prepare(m,root,project,ids,guards,o)
    from motion import worker as MW
    from render import native_raster_worker as W
    raw=MW.canon(d)+b'\n';auth(live,project,o);f=W.atomic_stage(live,output,PATH,raw)
    _,again,z,*_=prepare(live,root,project,ids,guards,o);need(again==rec and PC.same(z,d) and P.sha(f.read_bytes())==P.sha(raw),'optical part observation changed')
    return dict(format=RULES,mode=KIND,output=o|{'sha256':P.sha(raw)},selected=[PC.pin(rec[i][1]) for i in ids],guards=[PC.pin(rec[i][1]) for i in guards],production_eligible=False,authority=d['authority'])

def gate(c,mode):
    a=c.m.d['artifacts'][c.id];me=(c.id,a['sha256'],a['version'],a['fp'])
    rule='OPART-01' if mode==KIND else 'OPART-MASK'
    def f(v,msg):return dict(rule=rule,verdict=v,entity=c.id,shot='all',frames=None,unit='candidate-execution',units=[c.id] if v=='PASS' else [],missing=[] if v=='PASS' else [c.id],observed=msg,expected='exact independent approved optical part/native scope; no mask self proof',evidence=dict(kind='declared' if v=='NEEDS REVIEW' else 'measured',checker='render/optical_parts.py',checker_version=RULES,artifact=c.id,version=a['version'],fingerprint=a['fp'],sha256=a['sha256']))
    try:
        MA.active(mode);oo=[o for s in c.project['stages'] for o in s.get('makes',[]) if o['id']==c.id];need(len(oo)==1 and not a.get('draft'),'wrong optical observation registration')
        ids,guards=PC.selected(a),PC.guarded(a);file=Path(c.file).resolve()
        if mode==MASK:
            m,rec,raw,scope=prepare_mask(c.m,c.root,c.project,ids,guards,oo[0]);need(file==m.file(c.id).resolve() and P.sha(raw)==a['sha256'] and P.safe_bytes(file,P.MAX_PNG)==raw,'mask copied bytes differ');return [f('PASS','exact selected mask bytes only')]
        m,rec,d,q,F,frames,assets=prepare(c.m,c.root,c.project,ids,guards,oo[0]);raw=P.safe_bytes(file,P.MAX_JSON)
        need(file==m.file(c.id).resolve() and P.sha(raw)==a['sha256'] and PC.same(P.json_bytes(raw),d),'part observation differs from independent observer replay')
        # This scope gate is independent of RND's additional obligations.
        return [f('PASS','exact actual independent optical part mask scope')]
    except (PC.Hold,MA.Refused,NL.Hold) as e:return [f('NEEDS REVIEW',str(e))]
    except (Exception,SystemExit) as e:return [f('FAIL',str(e)[:300])]
def mask_gate(c):return gate(c,MASK)
def scope_gate(c):return gate(c,KIND)

def rnd_gate(c):
    a=c.m.d['artifacts'][c.id];me=(c.id,a['sha256'],a['version'],a['fp'])
    try:
        MA.active(KIND);oo=[o for s in c.project['stages'] for o in s.get('makes',[]) if o['id']==c.id];need(len(oo)==1 and not a.get('draft'),'wrong optical RND observation')
        m,rec,d,q,F,frames,assets=prepare(c.m,c.root,c.project,PC.selected(a),PC.guarded(a),oo[0]);file=Path(c.file).resolve();raw=P.safe_bytes(file,P.MAX_JSON)
        need(file==m.file(c.id).resolve() and P.sha(raw)==a['sha256'] and PC.same(P.json_bytes(raw),d),'independent optical observation changed')
        hashes={k:q['inputs'][r]['sha256'] for k,r in [('plan','layerplan'),('motion','movement'),('camera','camera')]}
        layers={i:dict(version=a['version'],fingerprint=a['fp'],sha256=a['sha256']) for i,(_,a) in rec.items()}
        # Existing RND geometry/colour/timing/contact tests are reused
        # unchanged, but receive the distinct optical frame record. The
        # native layer inventory is only baseline actor source lineage.
        from gates import body_topology as BT
        assets['skeletons']=BT.registered_skeletons(m,rec,q['inputs']['movement']['id'],F['movement'],c=c)
        result=RD.check(d,F['layerplan'],F['movement'],F['camera'],file.parent,hashes=hashes,layers=layers,artifact=me,reviews=RD.reviews_of(c),trust=m.trust,project=m.project,native_layers=frames,native_assets=assets,optical=True)
        # Empty plate and visual video have distinct role gates. No RND11/12
        # measured PASS can come from an actor-containing baseline or absent clip.
        if any(any(f['plate'] is None for f in x['frames']) for x in d['rates'].values()) or any(x['video'] is None for x in d['rates'].values()):
            result.append(RD.finding('RND-13','NEEDS REVIEW','actual same-world optical actor-free plate and visual-only clip evidence missing; no release',entity='film',unit='film',kind='declared',artifact=me,fault='optical-coverage-missing'))
        if any(x.get('unproven_role') for v in frames.values() for x in v['logical'].values()):
            result.append(RD.finding('RND-13','NEEDS REVIEW','native set/shadow/effect provenance unresolved; cannot certify optical foreground',entity='film',unit='film',kind='declared',artifact=me,fault='optical-foreground-missing'))
        from gates import bodies
        result += bodies.native_layer_lines(c,d,frames)
        return RD.stamp_all(result,me)
    except (PC.Hold,MA.Refused,NL.Hold) as e:return RD.stamp_all([RD.finding('RND-13','NEEDS REVIEW',str(e),entity='film',unit='film',kind='declared',artifact=me,fault='optical-independent-observer')],me)
    except (Exception,SystemExit) as e:return RD.stamp_all([RD.finding('RND-13','FAIL',str(e)[:300],entity='film',unit='film',artifact=me,fault='optical-binding')],me)

def input_gate(c):
    a=c.m.d['artifacts'][c.id];v,msg='PASS','typed supplied optical observation input identity only'
    try:
        from world import background_gate as G
        m=G.Manifest(c.m.path,project=c.m.project,trust=c.m.trust);rec=G.closure(m,c.id,G.declared_paths(c))
        need(rec[c.id][0]==Path(c.file).resolve() and not a.get('draft') and a['kind'] in (INTENT,DELIVERY),'foreign optical observation source input')
        if a['kind']==INTENT:need(RPV.jd(rec,c.id).get('format')==INTENT+'-1','wrong optical independent mask intent format')
        else:need(Path(c.file).suffix.lower()=='.png','supplied mask must be binary PNG delivery')
    except (Exception,SystemExit) as e:v,msg='FAIL',str(e)[:300]
    return [dict(rule='OPART-INPUT',verdict=v,entity=c.id,shot='all',frames=None,unit='candidate-execution',units=[c.id] if v=='PASS' else [],missing=[] if v=='PASS' else [c.id],observed=msg,expected='exact typed supplied input only, actual observer unavailable until verified',evidence=dict(kind='measured',checker='render/optical_parts.py',checker_version=RULES,artifact=c.id,version=a['version'],fingerprint=a['fp'],sha256=a['sha256']))]
REGISTRY=[dict(id=r,token=r,family='render',department='quality',purpose='exact independent optical source mask scope and native clock',applies_to=['studio'],checker='render/optical_parts.py:'+f,inputs=k,unit='candidate-execution',tolerance='actual native scope and independently observed part pixels; no unknown waiver',tolerance_source='registered approved optical source and independent mask observer',severity='blocking',controls=['optical_parts:test_exact_frame_scope'],faults=['optical_parts:test_foreign_or_missing_scope','optical_parts:test_no_scope']) for r,f,k in [('OPART-INPUT','input_gate',[INTENT,DELIVERY]),('OPART-MASK','gate',[MASK,DELIVERY]),('OPART-01','gate',[KIND,INTENT,MASK])]]
