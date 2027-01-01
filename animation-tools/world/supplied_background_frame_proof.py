"""Separate post-render source/ordered-frame proof, not draft BPP adoption.

A source-view plan, cross-view mapping or independently reviewed background
plate is not final occlusion. This successor requires current independently
verified actual source coverage, every native NOC view, and actual rendered
pixel/independent observer records. No final-film/release approval.
"""
from pathlib import Path
import numpy as np
from finish import production_cels as PC,production_cel_worker as CW,background_observation as V
from world import native_background_coverage as NBC,background_gate as BG,supplied_background_adoption as SBA,supplied_background_projection as SBP
from render import native_occlusion_record as N,environment_visual as EV,environment_recipe as ER,depth_rank_consumer as D,raster_provenance as RPV,proof_on_record as RPO,observed_render as OR,optical_qualification as Q,optical_parts as OP
from studio import media_authority as MA,role_output as RO,signer as SG
from studio.manifest import Manifest
from motion import worker as W
KIND='supplied-background-frame-proof'
WORKER='world/supplied_background_frame_proof.py'
RULES=KIND+'-1'
BASE=['renderrequest','background-requests','background-observation','background-plate-catalog',ER.KIND,'bloodshotlayers']
BS=['bloodshot-render-candidate','rendered']
OPT=[Q.SOURCE,Q.EXECUTION,Q.REVIEW,Q.KIND,OP.KIND]
need=PC.need;wait=PC.wait
def declaration(id):
    need(PC.AD.ident(id),'exact source/frame proof output identity required')
    return dict(id=id,kind=KIND,path=RO.scoped(id,KIND+'.json'))
def roles(kinds):
    need(kinds[:len(BASE)]==BASE,'exact source coverage and ordered layer roles required')
    t=kinds[len(BASE):]
    mode='bloodshot' if t[:len(BS)]==BS else 'optical' if t[:len(OPT)]==OPT else None
    need(mode is not None,'actual renderer and independent observer roles required')
    rest=t[len(BS if mode=='bloodshot' else OPT):]
    need(rest and all(k==N.KIND for k in rest),'all native occlusion observations required')
    return mode

def exact_frames(q):
    frames={}
    for rate,z in q['rates'].items():
        need(rate in ('24','48','60') and z['fps']==[int(rate),1] and z['frames_n']==len(z['frames'])>0,'wrong exact native rate roster')
        for n,e in enumerate(z['frames']):
            need(type(e['n']) is int and e['n']==n and type(e['i']) is int and e['i']>=0 and isinstance(e['shot'],str) and e['shot'],'wrong native frame/tick')
            frames[rate,n]=dict(rate=rate,n=n,i=e['i'],shot=e['shot'])
    need(frames,'empty native frame roster');return frames

def source_rows(q,qref,plan,planref,obs,cat,catref,package,ledger,records,background):
    """Pure exact metadata join. No actual current witness granted here."""
    want=exact_frames(q);rates=set(q['rates']);n=q['size'][0]*q['size'][1]
    need(plan['format']==NBC.PLAN+'-1' and obs['format']==NBC.OBS+'-2' and obs['plan']==planref and obs['inputs']==plan['inputs'] and plan['inputs']['background-plate-catalog']==catref and set(plan['rates'])==set(obs['rates'])==rates and obs['authority']=='EXACT_BACKGROUND_SOURCE_ART_PIXELS_ONLY_NOT_FINAL_COMPOSITE' and obs['production_release'] is False,'foreign all-rate independently witnessed source coverage')
    need(package['inputs']['renderrequest']==qref and package['inputs']['background-plate-catalog']==catref,'foreign native environment surface package')
    need(ledger['request']==q['id'] and ledger['inputs']==q['inputs'] and set(ledger['rates'])==rates and q['layers'][0]==background,'wrong exact ordered renderer layer ledger')
    by={};views={};plates={x['id']:x for x in cat['plates']}
    need(len(plates)==len(cat['plates'])>0,'duplicate or empty target plate catalog')
    for p in plates.values():
        need(p['approval']['format'] in (SBA.PLATE_OWNER,SBP.PLATE_OWNER) and p['asset']==BG.pin(records[p['id']]),'not independently adopted supplied target source plate')
    plate_rows=[x for x in package['observations'] if x['asset']['kind']=='plate'];pkg={x['asset']['id']:x for x in plate_rows}
    need(len(pkg)==len(plate_rows) and set(pkg)==set(plates),'missing/foreign observed target source package plate')
    planned=set()
    for row in plan['rows']:
        k=(row['shot'],row['i']);need(k not in views,'duplicate source view target tick')
        views[k]=row
        for u in row['uses']:
            key=(u['rate'],u['frame']);need(key in want and key not in planned and (u['shot'],u['i'])==k==(want[key]['shot'],want[key]['i']),'extra/missing/duplicate source plan use');planned.add(key)
    need(planned==set(want),'complete source plan use roster required')
    for r in obs['frames']:
        u=r['use'];key=(u['rate'],u['frame']);need(key not in by and key in want,'missing/duplicate/foreign source frame')
        e=want[key];z=views[e['shot'],e['i']]
        need(u in z['uses'] and (u['i'],u['shot'])==(e['i'],e['shot']) and r['plate']==z['plate'] and r['observation']==z['observation'] and r['known']==n and r['unknown']==0 and W.ishex(r['rgba_sha256']),'wrong/missing source view, ownership or independently observed pixel scope')
        p=plates[r['plate']['id']];x=pkg[p['id']]
        need(r['plate']==PC.pin(records[p['id']])==x['asset'] and (p['guide_shot'],p['guide_i'])==(e['shot'],e['i']) and x['rgba_sha256']==r['rgba_sha256'],'foreign camera source or unverified texture reuse')
        # Exact background raster and catalog are direct selected roles.
        l=ledger['rates'][key[0]][key[1]];need(all(l[k]==e[k] for k in ('n','i','shot')) and [v['id'] for v in l['layers']]==q['layers'],'wrong ordered layer/frame roster')
        b=l['layers'][0]['raster'];a=records[b['id']]
        need(a['kind']=='bloodshot-raster' and not a['draft'] and b['sha256']==a['sha256'] and PC.selected(a)==[qref['id'],p['id'],catref['id']],'different target source raster or unapproved source kind')
        by[key]=dict(**e,plate=r['plate'],source_observation=r['observation'],source_rgba_sha256=r['rgba_sha256'],background_raster=PC.pin(a),layers={x['id']:x['raster'] for x in l['layers']})
    need(set(by)==set(want) and all(len(ledger['rates'][rate])==len(q['rates'][rate]['frames']) for rate in rates) and set(views)=={(e['shot'],e['i']) for e in want.values()},'incomplete exact all-rate target source and ordered layers')
    return by

def noc_rows(rows,qref,pkgref,records,docs,actor_layers):
    """Exact per-rate, native shot/tick, source package and actor raster join."""
    expected={(r['rate'],r['shot'],r['i']):key for key,r in rows.items()};got={}
    need(len(expected)==len(rows),'duplicate native rate/tick')
    for aid,d in docs.items():
        a=records[aid];k=(d['rate'],d['shot'],d['i']);need(k in expected,'foreign native occlusion frame');key=expected[k];r=rows[key]
        need(key not in got and a['kind']==N.KIND and not a['draft'] and a['shot']==d['shot'] and a['frames']==[d['i'],d['i']] and d['format']==N.FORMAT and d['request']==qref and d['package']==pkgref and d['authority']=='INDEPENDENT_OCCLUSION_MEASUREMENT_ONLY','duplicate/foreign actual occlusion scope')
        eid=d['environment_observation']['id'];need(records[eid]['kind']==EV.KIND and d['environment_observation']==PC.pin(records[eid]) and {qref['id'],pkgref['id'],eid}<=set(PC.selected(a)),'foreign actual environment layer observation')
        b={x['layer']:x['raster'] for x in d['actors']};need(set(b)==set(actor_layers) and len(b)==len(d['actors']) and all(b[j]==PC.pin(records[r['layers'][j]['id']]) and b[j]['sha256']==r['layers'][j]['sha256'] for j in actor_layers),'occlusion actor raster differs from ordered layer')
        got[key]=aid
    need(set(got)==set(rows),'incomplete independently observed occlusion rate/frame roster')
    return got

def current_witness(m,a,gate,rule=None):
    from policy import POLICY
    from gateset import witness_rows
    v=POLICY['gates'][a['kind']][gate];rows=witness_rows(m,a['id'],a['version'],a['fp'],gate,v)
    wait(rows and all(x['verdict']=='PASS' for x in rows if rule is None or x['rule']==rule) and (rule is None or any(x['rule']==rule for x in rows)) and not any(x['verdict']=='FAIL' for x in rows),'current exact independent '+gate+' witness absent or unresolved')
    return rows

def derive(m,c,rec,ids,guards,o):
    MA.active(KIND);MA.require(m,c.project,KIND,o)
    need(Path(m.trust).resolve()==Path(SG.PINNED).resolve(),'actual source/frame verification requires enrolled production trust')
    mode=roles([rec[i][1]['kind'] for i in ids]);need(all(rec[i][1]['kind']=='code' for i in guards),'source/frame proof code-only guards')
    PC.approved(c,m,[*ids,*guards]);qi,pl,ob,ca,pk,le=ids[:6];nids=ids[6+len(BS if mode=='bloodshot' else OPT):]
    q,F=D.verified_request(m,c,rec,qi);r=lambda i:RPV.jd(rec,i);a=lambda i:rec[i][1];pin=lambda i:PC.pin(a(i));records={i:x[1] for i,x in rec.items()}
    current_witness(m,a(pl),'visual','NBC-01');current_witness(m,a(ob),'production-visual','NBC-02')
    current_witness(m,a(ca),'visual-art','EAR-03')
    p=F['layerplan'];background=p['layers'][0]['id'];need(p['layers'][0]['kind']=='background','no exact ordered background role')
    by=source_rows(q,pin(qi),r(pl),pin(pl),r(ob),r(ca),pin(ca),r(pk),r(le),records,background)
    nc=noc_rows(by,pin(qi),pin(pk),records,{i:r(i) for i in nids},[l['id'] for l in p['layers'] if l['kind']=='part'])
    if mode=='bloodshot':
        ci,oi=ids[6:8];C,O=r(ci),r(oi)
        need(PC.selected(a(ci))==[qi,le] and {ci,le}<=set(PC.selected(a(oi))) and O['format']=='rendered-2','foreign rendered observer or candidate lineage')
        for rule in ('RPO-01','RPO-02','RPO-03','RPO-04'):current_witness(m,a(ci),'render-proof',rule)
        current_witness(m,a(ci),'render-raster-provenance');current_witness(m,a(oi),'rendered','OR-01')
        need(set(C['rates'])==set(O['rates'])==set(q['rates']),'renderer or independent observed rate roster differs')
    else:
        si,ei,ri,ki,oi=ids[6:11];S,E,Qd,O=(r(i) for i in (si,ei,ki,oi))
        need(S['request']==pin(qi) and S['baseline']==pin(le) and E['request']==pin(qi) and E['source']==pin(si) and Qd['request']==pin(qi) and Qd['baseline']==pin(le) and Qd['source']==pin(si) and Qd['execution']==pin(ei) and Qd['review']==pin(ri) and O['request']==pin(qi) and O['baseline']==pin(le) and O['source']==pin(si) and O['execution']==pin(ei) and O['review']==pin(ri),'foreign optical ordered renderer/observer proof')
        current_witness(m,a(ki),'optical-qualification')
        frames=lambda x:{(z['clock']['rate'],z['clock']['n']):z for z in x['frames']}
        ss,ee=frames(S),frames(E);qq={(z['rate'],z['n']):z for z in Qd['frames']}
        need(set(ss)==set(ee)==set(qq)==set(by) and len(S['frames'])==len(E['frames'])==len(Qd['frames'])==len(by),'missing/duplicate optical actual source/render frames')
    out=[]
    from gateset import Ctx
    for key,z in sorted(by.items(),key=lambda x:(int(x[0][0]),x[0][1])):
        ni=nc[key];current_witness(m,a(ni),'production-depth','OMP-OCCLUSION');current_witness(m,a(ni),'native-occlusion','NOC-01')
        MA.active(KIND)
        R,L,holds,line=N.inputs(Ctx(c.root,c.project,rec[ni][0],m=m,id=ni))
        wait(not holds and R['display_known'].all() and not R['geometry_unknown'] and not R['underlying_environment_unknown'].any() and not any(x.any() for x in R['underlying_unknown'].values()) and not any(x.any() for x in R['underlying_depth_overlap'].values()),'independent background/actor depth/order or hidden source pixels still unresolved')
        N.depth_passes(L,R) # exact independently composed per-pixel order
        need(V.digest(L[EV.BACKGROUND]['rgba'])==z['source_rgba_sha256'],'independently observed environment receiver differs from exact approved ordered source plate')
        rgba=V.digest(R['rgba']);bgr=V.digest(R['rgba'][:,:,[2,1,0]])
        if mode=='bloodshot':
            rate,n=key;f=C['rates'][rate][n];v=O['rates'][rate]['frames'][n]
            need(all(f[k]==z[k] for k in ('n','i','shot')) and v['frame']==n and v['i']==z['i'] and v['shot']==z['shot'] and v['image']['sha256']==f['image_sha256'] and v['observed']['source']=='observer','independent actual frame observation differs from ordered renderer')
            wait(f['decoded_bgr_sha256']==bgr,'actual ordered renderer differs from independently depth-composited source (including unmodeled effects/light); no approval')
            actual=f['decoded_bgr_sha256'];observed=W.sha(W.canon(v))
        else:
            s,e,qual=ss[key],ee[key],qq[key]
            need(s['occlusion']==pin(ni) and s['baseline_frame_sha256']==rgba and e['decoded_rgba_sha256']==s['approved_frame_sha256']==qual['decoded_rgba_sha256'] and all(s['clock'][k]==z[k] and e['clock'][k]==z[k] for k in ('n','i','shot','rate')),'foreign actual optical source or independent depth-order baseline')
            actual=e['decoded_bgr_sha256'];observed=qual['review_frame_sha256']
        out.append(dict(**{k:z[k] for k in ('rate','n','i','shot','plate','source_observation','background_raster')},occlusion=pin(ni),independent_composite_rgba_sha256=rgba,actual_decoded_bgr_sha256=actual,independent_renderer_observation_sha256=observed))
    if mode=='bloodshot':need(all(len(C['rates'][r])==len(O['rates'][r]['frames'])==q['rates'][r]['frames_n'] for r in q['rates']),'extra actual rendered or observed frames')
    return dict(format=RULES,renderer=mode,inputs=[pin(i) for i in ids],frames=out,authority='EXACT_CURRENT_INDEPENDENT_SUPPLIED_SOURCE_ORDERED_FRAME_PROOF_ONLY',production_release=False)

def stage(m,root,project,selected,guards,output,o,*,approved_media=False):
    need(approved_media is True,'signed actual supplied source/frame proof scope required')
    MA.active(KIND);MA.require(m,project,KIND,o);need(o==declaration(o['id']),'wrong supplied source/frame output')
    hits=[s for s in project['stages'] if s.get('run')==['{py}',WORKER,KIND] and s.get('makes')==[o]]
    need(len(hits)==1 and hits[0]['inputs']==list(selected) and not hits[0].get('diagnostic') and not hits[0].get('guard_inputs'),'wrong actual supplied source/frame producer')
    p=CW.attempt_folder(m,output);live,c,rec=CW.selected_tree(m,root,project,selected,guards)
    d=derive(live,c,rec,selected,guards,o);raw=W.canon(d)+b'\n';MA.active(KIND);W.atomic_output(p,{o['path']:raw})
    CW.snapshot_same(live,c,rec,selected,guards);MA.active(KIND);need(derive(live,c,rec,selected,guards,o)==d and W.sha((p/o['path']).read_bytes())==W.sha(raw),'current supplied frame proof changed')
    return dict(format=RULES,mode=KIND,output=dict(o,sha256=W.sha(raw)),selected=[PC.pin(rec[i][1]) for i in selected],guards=[PC.pin(rec[i][1]) for i in guards],authority=d['authority'],production_release=False)

def gate(c):
    a=c.m.d['artifacts'][c.id]
    def row(v,msg):return [dict(rule='SBFP-01',verdict=v,entity=c.id,shot='all',unit='artifact',units=[c.id] if v=='PASS' else [],missing=[] if v=='PASS' else [c.id],observed=str(msg),expected='complete actual independently observed supplied source/ordered renderer frame roster; no final film release',evidence=dict(kind='measured' if v=='PASS' else 'declared',source='current independently witnessed native coverage/occlusion/render/readback',checker=WORKER,checker_version=RULES,artifact=c.id,version=a['version'],fingerprint=a['fp'],sha256=a['sha256']))]
    try:
        MA.active(KIND);o=SBA.HA.require_read_scope(c.m,c.project,c.id,WORKER,KIND)
        m=Manifest(c.m.path,project=c.m.project,trust=c.m.trust);rec=PC.exact(m,c,c.id);need(rec[c.id][0]==Path(c.file).resolve(),'foreign frame proof record')
        ids=PC.noncode(a,rec);d=derive(m,c,rec,ids,PC.guarded(a),o)
        need(PC.same(d,RPV.jd(rec,c.id)),'actual source/frame proof differs from current independent replay');MA.active(KIND);need(rec==PC.exact(m,c,c.id),'source/frame proof changed')
        return row('PASS','complete exact current independent source/ordered renderer frame proof, not release')
    except (PC.Hold,MA.Refused,SBA.HA.Hold) as e:return row('NEEDS REVIEW',e)
    except (Exception,SystemExit) as e:return row('FAIL',e)
REGISTRY=[dict(id='SBFP-01',family='world',department='visual-qc',purpose='complete independently witnessed supplied/cross-view target background and actual ordered renderer frame proof',applies_to=['studio'],checker=WORKER+':gate',inputs=[KIND,*BASE,N.KIND,*BS,*OPT],unit='artifact',tolerance='exact all-rate source plate, renderer order, independently observed current occlusion and decoded frame; no unresolved pixels',tolerance_source='actual current signed source and independent native renderer/source observations',severity='blocking',controls=[],no_control_reason='no actual authorized rendered source frame or independent observation exercised',faults=['supplied_background_frame_proof:test_two_exact_rosters_and_stale_missing_source','supplied_background_frame_proof:test_refuses_before_access','supplied_background_profile:test_inert_registered_consumer_guard_refuses_before_pixels'])]

def consumer_guard(m,request,renderer,guards,mode,*,explicit=False):
    """Current exact post-render witness required by source mode OR actual
    adopted/projection plate ancestry. No JSON, media or provider access.
    Reuse the independently registered witness; do not reobserve pixels here.
    """
    A=m.d['artifacts'];need(mode in ('bloodshot','optical'),'unsupported supplied background final consumer')
    cats=[i for i in m._all_upstream(request) if A[i]['kind']=='background-plate-catalog']
    plates={p['id'] for i in cats for p in A[i]['parents'] if A[p['id']]['kind']=='plate'}
    selected_source={i for i in plates if SBA.supplied_plate(A[i],A) or SBP.projected_plate(A[i],A)}
    found=[i for i in guards if A[i]['kind']==KIND]
    if not explicit and not selected_source and not found:return []
    wait(len(cats)==1 and plates and selected_source==plates,'exact independently adopted supplied target-only source catalog required')
    wait(len(found)==1,'current exact independent all-rate supplied source/ordered frame proof required')
    i=found[0];a=A[i];need(not a['draft'],'draft supplied background frame proof cannot guard final consumption')
    ids=[j for j in PC.selected(a) if A[j]['kind']!='code'];need(roles([A[j]['kind'] for j in ids])==mode,'foreign source/frame proof renderer')
    want=[request,*renderer]
    actual=[ids[0],*ids[6:6+len(renderer)]]
    need(actual==want and ids[3]==cats[0],'supplied source/frame proof belongs to other current request/candidate/observer')
    for p in a['parents']:
        need(all(p[k]==A[p['id']][k] for k in ('version','fp','sha256')),'stale current supplied frame proof dependency')
    current_witness(m,a,KIND,'SBFP-01')
    return found
