"""Independent semantic sequence/shot review scopes for any native film.
 
No provider or media generation. The technical final decoder must have
witnessed the exact current film before its semantic review can be signed.
A reviewer is owed every explicit entity/beat in its exact frame range, not a
global 'looks good'. Later verified semantic observer output can add findings;
an unverified producer report can never certify its own images.
"""
import hashlib,json,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:sys.path.insert(0,str(ROOT))
from world.state_gate import snapshot,read,need,Refused,rows
from grey3d.motion3_clock import MotionClock
from plan import schema as PLAN
VERSION=RULES='film-semantics-3'
def canon(o):return json.dumps(o,sort_keys=True,separators=(',',':'),allow_nan=False)
def sha(o):return hashlib.sha256(canon(o).encode()).hexdigest()
def scope(plan,shots,request,motion,rate):
    """Exactly independent native plan source, not the renderer's labels."""
    need(type(rate) is int and rate in (24,48,60),'unsupported exact frame rate')
    need(plan.get('format')=='plan-2' and plan.get('plan_sha256')==PLAN.sha({k:v for k,v in plan.items() if k!='plan_sha256'}),'unsealed story plan')
    need(shots.get('format')=='shots-1' and request.get('format')=='render-1','missing native shot/render contract')
    C=MotionClock(motion['hz'],motion['samples_n']);ticks=list(C.full_export(rate));N=C.terminal_i;step=C.export_step(rate)
    ps=rows(plan,'shots'); ss=rows(shots,'shots');need(list(ps)==list(ss),'shot roster/order differs from independent story')
    actors=rows(plan,'characters');props=rows(plan,'props');actions=rows(plan,'actions');beats=rows(plan,'beats')
    expected=[];out=[];prev=None;at=0
    motion_people=set(motion.get('skeletons',{}))|{w for x in motion.get('samples',[]) for w in x.get('actors',{})}
    need(set(actors)==motion_people,'actor roster differs from actual native world')
    things=motion.get('things',{}); actual_props=set(things) if isinstance(things,dict) else set(rows(motion,'things'))
    need(set(props)==actual_props,'prop roster differs from actual native world')
    for sid,s in ss.items():
        a,b=s['i'];need(type(a) is int and type(b) is int and a==at and a<b<=N and a%step==b%step==0,'native shot clock gaps/overlaps')
        p=ps[sid]; frame_a,frame_b=a//step,b//step;at=b
        own=set(p.get('actions') or []);need(own<=set(actions),'shot action is not in independent plan')
        bt=set(p.get('beats') or []);need(bt<=set(beats),'shot beat is not in independent plan')
        fg=set(p.get('extra') or [])|({p['focus']} if p.get('focus') else set());off=set()
        for x in p.get('off_camera') or []:
            who=x.get('actor',x.get('who',x.get('id'))) if isinstance(x,dict) else x
            if isinstance(who,str):off.add(who)
        # Presence is accounted for even if the camera does not show it.
        # Props may be shot focus; actors omitted by a producer cannot vanish.
        owed=[]
        def new(kind,entity,why):
            key=f'{sid}/{kind}/{entity}';owed.append(dict(id=key,kind=kind,entity=entity,shot=sid,rate=rate,frames=[frame_a,frame_b],native=[a,b],why=why))
        for who in actors:
            new('anatomy-identity',who,'check every visible limb/face/costume; off-camera state persisted')
            new('actor-continuity',who,'check existence, reaction, intent, movement and posture throughout shot')
        for who in props:new('prop-continuity',who,'check identity, position, ownership/attachment and contact')
        for ev in sorted(own):new('action',ev,'story action, anticipation, timing, contact, reaction and consequence')
        for beat in sorted(bt):new('beat',beat,'this shot communicates the source story beat and its intent')
        new('world-and-effects',sid,'background actors, props, lighting, wind, clothing, leaves, dust and environment remain coherent')
        new('camera',sid,'composition, scale, depth, movement, framing, eyeline and intentional shot')
        new('source-coverage',sid,'all source panel/story units represented, exclusions documented; no invented canonical event')
        if prev is not None:new('cut-continuity',prev+'→'+sid,'world state, positions, held props/action/axis continue across cut')
        prev=sid;expected.extend((n,i,sid) for n,i in zip(range(frame_a,frame_b),range(a,b,step)));out.extend(owed)
    need(at==N and [i for _,i,_ in expected]==ticks,'shot roster does not cover exact native export')
    rr=request.get('rates',{}).get(str(rate),{})
    need(rr.get('fps')==[rate,1] and type(rr.get('frames_n')) is int and rr.get('frames_n')==len(ticks) and all(type(x.get('n')) is int and type(x.get('i')) is int for x in rr.get('frames',[])) and [(x.get('n'),x.get('i'),x.get('shot')) for x in rr.get('frames',[])]==expected,'render request clock/shot does not match independent plan')
    need(len({x['id'] for x in out})==len(out),'duplicate semantic unit')
    return out
def observation_scope(expected,observations):
    """Validate scope of a proposed independent structured observation.
    The result is not trusted as authority here; human/observer signature
    and exact execution evidence are separate.
    """
    E={x['id']:x for x in expected};seen={};issues=[]
    need(isinstance(observations,list),'observations must be records')
    for o in observations:
        need(isinstance(o,dict) and set(o)=={'id','scope_sha256','verdict','observed','defects'},'malformed observation')
        i=o['id'];need(i in E and i not in seen,'foreign or duplicate semantic unit')
        need(o['scope_sha256']==sha(E[i]),'observation belongs to another shot/actor/rate')
        need(o['verdict'] in ('PASS','FAIL','NEEDS REVIEW') and isinstance(o['observed'],str) and bool(o['observed'].strip()) and isinstance(o['defects'],list),'no observed evidence')
        need((o['verdict']!='PASS' or not o['defects']) and (o['verdict']!='FAIL' or bool(o['defects'])),'verdict contradicts reported defect')
        seen[i]=o
    return sorted(set(E)-set(seen)),seen
def finding(c,rule,verdict,who,obs,units,kind,unit='semantic-unit',scope_ledger=None):
    a=c.m.d['artifacts'].get(c.id,{}) if c.m else {}
    d=dict(rule=rule,verdict=verdict,entity=str(who),unit=unit,shot=(scope_ledger or {}).get('shot','all'),units=units if verdict=='PASS' else [],missing_units=[] if verdict=='PASS' else units,
        observed=str(obs),expected='independent exact semantic evidence for every planned unit',evidence=dict(kind=kind,source='current registered film, independently sealed plan and native clock',checker='film/semantic_on_record.py',checker_version=VERSION,artifact=c.id,version=a.get('version'),fingerprint=a.get('fp'),sha256=a.get('sha256')))
    if scope_ledger:d.update(rate=str(scope_ledger['rate']),frames=scope_ledger['frames'],unit_id=scope_ledger['id'],semantic_scope=scope_ledger,scope_sha256=sha(scope_ledger))
    return d
def technical_complete(live,motion,rate):
    """A partial measured PASS is never enough for semantic review.
    The current final decoder must cover ALL frames and ALL audio blocks,
    not just have a PASS line bearing the expected rule name. No row can
    stand in for another rate, unknown unit or unmeasured proxy.
    """
    if not isinstance(live,list) or not live or any(x.get('verdict')=='FAIL' for x in live):
        return False
    C=MotionClock(motion['hz'],motion['samples_n'])
    N=len(list(C.full_export(rate)))
    samples=C.duration*48000
    if samples.denominator!=1 or N<=0 or samples<=0:
        return False
    blocks=(int(samples)+959)//960
    expected={'FIN-01':('frames',N),'FIN-02':('frames',N),
              'FIN-03':('frames',N),'FIN-04':('audio blocks',blocks)}
    for rule,(kind,count) in expected.items():
        matches=[x for x in live if x.get('rule')==rule]
        if len(matches)!=1:return False
        x=matches[0];ev=x.get('evidence',{})
        if (x.get('verdict')!='PASS' or x.get('unit')!=kind
            or x.get('unit_id')!=str(rate) or ev.get('kind')!='measured'
            or ev.get('checker')!='film/final_on_record.py'
            or x.get('missing_units')!=[]):
            return False
        # The final decoder emits canonical inclusive integer ranges,
        # with exact full coverage compressed as one range.
        U=x.get('units')
        if (not isinstance(U,list) or len(U)!=1 or not isinstance(U[0],list)
            or len(U[0])!=2 or any(type(v) is not int for v in U[0])
            or U!=[[0,count-1]]):
            return False
    return True

def gate(c,family,rule):
    need((family,rule) in (('sequence','SEM-SEQ'),('shot','SEM-SHOT')),'invalid semantic gate family/rule')
    try:
        m,S=snapshot(c);A=S[c.id][0];need(A['kind']=='film','not the delivered film kind')
        by={};selected=set(m._upstream(c.id))
        for i,(a,p) in S.items():
            if i==c.id or i not in selected or not p.endswith('.json'):continue
            if a['kind'] not in ('plan-2','shot-plan','motion','renderrequest','picture-plan','camera'):continue
            d=read(p);f=d.get('format') if isinstance(d,dict) else None
            if f in ('plan-2','shots-1','motion-3','render-1','picture-plan-2','camera-1'):by.setdefault(f,[]).append(d)
        need(all(len(by.get(f,[]))==1 for f in ('plan-2','shots-1','motion-3','render-1')),'missing or ambiguous current semantic source parents')
        rate=next((o.get('fps') for st in c.project.get('stages',[]) for o in st.get('makes',[]) if o['id']==c.id),None)
        need(type(rate) is int,'film has no explicit exact rate in project')
        E=scope(by['plan-2'][0],by['shots-1'][0],by['render-1'][0],by['motion-3'][0],rate)
        wanted={'sequence':{'actor-continuity','prop-continuity','action','cut-continuity'},'shot':{'anatomy-identity','beat','world-and-effects','camera','source-coverage'}}[family]
        E=[x for x in E if x['kind'] in wanted];need(E,'no semantic obligations derived')
        import gateset,policy
        rv=policy.POLICY['gates']['film']['final-decoded']
        live=gateset.witness_rows(m,c.id,A['version'],A['fp'],'final-decoded',rv)
        ok=technical_complete(live,by['motion-3'][0],rate)
        F=[finding(c,rule,'NEEDS REVIEW',x['id'],x['why']+('; complete current decoded film requires independent scoped visual review' if ok else '; exact current decoded film evidence missing'),[x['id']],'proxy' if ok else 'declared',scope_ledger=x) for x in E]
        if family=='shot':
            if not all(len(by.get(x,[]))==1 for x in ('picture-plan-2','camera-1')):
                F.append(finding(c,rule,'NEEDS REVIEW',c.id+'/frame-scopes','exact selected picture-plan/camera ancestry missing for per-part native semantic obligations',[c.id+'/frame-scopes'],'declared'))
            else:
                from film import semantic_frame_scope as FS
                P=FS.prepare(by['picture-plan-2'][0],by['motion-3'][0],by['camera-1'][0]);Q=FS.aggregate(P,rate)
                for g in Q['groups']:
                    F.append(finding(c,rule,'NEEDS REVIEW',g['id'],'independent per-frame '+g['question']+' evidence for exact part and all listed native frames',[g['id']],'proxy' if ok else 'declared',scope_ledger=g))
                for j,x in enumerate(Q['unresolved']):
                    name=f"{x['shot']}/missing-frame-scope/{x['n']}/{j}"
                    g=dict(id=name,shot=x['shot'],rate=rate,frames=[x['n'],x['n']+1],details=x)
                    F.append(finding(c,rule,'NEEDS REVIEW',name,x['detail']['reason'],[name],'declared',scope_ledger=g))
        need(snapshot(c)[1]==S,'current film or its source changed during semantic scope verification')
        return F
    except (Refused,ValueError,TypeError,KeyError,AttributeError,OSError,ArithmeticError) as e:
        return [finding(c,rule,'FAIL',c.id,str(e),[c.id],'measured')]
def sequence(c):return gate(c,'sequence','SEM-SEQ')
def shot(c):return gate(c,'shot','SEM-SHOT')

REGISTRY=[dict(id=i,family='semantic-film',purpose=purpose,applies_to=scope,inputs=['film','plan-2','shots-1','motion-3','render-1','final-decoded'],unit='semantic-unit',tolerance='exact scope and independent observation',tolerance_source='registered native plan and decoded film',department='quality',severity='blocking',controls=['semantic_on_record:test_scope_two_unrelated_stories'],faults=['semantic_on_record:test_missing_actor','semantic_on_record:test_wrong_rate_or_duplicate_observation','semantic_on_record:test_missing_technical_witness'],checker='film/semantic_on_record.py:'+fn) for i,purpose,scope,fn in (('SEM-SEQ','independent temporal continuity for all characters, props, actions and cuts',['character','prop','action','transition'],'sequence'),('SEM-SHOT','independent source, anatomy, composition and world proof for every shot',['shot','body-part','environment','beat'],'shot'))]
