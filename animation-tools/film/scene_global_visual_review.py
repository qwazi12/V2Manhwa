"""Independent source-global visual review of the actual separately decoded
whole-source master. The machine only checks complete exact review scope,
current decoder proof and enrolled reviewer signature; no automatic artistic
PASS, no actual observer/codec execution, audio or release.
"""
from collections import Counter
from pathlib import Path
from fractions import Fraction
import copy,sys
ROOT=Path(__file__).resolve().parents[1]
for p in (ROOT,ROOT/'studio',ROOT/'film'):
    if str(p) not in sys.path:sys.path.insert(0,str(p))
from manifest import Manifest
from film import scene_global_visual_admission as V,scene_global_visual_master as G,semantic_manual_review as SEM
from finish import production_cels as PC,production_cel_worker as CW
from studio import media_authority as MA,role_output as RO,signer as SG
from motion import worker as W
from assets import design_adoption as DA
from world import precipitation_coordinator as TREE
WORKER='film/scene_global_visual_review.py';KIND=MODE='approved-scene-global-visual-review';RULES=KIND+'-1'
HUMAN='global-visual-continuity';HUMAN_RULE=HUMAN+'-1'
need=PC.need;hold=PC.wait
def declaration(i,rate):
    need(PC.AD.ident(i) and type(rate) is int and rate in V.RATES,'invalid exact whole-source visual review declaration')
    return dict(id=i,kind=KIND,path=RO.scoped(i,KIND+'.json'),fps=rate)
def roles(kinds):return Counter(kinds)==Counter({V.KIND:1,G.CLIP:1,G.MASTER:1})
def registered_scope(project,o,s,g,rec):
    ids=[i for i in s if rec[i][1]['kind']!='code'];need(o==declaration(o['id'],o['fps']) and roles(rec[i][1]['kind'] for i in ids) and not [i for i in g if rec[i][1]['kind']!='code'] and all(a.get('draft') is False for _,a in rec.values()),'exact current visual review selected predecessor scope')
    h=[s for s in project['stages'] if s.get('run')==['{py}',WORKER,MODE] and s.get('makes')==[o]]
    need(len(h)==1 and not h[0].get('diagnostic') and set(h[0].get('inputs',[]))==set(ids) and not h[0].get('guard_inputs'),'wrong exact separate signed private visual review stage')
    return h[0],{rec[i][1]['kind']:i for i in ids}

def units(a,master,ap,mp,cp):
    """Existing final semantic observation row format, with exact source
    whole-scene windows, cross-cut and nonadjacent actor/prop return scopes.
    Human observations remain independent attestations, not a simulation."""
    need(('visual_profile' not in a and 'visual_profile' not in master)
         or (a.get('visual_profile')==master.get('visual_profile')=='ordinary-prop'
             and 'origin' not in a and 'origin' not in master), 'foreign visual master profile')
    V.fullpin(ap,V.KIND);V.fullpin(mp,G.MASTER);V.fullpin(cp,G.CLIP);r=master['rate'][0];size,rows=G.expected_rows(a,r)
    n=len(rows);need(master['format']==G.MASTER_RULE and master['authority']=='CURRENT_INDEPENDENT_DECODED_VISUAL_MASTER_INPUT_ONLY' and master['admission']==ap and master['clip']==cp and master['source']==a['source'] and master['reading']==a['reading'] and master['source_event']==a['source_event'] and master['source_work']==a['source_work'] and master['join_sha256']==a['join_sha256'] and master['assembly_sha256']==a['assembly_sha256'] and master['global_native_range']==a['global_native_range'] and master['global_samples']==a['global_samples'] and master['rate']==[r,1] and master['size']==size and master['frames_n']==n and master['frames_sha256']==a['rates'][str(r)]['ordered_frame_roster_sha256'] and master['measurement']['clip_identity']['sha256']==cp['sha256'] and master['measurement']['ordered_decoded_bgr_sha256']==V.hashrows([x['decoded_bgr_sha256'] for x in rows]) and master['cut_review']==a['cut_review'] and master['actual_video_decoded'] is True and master['visual_reviewed'] is master['audio_verified'] is master['production_release'] is False,'foreign current independently decoded whole visual master scope')
    out=[]
    def add(id,kind,frame_ids,source,question):
        need(frame_ids and len(frame_ids)==len(set(frame_ids)) and all(type(i) is int and 0<=i<n for i in frame_ids),'foreign actual whole visual review frame roster')
        span=[min(frame_ids),max(frame_ids)+1];scope=dict(id=id,kind=kind,rate=r,frames=span,frame_ids=frame_ids,master=mp,clip=cp,admission=ap,frame_pixels_sha256=V.hashrows([[i,rows[i]['decoded_bgr_sha256']] for i in frame_ids]),source=source)
        out.append(dict(id=id,scope=scope,scope_sha256=SEM.sha(scope),frames=span,frame_ids_sha256=SEM.sha(frame_ids),rate=r,question=question))
    for s in a['scenes']:
        lo,hi=s['rates'][str(r)]['destination_frames']
        for i in range(lo,hi,2*r):
            j=min(i+2*r,hi);add(f"{s['scene']}/visual/{i}-{j}",'whole-visual-scene',list(range(i,j)),{k:s[k] for k in ('scene','location','source_units','source_events','roles','global_native_range',*(['source_panels','source_panel_roles','source_occurrences'] if a.get('origin')=='canonical-chapter-panels' else []))},'Inspect all actual frames for correct source events, identity, appearance, anatomy/joined limbs, contact/prop ownership, world/effects, intended light/color, camera, occlusion, unwanted cuts or holds. Not a rendered self-report.')
    if a.get('origin')=='canonical-chapter-panels':
        for q in V.chapter_semantic_roster(a,r):
            lo,hi=q['frames'];add(q['id'],q['kind'],list(range(lo,hi)),q['source'],'Review the actual animation against exact canonical chapter panel, source action and shot; confirm visual storytelling, character identity and required source events without inventing unshown source state, timing, voice or physical transfer.')
    for cut in a['cut_review']:
        q=cut['per_rate'][str(r)];need(len(q)==2 and all(type(x.get('global_frame')) is int and 0<=x['global_frame']<n and rows[x['global_frame']]['decoded_bgr_sha256']==x['pixels_sha256'] for x in q),'foreign exact source-cut actual decoded boundary identity')
        add(cut['id'],cut['kind'],[x['global_frame'] for x in q],cut['source'],'Review both actual source-mapped boundary frames and context: same character and relevant costume, injury, props, ownership, light/environment and editorial order where source asserts it. Acknowledge unknown off-screen elapsed or transport; do not infer a physical transfer, time or state from the cut.')
    need(out and len({u['id'] for u in out})==len(out),'duplicate or missing complete visual review units')
    return out

def request(c,m,rec,s,g,o,*,recorded=False):
    MA.active(MODE);_,by=registered_scope(c.project,o,s,g,rec);ai,ci,mi=(by[k] for k in (V.KIND,G.CLIP,G.MASTER));a,master=V.read(rec,ai),V.read(rec,mi);ap,cp,mp=(V.pins(rec,i) for i in (ai,ci,mi))
    need(set(i for i in PC.selected(rec[mi][1]) if rec[i][1]['kind']!='code')=={ai,ci} and master['rate']==[o['fps'],1] and a['source_event']==m.d['source']['event'] and master['source_scope_sha256']==SG.digest(m.source_scope()) and m.source_ok(),'foreign exact current source/actual decoded master lineage')
    if a.get('origin')=='canonical-chapter-panels':need(all(master[k]==a[k] for k in ('origin','normalized','chapter_record','metric_work','chapter_scope_sha256','canonical_panels','credit_only_panels',*(['narration_timing','narration_clock_binding','original_narrator_clock_verified'] if 'narration_timing' in a else []))),'foreign exact canonical chapter source in global visual master')
    import gateset,policy
    from studio import lineage as LN
    # Manual issuance can inspect recorded technical rows to prepare only an
    # observation request; the actual review stage MUST revalidate same-
    # process current independent decoder evidence, not a stored PASS.
    rv=policy.POLICY['gates'][G.MASTER]['global-visual-master'];route=gateset.routed(G.MASTER,'global-visual-master')
    need(rv==G.MASTER_RULE and route and route[0] is G.gate,'wrong current independently decoded master gate implementation')
    if recorded:
        hs=[st for st in c.project['stages'] if st.get('run')==['{py}',G.WORKER,G.MASTER] and st.get('makes')==[G.declaration(G.MASTER,mi,o['fps'])] and not st.get('diagnostic')]
        need(len(hs)==1 and LN.proven(m,mi,hs[0]),'current immutable actual decoded master producer receipt missing')
        vv=m.verdict(mi,'global-visual-master',rv);live=vv['evidence'] if vv and vv.get('tool')=='global-visual-master@'+gateset.ident(route[1]) and vv.get('sha256')==mp['sha256'] and vv.get('version')==mp['version'] and vv.get('fp')==mp['fp'] and vv.get('verdict')=='PASS' else None
    else:
        PC.approved(c,m,list(by.values()));live=gateset.witness_rows(m,mi,mp['version'],mp['fp'],'global-visual-master',rv)
        hold(DA.approved_live(m,ci,'global-visual-clip') and DA.approved_live(m,ai,'global-visual-admission'),'current independent global visual clip/admission witness missing')
    hold(isinstance(live,list) and len(live)==1,'current exact independent actual decoded visual master proof missing')
    f=live[0];ev=f['evidence'];need(f['rule']=='TSGVM-01' and f['verdict']=='PASS' and ev['kind']=='measured' and ev['checker']==G.WORKER and ev['checker_version']==G.MASTER_RULE and (ev['artifact'],ev['version'],ev['fingerprint'],ev['sha256'])==(mi,mp['version'],mp['fp'],mp['sha256']),'foreign/unmeasured whole source decoder witness')
    return dict(**({'visual_profile':a['visual_profile']} if 'visual_profile' in a else {}),**({k:a[k] for k in ('origin','normalized','chapter_record','metric_work','chapter_scope_sha256','canonical_panels','credit_only_panels',*(['narration_timing','narration_clock_binding','original_narrator_clock_verified'] if 'narration_timing' in a else []))} if a.get('origin')=='canonical-chapter-panels' else {}),format=HUMAN_RULE,project=m.project,source_scope_sha256=master['source_scope_sha256'],source_event=master['source_event'],source=master['source'],reading=master['reading'],join_sha256=master['join_sha256'],source_work=master['source_work'],global_native_range=master['global_native_range'],global_samples=master['global_samples'],size=master['size'],cut_review_sha256=SEM.sha(master['cut_review']),admission=ap,clip=cp,master=mp,rate=o['fps'],frames_n=master['frames_n'],frames_sha256=master['frames_sha256'],decoded_witness_sha256=SEM.sha(live),units=units(a,master,ap,mp,cp),excluded_owners=SEM.owners(m,mi,policy.POLICY),authority='EXACT_ACTUAL_GLOBAL_VISUAL_REVIEW_WORK_ORDER_ONLY',approved=False,release=False)

def prior_defect(m,a,req):
    for v in m.d['verdicts']:
        if (v.get('artifact'),v.get('gate'),v.get('rule_version'),v.get('version'),v.get('fp'),v.get('verdict'))!=(a['id'],HUMAN,HUMAN_RULE,a['version'],a['fp'],'FAIL'):continue
        try:
            SEM.reviewer_allowed(m,req,v['by'],v['key_id'])
            if not m._signed(v,'reviewer',action='verdict',i=a['id'],gate=HUMAN,rule_version=HUMAN_RULE,finding='',decision='FAIL',evidence=v['evidence']):return v
        except (ValueError,KeyError,TypeError):continue
    return None

def consume(m,a,req):
    need(prior_defect(m,a,req) is None,'previous independent actual visual FAIL: changed source/film retake required')
    v=m.verdict(a['id'],HUMAN,HUMAN_RULE);hold(v is not None,'actual independent whole visual continuity review missing')
    SEM.reviewer_allowed(m,req,v['by'],v['key_id']);need(v['verdict'] in ('PASS','FAIL','NEEDS REVIEW') and not m._signed(v,'reviewer',action='verdict',i=a['id'],gate=HUMAN,rule_version=HUMAN_RULE,finding='',decision=v['verdict'],evidence=v['evidence']),'invalid exact current independent source visual review signature')
    rows=[x['observation'] for x in v['evidence']];E=SEM.validate_observations(req,rows);clean=lambda x:{k:y for k,y in x.items() if k!='finding'}
    need([clean(x) for x in v['evidence']]==E,'stale/foreign independent actual global visual review response')
    need(v['verdict']==('FAIL' if any(x['verdict']=='FAIL' for x in rows) else 'NEEDS REVIEW' if any(x['verdict']=='NEEDS REVIEW' for x in rows) else 'PASS'),'independent source visual verdict differs from complete observations')
    need(v['verdict']!='FAIL','independent actual global visual defect requires changed retake')
    hold(v['verdict']=='PASS','unresolved independent actual whole visual continuity review')
    return dict(**({'visual_profile':req['visual_profile']} if 'visual_profile' in req else {}),**({k:req[k] for k in ('origin','normalized','chapter_record','metric_work','chapter_scope_sha256','canonical_panels','credit_only_panels',*(['narration_timing','narration_clock_binding','original_narrator_clock_verified'] if 'narration_timing' in req else []))} if req.get('origin')=='canonical-chapter-panels' else {}),format=RULES,authority='CURRENT_INDEPENDENT_SOURCE_GLOBAL_VISUAL_REVIEW_ONLY',admission=req['admission'],clip=req['clip'],visual_master=req['master'],source=req['source'],reading=req['reading'],source_event=req['source_event'],source_scope_sha256=req['source_scope_sha256'],join_sha256=req['join_sha256'],source_work=req['source_work'],global_native_range=req['global_native_range'],global_samples=req['global_samples'],size=req['size'],cut_review_sha256=req['cut_review_sha256'],rate=[req['rate'],1],frames_n=req['frames_n'],frames_sha256=req['frames_sha256'],request_sha256=SEM.sha(req),review_sha256=SEM.sha(v),review_event=v['event'],reviewer=v['by'],reviewer_key_id=v['key_id'],unit_roster_sha256=SEM.sha(req['units']),reviewed_units=len(rows),actual_global_visual_reviewed=True,audio_verified=False,production_release=False)

def submit(c,m,rec,s,g,o,expected,rows,reviewer):
    """Explicit actual operator only; caller must already hold exact signed
    stage scope. Records observations on current master, never manufactures
    viewer attention or turns a prerecorded technical witness into approval."""
    need(isinstance(reviewer,SG.Signer),'explicit actual enrolled reviewer signer required')
    req=request(c,m,rec,s,g,o,recorded=True);need(req==expected,'stale exact global visual review work order')
    a=rec[req['master']['id']][1];SEM.reviewer_allowed(m,req,reviewer.principal,reviewer.id);need(prior_defect(m,a,req) is None,'unchanged actual visual defect requires retake')
    E=SEM.validate_observations(req,rows);v='FAIL' if any(x['verdict']=='FAIL' for x in rows) else 'NEEDS REVIEW' if any(x['verdict']=='NEEDS REVIEW' for x in rows) else 'PASS'
    snap=copy.deepcopy(m.d);stamp=SG.stamp(m.trust)
    with m._tx():
        need(m.d==snap and m.source_ok() and SG.stamp(m.trust)==stamp and request(c,m,rec,s,g,o,recorded=True)==req,'source/manifest/reviewer trust changed')
        m._record(a['id'],HUMAN,v,E,HUMAN_RULE,'manual-independent-global-visual-observation',reviewer)
        z=m.verdict(a['id'],HUMAN,HUMAN_RULE);need(not m._signed(z,'reviewer',action='verdict',i=a['id'],gate=HUMAN,rule_version=HUMAN_RULE,finding='',decision=v,evidence=z['evidence']),'actual independent reviewer signature refused')
    return dict(format=HUMAN_RULE,request_sha256=SEM.sha(req),master=req['master'],verdict=v,review_event=z['event'],machine_gate_approved=False,production_release=False)

def derive(c,m,rec,s,g,o):
    req=request(c,m,rec,s,g,o);return consume(m,rec[req['master']['id']][1],req)
def stage_metadata(m,root,project,s,g,output,declared,*,approved_media=False):
    need(approved_media is True,'explicit separate signed private visual review source read required');MA.active(MODE);MA.require(m,project,MODE,declared)
    folder=CW.attempt_folder(m,output);live,c,rec=TREE.selected_tree(m,root,project,s,g);d=derive(c,live,rec,s,g,declared);CW.snapshot_same(live,c,rec,s,g);b=W.canon(d)+b'\n';W.atomic_output(folder,{declared['path']:b});f=folder/declared['path']
    try:CW.snapshot_same(live,c,rec,s,g);need(f.read_bytes()==b,'actual independent global visual review metadata changed')
    except Exception:
        if f.is_file() and not f.is_symlink() and f.read_bytes()==b:f.unlink()
        raise
    from studio import scene_runtime_receipts as REC
    return REC.build(MODE,False,declared,b,rec,s,g)
def gate(c):
    a=c.m.d['artifacts'][c.id]
    def row(v,msg):return [dict(rule='TSGVR-01',verdict=v,entity=c.id,shot='all',unit='artifact',units=[c.id] if v=='PASS' else [],missing_units=[] if v=='PASS' else [c.id],observed=str(msg)[:300],expected='current actual independent complete whole visual playback/source continuity review',evidence=dict(kind='reviewed' if v=='PASS' else 'declared' if v=='NEEDS REVIEW' else 'measured',source='exact current actual decoded source/clip and independently enrolled reviewer observations',checker=WORKER,checker_version=RULES,artifact=c.id,version=a['version'],fingerprint=a['fp'],sha256=a['sha256']))]
    try:
        need(a['kind']==KIND and not a['draft'],'wrong actual visual review artifact');MA.active(MODE);o=RO.declared_output(c.project,c.id,KIND);need(o==declaration(c.id,o['fps']),'foreign whole review output');MA.require(c.m,c.project,MODE,o)
        m=Manifest(c.m.path,project=c.m.project,trust=c.m.trust);rec=PC.exact(m,c,c.id);s=PC.selected(a);g=PC.guarded(a);st,_=registered_scope(c.project,o,s,g,rec);rel=Path(a['path']);want=Path(o['path']);scoped=rel.parts==want.parts or (len(rel.parts)==len(want.parts)+3 and rel.parts[:2]==('.store',st['id']) and rel.parts[3:]==want.parts)
        need(rec[c.id][1]==a and scoped and not rel.is_absolute() and '..' not in rel.parts and rec[c.id][0]==m.root.resolve()/rel==Path(c.file).resolve(),'foreign whole visual review output path')
        d=derive(c,m,rec,s,g,o);need(c.file.read_bytes()==W.canon(d)+b'\n' and PC.exact(Manifest(m.path,project=m.project,trust=m.trust),c,c.id)==rec,'foreign/stale actual independent source visual review')
        return row('PASS','complete exact independently signed actual whole visual playback, cut and return observations; no mixed audio/release claim')
    except (PC.Hold,MA.Refused) as e:return row('NEEDS REVIEW',e)
    except (Exception,SystemExit) as e:return row('FAIL',e)
REGISTRY=[dict(id='TSGVR-01',family='source-global-visual-review',department='final',purpose='complete actual independent whole source visual/continuity/return review after exact independent decoded visual proof',applies_to=['studio'],inputs=[V.KIND,G.CLIP,G.MASTER],unit='artifact',tolerance='exact all source-visible frames and cut/return scope, distinct enrolled reviewer',tolerance_source='current source-locked actual decoded whole visual clip and independent reviewer observations',severity='blocking',checker=WORKER+':gate',controls=[],no_control_reason='actual enrolled independent whole visual evidence/reviewer unavailable',faults=['scene_global_visual_master:test_exact_two_source_clip_descriptor','scene_global_visual_review:test_review_scope_and_observation_faults'])]

def main(argv=None):
    """Actual manual work-order / submit entry point. Exact existing signed
    private stage grant required before reading any predecessor/clip hash.
    This CLI never invokes a codec, renders, reviews media automatically or
    grants release. Reviewer supplies observations after actual playback."""
    import argparse,json,sys
    from studio import production_launch as PL,run as RUN
    import gateset
    q=argparse.ArgumentParser(description=__doc__);sub=q.add_subparsers(dest='action',required=True)
    for cmd in ('request','submit'):
        p=sub.add_parser(cmd)
        for k in ('project','project-sha256','manifest','manifest-sha256','authorization','authorization-sha256','review-stage'):p.add_argument('--'+k,required=True)
        p.add_argument('--tools');p.add_argument('--tools-sha256')
        if cmd=='submit':
            for k in ('request','request-sha256','observations','observations-sha256','reviewer-principal','reviewer-key'):p.add_argument('--'+k,required=True)
    n=q.parse_args(argv)
    try:
        pp,raw=PL.pinned(n.project,n.project_sha256);P=PL.PC.strict(raw);mp,mraw=PL.pinned(n.manifest,n.manifest_sha256,pp.parent)
        doc=PL.PC.strict(PL.pinned(n.authorization,n.authorization_sha256,pp.parent)[1]);need((n.tools is None)==(n.tools_sha256 is None),'exact codec tools document and pin together required')
        tools=PL.PC.strict(PL.pinned(n.tools,n.tools_sha256,pp.parent)[1]) if n.tools is not None else None
        MA.ordinary_scene_graph_before_read(P,raw,doc,tools,RUN.coordinator_mode,RUN.MEDIA_MODES)
        m=Manifest(mp,project=P['name'],trust=SG.PINNED);hs=[st for st in P['stages'] if st.get('id')==n.review_stage and RUN.coordinator_mode(st)==MODE]
        need(len(hs)==1 and not hs[0].get('diagnostic') and len(hs[0]['makes'])==1 and pp.read_bytes()==raw and mp.read_bytes()==mraw,'exact current review stage/project/manifest required')
        st=hs[0];o=st['makes'][0]
        with MA.scope(doc,raw,tools,RUN.coordinator_mode,RUN.MEDIA_MODES,pp):
            with MA.stage_scope(m,P,MODE,o):
                live,c,rec=TREE.selected_tree(m,RUN.R,P,st['inputs'],[]);registered_scope(P,o,st['inputs'],[],rec)
                req=request(c,live,rec,st['inputs'],[],o,recorded=True)
                if n.action=='request':out=req
                else:
                    req0=PL.PC.strict(PL.pinned(n.request,n.request_sha256,pp.parent)[1]);obs=PL.PC.strict(PL.pinned(n.observations,n.observations_sha256,pp.parent)[1]);need(req==req0,'stale whole visual reviewer packet')
                    reviewer=SG.Signer(n.reviewer_key,n.reviewer_principal);out=submit(c,live,rec,st['inputs'],[],o,req0,obs,reviewer)
        print(json.dumps(out,indent=1));return 0
    except (Exception,SystemExit) as e:print(json.dumps(dict(status='BLOCKED',reason=str(e)[:300],production_release=False)));return 3
if __name__=='__main__':raise SystemExit(main())
