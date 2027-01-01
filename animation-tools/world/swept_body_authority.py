"""Independent pre-motion material and continuous path calibration for SWB.

No authoring of source measurements and no simulation or visual proof. A
review packet commits exact anticipated native bytes semantically (only
relocated skeleton path labels excluded) without a motion->receipt cycle.
Source documents must pre-exist in the current owner-signed source grant;
separate enrolled author/reviewer sign the exact documentary roster.
"""
import copy,sys,math
from pathlib import Path
from itertools import combinations
from types import SimpleNamespace
import numpy as np
ROOT=Path(__file__).resolve().parents[1]
for p in (ROOT,ROOT/'character',ROOT/'studio',ROOT/'gates'):
    if str(p) not in sys.path:sys.path.insert(0,str(p))
from gates import swept_body as SWB,temporal as T
from motion import worker as W
from character import skeleton as SK
from finish import production_cels as PC,cel_on_record as CEL
from grey3d.motion3_clock import MotionClock
from plan import schema as X
PACKET='swept-body-source-review-2';MATERIAL='swept-body-material-source-1';PATH_SOURCE='swept-body-path-source-1';RULES='swept-body-calibration-2';WORKER='world/swept_body_authority.py'
GATE_RULES='swept-body-collision-3';NUMERIC='swept-body-calibrated-model-1';INTERPOLANT='SHORTEST_LOCAL_QUATERNION_LINEAR_ROOT_DEFINED_MODEL_ONLY'
need=PC.need;wait=PC.wait;EPS=SWB.EPS
def same(a,b):return W.canon(a)==W.canon(b)
def sha(x):return W.sha(W.canon(x))
def number(x):return type(x) in (int,float) and math.isfinite(x) and x>=0.
def vector(x):return type(x) is list and len(x)==3 and all(type(v) in (int,float) and math.isfinite(v) for v in x)
def text(x):return isinstance(x,str) and bool(x.strip())
def hexsha(x):return isinstance(x,str) and len(x)==64 and all(c in '0123456789abcdef' for c in x)
def keys(x,s,label):need(type(x) is dict and set(x)==set(s.split()),'wrong exact '+label+' schema')
def commitment(d):
    """Immutable semantic motion identity, ignoring only relocated file
    paths, including actual joints/rotations, source, clock, contacts,
    all geometry, solver and every sample/actor/presence field."""
    out=copy.deepcopy(d)
    for r in out['skeletons'].values():r.pop('path',None)
    return sha(out)

def pin(rec,i):return PC.pin(rec[i][1])
def data(rec,i):return W.exact_json(rec[i][0].read_bytes(),'exact swept source '+i)
def current_id(rec,p,kind,scope):
    i=p['id'];need(i in scope and i in rec and rec[i][1]['kind']==kind and same(p,pin(rec,i)) and not rec[i][1]['draft'],'missing, stale, foreign or draft exact swept source '+str(i));return i

def work(P,S,rigs,expected):
    """Exact source and anticipated numeric scope, no invented data.
    rigs maps source actor to (raw skeleton SHA, validated SK.Skeleton)."""
    need(P['format']=='plan-2' and P['plan_sha256']==X.sha({k:v for k,v in P.items() if k!='plan_sha256'}) and S['format']=='stage-1' and S['source']['plan_sha256']==P['plan_sha256'],'stage/source plan not exact current')
    need(hexsha(expected),'anticipated native commitment required')
    cast={r['id']:r for r in S['people']};need(set(cast)==set(P['presence'])==set(rigs),'exact full source actor/rig roster required')
    cl=MotionClock(S['hz'],S['samples_n'])
    return dict(plan_sha256=P['plan_sha256'],stage_sha256=sha(S),motion_commitment=expected,hz=S['hz'],interval_start_i=[0,cl.terminal_i],actors={a:dict(rig_sha256=r[0],parts=sorted(r[1].parts),joints=list(SK.JOINTS)) for a,r in sorted(rigs.items())})

def common(d,w,capture):
    need(d['capture_class']==capture and d['plan_sha256']==w['plan_sha256'] and d['stage_sha256']==w['stage_sha256'] and d['motion_commitment']==w['motion_commitment'] and d['hz']==w['hz'] and d['interval_start_i']==w['interval_start_i'],'measurement belongs to another exact source, clock, pose or continuous path')
    need(text(d['instrument']) and text(d['source_identity']) and text(d['method']) and text(d['source_reference']),'independent documentary measurement origin/method missing')
    if capture=='INDEPENDENT_MEASURED':
        methods={'CALIBRATED_RIGID_OUTER_ENVELOPE_OVER_CERTIFIED_POSES','INDEPENDENT_CERTIFIED_MODEL_OUTER_CONTAINMENT'} if d['format']==MATERIAL else {'CALIBRATED_CONTINUOUS_PATH_TRACKING_WITH_INTERVAL_ERROR','INDEPENDENT_CERTIFIED_EXACT_CONTINUOUS_INTERPOLANT'}
        wait(d['method'] in methods,'unsupported independent measurement/containment method; no nominal or simulation-success inference')

def validate(P,S,rigs,materials,path,expected,*,capture):
    """Pure exact scope validation; accepts fixture numeric control only
    under explicit synthetic class. Does not grant live source authority."""
    need(capture in ('SYNTHETIC_NUMERIC','INDEPENDENT_MEASURED'),'unknown measurement class')
    w=work(P,S,rigs,expected)
    need(set(materials)==set(rigs),'material source coverage must match all source actors')
    for who,doc in materials.items():
        keys(doc,'format capture_class plan_sha256 stage_sha256 motion_commitment hz interval_start_i actor rig_sha256 material_coverage instrument source_identity method source_reference parts joints','material source')
        need(doc['format']==MATERIAL and doc['actor']==who and doc['rig_sha256']==rigs[who][0] and doc['material_coverage']=='FULL_PHYSICAL_PART_OVER_EVERY_CERTIFIED_POSE','foreign actor, rig or incomplete material envelope scope')
        common(doc,w,capture);sk=rigs[who][1]
        need(set(doc['parts'])==set(sk.parts),'missing or extra material part envelope')
        for part,x in doc['parts'].items():
            keys(x,'frame a_m b_m radius_m envelope_error_m evidence_ref','part envelope')
            need(x['frame']==sk.parts[part]['frame'] and vector(x['a_m']) and vector(x['b_m']) and number(x['radius_m']) and x['radius_m']>0 and number(x['envelope_error_m']) and text(x['evidence_ref']),'unsupported independently measured rigid outer capsule '+who+'/'+part)
        # Local shared joint material union is an explicit independently
        # measured physical attachment region, not generic part overlap.
        for name,z in doc['joints'].items():
            keys(z,'parts joint radius_m evidence_ref','joint attachment')
            pair=z['parts'];need(type(pair) is list and len(pair)==2 and pair==sorted(set(pair)) and all(n in sk.parts for n in pair) and name=='|'.join(pair),'foreign or duplicate exact anatomical joint pair')
            need(z['joint'] in SWB.scope_attachments(sk,*pair) and number(z['radius_m']) and z['radius_m']>0 and text(z['evidence_ref']),'unsupported or unmeasured exact local joint union')
    keys(path,'format capture_class plan_sha256 stage_sha256 motion_commitment hz interval_start_i interpolant coverage instrument source_identity method source_reference actors','continuous path source')
    need(path['format']==PATH_SOURCE and path['interpolant']==INTERPOLANT and path['coverage']=='CONTINUOUS_NATIVE_INTERVAL_HAUSDORFF_BOUNDS_FOR_COMPLETE_CURRENT_ACTOR_ROSTER' and set(path['actors'])==set(rigs),'missing exact continuous path evidence or foreign model/actors')
    common(path,w,capture)
    for who,v in path['actors'].items():
        keys(v,'rig_sha256 part_axis_error_m joint_center_error_m lifecycle evidence_ref','actor continuous path bound')
        need(v['rig_sha256']==rigs[who][0] and v['lifecycle']=='PRESENT_THROUGH_ALL_NATIVE_INTERVALS' and text(v['evidence_ref']),'continuous lifecycle or exact rig bound unsupported')
        need(set(v['part_axis_error_m'])==set(materials[who]['parts']) and set(v['joint_center_error_m'])=={x['joint'] for x in materials[who]['joints'].values()},'missing or extra continuous axis/joint error bounds')
        need(all(number(x) for x in [*v['part_axis_error_m'].values(),*v['joint_center_error_m'].values()]),'invalid measured continuous path error bound')
    return w

def source_rig_map(P,S,M,base):
    out={}
    for who,row in M['skeletons'].items():
        p=Path(base)/row['path'];raw=p.read_bytes();need(W.sha(raw)==row['sha256'],'exact source rig changed')
        out[who]=(row['sha256'],SK.Skeleton(W.exact_json(raw,'actual exact swept source rig')))
    return out

def calibrated_actors(M,rigs,materials,path):
    """Exact independently supplied local outer bounds, inflated by actual
    source-capture error and continuous axis deviation. Never copy the
    old design proxy radius as a measured material field."""
    out={}
    for who,(h,sk) in rigs.items():
        doc=materials[who];v=path['actors'][who];parts={}
        for n,p in doc['parts'].items():
            r=p['radius_m']+p['envelope_error_m']+v['part_axis_error_m'][n]
            need(number(r) and r>0,'invalid expanded material radius')
            parts[n]=dict(frame=p['frame'],a=p['a_m'],b=p['b_m'],radius=r)
        # SK validates the exact original calibrated rig/topology. The
        # independent source geometry is a separate rigid envelope model,
        # never relabeled to change the skeletal original.
        proxy=SimpleNamespace(parts=parts,offset=sk.offset,fk_local=sk.fk_local)
        out[who]=SWB.Actor(M,who,proxy)
        wait(bool(np.all(out[who].use)),'source continuous actor lifecycle not independently covered; no interpolated entry/exit')
    return out

def trim(A,p,anchor,inner):
    """Fixed local trim around an independently measured shared socket.
    The trimmed outer capsule sphere is entirely inside the certified
    joint union even including its independent path/measurement errors.
    A whole-pair exemption is never allowed."""
    g=A.sk.parts[p];f=g['frame'];Z=np.zeros(3) if anchor==f else A.sk.offset[anchor] if SK.PARENT[anchor]==f else None
    if Z is None:return None
    end=[np.asarray(g[k]) for k in ('a','b')]
    hit=[i for i,v in enumerate(end) if SWB.norm(v-Z)<=1e-9]
    if len(hit)!=1 or inner<=0:return None
    k=hit[0];length=float(SWB.norm(end[1-k]-end[k]))
    if length<=inner:return False
    # Trim local endpoint exact and same for each interpolated frame.
    alpha=inner/length
    return k,alpha

def trimmed(points,spec):
    if spec is False:return []
    if spec is None:return None
    k,a=spec
    return [np.asarray([points[k]+a*(points[1-k]-points[k]),points[1-k]])] if points.ndim==2 else [np.stack([points[:,k]+a*(points[:,1-k]-points[:,k]),points[:,1-k]],axis=1)]

def outer_dist(A,p,B,q,x,y,joint):
    """Vectorized finite axis distance for actual expanded outer geometry.
    If two exact shared local rigid attachment calibrations are present,
    check material outside the certified shared socket union against the
    other full capsule in both directions. Never waive the entire pair.
    """
    batched=x.ndim==3
    def dist(a,b):return SWB.segdist(a[:,0],a[:,1],b[:,0],b[:,1]) if batched else SWB.segdist(*a,*b)
    if joint is None:return dist(x,y)
    a,b=joint
    xs,ys=trimmed(x,a),trimmed(y,b)
    if xs is None or ys is None or not xs and not ys:return None
    gaps=[dist(v,y) for v in xs]+[dist(x,v) for v in ys]
    return np.minimum.reduce(gaps)

def pair_proof(A,p,B,q,scope,path,source_rigs):
    x,r=A.parts[p];y,s=B.parts[q];R=r+s
    joint=None;scope_name='FULL_MATERIAL_OUTER'
    if A is B:
        z=scope[A.w]['joints'].get('|'.join(sorted((p,q))))
        if z:
            anchor=z['joint'];need(anchor in SWB.scope_attachments(source_rigs[A.w][1],p,q),'foreign anatomical attachment scope')
            # The actual shared union may shift from the model centre by
            # its independently measured bound; use the smaller guaranteed
            # region. Axis error already inflated into individual radii.
            region=z['radius_m']-path['actors'][A.w]['joint_center_error_m'][anchor]
            sa,sb=trim(A,p,anchor,region-r-EPS),trim(B,q,anchor,region-s-EPS)
            if sa is not None and sb is not None and sa is not False and sb is not False:joint=(sa,sb);scope_name='OUTSIDE_CERTIFIED_SHARED_SOCKET_UNION'
    d=outer_dist(A,p,B,q,x,y,joint)
    need(d is not None,'invalid calibrated joint geometry')
    D=(A.bounds[p]+B.bounds[q])/2
    clear=np.minimum(d[:-1],d[1:])-D>R+EPS
    def rec(i,lo,hi,depth):
        a,_,X=A.exact(i,lo);b,_,Y=B.exact(i,lo);c,_,Z=A.exact(i,hi);e,_,V=B.exact(i,hi)
        u=outer_dist(A,p,B,q,X[p],Y[q],joint);v=outer_dist(A,p,B,q,Z[p],V[q],joint)
        disp=(SWB.path_bound(A.sk.offset,a,c,A.sk.parts[p])+SWB.path_bound(B.sk.offset,b,e,B.sk.parts[q]))/2
        # A conservative outer envelope intersection already witnessed
        # cannot be certified disjoint by more samples. Held, not definite
        # material collision: only independently measured inner geometry
        # could prove actual penetrating material.
        if min(u,v)<=R+EPS:return False
        if min(u,v)-disp>R+EPS:return True
        if depth>=SWB.MAX_DEPTH:return False
        mid=(lo+hi)/2;return rec(i,lo,mid,depth+1) and rec(i,mid,hi,depth+1)
    for i in np.flatnonzero(~clear):
        if min(d[i],d[i+1])>R+EPS:clear[i]=rec(int(i),0.,1.,0)
    return dict(parts=[A.w+'/'+p,B.w+'/'+q],scope=scope_name,expanded_radius_m=[r,s],clear_intervals=[list(x) for x in T.runs(clear)],held_intervals=[list(x) for x in T.runs(~clear)],full_clear=bool(np.all(clear)))

def numeric(P,S,data,base,materials,path,*,capture):
    M=T.Motion(data,base);cl=MotionClock.from_motion(data);cl.require_ticks(M.samples)
    need(not M.skeleton_problem and not any(r['verdict']=='FAIL' for r in T.timeline(M)),'actual exact native clock/rig invalid')
    rigs=source_rig_map(P,S,data,base)
    if capture=='INDEPENDENT_MEASURED':
        wait(not any(sk.data.get('fixture') is True for _,sk in rigs.values()),'synthetic fixture rig is not actual independent material source')
    expected=commitment(data);w=validate(P,S,rigs,materials,path,expected,capture=capture)
    need(data['parents']['stage']==w['stage_sha256'] and data['hz']==w['hz'] and cl.terminal_i==w['interval_start_i'][1],'actual movement differs from source stage/clock')
    actors=calibrated_actors(M,rigs,materials,path)
    allparts=[(a,p) for a in actors.values() for p in sorted(a.parts)]
    pairs=[pair_proof(A,p,B,q,materials,path,rigs) for (A,p),(B,q) in combinations(allparts,2)]
    return dict(format=NUMERIC,work=w,capture_class=capture,pairs=pairs,full_clear=all(r['full_clear'] for r in pairs),native_samples=M.n,source_material_geometric_bound_only=True,physical_force_approved=False,visual_approved=False,production_release=False)

def semantic_signature_subject(d,stage=None):
    from world import swept_source_intent as SI
    subject=SI.signing_target(d['stage'])
    if stage is not None:need(stage['id']==subject['id'] and stage['version']==subject['version'],'foreign signed expected stage identity/version')
    return subject

def author_facts(d,project,stage=None):
    from studio import signer as SG
    stage=semantic_signature_subject(d,stage)
    return SG.facts(action='author-swept-body-material-and-path-semantic-intent',project=project,artifact=stage['id'],version=stage['version'],fingerprint=stage['fp'],sha256=stage['sha256'],gate='swept-body',rule_version=RULES,unit='actor',units=sorted(d['materials']),decision='authored-exact-material-continuous-measurement-and-expected-native-intent',evidence=sha({k:v for k,v in d.items() if k not in ('author_statement','approval')}))
def reviewer_facts(d,project,stage=None):
    from studio import signer as SG
    stage=semantic_signature_subject(d,stage)
    return SG.facts(action='review-swept-body-material-and-path-semantic-intent',project=project,artifact=stage['id'],version=stage['version'],fingerprint=stage['fp'],sha256=stage['sha256'],gate='swept-body',rule_version=RULES,unit='actor',units=sorted(d['materials']),decision='independently-reviewed-exact-material-continuous-measurement-and-expected-native-intent',evidence=sha({k:v for k,v in d.items() if k!='approval'}))
def verify_signers(d,project,stage,trust,ledger,source_owner_key=None):
    from studio import signer as SG
    from character.common import signature_problem
    author=d.get('author_statement');review=d.get('approval')
    wait(isinstance(author,dict) and isinstance(review,dict),'independently signed source measurement author/reviewer missing')
    def check(x,f,label):
        need(set(x)==set(SG.FORM)|{'sig'} and all(same(x[k],v) for k,v in f.items() if k not in ('signer','key_id','event','time')),'stale or foreign signed source '+label+' facts')
        need(not signature_problem(x,'reviewer',trust,ledger),'invalid enrolled '+label+' source signature')
        role=SG.verify({k:v for k,v in x.items() if k!='sig'},x['sig'],trust,'reviewer');need(role in ('owner','reviewer') if label=='author' else role=='reviewer','separate enrolled source reviewer required')
    check(author,author_facts(d,project,stage),'author');check(review,reviewer_facts(d,project,stage),'reviewer')
    need(text(d['author']) and d['author']==author['signer'] and author['signer']!=review['signer'] and author['key_id']!=review['key_id'] and author['event']!=review['event'],'self-reviewed, owner substitute, or shared source author key')
    if source_owner_key is not None:
        from studio import source_review_identity as SRI
        SRI.apart(review['key_id'],author['key_id'],source_owner_key)
    return True

def guard_roster(rec,guards):
    """Partition exact recognized raw pre-motion packet and documentary
    source refs only. Does not validate signatures or grant standing.
    Caller independently validates remaining guards by existing PCAL route."""
    packets=[]
    for i in guards:
        if rec[i][1]['kind']=='data' and rec[i][0].suffix=='.json':
            d=data(rec,i)
            if isinstance(d,dict) and d.get('format')==PACKET:packets.append((i,d))
    if not packets:return set()
    need(len(packets)==1,'duplicate swept material/path review packet')
    i,d=packets[0];ids=[i,d['path']['id'],*[r['id'] for r in d['materials'].values()]]
    need(len(ids)==len(set(ids)) and set(ids)<=set(guards),'missing or aliased selected guard documentary role')
    return set(ids)

def approved_source_root(m,rec,i):
    a=rec[i][1];by={x['id']:x for x in m.d['source']['scope']['inputs']}
    need(a['kind']=='data' and not a['draft'] and not a['parents'] and not a.get('guard_parents') and i in by and all(by[i][k]==a[k] for k in ('id','sha256','version','fp')),'material/path source document not exact original owner-signed source root')

def review_scope(m,c,rec,direct,guards,*,result_id=None):
    """Exact live pre-motion guard. Caller must independently freeze current
    selected + guard ancestry. No current signed packet -> not authorized.
    All non-swept guards remain for separate independent native verifier."""
    roster=guard_roster(rec,guards)
    if not roster:return None
    need(not set(direct)&set(guards) and all(j in rec for j in roster),'missing exact current selected and guard scope')
    ids=[i for i in roster if data(rec,i).get('format')==PACKET];need(len(ids)==1,'exact one source calibration review packet')
    i=ids[0];d=data(rec,i);keys(d,'format capture_class project_identity plan stage rigs materials path motion_commitment author author_statement approval','source review packet')
    wait(d['capture_class']=='INDEPENDENT_MEASURED','synthetic numeric fixture is not production source authority')
    from studio import signer as SG
    wait(m.trust.resolve()==SG.PINNED.resolve(),'disposable fixture trust cannot authorize actual body source calibration')
    wait(m.source_ok(),'current exact owner source grant absent')
    from world import swept_source_intent as SI
    bound=SI.bind(m,c,rec,direct,guards,i,expected_format=PACKET,result_id=result_id)
    p=bound['actual_plan']['id'];s=bound['actual_stage']['id'];P,S=data(rec,p),data(rec,s)
    a=rec[s][1];need(p in PC.selected(a),'source stage lacks exact selected current source plan')
    cast={v['id']:v for v in S['people']};need(set(d['rigs'])==set(cast)==set(d['materials']),'packet exact complete source actor census')
    # Independently verify the exact approved source layout actor->rig
    # identity rather than comparing display names or choosing by SHA alone.
    from motion import layout_approved as AAG
    layout=[j for j in direct if rec[j][1]['kind']=='metric-layout']
    need(len(layout)==1 and layout[0] in PC.selected(a),'actual stage selected source metric layout absent')
    l=layout[0];li=rec[l][1];need(not li['draft'] and p in PC.selected(li),'foreign source layout plan')
    local=bound.get('local_geometry')
    if local is None:
        cs=[j for j in PC.selected(li) if rec[j][1]['kind']==AAG.CONSTRAINT]
        need(len(cs)==1 and not rec[cs[0]][1]['draft'],'exact approved source adaptive constraints required')
        identity=data(rec,cs[0])['actors']
    else:
        need(local['profile']=='SOURCE_LOCAL_ORDINARY_GEOMETRY','foreign local physical source profile')
        identity=local['actors']
    need(set(identity)==set(cast),'actual approved metric actor identity roster differs')
    rig_full={who:SI.current_rig(m,rec,direct,q) for who,q in d['rigs'].items()}
    rig_ids={x[0] for x in rig_full.values()}
    need(rig_ids=={j for j in direct if rec[j][1]['kind']=='skeleton'},'foreign, absent or guard-only source rig')
    rigs={}
    for who,pin0 in d['rigs'].items():
        j,raw,_=rig_full[who]
        sk=SK.Skeleton(W.exact_json(raw,'exact pre-motion source rig'))
        wait(sk.data.get('fixture') is not True,'synthetic fixture rig cannot supply production collision authority')
        role=identity[who]
        need(role['skeleton']==cast[who]['skeleton'] and role['skeleton_sha256']==pin0['sha256'] and role['character_id']==sk.character,'source stage actor identity/rig mapping not established')
        if local is None:need(j in PC.selected(li),'source layout did not select exact same rig artifact identity')
        else:need(role['rig']==rig_full[who][2],'source-local metric review and ordinary actor binding did not select exact same rig artifact identity')
        rigs[who]=(pin0['sha256'],sk)
    # No root packet/observation can depend on the movement being authorized.
    for j in roster:
        approved_source_root(m,rec,j);need(result_id is None or result_id not in m._all_upstream(j),'cyclic self-certified movement source')
    materials={}
    for who,q in d['materials'].items():
        j=current_id(rec,q,'data',roster);materials[who]=data(rec,j)
    j=current_id(rec,d['path'],'data',roster);path=data(rec,j)
    validate(P,S,rigs,materials,path,d['motion_commitment'],capture=d['capture_class'])
    verify_signers(d,m.project,a,m.trust,m.ledger(),m.d['source']['key_id'])
    PC.approved(c,m,[p,l,s,*sorted(rig_ids),*sorted(roster)])
    return dict(plan=P,stage=S,materials=materials,path=path,expected_motion=d['motion_commitment'],rigs={a:x[0] for a,x in rigs.items()},packet_sha256=rec[i][1]['sha256'],guard_ids=sorted(roster),record_scope=rec,actual_target=bound,actual_rig_pins={who:q[2] for who,q in rig_full.items()})

def live_review(c):
    from manifest import Manifest
    m=Manifest(c.m.path,project=c.m.project,trust=c.m.trust);a=m.d['artifacts'][c.id]
    guards=PC.guarded(a);direct=PC.selected(a)
    if not any(m.d['artifacts'].get(i,{}).get('kind')=='data' for i in guards):return None
    rec=PC.exact(m,c,c.id);need(all(c.m.d['artifacts'].get(i)==r for i,(_,r) in rec.items()),'current swept source context changed')
    result=review_scope(m,c,rec,direct,guards,result_id=c.id)
    if result is not None:
        # GS commits current verified detached event ledger before
        # publishing a witness. Merge only accepted exact facts into its
        # original manifest session; no verdict/signature is authored here.
        current=c.m.ledger();accepted=m.ledger()
        need(all(k not in current or current[k]==v for k,v in accepted.items()),'signed swept-source event reuse differs from accepted facts')
        current.update(accepted)
    return result

def adjudicate(c,data,base,rows,authority):
    """Replace only the exact SWB02 held material/path scope after actual
    full independently calibrated proof. Original numerical FAIL remains."""
    if any(r['verdict']=='FAIL' for r in rows):return rows
    now=live_review(c);wait(now is not None and now['packet_sha256']==authority['packet_sha256'] and now['record_scope']==authority['record_scope'] and now['actual_target']==authority['actual_target'] and now['actual_rig_pins']==authority['actual_rig_pins'],'current independent swept source authority changed')
    need(commitment(data)==now['expected_motion'] and {a:r['sha256'] for a,r in data['skeletons'].items()}==now['rigs'],'actual native movement/rig not the independently reviewed continuous source path')
    result=numeric(now['plan'],now['stage'],data,base,now['materials'],now['path'],capture='INDEPENDENT_MEASURED')
    latest=live_review(c);need(latest is not None and latest['packet_sha256']==now['packet_sha256'] and latest['record_scope']==now['record_scope'] and latest['actual_target']==now['actual_target'] and latest['actual_rig_pins']==now['actual_rig_pins'],'source or actual movement changed during calibrated proof')
    held=[q for q in result['pairs'] if not q['full_clear']]
    prior=[q for q in rows if q['rule']=='SWB-02'];need(len(prior)==1 and prior[0]['verdict']=='NEEDS REVIEW' and prior[0]['evidence']['kind']=='declared' and set(prior[0]['missing_units'])=={'actual-continuous-path','calibrated-material-contact'},'unexpected prior SWB02 scope')
    r=copy.deepcopy(prior[0]);r.update(calibrated_scope_sha256=sha(result),calibrated_source_review_sha256=now['packet_sha256'],calibrated_actual_target_sha256=sha(now['actual_target']),calibrated_actual_rig_pins_sha256=sha(now['actual_rig_pins']),calibrated_pair_count=len(result['pairs']),held_pair_count=len(held))
    if held:
        r['observed']='independently calibrated expanded material/path envelope still unresolved: '+str([(q['parts'],q['held_intervals'][:2]) for q in held[:4]])
    else:
        r.update(verdict='PASS',units=['actual-continuous-path','calibrated-material-contact'],missing_units=[],observed='complete exact independently calibrated continuous body-material envelope clearance on the verified source path; actual force, soft tissue outside certified geometry and visual approval not inferred')
        r['evidence'].update(kind='measured',source='actual full native numerical replay of independent signed material outer/path bounds and exact known local calibrated shared socket regions')
    return [r if q['rule']=='SWB-02' else q for q in rows]

def _authority_gate(c):
    """Actual whole motion gate wrapper, original SWB01/02 preserved unless
    exact signed source and actual calibrated proof resolve the same scope."""
    rows=SWB.gate(c)
    if any(x['verdict']=='FAIL' for x in rows):return rows
    try:
        a=live_review(c)
        if a is None:return rows
        import bodies
        return bodies.checked_motion(c,lambda d,root:adjudicate(c,d,root,rows,a))
    except PC.Hold as exc:
        r=copy.deepcopy(rows[-1]);r['observed']+='; '+str(exc);return [*rows[:-1],r]
    except (Exception,SystemExit) as exc:
        r=copy.deepcopy(rows[-1]);r.update(verdict='FAIL',observed='invalid current independent swept-body source authority: '+str(exc));r['evidence']['kind']='measured';return [*rows[:-1],r]

def authority_gate(c):
    rows=_authority_gate(c)
    for r in rows:
        # Keep the original numerical checker provenance and explicit
        # current policy version. The source/material resolution belongs
        # to this independent source checker, never to the old proxy.
        r['evidence']['checker_version']=GATE_RULES
        if r['rule']=='SWB-02':r['evidence']['checker']=WORKER
    return rows
