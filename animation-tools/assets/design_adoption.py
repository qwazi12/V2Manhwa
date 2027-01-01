"""Candidate design to C2/C3 adoption. No drawing, signing or geometry invention.
Independent measured observation supplies numbers; canonical draft recipes
preserve exact role bytes. Owner signs actual materialized C2 files separately;
C3 component art/catalog and independent visual gate are still mandatory.
"""
import math,re,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT),str(ROOT/'studio'),str(ROOT/'character'),str(ROOT/'design'),str(ROOT/'gates')]
from assets import design_jobs as DJ,design_dispatch as DD,design_returns as DR,pack as PACK,original_provenance as OP,original_authoring as OA
from character import sheet as SH,skeleton as SK
from design import provenance as PV
from gates import rigcontract as RC
from motion import worker as W
from studio import role_output as RO
from finish import production_cels as PC
from manifest import Manifest
OBS='character-design-observation-1';OBS_KIND='character-design-observation';OBS_RULES='character-design-observation-4'
RECIPE='character-sheet-recipe-1';RECIPE_KIND='character-sheet-recipe';RECIPE_RULES='character-sheet-recipe-4'
ADOPT='candidate-design-adoption-1';ADOPT_KIND='candidate-design-adoption';ADOPT_RULES='candidate-design-adoption-4'
class Invalid(ValueError):pass
def need(ok,msg):
    if not ok:raise Invalid(msg)
def digest(x):return W.sha(W.canon(x))
def stable_actor(entity):
    need(type(entity) is str and entity.strip(),'canonical source entity required')
    return 'actor-'+W.sha(entity.encode())[:40]
def plain(x):return type(x) is str and re.fullmatch(r'[A-Za-z0-9][A-Za-z0-9._-]{0,63}',x) is not None
def point(p,w,h):return type(p) is list and len(p)==2 and all(type(v) in (int,float) and math.isfinite(v) for v in p) and 0<=p[0]<w and 0<=p[1]<h
def viewfile(role):return 'view-'+role.replace(':','-')+'.png'
def role_asset(role):return role.replace(':','-')
def approved_live(m,i,gate):
    import policy,gateset
    a=m.d['artifacts'][i];rv=policy.POLICY['gates'].get(a['kind'],{}).get(gate)
    rows=gateset.witness_rows(m,i,a['version'],a['fp'],gate,rv) if rv else None
    return bool(rows and not any(x['verdict']=='FAIL' for x in rows) and any(x['verdict']=='PASS' for x in rows) and not m.findings(i,gate,rule_version=rv))
def candidates(pack,jobs,entity,state):
    need(pack.get('format')==DR.PACK_FORMAT and pack.get('art_approved') is False and pack.get('production_release') is False,'not distinct candidate pack')
    J={x['id']:x for x in jobs['jobs']};rows={}
    for x in pack['items']:
        j=J.get(x['job']);need(j and j['subject']==x['subject'] and j['role']==x['role'] and j['state']==x['state'] and x['raw']['sha256']==x['measurement']['sha256'],'candidate item role/bytes mismatch')
        if x['subject']['canonical_entity']!=entity or x['state']!=state:continue
        role=x['role'];need(role not in rows and x['subject']['kind']=='character','duplicate/foreign character view role')
        rows[role]=(j,x)
    required={f'turnaround:{x}' for x in SH.VIEWS}|{f'expression:{x}' for x in SH.HEAD}|{f'hand:{s}:{f}' for s in 'LR' for f in ('palm','back')}|{f'foot:{s}:{v}' for s in 'LR' for v in ('sole','profile')}
    need(required<=set(rows),'candidate full character view/hand/foot roster missing')
    return rows
def regions(obs,j):
    src=obs.get('sources');need(type(src) is list and src,'measured source regions required')
    evidence={(z.get('panel'),z.get('crop_sha256')) for z in j['source_spans']}
    for s in src:
        need(type(s) is dict and set(s)=={'panel','sha256','region'} and (s['panel'],s['sha256']) in evidence and type(s['region']) is list and len(s['region'])==4 and all(type(x) is int for x in s['region']) and min(s['region'][:2])>=0 and min(s['region'][2:])>0,'region outside exact source role evidence')
    return src
def palette_region(sample,roles):
    """Source-panel coordinates must fall inside a current independently
    observed role region, not any pixel anywhere on the same panel.
    The reviewer still owns the semantic material label; no automatic
    segmentation or RGB inference is claimed by bounding-box inclusion.
    """
    x,y=sample['xy'];mat=sample['material']
    for z in roles:
        role=z['role'];eligible=role.startswith('turnaround:') or (mat=='hand' and role.startswith('hand:')) or (mat=='foot' and role.startswith('foot:')) or (mat in ('head','neck') and role.startswith('expression:'))
        if not eligible:continue
        for src in z['sources']:
            if (src['panel'],src['sha256'])!=(sample['panel'],sample['sha256']):continue
            l,t,w,h=src['region']
            if l<=x<l+w and t<=y<t+h:return True
    return False

def metric_height(observation,asof):
    c=observation['calibration'];need(type(c) is dict and set(c)=={'fact','height_m'} and type(c['height_m']) in (float,int) and math.isfinite(c['height_m']) and c['height_m']>0,'explicit source metric height required; no guessed scale')
    found=[f for f in asof.get('facts',[]) if f.get('id')==c['fact'] and f.get('kind')=='fact' and f.get('subject')==observation['canonical_entity'] and f.get('field') in ('height-m','height_m') and f.get('value')==c['height_m']]
    need(len(found)==1 and found[0].get('spans'),'current independent canonical metric height evidence missing; unresolved scale')
    return float(c['height_m'])

def recipe(obs,pack,jobs,asof,*,approved_design_set=None,original=None):
    need(type(obs) is dict and set(obs)=={'format','pack','job_set','canonical_entity','state','actor','version','level','calibration','roles','geometry','palette_samples'} and obs['format']==OBS,'exact independent observation fields required')
    actor=stable_actor(obs['canonical_entity']);need(obs['actor']==actor and plain(obs['state']) and type(obs['version']) is int and obs['version']>=1 and type(obs['level']) is int and obs['level'] in (1,2,3),'wrong canonical actor/state/version')
    if original is not None:
        author=OP.subject(original,obs['canonical_entity'],obs['state']);height=author['metric']['height_m']
        need(obs['calibration']==dict(intent=original['intent'],height_m=height),'height differs from exact owner-authored intent')
    else:height=metric_height(obs,asof)
    rows=candidates(pack,jobs,obs['canonical_entity'],obs['state'])
    need(type(obs['roles']) is list and len(obs['roles'])==len(rows),'complete independent observed view roster required')
    O={x['role']:x for x in obs['roles']};need(set(O)==set(rows) and len(O)==len(obs['roles']),'extra/missing/duplicate observed role')
    A=[];hands=[];views={};bindings=[];holds=[];expr=[]
    for role,(j,x) in sorted(rows.items()):
        z=O[role];base={'role','job','raw','sources','inferred','reason'}
        extra={'design_landmarks','view_landmarks','yaw'} if role.startswith('turnaround:') else {'landmarks','pose'} if role.startswith('hand:') else set()
        need(set(z)==base|extra and z['job']==j['id'] and z['raw']==x['raw'] and type(z['inferred']) is bool and type(z['reason']) is str and z['reason'].strip(),'independent observed role/bytes/interpretation mismatch')
        if original is not None:
            need(z['sources']==[] and z['inferred'] is False,'original role cannot fabricate panel region or infer source artwork')
            src=[]
        else:src=regions(z,j)
        w,h=x['measurement']['canvas'];file=viewfile(role);aid=role_asset(role)
        need(plain(aid),'invalid stable candidate view ID')
        if z['inferred']:holds.append('UNSEEN_VIEW_RECONSTRUCTION_REQUIRES_INDEPENDENT_REVIEW:'+role)
        common=dict(id=aid,file=file,sha256=x['raw']['sha256'],size=[w,h],sources=src,inferred=z['inferred'],reason=z['reason'])
        if original is not None:common['authored']=OP.role_ref(original,role,x['raw'],obs['canonical_entity'])
        if role.startswith('turnaround:'):
            v=role.split(':')[1];need(v in SH.VIEWS and not PV.landmark_problems(z['design_landmarks'],[w,h],v=='front'),'invalid observed body-height landmarks')
            need(type(z['view_landmarks']) is dict and set(z['view_landmarks'])==set(SH.VIEW_JOINTS) and all(point(p,w,h) for p in z['view_landmarks'].values()) and type(z['yaw']) in (int,float) and SH.YAW[v](z['yaw']),'missing/foreign independent left/right turnaround landmarks')
            A.append(dict(common,role=SH.VIEWS[v],landmarks=z['design_landmarks']));views[v]=dict(yaw=z['yaw'],landmarks=z['view_landmarks'])
        elif role.startswith('expression:'):
            e=role.split(':')[1];need(plain(e),'unparsed expression role');A.append(dict(common,role=role));expr.append(e)
        elif role.startswith('hand:'):
            _,side,face=role.split(':');need(side in 'LR' and face in ('palm','back') and type(z['pose']) is str and z['pose'].strip() and type(z['landmarks']) is dict and set(z['landmarks'])==set(SH.HAND_MARKS) and all(point(p,w,h) for p in z['landmarks'].values()),'every independent digit base/tip landmark required')
            hands.append(dict(common,side=side,face=face,pose=z['pose'],landmarks=z['landmarks']))
        else:need(role.startswith('foot:'),'unsupported candidate character role')
        bindings.append(dict(role=role,job=j['id'],raw=x['raw'],file=file,sources=src))
    G=obs['geometry'];need(type(G) is dict and set(G)=={'offsets','widths','palette','costume','asymmetric','uneven','symmetric_parts'},'independently observed full geometry and costume required')
    if original is not None:need(not G['uneven'],'authored unequal limb geometry requires separately scoped authored dimensions')
    need(not SK.offset_problems(G['offsets'],height) and set(G['widths'])==set(SK.WIDTHS),'missing or invalid source observed geometry')
    # Palette values copied only from independent measured source samples.
    palette=G['palette'];need(type(palette) is dict and set(palette)=={'neutral'} and type(palette['neutral']) is dict,'unsupported unmeasured lighting palette')
    samples=obs['palette_samples'];need(type(samples) is list and len(samples)==len(palette['neutral']),'palette sample coverage incomplete')
    by={x['material']:x for x in samples};need(set(by)==set(palette['neutral']),'duplicate/foreign material palette')
    if original is not None:need(palette['neutral']==author['palette'],'observed neutral palette differs from exact owner-authored design')
    allowed={(v['panel'],v['sha256']) for z in O.values() for v in z['sources']}
    for mat,c in palette['neutral'].items():
        x=by[mat]
        if original is not None:
            need(set(x)=={'material','role','raw','xy','rgb'} and x['role'] in O and x['raw']==O[x['role']]['raw'] and x['rgb']==c and SH._colour(c) and point(x['xy'],*rows[x['role']][1]['measurement']['canvas']) and all(type(q) is int for q in x['xy']),'original palette sample must be exact candidate role pixel and authored RGB')
            continue
        need(set(x)=={'material','panel','sha256','xy','rgb'} and (x['panel'],x['sha256']) in allowed and x['rgb']==c and SH._colour(c) and type(x['xy']) is list and len(x['xy'])==2 and all(type(y) is int and y>=0 for y in x['xy']),'palette not bound to source sample')
        need(palette_region(x,O.values()),'palette sample outside independently observed source material-role region')
    if original is None:need(DJ.palette_matches(asof,obs['canonical_entity'],obs['state'],palette),'observed material palette differs from explicit current canonical state/light source')
    D=dict(format=PV.FORMAT,id=actor+'-design',version=obs['version'],subject=actor,kind='character',level=obs['level'],fixture=False,scale=height,assets=A)
    need(approved_design_set is None,'candidate recipe must never carry approval metadata; use actual signed adoption gate')
    M=dict(format=RC.SHEET,id=actor+'-model',version=obs['version'],character=actor,skeleton='humanoid',unit='m',scale=1.0,tol=RC.DEF['tol'],
           rest={k:math.sqrt(sum(float(t)*float(t) for t in G['offsets'][v])) for k,v in SK.SHEET_BONES.items()},stretch=[],fixture=False,
           parents=[dict(asset=x['id'],sha256=x['sha256']) for x in A if x['role'] in PV.TURN])
    need(not RC.sheet_problems(M),'independent measured limb lengths do not satisfy trusted model schema')
    S=dict(format=SH.FORMAT,id=actor+'-sheet',version=obs['version'],character=actor,fixture=False,unit='m',height=height,
           design_set=dict(file='design-set.json',sha256=W.sha(W.canon(D)+b'\n')),model_sheet=dict(file='model-sheet.json',sha256=W.sha(W.canon(M)+b'\n')),
           views=views,expressions=sorted(expr),hands=hands,**G)
    need(not SH.shape_problems(S),'independent observation cannot form complete C2 sheet')
    return dict(format=RECIPE,canonical_entity=obs['canonical_entity'],actor=actor,state=obs['state'],pack=obs['pack'],job_set=obs['job_set'],design_set=D,model_sheet=M,character_sheet=S,
                bindings=bindings,holds=holds,authority='OBSERVED_DRAFT_METADATA_ONLY_OWNER_AND_ACTUAL_PIXEL_GATES_REQUIRED',art_approved=False,production_release=False)

def _read(rec,i):return W.exact_json(rec[i][0].read_bytes(),'registered design record')
def _role(rec,selected,kind):
    hit=[i for i in selected if rec[i][1]['kind']==kind];need(len(hit)==1,'exact selected '+kind+' required');return hit[0]
def _source_context(m,rec,selected,obs):
    ci=_role(rec,selected,DR.PACK_KIND);ji=_role(rec,selected,DD.JOB_KIND);si=_role(rec,selected,'chapter-source-record')
    source_record=_read(rec,si);pi=source_record['package']['id'];need(pi in selected and rec[pi][1]['kind']=='data','exact selected authorized chapter package required')
    need(obs['pack']==PC.pin(rec[ci][1]) and obs['job_set']==PC.pin(rec[ji][1]) and source_record['package']=={k:DJ.pin(m,pi)[0][k] for k in ('id','version','fingerprint','sha256')},'candidate/authorized package pins differ')
    pack=_read(rec,ci);jobs=_read(rec,ji);q=_read(rec,pi)['request'];asof=q['chapter_context']['world_reference']['catalog_as_of']
    need(pack['job_set']==PC.pin(rec[ji][1]) and source_record['as_of_sha256']==asof['answer_sha256'] and approved_live(m,si,'source-context') and approved_live(m,ci,'design-candidate-pack'),'candidate pack or current authorized source witness absent')
    return ci,ji,si,pi,pack,jobs,asof

def actual_sources(m,rec,source_id,obs):
    """Independent actual source crop pixel readback; no generated art."""
    import cv2,numpy as np
    roots=m._upstream(source_id);by={}
    for i in roots:
        if i in rec and rec[i][1]['kind'] in ('panel','data'):
            by.setdefault(rec[i][1]['sha256'],[]).append(rec[i][0])
    known={}
    for z in obs['roles']:
        for v in z['sources']:
            h=v['sha256'];hit=by.get(h,[]);need(len(hit)==1,'source crop not uniquely registered in current authorized original ancestry')
            p=hit[0];actual,raw=W.regular(str(p.resolve()),'source design crop',capture=True);need(actual==h and len(raw)>=33 and raw[:8]==b'\x89PNG\r\n\x1a\n' and raw[12:16]==b'IHDR','invalid exact authorized source crop header')
            width,height=int.from_bytes(raw[16:20],'big'),int.from_bytes(raw[20:24],'big')
            x,y,w,ht=v['region'];need(x+w<=width and y+ht<=height,'observed source region outside actual source crop')
            known[(v['panel'],h)]=(raw,width,height)
    for s in obs['palette_samples']:
        need(palette_region(s,obs['roles']),'palette sample outside actual independently observed source material-role region')
        raw,w,h=known[(s['panel'],s['sha256'])];x,y=s['xy'];need(0<=x<w and 0<=y<h,'palette sample outside actual source pixels')
        a=cv2.imdecode(np.frombuffer(raw,np.uint8),cv2.IMREAD_UNCHANGED);need(a is not None and a.dtype==np.uint8 and a.shape[:2]==(h,w) and a.ndim==3 and a.shape[2] in (3,4),'source palette cannot be independently decoded')
        if a.shape[2]==4:need(a[y,x,3]==255,'transparent source palette sample')
        need([int(v) for v in a[y,x,:3][::-1]]==s['rgb'],'observed palette sample differs from actual source RGB')
    return True

def actual_candidate(m,rec,obs,pack,jobs,*,palette=True,supplemental=None):
    """Actual decoded original candidate, not original source artwork."""
    import cv2,numpy as np
    J={j['id']:j for j in jobs['jobs']};I={x['job']:x for x in pack['items']};pixels={}
    for z in obs['roles']:
        raw=z['raw'];i=raw['id'];need(i in rec and PC.pin(rec[i][1])==raw,'wrong independently registered candidate bytes')
        measure,b=DR.measure_png(rec[i][0],J[z['job']]);need(measure==I[z['job']]['measurement'],'candidate raw decode differs from registered delivery')
        a=cv2.imdecode(np.frombuffer(b,np.uint8),cv2.IMREAD_UNCHANGED);pixels[z['role']]=a
        mask=a[:,:,3]>=128 if a.shape[2]==4 else PV.measure(a)[0]['mask']
        design=z.get('design_landmarks',{})
        for v in design.values():
            if type(v) in (int,float):
                y=int(round(v));need(0<=y<a.shape[0] and np.any(mask[max(y-3,0):y+4,:]),'measured candidate height missing visible artwork')
        for p in [*(v for v in design.values() if type(v) is list),*z.get('view_landmarks',{}).values(),*z.get('landmarks',{}).values(),*((supplemental or {}).get(z['role'],{}).values())]:
            x,y=map(lambda v:int(round(v)),p);need(0<=x<a.shape[1] and 0<=y<a.shape[0] and np.any(mask[max(y-3,0):y+4,max(x-3,0):x+4]),'measured candidate landmark not on its actual visible artwork')
    for z in obs['palette_samples'] if palette else []:
        a=pixels[z['role']];x,y=z['xy'];need((a.shape[2]==3 or int(a[y,x,3])==255) and [int(v) for v in a[y,x,:3][::-1]]==z['rgb'],'candidate RGB does not match exact authored palette sample')
    return True

def derive_observation(m,c,rec,selected,obs,*,review_required=False,supplemental=None):
    original=None
    if any(rec[i][1]['kind']=='original-story-source-record' for i in selected):
        ci=_role(rec,selected,DR.PACK_KIND);ji=_role(rec,selected,DD.JOB_KIND);si=_role(rec,selected,'original-story-source-record');ai=_role(rec,selected,OA.KIND)
        source=_read(rec,si);intent=_read(rec,ai);pi=source['source']['id'];need(pi in selected and source['source_artwork'] is False and intent['source']==source['source'] and intent['source_record']==DJ.pin(m,si)[0] and OA.authorized(m,ai) and approved_live(m,si,'source-context') and approved_live(m,ci,'design-candidate-pack'),'current original source/owner intent/candidate witnesses missing')
        need(obs['pack']==PC.pin(rec[ci][1]) and obs['job_set']==PC.pin(rec[ji][1]),'wrong observed original pack/job scope')
        pack=_read(rec,ci);jobs=_read(rec,ji);need(pack['job_set']==PC.pin(rec[ji][1]) and {DJ.pin(m,pi)[0]['sha256'],DJ.pin(m,ai)[0]['sha256']}<={x['sha256'] for x in jobs['references']},'original source/intent absent from exact candidate dispatch')
        original=dict(source_record=DJ.pin(m,si)[0],source=source['source'],intent=DJ.pin(m,ai)[0],subjects=intent['subjects']);needed={ci,ji,si,pi,ai};asof={}
    else:
        ci,ji,si,pi,pack,jobs,asof=_source_context(m,rec,selected,obs)
        needed={ci,ji,si,pi}
    if review_required:
        from studio.art_terminal_verifier import signed
        oi=_role(rec,selected,OBS_KIND);need(_read(rec,oi)==obs,'different independent observed input');needed.add(oi)
        v=signed(m,rec[oi][1],'design-observation-review','design-observation-review-1','reviewer')
        if rec[ji][1]['kind']==DD.JOB_KIND:
            from assets.design_review_identity import independent_generated
            independent_generated(m,v,rec,selected,ji)
            if 'measurement_intake' in obs:
                from assets import generated_design_observation as GO
                GO.reviewed_observation(obs,v)
        need(approved_live(m,oi,'design-observation-data'),'current independent observation structural witness missing')
    need(set(selected)==needed and all(not z['draft'] for _,z in rec.values()),'extra or draft source observation roles')
    if 'measurement_intake' in obs:
        from assets import generated_design_observation as GO
        need(review_required,'typed generated observation only after independent current intake')
        rest=[i for i in selected if i!=oi];bare,packet,bind,_=GO.signed_packet(m,rec,rest,GO.C2)
        need(obs=={**bare,'measurement_intake':bind},'generated reviewer packet changed since observation');obs=bare;supplemental=packet['supplemental_landmarks']
    result=recipe(obs,pack,jobs,asof,original=original)
    if original is None:actual_sources(m,rec,si,obs)
    actual_candidate(m,rec,obs,pack,jobs,palette=original is not None,supplemental=supplemental)
    return result

def scoped_observation(c,obs,*,review_required=False):
    m=Manifest(c.m.path,project=c.m.project,trust=c.m.trust);full=PC.exact(m,c,c.id);a=full[c.id][1];rec={i:r for i,r in full.items() if i!=c.id};selected=[p['id'] for p in a['parents'] if rec[p['id']][1]['kind']!='code']
    d=derive_observation(m,c,rec,selected,obs,review_required=review_required)
    need(PC.exact(Manifest(m.path,project=m.project,trust=m.trust),c,c.id)==full,'observation source changed during replay')
    return d

def finding(c,rule,v,why,version):
    a=c.m.d['artifacts'][c.id]
    return [dict(rule=rule,verdict=v,entity=c.id,shot='all',unit='item',units=[c.id] if v=='PASS' else [],missing_units=[] if v=='PASS' else [c.id],observed=why,expected='exact independent candidate/source roles and observed measurement metadata, separate signed owner and visual approval',evidence=dict(kind='measured',source='current registered source, candidate and independent observed evidence',checker='assets/design_adoption.py',checker_version=version,artifact=c.id,sha256=a['sha256'],version=a['version'],fingerprint=a['fp']))]
def observation_gate(c):
    try:
        a=c.m.d['artifacts'][c.id];need(a['kind']==OBS_KIND and not a['draft'],'wrong observation kind')
        from assets import historical_character_observation as HCO
        m=Manifest(c.m.path,project=c.m.project,trust=c.m.trust)
        try:historical=HCO.prehash(c,m,HCO.C2_MODE)
        except HCO.Hold as e:
            rows=finding(c,'CDO-01','NEEDS REVIEW',str(e)[:200],OBS_RULES);rows[0]['evidence']['kind']='declared';return rows
        from assets import generated_design_observation as GO
        if not historical:
            try:generated=GO.prehash(c,m,GO.C2)
            except GO.Hold as e:
                rows=finding(c,'CDO-01','NEEDS REVIEW',str(e)[:200],OBS_RULES);rows[0]['evidence']['kind']='declared';return rows
            if generated:
                GO.replay(c,m,GO.C2)
                return finding(c,'CDO-01','PASS','exact current independently submitted candidate measurements; separate reviewer sign-off required',OBS_RULES)
        obs=W.exact_json(c.file.read_bytes(),'independent design observation')
        if obs.get('job_set',{}).get('kind')=='historical-character-readoption-jobs':
            need(historical,'historical observation lacks exact current signed producer');full=PC.exact(m,c,c.id)
            try:HCO.aggregate_from_record(m,c,full,c.id)
            except (HCO.Hold,PC.Hold) as e:
                rows=finding(c,'CDO-01','NEEDS REVIEW',str(e)[:200],OBS_RULES);rows[0]['evidence']['kind']='declared';return rows
        else:scoped_observation(c,obs)
        return finding(c,'CDO-01','PASS','complete candidate roles, calibrated geometry and exact source region/palette structure; independent reviewer signature separately required',OBS_RULES)
    except (Exception,SystemExit):return finding(c,'CDO-01','FAIL','candidate role/metric calibration/source observation evidence refused',OBS_RULES)
def recipe_gate(c):
    try:
        m=Manifest(c.m.path,project=c.m.project,trust=c.m.trust)
        from assets import historical_character_observation as HCO
        try:historical=HCO.prehash(c,m,HCO.C2_RECIPE_MODE,recipe=True)
        except HCO.Hold as e:
            rows=finding(c,'CDR-01','NEEDS REVIEW',str(e)[:200],RECIPE_RULES);rows[0]['evidence']['kind']='declared';return rows
        from assets import generated_design_observation as GO
        if not historical:
            try:GO.prehash(c,m,GO.C2,recipe=True)
            except GO.Hold as e:
                rows=finding(c,'CDR-01','NEEDS REVIEW',str(e)[:200],RECIPE_RULES);rows[0]['evidence']['kind']='declared';return rows
        rec=PC.exact(m,c,c.id);a=rec[c.id][1];need(a['kind']==RECIPE_KIND,'wrong recipe artifact kind')
        oi=_role(rec,[r['id'] for r in a['parents']],OBS_KIND);obs=_read(rec,oi)
        if obs.get('job_set',{}).get('kind')=='historical-character-readoption-jobs':
            need(historical,'historical recipe lacks exact current signed producer')
            try:d=HCO.historical_recipe_from_selected(m,c,rec,[r['id'] for r in a['parents']],[r['id'] for r in a.get('guard_parents',[])],OBS_KIND)
            except (HCO.Hold,PC.Hold) as e:
                rows=finding(c,'CDR-01','NEEDS REVIEW',str(e)[:200],RECIPE_RULES);rows[0]['evidence']['kind']='declared';return rows
        else:d=scoped_observation(c,obs,review_required=True)
        need(d==W.exact_json(c.file.read_bytes(),'C2 metadata recipe'),'recipe differs from independent observed fields')
        return finding(c,'CDR-01','PASS','exact unsigned draft design/model/sheet metadata recipe; no image or owner approval claim',RECIPE_RULES)
    except (Exception,SystemExit):return finding(c,'CDR-01','FAIL','draft C2 metadata recipe refused or not independently observed',RECIPE_RULES)

def adopt_selected(m,c,rec,selected,guards):
    from assets import component_catalog as CC
    ri=_role(rec,selected,RECIPE_KIND);si=_role(rec,selected,'character-sheet');ki=_role(rec,selected,'skeleton');pi=_role(rec,selected,'asset-pack');mi=_role(rec,selected,CC.LINK_KIND)
    need(set(selected)=={ri,si,ki,pi,mi} and approved_live(m,mi,'approved-multiview-link') and approved_live(m,ri,'design-recipe') and approved_live(m,si,'character-sheet') and approved_live(m,ki,'skeleton') and approved_live(m,pi,'pack') and approved_live(m,pi,'visual-art'),'actual current C2/C3 independent approvals missing')
    PC.approved(c,m,[*selected,*guards])
    recipe_doc=_read(rec,ri);sheet=_read(rec,si);rig=_read(rec,ki);pack=_read(rec,pi)
    need(recipe_doc['format']==RECIPE and recipe_doc['actor']==sheet['character']==rig['character']==pack['actor'] and not recipe_doc['holds'] and pack['active_state']==recipe_doc['state'],'owner sheet/rig/asset pack scope or inferred source view unresolved')
    def file(ref,base):
        path=(base/ref['file']).resolve();hits=[(p,b) for p,b in rec.values() if b['id'] in m._upstream(si) and p==path and b['sha256']==ref['sha256']]
        need(len(hits)==1 and path.is_relative_to(base.resolve()) and not path.is_symlink(),'sheet file not exact registered ancestor');return hits[0]
    from assets.design_paths import scoped_base,normalized_design,normalized_sheet,SCOPE
    base=scoped_base(sheet,rec[si][0].parent,m.root)
    dp,da=file(sheet['design_set'],base);mp,ma=file(sheet['model_sheet'],base)
    D=PV.read_json(dp) if hasattr(PV,'read_json') else W.exact_json(dp.read_bytes(),'actual approved design set');M=W.exact_json(mp.read_bytes(),'actual model sheet')
    if sheet.get('path_scope')==SCOPE:
        from assets.c2_package import verify_sheet_scope
        verify_sheet_scope(c,m,rec,si,sheet,D)
    need(normalized_design(D)==recipe_doc['design_set'] and M==recipe_doc['model_sheet'],'approved C2 design/model data differs from independently observed candidate recipe')
    want=dict(recipe_doc['character_sheet'],design_set=dict(file=sheet['design_set']['file'],sha256=da['sha256']),model_sheet=dict(file=sheet['model_sheet']['file'],sha256=ma['sha256']))
    need(normalized_sheet(sheet)==want and SH.approval_state(sheet,D,m.trust)[0]=='approved','actual owner-signed exact C2 sheet differs from observation')
    need(not any(r['verdict']!='PASS' for r in SK.check_build(rig,sheet,rec[si][1]['sha256'])) and rig==SK.build(sheet,rec[si][1]['sha256'],rig['version']),'canonical skeleton differs from approved observed sheet')
    # Every materialized reference must preserve original candidate role bytes.
    for ref in D['assets']+sheet['hands']:
        p,b=file(ref,base);wantref=[x for x in recipe_doc['bindings'] if x['file']==Path(ref['file']).name]
        need(len(wantref)==1 and b['kind']=='design-view-materialized' and b['sha256']==wantref[0]['raw']['sha256'] and wantref[0]['raw']['id'] in m._upstream(b['id']) and ri in {p['id'] for p in b['parents']} and approved_live(m,b['id'],'view-materialized'),'materialized design reference not exact selected typed original candidate lineage')
    # Existing C3 component catalog and owner approval are independently
    # checked by pack/visual gates. Never synthesize layers from turnaround.
    link=_read(rec,mi);need(link['asset_pack']==PC.pin(rec[pi][1]) and link['actor']==sheet['character'] and link['state']==recipe_doc['state'] and link['renderer_multiview_verified'] is False,'wrong actual approved multiview component link')
    feet={r['role']:r for r in recipe_doc['bindings'] if r['role'].startswith('foot:')};observed={x['role']:x for x in link['feet']}
    for f in pack['feet']:
        k='foot:'+f['side']+':'+f['view'];n='component-'+k;need(k in feet and n in observed and observed[n]['observed_foot']==feet[k]['raw'] and observed[n]['raw']['sha256']==f['art']['sha256'],'foot component not exact independently generated art with original observed foot reference')
    return dict(format=ADOPT,authority='LINK_ONLY_EXISTING_CURRENT_APPROVED_C2_C3_ASSETS',canonical_entity=recipe_doc['canonical_entity'],actor=recipe_doc['actor'],state=recipe_doc['state'],
                recipe=PC.pin(rec[ri][1]),sheet=PC.pin(rec[si][1]),skeleton=PC.pin(rec[ki][1]),asset_pack=PC.pin(rec[pi][1]),multiview_pack=PC.pin(rec[mi][1]),renderer_multiview_verified=False,provider_authorized=False,production_release=False)
def adopted(c):
    m=Manifest(c.m.path,project=c.m.project,trust=c.m.trust);full=PC.exact(m,c,c.id);a=full[c.id][1];need(a['kind']==ADOPT_KIND and not a['draft'],'wrong adoption kind')
    rec={i:r for i,r in full.items() if i!=c.id}
    return adopt_selected(m,c,rec,[r['id'] for r in a['parents'] if rec[r['id']][1]['kind']!='code'],[r['id'] for r in a.get('guard_parents',[])])

def adoption_gate(c):
    try:
        need(adopted(c)==W.exact_json(c.file.read_bytes(),'candidate design adoption'),'adoption link differs')
        return finding(c,'CDA-01','PASS','exact already independently approved C2 and C3 linked to observed candidate source; no new approval or release',ADOPT_RULES)
    except (Exception,SystemExit):return finding(c,'CDA-01','FAIL','actual owner sheet or C3 visual/component/source proof unresolved',ADOPT_RULES)

REGISTRY=[dict(id=i,family='design-adoption',purpose=p,applies_to=['studio'],inputs=ins,unit='item',tolerance='exact role/bytes/signature',tolerance_source='independent candidate observation and existing C2/C3 gates',department='assets',severity='blocking',checker='assets/design_adoption.py:'+fn,controls=['f_design_adoption:test_exact_draft_recipe'],faults=['f_design_adoption:test_wrong_or_missing_geometry']+(['f_source_palette:test_exact_material_source_region','f_source_palette:test_current_source_palette_neutral_and_light','f_source_palette:test_guard_only_source_refused_before_actual_read'] if i in ('CDO-01','CDR-01') else [])) for i,p,ins,fn in (
 ('CDO-01','independent observed candidate roles, metric/source palette',[DR.PACK_KIND,OBS_KIND],'observation_gate'),
 ('CDR-01','unsigned canonical sheet metadata from independent observation',[OBS_KIND,RECIPE_KIND],'recipe_gate'),
 ('CDA-01','link exact currently approved C2/C3 to candidate lineage',[RECIPE_KIND,'character-sheet','skeleton','asset-pack'],'adoption_gate'))]


def stage_metadata(m,root,project,selected,guards,output,declared,*,mode,code_only=True):
    """Future trusted metadata-only recipe/adoption stage. No art copy, no
    owner signing, no inferred source geometry."""
    from finish import production_cel_worker as CW
    need(type(code_only) is bool and mode in ('character-sheet-recipe','candidate-design-adoption'),'invalid design metadata mode')
    if code_only:
        need(output is None,'code-only preview cannot stage')
        return dict(format=RECIPE,authority='CODE_ONLY_NO_DESIGN_ARTIFACT',art_approved=False,production_release=False)
    kind,name=(RECIPE_KIND,'character-sheet-recipe.json') if mode=='character-sheet-recipe' else (ADOPT_KIND,'candidate-design-adoption.json')
    need(type(declared) is dict and set(declared)=={'id','kind','path'} and declared['kind']==kind and RO.matches(declared,dict(id=declared['id'],kind=kind,path=name)) and plain(declared['id']),'wrong exact design metadata declaration')
    if kind==RECIPE_KIND:
        from assets import generated_design_observation as GO
        from studio import media_authority as MA
        if any(GO.generated_ancestry(m,i) for i in selected):MA.active(mode)
    p=CW.attempt_folder(m,output);live,c,rec=CW.selected_tree(m,root,project,selected,guards)
    PC.approved(c,live,[*selected,*guards])
    data_ids=[i for i in selected if rec[i][1]['kind']!='code']
    if kind==RECIPE_KIND:
        oi=_role(rec,data_ids,OBS_KIND);d=derive_observation(live,c,rec,data_ids,_read(rec,oi),review_required=True)
    else:d=adopt_selected(live,c,rec,data_ids,guards)
    CW.snapshot_same(live,c,rec,selected,guards);raw=W.canon(d)+b'\n';name=declared['path'];W.atomic_output(p,{name:raw});f=p/name
    try:
        CW.snapshot_same(live,c,rec,selected,guards);need(f.is_file() and not f.is_symlink() and W.sha(f.read_bytes())==W.sha(raw),'staged design metadata changed')
    except Exception:
        if p.resolve()==p and f.is_file() and not f.is_symlink() and W.sha(f.read_bytes())==W.sha(raw):f.unlink()
        raise
    return dict(format=RECIPE,mode=mode,output=dict(id=declared['id'],kind=kind,path=name,sha256=W.sha(raw)),selected=[PC.pin(rec[i][1]) for i in selected],guards=[PC.pin(rec[i][1]) for i in guards],provider_authorized=False,production_release=False,authority='METADATA_ONLY_NO_NEW_ART_OR_OWNER_APPROVAL')
