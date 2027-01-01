"""Root-scoped native rendered evidence: exact immutable paths, never copy.

Opaque candidate output PNGs were independently read back by the native
candidate gate. An observer may name already registered visible masks only;
its blind receipt is re-witnessed later. Amodal/empty-plate capabilities must
be built and independently accepted; no generic data or path fallback.
"""
from studio import role_output as RO
from pathlib import Path
from assets.design_paths import resolve
from render import native_layer_provenance as N, raster_provenance as RPV,proof_on_record as P
from manifest import Manifest
SCOPE='registered-project-root'
VISIBLE='native-render-visible-mask';AMODAL='native-render-amodal-mask';PLATE='native-render-empty-plate'
KINDS=(VISIBLE,AMODAL,PLATE)
ROLE={VISIBLE:'visible',AMODAL:'amodal',PLATE:'empty-plate'}
RULES='native-render-assets-2'
def need(ok,msg):
    if not ok:raise ValueError(msg)
def digest(scope,kind,logical):
    return P.sha(P.canonical(dict(format=RULES,candidate=scope['candidate'],rate=scope['rate'],frame=scope['n'],i=scope['i'],shot=scope['shot'],role=ROLE[kind],logical=logical)))
def expected_draws(scope,kind,logical):
    if kind==PLATE:actor,side,part='set','C','empty-plate'
    else:
        l=scope.get('nonactors',{}).get(logical) or scope['logical'].get(logical);need(l is not None,'unknown native logical part')
        actor=l.get('actor') or 'set';side=l.get('side') or 'C';part=l.get('part') or logical
    return dict(actor=actor,side=side,part=part,item=digest(scope,kind,logical))

def path_ref(root,path,sha256):
    p=resolve(root,path);need(P.validhex(sha256),'invalid source bytes pin')
    return p

def check_scope(a,scope,kind,logical,selected_ids,*,records=None):
    need(a['kind']==kind and a['id'] in selected_ids and not a.get('draft'),'mask/plate is not exact selected typed current artifact')
    need(a.get('draws')==expected_draws(scope,kind,logical) and a.get('shot')==scope['shot'] and a.get('frames')==[scope['i'],scope['i']+1],'native mask/plate belongs to another exact part/rate/frame/role')
    parents=N.selected(a);need(records is not None and len(set(parents))==len(parents) and all(i in records for i in parents),'exact selected independent mask/plate evidence parent records required')
    by={records[i][1]['kind']:i for i in parents};need(len(by)==len(parents) and by.get('bloodshot-render-candidate')==scope['candidate']['id'],'foreign candidate or duplicate selected role')
    if kind==VISIBLE:need(set(by)=={'bloodshot-render-candidate','native-render-visible-acquisition'},'visible requires exact independent acquisition, not renderer mask')
    elif kind==AMODAL:need(set(by)=={'bloodshot-render-candidate','native-render-amodal-job'},'amodal requires exact independent expected silhouette job')
    else:
        bg=[l for l in scope['logical'].values() if l['kind']=='background']
        need(len(bg)==1 and set(by)=={'bloodshot-render-candidate','bloodshotlayers','motion','camera','picture-plan','plate','background-plate-catalog'} and by['bloodshotlayers']==scope['ledger_id'] and by['plate']==bg[0]['source']['id'] and by['background-plate-catalog']==bg[0]['catalog']['id'],'empty plate requires exact independently approved source/current candidate/ledger')

def registered_assets(root,bundle,scopes,records,selected_ids,*,verify_bytes):
    """Pure path/identity scope of already registered artifacts.

    verify_bytes is the live registry's exact-byte reader; tests may provide
    only fake metadata. This does not certify observer pixels, amodal or plate.
    """
    need(bundle.get('path_scope')==SCOPE,'native rendered evidence must declare exact registered project root paths')
    ids=set(selected_ids);used=set();paths={};visible={};plates={};seen=set();videos=set();verified_videos=set()
    def by_ref(ref,kind,scope,logical):
        need(isinstance(ref,dict) and set(ref)=={'path','sha256'},'mask requires canonical exact reference only')
        path=path_ref(root,ref['path'],ref['sha256']);hits=[(i,a) for i,(p,a) in records.items() if i in ids and p==path and a['kind']==kind and a['sha256']==ref['sha256']]
        need(len(hits)==1,'missing/ambiguous exact directly selected native typed mask/plate')
        i,a=hits[0];need(i not in used,'mask/plate reused or aliased across role/frame');check_scope(a,scope,kind,logical,ids,records=records);verify_bytes(i)
        used.add(i);paths[(ref['path'],ref['sha256'])]=path
        return i
    for r,D in (bundle.get('rates') or {}).items():
        for f in D.get('frames') or []:
            k=(str(r),f['frame']);scope=scopes.get(k);need(scope is not None and k not in seen,'foreign/duplicate native observed frame')
            N.binding(scope,f);seen.add(k)
            image=scope['candidate_image'];path=path_ref(root,image['path'],image['sha256']);paths[(image['path'],image['sha256'])]=path
            masks={}
            for o in (f.get('observed') or {}).get('parts') or []:
                logical=o['id']
                if o.get('visible'):
                    by_ref(o['visible'],VISIBLE,scope,logical);masks[logical]=o['visible']
                if o.get('amodal'):
                    by_ref(o['amodal'],AMODAL,scope,logical)
            visible[k]=masks
            if f.get('plate'):
                z=f['plate'];i=by_ref({k:z[k] for k in ('path','sha256')},PLATE,scope,'empty-plate');plates[k]=(i,z)
        if D.get('video'):
            v=D['video'];need(isinstance(v,dict) and set(v)=={'path','sha256'},'visual clip requires exact registered path/hash')
            p=path_ref(root,v['path'],v['sha256']);hit=[(i,a) for i,(z,a) in records.items() if i in ids and z==p and a['kind']=='video' and a['sha256']==v['sha256']]
            need(len(hit)==1,'visual clip is not an exact selected typed registered artifact')
            i,a=hit[0];need(i not in videos and not a.get('draft') and {s['candidate']['id'] for s in scopes.values()}<=set(N.selected(a)),'visual clip belongs to another candidate or is duplicated')
            videos.add(i);verify_bytes(i);verified_videos.add((str(r),v['path'],v['sha256']));paths[(v['path'],v['sha256'])]=p
    owed={i for i in ids if records[i][1]['kind'] in KINDS}
    need(used==owed,'unused/extra native mask or empty plate source')
    return dict(paths=paths,visible=visible,plates=plates,used=used,videos=videos,verified_videos=verified_videos)

def verified_video_declarations(project,root,records,assets,videos,verified):
    from film import visual_video as VV
    for r,path,h in verified:
        ids=[i for i in videos if records[i][0]==resolve(root,path) and assets[i]['sha256']==h and assets[i]['kind']=='video']
        need(len(ids)==1,'native verified video missing or duplicate registered asset')
        d=VV.declaration(RO.declared_output(project,ids[0],'video'));need(str(d['fps'])==r,'native verified video belongs to another rate')

def live(c,bundle,scopes):
    from policy import POLICY
    from gateset import witness,witness_rows
    # Native rendered aggregation is an actual private source-read stage.
    # Recheck each exact typed independent producer before any path/hash.
    from studio import media_authority as MA
    from render.native_render_media_worker import declared_for,Hold
    try:MA.active('observed-render')
    except MA.Refused as e:raise N.Hold('current signed native observation aggregate scope required') from e
    m=Manifest(c.m.path,project=c.m.project,trust=c.m.trust);A=m.d['artifacts'];direct=N.selected(A[c.id])
    for i in direct:
        if A[i]['kind'] in KINDS:
            try:declared_for(c,m,i,A[i]['kind'])
            except Hold as e:raise N.Hold(str(e)) from e
    records=RPV.closure(m,c.id,c.project,c.root)
    # Verify original files by streaming/steady bounded read, then require
    # actual current independent media gate witnesses (not a source label).
    def bytes_of(i):
        a=A[i];kind=a['kind']
        if kind==VISIBLE:gate='observer-delivery'
        elif kind==AMODAL:gate='independent-amodal'
        elif kind==PLATE:gate='plate-replay'
        else:gate='delivered'
        v=POLICY['gates'][kind].get(gate)
        if not v or str(v).startswith('not-') or witness(m)(i,a['version'],a['fp'],gate,v)!='PASS':
            raise N.Hold('current independent '+kind+' '+gate+' proof missing')
        if kind=='video':
            rows=witness_rows(m,i,a['version'],a['fp'],gate,v)
            need(rows and any(x.get('rule')=='VV-01' and x.get('verdict')=='PASS' for x in rows),'native visual clip requires exact independent lossless VV witness')
            # No codec invocation here; file already on record and independently verified.
            from manifest import sha
            need(sha(records[i][0])==a['sha256'],'actual native visual clip changed')
        else:RPV.stable(records,i,P.MAX_PNG)
    ans=registered_assets(m.root,bundle,scopes,records,direct,verify_bytes=bytes_of)
    from render import native_nonactor_observation as NNO
    from finish import production_cels as PC
    def one(kind):
        hits=[i for i in direct if A[i]['kind']==kind];need(len(hits)==1,'exact selected native nonactor role '+kind);return hits[0]
    pi,mi,ci=[one(k) for k in ('picture-plan','motion','camera')]
    Pdoc,Mdoc,Cdoc=[RPV.jd(records,i) for i in (pi,mi,ci)]
    from gates import body_topology as BT
    try:ans['skeletons']=BT.registered_skeletons(m,records,mi,Mdoc,c=c)
    except PC.Hold as ex:raise N.Hold(str(ex)) from ex
    ans['nonactors']={}
    for r,D in bundle['rates'].items():
        for f in D['frames']:
            k=(str(r),f['frame']);sc=scopes[k]
            try:geo,sources,holds=NNO.geometry(sc,records,Pdoc,Mdoc,Cdoc)
            except PC.Hold as ex:raise N.Hold(str(ex)) from ex
            if not geo and f.get('nonactor_scope_sha256') is None:
                # Old actor-only files cannot authorize a new native frame
                # successor; exact independent frame gate remains mandatory.
                raise N.Hold('current exact native nonactor source scope digest missing')
            if holds:raise N.Hold('native source coverage unresolved: '+str(holds)[:300])
            need(f.get('nonactor_scope_sha256')==NNO.digest(geo),'native frame nonactor scope differs from independent replay')
            visible={x['id']:x['visible'] for x in f['observed']['parts'] if x.get('visible')}
            amodal={x['id']:x['amodal'] for x in f['observed']['parts'] if x.get('amodal')}
            path=path_ref(m.root,f['image']['path'],f['image']['sha256']);raw=P.safe_bytes(path,P.MAX_PNG);need(P.sha(raw)==f['image']['sha256'],'current observed image changed')
            pixels=P.decode_png(raw,Pdoc['size'],'frame')
            try:ans['nonactors'][k]=NNO.check_masks(m.root,Pdoc['size'],geo,visible,amodal,sources,pixels)
            except PC.Hold as ex:raise N.Hold(str(ex)) from ex
    from render.native_render_media_worker import plate_reference
    for key,(i,z) in ans['plates'].items():
        try:expected=plate_reference(c,m,records,i,scopes[key],None)
        except Hold as e:raise N.Hold(str(e)) from e
        need(z==expected,'native frame empty plate descriptor does not match current independently verified source')
    verified_video_declarations(c.project,m.root,records,A,ans['videos'],ans['verified_videos'])
    need(RPV.closure(Manifest(m.path,project=m.project,trust=m.trust),c.id,c.project,c.root)==records,'native root asset scope changed')
    return ans
