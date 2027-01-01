"""Root-scoped native rendered evidence: exact immutable paths, never copy.

Opaque candidate output PNGs were independently read back by the native
candidate gate. An observer may name already registered visible masks only;
its blind receipt is re-witnessed later. Amodal/empty-plate capabilities must
be built and independently accepted; no generic data or path fallback.
"""
from pathlib import Path
from assets.design_paths import resolve
from render import native_layer_provenance as N, raster_provenance as RPV,proof_on_record as P
from manifest import Manifest
SCOPE='registered-project-root'
VISIBLE='native-render-visible-mask';AMODAL='native-render-amodal-mask';PLATE='native-render-empty-plate'
KINDS=(VISIBLE,AMODAL,PLATE)
ROLE={VISIBLE:'visible',AMODAL:'amodal',PLATE:'empty-plate'}
RULES='native-render-assets-1'
def need(ok,msg):
    if not ok:raise ValueError(msg)
def digest(scope,kind,logical):
    return P.sha(P.canonical(dict(format=RULES,candidate=scope['candidate'],rate=scope['rate'],frame=scope['n'],i=scope['i'],shot=scope['shot'],role=ROLE[kind],logical=logical)))
def expected_draws(scope,kind,logical):
    if kind==PLATE:actor,side,part='set','C','empty-plate'
    else:
        l=scope['logical'].get(logical);need(l is not None,'unknown native logical part')
        actor=l.get('actor') or 'set';side=l.get('side') or 'C';part=l.get('part') or logical
    return dict(actor=actor,side=side,part=part,item=digest(scope,kind,logical))

def path_ref(root,path,sha256):
    p=resolve(root,path);need(P.validhex(sha256),'invalid source bytes pin')
    return p

def check_scope(a,scope,kind,logical,selected_ids):
    need(a['kind']==kind and a['id'] in selected_ids and not a.get('draft'),'mask/plate is not exact selected typed current artifact')
    need(a.get('draws')==expected_draws(scope,kind,logical) and a.get('shot')==scope['shot'] and a.get('frames')==[scope['i'],scope['i']+1],'native mask/plate belongs to another exact part/rate/frame/role')
    expected={scope['candidate']['id']}|({scope['ledger_id']} if kind==PLATE else set())
    need(set(N.selected(a))==expected and len(N.selected(a))==len(expected),'native mask/plate belongs to another candidate/ledger or untrusted source')

def registered_assets(root,bundle,scopes,records,selected_ids,*,verify_bytes):
    """Pure path/identity scope of already registered artifacts.

    verify_bytes is the live registry's exact-byte reader; tests may provide
    only fake metadata. This does not certify observer pixels, amodal or plate.
    """
    need(bundle.get('path_scope')==SCOPE,'native rendered evidence must declare exact registered project root paths')
    ids=set(selected_ids);used=set();paths={};visible={};seen=set();videos=set();verified_videos=set()
    def by_ref(ref,kind,scope,logical):
        need(isinstance(ref,dict) and set(ref)=={'path','sha256'},'mask requires canonical exact reference only')
        path=path_ref(root,ref['path'],ref['sha256']);hits=[(i,a) for i,(p,a) in records.items() if i in ids and p==path and a['kind']==kind and a['sha256']==ref['sha256']]
        need(len(hits)==1,'missing/ambiguous exact directly selected native typed mask/plate')
        i,a=hits[0];need(i not in used,'mask/plate reused or aliased across role/frame');check_scope(a,scope,kind,logical,ids);verify_bytes(i)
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
                z=f['plate'];by_ref({k:z[k] for k in ('path','sha256')},PLATE,scope,'empty-plate')
        if D.get('video'):
            v=D['video'];need(isinstance(v,dict) and set(v)=={'path','sha256'},'visual clip requires exact registered path/hash')
            p=path_ref(root,v['path'],v['sha256']);hit=[(i,a) for i,(z,a) in records.items() if i in ids and z==p and a['kind']=='video' and a['sha256']==v['sha256']]
            need(len(hit)==1,'visual clip is not an exact selected typed registered artifact')
            i,a=hit[0];need(i not in videos and not a.get('draft') and {s['candidate']['id'] for s in scopes.values()}<=set(N.selected(a)),'visual clip belongs to another candidate or is duplicated')
            videos.add(i);verify_bytes(i);verified_videos.add((str(r),v['path'],v['sha256']));paths[(v['path'],v['sha256'])]=p
    owed={i for i in ids if records[i][1]['kind'] in KINDS}
    need(used==owed,'unused/extra native mask or empty plate source')
    return dict(paths=paths,visible=visible,used=used,videos=videos,verified_videos=verified_videos)

def live(c,bundle,scopes):
    from policy import POLICY
    from gateset import witness,witness_rows
    m=Manifest(c.m.path,project=c.m.project,trust=c.m.trust);records=RPV.closure(m,c.id,c.project,c.root);A=m.d['artifacts'];direct=N.selected(A[c.id])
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
    for r,path,h in ans['verified_videos']:
        ids=[i for i in ans['videos'] if records[i][0]==resolve(m.root,path) and A[i]['sha256']==h]
        need(len(ids)==1 and len([o for st in c.project['stages'] for o in st['makes'] if o['id']==ids[0] and str(o.get('fps'))==r])==1,'native verified video belongs to another rate')
    need(RPV.closure(Manifest(m.path,project=m.project,trust=m.trust),c.id,c.project,c.root)==records,'native root asset scope changed')
    return ans
