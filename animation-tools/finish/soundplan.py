"""SOUND PLAN FROM PHYSICAL EVENTS (sound-plan-2). Every cue is caused by something on record in the movement, and says what.

  python3 finish/soundplan.py build MOTION.json SHOTS.json OUT.json [WIND.json WIND_PIN.json WIND_CONTRACT.json] [SKELETON.json ...]
  python3 finish/soundplan.py check PLAN.json MOTION.json SHOTS.json [WIND.json WIND_PIN.json WIND_CONTRACT.json] [SKELETON.json ...]     exit 0 PASS, 1 FAIL, 3 NEEDS REVIEW, 2 refused

No sound is fetched, generated or mixed here. Every cue's source is a record of what has to be supplied: kind, and the least length.
Time is the movement's own clock (grey3d/motion3_clock.py): a cue sits on a native sample i, t = i / hz exactly, the same at 24, 48 and 60.

WHAT MAKES A CUE
  contact, mode plant, by a foot part      footstep at `acquire`, on the material of the surface stepped on
  contact, mode grip                       grip at `acquire`
  contact, mode slide                      slide: a lasting sound from `acquire` to `release`
  any other contact (touch, rest, plant)   impact at `acquire` when the two close at IMPACT m/s or faster; slower, it is listed unheard with the measured speed
  event impact / jump                      candidate onset at first sample; fall label alone never supplies a body collision
  event turn                               listed unheard: a turn makes no sound of its own (its steps are contacts)
  canonical wind field                      persistent proposed wind bed; actor cloth requires separate material/track evidence
  exertion                                 breath, where a person's pelvis has travelled at EFFORT m/s or faster for BREATH seconds: at the sample the effort ends
  narration and dialogue of the plan       one slot each, over the plan's own range of samples
A contact that is already there on the first sample has no start in this movement and is listed unheard with that reason.
Closing speed is measured from the joints that carry the two parts (the skeleton's part list says which); without it the cue says so.

INPUTS   motion-3;  shots-1 {shots, narration:[{id, text, i:[a,b]}], dialogue:[{id, speaker, text, i:[a,b]}]};
         wind-1 {format, spans:[{id, i:[a,b], speed, direction:[x,y,z]}]} (optional: the wind on record; none given, no wind and no cloth);  skeleton-1 files (optional)
OUTPUT   sound-plan-2 as gates/soundtrack.py reads it {format, motion:{sha256}, seconds, sample_rate, rates, cues, unheard, silences, loudness}, where a cue is
           {id, kind, t, i, t_exact:[num,den], tolerance, event, cause:{type, id, i, phase}, bed?:[a,b], bed_i?:[a,b], actor?, surface?, material?, speed?,
            source:{status:"to be supplied", kind, seconds_min}}
         and slots:[{id, kind:"narration|dialogue", speaker?, text, i:[a,b], t:[a,b], source:{status:"to be supplied", kind, seconds_min}}]
         silences and loudness are preserved only from exact independently supplied mix requirements; no inferred choices or mix.

RULES (check)
  SP-01 the plan is readable and bound to this movement
  SP-02 every cue names a cause that is on record, and sits exactly on the sample of that cause
  SP-03 every contact and every noisy event has a cue, or an explicit reason to be unheard
  SP-04 every source is a record of what is to be supplied: nothing was fetched or generated
  SP-05 narration and dialogue slots are the plan's, inside the film"""
import sys,json,math
from fractions import Fraction
from pathlib import Path
import numpy as np
HERE=Path(__file__).resolve().parent; ROOT=HERE.parent
for _d in('gates','grey3d','finish'):
    if str(ROOT/_d) not in sys.path: sys.path.insert(0,str(ROOT/_d))
from rendered import finding as _finding,sha,Bad,stamp_all,parent,on_record
from motion3_clock import ClockError
import xsheet as XS
if str(ROOT) not in sys.path: sys.path.insert(0,str(ROOT))
from world import wind_adapter as WA

VERSION=RULES='sp-2.4'; FORMAT='sound-plan-2'
SET=dict(impact=.5,                 # metres a second: two things that close slower than this make no impact sound
         effort=2.5, breath=.5,     # metres a second of the pelvis, and for how many seconds, before a breath is owed
         tolerance=.040,            # seconds a cue may be off in the finished sound (gates/soundtrack.py TOL: about one frame at 24)
         sample_rate=48000)
FOOT=('foot','toes','heel','ball','toe','sole')
LENGTH=dict(footstep=.10,grip=.10,impact=.20,bodyfall=.40,pushoff=.15,breath=.40)      # least seconds of a one-shot source
TO_SUPPLY='to be supplied'
def source(kind,seconds): return dict(status=TO_SUPPLY,kind=kind,seconds_min=round(float(seconds),4))

def _joint(part,actor,skeletons,names):
    """the joint that carries a part: from the skeleton's part list, else a joint of that very name"""
    p=(skeletons.get(actor) or {}).get('parts',{}).get(part)
    return p['frame'] if p and p['frame'] in names else part if part in names else None
def closing(M,c,skeletons):
    """metres a second at which the two sides of a contact close over the sample before `acquire`, or None with the reason"""
    i=c['i']['acquire']
    if i<1: return None,'it is there from the first sample'
    V=[]
    for side in (c['a'],c['b']):
        a=side.get('actor')
        if a is None: V.append(np.zeros(3)); continue               # a surface of an object: static unless it has a transform for every sample
        names,P=M.joints(a); j=_joint(side.get('part'),a,skeletons,names)
        if j is None: return None,f"no joint is known to carry {a}'s {side.get('part')}"
        V.append((P[i,names.index(j)]-P[i-1,names.index(j)])*float(M.hz))
    o=next((o for o in M.m.get('objects',[]) if o['id']==c['b'].get('object')),None); T=(o or {}).get('transforms')
    if isinstance(T,list) and len(T)==M.n: V[1]=(np.array(T[i]['p'],float)-np.array(T[i-1]['p'],float))*float(M.hz)
    return float(np.linalg.norm(V[0]-V[1])),''

def heard(M,c,skeletons,st):
    """what a contact sounds like: (cue kind, or None when it is unheard; the reason; closing speed or None)"""
    v,why=closing(M,c,skeletons); a=c['a']
    if c['i']['acquire']==0 and c['i'].get('approach') in (None,0): return None,'the contact is already there on the first sample: it has no start in this movement',v
    if c['mode']=='plant' and any(k in str(a.get('part','')).lower() or k==a.get('patch') for k in FOOT): return 'footstep','',v
    if c['mode'] in('grip','slide'): return c['mode'],'',v
    if v is None or v>=st['impact']: return 'impact',why,v
    return None,f"the two close at {v:.2f} m/s, below the {st['impact']} m/s at which a contact is heard",v

class WindReview(Bad):
    pass

def wind_field(motion,wind):
    """Caller-trusted bundle from separately registered raw/pin/contract.
    A bare wind-1 record is not proof of complete native wind or calm.
    """
    if wind is None: return None
    if not isinstance(wind,dict) or set(wind)!={'raw','pin','contract'}:
        raise WindReview('wind-1 requires exact raw bytes, independent source pin and adapter contract')
    try:return WA.adapt(motion,wind['raw'],wind['pin'],wind['contract'])
    except WA.ReviewRequired as x:raise WindReview(str(x)) from x
    except (WA.WindError,ValueError,TypeError,KeyError,ArithmeticError) as x:raise Bad(f'canonical wind refused: {x}') from x

def wind_beds(field):
    if field is None:return []
    # Merge consecutive nonzero native ticks even across authored spans/cuts.
    # Acoustic onset is not measured; proposed bed begins at first positive
    # sampled velocity, stops at first calm tick/terminal. Singleton terminal
    # positive sample is not an audio-duration event.
    rows=field['samples'];out=[];a=None
    for k,r in enumerate(rows):
        positive=math.hypot(*r['velocity_mps'])>0
        if positive and a is None:a=k
        if a is not None and (not positive or k==len(rows)-1):
            b=k; spans=list(dict.fromkeys(x['source_span'] for x in rows[a:b+(1 if positive else 0)]))
            out.append(dict(id='wind-run:'+spans[0],i=[a,b],source_spans=spans,peak_speed_mps=max(math.hypot(*x['velocity_mps']) for x in rows[a:b+(1 if positive else 0)])))
            a=None
    return out

# ================================================================ build
def build(motion,shots,wind=None,skeletons=None,motion_sha=None,settings=None):
    try: return _build(motion,shots or {},wind,skeletons or {},motion_sha,dict(SET,**(settings or {})))
    except ClockError as x: raise Bad(f'the clock refuses: {x}')
def _build(motion,shots,wind,skeletons,motion_sha,st):
    field=wind_field(motion,wind)
    M=XS.Motion(motion); T=lambda i:M.clock.time(i); cues=[]; unheard=[]; surf={s['id']:s for s in motion.get('surfaces',[])}
    def cue(id,kind,i,cause,src,bed=None,**more):
        c=dict(id=id,kind=kind,t=float(T(i)),i=i,t_exact=XS.pair(T(i)),tolerance=st['tolerance'],event=cause['id'],cause=dict(cause,i=i),source=src,**{k:v for k,v in more.items() if v is not None})
        if bed: c.update(bed=[float(T(bed[0])),float(T(bed[1]))],bed_i=list(bed))
        cues.append(c)
    for c in motion.get('contacts',[]):
        a,b=c['a'],c['b']; i,release,rel=M.contact_span(c); kind,why,v=heard(M,c,skeletons,st); s=surf.get(b.get('surface'),{}); mat=s.get('material') or 'unknown material'
        if kind is None: unheard.append(dict(event=c['id'],reason=why)); continue
        src=dict(footstep=f'footstep on {mat}',grip='grip',slide=f'slide on {mat}',impact='impact, speed unknown: '+why if v is None else f'impact at {v:.1f} m/s')[kind]
        cue(f"{kind}:{c['id']}",kind,i,dict(type='contact',id=c['id'],phase='acquire'),source(src,T(rel)-T(i) if kind=='slide' else LENGTH[kind]),bed=(i,rel) if kind=='slide' else None,actor=a.get('actor'),surface=b.get('surface'),material=s.get('material'),speed=None if v is None else round(v,3))
    for e in motion.get('events',[]):
        a,b=(M.clock.sample_i(i) for i in e['i']); cs=dict(type='event',id=e['id'])
        if e['kind']=='turn': unheard.append(dict(event=e['id'],reason='a turn makes no sound of its own; its steps are contacts')); continue
        if e['kind']=='fall':
            unheard.append(dict(event=e['id'],reason='fall trajectory is not body landing; no measured receiver contact onset follows from the terminal sample; actual contact candidates retained separately'));continue
        kind,i,ph=dict(impact=('impact',a,'first sample'),jump=('pushoff',a,'first sample'))[e['kind']]; v,j=M.speed(e['actor'],max(0,i-1),i) if e.get('actor') in M.actors else (None,'')
        cue(f"{kind}:{e['id']}",kind,i,dict(cs,phase=ph),source(kind+(f' at {v:.1f} m/s' if v is not None else ''),LENGTH[kind]),actor=e.get('actor'),speed=None if v is None else round(v,3))
    cloth_review=[]
    for w in wind_beds(field):
        a,b=w['i']; cs=dict(type='wind',id=w['id'],phase='span',source_spans=w['source_spans'])
        if b>a:
            cue(f"wind:{w['id']}",'wind',a,cs,source('wind bed candidate; acoustic placement unverified',T(b)-T(a)),bed=(a,b),speed=w['peak_speed_mps'])
        else:unheard.append(dict(event=w['id'],reason='positive wind only at terminal; no in-film bed duration'))
        for actor in M.actors:
            if any(M.present(actor,i) for i in range(a,b+1)):
                cloth_review.append(dict(wind_event=w['id'],actor=actor,i=[a,b],status='NEEDS REVIEW',reason='actor presence is not garment ownership, material, exposure or measured motion; no cloth cue scheduled'))
    for p in M.actors:                                             # breath: where the pelvis has worked
        names,P=M.joints(p)
        if 'pelvis' not in names: continue
        v=np.linalg.norm(np.diff(P[:,names.index('pelvis')],axis=0),axis=1)*float(M.hz); hard=np.where(np.isfinite(v),v,0)>=st['effort']; k=0
        while k<len(hard):
            e=k
            while e<len(hard) and hard[e]: e+=1
            if e>k and Fraction(e-k)/M.hz>=Fraction(st['breath']).limit_denominator(1000): cue(f'breath:{p}:{e}','breath',e,dict(type='exertion',id=f'{p}:{k}-{e}',phase='end',span=[k,e]),source('breath after effort',LENGTH['breath']),actor=p)
            k=max(e,k+1)
    slots=[]
    for kind in('narration','dialogue'):
        for n in shots.get(kind,[]) if isinstance(shots,dict) else []:
            a,b=(M.clock.sample_i(i) for i in n['i'])
            if b<=a: raise Bad(f"{kind} {n['id']} has no length")
            slots.append(dict(id=n['id'],kind=kind,text=n.get('text',''),i=[a,b],t=[float(T(a)),float(T(b))],source=source(kind+(' by '+n['speaker'] if n.get('speaker') else ''),T(b)-T(a)),**({'speaker':n['speaker']} if n.get('speaker') else {})))
    cues.sort(key=lambda c:(c['i'],c['id']))
    from finish import mix_requirements as MIX
    req=shots.get('mix_requirements');loud,silences=MIX.plan_fields(req,M.clock,shots.get('shots'),cues,slots)
    return dict(format=FORMAT,version=VERSION,motion=dict(sha256=motion_sha),seconds=float(M.clock.duration),seconds_exact=XS.pair(M.clock.duration),sample_rate=st['sample_rate'],rates=list(XS.RATES),settings=st,cues=cues,unheard=unheard,slots=slots,silences=silences,loudness=loud,**({'mix_requirements':req} if req is not None else {}),
                wind_binding=None if field is None else dict(field_sha256=WA.digest(field),provenance=field['provenance'],status='DIAGNOSTIC PROPOSAL ONLY'),cloth_review=cloth_review,
                not_built='sources, levels and the actual mix are not made here; every source is a record of what must be supplied; authored targets are not measured audio')

# ================================================================ check
WHAT={'SP-01':'a readable sound plan, bound to this movement','SP-02':'every cue has a cause on record and sits exactly on its sample','SP-03':'every contact and noisy event has a cue or a reason to be unheard','SP-04':'every source is a record of what is to be supplied','SP-05':'narration and dialogue slots are the plan\'s, inside the film'}
def check(plan,motion,shots,wind=None,skeletons=None,motion_sha=None,artifact=None):
    art=artifact or ('soundplan','')
    def f(rule,v,o,ent='film',units=(),unit='plan',fault='',at='',**k): return _finding(rule,v,o,WHAT[rule],entity=ent,units=units or ['plan'],unit=unit,source='the sound plan against the movement, the wind record and the plan',checker=('finish/soundplan.py',VERSION),artifact=art,fault=fault,at=at or fault,**k)
    try:
        if not isinstance(plan,dict) or plan.get('format')!=FORMAT: return [f('SP-01','FAIL','the plan is not in the format sound-plan-2',fault='format')]
        M=XS.Motion(motion); F=[]; hz=M.hz
        expected=_build(motion,shots or {},wind,skeletons or {},motion_sha,SET)
        field=wind_field(motion,wind)
        if not motion_sha or not (plan.get('motion') or {}).get('sha256'): F.append(f('SP-01','NEEDS REVIEW','the sound plan is not tied to a movement file by its hash',kind='declared',fault='unbound'))
        elif plan['motion']['sha256']!=motion_sha: F.append(f('SP-01','FAIL','the sound plan was made for another movement file',fault='stale-movement'))
        if plan.get('version')!=VERSION or plan.get('settings')!=SET or plan.get('wind_binding')!=expected['wind_binding']:
            F.append(f('SP-01','FAIL','stale rule, sound settings or exact canonical wind binding',fault='wind-or-settings'))
        if plan.get('seconds_exact')!=XS.pair(M.clock.duration): F.append(f('SP-01','FAIL',f"the plan is {plan.get('seconds')} s long and the movement {float(M.clock.duration)} s",fault='length'))
        if any(x['verdict']=='FAIL' for x in F): return stamp_all(F,art)
        if not F: F.append(f('SP-01','PASS',f"{len(plan['cues'])} cues over {float(M.clock.duration)} s",units=['plan']))
        # what is on record that could cause a sound: (type, id) -> the samples a cue of it may sit on
        C={c['id']:c for c in motion.get('contacts',[])}; E={e['id']:e for e in motion.get('events',[])}; Wd={w['id']:w for w in wind_beds(field)}; bad=0; ids=[c.get('id') for c in plan['cues']]
        def where(cs,kind):
            t,i=cs.get('type'),cs.get('id')
            if t=='contact' and i in C: return C[i]['i']['acquire']
            if t=='event' and i in E and E[i]['kind'] not in ('turn','fall'): return E[i]['i'][0]
            if t=='wind' and i in Wd: return Wd[i]['i'][0]
            if t=='exertion' and kind=='breath':
                a,b=cs.get('span',[0,0]); names,P=M.joints(str(i).split(':')[0]) if str(i).split(':')[0] in M.actors else ([],None)
                if 'pelvis' in names and 0<=a<b<=M.n-1 and (np.linalg.norm(np.diff(P[a:b+1,names.index('pelvis')],axis=0),axis=1)*float(hz)>=plan['settings']['effort']).all() and Fraction(b-a)/hz>=Fraction(plan['settings']['breath']).limit_denominator(1000): return b
            return None
        for c in plan['cues']:
            cs=c.get('cause') or {}; w=where(cs,c.get('kind')); n=str(c.get('id')); late=None if w is None or type(c.get('i')) is not int else c['i']-w
            if ids.count(c.get('id'))>1 or not c.get('id'): bad+=1; F.append(f('SP-02','FAIL','the cue id is missing or used twice',n,[n],'cues','cue-id',n))
            elif w is None: bad+=1; F.append(f('SP-02','FAIL',f"the cue names no cause that is on record ({cs.get('type')} {cs.get('id')!r})",n,[n],'cues','no-cause',n))
            elif late!=0 or c.get('t_exact')!=XS.pair(M.clock.time(w)) or abs(c.get('t',-1)-float(M.clock.time(w)))>1e-9 or c.get('event')!=cs.get('id'):
                bad+=1; F.append(f('SP-02','FAIL',f"the cue is at sample {c.get('i')} ({c.get('t')} s); its cause {cs.get('id')} is at sample {w} ({float(M.clock.time(w))} s)"+(f": {abs(late)} samples, {abs(float(Fraction(late)/hz*24)):.2f} frames at 24, {'late' if late>0 else 'early'}" if late else ''),n,[n],'cues','late-cue',n))
            elif c.get('bed_i') and (c['bed_i']!=([M.contact_span(C[cs['id']])[0],M.contact_span(C[cs['id']])[2]] if cs['type']=='contact' else Wd[cs['id']]['i']) or c.get('bed')!=[float(M.clock.time(i)) for i in c['bed_i']]): bad+=1; F.append(f('SP-02','FAIL','the lasting sound does not run over the span of its cause',n,[n],'cues','bed',n))
        if not bad: F.append(f('SP-02','PASS',f"{len(ids)} cues, each on the sample of a cause on record",units=ids or ['no cue'],unit='cues'))
        have={(c['cause']['type'],c['cause']['id']) for c in plan['cues'] if c.get('cause')}; un={u.get('event'):str(u.get('reason','')).strip() for u in plan.get('unheard',[])}; need=[('contact',i) for i in C]+[('event',i) for i in E]+[('wind',i) for i in Wd]; miss=0
        for t,i in need:
            if (t,i) in have: continue
            if not un.get(i): miss+=1; F.append(f('SP-03','FAIL',f'the {t} {i} has no cue and no reason to be unheard',str(i),[str(i)],'events','no-cue',str(i)))
            elif t=='contact' and (k_:=heard(M,C[i],skeletons or {},plan['settings'])[0]) is not None: miss+=1; F.append(f('SP-03','FAIL',f'the contact {i} is listed unheard, but by the movement it makes a sound ({k_})',str(i),[str(i)],'events','wrongly-unheard',str(i)))
            elif t=='event' and E[i]['kind'] not in ('turn','fall') or t=='wind' and Wd[i]['i'][1]>Wd[i]['i'][0]: miss+=1; F.append(f('SP-03','FAIL',f'the {t} {i} is listed unheard; an impact, jump or wind always has a cue',str(i),[str(i)],'events','wrongly-unheard',str(i)))
        for u in set(un)-{i for _,i in need}: miss+=1; F.append(f('SP-03','FAIL',f'{u} is listed unheard and is nothing on record',str(u),[str(u)],'events','no-cause',str(u)))
        if not miss: F.append(f('SP-03','PASS',f'{len(need)} contacts, events and wind spans: each has a cue or a reason',units=[i for _,i in need] or ['nothing on record'],unit='events'))
        S=[c for c in plan['cues']+plan.get('slots',[]) if not (isinstance(c.get('source'),dict) and c['source'].get('status')==TO_SUPPLY and c['source'].get('kind') and isinstance(c['source'].get('seconds_min'),(int,float)) and c['source']['seconds_min']>0 and set(c['source'])=={'status','kind','seconds_min'})]
        for c in S: F.append(f('SP-04','FAIL',f"the source of {c.get('id')} is not a record of what is to be supplied (status, kind, least length): {json.dumps(c.get('source'))[:120]}",str(c.get('id')),[str(c.get('id'))],'cues','source',str(c.get('id'))))
        if not S: F.append(f('SP-04','PASS','every source is still to be supplied: kind and least length',units=[c['id'] for c in plan['cues']+plan.get('slots',[])] or ['no cue'],unit='cues'))
        want=[(k,n['id'],[M.clock.sample_i(i) for i in n['i']],n.get('text',''),n.get('speaker')) for k in('narration','dialogue') for n in (shots.get(k,[]) if isinstance(shots,dict) else [])]; got=[(s.get('kind'),s.get('id'),s.get('i'),s.get('text',''),s.get('speaker')) for s in plan.get('slots',[])]
        F.append(f('SP-05','PASS' if got==want else 'FAIL',f'{len(want)} slots, as the plan gives them' if got==want else f'the plan gives {len(want)} narration and dialogue slots; the sound plan has {len(got)}, or other ranges, words or speakers',units=[w[1] for w in want] or ['no slot'],unit='slots',fault='' if got==want else 'slots',at='slots'))
        # Existing checks provide useful per-fault diagnostics; exact replay
        # additionally rejects duplicate-cause aliases, wrong cue kind/actor,
        # forged source data, missing beds, extra/missing event dispositions,
        # and unauthorized edits to source-declared silence/loudness.
        if plan.get('cues')!=expected['cues']:
            F.append(f('SP-02','FAIL','cue list differs from independently rebuilt exact causal cue plan',fault='cue-replay'))
        if plan.get('unheard')!=expected['unheard'] or plan.get('cloth_review')!=expected['cloth_review']:
            F.append(f('SP-03','FAIL','missing, duplicate or altered unheard/cloth review dispositions',fault='disposition-replay'))
        if plan.get('slots')!=expected['slots']:
            F.append(f('SP-05','FAIL','slot metadata differs from exact source plan',fault='slot-replay'))
        if {k:v for k,v in plan.items() if k not in ('cues','unheard','cloth_review','slots')}!={k:v for k,v in expected.items() if k not in ('cues','unheard','cloth_review','slots')}:
            F.append(f('SP-01','FAIL','plan header or unsupported extra claims differ from exact replay',fault='plan-replay'))
        if field is None:
            F.append(f('SP-03','NEEDS REVIEW','no independently registered native wind field; not evidence of calm',kind='declared',fault='wind-unbound'))
        return stamp_all(F,art)
    except WindReview as x:return [f('SP-01','NEEDS REVIEW',str(x),kind='declared',fault='wind-unbound')]
    except (Bad,ClockError,KeyError,TypeError,IndexError,AttributeError,ValueError) as x: return [f('SP-01','FAIL',f'the check could not be carried out: {type(x).__name__}: {x}',fault='input')]
def _extras(paths):
    raw=pin=contract=None; SK={}
    for p in paths:
        data=Path(p).read_bytes();d=WA.raw_json(data)
        if not isinstance(d,dict):continue
        fmt=d.get('format')
        if fmt=='wind-1':
            if raw is not None:raise Bad('duplicate raw wind input')
            raw=data
        elif fmt==WA.CONTRACT:
            if contract is not None:raise Bad('duplicate wind contract input')
            contract=d
        elif fmt=='wind-adapter-pin-1':
            if pin is not None or set(d)!={'format','pin'}:raise Bad('duplicate or invalid independent wind pin input')
            pin=d['pin']
        elif fmt=='skeleton-1':SK[sha(p)]=d
    wind=None if raw is None and pin is None and contract is None else dict(raw=raw,pin=pin,contract=contract)
    return wind,SK
def _named(M,SK): return {a:SK[s['sha256']] for a,s in M.get('skeletons',{}).items() if s.get('sha256') in SK}
def gate(c):
    """for studio/gateset.py: the sound-plan-2 file c.file against the movement, shots, wind and skeletons ON RECORD as its inputs"""
    me=on_record(c.m,c.id,c.file)
    try: (mp,M),(_,S)=parent(c,'motion-3'),parent(c,'shots-1'); wind,SK=_extras([c.m.file(p['id']) for p in c.m.d['artifacts'][c.id]['parents'] if c.m.file(p['id']).suffix=='.json' and c.m.file(p['id'])!=mp])
    except (Bad,ValueError,OSError) as x: return [_finding('SP-01','FAIL',str(x),WHAT['SP-01'],entity='film',units=['plan'],unit='plan',artifact=me,checker=('finish/soundplan.py',VERSION),fault='input',at='input')]
    return check(json.loads(Path(c.file).read_text()),M,S,wind,_named(M,SK),sha(mp),me)

def _r(id,unit,controls,faults): return dict(id=id,family='sound',purpose=WHAT[id],applies_to=['sound-cue','contact','reaction'],inputs=['sound-plan-2','motion-3','shots-1','wind-1','wind-adapter-pin-1','wind-adapter-contract-1','skeleton-1'],unit=unit,tolerance=SET,tolerance_source='finish/soundplan.py SET: engineering choices, to be reviewed',department='sound',severity='blocking',controls=[(x if ':' in x else 'f8:'+x) for x in controls],faults=[(x if ':' in x else 'f8:'+x) for x in faults],checker='finish/soundplan.py')
REGISTRY=[_r('SP-01','plan',['SP-OK','sound_editorial:test_source_authored_mix_targets_two_native_scopes'],['SP-STALE','sound_editorial:test_source_authored_mix_targets_two_native_scopes']),_r('SP-02','cues',['SP-OK','SP-RATES','terminal_contact:test_slide_to_terminal','terminal_contact:test_initial_null_approach'],['SP-LATE','SP-NO-CAUSE','terminal_contact:test_null_release_ends_early','terminal_contact:test_missing_acquire']),_r('SP-03','events',['SP-OK'],['SP-NO-CUE','SP-SILENCED']),_r('SP-04','cues',['SP-OK'],['SP-FETCHED']),_r('SP-05','slots',['SP-OK'],['SP-SLOT'])]

if __name__=='__main__':
    a=sys.argv[1:]; rd=lambda p:json.loads(Path(p).read_text())
    try:
        if a[:1]==['build'] and len(a)>=4:
            M=rd(a[1]); wind,SK=_extras(a[4:]); P=build(M,rd(a[2]),wind,_named(M,SK),sha(a[1])); Path(a[3]).write_text(json.dumps(P)); print(f"{len(P['cues'])} cues, {len(P['unheard'])} unheard, {len(P['slots'])} slots")
        elif a[:1]==['check'] and len(a)>=4:
            M=rd(a[2]); wind,SK=_extras(a[4:]); F=check(rd(a[1]),M,rd(a[3]),wind,_named(M,SK),sha(a[2])); [print(x['verdict'],x['rule'],x['observed']) for x in F if x['verdict']!='PASS']; v=XS.verdict(F); print(v); sys.exit(dict(PASS=0,FAIL=1).get(v,3))
        else: print(__doc__.split('\n\n')[0]); sys.exit(2)
    except (Bad,ClockError) as x: print('REFUSED:',x); sys.exit(2)
