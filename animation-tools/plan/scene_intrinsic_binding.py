"""Current independently approved source-first actor + prop intrinsic scope.

This does not approve a scene plan, set dimensions, actual physical state,
force, visual output or release. Fixture diagnostic AB is never an input.
Private actor ancestry is only replayed under current signed owner read scope
for this exact combined stage and the exact earlier actor read stage.
"""
from pathlib import Path
import math
from collections import Counter
from manifest import Manifest
from series import scene_asset_source as S
from assets import scene_actor_intrinsic as A
from world import scene_prop_intrinsic as P,precipitation_coordinator as TREE
from finish import production_cels as PC,production_cel_worker as CW
from motion import worker as W
from studio import role_output as RO,media_authority as MA
KIND=MODE='approved-typed-scene-intrinsic-asset-binding';RULES=KIND+'-1';WORKER='plan/scene_intrinsic_binding.py'
need=PC.need

def declaration(i):
    need(PC.AD.ident(i),'invalid approved combined intrinsic asset binding id')
    return dict(id=i,kind=KIND,path=RO.scoped(i,KIND+'.json'))

def roles(kinds):
    q=Counter(kinds);return q in (Counter({S.WORK:1,A.KIND:1}),Counter({S.WORK:1,A.KIND:1,P.BIND:1}))

def pin_shape(ref,kind):
    need(type(ref) is dict and set(ref)=={'id','kind','version','fp','sha256'} and ref['kind']==kind and PC.AD.ident(ref['id']) and type(ref['version']) is int and ref['version']>0 and PC.hx(ref['fp']) and PC.hx(ref['sha256']),'invalid exact current intrinsic dependency pin')

def combine(work,workpin,actor,actorpin,prop=None,proppin=None):
    """Structural scope equality only; never an approval issuer.
    The registered worker must first prove actual independent current gates.
    """
    pin_shape(workpin,S.WORK);pin_shape(actorpin,A.KIND)
    need(work['format']==S.WORK_RULE and work['art_approved'] is False and work['provider_authorized'] is False and work['metric_calibrated'] is False,'exact source design work required')
    need(actor['format']==A.RULES and actor['source_work']==workpin and actor['source_authority']==work['source_authority'] and actor['source']==work['source'] and actor['source_event']==work['source_event'] and actor['authority']=='APPROVED_CURRENT_SOURCE_ACTOR_INTRINSIC_IDENTITY_AND_RIG_ONLY_NO_PLACEMENT_OR_PHYSICAL_STATE' and actor['metric_placement'] is False and actor['physical_state_verified'] is False and actor['provider_authorized'] is False and actor['production_release'] is False,'foreign or diagnostic actor intrinsic source/work scope')
    subjects={j['subject']['source_entity']:j for j in work['jobs']};need(len(subjects)==len(work['jobs']),'duplicate source design work subject')
    actors={i:j for i,j in subjects.items() if j['subject']['kind']=='character'};props={i:j for i,j in subjects.items() if j['subject']['kind']=='prop'}
    by={x['source_entity']:x for x in actor['actors']};need(set(by)==set(actors) and len(by)==len(actor['actors']) and by,'exact all source actor intrinsic roster required')
    rigids=set();assetactors=set()
    for i,j in actors.items():
        x=by[i];s=j['subject'];need(x['canonical_entity']==s['canonical_entity'] and x['asset_actor']==s['asset_actor'] and x['source_work_job']==j['job_id'],'foreign actual intrinsic actor source identity')
        need(type(x['height_m']) in (int,float) and math.isfinite(x['height_m']) and x['height_m']>0 and PC.hx(x['source_geometry_sha256']),'actual intrinsic actor numerical identity required')
        from studio.native_character_contract import pose_slots
        need(x['pose_count']==len(pose_slots()),'exact complete source actor articulation scope required')
        for role,kind in A.ROLES.items():pin_shape(x[role],kind)
        need(x['rig']['id'] not in rigids and x['asset_actor'] not in assetactors,'two source actors alias one intrinsic asset');rigids.add(x['rig']['id']);assetactors.add(x['asset_actor'])
    fields={}
    if props:
        need(type(prop) is dict and proppin is not None,'current independently approved intrinsic prop binding required')
        pin_shape(proppin,P.BIND)
        need(prop['format']==P.BIND_RULE and prop['work']==workpin and prop['source']==work['source'] and prop['source_event']==work['source_event'] and prop['authority']=='CURRENT_SIGNED_DOCUMENTARY_INTRINSIC_PROP_SCOPE_ONLY' and prop['documentary_metric_approved'] is True and prop['art_approved'] is False and prop['physical_support_verified'] is False and prop['production_release'] is False,'foreign or diagnostic intrinsic prop source/work scope')
        fields={x['entity']:x for x in prop['fields']};need(set(fields)==set(props) and len(fields)==len(prop['fields']),'exact all source prop intrinsic roster required')
        for i,j in props.items():
            x=fields[i];need(x['canonical_entity']==j['subject']['canonical_entity'] and x['source_work_job']==j['job_id'] and PC.hx(x['intrinsic_sha256']),'foreign exact intrinsic prop source identity')
    else:need(prop is None and proppin is None,'unowed unrelated intrinsic prop binding')
    return dict(format=RULES,source_work=workpin,source_authority=work['source_authority'],source=work['source'],source_event=work['source_event'],
                actor_binding=actorpin,prop_binding=proppin,actors=[by[i] for i in sorted(by)],props=[fields[i] for i in sorted(fields)],
                asset_identity_authority='EXACT_CURRENT_INTRINSIC_SOURCE_BINDINGS_ONLY',source_actor_intrinsic_scope=True,source_prop_documentary_scope=bool(props),
                metric_placement=False,physical_state_verified=False,physical_support_verified=False,provider_authorized=False,production_release=False)

def derive(m,c,rec,s,g):
    from gateset import Ctx
    MA.active(MODE)
    ids=[i for i in s if rec[i][1]['kind']!='code'];need(not [i for i in g if rec[i][1]['kind']!='code'] and roles(rec[i][1]['kind'] for i in ids) and all(not a['draft'] for _,a in rec.values()),'exact selected non-draft source work and actual actor/prop bindings required')
    need(m.source_ok(),'current exact owner source scope required')
    wi=next(i for i in ids if rec[i][1]['kind']==S.WORK);ai=next(i for i in ids if rec[i][1]['kind']==A.KIND);pi=next((i for i in ids if rec[i][1]['kind']==P.BIND),None)
    PC.approved(c,m,ids)
    F=S.gate(Ctx(c.root,c.project,rec[wi][0],m=m,id=wi));need([x['verdict'] for x in F]==['PASS'],'exact current source work replay refused')
    # Owner must separately authorize the current earlier actor source read.
    # No actor private reads or re-witness without exact active actor stage.
    decls=[o for st in c.project['stages'] if st.get('run')==['{py}',A.WORKER,A.MODE] for o in st.get('makes',[]) if o['id']==ai]
    need(len(decls)==1 and decls[0]==A.declaration(ai),'exact prior actor intrinsic stage declaration required')
    with MA.stage_scope(m,c.project,A.MODE,decls[0]):
        F=A.gate(Ctx(c.root,c.project,rec[ai][0],m=m,id=ai))
        PC.wait([x['verdict'] for x in F]==['PASS'],'current actual actor intrinsic source gate refused')
    MA.active(MODE)
    if pi is not None:
        F=P.gate(Ctx(c.root,c.project,rec[pi][0],m=m,id=pi));need([x['verdict'] for x in F]==['PASS'],'current separately signed intrinsic prop documentary gate refused')
    def read(i):return W.exact_json(rec[i][0].read_bytes(),'exact current intrinsic binding input')
    def pin(i):return PC.pin(rec[i][1])
    work=read(wi);actor=read(ai);prop=read(pi) if pi else None
    need(work['source_event']==m.d['source']['event'],'foreign current source event in intrinsic binding')
    return combine(work,pin(wi),actor,pin(ai),prop,pin(pi) if pi else None)

def declared_scope(project,o,s,g,rec):
    need(RO.matches(o,declaration(o['id'])),'wrong exact combined intrinsic asset binding declaration')
    hits=[a for a in project['stages'] if a.get('makes')==[o] and a.get('run')==['{py}',WORKER,MODE]]
    need(len(hits)==1 and not hits[0].get('diagnostic') and set(hits[0]['inputs'])=={i for i in s if rec[i][1]['kind']!='code'} and not hits[0].get('guard_inputs') and not [i for i in g if rec[i][1]['kind']!='code'],'exact non-draft source intrinsic declaration required')
    return hits[0]

def stage(m,root,project,selected,guards,output,declared,*,approved_media=False):
    need(approved_media is True,'explicit signed combined private source metadata read required')
    MA.active(MODE);MA.require(m,project,MODE,declared)
    folder=CW.attempt_folder(m,output);live,c,rec=TREE.selected_tree(m,root,project,selected,guards);declared_scope(project,declared,selected,guards,rec)
    d=derive(live,c,rec,selected,guards);b=W.canon(d)+b'\n'
    def fresh():
        MA.active(MODE);n,ct,re=TREE.selected_tree(live,root,project,selected,guards);need(re==rec and derive(n,ct,re,selected,guards)==d,'current intrinsic source proof changed')
    fresh();W.atomic_output(folder,{declared['path']:b});f=folder/declared['path']
    try:fresh();need(f.read_bytes()==b,'combined intrinsic source metadata changed')
    except Exception:
        if f.is_file() and not f.is_symlink() and f.read_bytes()==b:f.unlink()
        raise
    return dict(mode=MODE,output={**declared,'sha256':W.sha(b)},production_release=False)

def gate(c):
    a=c.m.d['artifacts'][c.id]
    def row(v,msg):return dict(rule='TSAI-COMBINED-01',verdict=v,entity=c.id,shot='all',unit='artifact',units=[c.id] if v=='PASS' else [],missing_units=[] if v=='PASS' else [c.id],observed=str(msg)[:300],expected='exact current independently witnessed same-source actor identity/rig and prop intrinsic documentary scope; no scene or physical approval',evidence=dict(kind='declared' if v=='NEEDS REVIEW' else 'measured',source='current original source work, actual actor and prop independent gate witnesses, exact signed media read scope',checker=WORKER,checker_version=RULES,artifact=c.id,version=a['version'],fingerprint=a['fp'],sha256=a['sha256']))
    try:
        need(a['kind']==KIND and not a['draft'],'diagnostic intrinsic binding cannot be approved')
        # Authorization before any private byte hashing or path probe.
        MA.active(MODE);o=declaration(c.id);MA.require(c.m,c.project,MODE,o)
        m=Manifest(c.m.path,project=c.m.project,trust=c.m.trust);rec=PC.exact(m,c,c.id);need(rec[c.id][1]==a,'stale combined intrinsic binding record')
        s=PC.selected(a);g=PC.guarded(a);st=declared_scope(c.project,o,s,g,rec);rel=Path(a['path']);want=Path(o['path']);scoped=rel.parts==want.parts or (len(rel.parts)==len(want.parts)+3 and rel.parts[:2]==('.store',st['id']) and rel.parts[3:]==want.parts)
        need(not rel.is_absolute() and '..' not in rel.parts and scoped and rec[c.id][0]==m.root.resolve()/rel and rec[c.id][0]==Path(c.file).resolve(),'foreign combined intrinsic output path')
        d=derive(m,c,rec,s,g);need(c.file.read_bytes()==W.canon(d)+b'\n','combined intrinsic record differs from actual same-source replay')
        need(PC.exact(Manifest(m.path,project=m.project,trust=m.trust),c,c.id)==rec,'actual combined intrinsic source changed')
        return [row('PASS','exact independently current actor intrinsic identity and prop documentary binding; no metric scene or physical/visual approval')]
    except (PC.Hold,MA.Refused) as e:return [row('NEEDS REVIEW',e)]
    except (Exception,SystemExit) as e:return [row('FAIL',e)]

REGISTRY=[dict(id='TSAI-COMBINED-01',family='typed-scene-intrinsic',department='planning',purpose='actual approved same-source all actor and prop intrinsic role binding only',applies_to=['studio'],inputs=[S.WORK,A.KIND,P.BIND,KIND],unit='artifact',tolerance='exact current independent source actor and prop intrinsic roster; no inferred scene placement or physical state',tolerance_source='current signed source and independently witnessed actor/prop proof',severity='blocking',checker=WORKER+':gate',controls=[],no_control_reason='actual current approved actor C2/C3/pose media not enrolled or authorized; structural positive is not a gate approval',faults=['scene_intrinsic_binding:test_exact_two_source_contracts','scene_intrinsic_binding:test_refuse_private_hash_without_scope'])]
