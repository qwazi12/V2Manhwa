"""All-rate current composed-frame face/hand evidence roster; no sample proxy."""
from finish import face_hand_proof as F,production_cels as PC,sound_master as SM
from grey3d.motion3_clock import MotionClock
from motion import worker as W
from narration import source_review as SR
KIND='face-hand-coverage';RULES=KIND+'-3';WORKER='finish/face_hand_coverage.py'
need=F.need;hold=F.hold

def direct(m,ids):
    A=m.d['artifacts'];g={}
    for i in ids:
        if A[i]['kind']!='code':g.setdefault(A[i]['kind'],[]).append(i)
    need(set(g)=={'motion','bloodshot-render-candidate',F.KIND} and len(g['motion'])==len(g['bloodshot-render-candidate'])==1 and g[F.KIND] and len(ids)==len(set(ids)) and all(not A[i]['draft'] for i in ids),'exact current actual candidate/motion and complete non-draft face-hand frame proofs')
    return g['motion'][0],g['bloodshot-render-candidate'][0],g[F.KIND]

def coverage(motion,candidate,proofs):
    C=MotionClock.from_motion(motion);rates=sorted(int(r) for r in candidate['rates']);need(rates and set(rates)<=set((24,48,60)) and set(candidate['rates'])==set(map(str,rates)),'wrong exact actual candidate delivery rates')
    want={}
    for r in rates:
        rows=candidate['rates'][str(r)];ticks=list(C.full_export(r));need(len(rows)==len(ticks),'incomplete actual native candidate rate')
        for n,(i,z) in enumerate(zip(ticks,rows)):
            need(z['n']==n and z['i']==i and type(z['shot']) is str,'wrong actual candidate shot/clock')
            want[r,n]=(z['shot'],i,z['image_sha256'],set(motion['samples'][i]['actors']))
    seen={}
    for row in proofs:
        d=row['doc'];q=d['clock'];r=tuple(q['fps']);need(len(r)==2 and r[1]==1 and type(r[0]) is int,'wrong frame proof fps')
        k=(r[0],q['frame']);need(k in want and k not in seen,'duplicate or foreign face-hand actual frame proof')
        shot,i,image,actors=want[k];need(q['shot']==shot and q['i']==i and d['image']['sha256']==image,'face-hand proof belongs to another actual picture/native tick')
        a=[z['actor'] for z in d['actors']];need(len(a)==len(set(a)) and set(a)==actors,'actual frame proof omits present actor or adds foreign identity')
        seen[k]=row['pin']
    hold(set(seen)==set(want),'incomplete actual all-rate face-hand frame roster: missing '+str(len(set(want)-set(seen))))
    return dict(rates=rates,required=len(want),covered=len(seen),proofs=[seen[k] for k in sorted(seen)],authority='EXACT_ALL_ACTUAL_VISIBLE_FACE_HAND_FRAME_EVIDENCE_ONLY_NO_HIDDEN_GAZE_OR_RELEASE_APPROVAL')

def authorized(c,declared=None):
    from studio import media_authority as MA
    from assets import historical_character_archive as HA
    try:
        MA.active(KIND)
        if declared is None:return HA.require_read_scope(c.m,c.project,c.id,WORKER,KIND)
        MA.require(c.m,c.project,KIND,declared);return declared
    except (MA.Refused,HA.Hold) as e:raise PC.Hold('exact signed actual frame coverage read scope absent') from e

def derive(c,m,rec,ids,guards):
    from render import raster_provenance as RPV
    mi,ci,ps=direct(m,ids);need(mi in m._upstream(ci),'foreign candidate/native pose coverage');PC.approved(c,m,[*ids,*guards]);docs=[RPV.jd(rec,i) for i in ps]
    for d in docs:need(d['format']==F.RULES and d['authority']=='ACTUAL_FRAME_FACE_HAND_GROUP_SCOPE_ONLY' and d['candidate']==SR.pin(m,ci) and d['inputs']['motion']==SR.pin(m,mi) and not d['production_release'],'foreign face-hand actual current proof')
    z=coverage(RPV.jd(rec,mi),RPV.jd(rec,ci),[dict(doc=d,pin=SR.pin(m,i)) for i,d in zip(ps,docs)])
    from finish import final_attachment_evidence as FA
    rows=[]
    for d in docs:
        x=F.check_attachment_packet(m,d['inputs']['frame']['id'],d)
        rows.append(x)
    from finish import final_feature_temporal as FT
    z['attachments']=FA.temporal(rows);z['held_face_hand']=FT.temporal(rows)
    return dict(format=RULES,candidate=SR.pin(m,ci),motion=SR.pin(m,mi),coverage=z,production_release=False)

def declaration(o):
    need(o==dict(id=o.get('id'),kind=KIND,path=KIND+'.json'),'exact whole face-hand coverage output');return o

def gate(c):
    from finish import performance_record as PR
    def row(v,msg,kind='measured'):
        r=PR.row(c,'FACE-HAND-COVER-01',v,msg,kind);r['evidence'].update(checker=WORKER,checker_version=RULES);return r
    try:
        a=c.m.d['artifacts'][c.id];need(a['kind']==KIND and not a['draft'],'exact current whole face-hand coverage')
        ids=PC.selected(a);direct(c.m,ids);authorized(c);rec=PC.exact(c.m,c,c.id);d=derive(c,c.m,rec,ids,PC.guarded(a))
        need(W.exact_json(SM.read(c.file,a['sha256']),'actual face-hand coverage')==d and PC.exact(c.m,c,c.id)==rec,'actual frame coverage differs from current real evidence')
        return [row('PASS',d['coverage']['authority'])]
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
    doc=derive(c,live,rec,selected,guards);CW.snapshot_same(live,c,rec,selected,guards);MA.active(KIND)
    q=MC.target(p,d);raw=RP.canonical(doc);MC.create_parent(p,q)
    with q.open('xb') as f:f.write(raw)
    MC.assert_only(p,q)
    return dict(format=RULES,mode=KIND,release=False,provider_authorized=False,selected=MC.selected_pins(rec,selected),guards=MC.selected_pins(rec,guards),output=dict(d,sha256=RP.sha(raw),bytes=len(raw)))
REGISTRY=[dict(id='FACE-HAND-COVER-01',family='face-hand',department='visual-qc',purpose='complete current actual per-frame visible face/whole hand evidence all requested delivery rates',applies_to=['studio'],checker=WORKER+':gate',inputs=['motion','bloodshot-render-candidate',F.KIND],unit='item',tolerance='no missing, duplicate, foreign or substituted actual frame or present actor',tolerance_source='actual current independent frame proofs and exact native clock',severity='blocking',controls=[],no_control_reason='actual independent frame and reviewer evidence not enrolled/acquired',faults=['f_face_hand_proof:test_exact_all_rate_coverage','f_final_feature_temporal:test_two_source_held_marks_nonshared_ticks'])]
