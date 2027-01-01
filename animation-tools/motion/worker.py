"""Registered reusable motion stage worker. No rendering, no model provider.

Run ONLY with the runner's immutable `{inputs}` snapshot and empty `{stage}`.
Use --mode stage (plan/layout -> stage-1), --mode motion (stage/plan/layout/rig -> motion-3), then --mode camera (stage/motion -> camera-1) for direct registered lineage.
Combined --mode bundle (default) is explicitly diagnostic only:
  python motion/worker.py --inputs {inputs} --plan ID --layout ID
      --skeleton KEY=ID [--skeleton KEY=ID ...] --model ID --output {stage}
      [--diagnostic] [--width 1280 --height 720 --sensor-width-mm 36]

Layout: `metric-layout-1 {format,basis:'rh-yup-m',unit:'m',units,source,
plan_sha256:<raw plan artifact hash>,plan_semantic_sha256:<plan-2 seal>,layout}`.
`units` is exactly position m, mass kg, facing deg, lens mm, friction
 dimensionless, quaternion wxyz. `layout` is the existing motion.stage adapter
 schema (people, surfaces, objects, things, requests; optional wind/tracks).
All metrics are authored separately; this worker never guesses coordinates.

The snapshot is the sole authority read, not the writable manifest. Paths,
hashes, versions, fingerprints, kinds, draft flags, draws and direct parent
records are verified against the actual registered source bytes. Runner itself
independently enforces typed gate witnesses and rechecks upstream before and
after publication. No worker receipt constitutes approval. Non-diagnostic mode
requires typed skeleton/character-sheet/articulation lineage in the direct
snapshot with no drafts; diagnostic fixture raw skeletons must explicitly mark
fixture=true. Both outputs are draft geometry (not production film approval).

Atomic output set: build three files in private sibling directory, then rename
into the runner's empty attempt folder. Runner publishes/records all or none.
Failure exits 2 and leaves no generated artifacts. Input changes abort; runner
also guards version/fingerprint changes which raw byte checks cannot observe.
"""
import argparse
import hashlib
import json
import math
import os
from pathlib import Path
import re
import shutil
import stat
import sys
import tempfile
from typing import Mapping

HERE=Path(__file__).resolve().parent;ROOT=HERE.parent
if str(ROOT) not in sys.path:sys.path.insert(0,str(ROOT))
if str(HERE) not in sys.path:sys.path.insert(0,str(HERE))
if str(ROOT/'grey3d') not in sys.path:sys.path.insert(0,str(ROOT/'grey3d'))
from motion3_clock import MotionClock
VERSION='motion-worker-1.0';LAYOUT='metric-layout-1';RECEIPT='motion-worker-receipt-1'
UNITS=dict(position='m',mass='kg',facing='deg',lens='mm',friction='dimensionless',quaternion='wxyz')
HEX=re.compile(r'^[0-9a-f]{64}$');TOKEN=re.compile(r'^[A-Za-z0-9][A-Za-z0-9_.-]{0,95}$')
MODEL=ROOT/'world'/'anatomical_segment_model_v1.json'
MAX_JSON_BYTES=128*1024*1024

class Refused(ValueError):pass

def require(ok,msg):
    if not ok:raise Refused(msg)
def sha(raw):return hashlib.sha256(raw).hexdigest()
def canon(x,*,ascii=True):return json.dumps(x,sort_keys=True,ensure_ascii=ascii,separators=(',',':'),allow_nan=False).encode()
def exact_json(raw,label):
    def pairs(items):
        out={}
        for k,v in items:require(k not in out,label+' duplicate JSON key '+k);out[k]=v
        return out
    def const(v):raise Refused(label+' nonfinite JSON '+v)
    try:return json.loads(raw.decode('utf-8'),object_pairs_hook=pairs,parse_constant=const)
    except (ValueError,UnicodeError) as e:raise Refused(label+' malformed JSON: '+str(e)) from e

def regular(path,label,*,capture=False):
    p=Path(path);require(p.is_absolute() and p.resolve()==p,label+' path must be resolved absolute')
    fd=os.open(p,os.O_RDONLY|getattr(os,'O_NOFOLLOW',0)|getattr(os,'O_NONBLOCK',0))
    with os.fdopen(fd,'rb') as f:
        a=os.fstat(f.fileno());require(stat.S_ISREG(a.st_mode),label+' not a regular file')
        if capture:require(a.st_size<=MAX_JSON_BYTES,label+' exceeds bounded JSON read size')
        h=hashlib.sha256(); chunks=[]
        for block in iter(lambda:f.read(1<<20),b''):
            h.update(block)
            if capture:chunks.append(block)
        b=os.fstat(f.fileno());require((a.st_dev,a.st_ino,a.st_size,a.st_mtime_ns)==(b.st_dev,b.st_ino,b.st_size,b.st_mtime_ns),label+' changed during read')
    require(p.is_file() and not p.is_symlink(),label+' path replaced during read')
    return h.hexdigest(),b''.join(chunks) if capture else None

def ishex(x):return isinstance(x,str) and HEX.fullmatch(x) is not None

def parent_ref(r,label):
    require(isinstance(r,dict) and set(r)=={'id','sha256','fp','version'},label+' invalid parent reference')
    require(isinstance(r['id'],str) and bool(r['id']) and ishex(r['sha256']) and ishex(r['fp']) and type(r['version']) is int and r['version']>0,label+' malformed parent reference')

def snapshot(path):
    p=Path(path).resolve();h,raw=regular(p,'runner snapshot',capture=True);d=exact_json(raw,'runner snapshot')
    require(isinstance(d,dict) and bool(d),'runner snapshot missing/empty')
    for aid,r in d.items():
        require(isinstance(aid,str) and bool(aid) and isinstance(r,dict) and set(r) in ({'version','fingerprint','sha256','path','kind','draft','draws','parents'},{'version','fingerprint','sha256','path','kind','draft','draws','parents','guard_parents'}),'unsupported runner snapshot entry '+str(aid))
        require(type(r['version']) is int and r['version']>0 and ishex(r['fingerprint']) and ishex(r['sha256']),aid+' invalid version/fingerprint/hash')
        require(type(r['draft']) is bool and isinstance(r['kind'],str) and r['kind'],aid+' missing kind/draft')
        d_=r['draws'];require(d_ is None or isinstance(d_,dict) and set(d_)=={'actor','side','part'} and d_['side'] in ('L','R','C') and all(isinstance(d_[x],str) and d_[x] for x in ('actor','part')),aid+' invalid draws provenance')
        guards=r.get('guard_parents',[])
        require(isinstance(r['parents'],list) and isinstance(guards,list),aid+' parents and guard_parents must be lists');seen=set()
        # Guard-only refs preserve immutable ancestry but never become selected data.
        for ref in [*r['parents'],*guards]:
            parent_ref(ref,aid);require(ref['id'] not in seen,aid+' duplicate parent');seen.add(ref['id'])
            if ref['id'] in d:
                q=d[ref['id']];require((ref['sha256'],ref['fp'],ref['version'])==(q.get('sha256'),q.get('fingerprint'),q.get('version')),aid+' parent differs from snapshot')
        actual,_=regular(r['path'],aid);require(actual==r['sha256'],aid+' source bytes differ from snapshot')
    return p,h,d

def read_json(entries,aid,kinds):
    require(aid in entries,'missing required registered input '+str(aid));r=entries[aid]
    require(r['kind'] in kinds,aid+' wrong registered kind '+str(r['kind']));require(r['draws'] is None,aid+' raster-part provenance cannot supply this structured input')
    actual,raw=regular(r['path'],aid,capture=True);require(actual==r['sha256'],aid+' changed after snapshot');d=exact_json(raw,aid)
    require(isinstance(d,dict),aid+' input must be JSON object');return d,raw

def ref_matches(ref,aid,entries):
    q=entries[aid];return ref['id']==aid and (ref['version'],ref['fp'],ref['sha256'])==(q['version'],q['fingerprint'],q['sha256'])

def plan_and_layout(entries,plan_id,layout_id,diagnostic):
    plan,_=read_json(entries,plan_id,{'data','plan','plan-2'} if diagnostic else {'plan','plan-2'})
    require(plan.get('format')=='plan-2','motion worker requires plan-2')
    seal=sha(canon({k:v for k,v in plan.items() if k!='plan_sha256'},ascii=False));require(plan.get('plan_sha256')==seal,'semantic plan seal changed')
    from motion import population_preflight as POP
    POP.verify(plan)
    l,_=read_json(entries,layout_id,{'data','metric-layout','world'})
    require(set(l)=={'format','basis','unit','units','source','plan_sha256','plan_semantic_sha256','layout'} and l['format']==LAYOUT,'unsupported metric layout envelope')
    require(l['basis']=='rh-yup-m' and l['unit']=='m' and l['units']==UNITS,'metric layout has unsupported/unknown units or basis')
    require(isinstance(l['source'],str) and l['source'].strip(),'metric layout lacks source provenance')
    require(l['plan_sha256']==entries[plan_id]['sha256'] and l['plan_semantic_sha256']==seal,'metric layout bound to another plan artifact')
    x=l['layout'];require(isinstance(x,dict) and set(x)<={'people','surfaces','objects','things','requests','wind','tracks','declared','seat_support','supported_surfaces','passive_supports','narrator_disposition_sha256'},'unsupported layout data')
    actors={r['id'] for r in plan['characters']};props={r['id'] for r in plan['props']};surfaces={s['id'] for p in plan['places'] for s in p['surfaces']};actions={a['id'] for a in plan['actions']}
    supported=x.get('supported_surfaces',{});witness=None
    if supported and 'adaptive-layout-author' in l['source']:
        from motion import adaptive_support as AS
        witness=AS.scope(plan,supported)
    from motion import passive_support as PP
    passive=PP.scope(plan,x.get(PP.PARAM,{}))
    require(not passive or diagnostic,'actual passive source support is draft only; independent structural/material/visual authority held')
    require(not passive or not supported,'mixed passive and dynamic source support needs coupled geometry')
    fixed=(set(supported) if witness else set())|set(passive)
    for k,need in (('people',actors),('things',props-fixed if fixed else props),('surfaces',surfaces)):
        have=x.get(k,{})
        require(isinstance(have,dict) and set(have)==need,'metric layout '+k+' inventory differs; no inferred/missing geometry')
    req=x.get('requests',{});require(isinstance(req,dict) and set(req)<=actions,'unknown metric request IDs')
    require(isinstance(x.get('objects'),list) or isinstance(x.get('objects'),dict),'metric layout world objects missing')
    if not diagnostic:
        require(not entries[plan_id]['draft'] and not entries[layout_id]['draft'],'draft plan/layout cannot authorize non-diagnostic motion')
        require(not plan.get('unresolved'),'plan has unresolved items')
    return plan,l,x

def native_articulation_inputs(art,entry,sheet_id,skeleton_id,entries,skeleton):
    """Structural rebind only. The shipped runner requires a fresh, real AFA
    articulation gate PASS before this worker can consume an articulation-2.
    Never import visual evidence from worker labels or synthesize approval.
    """
    require(set(art)=={'format','authority','sheet','skeleton','jobs','size','poses','production_release'} and art['format']=='articulation-2' and art['authority']=='EXACT_REGISTERED_POSE_EVIDENCE_FOR_ARTICULATION_GATE_NO_SELF_APPROVAL' and art['production_release'] is False,'wrong exact articulation-2 metadata')
    parents={r['id']:r for r in entry['parents']};require(len(parents)==len(entry['parents']),'duplicate articulation parents')
    def pin(p,kind,aid=None,direct=True):
        require(type(p) is dict and set(p)=={'id','kind','version','fp','sha256'} and p['kind']==kind,'wrong typed articulation proof pin')
        ref={k:p[k] for k in ('id','version','fp','sha256')};parent_ref(ref,'articulation-2')
        if aid is not None:require(p['id']==aid and ref_matches(ref,aid,entries),'foreign or stale exact articulation input')
        if direct:require(parents.get(ref['id'])==ref,'articulation proof missing as exact selected parent')
        return ref['id']
    pin(art['sheet'],'character-sheet',sheet_id);pin(art['skeleton'],'skeleton',skeleton_id)
    jobs=pin(art['jobs'],'articulation-assembly-jobs')
    size=art['size'];require(type(size) is list and len(size)==2 and all(type(v) is int and 1<=v<=16384 for v in size),'invalid articulation pose canvas')
    from character import articulation as AR,skeleton as SK
    wanted={x['key'] for x in AR.items(SK.Skeleton(skeleton),tuple(size))}
    require(type(art['poses']) is list and len(art['poses'])==len(wanted),'incomplete canonical articulation pose roster')
    evidence=set();pics=set();keys=set();jobs_seen=set()
    for row in art['poses']:
        require(type(row) is dict and set(row)=={'job','item','picture','evidence'} and ishex(row['job']) and row['job'] not in jobs_seen and row['item'] in wanted and row['item'] not in keys,'foreign, duplicate or invalid canonical pose')
        ei=pin(row['evidence'],'articulation-pose-evidence');pi=pin(row['picture'],'articulation-pose-picture',direct=False)
        require(ei not in evidence and pi not in pics,'aliased canonical pose evidence/picture')
        keys.add(row['item']);jobs_seen.add(row['job']);evidence.add(ei);pics.add(pi)
    require(keys==wanted and {sheet_id,skeleton_id,jobs,*evidence}<=set(parents),'incomplete exact articulation selected set')
    # Any additional typed source role is rejected by the real AFA gate,
    # even if not present in this direct worker snapshot. Worker does not
    # independently certify picture contents or observer evidence.
    return True

def skeleton_inputs(entries,mapping,layout,diagnostic):
    require(isinstance(mapping,dict) and mapping,'skeleton mapping required')
    keys={p.get('skeleton') for p in layout['people'].values()};require(None not in keys and keys==set(mapping),'skeleton keys are not exactly metric cast requirements')
    require(len(set(mapping.values()))==len(mapping),'multiple skeleton keys name same artifact')
    out={}
    for key,aid in sorted(mapping.items()):
        require(isinstance(key,str) and TOKEN.fullmatch(key),'unsafe skeleton key')
        d,raw=read_json(entries,aid,{'skeleton','data'} if diagnostic else {'skeleton'});r=entries[aid]
        require(d.get('format')=='skeleton-1' and d.get('basis')=='rh-yup-m' and d.get('quaternion')=='wxyz',aid+' wrong skeleton schema/basis')
        if r['kind']=='data':require(diagnostic and d.get('fixture') is True,aid+' raw skeleton permitted only as explicit diagnostic fixture')
        if not diagnostic:
            require(not r['draft'] and d.get('fixture') is False,aid+' unapproved fixture/draft skeleton')
            sheet_sha=(d.get('sheet') or {}).get('sha256');matches=[i for i,s in entries.items() if s['kind']=='character-sheet' and s['sha256']==sheet_sha and not s['draft'] and s['draws'] is None]
            require(len(matches)==1,aid+' must have exact typed character sheet input');sid=matches[0]
            require(any(ref_matches(q,sid,entries) for q in r['parents']),aid+' not built from exact registered character sheet')
            arts=[i for i,t in entries.items() if t['kind']=='articulation' and not t['draft'] and t['draws'] is None and any(ref_matches(q,aid,entries) for q in t['parents']) and any(ref_matches(q,sid,entries) for q in t['parents'])]
            require(len(arts)==1,aid+' exact typed articulation input missing/ambiguous')
            art,_=read_json(entries,arts[0],{'articulation'})
            if art.get('format')=='articulation-2':native_articulation_inputs(art,entries[arts[0]],sid,aid,entries,d)
            else:require(art.get('format')=='articulation-1',arts[0]+' wrong articulation schema')
            sheet,_=read_json(entries,sid,{'character-sheet'});require(sheet.get('format')=='character-sheet-1' and sheet.get('character')==d.get('character'),sid+' character identity mismatch')
            if sheet.get('path_scope')=='registered-project-root':require(art.get('format')=='articulation-2','native generated character sheet cannot substitute legacy articulation')
            for actor,p in layout['people'].items():
                if p['skeleton']==key:require(p.get('character_id')==d.get('character'),actor+' metric actor identity not bound to this approved skeleton')
        out[key]=(aid,d,raw)
    if not diagnostic:require(len(keys)==len(layout['people']),'one approved character skeleton per actor required')
    return out

def atomic_output(out,files):
    out=Path(out);require(out.is_absolute() and out.resolve()==out and out.parent.is_dir() and not out.parent.is_symlink(),'{stage} output must have resolved existing parent')
    existed=out.exists();before=None
    if existed:
        require(out.is_dir() and not out.is_symlink() and not list(out.iterdir()),'{stage} must be empty; never overwrite');before=out.stat()
    d=Path(tempfile.mkdtemp(prefix='.motion-attempt-',dir=out.parent))
    try:
        roster=[]
        for name,raw in files.items():
            q=Path(name);require(isinstance(name,str) and not q.is_absolute() and q.parts and all(x not in ('.','..') and not x.startswith('.') for x in q.parts) and str(q)==name and '\\' not in name,'unsafe atomic output relative path')
            key=tuple(x.casefold() for x in q.parts);require(not any(key[:len(z)]==z or z[:len(key)]==key for z in roster),'conflicting atomic output path');roster.append(key)
            fpath=d/q;fpath.parent.mkdir(parents=True,exist_ok=True)
            require(fpath.resolve()==fpath and d in fpath.parents,'unsafe atomic output ancestry')
            with fpath.open('xb') as f:f.write(raw);f.flush();os.fsync(f.fileno())
        if existed:
            after=out.stat();require((before.st_dev,before.st_ino)==(after.st_dev,after.st_ino) and not list(out.iterdir()),'output attempt directory changed')
        else:require(not out.exists() and not out.is_symlink(),'output attempt path appeared during solve')
        os.replace(d,out)
    finally:
        if d.exists():shutil.rmtree(d)


def registered_code(entries,*paths):
    for path in paths:
        p=Path(path).resolve();hits=[i for i,r in entries.items() if r['kind']=='code' and Path(r['path'])==p and r['draws'] is None]
        require(len(hits)==1,f'implementation code not registered exactly once: {p.name}')


def fresh(snap_path,snap_sha,entries):
    after,_=regular(snap_path,'runner snapshot');require(after==snap_sha,'runner snapshot changed during work')
    for aid,r in entries.items():
        actual,_=regular(r['path'],aid);require(actual==r['sha256'],aid+' changed during work')


def refs(entries):return {aid:{k:v for k,v in r.items() if k!='path'} for aid,r in entries.items()}
def pack(clock):return dict(hz=[clock.hz.numerator,clock.hz.denominator],samples_n=clock.samples_n,terminal_i=clock.terminal_i,exports={str(f):len(clock.full_export(f)) for f in (24,48,60)})
def parent(entries,child,required):require(any(ref_matches(q,required,entries) for q in entries[child]['parents']),child+' missing exact direct parent '+required)


def common_receipt(mode,diagnostic,snap_sha,entries,clock,stage,files,source,declared=(),unknown=()):
    return dict(format=RECEIPT,version=VERSION,mode=mode,diagnostic=diagnostic,production_approval=False,requires_runner_gates=True,source=source,clock=pack(clock),snapshot_sha256=snap_sha,inputs=refs(entries),stage_sha256=sha(canon(stage)),declared=list(declared),unknown=list(unknown),outputs={name:sha(raw) for name,raw in files.items()})


def stage_data(entries,plan_id,layout_id,diagnostic):
    plan,l,layout=plan_and_layout(entries,plan_id,layout_id,diagnostic)
    registered_code(entries,HERE/'living_continuity.py',ROOT/'plan'/'continuity_obligations.py')
    import stage as ST
    import actions as AC
    if 'seat_support' in layout:registered_code(entries,HERE/'posture_stage.py')
    dispositions=[i for i,r in entries.items() if r['kind']=='narrator-disposition']
    marker=layout.get('narrator_disposition_sha256')
    require(len(dispositions)==(1 if marker is not None else 0),'exact selected narrator disposition required iff layout binds it')
    raw=None
    if dispositions:
        require(diagnostic and entries[dispositions[0]]['draft'] is True,'narrator disposition remains diagnostic only')
        registered_code(entries,HERE/'narrator_disposition.py')
        from motion import narrator_disposition as ND
        aid=dispositions[0];_,raw=read_json(entries,aid,{'narrator-disposition'})
        require(ishex(marker) and sha(raw)==marker,'narrator disposition does not match exact layout hash')
        parent(entries,layout_id,aid)
        _,plan_raw=read_json(entries,plan_id,{'plan-2'})
        ND.validate(plan,raw,plan_raw=plan_raw)
    turn_ids=[i for i,r in entries.items() if r['kind']=='native-turn-authoring']
    require(len(turn_ids)<=1 and not (turn_ids and dispositions),'ambiguous or combined native turn/narrator author has no exact combined source proof')
    if turn_ids:
        require(diagnostic,'native loaded-turn author is diagnostic only')
        registered_code(entries,HERE/'native_turn_worker.py',HERE/'native_loaded_turn.py',HERE/'loaded_turn_author.py',ROOT/'plan'/'loaded_turn_source.py',ROOT/'world'/'body_parcels.py',ROOT/'world'/'rigid_angular.py')
        from motion import native_turn_worker as NT
        stage=NT.stage_from_record(entries,plan_id,layout_id,turn_ids[0],diagnostic=True)
    else:stage=ST.from_plan(plan,layout,narrator_disposition=raw)
    if any('moving_respiration' in (q.get('params') or {}) for q in stage['requests']):
        registered_code(entries,HERE/'moving_respiration.py',HERE/'solve.py',ROOT/'character'/'skeleton.py',ROOT/'gates'/'support.py')
    bad=ST.problems(stage,AC.VERBS)
    require(not bad,'metric stage refused: '+'; '.join(bad[:10]))
    if not diagnostic:require(not stage.get('declared') and not stage.get('unresolved'),'metric layout/action defaults require review before non-diagnostic motion')
    return plan,l,layout,stage,ST.clock(stage)


def run_stage(inputs,plan_id,layout_id,output,*,diagnostic=False):
    snap_path,snap_sha,entries=snapshot(inputs)
    registered_code(entries,HERE/'worker.py',HERE/'stage.py',HERE/'actions.py',ROOT/'grey3d'/'motion3_clock.py')
    plan,l,layout,stage,clock=stage_data(entries,plan_id,layout_id,diagnostic)
    fresh(snap_path,snap_sha,entries)
    raw=canon(stage)+b'\n';files={'stage.json':raw};source=dict(plan_id=plan_id,plan_sha256=entries[plan_id]['sha256'],plan_semantic_sha256=plan['plan_sha256'],layout_id=layout_id,layout_sha256=entries[layout_id]['sha256'],layout_source=l['source'])
    receipt=common_receipt('stage',diagnostic,snap_sha,entries,clock,stage,files,source,stage.get('declared',()),stage.get('unresolved',()))
    atomic_output(Path(output),{**files,'receipt.json':canon(receipt)+b'\n'});return receipt


def run(inputs,plan_id,layout_id,mapping,model_id,output,*,diagnostic=False,width=1280,height=720,sensor_width_mm=36.,stage_id=None,mode='bundle'):
    require(mode in ('motion','bundle'),'invalid motion worker mode')
    require(mode!='bundle' or diagnostic,'combined sibling motion/camera output is diagnostic-only; use separate registered stages for direct camera lineage')
    snap_path,snap_sha,entries=snapshot(inputs)
    registered_code(entries,HERE/'worker.py',HERE/'solve.py',HERE/'stage.py',HERE/'actions.py',HERE/'camera.py',ROOT/'character'/'skeleton.py',ROOT/'grey3d'/'motion3_clock.py',ROOT/'grey3d'/'motion3_coordinates.py',ROOT/'world'/'contact_wrench.py')
    require(model_id in entries,'missing registered segment model input');model=entries[model_id]
    require(model['kind']=='data' and model['draws'] is None and Path(model['path'])==MODEL.resolve(),'segment model must be exact shipped registered data file')
    plan,l,layout,stage,clock=stage_data(entries,plan_id,layout_id,diagnostic)
    if mode=='motion':
        require(stage_id is not None,'physical motion requires registered stage-1 direct input')
        prior,_=read_json(entries,stage_id,{'data','stage','metric-stage'});require(prior.get('format')=='stage-1' and canon(prior)==canon(stage),'registered stage-1 differs from exact plan/layout rederive')
        parent(entries,stage_id,plan_id);parent(entries,stage_id,layout_id)
        for aid,r in entries.items():
            if r['kind'] in ('narrator-disposition','native-turn-authoring'):parent(entries,stage_id,aid)
        if not diagnostic:require(not entries[stage_id]['draft'],'draft stage cannot authorize non-diagnostic movement')
    if 'supported_posture' in stage:registered_code(entries,HERE/'posture_stage.py',HERE/'supported_posture.py')
    skels=skeleton_inputs(entries,mapping,layout,diagnostic)
    turn_ids=[i for i,r in entries.items() if r['kind']=='native-turn-authoring']
    if turn_ids:
        from motion import native_turn_worker as NT
        a=NT.author_record(entries,plan_id,layout_id,turn_ids[0],diagnostic=True)
        require(set(a['rigs'])==set(skels) and all(a['rigs'][k]==NT.pin(v[0],entries) for k,v in skels.items()),'native turn exact selected rig pins differ')
        require(a['model']==NT.pin(model_id,entries),'native turn exact selected model differs')
    if not diagnostic:require(all(not r['draft'] for r in entries.values()),'draft input prevents non-diagnostic solve')
    # Import only after verifying every file in snapshot (solve reads model at import).
    import solve as S
    import stage as ST
    require(Path(S.__file__).resolve()==(HERE/'solve.py').resolve() and Path(ST.__file__).resolve()==(HERE/'stage.py').resolve(),'unexpected motion worker implementation')
    with tempfile.TemporaryDirectory(prefix='motion-pinned-rig-') as t:
        files={}
        for key,(aid,d,raw) in skels.items():
            p=Path(t)/(key+'.json');p.write_bytes(raw);files[key]=str(p)
        motion,refused=S.solve(stage,files)
    if motion is None or refused:raise Refused('motion refused: '+json.dumps(refused,sort_keys=True,allow_nan=False)[:3000])
    require(MotionClock.from_motion(motion)==clock and motion['basis']=='rh-yup-m','unexpected output clock/basis')
    for p in stage['people']:
        who=p['id'];aid=skels[p['skeleton']][0];require(motion['skeletons'][who]['sha256']==entries[aid]['sha256'],who+' output skeleton hash mismatch')
        # Logical basename from on-record source, never temp copy path.
        motion['skeletons'][who]['path']=Path(entries[aid]['path']).name
    if not diagnostic:require(not motion.get('unknown') and not motion.get('declared'),'solver used unknown or declared inputs; no non-diagnostic promotion')
    files={'motion.json':S.text(motion).encode()}
    if mode=='bundle':
        import camera as C
        camera=C.solve_camera(stage,motion,width=width,height=height,sensor_width_mm=sensor_width_mm,rig_bytes={p['id']:skels[p['skeleton']][2] for p in stage['people']});files['camera.json']=S.text(camera).encode()
    fresh(snap_path,snap_sha,entries)
    source=dict(plan_id=plan_id,plan_sha256=entries[plan_id]['sha256'],plan_semantic_sha256=plan['plan_sha256'],layout_id=layout_id,layout_sha256=entries[layout_id]['sha256'],layout_source=l['source'],model_id=model_id,model_sha256=model['sha256'],skeletons={k:dict(id=v[0],sha256=entries[v[0]]['sha256'],sheet_sha256=(v[1].get('sheet') or {}).get('sha256')) for k,v in skels.items()})
    if stage_id is not None:source.update(stage_id=stage_id,stage_artifact_sha256=entries[stage_id]['sha256'])
    receipt=common_receipt(mode,diagnostic,snap_sha,entries,clock,stage,files,source,motion.get('declared',()),motion.get('unknown',()))
    atomic_output(Path(output),{**files,'receipt.json':canon(receipt)+b'\n'});return receipt


def run_camera(inputs,stage_id,motion_id,output,*,diagnostic=False,width=1280,height=720,sensor_width_mm=36.):
    snap_path,snap_sha,entries=snapshot(inputs)
    registered_code(entries,HERE/'worker.py',HERE/'camera.py',HERE/'stage.py',HERE/'actions.py',ROOT/'grey3d'/'motion3_clock.py',ROOT/'grey3d'/'motion3_coordinates.py')
    stage,_=read_json(entries,stage_id,{'data','stage','metric-stage'});motion,_=read_json(entries,motion_id,{'motion'})
    if any('source_living' in p for p in stage.get('people',[])):registered_code(entries,HERE/'living_continuity.py',ROOT/'plan'/'continuity_obligations.py')
    require(stage.get('format')=='stage-1','camera needs registered stage-1');parent(entries,motion_id,stage_id)
    if not diagnostic:require(not entries[stage_id]['draft'] and not entries[motion_id]['draft'],'draft motion/stage cannot authorize non-diagnostic camera')
    import camera as C
    rig_bytes={}
    for who,ref in motion.get('skeletons',{}).items():
        hits=[i for i,r in entries.items() if r['kind']=='skeleton' and r['sha256']==ref['sha256']]
        if len(hits)==1:
            h,raw=regular(entries[hits[0]]['path'],'camera exact rig',capture=True);require(h==ref['sha256'],'camera rig bytes changed');rig_bytes[who]=raw
        elif hits or not diagnostic:raise Refused('camera requires exact selected registered rig for '+who)
    camera=C.solve_camera(stage,motion,width=width,height=height,sensor_width_mm=sensor_width_mm,rig_bytes=rig_bytes);clock=MotionClock.from_motion(motion)
    fresh(snap_path,snap_sha,entries)
    files={'camera.json':canon(camera)+b'\n'};source=dict(stage_id=stage_id,stage_artifact_sha256=entries[stage_id]['sha256'],motion_id=motion_id,motion_artifact_sha256=entries[motion_id]['sha256'])
    receipt=common_receipt('camera',diagnostic,snap_sha,entries,clock,stage,files,source)
    atomic_output(Path(output),{**files,'receipt.json':canon(receipt)+b'\n'});return receipt


def main(argv=None):
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--mode',choices=('stage','motion','camera','bundle'),default='bundle');p.add_argument('--inputs',required=True);p.add_argument('--plan');p.add_argument('--layout');p.add_argument('--stage');p.add_argument('--motion');p.add_argument('--skeleton',action='append',default=[]);p.add_argument('--model');p.add_argument('--output',required=True);p.add_argument('--diagnostic',action='store_true');p.add_argument('--width',type=int,default=1280);p.add_argument('--height',type=int,default=720);p.add_argument('--sensor-width-mm',type=float,default=36.);a=p.parse_args(argv)
    try:
        mapping={}
        for v in a.skeleton:
            require('=' in v,'skeleton argument must be KEY=ARTIFACT_ID');k,i=v.split('=',1);require(k not in mapping,'duplicate skeleton key');mapping[k]=i
        ks=dict(diagnostic=a.diagnostic,width=a.width,height=a.height,sensor_width_mm=a.sensor_width_mm)
        if a.mode=='stage':require(a.plan and a.layout,'stage needs --plan and --layout');receipt=run_stage(a.inputs,a.plan,a.layout,a.output,diagnostic=a.diagnostic)
        elif a.mode=='camera':require(a.stage and a.motion,'camera needs --stage and --motion');receipt=run_camera(a.inputs,a.stage,a.motion,a.output,**ks)
        else:require(a.plan and a.layout and a.model and mapping,'motion/bundle requires plan/layout/model/skeletons');receipt=run(a.inputs,a.plan,a.layout,mapping,a.model,a.output,stage_id=a.stage,mode=a.mode,**ks)
        print(json.dumps(dict(status='WRITTEN-DIAGNOSTIC-GEOMETRY',outputs=receipt['outputs'],production_approval=False)));return 0
    except (Refused,ValueError,KeyError,TypeError,AttributeError,ArithmeticError,OSError) as e:
        print(json.dumps(dict(format='motion-worker-refused-1',why=str(e),production_approval=False)),file=sys.stderr);return 2

if __name__=='__main__':sys.exit(main())
