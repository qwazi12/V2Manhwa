"""C3 actor asset-pack contract. Deterministic packing of a signed creative catalog.

A catalog approves NEW component/state/prop art ONCE, with real owner signature.
A pack is generated automatically from those exact existing signed records; no
new owner decision or signature on each derivation. Never creates keys/approvals.
This worker only verifies identity/completeness/declared bindings, not rendered anatomy.
A signed relabelled L/R image can still be visually wrong; signed source refs do
not prove the drawn component depicts that exact region. Independent visual QC
must prove side, identity, seams, silhouette and artwork/source fidelity.
Pinned sheet/skeleton schema; deliberately fail closed after an incompatible adapter change.
"""
import argparse, hashlib, json, math, re, sys
from pathlib import Path
import unicodedata
import cv2
import numpy as np

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'character'))
import sheet as SH, skeleton as SK, common as CM, notmodelled as NM

VERSION='c3-pack-6'
# Format controls and variation selectors are C/M categories. Hangul
# fillers are letters (Lo), and the braille blank is a symbol (So).
_BLANK_GLYPHS = '\u115f\u1160\u3164\uffa0\u2800'
CATALOG='actor-asset-catalog-1'
PACK='actor-asset-pack-1'
PIN={'sheet.py':'9aa8094237d4c76a6fe5216eb809d91f43ab958a15ac5f1106d1afc6f01712b5',
     'skeleton.py':'0e1c9395d2d61c85d8b0eb5958bbd7dc81f9206eba498e92856089d32baa083a',
     'common.py':'40541b8f5af3a3fae9a691b3758299018dfb018468b2c72decd3fb29c0b501e5',
     'notmodelled.py':'ee97bd9c065a17f8000aa30cea09fc095035cbe1a735f83f60eeb3c5d8a53cfd'}
HEX=re.compile(r'[0-9a-f]{64}\Z')
ID=re.compile(r'[A-Za-z0-9][A-Za-z0-9_.:-]{0,127}\Z')
CAT_KEYS={'format','id','version','actor','sheet_sha256','skeleton_sha256','materials','body','feet','states','active_state','props','approval'}
ASSET_KEYS={'file','sha256','size','sources','reason'}
BODY_KEYS={'actor','part','side','socket','geometry','material','art'}
STATE_KEYS={'id','costume','hair'}
COSTUME_KEYS={'name','side','anchor','joins','material','art'}
HAIR_KEYS={'status','anchor','material','art','sources','reason'}
PROP_KEYS={'id','owner','side','socket','grip_patch','hand_grip_point','prop_grip_point','source','art'}
SIGNATURE_KEYS=set(CM.SG.FORM)|{'sig'}


class PackError(ValueError):pass


def require(cond,msg):
    if not cond:raise PackError(msg)


def canon(obj):return (json.dumps(obj,sort_keys=True,separators=(',',':'),ensure_ascii=True,allow_nan=False)+'\n').encode()
def digest(obj):return hashlib.sha256(canon(obj)).hexdigest()
def sha(data):return hashlib.sha256(data).hexdigest()
def keys(o,want,label):
    require(isinstance(o,dict) and set(o)==set(want),f'{label}: missing or unknown fields')


def ident(x,label):require(isinstance(x,str) and ID.fullmatch(x) is not None,f'{label}: invalid id');return x
def integer(x,label,n=1):require(type(x) is int and x>=n,f'{label}: invalid integer');return x
def hexsha(x,label):require(isinstance(x,str) and HEX.fullmatch(x) is not None,f'{label}: invalid hash');return x
def reason(x,label):
    require(isinstance(x,str),f'{label}: provenance reason required')
    visible=[c for c in x if c not in _BLANK_GLYPHS and unicodedata.category(c)[0] in 'LNPS']
    require(len(visible)>=8 and any(c.isalnum() for c in visible),
            f'{label}: visible provenance reason required')
def finite3(x,label):require(isinstance(x,list) and len(x)==3 and all(type(v) in (int,float) and math.isfinite(v) for v in x),f'{label}: invalid 3-vector')
def same(a,b):return canon(a)==canon(b)


def read_json(p):
    def pairs(items):
        d={}
        for k,v in items:
            require(k not in d,'duplicate JSON metadata key');d[k]=v
        return d
    def invalid(x):raise PackError('nonfinite JSON')
    return json.loads(Path(p).read_text(),object_pairs_hook=pairs,parse_constant=invalid)


def safe_file(base,ref,label):
    require(isinstance(ref,str) and ref and '\\' not in ref and not Path(ref).is_absolute() and '..' not in Path(ref).parts,f'{label}: unsafe relative path')
    base=Path(base).resolve();p=base/ref
    require(p.resolve().is_relative_to(base),f'{label}: path escapes asset root')
    q=base
    for part in Path(ref).parts:
        q=q/part;require(not q.is_symlink(),f'{label}: symlink path refused')
    require(p.is_file(),f'{label}: missing file')
    return p


def compat():
    require(SH.VERSION=='sht-5' and SK.VERSION=='skl-3' and NM.VERSION=='chr-1','unsupported character checker version; review adapter')
    for f,want in PIN.items():
        require(sha((ROOT/'character'/f).read_bytes())==want,'unsupported character schema; review/update C3 adapter')


def approval_facts(c):
    """Bind all catalog and adapter facts inside the current signer form."""
    binding=dict(action='approve-actor-asset-catalog',id=c['id'],version=c['version'],actor=c['actor'],
                 catalog_digest=digest({k:v for k,v in c.items() if k!='approval'}),
                 sheet_sha256=c['sheet_sha256'],skeleton_sha256=c['skeleton_sha256'],
                 adapter=VERSION,sheet_rule_version=SH.VERSION,skeleton_rule_version=SK.VERSION,
                 schema_pins=PIN)
    return dict(action=binding['action'],artifact=c['id'],version=c['version'],
                fingerprint=binding['catalog_digest'],entity=c['actor'],unit='catalog',
                units=['catalog'],decision='approved',checker_version=VERSION,evidence=digest(binding))


def decision_matches(record,facts):
    """Require exact decision scope, including empty fields and strict JSON types.

    Signature, role and replay checks still go through the current C2 signer.
    Standalone checking uses its process ledger, not a project manifest.
    """
    if not isinstance(record,dict) or set(record)!=SIGNATURE_KEYS:return False
    envelope={k:record[k] for k in ('signer','key_id','time','event')}
    if not all(isinstance(v,str) and v.strip() for v in envelope.values()):return False
    expected=CM.SG.facts(**facts,**envelope)
    return same({k:v for k,v in record.items() if k!='sig'},expected)


def binding(p,base,origin):
    p=Path(p).absolute()
    prefix=base if p.is_relative_to(base) else origin
    require(p.is_relative_to(prefix),'bound file outside pack root')
    rel=p.relative_to(prefix).as_posix()
    p=safe_file(base,rel,'bound record')
    return {'file':rel,'sha256':sha(p.read_bytes())}


def source_index(s,d):
    have={}
    for space,rows in (('design',d['assets']),('hand',s['hands'])):
        for a in rows:
            k=space+':'+a['id'];require(k not in have,'duplicate source identity')
            have[k]=a
    return have


def source_refs(rows,have,label):
    require(isinstance(rows,list) and rows,f'{label}: source provenance missing')
    used=set()
    for r in rows:
        keys(r,{'id','sha256'},label+' source')
        k=ident(r['id'],'source id');require(k not in used and k in have,f'{label}: unregistered or repeated source {k}');used.add(k)
        require(hexsha(r['sha256'],'source sha')==have[k]['sha256'],f'{label}: source hash mismatch')
    return used


def source_role_check(ids,have,label,kind,side=None,prop_id=None):
    # Only provable approved source roles, not inferred pixel-level source semantics.
    for src in ids:
        row=have[src]
        if src.startswith('hand:'):
            require(kind=='hand' and row.get('side')==side,f'{label}: unrelated or opposite-side hand source')
            continue
        role=row.get('role','')
        if kind=='prop':
            allowed=src==prop_id and role.startswith('prop:')
        elif kind in ('head','hair'):
            allowed=role.startswith('turnaround-') or role.startswith('expression:')
        else:
            allowed=role.startswith('turnaround-')
        require(allowed,f'{label}: incompatible approved source role {role}')

def picture(base,a,have,label,seen,*,identity=None,kind='body',side=None,prop_id=None):
    keys(a,ASSET_KEYS,label);reason(a['reason'],label);ids=source_refs(a['sources'],have,label)
    source_role_check(ids,have,label,kind,side,prop_id)
    p=safe_file(base,a['file'],label);raw=p.read_bytes()
    require(len(raw)<=64*1024*1024 and raw.startswith(b'\x89PNG\r\n\x1a\n'),f'{label}: expected bounded PNG')
    require(hexsha(a['sha256'],'art sha')==sha(raw),f'{label}: changed bytes')
    size=a['size'];require(isinstance(size,list) and len(size)==2,f'{label}: missing dimensions')
    w,h=[integer(v,'image dimension') for v in size]
    require(w*h<=8192*8192 and max(w,h)<=8192,f'{label}: image too large')
    require(len(raw)>=24 and int.from_bytes(raw[16:20],'big')==w and int.from_bytes(raw[20:24],'big')==h,f'{label}: PNG header size differs')
    img=cv2.imdecode(np.frombuffer(raw,np.uint8),cv2.IMREAD_UNCHANGED)
    require(img is not None and img.dtype==np.uint8 and img.ndim==3 and img.shape[:2]==(h,w) and img.shape[2] in (3,4),f'{label}: decoded image shape/type differs')
    if img.shape[2]==4:
        # Engineering visibility guard, not anatomical or artistic quality. Strong
        # alpha >=128; tiny sprites <=16 px can be genuinely a single pixel.
        # Larger standalone component assets must be reasonably cropped, with at
        # least four strong pixels and >=1% of their canvas. Padded/low-alpha
        # special effects need a distinct reviewed contract; none implied here.
        visible=int(np.count_nonzero(img[:,:,3]>=128))
        minimum=1 if w*h<=16 else max(4,math.ceil(w*h*.01))
        require(visible>=minimum,f'{label}: invisible or near-empty art ({visible} strong-alpha pixels; need {minimum})')
    # Compare the exact visible layer, independently of encoded bytes.
    # This buffer is private to imdecode. Keep straight color at every
    # nonzero alpha (no premultiplication, rounding or near-duplicate test).
    if img.shape[2]==3:
        img=cv2.cvtColor(img,cv2.COLOR_BGR2BGRA)
    else:
        img[img[:,:,3]==0,:3]=0
    key=(w,h,sha(np.ascontiguousarray(img)))
    mirror=(w,h,sha(np.ascontiguousarray(img[:,::-1])))
    # Across all states and asset categories, exact pixel reuse is allowed only
    # for the SAME logical costume/hair identity. No alias across identities,
    # even across mutually exclusive states, and no mirrored substitution.
    ident_key=identity or label
    for sig in (key,mirror):
        if sig in seen:
            owner,original=seen[sig]
            require(owner==ident_key and original==key,f'{label}: copied or exactly mirrored art cannot stand in for a separate part')
    seen[key]=(ident_key,key);seen[mirror]=(ident_key,key)
    return p


def palette_name(part):
    n=part[1:] if part[0] in 'LR' else part
    if n=='toes':return 'foot'
    if any(n==f+str(i) for f in SK.FINGERS for i in (1,2,3)):return 'hand'
    return n


def side_of(part):return part[0] if part[0] in 'LR' else 'C'


def material(key,s):
    return {'palette_key':key,'rgb_by_light':{l:p[key] for l,p in s['palette'].items()}}


def collect_refs(s,d,base,sheet_dir,design_dir):
    # Exact signed source references: roles/IDs and hashes, no new crop inference.
    def descriptor(space,a,folder):
        p=safe_file(folder,a['file'],'approved source image')
        r=binding(p,base,base)
        require(r['sha256']==a['sha256'],'source image bytes differ from signed source')
        return {'id':space+':'+a['id'],'sha256':a['sha256'],'file':r['file'],'size':a['size']}
    views={}
    for name,role in SH.VIEWS.items():
        a=[a for a in d['assets'] if a['role']==role]
        require(len(a)==1,'ambiguous or missing turnaround')
        views[name]={**descriptor('design',a[0],design_dir),'yaw':s['views'][name]['yaw'],'landmarks':s['views'][name]['landmarks']}
    expressions={}
    for name in dict.fromkeys(list(SH.HEAD)+s['expressions']):
        a=[a for a in d['assets'] if a['role']=='expression:'+name]
        require(len(a)==1,'ambiguous or missing expression')
        expressions[name]=descriptor('design',a[0],design_dir)
    hands=[]
    for side in 'LR':
        for face in ('palm','back'):
            a=[x for x in s['hands'] if x['side']==side and x['face']==face]
            require(len(a)>=1,'missing independently approved hand view')
            hands += [{'side':side,'face':face,'pose':x.get('pose'),**descriptor('hand',x,sheet_dir),'landmarks':x['landmarks']} for x in a]
            require(all(set(SH.HAND_MARKS)<=set(x['landmarks']) for x in a),'missing current C2 finger landmarks')
    return {'turnarounds':views,'expressions':expressions,'hands':hands}


def derive(base,sheet_path,skeleton_path,catalog_path,*,panels_dir,trust,reviews_path=None,reviews_sha256=None,authored=None):
    """Verify current approved sources then derive a deterministic (unsigned) pack."""
    compat()
    origin=Path(base).absolute();base=origin.resolve()
    require(trust is not None and Path(trust).is_dir(),'caller must supply trusted external signer registry')
    require(not Path(trust).resolve().is_relative_to(base),'signer registry must be external to asset root')
    require(authored is not None or (isinstance(panels_dir,dict) and bool(panels_dir)) or (panels_dir is not None and Path(panels_dir).is_dir()),'authorized source panel directory or current original authored provenance required')
    sr,kr,cr=[binding(p,base,origin) for p in (sheet_path,skeleton_path,catalog_path)]
    s,k,c=[read_json(p) for p in (sheet_path,skeleton_path,catalog_path)]
    require(s.get('format')==SH.FORMAT and s.get('fixture') is False,'requires nonfixture character-sheet-1')
    # Validate actual referenced files within sheet directory before old validators.
    from assets.design_paths import scoped_base,SCOPE
    sp=scoped_base(s,Path(sheet_path).resolve().parent,base)
    for name in ('design_set','model_sheet'):
        ref=s[name];p=safe_file(sp,ref['file'],name);require(sha(p.read_bytes())==ref['sha256'],f'{name}: stale bytes')
    d=read_json(sp/s['design_set']['file']);dp=scoped_base(d,(sp/s['design_set']['file']).resolve().parent,base)
    for a in d['assets']:safe_file(dp,a['file'],'approved source design art')
    for a in s['hands']:safe_file(sp,a['file'],'approved source hand art')
    require(d.get('fixture') is False and d.get('subject')==s['character'],'wrong/draft source design')
    require(decision_matches(s.get('approval'),SH.approval_facts(s)),
            'character sheet is not currently approved: stale or incorrectly scoped decision')
    F,state=SH.state(sheet_path,panels_dir,trust,authored=authored,asset_root=base)
    review_binding=None
    require((reviews_path is None)==(reviews_sha256 is None),'SHT-10 review file and independent SHA required together')
    if reviews_path is not None:
        review_binding=binding(reviews_path,base,origin)
        require(review_binding['sha256']==hexsha(reviews_sha256,'review file SHA'),'stale SHT-10 review bytes')
        reviews=read_json(reviews_path)
        require(isinstance(reviews,list) and reviews,'signed SHT-10 reviews must be a nonempty list')
        open_findings=[f for f in F if f['verdict']=='NEEDS REVIEW' and f['rule']=='SHT-10']
        facts=[CM.review_facts(f) for f in open_findings];used=set();events=set()
        for rev in reviews:
            require(isinstance(rev,dict) and rev.get('rule')=='SHT-10','only scoped SHT-10 size reviews supported')
            matches=[n for n,f in enumerate(facts) if decision_matches(rev,f)]
            event=ident(rev.get('event'),'review event')
            require(len(matches)==1 and matches[0] not in used and event not in events,'review is stale, unrelated, reused or ambiguous')
            require(not CM.signature_problem(rev,'reviewer',trust),'invalid SHT-10 reviewer signature')
            used.add(matches[0]);events.add(event)
        require(len(used)==len(open_findings),'SHT-10 review coverage incomplete')
        F,state=SH.state(sheet_path,panels_dir,trust,reviews,authored=authored,asset_root=base)
    require(state=='approved' and CM.verdict(F)=='PASS','character sheet is not currently approved: '+str(state))
    require(k.get('format')==SK.FORMAT and k.get('fixture') is False,'requires nonfixture canonical skeleton')
    integer(k.get('version'),'skeleton version')
    require(same(k,SK.build(s,sr['sha256'],k['version'])),'skeleton differs from canonical current approved sheet geometry')
    require(CM.verdict(SK.check_build(k,s,sr['sha256']))=='PASS','canonical skeleton did not satisfy current SKL-01 sheet-bound checks')
    keys(c,CAT_KEYS,'creative catalog')
    require(c['format']==CATALOG,'unsupported creative catalog')
    ident(c['id'],'catalog id');integer(c['version'],'catalog version')
    require(c['actor']==s['character']==k['character'],'catalog wrong actor')
    require(c['sheet_sha256']==sr['sha256'] and c['skeleton_sha256']==kr['sha256'],'catalog stale sheet/skeleton binding')
    a=c['approval'];keys(a,SIGNATURE_KEYS,'creative catalog approval')
    require(decision_matches(a,approval_facts(c)),'creative catalog approval stale')
    problem=CM.signature_problem(a,'owner',trust)
    require(not problem,'creative catalog owner approval invalid: '+str(problem))
    have=source_index(s,d);seen={}
    # Every canonical capsule/finger segment is independently recorded; no missing anatomy is inferred.
    mats={p:material(p,s) for p in s['palette']['neutral']}
    require(same(c['materials'],mats),'materials/palette differ from signed character sheet')
    require(isinstance(c['body'],list),'body must list all canonical parts')
    got=set()
    for b in c['body']:
        keys(b,BODY_KEYS,'body part');pid=b['part']
        require(isinstance(pid,str) and pid in k['parts'] and pid not in got,'unregistered or duplicate canonical part');got.add(pid)
        want=k['parts'][pid]
        require(b['actor']==s['character'] and b['side']==side_of(pid) and b['socket']==want['frame'],f'{pid}: wrong actor/side/socket')
        require(same(b['geometry'],want),f'{pid}: local geometry differs from canonical skeleton')
        require(b['material']==palette_name(pid) and b['material'] in mats,f'{pid}: invalid material binding')
        name=palette_name(pid)
        kind='hand' if name=='hand' else 'head' if pid=='head' else 'body'
        picture(base,b['art'],have,pid,seen,kind=kind,side=side_of(pid))
    require(got==set(k['parts']),'missing canonical body parts; occlusion never excuses pack completeness')
    require(isinstance(c['feet'],list),'feet must list both side views')
    foot=set()
    for f in c['feet']:
        keys(f,{'side','view','part','socket','art'},'foot view')
        side,view=f['side'],f['view'];require(side in 'LR' and len(side)==1 and view in ('sole','profile') and (side,view) not in foot,'unknown/duplicate foot view')
        foot.add((side,view));require(f['part']==side+'foot' and f['socket']==k['parts'][side+'foot']['frame'],'foot view wrong side/socket')
        picture(base,f['art'],have,'foot '+side+' '+view,seen)
    require(foot=={(s,v) for s in 'LR' for v in ('sole','profile')},'missing independent foot views')
    states=c['states'];require(isinstance(states,list) and states,'missing explicit costume/hair states')
    costume={}
    for part in s['costume']:
        side=part['side'];joint=part['anchor'];key=(part['name'],side)
        require(key not in costume,'duplicate approved costume identity')
        # A signed parent and matching catalog can agree on the same wrong
        # wrist. No cross-body evidence field exists in this adapter. Shared
        # center joints are allowed, but L/R must never bind to R/L.
        require(side not in ('L','R') or side_of(joint) in ('C',side),
                f'{key}: opposite-side costume anchor {joint} requires unsupported cross-body evidence')
        costume[key]=part
    state_ids=set()
    for st in states:
        keys(st,STATE_KEYS,'state');sid=ident(st['id'],'state id');require(sid not in state_ids,'duplicate state');state_ids.add(sid)
        require(isinstance(st['costume'],list),'state missing costume list');cs=set()
        # A state may retain its own identical costume/hair art, never another identity's art.
        for x in st['costume']:
            keys(x,COSTUME_KEYS,'costume');q=(x['name'],x['side']);require(q in costume and q not in cs,'unknown or duplicate costume part');cs.add(q)
            orig=costume[q]
            require(x['anchor']==orig['anchor'] and same(x['joins'],orig['joins']) and x['material']==x['name'] and x['material'] in mats,'costume socket/material/joins differ from approved sheet')
            picture(base,x['art'],have,'costume '+sid+' '+x['name'],seen,identity=('costume',x['side'],x['name']),kind='costume')
        require(cs==set(costume),'state omits signed costume attachment')
        h=st['hair'];keys(h,HAIR_KEYS,'hair state');reason(h['reason'],'hair state');hsrc=source_refs(h['sources'],have,'hair state');source_role_check(hsrc,have,'hair state','hair')
        require(h['status'] in ('present','absent') and h['anchor']=='head','hair attachment or status invalid')
        if h['status']=='present':
            require(h['material'] in mats,'unknown hair palette material (new sheet contract required)');picture(base,h['art'],have,'hair '+sid,seen,identity=('hair','head'),kind='hair')
        else:require(h['material'] is None and h['art'] is None,'absent hair cannot declare artwork or material')
    require(c['active_state'] in state_ids,'active state not declared')
    # Props may only originate in signed source design roles, not invented by this worker.
    prop_records=[a for a in d['assets'] if a['role'].startswith('prop:')]
    registered={a['role'].split(':',1)[1]:a for a in prop_records}
    require(len(registered)==len(prop_records),'ambiguous duplicate source prop role')
    require(isinstance(c['props'],list),'props must be explicit list')
    props=set()
    for p in c['props']:
        keys(p,PROP_KEYS,'prop');pid=ident(p['id'],'prop id');require(pid in registered and pid not in props,'unregistered/duplicate prop');props.add(pid)
        src=registered[pid];side=p['side'];require(side in ('L','R') and p['owner']==s['character'],'prop wrong owner/side')
        require(p['socket']==side+'wrist' and p['grip_patch']==side+'palm','prop wrong socket/grip patch')
        require(same(p['hand_grip_point'],k['patches'][p['grip_patch']]['center']),'prop grip point not canonical local palm patch center')
        finite3(p['prop_grip_point'],'prop local grip point')
        require(same(p['source'],{'id':'design:'+src['id'],'sha256':src['sha256']}),'prop source identity/hash mismatch')
        # Pinned legacy provenance rig's Lhand/Rhand is canonical wrist,
        # exactly as skeleton._old_names translates it; do not guess other aliases.
        at=src.get('attaches',{})
        require(at.get('subject')==s['character'] and at.get('joint')==side+'hand','prop source attachment not matching approved legacy wrist alias')
        used=source_refs(p['art']['sources'],have,'prop');require(p['source']['id'] in used,'prop artwork lacks its own registered source')
        picture(base,p['art'],have,'prop '+pid,seen,kind='prop',prop_id=p['source']['id'])
    require(props==set(registered),'missing registered prop')
    return dict(format=PACK,version=1,actor=s['character'],sheet={**sr,'id':s['id'],'version':s['version']},
                skeleton={**kr,'version':k['version'],'topology':k['topology']},catalog={**cr,'id':c['id'],'version':c['version']},
                schema_adapter=VERSION,schema_pins=PIN,sheet_rule_version=SH.VERSION,skeleton_rule_version=SK.VERSION,
                sheet_reviews=review_binding,source_views=collect_refs(s,d,base,sp,dp),
                measured_dimensions={'height':s['height'],'widths':s['widths'],'offsets':s['offsets'],'uneven':s['uneven']},
                anatomy_coverage={'modelled':list(NM.MODELLED['human']),'not_modelled':NM.NOT_MODELLED,'status':'NEEDS REVIEW',
                                  'note':'Component art and sheet measurements do not establish absent/approximate articulated anatomy or shot suitability.'},
                status='NEEDS REVIEW',production_eligible=False,manifest_binding='PENDING current C2 character-sheet manifest artifact/version/fingerprint/parent/owner policy adapter; legacy model-sheet approval is not C2 approval; no production acceptance',
                materials=c['materials'],body=c['body'],feet=c['feet'],states=states,active_state=c['active_state'],props=c['props'],
                verdict_scope='exact approved catalog bytes, source bindings, completeness and declared geometry only; no rendered approval')


def verify(pack_path,base,*,panels_dir,trust,reviews_path=None,reviews_sha256=None,authored=None):
    """Re-derive on actual bytes; never accept a typed PASS or pack metadata alone."""
    p=read_json(pack_path);require(isinstance(p,dict) and p.get('format')==PACK,'unknown asset pack format')
    refs=[safe_file(base,p[n]['file'],n) for n in ('sheet','skeleton','catalog')]
    expected=derive(base,*refs,panels_dir=panels_dir,trust=trust,reviews_path=reviews_path,reviews_sha256=reviews_sha256,authored=authored)
    require(same(p,expected),'pack not exact deterministic derivation of current approved sources')
    return expected


def main(argv=None):
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('mode',choices=('derive','verify'));parser.add_argument('--root',required=True);parser.add_argument('--panels',required=True);parser.add_argument('--trust',required=True)
    parser.add_argument('--sheet');parser.add_argument('--skeleton');parser.add_argument('--catalog');parser.add_argument('--pack');parser.add_argument('--reviews');parser.add_argument('--reviews-sha256')
    a=parser.parse_args(argv)
    try:
        if a.mode=='derive':
            require(all((a.sheet,a.skeleton,a.catalog)),'derive requires sheet skeleton catalog')
            out=derive(a.root,a.sheet,a.skeleton,a.catalog,panels_dir=a.panels,trust=a.trust,reviews_path=a.reviews,reviews_sha256=a.reviews_sha256)
            print(canon(out).decode(),end='')
        else:
            require(a.pack,'verify requires --pack')
            out=verify(a.pack,a.root,panels_dir=a.panels,trust=a.trust,reviews_path=a.reviews,reviews_sha256=a.reviews_sha256)
            print(json.dumps({'verified':True,'actor':out['actor'],'status':out['status'],'production_eligible':False,'scope':out['verdict_scope']}))
        return 0
    except Exception as ex:
        print('C3 BLOCKED: '+str(ex),file=sys.stderr);return 2


if __name__=='__main__':raise SystemExit(main())
