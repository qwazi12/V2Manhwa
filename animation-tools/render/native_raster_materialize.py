"""Native raster materialization intent and future guarded memory worker.

No file writes, renderer/provider invocation, new approval, or release. The
production raster's selected parents remain precisely renderrequest + approved
source pair (RPV). A diagnostic work roster is never promoted or a release
ancestor. All missing layers block a full ledger. Actual encoding is reachable
only via the exact current registered plan and independently permitted render
request with explicit code_only=False.
"""
import sys
from pathlib import Path
import numpy as np
import cv2
ROOT=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(ROOT),str(ROOT/'render'),str(ROOT/'studio')]
from manifest import Manifest
from render import native_raster_plan as N,raster_provenance as RPV,proof_on_record as P,request as RQ,bloodshot_scene as BS
from finish import production_cels as PC
RULES='native-raster-materialization-1'
MAX_TOTAL=512*1024*1024
class Invalid(ValueError):pass
def need(ok,msg):
    if not ok:raise Invalid(msg)
def digest(o):return PC.digest(o)
def exact(a,b):return P.exact(a,b)
def fields(d,names):need(isinstance(d,dict) and set(d)==set(names.split()),'unexpected or missing materialization fields')

def recipe_parents(qref,recipe):
    fields(recipe,'operation source');s=recipe['source']
    if recipe['operation']=='COPY_FULL_CANVAS_RGBA':
        fields(s,'kind cel return_set job decoded_bgra_sha256')
        need(s['kind']=='part' and s['cel']['kind']==PC.CEL_KIND and s['return_set']['kind']==PC.RETURN_KIND and P.validhex(s['job']) and P.validhex(s['decoded_bgra_sha256']),'invalid approved cel source pair')
        ps=[qref,s['cel'],s['return_set']]
    elif recipe['operation']=='COPY_OR_ADD_OPAQUE_ALPHA':
        fields(s,'kind plate catalog');need(s['kind']=='background' and s['plate']['kind']=='plate' and s['catalog']['kind']=='background-plate-catalog','invalid exact plate source pair')
        ps=[qref,s['plate'],s['catalog']]
    elif recipe['operation']=='COPY_APPROVED_AUXILIARY_RGBA':
        fields(s,'kind auxiliary_recipe auxiliary_paint decoded_bgra_sha256')
        need(s['kind'] in ('shadow','set','effects') and s['auxiliary_recipe']['kind']=='ordinary-auxiliary-recipe' and s['auxiliary_paint']['kind']=='ordinary-auxiliary-paint' and P.validhex(s['decoded_bgra_sha256']),'invalid independently approved auxiliary source pair')
        ps=[qref,s['auxiliary_recipe'],s['auxiliary_paint']]
    else:raise Invalid('unsupported materialization; no fallback')
    need(ps[0]['kind']=='renderrequest' and len({x['id'] for x in ps})==3,'duplicate/foreign source role')
    for x in ps:
        fields(x,'id kind version fp sha256');need(type(x['version']) is int and x['version']>0 and P.validhex(x['fp']) and P.validhex(x['sha256']),'unbound source pin')
    return ps

def intend(plan,q,qref,plan_ref):
    """Pure intended registration/ledger mapping; no success or encoded hash.
    Any blocked layer is retained with exact reason, never a transparent blank.
    Tests may use hypothetical source pins; no live standing inferred."""
    need(plan['format']==N.KIND+'-1' and plan['version']==N.RULES and plan['request']==q['id'] and plan['size']==q['size'] and plan['production_eligible'] is False,'wrong exact native raster work roster')
    need(plan_ref['kind']==N.KIND and qref['kind']=='renderrequest','wrong registered recipe origins')
    need(set(plan['rates'])==set(q['rates']),'foreign rate roster')
    recipes={};rows={};blocked=[];used=set();total=0
    for r,Q in sorted(q['rates'].items(),key=lambda x:int(x[0])):
        rate_rows=plan['rates'][r];need(len(rate_rows)==Q['frames_n']==len(Q['frames']),'wrong frame count');rows[r]=[]
        for e,x in zip(Q['frames'],rate_rows):
            need(all(x[k]==e[k] for k in ('n','i','shot')) and type(x['n']) is int and type(x['i']) is int,'native use mismatch')
            need([u['id'] for u in x['layers']]==q['layers'] and set(x['order'])==set(q['layers']) and len(x['order'])==len(q['layers']),'missing/foreign layer order')
            layers=[]
            for u in x['layers']:
                total+=1
                if u['status']=='BLOCKED':
                    need(u['materialization'] is None and u['source'] is None and isinstance(u['reason'],str) and u['reason'],'blocked layer supplied bogus raster')
                    blocked.append(dict(rate=r,n=x['n'],i=x['i'],shot=x['shot'],id=u['id'],reason=u['reason']))
                    layers.append(dict(id=u['id'],drawn_i=u['drawn_i'],raster=None,status='BLOCKED'));continue
                need(u['status']=='SOURCE_IDENTIFIED' and u['source']==u['materialization']['source'],'unsupported/contradictory source')
                recipe=u['materialization'];mid=digest(recipe);need(u['materialization_id']==mid and exact(plan['materializations'][mid],recipe),'stale recipe hash')
                need((u['kind']=='part' and recipe['operation']=='COPY_FULL_CANVAS_RGBA') or (u['kind']=='background' and recipe['operation']=='COPY_OR_ADD_OPAQUE_ALPHA'),'recipe cannot supply another role')
                parents=recipe_parents(qref,recipe);rid='native-raster-'+digest(dict(request=qref,recipe=recipe))
                spec=dict(id=rid,kind='bloodshot-raster',relative_path='rasters/'+rid+'.png',parents=parents,recipe_id=mid,recipe=recipe)
                if rid in recipes:need(exact(recipes[rid],spec),'materialization identity collision')
                recipes[rid]=spec;used.add(mid)
                layers.append(dict(id=u['id'],drawn_i=u['drawn_i'],raster=rid,status='INTENDED_NOT_MATERIALIZED'))
            rows[r].append(dict(n=x['n'],i=x['i'],shot=x['shot'],show=x['show'],layers=layers))
    need(set(plan['materializations'])==used and total==plan['uses_n'] and len(blocked)==plan['blocked_uses'],'unused source or incomplete blocked coverage')
    return dict(format='native-raster-materialization-intent-1',version=RULES,plan=plan_ref,request=qref,request_identity=q['id'],size=q['size'],
        recipe_roster=recipes,rates=rows,blocked=blocked,total_uses=total,complete_source_roster=not blocked,
        raster_execution_verified=False,production_eligible=False,authority='INTENDED_REGISTRATION_ONLY_NO_MEDIA')

def pixels(recipe,source,size):
    """Pure numeric pixel derivation: BGRA from explicitly approved BGRA cel,
    or same-view opaque BGR plate plus alpha. No resizing/filter/paint."""
    operation=recipe['operation'];s=recipe['source']
    if operation in ('COPY_FULL_CANVAS_RGBA','COPY_APPROVED_AUXILIARY_RGBA'):
        a=RPV.canvas(source,size)
        need(P.sha(a.tobytes())==s['decoded_bgra_sha256'],'decoded approved cel mismatch')
    elif operation=='COPY_OR_ADD_OPAQUE_ALPHA':
        a=RPV.canvas(source,size,plate=True)
        need(np.all(a[:,:,3]==255),'approved background not opaque')
    else:raise Invalid('unsupported materialization operation')
    return np.ascontiguousarray(a.copy())

def ledger_from_encoded(intent,q,receipts):
    """Pure exact ledger mapping after future deterministic actual encoding.
    Mere receipt list is not a verified raster artifact or approval. No ledger
    at all when any required role is blocked, omitted or ambiguous."""
    need(intent['complete_source_roster'] is True and not intent['blocked'],'missing native raster roles; no partial ledger')
    need(set(receipts)==set(intent['recipe_roster']),'missing/foreign raster materialization receipt')
    for i,v in receipts.items():
        fields(v,'id sha256 decoded_bgra_sha256 bytes width height recipe_id')
        spec=intent['recipe_roster'][i]
        need(v['id']==i and P.validhex(v['sha256']) and P.validhex(v['decoded_bgra_sha256']) and type(v['bytes']) is int and v['bytes']>0 and [v['width'],v['height']]==q['size'] and v['recipe_id']==spec['recipe_id'],'invalid exact raster receipt')
        if spec['recipe']['operation']=='COPY_FULL_CANVAS_RGBA':
            need(v['decoded_bgra_sha256']==spec['recipe']['source']['decoded_bgra_sha256'],'materialized cel differs from exact approved source')
    rows={}
    for r,rr in intent['rates'].items():
        rows[r]=[]
        for x in rr:
            layer=[]
            for u in x['layers']:
                rid=u['raster'];need(u['status']=='INTENDED_NOT_MATERIALIZED' and rid in receipts,'unmaterialized layer')
                z=dict(id=u['id'],raster=dict(id=rid,sha256=receipts[rid]['sha256']))
                if u['drawn_i'] is not None or intent['recipe_roster'][rid]['recipe']['source']['kind']=='part':z['drawn_i']=u['drawn_i']
                layer.append(z)
            rows[r].append(dict(n=x['n'],i=x['i'],shot=x['shot'],show=x['show'],layers=layer))
    # This is *intended* bytes for existing ledger schema. It must be separately
    # registered with exact output parents and pass actual BSR/BSL/RPV and
    # independent visual review before any production use.
    return dict(format=BS.FORMAT,request=q['id'],inputs=q['inputs'],mode='FULL_CANVAS_PREMATTED',rates=rows)

def current(c):
    """Fresh exact registered plan+request; all selected and guarded ancestry."""
    m=Manifest(c.m.path,project=c.m.project,trust=c.m.trust);rec=RPV.closure(m,c.id,c.project,c.root);a=rec[c.id][1]
    need(a['kind']==N.KIND and a.get('draft') is True,'expected registered draft work plan')
    plan=N.registered(c);need(exact(plan,RPV.jd(rec,c.id)),'native raster plan differs from exact live derivation')
    qids=[x['id'] for x in a['parents'] if rec[x['id']][1]['kind']=='renderrequest'];need(len(qids)==1,'exact current selected request missing')
    i=qids[0];q=RPV.jd(rec,i);d=intend(plan,q,RPV.pin(rec[i][1]),RPV.pin(a))
    return m,rec,q,d

def prepare(c):
    """Read-only intended registration manifest; no decode or encode worker."""
    _,_,_,d=current(c);return d

def require_execution(code_only,m,c,qid):
    """Hard explicit switch, no implicit truthiness or diagnostic permission."""
    need(code_only is False,'code-only or missing explicit execution permission')
    from policy import POLICY
    need(not RQ.permitted(m,POLICY,qid),'actual current signed owner render request/source permission not standing')
    from gateset import Ctx
    PC.approved(Ctx(c.root,c.project,m.file(qid),m=m,id=qid),m,[qid])

def materialize_memory(c,*,code_only=True):
    """Future authorized actual memory-only worker. NO writers, no automatic
    execution. Explicit false alone is not owner approval. Refuses incomplete
    roles before decode/encoding. Caller must register returned byte buffers
    separately with exact intended parents, never use this as visual proof."""
    need(code_only is False,'code-only mode: no materialization')
    from studio import media_authority as MA
    MA.active('raster','ledger')
    m,rec,q,d=current(c);qid=d['request']['id'];require_execution(code_only,m,c,qid)
    need(d['complete_source_roster'] and not d['blocked'],'missing native layer source(s); refusing partial materialization')
    W,H=q['size'];need(len(d['recipe_roster'])*W*H*4<=MAX_TOTAL,'bounded decoded memory; use separate approved scopes, never truncate')
    out={};receipts={};source_ids=set();total=0
    from policy import POLICY
    for rid,v in sorted(d['recipe_roster'].items()):
        # selected source pair is the current plan's independently verified
        # lineage, not a caller path/alias or recipe's own authority.
        recipe=v['recipe'];s=recipe['source']
        for ref in v['parents']:
            i=ref['id'];need(ref==RPV.pin(rec[i][1]) and not rec[i][1].get('draft'),'stale/draft selected source')
            need(not RQ._approved(m,POLICY,'materialization source',i),'selected source no longer approved');source_ids.add(i)
        src=s['cel'] if s['kind']=='part' else s['plate']
        b=RPV.stable(rec,src['id'],P.MAX_PNG);a=RPV.decode_image(b,q['size'],'raster' if s['kind']=='part' else 'plate')
        a=pixels(recipe,a,q['size'])
        ok,encoded=cv2.imencode('.png',a,[cv2.IMWRITE_PNG_COMPRESSION,3]);need(ok,'PNG encoding refused')
        raw=encoded.tobytes();need(len(raw)<=P.MAX_PNG,'PNG exceeds exact raster cap')
        decoded=RPV.decode_image(raw,q['size'],'raster');need(np.array_equal(decoded,a),'encoded output differs from exact deterministic pixels')
        total+=len(raw);need(total<=MAX_TOTAL,'encoded memory budget exceeded')
        out[rid]=raw;receipts[rid]=dict(id=rid,sha256=P.sha(raw),decoded_bgra_sha256=P.sha(decoded.tobytes()),bytes=len(raw),width=W,height=H,recipe_id=v['recipe_id'])
    again=Manifest(m.path,project=m.project,trust=m.trust);need(RPV.closure(again,c.id,c.project,c.root)==rec,'source changed during materialization')
    require_execution(False,again,c,qid)
    need(all(not RQ._approved(again,POLICY,'materialization source',i) for i in source_ids),'source approval changed during materialization')
    ledger=ledger_from_encoded(d,q,receipts)
    report=dict(format=RULES,authority='ACTUAL_MEMORY_BYTES_ONLY_NOT_VISUAL_OR_RELEASE_APPROVAL',intent_sha256=digest(d),receipt_roster=receipts,
        intended_ledger_sha256=digest(ledger),production_eligible=False,raster_gate_verified=False)
    return out,ledger,report
