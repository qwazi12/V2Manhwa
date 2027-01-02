"""Typed original visual admission from a checked scene record. No media access."""
from pathlib import Path

from studio import chapter_visual_requests as CV, typed_scene_record_requests as SR

A,PC,TP,RUN,need = SR.A,SR.PC,SR.TP,SR.RUN,SR.need
V,VM,VR = CV.V,CV.VM,CV.VR
GATES = {
    V.MODE: ('global-visual-admission','TSGVA-01'),
    VM.CLIP: ('global-visual-clip','TSGVC-01'),
    VM.MASTER: ('global-visual-master','TSGVM-01'),
    VR.MODE: ('global-visual-review','TSGVR-01'),
}


def orders_for(graph,row,local):
    """Reuse the original global visual planner with exact typed metric and clip IDs."""
    by,out,_,anc,selected,guards = graph
    owners = {o['id']:s for s,items in out.items() for o in items}
    scene = row['scene']
    clips = local['clips']
    metric = row['metric_work']
    record = local['scene_completion']
    cs = owners[record]
    need(local['scene']==scene and all(row[k]==local[k] for k in ('plan','motion','camera'))
         and set(clips)==set(map(str,CV.RATES)) and len(set(clips.values()))==len(clips)
         and owners[metric] in anc[cs]
         and by[cs]['makes']==[SR.CSCO.declaration(record)] and RUN.coordinator_mode(by[cs])==SR.CSCO.MODE
         and list(selected[cs])==[local[k] for k in SR.CSCO.ROLES]+[
             i for k in SR.CSCO.MANY for i in local[k]] and not guards[cs],
         'missing exact scene record or changed typed plan')
    obs = owners[local['rendered']]
    need([i for i,(_,o) in selected[obs].items() if o['kind']==V.PROP_VIDEO]
         ==[clips[str(r)] for r in CV.RATES] and all(owners[i] in anc[cs] for i in clips.values()),
         'wrong recorded native clip or delivery order')
    values = dict(native_obligation_intent=local['native_obligation_intent'],rendered=local['rendered'])
    values.update({'video_'+k:v for k,v in clips.items()})
    proposals = []
    def add(scope,label,mode,inputs,params=None):
        need(scope=='global' and mode in GATES,'wrong global visual producer')
        sid = 'typed-visual-'+PC.digest([metric,record,label,mode,inputs,params])[:36]
        deps = [owners[i] for i in inputs]
        need(len(set(deps))==len(deps) and sid not in inputs and
             (sid not in owners or owners[sid]==sid) and all(
             len(out[s])==1 and not by[s].get('diagnostic') for s in deps if s in by),
             'diagnostic or aliased visual predecessor')
        proposals.append(dict(id=sid,mode=mode,inputs=inputs,needs=deps,
                              params=dict(params or {},output_id=sid)))
        owners[sid] = sid
        return sid
    result = CV.extend_global_requests(add,metric,[dict(local,current_visual=values)],expected_scenes=[scene])
    need(result['production_release'] is result['can_execute'] is False
         and [q['mode'] for q in proposals]==[V.MODE,*([VM.CLIP,VM.MASTER,VR.MODE]*len(CV.RATES))],
         'missing global visual job or rate')
    return proposals,result['roles']


def replay(project,home,graph,proposals):
    """Never cross an unreviewed global source or rate boundary."""
    by,out = graph[:2]
    actual = [s for s,st in by.items() if any(o['kind'] in GATES for o in out[s])
              or any(w in st.get('run',()) for w in (V.WORKER,VM.WORKER,VR.WORKER))]
    need(project['render_mode']=='ordinary-prop' and PC.rates_of(project)==list(CV.RATES)
         and actual==[q['id'] for q in proposals[:len(actual)]],
         'wrong renderer or reordered, duplicate or unrelated whole-source declaration')
    doc,pending,_ = SR.V.FP.TW._replay(project,home,graph,proposals[:len(actual)+1],[])
    return doc,pending,actual


def after_record(m,project,home,base_sha,stages,graph,scope,orders,roles,z,ids,frames,outputs,local,sound):
    """Called only after the exact scene and independent sound witnesses were replayed."""
    phase = 'Signed single-scene completion and current independent sound evidence required.'
    try:
        A.MA.active(A.MODE)
        home = Path(home).resolve()
        need(type(m) is A.D.Manifest and m.trust==A.MA.SG.PINNED.resolve()
             and m.project==project['name'] and PC.hash_ok(base_sha)
             and graph==PC.project_structure(project,RUN.PL.POLICY,PC.ROOT,home)
             and scope['project_sha256']==PC.digest(project)
             and project['render_mode']==orders['profile']['render_mode']=='ordinary-prop'
             and orders['profile']['source_mode']=='typed-text',phase)
        row, = scope[TP.FIELD]
        scene, = orders['scenes']
        TP._match_scene(row,scene,orders['profile'])
        need(all(local[k]==sound['local'][k] for k in ('scene','motion','plan','shot_plan','effects_master'))
             and all(local[k]==z[k] for k in ('scene','motion','plan','picture','camera','state_join')),phase)
        proposals,visual = orders_for(graph,row,local)
        doc,pending,existing = replay(project,home,graph,proposals)
        record = local['scene_completion']
        need(set([record,*existing])<=set(scope['auxiliary']) and not set(GATES)&set(scope['bindings']),phase)
        checked = [record,sound['global_roles']['audio_master'],*existing]
        pins = A._current(m,project,base_sha,stages,graph,checked)
        need(all(pins[i]==p for i,p in sound['pins'].items()),phase)
        SR.V.FP.C._witness(m,record,'chapter-scene-completion','CSCO-01')
        for i in existing:
            kind = pins[i]['kind']
            gate,rule = GATES[kind]
            phase = 'Current independent '+gate+' witness required.'
            if kind==VR.MODE:
                from studio import typed_performance_requests as performance
                performance._witness(m,i,gate,VR.RULES,[rule])
                need(A.NRS.witness_default(m,i,gate) and not m.findings(i,gate,rule_version=VR.RULES),phase)
            else:
                SR.V.FP.C._witness(m,i,gate,rule)
        need(A._current(m,project,base_sha,stages,graph,checked)==pins,phase)
        A.MA.active(A.MODE)
        if pending:
            q, = pending
            phase = 'Current independent '+q['mode']+' evidence required.'
            if q['mode']==VR.MODE:
                from studio import typed_review_handoff as H
                phase = H.pending(doc,home,q)['reason']
        else:
            from studio import typed_final_requests as TF
            return TF.after_visual(m,project,home,base_sha,stages,graph,scope,orders,local,sound,visual)
        return doc,pending,[dict(scope=scene['scene'],reason=phase)]
    except (ValueError,TypeError,AttributeError,KeyError,IndexError,OSError,A.D.Blocked,
            RUN.Invalid,A.D.CEL.Hold,A.MA.Refused):
        return project,[],[dict(scope='typed-global-visual',reason=phase)]
