"""Whole-delivery exact source speech mouth proof completeness.

No upstream draft promotion. Every actual speaking frame across requested rates
must be backed by its own current independent mouth proof. Narrator-only and
no-source-dialogue are exact zero diegetic mouth obligations, not evidence of
visible performance or final sound quality.
"""
from fractions import Fraction
from finish import mouth_frame_proof as MP,speech_performance as SP,production_cels as PC,sound_master as SM
from grey3d.motion3_clock import MotionClock
from motion import worker as W
from narration import source_review as SR

KIND='speech-mouth-coverage';RULES=KIND+'-1';WORKER='finish/mouth_coverage.py'
BASE={'plan-2':'plan','stage':'stage','motion':'motion','audio-intent':'intent','narration':'narration','bloodshot-render-candidate':'candidate'}
need=MP.need;hold=MP.hold

def direct(m,ids):
    A=m.d['artifacts'];ids=[i for i in ids if A[i]['kind']!='code'];g={}
    need(len(ids)==len(set(ids)) and all(not A[i]['draft'] for i in ids),'duplicate or draft mouth coverage input')
    for i in ids:g.setdefault(A[i]['kind'],[]).append(i)
    need(set(BASE)<=set(g)<=set(BASE)|{MP.KIND} and all(len(g[k])==1 for k in BASE),'exact six source/actual candidate roles required')
    return {BASE[k]:g[k][0] for k in BASE},g.get(MP.KIND,[])

def key(z):return (z['actor'],z['event'],tuple(z['fps']),z['frame'],z['shot'],z['i'])

def required_obligations(speech,C,actual,rates):
    """Canonical source PCM obligations for already verified actual delivery frame roster."""
    mode=speech['treatment']['mode'];want={}
    if mode in ('narrator_only','no_source_speech'):
        need(not speech['tracks'],'narration/no speech cannot be converted into actor dialogue')
        return mode,want
    hold(mode=='diegetic_dialogue','silent/unknown source speech disposition has no approved visual implementation')
    events=speech['events'];need(len({e['event'] for e in events})==len(events),'duplicate source speech event')
    hold({e['event'] for e in speech['treatment']['events']}=={e['event'] for e in events}==set(speech['tracks']),'source speech event or independently aligned phone coverage incomplete')
    for e in events:
        for phone in e['phones']:
            a,b=phone['samples'];need(type(a) is type(b) is int and 0<=a<b<=int(C.duration*48000),'invalid phone sample range')
            for r in rates:
                width=48000//r
                for n in range(a//width,(b-1)//width+1):
                    z=actual.get((r,n));hold(z and z['shot']==e['shot'],'source word/phone spans foreign or absent candidate frame')
                    interval=[n*width,(n+1)*width]
                    # Reject sub-frame phone splits, no guessed shape/hold/interpolation.
                    pe,ph=MP.phone(speech,e['actor'],z['shot'],interval)
                    need(pe['event']==e['event'] and ph==phone,'phone/event coverage mismatch')
                    k=(e['actor'],e['event'],(r,1),n,z['shot'],z['i'])
                    need(k not in want,'duplicate/overlapping native speaking obligation')
                    want[k]=(interval,phone,z['image_sha256'])
    return mode,want

def coverage(speech,motion,candidate,proofs,*,rates):
    C=MotionClock.from_motion(motion);C.require_ticks(motion['samples'])
    need(type(rates) is list and rates and len(set(rates))==len(rates) and set(rates)<=set((24,48,60)) and set(candidate['rates'])==set(map(str,rates)),'wrong required candidate rates')
    actual={}
    for r in rates:
        step=C.export_step(r);N=len(C.full_export(r));rows=candidate['rates'][str(r)]
        need(len(rows)==N,'missing or extra actual candidate frames')
        for n,z in enumerate(rows):
            need(z['n']==n and z['i']==n*step and type(z['shot']) is str and bool(z['shot']),'wrong exact native candidate frame clock')
            actual[r,n]=z
    mode,want=required_obligations(speech,C,actual,rates)
    if mode in ('narrator_only','no_source_speech'):
        need(not proofs,'narration/no speech cannot be converted into actor dialogue')
        return dict(mode=mode,required=0,covered=0,proofs=[],holds=[],authority='NO_DIEGETIC_MOUTH_REQUESTS_ONLY_NO_VISUAL_OR_SOUND_APPROVAL')
    by={}
    for row in proofs:
        z=row['scope'];k=key(z)
        need(k not in by and k in want,'foreign, duplicate, narrator, or non-speaking mouth proof')
        interval,ph,image=want[k]
        need(z['samples']==interval and z['phone']==ph and z['frame_image']['sha256']==image,'wrong actual candidate pixels or source phone interval')
        by[k]=row
    hold(set(want)==set(by),'incomplete actual independent mouth proof roster: missing '+str(len(set(want)-set(by))))
    return dict(mode=mode,required=len(want),covered=len(by),proofs=sorted([r['pin'] for r in by.values()],key=lambda x:x['id']),holds=[],authority='EXACT_ALL_REQUESTED_DIEGETIC_MOUTH_FRAMES_ONLY_NO_SOUND_OR_RELEASE_APPROVAL')

def authorized(c,declared=None):
    from studio import media_authority as MA
    from assets import historical_character_archive as HA
    try:
        MA.active(KIND)
        if declared is None:return HA.require_read_scope(c.m,c.project,c.id,WORKER,KIND)
        MA.require(c.m,c.project,KIND,declared);return declared
    except (MA.Refused,HA.Hold) as e:raise PC.Hold('current exact mouth coverage source read authorization absent') from e

def derive(c,m,selected):
    role,proofs=direct(m,selected);PC.approved(c,m,[*role.values(),*proofs])
    A=m.d['artifacts']
    def doc(i):return W.exact_json(SM.read(m.file(i),A[i]['sha256']),'mouth coverage input')
    p=doc(role['plan']);t=SP.treatment(p,doc(role['intent']))
    if t['mode']=='no_source_speech':
        need(not t['events'],'source speech event omitted');speech=dict(treatment=t,events=[],tracks={})
    else:speech=SP.derive_registered(m,[role[k] for k in ('plan','stage','motion','intent','narration')])
    cand=doc(role['candidate']);motion=doc(role['motion'])
    need(role['motion'] in m._upstream(role['candidate']) and role['plan'] in m._upstream(role['motion']),'detached actual candidate/native source')
    rows=[]
    for i in proofs:
        d=doc(i);need(d['format']==MP.RULES and d['authority']=='EXACT_ACTUAL_FRAME_MOUTH_REVIEW_SCOPE_ONLY' and d['production_release'] is False and role['candidate'] in m._upstream(i),'foreign/stale per-frame proof')
        need(all(d['inputs'][k]==SR.pin(m,role[k]) for k in ('plan','stage','motion','intent','narration')),'foreign per-frame source input')
        rows.append(dict(scope=d['scope'],pin=SR.pin(m,i)))
    rates=sorted(int(k) for k in cand['rates']);z=coverage(speech,motion,cand,rows,rates=rates)
    return dict(format=RULES,inputs={k:SR.pin(m,i) for k,i in sorted(role.items())},rates=rates,coverage=z,production_release=False)

def declaration(o):
    need(o==dict(id=o.get('id'),kind=KIND,path=KIND+'.json'),'exact coverage output declaration')
    return o

def gate(c):
    from finish import performance_record as PR
    from world import state_gate as WG
    def row(v,msg,kind='measured'):
        r=PR.row(c,'MOUTH-COVER-01',v,msg,kind);r['evidence'].update(checker=WORKER,checker_version=RULES);return r
    try:
        a=c.m.d['artifacts'][c.id];need(a['kind']==KIND and not a['draft'],'exact non-draft mouth coverage')
        ids=PC.selected(a);role,_=direct(c.m,ids);authorized(c)
        m,S=WG.snapshot(c);PC.approved(c,m,[*ids,*PC.guarded(a)]);want=derive(c,m,ids)
        need(WG.read(c.file)==want and WG.snapshot(c)[1]==S,'mouth coverage differs from current actual evidence')
        return [row('PASS',want['coverage']['authority'])]
    except PC.Hold as e:return [row('NEEDS REVIEW',e,'declared')]
    except (Exception,SystemExit) as e:return [row('FAIL',e)]

def stage(m,root,project,selected,guards,output,declared,*,mode,approved_media=False):
    from studio import media_authority as MA
    from finish import production_cel_worker as CW
    from film import mux_coordinator as MC
    from render import proof_on_record as RP
    from types import SimpleNamespace
    need(mode==KIND and approved_media is True,'code-only hold');MA.active(KIND)
    d=declaration(declared);direct(m,selected);authorized(SimpleNamespace(m=m,project=project),d)
    p=CW.attempt_folder(m,output);live,c,rec=CW.selected_tree(m,root,project,selected,guards)
    PC.approved(c,live,[*selected,*guards]);doc=derive(c,live,selected);CW.snapshot_same(live,c,rec,selected,guards);MA.active(KIND)
    q=MC.target(p,d);raw=RP.canonical(doc);MC.create_parent(p,q)
    with q.open('xb') as f:f.write(raw)
    MC.assert_only(p,q)
    return dict(format=RULES,mode=KIND,release=False,provider_authorized=False,selected=MC.selected_pins(rec,selected),guards=MC.selected_pins(rec,guards),output=dict(d,sha256=RP.sha(raw),bytes=len(raw)))

REGISTRY=[dict(id='MOUTH-COVER-01',family='mouth-work',department='visual-qc',purpose='exact all-requested-rate source speaking mouth evidence coverage',applies_to=['studio'],checker=WORKER+':gate',inputs=list(BASE)+[MP.KIND],unit='item',tolerance='no missing, substituted or duplicate speaking frame; no inferred subframe transitions',tolerance_source='actual independently reviewed native mouth evidence and exact source speech, no narrator lip inference',severity='blocking',controls=[],no_control_reason='actual independently approved mouth art and observer media remain unproven',faults=['f_mouth_coverage:test_missing_foreign_and_wrong_frame','f_mouth_coverage:test_narrator_no_lip_sync'])]
