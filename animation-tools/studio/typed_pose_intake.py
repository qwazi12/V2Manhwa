"""Private, derived intake of an existing blind annotation under its original grant.

The selector sees only filenames and current pins. This worker never invokes an
evaluator. The supplied receipt must name exactly the picture and job set.
A staged packet is not approved. The registered reviewer and independently
enrolled evaluator are checked before any downstream use.
"""
from pathlib import Path
import re

from assets import articulation_amodal_intake as AMI, articulation_raster as PR
from studio import media_authority as MA, production_contract as PC

AO, CEL, CW, W, need = AMI.AO,AMI.PC,AMI.CW,AMI.W,PC.need
MODE = 'typed-pose-amodal-intake'
WORKER = 'studio/typed_pose_intake.py'
KINDS = (AO.JOB,AO.AP.LAYER,AO.AP.PICTURE)
_PATTERN = re.compile(r'([0-9a-f]{64})-([0-9a-f]{64})\.json')


def scope_digest(project,event,job,layer,picture):
    """Identity of one original observer task, never a source registration."""
    pins = [job,layer,picture]
    need(PC.ident(project) and type(event) is str and event and len({p['id'] for p in pins})==3,
         'current source event and distinct pose inputs required')
    for pin,kind in zip(pins,KINDS,strict=True):
        need(pin==CEL.pin(pin) and pin['kind']==kind and PC.ident(pin['id'])
             and type(pin['version']) is int and pin['version']>0
             and PC.hash_ok(pin['fp']) and PC.hash_ok(pin['sha256']),
             'wrong live observer, layer or picture pin')
    return PC.digest([MODE,project,event,*pins])


def identity(scope_sha256,packet_sha256):
    need(PC.hash_ok(scope_sha256) and PC.hash_ok(packet_sha256),'exact packet and intake scope required')
    return 'tpi-'+PC.digest([MODE,scope_sha256,packet_sha256])[:40]


def declaration(sid,scope_sha256,packet_sha256):
    need(sid==identity(scope_sha256,packet_sha256),'noncanonical pose intake identity')
    return dict(id=sid,kind=AMI.PACKET,path=scope_sha256+'-'+packet_sha256+'.json')


def validate_declaration(o):
    match = _PATTERN.fullmatch(o['path'])
    need(match and o==declaration(o['id'],*match.groups()),'wrong derived packet path or scope')
    return match.groups()


def proposal(scope_sha256,packet_sha256,inputs):
    sid = identity(scope_sha256,packet_sha256)
    need(len(inputs)==len(set(inputs))==3 and all(PC.ident(i) for i in inputs),
         'exact three actor pose inputs required')
    return dict(id=sid,mode=MODE,inputs=list(inputs),needs=list(inputs),
                params=dict(output_id=sid,scope_sha256=scope_sha256,packet_sha256=packet_sha256))


def _folder(m):
    home = Path(m.root).resolve(strict=True)
    need(home.is_dir() and not home.stat().st_mode & 0o077,'owner-private project output required')
    folder = home/'private-amodal-inputs'
    need(not folder.is_symlink() and folder.resolve()==folder,'aliased independent packet folder')
    return folder


def _match(m,scope_sha256):
    need(PC.hash_ok(scope_sha256),'exact actor packet selector required')
    folder = _folder(m)
    if not folder.exists():
        return None
    need(folder.is_dir(),'invalid independent packet directory')
    hits = [p for p in folder.iterdir() if p.name.casefold().startswith(scope_sha256+'-')]
    if not hits:
        return None
    need(len(hits)==1 and _PATTERN.fullmatch(hits[0].name) and hits[0].name.startswith(scope_sha256+'-'),
         'ambiguous, malformed or repeated independent packet')
    return hits[0]


def discover(m,scope_sha256):
    """Only inspect the names under the already-authorized actor scope."""
    from assets import generated_design_observation as GO
    MA.active(GO.C3)
    p = _match(m,scope_sha256)
    return _PATTERN.fullmatch(p.name).group(2) if p else None


def _private(m,project,declared):
    MA.active(MODE)
    MA.require(m,project,MODE,declared)
    scope,expected = validate_declaration(declared)
    p = _match(m,scope)
    need(p and p.name==declared['path'] and not p.is_symlink() and p.resolve(strict=True)==p
         and p.is_file() and p.stat().st_nlink==1 and not p.stat().st_mode & 0o077
         and 0<p.stat().st_size<=AMI.MAX_ENCODED+1024*1024,'exact private independent packet required')
    actual,raw = W.regular(p,'independent packet',capture=True)
    need(actual==expected and len(raw)<=AMI.MAX_ENCODED+1024*1024,
         'independent packet changed after declaration')
    return raw


def _parents(m,ids,guards,declared):
    records = m.d['artifacts']
    scope,digest = validate_declaration(declared)
    need(len(ids)==len(set(ids))==3 and guards and all(records[i]['kind']=='code' for i in guards)
         and all(not records[i]['draft'] for i in ids)
         and scope==scope_digest(m.project,m.d['source']['event'],*(CEL.pin(records[i]) for i in ids)),
         'derived packet belongs to another source event, job, layer or picture')
    job,layer,picture = ids
    need({layer,picture}<=set(CEL.selected(records[job])) and layer in m._upstream(picture)
         and not any(records[j]['kind']==PR.RENDER_MASK
                     for i in [*ids,*guards] for j in {i,*m._all_upstream(i)}),
         'foreign observer parents or renderer mask in independent packet')
    need(all(AMI.DA.approved_live(m,i,g) for i,g in zip(ids,('observer-job','pose-layer','pose-picture'))),
         'current approved observer job, pose layer and picture required')
    return digest


def validate_packet(project,job,observer,layer,picture,packet):
    """Intake-only layer comparison. No evaluator input list is constructed here."""
    need(job['format']==AO.JOB_RULE and job['picture']==picture and picture['kind']==AO.AP.PICTURE
         and observer['kind']==AO.JOB and layer['kind']==AO.AP.LAYER,
         'substituted pose job, layer or picture')
    AMI.packet_scope(job,observer,layer,packet)
    AMI.receipt_facts(project,job,observer,layer,packet)
    # Equality alone would allow a boolean in place of version 1.
    need(PC.canon([packet['job'],packet['layer'],packet['picture'],packet['receipt']['inputs']])
         ==PC.canon([observer,CEL.pin(layer),picture,[picture,job['job_set']]]),
         'inexact acquisition or intake pins')


def stage(m,root,project,selected,guards,output,declared,*,approved_media=False):
    need(approved_media is True,'signed private packet intake required')
    MA.active(MODE)
    grant = MA.require(m,project,MODE,declared)
    need(AMI.EVALUATORS and m.source_ok(),'enrolled independent evaluator and original grant required')
    _folder(m)
    p = CW.attempt_folder(m,output)
    live,c,rec = CW.selected_tree(m,root,project,selected,guards)
    CEL.approved(c,live,[*selected,*guards])
    digest = _parents(live,selected,guards,declared)
    jid,lid,pid = selected
    raw = _private(live,project,declared)
    packet = W.exact_json(raw,'independent packet')
    validate_packet(live.project,AMI.DA._read(rec,jid),CEL.pin(rec[jid][1]),rec[lid][1],
                    CEL.pin(rec[pid][1]),packet)
    need(packet['evaluator'] in AMI.EVALUATORS,'unenrolled independent evaluator')
    CW.snapshot_same(live,c,rec,selected,guards)
    MA.active(MODE)
    CW.attempt_folder(live,p)
    W.atomic_output(p,{declared['path']:raw})
    f = p/declared['path']
    try:
        current = CW.snapshot_same(live,c,rec,selected,guards)
        need(MA.require(current,project,MODE,declared)==grant and _private(current,project,declared)==raw
             and W.regular(f,'staged independent packet')[0]==digest,'changed independent packet or grant')
    except Exception:
        if f.is_file() and not f.is_symlink() and W.regular(f,'staged independent packet')[0]==digest:
            f.unlink()
        raise
    return dict(mode=MODE,output=dict(declared,sha256=digest),provider_authorized=False,production_release=False)


def registered(m,project,i):
    """Exact derived output only. The ordinary given-packet path stays separate."""
    from studio import lineage as LN
    from studio.art_terminal_verifier import signed
    st, = [s for s in project['stages'] if s['id']==i]
    o, = st['makes']
    need(st['run']==['{py}',WORKER,MODE] and o['id']==i and not st.get('diagnostic')
         and st['needs']==st['inputs'] and not st.get('guard_inputs'),'not a typed pose intake')
    MA.require(m,project,MODE,o)
    _folder(m)
    a = m.d['artifacts'][i]
    ids,guards = CEL.selected(a),CEL.guarded(a)
    need(m.source_ok() and a['kind']==AMI.PACKET and a['draft'] is False and ids==st['inputs']
         and _parents(m,ids,guards,o)==a['sha256'] and LN.proven(m,i,st),
         'stale independent intake, receipt or original event')
    signed(m,a,AMI.PACKET_REVIEW,AMI.PACKET_REVIEW_RULE,'reviewer')
    return i


def verify_derived(m,c,rec,pi):
    """Verify both signatures on the registered, immutable packet before use."""
    from studio.art_terminal_verifier import signed
    registered(m,c.project,pi)
    path,a = rec[pi]
    jid,lid,pid = CEL.selected(a)
    need(path==m.file(pi).resolve() and all(rec[i][1]==m.d['artifacts'][i] for i in (pi,jid,lid,pid)),
         'different registered intake or observer ancestry')
    CEL.approved(c,m,[pi])
    digest,raw = W.regular(path,'registered independent packet',capture=True)
    need(digest==a['sha256'] and len(raw)<=AMI.MAX_ENCODED+1024*1024,'changed registered packet')
    packet = W.exact_json(raw,'independent packet')
    job,observer,layer = AMI.DA._read(rec,jid),CEL.pin(rec[jid][1]),rec[lid][1]
    validate_packet(m.project,job,observer,layer,CEL.pin(rec[pid][1]),packet)
    verdict = signed(m,a,AMI.PACKET_REVIEW,AMI.PACKET_REVIEW_RULE,'reviewer')
    AMI.verify_evaluator(m,job,observer,layer,packet,verdict)
    return packet
