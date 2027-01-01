"""Future explicit in-process per-source raster and subsequent ledger worker.

No draft NRP ancestry: independently derive each recipe from the current exact
approved renderrequest + production cel/return set OR same-view plate/catalog
OR distinct exact current ordinary auxiliary recipe and reviewed actual paint.
Optional NRP audit is a comparison only, cannot determine pixels or readiness.
Actual source and code guards still traverse M0. A bulk/sibling raster artifact
cannot supply the independent selected source pair. This code is not executed
by this module and no CLI can claim an in-process fresh witness.
"""
import os,sys,tempfile,shutil
from pathlib import Path
import numpy as np
import cv2
ROOT=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(ROOT),str(ROOT/'studio'),str(ROOT/'render')]
from manifest import Manifest
from finish import production_cels as PC,production_cel_worker as CW
from render import native_raster_materialize as M,proof_on_record as P,raster_provenance as RPV,request as RQ,bloodshot_layers as BL,bloodshot_scene as BS
from motion import worker as MW
RULES='native-raster-stage-worker-2'
LEDGER_FILE='native-layer-ledger.json'
class Invalid(ValueError):pass
def need(ok,msg):
    if not ok:raise Invalid(msg)
def exact(a,b):return P.exact(a,b)
def pin(a):return RPV.pin(a)

def stage_scope(m,root,project,selected,guards):
    live,c,rec=CW.selected_tree(m,root,project,selected,guards)
    need(all(not a.get('draft') and a['kind'] not in ('native-raster-plan','cel-job-set','cel-candidate','cel-return-set') for _,a in rec.values()),'draft diagnostic source/guard cannot enter production raster')
    # Crucial: automatic implementation code must be registered as guards.
    # RPV and BSR's direct parent contract is an exact role set, no code extras.
    need(all(rec[i][1]['kind']!='code' for i in selected),'code closure must be guard-only for exact raster roles')
    PC.approved(c,live,[*selected,*guards])
    return live,c,rec

def request_scope(m,c,rec,selected):
    from policy import POLICY
    qs=[i for i in selected if rec[i][1]['kind']=='renderrequest'];need(len(qs)==1,'exact selected renderrequest required')
    qid=qs[0];M.require_execution(False,m,c,qid)
    q=RPV.jd(rec,qid);need(not RQ.verify(m,POLICY,q),'request no longer stands')
    need(all(M.N.norm(q['inputs'][k])==pin(rec[q['inputs'][k]['id']][1]) and q['inputs'][k]['id'] in RPV.ids(rec[qid][1]) for k in RQ.ROLES),'stale/guard-only request roles')
    F={k:RPV.jd(rec,q['inputs'][k]['id']) for k in RQ.ROLES}
    return qid,q,F

def native(q,F):
    X=F['xsheet'];pic=F['layerplan']
    shell={'rates':{r:[dict(n=x['n'],i=x['i'],shot=x['shot'],show=x['show'],layers=[dict(id=k) for k in q['layers']]) for x in X['rates'][r]['frames']] for r in q['rates']}}
    groups=P.native(q,F['movement'],X,pic,shell);out={};L={l['id']:l for l in pic['layers']}
    for _,entries in sorted(groups.items()):
        for e in entries:
            order,parts,blank=P.expected_order(q,X,pic,e)
            for key in q['layers']:
                u=(e['rate'],e['n'],key);need(u not in out,'duplicate native layer use')
                out[u]=dict(entry=e,layer=L[key],part=parts.get(key))
    return out

def part_uses(q,F,entries,j,semantic=None):
    """Exact job use scope, held drawing and camera at each native export."""
    from finish.semantic_raster_binding import Exposure
    semantic=semantic if semantic is not None else Exposure(F['xsheet']);semantic.bind(j)
    camera={(k,r['i']):r['matrix'] for k,rr in F['camera']['samples'].items() for r in rr}
    need(len(camera)==sum(map(len,F['camera']['samples'].values())),'duplicate camera samples')
    found=[]
    for u in j['uses']:
        key=(u['rate'],u['frame'],j['layer']);need(key in entries,'foreign job export use')
        x=entries[key];e,l,p=x['entry'],x['layer'],x['part'];s=p['state'] if p else 'absent';i,shot=e['i'],e['shot']
        expected=dict(actor=l['actor'],side=l['side'],part=l['part'],layer=l['id'],shot=shot,i=i,drawn_i=p['drawn_i'] if p else None,
                  drawing=e['s']['show'][l['actor']],state=s,expected=p,canvas=q['size'],camera=camera[shot,i],
                  disposition='TRANSPARENT_ONLY' if s in ('out','absent') else 'PAINT_CANDIDATE')
        need(l['kind']=='part' and exact(u,dict(rate=e['rate'],frame=e['n'],i=i,shot=shot)) and all(k in j and exact(j[k],v) for k,v in expected.items()),'foreign native part/held drawing/camera/use')
        found.append(dict(rate=e['rate'],n=e['n'],i=i,shot=shot,layer=l['id'],drawn_i=expected['drawn_i']))
    need(found and len({(x['rate'],x['n'],x['layer']) for x in found})==len(found),'duplicate or empty job use')
    return sorted(found,key=lambda x:(int(x['rate']),x['n'],x['layer']))

def plate_uses(q,entries,p):
    need(p['role']=='background-only' and p['actor_placeholders'] is False and p['size']==q['size'],'wrong exact actor-free plate')
    out=[]
    for v in entries.values():
        e,l=v['entry'],v['layer']
        if l['kind']=='background' and (e['shot'],e['i'])==(p['guide_shot'],p['guide_i']):
            out.append(dict(rate=e['rate'],n=e['n'],i=e['i'],shot=e['shot'],layer=l['id'],drawn_i=None))
    need(out,'plate guide lacks exact requested native use; no other-angle copy')
    return sorted(out,key=lambda x:(int(x['rate']),x['n'],x['layer']))

def spec(qref,recipe,uses):
    parents=M.recipe_parents(qref,recipe);rid='native-raster-'+M.digest(dict(request=qref,recipe=recipe))
    return dict(id=rid,kind='bloodshot-raster',path='rasters/'+rid+'.png',parents=parents,recipe_id=M.digest(recipe),recipe=recipe,uses=uses)

def derive_recipe(m,c,rec,selected,qid,q,F,_within_stage=None):
    """Exact current production source pair and actual independent return/cel
    or plate catalog witness; no NRP or caller acceptance callback."""
    from gateset import Ctx
    from policy import POLICY
    by={rec[i][1]['kind']:i for i in selected}
    need(len(by)==len(selected),'duplicate selected source kinds')
    # Only one local trusted ledger derivation may share current return/catalog
    # replay. No durable or caller-supplied cache is accepted by stage APIs.
    cache={} if _within_stage is None else _within_stage
    if 'entries' not in cache:cache['entries']=native(q,F)
    entries=cache['entries']
    if set(by)=={'renderrequest',PC.CEL_KIND,PC.RETURN_KIND}:
        ci,ri=by[PC.CEL_KIND],by[PC.RETURN_KIND]
        cache_key=('return',ri)
        if cache_key not in cache:
            rc=Ctx(c.root,c.project,rec[ri][0],m=m,id=ri)
            from render import return_cache
            r,f=return_cache.read(m,rc,rec,ri);need(f and all(x['verdict']=='PASS' for x in f),'production cel joins not independently clear')
            jids=[x['id'] for x in rec[ri][1]['parents'] if rec[x['id']][1]['kind']==PC.JOB_KIND]
            need(len(jids)==1,'exact production jobset missing');jobset=RPV.jd(rec,jids[0]);rows=RPV.production_rows(r,f,jobset)
            for k,v in [('motion','movement'),('camera','camera'),('xsheet','xsheet'),('plan','layerplan')]:
                need(jobset['inputs'][k]==M.N.norm(q['inputs'][v]),'jobset from other exact native request')
            need({p['id']:p for p in jobset['packs'].values()}=={p['id']:M.N.norm(p) for p in q['inputs']['designs']},'job set from foreign design pack')
            cache[cache_key]=(jobset,rows)
        jobset,rows=cache[cache_key]
        z=[x for x in rows if x['cel']==pin(rec[ci][1])];need(len(z)==1,'selected exact cel absent/repeated in approved return set');z=z[0]
        j=next(x for x in jobset['jobs'] if x['id']==z['job'])
        recipe=dict(operation='COPY_FULL_CANVAS_RGBA',source=dict(kind='part',cel=z['cel'],return_set=pin(rec[ri][1]),job=j['id'],decoded_bgra_sha256=z['measurements']['decoded_bgra_sha256']))
        from finish.semantic_raster_binding import Exposure
        if 'semantic' not in cache:cache['semantic']=Exposure(F['xsheet'])
        cache['semantic'].workorder(q,jobset)
        uses=part_uses(q,F,entries,j,cache['semantic'])
    elif set(by)=={'renderrequest','plate','background-plate-catalog'}:
        pi,ci=by['plate'],by['background-plate-catalog']
        key=('catalog',ci)
        if key not in cache:cache[key]=RPV.plate_catalog(m,rec,ci,RPV.Context(c,POLICY))
        cat,inputs=cache[key]
        need(pi in cat and all(inputs[k]==q['inputs'][v]['id'] for k,v in [('motion','movement'),('camera','camera'),('plan','layerplan')]),'foreign/unapproved same-view plate catalog')
        recipe=dict(operation='COPY_OR_ADD_OPAQUE_ALPHA',source=dict(kind='background',plate=pin(rec[pi][1]),catalog=pin(rec[ci][1])))
        uses=plate_uses(q,entries,cat[pi])
    elif set(by)=={'renderrequest','ordinary-auxiliary-recipe','ordinary-auxiliary-paint'}:
        from render import ordinary_auxiliary as OA
        ri,pi=by['ordinary-auxiliary-recipe'],by['ordinary-auxiliary-paint']
        need(set(PC.selected(rec[pi][1]))=={qid,ri},'foreign auxiliary paint source recipe')
        doc,measure,_=OA.paint_proof(c,m,rec,pi)
        need(doc['request']==pin(rec[qid][1]),'foreign auxiliary request')
        recipe=dict(operation='COPY_APPROVED_AUXILIARY_RGBA',source=dict(kind=doc['layer']['kind'],auxiliary_recipe=pin(rec[ri][1]),auxiliary_paint=pin(rec[pi][1]),decoded_bgra_sha256=measure['decoded_bgra_sha256']))
        uses=doc['uses']
        need(all((u['rate'],u['n'],u['layer']) in entries and entries[u['rate'],u['n'],u['layer']]['layer']==doc['layer'] for u in uses),'foreign ordinary auxiliary use')
    else:raise Invalid('exact selected request and approved production source pair required')
    return spec(pin(rec[qid][1]),recipe,uses)

def prepare_recipe(m,root,project,selected,guards=()):
    """Trusted in-process data-only recipe computation, no media writer."""
    from studio import media_authority as MA
    MA.active('raster')
    live,c,rec=stage_scope(m,root,project,selected,guards);qid,q,F=request_scope(live,c,rec,selected)
    s=derive_recipe(live,c,rec,selected,qid,q,F)
    need(selected==[x['id'] for x in s['parents']] or list(selected)==[x['id'] for x in s['parents']],'selected exact parent role order differs')
    CW.snapshot_same(live,c,rec,selected,guards)
    return s

def audit_nrp(m,c,plan_ref,s):
    """Optional exact read-only draft comparison. No effect on recipe or pixels.
    No unregistered reference can supply authority or production ancestry."""
    if plan_ref is None:return None
    from gateset import Ctx
    i=plan_ref['id'];a=m.d['artifacts'].get(i)
    need(a and a['kind']==M.N.KIND and a.get('draft') is True and pin(a)==plan_ref,'stale optional NRP audit reference')
    _,_,_,d=M.current(Ctx(c.root,c.project,m.file(i),m=m,id=i))
    row=d['recipe_roster'].get(s['id'])
    need(row and row['recipe_id']==s['recipe_id'] and exact(row['parents'],s['parents']) and exact(row['recipe'],s['recipe']),'advisory NRP differs from independent source recipe')
    return dict(plan=plan_ref,recipe_id=s['recipe_id'],authority='AUDIT_COMPARISON_ONLY')

def encode_recipe(rec,q,s):
    """Future actual deterministic one-raster lossless encoding. Not called
    except after explicit code-only false and current authorization."""
    r=s['recipe'];z=r['source'];ref=z['cel'] if z['kind']=='part' else z['plate'] if z['kind']=='background' else z['auxiliary_paint']
    b=RPV.stable(rec,ref['id'],P.MAX_PNG)
    a=RPV.decode_image(b,q['size'],'plate' if z['kind']=='background' else 'raster')
    a=M.pixels(r,a,q['size'])
    ok,enc=cv2.imencode('.png',a,[cv2.IMWRITE_PNG_COMPRESSION,3]);need(ok,'PNG encode refused')
    raw=enc.tobytes();need(len(raw)<=P.MAX_PNG,'encoded raster cap exceeded')
    d=RPV.decode_image(raw,q['size'],'raster');need(np.array_equal(d,a),'decoded output pixels differ')
    return raw,dict(id=s['id'],sha256=P.sha(raw),decoded_bgra_sha256=P.sha(d.tobytes()),bytes=len(raw),recipe_id=s['recipe_id'])

def atomic_stage(m,output,relative,raw):
    """Only one fixed relative file in actual coordinator's empty attempt."""
    p=CW.attempt_folder(m,output);rel=Path(relative)
    need(not rel.is_absolute() and rel.parts and all(x not in ('..','.') and not x.startswith('.') for x in rel.parts),'unsafe staged relative path')
    before=p.stat();tmp=Path(tempfile.mkdtemp(prefix='.native-raster-stage-',dir=p.parent))
    try:
        f=tmp/rel;f.parent.mkdir(parents=True,exist_ok=True)
        with f.open('xb') as stream:stream.write(raw);stream.flush();os.fsync(stream.fileno())
        CW.attempt_folder(m,p);after=p.stat()
        need((before.st_dev,before.st_ino)==(after.st_dev,after.st_ino),'attempt changed during staging')
        os.replace(tmp,p)
    finally:
        if tmp.exists():shutil.rmtree(tmp)
    return p/rel

def staged_recipe(m,root,project,selected,guards,output,declared,*,code_only=True,plan_audit_ref=None):
    """One exact source pair per stage. The coordinator must record returned
    recipe_hash in its immutable run receipt, register only declared output
    with same selected+guard pins, then run BSR/RPV independently."""
    need(code_only is False,'code-only mode: no raster materialization')
    from studio import media_authority as MA
    MA.active('raster');MA.require(m,project,'raster',declared)
    p=CW.attempt_folder(m,output);live,c,rec=stage_scope(m,root,project,selected,guards)
    qid,q,F=request_scope(live,c,rec,selected);s=derive_recipe(live,c,rec,selected,qid,q,F)
    need(list(selected)==[x['id'] for x in s['parents']],'selected exact parent role order differs')
    need(isinstance(declared,dict) and {k:declared.get(k) for k in ('id','kind','path')}=={k:s[k] for k in ('id','kind','path')},'declared raster output differs from exact independent source recipe')
    audit=audit_nrp(live,c,plan_audit_ref,s)
    raw,r=encode_recipe(rec,q,s)
    again=CW.snapshot_same(live,c,rec,selected,guards);M.require_execution(False,again,c,qid)
    f=atomic_stage(again,p,s['path'],raw)
    try:
        again=CW.snapshot_same(again,c,rec,selected,guards);M.require_execution(False,again,c,qid)
        if plan_audit_ref is not None:audit_nrp(again,c,plan_audit_ref,s)
        need(f.resolve()==f and f.is_file() and not f.is_symlink() and P.sha(f.read_bytes())==r['sha256'],'staged raster changed')
    except Exception:
        if f.resolve()==f and f.is_file() and not f.is_symlink() and P.sha(f.read_bytes())==r['sha256']:f.unlink()
        raise
    return dict(format=RULES,mode='raster',spec=s,recipe_hash=M.digest(s),receipt=r,selected=[pin(rec[i][1]) for i in selected],
        guards=[pin(rec[i][1]) for i in guards],nrp_audit=audit,authority='ACTUAL_STAGED_BYTES_ONLY_NO_ART_OR_RELEASE_APPROVAL',
        production_eligible=False)

def ledger_recipe(q,F,bindings):
    """Pure exact roster from already independently derived individual raster
    recipes and current pins. Incomplete/ambiguous source coverage is a HOLD,
    never an inferred transparent or a partially built existing ledger."""
    uses=native(q,F);chosen={};seen=set();sources=[]
    for s,a in bindings:
        need(a['kind']=='bloodshot-raster' and a.get('draft') is False and a['id']==s['id'] and a['id'] not in seen,'foreign/draft/duplicate materialized raster')
        need(P.validhex(a['sha256']) and s['recipe_id']==M.digest(s['recipe']),'stale raster source recipe')
        seen.add(a['id']);sources.append(dict(raster=pin(a),recipe_hash=M.digest(s)))
        for u in s['uses']:
            k=(u['rate'],u['n'],u['layer']);need(k in uses and k not in chosen,'foreign/ambiguous raster source for native layer use')
            row=uses[k];e,l,p=row['entry'],row['layer'],row['part'];kind=s['recipe']['source']['kind']
            need(l['kind']==kind,'wrong source for native layer role')
            need(exact(u,dict(rate=e['rate'],n=e['n'],i=e['i'],shot=e['shot'],layer=l['id'],drawn_i=p['drawn_i'] if p else None)),'native raster use differs from request')
            v=dict(id=l['id'],raster=dict(id=a['id'],sha256=a['sha256']))
            if l['kind']=='part':v['drawn_i']=u['drawn_i']
            chosen[k]=v
    missing=[dict(rate=k[0],n=k[1],layer=k[2],kind=uses[k]['layer']['kind']) for k in sorted(set(uses)-set(chosen),key=lambda x:(int(x[0]),x[1],x[2]))]
    if missing:raise PC.Hold(f'{len(missing)} required native raster layer uses missing; first {missing[:4]}; no partial ledger')
    rows={}
    for r,Q in q['rates'].items():
        rows[r]=[]
        for e in Q['frames']:
            x=F['xsheet']['rates'][r]['frames'][e['n']]
            rows[r].append(dict(n=e['n'],i=e['i'],shot=e['shot'],show=x['show'],layers=[chosen[r,e['n'],k] for k in q['layers']]))
    return dict(format=BS.FORMAT,request=q['id'],inputs=q['inputs'],mode='FULL_CANVAS_PREMATTED',rates=rows),sorted(sources,key=lambda x:x['raster']['id'])

def prepare_ledger(m,root,project,selected,guards=()):
    """Actual complete registered raster set only; rederive all exact source
    pairs and compare the actual decoded bytes without generating new media."""
    from studio import media_authority as MA
    MA.active('ledger')
    live,c,rec=stage_scope(m,root,project,selected,guards);qid,q,F=request_scope(live,c,rec,selected)
    # Optical baseline is actor/source evidence only; its actual subsequent
    # prop face/region consumer independently checks prop-layer-scope. The
    # ordinary final ledger cannot omit props simply because legacy LP has
    # no actual whole-prop raster role.
    if project.get('render_mode','bloodshot')=='bloodshot':
        from world import prop_production as PPP
        proof=[i for i in live._all_upstream(qid) if rec[i][1]['kind']==PPP.KIND]
        if proof:
            need(len(proof)==1,'ambiguous current prop physical scope')
            props=RPV.jd(rec,proof[0])['art']
            PC.wait(not props,'ordinary prop-layer-scope requires actual whole-prop raster/independent region consumer; fixed native ledger would omit current props')
    raster_ids=[i for i in selected if rec[i][1]['kind']=='bloodshot-raster']
    need(raster_ids and set(selected)==set(raster_ids)|{qid},'ledger needs exactly request and selected individual raster artifacts')
    bindings=[];specs={};within_stage={}
    from render import raster_source_evidence as NRS
    for i in raster_ids:
        NRS.raster_scope(live,project,i)
        p,a=rec[i];roles=BL.raster_roles(live,a,qid)
        need(set(roles) in ({'renderrequest',PC.CEL_KIND,PC.RETURN_KIND},{'renderrequest','plate','background-plate-catalog'},{'renderrequest','ordinary-auxiliary-recipe','ordinary-auxiliary-paint'}),'legacy sole-request raster cannot supply production ledger')
        parent_ids=[x['id'] for x in a['parents']]
        s=derive_recipe(live,c,rec,parent_ids,qid,q,F,within_stage)
        need(a['id']==s['id'] and [pin(rec[k][1]) for k in parent_ids]==s['parents'],'registered raster does not match exact derived recipe/parent order')
        bindings.append((s,a));specs[i]=s
    # No media byte decode/ledger output for a partial layer plan.
    doc,sources=ledger_recipe(q,F,bindings)
    for i,s in specs.items():
        r=s['recipe'];z=r['source'];src=z['cel'] if z['kind']=='part' else z['plate'] if z['kind']=='background' else z['auxiliary_paint']
        raw=RPV.stable(rec,src['id'],P.MAX_PNG);source=RPV.decode_image(raw,q['size'],'plate' if z['kind']=='background' else 'raster');expected=M.pixels(r,source,q['size'])
        actual=RPV.decode_image(RPV.stable(rec,i,P.MAX_PNG),q['size'],'raster')
        need(np.array_equal(expected,actual),'registered raster pixels differ from exact independently approved source recipe')
    again=CW.snapshot_same(live,c,rec,selected,guards);M.require_execution(False,again,c,qid)
    return doc,sources,live,c,rec,qid

def staged_ledger(m,root,project,selected,guards,output,declared,*,code_only=True):
    """Separate metadata stage only after every individual raster artifact
    has actual current source/pixel proof and no layer roles are missing.
    Runner still independently executes official ledger/RPV gates."""
    need(code_only is False,'code-only mode: no ledger staging')
    from studio import media_authority as MA
    MA.active('ledger');MA.require(m,project,'ledger',declared)
    p=CW.attempt_folder(m,output)
    from studio import role_output as RO
    need(isinstance(declared,dict) and PC.AD.ident(declared.get('id')) and RO.matches(declared,dict(id=declared['id'],kind='bloodshotlayers',path=LEDGER_FILE)),'wrong exact ledger stage declaration')
    doc,sources,live,c,rec,qid=prepare_ledger(m,root,project,selected,guards)
    raw=MW.canon(doc)+b'\n'
    again=CW.snapshot_same(live,c,rec,selected,guards);M.require_execution(False,again,c,qid);f=atomic_stage(again,p,declared['path'],raw)
    try:
        again=CW.snapshot_same(again,c,rec,selected,guards);M.require_execution(False,again,c,qid)
        need(f.resolve()==f and f.is_file() and not f.is_symlink() and P.sha(f.read_bytes())==P.sha(raw),'staged ledger bytes changed')
    except Exception:
        if f.resolve()==f and f.is_file() and not f.is_symlink() and P.sha(f.read_bytes())==P.sha(raw):f.unlink()
        raise
    return dict(format=RULES,mode='ledger',output=dict(id=declared['id'],kind=declared['kind'],path=declared['path'],sha256=P.sha(raw)),
        source_recipes=sources,recipe_hash=M.digest(sources),selected=[pin(rec[i][1]) for i in selected],guards=[pin(rec[i][1]) for i in guards],
        authority='ACTUAL_METADATA_ONLY_RPV_VISUAL_GATES_REQUIRED',production_eligible=False)
