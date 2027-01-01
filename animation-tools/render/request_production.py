"""Closed exact current metadata render-request stage; no rendering."""
from pathlib import Path
from finish import production_cels as PC,production_cel_worker as CW
from motion import worker as W
from studio import role_output as RO
from render import request as RQ
from manifest import Manifest
MODE='approved-render-request';WORKER='render/request_production.py';KIND='renderrequest';PATH='approved-render-request.json';RULES='approved-render-request-8'
def need(ok,msg):
    if not ok:raise ValueError(msg)
def declaration(o):
    need(RO.matches(o,dict(id=o['id'],kind=KIND,path=PATH)),'exact approved request output declaration')
def roles(rec,selected,guards):
    chosen=[i for i in selected if rec[i][1]['kind']!='code'];g=[i for i in guards if rec[i][1]['kind']!='code']
    by={k:[i for i in chosen if rec[i][1]['kind']==k] for k in ('motion','camera','xsheet','picture-plan','asset-pack')}
    need(all(len(by[k])==1 for k in ('motion','camera','xsheet','picture-plan')) and by['asset-pack'] and sum(map(len,by.values()))==len(chosen),'exact selected movement/camera/exposure/picture/design pack roles required')
    proof=[i for i in g if rec[i][1]['kind']=='prop-continuity-production']
    need(all(rec[i][1].get('draft') is False for i in chosen),'all selected inputs must be explicit non-draft records')
    joined=[i for i in g if rec[i][1]['kind']=='approved-native-state-join']
    chapter=[i for i in g if rec[i][1]['kind']=='approved-chapter-coverage']
    intent=[i for i in g if rec[i][1]['kind']=='native-obligation-intent']
    perf=[i for i in g if rec[i][1]['kind']=='source-performance-requirements']
    reaction=[i for i in g if rec[i][1]['kind']=='source-reaction-scope']
    bg=[i for i in g if rec[i][1]['kind']=='background-observation']
    cel=[i for i in g if rec[i][1]['kind']==PC.RETURN_KIND]
    need(len(bg)==len(cel) and len(bg)<=1,'exact pair of current independent background and cel return guards')
    need(len(reaction)<=1 and len(proof)==1 and len(joined)<=1 and len(chapter)<=1 and len(intent)<=1 and len(perf)<=1 and len(g)==1+len(joined)+len(chapter)+len(intent)+len(perf)+len(reaction)+len(bg)+len(cel) and all(rec[i][1].get('draft') is False for i in proof+joined+chapter+intent+perf+reaction+bg+cel),'exact current non-draft prop/native/chapters proof must be guard-only')
    need(not (set(chosen)&set(g)),'selected/guard overlap')
    return dict(movement=by['motion'][0],camera=by['camera'][0],xsheet=by['xsheet'][0],layerplan=by['picture-plan'][0],designs=by['asset-pack']),proof[0]
def proof_identity(packet,rec,r):
    need(isinstance(packet,dict) and isinstance(packet.get('roles'),dict),'exact current prop proof roles absent')
    for role,selected in (('motion',r['movement']),('camera',r['camera'])):
        need(packet['roles'].get(role)==PC.pin(rec[selected][1]),'prop proof is not tied to the exact selected '+role)
def reaction_identity(packet,rec,r,join,perf):
    """Exact current source/body/state obligations, not an observation of
    perception or visible acting. All held rows still block this request."""
    need(isinstance(packet,dict) and isinstance(packet.get('roles'),dict) and packet.get('holds')==[] and packet.get('production_release') is False,'unresolved or foreign source reaction scope')
    rr=packet['roles'];need(rr.get('motion')==PC.pin(rec[r['movement']][1]),'source reaction scope refers to foreign movement')
    need(rr.get('source-performance-requirements')==PC.pin(rec[perf][1]),'foreign source performance requirements for reaction scope')
    j=W.exact_json(rec[join][0].read_bytes(),'current world state join')
    p=W.exact_json(rec[perf][0].read_bytes(),'current source performance requirements')
    need(packet.get('source_event') and packet['source_event']==j.get('current_source_event'),'source reaction and world join have different source authorization epochs')
    need(all(k in rr and v in j['roles'] and rr[k]==j['roles'][v] for k,v in [('plan-2','plan'),('story-source','source'),('story-reading','reading'),('stage','stage'),('motion','motion'),('actor-state-plan','actor-plan'),('actor-state-tracks','actor-tracks'),('actor-visibility','visibility')]),'source reaction lies outside exact world-join scope')
    need(all(k in rr and k in p['inputs'] and rr[k]==p['inputs'][k] for k in ('plan-2','story-source','story-reading','audio-intent')),'source reaction lies outside exact source performance scope')
    need(packet.get('actual_perception_approved') is False and packet.get('actual_visual_audio_approved') is False,'reaction diagnostic cannot assert sensory or visual/audio authority')
def source_art_guards(m,c,rec,r,background,returns):
    """Artifact-addressed current machine witnesses are mandatory. Read
    metadata only here: the actual source pixel/assembly gate ran separately
    under its own authorized scope. No second media decoding or visual claim.
    """
    from world import native_background_coverage as NBC,environment_art_jobs as EJ
    from policy import POLICY
    from gateset import witness_rows
    def ref(i):return PC.pin(rec[i][1])
    def read(i):return W.exact_json(rec[i][0].read_bytes(),'current exact source art guard metadata')
    def one(i,kind):
        z=[j for j in PC.selected(rec[i][1]) if rec[j][1]['kind']==kind]
        need(len(z)==1,'exact selected source art guard ancestor '+kind);return z[0]
    def measured(i,gate,version,rule):
        a=rec[i][1];need(POLICY['gates'][a['kind']].get(gate)==version,'actual source art gate version not current')
        q=witness_rows(m,i,a['version'],a['fp'],gate,version)
        PC.wait(q and any(x['rule']==rule and x['verdict']=='PASS' for x in q) and not any(x['verdict']=='FAIL' for x in q),'actual current independent source art gate replay missing or failed')
    need(background!=returns and all(not rec[i][1]['draft'] for i in (background,returns)),'exact non-draft source art guards')
    # The independent all-rate background check binds exact current geometry
    # and reviewed source art, not metadata declaring a visually good image.
    b=read(background);pi=one(background,'background-requests');p=read(pi)
    need(b['format']==NBC.OBS+'-2' and b['authority']=='EXACT_BACKGROUND_SOURCE_ART_PIXELS_ONLY_NOT_FINAL_COMPOSITE' and b['production_release'] is False and b['plan']==ref(pi),'foreign native background coverage scope')
    need(p['format']==NBC.PLAN+'-1' and p['authority']=='EXACT_CURRENT_SOURCE_VIEW_ROSTER_NO_FINAL_FILM_AUTHORITY' and p['inputs']==b['inputs'] and p['rates']==b['rates'] and p['rows'] and b['frames'],'missing exact native background plan/observation coverage')
    for role,kind in [('movement','motion'),('camera','camera'),('layerplan','picture-plan')]:
        i=r[role];need(i==one(background,kind)==one(pi,kind) and b['inputs'][kind]==ref(i),'foreign current background '+kind)
    for kind in ('background-layout','background-plate-catalog',EJ.KIND):
        i=one(background,kind);need(i==one(pi,kind) and b['inputs'][kind]==ref(i),'foreign current background source '+kind)
    measured(background,'production-visual',NBC.RULES,'NBC-02')
    # Cel return coverage must belong to these exact selected rigs/designs
    # and same geometry/exposure. Independent joins already measured by PCR.
    d=read(returns);ji=one(returns,PC.JOB_KIND);j=read(ji)
    need(d['format']==PC.RETURN_FORMAT and d['version']==PC.RULES and d['job_set']==ref(ji) and d['art_approved'] is False and d['production_release'] is False,'foreign current production cel return set')
    need(j['format']==PC.JOB_FORMAT and j['version']==PC.RULES and j['authority']=='APPROVED_INPUT_WORK_ORDER_ONLY','foreign production cel job set')
    PC.numeric_view(j)
    for role,key,kind in [('movement','motion','motion'),('camera','camera','camera'),('xsheet','xsheet','xsheet'),('layerplan','plan','picture-plan')]:
        i=r[role];need(i==one(ji,kind) and j['inputs'][key]==ref(i),'foreign production cel '+kind)
    packs=[i for i in PC.selected(rec[ji][1]) if rec[i][1]['kind']=='asset-pack']
    need(set(packs)==set(r['designs']) and {x['id'] for x in j['packs'].values()}==set(packs) and all(x==ref(x['id']) for x in j['packs'].values()),'foreign current production cel design pack')
    jobs={x['id'] for x in j['jobs']};rr=d['returns']
    need(jobs and len(jobs)==len(j['jobs'])==len(rr) and {x['job'] for x in rr}==jobs and len({x['cel']['id'] for x in rr})==len(rr),'incomplete exact native production cel return roster')
    need(all(x['cel']['id'] in PC.selected(rec[returns][1]) and rec[x['cel']['id']][1]['kind']==PC.CEL_KIND and x['cel']==ref(x['cel']['id']) for x in rr),'foreign current production cel return role')
    measured(returns,'visual-art',PC.RULES,'PCR-04')

def derive(m,c,rec,selected,guards):
    from policy import POLICY
    r,proof=roles(rec,selected,guards);PC.approved(c,m,[*selected,*guards])
    # Read back the exact independent guard, not just its declared kind.
    from world import prop_production as PPP
    from gateset import Ctx
    findings=PPP.gate(Ctx(c.root,c.project,m.file(proof),m=m,id=proof))
    need(findings and all(f['verdict'] in ('PASS','NOT APPLICABLE') for f in findings) and any(f['verdict']=='PASS' for f in findings),'independent current prop native proof not clear')
    proof_identity(W.exact_json(m.file(proof).read_bytes(),'prop proof'),rec,r)
    join=[i for i in guards if rec[i][1]['kind']=='approved-native-state-join']
    native=any(st.get('run',[None,None])[:2]==['{py}','motion/approved_native.py'] for st in c.project.get('stages',[]))
    bg=[i for i in guards if rec[i][1]['kind']=='background-observation'];cel=[i for i in guards if rec[i][1]['kind']==PC.RETURN_KIND]
    need(not native or len(bg)==len(cel)==1,'native request requires exact background observation and complete production cel return guards')
    if bg:source_art_guards(m,c,rec,r,bg[0],cel[0])
    need(not native or len(join)==1,'native request requires exact current approved native state join guard')
    ni=[i for i in guards if rec[i][1]['kind']=='native-obligation-intent']
    need(not native or len(ni)==1,'native request requires exact native expected obligation intent guard')
    if ni:
        from studio import native_obligation_intent as NOI
        j=ni[0];f=NOI.gate(Ctx(c.root,c.project,m.file(j),m=m,id=j));need(f and all(q['verdict']=='PASS' for q in f),'independent native expected obligations not current')
        v=W.exact_json(m.file(j).read_bytes(),'current native obligation intent')
        need(all(v['roles'][k]==PC.pin(rec[i][1]) for k,i in [('motion',r['movement']),('exposure',r['xsheet']),('picture',r['layerplan'])]),'native expected obligation intent refers to different movement or drawings')
    if join:
        from world import approved_native_state_join as NJ
        j=join[0];f=NJ.gate(Ctx(c.root,c.project,m.file(j),m=m,id=j));need(f and all(q['verdict']=='PASS' for q in f),'independent current native state join not clear')
        v=W.exact_json(m.file(j).read_bytes(),'current independent state join')
        need(all(v['roles'][k]==PC.pin(rec[i][1]) for k,i in [('motion',r['movement']),('camera',r['camera']),('prop-proof',proof)]),'foreign world join guard scope')
    perf=[i for i in guards if rec[i][1]['kind']=='source-performance-requirements']
    need(not native or len(perf)==1,'native request requires exact source performer/recipient/body obligation guard')
    if perf:
        from motion import source_performance as SF
        j=perf[0];f=SF.gate(Ctx(c.root,c.project,m.file(j),m=m,id=j));need(f and all(q['verdict']=='PASS' for q in f),'independent source performance obligations not current')
        v=W.exact_json(m.file(j).read_bytes(),'current source performance obligations')
        need(all(v['inputs'][k]['id'] in m._upstream(r['movement']) for k in ('plan-2','story-source','story-reading')),'source performer/recipient scope belongs to another plan')
    reaction=[i for i in guards if rec[i][1]['kind']=='source-reaction-scope']
    need(not native or len(reaction)==1,'native request requires exact current source-conditioned world reaction scope')
    if reaction:
        from world import source_reaction_scope as RS
        need(len(join)==len(perf)==1,'source reaction needs independently current state join and performance guard')
        j=reaction[0];f=RS.gate(Ctx(c.root,c.project,m.file(j),m=m,id=j));need(f and [(q['rule'],q['verdict']) for q in f]==[('REACT-SCOPE-01','PASS'),('REACT-SCOPE-02','PASS')],'independent source/native reaction scope remains held')
        reaction_identity(W.exact_json(m.file(j).read_bytes(),'current independent source reaction'),rec,r,join[0],perf[0])
    cp=[i for i in guards if rec[i][1]['kind']=='approved-chapter-coverage']
    upstream=m._upstream(r['movement']);chapter=any(m.d['artifacts'][i]['kind']=='chapter-source-record' for i in upstream)
    need(not chapter or len(cp)==1,'chapter render request requires exact approved independent panel/plan coverage')
    if cp:
        from series import approved_chapter_coverage as AC
        j=cp[0];f=AC.gate(Ctx(c.root,c.project,m.file(j),m=m,id=j));need(f and all(q['verdict']=='PASS' for q in f),'independent chapter coverage not clear')
        v=W.exact_json(m.file(j).read_bytes(),'current approved chapter coverage')
        need(all(v['roles'][k]['id'] in upstream for k in ('source','chapter','plan','research','history')),'foreign original chapter/plan coverage guard')
    return RQ.build(m,POLICY,r)
def stage(m,root,project,selected,guards,output,declared):
    declaration(declared);p=CW.attempt_folder(m,output);live,c,rec=CW.selected_tree(m,root,project,selected,guards)
    d=derive(live,c,rec,selected,guards);CW.snapshot_same(live,c,rec,selected,guards);raw=W.canon(d)+b'\n';W.atomic_output(p,{declared['path']:raw});f=p/declared['path']
    try:CW.snapshot_same(live,c,rec,selected,guards);need(W.sha(f.read_bytes())==W.sha(raw),'request output changed')
    except Exception:
        if f.is_file() and not f.is_symlink() and W.sha(f.read_bytes())==W.sha(raw):f.unlink()
        raise
    return dict(format=RULES,mode=MODE,output={**declared,'sha256':W.sha(raw)},provider_authorized=False,production_release=False)
def gate(c):
    # Historical requests still run their legacy structural gate; the actual
    # current production contract only admits the new exact guarded worker.
    F=RQ.gate(c)
    st=[s for s in c.project.get('stages',[]) if any(o.get('id')==c.id for o in s.get('makes',[]))]
    current=len(st)==1 and st[0].get('run')==['{py}',WORKER,MODE]
    if not current and 'render_mode' not in c.project:return F
    a=c.m.d['artifacts'][c.id]
    def row(v,why):
        return dict(rule='ARQ-01',verdict=v,shot='all',entity=c.id,unit='request',units=[c.id] if v=='PASS' else [],missing_units=[] if v=='PASS' else [c.id],observed=str(why)[:300],expected='current exact selected source roles and independent prop/background/cel guards',evidence=dict(kind='measured' if v=='PASS' else 'declared',source='registered current guarded request replay',checker=WORKER,checker_version=RULES,artifact=c.id,version=a['version'],fingerprint=a['fp'],sha256=a['sha256']))
    try:
        need(current,'explicit production render profile requires the approved render-request worker; legacy request is not authority')
        need(a.get('draft') is False,'draft cannot be current approved request')
        m=Manifest(c.m.path,project=c.m.project,trust=c.m.trust);rec=PC.exact(m,c,c.id);d=derive(m,c,rec,PC.selected(a),PC.guarded(a));got=W.exact_json(c.file.read_bytes(),'request')
        need({k:v for k,v in d.items() if k!='manifest_rev'}=={k:v for k,v in got.items() if k!='manifest_rev'},'current exact guarded request changed')
        need(rec==PC.exact(Manifest(m.path,project=m.project,trust=m.trust),c,c.id),'request ancestry changed')
        return F+[row('PASS','exact independent prop guard and current source/design/native source request replay')]
    except Exception as e:return F+[row('FAIL',e)]
REGISTRY=[dict(id='ARQ-01',family='render',purpose='exact approved request must bind the independently approved prop proof as a separate guard',applies_to=['studio'],inputs=[KIND,'prop-continuity-production'],unit='request',tolerance='exact registered current approved roles and guard',tolerance_source='native prop source and render request scope',department='render',severity='blocking',checker=WORKER+':gate',controls=[],no_control_reason='actual approved source/material art not enrolled',faults=['approved_render_request:test_guard_only_roles','approved_render_request:test_native_source_reaction_guard_scope','render_request_art_guards:test_two_registered_source_art_guards'])]
