"""Distinct whole-prop ordinary scene and post-candidate readback.

Technical renderer eligibility never depends on its own future output.
Independent prop region observation is downstream. No current enrollment.
"""
from pathlib import Path
import numpy as np
from motion import preview_visual as PV
from finish import production_cels as PC,production_cel_worker as CW
from render import ordinary_prop_ledger as LED,ordinary_prop_raster as OPR,prop_raster_requests as PR,proof_on_record as RP,raster_provenance as RPV,worker as RW
from motion import worker as W
from studio import media_authority as MA
from assets import historical_character_archive as HA
from fractions import Fraction
SCENE=LED.SCENE_MODE
CANDIDATE='ordinary-prop-render-candidate'
PROOF='ordinary-prop-render-readback'
WORKER='render/ordinary_prop_proof.py'
RULES='ordinary-prop-proof-4'
need=PC.need;wait=PC.wait;same=PC.same

def declaration(kind,id):
    need(kind in (SCENE,CANDIDATE,PROOF) and PC.AD.ident(id),'invalid exact prop production role')
    return dict(id=id,kind=kind,path=id+'/'+kind+'.json')

def scene_record(q,ledger,request_pin,ledger_pin,req_pin,scenes,cache):
    need(request_pin['kind']=='renderrequest' and ledger_pin['kind']==LED.KIND and req_pin['kind']==PR.KIND,'foreign scene role')
    need(ledger['request']==request_pin and ledger['prop_requests']==req_pin and set(scenes)==set(q['rates']),'foreign prop scene')
    rows={};used=set()
    for r,(slots,commands) in scenes.items():
        frames=q['rates'][r]['frames'];need(len(commands)==len(frames) and len(slots)==len(set(slots)) and set(slots)<=set(cache),'foreign scene frame/raster slots')
        used.update(slots)
        rows[r]=dict(slots=slots,commands=commands,clock=frames)
    # Transparent verified raster sources are also in the cache even if never painted.
    need(all(v[2]==0 for k,v in cache.items() if k not in used),'unreferenced visible raster')
    return dict(format=RULES,kind=SCENE,request=request_pin,ledger=ledger_pin,prop_requests=req_pin,size=q['size'],rates=rows,
        images={k:dict(sha256=v[0],visible_pixels=v[2],opaque=v[3]) for k,v in cache.items()},
        authority='TECHNICAL_PROP_HYBRID2_COMMANDS_ONLY',production_release=False)

def native_roster(q):
    out={}
    for r,row in q['rates'].items():
        need(r in ('24','48','60'),'unsupported rate');fps=int(r)
        rows=[]
        for n,e in enumerate(row['frames']):
            need(type(e['n']) is int and type(e['i']) is int and e['n']==n and 240%fps==0 and e['i']==n*(240//fps),'wrong native clock')
            t=Fraction(n,fps);rows.append(dict(n=n,i=e['i'],shot=e['shot'],time=[t.numerator,t.denominator],t_ns=n*1000000000//fps))
        out[r]=rows
    return out

def frame_readback(q,ledger,requests,receipt,read_source,read_final):
    """Independent numerical compositing, exact frame and prop alpha/rank.
    Callbacks return decoded arrays; this pure helper is not approval.
    Actual registered gate uses fixed authorized readers, not caller callbacks.
    """
    need(receipt['format']==RULES and receipt['kind']==CANDIDATE and receipt['size']==q['size'] and receipt['request']==ledger['request'] and receipt['prop_requests']==ledger['prop_requests'],'foreign candidate receipt')
    expected=native_roster(q);need(set(receipt['rates'])==set(expected),'missing candidate export rates')
    req={(x['clock']['rate'],x['clock']['n']):x for x in requests['frames']};need(len(req)==len(requests['frames']),'duplicate current request frame')
    rows=[];same_native={};same_actors={}
    for r,rr in expected.items():
        need(len(receipt['rates'][r])==len(rr)==len(ledger['rates'][r]),'incomplete final prop frame roster')
        for e,got,f in zip(rr,receipt['rates'][r],ledger['rates'][r]):
            need(all(got[k]==v for k,v in e.items()) and got['path']==r+'/f'+str(e['n'])+'.png' and PC.hx(got['image_sha256']) and PC.hx(got['decoded_bgr_sha256']),'foreign frame clock/file')
            need(f['clock']==dict(rate=r,**{k:e[k] for k in ('n','i','shot')}) and f['order']==[z['id'] for z in f['layers']],'wrong current layer scope')
            need((r,e['n']) in req,'missing exact prop requests')
            units=req.pop((r,e['n']))['props']
            needs={u['logical']:u for u in units};need(len(needs)==len(units) and set(needs)=={z['id'] for z in f['layers'] if z['kind']=='prop'},'missing/extra whole prop layer')
            arrays=[]
            for z in f['layers']:
                a=read_source(z['raster']);d=LED.measurement(a)
                need(a.shape==(q['size'][1],q['size'][0],4) and d['decoded_bgra_sha256']==z['measurement']['decoded_bgra_sha256'] and d['visible_pixels']==z['measurement']['visible_pixels'],'actual source raster changed')
                arrays.append(a)
            dst,exact=RP.composite(arrays)
            raw,actual=read_final(got)
            need(raw==got['image_sha256'] and actual.dtype==np.uint8 and actual.shape==dst.shape and W.sha(np.ascontiguousarray(actual).tobytes())==got['decoded_bgr_sha256'],'actual candidate output bytes/pixels mismatch')
            delta=np.abs(actual.astype(np.int16)-dst.astype(np.int16));need(not np.any(delta[exact]) and not np.any(delta[~exact]>1),'actual final ordered prop composite differs')
            # The prop-aware branch bypasses legacy RPO.compare. Require
            # exact source actor-layer identity and actual visible geometry
            # on common native ticks here too. No visibility/pose comparison
            # between different native timestamps or inferred BRDF.
            blocked=np.zeros(actual.shape[:2],bool);actor_scope={}
            for z,a in reversed(list(zip(f['layers'],arrays))):
                if z['kind']=='part':
                    vis=(a[:,:,3]>0)&~blocked
                    actor_scope[z['id']]=dict(drawn_i=z.get('drawn_i'),source_pixels=W.sha(np.ascontiguousarray(a).tobytes()),visible_mask=W.sha(np.ascontiguousarray(vis).tobytes()),visible_composite=W.sha(np.ascontiguousarray(actual[vis]).tobytes()))
                blocked|=a[:,:,3]==255
            identity=dict(shot=e['shot'],show=f['show'],parts=actor_scope)
            wait(e['i'] not in same_actors or same(same_actors[e['i']],identity),'same native tick actor source layer or visible composite changes with export rate')
            same_actors[e['i']]=identity
            for k,u in sorted(needs.items()):
                i=f['order'].index(k);alpha=arrays[i][:,:,3];need(np.any(alpha==255) and np.all((alpha==0)|(alpha==255)),'whole isolated prop alpha unresolved')
                # Independently derived expected visible support after known
                # opaque foreground layers. Partial alpha on prop is unclear.
                vis=alpha==255
                for a in arrays[i+1:]:
                    overlap=vis&(a[:,:,3]>0);wait(not np.any(overlap&(a[:,:,3]<255)),'partial foreground opacity requires independent optical proof');vis&=a[:,:,3]==0
                owner=u['scope']['owner'];contact=u['scope']['held_contact']
                wait(not owner or (type(owner) is dict and owner.get('mode')=='rest' and owner.get('owner') is None),'whole-grip contact requires independent source hands/actual observer')
                need(type(contact) is dict and contact.get('mode')=='rest' and contact.get('contact') is None and contact.get('hold') is None,'unexpected unsupported held contact')
                # Export FPS is a sampling choice, not permission to repaint
                # the same source prop at the same exact native tick, pose,
                # shot, camera and scene lighting. Distinct approved PNG file
                # IDs/encoding are fine; independently decoded BGRA, actual
                # visible pixels and same source coordinates must agree.
                # Never compare different native ticks or infer light/BRDF.
                scope=u['scope'];key=(e['i'],k)
                colour=W.sha(np.ascontiguousarray(actual[vis]).tobytes())
                identity=dict(shot=e['shot'],prop=scope['prop'],faces=scope['faces'],transform=scope['native_transform'],owner=owner,camera=scope['camera'],source_pixels=W.sha(np.ascontiguousarray(arrays[i]).tobytes()),visible_mask=W.sha(np.ascontiguousarray(vis).tobytes()),visible_colour=colour)
                wait(key not in same_native or same(same_native[key],identity),'same native tick prop source shape/material/color or independently decoded visibility changes with export rate')
                same_native[key]=identity
                rows.append(dict(clock=dict(rate=r,**e),logical=k,scope_sha256=u['scope_sha256'],source=u['scope']['source'],image_sha256=got['image_sha256'],decoded_bgr_sha256=got['decoded_bgr_sha256'],expected_amodal_sha256=W.sha(np.ascontiguousarray(alpha==255).tobytes()),expected_visible_sha256=W.sha(np.ascontiguousarray(vis).tobytes()),amodal_pixels=int((alpha==255).sum()),visible_pixels=int(vis.sum()),expected_visible_runs=PV.mask_runs(vis),authority='INDEPENDENT_TECHNICAL_COMPOSITION_NOT_BLIND_SEMANTIC_OBSERVATION'))
    need(not req,'foreign extra source frame scope')
    return rows

def stage(m,root,project,selected,guards,output,declared,*,mode,approved_media=False):
    need(approved_media is True,'signed actual private prop stage required');MA.active(mode);MA.require(m,project,mode,declared)
    need(declared==declaration(mode,declared['id']),'wrong exact ordinary prop output declaration')
    if mode==PROOF:
        from render import ordinary_prop_readback as V
        return V.stage(m,root,project,selected,guards,output,declared,approved_media=True)
    if mode!=SCENE:raise PC.Hold('distinct fixed isolated prop runtime coordinator required; no alternate candidate launch')
    p=CW.attempt_folder(m,output);live,c,rec=CW.selected_tree(m,root,project,selected,guards)
    by={rec[i][1]['kind']:i for i in selected};need(len(selected)==len(by)==3 and set(by)=={'renderrequest',LED.KIND,PR.KIND},'wrong selected prop scene roles')
    qi,li,pi=(by[k] for k in ('renderrequest',LED.KIND,PR.KIND));q=RPV.jd(rec,qi);L=RPV.jd(rec,li)
    scenes,cache=LED.prepare_scene(live,root,project,selected,guards,declared,approved_media=True)
    d=scene_record(q,L,PC.pin(rec[qi][1]),PC.pin(rec[li][1]),PC.pin(rec[pi][1]),scenes,cache);CW.snapshot_same(live,c,rec,selected,guards)
    raw=W.canon(d)+b'\n';W.atomic_output(p,{declared['path']:raw})
    try:CW.snapshot_same(live,c,rec,selected,guards);need((p/declared['path']).read_bytes()==raw,'prop scene metadata changed')
    except Exception:
        f=p/declared['path']
        if f.is_file() and not f.is_symlink() and f.read_bytes()==raw:f.unlink()
        raise
    return dict(format=RULES,mode=mode,output={**declared,'sha256':W.sha(raw)},production_release=False)

def gate(c):
    a=c.m.d['artifacts'][c.id];kind=a['kind']
    def row(rule,v,msg):
        return dict(rule=rule,verdict=v,entity=c.id,unit='prop-frame-proof',shot='all',units=[c.id] if v=='PASS' else [],missing=[c.id] if v!='PASS' else [],observed=str(msg)[:300],expected='actual independent current decoded prop region, source and exact native runtime; no renderer self-certification',evidence=dict(kind='measured' if v!='NEEDS REVIEW' else 'declared',checker=WORKER,checker_version=RULES,artifact=c.id,sha256=a['sha256'],version=a['version'],fingerprint=a['fp']))
    try:
        MA.active(kind);HA.require_read_scope(c.m,c.project,c.id,WORKER,kind)
        if kind==PROOF:
            from render import ordinary_prop_readback as V
            V.replay(c);return [row('OPPV-01','PASS','actual independent blind prop region observation and exact decoded source frame current; downstream OPL-02 amodal/contact/force proof remains mandatory')]
        if kind!=SCENE:return [row('OPL-02','NEEDS REVIEW','actual independently enrolled prop-aware isolated renderer and blind region/contact acquisition unavailable')]
        selected,guards=PC.selected(a),PC.guarded(a);m,ctx,rec=CW.selected_tree(c.m,c.root,c.project,selected,guards);by={rec[i][1]['kind']:i for i in selected};need(len(by)==len(selected)==3 and set(by)=={'renderrequest',LED.KIND,PR.KIND},'wrong exact scene roles')
        qi,li,pi=(by[k] for k in ('renderrequest',LED.KIND,PR.KIND));q=RPV.jd(rec,qi);L=RPV.jd(rec,li);o=declaration(SCENE,c.id)
        scenes,cache=LED.prepare_scene(m,c.root,c.project,selected,guards,o,approved_media=True)
        d=scene_record(q,L,PC.pin(rec[qi][1]),PC.pin(rec[li][1]),PC.pin(rec[pi][1]),scenes,cache)
        need(Path(c.file).resolve()==m.file(c.id).resolve() and W.sha(Path(c.file).read_bytes())==a['sha256'] and same(d,RPV.jd({c.id:(Path(c.file),a)},c.id)),'edited/stale scene metadata')
        CW.snapshot_same(m,ctx,rec,selected,guards);return [row('OPPS-01','PASS','actual independent source ledger/scene commands current; no actual rendering or semantic approval')]
    except (PC.Hold,MA.Refused,HA.Hold) as e:return [row('OPPS-01' if kind==SCENE else 'OPL-02','NEEDS REVIEW',e)]
    except Exception as e:
        from render.native_render_acquisition import Hold as ObserverHold
        return [row('OPPS-01' if kind==SCENE else 'OPL-02','NEEDS REVIEW' if isinstance(e,ObserverHold) else 'FAIL',e)]

REGISTRY=[dict(id=r,family='ordinary-prop-proof',department='render',purpose=p,applies_to=['prop','frame','layer'],checker=WORKER+':gate',inputs=['renderrequest',PR.KIND,LED.KIND,SCENE,CANDIDATE],unit='prop-frame-proof',tolerance='exact native current scope and independent actual decoded frame, no unknown semantic pass',tolerance_source='registered current source and independent blind visible capture',severity='blocking',controls=['f_ordinary_prop_proof:test_scene_scope'] if r=='OPPS-01' else ['f_ordinary_prop_proof:test_blind_visible_and_contact_boundary'] if r=='OPPV-01' else [],faults=['f_ordinary_prop_proof:test_wrong_actual_final_even_self_consistent_hash','f_ordinary_prop_proof:test_wrong_source_clock_omission','f_ordinary_prop_proof:test_same_native_tick_prop_source_continuity','f_ordinary_prop_proof:test_same_native_tick_actor_source_continuity','f_ordinary_prop_proof:test_no_live_candidate']) for r,p in [('OPPS-01','actual native exact prop scene metadata'),('OPPV-01','actual independently captured visible prop region only')]]
