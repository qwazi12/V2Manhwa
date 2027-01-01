"""Exact per-item visual review of existing C2/C3 art, not an art generator.

A mechanical PASS only covers scope and current bytes. An independent reviewer
must examine every scoped comparison; the gate never claims likeness, fingers,
identity, palette, or seams from metadata. Missing source or visual evidence
cannot be waived. Compatibility of standalone pieces is not assembled-shot QA.
"""
from pathlib import Path
import sys
ROOT=Path(__file__).resolve().parents[1]
for p in (ROOT,ROOT/'studio',ROOT/'gates'):
    if str(p) not in sys.path:sys.path.insert(0,str(p))
from assets import pack as P, pack_gate as PG
from rendered import finding,on_record
RULES=VERSION='pack-visual-review-3'

class Missing(ValueError):pass
def need(ok,msg):
    if not ok:raise ValueError(msg)
def have(ok,msg):
    if not ok:raise Missing(msg)
def pin_identity(row):
    return {k:row[k] for k in ('id','version','fp','sha256','kind')}

def scope(pack,sheet,skel,design,resolve,panel,*,authored=None):
    """Build independent named comparison units; resolve(ref,folder_role)
    and panel(ref) must check live registered file bytes and return exact pins.
    Returns scopes and explicit unavailable scopes; no artistic inference.
    """
    need(pack['format']==P.PACK and pack['actor']==sheet['character']==skel['character'],'pack actor mismatch')
    actor=pack['actor']; index=P.source_index(sheet,design); result=[];missing=[]
    def emit(key,question,refs,details=None,extra_sources=()):
        need(not any(r['key']==key for r in result+missing),'duplicate visual comparison scope '+key)
        try:
            arts=[];sources={}
            def source(sr):
                k=sr['id'];need(k in index and sr['sha256']==index[k]['sha256'],'wrong source role/hash '+str(k))
                z=index[k];owner='hand' if k.startswith('hand:') else 'design'
                art=resolve(z,owner)
                p=z.get('sources') or []
                if authored is not None:
                    have(not p and z.get('authored')==authored.get(z['id']) and z.get('authored') is not None,'missing exact approved original authored scope for '+k)
                    sources[k]=dict(role=z.get('role') or (z.get('side')+' '+z.get('face')),image=art,authored=authored[z['id']],panels=[],inferred=False)
                else:
                    have(bool(p),'no original source region for '+k)
                    sources[k]=dict(role=z.get('role') or (z.get('side')+' '+z.get('face')),image=art,panels=[panel(v) for v in p],inferred=z.get('inferred') is True)
            for ref,folder in refs:
                arts.append(resolve(ref,folder))
                if folder=='pack':
                    have(bool(ref.get('sources')),'component has no source reference')
                    for s in ref['sources']:source(s)
                elif folder=='design' or folder=='hand':
                    source(dict(id=folder+':'+ref['id'],sha256=ref['sha256']))
                else:raise ValueError('untyped visual role')
            for s in extra_sources:source(s)
            have(bool(arts or sources),'no visual bytes for '+key);have(bool(sources),'no source comparison for '+key)
            if authored is not None:question+='; compare against actual approved authored design views and explicit original text intent, not nonexistent source panel artwork'
            record=dict(key=key,actor=actor,question=question,art=arts,sources=[sources[k] for k in sorted(sources)],details=details or {})
            result.append(record)
        except Missing as e: missing.append(dict(key=key,actor=actor,reason=str(e),question=question))
    def exact_ids(rows,key,want,label):
        ids=[key(x) for x in rows];need(len(ids)==len(set(ids)) and set(ids)==set(want),label+' incomplete or duplicate')
    exact_ids(pack['body'],lambda x:x['part'],skel['parts'],'canonical parts')
    for x in sorted(pack['body'],key=lambda x:x['part']):
        n=x['part'];g=skel['parts'][n]
        need(x['actor']==actor and x['side']==P.side_of(n) and x['socket']==g['frame'] and P.same(x['geometry'],g) and x['material']==P.palette_name(n),'wrong body side, socket, material or geometry '+n)
        refs=[(x['art'],'pack')]
        if x['material']=='hand':
            refs += [(z,'hand') for z in sheet['hands'] if z['side']==x['side']]
        emit('part:'+n,'Compare source likeness, anatomical shape, correct side and distinct contour; for digits verify correct finger segment, not mirrored/copy; inspect crop edges and palette',refs,dict(part=n,side=x['side'],socket=x['socket'],geometry=g,material=x['material']))
    exact_ids(pack['feet'],lambda x:(x['side'],x['view']),[(s,v) for s in 'LR' for v in ('sole','profile')],'foot views')
    for x in sorted(pack['feet'],key=lambda x:(x['side'],x['view'])):
        s,v=x['side'],x['view'];need(x['part']==s+'foot' and x['socket']==skel['parts'][s+'foot']['frame'],'wrong foot role')
        emit('foot:'+s+':'+v,'Compare foot shape, side, toes/sole and heel anatomy; part shape, no claim of articulated sole/foot roll',[(x['art'],'pack')],dict(side=s,view=v,socket=x['socket']))
    V=pack['source_views'];need(set(V['turnarounds'])==set(P.SH.VIEWS),'turnaround coverage')
    need(set(V['expressions'])==set(P.SH.HEAD)|set(sheet['expressions']),'expression coverage')
    def view(name,row,role):
        key=row['id'];need(key in index and key.startswith('design:') and index[key]['role']==role and row['sha256']==index[key]['sha256'],'source role swap '+name)
        return index[key]
    viewarts=[]
    for name,row in sorted(V['turnarounds'].items()):
        z=view(name,row,P.SH.VIEWS[name]);viewarts.append((z,'design'))
        emit('turnaround:'+name,'Compare facial and body identity, profile, hair/costume silhouette, retained asymmetry and scale to source',[(z,'design')],dict(view=name,yaw=row['yaw'],landmarks=row['landmarks']))
    for name,row in sorted(V['expressions'].items()):
        z=view(name,row,'expression:'+name)
        emit('expression:'+name,'Compare expression, eyes, brow, mouth, jaw, face direction and identity to source',[(z,'design')],dict(expression=name))
    exact_ids(V['hands'],lambda x:x['id'],['hand:'+x['id'] for x in sheet['hands']],'hand views')
    handsets=set()
    for h in sorted(V['hands'],key=lambda x:x['id']):
        z=index[h['id']];side,face=h['side'],h['face'];need(side==z['side'] and face==z['face'] and h.get('pose')==z.get('pose') and h['sha256']==z['sha256'] and h['landmarks']==z['landmarks'],'hand role/pose/landmark mismatch')
        handsets.add((side,face));need(set(P.SH.HAND_MARKS)<=set(h['landmarks']),'missing anatomical digit landmarks')
        emit('hand:'+h['id'],'Compare palm/back side, actual five distinct digits, thumb orientation, proportions, anatomy and pose',[(z,'hand')],dict(side=side,face=face,pose=h.get('pose'),landmarks=h['landmarks']))
        for digit in P.SK.FINGERS:
            keys=[digit+'1',digit+'4']
            emit('digit:'+h['id']+':'+digit,'Verify this specific digit at the supplied base/tip on the correct hand: side, shape, length, direction and distinct ownership',[(z,'hand')],dict(side=side,face=face,digit=digit,landmarks={k:h['landmarks'][k] for k in keys}))
    need(handsets=={(s,f) for s in 'LR' for f in ('palm','back')},'missing hand side/face')
    need(P.same(pack['materials'],{n:P.material(n,sheet) for n in sheet['palette']['neutral']}),'palette differs from approved sheet')
    for material,p in sorted(pack['materials'].items()):
        refs=[(x['art'],'pack') for x in pack['body'] if x['material']==material]
        refs += [(x['art'],'pack') for st in pack['states'] for x in st['costume'] if x['material']==material]
        refs += [(st['hair']['art'],'pack') for st in pack['states'] if st['hair']['status']=='present' and st['hair']['material']==material]
        emit('palette:'+material,'Compare actual colour/material consistency in each registered component and whole source views; no numerical hue inference without lighting evidence',refs+viewarts,dict(material=material,rgb_by_light=p['rgb_by_light']))
    need(pack['states'] and len({s['id'] for s in pack['states']})==len(pack['states']),'missing/duplicate costume state')
    for st in sorted(pack['states'],key=lambda x:x['id']):
        sid=st['id'];exact_ids(st['costume'],lambda x:(x['name'],x['side']),[(x['name'],x['side']) for x in sheet['costume']],'costume roster')
        for x in sorted(st['costume'],key=lambda x:(x['name'],x['side'])):
            k=next(y for y in sheet['costume'] if y['name']==x['name'] and y['side']==x['side'])
            need(x['anchor']==k['anchor'] and x['joins']==k['joins'],'costume joins or anchor mismatch')
            emit('costume:'+sid+':'+x['side']+':'+x['name'],'Compare visible costume state, side, material, folds, silhouette and attachment compatibility; no claim of assembled motion',[(x['art'],'pack')]+viewarts,dict(state=sid,side=x['side'],name=x['name'],anchor=x['anchor'],joins=x['joins'],material=x['material']))
        hair=st['hair'];need(hair['status'] in ('present','absent') and hair['anchor']=='head','hair role mismatch')
        need((hair['art'] is not None)==(hair['status']=='present'),'hair art/status contradiction')
        emit('hair:'+sid,'Compare source hair presence or absence, silhouette, style, attachments and palette; not dynamic motion proof',([(hair['art'],'pack')] if hair['art'] else [])+viewarts,dict(state=sid,status=hair['status'],anchor=hair['anchor'],material=hair['material']),hair['sources'])
    need(pack['active_state'] in {s['id'] for s in pack['states']},'active state not supplied')
    exact_ids(pack['props'],lambda x:x['id'],[x['role'].split(':',1)[1] for x in design['assets'] if x['role'].startswith('prop:')],'prop roster')
    for x in sorted(pack['props'],key=lambda x:x['id']):
        side=x['side'];need(side in 'LR' and x['owner']==actor and x['socket']==side+'wrist' and x['grip_patch']==side+'palm','prop wrong owner or grip')
        handrefs=[(index[v['id']],'hand') for v in V['hands'] if v['side']==side]
        emit('prop:'+x['id'],'Compare source prop identity, material, scale, correct owner/side and rest grip compatibility, not acquired contact/load',[(x['art'],'pack')]+handrefs,dict(prop=x['id'],side=side,socket=x['socket'],grip_patch=x['grip_patch'],hand_grip_point=x['hand_grip_point'],prop_grip_point=x['prop_grip_point']),[x['source']])
    # Rest-piece compatibility only; actual assembled pose/seam must be checked
    # downstream. Link every joint socket with all exact adjacent components.
    parts=pack['body'];joint_names={x['name'] for x in skel['joints']}
    for socket in sorted({x['socket'] for x in parts}):
        need(socket in joint_names,'unknown part socket')
        parent=next(x.get('parent') for x in skel['joints'] if x['name']==socket)
        refs=[(x['art'],'pack') for x in parts if x['socket'] in (socket,parent)]
        emit('join:'+socket,'Inspect rest part edge, adjacent part proportions and cut compatibility against whole source views; actual assembled seam/occlusion is downstream, not approved here',refs+viewarts,dict(socket=socket,parent=parent))
    return result,missing

def gate(c):
    def f(rule,v,key,text,units=(),kind='measured',missing=(),record=None):
        x=finding(rule,v,text,'exact current source and visual comparison evidence; independent artistic review required',entity=key,unit='asset',units=units,required=list(units)+list(missing),kind=kind,source='live registered package, authored art and original panel regions',checker=('assets/pack_visual_review.py',VERSION),artifact=on_record(c.m,c.id,c.file),at=key)
        if record is not None:x['visual_comparison']=record
        return x
    try:
        import gateset as GS
        import policy as CK
        m,records,base,sp,kp,cp,pd,rp,rh,used,sid,kid,cid=PG._record_refs(c,'pack')
        a=records[c.id][1];rv=CK.POLICY['gates']['asset-pack']['pack']
        rows=GS.witness_rows(m,c.id,a['version'],a['fp'],'pack',rv)
        have(c.found(c.id,'pack')=='PASS' and rows is not None and all(any(x['rule']==r and x['verdict']=='PASS' for x in rows) for r in ('PAC-01','PAC-02')),'current technical PAC-01/02 PASS witness not available')
        have(not any(b.get('draft') for p,b in records.values()),'draft source/package cannot enable review')
        pack=P.read_json(c.file);sheet=P.read_json(sp);skel=P.read_json(kp);
        from assets.design_paths import scoped_base,SCOPE
        sb=scoped_base(sheet,sp.parent,m.root);root_scoped=sheet.get('path_scope')==SCOPE
        dp=P.safe_file(sb,sheet['design_set']['file'],'design set');design=P.read_json(dp)
        from assets import original_provenance as OP
        authored=OP.current_context(c,sid)
        folders={'pack':base,'design':scoped_base(design,dp.parent,m.root),'hand':sb}
        # Exact catalog ancestor subset (not unrelated pack-only parents).
        R=PG._closure(m,cid,PG._declared(c));by_path={}
        selected=m._upstream(cid)|{cid}
        for i,(p,b) in R.items():
            if i in selected:by_path.setdefault(p,[]).append(b)
        def checked(path,hash_,kinds):
            hits=[b for b in by_path.get(path,[]) if b['kind'] in kinds and b['sha256']==hash_]
            have(len(hits)==1,'missing/ambiguous exact registered visual '+str(path.name))
            need(P.sha(path.read_bytes())==hash_,'visual bytes changed')
            b=hits[0];g={'component-materialized':'component-materialized','design-view-materialized':'view-materialized'}.get(b['kind'])
            if g:have(c.found(b['id'],g)=='PASS','current typed component/view materialization witness missing')
            return pin_identity(b)
        def resolve(ref,role):
            path=P.safe_file(folders[role],ref['file'],'visual review')
            types={'component-materialized'} if role=='pack' else {'design-view-materialized'}
            if authored is None and not root_scoped:types.add('data')
            r=checked(path,ref['sha256'],types)
            return dict(**r,path=path.relative_to(base).as_posix(),size=ref['size'])
        def panel(ref):
            pn=ref['panel']
            if isinstance(pd,dict):
                path=pd.get(pn);have(path is not None,'missing authorized source panel '+pn)
                return dict(**checked(path,ref['sha256'],{'panel','data'}),panel=pn,region=ref['region'])
            hits=[p for p in by_path if p.is_relative_to(pd) and p.stem==pn and any(b['kind']=='panel' and b['sha256']==ref['sha256'] for b in by_path[p])]
            have(len(hits)==1,'missing/ambiguous source panel '+pn)
            return dict(**checked(hits[0],ref['sha256'],{'panel'}),panel=pn,region=ref['region'])
        result,missing=scope(pack,sheet,skel,design,resolve,panel,authored=authored)
        need(PG._closure(type(m)(m.path,project=m.project,trust=m.trust),c.id,PG._declared(c))==records,'source changed while scoping review')
        out=[f('PAV-01','PASS',c.id,'exact technical witness and original-source comparison scope enumerated',[c.id])]
        for r in result:out.append(f('PAV-02','NEEDS REVIEW',r['key'],r['question'],[r['key']+':'+P.digest(r)],'proxy',record=r))
        for r in missing:out.append(f('PAV-03','NEEDS REVIEW',r['key'],r['reason'],kind='declared',missing=[r['key']],record=r))
        return out
    except Missing as e:return [f('PAV-03','NEEDS REVIEW',c.id,str(e),kind='declared',missing=[c.id])]
    except (ValueError,TypeError,KeyError,AttributeError,OSError,IndexError) as e:return [f('PAV-01','FAIL',c.id,str(e),missing=[c.id])]

def _r(id,why,control,fault):
    return dict(id=id,family='asset',purpose=why,applies_to=['asset','character'],inputs=['asset-pack','character-sheet','skeleton','asset-catalog','registered panel and component images'],unit='asset',tolerance='exact scope/source identity, independent visual judgment only',tolerance_source='assets/pack_visual_review.py',department='assets',severity='blocking',checker='assets/pack_visual_review.py',controls=['pack_visual_review:'+control],faults=['pack_visual_review:'+fault])
REGISTRY=[
    _r('PAV-01','current registered art and source review scope derives from current technical PAC-01/02 witness','test_complete_canonical_scopes','test_wrong_role_and_missing_canon'),
    _r('PAV-02','independent signed artistic review by exact canonical component, view, side, digit, costume, source or join scope','test_complete_canonical_scopes','test_hand_pose_and_panel_hash_change'),
    _r('PAV-03','unavailable original panel, image or technical gate cannot be waived by visual review','test_complete_canonical_scopes','test_missing_technical_witness_is_unwaivable'),
]
