"""Source plan identity for an already active ordinary prop scene worker.

Only the selected chapter audio boundary and the corresponding render
request guard may reach the whole chapter. Neither is a source of local
geometry. The bridge retains all its existing work, gate and media checks.
"""
from contextlib import nullcontext
from os.path import abspath
from pathlib import Path

from finish import production_cels as PC, chapter_local_audio_intent as LA
from motion import scene_ordinary_motion as SOM
from render import request_production as RP, prop_render_work as PW
from studio import chapter_global_source_scope as CG, scene_production_roles as S
from studio import lineage as LN, media_authority as MA, run as RUN
from world import source_proof as SP

need = PC.need


def _chapter(m,c,rec,wi,qi,work):
    """Validate every live edge first. Return metadata, never a grant."""
    need(c.project.get('render_mode')=='ordinary-prop','explicit ordinary prop profile required')
    live,D,_,full = SP._chapter_edges(m,c.project,[wi])
    A = live.d['artifacts']
    need(qi in full and all(i in rec and rec[i][1]==A[i] and not A[i]['draft'] and
         rec[i][0]==Path(abspath(live.file(i))) for i in full),
         'stale or missing current chapter prop tree')
    def kind(i):
        return A[i]['kind']
    def one(ids,k):
        return S.one_exact([i for i in ids if kind(i)==k],k)
    def selected(i):
        return S.semantic(live,i)
    def guarded(i):
        return S.semantic(live,i,True)
    def scoped(i,module,mode,output):
        st,_ = S.scoped_declaration(D,i,mode,module.WORKER,output['kind'],output)
        need(S.mode(st)==mode,'foreign chapter prop producer '+i)

    scoped(wi,PW,PW.MODE,PW.declaration(wi))
    # The request is the scoped chapter worker, never a supplied JSON root.
    from studio import role_output as RO
    scoped(qi,RP,RP.MODE,dict(id=qi,kind=RP.KIND,path=RO.scoped(qi,RP.PATH)))
    inputs = selected(wi)
    need(not guarded(wi) and one(inputs,RP.KIND)==qi,
         'prop work requires the actual selected local render request')
    roles,proof = RP.roles(rec,PC.selected(A[qi]),PC.guarded(A[qi]))
    need(RP.native_required_guards(c,rec,roles,PC.guarded(A[qi]))==(True,True),
         'exact chapter-local native render authority required')
    ci = one(guarded(qi),CG.KIND)
    stage = one(inputs,'stage')
    tracks = one(inputs,'actor-state-tracks')
    layout = one(inputs,'background-layout')
    art = sorted(i for i in inputs if kind(i)==PW.EAR.PROP_KIND)
    need(inputs=={qi,stage,tracks,layout,proof,*art} and kind(proof)==PW.PPP.KIND,
         'foreign or missing physical proof or prop work input')
    mid,cam,x,pic = (roles[k] for k in ('movement','camera','xsheet','layerplan'))
    references = dict(request=qi,layout=layout,physics=proof,stage=stage,tracks=tracks,
                      motion=mid,camera=cam,xsheet=x,picture=pic)
    pins = {k:PC.pin(A[i]) for k,i in references.items()}
    need(work['format']==PW.RULES and work['production_release'] is False and
         work['inputs']==dict(pins,art=[PC.pin(A[i]) for i in art]),
         'prop work references a foreign request, native input or artwork')
    need({mid,cam,stage,tracks}<=selected(proof) and {mid,cam,pic}<=selected(layout),
         'prop physics or layout does not select this scene')

    # The world helper permits only the local audio edge. Validate the
    # render request guard separately, keeping every OTHER semantic root.
    roots = sorted((inputs-{qi})|selected(qi)|(guarded(qi)-{ci}))
    pi,boundaries = SP._chapter_local_scope(live,c.project,roots)
    ai,shared = S.one_exact(boundaries,'selected local audio boundary')
    need(shared==ci and {i for i in full if ci in selected(i)}=={ai} and
         {i for i in full if ci in guarded(i)}=={qi},
         'foreign or additional whole-chapter source edge')
    shot = one(selected(x),'shot-plan')
    need(selected(x)=={pi,mid,shot} and selected(shot)=={pi,stage,mid,ai}
         and {mid,cam,x}<=selected(pic) and pi in selected(stage),
         'wrong local exposure, shot, audio, picture or stage')
    rigs = {i for i in selected(mid) if kind(i)=='skeleton'}
    for i,mode in ((mid,SOM.MOTION),(cam,SOM.CAMERA)):
        scoped(i,SOM,mode,SOM.declaration(mode,i))
        need(SOM.roles(mode,map(kind,selected(i))) and SOM.guard_roles(mode,map(kind,guarded(i)),len(rigs))
             and {pi,stage}<=selected(i) and {j for j in selected(i) if kind(j)=='skeleton'}==rigs,
             'foreign ordinary native motion or camera')
    need({j for j in selected(mid) if kind(j)=='articulation'}==
         {j for j in guarded(cam) if kind(j)=='articulation'} and
         mid in selected(cam) and one(selected(mid),SOM.CHAPTER_ACTOR)==
         one(selected(cam),SOM.CHAPTER_ACTOR),'camera selected another chapter actor or motion')
    return pi,ci,roots,roles,D


def source_plan_id(m,c,rec,wi,qi,work):
    """Called within native_context after the exact selected tree is approved."""
    A = m.d['artifacts']
    chapter = {CG.KIND,LA.KIND,CG.RT.PLAN,SOM.CHAPTER_ACTOR}
    if not (any(A[i]['kind'] in chapter for i in m._all_upstream(wi)) or
            any(st.get('run')==['{py}',CG.OP.WORKER,CG.OP.PLAN] for st in c.project['stages'])):
        # Preserve the existing selected-plan rule for typed and legacy work.
        plans = {i for i in m._upstream(wi) if rec[i][1]['kind']=='plan-2'}
        PC.wait(len(plans)==1,'whole prop independent class requires unique current source plan')
        need(plans=={i for i in m._all_upstream(wi) if A[i]['kind']=='plan-2'},
             'foreign guarded ordinary source plan')
        SP.require_local_scope(m,c.project,[wi])
        return next(iter(plans))

    pi,ci,roots,roles,D = _chapter(m,c,rec,wi,qi,work)
    # Enforce the independent plan, chapter coverage and local audio scopes
    # and live boundary witnesses. Metadata alone must never reach the reader.
    SP.require_local_scope(m,c.project,roots)
    for i,mode in ((wi,PW.MODE),(qi,RP.MODE),(pi,CG.OP.PLAN)):
        st,o = D[i]
        private = mode in RUN.MEDIA_MODES
        with MA.stage_scope(m,c.project,mode,o) if private else nullcontext():
            if private:MA.active(mode)
            need(LN.proven(m,i,st),'missing current chapter prop lineage receipt '+i)
            PC.approved(c,m,[i])
    hit = RP.chapter_scene_coverage(m,c,rec,roles,ci)
    need(hit['plan']==PC.pin(A[pi]),'render coverage selected a different ordinary plan')
    return pi
