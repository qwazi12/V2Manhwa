"""Declare each independent frame observation after the complete typed proof."""
from pathlib import Path

from studio import chapter_frame_requests as FR, typed_ledger_requests as L
from studio import typed_performance_requests as TP
from motion import worker as W

A,PC,RUN,need,SB=L.A,L.PC,L.RUN,L.need,FR.SB


def declarations(project,home,graph,scene,profile,z,ids,stages,pins,docs):
    need(profile['source_mode']=='typed-text' and scene['props']==[]
         and profile['render_mode']==project['render_mode']=='ordinary-prop'
         and scene['scene']==z['scene'] and ids[0]==z['render_request']
         and ids[5]==z['prop_raster_requests'],'wrong original frame scope')
    order,=[r for r in scene['orders'] if r['role']==SB.ACQ]
    frames=FR._packets(scene,graph,ids,stages,pins,docs)
    doc,pending,outputs=FR._declare(project,home,order,ids,frames)
    return doc,pending,outputs,frames


def after_complete(m,project,home,base_sha,stages,graph,scope,orders,roles,z):
    phase='Current signed typed scene and independent candidate observations required.'
    try:
        A.MA.active(A.MODE)
        home=Path(home).resolve()
        need(type(m) is A.D.Manifest and m.trust==A.MA.SG.PINNED.resolve()
             and m.project==project['name'] and PC.hash_ok(base_sha)
             and PC.digest(project)==scope['project_sha256']
             and graph==PC.project_structure(project,RUN.PL.POLICY,PC.ROOT,home),phase)
        row,=scope[L.T.R.TP.FIELD]
        scene,=orders['scenes']
        L.T.R.TP._match_scene(row,scene,orders['profile'])
        local=FR._graph(project,home)
        by,owners,selected,guards=local
        def one(kind):
            i,=[i for i,(_,o) in owners.items() if o['kind']==kind]
            return i
        cap=one(SB.NRA.CAP)
        proof=one(SB.OPA.ALL)
        acquisitions=[i for i,(_,o) in owners.items() if o['kind']==SB.ACQ]
        checked=[cap,proof,*acquisitions]
        pins=A._current(m,project,base_sha,stages,graph,checked)
        ids,sids=FR._parents(local,z,None,pins[cap],pins,m.d['artifacts'],typed_scene=scene)
        need(set(sids)<=set(scope['auxiliary']) and proof==ids[-2]
             and all(owners[i][0] in scope['auxiliary'] and list(selected[owners[i][0]])==ids
                     for i in acquisitions),phase)
        phase='Independent current empty roster, complete readback and native force required.'
        TP._witness(m,proof,'prop-amodal',SB.OPA.RULES,['OPA-04','OPL-02'])
        L.C._witness(m,one(SB.PP.PROOF),'prop-independent-readback','OPPV-01')
        L.C._witness(m,ids[4],'prop-layer-ledger','OPL-01')
        def envelope(i,kind,mode):
            f=m.file(i)
            need(f.suffix=='.json' and f.resolve()==f and f.is_relative_to(Path(m.root).resolve())
                 and f.stat().st_nlink==1 and f.stat().st_size<=L.T.R.CRC.MAX_JSON,phase)
            digest,raw=W.regular(str(f),'scene review metadata',capture=True)
            need(digest==pins[i]['sha256'],phase)
            return dict(pin=pins[i],raw=raw),W.exact_json(raw,'scene review metadata')
        docs=FR._authorized(m,project,local,pins,ids,sids,envelope)
        doc,pending,outputs,frames=declarations(project,home,local,scene,orders['profile'],z,ids,sids,pins,docs)
        need(set(acquisitions)==set(outputs)-{q['id'] for q in pending},phase)
        need(A._current(m,project,base_sha,stages,graph,checked)==pins,phase)
        A.MA.active(A.MODE)
        if not pending:
            from studio import typed_frame_proof_requests as proofs
            return proofs.after_acquisitions(m,project,home,base_sha,stages,graph,scope,
                                             orders,roles,z,ids,frames,outputs)
        phase='Independent signed frame acquisitions and exact scene masks required.'
        return doc,pending,[dict(scope=scene['scene'],reason=phase)]
    except (ValueError,TypeError,KeyError,AttributeError,IndexError,OSError,A.D.Blocked,
            RUN.Invalid,A.D.CEL.Hold,A.MA.Refused):
        return project,[],[dict(scope='typed-frames',reason=phase)]
