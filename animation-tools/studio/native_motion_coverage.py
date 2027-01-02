"""Exact native physical checker scope, separate from legacy scene/art taxonomy.
No source/force/visual approval, no synthetic evidence, no generic waiver.
Native clock/presence, joints+rig, left/right pairs, finite surfaces and each
primary support patch carry the original independently witnessed finding keys.
"""
from collections import Counter
from pathlib import Path
from motion import worker as W, approved_native as AN
from grey3d.motion3_clock import MotionClock

def need(ok,msg):
    if not ok:raise ValueError(msg)

def index(rows,label):
    need(isinstance(rows,list) and all(isinstance(x,dict) and isinstance(x.get('id'),str) and x['id'] for x in rows),'invalid '+label+' roster')
    d={x['id']:x for x in rows};need(len(d)==len(rows),'duplicate '+label+' identity');return d

def scope(P,S,M):
    """Independent expected universe from exact typed source/stage/motion.
    Raw finding labels do not create contacts or events."""
    need(P['format']=='plan-2' and S['format']=='stage-1' and M['format']=='motion-3' and S['source']['plan_sha256']==P['plan_sha256'] and M['parents']['stage']==W.sha(W.canon(S)),'foreign plan/stage/motion scope')
    cl=MotionClock.from_motion(M);cl.require_ticks(M['samples']);all_ticks=set(range(cl.samples_n));actors={x['id'] for x in P['characters']};need(actors==set(M['skeletons'])==set(M['presence'])==set(index(S['people'],'stage people')),'foreign native cast')
    active={}
    for who in actors:
        used=set();present=set()
        for a in M['presence'][who]:
            lo,hi=a['i'];need(type(lo) is type(hi) is int and 0<=lo<=hi<cl.samples_n and a['state'] in ('present','absent'),'invalid exact native presence')
            v=set(range(lo,hi+1));need(not used&v,'duplicate native presence');used|=v
            if a['state']=='present':present|=v
        need(used==all_ticks and present=={i for i,q in enumerate(M['samples']) if who in q['actors']},'native presence differs from samples');active[who]=present
    obj=index(M['objects'],'native objects');surfaces=index(M['surfaces'],'native surfaces');contacts=index(M['contacts'],'native contacts');ground={};people={};other={}
    for i,c in contacts.items():
        a,b=c['a'],c['b'];lo,hi=c['i']['hold'];need(type(lo) is type(hi) is int and 0<=lo<=hi<cl.samples_n,'invalid native contact scope')
        if a.get('actor') in actors and b.get('object') in obj and b.get('surface') in surfaces and surfaces[b['surface']]['object']==b['object']:
            need(isinstance(a.get('part'),str) and isinstance(a.get('patch'),str) and a['part'] and a['patch'],'missing native contact anatomical identity')
            ground[i]=dict(actor=a['actor'],part=a['part'],patch=a['patch'],object=b['object'],surface=b['surface'],mode=c['mode'],ticks=set(range(lo,hi+1)),group=a['actor']+'|'+b['surface'],legacy=a['actor']+'/'+a['part']+'|'+b['object']+'/'+b['surface'])
        elif a.get('actor') in actors and b.get('actor') in actors:people[i]=c
        else:other[i]=c
    events=index(M.get('events',[]),'native events');need(all(e['actor'] in actors for e in events.values()),'foreign native event actor')
    return dict(ticks=all_ticks,actors=active,ground=ground,people=people,other=other,surfaces=surfaces,events=events)

def measured(f,unit,units):
    import obligations as O
    if not isinstance(f.get('key'),str) or f['verdict']!='PASS' or f.get('unit')!=unit or f.get('evidence',{}).get('kind')!='measured' or f.get('missing') or f.get('missing_units'):return False
    got,again,bad=O.read_units(f.get('units'),unit);return not again and not bad and got==units

def projection(plan,registry,scope,mid,rows):
    """Native expected subunits and genuine current original evidence.
    A group unable to identify its exact contact remains missing/unresolved;
    no sample/part is inferred from repeated equal ranges."""
    import obligations as O
    from gates import temporal as T
    from copy import deepcopy
    plan=dict(plan,entities=list(plan['entities']),obligations=list(plan['obligations']));answers={};consumed={};notes=[]
    rows=list(rows);keys=[f.get('key') for f in rows]
    if any(not isinstance(k,str) for k in keys) or len(set(keys))!=len(keys):return plan,answers,consumed,notes
    def exact(rule,who):return [f for f in rows if f['rule']==rule and f['entity']==who]
    def entity(w,k,on,why):
        if not any(q['id']==w and q['kind']==k for q in plan['entities']):plan['entities'].append(dict(id=w,kind=k,on=set(on),why=why,source='exact-native-coverage'))
    def remove(rule,who,kind=None):plan['obligations'][:]=[q for q in plan['obligations'] if not(q['rule']==rule and q['entity']==who and (kind is None or q['kind']==kind))]
    def add(rule,who,kind,units,unit,why,technical=None):
        entity(who,kind,scope['ticks'],why);remove(rule,who,kind)
        gaps=list(registry.gaps.get(rule,[]))
        if rule not in registry.by_id:gaps.append('NO CHECKER: current native rule absent')
        q=dict(id=f'{rule} @ {kind}:{who}',rule=rule,entity=who,kind=kind,unit=unit,units=set(units),required=len(units),applies='exact current native independent physical checker scope',reason=why,picture=False,gaps=gaps,role='movement',artifact=mid,stamp=registry.stamp(rule),native_motion_scope=technical or {'scope':why})
        plan['obligations'].append(q)
    def accepted(rule,who,fs):
        if any(f['verdict']!='PASS' for f in fs):return
        answers[rule,who]=dict(original_keys=[f['key'] for f in fs]);consumed.update({f['key']:f for f in fs})
    def absent(rule,fs,why):
        if len(fs)!=1:return False
        f=fs[0]
        if f['verdict']!='NOT APPLICABLE' or f.get('entity')!=mid or (f.get('reason') or {}).get('type')!='nothing of this kind' or f.get('units') or f.get('missing') or f.get('missing_units'):return False
        consumed[f['key']]=f;notes.append(dict(rule=rule,disposition='EXACT_NATIVE_ABSENT_SCOPE_NOT_A_PASS_OR_WAIVER',reason=why,original_key=f['key']));return True
    ticks=scope['ticks'];actors=scope['actors']
    if not actors:return plan,answers,consumed,notes
    if any(f['rule']=='TMP-01' for f in rows):
        for who,k in [(mid,'asset'),*((a,'character') for a in actors)]:
            fs=exact('TMP-01',who);add('TMP-01',who,k,ticks,'sample','native inclusive clock/presence, including explicitly absent ticks')
            if len(fs)==1 and measured(fs[0],'sample',ticks):accepted('TMP-01',who,fs)
    for who,present in actors.items():
        fs=exact('TMP-03',who)
        if fs:
            joints=set(T.JOINTS)|{'turn of '+j for j in ('pelvis',)+T.TURNING};wanted={*('joint:'+j for j in joints),'file:skeleton'}
            add('TMP-03',who,'character',wanted,'item','complete native actor joint/rotation and directly pinned rig checker',{'native_samples':O.packed(present),'expected_joints':sorted(joints),'expected_file':['skeleton']})
            j=[f for f in fs if f.get('unit')=='joint'];r=[f for f in fs if f.get('unit')=='file']
            if len(fs)==2 and len(j)==len(r)==1 and measured(j[0],'joint',joints) and measured(r[0],'file',{'skeleton'}):accepted('TMP-03',who,fs)
        fs=exact('TMP-11',who)
        if fs:
            add('TMP-11',who,'character',set(T.SIDED),'pair','exact native left/right joint pair scope',{'native_samples':O.packed(present),'pairs':list(T.SIDED)})
            if len(fs)==1 and measured(fs[0],'pair',set(T.SIDED)):accepted('TMP-11',who,fs)
    events=scope['events']
    if any(f['rule']=='TMP-13' for f in rows):
        # Source action coverage remains separately owed; TMP13 technically
        # judges only declared native physical events which may raise limits.
        if events or absent('TMP-13',exact('TMP-13',mid),'no declared native physical events'):
            plan['obligations'][:]=[q for q in plan['obligations'] if not(q['rule']=='TMP-13' and q['kind']=='action')]
            for i,e in events.items():
                who=e['actor']+'|'+i;fs=exact('TMP-13',who);add('TMP-13',who,'action',{i},'event','actual declared native event identity, separate source action coverage')
                if len(fs)==1 and measured(fs[0],'event',{i}):accepted('TMP-13',who,fs)
    for i in scope['surfaces']:
        fs=exact('SUP-01',i)
        if fs:
            add('SUP-01',i,'terrain',{i},'surface','current exact finite native support surface')
            if len(fs)==1 and measured(fs[0],'surface',{i}):accepted('SUP-01',i,fs)
    ground=scope['ground'];labels={q['legacy'] for q in ground.values()};groups={}
    for i,q in ground.items():groups.setdefault(q['group'],[]).append((i,q))
    # If actual hand-to-person or other unsupported contact is present,
    # the absence branch never discards a distinct hand obligation.
    if not scope['people'] and not scope['other']:
        for rule in [f'GRP-{n:02d}' for n in range(1,10)]:
            if absent(rule,exact(rule,mid),'native contacts are exclusively actor-to-object surfaces; no actor-to-actor hand contact claimed'):
                for name in labels:remove(rule,name,'contact')
        if len(actors)==1 and absent('GRP-10',exact('GRP-10',mid),'one actor, no actor pair'):
            for who in actors:remove('GRP-10',who,'character')
        if not any(q['mode']=='slide' for q in ground.values()) and absent('SUP-06',exact('SUP-06',mid),'no native slide contact claimed'):
            for name in labels:remove('SUP-06',name,'contact')
    # Native surface findings name actor|surface, not legacy part|object.
    # Register the independently expected groups even for unresolved force
    # and unbound planted patches, with no false part-level credit.
    for group,items in groups.items():
        on=set().union(*(q['ticks'] for _,q in items));entity(group,'contact',on,'actual native actor/surface contact group')
        for rule in ('SUP-05','SUP-11','SUP-03','SUP-06'):
            fs=exact(rule,group)
            if fs:add(rule,group,'contact',on,'sample','actual native contact group; no individual patch credit from aggregate labels')
    # New primary SUP03 identity ties the actual independent finite patch
    # checker to the named contact's exact range; supplemental or unknown
    # contact modes are still held, never inferred into an ordinary plant.
    for i,q in ground.items():
        if q['mode'] not in ('plant','rest','touch','slide'):continue
        fs=[f for f in exact('SUP-03',q['group']) if f.get('native_contact_id')==i]
        if not fs:continue
        who='native-contact/'+i;add('SUP-03',who,'contact',q['ticks'],'sample','actual exact named finite patch claim',dict(actor=q['actor'],part=q['part'],patch=q['patch'],object=q['object'],surface=q['surface'],contact_id=i,native_samples=O.packed(q['ticks'])))
        if len(fs)==1 and measured(fs[0],'sample',q['ticks']):accepted('SUP-03',who,fs)
    # Only retire the old SUP03 generic part/pair universe when the exact
    # independent native patch roster for that same physical label exists.
    # Original SUP05 and SUP11 individual/aggregate scope remains owed.
    for label in labels:
        owed=[i for i,q in ground.items() if q['legacy']==label]
        if all(('SUP-03','native-contact/'+i) in answers for i in owed):remove('SUP-03',label,'contact')
    for group,items in groups.items():
        fs=exact('SUP-03',group);ids={i for i,q in items}
        if fs and len(fs)==len(ids) and {f.get('native_contact_id') for f in fs}==ids and all(('SUP-03','native-contact/'+i) in answers for i in ids):remove('SUP-03',group,'contact')
    return plan,answers,consumed,notes

def _typed_roster(project,mid,roles,selected,guards,kinds):
    """Check the exact local factory producer. This is not a witness."""
    from studio import scene_production_roles as SR
    from motion import scene_ordinary_motion as SOM
    D=SR.NRS.declarations(project)
    st,_=SR.scoped_declaration(D,mid,SOM.MOTION,SOM.WORKER,'motion',SOM.declaration(SOM.MOTION,mid))
    direct=[roles[k] for k in ('plan','layout','stage','actor-binding')]
    need(SR.mode(st)==SOM.MOTION and mid==roles['movement'] and st['inputs']==selected
         and selected[:4]==direct and len(selected+guards)==len(set(selected+guards))
         and sorted(st.get('guard_inputs',[]))==sorted(guards),'foreign or aliased ordinary motion inputs')
    need(SOM.roles(SOM.MOTION,(kinds[j] for j in selected))
         and SOM.guard_roles(SOM.MOTION,(kinds[j] for j in guards))
         and [kinds[j] for j in direct]==['plan-2','metric-layout','stage',SOM.ACTOR],
         'wrong original actor, geometry, rigs or calibration guards')
    for role in ('plan','layout','stage','actor-binding'):
        kind,_,worker,mode=SR.role_types('typed-original')[role]
        SR.scoped_declaration(D,roles[role],mode,worker,kind)
    return D

def _typed_bound(rows,mid,physical):
    """The bound gate independently re-solved this exact local motion."""
    need(all(f['verdict']=='PASS' for f in rows),'unresolved ordinary motion binding')
    required=[('ANM-01',mid,'artifact',{mid}),('BND-04',mid,'item',{mid}),
              *((r,who,'sample',physical['ticks']) for who in physical['actors'] for r in ('BND-02','BND-03'))]
    need(Counter((f['rule'],f['entity']) for f in rows if f['rule'] in ('ANM-01','BND-04','BND-02','BND-03'))
         ==Counter((r,i) for r,i,_,_ in required),'mixed or incomplete local motion binding')
    for rule,who,unit,units in required:
        fs=[f for f in rows if f['rule']==rule and f['entity']==who]
        need(len(fs)==1 and measured(fs[0],unit,units),'missing exact local motion binding '+rule)
        if rule=='ANM-01':
            e=fs[0]['evidence']
            need(e['checker']==AN.WORKER and e['checker_version']==AN.RULES,'foreign ordinary motion replay')

def _typed_findings(m,mid,policy,findings,physical):
    """Select only witnessed numerical rows. All other gates remain owed."""
    import gateset as GS
    from gates import temporal as T,support as SUP,grasp as GRP
    from motion import scene_ordinary_motion as SOM
    a=m.d['artifacts'][mid];gates=GS.CK.POLICY['gates']['motion']
    expected={'temporal':(T.RULES,GS.bodies.g_temporal),'support':(SUP.RULES,GS.bodies.g_support),
              'grasp':(GRP.RULES,GS.bodies.g_grasp),'bound':(GS.bodies.RULES+'+'+SOM.rules(SOM.MOTION),GS.bodies.bound)}
    required=set(expected)|{'swept-body','swept-world-support','swept-world-solids','export'}
    need(policy['gates']['motion']==gates and required<=gates.keys()
         and not (gates.keys()&policy.get('human',{}).keys()),'ordinary motion policy changed')
    raw=[f for f in findings if f.get('evidence',{}).get('artifact')==mid]
    keys=Counter(f.get('key') for f in findings)
    need(all(f['gate'] in gates and not f.get('not_run') and not f.get('legacy')
             and f.get('key') and keys[f['key']]==1 for f in raw),'unknown or stale motion finding')
    rows=[]
    for gate,rv in gates.items():
        route=GS.routed('motion',gate)
        need(route and (gate not in expected or (rv,route[0])==expected[gate]),'foreign motion gate')
        found=GS.witness_rows(m,mid,a['version'],a['fp'],gate,rv)
        live=[{k:v for k,v in f.items() if k not in ('gate','not_run')} for f in raw if f['gate']==gate]
        need(found and W.canon(found)==W.canon(live),'missing or changed ordinary motion witness '+gate)
        if gate=='bound':_typed_bound(found,mid,physical)
        elif gate in ('temporal','support','grasp'):rows+=found
    return rows

def _typed_current(m,project,pack,plan,registry,policy,findings,mid,pid):
    from studio import scene_production_roles as SR,media_authority as MA
    from motion import scene_ordinary_motion as SOM
    from series import original_source_record as OS
    from manifest import Manifest
    import gateset as GS
    scene=pack['native_role_selection'];roles=scene['source_roles'];A=m.d['artifacts'];F=pack['files']
    need(scene['format']==SR.RULES and scene['scope']=='local-construction' and scene['origin']=='typed-original'
         and scene['roles']['movement']==mid and roles['plan']==scene['roles']['plan']==pid
         and m.project==project['name'] and m.d['source']['origin']==project['source']['origin']==OS.ORIGIN
         and scene['source_event']==m.d['source']['event'],'wrong local motion source, grant or plan')
    a=A[mid];s=AN.PC.selected(a);g=AN.PC.guarded(a)
    guards=[j for j in g if A[j]['kind']!='code']
    D=_typed_roster(project,mid,roles,s,guards,{j:A[j]['kind'] for j in s+guards})
    with MA.stage_scope(m,project,SOM.MOTION,D[mid][1]):
        ctx=GS.Ctx(SR.RUN.R,project,m.file(mid),m=m,id=mid)
        rec=AN.PC.exact(m,ctx,mid)
        SOM.declared_scope(project,D[mid][1],s,g,rec,SOM.MOTION)
        AN.AAG.approved_inputs(m,ctx,rec,s,g)
        wit=lambda i,gate:SR.NRS.witness_default(m,i,gate)
        lane=SR.one_exact([r for r in scene['lanes'] if r['scene']==scene['scene']],'current scene motion lane')
        for role in ('plan','layout','stage','actor-binding','movement'):
            gate=SR.role_types('typed-original')[role][1]
            pin=SR.exact_current(m,F,D,roles[role],wit,gate)
            need(lane['roles'][role]==pin,'different current scene '+role)
        ri=SR.one_exact(SR.semantic(m,pid),'selected runtime plan')
        need(A[ri]['kind']==SR.RT.PLAN and not SR.semantic(m,pid,True),'foreign runtime plan')
        with MA.stage_scope(m,project,SR.RT.PLAN,D[ri][1]):
            runtime=SR.runtime_lane(m,F,D,ri,wit,True,project)
        need(all(lane[k]==v for k,v in runtime.items()) and runtime['plan_raw_sha256']==A[pid]['sha256']
             and scene['local_global_native_range']==runtime['global_native_range']
             and scene['local_global_frames']==runtime['global_frames'],'stale runtime motion scene or clock')
        SR.exact_lane_ancestry(m,[mid],runtime)
        P,S,M=[SR.read(m,j) for j in (pid,roles['stage'],mid)]
        need(AN.PC.same(P,pack['plan']) and AN.PC.same(M,pack['movement']),'foreign local motion or plan bytes')
        rigs=[A[i]['sha256'] for i in s if A[i]['kind']=='skeleton']
        need(len(set(rigs))==len(rigs) and Counter(rigs)==Counter(v['sha256'] for v in M['skeletons'].values()),
             'foreign or aliased selected local motion rigs')
        from grey3d.motion3_clock import rational
        physical=scope(P,S,M);lo,hi=runtime['global_native_range']
        need(len(physical['ticks'])==hi-lo+1 and MotionClock.from_motion(M).hz==rational(runtime['clock']['native_hz']),
             'incomplete source-local native interval or wrong rate')
        rows=_typed_findings(m,mid,policy,findings,physical)
        ans=projection(plan,registry,physical,mid,rows)
        MA.active(SOM.MOTION)
        fresh=Manifest(m.path,project=m.project,trust=m.trust)
        need(fresh.d==m.d and fresh.source_ok() and AN.PC.exact(fresh,ctx,mid)==rec,'changed local motion after replay')
        return ans

def current(m,project,pack,plan,registry,policy,findings):
    """Actual ordinary selected record, source grant, exact current fresh GS
    witnesses. Numeric classification is not authority to animate or render.
    """
    import gateset as GS
    from manifest import Manifest
    from finish import production_cels as PC
    try:
        held=pack['artifacts'];F=pack['files'];A=m.d['artifacts'];mid=held['movement'];pid=held['plan']
        scene=pack.get('native_role_selection',{})
        if scene.get('origin')=='typed-original' and scene.get('scope')=='local-construction':
            from studio import obligations as OB
            try:return _typed_current(m,project,pack,plan,registry,policy,findings,mid,pid)
            except (Exception,SystemExit) as e:
                hold=OB.problem('LOCAL MOTION HOLD',mid,str(e)[:240],'movement')
                return dict(plan,problems=[*plan['problems'],hold]),{},{},[]
        need(m.source_ok(),'current source grant missing')
        ma=A[mid];pa=A[pid];need(ma['kind']=='motion' and pa['kind']=='plan-2' and not ma['draft'] and not pa['draft'] and not F[mid]['stale'] and not F[pid]['stale'],'wrong current native motion or plan')
        inputs={r['id'] for r in ma['parents']};stages=[i for i in inputs if A[i]['kind']=='stage'];rigs=[i for i in inputs if A[i]['kind']=='skeleton'];need(len(stages)==1 and rigs and pid in inputs,'exact selected native stage/plan/rig required');sid=stages[0];need(all(not A[i]['draft'] and not F[i]['stale'] for i in [sid,*rigs]) and pid in {r['id'] for r in A[sid]['parents']},'foreign current native stage or rig')
        # Closed native worker stage declaration and declared output identity.
        decl=AN.declaration(AN.MOTION,mid);hits=[x for x in project.get('stages',[]) if x.get('run')==['{py}',AN.WORKER,AN.MOTION] and x.get('makes')==[decl] and not x.get('diagnostic')];need(len(hits)==1 and set(hits[0]['inputs'])=={i for i in inputs if A[i]['kind']!='code'},'native motion declaration or selected roles changed')
        st=hits[0];need(set(st.get('guard_inputs',[]))=={r['id'] for r in ma.get('guard_parents',[]) if A[r['id']]['kind']!='code'},'native motion guards changed');path=Path(ma['path']);want=Path(decl['path']);native_storage=path.parts[:2]==('.store',st['id']) and path.parts[3:]==want.parts
        if native_storage:
            from studio import lineage
            need(lineage.proven(m,mid,st),'immutable native motion lineage missing')
        else:need(path.parts==want.parts and m.file(mid).resolve()==(m.root/want).resolve(),'wrong exact native motion output path')
        P=W.exact_json(m.file(pid).read_bytes(),'native source plan');S=W.exact_json(m.file(sid).read_bytes(),'native stage');M=W.exact_json(m.file(mid).read_bytes(),'native motion');need(PC.same(P,pack['plan']) and PC.same(M,pack['movement']),'legacy view not from exact current native files')
        need({A[i]['sha256'] for i in rigs}=={x['sha256'] for x in M['skeletons'].values()} and len(rigs)==len({A[i]['sha256'] for i in rigs}),'missing/foreign selected current native rigs')
        rows=[]
        from gates import temporal as T,support as SUP,grasp as GRP
        bodies=GS.bodies
        expected={'temporal':(T.RULES,bodies.g_temporal),'support':(SUP.RULES,bodies.g_support),'grasp':(GRP.RULES,bodies.g_grasp)}
        for gate in ('temporal','support','grasp'):
            rv=policy['gates'].get('motion',{}).get(gate);route=GS.routed('motion',gate)
            if not rv or not route or (rv,route[0])!=expected[gate]:continue
            found=GS.witness_rows(m,mid,ma['version'],ma['fp'],gate,rv)
            if found:
                live=[{k:v for k,v in q.items() if k not in ('gate','not_run')} for q in findings if q.get('gate')==gate and not q.get('not_run') and q.get('evidence',{}).get('artifact')==mid]
                if live==found:rows+=found
        if not rows:return plan,{},{},[]
        ans=projection(plan,registry,scope(P,S,M),mid,rows);fresh=Manifest(m.path,project=m.project,trust=m.trust);need(fresh.d==m.d and fresh.source_ok(),'native motion scope changed during projection');return ans
    except (Exception,SystemExit):return plan,{},{},[]
