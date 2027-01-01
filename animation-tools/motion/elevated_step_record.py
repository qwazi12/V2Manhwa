"""Independent registered source/elevated-step native contact and wrench proof.

No new actor pose solving, no source approval. The exact published native
motion's FK, solid geometry, contacts and force capacity are remeasured from
live direct data parents; the stored producer witness is only compared last.
"""
import argparse,sys,tempfile
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:sys.path.insert(0,str(ROOT))
from motion import elevated_step as ES,worker as W,stage as ST,solve as SOL
from world import state_gate as WG
from gates import temporal as T,support as S,grasp as G
KIND='elevated-step-proof';FORMAT='elevated-step-proof-1';RULES='elevated-step-record-4'
def need(x,msg):
    if not x:raise ValueError(msg)
def pin(i,E):
    a=E[i];return dict(id=i,kind=a['kind'],version=a['version'],fp=a['fingerprint'],sha256=a['sha256'])
def one(E,kind,fmt=None):
    I=[i for i,r in E.items() if r['kind']==kind];need(len(I)==1,'exact one selected '+kind+' required');i=I[0];d,b=W.read_json(E,i,{kind});need(fmt is None or d.get('format')==fmt,'wrong format '+kind);return i,d,b
def parents(E,child,ids):
    for i in ids:need(any(W.ref_matches(q,i,E) for q in E[child]['parents']),'missing exact direct data parent '+i+' of '+child)
def build(E,*,diagnostic=False):
    need(diagnostic is True,'native elevated step proof is diagnostic only')
    W.registered_code(E,ROOT/'motion/elevated_step_record.py',ROOT/'motion/elevated_step.py',ROOT/'motion/stage.py',ROOT/'motion/solve.py',ROOT/'world/contact_wrench.py',ROOT/'gates/support.py',ROOT/'gates/temporal.py')
    pi,p,praw=one(E,'plan-2','plan-2');li,L,lraw=one(E,'metric-layout',W.LAYOUT);si,stage,sraw=one(E,'stage','stage-1');mi,m,mraw=one(E,'motion','motion-3')
    _,_,layout=W.plan_and_layout(E,pi,li,True);need(E[si]['draft'] is True and E[mi]['draft'] is True,'elevated step source stage/motion remain draft')
    exact_stage=ST.from_plan(p,layout);need(not ST.problems(exact_stage) and W.canon(stage)==W.canon(exact_stage),'published native stage differs from exact source/metric stage')
    requests=[r for r in stage['requests'] if r['verb']=='elevated_step'];need(requests,'no source elevated step obligation')
    parents(E,si,[pi,li]);need(m['parents']['stage']==SOL.stage_sha(stage),'published movement stage fingerprint differs')
    model=[i for i,a in E.items() if a['kind']=='data' and Path(a['path'])==W.MODEL.resolve()];need(len(model)==1,'exact shipped anatomical model direct input required');model=model[0]
    keys={}
    roster={x['id']:x for x in stage['people']};need(set(roster)==set(m['skeletons']),'actual motion cast differs')
    for who,r in roster.items():
        key=r['skeleton'];s=m['skeletons'][who];hits=[i for i,v in E.items() if v['kind']=='skeleton' and v['sha256']==s['sha256']]
        need(len(hits)==1 and s['path']==Path(E[hits[0]]['path']).name,'missing exact selected rig for '+who)
        if key in keys:need(keys[key]==hits[0],'aliased source rig')
        keys[key]=hits[0]
    sk=W.skeleton_inputs(E,keys,layout,True);parents(E,mi,[pi,li,si,model,*keys.values()])
    used={pi,li,si,mi,model,*keys.values()};need(all(i in used or e['kind'] in ('code','report') for i,e in E.items()),'foreign selected data role in proof')
    surfaces={s['id']:s for s in m['surfaces']};objects={o['id']:o for o in m['objects']};expected={s['id']:s for s in stage['surfaces']};static={o['id']:o for o in stage['objects']}
    for r in requests:
        c=r['params']['elevated_step'];extra=ES.prism(stage,c);top=expected[c['destination_surface']];old=expected[c['source_surface']];opp=expected[c.get('other_surface',c['source_surface'])];base=expected[c.get('base_surface',c['source_surface'])]
        expectedfaces=[top,old,opp,base,*extra]
        for q in expectedfaces:need(surfaces.get(q['id'])==q,'published step solid or finite source support differs: '+q['id'])
        need({s['id'] for s in surfaces.values() if s['object']==top['object']}=={s['id'] for s in [top,*extra] if s['object']==top['object']},'extra/missing physical upper solid boundary')
        if c['format']==ES.FORMAT4 and c['previous_action'] is None:need({s['id'] for s in surfaces.values() if s['object']==old['object']}=={s['id'] for s in [old,*extra] if s['object']==old['object']},'extra/missing initial descent solid boundary')
        for q in (top,old,opp,base):
            o=static[q['object']];need(objects.get(o['id'])==dict(id=o['id'],static=True,transforms=[dict(p=o['p'],q=o['q'])]),'published support transform differs')
    with tempfile.TemporaryDirectory(prefix='native-elevated-record-') as td:
        root=Path(td)
        for key,(rid,d,b) in sk.items():
            dst=root/Path(E[rid]['path']).name;need(not dst.exists() or dst.read_bytes()==b,'rig basename collision');dst.write_bytes(b)
        obs=T.Motion(m,root);K=S.Contacts(obs)
        from numpy import asarray,mean,linalg,max as npmax
        rows={}
        for req in requests:
            r=req['params']['elevated_step'];who=r['actor'];side=r['foot'];other='R' if side=='L' else 'L';land=req['phases']['swing'][1]
            need(m['skeletons'][who]['sha256']==r['rig_sha256'],'source step calibration not tied to actual rig')
            u=next(x for x in K.good if x.id==r['destination_surface']);need(u.object in K.solids,'actual finite solid boundary not validated')
            required=((side,r['destination_surface'],land),(other,r.get('other_surface',r['source_surface']),req['i'][0]))
            if r['format']==ES.FORMAT4:
                ES.descent_contacts(stage,req,m);required=required[:1]
            for hand,sid,first in required:
                matches=[c for c,a,b in S.ground_claims(obs) if a.get('actor')==who and a.get('patch')==hand+'sole' and c.get('mode')=='plant' and b.get('surface')==sid and c['i']['hold'][0]<=first and c['i']['hold'][1]>=req['i'][1]]
                need(len(matches)==1,'actual required upper/lower planted contact absent')
                if hand==side:need(matches[0]['i']['hold'][0]==land,'upper contact does not begin on exact source land')
                pts=obs.place(who,obs.patch(who,hand+'sole'),obs.patch(who,hand+'sole')['points'])
                sl=pts[first:req['i'][1]+1];need(float(npmax(linalg.norm(sl-sl[0],axis=2)))<=S.DRIFT[0],'actual planted material sole drifts')
            if r['format'] in ES.SEQUENCED:
                lift=req['phases']['swing'][0];heel=r.get('heel_roll');end=heel['start_i'] if heel else lift;old=[c for c,a,b in S.ground_claims(obs) if a.get('actor')==who and a.get('patch')==side+'sole' and b.get('surface')==r['source_surface'] and c.get('mode')=='plant' and c['i']['hold'][0]<=req['i'][0] and c['i']['hold'][1]==end]
                need(len(old)==1,'actual pre-swing source foot contact absent or cut')
                if heel:
                    toe=[c for c,a,b in S.ground_claims(obs) if a.get('actor')==who and a.get('patch')==side+'toe' and b.get('surface')==r['source_surface'] and c.get('mode')=='plant' and c['i']['hold']==[end+1,lift]];need(len(toe)==1,'actual heel-off toe contact differs')
                    p0=obs.patch(who,side+'toe');q0=obs.place(who,p0,p0['points'])[end+1:lift+1];need(float(npmax(linalg.norm(q0-q0[0],axis=2)))<=max(1e-5,3*obs.q),'actual toe anchor slides')
            pp=obs.patch(who,side+'sole');center=obs.place(who,pp,[mean(pp['points'],axis=0)])[land,0]
            need(linalg.norm(center-asarray(r['sole_center_m']))<=T.FK_TOL if hasattr(T,'FK_TOL') else linalg.norm(center-asarray(r['sole_center_m']))<=.001,'actual landing center differs from source metric')
            rows[req['id']]=dict(actor=who,landing=land,sole_center_m=center.tolist(),solid=u.object)
        findings=[]
        for check in (T.check,S.check,G.check):findings.extend(check(m,base=root))
        need(not [v for v in findings if v['verdict']=='FAIL'],'actual published motion fails original strict native physics')
        wrench=ES.force(m,stage,root)
    need(W.canon(wrench)==W.canon(m.get('solver',{}).get('elevated_step_witness')),'actual native wrench differs from stored producer receipt')
    return dict(format=FORMAT,status='REPRODUCED_NATIVE_DIAGNOSTIC',source_authority='UNVERIFIED',production_eligible=False,motion_sha256=W.sha(mraw),stage_sha256=W.sha(sraw),actual_landings=rows,wrench=wrench,original_failures=0,original_reviews=sum(v['verdict']=='NEEDS REVIEW' for v in findings),parents={i:pin(i,E) for i in sorted(used)})
def gate(c):
    def row(v,why):
        a=c.m.d['artifacts'][c.id];return dict(rule='ESTEP-01',verdict=v,entity=c.id,shot='all',frames=None,unit='item',units=[c.id] if v=='PASS' else [],missing_units=[] if v=='PASS' else [c.id],observed=str(why)[:600],expected='actual registered finite solid, source land, motion FK, capacity and wrench remeasured, diagnostic only',evidence=dict(kind='measured',source='live direct data parents independent numerical remeasurement',checker='motion/elevated_step_record.py',checker_version=RULES,artifact=c.id,sha256=a['sha256'],version=a['version'],fingerprint=a['fp']))
    try:
        _,S0=WG.snapshot(c);a=S0[c.id][0];need(a['kind']==KIND and a.get('draft') is True,'elevated proof must be typed and draft')
        E={p['id']:dict(kind=b['kind'],version=b['version'],fingerprint=b['fp'],sha256=b['sha256'],path=f,parents=b['parents'],draft=bool(b.get('draft')),draws=b.get('draws'),**({'guard_parents':b['guard_parents']} if b.get('guard_parents') else {})) for p in a['parents'] for b,f in [S0[p['id']]]}
        out=build(E,diagnostic=True);need(c.file.read_bytes()==W.canon(out)+b'\n','published elevated support proof differs from independent remeasurement')
        need(WG.snapshot(c)[1]==S0,'registered parent changed during proof')
        return [row('PASS','exact source elevated solid contact and native wrench remeasured; no owner calibration authority')]
    except (Exception,SystemExit) as e:return [row('FAIL',e)]
def production_hold(m,selected,makes):
    """No production consumption if exact elevated contact authority absent.
    Legacy non-elevated graphs are unaffected. Diagnostic stages can still
    expose failures but the hold never waives source calibration."""
    import json
    out=[];A=m.d['artifacts']
    for i in selected:
        if A[i]['kind']!='motion':continue
        stages=[p['id'] for p in A[i]['parents'] if A[p['id']]['kind']=='stage']
        found=[]
        for sid in stages:
            try:
                d=json.loads(m.file(sid).read_bytes())
                if any(r.get('verb')=='elevated_step' for r in d.get('requests',[])):found.append(sid)
            except (ValueError,OSError,KeyError,TypeError):continue
        if not found:continue
        proof=[j for j in selected if A[j]['kind']==KIND and any(p['id']==i and p['sha256']==A[i]['sha256'] and p['fp']==A[i]['fp'] and p['version']==A[i]['version'] for p in A[j]['parents'])]
        exact=len(proof)==1 and m.verdict(proof[0],'elevated-step',RULES) and m.verdict(proof[0],'elevated-step',RULES)['verdict']=='PASS'
        out.append(dict(code='ELEVATED SUPPORT HOLD',artifact=i,gate='elevated-step',detail='current independently replayed diagnostic proof exists, actual owner material/rig calibration and production source authorization still missing' if exact else 'source elevated step has no current exact selected independent calibrated support proof'))
    return out
REGISTRY=[dict(id='ESTEP-01',family='elevated-step-record',purpose='exact registered source and actual native elevated solid contact and force remeasurement',applies_to=['studio'],inputs=['plan-2','metric-layout-1','stage-1','motion-3','skeleton-1'],unit='item',tolerance='exact published geometry, source timing and existing F3 plus calibrated support wrench',tolerance_source='independently declared source geometry and numeric capacity; diagnostic only',department='movement',severity='blocking',checker='motion/elevated_step_record.py:gate',controls=['f6_elevated_step_record:test_actual_registered_elevated_proof','f6_elevated_sequence_record:test_actual_registered_sequence_proof','f6_aligned_stair_roll_record:test_actual_registered_aligned_proof','f6_stair_descent_record:test_actual_registered_descending_proof'],faults=['f6_elevated_step_record:test_missing_current_proof_and_guard_only_refuse','f6_elevated_sequence_record:test_guard_only_sequence_proof_refused','f6_aligned_stair_roll_record:test_guard_only_aligned_proof_refused','f6_stair_descent_record:test_guard_only_descent_proof_refused'])]
def main():
    p=argparse.ArgumentParser();p.add_argument('--inputs',required=True);p.add_argument('--output',required=True);p.add_argument('--diagnostic',action='store_true');a=p.parse_args()
    try:
        path,h,E=W.snapshot(a.inputs);d=build(E,diagnostic=a.diagnostic);W.fresh(path,h,E);W.atomic_output(Path(a.output),{'proof.json':W.canon(d)+b'\n'})
    except Exception as e:print('REFUSED:',str(e)[:1000]);return 2
    return 0
if __name__=='__main__':raise SystemExit(main())
