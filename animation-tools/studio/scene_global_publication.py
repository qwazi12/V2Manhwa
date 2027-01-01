"""Whole-source publication boundary; not an actual release coordinator.

Local ordinary scenes are not independently releasable whole-source films.
A complete selected 24/48/60 reviewed mixed master graph is necessary to
prepare a future separate owner publication decision, never sufficient for
generic film promotion. No private media is inspected here.
"""
from collections import Counter

REVIEW='approved-scene-global-final-playback-review'
COMPLETE='approved-scene-global-final-playback-complete'
MUX=('approved-scene-global-mux-admission','approved-scene-global-mux-output','approved-scene-global-mux-decoded')
LOCAL_SOURCE={'approved-typed-scene-runtime-plan','approved-chapter-scene-runtime-plan'}
CHAPTER_SOURCE='approved-chapter-global-source-scope'
CHAPTER_STATE='approved-chapter-global-state-admission'
LOCAL_MODES={'approved-scene-ordinary-plan','approved-chapter-scene-ordinary-plan','approved-scene-ordinary-layout','approved-chapter-scene-ordinary-layout','approved-scene-ordinary-stage','approved-chapter-scene-ordinary-stage','approved-scene-ordinary-motion','approved-scene-ordinary-camera'}
GLOBAL={CHAPTER_SOURCE,CHAPTER_STATE,'approved-scene-global-state-admission','approved-scene-global-visual-admission','scene-global-visual-clip','approved-scene-global-visual-master','approved-scene-global-visual-review','approved-scene-global-audio-admission','approved-scene-global-audio-master','approved-scene-global-audio-pcm',*MUX,REVIEW,COMPLETE}
def need(v,s):
    if not v:raise ValueError(s)

def graph_required(project):
    for st in project.get('stages',[]):
        c=st.get('run',[])
        if len(c)>2 and c[2] in LOCAL_MODES:return True
        if any(o.get('kind') in LOCAL_SOURCE|GLOBAL for o in st.get('makes',[]) if type(o) is dict):return True
    return False

def declaration_scope(project):
    """Only static current exact producer/selected ancestry. No live gate
    witness or owner decision is inferred even for valid declaration."""
    from studio import run as RUN
    from film import scene_global_final_review as R,scene_global_mux as M
    by={};stages=project['stages']
    need(len({s['id'] for s in stages})==len(stages),'duplicate declared publication stage')
    for st in stages:
        for o in st.get('makes',[]):
            need(o['id'] not in by,'duplicate declared publication artifact')
            by[o['id']]=(st,o)
    c=[(st,o) for st,o in by.values() if o.get('kind')==COMPLETE]
    need(len(c)==1,'unique exact whole-source COMPLETE final playback artifact required')
    st,o=c[0];need(RUN.coordinator_mode(st)==R.COMPLETE,'foreign final playback complete producer')
    ids=st['inputs'];RUN.global_final_playback_inputs(st,stages,ids)
    records={};base=None;seen=set()
    for i in ids:
        q,p=by[i];rate=p['fps'];need(rate not in records,'duplicate reviewed final rate');RUN.global_final_playback_inputs(q,stages,q['inputs'])
        rs={by[j][1]['kind']:j for j in q['inputs']};need(set(rs)==set(M.MODES),'missing selected same-rate mixed admission/output/decode')
        selected={}
        for n,k in enumerate(M.MODES):
            s,x=by[rs[k]];need(RUN.coordinator_mode(s)==k and x['fps']==rate,'foreign same-rate global mux artifact');RUN.scene_global_mux_inputs(s,stages,s['inputs'])
            roles={by[z][1]['kind']:z for z in s['inputs']}
            need(all(roles[t]==rs[t] for t in M.MODES[:n]),'same-rate final review selects unrelated exact mux ancestry')
            # Match the mux worker's two mutually exclusive state producers.
            # RUN independently checks the direct chapter source shared by
            # the state, visual and audio admissions before this mapping.
            state=M.CHAPTER_STATE if M.CHAPTER_STATE in roles else M.STATE
            b={k0:roles[state if k0=='state_admission' else v] for k0,v in M.BASE.items()}
            if n==0:selected=b
            need(b==selected,'source or art/audio roles changed within exact mux chain')
        if state==M.CHAPTER_STATE:
            from studio import chapter_final_requests as FR
            def parents(j):return by[j][0]['inputs']
            sources=[j for j in parents(selected['state_admission']) if j in by and by[j][1]['kind']==CHAPTER_SOURCE]
            need(len(sources)==1,'missing exact canonical chapter source')
            FR.chapter_links(selected,sources[0],parents)
        common={k:selected[k] for k in ('state_admission','visual_admission','audio_admission','audio_master','audio_pcm')}
        if base is None:base=common
        need(common==base,'all reviewed final masters need same exact global source/visual/audio/state inputs')
        branch={i,*rs.values(),*(selected[k] for k in ('visual_master','visual_clip','visual_review'))};need(not seen&branch and len(branch)==7,'aliased different-rate final publication artifacts');seen|=branch
        records[rate]=dict(review=i,admission=rs[M.ADMISSION],mixed_output=rs[M.OUTPUT],decoded=rs[M.DECODED])
    need(set(records)=={24,48,60},'mandatory independent full final playback rates 24/48/60')
    return dict(complete=o['id'],rates=records,common_roles=base,owner_release_required=True,production_release=False)

def current_scope(m,project,witness,policy):
    """Current exact registered machine witnesses and all declared selected
    source ancestry are required; absence holds, not a release decision."""
    from studio import media_authority as MA
    from studio import role_output as RO
    MA.active(COMPLETE)
    g=declaration_scope(project);a=m.d['artifacts'];i=g['complete'];MA.require(m,project,COMPLETE,RO.declared_output(project,i,COMPLETE))
    need(i in a and a[i]['kind']==COMPLETE and a[i]['draft'] is False,'current exact registered all-rate COMPLETE missing')
    expected={r['review'] for r in g['rates'].values()}
    def selected(j):return {p['id'] for p in a[j]['parents'] if a[p['id']]['kind']!='code'}
    need(selected(i)==expected,'foreign/guard-only actual final complete rate review scope')
    for r in g['rates'].values():
        j=r['review'];need(a[j]['kind']==REVIEW and not a[j]['draft'] and selected(j)=={r['admission'],r['mixed_output'],r['decoded']},'foreign actual complete registered review ancestry')
        for k in ('admission','mixed_output','decoded'):need(a[r[k]]['kind']==MUX[('admission','mixed_output','decoded').index(k)] and not a[r[k]]['draft'],'foreign actual mixed delivery kind')
    need(m.source_ok() and not m.problems([i],policy) and not m.unwitnessed([i],policy,witness),'current signed source, exact all-rate independent playback and recursive machine gates required')
    # Use only current recorded metadata, never decode/copy mixed media here.
    import json
    d=json.loads(m.file(i).read_bytes())
    from film import scene_global_final_review as R
    need(d['format']==R.rules(COMPLETE) and d['owner_release_required'] is True and d['production_release'] is False and d['all_rates_independently_reviewed'] is True and set(d['rates'])=={'24','48','60'},'foreign current all-rate complete evidence')
    def pin(j):
        a0=a[j];return {k:a0[k] for k in ('id','kind','version','fp','sha256')}
    state=RO.declared_output(project,g['common_roles']['state_admission'],
                             CHAPTER_STATE if d.get('origin')=='canonical-chapter-panels' else 'approved-scene-global-state-admission')
    need(a[state['id']]['kind']==state['kind'],'registered global state origin differs from final playback')
    for k,j in g['common_roles'].items():need(d['common_roles'][k]==pin(j),'foreign actual global selected common input '+k)
    records=None
    for rate,r in g['rates'].items():
        if state['kind']==CHAPTER_STATE:
            from studio import chapter_scene_completion as CSCO
            from motion import worker as W
            j=r['admission']
            with MA.stage_scope(m,project,MUX[0],RO.declared_output(project,j,MUX[0])):
                MA.active(MUX[0])
                raw=m.file(j).read_bytes()
                need(W.sha(raw)==a[j]['sha256'],'changed admission bytes')
                admission=W.exact_json(raw,'current global admission')
                current=CSCO.current_delivery(m,project,admission)
                need(current==admission['scene_records'] and (records is None or records==current),
                     'changed scene completion or inconsistent review across rates')
                records=current
            MA.active(COMPLETE)
        q=d['rates'][str(rate)];need(q['rate']==[rate,1] and all(q[k]==pin(j) for k,j in r.items()),'foreign actual final mixed review rate pins')
    return g

def decision(project):
    if not graph_required(project):return None
    try:declaration_scope(project)
    except (TypeError,KeyError,ValueError,AttributeError) as e:return 'whole-source final publication requires exact all-rate COMPLETE: '+str(e)
    return 'whole-source exact COMPLETE is necessary but cannot authorize publication; separate current owner release required, local or generic film release forbidden'

def manifest_decision(m,i):
    """Low-level boundary: a project owning source-local or whole-source
    artifacts cannot silently promote a local film by omitting the rest.
    No public write or actual media payload access precedes this decision."""
    a=m.d.get('artifacts',{})
    if any(r.get('kind') in LOCAL_SOURCE|GLOBAL for r in a.values()):return 'whole-source project requires current exact all-rate COMPLETE and separate owner publication; generic promotion forbidden'
    return None
