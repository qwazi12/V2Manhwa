"""Independent semantic review work orders, not a provider or renderer.

A work order carries exact current film/candidate/source/clock identities and
compact digests of every independently derived frame question. Questions,
expected locations and labels are held locally, never sent to a blind worker.
Only a fresh actual final-decoder witness enables review of the candidate hash
roster as decoded film pixels. Existing production observation receipts and
explicit enrolled capabilities are mandatory; mock/provider labels cannot
approve anything. No media decoding, invocation, enrolment or publishing.
"""
import json,hashlib
from pathlib import Path
from collections import Counter
import numpy as np
from film import semantic_frame_scope as FS,semantic_on_record as SO
from grey3d.motion3_clock import MotionClock
from world.state_gate import snapshot
from studio import semantic_witness as SW
TRUST=SW.TRUST;SEM=SW.SEM
VERSION='semantic-review-jobs-1'
KINDS={'story':'plan-2','shots':'shot-plan','request':'renderrequest','motion':'motion','picture':'picture-plan','camera':'camera','candidate':'bloodshot-render-candidate'}
MAX_FRAMES=60000
class Refused(ValueError):pass
def need(ok,msg):
    if not ok:raise Refused(msg)
def sha(b):return hashlib.sha256(b).hexdigest()
def canon(x):return json.dumps(x,sort_keys=True,separators=(',',':'),allow_nan=False).encode()
def dig(x):return sha(canon(x))
def pin(a):return {k:a[k] for k in ('id','kind','version','fp','sha256')}
def hex64(s):return type(s) is str and len(s)==64 and all(x in '0123456789abcdef' for x in s)
def check_pin(p,k):
    need(set(p)=={'id','kind','version','fp','sha256'} and p['kind']==k and type(p['id']) is str and p['id'] and type(p['version']) is int and p['version']>0 and hex64(p['fp']) and hex64(p['sha256']),'invalid exact '+k+' record')
def read(raw,pins,film):
    check_pin(film,'film');need(set(raw)==set(pins)==set(KINDS),'exact selected semantic source roles required')
    d={};ids={film['id']}
    from world.wind_adapter import raw_json
    for k,kind in KINDS.items():
        p=pins[k];check_pin(p,kind);need(p['id'] not in ids and type(raw[k]) is bytes and sha(raw[k])==p['sha256'],'duplicate/stale '+k+' record')
        ids.add(p['id']);d[k]=raw_json(raw[k])
    return d
def layout(raw,pins,film,rate):
    d=read(raw,pins,film);P,S,Q,M,L,C,A=(d[k] for k in KINDS)
    for role,key in [('motion','movement'),('camera','camera'),('picture','layerplan')]:
        ref=Q['inputs'][key];p=pins[role]
        need(ref==dict(id=p['id'],kind=p['kind'],version=p['version'],fingerprint=p['fp'],sha256=p['sha256']),'render request selects different '+role)
    need(L['motion']['sha256']==pins['motion']['sha256'] and L['camera']['sha256']==pins['camera']['sha256'],'picture plan differs from exact native inputs')
    need(A['request']['request_id']==pins['request']['id'] and A['request']['request_sha256']==pins['request']['sha256'] and A['request']['request_fp']==pins['request']['fp'],'candidate differs from exact render request')
    E=SO.scope(P,S,Q,M,rate);clock=MotionClock.from_motion(M);ticks=list(clock.full_export(rate));need(0<len(ticks)<=MAX_FRAMES,'bounded frame count')
    prep=FS.prepare(L,M,C);need(L['size']==Q['size'] and A['size']==Q['size'] and A.get('format')=='bloodshot-render-candidate-1','candidate canvas/format mismatch')
    need(P['source'].get('format')=='story-source-1' and P['source']['sha256']==SO.PLAN.sha(P['source']['units']),'missing current original source unit digest')
    r=Q['rates'][str(rate)]['frames'];a=A['rates'][str(rate)];need(len(a)==len(r)==len(ticks),'missing decoded-frame candidate roster')
    for n,(x,y,i) in enumerate(zip(a,r,ticks)):
        need(type(x['n']) is int and type(x['i']) is int and (x['n'],x['i'],x['shot'])==(n,i,y['shot']),'foreign/duplicate candidate tick/cut')
        need(x['width']==Q['size'][0] and x['height']==Q['size'][1] and x['time']==[clock.time(i).numerator,clock.time(i).denominator] and hex64(x['decoded_bgr_sha256']) and hex64(x['image_sha256']),'candidate decoded identity/clock missing')
        need((prep['index'][str(rate),n]['i'],prep['index'][str(rate),n]['shot'])==(i,y['shot']),'independent picture scope differs from render roster')
    return d,prep,E,a,clock

def capabilities():
    """Explicit production capability metadata + current real enrollment only.
    The existing semantic checker currently accepts only measured region
    geometry. Other questions always remain human/unsupported.
    """
    out={}
    for name,entry in TRUST.ENROLLED.items():
        if name in getattr(TRUST,'_test',{}):continue
        listed=entry.get('semantic_capabilities')
        if not isinstance(listed,dict):continue
        allowed=sorted(q for q,b in listed.items() if q in SEM.ACCEPT and b in SEM.ACCEPT[q])
        if not allowed:continue
        actual,why=TRUST.enrolled(name)
        if actual is None or 'TEST LIST' in str(why).upper():continue
        out[name]=dict(version=str(actual['version']),code=actual['code'],questions=allowed)
    return out

def compile(raw,pins,film,rate,*,batch_frames=12):
    """Pure expected-scope plan; NEVER a live decoded-film witness."""
    need(type(batch_frames) is int and 1<=batch_frames<=24,'bounded frame job size')
    d,prep,E,a,clock=layout(raw,pins,film,rate)
    core=dict(format=VERSION,film=film,parents=pins,source_sha256=d['story']['source']['sha256'],story_seal=d['story']['plan_sha256'],rate=rate,canvas=prep['size'],native_hz=[clock.hz.numerator,clock.hz.denominator],frames_n=len(a),batch_frames=batch_frames)
    token=dig(core);jobs=[];group=[];ctr=Counter();unresolved=0;off=0
    def finish():
        if not group:return
        k=dict(shot=group[0]['shot'],frames=[group[0]['n'],group[-1]['n']+1],frame_records=list(group))
        k['id']='semantic-'+dig([token,k])[:40];k['review_scope_sha256']=dig(k)
        jobs.append(k);group.clear()
    for n,x in enumerate(a):
        f=FS.frame_scope(prep,rate,n);counts=Counter(q['question'] for q in f['owed']);ctr.update(counts)
        unresolved+=len(f['unresolved_geometry']);off+=len(f['explicit_offscreen'])
        row=dict(n=n,i=f['i'],shot=f['shot'],pixel_sha256=x['decoded_bgr_sha256'],picture_sha256=x['image_sha256'],scope_sha256=f['scope_sha256'],owed_count=len(f['owed']),questions=dict(sorted(counts.items())),unresolved_geometry=f['unresolved_geometry'],offscreen_count=len(f['explicit_offscreen']))
        if group and (group[0]['shot']!=f['shot'] or len(group)==batch_frames):finish()
        group.append(row)
    finish()
    need([f['n'] for j in jobs for f in j['frame_records']]==list(range(len(a))),'work order coverage hole')
    return dict(**core,scope_id=token,jobs=jobs,whole_shot_review=E,coverage=dict(frames=len(a),part_questions=sum(ctr.values()),questions=dict(sorted(ctr.items())),unresolved_geometry=unresolved,offscreen=off,shot_units=len(E)),status='BLOCKED_NO_LIVE_DECODED_WITNESS',authority='EXPECTED_CANDIDATE_ONLY',provider_dispatch=False,release=False)

def verify(raw,pins,film,rate,report):
    need(dig(compile(raw,pins,film,rate,batch_frames=report['batch_frames']))==dig(report),'review work order is stale/incomplete/modified')
    return 'EXPECTED_CANDIDATE_ONLY'

def frame_questions(raw,pins,film,rate,plan,n):
    """Re-derive exact questions on demand; compact per-frame job hashes avoid
    copying multi-million part records into every external order."""
    need(type(n) is int and 0<=n<plan['frames_n'],'foreign frame')
    _,prep,_,a,_=layout(raw,pins,film,rate)
    rows=[(j,r) for j in plan['jobs'] for r in j['frame_records'] if r['n']==n]
    need(len(rows)==1,'missing/duplicated frame job');j,r=rows[0]
    f=FS.frame_scope(prep,rate,n);need(r['scope_sha256']==f['scope_sha256'] and r['owed_count']==len(f['owed']) and r['pixel_sha256']==a[n]['decoded_bgr_sha256'] and r['picture_sha256']==a[n]['image_sha256'],'frame obligation/hash changed')
    return j,r,f

def live_inputs(c,rate,*,batch_frames=12):
    """Actual live selected Manifest ancestry and final decoder witness.
    A caller cannot assert 'decoded=True'; no trusted flag is accepted.
    """
    import gateset as GS,policy as PL
    m,S=snapshot(c);a=S[c.id][0];check_pin(pin(a),'film');selected=set(m._upstream(c.id));raw={};pins={}
    direct={r['id'] for r in a['parents']}
    direct_roles={'shots','motion','request','candidate'}
    for role,kind in KINDS.items():
        ids=[i for i in (direct if role in direct_roles else selected) if i in S and S[i][0]['kind']==kind]
        if role in {'camera','picture'}:
            request=json.loads(raw['request'])
            want=request['inputs']['camera' if role=='camera' else 'layerplan']['id'];ids=[i for i in ids if i==want]
        need(len(ids)==1,'missing/ambiguous selected '+kind)
        if role=='candidate':need(ids[0] in {r['id'] for r in a['parents']},'candidate must be exact direct registered film parent')
        x,path=S[ids[0]];pins[role]=pin(x);raw[role]=Path(path).read_bytes()
    result=compile(raw,pins,pin(a),rate,batch_frames=batch_frames)
    rate_on_record=[x.get('fps') for st in c.project.get('stages',[]) for x in st.get('makes',[]) if x['id']==c.id]
    need(rate_on_record==[rate],'film rate not exact project declaration')
    rv=PL.POLICY['gates']['film']['final-decoded'];witness=GS.witness_rows(m,c.id,a['version'],a['fp'],'final-decoded',rv)
    M=read(raw,pins,pin(a))['motion']
    bound=SO.technical_complete(witness,M,rate) and all(x.get('evidence',{}).get('artifact')==a['id'] and x['evidence'].get('version')==a['version'] and x['evidence'].get('fingerprint')==a['fp'] and x['evidence'].get('sha256')==a['sha256'] for x in witness if x.get('rule') in ('FIN-01','FIN-02','FIN-03','FIN-04'))
    if bound:
        result.update(status='CURRENT_DECODED_PIXELS_REVIEW_PENDING',authority='LIVE_TECHNICAL_WITNESS_ONLY',final_witness_sha256=dig(witness),capabilities=capabilities())
        # Never an automatic provider launch, even when a capability exists.
    need(snapshot(c)[1]==S,'selected or guarded lineage changed during compile')
    return raw,pins,pin(a),result

def compile_live(c,rate,*,batch_frames=12):return live_inputs(c,rate,batch_frames=batch_frames)[3]

def pixel_packet(row,size,picture,pixels):
    """Blind launcher packet, only existing independently held BGR pixels.
    The caller retains row/clock/question/labels; neither returned to backend.
    This is validation, NOT actual image decode, request or provider invocation.
    """
    W,H=size
    need(type(picture) is bytes and sha(picture)==row['picture_sha256'] and type(pixels) is np.ndarray and pixels.dtype==np.uint8 and pixels.shape==(H,W,3) and sha(np.ascontiguousarray(pixels).tobytes())==row['pixel_sha256'],'actual independent pixels/picture do not match current frame hash')
    return dict(width=W,height=H,channels=3,pixels=np.ascontiguousarray(pixels).tobytes())

def independent_model_findings(c,rate,n,record,folder,picture,pixels):
    raw,pins,film,plan=live_inputs(c,rate)
    need(plan['authority']=='LIVE_TECHNICAL_WITNESS_ONLY','no fresh registered decoded film evidence')
    j,r,f=frame_questions(raw,pins,film,rate,plan,n);pixel_packet(r,plan['canvas'],picture,pixels)
    name=(record.get('receipt') or {}).get('observer') if isinstance(record,dict) else None
    allowed=set(plan['capabilities'].get(name,{}).get('questions',[]))
    need(bool(allowed) and f['owed'],'no explicit enrolled semantic capability/current owed unit; remains HOLD')
    clock=dict(shot=r['shot'],frame=n,i=r['i'],fps=[rate,1])
    bound_to=dict(film=film,candidate=pins['candidate'],scope_sha256=f['scope_sha256'],order=j['id'])
    obs=SW.bind_current(record,folder,f['owed'],picture,pixels,clock,bound_to,artifact=(film['id'],film['version'],film['fp']))
    q={u['id']:u['question'] for u in f['owed']}
    # A provider observation is not the whole semantic review. Only explicitly
    # enrolled, checker-supported per-part measurements may pass.
    for x in obs:
        if x['rule']=='SEM-01' and q.get(x['entity']) not in allowed and x['verdict']!='FAIL':
            x.update(verdict='NEEDS REVIEW',units=[],missing_units=[x['entity']],observed='unsupported independent semantic capability; human exact-scope review required',evidence=dict(x['evidence'],kind='declared'))
    need(dig(compile_live(c,rate))==dig(plan),'live evidence changed during observation binding')
    return dict(findings=obs,shot_review_pending=True,release=False)

def _human_line(plan,scope,unit_ids,pictures,why,*,held=False):
    # Bind signature to exact decoded hash roster, per-question scope, source
    # and current immutable film identity. No model labels are accepted here.
    pin=plan['film'];clock=dict(rate=plan['rate'],native_hz=plan['native_hz'],frames=scope['frames'])
    entity='semantic-review-'+dig([plan['scope_id'],scope,sorted(pictures.items())])[:48]
    return dict(rule='SEM-REVIEW-JOB',verdict='NEEDS REVIEW',shot=scope['shot'],entity=entity,unit='scoped-question-frame',units=[],missing_units=unit_ids,pictures=pictures,
        rate=str(plan['rate']),frames=[scope['frames'][0],scope['frames'][1]-1],clock=clock,source_ticks=scope['native_ticks'],fault='',observed=why,
        expected='exact current independent scoped visual review; no missing geometry accepted',evidence=dict(kind='declared' if held or plan['authority']!='LIVE_TECHNICAL_WITNESS_ONLY' else 'proxy',artifact=pin['id'],version=pin['version'],fingerprint=pin['fp'],sha256=pin['sha256'],checker='film/semantic_review_jobs.py',checker_version=VERSION,checker_sha256=TRUST.code_of(Path(__file__)),source='exact independently bound frame pixels and source scope'))

def _human_review_scope(raw,pins,film,rate,plan,job_id=None,*,shot_unit=None):
    """Bounded per-job review questions; whole-shot sequence review is separate.
    Even a signed individual part is not a signed whole shot/film.
    """
    need((job_id is None)!=(shot_unit is None),'choose one bounded job OR one entire shot-review unit')
    if shot_unit is not None:
        E=[x for x in plan['whole_shot_review'] if x['id']==shot_unit];need(len(E)==1,'unknown whole-shot unit');e=E[0]
        lo,hi=e['frames'];rows=[r for j in plan['jobs'] for r in j['frame_records'] if lo<=r['n']<hi]
        need([r['n'] for r in rows]==list(range(lo,hi)),'whole-shot review coverage hole')
        keys=['frame:'+str(r['n']) for r in rows];pics={k:r['picture_sha256'] for k,r in zip(keys,rows)}
        # Pixel identity is separately included in the signed entity scope,
        # not just the file hash sent to review_of.
        scope=dict(shot=e['shot'],frames=[lo,hi],native_ticks=[r['i'] for r in rows],pixels=[r['pixel_sha256'] for r in rows],question=e)
        held=any(r['unresolved_geometry'] for r in rows) or (e['kind'] in ('actor-continuity','prop-continuity','world-and-effects') and any(r['offscreen_count'] for r in rows))
        return [_human_line(plan,scope,keys,pics,e['why']+('; missing geometry/off-camera world evidence cannot be signed away' if held else '; visual review only, native/source/sequence authority remains separate'),held=held)]
    jobs=[x for x in plan['jobs'] if x['id']==job_id];need(len(jobs)==1,'unknown bounded review job')
    out=[];_,prep,_,candidate,_=layout(raw,pins,film,rate)
    for r in jobs[0]['frame_records']:
        f=FS.frame_scope(prep,rate,r['n'])
        need(f['scope_sha256']==r['scope_sha256'] and len(f['owed'])==r['owed_count'] and candidate[r['n']]['decoded_bgr_sha256']==r['pixel_sha256'] and candidate[r['n']]['image_sha256']==r['picture_sha256'],'current human scope differs')
        for u in f['owed']:
            scope=dict(shot=r['shot'],frames=[r['n'],r['n']+1],native_ticks=[r['i']],pixel=r['pixel_sha256'],question=u)
            out.append(_human_line(plan,scope,[u['id']],{u['id']:r['picture_sha256']},u['question']+' on exact independent frame region'))
        for n,u in enumerate(f['unresolved_geometry']):
            scope=dict(shot=r['shot'],frames=[r['n'],r['n']+1],native_ticks=[r['i']],pixel=r['pixel_sha256'],unresolved=u)
            uid='missing-geometry:'+str(n)
            out.append(_human_line(plan,scope,[uid],{},u['reason'],held=True))
    return out

def human_review_scope(raw,pins,film,rate,plan,job_id=None,*,shot_unit=None):
    # Public pure worker cannot accept caller-forged live authority.
    verify(raw,pins,film,rate,plan)
    return _human_review_scope(raw,pins,film,rate,plan,job_id,shot_unit=shot_unit)

def signed_review_results(c,rate,reviews,job_id=None,*,shot_unit=None):
    """Actual existing reviewer signature service, fresh decoded witness only.
    It cannot waive declared missing scope or authorize release."""
    raw,pins,film,plan=live_inputs(c,rate)
    need(plan['authority']=='LIVE_TECHNICAL_WITNESS_ONLY','missing live technical evidence; signed visual review cannot replace it')
    findings=_human_review_scope(raw,pins,film,rate,plan,job_id,shot_unit=shot_unit)
    out=TRUST.attest(findings,reviews,trust=c.m.trust,project=c.m.project)
    # Re-read live source/version/witness after signature evaluation.
    need(dig(compile_live(c,rate))==dig(plan),'current film or review scope changed during signature verification')
    return dict(findings=out,release=False,whole_film_approval=False)
