"""Source-grounded face/eye/hand performance and shared-grid drawing requests.

No facial pixels or phonemes are synthesized. Native state is replayed from
exact source plan, camera/projection is a visibility proxy (not occlusion), and
expression/eye changes demand distinct drawing work even when body joints stay
still. Candidate pack metadata never constitutes approval. Current registered
route may use genuinely witnessed references, but new cels remain HOLD.
"""
import copy,hashlib,json,math,re,sys
from fractions import Fraction
from pathlib import Path
import numpy as np
ROOT=Path(__file__).resolve().parents[1]
for d in (ROOT,ROOT/'plan',ROOT/'studio',ROOT/'gates',ROOT/'character',ROOT/'grey3d',ROOT/'finish'):
    if str(d) not in sys.path:sys.path.insert(0,str(d))
from plan import schema as X,planner as PP,story
from motion import worker as W,camera as CAM,performance as PERF
from finish import xsheet as XS
from grey3d.motion3_clock import MotionClock,exact_index
from studio import project_factory as PF

FORMAT='performance-exposure-1';VERSION=1;RATES=(24,48,60)
class Refused(ValueError):pass
def need(ok,msg):
    if not ok:raise Refused(msg)
def digest(b):return hashlib.sha256(b).hexdigest()
def canon(d):return json.dumps(d,sort_keys=True,separators=(',',':'),ensure_ascii=False,allow_nan=False).encode()
def pair(q):q=Fraction(q);return [q.numerator,q.denominator]
SEMANTICS={'relieved':'relief','angry':'anger','afraid':'fear','frightened':'fear','happy':'happy','sad':'sad','worried':'worry','surprised':'surprise','calm':'neutral','grateful':'warm','warm':'warm','tired':'tired','proud':'pride','nervous':'nervous','shocked':'shock','knowing':'knowing','puzzled':'puzzled'}
ROLE={X.LEX['expressions'][k]:v for k,v in SEMANTICS.items()}
ROLE.update({'at rest':'neutral','a smile':'smile'})
def expression_role(value):
    """Exact semantic role slug, not a prose string or guessed synonym."""
    return ROLE.get(value)
def source_role_keys(plan,actor):
    out={'neutral','head-turn','head-tilt','eyes-open'}
    for a in plan['actions']:
        if a['actor']!=actor:continue
        role=expression_role(a.get('expression'))
        if role:out.add(role)
        if a['verb'] in ('smile','laugh'):out.add('smile')
        if a['verb']=='close_eyes':out.add('eyes-closed')
    return sorted(out)
def exact(raw,h,label):
    need(type(raw) is bytes and digest(raw)==h,'stale '+label+' bytes')
    return W.exact_json(raw,label)
def _pin_plan(p):
    need(p.get('format')=='plan-2' and p['plan_sha256']==X.sha({k:v for k,v in p.items() if k!='plan_sha256'}),'source plan seal invalid')
    need(not any(f['verdict']=='FAIL' for f in X.check(p)),'source plan has failed independent schema findings')
def _refs(pack,actor,motion,identity=None):
    from finish import cel_on_record as CEL
    need(pack.get('format')=='actor-asset-pack-1' and pack.get('actor')==CEL.asset_actor(actor,identity or {}),'pack actor identity differs')
    need(pack.get('skeleton',{}).get('sha256')==motion['skeletons'][actor]['sha256'],'pack skeleton identity differs')
    need(W.ishex(pack.get('sheet',{}).get('sha256')),'pack sheet identity missing')
    sv=pack.get('source_views',{});ex=sv.get('expressions') or {};hands=sv.get('hands') or []
    need(type(ex) is dict and type(hands) is list,'malformed source view roster')
    seen=set();hashes=set()
    def check(x,space):
        need(type(x) is dict and isinstance(x.get('id'),str) and x['id'].startswith(space+':') and W.ishex(x.get('sha256')),'bad pack role reference')
        need(x['id'] not in seen and x['sha256'] not in hashes,'one asset ID/byte hash reused for distinct expression/hand roles');seen.add(x['id']);hashes.add(x['sha256'])
        return dict(id=x['id'],sha256=x['sha256'])
    expressions={}
    for key,x in ex.items():
        need(isinstance(key,str) and re.fullmatch(r'[A-Za-z0-9][A-Za-z0-9._-]{0,63}',key),'invalid expression role (must be canonical slug)')
        expressions[key]=check(x,'design')
    H={}
    for x in hands:
        need(x.get('side') in ('L','R') and x.get('face') in ('palm','back') and isinstance(x.get('pose'),str) and x['pose'].strip(),'wrong hand side/face/pose role')
        key=(x['side'],x['face'],x['pose']);need(key not in H,'duplicate hand side/face/pose role')
        H[key]=check(x,'hand')
    return expressions,H
def _projection(Cam,row,actor):
    J=row['joints'];head=np.asarray(J['head'],float);matrix=np.asarray(Cam['matrix'],float);eye=np.asarray(Cam['eye_m'],float)
    need(matrix.shape==(3,4) and eye.shape==(3,) and np.isfinite(matrix).all() and np.isfinite(eye).all() and head.shape==(3,) and np.isfinite(head).all(),'invalid camera/head geometry')
    q=matrix@np.r_[head,1.]
    SK=PERF.skeletal_module();chain=['head']
    while SK.PARENT[chain[0]]!='pelvis':chain.insert(0,SK.PARENT[chain[0]])
    R=PERF.matrix(row['root']['q'])
    for j in chain:R=R@PERF.matrix(row['local'][j])
    v=eye-head;n=np.linalg.norm(v);need(n>1e-8,'camera lies at head')
    dot=float((R@np.array([0.,0.,1.]))@(v/n));view='front' if dot>.7 else 'back' if dot<-.7 else 'side/threequarter'
    px=None if q[2]<=1e-8 else [float(q[0]/q[2]),float(q[1]/q[2])]
    return dict(head_px=px,view=view,face_front_dot=round(dot,6),depth=float(q[2]),authority='head-frustum-and-facing-proxy-not-occlusion')
def transitions(p,C,actor,V=None):
    V=V or X.View(p);hz=Fraction(*p['fps']);per=exact_index(C.hz/hz,'native samples per plan frame')
    res=[];last={};roles={'expression','eyes','attention'}
    for aid in V.order:
        a=V.A[aid]
        if a['actor']!=actor:continue
        b=V.before[aid]['people'][actor];f=V.after[aid]['people'][actor];T=V.T[aid]
        for field in sorted(roles):
            if b[field]==f[field]:continue
            start=T['f'][0]*per;effect=T['effect']*per
            need(0<=start<=effect<=C.terminal_i,'expression action outside native clock')
            # Distinct simultaneous/overlapping source transitions cannot be
            # resolved by arbitrarily choosing the last producer event.
            if field in last:
                need(start>=last[field]['end'],'overlapping semantic '+field+' transitions need choreography/review')
                need(effect!=last[field]['end'],'conflicting same-tick '+field+' transitions')
            row=dict(field=field,old=b[field],new=f[field],start=start,end=effect,action=aid,event=a['event'],source=copy.deepcopy(a['prov']),authority='SOURCE' if a['role']=='told' else 'INFERRED_INTENT_REVIEW')
            res.append(row);last[field]=row
    return V,res,per
def _sample_state(st,k,trans):
    role=expression_role(st['expression'])
    active=[]
    for t in trans:
        if t['start']<=k<t['end']:
            active.append(dict(field=t['field'],from_value=t['old'],to_value=t['new'],progress=pair(Fraction(k-t['start'],t['end']-t['start'])),action=t['action'],event=t['event'],authority=t['authority']))
    return dict(present=st['present'],expression=st['expression'],expression_role=role,eyes=st['eyes'],attention=st['attention'],hands=dict(st['hands']),transitions=active)
def _derive(p,stage,m,cam,shots,x,packs,pins,verified=None,identity=None):
    _pin_plan(p);C=MotionClock.from_motion(m);C.require_ticks(m['samples']);g=C.export_step(24)
    need(stage.get('format')=='stage-1' and stage['source']['plan_sha256']==p['plan_sha256'] and m['parents']['stage']==CAM.sha(stage),'stale source-plan/stage/motion chain')
    need(cam.get('format')=='camera-1' and cam['parents']==dict(stage_sha256=CAM.sha(stage),motion_sha256=CAM.sha(m)) and cam['samples_n']==C.samples_n and Fraction(*cam['hz'])==C.hz,'stale camera/native clock')
    need(shots.get('format')=='shots-1' and shots['parents']['plan']==p['plan_sha256'] and shots['parents']['stage']==W.sha(W.canon(stage)) and shots['parents']['motion']==W.sha(W.canon(m)),'stale shot plan chain')
    need(exact_index(Fraction(p['timing']['frames'])*C.hz/Fraction(*p['fps']),'native plan duration')==C.terminal_i,'plan/motion duration differs')
    need([dict(id=s['id'],i=[exact_index(Fraction(z)*C.hz/Fraction(*p['fps']),'native cut') for z in s['f']]) for s in p['shots']]==shots['shots']==[dict(id=s['id'],i=s['i']) for s in stage['shots']],'source/camera shot partition differs')
    need([dict(id=s['id'],i=s['i']) for s in cam['shots']]==shots['shots'],'camera cut roster differs')
    need(set(cam['samples'])=={s['id'] for s in shots['shots']},'missing/foreign camera shot')
    M=XS.Motion(m);S=M.shots(shots,RATES);need(not any(f['verdict']=='FAIL' for f in XS.check(x,m,shots,motion_sha=pins['motion'],source_plan=p if 'source_semantics' in x else None)),'body exposure sheet fails exact native replay')
    need(x['policy']==XS.POLICY,'unapproved body exposure cadence')
    actors={r['id'] for r in p['characters']};need(actors==set(m['skeletons'])==set(m['presence'])==set(x['drawings']),'actor lifecycle/motion/exposure roster mismatch')
    identity=identity or {};need(set(packs)<=actors and (not identity or set(identity)==actors),'foreign pack actor or incomplete current adopted actor mapping')
    all_cam={}
    for sid,c in S:
        rr=cam['samples'][sid];need([r['i'] for r in rr]==list(range(c.start_i,c.end_i)),'camera missing/repeated native sample')
        all_cam.update({r['i']:r for r in rr})
    from finish import speech_performance as SP
    speech=shots.get('source_speech')
    if speech is not None:
        need(speech==SP.treatment(p,{'source_speech':'narrator_only','narration':'spoken'}) and not shots.get('dialogue'),'foreign/unsupported source speech performance in native shot plan')
    tracks={};events={};drawings={};missing=[dict(kind='source-hold',source=copy.deepcopy(r)) for r in p['unresolved']];holds=[];counts={};refs={}
    verified=verified or {};replay=X.View(p)
    for actor in sorted(actors):
        # Native lifecycle cannot be inferred from an omitted presence row.
        cursor=0
        for life in m['presence'][actor]:
            span=life.get('i');need(type(span) is list and len(span)==2 and all(type(z) is int for z in span) and span[0]==cursor and span[0]<=span[1]<=C.terminal_i and life.get('state') in ('present','absent'),'native presence not exact full partition')
            cursor=span[1]+1
        need(cursor==C.samples_n,'missing terminal native actor presence')
        E,H=_refs(packs[actor],actor,m,identity) if actor in packs else ({},{})
        vp=verified.get(actor)
        refs[actor]=dict(pack_sha256=pins['packs'].get(actor),registered=vp,authority='CURRENT_APPROVED_REFERENCE_METADATA_ONLY' if vp else 'UNVERIFIED_OR_MISSING_PACK')
        V,tx,per=transitions(p,C,actor,replay);events[actor]=tx;D=[];track=[]
        needed=set(source_role_keys(p,actor))
        if identity:refs[actor]['actor_binding']=copy.deepcopy(identity[actor]);refs[actor]['asset_actor']=identity[actor]['asset_actor']
        if not vp:missing.append(dict(actor=actor,kind='pack',role='current registered pack approval/visual witness'))
        for role in needed:
            if role not in E:missing.append(dict(actor=actor,kind='expression',role=role))
        for side in 'LR':
            for face in ('palm','back'):
                if not any(k[:2]==(side,face) for k in H):missing.append(dict(actor=actor,kind='hand',role=side+':'+face))
        scene=p['opening'];event_i=0
        starts={};ends={}
        for t in tx:
            if t['start']<t['end']:
                starts.setdefault(t['start'],[]).append(t);ends.setdefault(t['end'],[]).append(t)
        active_trans=[]
        for k,r in enumerate(m['samples']):
            while event_i<len(V.order) and V.T[V.order[event_i]]['effect']*per<=k:
                scene=V.after[V.order[event_i]];event_i+=1
            for t in ends.get(k,[]):active_trans.remove(t)
            active_trans.extend(starts.get(k,[]))
            st=_sample_state(scene['people'][actor],k,active_trans)
            need(st['present']==M.present(actor,k)==(actor in r['actors']),'source/native actor presence differs')
            need(st['expression_role'] is not None,'unknown source expression semantics; no default neutral substitution')
            geom=None if not st['present'] or k==C.terminal_i else _projection(all_cam[k],r['actors'][actor],actor)
            if geom and geom['head_px'] is not None:geom['in_frustum']=0<=geom['head_px'][0]<cam['width'] and 0<=geom['head_px'][1]<cam['height']
            track.append(dict(i=k,**st,**({'mouth_policy':'NO_DIEGETIC_LIP_SYNC_KEEP_SOURCE_EXPRESSION'} if speech or (shots.get('narration') and not shots.get('dialogue')) else {}),geometry=geom,source_status='UNRESOLVED_SOURCE' if p['unresolved'] else 'SOURCE_PLAN_REPLAY_ONLY'))
        tracks[actor]=track;body_by_grid={};body_starts=set()
        for d in x['drawings'][actor]:
            body_starts.add((d['shot'],d['i']))
            for k in range(d['i'],d['until'],g):body_by_grid[(d['shot'],k)]=d['id']
        finishing={t['end'] for t in tx}
        for sid,c in S:
            current=None
            for k in range(c.start_i,c.end_i,g):
                st=track[k]
                if not st['present']:
                    if current:current['until']=k;current=None
                    continue
                role=st['expression_role'];active=bool(st['transitions'])
                # Changes ending on this sample get their own drawing even
                # when body joints don't move. Face layer must not reuse an
                # old body-only cel across a changed expression.
                ending=k in finishing
                view=st['geometry']['view'] if st['geometry'] else 'unknown'
                token=(role,st['eyes'],st['attention'],view,tuple(st['hands'].items()))
                bd=body_by_grid.get((sid,k));need(bd is not None,'present actor has no base body exposure')
                require=current is None or token!=current['_token'] or active or ending or bd!=current['body_drawing']
                if require:
                    if current:current['until']=k
                    role_keys={role,'eyes-'+st['eyes'],'head-turn','head-tilt'}
                    for tr in st['transitions']:
                        if tr['field']=='expression':
                            role_keys.update((expression_role(tr['from_value']),expression_role(tr['to_value'])))
                        if tr['field']=='eyes':role_keys.update(('eyes-'+tr['from_value'],'eyes-'+tr['to_value']))
                    need(None not in role_keys,'unmapped transition expression')
                    face_refs={r:E.get(r) for r in sorted(role_keys)}
                    hand_refs={}
                    for hand,target in st['hands'].items():
                        side=hand[0];pose='grip' if target else 'neutral'
                        for face in ('palm','back'):
                            key=side+':'+face+':'+pose;hand_refs[key]=H.get((side,face,pose))
                            if hand_refs[key] is None:missing.append(dict(actor=actor,kind='hand-pose',role=key))
                    for r,val in face_refs.items():
                        if val is None:missing.append(dict(actor=actor,kind='expression',role=r))
                    id=f'{actor}@{sid}:{k}:performance'
                    current=dict(id=id,actor=actor,shot=sid,i=k,until=None,body_drawing=bd,body_boundary=(sid,k) in body_starts,
                       role=role,eyes=st['eyes'],attention=st['attention'],hands=st['hands'],view_proxy=st['geometry'],transition=st['transitions'],actual_pose_i=k,actual_pose_sha256=digest(canon(m['samples'][k]['actors'][actor])),skeleton_sha256=m['skeletons'][actor]['sha256'],
                       face_refs=face_refs,hand_refs=hand_refs,pack=refs[actor],why='transition on ones' if active else 'state/view/body change or shot entry',_token=token)
                    D.append(current)
            if current:current['until']=c.end_i
        for d in D:
            d.pop('_token');need(type(d['until']) is int and d['until']>d['i'],'empty performance exposure')
            if d['until']-d['i']>g:holds.append(dict(actor=actor,drawing=d['id'],i=[d['i'],d['until']],reason='unchanged source performance/view and no new body drawing; independent face art review still required'))
            if not d['body_boundary']:missing.append(dict(actor=actor,kind='new-face-drawing',role=d['id'],why='body-only exposure lacks this boundary; separate independently registered face layer or regenerate actor cel'))
        drawings[actor]=D;seconds=Fraction(sum(d['until']-d['i'] for d in D),1)/C.hz;counts[actor]=dict(drawings=len(D),seconds=pair(seconds),per_second=pair(Fraction(len(D))/seconds) if seconds else [0,1])
    # Same drawing IDs for all export rates, sampled at exact native ticks.
    rates={};face_by_grid={}
    for actor,D in drawings.items():
        index={}
        for d in D:
            for k in range(d['i'],d['until'],g):
                key=(d['shot'],k//g);need(key not in index,'overlapping face exposure');index[key]=d['id']
        face_by_grid[actor]=index
    for rate in RATES:
        rows=[]
        for sid,c in S:
            for f in c.frames(rate):
                k=f['i'];shown={}
                for actor,index in face_by_grid.items():
                    found=index.get((sid,k//g));need((found is not None)==tracks[actor][k]['present'],'performance frame missing/repeated drawing');shown[actor]=found
                rows.append(dict(n=f['frame'],i=k,shot=sid,show=shown))
        rates[str(rate)]=rows
    # Deduplicate exact missing roles but never suppress shot/tick obligations.
    missing=list({digest(canon(r)):r for r in missing}.values())
    return dict(format=FORMAT,version=VERSION,authority='DRAWING_REQUIREMENTS_ONLY',production_blocking=True,art_approved=False,provider_authorized=False,pins=copy.deepcopy(pins),
                hz=pair(C.hz),samples_n=C.samples_n,base_fps=24,tracks=tracks,transitions=events,drawings=drawings,holds=holds,rates=rates,counts=counts,reference_packs=refs,missing=missing,
                **({'actor_identity':copy.deepcopy(identity)} if identity else {}),review=['actual facial pixels, eye direction and each digit/hand pose need independent observation','source semantic reading and current registered approval cannot certify rendered expression','no lip movement or speech timing inferred; separate source audio/phoneme or narrator treatment required'])
def reader_pins(pair):
    d=dict(responses=[digest(b) for b in pair['responses']],register=digest(canon(pair['register'])))
    if pair.get('review') is not None:d['review']=digest(canon(pair['review']))
    return d

def compile(inputs,pack_raws,pins,source_mode='typed-text',pair_readers=None):
    """Pure exact-byte diagnostic compiler; candidate metadata has no approval authority."""
    need(type(inputs) is dict and set(inputs)=={'source','plan','stage','motion','camera','shots','xsheet'} and set(pins)==(set(inputs)|{'packs'}|({'readers'} if pair_readers is not None else set())) and set(pack_raws)==set(pins['packs']),'exact input/pack pin roster required')
    for k,raw in inputs.items():need(type(raw) is bytes and digest(raw)==pins[k],'stale '+k+' bytes')
    if pair_readers is not None:need(pins['readers']==reader_pins(pair_readers),'stale exact independent reader pair')
    p=PF.validate_plan(inputs['plan'],inputs['source'],source_mode,pair_readers)
    need(p['reader']['worker']=='offline-rules' or pair_readers is not None,'independent sealed source pair needed for nonoffline plan')
    out=_derive(p,*(exact(inputs[k],pins[k],k) for k in ('stage','motion','camera','shots','xsheet')),{a:exact(b,pins['packs'][a],a+' pack') for a,b in pack_raws.items()},pins)
    out['source_mode']=source_mode
    return out
def verify(inputs,pack_raws,pins,output,source_mode='typed-text',pair_readers=None):
    need(canon(compile(inputs,pack_raws,pins,source_mode,pair_readers))==output,'performance exposure differs from independent replay')
    return True

def compile_registered(m,*,source,plan,stage,motion,camera,shots,xsheet,packs,source_mode='typed-text',reader_ids=(),reading_id=None,root=None,project=None):
    """Read current manifest data and check actual signed pack/visual witnesses.

    No caller-provided approved flag accepted. Output still work requirements,
    not authorization for an image worker or final pixels.
    """
    from assets import design_jobs as DJ
    from studio.manifest import Manifest
    from studio import source_normalization as SN
    from plan import readings as RD
    import gateset as GS,policy as PL
    from finish import adopted_performance as AP
    AP.require_native_read(m,[motion],'performance-exposure','performance-work-orders','speech-mouth-work')
    need(Manifest(m.path,project=m.project,trust=m.trust).d==m.d,'manifest changed before performance planning')
    ids=dict(source=source,plan=plan,stage=stage,motion=motion,camera=camera,shots=shots,xsheet=xsheet)
    given=list(ids.values())+list(packs.values())+list(reader_ids)+([reading_id] if reading_id else [])
    need(len(set(given))==len(given),'duplicate registered performance parent role')
    raw={};pins={};registered={}
    kinds=dict(source='data',plan='plan-2',stage='stage',motion='motion',camera='camera',shots='shot-plan',xsheet='xsheet')
    for k,i in ids.items():
        ref,b=DJ.pin(m,i);need(ref['kind']==kinds[k] or k=='source' and ref['kind']==SN.SOURCE,'wrong registered '+k+' kind');raw[k]=b;pins[k]=ref['sha256'];registered[k]=ref
    def parents(i):
        result={}
        for r in m.d['artifacts'][i]['parents']:
            ref,b=DJ.pin(m,r['id']);need((r['version'],r['fp'],r['sha256'])==(ref['version'],ref['fingerprint'],ref['sha256']),'stale selected source/reading parent')
            a=m.d['artifacts'][r['id']]
            result[r['id']]=dict(path=str(m.file(r['id'])),kind=a['kind'],sha256=a['sha256'],parents=a['parents'])
        return result
    raw_source=source
    if registered['source']['kind']==SN.SOURCE:
        er=parents(source);rs=[i for i,x in er.items() if x['kind']=='data']
        need(len(rs)==1 and all(x['kind'] in ('data','code','chapter-source-record') for x in er.values()),'normalized source lacks exact unique raw source')
        raw_source=rs[0];ref,b=DJ.pin(m,raw_source);need(source_mode==SN.source_mode(b),'raw source mode mismatch')
        want=SN.derive_source(er,raw_source)
        need(W.exact_json(raw['source'],'normalized source')==want,'normalized story differs from exact raw source')
        registered['raw_source']=ref;pins['normalized_source']=pins['source'];raw['source']=b;pins['source']=ref['sha256']
    if reading_id:
        need(registered['source']['kind']==SN.SOURCE,'normalized reading needs normalized source')
        rr,b=DJ.pin(m,reading_id);need(rr['kind']==SN.READING,'wrong registered normalized reading kind')
        er=parents(reading_id);need(source in er and raw_source in er and er[source]['kind']==SN.SOURCE,'normalized reading source lineage differs')
        rd=[];reg=[];review=[]
        for i,x in er.items():
            if i in (source,raw_source) or x['kind'] in ('code','report'):continue
            need(x['kind']=='data','foreign reading parent kind')
            _,r=DJ.pin(m,i);d=W.exact_json(r,'reading input')
            if d.get('format')==RD.FORMAT:rd.append(i)
            elif d.get('format')==RD.REGISTER:reg.append(i)
            elif d.get('format')=='reading-review-1':review.append(i)
            else:raise Refused('unknown normalized reading input')
        need(len(rd)==2 and len(reg)==1 and len(review)<=1,'ambiguous normalized reader pair')
        auto=rd+reg+review
        need(not reader_ids or list(reader_ids)==auto,'caller reader pair differs from registered normalized reading')
        reader_ids=auto
        want=SN.derive_reading(er,raw_source,source,rd,reg[0],review[0] if review else None)
        need(W.exact_json(b,'normalized reading')==want,'normalized reading differs from exact registered comparison')
        registered['reading']=rr;pins['normalized_reading']=rr['sha256']
    pair_reads=None
    if reader_ids:
        need(len(reader_ids) in (3,4),'exact two source readers and register, optional review required')
        rr=[DJ.pin(m,i) for i in reader_ids];registered['reader_pair']=[r[0] for r in rr]
        pair_reads=dict(responses=[r[1] for r in rr[:2]],register=W.exact_json(rr[2][1],'reader register'))
        if len(rr)==4:pair_reads['review']=W.exact_json(rr[3][1],'reading review')
        pins['readers']=reader_pins(pair_reads)
    need({source,raw_source,*reader_ids,*([reading_id] if reading_id else [])}<=m._all_upstream(plan),'registered source/reader lineage missing from plan')
    p=PF.validate_plan(raw['plan'],raw['source'],source_mode,pair_reads)
    need(p['reader']['worker']=='offline-rules' or pair_reads is not None,'sealed independent source pair missing')
    from finish import adopted_performance as AP
    md=exact(raw['motion'],pins['motion'],'motion');identity,rec=AP.diagnostic_scope(m,motion,md,root,project)
    pins['packs']={};docs={};verified={};registered['packs']={}
    for actor,i in packs.items():
        ref,b=DJ.pin(m,i);need(ref['kind']=='asset-pack','wrong registered pack kind')
        registered['packs'][actor]=ref;pins['packs'][actor]=ref['sha256'];docs[actor]=W.exact_json(b,'asset pack')
        a=m.d['artifacts'][i]
        if identity:AP.match_pack(m,rec,actor,identity,i,docs[actor],md,lambda j:W.exact_json(DJ.pin(m,j)[1],'exact adopted performance role'))
        if not a.get('draft') and DJ.live(m,i,'pack') and DJ.live(m,i,'visual-art') and not m.problems([i],PL.POLICY) and not m.unwitnessed([i],PL.POLICY,GS.witness(m)):
            verified[actor]=ref
    d=_derive(p,*(exact(raw[k],pins[k],k) for k in ('stage','motion','camera','shots','xsheet')),docs,pins,verified,identity)
    d['registered']=registered;d['source_mode']=source_mode
    need(Manifest(m.path,project=m.project,trust=m.trust).d==m.d,'manifest changed during performance planning')
    return d

def verify_registered(m,output,**roles):
    need(canon(compile_registered(m,**roles))==output,'registered performance exposure differs from independent replay')
    return True
