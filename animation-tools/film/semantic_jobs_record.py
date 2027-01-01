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
