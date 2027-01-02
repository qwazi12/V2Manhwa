"""Exact pose assembly jobs, registered evidence and final articulation.
Metadata work orders never represent rendered pictures or ready anatomy.
Actual future pose evidence gate reads already registered permitted pixels and
reruns the independently enrolled image-only observer; no launch at build-time.
"""
import copy
from pathlib import Path
from assets import rig_successors as RS,design_adoption as DA,component_catalog as CC,pack as P
from assets.design_paths import resolve
from character import articulation as AR,assembly as AS,parts as PT,skeleton as SK,sheet as SH,common as CM
from finish import production_cels as PC,production_cel_worker as CW
from motion import worker as W
from studio import role_output as RO
from manifest import Manifest
JOBS='articulation-assembly-jobs';JOBS_RULES='articulation-assembly-jobs-2';EVIDENCE='articulation-pose-evidence';EV_RULES='articulation-pose-evidence-2';FINAL='articulation';FINAL_MODE='articulation-adopt';FMT='articulation-2';FINAL_RULES='articulation-2-proof-1'
LAYER='articulation-pose-layer';PICTURE='articulation-pose-picture';MASK='articulation-pose-mask';MEDIA=(LAYER,PICTURE,MASK);OBS='articulation-pose-observation'
def need(ok,msg):
    if not ok:raise ValueError(msg)
def digest(x):return W.sha(W.canon(x))

def group(role,S):
    words=role.split(':');kind=words[0]
    if kind=='component-body':
        part=words[1];side=P.side_of(part);name=part[1:] if side in ('L','R') else part
        if P.palette_name(part)=='hand':name='hand'
        if P.palette_name(part)=='foot':name='foot'
        return side,name
    if kind=='component-foot':return words[1],'foot'
    if kind=='component-costume':return words[2],words[1]
    if kind=='component-hair':return 'C','head' # static head group includes separately sourced attached hair; no strand simulation claim
    if kind=='component-prop':return None # pose suite tests body grip, not arbitrary story prop geometry
    raise ValueError('unknown approved directional component role')

def speech_components(S,K,multi,components,component_work):
    """Separately owed source mouth variants, never extra static head layers.

    The standard 45 poses establish intrinsic articulation, not dialogue
    performance. No mouth shape or expression is selected for those poses.
    Future speech work must independently calibrate and observe the source-
    timed mouth roles. An unexplained extension is a hard failure.
    """
    from finish import mouth_source_requirements as MS,speech_performance as SP
    from assets import component_jobs as CJ,design_dispatch as DD
    entries=[e for e in multi['entries'] if e['role'].startswith('mouth:')]
    if component_work is None:
        need(not entries,'mouth component requires exact current source work roster')
        return []
    J=component_work
    need(J['format'] in (DD.FORMAT,CJ.HISTORICAL_FORMAT) and J['provider_authorized'] is J['art_approved'] is J['production_release'] is False,'wrong current approved directional component work metadata')
    basis=J['component_basis'];need(basis['sheet']==multi['sheet'] and basis['skeleton']==multi['skeleton'] and basis['state']==multi['state'],'wrong component source actor rig/state')
    source=basis.get('mouth_source');rows=[j for j in J['jobs'] if j['role'].startswith('mouth:')]
    if source is None:
        need(not rows and not entries,'mouth role without current source obligation')
        return []
    need(set(source)=={'requirements','roles','source_actor','authority'} and isinstance(source['source_actor'],str) and bool(source['source_actor']) and source['authority']=='SOURCE_BOUND_COMPONENT_CANDIDATES_ONLY' and source['requirements']['kind']==MS.KIND,'wrong source speech work basis')
    roles=source['roles'];need(type(roles) is list and roles==sorted(set(roles)) and {j['role'] for j in rows}==set(roles)=={e['role'] for e in entries} and len(rows)==len(entries)==len(roles),'missing extra or duplicate independently owed mouth component')
    wanted={j['id']:j for j in rows};need(len(wanted)==len(rows),'duplicated mouth work identity')
    out=[]
    for e in sorted(entries,key=lambda x:x['role']):
        j=wanted.get(e['job']);c=e['component'];q=components[e['job']];mm=c.get('mouth')
        need(j is not None and j['role']==e['role'] and j['component']==c and j['side']==e['side']=='C' and j['view']==e['view'] and j['state']==e['state']==multi['state'] and j['subject']['actor']==S['character'],'foreign mouth view, source actor, state or component job')
        need(mm is not None and mm['view'] in MS.VIEWS and e['view']==mm['view'] and mm['viseme'] in set(SP.PHONE.values()) and e['role']=='mouth:'+mm['view']+':'+mm['expression']+':'+mm['viseme'] and mm['events'] and len(set(mm['events']))==len(mm['events']),'wrong exact source mouth expression/view/viseme/event')
        need(c['part']=='head' and c['socket']=='head' and c['geometry']==K['parts']['head'] and c['material']==P.material('head',S) and q['kind']=='component-materialized' and q['sha256']==e['art']['sha256'],'wrong source head envelope, palette or component bytes')
        out.append(dict(role=e['role'],job=e['job'],art=q,source_requirements=source['requirements'],source_actor=source['source_actor'],view=mm['view'],expression=mm['expression'],viseme=mm['viseme'],events=mm['events'],source_roles=c['source_roles'],authority='SEPARATE_SOURCE_SPEECH_COMPONENT_NOT_STATIC_POSE_OR_LIP_GEOMETRY_APPROVAL'))
    return out

def jobs(S,K,orders,multi,pack,pins,components,*,component_work=None):
    need(orders['format']==RS.ORDER_RULES and orders['actor']==S['character']==K['character']==multi['actor']==pack['actor'] and orders['sheet']==pins['sheet'] and orders['skeleton']==pins['skeleton'] and not orders['articulation_ready'] and K==RS.skeleton(S,pins['sheet']),'wrong current canonical character/pose scope')
    need(multi['sheet']==pins['sheet'] and multi['skeleton']==pins['skeleton'] and pack['active_state']==multi['state'],'wrong directional pack state')
    groups={key:[] for key in list(PT.BODY)+[(c['side'],c['name']) for c in S['costume']]};entries={e['job']:e for e in multi['entries']}
    need(len(entries)==len(multi['entries']) and set(components)==set(entries),'exact complete approved directional component roster')
    directions=('front','side','back','threequarter');expected={f'component-body:{part}:{v}' for part in K['parts'] for v in directions}|{f'component-foot:{side}:{v}' for side in 'LR' for v in ('sole','profile')}|{f'component-costume:{a["name"]}:{a["side"]}:{v}' for a in S['costume'] for v in directions}
    active=[x for x in pack['states'] if x['id']==pack['active_state']];need(len(active)==1,'ambiguous active approved C3 costume state')
    if active[0]['hair']['status']=='present':expected|={f'component-hair:{v}' for v in directions}
    expected|={f'component-prop:{x["id"]}:{v}' for x in pack['props'] for v in directions}
    speech=speech_components(S,K,multi,components,component_work)
    expected|={x['role'] for x in speech}
    need({e['role'] for e in entries.values()}==expected and len(entries)==len(expected),'missing or duplicate individual native directional component')
    for id,e in sorted(entries.items()):
        q=components[id];need(q['sha256']==e['art']['sha256'] and q['kind']=='component-materialized','source is not exact registered approved directional art')
        if e['role'].startswith('mouth:'):continue # exact separate source speech roster above; not a static head layer
        g=group(e['role'],S)
        if g is None:continue
        need(g in groups,'unregistered costume/part group');groups[g].append(dict(role=e['role'],view=e['view'],side=e['side'],art=q,geometry=e['component']['geometry'],anchor_xy=e['anchor_xy']))
    for g,x in groups.items():
        need(x and {e['view'] for e in x}>={'front','side','back','threequarter'},'missing independent directional part source coverage')
    out=[]
    for seq,o in enumerate(orders['items']):
        clock=dict(shot='articulation',frame=seq,i=seq,fps=[24,1]);layers=[]
        for side,name in sorted(groups):
            x=dict(actor=S['character'],side=side,part=name,pose=o['key'],pose_binding=o['binding'],clock=clock,source_components=groups[(side,name)],source_scope='REFERENCES_ONLY_NO_AUTOMATIC_MIRROR_OR_VIEW_SUBSTITUTION')
            x['job']=digest(x);layers.append(x)
        q=dict(item=o['key'],pose_binding=o['binding'],clock=clock,pose=o['pose'],camera=o['camera'],joints=o['joints'],facing=o['facing'],layers=layers,numeric_faults=o['pose_faults'],numeric_reviews=o['pose_reviews'],solver_problem=o['solver_problem']);q['job']=digest(q);out.append(q)
    need(len(out)==len(orders['items']) and len({x['job'] for x in out})==len(out),'duplicate pose jobs')
    return dict(format=JOBS_RULES,authority='POSE_ASSEMBLY_WORK_ORDERS_ONLY_NO_RENDER_OR_ART_APPROVAL',actor=S['character'],size=orders['size'],roles=pins,items=out,source_speech_components=speech,speech_articulation_verified=False,articulation_ready=False,provider_authorized=False,production_release=False)

def read(c,rec,i):return DA._read(rec,i)
def roles(m,c,rec,selected,guards):
    ids=[i for i in selected if rec[i][1]['kind']!='code'];si=DA._role(rec,ids,'character-sheet');ki=DA._role(rec,ids,'skeleton');oi=DA._role(rec,ids,RS.ORDERS);pi=DA._role(rec,ids,'asset-pack');mi=DA._role(rec,ids,CC.MULTI_KIND);li=DA._role(rec,ids,CC.LINK_KIND)
    need(all(DA.approved_live(m,i,g) for i,g in [(si,'character-sheet'),(ki,'skeleton'),(oi,RS.ORDERS),(pi,'pack'),(pi,'visual-art'),(mi,'multiview-component-data'),(li,'approved-multiview-link')]),'current C2/C3/pose order and independent visual witnesses required');PC.approved(c,m,[*selected,*guards])
    Pk=read(c,rec,pi);M=read(c,rec,mi);L=read(c,rec,li);need(L['asset_pack']==PC.pin(rec[pi][1]) and L['multiview']==PC.pin(rec[mi][1]) and L['actor']==Pk['actor'],'foreign approved directional asset link')
    pins={k:PC.pin(rec[i][1]) for k,i in dict(sheet=si,skeleton=ki,orders=oi,pack=pi,multiview=mi,link=li).items()};return ids,{si,ki,oi,pi,mi,li},pins

def derive_jobs(m,c,rec,selected,guards):
    ids,scope,pins=roles(m,c,rec,selected,guards);need(set(ids)==scope and len(ids)==len(scope),'wrong exact selected pose work-order scope');M=read(c,rec,pins['multiview']['id']);sel=m._upstream(pins['multiview']['id']);comp={}
    for e in M['entries']:
        p=resolve(m.root,e['art']['file']);hit=[i for i in sel if i in rec and rec[i][0]==p and rec[i][1]['kind']=='component-materialized' and rec[i][1]['sha256']==e['art']['sha256']]
        need(len(hit)==1 and DA.approved_live(m,hit[0],'component-materialized') and e['raw']['id'] in m._upstream(hit[0]),'directional source not exact current typed component');comp[e['job']]=PC.pin(rec[hit[0]][1])
    # Re-read the exact registered work that generated every directional
    # entry. Historical geometry uses the same source-role contract but never
    # a provider work order. This prevents a dropped mouth role from being
    # accepted by merely counting whatever catalogue entries remain.
    from assets import design_dispatch as DD,historical_character_observation as HCO
    from finish import mouth_source_requirements as MS
    ji=M['job_set']['id'];need(ji in sel and ji in rec and PC.pin(rec[ji][1])==M['job_set'],'exact selected directional component work lineage missing')
    kind=rec[ji][1]['kind'];gate={DD.JOB_KIND:'design-art-jobs',HCO.GEOM:'historical-component-geometry'}.get(kind)
    need(gate is not None and DA.approved_live(m,ji,gate),'current actual directional component work unavailable')
    J=read(c,rec,ji);basis=J['component_basis'].get('mouth_source')
    if basis is not None:
        mi=basis['requirements']['id'];need(mi in PC.selected(rec[ji][1]) and mi in rec and PC.pin(rec[mi][1])==basis['requirements'] and rec[mi][1]['kind']==MS.KIND and DA.approved_live(m,mi,'mouth-source-requirements'),'current exact selected independent source mouth obligation absent')
        src=read(c,rec,mi);requirements=src['requirements'];rr=requirements['actors'].get(basis['source_actor']);need(src['format']==MS.RULES and rr is not None and sorted(x['role'] for x in rr)==basis['roles'],'source mouth requirements changed or wrong actor')
        actual={x['role']:x['component']['mouth'] for x in J['jobs'] if x['role'].startswith('mouth:')}
        need(len(actual)==len(rr) and all(x['role'] in actual and all(actual[x['role']][k]==x[k] for k in ('view','expression','viseme','events')) for x in rr),'source mouth event/expression/viseme scope changed')
    return jobs(read(c,rec,pins['sheet']['id']),read(c,rec,pins['skeleton']['id']),read(c,rec,pins['orders']['id']),M,read(c,rec,pins['pack']['id']),pins,comp,component_work=J)

def item(J,job):
    hit=[x for x in J['items'] if x['job']==job];need(len(hit)==1,'unknown/duplicate exact articulation pose job');return hit[0]

def layer_roster(job,rows):
    """One typed group layer per complete pose part, independent of renderer labels."""
    want={x['job']:x for x in job['layers']};need(len(want)==len(job['layers']) and len(rows)==len(want),'incomplete pose layer roster');out=[];seen=set()
    for a in rows:
        r=a.get('draws') or {};q=want.get(r.get('item'));need(q is not None and r==dict(actor=q['actor'],side=q['side'],part=q['part'],item=q['job']) and a['kind']==LAYER and not a['draft'] and r['item'] not in seen and a.get('shot') is None and a.get('frames') is None,'wrong pose group layer identity')
        seen.add(r['item']);out.append(dict(id=a['id'],version=a['version'],fingerprint=a['fp'],sha256=a['sha256'],actor=q['actor'],side=q['side'],part=q['part']))
    need(len({x['id'] for x in out})==len(out) and len({x['sha256'] for x in out})==len(out),'duplicate physical pose group layer')
    return sorted(out,key=lambda z:(z['actor'],z['side'],z['part'],z['id']))

def evidence_scope(m,c,rec,selected,guards,doc,*,visible_mapping=None):
    from assets import articulation_observer as AO
    ids=[i for i in selected if rec[i][1]['kind']!='code'];ji=DA._role(rec,ids,JOBS);pi=DA._role(rec,ids,PICTURE);oi=DA._role(rec,ids,OBS);J=read(c,rec,ji);q=item(J,doc['job']);O=read(c,rec,oi)
    need(doc['format']==EV_RULES and set(doc)=={'format','job_set','job','picture','layers','masks','observation','evidence'} and doc['job_set']==PC.pin(rec[ji][1]) and doc['picture']==PC.pin(rec[pi][1]) and doc['observation']==PC.pin(rec[oi][1]) and O['format']==AO.OBS_RULE and O['job']==q['job'] and O['evidence']==doc['evidence'],'pose evidence wrong exact independently derived observation/selected picture/job scope')
    need(DA.approved_live(m,ji,'assembly-jobs') and DA.approved_live(m,oi,'pose-observation'),'current independent pose observation and assembly jobs required');PC.approved(c,m,[*selected,*guards])
    layers=[i for i in ids if rec[i][1]['kind']==LAYER];masks=[i for i in ids if rec[i][1]['kind'] in (AO.VISIBLE,AO.AMODAL)];need(set(ids)=={ji,pi,oi,*layers,*masks} and len(ids)==len(set(ids)) and doc['layers']==[PC.pin(rec[i][1]) for i in sorted(layers)] and doc['masks']==[PC.pin(rec[i][1]) for i in sorted(masks)],'exact direct typed separate visible/amodal input roster required')
    bound=dict(q['pose_binding'],layers=layer_roster(q,[rec[i][1] for i in layers]));ev=doc['evidence'];need(ev.get('format')=='parts-2' and ev.get('bound_to')==bound and all(ev.get(k)==v for k,v in q['clock'].items()) and ev.get('projection')==q['camera'] and ev.get('expected',{}).get('source')=='plan+projection' and ev.get('observed',{}).get('source')=='observer','actual pose evidence binding/clock/camera/source separation mismatch')
    for i in layers:
        a=rec[i][1];part=next(x for x in q['layers'] if x['job']==a['draws']['item']);need(ji in {r['id'] for r in a['parents']} and {x['art']['id'] for x in part['source_components']}<=m._upstream(i),'layer lacks exact selected job and approved component source ancestry')
    need(ji in {r['id'] for r in rec[pi][1]['parents']} and set(layers)<=m._upstream(pi),'assembled picture lacks exact selected job/layers')
    def exact_file(ref,roster):
        p=resolve(m.root,ref['path']);hit=[i for i in roster if rec[i][0]==p and rec[i][1]['sha256']==ref['sha256']];need(len(hit)==1,'picture/mask not exact current registered typed path and hash');return hit[0]
    need(exact_file(ev['image'],[pi])==pi,'wrong actual assembled picture');used=set();vm=[i for i in masks if rec[i][1]['kind']==AO.VISIBLE];am=[i for i in masks if rec[i][1]['kind']==AO.AMODAL]
    # Native workers always require the registered return. A standalone legacy
    # metadata check can only use its original exact physical refs.
    paths=None
    if visible_mapping is not None or 'observer_job' in O or 'observer_return' in O or 'receipt' in ev['observed']:
        need(PC.same(ev,O['evidence']),'changed exact independent pose evidence')
        paths=AO.evidence_paths(m,c,rec,oi,O,doc['job_set'],doc['picture'],vm)
    for p in ev['observed']['parts']:
        need(p.get('amodal') is None,'raw image-only observer receipt cannot be enriched with amodal source')
        if p.get('visible') is not None:
            ref=p['visible'] if paths is None else paths[p['id']]
            i=exact_file(ref,vm);need(i not in used and pi in m._upstream(i),'borrowed or unrelated actual visible pose mask');used.add(i)
    si=J['roles']['sheet']['id'];ki=J['roles']['skeleton']['id'];S=read(c,rec,si);K=read(c,rec,ki);owed=set(AS.observation_units(SK.Skeleton(K),S,S['character'],bound));M=ev.get('amodal_witnesses');need(type(M) is dict and set(M)==owed,'complete separately independently reviewed amodal mask map required')
    for unit,ref in M.items():
        i=exact_file(ref,am);need(i not in used and pi in m._upstream(i),'wrong exact independent amodal mask');used.add(i)
    need(set(used)==set(masks) and pi in m._upstream(oi) and set(masks)<=m._upstream(oi) and 'figure' not in ev,'unused/extra or unrelated typed mask/picture lineage')
    if visible_mapping is not None:visible_mapping.update(paths)
    return J,q,ev,bound,S,K,pi

def derive_evidence(m,c,rec,selected,guards):
    from assets import articulation_observer as AO
    ids=[i for i in selected if rec[i][1]['kind']!='code'];ji=DA._role(rec,ids,JOBS);pi=DA._role(rec,ids,PICTURE);oi=DA._role(rec,ids,OBS);O=read(c,rec,oi)
    doc=dict(format=EV_RULES,job_set=PC.pin(rec[ji][1]),job=O['job'],picture=PC.pin(rec[pi][1]),layers=[PC.pin(rec[i][1]) for i in sorted(ids) if rec[i][1]['kind']==LAYER],masks=[PC.pin(rec[i][1]) for i in sorted(ids) if rec[i][1]['kind'] in (AO.VISIBLE,AO.AMODAL)],observation=PC.pin(rec[oi][1]),evidence=O['evidence'])
    evidence_scope(m,c,rec,selected,guards,doc,visible_mapping={});return doc

def derive_final(m,c,rec,selected,guards):
    ids=[i for i in selected if rec[i][1]['kind']!='code'];ji=DA._role(rec,ids,JOBS);si=DA._role(rec,ids,'character-sheet');ki=DA._role(rec,ids,'skeleton');J=read(c,rec,ji);need(J['roles']['sheet']==PC.pin(rec[si][1]) and J['roles']['skeleton']==PC.pin(rec[ki][1]) and DA.approved_live(m,ji,'assembly-jobs'),'wrong final current articulation scope')
    candidates=[i for i in ids if rec[i][1]['kind']==EVIDENCE];need(set(ids)=={ji,si,ki,*candidates} and len(ids)==len(set(ids)),'unexpected final selected articulation roles');PC.approved(c,m,[*selected,*guards]);out={}
    for i in candidates:
        E=read(c,rec,i);q=item(J,E['job']);need(E['job_set']==PC.pin(rec[ji][1]) and ji in m._upstream(i) and DA.approved_live(m,i,'pose-evidence') and E['job'] not in out,'missing/duplicate or stale current independently judged pose')
        out[E['job']]=dict(job=E['job'],item=q['item'],picture=E['picture'],evidence=PC.pin(rec[i][1]))
    need(set(out)=={x['job'] for x in J['items']} and len({x['picture']['sha256'] for x in out.values()})==len(out),'incomplete or repeated actual pose pictures')
    return dict(format=FMT,authority='EXACT_REGISTERED_POSE_EVIDENCE_FOR_ARTICULATION_GATE_NO_SELF_APPROVAL',sheet=PC.pin(rec[si][1]),skeleton=PC.pin(rec[ki][1]),jobs=PC.pin(rec[ji][1]),size=J['size'],poses=sorted(out.values(),key=lambda z:z['item']),production_release=False)

MODES=(JOBS,EVIDENCE,FINAL_MODE)
def declaration(mode,id):
    need(mode in MODES and DA.plain(id),'invalid exact articulation metadata declaration');return dict(id=id,kind=FINAL if mode==FINAL_MODE else mode,path={JOBS:'articulation-assembly-jobs.json',EVIDENCE:'articulation-pose-evidence.json',FINAL_MODE:'articulation.json'}[mode])
def stage(m,root,project,selected,guards,output,declared,*,mode,code_only=True):
    if code_only:
        need(output is None,'code-only preview cannot stage');return dict(authority='CODE_ONLY_NO_ARTICULATION_STAGE',production_release=False)
    need(RO.matches(declared,declaration(mode,declared.get('id'))),'wrong exact articulation metadata output');p=CW.attempt_folder(m,output);live,c,rec=CW.selected_tree(m,root,project,selected,guards);d={JOBS:derive_jobs,EVIDENCE:derive_evidence,FINAL_MODE:derive_final}[mode](live,c,rec,selected,guards);CW.snapshot_same(live,c,rec,selected,guards);raw=W.canon(d)+b'\n';W.atomic_output(p,{declared['path']:raw});f=p/declared['path']
    try:CW.snapshot_same(live,c,rec,selected,guards);need(W.sha(f.read_bytes())==W.sha(raw),'articulation metadata bytes changed')
    except Exception:
        if f.is_file() and not f.is_symlink() and W.sha(f.read_bytes())==W.sha(raw):f.unlink()
        raise
    return dict(mode=mode,output=dict(declared,sha256=W.sha(raw)),selected=[PC.pin(rec[i][1]) for i in selected],guards=[PC.pin(rec[i][1]) for i in guards],provider_authorized=False,production_release=False)

def context(c):
    m=Manifest(c.m.path,project=c.m.project,trust=c.m.trust);full=PC.exact(m,c,c.id);a=full[c.id][1];rec={i:x for i,x in full.items() if i!=c.id};s=[r['id'] for r in a['parents']];g=[r['id'] for r in a.get('guard_parents',[])];return m,full,a,rec,s,g

def row(c,rule,rv,v,msg,assessment=None):
    a=c.m.d['artifacts'][c.id];d=dict(kind='measured',source='current exact registered canonical pose, component and independently observed evidence',checker='assets/articulation_pipeline.py',checker_version=rv,artifact=c.id,version=a['version'],fingerprint=a['fp'],sha256=a['sha256'])
    if assessment is not None:d['assessment']=assessment
    return [dict(rule=rule,verdict=v,entity=c.id,shot='all',unit='item',units=[c.id] if v=='PASS' else [],missing_units=[] if v=='PASS' else [c.id],observed=msg,expected='exact complete canonical pose and independent registered evidence, no self-approval',evidence=d)]

def jobs_gate(c):
    try:
        m,full,a,rec,s,g=context(c);need(a['kind']==JOBS and not a['draft'] and derive_jobs(m,c,rec,s,g)==W.exact_json(c.file.read_bytes(),'assembly jobs'),'wrong canonical articulation work orders');need(PC.exact(Manifest(m.path,project=m.project,trust=m.trust),c,c.id)==full,'pose work order inputs stale');return row(c,'AAJ-01',JOBS_RULES,'PASS','exact grouped directional source roster and pose-specific work order hashes; no pixels or readiness claimed')
    except (Exception,SystemExit):return row(c,'AAJ-01',JOBS_RULES,'FAIL','incomplete or stale approved rig/part/pose roster')

def pose_gate(c):
    """Future live gate on already registered pixels. Not called by metadata tests."""
    from assets import articulation_observer as AO
    try:
        import observer as OB
        from gates import rendered as RD
        m,full,a,rec,s,g=context(c);doc=W.exact_json(c.file.read_bytes(),'pose evidence');need(a['kind']==EVIDENCE and not a['draft'] and derive_evidence(m,c,rec,s,g)==doc,'wrong exact registered pose evidence')
        visible={}
        J,q,ev,bound,S,K,pi=evidence_scope(m,c,rec,s,g,doc,visible_mapping=visible);sk=SK.Skeleton(K);expected=AS.derive_expected(sk,q['joints'],q['camera'],S,S['character']);need(ev['expected']['parts']==expected,'expected part visibility differs from independently projected body')
        artifact=AS.observation_artifact(bound);units=AS.observation_units(sk,S,S['character'],bound);witnessed,why=OB.trusted(ev['observed'],ev['image']['sha256'],q['clock'],artifact,units)
        if not witnessed:
            result=row(c,'APE-01',EV_RULES,'NEEDS REVIEW','current independent enrolled observer witness missing: '+why);result[0]['evidence']['kind']='declared';return result
        mapping=AS.observation_mapping(ev,bound,q['clock'],units);F=AS.judge(ev,m.root,sk,q['joints'],q['camera'],S,S['character'],q['facing'],bound,RD.reviews_of(c),m.trust,when=q['clock'],observation_mapping=mapping,amodal_mapping=ev['amodal_witnesses'],visible_mapping=visible)
        need(PC.exact(Manifest(m.path,project=m.project,trust=m.trust),c,c.id)==full,'pose evidence scope changed during readback');v=CM.verdict(F)
        result=row(c,'APE-01',EV_RULES,v,'actual enrolled independent assembled pose evidence measured: '+v,RS.native(F))
        # A summary cannot be waived as a group: only exact AS finding-level
        # signed reviews supplied to AS.judge may resolve its uncertainty.
        if v!='PASS':result[0]['evidence']['kind']='declared'
        return result
    except AO.Hold as e:
        result=row(c,'APE-01',EV_RULES,'NEEDS REVIEW',str(e)[:250]);result[0]['evidence']['kind']='declared';return result
    except (Exception,SystemExit):return row(c,'APE-01',EV_RULES,'FAIL','actual registered pose layer/mask/picture scope or enrolled independent observer evidence refused')

def readiness_gate(c):
    """Future actual BND articulation-2 handler: exact pose evidence for AR suite.
    Current observed per-pose finding witness is reused; AR performs its existing
    cross-pose identity/turn/drawing checks from registered original pictures.
    """
    try:
        from gateset import witness_rows
        from gates import rendered as RD
        m,full,a,rec,s,g=context(c);d=W.exact_json(c.file.read_bytes(),'actual articulation');need(a['kind']==FINAL and not a['draft'] and derive_final(m,c,rec,s,g)==d,'final articulation metadata differs from actual pose roster')
        si=d['sheet']['id'];ki=d['skeleton']['id'];S=read(c,rec,si);K=read(c,rec,ki);sk=SK.Skeleton(K);suite=AR.items(sk,d['size']);sources={};judged={}
        for x in d['poses']:
            i=x['evidence']['id'];E=read(c,rec,i);a0=rec[i][1];rows=witness_rows(m,i,a0['version'],a0['fp'],'pose-evidence',EV_RULES);need(rows and len(rows)==1 and rows[0]['verdict']=='PASS' and isinstance(rows[0]['evidence'].get('assessment'),list),'no fresh actual independent pose assessment witness');sources[x['item']]=dict(evidence=E['evidence'],base=m.root);judged[x['item']]=rows[0]['evidence']['assessment']
        sheet_rows=witness_rows(m,si,rec[si][1]['version'],rec[si][1]['fp'],'character-sheet',SH.VERSION);need(sheet_rows and all(x['verdict'] in ('PASS','NOT APPLICABLE') for x in sheet_rows),'current actual C2 gate not witnessed')
        out=AR.conclude(suite,sk,d['skeleton']['sha256'],S,d['sheet']['sha256'],sources,judged,sheet_rows,'approved',RD.reviews_of(c),m.trust)['findings'];need(PC.exact(Manifest(m.path,project=m.project,trust=m.trust),c,c.id)==full,'actual articulation source changed');v=CM.verdict(out);result=row(c,'AFA-01',FINAL_RULES,v,'actual current complete ART/SK/SH suite: '+v,RS.native(out))
        if v!='PASS':result[0]['evidence']['kind']='declared'
        return result
    except (Exception,SystemExit):return row(c,'AFA-01',FINAL_RULES,'FAIL','exact current registered independently judged articulation-2 pose/evidence chain refused')

REGISTRY=[dict(id=id,family='articulation-evidence',purpose=purpose,applies_to=['studio'],inputs=([JOBS,'character-sheet','skeleton','asset-pack',CC.MULTI_KIND] if id=='AAJ-01' else [EVIDENCE,JOBS,*MEDIA,OBS] if id=='APE-01' else [FINAL,EVIDENCE,JOBS,'character-sheet','skeleton']),unit='item',tolerance='exact current pose/part/pixel lineage',tolerance_source='approved canonical rig/registered component and independent observer',department='character',severity='blocking',checker='assets/articulation_pipeline.py:'+fn,controls=['f_articulation_pipeline:test_job_groups','f_articulation_pipeline:test_distinct_source_speech_roles_not_static_pose'] if id=='AAJ-01' else [],faults=['f_articulation_pipeline:test_wrong_layer_group','f_articulation_pipeline:test_distinct_source_speech_roles_not_static_pose'] if id=='AAJ-01' else ['f_articulation_pipeline:test_exact_evidence_metadata_refuses_wrong_clock_or_mask'] if id=='APE-01' else ['articulation_routes:test_bnd_new_format_branches_only_exact'],note='Actual assembled picture positive proof deferred until guarded pose media workers, enrolled image-only observer and independent amodal witness; metadata tests never substitute' if id!='AAJ-01' else 'Numeric metadata only') for id,purpose,fn in [('AAJ-01','exact complete pose assembly job roster','jobs_gate'),('APE-01','independent actual registered assembled pose evidence','pose_gate'),('AFA-01','complete current actual registered articulation suite','readiness_gate')]]
