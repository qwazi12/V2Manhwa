"""Native full-layer raster work roster, no generated pixels or approvals.

The exact same per-use role/parent requirements as RPV are carried forward
to future materialization. A missing role is never an implicit blank. A
candidate projection, shadow, or FX is useful context but not approved raster
source. The actual typed source pair can only be selected at live replay.
"""
import sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(ROOT),str(ROOT/'render'),str(ROOT/'studio')]
from render import proof_on_record as P,raster_provenance as RPV,request as RQ
from finish import production_cels as PC,background_projection_preflight as BPP
from manifest import Manifest
RULES='native-raster-plan-1'
KIND='native-raster-plan'
MAX_USES=150000
REGISTRY=[dict(id='NRP-01',family='raster-plan',department='render',
 purpose='exact native multirate source/hold roster with no implicit blank or reused foreign drawing',
 applies_to=['frame','layer','artifact'],checker='render/native_raster_plan.py:gate',
 inputs=['renderrequest','production-cel-job-set','production-cel-return-set','background-plate-catalog'],
 unit='native-layer-use',tolerance='exact native timing, role, camera and source identity',
 tolerance_source='registered native clock, xsheet and RPV source-parent contract',severity='blocking',
 controls=['native_raster_plan:test_full_roster'],faults=['native_raster_plan:test_stale_camera','native_raster_plan:test_partial_return','native_raster_plan:test_wrong_candidate_role'])]
class Invalid(ValueError):pass
def need(ok,msg):
    if not ok:raise Invalid(msg)
def pin(a):return RPV.pin(a)
def exact(a,b):return P.exact(a,b)
def norm(ref):
    return dict(id=ref['id'],kind=ref['kind'],version=ref['version'],fp=ref['fingerprint'],sha256=ref['sha256'])
def fields(d,expected):
    need(isinstance(d,dict) and set(d)==set(expected.split()),'invalid raster source roster fields')

def compile_recipe(q,M,X,PIC,C,jobset,returned,return_pin,plates,candidates):
    """Pure work roster. returned/plates are normalized inspected records,
    never evidence of authority themselves. All rows explicitly non-release.
    candidates indexed (rate,frame,layer): immutable non-authoritative refs."""
    need(q['format']=='render-1' and jobset['format']==PC.JOB_FORMAT and jobset['version']==PC.RULES,'wrong request or production job format')
    PC.numeric_view(jobset)
    for a,b in [('motion','movement'),('camera','camera'),('xsheet','xsheet'),('plan','layerplan')]:
        need(jobset['inputs'][a]==norm(q['inputs'][b]),'production jobset from foreign native request '+a)
    need(sorted([x['id'] for x in jobset['packs'].values()])==sorted(x['id'] for x in q['inputs']['designs']) and {x['id']:x for x in jobset['packs'].values()}=={x['id']:norm(x) for x in q['inputs']['designs']},'production pack roster differs from request')
    need(q['size']==PIC['size'] and [l['id'] for l in PIC['layers']]==q['layers'],'wrong canvas/layer roster')
    # Same native partition, held draws and per-layer order as actual RPV.
    shell={'rates':{r:[dict(n=x['n'],i=x['i'],shot=x['shot'],show=x['show'],layers=[dict(id=i) for i in q['layers']]) for x in X['rates'][r]['frames']] for r in q['rates']}}
    groups=P.native(q,M,X,PIC,shell);layers={l['id']:l for l in PIC['layers']}
    camera={(s,r['i']):r['matrix'] for s,rows in C['samples'].items() for r in rows}
    need(len(camera)==sum(map(len,C['samples'].values())),'duplicate native camera')
    from finish.semantic_raster_binding import Exposure
    semantic=Exposure(X);semantic.workorder(q,jobset)
    jobs={j['id']:j for j in jobset['jobs']};uses={}
    need(len(jobs)==len(jobset['jobs']) and jobs,'duplicate or missing production jobs')
    for j in jobs.values():
        need(j['id']==PC.digest({k:v for k,v in j.items() if k not in ('id','uses')}),'job identity edited')
        semantic.bind(j)
        need(j['uses'] and j['layer'] in layers and layers[j['layer']]['kind']=='part','foreign or unused part job')
        for u in j['uses']:
            fields(u,'rate frame i shot');key=(u['rate'],u['frame'],j['layer'])
            need(key not in uses,'duplicate native layer use')
            uses[key]=(j,u)
    rr={}
    for x in returned:
        fields(x,'job cel measurements');j=x['job'];need(j in jobs and j not in rr and x['cel']['kind']==PC.CEL_KIND,'foreign/repeated returned job')
        need(P.validhex(x['measurements']['decoded_bgra_sha256']),'missing independent decoded cel hash')
        rr[j]=x
    need((not rr and return_pin is None) or (set(rr)==set(jobs) and return_pin['kind']==PC.RETURN_KIND),'partial or foreign production return set')
    need(len({x['cel']['id'] for x in rr.values()})==len(rr),'one cel aliased to different native jobs')
    out={r:[] for r in sorted(q['rates'],key=int)};consumed=set();cused=set();uses_n=0;blocked=0
    mats={}
    for tick,entries in sorted(groups.items()):
        for e in entries:
            rate,n,i,shot=e['rate'],e['n'],e['i'],e['shot']
            order,parts,blank=P.expected_order(q,X,PIC,e);need((shot,i) in camera,'missing exact camera')
            row=[]
            for lid in q['layers']:
                uses_n+=1;need(uses_n<=MAX_USES,'native layer-use plan exceeds budget')
                l=layers[lid];key=(rate,n,lid);candidate=candidates.get(key)
                if candidate:
                    need(l['kind']!='part','candidate cannot replace a production part')
                    cused.add(key)
                use=dict(id=lid,kind=l['kind'],drawn_i=None,source=None,materialization=None,status='BLOCKED',reason=None,candidate=candidate)
                if l['kind']=='part':
                    need(key in uses,'missing native part work order');j,u=uses[key];consumed.add(key)
                    p=parts.get(lid);state=p['state'] if p else 'absent'
                    want=dict(actor=l['actor'],side=l['side'],part=l['part'],layer=lid,shot=shot,i=i,
                        drawn_i=p['drawn_i'] if p else None,drawing=e['s']['show'][l['actor']],state=state,expected=p,canvas=q['size'],camera=camera[shot,i],
                        disposition='TRANSPARENT_ONLY' if state in ('out','absent') else 'PAINT_CANDIDATE')
                    need(exact(u,dict(rate=rate,frame=n,i=i,shot=shot)) and all(k in j and exact(j[k],v) for k,v in want.items()),'returned native part job/held draw/pose/camera differs')
                    use.update(job=j['id'],drawn_i=want['drawn_i'])
                    if j['id'] in rr:
                        v=rr[j['id']];src=dict(kind='part',cel=v['cel'],return_set=return_pin,job=j['id'],decoded_bgra_sha256=v['measurements']['decoded_bgra_sha256'])
                        use.update(source=src,status='SOURCE_IDENTIFIED',reason='actual raster decode/independent RPV required')
                        use['materialization']=dict(operation='COPY_FULL_CANVAS_RGBA',source=src)
                    else:use['reason']='missing independently complete production cel/return set; transparent job still requires exact approved sentinel'
                elif l['kind']=='background':
                    choices=[]
                    for p in plates:
                        v=p['plate']
                        if v['guide_shot']==shot and v['guide_i']==i:
                            need(v['role']=='background-only' and v['actor_placeholders'] is False and v['size']==q['size'],'wrong same-guide background plate scope')
                            choices.append(p)
                    if choices:
                        p=sorted(choices,key=lambda x:(x['asset']['id'],x['catalog']['id']))[0]
                        src=dict(kind='background',plate=p['asset'],catalog=p['catalog'])
                        use.update(source=src,status='SOURCE_IDENTIFIED',reason='actual opaque same-view decode/independent RPV required',
                            materialization=dict(operation='COPY_OR_ADD_OPAQUE_ALPHA',source=src))
                    else:use['reason']='no independently approved exact-guide plate; reprojection candidate is not RPV-approved'
                else:
                    use['reason']='no approved typed '+l['kind']+' source/derivation in current RPV; never insert blank'
                if use['materialization']:
                    m=PC.digest(use['materialization']);use['materialization_id']=m
                    mats.setdefault(m,use['materialization'])
                if use['status']=='BLOCKED':blocked+=1
                row.append(use)
            out[rate].append(dict(n=n,i=i,shot=shot,time=e['time'],show=e['s']['show'],order=order,layers=row))
    need(set(uses)==consumed,'extra foreign native part job uses')
    need(set(candidates)==cused,'unused/foreign candidate role scope')
    return dict(format=KIND+'-1',version=RULES,request=q['id'],size=q['size'],rates=out,
        materializations=mats,uses_n=uses_n,blocked_uses=blocked,authority='DATA_ONLY_RASTER_WORK_ROSTER',
        raster_execution_verified=False,production_eligible=False,provider_authorized=False)

def candidate_rows(ref,doc,q,PIC):
    """Advisory linkage only. These are not independent art/geometry execution.
    Candidate schemas supply their own exact native coverage, no cross-rate
    guessing; shadow declaration is one frame and effect projection native tick."""
    rows={};kind=ref['kind'];fmt=doc.get('format');layer_ids={l['kind']:[x['id'] for x in PIC['layers'] if x['kind']==l['kind']] for l in PIC['layers']}
    if kind==BPP.KIND and fmt==BPP.KIND+'-1':
        nrows={ (f['shot'],f['i']):f for f in doc['frames'] }
        need(len(nrows)==len(doc['frames']) and doc['production_eligible'] is False,'invalid projection candidate')
        lk='background'
    elif kind=='data' and fmt=='planar-shadow-declaration-1':
        nrows={(doc['shot'],doc['i']):doc};lk='shadow'
    elif kind=='data' and fmt=='effect-projection-1':
        need(doc['diagnostic_only'] is True and doc['release'] is False and doc['size']==q['size'] and all(doc['parents'][a]==norm(q['inputs'][b]) for a,b in [('motion','movement'),('camera','camera')]),'foreign effect candidate')
        nrows={(x['shot'],x['i']):x for x in doc['rows']};need(len(nrows)==len(doc['rows']),'duplicate effect sample');lk='effects'
    else:raise Invalid('unrecognized advisory candidate')
    # Native actor-specific shadows are NOT interchangeable: overall geometry
    # candidate cannot identify ownership of existing shadow.actor layers.
    if lk=='shadow' and len(layer_ids.get(lk,[]))!=1:return {}
    for r,Q in q['rates'].items():
        for f in Q['frames']:
            pair=(f['shot'],f['i'])
            if pair not in nrows:continue
            v=nrows[pair]
            for l in layer_ids.get(lk,[]):
                rows[r,f['n'],l]=dict(ref=ref,shot=f['shot'],i=f['i'],scope_sha256=PC.digest(v),authority='ADVISORY_ONLY_NOT_RASTER')
    return rows

def registered(c):
    """Ordinary exact current manifest path. Never register outputs or pixels."""
    from gateset import Ctx
    from policy import POLICY
    m=Manifest(c.m.path,project=c.m.project,trust=c.m.trust);rec=RPV.closure(m,c.id,c.project,c.root);a=rec[c.id][1]
    need(a['kind']==KIND and a.get('draft') is True and rec[c.id][0]==Path(c.file).resolve(),'native raster work plan draft record required')
    need(all(c.m.d['artifacts'].get(i)==b for i,(_,b) in rec.items()),'manifest snapshot changed')
    direct=[x['id'] for x in a['parents'] if rec[x['id']][1]['kind']!='code']
    select=lambda k:[i for i in direct if rec[i][1]['kind']==k]
    rs,js=select('renderrequest'),select(PC.JOB_KIND);need(len(rs)==len(js)==1,'exact request and production job set required');qid,jid=rs[0],js[0]
    q=RPV.jd(rec,qid);jobset=RPV.jd(rec,jid)
    need(not RQ.verify(m,POLICY,q),'render request differs from current approved native inputs')
    need(all(norm(q['inputs'][r])==pin(rec[q['inputs'][r]['id']][1]) and q['inputs'][r]['id'] in RPV.ids(rec[qid][1]) for r in RQ.ROLES),'stale/guard-only native request input')
    jc=Ctx(c.root,c.project,rec[jid][0],m=m,id=jid)
    need(exact(PC.make_jobs(jc),jobset),'production work order edited')
    J=select(PC.RETURN_KIND);need(len(J)<=1,'multiple return sets');ret=None;returned=[];holds=[]
    if J:
        ri=J[0];rc=Ctx(c.root,c.project,rec[ri][0],m=m,id=ri)
        need(jid in RPV.ids(rec[ri][1]),'foreign return set job parent')
        try:
            PC.approved(rc,m,[ri]);r,f=PC.inspect_returns(rc)
            need(f and not any(x.get('verdict')=='FAIL' for x in f),'production return joins have measured failure or are missing')
            if any(x.get('verdict')!='PASS' for x in f):raise PC.Hold('production return joins remain independently unresolved')
            returned=RPV.production_rows(r,f,jobset);ret=pin(rec[ri][1])
        except PC.Hold as x:holds.append(dict(ref=pin(rec[ri][1]),reason=str(x)[:250]))
    plates=[]
    for i in select('background-plate-catalog'):
        if RQ._approved(m,POLICY,'plate catalog',i):
            holds.append(dict(ref=pin(rec[i][1]),reason='catalog is not currently approved'));continue
        rows,inputs=RPV.plate_catalog(m,rec,i,RPV.Context(c,POLICY))
        need(all(inputs[k]==q['inputs'][r]['id'] for k,r in [('motion','movement'),('camera','camera'),('plan','layerplan')]),'catalog from other native inputs')
        for p,doc in rows.items():
            if not RQ._approved(m,POLICY,'plate',p):plates.append(dict(asset=pin(rec[p][1]),catalog=pin(rec[i][1]),plate=doc))
    F={r:RPV.jd(rec,q['inputs'][r]['id']) for r in RQ.ROLES}
    candidates={};used={qid,jid}|set(J)|set(select('background-plate-catalog'))
    for i in direct:
        if i in used:continue
        ref=pin(rec[i][1]);doc=RPV.jd(rec,i)
        if ref['kind']==BPP.KIND:
            need(exact(BPP.derive(Ctx(c.root,c.project,rec[i][0],m=m,id=i)),doc),'stale projection candidate')
            # Bind exact motion, camera and layer plan via its E3 request.
            req=rec[doc['request']['id']][1]
            from world import background_gate as G
            for k,r in [('motion','movement'),('camera','camera'),('plan','layerplan')]:
                need(G.direct(req,rec,G.KINDS[k][0])==[q['inputs'][r]['id']],'projection candidate from other request')
        if doc.get('format')=='planar-shadow-declaration-1':
            from world import background_plan as BP
            sc=[x for x in rec[i][1]['parents'] if rec[x['id']][1]['kind']==BPP.KIND]
            need(len(sc)==1,'shadow candidate missing exact projection parent')
            pf=RPV.jd(rec,sc[0]['id']);matches=[x for x in pf['frames'] if (x['shot'],x['i'])==(doc['shot'],doc['i'])]
            cam=[x for x in F['camera']['samples'][doc['shot']] if x['i']==doc['i']]
            need(len(matches)==len(cam)==1 and matches[0]['camera_sha256']==doc['camera_sha256']==BP.digest(cam[0]['matrix']) and matches[0]['world_sha256']==doc['world_sha256'],'shadow candidate from foreign camera/world')
            need(doc['light']['source_ref']['id'] in RPV.ids(rec[i][1]) and doc['light']['source_ref']==pin(rec[doc['light']['source_ref']['id']][1]),'shadow candidate light source not exact')
        if doc.get('format')=='effect-projection-1':
            need(all(x['id'] in RPV.ids(rec[i][1]) and x==pin(rec[x['id']][1]) for x in doc['parents'].values()),'effect candidate has stale/foreign source roles')
        cr=candidate_rows(ref,doc,q,F['layerplan'])
        if not cr:holds.append(dict(ref=ref,reason='candidate has no uniquely mapped layer role'))
        need(not (set(cr)&set(candidates)),'competing candidate for same native layer use')
        candidates.update(cr);used.add(i)
    need(set(direct)==used,'unrecognized selected native raster plan parent')
    d=compile_recipe(q,F['movement'],F['xsheet'],F['layerplan'],F['camera'],jobset,returned,ret,plates,candidates)
    need(a.get('shot') in ('all',None) and a.get('frames') is None,'multirate work roster must be unscoped aggregate')
    now=Manifest(m.path,project=m.project,trust=m.trust);need(RPV.closure(now,c.id,c.project,c.root)==rec,'current source changed during roster derivation')
    d.update(inputs=[pin(rec[i][1]) for i in sorted(direct)],held_sources=holds,request_permission_current=not RQ.permitted(m,POLICY,qid))
    return d

def gate(c):
    a=c.m.d['artifacts'].get(c.id,{})
    def f(v,msg):return dict(rule='NRP-01',verdict=v,entity=c.id,unit='native-layer-use',shot='all',frames=None,
        units=[c.id] if v=='PASS' else [],missing=[c.id] if v!='PASS' else [],observed=msg,expected='exact native roster, actual approved source identity, no implicit blank',
        evidence=dict(kind='measured' if v!='NEEDS REVIEW' else 'declared',checker='render/native_raster_plan.py',checker_version=RULES,artifact=c.id,version=a.get('version'),fingerprint=a.get('fp'),sha256=a.get('sha256')))
    try:
        d=registered(c);need(exact(d,P.json_bytes(P.safe_bytes(c.file,P.MAX_JSON))),'native raster plan differs from exact replay')
        return [f('PASS',f"{d['uses_n']} exact layer uses and {d['blocked_uses']} blocked roles"),f('NEEDS REVIEW','actual independently verified raster materialization and RPV remain required')]
    except PC.Hold as x:return [f('NEEDS REVIEW',str(x)[:300])]
    except (Exception,SystemExit) as x:return [f('FAIL',str(x)[:300])]

MATERIAL_RULE='native-raster-materialization-1'

def materialization_roster(d,l):
    """Pure exact planned-vs-actual-ledger scope; no pixels or authority.
    Any previously held auxiliary is owed in the complete actual ledger too."""
    need(d['format']==KIND+'-1' and d['authority']=='DATA_ONLY_RASTER_WORK_ROSTER' and d['raster_execution_verified'] is False,'wrong current diagnostic work roster')
    need(l['request']==d['request'] and l['mode']=='FULL_CANVAS_PREMATTED' and set(l['rates'])==set(d['rates']),'foreign ledger/request or rate')
    out=[]
    for r,rows in d['rates'].items():
        got=l['rates'][r];need(len(got)==len(rows),'incomplete materialization frame roster')
        for p,a in zip(rows,got):
            need(all(p[k]==a[k] for k in ('n','i','shot','show')),'wrong current native frame/shot/exposure')
            need([x['id'] for x in a['layers']]==[x['id'] for x in p['layers']],'omitted or foreign layer')
            for x,y in zip(p['layers'],a['layers']):
                need(type(y.get('raster')) is dict and set(y['raster'])=={'id','sha256'} and P.validhex(y['raster']['sha256']),'missing actual registered raster identity')
                if x['kind']=='part':need(x['drawn_i']==y.get('drawn_i'),'held drawing differs from exact planned exposure')
                out.append(dict(rate=r,n=p['n'],i=p['i'],shot=p['shot'],layer=x['id'],kind=x['kind'],raster=y['raster'],source=x['source']))
    need(len(out)==d['uses_n'],'materialization use roster differs');return out

def materialization_gate(c):
    """Post-stage read-only current proof. The planning record remains a
    diagnostic sibling; no dependency cycle or implied raster approval."""
    from gateset import witness_rows
    from policy import POLICY
    a=c.m.d['artifacts'].get(c.id,{})
    def row(v,msg,units=(),missing=()):
        return dict(rule='NRP-02',verdict=v,entity=c.id,shot='all',unit='native-layer-use',units=list(units),missing_units=list(missing),observed=str(msg)[:400],expected='complete current actual registered raster ledger, matching native uses and independent pixel/provenance witnesses',evidence=dict(kind='declared' if v=='NEEDS REVIEW' else 'measured',source='actual independent current ledger source witness',checker='render/native_raster_plan.py',checker_version=MATERIAL_RULE,artifact=c.id,version=a.get('version'),fingerprint=a.get('fp'),sha256=a.get('sha256')))
    try:
        m=Manifest(c.m.path,project=c.m.project,trust=c.m.trust)
        if not m.source_ok():return [row('NEEDS REVIEW','source scope not current; no materialization approval',missing=['source permission'])]
        need(m.d['artifacts'][c.id]==a and a['kind']==KIND and a.get('draft') is True,'wrong current diagnostic work roster')
        raw_plan=P.safe_bytes(m.file(c.id),P.MAX_JSON);d=P.json_bytes(raw_plan);need(P.sha(raw_plan)==a['sha256'],'plan bytes changed')
        A=m.d['artifacts'];refs=[x for x in d.get('inputs',[]) if x.get('kind')=='renderrequest'];need(len(refs)==1,'exact planned request required')
        q=refs[0];qid=q['id'];need(qid in RPV.ids(a) and qid in A and pin(A[qid])==q,'stale/guard-only planned request')
        ids=[i for i,v in A.items() if v['kind']=='bloodshotlayers' and v.get('draft') is False and qid in RPV.ids(v)]
        if not ids:return [row('NEEDS REVIEW','no current non-draft exact request raster ledger',missing=['ledger'])]
        need(len(ids)==1,'ambiguous registered ledger for exact planned request');lid=ids[0];b=A[lid]
        wl={}
        for g in ('raster-provenance','bloodshot-pixels'):
            rv=POLICY['gates']['bloodshotlayers'][g];ev=witness_rows(m,lid,b['version'],b['fp'],g,rv)
            if not ev or not any(x.get('verdict')=='PASS' for x in ev) or any(x.get('verdict') not in ('PASS','NOT APPLICABLE') for x in ev):return [row('NEEDS REVIEW','current actual independently witnessed ledger gate missing: '+g,missing=[g])]
            wl[g]=ev
        raw=P.safe_bytes(m.file(lid),P.MAX_JSON);need(P.sha(raw)==b['sha256'],'ledger bytes changed')
        uses=materialization_roster(d,P.json_bytes(raw))
        selected=set(RPV.ids(b));units=[]
        for u in uses:
            rid=u['raster']['id'];need(rid in selected and rid in A and A[rid]['kind']=='bloodshot-raster' and not A[rid].get('draft') and A[rid]['sha256']==u['raster']['sha256'],'foreign/draft/stale registered raster')
            src=u['source']
            if src:
                roles=('cel','return_set') if src['kind']=='part' else ('plate','catalog')
                for k in roles:
                    x=src[k];need(x['id'] in RPV.ids(A[rid]) and x['id'] in A and pin(A[x['id']])==x,'actual raster selected source differs from exact planned source')
            units.append(f"{u['rate']}:{u['n']}:{u['layer']}")
        need(len(set(units))==len(units),'duplicate actual use')
        need(not m.problems([lid],POLICY),'current ledger selected/guard approval no longer complete')
        fresh=Manifest(m.path,project=m.project,trust=m.trust)
        need(fresh.d['rev']==m.d['rev'] and fresh.source_ok(),'materialization scope changed during readback')
        return [row('PASS',f'{len(units)} exact native source layer uses independently witnessed in current actual ledger',units)]
    except (Exception,SystemExit) as e:return [row('FAIL',e,missing=[c.id])]

REGISTRY.append(dict(id='NRP-02',family='raster-plan',purpose='independent complete actual current native layer materialization readback',applies_to=['studio'],inputs=[KIND,'bloodshotlayers','bloodshot-raster'],unit='native-layer-use',tolerance='exact per-rate native layer/source identity and current RPV and pixel proof',tolerance_source='actual independent registered ledger/source witness',department='visual-qc',severity='blocking',checker='render/native_raster_plan.py:materialization_gate',controls=[],no_control_reason='live raster output and current independent actual witness unavailable under code-only hold',faults=['native_raster_plan:test_actual_materialization_scope']))
