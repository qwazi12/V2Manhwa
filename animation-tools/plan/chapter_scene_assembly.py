"""Compile canonical chapter scene occurrences onto one exact editorial clock.

This is a data-only semantic/edit plan, not independent metric scene authority.
Location changes are edits, never a physical trajectory or an invented arrival.
Every local action retains its original source event and unaltered phase times.
"""
import copy
from fractions import Fraction
from plan import chapter_intent as CI, planner as PP, schema as X
from grey3d.motion3_clock import MotionClock
FORMAT='chapter-scene-assembly-1'; SCENE='chapter-scene-intent-1'; RATES=(24,48,60)
class Refused(ValueError):pass
def need(ok,why):
    if not ok:raise Refused(why)
def signed(obj,key):return dict(obj,**{key:X.sha(obj)})
def bound(a,b,C,rates):
    # Canonical plan units 24 fps; native clock 240 Hz retains exact common cuts.
    aa,bb=a*10,b*10
    need(0<=aa<bb<C.samples_n,'invalid global scene interval')
    need(all(aa%C.export_step(r)==bb%C.export_step(r)==0 for r in rates),'non-common scene/edit boundary; never round source timing')
    return dict(plan_frames=[a,b],native_range=[aa,bb],time=[[Fraction(a,24).numerator,Fraction(a,24).denominator],[Fraction(b,24).numerator,Fraction(b,24).denominator]],exports={str(r):[aa//C.export_step(r),bb//C.export_step(r)] for r in rates})
def local_timing(v,offset):
    return dict(f=[x-offset for x in v['f']],effect=v['effect']-offset,phases={k:[x-offset for x in z] for k,z in v['phases'].items()})
def names(P,ctx):
    out={}; seen={}
    for rows,kind in ((P['characters'],'character'),(P['props'],'prop'),(P['places'],'location')):
        for item in rows:
            label=CI._label(item['name']); matches=[k for k,r in ctx['registry_context'].items() if r['kind']==kind and label in {CI._label(r['name']),*(CI._label(a) for a in (r.get('aliases') or []))}]
            need(len(matches)==1,'canonical scene identity missing or ambiguous: '+item['id'])
            need(matches[0] not in seen,'multiple plan identities for one canonical entity: '+matches[0]);out[item['id']]=matches[0];seen[matches[0]]=item['id']
    return out

def compile(P,req,*,rates=RATES):
    need(tuple(rates)==RATES,'unsupported delivery rates; exact 24/48/60 contract required')
    need(P.get('format')==X.FORMAT and P['plan_sha256']==X.sha({k:v for k,v in P.items() if k!='plan_sha256'}),'stale source plan hash')
    need(P['status']=='COMPLETE' and not P['unresolved'] and not any(r['verdict']=='FAIL' for r in X.check(P)),'unresolved or invalid source plan')
    ctx,rows,groups,holds=CI.visual_rows(P,req)
    need(not [h for h in holds if h['code']!='SEPARATE_CANONICAL_LOCATION_SCENES_REQUIRE_NATIVE_SCENE_ASSEMBLY'],'unresolved canonical panel/source intent')
    need(bool(groups),'canonical scene assembly requires at least one exact location occurrence')
    N=P['timing']['frames'];C=MotionClock(Fraction(240),N*10+1); T=P['timing']['actions'];I=names(P,ctx);U={x['unit']:x['panel'] for x in ctx['reader_unit_map']};R={r['panel']:r for r in rows};A={a['id']:a for a in P['actions']}; V=X.View(P)
    source_occurrence={}; action_scene={}; scenes=[];cross=[];cur=0
    for n,g in enumerate(groups):
        a,b=g['i'];sid=f'scene-{n+1:03d}'
        need(a==cur,'scene timeline gap, overlap, or missing opening span');window=bound(a,b,C,rates);cur=b
        # The canonical partition is chronological source-reading order, not a
        # proof of elapsed diegetic time. No action can straddle a scene edit.
        ids=[x['id'] for x in P['actions'] if x['unit'] in g['units']]
        need(ids and all(a<=T[i]['f'][0]<T[i]['f'][1]<=b for i in ids),'source action spans a location transition; physical cut timing needs independent review')
        need(all(i not in action_scene for i in ids),'duplicate action in scene partition')
        action_scene.update((i,sid) for i in ids)
        for p in g['panels']:need(p not in source_occurrence,'duplicate canonical source panel');source_occurrence[p]=sid
        # roster is traceable to visible source panel or explicit source action,
        # not the original single-world default's globally present actors/props.
        refs=set(i for p in g['panels'] for i in R[p]['actors']+R[p]['props'])
        for i in ids:
            x=A[i];refs.update(k for k in (x['actor'],x.get('recipient'),x.get('target'),*(x.get('affects') or [])) if isinstance(k,str) and k in I)
        roster=[dict(plan_id=i,entity=I[i],kind=ctx['registry_context'][I[i]]['kind'],panels=[p for p in g['panels'] if i in R[p]['actors']+R[p]['props']],events=[A[j]['event'] for j in ids if A[j]['role']=='told' and i in (A[j]['actor'],A[j].get('recipient'),A[j].get('target'))]) for i in sorted(refs)]
        for x in roster:need(x['panels'] or x['events'],'non-source roster asset in scene')
        # Local timing and shot constraints are recomputed for each scene. Keep
        # source actions verbatim; their global links remain in the assembly.
        LT={i:local_timing(T[i],a) for i in ids};acts=[A[i] for i in ids]
        part=PP.shared_cuts(acts,LT,b-a,2)
        shots=[];old=[]
        for j,(lo,hi,main) in enumerate(part):
            need(PP.SHOT_MIN<=hi-lo<=PP.SHOT_MAX,'scene shot too short/long: no hidden padding or cut rounding')
            hits=[R[p] for p in g['panels'] if max(a+lo,R[p]['intent_window'][0])<min(a+hi,R[p]['intent_window'][1])]
            need(hits,'scene shot has no canonical panel scope')
            focus,body,purpose=PP.subject(main);purpose='establish' if j==0 else purpose
            visible=list(dict.fromkeys(x for r in hits for x in r['actors']));extras=[i for i in visible if i!=focus]
            need(focus=='world' or focus in refs,'camera focus not present in scene source roster')
            opts=PP.framing(purpose,focus,body,bool(extras),{PP.ACTIONS[x['verb']]['channel'] for x in acts if x['role']=='told' and lo<=LT[x['id']]['f'][0]<hi},False,old)
            shot=dict(id=f'{sid}-shot-{j+1:03d}',scene=sid,window=bound(a+lo,a+hi,C,rates),local_frames=[lo,hi],panels=[r['panel'] for r in hits],source_units=list(dict.fromkeys(u for r in hits for u in r['units'])),focus=focus,extra=extras,part=body,purpose=purpose,required_action_ids=[i for i in ids if lo<=LT[i]['f'][0]<hi],**{k:opts[k] for k in ('size','angle','move')},authority='SOURCE_INFORMED_EDIT_INTENT_ONLY_REQUIRES_METRIC_CAMERA_AND_FRAME_GATE')
            shots.append(shot);old.append(shot)
        for i in ids:
            x=A[i]
            need(any(s['local_frames'][0]<=LT[i]['f'][0]<s['local_frames'][1] and (x['actor']=='world' or x['actor']==s['focus'] or x['actor'] in s['extra'] or any(z['plan_id']==x['actor'] and z['events'] for z in roster)) for s in shots),'unmapped source action')
        # Preserve semantic state from the source-linked plan as review input,
        # but strip all world geometry/default presence and unknown transport.
        # A snapshot is NOT permission to transplant any body's root/velocity.
        def boundary(f):
            st=V.state_at(f);people={i:{k:copy.deepcopy(st['people'][i][k]) for k in ('conscious','posture','balance','expression','eyes','hands','held_by')} for i in sorted(refs&st['people'].keys())}
            props={i:{k:copy.deepcopy(st['things'][i][k]) for k in ('condition','held_by','motion')} for i in sorted(refs&st['things'].keys())}
            return dict(people=people,props=props,authority='SEMANTIC_PLAN_CANDIDATE_REQUIRES_SOURCE_STATE_REVIEW_NO_POSITION_OR_PRESENCE_TRANSFER')
        s=dict(format=SCENE,id=sid,location=g['location'],occurrence=n+1,panel_ids=g['panels'],source_units=g['units'],window=window,roster=roster,actions=[dict(source_action=copy.deepcopy(A[i]),local_timing=LT[i],global_timing=copy.deepcopy(T[i])) for i in ids],shots=shots,opening_semantics=boundary(a),closing_semantics=boundary(b-1),native_layout=None,production_blocking=True)
        scenes.append(signed(s,'scene_sha256'))
    need(cur==N and set(action_scene)==set(A),'scene partition omitted action or terminal frames')
    need(set(source_occurrence)=={r['panel'] for r in rows if not r['excluded']},'scene partition lost canonical art panel')
    for x in A.values():
        for r in x['relations']:
            y=r['to'];need(y in action_scene,'unbound action link')
            if action_scene[y]!=action_scene[x['id']]:
                need(r['type']=='once' and T[y]['f'][1]<=T[x['id']]['f'][0],'cross-scene simultaneous/physical action relation is unresolved')
                cross.append(dict(from_action=y,to_action=x['id'],relation=r['type'],authority='ORDER_ONLY_NOT_PHYSICAL_TRANSFER'))
    edits=[]
    for s,t in zip(scenes,scenes[1:]):
        shared=sorted({r['entity'] for r in s['roster']}&{r['entity'] for r in t['roster']});at=s['window']['plan_frames'][1]
        # Source registry identity carries across cuts; an observed prop or
        # actor's physical state does not. Explicitly compare each shared
        # entity candidate and preserve missing/unresolved ownership evidence.
        by={r['entity']:r for r in s['roster']};there={r['entity']:r for r in t['roster']}
        continuity=[]
        for ent in sorted(set(by)|set(there)):
            prev=by.get(ent);nxt=there.get(ent);kind=(prev or nxt)['kind'];key='people' if kind=='character' else 'props' if kind=='prop' else None
            before=s['closing_semantics'].get(key,{}).get(prev['plan_id']) if prev and key else None
            after=t['opening_semantics'].get(key,{}).get(nxt['plan_id']) if nxt and key else None
            continuity.append(dict(entity=ent,kind=kind,source_scope='BOTH_SCENES' if prev and nxt else 'PREVIOUS_ONLY' if prev else 'NEXT_ONLY',before_candidate=before,after_candidate=after,authority='IDENTITY_ONLY_STATE_REVIEW_REQUIRED',transport=None))
        edits.append(dict(id=f'edit-{len(edits)+1:03d}',kind='EDITORIAL_LOCATION_CUT',from_scene=s['id'],to_scene=t['id'],out_shot=s['shots'][-1]['id'],in_shot=t['shots'][0]['id'],at_frame=at,at_native=10*at,shared_identity=shared,continuity=continuity,diegetic_elapsed=None,physical_transfer=None,required_review=['SOURCE_CHRONOLOGY_AND_ELAPSED_TIME','INDEPENDENT_SCENE_NATIVE_LAYOUT','CROSS_SCENE_ACTOR_PROP_STATE_AND_TRANSPORT','NARRATION_CUT_AND_AUDIO_WITNESS']))
    return signed(dict(format=FORMAT,source_plan_sha256=P['plan_sha256'],request_sha256=req['request_sha256'],chapter_context_sha256=ctx['context_sha256'],status='NEEDS REVIEW',production_blocking=True,clock=dict(hz=[240,1],samples_n=C.samples_n,plan_fps=24,origin='PROVISIONAL_GLOBAL_PLAN_CLOCK_NOT_MEASURED_NARRATION',native_range=[0,N*10],exports={str(r):len(C.full_export(r)) for r in rates}),scenes=scenes,edits=edits,source_action_order=cross,excluded_credits=[r['panel'] for r in rows if r['excluded']],holds=['INDEPENDENT_SOURCE_STATE_AND_ELAPSED_TIME','EXACT_MEASURED_NARRATION_ALIGNMENT','SEPARATE_METRIC_SCENE_AND_CAMERA_GATES','RENDERED_SEQUENCE_JOIN_AND_AUDIO_REVIEW']),'assembly_sha256')

def merge(P,req,scenes):
    """Replay the entire expected source scene graph; reject stale, missing,
    re-ordered or forged fragments. No output gets a film/release kind."""
    expected=compile(P,req)
    need(scenes==expected['scenes'],'scene fragments differ from exact canonical source/timing replay')
    return expected
