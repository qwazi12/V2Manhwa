"""Canonical unsigned C2 metadata package, referencing immutable typed views.
No media copies and no owner signature. The future actual signed design-set and
model-sheet get registered separately; their exact immutable output paths/hash
must be bound before an actual character-sheet can be signed.
"""
import copy
from pathlib import Path
from assets import design_adoption as DA,design_view_materialization as VM
from finish import production_cels as PC,production_cel_worker as CW
from motion import worker as W
from studio import role_output as RO
from manifest import Manifest
KIND='c2-unsigned-package';RULES='c2-unsigned-package-1';PATH_SCOPE='registered-project-root'
def need(ok,msg):
    if not ok:raise ValueError(msg)

from assets.design_paths import root_path,resolve

def recipe(R,root,refs):
    need(R.get('format')==DA.RECIPE and R['holds']==[] and R['art_approved'] is False and R['production_release'] is False,'current unheld candidate design recipe only')
    D=copy.deepcopy(R['design_set']);M=copy.deepcopy(R['model_sheet']);S=copy.deepcopy(R['character_sheet'])
    need('approval' not in D and 'approval' not in S,'unsigned C2 templates only')
    by={b['file']:b for b in R['bindings']};need(len(by)==len(R['bindings']),'duplicate original view roles')
    need(type(refs) is list and len(refs)==len(by),'exact complete materialized view roster, including feet, required')
    bindings={}
    for r in refs:
        need(type(r) is dict and set(r)=={'role','pin','path','raw','job'} and r['pin']['kind']==VM.KIND,'actual typed derived C2 view record required')
        basename=Path(r['path']).name;b=by.get(basename);need(b is not None and r['raw']==b['raw'] and r['pin']['sha256']==b['raw']['sha256'] and r['role']==b['role'] and r['job']==b['job'] and basename not in bindings,'wrong derived C2 view role/hash')
        resolve(root,r['path']);bindings[basename]=r
    need(set(bindings)==set(by) and len({r['pin']['id'] for r in refs})==len(refs) and len({r['path'] for r in refs})==len(refs),'missing or aliased typed views')
    for a in D['assets']+S['hands']:
        r=bindings[a['file']];need(a['sha256']==r['pin']['sha256'],'template artwork hash differs');a['file']=r['path']
    D['path_scope']=PATH_SCOPE;S['path_scope']=PATH_SCOPE
    # No future file path or hash is supplied until an actual design/model
    # appears on record. This is not a character-sheet artifact yet.
    del S['design_set'];del S['model_sheet']
    return dict(format=RULES,authority='UNSIGNED_C2_METADATA_TEMPLATES_NO_APPROVAL',actor=R['actor'],state=R['state'],canonical_entity=R['canonical_entity'],path_scope=PATH_SCOPE,design_set=D,model_sheet=M,character_sheet_template=S,views=sorted(refs,key=lambda r:r['role']),pending_metadata_refs=['design_set','model_sheet'],art_approved=False,production_release=False)

def bind_sheet(package,root,design,model):
    """Pure bind from exact metadata pins/paths, not signature or actual approval.
    Caller must independently verify materialized document and owner later.
    """
    need(package.get('format')==RULES and package.get('art_approved') is False and set(package.get('pending_metadata_refs',[]))=={'design_set','model_sheet'},'not unsigned C2 template')
    S=copy.deepcopy(package['character_sheet_template'])
    for key,r in [('design_set',design),('model_sheet',model)]:
        need(type(r) is dict and set(r)=={'path','sha256'} and W.ishex(r['sha256']),'exact metadata path/hash required');resolve(root,r['path']);S[key]=dict(file=r['path'],sha256=r['sha256'])
    need('approval' not in S,'unsigned sheet only');return S

def derive(m,c,rec,selected,guards):
    data=[i for i in selected if rec[i][1]['kind']!='code'];ri=DA._role(rec,data,DA.RECIPE_KIND);R=DA._read(rec,ri);views=[i for i in data if rec[i][1]['kind']==VM.KIND]
    need(set(data)=={ri,*views} and len(data)==1+len(views) and DA.approved_live(m,ri,'design-recipe'),'exact selected C2 recipe and all views required')
    PC.approved(c,m,[*selected,*guards]);refs=[]
    for i in views:
        p,a=rec[i];need(not a['draft'] and DA.approved_live(m,i,'view-materialized'),'missing current typed derived view witness')
        selected_view={x['id'] for x in a['parents'] if rec[x['id']][1]['kind']!='code'};raw=[j for j in selected_view if rec[j][1]['kind']==('historical-character-asset-candidate' if R.get('job_set',{}).get('kind')=='historical-character-readoption-jobs' else 'design-art-raw')];need(len(raw)==1 and selected_view=={ri,raw[0]},'view has foreign or guard-only candidate/recipe lineage')
        h=PC.pin(rec[raw[0]][1]);b=VM.binding(R,p.name,h);need(p.read_bytes()==rec[raw[0]][0].read_bytes() and a['sha256']==h['sha256'],'view bytes differ from original candidate')
        refs.append(dict(role=b['role'],job=b['job'],raw=h,pin=PC.pin(a),path=root_path(m.root,p)))
    d=recipe(R,m.root,refs);d['recipe']=PC.pin(rec[ri][1]);return d

def stage(m,root,project,selected,guards,output,declared,*,code_only=True):
    if code_only:
        need(output is None,'code-only preview cannot stage');return dict(format=RULES,authority='CODE_ONLY_NO_METADATA_STAGE',art_approved=False,production_release=False)
    need(RO.matches(declared,dict(id=declared['id'],kind=KIND,path='c2-unsigned-package.json')) and DA.plain(declared['id']),'wrong exact C2 unsigned package declaration')
    p=CW.attempt_folder(m,output);live,c,rec=CW.selected_tree(m,root,project,selected,guards);d=derive(live,c,rec,selected,guards);CW.snapshot_same(live,c,rec,selected,guards);raw=W.canon(d)+b'\n';W.atomic_output(p,{declared['path']:raw});f=p/declared['path']
    try:CW.snapshot_same(live,c,rec,selected,guards);need(W.sha(f.read_bytes())==W.sha(raw),'C2 package bytes changed')
    except Exception:
        if f.is_file() and not f.is_symlink() and W.sha(f.read_bytes())==W.sha(raw):f.unlink()
        raise
    return dict(format=RULES,output=dict(declared,sha256=W.sha(raw)),selected=[PC.pin(rec[i][1]) for i in selected],guards=[PC.pin(rec[i][1]) for i in guards],art_approved=False,production_release=False)

def gate(c):
    a=c.m.d['artifacts'][c.id]
    def row(v,msg):return [dict(rule='C2P-01',verdict=v,entity=c.id,shot='all',unit='item',units=[c.id] if v=='PASS' else [],missing_units=[] if v=='PASS' else [c.id],observed=msg,expected='exact unsigned C2 templates and complete current typed view references; metadata only',evidence=dict(kind='measured',source='current registered materialized C2 views and independent recipe',checker='assets/c2_package.py',checker_version=RULES,artifact=c.id,version=a['version'],fingerprint=a['fp'],sha256=a['sha256']))]
    try:
        m=Manifest(c.m.path,project=c.m.project,trust=c.m.trust);full=PC.exact(m,c,c.id);a=full[c.id][1];rec={i:x for i,x in full.items() if i!=c.id};s=[r['id'] for r in a['parents']];g=[r['id'] for r in a.get('guard_parents',[])];need(a['kind']==KIND and not a['draft'] and derive(m,c,rec,s,g)==W.exact_json(c.file.read_bytes(),'unsigned C2 metadata package'),'wrong current unsigned C2 package')
        need(PC.exact(Manifest(m.path,project=m.project,trust=m.trust),c,c.id)==full,'current C2 scope stale')
        return row('PASS','exact root-bound metadata templates only; actual metadata files and owner signature required later')
    except (Exception,SystemExit):return row('FAIL','invalid typed materialized view roster, current scope or unsigned package')
REGISTRY=[dict(id='C2P-01',family='design-package',purpose='exact unsigned metadata with root-scoped typed view paths',applies_to=['studio'],inputs=[DA.RECIPE_KIND,VM.KIND,KIND],unit='item',tolerance='exact bytes, role, path scope and lineage',tolerance_source='independent observed recipe and typed derived view proof',department='assets',severity='blocking',checker='assets/c2_package.py:gate',controls=['f_c2_package:test_exact_package'],faults=['f_c2_package:test_invalid_path_or_role'])]

def verify_sheet_scope(c,m,rec,sheet_id,S,D):
    """Exact selected root-scoped signed C2 geometry package, not an approval.
    Local legacy sheets never use this path. All current view IDs are pinned
    independently; no source path guessed from matching basename."""
    from assets.design_paths import SCOPE
    need(S.get('path_scope')==D.get('path_scope')==SCOPE,'inconsistent root-scoped C2 records')
    selected=m._upstream(sheet_id);direct={x['id'] for x in rec[sheet_id][1]['parents']};pp=[i for i in direct if rec[i][1]['kind']==KIND]
    need(len(pp)==1 and DA.approved_live(m,pp[0],'c2-package'),'missing current direct unsigned C2 package proof')
    P=DA._read(rec,pp[0]);need(P['recipe']['id'] in direct and DA.approved_live(m,P['recipe']['id'],'design-recipe'),'missing exact direct independently reviewed recipe');PC.approved(c,m,pp)
    need({k:v for k,v in D.items() if k!='approval'}==P['design_set'],'root-scoped signed D differs from unsigned deterministic package')
    from assets import c2_metadata as CM
    metadata={}
    for key,kind in (('design_set',CM.DESIGN),('model_sheet',CM.MODEL)):
        r=S[key];p=resolve(m.root,r['file']);h=[i for i in direct if rec[i][0]==p and rec[i][1]['kind']==kind and rec[i][1]['sha256']==r['sha256']];need(len(h)==1 and DA.approved_live(m,h[0],'c2-metadata'),'metadata path/hash not exact directly selected typed current artifact');doc=W.exact_json(p.read_bytes(),'exact C2 metadata file');need(doc==D if key=='design_set' else doc==P['model_sheet'],'C2 metadata differs from actual package');metadata[key]=h[0]
    want=bind_sheet(P,m.root,dict(path=S['design_set']['file'],sha256=S['design_set']['sha256']),dict(path=S['model_sheet']['file'],sha256=S['model_sheet']['sha256']))
    need({k:v for k,v in S.items() if k!='approval'}==want,'root-scoped sheet differs from deterministic package')
    si=[i for i in direct if rec[i][1]['kind']==CM.SHEET];xi=[i for i in direct if rec[i][1]['kind']==CM.SIG];need(len(si)==len(xi)==1 and DA.approved_live(m,si[0],'c2-metadata') and DA.approved_live(m,xi[0],'c2-sheet-signature') and DA._read(rec,si[0])==want,'missing exact current unsigned sheet and derived actual owner signature')
    X=DA._read(rec,xi[0]);need(X['package']==PC.pin(rec[pp[0]][1]) and X['unsigned_sheet']==PC.pin(rec[si[0]][1]) and X['design_set']==PC.pin(rec[metadata['design_set']][1]) and X['model_sheet']==PC.pin(rec[metadata['model_sheet']][1]) and X['owner_signature']==S.get('approval'),'owner signature evidence differs from actual signed sheet')
    from studio.art_terminal_verifier import signed
    v=signed(m,rec[si[0]][1],CM.OWNER_S,CM.OWNER_S_RULE,'owner');need(X['owner_verdict_sha256']==W.sha(W.canon(v)) and CM.detached(want,D,v,m.trust,m.ledger())==S.get('approval'),'current owner signature no longer matches exact signed sheet')
    PC.approved(c,m,[*metadata.values(),*si,*xi])
    for r in P['views']:
        i=r['pin']['id'];need(i in selected and rec[i][0]==resolve(m.root,r['path']) and PC.pin(rec[i][1])==r['pin'] and DA.approved_live(m,i,'view-materialized'),'root-scoped view missing current selected typed artifact witness')
    return P

def panel_paths(c,sheet_id):
    """Legacy adjacent panel directory, or exact authorized root-scope crop map.
    Never scan unrelated project storage. Original authored text has no panels.
    """
    from assets.design_paths import SCOPE,scoped_base
    m=Manifest(c.m.path,project=c.m.project,trust=c.m.trust);rec=PC.exact(m,c,sheet_id);sp=rec[sheet_id][0];S=W.exact_json(sp.read_bytes(),'C2 sheet')
    if S.get('path_scope')!=SCOPE:
        p=sp.parent/'panels';return p if p.is_dir() else None
    base=scoped_base(S,sp.parent,m.root);D=W.exact_json(resolve(base,S['design_set']['file']).read_bytes(),'C2 design set');verify_sheet_scope(c,m,rec,sheet_id,S,D)
    citations=[v for x in D['assets']+S['hands']+S['uneven'] for v in x.get('sources',[])];scope=m._upstream(sheet_id);roots=[i for i in scope if rec[i][1]['kind']=='chapter-source-record']
    if not citations:
        need(not roots and all(x.get('authored') for x in D['assets']+S['hands']),'root-scoped chapter C2 missing real panel citations');return None
    need(len(roots)==1 and DA.approved_live(m,roots[0],'source-context'),'current chapter source authority missing or ambiguous')
    paths={}
    for v in citations:
        hits=[rec[i][0] for i in m._upstream(roots[0]) if i in rec and rec[i][1]['kind'] in ('panel','data') and rec[i][1]['sha256']==v['sha256']]
        need(len(hits)==1,'authorized source crop missing or ambiguous')
        p=hits[0];need(not p.is_symlink() and W.sha(p.read_bytes())==v['sha256'],'authorized panel bytes changed')
        old=paths.setdefault(v['panel'],p);need(old==p,'panel id maps to multiple authorized crop paths')
    return paths
