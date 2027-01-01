"""Finished-picture continuity and audiovisual review gates for any film.

Both gates derive, from the sealed plan and native records the film was made
from, the exact list of things a person must watch in the finished film at its
exact rate. Neither gate judges a picture or a sound. A unit passes only on a
current signed observation by an enrolled reviewer who is not an owner of the
source or of the production (film/semantic_manual_review.py). No observation,
an unreadable source, or a duty the plan cannot rule out holds the film.
The renderer's own reports are never read here.

continuity          state from shot to shot: every shot against the planned
                    state, every cut, every actor who returns after being
                    away, and the duties only some stories owe (changing
                    light, weather and effects, one body in front of another).
audiovisual-review  picture with sound: the whole film in windows of at most
                    two seconds, every cut, every speech slot, every cue and
                    every event the sound plan leaves unheard.
No media is opened or made.
"""
import sys
from fractions import Fraction
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
for p in (ROOT,ROOT/'studio',ROOT/'film'):
    if str(p) not in sys.path:sys.path.insert(0,str(p))
from world.state_gate import snapshot,read,need,Refused
from grey3d.motion3_clock import MotionClock
from plan import schema as PLAN
from finish import department_duties as DD
import semantic_on_record as SEM
VERSION='finished-review-1'
RULES={'continuity':'finished-continuity-1','audiovisual-review':'finished-audiovisual-1'}
RULE={'continuity':'FIN-CONT','audiovisual-review':'FIN-AV'}
CHECKER='film/finished_review.py'
WINDOW=2            # seconds: longest stretch one audiovisual answer may cover
ASK={'lighting-change':'the light changes when and how the plan says, and nowhere else',
     'effects-weather':'wind, weather and effects start, act on people and things, and stop as planned',
     'occlusion':'who and what is in front is right on every frame, with no part showing through or missing'}
def spans(plan,shots,request,motion,rate):
    """Shot frame and native ranges, only after the whole native scope checks out."""
    return [x for x in SEM.scope(plan,shots,request,motion,rate) if x['kind']=='camera']
def in_scene(plan,shot):
    a,b=shot['f'];return {w for w,rows in plan['presence'].items() if w not in shot['off_camera'] and any(r['state']=='present' and r['f'][0]<b and a<r['f'][1] for r in rows)}
def continuity_units(plan,shots,request,motion,rate):
    """(owed, held). Every owed unit names exact frames of this film."""
    return continuity_over(plan,spans(plan,shots,request,motion,rate),rate)
def native_spans(plan,shots,motion,rate):
    """The same shot ranges for a delivery that has no render request in its inputs."""
    bad=[r for r in PLAN.check(plan) if r['verdict']=='FAIL'];need(not bad and plan.get('plan_sha256')==PLAN.sha({k:v for k,v in plan.items() if k!='plan_sha256'}),'the source plan is not whole')
    C=MotionClock(motion['hz'],motion['samples_n']);step=C.export_step(rate);n=plan['timing']['frames'];need(C.terminal_i%n==0,'plan and movement clocks differ');per=C.terminal_i//n
    need([(s['id'],[f*per for f in s['f']]) for s in plan['shots']]==[(s['id'],s['i']) for s in shots['shots']],'the shots are not the planned shots')
    need(all(i%step==0 for s in shots['shots'] for i in s['i']),'a cut falls between frames at this rate')
    return [dict(shot=s['id'],native=s['i'],frames=[i//step for i in s['i']]) for s in shots['shots']]
def continuity_over(plan,S,rate):
    ps={s['id']:s for s in plan['shots']};owed=[];held=[]
    def add(kind,entity,x,why,**extra):owed.append(dict(id=f"{x['shot']}/{kind}/{entity}",kind=kind,entity=entity,shot=x['shot'],rate=rate,frames=extra.pop('frames',x['frames']),native=x['native'],why=why,**extra))
    where={}
    for n,x in enumerate(S):
        sid=x['shot'];add('finished-state',sid,x,'every person, costume, injury, prop, set, light and weather stays as the plan has it for the whole shot',planned_light=ps[sid].get('light'))
        if n:
            at=x['frames'][0];last=S[n-1]['shot'];add('finished-cut',last+'>'+sid,x,'people, things, light, weather and screen direction carry over this cut, or change only as the plan says',frames=[at-1,at+1],frame_ids=[at-1,at])
        for who in sorted(in_scene(plan,ps[sid])):
            if who in where and where[who]<n-1:
                y=S[where[who]];ids=[y['frames'][1]-1,x['frames'][0]];add('finished-return',who,x,f"{who} was last in the scene in shot {y['shot']}: same person, costume, injuries and held things on return, or changed only as the plan says",frames=[ids[0],ids[1]+1],frame_ids=ids)
            where[who]=n
    for row in DD.derive(plan):
        duty=row['duty']
        if duty not in DD.CONDITIONAL:continue
        if row['owed']==DD.NOT_OWED:continue
        if row['owed']!=DD.OWED:held.append(dict(id='duty/'+duty,why='; '.join(row['because'])));continue
        todo=[x for x in S if row['shots'] is None or x['shot'] in row['shots']]
        need(todo and (row['shots'] is None or len(todo)==len(set(row['shots']))),'a duty names a shot the film does not have')
        for x in todo:add('duty-'+duty,duty,x,ASK[duty],plan_records=row['plan_records'])
    return distinct(owed,held)
def distinct(owed,held):
    ids=[x['id'] for x in owed+held];need(owed and len(ids)==len(set(ids)),'missing or duplicate finished review unit');return owed,held
def samples(C,i):
    x=C.time(i)*48000;need(x.denominator==1,'sound clock is not whole samples');return int(x)
def audiovisual_units(plan,shots,request,motion,rate,sound,intent,sound_sha256):
    """(owed, held). Sound is taken from the exact plan the mix was made from."""
    S=spans(plan,shots,request,motion,rate);C=MotionClock(motion['hz'],motion['samples_n']);N=samples(C,C.terminal_i);F=S[-1]['frames'][1];owed=[]
    need(sound.get('format')=='sound-plan-2' and sound.get('sample_rate')==48000 and sound.get('seconds_exact')==[C.duration.numerator,C.duration.denominator],'sound plan is not on this film\'s clock')
    need(intent.get('format')=='audio-intent-1' and intent.get('narration') in ('spoken','wordless'),'audio intent missing or unknown')
    slots,cues,unheard=(sound.get(k) for k in ('slots','cues','unheard'));need(all(isinstance(x,list) for x in (slots,cues,unheard)),'sound plan does not list speech, cues and unheard events')
    need(bool(slots)==(intent['narration']=='spoken'),'speech in the sound plan contradicts the declared narration')
    def add(kind,entity,lo,hi,why,shot='all',**extra):
        need(type(lo) is int and type(hi) is int and 0<=lo<hi<=N,'sound unit outside the film')
        a=lo*rate//48000;b=min((hi*rate+47999)//48000,F);owed.append(dict(id=f'{kind}/{entity}',kind=kind,entity=str(entity),shot=shot,rate=rate,frames=[a,b],samples=[lo,hi],sound_plan_sha256=sound_sha256,why=why,**extra))
    for n,x in enumerate(S):
        lo,hi=(samples(C,i) for i in x['native'])
        for j in range(lo,hi,48000*WINDOW):
            k=min(j+48000*WINDOW,hi);who=f"{x['shot']}/{j}"
            add('av-picture-with-sound',who,j,k,'what is seen and what is heard happen together; nothing seen lacks its planned sound',x['shot'])
            add('av-listening',who,j,k,'levels are clear, nothing clips, drops out or is silent without a reason, nothing unplanned is heard',x['shot'])
        if n:
            step=C.export_step(rate);add('av-cut',x['shot'],samples(C,x['native'][0]-step),samples(C,x['native'][0]+step),'the sound carries or changes over this cut as planned, with no click or gap',x['shot'])
    for s in slots:
        lo,hi=(samples(C,i) for i in s['i']);add('av-speech',s['id'],lo,hi,'the words are clear and fall where the plan puts them'+('' if s.get('kind')=='narration' else '; the speaker and mouth agree'))
    for c in cues:
        lo=samples(C,c['i'])
        if c.get('bed_i'):hi=samples(C,c['bed_i'][1])
        else:
            z=Fraction(str(c['source']['seconds_min']))*48000;hi=lo+-(-z.numerator//z.denominator)
        add('av-cue',c['id'],lo,min(hi,N),'this sound is heard at its cause, or is absent because the approved mix leaves it out')
    V=PLAN.View(plan).T
    for u in unheard:
        f=V.get(u['event'],{}).get('f');per=C.terminal_i//plan['timing']['frames'] if f else 0
        lo,hi=(samples(C,f[0]*per),samples(C,f[1]*per)) if f else (0,N)
        add('av-unheard',u['event'],lo,hi,'this event is meant to make no sound: '+str(u.get('reason')))
    return distinct(owed,[])
def finding(c,family,verdict,who,obs,kind,ledger=None):
    x=SEM.finding(c,RULE[family],verdict,who,obs,[who],kind,scope_ledger=ledger);x['evidence'].update(checker=CHECKER,checker_version=VERSION);return x
NATIVE={'plan-2':'plan-2','shot-plan':'shots-1','motion':'motion-3','renderrequest':'render-1'}
HEARD={'sound-plan':'sound-plan-2','audio-intent':'audio-intent-1'}
def scope_rows(c,family,rule=None,*,recorded=False):
    """Every owed unit as NEEDS REVIEW, and the decoded-film evidence it rests on."""
    need(family in RULE and rule in (None,RULE[family]),'unknown finished review')
    try:
        m,S=snapshot(c);A=S[c.id][0];need(A['kind']=='film','not the delivered film')
        want=dict(NATIVE,**(HEARD if family=='audiovisual-review' else {}));up=set(m._all_upstream(c.id));by={};sha={}
        for i,(a,p) in S.items():
            if i==c.id or i not in up or a['kind'] not in want:continue
            d=read(p)
            if isinstance(d,dict) and d.get('format')==want[a['kind']]:by.setdefault(a['kind'],[]).append(d);sha[a['kind']]=a['sha256']
        need(all(len(by.get(k,[]))==1 for k in NATIVE),'missing or ambiguous plan, shots, movement or render request')
        rates=[o.get('fps') for st in c.project.get('stages',[]) for o in st.get('makes',[]) if o['id']==c.id];need(len(rates)==1 and type(rates[0]) is int,'film has no one exact rate');rate=rates[0]
        q=[by[k][0] for k in ('plan-2','shot-plan','renderrequest','motion')]
        if family=='continuity':owed,held=continuity_units(*q,rate)
        elif all(len(by.get(k,[]))==1 for k in HEARD):owed,held=audiovisual_units(*q,rate,by['sound-plan'][0],by['audio-intent'][0],sha['sound-plan'])
        else:owed,held=[],[dict(id='audiovisual/source',why='the film does not descend from exactly one sound plan and one audio intent')]
        import gateset,policy
        rv=policy.POLICY['gates']['film']['final-decoded']
        if recorded:
            v=m.verdict(c.id,'final-decoded',rv);route=gateset.routed('film','final-decoded')
            live=v['evidence'] if v and route and v.get('tool')=='final-decoded@'+gateset.ident(route[1]) and v.get('sha256')==A['sha256'] else None
        else:live=gateset.witness_rows(m,c.id,A['version'],A['fp'],'final-decoded',rv)
        ok=SEM.technical_complete(live,q[3],rate)
        F=[finding(c,family,'NEEDS REVIEW',x['id'],x['why']+('; needs independent review of the finished film' if ok else '; the complete decoded film is not on record'),'proxy' if ok else 'declared',x) for x in owed]
        F+=[finding(c,family,'NEEDS REVIEW',x['id'],x['why'],'declared') for x in held]
        need(snapshot(c)[1]==S,'film or its sources changed during the check')
        return F,live
    except (Refused,ValueError,TypeError,KeyError,AttributeError,OSError,ArithmeticError,IndexError) as e:
        return [finding(c,family,'FAIL',c.id,str(e),'measured')],None
def gate(c,family):
    from film import semantic_manual_review as MR
    F,live=scope_rows(c,family);return MR.consume(c,family,F,live)
def continuity(c):
    need(RULE['continuity']=='FIN-CONT','continuity rule identity drift')
    return gate(c,'continuity')
def audiovisual(c):
    need(RULE['audiovisual-review']=='FIN-AV','audiovisual rule identity drift')
    return gate(c,'audiovisual-review')
T='finished_review:'
REGISTRY=[dict(id=RULE[f],family='finished-film-review',purpose=p,applies_to=['film'],inputs=i,unit='semantic-unit',tolerance='every owed unit, exact film, rate and frames; signed independent observation',tolerance_source='sealed plan, native clock and decoded film',department='quality',severity='blocking',controls=[T+'test_signed_review_of_every_unit_passes'],faults=[T+x for x in faults],checker=CHECKER+(':'+'continuity' if f=='continuity' else ':audiovisual')) for f,p,i,faults in (
 ('continuity','the finished picture keeps the planned state from shot to shot, with the duties this story owes',['film',*NATIVE.values(),'final-decoded'],['test_refusals','test_no_review_holds','test_unknown_duty_holds','test_signed_defect_stays']),
 ('audiovisual-review','the finished picture and its sound agree across the whole film',['film',*NATIVE.values(),*HEARD.values(),'final-decoded'],['test_refusals','test_no_review_holds','test_sound_source_missing_holds','test_signed_defect_stays']))]
