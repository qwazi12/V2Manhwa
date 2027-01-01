"""C2/C3 packs on record. Read-only adapter for studio/gateset.Ctx.

The source catalog is a signed original raw file. Its separately registered
asset-catalog artifact must be a byte-for-byte copy with registered parents.
The asset-pack is an ordinary deterministic worker product, never a new
approval. Both must have one direct character-sheet and skeleton; the latter
also has exactly one direct asset-catalog. Their current witnessed C2 gates
are required. All files the pack verifier reads must be exact registered
ancestors, not an arbitrary path found beside a JSON file. No gate mutates
the manifest or grants a visual approval.

catalog(c): technical signed/complete catalog evidence only.
gate(c): exact pack derivation and separate visual NEEDS REVIEW.
Register as asset-catalog/catalog and asset-pack/pack, RULES.
"""
import json, sys, os
from pathlib import Path
from collections import defaultdict

R=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(R/'studio'))
from manifest import Manifest, record_fingerprint, dependency_refs, sha
from assets import pack as P

RULES='pack-record-8'
REGISTRY=[
 dict(id='PAC-01',family='asset',purpose='current catalog/pack and all required ancestor files are exactly on record',
      applies_to=['studio'],checker='assets/pack_gate.py:_check',inputs=['manifest.json','asset-catalog','asset-pack'],unit='asset',tolerance='exact',tolerance_source='exact manifest and content comparison',department='assets',severity='blocking',controls=['c3_pack_gate:test_exact_catalog_and_pack'],faults=['c3_pack_gate:test_unregistered_art','c3_pack_gate:test_stale_parent','c3_pack_gate:test_foreign_catalog']),
 dict(id='PAC-02',family='asset',purpose='signed current C2 sheet, skeleton and C3 catalog are witnessed, complete and deterministically derived',
      applies_to=['studio'],checker='assets/pack_gate.py:_check',inputs=['character-sheet','skeleton','asset-catalog'],unit='asset',tolerance='exact',tolerance_source='current C2/C3 checker and signature',department='assets',severity='blocking',controls=['c3_pack_gate:test_exact_catalog_and_pack'],faults=['c3_pack_gate:test_missing_witness','c3_pack_gate:test_forged_pack']),
 dict(id='PAC-03',family='asset',purpose='independent artistic source fidelity, side, identity and seamless anatomy remain to be judged',
      applies_to=['asset','character'],checker='assets/pack_gate.py:_check',inputs=['asset-pack'],unit='asset',tolerance='not measured by this adapter',tolerance_source='independent visual evidence required',department='assets',severity='blocking',controls=['c3_pack_gate:test_exact_catalog_and_pack'],faults=['c3_pack_gate:test_exact_catalog_and_pack','pack_gate_routing:test_technical_gate_yields_only_to_actual_precise_visual_route']),
]

class Invalid(ValueError): pass
class Hold(ValueError): pass


def require(ok,msg):
    if not ok: raise Invalid(msg)


def _finding(c,rule,verdict,text,units):
    a=(c.m.d.get('artifacts',{}).get(c.id) or {}) if c.m else {}
    return dict(rule=rule,verdict=verdict,shot=a.get('shot') or 'all',frames=a.get('frames'),
                entity=c.id,unit='asset',units=units if verdict=='PASS' else [],
                missing=[] if verdict=='PASS' else units,expected=next(r['purpose'] for r in REGISTRY if r['id']==rule),
                observed=text,evidence=dict(kind='measured' if rule!='PAC-03' else 'declared',
                    source='current registered files and exact fresh witnesses' if rule!='PAC-03' else 'visual evidence not supplied',
                    artifact=c.id,version=a.get('version'),fingerprint=a.get('fp'),sha256=a.get('sha256'),
                    checker='assets/pack_gate.py',checker_version=RULES))


def _inside(root,path,declared,*,code=False):
    """Runner permits source/given files outside out/, but only exact paths
    declared in the current validated project. Never follow arbitrary manifest paths."""
    root=Path(root).resolve(); p=Path(os.path.abspath(path)); resolved=p.resolve()
    require(resolved.is_relative_to(root) or resolved in declared or (code and (resolved.is_relative_to(R.resolve()) or resolved in getattr(declared,'code',set()))),'registered file outside output root and declared source/code inputs')
    require(p==resolved,'symlink in registered file path')
    require(p.is_file(),'registered file missing')
    return p


def _pin(m,i,declared):
    a=m.d.get('artifacts',{}).get(i)
    require(isinstance(a,dict) and type(a.get('version')) is int and a['version']>0 and a.get('id')==i,'invalid or missing record '+str(i))
    p=_inside(m.root.resolve(),m.root.resolve()/a['path'],declared,code=a['kind']=='code')
    require(P.HEX.fullmatch(str(a.get('sha256',''))) and sha(p)==a['sha256'],'changed registered bytes '+i)
    require(record_fingerprint(a)==a.get('fp'),'changed manifest fingerprint '+i)
    return p,a


def _closure(m,start,declared):
    records={}; active=set()
    def walk(i):
        require(i not in active,'cycle in registered ancestors')
        if i in records:return
        active.add(i);p,a=_pin(m,i,declared);records[i]=(p,a)
        for ref in dependency_refs(a):
            j=ref['id'];walk(j);q,b=records[j]
            require((ref.get('version'),ref.get('fp'),ref.get('sha256'))==(b['version'],b['fp'],b['sha256']),'stale registered parent '+j)
        active.remove(i)
    walk(start)
    return records


class Declared(set):
    # Separate script closure from source/art authorization. The code allowance
    # must not let someone relabel an arbitrary executable path as data/plate.
    def __init__(self,*args):super().__init__(*args);self.code=set()

def _declared(c):
    root=Path(c.root).resolve();stages=[s for s in c.project.get('stages',[]) if isinstance(s,dict)]
    out=Declared((root/f).resolve() for st in stages for f in st.get('files',[]) if isinstance(f,str))
    from studio.code_closure import closure
    for st in stages:
        cwd=root/st.get('cwd','.')
        for x in st.get('run',[])[1:]:
            if not isinstance(x,str) or '{' in x or '}' in x:continue
            q=Path(os.path.abspath(cwd/x));p=q.resolve()
            if p.suffix=='.py' and p.is_file() and not p.is_relative_to(R.resolve()):
                # Explicit external command operand is already validated by
                # runner; rederive its local script dependency closure only.
                out.code.update(closure(p,R,{'out','archive','audit','projects'}))
    return out


def _only(m,a,records,kind):
    ids=[p['id'] for p in a['parents'] if records[p['id']][1]['kind']==kind]
    require(len(ids)==1,f'exactly one direct {kind} required')
    return ids[0],records[ids[0]][0]


def _record_refs(c,mode):
    require(c.m is not None and isinstance(c.id,str),'ordinary registered manifest context required')
    # Never use a stale Context object as authority. Check the exact live ledger.
    m=Manifest(c.m.path,project=c.m.project,trust=c.m.trust)
    require(m.d.get('project')==c.m.d.get('project'),'manifest project changed')
    declared=_declared(c);records=_closure(m,c.id,declared);require(all(c.m.d['artifacts'].get(i)==a for i,(p,a) in records.items()),'manifest snapshot changed since context was formed')
    output,a=records[c.id];require(output==Path(c.file).resolve(),'context file differs from current registered artifact')
    require(a['kind']==('asset-catalog' if mode=='catalog' else 'asset-pack'),'wrong artifact kind')
    sheet,sp=_only(m,a,records,'character-sheet');skel,kp=_only(m,a,records,'skeleton')
    ka=records[skel][1]
    require(any(x['id']==sheet for x in ka['parents']),'skeleton does not directly descend from current C2 sheet')
    if mode=='catalog':
        cat_id=c.id;cat_path=output;ca=a
    else:
        cat_id,cat_path=_only(m,a,records,'asset-catalog');ca=records[cat_id][1]
        require(_only(m,ca,records,'character-sheet')[0]==sheet and _only(m,ca,records,'skeleton')[0]==skel,'pack and catalog disagree on current C2 parents')
    from assets.design_paths import scoped_base,SCOPE
    s=P.read_json(sp);k=P.read_json(kp);root_scoped=s.get('path_scope')==SCOPE
    if root_scoped:
        # A native catalog is itself the exact current owner-derived catalog.
        # Its signature is replayed from current typed directional material,
        # not from a generic copied source root or producer label.
        from assets import rig_successors as RS
        raw_id=cat_id;raw_path=cat_path;raw=P.read_json(raw_path)
        require(RS.catalog_from_current(m,c,records,[r['id'] for r in ca['parents']],[r['id'] for r in ca.get('guard_parents',[])])==raw,'native catalog differs from current authorized directional derivation')
        base=m.root
    else:
        # Legacy originally signed raw catalog direct parent; byte-identical.
        candidates=[]
        for ref in ca['parents']:
            j=ref['id'];p,b=records[j]
            if b['kind']!='data' or p.suffix.lower()!='.json':continue
            try:d=P.read_json(p)
            except (ValueError,OSError,UnicodeError):continue
            if isinstance(d,dict) and d.get('format')==P.CATALOG:candidates.append((j,p,d))
        require(len(candidates)==1,'expected one original signed catalog among direct registered data inputs')
        raw_id,raw_path,raw=candidates[0]
        require(records[raw_id][1]['sha256']==ca['sha256'],'registered catalog is not immutable original signed file copy')
        base=raw_path.parent
    # Side files must be ancestors of the catalog, not merely related to the
    # pack. The catalog gate can only credit exactly what it depended on.
    catalog_records=_closure(m,cat_id,declared);by_path=defaultdict(list)
    selected=m._upstream(cat_id)|{cat_id}
    for i,(p,b) in catalog_records.items():
        if i in selected:by_path[p].append((i,b))
    used=set()
    def exact_file(folder,ref,kinds,label):
        require(isinstance(ref,dict) and isinstance(ref.get('file'),str) and P.HEX.fullmatch(str(ref.get('sha256',''))),label+': missing source pin')
        q=P.safe_file(folder,ref['file'],label).resolve()
        require(q.is_relative_to(base),label+': referenced path escapes catalog asset root')
        hits=[(i,b) for i,b in by_path.get(q,[]) if b['kind'] in kinds and b['sha256']==ref['sha256']]
        require(len(hits)==1,label+': expected one exact registered ancestor, got '+str(len(hits)))
        ident,record=hits[0]
        # Newly derived media is an explicit typed materialization, never
        # generic data and never raw provider output relabelled as a view.
        approval={'design-view-materialized':'view-materialized','component-materialized':'component-materialized','c2-design-set':'c2-metadata','c2-model-sheet':'c2-metadata'}.get(record['kind'])
        if approval is not None:require(c.found(ident,approval)=='PASS',label+': current typed media materialization witness missing')
        used.add(ident);return q
    # The signed original points to these exact C2 file versions. Derive
    # rechecks all actual content, including owner/reviewer signatures.
    require(sp.resolve().is_relative_to(base) and kp.resolve().is_relative_to(base),'C2 records are outside catalog root')
    require(raw.get('sheet_sha256')==records[sheet][1]['sha256'] and raw.get('skeleton_sha256')==records[skel][1]['sha256'],'signed catalog C2 hashes disagree with current direct records')
    require(raw.get('actor')==s.get('character')==k.get('character'),'catalog actor differs from current C2 actor')
    sb=scoped_base(s,sp.parent,m.root)
    dpath=exact_file(sb,s['design_set'],{'c2-design-set'} if root_scoped else {'data','design'},'design set')
    exact_file(sb,s['model_sheet'],{'c2-model-sheet'} if root_scoped else {'data','sheet','design'},'model sheet')
    d=P.read_json(dpath);db=scoped_base(d,dpath.parent,m.root);src=[]
    from assets import original_provenance as OP, c2_package as C2P
    authored=OP.current_context(c,sheet)
    for b in d['assets']:
        exact_file(db,b,{'design-view-materialized'} if authored is not None or root_scoped else {'data','design-view-materialized'},'design '+b['id']);src+=b.get('sources') or []
    for b in s['hands']:
        exact_file(sb,b,{'design-view-materialized'} if authored is not None or root_scoped else {'data','design-view-materialized'},'hand '+b['id']);src+=b.get('sources') or []
    for b in s['uneven']:src+=b.get('sources') or []
    # Panel verifier scans the panel folder by stem. Require every matching
    # candidate to be registered and exactly one exact source. No unregistered
    # same-stem file can stand in for a source record.
    pd=C2P.panel_paths(c,sheet) if root_scoped else sp.parent/'panels'
    if authored is not None:
        require(not src,'original authored designs cannot claim fabricated panel regions')
        pd=None
    else:require(isinstance(pd,dict) or (pd.is_dir() and not pd.is_symlink()),'current registered source panels folder missing')
    for v in src:
        pid=v['panel'];h=v['sha256']
        if isinstance(pd,dict):
            q=pd.get(pid);require(q is not None,'source panel '+pid+': missing authorized crop')
            exact_file(base,dict(file=q.relative_to(base).as_posix(),sha256=h),{'panel','data'},'source panel '+pid)
            continue
        paths=[q for q in pd.rglob('*') if q.is_file() and q.stem==pid]
        require(len(paths)==1,'source panel '+pid+': missing or ambiguous named file')
        q=paths[0]; exact_file(pd,dict(file=q.relative_to(pd).as_posix(),sha256=h),{'panel'},'source panel '+pid)
    # The published catalog has exact art pins; walk only the defined role
    # entries, not arbitrary JSON path strings. pack.derive validates full schema.
    arts=[b['art'] for b in raw['body']]+[b['art'] for b in raw['feet']]
    for st in raw['states']:
        arts += [b['art'] for b in st['costume']]
        if st['hair']['art'] is not None:arts.append(st['hair']['art'])
    arts += [p['art'] for p in raw['props']]
    for art in arts:exact_file(base,art,{'component-materialized'} if authored is not None or root_scoped else {'data','component-materialized'},'component art '+str(art.get('file')))
    # Reviewer records are optional only when no SHT-10 uncertainty exists.
    # A single exact raw direct catalog source can supply them; pack.verify checks scope.
    reviews=[]
    for ref in ca['parents']:
        i=ref['id'];q,b=records[i]
        if b['kind']!='data' or q.suffix.lower()!='.json':continue
        try: val=P.read_json(q)
        except (ValueError,OSError,UnicodeError):continue
        if isinstance(val,list) and val and all(isinstance(v,dict) and v.get('action')=='review' and v.get('rule')=='SHT-10' for v in val):reviews.append((q,b['sha256'],i))
    require(len(reviews)<=1,'ambiguous scoped sheet review parent')
    rp,rh,ri=reviews[0] if reviews else (None,None,None)
    if ri:used.add(ri)
    used|={sheet,skel,raw_id,cat_id}
    return m,records,base,sp,kp,raw_path,pd,rp,rh,used,sheet,skel,cat_id


def visual_successor_live():
    # A broad legacy visual hold may be replaced only by the precise current
    # PAV checker in actual policy AND its exact callable route. Otherwise
    # PAC-03 still blocks. The machine pack check never claims artistic PASS.
    try:
        from assets import pack_visual_review as PAV
        import policy,gateset
        route=gateset.routed('asset-pack','visual-art')
        return (policy.POLICY['gates']['asset-pack'].get('visual-art')==PAV.RULES
                and route is not None and route[0] is PAV.gate
                and {'assets/pack_visual_review.py','assets/pack_gate.py','assets/pack.py'}<=set(route[1])
                and any(x.get('id')=='PAV-02' for x in PAV.REGISTRY))
    except (ImportError,KeyError,AttributeError,TypeError):return False

def _check(c,mode):
    try:
        m,records,base,sp,kp,cp,pd,rp,rh,used,sheet,skel,cat_id=_record_refs(c,mode)
    except (ValueError,KeyError,TypeError,OSError,IndexError,RuntimeError,SystemExit) as x:
        return [_finding(c,'PAC-01','FAIL',str(x) or type(x).__name__,[c.id])]
    first=_finding(c,'PAC-01','PASS',f'{len(used)} exact registered source and C2/catalog inputs; current manifest closure and paths verified',sorted(used))
    try:
        from assets import original_provenance as OP
        authored=OP.current_context(c,sheet)
        kw=dict(panels_dir=pd,trust=m.trust,reviews_path=rp,reviews_sha256=rh,authored=authored)
        if mode=='catalog': p=P.derive(base,sp,kp,cp,**kw)
        else:
            # Refuse a forged pack's path before the legacy verifier follows it.
            proposed=P.read_json(c.file)
            for label,path in (('sheet',sp),('skeleton',kp),('catalog',cp)):
                r=proposed.get(label) if isinstance(proposed,dict) else None
                require(isinstance(r,dict) and isinstance(r.get('file'),str) and r.get('file')==path.relative_to(base).as_posix() and r.get('sha256')==sha(path),'pack references different source paths/hash than current registered '+label)
            p=P.verify(c.file,base,**kw)
        # Recheck every parent/file after reading; don't admit live changes.
        live=Manifest(c.m.path,project=c.m.project,trust=c.m.trust)
        require(_closure(live,c.id,_declared(c))==records,'manifest or bytes changed while verifying pack')
        for i,g in [(sheet,'character-sheet'),(skel,'skeleton')]+([(cat_id,'catalog')] if mode=='pack' else []):
            if c.found(i,g)!='PASS':raise Hold('no current fresh PASS witness for '+i+'/'+g)
        if any(a.get('draft') for q,a in records.values()):raise Hold('registered closure contains draft inputs')
    except Hold as x:
        return [first,_finding(c,'PAC-02','NEEDS REVIEW',str(x),[c.id])]
    except (ValueError,KeyError,TypeError,OSError,IndexError,RuntimeError,SystemExit) as x:
        return [first,_finding(c,'PAC-02','FAIL',str(x) or type(x).__name__,[c.id])]
    rows=[first,_finding(c,'PAC-02','PASS',f'{p["actor"]}: current approved C2 sheet and skeleton, signed catalog and all component/source bytes re-derived exactly',sorted(used))]
    if mode=='pack' and not visual_successor_live():
        # The exact separate visual-art checker owns the current scoped
        # review. Only retain the old broad hold if that route is absent or
        # weakened; never make the technical gate depend on its successor.
        rows.append(_finding(c,'PAC-03','NEEDS REVIEW','source likeness, side, grip, independent anatomy, seams and actual artistic quality not observed; not a production-ready art pack',[c.id]))
    return rows


def catalog(c):return _check(c,'catalog')
def gate(c):return _check(c,'pack')
