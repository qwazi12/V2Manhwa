"""Independent, scoped review of actual native cel art, not painter labels.

Numeric guides can prove registration and obvious empty/detached raster errors.
They do not prove anatomical identity, correct drawn fingers, joins or style.
A reviewer must see the exact current pixels, source design and expected pose.
No acquisition, rendering, provider invocation, media creation or signature here.
"""
import sys,hashlib
import cv2,numpy as np
from pathlib import Path
ROOT=Path(__file__).resolve().parent.parent
sys.path[:0]=[str(ROOT),str(ROOT/'studio'),str(ROOT/'finish')]
from finish import cel_on_record as CEL,cel_geometry_qc as CQ,cel_join_qc as CJ
from assets import pack_gate as PG
from manifest import Manifest

RULES='cel-visual-review-5'
PART_CHECKS=('actor-identity','side-orientation','anatomy-shape','joint-seam',
             'design-material-colour','pose-registration','occlusion-silhouette')
HAND_EXTRA=('finger-count-and-side','thumb-opposition','grip-contact')
class Bad(ValueError):pass
def need(ok,msg):
    if not ok:raise Bad(msg)
def job_for(a,jobset):
    """Derive the candidate's unique exact native unit from registered scope."""
    draws=a.get('draws') or {}; frames=a.get('frames')
    need(set(draws) in ({'actor','side','part'},{'actor','side','part','item'}),
         'candidate missing exact registered actor/side/part scope')
    need(type(frames) is list and len(frames)==2 and all(type(x) is int for x in frames)
         and frames[0]>=0 and frames[1]==frames[0]+1,'candidate needs exact native one-tick range')
    need(jobset.get('format')==CEL.JOBS,'wrong native job set')
    candidates=[j for j in jobset.get('jobs',[]) if all(draws[k]==j.get(k) for k in ('actor','side','part'))
                and a.get('shot')==j.get('shot') and j.get('i')==frames[0]]
    need(len(candidates)==1,'candidate does not identify exactly one independently derived native job')
    j=candidates[0]
    need('item' not in draws or draws['item']==j['id'],'explicit job identity mismatches scope')
    return j

def unit_scope(j,a,measure):
    need(measure['visible_pixels']>=0 and isinstance(measure['decoded_bgra_sha256'],str)
         and len(measure['decoded_bgra_sha256'])==64,'actual decoded raster evidence missing')
    if j['disposition']=='TRANSPARENT_ONLY':
        need(measure['visible_pixels']==0,'paint exists on declared absent/out part')
        return []
    if j['state'] in ('visible','partial'):need(measure['visible_pixels']>0,'expected visible part has no paint')
    # Even an occluded part can require independent review against the
    # adjoining actor/prop layer; transparency alone does not prove occlusion.
    checks=list(PART_CHECKS)
    part=j['part'].lower()
    if any(w in part for w in ('hand','thumb','index','middle','ring','little','finger','pinky','palm')):
        checks.extend(HAND_EXTRA)
    if any(w in part for w in ('foot','toe','ankle','shin','shoe')):
        checks.append('foot-contact-and-attachment')
    if any(w in part for w in ('head','neck','face','eye','jaw')):
        checks.append('face-expression-and-head-neck-attachment')
    perf=j.get('source_performance')
    if perf is not None:
        # The independent reviewer receives actual exact source meanings and
        # source-art reference pins, not merely an opaque job fingerprint.
        from finish import cel_performance_binding as CB
        need(perf['role']==CB.roles(j['part']) and perf['plan_actor']==j['actor'] and perf['body_drawn_i']==j['drawn_i'],'foreign semantic part review scope')
        if perf['role']=='head':checks.extend(('source-expression-and-eyes','source-look-direction-and-transition','approved-directional-source-view'))
        else:checks.extend(('source-side-specific-hand-pose','source-hand-target-contact'))
    descriptor={k:j[k] for k in ('id','actor','side','part','shot','i','drawn_i','drawing','state','geometry','camera','expected','design','part_art','material','source_views_sha256','uses')}
    if perf is not None:descriptor['source_performance']=perf
    appearance=j.get('source_appearance')
    if appearance is not None:
        from finish import cel_appearance as AP
        need(appearance.get('format')==AP.FORMAT and appearance.get('actor')==j['actor'] and appearance.get('pack')==j['design'] and appearance.get('part',{}).get('id')==j['part'] and appearance['part']['side']==j['side'] and appearance['part']['art']==j['part_art'] and appearance['part']['material']['palette_key']==j['material'],'foreign native appearance review scope')
        descriptor['source_appearance']=appearance
        checks.append('active-costume-and-source-palette-fidelity')
        if j['part'] in ('head','neck'):checks.append('active-hair-presence-and-source-attachment')
    descriptor.update(candidate={'id':a['id'],'version':a['version'],'fp':a['fp'],'sha256':a['sha256']},
                      decoded=measure)
    return [dict(unit=f"{j['id']}/{check}",check=check,scope_sha256=CEL.digest(dict(check=check,scope=descriptor)),
                 exact=descriptor) for check in checks]

def finding(c,rule,v,msg,unit,kind='declared',scope=None):
    a=c.m.d['artifacts'][c.id] if c.m else {}
    row=dict(rule=rule,verdict=v,entity=c.id,shot=a.get('shot') or 'all',frames=a.get('frames'),
        unit='native-cel-visual',unit_id=unit,units=[unit] if kind in ('measured','proxy') and v!='FAIL' else [],
        missing_units=[] if kind in ('measured','proxy') and v!='FAIL' else [unit], observed=msg,
        expected='independent exact current source/art/pose/part visual evidence',
        evidence=dict(kind=kind,source='actual registered raster bytes and independently rederived native job scope',
                      artifact=c.id,version=a.get('version'),fingerprint=a.get('fp'),sha256=a.get('sha256'),
                      checker='finish/cel_visual_review.py',checker_version=RULES))
    if scope is not None:row.update(visual_scope_sha256=scope['scope_sha256'],visual_scope=scope['exact'])
    return row

def alpha_current(path,job,measured):
    """Read the actual registered raster without producing another image.
    Match exact decoded bytes to the independent technical measurement.
    """
    raw=CEL.RD.steady(path);W,H=job['canvas']
    a=cv2.imdecode(np.frombuffer(raw,np.uint8),cv2.IMREAD_UNCHANGED)
    need(a is not None and a.dtype==np.uint8 and a.shape==(H,W,4),'decoded candidate RGBA changed')
    need(hashlib.sha256(a.tobytes()).hexdigest()==measured['decoded_bgra_sha256'],
         'decoded raster differs from independent measured bytes')
    return a[:,:,3]

def quantified(c,j,a,measure):
    # No production calibration is supplied here. Only complete detachment,
    # missing/unexpected paint are measurable hard failures. Other extent,
    # stretch, gap and offset observations remain explicit review.
    result=CQ.measure(j,a)
    out=[]
    for r in result['findings']:
        kind='measured' if r['verdict'] in ('PASS','FAIL') else 'proxy'
        details=dict(scope=result['scope_sha256'],metrics=result['metrics'],finding=r,
                     actual_decoded=measure['decoded_bgra_sha256'])
        unit=j['id']+'/'+r['rule']
        row=finding(c,'CELV-04',r['verdict'],r['observed'],unit,kind,
                    dict(scope_sha256=CEL.digest(details),exact=details))
        out.append(row)
    return out

def candidate(c):
    try:
        m=Manifest(c.m.path,project=c.m.project,trust=c.m.trust)
        rec=PG._closure(m,c.id,PG._declared(c));p,a=rec[c.id]
        need(a['kind']=='cel-candidate' and p==Path(c.file).resolve(),'wrong candidate artifact')
        jid=CEL.one(a,rec,'cel-job-set')
        from gateset import Ctx
        jobset=CEL.read(rec[jid][0])
        need(CEL.same(jobset,CEL.make_jobs(Ctx(c.root,c.project,rec[jid][0],m=m,id=jid))),
             'candidate job set differs from independently rederived current source')
        j=job_for(a,jobset)
        noncode={r['id'] for r in a['parents'] if rec[r['id']][1]['kind']!='code'}
        need(noncode=={jid,j['painter_model']['id']},'candidate has unknown or missing exact job/model parents')
        need(CEL.pin(rec[j['painter_model']['id']][1])==j['painter_model'],'candidate painter model pin stale')
        measure=CEL.measure_cel(p,j)
        scope=unit_scope(j,a,measure)
        quantitative=quantified(c,j,alpha_current(p,j,measure),measure)
        need(PG._closure(Manifest(m.path,project=m.project,trust=m.trust),c.id,PG._declared(c))==rec,'candidate or source changed during inspection')
        out=[finding(c,'CELV-01','PASS','actual registered RGBA and independent exact work-order scope measured',j['id'],'measured')]
        if not scope:return out+[finding(c,'CELV-02','PASS','exact declared absent/out cel has zero decoded alpha pixels',j['id']+'/transparent','measured')]+quantitative
        for q in scope:
            out.append(finding(c,'CELV-02','NEEDS REVIEW',q['check']+' must be independently judged on these exact decoded pixels, source parts and guide',q['unit'],'proxy',q))
        return out+quantitative
    except (Bad,ValueError,KeyError,TypeError,IndexError,AttributeError,OSError,SystemExit) as e:
        return [finding(c,'CELV-00','FAIL',str(e)[:300],c.id,'measured')]

MAX_JOIN_FINDINGS=150000

def joins_from_current(c,rows):
    """Actual pre-composite join checks from independently current canonical
    skeleton/pose/layer roster, not a renderer's coincident screen labels.
    A job set must be bounded; large work is partitioned, not silently sampled.
    """
    m,rec,a=CEL.parent_scope(c,'cel-return-set')
    jid=CEL.one(a,rec,'cel-job-set');jobset=CEL.read(rec[jid][0])
    def bytes_for(ref):
        p,v=rec[ref['id']];need(CEL.pin(v)==ref,'stale exact source pin in cel jobset')
        return CEL.RD.steady(p)
    I=jobset['inputs'];sk={}
    for who,ref in jobset['packs'].items():
        p,v=rec[ref['id']];need(CEL.pin(v)==ref,'stale exact actor pack')
        sid=CEL.one(v,rec,'skeleton');sk[who]=CEL.RD.steady(rec[sid][0])
    prep=CJ.prepare(jobset,bytes_for(I['motion']),bytes_for(I['camera']),bytes_for(I['plan']),sk)
    by={r['job']:r for r in rows};jobs={j['id']:j for j in jobset['jobs']}
    need(len(by)==len(rows) and set(by)==set(jobs),'missing or duplicate actual raster roster')
    def alpha(jid):
        r=by.get(jid)
        if r is None:return None
        ref=r['cel'];p,v=rec[ref['id']];need(CEL.pin(v)==ref,'candidate changed before join audit')
        return alpha_current(p,jobs[jid],r['measurements'])
    groups={};frame_count=join_count=measured_count=0;out=[]
    # Per native sample/raster set only once, with all exact rate uses in scope.
    for (r,s,t),group in prep['frames'].items():
        key=(s,t,tuple(sorted(j['id'] for j in group.values())))
        groups.setdefault(key,[]).append(r)
    for (shot,i,_),rates in sorted(groups.items()):
        rates=sorted(rates,key=int);rate=rates[0];frame_count+=1
        A=CJ.audit_frame(prep,shot,i,alpha,rate=rate);join_count+=A['required_join_count'];measured_count+=A['measured_join_count']
        if join_count>MAX_JOIN_FINDINGS:
            return out+[finding(c,'CELV-05','NEEDS REVIEW','join audit exceeds bounded unit budget; partition native work into exact nonoverlapping scopes, no partial coverage approved',c.id+'/budget')]
        for q in A['findings']:
            exact=q.get('exact') or {};unit=f"{shot}/{i}/{','.join(rates)}/{q['entity']}"
            # No visual seam is owed for two independently measured transparent
            # out/absent parts. All ambiguous visibility/connector cases stay held.
            ids=exact.get('jobs') or []
            invisible=bool(len(ids)==2 and all(jobs[j]['disposition']=='TRANSPARENT_ONLY'
                         and by[j]['measurements']['visible_pixels']==0 for j in ids))
            v=q['verdict'];kind='measured' if v=='FAIL' else 'proxy' if q.get('metrics') else 'declared'
            if invisible and v!='FAIL':v='PASS';kind='measured'
            d=dict(native_tick=i,shot=shot,rates=sorted(rates),join=q,jobset=prep['jobset_digest'],invisible=invisible)
            f=finding(c,'CELV-05',v,'two exact absent/out layers are empty' if invisible and v=='PASS' else q['observed'],
                      unit,kind,dict(scope_sha256=CEL.digest(d),exact=d))
            out.append(f)
        if not A['coverage_complete']:
            out.append(finding(c,'CELV-05','FAIL','incomplete exact canonical join raster roster',f'{shot}/{i}/coverage','measured'))
    need(groups and join_count>0,'no actual required canonical joins derived')
    CEL.unchanged(c,m,rec)
    out.append(finding(c,'CELV-06','PASS',f'{frame_count} exact unique native frame groups, {join_count} required joins, {measured_count} measured joins; scoped unresolved evidence separately held',c.id+'/roster','measured'))
    return out

def return_set(c):
    try:
        rows,missing=CEL.inspect_returns(c)
        if missing:return [finding(c,'CELV-03','NEEDS REVIEW','required candidate raster jobs missing: '+str(len(missing)),i) for i in missing]
        need(rows,'no returned cels')
        joined=joins_from_current(c,rows)
        from gateset import witness_rows
        from policy import POLICY
        M=Manifest(c.m.path,project=c.m.project,trust=c.m.trust)
        rv=POLICY['gates']['cel-candidate']['visual-art']
        need(rv==RULES,'candidate visual rule version differs from set')
        open_jobs=[]
        for r in rows:
            ref=r['cel'];i=ref['id'];a=M.d['artifacts'][i]
            need(CEL.pin(a)==ref,'candidate modified during return set validation')
            live=witness_rows(M,i,a['version'],a['fp'],'visual-art',rv)
            if (not live or any(x['verdict']=='FAIL' for x in live)
                or M.findings(i,'visual-art',rule_version=rv)
                or not any(x['rule']=='CELV-01' and x['verdict']=='PASS' for x in live)):
                open_jobs.append(r['job'])
        if open_jobs:return joined+[finding(c,'CELV-03','NEEDS REVIEW','exact current candidate visual evidence or signed scopes not yet complete',i) for i in open_jobs]
        return joined+[finding(c,'CELV-03','PASS','exact current scoped raster review complete for each returned native job',r['job'],'measured') for r in rows]
    except (Bad,ValueError,KeyError,TypeError,IndexError,AttributeError,OSError,SystemExit) as e:
        return [finding(c,'CELV-00','FAIL',str(e)[:300],c.id,'measured')]

REGISTRY=[
 dict(id='CELV-00',family='art-visual',purpose='invalid registered raster or current work-order scope fails',applies_to=['asset','character'],inputs=['cel-candidate','cel-job-set'],unit='native-cel-visual',tolerance='exact',tolerance_source='registered native work order',department='drawing',severity='blocking',controls=['cel_visual_review:test_native_scope'],faults=['cel_visual_review:test_wrong_scope'],checker='finish/cel_visual_review.py:candidate'),
 dict(id='CELV-01',family='art-visual',purpose='exact current raster and native job technical coverage',applies_to=['asset','character'],inputs=['cel-candidate','cel-job-set'],unit='native-cel-visual',tolerance='exact',tolerance_source='registered native work order and decoded raster',department='drawing',severity='blocking',controls=['cel_visual_review:test_native_scope'],faults=['cel_visual_review:test_wrong_scope'],checker='finish/cel_visual_review.py:candidate'),
 dict(id='CELV-02',family='art-visual',purpose='individual independent visual review of every part/side/anatomy/join, source/material and guide scope',applies_to=['asset','character','body-part'],inputs=['cel-candidate','cel-job-set','asset-pack'],unit='native-cel-visual',tolerance='exact',tolerance_source='current approved source and actual raster',department='drawing',severity='blocking',controls=['cel_visual_review:test_scope_per_part'],faults=['cel_visual_review:test_missing_or_unexpected_paint'],checker='finish/cel_visual_review.py:candidate'),
 dict(id='CELV-04',family='art-visual',purpose='quantitative independent alpha geometry evidence, hard detached or missing paint and scoped uncertain stretch/connector/extent',applies_to=['asset','body-part'],inputs=['cel-candidate','cel-job-set'],unit='native-cel-visual',tolerance='exact measurable presence; uncalibrated shape proxy',tolerance_source='independent pose projection and actual decoded alpha',department='drawing',severity='blocking',controls=['cel_geometry_qc:test_two_unrelated_geometry_controls'],faults=['cel_geometry_qc:test_stretch_30_percent_and_offset'],checker='finish/cel_visual_review.py:quantified'),
 dict(id='CELV-05',family='art-visual',purpose='independent canonical shared-joint connector review and gross detached bridge failure',applies_to=['body-part','frame'],inputs=['cel-return-set','cel-candidate','asset-pack','skeleton','picture-plan'],unit='native-cel-visual',tolerance='exact registered native adjacency/geometry and measured alpha',tolerance_source='canonical skeleton and actual local visible bridge',department='drawing',severity='blocking',controls=['cel_join_qc:test_real_two_canonical_rig_topologies'],faults=['cel_join_qc:test_detached_ankle_and_neck'],checker='finish/cel_visual_review.py:joins_from_current'),
 dict(id='CELV-06',family='art-visual',purpose='exact complete native canonical join roster and explicit measured/unmeasured coverage',applies_to=['body-part','frame'],inputs=['cel-return-set','cel-candidate','asset-pack','skeleton','picture-plan'],unit='native-cel-visual',tolerance='exact',tolerance_source='canonical frame job roster',department='drawing',severity='blocking',controls=['cel_join_qc:test_real_two_canonical_rig_topologies'],faults=['cel_join_qc:test_missing_and_wrong_identity'],checker='finish/cel_visual_review.py:joins_from_current'),
 dict(id='CELV-03',family='art-visual',purpose='every returned native job must have exact current independent visual evidence',applies_to=['asset','character','body-part'],inputs=['cel-return-set','cel-candidate'],unit='native-cel-visual',tolerance='exact',tolerance_source='live candidate gates and current signed reviews',department='drawing',severity='blocking',controls=['cel_visual_review:test_native_scope'],faults=['cel_visual_review:test_wrong_scope'],checker='finish/cel_visual_review.py:return_set')]
