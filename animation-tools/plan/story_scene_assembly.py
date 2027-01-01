"""Typed original story: plan one or more source-local physical scenes before global editing.

Unlike a chapter's canonical panel locations, typed story locatives must be
explicitly read and exactly grounded. Never put every source actor on the
first floor or imply a continuous metric world across cuts. Each scene
projects only the already compared reading, then invokes the actual generic
planner on its original units. It is not a new live reading or approval.
"""
import copy
from fractions import Fraction
from plan import planner as PP,readings as RD,schema as X,story,source_location_state as LS,source_elapsed as EL,source_causal_order as CL
from grey3d.motion3_clock import MotionClock
from plan.chapter_scene_assembly import bound
FORMAT='typed-story-scene-assembly-1'; SCENE='typed-story-native-scene-1'; RATES=(24,48,60)
class Hold(ValueError):pass
def need(ok,msg):
    if not ok:raise Hold(msg)
def seal(d,key):return dict(d,**{key:X.sha(d)})
def requires_scene_assembly(reading):
    """Conservative single-world fence for typed original sources. Multiple
    named locations require separate scene/physical relationship review even
    if source never states how they connect. Chapter route is separate."""
    E=reading.get('entities',[])
    return len({e['id'] for e in E if e.get('kind')=='place'})>1 or any(r.get('type')=='order' and EL.duration(r.get('quote')) is not None for r in reading.get('relations',[]))

def classify_source(S,R):
    need(S.get('format')=='story-source-1' and S.get('kind')=='text' and S.get('sha256')==X.sha(S['units']) and not S.get('gaps') and not S.get('excluded'),'exact original typed source units required')
    need(R.get('format')=='reading-1' and R.get('source_sha256')==S['sha256'] and R.get('worker')==RD.WORKER and len(R.get('readers',[]))>=2 and not R.get('unresolved'),'exact complete independent compared source reading required')
    need(not story.check_reading(R,S),'independent source reading structure changed')
    U={u['id']:u for u in S['units']};E={e['id']:e for e in R['entities']};T={e['id']:e for e in R['events']}
    need(len(U)==len(S['units']) and len(E)==len(R['entities']) and len(T)==len(R['events']),'duplicate source unit/entity/event')
    need(any(e['kind']=='place' for e in E.values()),'typed source scene assembly requires at least one exact named location')
    need(all(u['kind']=='sentence' for u in U.values()),'canonical chapter units use chapter scene assembly')
    return U,E,T

def location_cues(events,account,unit,entities):
    out=[]
    for e in events:
        for phrase in e['manner']:
            parts=phrase.split();target=parts[-1] if parts else None;prep=' '.join(parts[:-1])
            if target not in entities or entities[target]['kind']!='place':continue
            # "looks at", "walks to", "toward", "across" and "on" do not
            # prove a new scene location/metric connection. Explicit in/at
            # on a stationary action supplies locative scope. "In" on
            # another movement action still says the actor is in this place.
            if prep!='in' and not (prep=='at' and e['verb'] in ('wait','sit','lie','kneel','crouch','rise','breathe')):continue
            marks=[r for r in account if r['unit']==unit['id'] and r['event']==e['id'] and r['how']=='manner' and r.get('entity')==target and unit['text'][slice(*r['span'])].lower()==prep]
            need(len(marks)==1,'locative claim lacks exact independent source word account')
            out.append(dict(entity=target,event=e['id'],unit=unit['id'],span=marks[0]['span'],quote=unit['text'][slice(*marks[0]['span'])]))
    return out

def participants(e,E):
    ids={e.get(k) for k in ('actor','target','recipient','back_onto')}|set(e.get('affects',[]))
    ids|={s.rsplit(' ',1)[-1] for s in e['manner']}
    return ids&E.keys()

def partition(S,R):
    U,E,T=classify_source(S,R);groups=[];cur=None;assigned={};cross=[]
    order={u:i for i,u in enumerate(U)}
    symbolic=LS.derive(S,R);location_rows={q['event']:q for a in symbolic['actors'].values() for q in a['events']}
    known={};unplaced=set()
    need(all(order[a['unit']]<=order[b['unit']] for a,b in zip(R['events'],R['events'][1:])),'out-of-source-order/flashback events need separately authored edit chronology')
    for uid,u in U.items():
        events=[e for e in R['events'] if e['unit']==uid];need(events,'source unit lacks independently read scene action; cannot silently discard')
        cues=location_cues(events,R['account'],u,E);places={x['entity'] for x in cues}
        elapsed_cut=any(r.get('unit')==uid and EL.valid(r,{i:v['text'] for i,v in U.items()},R['events'],R.get('relations',[])) for r in R.get('relations',[]))
        need(not elapsed_cut or places,'explicit elapsed source boundary needs exact local source location; no inherited physical placement')
        need(len(places)<=1,'conflicting independent location cues inside one source unit; explicit split required')
        named={e['id'] for e in E.values() if e['prov']['unit']==uid}
        refs=set().union(*(participants(e,E) for e in events))|named
        # Additional explicit place entities in the same unit may be a remote
        # destination, a mentioned location or a competing location. Unclear
        # physical connection needs independent scene staging, not teleport.
        other={i for i in refs if E[i]['kind']=='place'}
        if places:
            loc=next(iter(places));need(other<=places,'another named place in this source unit needs explicit travel/edit relationship')
            prior_here=cur['entities'] if cur is not None and cur['location']==loc and not elapsed_cut else set()
            cued_actors={T[x['event']]['actor'] for x in cues}
            new_uncued={e['actor'] for e in events if e['actor']!='world' and e['actor'] not in prior_here and e['actor'] not in cued_actors}
            need(not new_uncued,'uncued new actor in a separate source predicate cannot inherit another actor locative')
            if cur is None or cur['location']!=loc or elapsed_cut:
                cur=dict(location=loc,units=[],events=[],entities=set(),location_evidence=[],unit_scope=[])
                groups.append(cur)
            basis='explicit-source-locative'
        else:
            need(cur is not None,'opening source unit has no explicit scene location')
            loc=cur['location'];need(other<={loc},'unbound named destination/location cannot inherit physical scene')
            bodies={i for i in refs if E[i]['kind']=='character'}
            need(bool(bodies) and bodies<=cur['entities'],'unlocated new actor/world event cannot silently inherit scene')
            basis='same explicit actor continuity in consecutive source unit; not a metric position'
        # Actor identity occurrence in a prior scene is not location authority.
        # In particular, a completed exit does not leave a body available for
        # inherited staging on the room floor. Preserve the source assertion
        # independently of the local planner's generic appear/disappear proxy.
        assertions=[]
        for e in events:
            row=location_rows.get(e['id']);who=e['actor']
            if row is not None:
                k=row['kind'];after=row['after']
                need(k not in ('CONTRADICTORY_SOURCE_LOCATION','UNRESOLVED_ONGOING_ENTRY_EXIT','UNBOUND_SOURCE_ENTRY_EXIT'),'unresolved exact source location action; separate transit staging required')
                if k in ('EXPLICIT_SOURCE_LOCATIVE','EXPLICIT_SOURCE_ENTRY'):
                    need(after['place']==loc,'exact named source membership differs from scene location')
                    known[who]=loc;unplaced.discard(who)
                else:
                    need(who not in unplaced and known.get(who,loc)==loc,'actor location explicitly departed or elsewhere; cannot inherit scene after source transit '+who)
                    if k in ('EXPLICIT_SOURCE_EXIT','NAMED_TRAVEL_TARGET_NOT_ARRIVAL'):
                        unplaced.add(who);known.pop(who,None)
                if k!='NO_NEW_SOURCE_LOCATION':assertions.append(copy.deepcopy(row))
            # Other participating source actors also cannot be pulled back
            # into this room by a mere target/recipient mention.
            for i in participants(e,E)-{who}:
                if E[i]['kind']=='character':
                    need(i not in unplaced and known.get(i,loc)==loc,'target/recipient source location explicitly departed or elsewhere; exact staging required '+i)
        cur['units'].append(uid);cur['events']+= [e['id'] for e in events];cur['entities'].update(refs|{loc});cur['location_evidence']+=cues
        cur['unit_scope'].append(dict(unit=uid,basis=basis,actor_entities=sorted(i for i in refs if E[i]['kind']=='character'),source_location_assertions=assertions))
        for e in events:need(e['id'] not in assigned,'duplicate event assignment');assigned[e['id']]=len(groups)-1
    need(bool(groups) and set(assigned)==set(T) and {g['location'] for g in groups}=={e['id'] for e in E.values() if e['kind']=='place'},'typed source named physical location lacks exact scene partition')
    for e in R['events']:
        j=e['join'];i=j.get('to')
        if i is not None and assigned[i]!=assigned[e['id']]:
            need(j['type']=='next' and assigned[i]<assigned[e['id']],'simultaneous/causal join straddles physical scenes')
            cross.append(dict(kind='event-order',from_event=i,to_event=e['id'],relation='next',authority='editorial order only'))
    for r in R.get('relations',[]):
        if r['type'] not in ('order','cause'):continue
        a,b=(r.get('first'),r.get('second')) if r['type']=='order' else (r.get('cause'),r.get('effect'))
        need(a in assigned and b in assigned,'foreign scene event relation')
        if assigned[a]!=assigned[b]:
            if r['type']=='cause':
                need(assigned[a]<assigned[b] and CL.valid(r,{i:v['text'] for i,v in U.items()},R['events'],R['relations']),'cross-scene causal relation lacks exact adjacent explicit original source event syntax')
                cross.append(dict(kind='explicit-source-causal-order',from_event=a,to_event=b,relation='cause',source=copy.deepcopy(r),authority='explicit source causal statement only'))
            else:
                need(r['relation']=='before' and assigned[a]<assigned[b],'cross-scene simultaneous relation requires explicit temporal and diegetic context')
                cross.append(dict(kind='explicit-source-order',from_event=a,to_event=b,relation='before',source=copy.deepcopy(r),authority='editorial order only'))
    return groups,cross,(U,E,T)

def local_name(entity,E,account,units,U):
    hits=[]
    for uid in units:
        unit=U[uid];tok=story.tokens(unit['text'])
        rows=[a for a in account if a['unit']==uid and a.get('entity')==entity and a['how'] in ('actor','target','recipient','named','manner','back_onto')]
        for group in RD.introduced_name(E[entity]['name'],tok):
            if all(any(a['span']==[t.s,t.e] for a in rows) for t in group):
                lo,hi=group[0].s,group[-1].e;hits.append(dict(kind='source',unit=uid,span=[lo,hi],quote=unit['text'][lo:hi]))
    need(hits,'persistent entity not independently named in local scene; pronoun alone is not a metric identity anchor '+entity)
    return hits[0]

def project(S,R,g,all_data):
    U,E,T=all_data;units=g['units'];D=set(units);scope=g['entities'];events=set(g['events'])
    src=story._source('text','original typed scene '+g['location'],[copy.deepcopy(U[i]) for i in units])
    local=copy.deepcopy(R);local.update(source_sha256=src['sha256'],worker='typed-scene-projection',recorded_as='fixture',review=None,text_sha256=None)
    for key in ('events','noted','account','choices','relations','unresolved'):local[key]=[copy.deepcopy(x) for x in R.get(key,[]) if x['unit'] in D]
    local['facts']=[copy.deepcopy(r) for r in R['facts'] if r.get('prov',{}).get('unit') in D]
    foreign=(set(E)-scope)|(set(T)-events)
    def contains(x):
        if isinstance(x,str):return x in foreign
        if isinstance(x,list):return any(contains(y) for y in x)
        if isinstance(x,dict):return any(contains(v) for k,v in x.items() if k not in ('quote','words','why','observed'))
        return False
    for e in local['events']:
        if e['join']['to'] in foreign:
            need(e['join']['type']=='next','cross-scene physical join cannot reset')
            e['join']={'type':'next','to':None}
        need(not contains(e),'local event requires actor/prop outside source scene')
    # Only explicitly preserved forward editorial order may be removed
    # locally. Its exact source relation retains global assembly evidence.
    local['relations']=[r for r in local['relations'] if not ((r['type']=='order' and r.get('relation')=='before' and (r.get('first') in foreign or r.get('second') in foreign)) or (r['type']=='cause' and (r.get('cause') in foreign or r.get('effect') in foreign) and CL.valid(r,{i:v['text'] for i,v in U.items()},R['events'],R['relations'])))]
    for key in ('account','choices','relations','facts'):
        need(not any(contains(x) for x in local[key]),'local source reference/relation crosses physical scenes')
    local['entities']=[];pins=[]
    for e in R['entities']:
        i=e['id']
        if i not in scope:continue
        z=copy.deepcopy(e);old=z['prov']
        if old['unit'] not in D:
            # Earlier identity may recur by exact local mention; no old
            # injury/costume/holding or positional state silently assumed.
            need(not z['traits'] and not z['marks'] and not z['owner'] and not z['wet'] and z['posture'] is None and z['present'] is True and z['edge'] is None,'persistent source state/traits need separately reviewed local source provenance '+i)
            z['prov']=local_name(i,E,local['account'],units,U)
        need(not contains(z),'local source entity references foreign scene')
        local['entities'].append(z);pins.append(dict(id=i,global_provenance=copy.deepcopy(old),local_provenance=z['prov']))
    need(set(x['id'] for x in local['entities'])==scope and not story.check_reading(local,src),'local projected source reading structure differs')
    return src,local,pins

def semantics(P,first=True):
    v=X.View(P);st=P['opening'] if first else v.state_at(P['timing']['frames'])
    return dict(people={i:{k:copy.deepcopy(x[k]) for k in ('conscious','hands','held_by','expression','eyes','posture','balance')} for i,x in st['people'].items()},
                props={i:{k:copy.deepcopy(x[k]) for k in ('held_by','condition','motion')} for i,x in st['things'].items()})

def compile(S,R,*,rates=RATES):
    need(tuple(rates)==RATES,'exact 24/48/60 source scene clock required')
    groups,cross,all_data=partition(S,R);local=[];cursor=0;seen=set();prior={};transitions=[];global_actions=[];global_shots=[]
    for n,g in enumerate(groups):
        src,reading,pins=project(S,R,g,all_data);P=PP.make(src,reading=reading,delivery_rates=rates)
        need(P['status']=='COMPLETE' and not P['unresolved'] and not any(x['verdict']=='FAIL' for x in X.check(P)),'scene source/action/camera plan unresolved')
        need({p['id'] for p in P['places']}=={g['location']},'local plan has multiple physical places')
        told=[a for a in P['actions'] if a['role']=='told'];need({a['event'] for a in told}==set(g['events']) and len(told)==len(g['events']),'local planner omitted or invented source event')
        need(not seen&set(g['events']),'duplicate scene source event');seen.update(g['events'])
        sid=f'typed-scene-{n+1:03d}';N=P['timing']['frames'];a=cursor;b=a+N;cursor=b
        op,cl=semantics(P),semantics(P,False)
        for role in ('people','props'):
            for i,row in op[role].items():
                if (role,i) in prior:
                    old=prior[(role,i)];change={k:dict(previous=old['state'][k],current=v) for k,v in row.items() if old['state'][k]!=v}
                    transitions.append(dict(entity=i,role=role,from_scene=old['scene'],to_scene=sid,from_location=old['location'],to_location=g['location'],state_changes=change,
                        authority='SOURCE_IDENTITY_ONLY_NO_TRANSPORT_OR_METRIC_STATE_TRANSFER',holds=['EXACT_DIEGETIC_ELAPSED_TIME','INDEPENDENT_SCENE_TRANSITION_AND_STATE_REVIEW']))
            for i,row in cl[role].items():prior[(role,i)]=dict(scene=sid,location=g['location'],state=row)
        for x in P['actions']:
            t=P['timing']['actions'][x['id']]
            global_actions.append(dict(scene=sid,local_action=x['id'],event=x.get('event'),role=x['role'],global_frames=[a+t['f'][0],a+t['f'][1]],global_effect=a+t['effect'],global_phases={k:[a+i,a+j] for k,(i,j) in t['phases'].items()}))
        for x in P['shots']:global_shots.append(dict(scene=sid,local_shot=x['id'],global_frames=[a+x['f'][0],a+x['f'][1]],source_units=x['units'],focus=x['focus'],extra=x['extra'],size=x['size'],angle=x['angle'],move=x['move']))
        local.append(dict(format=SCENE,id=sid,location=g['location'],source_units=g['units'],source_location_evidence=g['location_evidence'],unit_scope=g['unit_scope'],identities=pins,source=src,reading=reading,plan=P,global_frames=[a,b],opening_semantics=op,closing_semantics=cl,native_layout=None,production_blocking=True))
    need(seen=={e['id'] for e in R['events']} and [u for g in groups for u in g['units']]==[u['id'] for u in S['units']],'global story assembly lost source unit/event')
    clock=MotionClock(Fraction(240),cursor*10+1);offset=0;s_out=[]
    for s in local:
        a,b=s['global_frames'];need(a==offset,'scene gap or overlap');offset=b;s_out.append(seal(dict(s,window=bound(a,b,clock,rates)),'scene_sha256'))
    for x in global_shots:x['window']=bound(*x['global_frames'],clock,rates)
    need(global_shots and global_shots[0]['global_frames'][0]==0 and global_shots[-1]['global_frames'][1]==cursor and all(a['global_frames'][1]==b['global_frames'][0] for a,b in zip(global_shots,global_shots[1:])),'global shot edit partition gap/overlap')
    return seal(dict(format=FORMAT,source_sha256=S['sha256'],source_reading_sha256=X.sha(R),clock=dict(plan_fps=24,native_hz=240,plan_frames=cursor,native_samples=clock.samples_n,exports={str(r):len(clock.full_export(r)) for r in rates}),scenes=s_out,global_actions=global_actions,global_shots=global_shots,cross_scene_source_relations=cross,transitions=transitions,
        narration=dict(coverage=[dict(scene=s['id'],source_units=s['source_units'],window=s['window']) for s in s_out],status='INDEPENDENT_MEASURED_NARRATION_ALIGNMENT_REQUIRED'),
        authority='EXACT_TYPED_STORY_LOCAL_PLANS_AND_EDITORIAL_SCOPE_ONLY',production_blocking=True,holds=['INDEPENDENT_SCENE_METRIC_LAYOUT',('CROSS_LOCATION_STATE_AND_DIEGETIC_TRANSITION_REVIEW' if len(groups)>1 else 'SOURCE_LOCAL_WORLD_AND_LIFECYCLE_REVIEW'),'MEASURED_NARRATION_ALIGNMENT','INDEPENDENT_ART_RENDER_AND_OWNER_REVIEW']),'assembly_sha256')
