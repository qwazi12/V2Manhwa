"""Independent current semantic question roster. No model/codec invocation."""
from film import semantic_review_jobs as J
from world import state_gate as WG
from pathlib import Path
RULES='semantic-jobs-record-1'
KIND='semantic-review-job-set'
def need(x,msg):
    if not x:raise ValueError(msg)
def prepare(m,film_id,root,project,*,batch_frames=12):
    from gateset import Ctx
    a=m.d['artifacts'][film_id]
    need(a['kind']=='film','exact registered final-film parent required')
    rate=[z.get('fps') for st in project.get('stages',[]) for z in st.get('makes',[]) if z['id']==film_id]
    need(len(rate)==1 and rate[0] in (24,48,60),'exact declared film export rate required')
    return J.compile_live(Ctx(root,project,m.file(film_id),m=m,id=film_id),rate[0],batch_frames=batch_frames)
def gate(c):
    def row(rule,v,msg,kind):
        a=c.m.d['artifacts'][c.id]
        return dict(rule=rule,verdict=v,entity=c.id,shot='all',frames=None,unit='item',units=[c.id] if v=='PASS' else [],missing_units=[] if v=='PASS' else [c.id],observed=str(msg)[:300],expected='current decoded film review work roster; never semantic approval/provider dispatch',evidence=dict(kind=kind,source='registered selected film + independent current decoder and per-frame native scope',checker='film/semantic_jobs_record.py',checker_version=RULES,artifact=c.id,version=a['version'],fingerprint=a['fp'],sha256=a['sha256']))
    try:
        a=c.m.d['artifacts'][c.id];A=c.m.d['artifacts']
        if any(A.get(p['id'],{}).get('kind')=='film' and Path(A[p['id']]['path']).suffix.lower() in ('.mov','.mp4') for p in a['parents']):
            from studio import media_authority as MA
            try:MA.active(KIND)
            except Exception:return [row('SJR-01','NEEDS REVIEW','private actual film review requires signed media stage scope','declared')]
        m,S=WG.snapshot(c);a=S[c.id][0];need(a['kind']==KIND and a.get('draft') is True,'review roster must be a draft')

        ids=[r['id'] for r in a['parents'] if S[r['id']][0]['kind']!='code']
        need(len(ids)==1 and S[ids[0]][0]['kind']=='film','one exact selected film, never guard-only')
        d=WG.read(c.file);want=prepare(m,ids[0],c.root,c.project,batch_frames=d['batch_frames'])
        need(J.canon(d)==J.canon(want),'semantic review roster differs from current independent live replay')
        need(WG.snapshot(c)[1]==S,'semantic scope changed during replay')
        if want['status']!='CURRENT_DECODED_PIXELS_REVIEW_PENDING':
            return [row('SJR-01','NEEDS REVIEW','expected scope only; exact current decoded film witness absent','declared')]
        return [row('SJR-01','PASS','current complete independent technical decoded film witness and question roster reproduced','measured'),row('SJR-02','NEEDS REVIEW','actual semantic visual response and reviewer authority separate; no provider dispatch','declared')]
    except (Exception,SystemExit) as e:return [row('SJR-01','FAIL',e,'measured')]
REGISTRY=[dict(id=i,family='semantic-jobs-record',purpose=p,applies_to=['studio'],inputs=['film','semantic-review-jobs-1'],unit='item',tolerance='exact independent decoder witness and selected current film review scope',tolerance_source='current registered frame/part/cut and decoded identity',department='visual-qc',severity='blocking',checker='film/semantic_jobs_record.py:gate',controls=[],no_control_reason='actual decoded film and reviewer unavailable under code-only owner hold',faults=['semantic_jobs_record:test_no_film_or_guard_only','semantic_jobs_record:test_current_missing_witness_stays_hold']) for i,p in [('SJR-01','current exact technical decode scope only'),('SJR-02','actual semantic review still required')]]

# Queue acceptance is a separate current independent reviewer action, not a
# visual PASS or an external/model dispatch. No source is sent by this module.
WORKER='film/semantic_jobs_record.py'
PATH='semantic-review-jobs.json'
ACK='semantic-review-queue-ack'
ACK_RULE='semantic-review-queue-ack-1'
DISPATCH_RULE='semantic-review-dispatch-1'

def declaration(output_id,fps):
    need(isinstance(output_id,str) and output_id and type(fps) is int and fps in (24,48,60),'exact output id/rate')
    return dict(id=output_id,kind=KIND,path=f'semantic-review-{fps}.json',fps=fps)

def acknowledgment(d):
    """Unsigned exact assignment acknowledgment template; no media authority."""
    need(d.get('status')=='CURRENT_DECODED_PIXELS_REVIEW_PENDING' and d.get('authority')=='LIVE_TECHNICAL_WITNESS_ONLY','current independent decoded-film witness required')
    jobs=[j['id'] for j in d['jobs']];shots=[x['id'] for x in d['whole_shot_review']]
    need(bool(jobs) and bool(shots) and len(set(jobs))==len(jobs) and len(set(shots))==len(shots),'complete unique reviewer scope required')
    need(J.hex64(d['scope_id']) and J.hex64(d['final_witness_sha256']),'missing current exact review scope')
    return [dict(rule=ACK,verdict='PASS',observed='Independent reviewer acknowledges this exact private queue; no visual judgment or release is implied.',scope_id=d['scope_id'],final_witness_sha256=d['final_witness_sha256'],jobs=jobs,whole_shot_units=shots)]

def dispatch(c):
    """Validate an actual current signed independent review-queue ACK.
    Nothing is delivered externally, signed, generated or released here."""
    from studio import media_authority as MA
    from studio.art_terminal_verifier import signed
    a=c.m.d['artifacts'][c.id]
    def row(v,why,kind):
        return dict(rule='SJR-03',verdict=v,shot='all',entity=c.id,unit='record',units=[c.id] if v=='PASS' else [],missing_units=[] if v=='PASS' else [c.id],observed=why[:300],expected='exact current independent reviewer acknowledgment of complete private film-review queue, not visual approval',evidence=dict(kind=kind,source='registered decoder witness and signed reviewer acknowledgment',checker=WORKER,checker_version=DISPATCH_RULE,artifact=c.id,version=a['version'],fingerprint=a['fp'],sha256=a['sha256']))
    try:
        MA.active(KIND)
        rows=gate(c)
        if not rows or rows[0]['verdict']!='PASS':return [row('NEEDS REVIEW','no current independently decoded review roster','declared')]
        d=WG.read(c.file);want=acknowledgment(d)
        try:v=signed(c.m,a,ACK,ACK_RULE,'reviewer')
        except Exception:return [row('NEEDS REVIEW','no current independently signed private queue acknowledgment','declared')]
        need(v['evidence']==want,'reviewer acknowledgment differs from the exact current queue roster')
        return [row('PASS','exact current reviewer queue acknowledgment; semantic findings and owner playback still independently owed','measured')]
    except Exception as e:return [row('FAIL' if 'acknowledgment differs' in str(e) else 'NEEDS REVIEW',str(e),'declared')]

def stage(m,root,project,selected,guards,output,declared,*,approved_media=False):
    from studio import media_authority as MA
    from finish import production_cel_worker as CW,production_cels as PC
    from film import mux_coordinator as MC
    MA.active(KIND);need(approved_media is True,'code-only hold')
    need(declared==declaration(declared.get('id'),declared.get('fps')),'exact review roster declaration')
    hits=[s for s in project['stages'] if s.get('makes')==[declared]]
    need(len(hits)==1 and hits[0].get('diagnostic') is True,'review job must remain diagnostic')
    p=CW.attempt_folder(m,output);live,c,rec=CW.selected_tree(m,root,project,selected,guards)
    ids=[i for i in selected if rec[i][1]['kind']!='code']
    need(len(ids)==1 and rec[ids[0]][1]['kind']=='film','exact selected final film needed')
    d=prepare(live,ids[0],root,project);need(d['authority']=='LIVE_TECHNICAL_WITNESS_ONLY' and d['rate']==declared['fps'],'current independent actual decoded source or rate missing')
    # Film semantic/playback approval is deliberately still owed; do not call
    # generic approved() on the film itself and thereby create a review cycle.
    again,_,now=CW.selected_tree(live,root,project,selected,guards)
    need(now==rec and again.source_ok() and J.canon(prepare(again,ids[0],root,project))==J.canon(d),'film/source or live decoded witness changed during roster creation')
    MA.active(KIND)
    out=MC.target(p,declared);raw=J.canon(d)+b'\n'
    with out.open('xb') as f:f.write(raw)
    MC.assert_only(p,out)
    return dict(format=RULES,mode=KIND,release=False,provider_authorized=False,selected=MC.selected_pins(rec,selected),guards=MC.selected_pins(rec,guards),output=dict(declared,sha256=J.sha(raw),bytes=len(raw)))

REGISTRY.append(dict(id='SJR-03',family='semantic-jobs-record',purpose='independent current reviewer acknowledges exact private review queue; no semantic or release approval',applies_to=['studio'],inputs=['film',KIND],unit='record',tolerance='exact job/shot and decoded witness identity; reviewer role',tolerance_source='actual current registered film review roster',department='visual-qc',severity='blocking',checker=WORKER+':dispatch',controls=[],no_control_reason='no enrolled actual reviewer or live decoded media under current owner hold',faults=['semantic_jobs_record:test_queue_ack_scope','semantic_jobs_record:test_no_media_stage_authority']))
