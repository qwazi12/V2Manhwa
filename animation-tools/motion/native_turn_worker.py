"""Registered diagnostic loaded-turn author + independent native replay.

The exact typed source, metric layout, material geometry, angular and body
calibration, metric intent and foot-selection bytes are direct selected data.
No source/model approval is inferred. The author result is a draft contract;
the normal stage worker may consume it only explicitly, never a raw layout
flag. A separate proof can reproduce actual native output with the original
solver/F3, still no production or source authorization.
"""
import argparse,sys,tempfile
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:sys.path.insert(0,str(ROOT))
from motion import worker as W
AUTHOR='native-turn-authoring';AFORMAT='native-turn-authoring-record-1'
PROOF='native-turn-motion-proof';PFORMAT='native-turn-motion-proof-1'
SELECT='native-turn-input-selection-1';SELECT2='native-turn-input-selection-2';GEOMETRY='native-turn-geometry-1';FEET='native-turn-foot-order-1'
def need(ok,msg):
    if not ok:raise ValueError(msg)
def exact(o,keys,msg):need(type(o) is dict and set(o)==set(keys.split()),msg)
def pin(i,E):
    a=E[i];return dict(id=i,kind=a['kind'],version=a['version'],fp=a['fingerprint'],sha256=a['sha256'])
def selected(E,r,kinds,fmt=None):
    exact(r,'id sha256','invalid selected role pointer')
    i=r['id'];need(i in E and E[i]['sha256']==r['sha256'],'missing/stale exact selected role '+str(i))
    obj,raw=W.read_json(E,i,set(kinds));need(fmt is None or obj.get('format')==fmt,'wrong selected role format')
    return i,obj,raw
def pick(E,kinds,fmt):
    out=[]
    for i,r in E.items():
        if r['kind'] not in kinds or Path(r['path']).suffix.lower()!='.json':continue
        d,b=W.read_json(E,i,{r['kind']})
        if d.get('format')==fmt:out.append((i,d,b))
    need(len(out)==1,'exact one selected '+fmt+' required');return out[0]
def check_pin(i,r,E):
    exact(r,'id kind version fp sha256','invalid exact role pin')
    need(i in E and pin(i,E)==r,'stale/foreign selected exact role '+str(i))
def data_parents(a,E,required):
    direct={q['id']:q for q in E[a]['parents']}
    need(set(required)<=set(direct),'required role not selected as direct data parent')
    for i in required:need(i in E and W.ref_matches(direct[i],i,E),'stale direct parent '+i)

def author_build(E,*,diagnostic=False):
    need(diagnostic is True,'native angular source author remains diagnostic only')
    W.registered_code(E,ROOT/'motion/native_turn_worker.py',ROOT/'motion/native_loaded_turn.py',ROOT/'motion/loaded_turn_author.py',ROOT/'plan/loaded_turn_source.py',ROOT/'world/rigid_angular.py',ROOT/'world/body_parcels.py',ROOT/'motion/solve.py')
    choices=[]
    for k,row in E.items():
        if row['kind']=='data' and Path(row['path']).suffix.lower()=='.json':
            d,b=W.read_json(E,k,{'data'})
            if d.get('format') in (SELECT,SELECT2):choices.append((k,d,b))
    need(len(choices)==1,'exact one native-turn selection version required')
    si,S,_=choices[0];exact(S,'format roles rigs','invalid exact native turn selection')
    role=S['roles'];exact(role,'plan layout geometry angular body intent feet model','missing/foreign role selection')
    pi,p,_=selected(E,role['plan'],('plan-2',),'plan-2');li,le,_=selected(E,role['layout'],('metric-layout',),W.LAYOUT)
    plan,L,l=W.plan_and_layout(E,pi,li,True);need(plan==p and le==L,'selected source plan/layout mismatch')
    gi,g,_=selected(E,role['geometry'],('data',),GEOMETRY);ci,cal,_=selected(E,role['angular'],('data',),'rigid-angular-calibration-1')
    bi,body,_=selected(E,role['body'],('data',),'articulated-body-parcel-calibration-1');ii,intent,_=selected(E,role['intent'],('data',),'loaded-turn-metric-intent-1')
    fi,feet,_=selected(E,role['feet'],('data',),FEET);mi,_,_=selected(E,role['model'],('data',))
    need(Path(E[mi]['path'])==W.MODEL.resolve(),'exact shipped anatomical model not selected')
    exact(g,'format object authority geometry','invalid typed material geometry record')
    exact(feet,'format actor object source_witness_sha256 authority feet','invalid typed foot order record')
    need(g['authority']==feet['authority']=='NUMERIC_DRAFT_UNVERIFIED' and g['object']==cal['object']==feet['object']==intent['object'] and feet['actor']==intent['actor'] and feet['source_witness_sha256']==intent['source_witness_sha256'],'unverified geometry/foot role differs')
    need(type(S['rigs']) is dict and S['rigs'],'rig mapping absent')
    mapping={};used={si,pi,li,gi,ci,bi,ii,fi,mi}
    for key,r in S['rigs'].items():
        rid,_,_=selected(E,r,('skeleton',),'skeleton-1');need(rid not in used,'aliased exact selected rig/role');used.add(rid);mapping[key]=rid
    sk=W.skeleton_inputs(E,mapping,l,True);rigs={k:Path(E[v[0]]['path']) for k,v in sk.items()}
    need(set(intent['rig_sha256'])==set(mapping) and all(intent['rig_sha256'][k]==E[v]['sha256'] for k,v in mapping.items()),'metric intent differs from exact selected rig roster')
    need(len(used)==9+len(mapping) and all(i in used or x['kind'] in ('code','report') for i,x in E.items()),'aliased/foreign selected semantic input')
    from motion import loaded_turn_author as AU,native_loaded_turn as NLT,stage as ST
    from world import body_parcels as BP
    from character import skeleton as SK
    a=AU.author(p,l,rigs,g['geometry'],cal,intent)
    holder=l['people'][a['source_witness']['actor']]['skeleton'];BP.validate(body,SK.load(rigs[holder],sha256=intent['rig_sha256'][holder]),intent['rig_sha256'][holder],intent['actor'])
    c=NLT.contract(p,l,rigs,g['geometry'],cal,intent,feet['feet'],body,source_aligned=S['format']==SELECT2)
    stage=ST.from_plan(p,dict(l,native_loaded_turn=c));need(not ST.problems(stage),'exact authored diagnostic native stage is invalid: '+str(ST.problems(stage))[:300])
    return dict(format=AFORMAT,status='DRAFT_NATIVE_TURN_CONTRACT',production_eligible=False,source_authority='UNVERIFIED',motion_generated=False,contract=c,plan=pin(pi,E),layout=pin(li,E),rigs={k:pin(v,E) for k,v in mapping.items()},model=pin(mi,E),stage_sha256=W.sha(W.canon(stage)),parents={i:pin(i,E) for i in sorted(used)})

def author_record(E,pi,li,aid,*,diagnostic=False):
    need(diagnostic is True,'native-turn-authoring record remains diagnostic only')
    d,_=W.read_json(E,aid,{AUTHOR});need(E[aid]['draft'] is True,'native turn source author artifact must be draft')
    exact(d,'format status production_eligible source_authority motion_generated contract plan layout rigs model stage_sha256 parents','invalid typed native turn authoring record')
    need(d['format']==AFORMAT and d['status']=='DRAFT_NATIVE_TURN_CONTRACT' and d['production_eligible'] is False and d['source_authority']=='UNVERIFIED' and d['motion_generated'] is False,'author record tries to authorize source or motion')
    check_pin(pi,d['plan'],E);check_pin(li,d['layout'],E);need(E[pi]['kind']=='plan-2' and E[li]['kind']=='metric-layout','native turn author requires exact typed plan/layout');data_parents(aid,E,[pi,li])
    # All recorded semantic roles are direct data parents, never selected
    # through guard-only or merely referenced by a caller label.
    need(type(d['parents']) is dict and set(d['parents'])<={q['id'] for q in E[aid]['parents']},'author role omitted from exact data parents')
    for k,v in d['parents'].items():
        exact(v,'id kind version fp sha256','invalid source author parent pin')
        r=next((r for r in E[aid]['parents'] if r['id']==k),None)
        need(v['id']==k and r is not None and {x:v[x] for x in ('id','version','fp','sha256')}==r,'source author parent receipt differs')
        if k in E:check_pin(k,v,E)
    need(d['parents'].get(pi)==d['plan'] and d['parents'].get(li)==d['layout'] and all(d['parents'].get(r['id'])==r for r in d['rigs'].values()) and d['parents'].get(d['model']['id'])==d['model'],'author role roster differs')
    return d

def stage_from_record(entries,plan_id,layout_id,author_id,*,diagnostic=False):
    d=author_record(entries,plan_id,layout_id,author_id,diagnostic=diagnostic)
    p,_,l=W.plan_and_layout(entries,plan_id,layout_id,diagnostic)
    need('native_loaded_turn' not in l and 'narrator_disposition_sha256' not in l,'raw/conflicting source stage override forbidden')
    from motion import stage as ST
    stage=ST.from_plan(p,dict(l,native_loaded_turn=d['contract']))
    need(not ST.problems(stage) and W.sha(W.canon(stage))==d['stage_sha256'],'actual source stage differs from exact author reference')
    return stage

def proof_build(E,*,diagnostic=False):
    need(diagnostic is True,'native-turn numerical replay remains diagnostic only')
    W.registered_code(E,ROOT/'motion/native_turn_worker.py',ROOT/'motion/solve.py',ROOT/'motion/native_loaded_turn.py',ROOT/'world/loaded_turn_transport.py',ROOT/'world/body_parcels.py')
    pi,_,_=pick(E,('plan-2',),'plan-2');li,_,_=pick(E,('metric-layout',),W.LAYOUT);ai,_,_=pick(E,(AUTHOR,),AFORMAT)
    si,stage,_=pick(E,('stage',),'stage-1');mi,M,raw=pick(E,('motion',),'motion-3');a=author_record(E,pi,li,ai,diagnostic=True)
    need(E[si]['draft'] and E[mi]['draft'],'native turn stage/motion must remain draft')
    exact_stage=stage_from_record(E,pi,li,ai,diagnostic=True);need(stage==exact_stage,'actual selected stage differs from exact native turn author')
    data_parents(si,E,[pi,li,ai]);model=a['model']['id'];check_pin(model,a['model'],E);need(Path(E[model]['path'])==W.MODEL.resolve(),'foreign model bytes')
    mapping={k:r['id'] for k,r in a['rigs'].items()}
    for k,r in a['rigs'].items():check_pin(mapping[k],r,E)
    _,_,l=W.plan_and_layout(E,pi,li,True);sk=W.skeleton_inputs(E,mapping,l,True)
    data_parents(mi,E,[si,pi,li,ai,model,*mapping.values()])
    used={si,mi,pi,li,ai,model,*mapping.values()};need(all(i in used or r['kind'] in ('code','report') for i,r in E.items()),'foreign selected replay roots')
    # Independent deterministic native solver replay on exact registered
    # rig bytes. Normalize only the same logical basename as W.run.
    from motion import solve as S
    with tempfile.TemporaryDirectory(prefix='native-turn-independent-rig-') as temp:
        paths={}
        for k,(rid,d,b) in sk.items():
            f=Path(temp)/(k+'.json');f.write_bytes(b);paths[k]=f
        out,why=S.solve(stage,paths)
    need(out is not None and not why,'independent source native replay refused: '+str(why)[:300])
    for x in stage['people']:
        who=x['id'];rid=mapping[x['skeleton']];need(out['skeletons'][who]['sha256']==E[rid]['sha256'],'replayed rig differs')
        out['skeletons'][who]['path']=Path(E[rid]['path']).name
    need(W.canon(out)==W.canon(M),'actual selected motion differs from independent native replay')
    checked=out.get('solver',{}).get('independent_native_checks',{});need(checked.get('failed')==0 and checked.get('diagnostic_only') is True,'missing native physical checks')
    return dict(format=PFORMAT,status='REPRODUCED_NATIVE_DIAGNOSTIC',production_eligible=False,source_authority='UNVERIFIED',motion_sha256=W.sha(raw),replayed_semantic_sha256=W.sha(W.canon(out)),native_checks=checked,parents={i:pin(i,E) for i in sorted(used)})

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--inputs',required=True);p.add_argument('--output',required=True);p.add_argument('--mode',required=True,choices=('author','proof'));p.add_argument('--diagnostic',action='store_true');a=p.parse_args()
    try:
        snap,h,E=W.snapshot(a.inputs);f=author_build if a.mode=='author' else proof_build;d=f(E,diagnostic=a.diagnostic);W.fresh(snap,h,E);W.atomic_output(Path(a.output),{a.mode+'.json':W.canon(d)+b'\n'})
    except Exception as e:
        print('REFUSED:',str(e)[:600]);return 2
    return 0
if __name__=='__main__':raise SystemExit(main())
