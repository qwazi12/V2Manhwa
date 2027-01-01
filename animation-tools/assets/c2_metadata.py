"""Actual derived C2 metadata stages, without access to any private key.
The owner signs exact unsigned design and unsigned sheet verdicts through the
existing studio signer. Sheet verdict evidence must contain an actual detached
character-sheet signature, itself verified against the same enrolled owner.
This keeps approvals out of the original-source roster and avoids any fake
signature or mutation of earlier immutable stage artifacts.
"""
import copy
from pathlib import Path
from assets import c2_package as P,design_adoption as DA
from character import sheet as SH,common as CM
from design import provenance as PV
from finish import production_cels as PC,production_cel_worker as CW
from assets.design_review_identity import source_owner
from motion import worker as W
from studio import role_output as RO
from manifest import Manifest
RULES='c2-metadata-1';SIG_RULES='c2-sheet-signature-1';OWNER_D='c2-design-owner';OWNER_D_RULE='owner-c2-design-1';OWNER_S='c2-sheet-owner';OWNER_S_RULE='owner-c2-sheet-1'
DRAFT='c2-design-draft';DESIGN='c2-design-set';MODEL='c2-model-sheet';SHEET='c2-sheet-unsigned';SIG='c2-sheet-signature';FINAL='character-sheet';FINAL_MODE='c2-sheet-approved'
NAMES={DRAFT:'design-set-draft.json',DESIGN:'design-set.json',MODEL:'model-sheet.json',SHEET:'character-sheet-unsigned.json',SIG:'character-sheet-signature.json',FINAL:'character-sheet.json'}
MODES=tuple([DRAFT,DESIGN,MODEL,SHEET,SIG,FINAL_MODE]);KINDS=tuple(NAMES)
def need(ok,msg):
    if not ok:raise ValueError(msg)

def owner_design(draft,verdict):
    # verdict is already independently verified in actual derive(). This pure
    # function builds PV's legacy content roster, NOT a cryptographic approval.
    need('approval' not in draft and verdict.get('verdict')=='PASS' and verdict.get('by') and verdict.get('time'),'current verified owner design decision required')
    d=copy.deepcopy(draft);d['approval']=dict(assets=[dict(asset=a['id'],sha256=a['sha256']) for a in d['assets']],set_sha256=PV.digest(d),by=verdict['by'],at=verdict['time'])
    return d

def detached(sheet,D,verdict,trust,ledger=None):
    need('approval' not in sheet and verdict.get('verdict')=='PASS','unsigned sheet and current owner verdict required')
    hits=[e['sheet_approval'] for e in verdict['evidence'] if 'sheet_approval' in e];need(len(hits)==1,'owner verdict needs exactly one detached actual sheet signature')
    x=hits[0];need(type(x) is dict and x.get('signer')==verdict['by'] and x.get('key_id')==verdict['key_id'] and x.get('event')!=verdict['event'] and all(x.get(k)==v for k,v in SH.approval_facts(sheet).items()),'detached sheet signature is not exact current owner sheet decision')
    need(not CM.signature_problem(x,'owner',trust,ledger),'invalid detached enrolled owner sheet signature')
    need(SH.approval_state(dict(sheet,approval=x),D,trust)[0]=='approved','detached signature not valid for exact sheet/design bytes')
    return x

def declaration(mode,id):
    need(mode in MODES and DA.plain(id),'wrong C2 metadata mode/id');kind=FINAL if mode==FINAL_MODE else mode
    return dict(id=id,kind=kind,path=NAMES[kind])

def derive(m,c,rec,selected,guards,mode):
    need(mode in MODES,'unsupported C2 metadata mode');ids=[i for i in selected if rec[i][1]['kind']!='code'];p=DA._role(rec,ids,P.KIND);pack=DA._read(rec,p)
    need(pack['format']==P.RULES and not pack['art_approved'] and DA.approved_live(m,p,'c2-package'),'current exact unsigned C2 package required')
    PC.approved(c,m,[*selected,*guards]);roles={p};kind=FINAL if mode==FINAL_MODE else mode
    def one(k):
        i=DA._role(rec,ids,k);roles.add(i);need(not rec[i][1]['draft'],'draft registry artifact refused')
        return i,DA._read(rec,i)
    def same(i,k):need(DA.approved_live(m,i,'c2-metadata'),'current derived C2 metadata witness missing: '+k)
    def exact_parent(i,parent):need(parent in {x['id'] for x in rec[i][1]['parents']},'C2 metadata belongs to different direct package')
    if kind==DRAFT:d=pack['design_set'];need('approval' not in d,'unexpected prior design approval')
    elif kind==MODEL:d=pack['model_sheet']
    elif kind==DESIGN:
        di,du=one(DRAFT);same(di,DRAFT);exact_parent(di,p);need(du==pack['design_set'],'unsigned D differs from canonical package')
        v=source_owner(m,rec[di][1],OWNER_D,OWNER_D_RULE);d=owner_design(du,v)
    else:
        di,D=one(DESIGN);mi,M=one(MODEL);same(di,DESIGN);same(mi,MODEL);exact_parent(di,p);exact_parent(mi,p)
        need({k:v for k,v in D.items() if k!='approval'}==pack['design_set'] and type(D.get('approval')) is dict and M==pack['model_sheet'],'actual derived D/M does not match exact package')
        unsigned=P.bind_sheet(pack,m.root,dict(path=P.root_path(m.root,rec[di][0]),sha256=rec[di][1]['sha256']),dict(path=P.root_path(m.root,rec[mi][0]),sha256=rec[mi][1]['sha256']))
        need(not SH.shape_problems(unsigned),'canonical unsigned S structure invalid')
        if kind==SHEET:d=unsigned
        else:
            si,S=one(SHEET);same(si,SHEET);exact_parent(si,p);need(S==unsigned,'current unsigned sheet differs from exact derived D/M')
            v=source_owner(m,rec[si][1],OWNER_S,OWNER_S_RULE);x=detached(S,D,v,m.trust,m.ledger())
            evidence=dict(format=SIG_RULES,package=PC.pin(rec[p][1]),unsigned_sheet=PC.pin(rec[si][1]),design_set=PC.pin(rec[di][1]),model_sheet=PC.pin(rec[mi][1]),owner_verdict_sha256=W.sha(W.canon(v)),owner_signature=x,authority='ACTUAL_ENROLLED_OWNER_SIGNATURE_ONLY_NO_RELEASE')
            if kind==SIG:d=evidence
            else:
                xi,X=one(SIG);need(DA.approved_live(m,xi,'c2-sheet-signature') and X==evidence,'detached signature receipt stale or foreign')
                ri,R=one(DA.RECIPE_KIND);need(PC.pin(rec[ri][1])==pack['recipe'] and DA.approved_live(m,ri,'design-recipe'),'exact independently observed recipe missing')
                d=dict(S,approval=x)
    need(set(ids)==roles and len(ids)==len(roles),'extra or missing exact selected C2 metadata roles')
    return d

def stage(m,root,project,selected,guards,output,declared,*,mode,code_only=True):
    need(type(code_only) is bool,'explicit code-only mode required')
    if code_only:
        need(output is None,'code-only preview cannot stage');return dict(format=RULES,authority='CODE_ONLY_NO_METADATA_STAGE',art_approved=False,production_release=False)
    need(RO.matches(declared,declaration(mode,declared.get('id'))),'wrong exact C2 metadata output declaration')
    p=CW.attempt_folder(m,output);live,c,rec=CW.selected_tree(m,root,project,selected,guards);d=derive(live,c,rec,selected,guards,mode);CW.snapshot_same(live,c,rec,selected,guards);raw=W.canon(d)+b'\n';W.atomic_output(p,{declared['path']:raw});f=p/declared['path']
    try:CW.snapshot_same(live,c,rec,selected,guards);need(W.sha(f.read_bytes())==W.sha(raw),'C2 metadata output bytes changed')
    except Exception:
        if f.is_file() and not f.is_symlink() and W.sha(f.read_bytes())==W.sha(raw):f.unlink()
        raise
    return dict(format=RULES,mode=mode,output=dict(declared,sha256=W.sha(raw)),selected=[PC.pin(rec[i][1]) for i in selected],guards=[PC.pin(rec[i][1]) for i in guards],provider_authorized=False,production_release=False)

def gate(c):
    a=c.m.d['artifacts'][c.id];is_sig=a['kind']==SIG;rule='C2M-02' if is_sig else 'C2M-01';rv=SIG_RULES if is_sig else RULES
    def row(v,msg):return [dict(rule=rule,verdict=v,entity=c.id,shot='all',unit='item',units=[c.id] if v=='PASS' else [],missing_units=[] if v=='PASS' else [c.id],observed=msg,expected='exact current canonical C2 metadata and separately verified actual owner decisions when required',evidence=dict(kind='measured',source='current registered typed C2 package and actual owner decision ancestry',checker='assets/c2_metadata.py',checker_version=rv,artifact=c.id,version=a['version'],fingerprint=a['fp'],sha256=a['sha256']))]
    try:
        m=Manifest(c.m.path,project=c.m.project,trust=c.m.trust);full=PC.exact(m,c,c.id);a=full[c.id][1];rec={i:x for i,x in full.items() if i!=c.id};s=[r['id'] for r in a['parents']];g=[r['id'] for r in a.get('guard_parents',[])];need(a['kind'] in MODES and a['kind']!=FINAL_MODE and not a['draft'] and derive(m,c,rec,s,g,a['kind'])==W.exact_json(c.file.read_bytes(),'C2 actual typed metadata'),'C2 metadata does not match exact current derived recipe')
        need(PC.exact(Manifest(m.path,project=m.project,trust=m.trust),c,c.id)==full,'C2 metadata source scope changed');return row('PASS','exact canonical metadata; required owner signatures separately verified, no release')
    except (Exception,SystemExit):return row('FAIL','wrong actual typed C2 metadata or stale/missing owner signature')

REGISTRY=[dict(id=id,family='design-metadata',purpose=purpose,applies_to=['studio'],inputs=[P.KIND,*MODES],unit='item',tolerance='exact typed roles/bytes/owner signature',tolerance_source='independent current materialized C2 package and enrolled owner decisions',department='assets',severity='blocking',checker='assets/c2_metadata.py:gate',controls=['f_c2_metadata:test_detached_exact'],faults=['f_c2_metadata:test_forged_detached']) for id,purpose in [('C2M-01','exact canonical actual design and model metadata'),('C2M-02','exact detached owner sheet signature bound to actual metadata')]]
