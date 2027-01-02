"""Exact native observed-render logical-layer -> registered raster provenance.

No pixels are generated or guessed. The actual ledger's independently replayed
raster/source gate is mandatory, then the native clock and held exposures are
independently reconstructed. Metadata-only helpers do not grant approval.
"""
from collections import defaultdict
from pathlib import Path
from fractions import Fraction
from manifest import Manifest
from render import proof_on_record as P,raster_provenance as RPV,request as RQ,bloodshot_layers as BL
from finish import production_cels as PC,cel_visual_review as CVR,cel_on_record as CEL
RULES='native-layer-provenance-6'

class Hold(ValueError):pass
def need(ok,msg):
    if not ok:raise ValueError(msg)
def pin(a):return {k:a[k if k!='fingerprint' else 'fp'] for k in ('id','version','fingerprint','sha256')}
def selected(a):return [r['id'] for r in a['parents']]
def exact(a,b):return P.exact(a,b)

def empty_parents(artifacts,ledger_id,request_id,packet_id,ledger):
    """Structural ancestry only. The live caller requires measured OPL-01."""
    from render import prop_raster_requests as PR
    a=artifacts[ledger_id]
    def one(kind):
        i,=[p for p in selected(a) if artifacts[p]['kind']==kind]
        return i
    work,layer=one(PR.PW.KIND),one(PR.PLS.KIND)
    def exact_pins(i,ids):
        parents=artifacts[i]['parents']
        need(len(parents)==len(ids) and set(selected(artifacts[i]))==ids,
             'substituted empty prop scope')
        for p in parents:
            v=artifacts[p['id']]
            need(v.get('draft') is False and p=={k:v[k] for k in ('id','sha256','fp','version')},
                 'stale or draft empty prop scope')
    exact_pins(packet_id,{request_id,work,layer})
    exact_pins(layer,{request_id,work})
    exact_pins(ledger_id,set(selected(a)))
    need(request_id in selected(artifacts[work]) and ledger['prop_measurements']==[]
         and not any(v['kind']=='prop' for frames in ledger['rates'].values()
                     for f in frames for v in f['layers'])
         and not any(artifacts[p]['kind']==PR.ORDINARY_RAW for p in selected(a)),
         'prop raster use conflicts with empty ledger')
    return {work,layer}


def scopes(q,M,X,LP,L,artifacts,ledger_id,request_id,job_lookup=None,*,prop_ledger=False):
    """Pure native ledger roster. job_lookup must independently supply the
    exact current selected production return/job record for a source part.
    Without live gate witnesses this return is only a structural candidate.
    """
    a=artifacts[ledger_id];need(a['kind']==('ordinary-prop-ledger' if prop_ledger else 'bloodshotlayers'),'wrong ledger artifact kind')
    prop_frames={};prop_direct=set()
    if prop_ledger:
        from render import ordinary_prop_ledger as OPL,prop_raster_requests as PR
        need(L['format']==OPL.FORMAT and L['version']==OPL.RULES and L['request']['id']==request_id and set(L['rates'])==set(q['rates']),'foreign typed ordinary prop ledger')
        pr=L['prop_requests'];pi=pr['id'];need(pi in selected(a) and artifacts[pi]['kind']==PR.KIND and all(pr[k]==artifacts[pi][k] for k in ('sha256','fp','version')),'foreign exact prop request parent')
        prop_direct.add(pi)
        if L.get('prop_measurements')==[]:
            prop_direct.update(empty_parents(artifacts,ledger_id,request_id,pi,L))
        for r,ff in L['rates'].items():
            for row in ff:
                key=(r,row['clock']['n']);need(key not in prop_frames,'duplicate prop native frame')
                prop_frames[key]=row
        L=L['base']
    direct=selected(a);need(request_id in direct and len(direct)==len(set(direct)),'request not unique selected ledger parent')
    need(L.get('format')==BL.FORMAT and L.get('request')==q['id'] and exact(L.get('inputs'),q['inputs']),'stale/foreign native ledger request')
    from finish.semantic_raster_binding import Exposure
    semantic=Exposure(X)
    groups=P.native(q,M,X,LP,L);layers=LP['layers'];seen=set();out={}
    for _,entries in sorted(groups.items()):
        for e in entries:
            P.expected_order(q,X,LP,e)
            k=(e['rate'],e['n']);need(k not in out,'duplicate native frame')
            logical={};refs=[];by={p['layer']:p for p in e['e']['parts']};drawn={}
            for layer,row in zip(layers,e['a']['layers']):
                lid=layer['id'];r=row['raster'];rid=r['id'];need(rid in direct and rid in artifacts,'unregistered/guard-only raster')
                ra=artifacts[rid];need(ra['kind']=='bloodshot-raster' and r['sha256']==ra['sha256'],'foreign/stale raster pin')
                need(not ra.get('draft') and len(selected(ra))==len(set(selected(ra))) and request_id in selected(ra),'draft or foreign raster request')
                roles={artifacts[i]['kind']:i for i in selected(ra)}
                need(len(roles)==len(selected(ra)),'ambiguous raster source types')
                info={'raster':pin(ra),'kind':layer['kind'],'actor':layer.get('actor'),'side':layer.get('side'),'part':layer.get('part')}
                expected=by.get(lid)
                if layer['kind']=='part':
                    need(set(roles)=={'renderrequest',PC.CEL_KIND,PC.RETURN_KIND},'native part requires exact typed production cel and return set')
                    cid=roles[PC.CEL_KIND];ret=roles[PC.RETURN_KIND];ca=artifacts[cid];draws=ca.get('draws') or {}
                    need(not ca.get('draft') and not artifacts[ret].get('draft') and (draws.get('actor'),draws.get('side'),draws.get('part'))==(layer['actor'],layer['side'],layer['part']),'native raster source wrong actor/side/part')
                    need(job_lookup is not None,'exact returned native job metadata unavailable')
                    j=job_lookup(cid,ret)
                    v=dict(actor=layer['actor'],side=layer['side'],part=layer['part'],layer=lid,shot=e['shot'],i=e['i'],drawn_i=expected['drawn_i'] if expected else None,drawing=e['s']['show'][layer['actor']],state=expected['state'] if expected else 'absent',expected=expected,canvas=q['size'])
                    need(draws.get('item')==j['id'] and all(k in j and exact(j[k],x) for k,x in v.items()) and dict(rate=e['rate'],frame=e['n'],i=e['i'],shot=e['shot']) in j['uses'] and exact(row.get('drawn_i'),v['drawn_i']),'returned cel was not authored for exact native layer/use/held exposure')
                    old=drawn.setdefault(layer['actor'],v['drawn_i']);need(old==v['drawn_i'],'actor layers disagree on exact held drawing')
                    perf=semantic.bind(j)
                    info.update(source=pin(ca),return_set=pin(artifacts[ret]),job=j['id'],drawn_i=v['drawn_i'],state=v['state'])
                    if perf is not None:info['source_performance']=perf
                    if 'source_appearance' in j:info['source_appearance']=j['source_appearance']
                elif layer['kind']=='background':
                    need(set(roles)=={'renderrequest','plate','background-plate-catalog'},'native background requires exact approved typed plate/catalog')
                    info.update(source=pin(artifacts[roles['plate']]),catalog=pin(artifacts[roles['background-plate-catalog']]))
                else:
                    if set(roles)=={'renderrequest','ordinary-auxiliary-recipe','ordinary-auxiliary-paint'}:
                        info.update(auxiliary_recipe=pin(artifacts[roles['ordinary-auxiliary-recipe']]),auxiliary_paint=pin(artifacts[roles['ordinary-auxiliary-paint']]))
                    else:info['unproven_role']=True
                need(lid not in logical and rid not in {x['id'] for x in refs},'ambiguous/reused raster identity across distinct logical layers of one frame')
                logical[lid]=info;refs.append(info['raster']);seen.add(rid)
            need(set(logical)==set(q['layers']),'incomplete logical frame layer roster')
            row=dict(rate=e['rate'],n=e['n'],i=e['i'],shot=e['shot'],logical=logical,layers=refs,drawn=drawn)
            if prop_ledger:
                f=prop_frames.pop(k,None);need(f is not None and f['clock']==dict(rate=e['rate'],n=e['n'],i=e['i'],shot=e['shot']) and f['show']==e['s']['show'] and f['order']==[v['id'] for v in f['layers']],'foreign exact native prop frame/held exposure')
                base=[v for v in f['layers'] if v['kind']!='prop'];need(set(logical)=={v['id'] for v in base} and all(v['raster']==dict(id=logical[v['id']]['raster']['id'],sha256=logical[v['id']]['raster']['sha256']) for v in base),'prop ledger substituted base actor/set source')
                ps={}
                for v in f['layers']:
                    if v['kind']!='prop':continue
                    rid=v['raster']['id'];need(v['id'].startswith('prop.') and v['id'] not in logical and v['id'] not in ps and rid in direct and rid not in seen and rid not in prop_direct,'foreign/aliased native whole-prop raster')
                    ra=artifacts[rid];need(ra['kind']==PR.ORDINARY_RAW and not ra.get('draft') and ra['sha256']==v['raster']['sha256'] and {request_id,pi}<=set(selected(ra)) and P.validhex(v['scope_sha256']),'wrong exact prop raster role/provenance')
                    src=[i for i in selected(ra) if artifacts[i]['kind']=='environment-prop-rgba'];need(len(src)==1 and set(selected(ra))=={request_id,pi,*src},'wrong independent whole-prop source role')
                    need(artifacts[src[0]]['sha256']==ra['sha256'],'prop source copy changed')
                    ps[v['id']]=dict(kind='prop',raster=pin(ra),source=pin(artifacts[src[0]]),scope_sha256=v['scope_sha256'],actor='set',side='C',part=v['id'])
                    prop_direct.add(rid)
                all_layers={**logical,**ps};need(set(f['order'])==set(all_layers) and len(f['order'])==len(all_layers),'prop ordered full source roster differs')
                row.update(logical=all_layers,layers=[all_layers[v]['raster'] for v in f['order']],prop_units=ps,actual_order=f['order'])
            out[k]=row
    need(not prop_frames and set(direct)==seen|{request_id}|prop_direct,'unused/foreign selected ledger parent')
    return out

def live(c,plan_path,motion_path,camera_path):
    """Exact registered output scope, independently rederived from selected inputs."""
    m=Manifest(c.m.path,project=c.m.project,trust=c.m.trust)
    rec=RPV.closure(m,c.id,c.project,c.root)
    ans=live_scope(c,m,rec,selected(rec[c.id][1]),plan_path,motion_path,camera_path)
    fresh=Manifest(m.path,project=m.project,trust=m.trust)
    need(RPV.closure(fresh,c.id,c.project,c.root)==rec,'native layer source closure changed')
    return ans

def live_scope(c,m,rec,direct,plan_path,motion_path,camera_path):
    """Same exact source-only replay before output registration. Caller must
    supply independently freshly resolved registered selected/guard closure
    (never arbitrary paths), and recheck closure after production."""
    from policy import POLICY
    from gateset import witness,witness_rows
    A=m.d['artifacts'];need(all(i in rec and rec[i][1]==A[i] for i in direct),'unregistered or changed selected scope')
    ledgers=[i for i in direct if A[i]['kind']=='bloodshotlayers']
    if len(ledgers)!=1:raise Hold('native LP rendered evidence requires one exact selected approved raster ledger')
    lid=ledgers[0];la=A[lid]
    if la.get('draft'):raise Hold('diagnostic raster ledger cannot authorize native rendered evidence')
    for g in ('bloodshot-pixels','raster-provenance'):
        rv=POLICY['gates']['bloodshotlayers'][g]
        if witness(m)(lid,la['version'],la['fp'],g,rv)!='PASS':raise Hold('current independent ledger '+g+' proof missing')
    try:PC.approved(c,m,[lid])
    except PC.Hold as ex:raise Hold(str(ex)) from ex
    qid,q=RPV.split_sources(None,rec,lid);need(not RQ.verify(m,POLICY,q) and not RQ.permitted(m,POLICY,qid),'native render request current source authority changed')
    expected={'layerplan':Path(plan_path).resolve(),'movement':Path(motion_path).resolve(),'camera':Path(camera_path).resolve()}
    for role,path in expected.items():
        i=q['inputs'][role]['id'];need(i in direct and rec[i][0]==path,'native request role disagrees with rendered selected input: '+role)
    F={k:RPV.jd(rec,q['inputs'][k]['id']) for k in RQ.ROLES};L=RPV.jd(rec,lid);cache={}
    def lookup(cid,ret):
        if ret not in cache:
            jid=RPV.one(A[ret],m,PC.JOB_KIND);D=RPV.jd(rec,jid)
            for role,qr in [('motion','movement'),('camera','camera'),('xsheet','xsheet'),('plan','layerplan')]:
                need(D['inputs'][role]==RPV.pin(A[q['inputs'][qr]['id']]),'returned job set belongs to another native request')
            from finish.semantic_raster_binding import Exposure
            Exposure(F['xsheet']).workorder(q,D)
            cache[ret]=D
        D=cache[ret];return CVR.job_for(A[cid],dict(format=CEL.JOBS,jobs=D['jobs']))
    out=scopes(q,F['movement'],F['xsheet'],F['layerplan'],L,A,lid,qid,lookup)
    from render import actor_material_palette as AMP
    AMP.bind(q,F['movement'],out,rec,qid)
    candidates=[i for i in direct if A[i]['kind']=='bloodshot-render-candidate']
    if len(candidates)!=1:raise Hold('native observed frame requires exact selected actual render candidate')
    ci=candidates[0];ca=A[ci];need(not ca.get('draft') and {lid,qid}<=set(selected(ca)),'render candidate belongs to other native request/ledger')
    # Only technical output identity is used here, not self-certifying
    # the final artistic/semantic verdict. A missing isolated execution
    # or independent raster proof remains an unwaivable hold.
    for g in ('isolated-execution','render-raster-provenance'):
        rv=POLICY['gates'][ca['kind']][g]
        if witness(m)(ci,ca['version'],ca['fp'],g,rv)!='PASS':raise Hold('actual candidate '+g+' witness missing')
    rv=POLICY['gates'][ca['kind']]['render-proof'];rows=witness_rows(m,ci,ca['version'],ca['fp'],'render-proof',rv)
    if not rows or not all(any(r.get('rule')==rule and r.get('verdict')=='PASS' for r in rows) for rule in ('RPO-02','RPO-03')):raise Hold('exact independent candidate frame/clock decode witnesses missing')
    D=RPV.jd(rec,ci);need(D.get('format')==P.FORMAT and set(D['rates'])==set(q['rates']),'candidate rate roster changed')
    base=rec[ci][0].parent;seen=set();readback={}
    for r,v in D['rates'].items():
        for x in v:
            key=(r,x['n']);e=out.get(key);need(e is not None and key not in seen and x['i']==e['i'] and x['shot']==e['shot'] and x['path']==f"{r}/f{x['n']}.png" and P.validhex(x['image_sha256']),'candidate actual frame roster differs')
            f=base/x['path'];need(f.resolve()==f and f.is_relative_to(base) and not any(z.is_symlink() for z in [f,*f.parents]),'candidate frame path escapes immutable generation')
            raw=P.safe_bytes(f,P.MAX_PNG);need(len(raw)==x['bytes'] and P.sha(raw)==x['image_sha256'],'candidate actual frame bytes changed')
            seen.add(key);readback[f]=x['image_sha256'];e['candidate_image']=dict(path=f.relative_to(m.root).as_posix(),sha256=x['image_sha256'],width=x['width'],height=x['height']);e['candidate']=pin(ca);e['ledger_id']=lid
    need(seen==set(out),'candidate image identity coverage incomplete')
    from render import native_nonactor_observation as NNO
    for e in out.values():
        if not any(x.get('unproven_role') for x in e['logical'].values()):e['nonactors'],e['nonactor_holds']=NNO.aliases(e,rec)
    if any(x.get('unproven_role') for e in out.values() for x in e['logical'].values()):raise Hold('native shadow/set/effects typed source provenance not built; no complete observed frame mapping')
    need(all(P.sha(P.safe_bytes(f,P.MAX_PNG))==h for f,h in readback.items()),'native candidate bytes changed while scoping')
    return out

def binding(scope,frame):
    """Check exact frame/clock and actual bound raster roster; no self-proof."""
    need(type(frame.get('frame')) is int and type(frame.get('i')) is int and frame['frame']==scope['n'] and frame['i']==scope['i'] and frame.get('shot')==scope['shot'],'observed frame foreign native clock')
    fps=frame.get('fps')
    need(type(fps) in (int,list) and (type(fps) is int or len(fps)==2 and all(type(v) is int for v in fps) and fps[1]>0),'invalid observed native fps')
    need(Fraction(*fps) if isinstance(fps,list) else Fraction(fps),'invalid observed rate')
    need((Fraction(*fps) if isinstance(fps,list) else Fraction(fps))==Fraction(scope['rate']),'foreign observed native rate')
    if 'candidate_image' in scope:
        image=frame.get('image') or {};need(all(image.get(k)==v for k,v in scope['candidate_image'].items()),'observed frame is not exact independently verified candidate image')
    need(exact((frame.get('bound_to') or {}).get('layers'),scope['layers']),'observed frame bound to other raster roster/version')
    observed=(frame.get('observed') or {}).get('parts') or [];ids=[x.get('id') for x in observed]
    need(len(ids)==len(set(ids)),'duplicate observed part identity')
    for x in observed:
        lid=x.get('id');info=scope.get('nonactors',{}).get(lid) or scope['logical'].get(lid)
        if info is None:continue # ordinary/optical exact observed roster gates decide extras independently
        if info['kind']!='part' and lid not in scope.get('nonactors',{}):continue
        # A blind enrolled observer cannot know renderer artifact IDs.
        # Independent native scope supplies that association outside its raw
        # signed receipt. Any actual label it does supply must be exact.
        if x.get('layer') is not None:need(x['layer']==info['raster']['id'],'observed part names foreign native raster')
    return scope
