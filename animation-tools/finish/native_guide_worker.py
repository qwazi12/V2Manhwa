"""Trusted registered numerical guide, never a renderer or visual approval."""
import json
from pathlib import Path
from finish import native_guides as NG
from finish import production_cel_worker as CW,production_cels as PC
from studio import role_output as RO
from motion import worker as W

MODE='native-guide-record';NUMERICAL_MODE='native-guide-numerical-record';MODES=(MODE,NUMERICAL_MODE);COMMAND='finish/native_guide_worker.py';KIND=NG.KIND;PATH='native-guides.json'
AUTH='NUMERICAL_GUIDE_ONLY'
NUMERICAL_KIND=NG.NUMERICAL_KIND
KINDS={MODE:KIND,NUMERICAL_MODE:NUMERICAL_KIND}

def declaration(d):
    NG.need(isinstance(d,dict) and d.get('kind') in KINDS.values() and RO.matches(d,dict(id=d.get('id'),kind=d['kind'],path=PATH)),'wrong exact native guide metadata output')
    return d

def stage_declared(c,a):
    hits=[s for s in c.project.get('stages',[]) if a['id'] in [o['id'] for o in s.get('makes',[])]]
    NG.need(len(hits)==1,'native guide record lacks exact ordinary stage')
    st=hits[0];outs=st.get('makes',[])
    mode=st.get('run',[None,None,None])[-1];NG.need(mode in MODES and a.get('kind',outs[0].get('kind') if outs else None)==KINDS[mode] and outs and outs[0].get('kind')==KINDS[mode] and st.get('run')==['{py}',COMMAND,mode] and not st.get('diagnostic') and st.get('cwd','.')=='.' and len(outs)==1,'guide record is not the trusted non-diagnostic stage')
    declaration(outs[0]);NG.need(type(st.get('inputs')) is list and type(st.get('guard_inputs')) is list and st['guard_inputs'],'exact explicit selected/guard stage declaration required');return st

def declared_scope(st,rec,selected,guards):
    # Runner moves any explicit implementation code input into guards.
    expected=set(st['inputs']);given=set(st['guard_inputs']);actual=set(selected);g=set(guards)
    NG.need(len(expected)==len(st['inputs']) and len(given)==len(st['guard_inputs']) and not expected&given and (expected|given)<=set(rec),'wrong declared guide dependency identities')
    code={i for i in expected if rec[i][1]['kind']=='code'}
    NG.need(actual==expected-code and given|code<=g and all(rec[i][1]['kind']=='code' for i in g-(given|code)),'guide actual selected/guard scope differs from exact declaration')

def derive(c,m,rec,a):
    """Exact selected geometry and immutable current approval guards. No
    raw fixture, typed draft, previous diagnostic guide or renderer mask can
    satisfy production scope. Read original registered bytes; no file copy."""
    import bodies as B
    from gateset import Ctx
    selected=PC.selected(a);guards=PC.guarded(a)
    NG.need(not a.get('draft') and selected and guards and len(set(selected+guards))==len(selected+guards),'draft or duplicate guide scope')
    declared_scope(stage_declared(c,a),rec,selected,guards)
    NG.need(all(not rec[i][1].get('draft') for i in rec),'draft guide dependency')
    req={'stage','motion','camera','xsheet','picture-plan'};kinds=[rec[i][1]['kind'] for i in selected]
    NG.need(all(kinds.count(k)==1 for k in req) and kinds.count('skeleton')>=1 and set(kinds)<=req|{'skeleton','data'},'wrong exact guide selected role kinds')
    # No source self-certification: actual source permission, full immutable
    # current ancestry, signed reviews, and same-process gate rows are required.
    PC.approved(c,m,[*selected,*guards])
    rig_ids=NG.CEL.direct(a,rec,'skeleton');arts=[i for i in guards if rec[i][1]['kind']=='articulation']
    NG.need(len(arts)==len(rig_ids),'exact independently approved articulation guard roster required')
    seen=set();found=Ctx(c.root,c.project,m.path,m=m,id=None).found
    for rig in rig_ids:
        matches=[i for i in arts if any(p['id']==rig for p in rec[i][1]['parents'])]
        NG.need(len(matches)==1 and matches[0] not in seen and B.guarded_articulation(m,rig,arts,found),'current exact same-rig articulation guard not approved');seen.add(matches[0])
    NG.need(seen==set(arts),'unused foreign articulation guard')
    # All source material remains in the original independent approval scope.
    # No need to pass art metadata as fake geometry or pixel evidence.
    for rig in rig_ids:
        d=NG.CEL.read(rec[rig][0]);NG.need(d.get('fixture') is not True,'numeric fixture rig cannot authorize guide')
    d=NG.derive(c,m,rec,a)
    return dict(d,authority=AUTH,registered_scope=dict(selected=sorted([PC.pin(rec[i][1]) for i in selected],key=lambda x:x['id']),guards=sorted([PC.pin(rec[i][1]) for i in guards],key=lambda x:x['id'])),
                numerical_guide_approved_inputs=True,production_eligible=False)

def stage(m,root,project,selected,guards,output,declared,*,code_only=True):
    NG.need(type(code_only) is bool,'invalid guide code-only state')
    if code_only:
        NG.need(output is None,'code-only preview cannot target output')
        return dict(mode=MODE,authority='CODE_ONLY_NO_OUTPUT',production_eligible=False)
    declaration(declared);p=CW.attempt_folder(m,output);live,c,rec=CW.selected_tree(m,root,project,selected,guards)
    st=stage_declared(c,dict(id=declared['id']));NG.need(st['makes']==[declared],'staged output differs from exact declared guide')
    a=dict(id=declared['id'],kind=declared['kind'],parents=[dict(id=i) for i in selected],guard_parents=[dict(id=i) for i in guards],draft=False)
    d=derive(c,live,rec,a);CW.snapshot_same(live,c,rec,selected,guards);CW.attempt_folder(live,p)
    raw=W.canon(d)+b'\n';W.atomic_output(p,{declared['path']:raw})
    try: CW.snapshot_same(live,c,rec,selected,guards);NG.need((p/declared['path']).is_file() and not (p/declared['path']).is_symlink() and W.sha((p/declared['path']).read_bytes())==W.sha(raw) and [v.relative_to(p).as_posix() for v in p.rglob('*') if v.is_file() or v.is_symlink()]==[declared['path']],'native guide changed at publication')
    except Exception:
        f=p/declared['path']
        if f.is_file() and not f.is_symlink() and W.sha(f.read_bytes())==W.sha(raw):f.unlink()
        raise
    return dict(mode=NUMERICAL_MODE if declared['kind']==NUMERICAL_KIND else MODE,output=dict(declared,sha256=W.sha(raw)),provider_authorized=False,production_release=False)
