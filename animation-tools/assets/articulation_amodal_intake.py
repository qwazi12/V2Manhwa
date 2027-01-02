"""External independent amodal mask intake. No renderer mask or automatic alpha
extraction. A separately enrolled reviewer signs the exact supplied packet
and source owner signs current project/source + media stage. No new observer,
provider, image creation or signing in this module.
"""
import base64,re,sys
from types import MappingProxyType
from pathlib import Path
_ROOT=Path(__file__).resolve().parents[1]
if str(_ROOT) not in sys.path:sys.path.insert(0,str(_ROOT))
if str(_ROOT/'studio') not in sys.path:sys.path.insert(0,str(_ROOT/'studio'))
from assets import articulation_observer as AO,design_adoption as DA
from assets.design_paths import root_path
from finish import production_cels as PC,production_cel_worker as CW
from motion import worker as W
from studio import media_authority as MA,signer as SG
from studio.art_terminal_verifier import signed
from manifest import Manifest
PACKET='articulation-amodal-review-packet';PACKET_FORMAT='articulation-amodal-review-packet-1'
SOURCE=AO.AMODAL_SOURCE;MASK=AO.AMODAL
SOURCE_RULE='articulation-amodal-intake-source-2';MASK_RULE='articulation-amodal-intake-mask-1'
PACKET_REVIEW='independent-amodal-packet-review';PACKET_REVIEW_RULE='independent-amodal-packet-review-1'
MODES=(SOURCE,MASK)
MAX_ENCODED=64*1024*1024
# Shipped immutable enrollment; no project file, fixture or runtime callback can grant authority.
EVALUATORS=MappingProxyType({})
class Hold(ValueError):pass
def need(ok,msg):
    if not ok:raise ValueError(msg)

def declaration(mode,id,group):
    need(mode in MODES and DA.plain(id) and W.ishex(group),'exact amodal intake declaration')
    return dict(id=id,kind=mode,path=('amodal-source-'+group+'.json') if mode==SOURCE else ('amodal-'+group+'.png'))
def validate_declaration(mode,o):
    need(type(o) is dict and set(o)=={'id','kind','path'} and o['kind']==mode and mode in MODES and DA.plain(o['id']) and type(o['path']) is str,'invalid exact amodal intake output')
    pat=r'amodal-source-([a-f0-9]{64})\.json' if mode==SOURCE else r'amodal-([a-f0-9]{64})\.png'
    match=re.fullmatch(pat,o['path']);need(match is not None,'noncanonical amodal intake output');return match.group(1)

def packet_scope(job,pin,layer,packet):
    """Exact metadata/bytes shape. Independent reviewer authority checked
    separately against the current registered packet; no renderer-derived
    evidence may count just because these fields are present.
    """
    need(type(packet) is dict and set(packet)=={'format','job','layer','picture','unit','method','evaluator','annotation','receipt','mask_sha256','mask_base64'},'invalid independent packet fields')
    unit='.'.join(layer['draws'][k] for k in ('actor','side','part'));need(unit in job['units'] and PC.pin(layer) in job['layers'],'foreign posed layer')
    need(packet['format']==PACKET_FORMAT and packet['job']==pin and packet['layer']==PC.pin(layer) and packet['picture']==job['picture'] and packet['unit']==unit,'packet belongs to another pose/layer/picture or unit')
    need(packet['method']=='independent-expected-silhouette-observation' and type(packet['annotation']) is dict and set(packet['annotation'])=={'method','tool','source_description','renderer_mask_used','hidden_regions'} and packet['annotation']['method']=='manual-independent-silhouette-annotation' and packet['annotation']['renderer_mask_used'] is False,'not independently annotated amodal source')
    for k in ('tool','source_description'):need(type(packet['annotation'][k]) is str and 0<len(packet['annotation'][k])<=1000,'missing independent evaluator method/tool/source documentation')
    if packet['annotation']['hidden_regions']!='fully-resolved-independent':raise Hold('hidden amodal shape uncertain; independent evidence incomplete')
    need(type(packet['evaluator']) is str and 0<len(packet['evaluator'])<=200,'missing independent evaluator identity')
    b=packet['mask_base64'];need(type(b) is str and 0<len(b)<=MAX_ENCODED,'amodal packet mask bytes exceed limits')
    raw=base64.b64decode(b,validate=True);need(raw and base64.b64encode(raw).decode()==b and W.sha(raw)==packet['mask_sha256'],'actual supplied mask digest mismatch')
    return unit,raw

def receipt_facts(project,job,pin,layer,P):
    r=P['receipt'];need(type(r) is dict and set(r)=={'format','evaluator','key_id','event','time','sig','inputs','isolation_evidence_sha256'} and r['format']=='independent-amodal-acquisition-receipt-1','invalid independent evaluator receipt')
    need(r['evaluator']==P['evaluator'] and r['inputs']==[job['picture'],job['job_set']] and W.ishex(r['isolation_evidence_sha256']),'independent acquisition must be blind to rendered group layers/masks and see only exact picture and approved job geometry')
    return SG.facts('independent-amodal-acquisition',project=project,artifact=pin['id'],sha256=P['mask_sha256'],gate='independent-amodal-acquisition',rule_version=PACKET_FORMAT,decision='observed',evidence=SG.digest(dict(job=pin,layer=PC.pin(layer),unit=P['unit'],inputs=r['inputs'],isolation_evidence_sha256=r['isolation_evidence_sha256'],annotation=P['annotation'],mask_sha256=P['mask_sha256'])),signer=r['evaluator'],key_id=r['key_id'],event=r['event'],time=r['time'])

def verify_evaluator(m,job,pin,layer,P,verdict):
    r=P['receipt'];f=receipt_facts(m.project,job,pin,layer,P);e=EVALUATORS.get(P['evaluator'])
    if e is None:raise Hold('no enrolled independently tested blind amodal evaluator')
    need(m.trust.resolve()==SG.PINNED.resolve() and e=={'key_id':r['key_id'],'isolation_evidence_sha256':r['isolation_evidence_sha256'],'method':'manual-independent-silhouette-annotation'},'unevaluated or fixture external evaluator')
    need(verdict['by']!=P['evaluator'] and verdict['key_id']!=r['key_id'],'reviewer must be independent and separate from evaluator')
    need(SG.verify(f,r['sig'],m.trust,'reviewer')=='reviewer' and not SG.counts(f,r['sig'],m.trust,'reviewer',m.ledger()),'independent acquisition receipt invalid')
    m.keep_events()
    return W.sha(W.canon(r))

def source_doc(job,pin,layer,packet_pin,packet,verdict):
    u,raw=packet_scope(job,pin,layer,packet)
    need(verdict['by']!=packet['evaluator'],'evaluator cannot review its own packet')
    return dict(format=SOURCE_RULE,job=pin,layer=PC.pin(layer),picture=job['picture'],unit=u,mask_sha256=W.sha(raw),method=packet['method'],packet=packet_pin,review_sha256=W.sha(W.canon(verdict)),acquisition_receipt_sha256=W.sha(W.canon(packet['receipt'])),authority='INDEPENDENT_MANUAL_AMODAL_PACKET_ONLY',production_release=False)

def private_packet_path(m,p):
    p=Path(p);root=Path(m.root).resolve()/'private-amodal-inputs'
    need(p.is_absolute() and p.resolve(strict=True)==p and p.parent==root and p.is_file() and not p.is_symlink() and p.suffix=='.json' and DA.plain(p.stem),'packet must be exact private input file under current manifest root')
    need(p.stat().st_size<=MAX_ENCODED+1024*1024 and p.stat().st_mode & 0o077 == 0,'external packet must be bounded private file (owner access only)')
    return p

def register_packet_root(m,project,root,stage_id,expected_sha256):
    """Explicit source-registration operation only, on owner-designated local
    private packet declaration. Hash only (no decode/copy/review/approval).
    New source scope must subsequently be signed by actual owner. Routine
    runner never invokes this helper or silently registers a packet.
    """
    need(project.get('name')==m.project and W.ishex(expected_sha256),'exact project/owner supplied packet digest required')
    rows=[s for s in project.get('stages',[]) if s.get('id')==stage_id and s.get('kind')==PACKET and 'run' not in s]
    need(len(rows)==1 and len(rows[0].get('files',[]))==1,'exact given packet stage required')
    p=private_packet_path(m,Path(root)/rows[0]['files'][0]);need(W.sha(p.read_bytes())==expected_sha256,'owner supplied packet hash differs')
    i=PACKET+':'+p.stem;old=m.d['artifacts'].get(i)
    need(old is None or old['kind']==PACKET and m.file(i).resolve()==p,'packet id collision')
    m.register(i,PACKET,root_path(m.root,p),note='explicit independent private packet root; owner source approval required');need(m.d['artifacts'][i]['sha256']==expected_sha256,'packet changed during source registration; current permission must remain blocked');return i

def registered_packet(m,p):
    p=private_packet_path(m,p);i=PACKET+':'+p.stem;a=m.d['artifacts'].get(i)
    need(a is not None and a['kind']==PACKET and not a.get('draft') and not a['parents'] and not a.get('guard_parents') and m.file(i).resolve()==p and m.source_ok(),'exact packet must already be registered and current source permission signed')
    return i

def roles(m,c,rec,selected,guards,mode):
    ids=[i for i in selected if rec[i][1]['kind']!='code'];ji=DA._role(rec,ids,AO.JOB);li=DA._role(rec,ids,AO.AP.LAYER);pi=DA._role(rec,ids,PACKET)
    need(DA.approved_live(m,ji,'observer-job') and DA.approved_live(m,li,'pose-layer'),'current exact pose group/join not accepted')
    PC.approved(c,m,[*selected,*guards])
    a=rec[pi][1];need(not a.get('draft') and m.source_ok(),'current owner-authorized independent packet required')
    need(not any(rec[i][1]['kind']=='articulation-renderer-mask' for i in ids+[x for j in [*selected,*guards] for x in m._all_upstream(j)] if i in rec),'renderer mask cannot substitute independent amodal packet')
    J=DA._read(rec,ji);pin=PC.pin(rec[ji][1]);la=rec[li][1]
    need(J['picture']['id'] in m._upstream(ji) and li in m._upstream(ji),'observer job missing exact selected layer/picture ancestry')
    sv=signed(m,a,PACKET_REVIEW,PACKET_REVIEW_RULE,'reviewer')
    if a['parents']:
        from studio import typed_pose_intake as I
        need(PC.selected(a)==[ji,li,J['picture']['id']],'different derived observer, layer or picture')
        P=I.verify_derived(m,c,rec,pi)
    else:
        need(not a.get('guard_parents'),'independent source packet cannot have guards')
        p=private_packet_path(m,rec[pi][0]);need(registered_packet(m,p)==pi,'wrong current private packet root')
        P=DA._read(rec,pi)
    packet_scope(J,pin,la,P);verify_evaluator(m,J,pin,la,P,sv);D=source_doc(J,pin,la,PC.pin(a),P,sv)
    if mode==SOURCE:need(set(ids)=={ji,li,pi},'wrong exact amodal source selected roles')
    else:
        si=DA._role(rec,ids,SOURCE);need(set(ids)=={ji,li,pi,si} and {ji,li,pi}<=m._upstream(si) and DA.approved_live(m,si,'amodal-intake-source') and DA._read(rec,si)==D,'wrong exact independently verified source predecessor')
    return J,la,D,P,sv

def derive(m,c,rec,selected,guards,declared,mode):
    J,la,D,P,sv=roles(m,c,rec,selected,guards,mode)
    need(declared==declaration(mode,declared['id'],la['draws']['item']),'wrong exact amodal group output path')
    if mode==SOURCE:return W.canon(D)+b'\n'
    return packet_scope(J,D['job'],la,P)[1]

def stage(m,root,project,selected,guards,output,declared,*,mode,approved_media=False):
    need(mode in MODES and approved_media is True,'explicit future approved amodal media intake required');MA.active(mode)
    p=CW.attempt_folder(m,output);live,c,rec=CW.selected_tree(m,root,project,selected,guards)
    raw=derive(live,c,rec,selected,guards,declared,mode)
    CW.snapshot_same(live,c,rec,selected,guards);MA.active(mode);CW.attempt_folder(live,p);W.atomic_output(p,{declared['path']:raw})
    f=p/declared['path']
    try:CW.snapshot_same(live,c,rec,selected,guards);MA.active(mode);need(W.sha(f.read_bytes())==W.sha(raw),'staged amodal intake bytes changed')
    except Exception:
        if f.is_file() and not f.is_symlink() and W.sha(f.read_bytes())==W.sha(raw):f.unlink()
        raise
    return dict(mode=mode,output=dict(declared,sha256=W.sha(raw)),provider_authorized=False,production_release=False)

def verify_source(m,c,rec,src):
    """Exact underlying enrolled reviewer packet verdict, not a second owner
    or reviewer approval on deterministic metadata."""
    a=rec[src][1];s=[r['id'] for r in a['parents']];g=[r['id'] for r in a.get('guard_parents',[])]
    J,la,D,P,sv=roles(m,c,rec,s,g,SOURCE)
    need(DA.approved_live(m,src,'amodal-intake-source') and DA._read(rec,src)==D,'stale independently verified amodal source')
    return D,sv

def gate(c):
    a=c.m.d['artifacts'][c.id];mode=a['kind'];rule,rv={SOURCE:('AMI-01',SOURCE_RULE),MASK:('AMI-02',MASK_RULE)}[mode]
    def row(v,msg):return [dict(rule=rule,verdict=v,entity=c.id,shot='all',unit='item',units=[c.id] if v=='PASS' else [],missing_units=[] if v=='PASS' else [c.id],observed=msg,expected='exact privately supplied independent reviewer packet and same current source/mask bytes',evidence=dict(kind='declared' if v=='NEEDS REVIEW' else 'measured',source='current exact independent signed amodal packet',checker='assets/articulation_amodal_intake.py',checker_version=rv,artifact=c.id,version=a['version'],fingerprint=a['fp'],sha256=a['sha256']))]
    try:
        m=Manifest(c.m.path,project=c.m.project,trust=c.m.trust);full=PC.exact(m,c,c.id);a=full[c.id][1];rec={i:x for i,x in full.items() if i!=c.id};s=[r['id'] for r in a['parents']];g=[r['id'] for r in a.get('guard_parents',[])];o=dict(id=c.id,kind=mode,path=c.file.name)
        need(not a['draft'] and c.file.read_bytes()==derive(m,c,rec,s,g,o,mode),'wrong independently acquired amodal data bytes')
        need(PC.exact(Manifest(m.path,project=m.project,trust=m.trust),c,c.id)==full,'amodal scope changed')
        return row('PASS','exact current separately signed external packet bytes only; alpha/assembly proof downstream')
    except (Hold,AO.Hold,PC.Hold) as e:return row('NEEDS REVIEW',str(e)[:250])
    except (Exception,SystemExit):return row('FAIL','invalid current independent amodal intake')
REGISTRY=[dict(id=i,family='independent-pose-observation',purpose=p,applies_to=['studio'],inputs=[AO.JOB,AO.AP.LAYER,PACKET,SOURCE,MASK],unit='item',tolerance='exact current enrolled reviewer packet, current source owner, same mask bytes',tolerance_source='manual independent reviewer mask supplied separately from renderer',department='character',severity='blocking',checker='assets/articulation_amodal_intake.py:gate',controls=[],faults=['f_articulation_amodal_intake:test_packet','f_articulation_amodal_intake:test_unauthorized'],note='No actual packet or independent reviewer enrolled, future signed media only') for i,p in [('AMI-01','verified external signed packet source'),('AMI-02','exact supplied amodal mask bytes')]]

def main(argv=None):
    import argparse
    ap=argparse.ArgumentParser(description='Explicit owner-designated private amodal packet hash-only source registration; never signs/decodes/launches')
    ap.add_argument('--project',required=True);ap.add_argument('--project-sha256',required=True)
    ap.add_argument('--manifest',required=True);ap.add_argument('--stage',required=True);ap.add_argument('--input-sha256',required=True)
    x=ap.parse_args(argv);p=Path(x.project).resolve(strict=True);need(p.is_file() and W.ishex(x.project_sha256),'exact project file/hash required')
    b=p.read_bytes();need(W.sha(b)==x.project_sha256,'project bytes changed');project=W.exact_json(b,'private intake project')
    mpath=Path(x.manifest).resolve(strict=True);need(mpath.is_file(),'existing manifest required')
    m=Manifest(mpath,project=project['name'],trust=SG.PINNED)
    i=register_packet_root(m,project,_ROOT,x.stage,x.input_sha256)
    print(W.canon(dict(artifact=i,sha256=m.d['artifacts'][i]['sha256'],owner_source_approval_required=True,production_release=False)).decode())
if __name__=='__main__':main()
