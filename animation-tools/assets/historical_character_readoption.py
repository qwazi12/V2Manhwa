"""Current independent re-adoption work orders for exact historical candidates.
No old geometry/approval relabeled as a current observed result. C2/C3 owner
and visual gates still require their actual current independently observed
metadata; this worker issues that owed role roster without provider requests.
"""
from pathlib import Path
import re
from assets import historical_character_archive as HCA,design_adoption as DA
from finish import production_cels as PC,production_cel_worker as CW
from motion import worker as W
from studio import media_authority as MA,role_output as RO
from manifest import Manifest
KIND='historical-character-readoption-jobs';RULES='historical-character-readoption-jobs-2'
class Hold(ValueError):pass
def need(ok,msg):
    if not ok:raise ValueError(msg)

def declaration(id):
    need(DA.plain(id),'exact re-adoption output id')
    return dict(id=id,kind=KIND,path=RO.scoped(id,'historical-character-readoption-jobs.json'))

def jobs(archive,archive_pin,current,source_pin,design,design_pin,candidates):
    need(archive['format']==HCA.RULES and archive['approval_transferred'] is False and archive['production_release'] is False and archive['current_source']==source_pin,'wrong exact historical candidate archive')
    need(current['status']=='SOURCE_REPLAY_MATCH' and current['series_id']==archive['series'] and current['chapter']==archive['chapter'] and design['source_authorized'] is True and design['plan_reviewed'] is True and design['source_mode']=='chapter-package' and design['roles']['source_record']==source_pin['id'],'current reviewed chapter design authority unresolved')
    hits=[j for j in design['jobs'] if j.get('scope',{}).get('kind')=='character' and j['scope'].get('canonical_entity')==archive['entity']]
    need(len(hits)==1,'current canonical character role missing/ambiguous');j=hits[0];s=j['scope']
    need(s['series_id']==archive['series'] and s['chapter']==archive['chapter'] and j['job_id']=='design:'+W.sha(W.canon({k:v for k,v in j.items() if k!='job_id'})) and j['source_spans'] and j.get('dispatch_authorized') is False,'current design job scope differs')
    # No new model needed for transfer. Missing approved *current* pack is the
    # reason for re-adoption, not permission to waive identity/state/expression.
    unresolved=set(j['holds'])-{'NO_UNIQUE_CURRENT_APPROVED_PACK','FUTURE_AUTHORING_TOOL_MODEL_NOT_PINNED'}
    if unresolved:raise Hold('current source/design unresolved: '+', '.join(sorted(unresolved)))
    req=j['requirements'];need(req.get('independent_views') is True and not req.get('unresolved_expression_roles'),'incomplete source-driven independent role requirements')
    from assets import character_state_compatibility as CS
    scope=archive.get('current_state_compatibility');need(isinstance(scope,dict) and scope==req.get('current_state_compatibility') and scope.get('format')==CS.RULES and scope.get('entity')==archive['entity'] and scope.get('state')==archive['state'] and scope.get('sha256')==W.sha(W.canon({k:v for k,v in scope.items() if k!='sha256'})),'current exact canon character state compatibility differs from current design job')

    required={f'turnaround:{v}' for v in req['views']}|{f'expression:{v}' for v in req['expressions']}|{f"hand:{x['side']}:{x['face']}" for x in req['hand_views']}|{f"foot:{x['side']}:{x['view']}" for x in req['foot_views']}
    old={r['item']:r for r in archive['transfer']};need(len(old)==len(archive['transfer']) and set(candidates)==set(old),'complete exact historical candidate transfer roster required')
    found=set();out=[];used=set();seen=set()
    for item,r in sorted(old.items()):
        need(HCA.candidate_item(archive,item)==r,'wrong exact historical item identity');p=candidates[item];role=r['role']
        need(p['kind']==HCA.CANDIDATE and p['sha256']==r['source']['sha256'] and p['id'] not in used,'wrong/aliased transferred candidate bytes');used.add(p['id'])
        key=(role['kind'],role['role'],role['side'],role['view']);need(key not in seen,'duplicate historical logical role');seen.add(key)
        if role['kind']=='design-view-materialized':
            found.add(role['role']);owed=['candidate visible pixels and dimensions','current exact source region(s) and canonical character/state','independent color/material consistency']
            if role['role'].startswith('turnaround:'):owed+=['fresh body-height and joint landmarks','facing/yaw and silhouette']
            elif role['role'].startswith('hand:'):owed+=['all five digit bases/tips and exact side/face','independent pose landmarks']
            elif role['role'].startswith('foot:'):owed+=['independent sole/profile and exact side/geometry']
            elif role['role'].startswith('expression:'):owed+=['current requested expression and directional identity']
            else:raise ValueError('foreign prior C2 view role')
            phase='current-C2-independent-observation'
        else:
            need(role['kind']=='component-materialized' and role['side'] in ('L','R','C') and isinstance(role['view'],str),'wrong historical directional component role')
            phase='current-C3-after-actual-approved-current-C2-and-skeleton'
            owed=['fresh current source component identity and side/view','actual RGBA/paint anchor and material palette','fresh current C2 native socket/geometry and overlaps','independent ankle/neck/limb seam and visibility evidence']
        x=dict(item=item,candidate=p,prior_source=r['source'],role=role,phase=phase,current_design_job=j['job_id'],current_source_spans=j['source_spans'],source_state_facts=req['source_state_facts'],owed=owed,prior_measurements_accepted=False,independent_review_required=True,owner_approval_transferred=False,dispatch_authorized=False)
        x['job']=W.sha(W.canon(x));out.append(x)
    missing=sorted(required-found)
    return dict(format=RULES,archive=archive_pin,current_source=source_pin,current_design_jobs=design_pin,current_design_job=j['job_id'],entity=archive['entity'],state=archive['state'],current_state_compatibility=scope,actor=DA.stable_actor(archive['entity']),required_C2_roles=sorted(required),missing_current_roles=missing,jobs=out,status='HELD_MISSING_CURRENT_ROLE_ASSETS' if missing else 'CURRENT_INDEPENDENT_OBSERVATION_REQUIRED',authority='WORK_ORDERS_ONLY_NO_OBSERVED_GEOMETRY_OR_CURRENT_APPROVAL',art_approved=False,production_release=False,dispatch_authorized=False)

def derive(m,c,rec,selected,guards):
    ids=[i for i in selected if rec[i][1]['kind']!='code'];ai=DA._role(rec,ids,HCA.ARCHIVE);si=DA._role(rec,ids,'chapter-source-record');di=DA._role(rec,ids,'design-job-set');cs=[i for i in ids if rec[i][1]['kind']==HCA.CANDIDATE]
    need(set(ids)=={ai,si,di,*cs} and len(ids)==len(set(ids)) and cs,'exact current archive/source/design jobs and candidate selected roles')
    PC.approved(c,m,[*selected,*guards]);need(all(DA.approved_live(m,i,g) for i,g in ((ai,'historical-archive'),(si,'source-context'),(di,'design-jobs'))),'exact current archive/design/source live evidence missing')
    a=rec[ai][1];A=DA._read(rec,ai);cur=DA._read(rec,si);D=DA._read(rec,di)
    need(si in m._upstream(ai) and si in m._upstream(di),'current source must be selected ancestor of archive and design jobs')
    candidates={}
    for i in cs:
        p,b=rec[i];match=re.fullmatch(r'historical-asset-([a-f0-9]{64})\.png',p.name);need(match is not None and not b['draft'] and ai in m._upstream(i) and DA.approved_live(m,i,'historical-candidate') and match.group(1) not in candidates,'candidate not exact live current transfer role');candidates[match.group(1)]=PC.pin(b)
    return jobs(A,PC.pin(a),cur,PC.pin(rec[si][1]),D,PC.pin(rec[di][1]),candidates)

def stage(m,root,project,selected,guards,output,declared,*,approved_media=False):
    need(approved_media is True,'actual current re-adoption work order reads registered historical source candidate bytes; owner media scope required');MA.active(KIND)
    need(RO.matches(declared,dict(id=declared['id'],kind=KIND,path='historical-character-readoption-jobs.json')) and DA.plain(declared['id']),'wrong exact re-adoption output')
    p=CW.attempt_folder(m,output);live,c,rec=CW.selected_tree(m,root,project,selected,guards);d=derive(live,c,rec,selected,guards);CW.snapshot_same(live,c,rec,selected,guards);MA.active(KIND);raw=W.canon(d)+b'\n';W.atomic_output(p,{declared['path']:raw});f=p/declared['path']
    try:CW.snapshot_same(live,c,rec,selected,guards);MA.active(KIND);need(W.sha(f.read_bytes())==W.sha(raw),'re-adoption work order bytes changed')
    except Exception:
        if f.is_file() and not f.is_symlink() and W.sha(f.read_bytes())==W.sha(raw):f.unlink()
        raise
    return dict(output=dict(declared,sha256=W.sha(raw)),art_approved=False,production_release=False)
def gate(c):
    a=c.m.d['artifacts'][c.id]
    def row(v,msg):return [dict(rule='HCR-01',verdict=v,entity=c.id,shot='all',unit='item',units=[c.id] if v=='PASS' else [],missing_units=[] if v=='PASS' else [c.id],observed=msg,expected='exact current source and all transferred candidates generate independent observation work orders; not current design approval',evidence=dict(kind='declared' if v=='NEEDS REVIEW' else 'measured',source='current source-reviewed historical candidate work roster',checker='assets/historical_character_readoption.py',checker_version=RULES,artifact=c.id,version=a['version'],fingerprint=a['fp'],sha256=a['sha256']))]
    try:
        m=Manifest(c.m.path,project=c.m.project,trust=c.m.trust);HCA.require_read_scope(m,c.project,c.id,'assets/historical_character_readoption.py',KIND);full=PC.exact(m,c,c.id);a=full[c.id][1];rec={i:x for i,x in full.items() if i!=c.id};s=[r['id'] for r in a['parents']];g=[r['id'] for r in a.get('guard_parents',[])];d=derive(m,c,rec,s,g)
        need(a['kind']==KIND and not a['draft'] and d==W.exact_json(c.file.read_bytes(),'historical re-adoption orders') and PC.exact(Manifest(m.path,project=m.project,trust=m.trust),c,c.id)==full,'re-adoption metadata differs')
        if d['missing_current_roles']:return row('NEEDS REVIEW','current required historical roles missing: '+', '.join(d['missing_current_roles'])[:200])
        return row('PASS','exact current independent work roster only; actual independent observed C2/C3 and current owner approval still owed')
    except (Hold,HCA.Hold,PC.Hold) as e:return row('NEEDS REVIEW',str(e)[:240])
    except Exception:return row('FAIL','invalid current historic re-adoption work roster')
REGISTRY=[dict(id='HCR-01',family='historical-character-transfer',purpose='current source-bound independent re-adoption work order roster',applies_to=['studio'],inputs=[HCA.ARCHIVE,HCA.CANDIDATE,'chapter-source-record','design-job-set'],unit='item',tolerance='exact complete logical roles and current source obligations',tolerance_source='current approved source/design planning and exact historical candidate transfer',department='character-design',severity='blocking',checker='assets/historical_character_readoption.py:gate',controls=['f_historical_character_readoption:test_roster'],faults=['f_historical_character_readoption:test_rejects'],note='Actual re-observation and current signed C2/C3 approval not supplied; no raw-provider relabel') ]
