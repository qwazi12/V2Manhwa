"""Exact pre-motion source speech mouth work roster; no dialogue synthesis.
Uses only actual independently signed narrator/speaker source evidence. Every
front/side/threequarter view is a distinct future component, not a mirror.
"""
import copy
from finish import speech_performance as SP,production_cels as PC,sound_master as SM
from narration import source_review as SR
from motion import worker as W
KIND='mouth-source-requirements';RULES=KIND+'-1';WORKER='finish/mouth_source_requirements.py'
VIEWS=('front','side','threequarter')
def need(ok,msg):
    if not ok:raise ValueError(msg)
def hold(ok,msg):
    if not ok:raise PC.Hold(msg)
def requirements(plan,treatment,events,*,view=None):
    """Pure expected role roster. Source state, not future camera, sets the
    conservative all-view design scope. Never invent phonemes or expression."""
    from finish import performance_exposure as PE
    from plan import schema as X
    actors={x['id'] for x in plan['characters']};need(len(actors)==len(plan['characters']),'duplicate actor')
    mode=treatment['mode'];rows={a:[] for a in sorted(actors)}
    if mode in ('narrator_only','no_source_speech'):
        need(not events,'narration cannot request source actor mouth animation')
        return dict(mode=mode,actors=rows,views=list(VIEWS),authority='SOURCE_MOUTH_WORK_ONLY_NOT_ART_GEOMETRY_OR_APPROVAL')
    hold(mode=='diegetic_dialogue','source speech treatment unresolved')
    want={e['event']:e for e in treatment['events']};need(len(want)==len(treatment['events']) and set(want)=={e['event'] for e in events} and len(events)==len(want),'missing or foreign independently measured speaker event')
    V=view or X.View(plan)
    for e in events:
        src=want[e['event']];a=e['actor'];need(a in actors and all(e[k]==src[k] for k in ('actor','action','unit','shot','source','frame_window')),'foreign source event/actor/action')
        lo,hi=e['frame_window'];need(type(lo) is type(hi) is int and lo<hi,'invalid source dialogue window')
        states=[V.state_at(lo)['people'][a]]+[V.after[i]['people'][a] for i in V.order if lo<V.T[i]['effect']<hi]
        role=set()
        for s in states:
            z=PE.expression_role(s['expression']);hold(z is not None and s.get('present') is True,'unknown or absent source expression during speech');role.add(z)
        vis=sorted({p['viseme'] for p in e['phones']});hold(vis and set(vis)<=set(SP.PHONE.values()),'unmeasured/unsupported phoneme roster')
        for expr in sorted(role):
            for v in VIEWS:
                for shape in vis:
                    # Roster is per character source view/expression/viseme and
                    # can be reused for repeated dialogue, not one image per event.
                    k='mouth:'+v+':'+expr+':'+shape
                    hits=[r for r in rows[a] if r['role']==k]
                    if hits: hits[0]['events'].append(e['event'])
                    else:rows[a].append(dict(role=k,view=v,expression=expr,viseme=shape,events=[e['event']]))
    for a in rows:
        rows[a].sort(key=lambda z:z['role'])
        for r in rows[a]:r['events'].sort()
    return dict(mode=mode,actors=rows,views=list(VIEWS),authority='SOURCE_MOUTH_WORK_ONLY_NOT_ART_GEOMETRY_OR_APPROVAL')

def direct(m,ids):
    A=m.d['artifacts'];ids=[i for i in ids if A[i]['kind']!='code'];roles={'plan-2':'plan','audio-intent':'intent','narration':'narration'}
    need(len(ids)==len(set(ids))==3 and {A[i]['kind'] for i in ids}==set(roles) and all(not A[i]['draft'] for i in ids),'exact current non-draft source plan, intent and reviewed narration roles required')
    return {roles[A[i]['kind']]:i for i in ids}

def authorized(c,declared=None):
    from studio import media_authority as MA
    from assets import historical_character_archive as HA
    try:
        MA.active(KIND)
        if declared is None:return HA.require_read_scope(c.m,c.project,c.id,WORKER,KIND)
        MA.require(c.m,c.project,KIND,declared);return declared
    except (MA.Refused,HA.Hold) as e:raise PC.Hold('exact signed private source speech read scope absent') from e

def derive(c,m,ids,guards=()):
    role=direct(m,ids);PC.approved(c,m,[*ids,*guards]);A=m.d['artifacts']
    def doc(i):return W.exact_json(SM.read(m.file(i),A[i]['sha256']),'current source speech requirement input')
    p=doc(role['plan']);intent=doc(role['intent']);t=SP.treatment(p,intent);events=[]
    # Even non-actor narrative must retain current independent signed source
    # review; genuine no-source-speech has no mouth jobs.
    plan,proof,_=SP.reviewed_voice(m,role['plan'],role['narration']);need(plan==p,'foreign actual retimed source plan')
    w=proof['witness'];refs=w['scope']['inputs']
    if t['mode']=='diegetic_dialogue':
        base,al,*_=SR.scope(m,role['narration'],*(refs[k]['id'] for k in ('original_plan','source','reader')))
        events=SP.validate_diegetic(w['review'],base,al,p)
    else:
        need(not w['review'].get('diegetic'),'actual diegetic voice cannot be treated as narrator')
        if t['mode']=='narrator_only':
            SP.reviewed_narrator(m,role['plan'],role['intent'],role['narration'])
    z=requirements(p,t,events)
    return dict(format=RULES,inputs={k:SR.pin(m,i) for k,i in sorted(role.items())},review_sha256=W.sha(W.canon(proof)),requirements=z,provider_authorized=False,art_approved=False,production_release=False)

def declaration(o):
    from studio import role_output as RO
    need(RO.matches(o,dict(id=o.get('id'),kind=KIND,path=KIND+'.json')),'exact fixed legacy or artifact-scoped mouth source requirements output');return o

def gate(c):
    from finish import performance_record as PR
    from world import state_gate as WG
    def row(v,msg,kind='measured'):
        r=PR.row(c,'MOUTH-SOURCE-01',v,msg,kind);r['evidence'].update(checker=WORKER,checker_version=RULES);return r
    try:
        a=c.m.d['artifacts'][c.id];need(a['kind']==KIND and not a['draft'],'current source mouth work roster required')
        ids=PC.selected(a);direct(c.m,ids);authorized(c)
        m,S=WG.snapshot(c);d=derive(c,m,ids,PC.guarded(a))
        need(WG.read(c.file)==d and WG.snapshot(c)[1]==S,'source mouth requirement roster differs from current independently reviewed source')
        return [row('PASS','exact source speaker, independently measured viseme and all directional expression role requirements; no art approval')]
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
    doc=derive(c,live,selected,guards);CW.snapshot_same(live,c,rec,selected,guards);MA.active(KIND)
    q=MC.target(p,d);raw=RP.canonical(doc);MC.create_parent(p,q)
    with q.open('xb') as f:f.write(raw)
    MC.assert_only(p,q)
    return dict(format=RULES,mode=KIND,release=False,provider_authorized=False,selected=MC.selected_pins(rec,selected),guards=MC.selected_pins(rec,guards),output=dict(d,sha256=RP.sha(raw),bytes=len(raw)))
REGISTRY=[dict(id='MOUTH-SOURCE-01',family='mouth-work',department='finishing',purpose='exact source speech and independently measured phoneme/expression directional work requirements',applies_to=['studio'],checker=WORKER+':gate',inputs=['plan-2','audio-intent','narration'],unit='item',tolerance='exact signed source event and measured phone role; no inferred view or phonemes',tolerance_source='actual reviewed source speech and approved C2 design role acquisition downstream',severity='blocking',controls=[],no_control_reason='actual independently reviewed source speech not acquired in build-only tests',faults=['f_mouth_component_jobs:test_omitted_or_wrong_speaker_and_narrator'])]
