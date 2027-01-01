"""Exact actor/view/component role mapping for current historical re-adoption.
Data/metadata only. A plan is never a candidate, review or production approval.
"""
from assets import historical_character_archive as HCA,historical_character_readoption as HCR,design_adoption as DA,component_catalog as CC
from motion import worker as W

def need(ok,msg):
    if not ok:raise ValueError(msg)
def key(role):
    need(type(role) is dict and set(role)=={'kind','role','side','view'} and role['kind'] in HCA.SOURCE_KINDS and type(role['role']) is str and role['role'],'invalid historical logical role')
    if role['kind']=='design-view-materialized':
        need(role['side'] is None and role['view'] is None and role['role'].startswith(('turnaround:','expression:','hand:','foot:')),'invalid C2 historical role')
    else:need(role['side'] in ('L','R','C') and role['view'] in ('front','side','back','threequarter','sole','profile'),'invalid exact C3 side/view')
    return (role['kind'],role['role'],role['side'] or '',role['view'] or '')

def mapping(archive,archive_pin,work,work_pin,actor):
    need(archive['format']==HCA.RULES and archive['approval_transferred'] is False and archive['production_release'] is False and archive_pin['kind']==HCA.ARCHIVE,'not actual historical candidate archive')
    need(work['format']==HCR.RULES and work_pin['kind']==HCR.KIND and work['archive']==archive_pin and work['current_source']==archive['current_source'] and work['entity']==archive['entity'] and work['state']==archive['state'],'foreign/stale current historical work order')
    need(work['actor']==actor==DA.stable_actor(archive['entity']) and not work['missing_current_roles'] and work['art_approved'] is False and work['production_release'] is False and work['dispatch_authorized'] is False,'wrong current actor or unresolved role; no substitute')
    by={r['item']:r for r in archive['transfer']};need(len(by)==len(archive['transfer']) and by,'duplicate or empty archive item roster')
    jobs={x['item']:x for x in work['jobs']};need(len(jobs)==len(work['jobs']) and set(jobs)==set(by),'complete exact current candidate obligation for every historical item required')
    out={};ids=set();seen_jobs=set()
    for item,r in by.items():
        need(HCA.candidate_item(archive,item)==r,'wrong historical candidate binding');x=jobs[item];raw=x['candidate'];k=key(r['role'])
        need(x['role']==r['role'] and x['prior_source']==r['source'] and x['current_design_job']==work['current_design_job'] and x['job']==W.sha(W.canon({i:v for i,v in x.items() if i!='job'})) and x['independent_review_required'] is True and x['prior_measurements_accepted'] is False and x['owner_approval_transferred'] is False,'wrong current role observation work order')
        need(HCA.pvalid(raw) and raw['kind']==HCA.CANDIDATE and raw['sha256']==r['source']['sha256'] and raw['id'] not in ids and x['job'] not in seen_jobs and k not in out,'foreign/duplicate/old candidate role or old approval kind')
        ids.add(raw['id']);seen_jobs.add(x['job']);out[k]=x
    need(set(work['required_C2_roles'])<={k[1] for k in out if k[0]=='design-view-materialized'},'missing current required expression/view')
    return out

def current_recipes(archive,ap,work,wp,actor,c2,c3,geometry,gp):
    """Pure inspect actual current recipes (not authority). Caller must check
    every current registered C2/C3/articulation gate and selected ancestry."""
    roles=mapping(archive,ap,work,wp,actor)
    need(c2['format']==DA.RECIPE and c2['job_set']==wp and c2['pack']==ap and c2['actor']==actor and c2['canonical_entity']==work['entity'] and c2['state']==work['state'] and c2['holds']==[] and c2['art_approved'] is False and c2['production_release'] is False,'wrong current observed C2 recipe source/role/actor')
    need(not c2['design_set'].get('approval') and not c2['character_sheet'].get('approval'),'old creative approval copied into current unsigned recipe')
    c2got={}
    for x in c2['bindings']:
        k=('design-view-materialized',x['role'],'','');r=roles.get(k)
        need(r is not None and k not in c2got and x['raw']==r['candidate'] and x['job']==r['job'],'wrong current C2 view/measurement binding');c2got[k]=x
    need(set(c2got)=={k for k in roles if k[0]=='design-view-materialized'},'missing current observed C2 role')
    from assets import historical_character_observation as HCO
    need(gp['kind']==HCO.GEOM and geometry['format']==HCO.GEOM_RULE and geometry['model'] is None and geometry['provider_authorized'] is False and geometry['component_basis']['state']==work['state'] and geometry['component_basis']['source_record']==work['current_source'],'foreign current C3 geometry or provider work')
    gg={}
    for j in geometry['jobs']:
        k=('component-materialized',j['role'],j['side'],j['view']);need(k in roles and k not in gg and j['subject']['actor']==actor and j['subject']['canonical_entity']==work['entity'],'foreign/duplicate current component geometry role');gg[k]=j
    need(set(gg)=={k for k in roles if k[0]=='component-materialized'},'missing actual current historical component geometry role')
    multi=c3['multiview'];need(c3['format']==CC.RECIPE and c3['art_approved'] is False and c3['production_release'] is False and multi['candidate_pack']==wp and multi['job_set']==gp and multi['actor']==actor and multi['state']==work['state'] and not c3['base_catalog'].get('approval'),'old or foreign C3 recipe approval/geometry')
    c3got={}
    for e in multi['entries']:
        k=('component-materialized',e['role'],e['side'],e['view']);j=gg.get(k);r=roles.get(k)
        need(j is not None and r is not None and k not in c3got and e['raw']==r['candidate'] and e['job']==j['id'] and e['component']==j['component'],'foreign old/duplicate current observed component geometry');c3got[k]=e
    need(set(c3got)==set(gg),'current C3 role observation missing')
    return dict(C2=[dict(role=list(k),candidate=roles[k]['candidate'],observation_job=roles[k]['job'],materialized_role=c2got[k]['file']) for k in sorted(c2got)],C3=[dict(role=list(k),candidate=roles[k]['candidate'],observation_job=roles[k]['job'],current_geometry_job=gg[k]['id'],materialized_role=c3got[k]['art']['file']) for k in sorted(c3got)])
