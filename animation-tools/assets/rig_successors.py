"""Actual selected-ancestor C2 -> canonical rig / C3 metadata workers.
No painting, rendering, private keys, or signed decisions made here. Numeric
articulation orders are separate from assembled proof and never clear ART-04.
"""
import copy,math
from pathlib import Path
from assets import design_adoption as DA,c2_package as C2,component_catalog as CC,pack as P
from character import skeleton as SK,articulation as AR,sheet as SH,common as CM
from finish import production_cels as PC,production_cel_worker as CW
from studio.art_terminal_verifier import signed
from motion import worker as W
from studio import role_output as RO
from manifest import Manifest
SKELETON='canonical-skeleton';ORDERS='articulation-work-orders';CATALOG='canonical-asset-catalog';PACK='canonical-asset-pack';RULES='rig-successors-1';ORDER_RULES='articulation-work-orders-1'
MODES=(SKELETON,ORDERS,CATALOG,PACK)
SPEC={SKELETON:('skeleton','skeleton.json'),ORDERS:(ORDERS,'articulation-work-orders.json'),CATALOG:('asset-catalog','asset-catalog.json'),PACK:('asset-pack','asset-pack.json')}
def need(ok,msg):
    if not ok:raise ValueError(msg)
def native(x):
    if isinstance(x,dict):return {k:native(v) for k,v in x.items()}
    if isinstance(x,(list,tuple)):return [native(v) for v in x]
    if hasattr(x,'tolist'):return native(x.tolist())
    return x

def skeleton(S,sheet_pin):
    need(S['fixture'] is False and sheet_pin['kind']=='character-sheet' and W.ishex(sheet_pin['sha256']) and 'approval' in S and not SH.shape_problems(S),'exact approved nonfixture sheet required')
    d=SK.build(S,sheet_pin['sha256'],S['version']);need(all(x['verdict']=='PASS' for x in SK.check_build(d,S,sheet_pin['sha256'])),'canonical measured skeleton geometry refused');return d

def work_orders(S,K,sp,kp,size=(720,900)):
    need(K==skeleton(S,sp) and kp['kind']=='skeleton' and W.ishex(kp['sha256']),'different canonical rig/sheet scope')
    need(type(size) in (tuple,list) and len(size)==2 and all(type(x) is int and 64<=x<=4096 for x in size),'explicit bounded articulation canvas required')
    k=SK.Skeleton(K);items=AR.items(k,size);out=[]
    for x in items:
        findings=SK.check_pose(k,x['pose'])+SK.check_joints(k,x['joints'],x['facing']);fault=[y['rule'] for y in findings if y['verdict']=='FAIL'];review=[y['rule'] for y in findings if y['verdict']=='NEEDS REVIEW']
        out.append(dict(key=x['key'],action=x['action'],view=x['view'],yaw=x['yaw'],pose=native(x['pose']),joints=native(x['joints']),facing=native(x['facing']),camera=native(x['camera']),binding=AR.binding(x,kp['sha256'],sp['sha256']),clock=AR.when(x),pose_faults=fault,pose_reviews=review,solver_problem=x['problem'],requires_independent_assembled_pixels=True))
    need(len(out)==len({x['key'] for x in out}) and {x['action'] for x in out}==set(AR.ACTIONS),'incomplete canonical pose roster')
    return dict(format=ORDER_RULES,authority='NUMERIC_ARTICULATION_WORK_ORDERS_ONLY_NO_VISUAL_OR_POSE_APPROVAL',sheet=sp,skeleton=kp,actor=S['character'],size=list(size),items=out,numeric_fault_items=[x['key'] for x in out if x['pose_faults'] or x['solver_problem']],numeric_review_items=[x['key'] for x in out if x['pose_reviews']],articulation_ready=False,provider_authorized=False,production_release=False)

def catalog_signature(catalog,verdict,trust,ledger=None):
    need('approval' not in catalog and verdict.get('verdict')=='PASS','unsigned exact directional base and current owner approval required')
    hit=[x['catalog_approval'] for x in verdict['evidence'] if 'catalog_approval' in x];need(len(hit)==1,'one detached approved C3 catalog signature required in owner verdict evidence')
    x=hit[0];need(type(x) is dict and x.get('signer')==verdict['by'] and x.get('key_id')==verdict['key_id'] and x.get('event')!=verdict['event'] and P.decision_matches(x,P.approval_facts(catalog)) and not CM.signature_problem(x,'owner',trust,ledger),'invalid detached exact C3 owner signature')
    return dict(catalog,approval=x)

def catalog_from_current(m,c,rec,selected,guards):
    ids=[i for i in selected if rec[i][1]['kind']!='code'];si=DA._role(rec,ids,'character-sheet');ki=DA._role(rec,ids,'skeleton');mi=DA._role(rec,ids,CC.MULTI_KIND)
    need(set(ids)=={si,ki,mi} and len(ids)==3 and all(DA.approved_live(m,i,g) for i,g in ((si,'character-sheet'),(ki,'skeleton'),(mi,'multiview-component-data'))),'current approved C2, skeleton and directional metadata required')
    PC.approved(c,m,[*selected,*guards]);S=DA._read(rec,si);K=DA._read(rec,ki);M=DA._read(rec,mi);sp=PC.pin(rec[si][1]);kp=PC.pin(rec[ki][1]);need(K==skeleton(S,sp) and M['sheet']==sp and M['skeleton']==kp and M['actor']==S['character'],'foreign directional catalog canonical actor/rig')
    raw=M['materialized_base_catalog'];need(P.digest(raw)==M['base_catalog_digest'] and raw['actor']==S['character'] and raw['sheet_sha256']==sp['sha256'] and raw['skeleton_sha256']==kp['sha256'],'base catalog differs from exact approved component materials')
    from assets.design_review_identity import source_owner
    v=source_owner(m,rec[mi][1],'multiview-component-owner','owner-multiview-component-1');return catalog_signature(raw,v,m.trust,m.ledger())

def derive(m,c,rec,selected,guards,mode):
    need(mode in MODES,'unknown rig successor mode');ids=[i for i in selected if rec[i][1]['kind']!='code'];si=DA._role(rec,ids,'character-sheet');need(DA.approved_live(m,si,'character-sheet'),'current independent approved character sheet required');PC.approved(c,m,[*selected,*guards])
    S=DA._read(rec,si);sp=PC.pin(rec[si][1]);need(not rec[si][1]['draft'],'draft character cannot become production rig')
    if mode==SKELETON:
        need(ids==[si],'canonical skeleton only exact selected current approved sheet');return skeleton(S,sp)
    ki=DA._role(rec,ids,'skeleton');K=DA._read(rec,ki);kp=PC.pin(rec[ki][1]);need(DA.approved_live(m,ki,'skeleton') and K==skeleton(S,sp) and {r['id'] for r in rec[ki][1]['parents'] if rec[r['id']][1]['kind']!='code'}=={si},'current canonical rig not exact direct selected sheet')
    if mode==ORDERS:
        need(set(ids)=={si,ki} and len(ids)==2,'exact selected rig and sheet for articulation orders');return work_orders(S,K,sp,kp)
    if mode==CATALOG:return catalog_from_current(m,c,rec,selected,guards)
    ci=DA._role(rec,ids,'asset-catalog');need(set(ids)=={si,ki,ci} and len(ids)==3 and DA.approved_live(m,ci,'catalog'),'actual current canonical approved C3 catalog required')
    ca=rec[ci][1];cids=[r['id'] for r in ca['parents']];cg=[r['id'] for r in ca.get('guard_parents',[])];need(catalog_from_current(m,c,rec,cids,cg)==DA._read(rec,ci),'current actual C3 catalog is not exact owner directional derivation')
    from assets.original_provenance import current_context
    return P.derive(m.root,rec[si][0],rec[ki][0],rec[ci][0],panels_dir=C2.panel_paths(c,si),trust=m.trust,authored=current_context(c,si))

def declaration(mode,id):
    need(mode in MODES and DA.plain(id),'invalid exact rig metadata declaration');kind,path=SPEC[mode];return dict(id=id,kind=kind,path=path)

def stage(m,root,project,selected,guards,output,declared,*,mode,code_only=True):
    if code_only:
        need(output is None,'code-only preview cannot stage');return dict(format=RULES,authority='CODE_ONLY_NO_RIG_STAGE',production_release=False)
    need(RO.matches(declared,declaration(mode,declared.get('id'))),'wrong exact rig successor declaration');p=CW.attempt_folder(m,output);live,c,rec=CW.selected_tree(m,root,project,selected,guards);d=derive(live,c,rec,selected,guards,mode);CW.snapshot_same(live,c,rec,selected,guards);raw=W.canon(d)+b'\n';W.atomic_output(p,{declared['path']:raw});f=p/declared['path']
    try:CW.snapshot_same(live,c,rec,selected,guards);need(W.sha(f.read_bytes())==W.sha(raw),'rig successor bytes changed')
    except Exception:
        if f.is_file() and not f.is_symlink() and W.sha(f.read_bytes())==W.sha(raw):f.unlink()
        raise
    return dict(format=RULES,mode=mode,output=dict(declared,sha256=W.sha(raw)),selected=[PC.pin(rec[i][1]) for i in selected],guards=[PC.pin(rec[i][1]) for i in guards],provider_authorized=False,production_release=False)

def order_gate(c):
    a=c.m.d['artifacts'][c.id]
    def row(v,msg):return [dict(rule='AWO-01',verdict=v,entity=c.id,shot='all',unit='item',units=[c.id] if v=='PASS' else [],missing_units=[] if v=='PASS' else [c.id],observed=msg,expected='exact canonical numeric articulation work roster only; never assembled or visually approved',evidence=dict(kind='measured',source='current approved C2 and exact canonical skeleton plus independently replayed generic pose roster',checker='assets/rig_successors.py',checker_version=ORDER_RULES,artifact=c.id,version=a['version'],fingerprint=a['fp'],sha256=a['sha256']))]
    try:
        m=Manifest(c.m.path,project=c.m.project,trust=c.m.trust);full=PC.exact(m,c,c.id);a=full[c.id][1];rec={i:x for i,x in full.items() if i!=c.id};s=[r['id'] for r in a['parents']];g=[r['id'] for r in a.get('guard_parents',[])];need(a['kind']==ORDERS and not a['draft'] and derive(m,c,rec,s,g,ORDERS)==W.exact_json(c.file.read_bytes(),'articulation numeric order'),'incorrect or incomplete exact articulation roster');need(PC.exact(Manifest(m.path,project=m.project,trust=m.trust),c,c.id)==full,'articulation inputs changed');return row('PASS','exact numeric work order roster, not visual or pose approval; all faults/reviews explicit')
    except (Exception,SystemExit):return row('FAIL','invalid canonical rig or incomplete numeric articulation order')
REGISTRY=[dict(id='AWO-01',family='articulation-work-orders',purpose='exact complete native generic pose and camera roster from current approved character rig',applies_to=['studio'],inputs=['character-sheet','skeleton',ORDERS],unit='item',tolerance='exact canonical pose schedule/geometry',tolerance_source='existing generic AR.items native rig limits',department='character',severity='blocking',checker='assets/rig_successors.py:order_gate',controls=['f_rig_successors:test_complete_roster'],faults=['f_rig_successors:test_wrong_rig'])]
