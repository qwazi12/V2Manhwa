"""Whole-frame optical successor -> distinct depth-ranked Bloodshot source plan.

Optical raster already contains base/actors/effects. It replaces the complete
prior rank stack for that exact native frame; it is never an additional draw
layer, nor a relabelled legacy rank raster. Future source-read authorization
and independent actual optical pixel/semantic review are required. No media
writer, renderer invocation, CLI or production readiness.
"""
import sys,re
from pathlib import Path
from fractions import Fraction
from types import MappingProxyType
ROOT=Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT),str(ROOT/'studio')]
import signer as SG,observer as OB
from finish import production_cels as PC,production_cel_worker as CW
from render import native_optical_consumer as C,environment_rank_consumer as ERC,depth_rank_consumer as D,ranked_candidate as RC,worker as RW,bloodshot_scene as BS,isolated_backend as IB,raster_provenance as RPV
from world import background_plan as B
from studio import media_authority as MA
RULES='optical-successor-provider-1';KIND='optical-successor-provider'
REVIEW='native-optical-pixel-review';INTENT='native-optical-pixel-review-intent';MODE=KIND
REVIEW_RULE='OSP-VIS-01';INTENT_RULE='OSP-INTENT-01';RULE='OSP-01';HOLD='OSP-02'
# Actual optical visual/semantic observer enrollment is explicitly absent.
CAPABILITIES=MappingProxyType({})
need=PC.need

def units(recipe):
    """Coverage of the complete final optical frame, not just effect center."""
    out=['native-clock','receiver-preserved','source-actor-identity','source-state-and-causality','source-palette-and-light','complete-optical-depth-order']
    for r in recipe['rows']:
        if r['status']=='RIGID_NOT_EFFECT':continue
        out += [r['id']+':source-appearance',r['id']+':visible-or-occluded-coverage',r['id']+':material-color-alpha']
    need(len(out)==len(set(out)),'duplicate optical semantic review unit')
    return sorted(out)

def review_facts(project,doc,a,role):
    return SG.facts(action='review-optical-successor-pixels',project=project,artifact=a['id'],version=a['version'],fingerprint=a['fp'],sha256=a['sha256'],gate='optical-pixel-'+role,rule='OSP-VIS-01',rule_version=RULES,entity=a['id'],unit='optical-semantic-review',units=doc['units'],decision='PASS',evidence=B.digest({k:v for k,v in doc.items() if k not in ('owner','reviewer')}))

def review_shape(doc,candidate,recipe_ref,style,receiver,recipe,clock,decoded,*,allow_unknown=False):
    PC.keys(doc,'format candidate recipe style_proof receiver_proof clock decoded_rgba_sha256 units observations capability observer owner reviewer authority','independent optical pixel review')
    need(doc['format']==REVIEW+'-1' and doc['candidate']==candidate and doc['recipe']==recipe_ref and doc['style_proof']==style and doc['receiver_proof']==receiver and doc['clock']==clock and doc['decoded_rgba_sha256']==decoded and doc['authority']=='INDEPENDENT_ACTUAL_OPTICAL_PIXEL_AND_SEMANTIC_REVIEW_ONLY','foreign optical pixel review image/source/clock')
    expected=units(recipe);need(doc['units']==expected and isinstance(doc['observations'],list) and [x.get('id') for x in doc['observations']]==expected,'missing/foreign independent optical semantic coverage')
    for z in doc['observations']:
        PC.keys(z,'id verdict evidence','actual optical observation')
        need(z['verdict'] in ('OBSERVED_MATCH','UNKNOWN','MISMATCH') and isinstance(z['evidence'],str) and z['evidence'].strip(),'invalid actual optical observation')
        need(z['verdict']!='MISMATCH','independent observed optical semantic/pixel mismatch '+z['id'])
        if not allow_unknown:PC.wait(z['verdict']=='OBSERVED_MATCH','independent optical observation unknown '+z['id'])
    need(isinstance(doc['capability'],str) and doc['capability'],'missing independent optical capability')
    return expected

def review_signatures(m,doc,a):
    signers=[]
    for role in ('owner','reviewer'):
        s=doc[role];PC.wait(s is not None,'missing independent optical pixel '+role+' signature')
        want=review_facts(m.project,doc,a,role)
        need(isinstance(s,dict) and set(s)==set(SG.FORM)|{'sig'} and all(s.get(k)==v for k,v in want.items() if k not in ('signer','key_id','event','time')) and not SG.counts({k:s[k] for k in SG.FORM},s['sig'],m.trust,role,m.ledger()),'untrusted or stale independent optical visual review')
        signers.append(s['key_id'])
    need(signers[0]!=signers[1],'optical owner and independent reviewer must differ')

def verify_review(m,doc,a,recipe_ref,style,receiver,recipe,clock,decoded):
    """No signatures alone fill missing observed optical pixels."""
    expected=review_shape(doc,PC.pin(a),recipe_ref,style,receiver,recipe,clock,decoded,allow_unknown=True);review_signatures(m,doc,a)
    PC.wait(all(z['verdict']=='OBSERVED_MATCH' for z in doc['observations']),'independent optical observation unresolved')
    observer=CAPABILITIES.get(doc['capability']);PC.wait(observer is not None,'actual optical pixel/semantic observer capability not enrolled')
    r=doc['observer'];need(isinstance(r,dict) and r.get('receipt',{}).get('observer')==observer and r.get('parts')==doc['observations'],'not exact raw independent optical observation')
    ok,why=OB.trusted(r,a['sha256'],clock,dict(candidate=PC.pin(a),recipe=recipe_ref,style=style,receiver=receiver,decoded_rgba_sha256=decoded),expected)
    PC.wait(ok,'actual optical observer outcome unavailable: '+why)

def source_frame(key,base,candidate,review,recipe,style_proof,receiver_proof,decoded):
    """Pure exact source roster join, no raster bytes. The caller must obtain
    reviewed current source/decoded witnesses before calling this helper."""
    PC.keys(key,'rate n i shot','native frame key')
    need(all(base[k]==v for k,v in key.items()) and base.get('passes') and [p['rank'] for p in base['passes']]==list(range(len(base['passes']))),'missing/foreign baseline rank frame')
    need(recipe['environment_rank']==base['environment_plan'] and receiver_proof['base_rgba_sha256']==base['rgba_sha256'],'optical successor from other base or lighting/material version')
    need(recipe['receiver']==receiver_proof['receiver'] and recipe['geometry']==style_proof['geometry'],'optical source geometry/receiver proof differs')
    need(candidate['kind']==C.KIND and review['kind']==REVIEW and PC.hx(decoded),'wrong successor/review role or decoded hash')
    need(base['hidden_clean_underpaint_unknown_pixels']==0 and base['display_unknown_pixels']==0,'baseline has unresolved clean receiver/display')
    PC.wait(not recipe['actor_coverage_unknown'],'actor coverage/depth not independently known')
    need(style_proof['source_recipe_sha256']==B.digest(recipe),'optical style proof differs from exact successor recipe')
    # Exactly one complete opaque replacement. No baseline ranks draw here;
    # all their pins are preserved for source history and audit.
    return dict(**key,base_environment_plan=base['environment_plan'],old_rank_provenance=[p['raster'] for p in base['passes']],base_rgba_sha256=base['rgba_sha256'],optical_candidate=candidate,review=review,recipe_sha256=B.digest(recipe),expected_rgba_sha256=decoded,
        passes=[dict(rank=0,raster=candidate,role='COMPLETE_OPAQUE_OPTICAL_SUCCESSOR')],holds=list(base['holds']))

def mapping(q,F,rows):
    """Actual Bloodshot hybrid2 full-canvas draw grammar and exact local/global
    timing. Reuse the existing renderer's native roster and resource bounds.
    Only typed optical successors can be drawable slots; not original ranks.
    Metadata plan only, no backend execution authority."""
    w,h=q['size'];need(type(w) is int and type(h) is int and w*9==h*16 and 16<=w<=3840,'unsupported native hybrid2 canvas')
    wanted=D.expected_frames(q,F);need(set(rows)==set(wanted),'missing/foreign optical successor native frame')
    roster=RW.roster(q,F['movement']);output={};used=set()
    for rate in sorted(roster,key=int):
        fps=int(rate);chunks=[];slots=[];draw_rows=[];frames=[]
        def flush():
            nonlocal slots,draw_rows,frames
            if frames:
                desc=dict(rate=rate,chunk=len(chunks),first_native_frame=frames[0]['n'],last_native_frame=frames[-1]['n'],slots=slots,draw_rows=draw_rows,frames=frames,logical_canvas=[960,540],scene_name='scene-'+rate+'.txt')
                chunks.append(dict(desc,digest=B.digest(desc)));slots=[];draw_rows=[];frames=[]
        for f in roster[rate]:
            key=(rate,f['n']);r=rows[key];need(all(r[k]==v for k,v in wanted[key].items()),'wrong native optical successor scope')
            p=r['optical_candidate'];need(r['passes']==[dict(rank=0,raster=p,role='COMPLETE_OPAQUE_OPTICAL_SUCCESSOR')] and p['kind']==C.KIND and p['id'] not in used and p not in r['old_rank_provenance'],'duplicate/old rank draw would double-composite receiver')
            used.add(p['id'])
            if len(slots)>=BS.MAX_IMAGES or len(frames)>=BS.MAX_FRAMES:flush()
            slots.append(p);draw_rows.append(' '.join(map(str,[1,len(slots),960,540,0,0,1,0,1,0])))
            n=len(frames);t=Fraction(n,fps)
            frames.append(dict(**f,local_n=n,local_time=[t.numerator,t.denominator],local_t_ns=n*1_000_000_000//fps,expected_rgba_sha256=r['expected_rgba_sha256'],optical_candidate=p,pixel_review=r['review'],base_environment_plan=r['base_environment_plan'],old_rank_provenance=r['old_rank_provenance'],source_recipe_sha256=r['recipe_sha256']))
        flush();need([x['n'] for c in chunks for x in c['frames']]==list(range(len(roster[rate]))),'optical successor timing coverage differs');output[rate]=chunks
    return dict(format=RULES,request=q['id'],inputs=q['inputs'],size=q['size'],rates=output,production_eligible=False,execution_ready=False,authority='OPTICAL_SUCCESSOR_HYBRID2_METADATA_ONLY',holds=['ranked isolated Bloodshot backend and output pixel equivalence not enrolled','base actor shadows/other omitted effects and final optical visual/semantic production approval remain separate'])

def scene_bytes(chunk,job):
    """Same existing Bloodshot scene-text core, with distinct typed full-frame
    optical slot identity and content-addressed source paths. No file access."""
    need(all(p['kind']==C.KIND for p in chunk['slots']) and len(chunk['slots'])==len(chunk['frames'])==len(chunk['draw_rows']),'wrong optical successor slots')
    for n,row in enumerate(chunk['draw_rows'],1):
        need(row==' '.join(map(str,[1,n,960,540,0,0,1,0,1,0])),'double composite/foreign optical scene draw')
    return RC.scene_bytes(chunk,job)

def declaration(o):
    need(isinstance(o,dict) and set(o)=={'id','kind','path'} and o['kind']==KIND and isinstance(o['id'],str) and o['id'] and o['path']=='optical-successor-provider.json','exact optical successor provider metadata required');return o

def auth(m,project,o):
    MA.active(MODE);MA.require(m,project,MODE,o);declaration(o)

def technical_witness(m,rec,id,kind,gate,rule,rv):
    from studio import gateset as GS
    a=rec[id][1];need(a['kind']==kind and a.get('draft') is True,'wrong current diagnostic source kind')
    rows=GS.witness_rows(m,id,a['version'],a['fp'],gate,rv)
    PC.wait(rows is not None,'current independent source replay witness absent: '+id)
    passes=[x for x in rows if x['rule']==rule and x['verdict']=='PASS'];PC.wait(len(passes)==1,'technical source replay failed or held: '+id)
    return passes[0]

def receipt(m,part,project):
    from studio import lineage as LIN
    a=m.d['artifacts'][part];hits=[s for s in project['stages'] if any(o['id']==part for o in s.get('makes',[]))]
    need(len(hits)==1,'missing actual source stage receipt');status,why=LIN.broken(m,part,hits[0]);need(not status,'stale/unproven optical source runner receipt: '+why)
    f=m.root.joinpath(*Path(a['path']).parts[:3])/LIN.RECEIPT
    import json
    return json.loads(f.read_text())['worker_proof']

def prepare(m,root,project,selected,guards,o):
    """Future signed diagnostic source read; compile the complete replacement
    frame roster only after independent current source and pixel review."""
    auth(m,project,o)
    hits=[s for s in project['stages'] if s.get('makes')==[o] and s.get('run')==['{py}','render/optical_successor.py',MODE] and s.get('diagnostic') is True]
    need(len(hits)==1 and hits[0]['inputs']==list(selected),'owner optical successor scope differs')
    live,c,rec=CW.selected_tree(m,root,project,selected,guards)
    need(all(rec[i][1]['kind']=='code' for i in guards),'optical successor implementation guard only')
    roles=[rec[i][1]['kind'] for i in selected];n=roles.count(C.KIND);z=roles.count(REVIEW)
    need(n>0 and z==n and roles==['renderrequest',ERC.LEDGER,IB.EXE_KIND]+[C.KIND]*n+[REVIEW]*z,'exact request, all-frame environment ledger, executable, optical candidates and independent reviews')
    qi,li,exe=selected[:3];q,F=D.verified_request(live,c,rec,qi);qref=PC.pin(rec[qi][1])
    PC.approved(c,live,[exe])
    from gateset import Ctx
    ev=IB.executable_gate(Ctx(root,project,rec[exe][0],m=live,id=exe));need(ev and all(x['verdict']=='PASS' for x in ev),'actual renderer executable identity failed')
    technical_witness(live,rec,li,ERC.LEDGER,'environment-rank-ledger',ERC.RULE,ERC.RULES);receipt(live,li,project)
    base=RPV.jd(rec,li);need(base['request']==qref and base['authority']=='PRIVATE_ENVIRONMENT_RANK_LEDGER_ONLY','foreign base environment rank ledger')
    by={(rate,r['n']):r for rate,rows in base['rates'].items() for r in rows};want=D.expected_frames(q,F)
    need(set(by)==set(want) and all(all(by[k][x]==v for x,v in want[k].items()) for k in want),'incomplete base rank coverage')
    reviews={}
    for j in selected[3+n:]:
        a=rec[j][1];record=RPV.jd(rec,j);need(record['status']=='INDEPENDENT_ACTUAL_PIXEL_REVIEW_ONLY' and not record['holds'] and record['production_eligible'] is False,'optical pixel review held');d=record['review'];rid=d['candidate']['id'];need(rid not in reviews and rid in selected[3:3+n] and d['candidate']==PC.pin(rec[rid][1]) and a.get('draft') is True,'foreign/duplicate optical pixel review')
        reviews[rid]=(a,d)
    out={}
    for rid in selected[3:3+n]:
        a=rec[rid][1];p=technical_witness(live,rec,rid,C.KIND,'native-optical-raster',C.RULE,C.RULES)
        match=re.search(r'decoded_rgba_sha256=([a-f0-9]{64})$',p['observed']);need(match is not None,'independent decoded optical digest missing');decoded=match.group(1);need(receipt(live,rid,project)['decoded_rgba_sha256']==decoded,'optical worker and independent decode witness differ')
        parents=PC.selected(a);need(len(parents)==4 and parents[0]==qi,'optical candidate source roles differ');_,ri,si,vi=parents
        need([rec[x][1]['kind'] for x in parents]==['renderrequest',R_KIND(),C.STYLE_PROOF,C.RECEIVER_PROOF],'foreign optical candidate source type')
        C.approved_input_proofs(live,c,rec,si,vi);r=RPV.jd(rec,ri);C.schedule(r);gd=RPV.jd(rec,r['geometry']['id']);clock=dict(shot=gd['shot'],frame=gd['frame'],i=gd['i'],fps=int(gd['rate']))
        key=(gd['rate'],gd['frame']);need(key in want and key not in out and (a.get('shot'),a.get('frames'))==(gd['shot'],[gd['i'],gd['i']]),'foreign native optical candidate frame')
        rev,d=reviews[rid];prior=PC.selected(rev);need(prior[:4]==[rid,ri,si,vi] and len(prior)==5 and rec[prior[4]][1]['kind']==INTENT and PC.same(d,RPV.jd(rec,prior[4])),'independent optical pixel review selected lineage differs')
        verify_review(live,d,a,PC.pin(rec[ri][1]),PC.pin(rec[si][1]),PC.pin(rec[vi][1]),r,clock,decoded)
        PC.wait(c.found(rev['id'],'independent-optical-pixel-review')=='PASS','current independent optical pixel-review gate not enrolled or held')
        out[key]=source_frame(want[key],by[key],PC.pin(a),PC.pin(rev),r,RPV.jd(rec,si)['claim'],RPV.jd(rec,vi)['claim'],decoded)
    result=mapping(q,F,out)
    auth(live,project,o);_,_,now=CW.selected_tree(live,root,project,selected,guards);need(now==rec,'optical successor source ancestry changed')
    return dict(result,request_pin=qref,base_ledger=PC.pin(rec[li][1]),executable=PC.pin(rec[exe][1]),source_roster_sha256=B.digest([out[k] for k in sorted(out)]))

def R_KIND():return C.R.KIND

def stage(m,root,project,selected,guards,output,declared,*,approved_media=False):
    """Future source-read metadata stage only. Existing pixel/semantic review
    gate and independent backend are absent; no actual execution path."""
    from motion import worker as MW
    from render import native_raster_worker as W,proof_on_record as P
    need(approved_media is True,'code-only: optical successor source ancestry reads disabled')
    auth(m,project,declared);folder=CW.attempt_folder(m,output);d=prepare(m,root,project,selected,guards,declared)
    raw=MW.canon(d)+b'\n';auth(m,project,declared);f=W.atomic_stage(m,folder,declared['path'],raw)
    again=prepare(m,root,project,selected,guards,declared);auth(m,project,declared)
    need(PC.same(d,again) and f.resolve()==f and f.is_file() and not f.is_symlink() and P.sha(f.read_bytes())==P.sha(raw),'optical source provider plan changed')
    return dict(format=RULES,mode=MODE,output=dict(id=declared['id'],kind=KIND,path=declared['path'],sha256=P.sha(raw)),selected=[PC.pin(m.d['artifacts'][i]) for i in selected],guards=[PC.pin(m.d['artifacts'][i]) for i in guards],must_register_draft=True,production_eligible=False,authority='PRIVATE_OPTICAL_SUCCESSOR_PROVIDER_METADATA_ONLY')

def intent_shape(doc):
    PC.keys(doc,'format candidate recipe style_proof receiver_proof clock decoded_rgba_sha256 units observations capability observer owner reviewer authority','external optical pixel review intent')
    need(doc['format']==REVIEW+'-1' and doc['authority']=='INDEPENDENT_ACTUAL_OPTICAL_PIXEL_AND_SEMANTIC_REVIEW_ONLY','wrong external optical pixel review intent authority')
    def pin(x,k):
        return isinstance(x,dict) and set(x)=={'id','kind','version','fp','sha256'} and isinstance(x['id'],str) and x['id'] and type(x['version']) is int and x['version']>0 and x['kind']==k and PC.hx(x['fp']) and PC.hx(x['sha256'])
    need(all(pin(doc[x],k) for x,k in [('candidate',C.KIND),('recipe',C.R.KIND),('style_proof',C.STYLE_PROOF),('receiver_proof',C.RECEIVER_PROOF)]) and PC.hx(doc['decoded_rgba_sha256']),'invalid source pins')
    need(isinstance(doc['units'],list) and doc['units'] and all(isinstance(x,str) and x for x in doc['units']) and doc['units']==sorted(set(doc['units'])) and isinstance(doc['observations'],list) and [x.get('id') for x in doc['observations']]==doc['units'],'invalid external optical unit roster')
    for x in doc['observations']:
        PC.keys(x,'id verdict evidence','external actual optical observation')
        need(x['verdict'] in ('OBSERVED_MATCH','UNKNOWN','MISMATCH') and isinstance(x['evidence'],str) and x['evidence'].strip(),'invalid optical review observation')
    for role in ('owner','reviewer'):
        PC.wait(isinstance(doc[role],dict) and set(doc[role])==set(SG.FORM)|{'sig'},'missing signed actual optical review structure')
    return doc

def review_declaration(o):
    need(isinstance(o,dict) and set(o)=={'id','kind','path','shot','frames','fps'} and o['kind']==REVIEW and isinstance(o['id'],str) and re.fullmatch('[A-Za-z0-9][A-Za-z0-9._-]{0,63}',o['id']) and type(o['fps']) is int and o['fps'] in (24,48,60) and isinstance(o['frames'],list) and len(o['frames'])==2 and type(o['frames'][0]) is int and o['frames'][0]>=0 and o['frames'][0]==o['frames'][1] and isinstance(o['shot'],str) and o['shot'] and o['shot']!='all','exact scoped optical pixel review declaration required')
    need(o['path']==f"{REVIEW}/{o['id']}-{o['fps']}-{o['frames'][0]}.json",'wrong exact optical pixel review path');return o

def review_auth(m,project,o):
    MA.active(REVIEW);MA.require(m,project,REVIEW,o);review_declaration(o)

def prepare_review(m,root,project,selected,guards,o):
    """Independently signed current pixel/semantic review import, metadata only.
    Missing external observer remains HELD; no actual source pixel read here
    beyond authorized stable source lineage hashing in standard runner."""
    review_auth(m,project,o)
    hits=[s for s in project['stages'] if s.get('makes')==[o] and s.get('run')==['{py}','render/optical_successor.py',REVIEW] and s.get('diagnostic') is True]
    need(len(hits)==1 and hits[0]['inputs']==list(selected),'owner optical review scope differs')
    live,c,rec=CW.selected_tree(m,root,project,selected,guards)
    need(all(rec[i][1]['kind']=='code' for i in guards) and [rec[i][1]['kind'] for i in selected]==[C.KIND,C.R.KIND,C.STYLE_PROOF,C.RECEIVER_PROOF,INTENT],'exact candidate, recipe, two source proofs and external signed intent required')
    rid,ri,si,vi,ii=selected;a=rec[rid][1];need(PC.selected(a)[1:]==[ri,si,vi] and a.get('draft') is True and not rec[ii][1].get('draft'),'wrong candidate external review lineage')
    p=technical_witness(live,rec,rid,C.KIND,'native-optical-raster',C.RULE,C.RULES);match=re.search(r'decoded_rgba_sha256=([a-f0-9]{64})$',p['observed']);need(match is not None,'current independent decoded optical digest missing')
    decoded=match.group(1);need(receipt(live,rid,project)['decoded_rgba_sha256']==decoded,'actual decoded witness and candidate stage receipt differ')
    C.approved_input_proofs(live,c,rec,si,vi)
    r=RPV.jd(rec,ri);gd=RPV.jd(rec,r['geometry']['id']);clock=dict(shot=gd['shot'],frame=gd['frame'],i=gd['i'],fps=int(gd['rate']))
    need((clock['shot'],clock['i'],clock['fps'])==(o['shot'],o['frames'][0],o['fps']) and a.get('shot')==o['shot'] and a.get('frames')==o['frames'],'foreign actual optical review clock')
    raw=intent_shape(RPV.jd(rec,ii));review_shape(raw,PC.pin(a),PC.pin(rec[ri][1]),PC.pin(rec[si][1]),PC.pin(rec[vi][1]),r,clock,decoded,allow_unknown=True);review_signatures(live,raw,a)
    holds=[]
    try:verify_review(live,raw,a,PC.pin(rec[ri][1]),PC.pin(rec[si][1]),PC.pin(rec[vi][1]),r,clock,decoded)
    except PC.Hold as e:holds.append(str(e))
    review_auth(live,project,o);_,_,now=CW.selected_tree(live,root,project,selected,guards);need(now==rec,'optical pixel review source changed')
    return dict(format=REVIEW+'-receipt-1',review=raw,intent=PC.pin(rec[ii][1]),status='HELD' if holds else 'INDEPENDENT_ACTUAL_PIXEL_REVIEW_ONLY',holds=holds,production_eligible=False,authority='PRIVATE_OPTICAL_PIXEL_REVIEW_OR_HOLD')

def stage_review(m,root,project,selected,guards,output,declared,*,approved_media=False):
    from motion import worker as MW
    from render import native_raster_worker as W,proof_on_record as P
    need(approved_media is True,'code-only: optical review source read disabled')
    review_auth(m,project,declared);folder=CW.attempt_folder(m,output);d=prepare_review(m,root,project,selected,guards,declared)
    raw=MW.canon(d)+b'\n';review_auth(m,project,declared);f=W.atomic_stage(m,folder,declared['path'],raw)
    again=prepare_review(m,root,project,selected,guards,declared);review_auth(m,project,declared)
    need(PC.same(d,again) and f.resolve()==f and f.is_file() and not f.is_symlink() and P.sha(f.read_bytes())==P.sha(raw),'optical pixel review metadata changed')
    return dict(format=RULES,mode=REVIEW,output=dict(id=declared['id'],kind=REVIEW,path=declared['path'],sha256=P.sha(raw)),scope=dict(rate=str(declared['fps']),shot=declared['shot'],frames=declared['frames']),selected=[PC.pin(m.d['artifacts'][i]) for i in selected],guards=[PC.pin(m.d['artifacts'][i]) for i in guards],must_register_draft=True,production_eligible=False,authority='PRIVATE_OPTICAL_PIXEL_REVIEW_METADATA_ONLY',status=d['status'])

def finding(c,rule,v,msg):
    a=c.m.d['artifacts'][c.id]
    return dict(rule=rule,verdict=v,entity=c.id,unit='environment-frame',shot=a.get('shot') or 'all',frames=a.get('frames'),units=[c.id] if v=='PASS' else [],missing=[] if v=='PASS' else [c.id],observed=msg,expected='exact independent optical pixel/semantic review and complete source successor roster; no production or execution claim',evidence=dict(kind='measured' if v!='NEEDS REVIEW' else 'declared',source='current independent optical source and native full-frame successor replay',artifact=c.id,version=a['version'],fingerprint=a['fp'],sha256=a['sha256'],checker='render/optical_successor.py',checker_version=RULES))

def intent_gate(c):
    try:
        from world import background_gate as G
        m=G.Manifest(c.m.path,project=c.m.project,trust=c.m.trust);rec=G.closure(m,c.id,G.declared_paths(c));p,a=rec[c.id];need(a['kind']==INTENT and p==Path(c.file).resolve(),'wrong external review intent')
        intent_shape(RPV.jd(rec,c.id));return [finding(c,INTENT_RULE,'PASS','external optical pixel review structure only; actual independent observer not credited')]
    except PC.Hold as e:return [finding(c,INTENT_RULE,'NEEDS REVIEW',str(e))]
    except (Exception,SystemExit) as e:return [finding(c,INTENT_RULE,'FAIL',str(e)[:300])]

def registered(c,mode):
    from world import background_gate as G
    MA.active(mode);hits=[o for s in c.project['stages'] if s.get('diagnostic') is True for o in s.get('makes',[]) if o['id']==c.id];need(len(hits)==1,'missing original independent optical stage')
    o=hits[0];(review_auth if mode==REVIEW else auth)(c.m,c.project,o)
    m=G.Manifest(c.m.path,project=c.m.project,trust=c.m.trust);rec=G.closure(m,c.id,G.declared_paths(c));p,a=rec[c.id]
    need(a['kind']==mode and a.get('draft') is True and p==Path(c.file).resolve() and all(c.m.d['artifacts'].get(i)==z for i,(_,z) in rec.items()),'wrong/stale diagnostic optical successor')
    if mode==REVIEW:need(a.get('shot')==o['shot'] and a.get('frames')==o['frames'],'actual optical review scope differs')
    else:need(a.get('shot') in (None,'all') and a.get('frames') is None,'provider must cover whole native roster')
    d=(prepare_review if mode==REVIEW else prepare)(m,c.root,c.project,PC.selected(a),PC.guarded(a),o)
    (review_auth if mode==REVIEW else auth)(m,c.project,o);need(PC.same(d,RPV.jd(rec,c.id)) and G.closure(G.Manifest(m.path,project=m.project,trust=m.trust),c.id,G.declared_paths(c))==rec,'optical successor/review differs from independent source replay')
    return d

def review_gate(c):
    try:
        d=registered(c,REVIEW)
        if d['status']=='HELD':return [finding(c,REVIEW_RULE,'NEEDS REVIEW','; '.join(d['holds']))]
        need(not d['holds'] and d['status']=='INDEPENDENT_ACTUAL_PIXEL_REVIEW_ONLY','wrong external optical review status')
        return [finding(c,REVIEW_RULE,'PASS','independent actual pixel and semantic review scoped to current candidate only')]
    except (PC.Hold,MA.Refused) as e:return [finding(c,REVIEW_RULE,'NEEDS REVIEW',str(e))]
    except (Exception,SystemExit) as e:return [finding(c,REVIEW_RULE,'FAIL',str(e)[:300])]

def gate(c):
    try:
        d=registered(c,MODE)
        return [finding(c,RULE,'PASS','complete independently reviewed full-frame optical successor slot roster; no duplicate base draws'),finding(c,HOLD,'NEEDS REVIEW','; '.join(d['holds']))]
    except (PC.Hold,MA.Refused) as e:return [finding(c,HOLD,'NEEDS REVIEW',str(e))]
    except (Exception,SystemExit) as e:return [finding(c,RULE,'FAIL',str(e)[:300])]
REGISTRY=[
 dict(id=INTENT_RULE,token='INTENT_RULE',family='render',department='effects',purpose='external optical review structure only',applies_to=['environment','frame'],checker='render/optical_successor.py:intent_gate',inputs=[INTENT],unit='environment-frame',tolerance='exact typed external optical reviewer/observer scope',tolerance_source='external current pixel-review declaration',severity='blocking',controls=['optical_successor:test_signed_review_not_enrolled'],faults=['optical_successor:test_foreign_review_scope_and_missing_units']),
 dict(id=REVIEW_RULE,token='REVIEW_RULE',family='render',department='effects',purpose='independent actual optical pixels and semantic receiver/source review',applies_to=['environment','frame'],checker='render/optical_successor.py:review_gate',inputs=[REVIEW,C.KIND,INTENT],unit='environment-frame',tolerance='exact actual source hash/clock and independent observed semantic units',tolerance_source='registered candidate and independently enrolled optical visual/semantic observer',severity='blocking',controls=['optical_successor:test_signed_review_not_enrolled'],faults=['optical_successor:test_foreign_review_scope_and_missing_units','optical_successor:test_registered_no_scope']),
 dict(id=RULE,token='RULE',family='render',department='render',purpose='one independently reviewed full-frame successor draw per exact native frame',applies_to=['environment','frame'],checker='render/optical_successor.py:gate',inputs=[KIND,REVIEW,C.KIND,ERC.LEDGER],unit='environment-frame',tolerance='complete exact source roster and one full-canvas slot, no prior draw reuse',tolerance_source='existing native clock, depth-ranked baseline and current optical candidate',severity='blocking',controls=['optical_successor:test_all_native_rates_single_slot'],faults=['optical_successor:test_no_double_composite_or_omission','optical_successor:test_stale_base_or_actor']),
 dict(id=HOLD,token='HOLD',family='render',department='render',purpose='actual isolated backend, optical observer and production approval remain held',applies_to=['environment','frame'],checker='render/optical_successor.py:gate',inputs=[KIND],unit='environment-frame',tolerance='no unknown actor/receiver/actual optical visual waiver',tolerance_source='independent source/pixel review and isolated runtime capability',severity='blocking',controls=['optical_successor:test_all_native_rates_single_slot'],faults=['optical_successor:test_registered_no_scope','optical_successor:test_stale_base_or_actor'])]
