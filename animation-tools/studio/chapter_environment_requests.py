"""Static ordinary chapter environment continuation, never an art approval.

The caller verifies exact current typed input pins and their same-scene
ancestry before producing these ID-only requests. The existing ordinary DG,
runner and source-review gates remain authoritative. No artifact bytes are read.
"""
from world import native_layout_authoring as NLA,environment_art_jobs as EJ
from studio import role_output as RO

EVIDENCE_ROLES={'picture-plan':'picture-plan','world-directives':'world-directives','actor-state-tracks':'actor-state-tracks'}
LOCAL_ROLES=('plan','stage','motion','camera')

def extend_local_requests(add,scene,source_id,chapter_authority_id,local,evidence_ids):
    """Append exact declared metadata stages using existing closed modes.

    `add(scene,suffix,mode,ids)` is the trusted continuation's static graph
    builder; `local` is its same-scene declared plan/stage/motion/camera map;
    `evidence_ids` are optional previously validated, non-draft current IDs.
    Missing prerequisites emit explicit holds; no material/visual bypass.
    """
    def need(ok,msg):
        if not ok:raise ValueError(msg)
    need(callable(add) and type(local) is dict and local.get('scene')==scene and type(evidence_ids) is dict and set(evidence_ids)<=set(EVIDENCE_ROLES),'exact same-scene environment request roles required')
    ids=[scene,source_id,chapter_authority_id]+[local[k] for k in LOCAL_ROLES if k in local]+list(evidence_ids.values())
    for i in ids:RO.scoped(i,'metadata.json')
    need(len(set(ids[1:]))==len(ids)-1,'duplicate or aliased environment input role')
    missing=[k for k in LOCAL_ROLES if k not in local]+[k for k in ('picture-plan','world-directives') if k not in evidence_ids]
    roles={};holds=[]
    if missing:
        holds.append('current same-scene environment prerequisite missing: '+', '.join(missing))
    else:
        p,s,m,c=(local[k] for k in LOCAL_ROLES);pic=evidence_ids['picture-plan'];wd=evidence_ids['world-directives']
        req=add(scene,'background-layout-request',NLA.REQUEST,[source_id,chapter_authority_id,p,s,m,c,pic,wd]);roles['background_layout_request']=req
        ret=add(scene,'background-layout-result',NLA.RESULT,[req]);roles['background_layout_result']=ret
        layout=add(scene,'background-layout',EJ.LAYOUT_MODE,[m,c,pic,req,ret]);roles['background_layout']=layout
        holds.append('independent current source layout owner and reviewer response required before background layout adoption')
        if 'actor-state-tracks' not in evidence_ids:holds.append('current same-scene actor state/prop continuity tracks missing for environment art work')
        else:
            roles['environment_art_work']=add(scene,'environment-art-work',EJ.KIND,[layout,m,c,pic,s,evidence_ids['actor-state-tracks'],ret])
            holds.append('actual independently approved source plate/prop artwork, all-rate background coverage and visual readback remain required')
    return dict(roles=roles,holds=holds,production_release=False,can_execute=False)
