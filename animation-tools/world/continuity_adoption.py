"""Trusted diagnostic adoption/readback of existing source-world declarations.

No source approval or arbitrary rebind. The authoring bytes are copied only
from an exact selected raw data parent. Derived directives replay the original
compiled native world artifact from its exact selected current parents. All
of these records remain draft, independent source/air/physical proof owed.
"""
import copy,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:sys.path.insert(0,str(ROOT))
from world import continuity_directives as CD,plan_world as PW,state_gate as WG
from plan import continuity_obligations as CO
from studio.manifest import Manifest
from motion import worker as W
RULES='continuity-adoption-1'
MODES={'continuity-authoring':('continuity-authoring','continuity-authoring.json'),
       'continuity-directives':('world-directives','world-directives.json')}
def need(ok,msg):
    if not ok:raise ValueError(msg)
def role(m,ids,want):
    A=m.d['artifacts'];rows=[i for i in ids if A[i]['kind']!='code']
    need(len(rows)==len(set(rows))==len(want),'exact continuity adoption role count differs')
    ans={}
    for k,kind in want.items():
        vv=[i for i in rows if A[i]['kind']==kind];need(len(vv)==1,'missing/duplicate direct '+kind);ans[k]=vv[0]
    return ans
def exact(m,root,project,ids,want):
    from assets import design_jobs as DJ,pack_gate as PG
    from gateset import Ctx
    live=Manifest(m.path,project=m.project,trust=m.trust);need(live.d==m.d,'stale adoption manifest')
    rr=role(live,ids,want);c=Ctx(root,project,live.path,m=live,id=None);rec={};raw={};pins={}
    for k,i in rr.items():
        rec.update(PG._closure(live,i,PG._declared(c)))
        ref,b=DJ.pin(live,i);pins[k]=ref;raw[k]=b
    return live,c,rr,rec,raw,pins
def fresh(m,c,rr,rec):
    from assets import pack_gate as PG
    now=Manifest(m.path,project=m.project,trust=m.trust);out={}
    for i in rr.values():out.update(PG._closure(now,i,PG._declared(c)))
    need(now.d==m.d and out==rec,'continuity adoption dependency changed')
def parents(m,id,ids):
    need(set(ids)<={x['id'] for x in m.d['artifacts'][id]['parents']},'required exact selected ancestor missing '+id)
def author_selected(m,root,project,ids):
    m,c,r,rec,raw,pins=exact(m,root,project,ids,{'plan':'plan-2','stage':'stage','ledger':'source-continuity','raw':'data'})
    parents(m,r['stage'],[r['plan']]);parents(m,r['ledger'],[r['plan']])
    need(m.d['artifacts'][r['ledger']]['draft'] is True,'source continuity must be diagnostic')
    p=PW.strict_json(raw['plan']);s=PW.strict_json(raw['stage']);d=PW.strict_json(raw['raw'])
    need(CO.verify(p,raw['ledger']),'source ledger differs')
    need(s['source']['plan_sha256']==p['plan_sha256'],'stage/source mismatch')
    need(type(d) is dict and set(d)=={'format','plan_sha256','stage_sha256','ledger_sha256','actors','props','air'} and d['format']==CD.FORMAT,'wrong exact authoring envelope')
    need(all(d[k+'_sha256']==pins[k]['sha256'] for k in ('plan','stage','ledger')),'stale authored world scope; never rebind')
    fresh(m,c,r,rec)
    return raw['raw']

def directives_selected(m,root,project,ids):
    m,c,r,rec,raw,pins=exact(m,root,project,ids,{'plan':'plan-2','stage':'stage','motion':'motion','ledger':'source-continuity','author':'continuity-authoring','compile':'continuity-world-compile'})
    parents(m,r['compile'],[r[k] for k in ('plan','stage','motion','ledger','author')])
    need(all(m.d['artifacts'][r[k]]['draft'] is True for k in ('ledger','author','compile')),'world continuity source/author/compile must be draft')
    original=PW.strict_json(raw['compile'])
    args={k:r[k] for k in ('plan','stage','motion','ledger','author')}
    want=CD.prepare_registered(m,root,project,**args,diagnostic=True)
    need(PW.canon(original)==PW.canon(want),'compiled world differs from independent replay')
    need(original['production_blocking'] is True and original['production_eligible'] is False,'unapproved native world claims production')
    # Do not expose partial malformed actor directives as a complete actor
    # plan. Air remains a distinct unavailable lane; all source/actor errors
    # and actual checker FAIL are blocking here.
    world=want['world']
    need(not want['holds'] and world['actor_state_plan'] is not None and not any(x['lane'] in ('actor','all') for x in world['unresolved']),'actor/source world obligations blocked')
    need(not any(f.get('verdict')=='FAIL' for f in world.get('tracks',{}).get('actor_findings',[])),'native actor-state findings failed')
    data=PW.canon(want['directives']);need(W.sha(data)==want['directives_sha256'],'derived directive byte binding differs')
    fresh(m,c,r,rec)
    return data

def gate(c):
    from rendered import finding,on_record
    def row(v,why):
        return finding('CONT-ADOPT',v,why,'exact selected compiled diagnostic world and adopted directive bytes; no source proof',entity=c.id,units=[c.id] if v=='PASS' else [],required=[c.id],unit='artifact',kind='measured' if v!='NEEDS REVIEW' else 'declared',source='registered independent world continuity replay',checker=('world/continuity_adoption.py',RULES),artifact=on_record(c.m,c.id,c.file))
    try:
        m,S=WG.snapshot(c);a=S[c.id][0]
        if not any(S[x['id']][0]['kind']=='continuity-world-compile' for x in a['parents']):
            # Ordinary reviewed authored directive workflow remains governed
            # by its existing WSP gate, not an unrelated adoption condition.
            f=row('PASS','not this diagnostic adoption route')
            f['verdict']='NOT APPLICABLE';f['units']=[];f['missing_units']=[];f['evidence']['kind']='declared';f['reason']=dict(type='other-world-source-path',text='no selected continuity-world-compile parent; existing world source proof still required')
            return [f]
        need(a['kind']=='world-directives' and a['draft'] is True,'diagnostic adoption cannot become non-draft')
        want=directives_selected(m,c.root,c.project,[x['id'] for x in a['parents']])
        need(c.file.read_bytes()==want,'adopted directives differ from exact compiled bytes')
        need(WG.snapshot(c)[1]==S,'adopted world scope changed')
        return [row('PASS','exact current compiled native-directive bytes independently reproduced'),row('NEEDS REVIEW','separate signed world source/air/physical/visual approval remains required')]
    except (Exception,SystemExit) as e:return [row('FAIL',str(e))]

def graph(*,author_stage,author_id,plan_stage='plan',plan_id='plan',stage_stage='stage',stage_id='metric-stage',motion_stage='motion',motion_id='motion',camera_stage='camera',camera_id='camera',rig_stages,rig_ids):
    """Generic exact diagnostic graph fragment; caller must supply existing
    stage IDs and exact typed output IDs. No file path guessed or authoring
    synthesized. No production output; root adds separate world source proof.
    """
    need(len(rig_stages)==len(rig_ids)>0 and len(set(rig_stages))==len(rig_stages) and len(set(rig_ids))==len(rig_ids),'exact independent native rig roster required')
    def st(i,deps,inputs,run,kind,path):
        return dict(id=i,department='world',needs=list(dict.fromkeys(deps)),inputs=list(dict.fromkeys(inputs)),diagnostic=True,run=['{py}',*run],makes=[dict(id=i,kind=kind,path=path)])
    base='world/continuity_record.py';co=['source-continuity','continuity-authoring','continuity-compile']
    return [
      st(co[0],[plan_stage],[plan_id],[base,'source-continuity'],'source-continuity','source-continuity.json'),
      st(co[1],[plan_stage,stage_stage,co[0],author_stage],[plan_id,stage_id,co[0],author_id],[base,'continuity-authoring'],'continuity-authoring','continuity-authoring.json'),
      st(co[2],[plan_stage,stage_stage,motion_stage,*co[:2]],[plan_id,stage_id,motion_id,*co[:2]],[base,'continuity-compile'],'continuity-world-compile','continuity-world-compile.json'),
      st('world-directives',[plan_stage,stage_stage,motion_stage,*co],[plan_id,stage_id,motion_id,*co],[base,'continuity-directives'],'world-directives','world-directives.json'),
      st('actor-plan',[plan_stage,stage_stage,motion_stage,'world-directives'],[plan_id,stage_id,motion_id,'world-directives'],
         ['world/plan_world.py','--inputs','{inputs}','--plan',plan_id,'--stage',stage_id,'--motion',motion_id,'--directives','world-directives','--diagnostic','--emit','actor-state-plan','--output','{stage}/actor-plan'],'actor-state-plan','actor-plan/actor-state-plan.json'),
      st('actor-visibility',[motion_stage,camera_stage,*rig_stages],[motion_id,camera_id,*rig_ids],
         ['world/visibility_worker.py','--inputs','{inputs}','--output','{stage}/visibility'],'actor-visibility','visibility/actor-visibility.json'),
      st('actor-tracks',[plan_stage,stage_stage,motion_stage,'actor-plan','actor-visibility'],[plan_id,stage_id,motion_id,'actor-plan','actor-visibility'],
         ['world/track_worker.py','--inputs','{inputs}','--mode','actors','--output','{stage}/actor-tracks'],'actor-state-tracks','actor-tracks/actor-state-tracks.json')]
REGISTRY=[dict(id='CONT-ADOPT',family='continuity-record',purpose='exact selected diagnostic continuity compiler adoption, separate source proof held',applies_to=['studio'],inputs=['continuity-world-compile-1','world-directives-1'],unit='artifact',tolerance='exact byte replay',tolerance_source='source/native/author independent replay',department='world',severity='blocking',checker='world/continuity_adoption.py:gate',controls=['continuity_adoption:test_actual_runner_two_source_world_chains'],faults=['continuity_adoption:test_stale_authoring_and_compile_refused'])]
