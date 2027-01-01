"""Native full-canvas part-cel work orders and returned raster evidence.
No painter invocation; no artwork is approved here. Legacy whole-actor grey
art_worker jobs are not silently converted to native part jobs. The numeric
guide is independently re-derived by xsheet/layerplan and native projection.
A held drawing can have different projected raster/mattes at different native
samples. Only identical native sample uses across output rates share a job.
"""
import hashlib,json,sys
from pathlib import Path
import numpy as np
import cv2
ROOT=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(ROOT),str(ROOT/'studio'),str(ROOT/'finish'),str(ROOT/'gates')]
from manifest import Manifest
from assets import pack_gate as PG,pack as PK
import xsheet as XS,layerplan as LP,rendered as RD

RULES='cel-record-7'
JOBS='native-cel-jobs-1'
RETURNS='native-cel-returns-1'
MODEL='painter-model-1'
RECEIPT='painter-cel-receipt-1'
MAX_JOBS=100000
ROLES={'motion':'motion','camera':'camera','xsheet':'xsheet','plan':'picture-plan'}
class Invalid(ValueError): pass

def need(ok,msg):
    if not ok:raise Invalid(msg)
def canonical(d):return json.dumps(d,sort_keys=True,separators=(',',':'),allow_nan=False).encode()
def digest(d):return hashlib.sha256(canonical(d)).hexdigest()
def same(a,b):return canonical(a)==canonical(b)
def read(p):
    need(Path(p).stat().st_size<=64*1024*1024,'JSON artifact exceeds bounded size')
    return json.loads(RD.steady(p),object_pairs_hook=_pairs,parse_constant=_bad)
def _pairs(rows):
    d={}
    for k,v in rows:
        need(k not in d,'duplicate JSON key')
        d[k]=v
    return d
def _bad(s):raise Invalid('nonfinite JSON')
def pin(a):return {k:a[k] for k in ('id','kind','version','fp','sha256')}
def direct(a,records,k):return [p['id'] for p in a['parents'] if records[p['id']][1]['kind']==k]
def one(a,rec,k):
    ids=direct(a,rec,k);need(len(ids)==1,'exact one '+k+' direct registered parent required');return ids[0]
def data_format(a,records,fmt):
    rows=[]
    for i in direct(a,records,'data'):
        p=records[i][0]
        if p.suffix.lower()!='.json':continue
        d=read(p)
        if isinstance(d,dict) and d.get('format')==fmt:rows.append((i,d))
    need(len(rows)==1,'exact one registered '+fmt+' data parent required')
    return rows[0]
def parent_scope(c,kind):
    need(c.m is not None and c.id,'registered context required')
    m=Manifest(c.m.path,project=c.m.project,trust=c.m.trust)
    need(m.d.get('project')==c.m.d.get('project'),'project changed')
    declared=PG._declared(c)
    records=PG._closure(m,c.id,declared)
    need(all(c.m.d['artifacts'].get(i)==a for i,(p,a) in records.items()),'stale context snapshot')
    path,a=records[c.id]
    need(path==Path(c.file).resolve() and a['kind']==kind,'wrong registered context/kind')
    need(a.get('shot') in (None,'all') and a.get('frames') is None,'job/return set must be unscoped; exact multi-rate uses are in its rows')
    return m,records,a
def unchanged(c,m,records):
    n=Manifest(m.path,project=m.project,trust=m.trust)
    need(PG._closure(n,c.id,PG._declared(c))==records,'inputs changed during verification')
def require_parent(a,ids,label):
    need(set(ids)<={v['id'] for v in a['parents']},label+' lacks exact direct parent lineage')
def binding_rows(review,layout,motion,records,read_doc):
    """Exact reviewed identity bridge, never inferred from equal shape/hash.
    The caller proves this review is a current approved selected ancestor.
    Original stable rig/pack bytes and actor identity are retained.
    """
    from assets.design_adoption import stable_actor,ADOPT_KIND,ADOPT
    rows=review.get('actor_bindings')
    need(type(rows) is list and rows,'missing reviewed canonical actor mapping')
    by={r['plan_actor']:r for r in rows}
    need(len(by)==len(rows) and set(by)==set(motion['skeletons'])==set(layout['people']),'omitted/duplicate/foreign reviewed plan actor')
    def pinned(r,kind):
        need(type(r) is dict and r.get('id') in records and r==pin(records[r['id']][1]) and r['kind']==kind,'stale/foreign reviewed actor artifact pin')
        return read_doc(r['id'])
    seen=set()
    for actor,r in by.items():
        need(set(r)=={'plan_actor','canonical_entity','asset_actor','state','work_job','rig_key','rig','adoption','recipe','source_job'},'invalid exact AAG adopted actor mapping')
        asset=r['asset_actor'];need(asset==stable_actor(r['canonical_entity']) and asset not in seen,'duplicate or contradictory stable adopted actor');seen.add(asset)
        rig=pinned(r['rig'],'skeleton');ad=pinned(r['adoption'],ADOPT_KIND)
        from assets import design_adoption as DA
        recipe=pinned(r['recipe'],DA.RECIPE_KIND)
        need(r['source_job']['kind'] in ('design-art-job-set','historical-character-readoption-jobs'),'foreign adopted source-job kind')
        pinned(r['source_job'],r['source_job']['kind'])
        need(recipe['job_set']==r['source_job'] and recipe['canonical_entity']==r['canonical_entity'] and recipe['actor']==asset and recipe['state']==r['state'],'exact current adopted source work/recipe identity differs')
        need(ad.get('format')==ADOPT and ad['canonical_entity']==r['canonical_entity'] and ad['actor']==asset and ad['state']==r['state'] and ad['skeleton']==r['rig'] and ad['recipe']==r['recipe'],'reviewed adoption identity/rig/state differs')
        need(rig.get('character')==asset and motion['skeletons'][actor]['sha256']==r['rig']['sha256'] and motion['skeletons'][actor].get('character')==asset,'native motion rig differs from reviewed stable actor')
        role=layout['people'][actor]
        need(role.get('character_id')==asset and role.get('skeleton')==r['rig_key'] ,'metric layout role differs from reviewed actor')
    return by

def actor_scope(c,m,rec,mid,motion):
    """Resolve only the actual selected native layout/constraint/review chain.
    No mapping from caller text, guard-only source, or matching rig geometry.
    Legacy unadopted direct source roles retain exact identity equality.
    """
    from motion import layout_approved as AAG
    from finish import production_cels as PC
    lids=direct(rec[mid][1],rec,'metric-layout')
    # Current approved ordinary source-local geometry has a separate
    # canonical actor successor, not an AAG global constraint. It must
    # never fall back to the legacy plan-name == stable-design-name path.
    from motion import scene_runtime as RT,scene_local_metric as LM,chapter_scene_runtime as CRT,chapter_scene_local_metric as CLM
    from assets import scene_ordinary_actor_binding as OA,chapter_scene_ordinary_actor_binding as CA
    parents=PC.selected(rec[mid][1]);origins=set()
    expected={'plan-2':(RT.PLAN,CRT.PLAN),'metric-layout':(LM.RETURN,CLM.RETURN),'stage':(RT.STAGE,CRT.STAGE)}
    for i in parents:
        k=rec[i][1]['kind']
        if k not in expected:continue
        prior={rec[p['id']][1]['kind'] for p in rec[i][1].get('parents',[]) if p['id'] in rec}
        for n,r in enumerate(expected[k]):
            if r in prior:origins.add(n)
    source_bindings=[i for i in parents if rec[i][1]['kind'] in (OA.KIND,CA.KIND)]
    if origins or source_bindings:
        need(len(origins)==1 and len(source_bindings)==1,'ordinary local motion lacks exact origin-matched selected source actor binding; no legacy identity fallback')
        B=CA if 1 in origins else OA
        need(rec[source_bindings[0]][1]['kind']==B.KIND,'ordinary local actor binding has foreign source origin')
        need(not any(rec[i][1]['kind']==AAG.REVIEW for i in m._upstream(mid) if i in rec),'mixed global adaptive and source-local actor review')
        return B.consumer_scope(c,m,rec,mid,motion)
    reviews=[i for i in m._upstream(mid) if i in rec and rec[i][1]['kind']==AAG.REVIEW]
    if not reviews:
        # A canonical studio layout cannot silently fall back to name match.
        need(not any(rec[j][1]['kind']==AAG.CONSTRAINT for l in lids for j in PC.selected(rec[l][1])),'approved layout lacks selected canonical actor review')
        return {}
    need(len(lids)==len(reviews)==1,'ambiguous selected native actor review/layout')
    l=lids[0];ri=reviews[0];cs=direct(rec[l][1],rec,AAG.CONSTRAINT)
    need(len(cs)==1 and direct(rec[cs[0]][1],rec,AAG.REVIEW)==[ri],'actor review not exact selected constraint ancestor')
    PC.approved(c,m,[ri,l,mid])
    d=read(rec[ri][0]);layout=read(rec[l][0])['layout']
    need(d.get('source_event')==m.d['source']['event'],'stale source authority in actor review')
    selected=set(m._upstream(ri))
    rows=binding_rows(d,layout,motion,rec,lambda i:read(rec[i][0]))
    constraints=read(rec[cs[0]][0])['actors']
    need(set(constraints)==set(rows) and all(constraints[a]['skeleton_sha256']==r['rig']['sha256'] and constraints[a]['character_id']==r['asset_actor'] and constraints[a]['skeleton']==r['rig_key'] for a,r in rows.items()),'reviewed actor mapping differs from exact approved metric constraints')
    for r in rows.values():
        need(all(r[k]['id'] in selected for k in ('rig','adoption','recipe','source_job')),'reviewed actor mapping has detached or guard-only source lineage')
    return rows

def asset_actor(actor,identity):
    return identity[actor]['asset_actor'] if identity else actor

def match_adopted_pack(actor,identity,pack,pack_pin,rig_pin,adoption):
    r=identity[actor]
    need(adoption['asset_pack']==pack_pin and ('pack' not in r or r['pack']==pack_pin) and r['rig']==rig_pin and pack.get('active_state')==r['state'] and pack.get('actor')==r['asset_actor'],'pack differs from exact reviewed stable adopted asset/state/rig')
def available_packs(c,m,a,rec,motion,identity=None):
    from gateset import Ctx
    identity=identity or {}
    by={}
    for i in direct(a,rec,'asset-pack'):
        p,b=rec[i]; d=read(p); stable=d.get('actor')
        matches=[actor for actor in motion['skeletons'] if asset_actor(actor,identity)==stable]
        need(d.get('format')==PK.PACK and len(matches)==1 and matches[0] not in by,'foreign/duplicate actor pack')
        actor=matches[0]
        # Actual normal C2/C3 verification; visual approval remains deliberately absent.
        F=PG.gate(Ctx(c.root,c.project,p,m=m,id=i))
        need({r['rule']:r['verdict'] for r in F}.get('PAC-01')=='PASS' and
             {r['rule']:r['verdict'] for r in F}.get('PAC-02')=='PASS',
             'asset pack not bound to current approved design and witnessed catalog: '+actor)
        need(d['skeleton']['sha256']==motion['skeletons'][actor]['sha256'],'pack skeleton differs from native motion')
        kid=one(b,rec,'skeleton');need(rec[kid][1]['sha256']==d['skeleton']['sha256'],'pack skeleton parent differs')
        if identity:
            r=identity[actor];ad=read(rec[r['adoption']['id']][0])
            match_adopted_pack(actor,identity,d,pin(b),pin(rec[kid][1]),ad)
        by[actor]=(i,d,kid)
    need(set(by)==set(motion['skeletons']),'missing approved source pack for native actor')
    return by

def derive(c,m,rec,a):
    ids={r:one(a,rec,k) for r,k in ROLES.items()}
    data={r:read(rec[i][0]) for r,i in ids.items()}
    M,C,X,P=(data[k] for k in ('motion','camera','xsheet','plan'))
    typed_shots=direct(a,rec,'shot-plan');need(len(typed_shots)<=1,'ambiguous exact typed shot plan')
    if typed_shots:
        sid=typed_shots[0];shots=read(rec[sid][0]);need(shots.get('format')=='shots-1','wrong typed native shot plan format')
    else:sid,shots=data_format(a,rec,'shots-1')
    mid,model=data_format(a,rec,MODEL)
    need(set(model)=={'format','provider','model','version','adapter'} and
         all(isinstance(model[k],str) and model[k].strip() for k in ('provider','model','version','adapter')),
         'explicit painter model version/adapter required')
    h={k:rec[ids[k]][1]['sha256'] for k in ids}
    need(M.get('format')=='motion-3' and M.get('basis')=='rh-yup-m' and C.get('format')=='camera-1','native motion/camera required')
    require_parent(rec[ids['xsheet']][1],[ids['motion'],sid],'xsheet')
    require_parent(rec[ids['plan']][1],[ids[k] for k in ('motion','camera','xsheet')],'layer plan')
    identity=actor_scope(c,m,rec,ids["motion"],M)
    from finish import scene_ordinary_visual_scope as OVS
    local=OVS.verify(c,m,rec,ids["motion"],ids["camera"],ids["xsheet"],ids["plan"],M,identity)
    packs=available_packs(c,m,a,rec,M,identity)
    semantic=None;source_pin=None;source_plan=None;semantic_rigs={};camera_rows={}
    if identity:
        from finish import cel_performance_binding as CB
        CB.hold(bool(typed_shots),'canonical native paint work requires exact current typed shot-plan; raw diagnostic shots cannot substitute')
        from character import skeleton as SK
        pi=direct(rec[ids['motion']][1],rec,'plan-2');need(len(pi)==1 and pi==direct(rec[ids['xsheet']][1],rec,'plan-2'),'exact current selected source plan required for native paint semantics and exposure')
        source_pin=pin(rec[pi[0]][1]);source_plan=read(rec[pi[0]][0]);semantic=CB.source_grid(source_plan,M,X,shots)
        semantic_rigs={actor:SK.Skeleton(read(rec[v[2]][0])) for actor,v in packs.items()}
        camera_rows={(shot,r['i']):r for shot,rows in C['samples'].items() for r in rows}
    S={actor:read(rec[kid][0]) for actor,(_,_,kid) in packs.items()}
    hs={actor:rec[kid][1]['sha256'] for actor,(_,_,kid) in packs.items()}
    require_parent(rec[ids['motion']][1],[v[2] for v in packs.values()],'motion')
    require_parent(rec[ids['plan']][1],[v[2] for v in packs.values()],'layer plan')
    x=XS.check(X,M,shots,h['motion'],source_plan=source_plan)
    need(x and all(f['verdict']=='PASS' for f in x),'exposure sheet not exact current native clock/contact/cadence')
    l=LP.check(P,M,C,X,S,dict(motion=h['motion'],camera=h['camera'],xsheet=h['xsheet'],skeletons=hs))
    need(l and all(f['verdict']=='PASS' for f in l),'layer plan not exact current native camera/placement/occlusion')
    W,H=P['size'];need(type(W) is int and type(H) is int and 16<=W<=3840 and 16<=H<=2160,'bounded project canvas')
    # Use the original numeric placement routine, never a picture labelled a guide.
    proj=RD.Plan(P,M,C)
    body={actor:{p['part']:p for p in d['body']} for actor,(_,d,_) in packs.items()}
    layers=[v for v in P['layers'] if v['kind']=='part']
    result={};performance_cache={};appearance={}
    if identity:
        from finish import cel_appearance as AP
        for actor,(packid,pack,_) in packs.items():
            context=AP.actor_packet(actor,identity,pack,pin(rec[packid][1]),S[actor])
            appearance[actor]={part:AP.part_packet(context,pack,S[actor],pb) for part,pb in body[actor].items()}
    for rate,E in sorted(P['expected'].items()):
        rows=X['rates'][rate]['frames']
        for e,x in zip(E,rows):
            i=e['i'];shot=e['shot'];cam=proj.camera(proj.shot(i),i)
            expected={p['layer']:p for p in e['parts']}
            for layer in layers:
                actor=layer['actor'];part=layer['part'];side=layer['side'];pb=body[actor].get(part)
                need(pb is not None and pb['side']==side and pb['actor']==asset_actor(actor,identity),'wrong actor/side/part in design pack')
                q=expected.get(layer['id'])
                # Absent layers remain explicit transparent jobs for the eventual ledger.
                state=q['state'] if q else 'absent';drawn=q['drawn_i'] if q else None
                if state=='out':need(q['inside']==0 and q.get('out_geometry'),'transparent outside requires exact finite camera coverage exclusion, never a small visible share')
                if state=='absent':need(q is None and x['show'][actor] is None,'absent layer cannot omit a present drawing')
                geo=None
                if q is not None:
                    J=M['samples'][drawn]['actors'][actor]['joints'];g=proj.geometry(layer['id'],cam,J)
                    geo={k:np.asarray(v).tolist() if k in ('p','z','poly') else v for k,v in g.items()}
                job_body=dict(shot=shot,i=i,drawn_i=drawn,drawing=x['show'][actor],actor=actor,side=side,part=part,layer=layer['id'],
                    state=state,expected=q,geometry=geo,camera=cam.tolist(),canvas=[W,H],
                    design=pin(rec[packs[actor][0]][1]),part_art=pb['art'],material=pb['material'],source_views_sha256=digest(packs[actor][1]['source_views']),
                    painter_model=pin(rec[mid][1]),disposition='TRANSPARENT_ONLY' if state in ('absent','out') else 'PAINT_CANDIDATE')
                if local is not None:job_body['ordinary_scene_scope']=local
                if identity and job_body['disposition']!='TRANSPARENT_ONLY':
                    job_body['source_appearance']=appearance[actor][part]
                if semantic is not None and CB.roles(part) is not None and job_body['disposition']!='TRANSPARENT_ONLY':
                    key=(actor,CB.roles(part),shot,i,drawn,job_body['drawing'])
                    if key not in performance_cache:performance_cache[key]=CB.attach(semantic,source_pin,job_body,packs[actor][1],semantic_rigs[actor],M,camera_rows[(shot,i)],identity)
                    job_body['source_performance']=performance_cache[key]
                ident=digest(job_body)
                if ident not in result:
                    need(len(result)<MAX_JOBS,'job budget exceeded')
                    result[ident]=dict(job_body,id=ident,uses=[])
                result[ident]['uses'].append(dict(rate=rate,frame=e['n'],i=i,shot=shot))
    need(result,'no actor part jobs')
    expected_parents=set(ids.values())|{sid,mid}|{v[0] for v in packs.values()}
    need(expected_parents=={v['id'] for v in a['parents']},'foreign/unused drawing job parent')
    out=dict(format=JOBS,version=RULES,inputs={k:pin(rec[i][1]) for k,i in ids.items()},shots=pin(rec[sid][1]),painter_model=pin(rec[mid][1]),
             packs={actor:pin(rec[v[0]][1]) for actor,v in packs.items()},jobs=sorted(result.values(),key=lambda j:(j['i'],j['actor'],j['part'])),
             authority='DIAGNOSTIC_NUMERIC_GUIDE_ONLY',production_eligible=False,provider_authorized=False,
             limitations=['native motion/camera artistic and physical approval not asserted','source shot reference and unseen material must be independently reviewed','legacy whole-actor art_worker request is not a native part-cel adapter'])
    return out

def make_jobs(c):
    m,rec,a=parent_scope(c,'cel-job-set')
    out=derive(c,m,rec,a)
    unchanged(c,m,rec)
    return out

def prepare(m,parent_ids,root,project):
    """Pure job writer input: exact current parent IDs, never register a stub.
    C2/catalog fresh witnesses must already have been produced in this process;
    no manifest gate/approval is written by this function.
    """
    from gateset import Ctx
    live=Manifest(m.path,project=m.project,trust=m.trust)
    need(live.d.get('project')==m.d.get('project'),'project changed')
    ids=list(parent_ids)
    need(len(set(ids))==len(ids) and ids,'missing/repeated parent IDs')
    c=Ctx(root,project,live.path,m=live,id=None)
    rec={}
    for i in ids:rec.update(PG._closure(live,i,PG._declared(c)))
    need(all(m.d['artifacts'].get(i)==a for i,(p,a) in rec.items()),'input snapshot changed')
    out=derive(c,live,rec,dict(parents=[dict(id=i) for i in ids]))
    current=Manifest(m.path,project=m.project,trust=m.trust)
    reread={}
    for i in ids:reread.update(PG._closure(current,i,PG._declared(c)))
    need(reread==rec,'registered inputs changed during preparation')
    return out

def measure_cel(p,job):
    need(Path(p).stat().st_size<=32*1024*1024,'raster exceeds bounded size')
    b=RD.steady(p); W,H=job['canvas']
    need(len(b)<=32*1024*1024 and b[:8]==b'\x89PNG\r\n\x1a\n' and len(b)>=24 and b[12:16]==b'IHDR' and int.from_bytes(b[16:20],'big')==W and int.from_bytes(b[20:24],'big')==H,'not exact PNG canvas')
    a=cv2.imdecode(np.frombuffer(b,np.uint8),cv2.IMREAD_UNCHANGED)
    need(a is not None and a.dtype==np.uint8 and a.shape==(H,W,4),'not exact 8-bit RGBA')
    y,x=np.nonzero(a[:,:,3]);n=len(x)
    if job['disposition']=='TRANSPARENT_ONLY':need(n==0,'absent/out part has paint')
    if job['state'] in ('visible','partial'):need(n>0,'visible part is empty')
    # Geometry is a capsule approximation. A wholly detached candidate is a real
    # mismatch to its declared numeric guide, not evidence of artistic anatomy.
    g=job['geometry']
    if n and g is not None and 'p' in g:
        gg=dict(g,p=np.array(g['p'],float));mask=RD.stamp((H,W),gg)
        need(bool(np.any(mask & (a[:,:,3]>0))),'paint detached from expected projected part')
    return dict(decoded_bgra_sha256=hashlib.sha256(a.tobytes()).hexdigest(),visible_pixels=n,
                bbox=None if not n else [int(x.min()),int(y.min()),int(x.max()+1),int(y.max()+1)])

def inspect_returns(c):
    m,rec,a=parent_scope(c,'cel-return-set')
    jid=one(a,rec,'cel-job-set')
    from gateset import Ctx
    jp=rec[jid][0];source=read(jp)
    need(same(source,make_jobs(Ctx(c.root,c.project,jp,m=m,id=jid))),'stale/edited job set')
    out=read(rec[c.id][0])
    need(set(out)=={'format','version','job_set','returns','authority','production_eligible'} and out['format']==RETURNS and out['version']==RULES
        and out['job_set']==pin(rec[jid][1]) and out['authority']=='DIAGNOSTIC_DECLARED_PAINTER_RECEIPTS_ONLY' and out['production_eligible'] is False,'bad return set authority or lineage')
    jobs={j['id']:j for j in source['jobs']};seen=set();used={jid};rows=[];pixel_uses={}
    need(isinstance(out['returns'],list) and len(out['returns'])<=len(jobs),'extra return rows')
    for r in out['returns']:
        need(set(r)=={'job','cel','receipt'},'unknown return fields')
        j=jobs.get(r['job']);need(j is not None and r['job'] not in seen,'foreign/repeated job')
        seen.add(r['job'])
        ci=r['cel']['id'];ri=r['receipt']['id']
        need(ci not in used and ri not in used and ci in direct(a,rec,'cel-candidate') and ri in direct(a,rec,'data'),'missing/foreign/reused raster or receipt parent')
        used|={ci,ri}
        p,b=rec[ci]; rp,rb=rec[ri]
        need(r['cel']==pin(b) and r['receipt']==pin(rb),'stale raster/receipt reference')
        need(b.get('draft') is True and b.get('draws')==dict(actor=j['actor'],side=j['side'],part=j['part'],item=j['id'])
            and b.get('shot')==j['shot'] and b.get('frames')==[j['i'],j['i']+1],'wrong raster actor/side/part/native sample/draft scope')
        need({v['id'] for v in b['parents']}=={jid,j['painter_model']['id']},'cel lacks exact parent lineage or has foreign inputs')
        need({v['id'] for v in rb['parents']}=={jid,j['painter_model']['id'],ci},'receipt lacks exact parent lineage or has foreign inputs')
        expected_receipt=dict(format=RECEIPT,job_set=pin(rec[jid][1]),job=j['id'],model=j['painter_model'],cel=pin(b),status='DRAFT_DECLARATION')
        need(same(read(rp),expected_receipt),'painter receipt does not bind exact model/job/raster')
        measured=measure_cel(p,j)
        # A newly named file is not new visual evidence. Identical nonempty
        # pixels can only be held when the exact same part/drawing/placement
        # and camera/matte expectations hold. The transparent sentinel is exempt.
        if measured['visible_pixels']:
            h=measured['decoded_bgra_sha256']
            scope={k:j[k] for k in ('actor','side','part','shot','drawn_i','drawing','state','geometry','camera','expected','design')}
            if 'source_performance' in j:scope['source_performance']={k:v for k,v in j['source_performance'].items() if k!='source_grid_i'}
            if 'source_appearance' in j:scope['source_appearance']=j['source_appearance']
            need(h not in pixel_uses or same(pixel_uses[h],scope),'same nonempty pixels reused for another actor/part/drawing/projection')
            pixel_uses[h]=scope
        rows.append(dict(job=j['id'],cel=pin(b),measurements=measured))
    need(used=={v['id'] for v in a['parents']},'unused/foreign direct return parent')
    unchanged(c,m,rec)
    return rows,sorted(set(jobs)-seen)

def finding(c,rule,v,msg,units,kind='measured'):
    a=c.m.d['artifacts'][c.id] if c.m and c.id in c.m.d['artifacts'] else {}
    return dict(rule=rule,verdict=v,entity=c.id,unit='job',shot='all',frames=None,units=units if v=='PASS' else [],missing=[] if v=='PASS' else units,observed=msg,
                expected='exact registered draft cel preparation; independent artistic review and provider authority separate',
                evidence=dict(kind=kind,source='live registered input and deterministic replay',artifact=c.id,sha256=a.get('sha256'),version=a.get('version'),fingerprint=a.get('fp'),checker='finish/cel_on_record.py',checker_version=RULES))
def jobs_gate(c):
    from finish.production_cels import Hold
    try:
        q=make_jobs(c);need(same(read(c.file),q),'job file differs from exact re-derivation')
    except Hold as e:return [finding(c,'CELR-01','NEEDS REVIEW',str(e)[:300],[c.id],'declared')]
    except (Exception,SystemExit) as e:return [finding(c,'CELR-01','FAIL',str(e)[:300],[c.id])]
    return [finding(c,'CELR-01','PASS',f"{len(q['jobs'])} exact native sample/part work orders",[j['id'] for j in q['jobs']]),
            finding(c,'CELR-03','NEEDS REVIEW','numeric guides and signed design inputs do not authorize drawing, prove source likeness or approve production art',[c.id],'declared')]
def returns_gate(c):
    try:rows,missing=inspect_returns(c)
    except (Exception,SystemExit) as e:return [finding(c,'CELR-02','FAIL',str(e)[:300],[c.id])]
    out=[finding(c,'CELR-02','PASS',f'{len(rows)} exact RGBA scope/receipt measurements {digest(rows)}',[v['job'] for v in rows])] if rows else []
    if missing:out.append(finding(c,'CELR-02','NEEDS REVIEW',f'{len(missing)} work orders still missing returned raster',missing))
    out.append(finding(c,'CELR-03','NEEDS REVIEW','declared painter receipt is not independent evidence of model execution, identity, anatomy, seam, motion or final art',[c.id],'declared'))
    return out

REGISTRY=[
    dict(id='CELR-01',family='cel-record',purpose='exact current signed design and native sample job derivation',applies_to=['studio'],inputs=['cel-job-set','motion','camera','xsheet','picture-plan','asset-pack'],unit='job',tolerance='exact',tolerance_source='native layerplan and exposure replay',department='drawing',severity='blocking',controls=['cel_on_record:test_control','adopted_cel_identity:test_two_exact_same_shape_roles'],faults=['cel_on_record:test_forged_job','f_cel_performance_binding:test_actual_cel_derive_prepaint_binding','f_cel_performance_binding:test_exact_native_semantic_head_and_high_rate_hold','adopted_cel_identity:test_swapped_same_shape_identity','adopted_cel_identity:test_selected_chain_not_guard_or_detached','adopted_cel_identity:test_swapped_pack_and_state'],checker='finish/cel_on_record.py:jobs_gate'),
    dict(id='CELR-02',family='cel-record',purpose='current scoped raster alpha and declared exact painter receipt',applies_to=['studio'],inputs=['cel-return-set','cel-job-set','cel-candidate','painter-cel-receipt-1'],unit='job',tolerance='exact identity and no detached paint',tolerance_source='registered hashes and numeric capsule guide',department='drawing',severity='blocking',controls=['cel_on_record:test_control'],faults=['cel_on_record:test_wrong_actor','cel_on_record:test_wrong_model'],checker='finish/cel_on_record.py:returns_gate'),
    dict(id='CELR-03',family='cel-record',purpose='production visual/fidelity and execution authority remain unproved',applies_to=['asset','body-part','frame'],inputs=['cel-job-set','cel-return-set'],unit='job',tolerance='not measured',tolerance_source='independent observations necessary',department='drawing',severity='blocking',controls=['cel_on_record:test_control'],faults=['cel_on_record:test_control'],checker='finish/cel_on_record.py:returns_gate')]
