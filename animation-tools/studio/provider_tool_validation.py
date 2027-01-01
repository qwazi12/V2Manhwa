"""Bind one original tool's current source-record witness to a generated proof.

Only the ordinary runner may publish the metadata. The original given tool
stays selected by its consumer. The proof is a guard and conveys no launch,
provider, billing or disclosure authority.
"""
import os
from pathlib import Path
import re

from studio import role_output as RO, provider_doc_record as PDR

ROOT = Path(__file__).resolve().parents[1]
MODE = KIND = GATE = 'provider-tool-validation'
VERSION = RULES = KIND+'-1'
WORKER = 'studio/provider_tool_validation.py'
ROLES = {prefix+k:(dept,k) for prefix,dept,tools in (
    ('design-tool-','character-design',PDR.TOOL),
    ('art-','drawing',PDR.TOOL),
    ('environment-tool-','background',('provider-command','provider-model'))) for k in tools}
PIN = ('id','kind','version','fp','sha256')


def need(ok,why):
    if not ok:
        raise ValueError(why)


def declaration(output_id,role):
    need(isinstance(role,str) and role in ROLES and isinstance(output_id,str)
         and re.fullmatch(r'[A-Za-z0-9][A-Za-z0-9._-]{0,63}',output_id),'unknown provider validation role or output')
    return dict(id=output_id,kind=KIND,path=RO.scoped(output_id,KIND+'.json'),role=role)


def dg_declaration(mode,sid,params):
    need(mode==MODE and type(params) is dict and set(params)=={'output_id','role'},
         'exact validation output and canonical role required')
    output = declaration(**params)
    return WORKER,ROLES[output['role']][0],[output]


def validate_stage(st):
    makes = st.get('makes')
    need(type(makes) is list and len(makes)==1 and type(makes[0]) is dict,'exactly one validation output')
    o = makes[0]
    need(o==declaration(o.get('id'),o.get('role')),'wrong provider validation declaration')
    dept,kind = ROLES[o['role']]
    need(isinstance(st.get('id'),str) and re.fullmatch(r'[A-Za-z0-9][A-Za-z0-9._ -]{0,63}',st['id'])
         and st.get('department')==dept and st.get('run')==['{py}',WORKER,MODE]
         and 'files' not in st and st.get('diagnostic',False) is False and st.get('cwd','.')=='.'
         and type(st.get('needs')) is list and len(st['needs'])==1 and st.get('guard_inputs',[])==[]
         and isinstance(st['needs'][0],str) and st['needs'][0] and st['needs'][0]!=st['id']
         and type(st.get('inputs')) is list and len(st['inputs'])==1 and isinstance(st['inputs'][0],str)
         and re.fullmatch(kind+r':[A-Za-z0-9][A-Za-z0-9._ -]{0,63}',st['inputs'][0]),
         'exact selected original provider tool required')
    return MODE


def _source(st,stages,chosen,home):
    """Check only the exact typed declaration. Never derive a tool from a label."""
    from studio.production_contract import hash_ok
    validate_stage(st)
    stages = list(stages.values() if isinstance(stages,dict) else stages)
    chosen = list(chosen)
    matches = [s for s in stages if s['id']==st['needs'][0]]
    need(len(matches)==1 and chosen==st['inputs'],'missing, repeated or substituted tool input')
    src = matches[0]
    dept,kind = ROLES[st['makes'][0]['role']]
    need(src.get('kind')==kind and src.get('department') in ('intake',dept)
         and src.get('diagnostic',False) is False and src.get('draft',False) is False
         and type(src.get('files')) is list and len(src['files'])==1
         and src.get('needs',[])==[] and not {'run','makes','inputs','guard_inputs'}.intersection(src)
         and isinstance(src['files'][0],str) and type(src.get('assets')) is dict,
         'original tool must be a single non-draft source root')
    f = src['files'][0]
    path = ROOT/f
    asset = src.get('assets',{}).get(f)
    need(path==Path(os.path.abspath(path)) and (home is None or path.is_relative_to(home) or path.is_relative_to(ROOT))
         and chosen[0]==kind+':'+path.stem and type(asset) is dict and set(src['assets'])=={f}
         and 'draws' not in asset and hash_ok(asset.get('sha256')) and isinstance(asset.get('is'),str) and asset['is'].strip()
         and sum(os.path.abspath(ROOT/g)==str(path) or (s.get('kind')==kind and Path(g).stem==path.stem)
                 for s in stages for g in s.get('files',[]))==1,
         'missing, aliased or unpinned original tool')
    return src,path,asset['sha256']


def validate_inputs(st,stages,chosen,home):
    _source(st,stages,chosen,home)
    return True


def _pin(a):
    return {k:a[k] for k in PIN}


def _witness(a,rows):
    """Structural checks only. The caller must get rows from gateset.witness_rows."""
    from studio.production_contract import hash_ok,digest
    need(type(rows) is list and len(rows)==1,'missing exact current source-record witness')
    row = rows[0]
    need(type(row) is dict and type(row.get('evidence')) is dict,'missing measured source evidence')
    ev = row['evidence']
    need(row.get('rule')=='PDR-01' and row.get('verdict')=='PASS' and row.get('rule_version')==PDR.RULES
         and row.get('entity')==a['id'] and row.get('unit')=='source-record' and row.get('units')==[a['id']]
         and not row.get('missing') and not row.get('missing_units') and not row.get('legacy')
         and ev.get('kind')=='measured' and ev.get('checker')=='studio/provider_doc_record.py'
         and ev.get('checker_version')==PDR.RULES and hash_ok(ev.get('checker_sha256'))
         and type(ev.get('version')) is int and all(ev.get(k)==a[v] for k,v in (
             ('artifact','id'),('version','version'),('sha256','sha256'),('fingerprint','fp'))),
         'wrong or stale PDR-01 witness')
    return digest(rows)


def _snapshot(m,root,project,selected,guards,o,*,published):
    """Rebuild the declared input and implicit implementation roster each time."""
    from studio import character_code_guards as CG, production_contract as PC, signer as SG
    from studio import gateset as GS, policy as PL, manifest as M
    from finish import production_cels as CEL

    need(type(m) is M.Manifest and m.trust==SG.PINNED.resolve() and Path(root)==ROOT
         and m.path==m.root/'manifest.json'==m.path.resolve() and m.path.is_file()
         and m.path.stat().st_nlink==1 and not m._held
         and m.project==project['name'] and m.d['project']==m.project,'current ordinary manifest required')
    need(RO.declared_output(project,o['id'],KIND)==o,'wrong validation output')
    st, = [s for s in project['stages'] if o in s.get('makes',[])]
    src,path,h = _source(st,project['stages'],selected,None)
    live = M.Manifest(m.path,project=m.project,trust=SG.PINNED)
    need(live.d==m.d and live.d['source']['authorised'] is True,'current authorized source grant required')
    i, = selected
    A = live.d['artifacts']
    a = A[i]
    kind = src['kind']
    policy = PL.POLICY
    route = GS.routed(kind,'source-record')
    need(kind in policy['given'] and kind not in policy['raw'] and policy['gates'][kind]['source-record']==PDR.RULES
         and route and route[0] is PDR.source and KIND in policy['internal'] and KIND not in policy['raw']
         and KIND not in policy['given'] and policy['gates'][KIND][GATE]==RULES,
         'original source and validation gate policy required')
    grant = live.d['source']
    signed, = [r for r in grant['scope']['inputs'] if r['id']==i]
    need(a['kind']==kind and a['sha256']==h and all(signed[k]==a[k] for k in PIN)
         and all(a.get(k) is None for k in ('draws','shot','frames'))
         and os.path.abspath(live.file(i))==str(path)==signed['path'] and path.resolve()==path
         and path.is_file() and path.stat().st_nlink==1 and not M.dependency_refs(a),
         'original source is not the exact authorized pin')

    # A given tool ID is independent of the project directory. Use just the
    # declared two-stage edge, without inventing a project path for raw data.
    pair = dict(name=project['name'],stages=[src,st])
    by,out,_,_,chosen,omitted = PC.project_structure(pair,policy,ROOT,live.root)
    edges,index = CG._graph([o['id']],by,out,chosen,omitted)
    scan,pins,required = CG._scripts(edges,index)
    need(guards and len(guards)==len(set(guards)) and set(guards)==set(pins),
         'wrong registered implementation guard set')
    if not published:
        # The output does not exist until the runner registers it.
        del edges[o['id']]
    CG._match(A,live.root,edges,pins,required)
    if published:
        from studio import lineage as LN
        art = A[o['id']]
        parts = Path(art['path']).parts
        folder = live.root.joinpath(*parts[:3])
        proof,receipt = folder/o['path'],folder/LN.RECEIPT
        need(parts[:2]==('.store',st['id']) and parts[3:]==Path(o['path']).parts
             and parts[2].startswith(LN.key_of(st,art)+'-')
             and all(p==p.resolve() and p.is_file() and p.stat().st_nlink==1 for p in (proof,receipt))
             and LN.proven(live,o['id'],st),
             'current generated proof receipt required')
    rows = GS.witness_rows(live,i,a['version'],a['fp'],'source-record',PDR.RULES)
    stamp = _witness(a,rows)
    CEL.approved(None,live,[i,*guards])
    scan.verify()
    need(M.Manifest(m.path,project=m.project,trust=SG.PINNED).d==live.d,
         'registered source changed during validation')
    doc = dict(format=RULES,role=o['role'],tool=_pin(a),source_event=grant['event'],
               source_scope_sha256=PC.digest(grant['scope']),source_record_sha256=stamp,
               provider_authorized=False,production_release=False)
    return PC.canon(doc)+b'\n'


def _receipt(o,h,inputs,guards):
    return dict(format=RULES,mode=MODE,output=dict(o,sha256=h),selected=list(inputs),
                guards=sorted(guards,key=lambda x:x['id']),provider_authorized=False,production_release=False)


def receipt_matches(st,proof,files,inputs,guards):
    """Match the worker receipt to the declared output and all immutable input pins."""
    from studio.production_contract import hash_ok,canon
    try:
        validate_stage(st)
        o, = st['makes']
        h = files[o['path']]['sha256']
        pins = inputs+guards
        return (set(files)=={o['path']} and hash_ok(h) and [x['id'] for x in inputs]==st['inputs']
                and inputs[0]['kind']==ROLES[o['role']][1] and bool(guards)
                and 'src:'+WORKER in {x['id'] for x in guards}
                and len(set(x['id'] for x in pins))==len(pins)
                and all(x['kind']=='code' and x['id'].startswith('src:') for x in guards)
                and all(set(x)==set(PIN) and type(x['version']) is int and x['version']>0
                        and hash_ok(x['fp']) and hash_ok(x['sha256']) for x in pins)
                and canon(proof)==canon(_receipt(o,h,inputs,guards)))
    except (AttributeError,KeyError,TypeError,ValueError,IndexError):
        return False


def stage(m,root,project,selected,guards,output,declared,*,mode,code_only=True):
    """Stage a single JSON record. No provider file is copied or executed."""
    need(mode==MODE and type(code_only) is bool and type(declared) is dict
         and declared==declaration(declared.get('id'),declared.get('role')),'wrong provider validation mode')
    if code_only:
        need(output is None,'preview cannot stage a proof')
        return dict(mode=MODE,authority='CODE_ONLY_NO_VALIDATION_ARTIFACT',provider_authorized=False,
                    production_release=False)
    from finish import production_cel_worker as CW
    from motion import worker as W
    tmp = CW.attempt_folder(m,output)
    raw = _snapshot(m,root,project,selected,guards,declared,published=False)
    W.atomic_output(tmp,{declared['path']:raw})
    f = tmp/declared['path']
    try:
        need(f==f.resolve() and f.is_file() and f.stat().st_nlink==1 and f.stat().st_size==len(raw)
             and f.read_bytes()==raw==_snapshot(m,root,project,selected,guards,declared,published=False),
             'metadata or inputs changed during staging')
    except (Exception,SystemExit):
        if f==f.resolve() and f.is_file() and f.stat().st_nlink==1 and f.stat().st_size==len(raw) and f.read_bytes()==raw:
            f.unlink()
        raise
    A = m.d['artifacts']
    return _receipt(declared,W.sha(raw),[_pin(A[i]) for i in selected],[_pin(A[i]) for i in guards])


def gate(c):
    """Independently check the registered record, receipt, current source and PDR witness."""
    from studio import manifest as M, production_contract as PC
    a = c.m.d['artifacts'].get(c.id,{})
    try:
        o = RO.declared_output(c.project,c.id,KIND)
        selected = [p['id'] for p in a['parents']]
        guards = [p['id'] for p in a.get('guard_parents',[])]
        raw = _snapshot(c.m,c.root,c.project,selected,guards,o,published=True)
        p = c.m.file(c.id)
        need(p==Path(c.file)==p.resolve() and p.is_relative_to(c.m.root) and p.is_file()
             and p.stat().st_nlink==1 and p.stat().st_size==len(raw) and p.read_bytes()==raw
             and PC.sha(raw)==a['sha256'] and M.Manifest(c.m.path,c.m.project,trust=c.m.trust).d==c.m.d,
             'stale provider validation output')
        verdict,why = 'PASS','Original signed tool pin and current independent source-record evidence match.'
    except (Exception,SystemExit):
        verdict,why = 'FAIL','Missing or stale tool pin, source permission, witness, code guard, receipt or proof.'
    return [dict(rule='PTV-01',verdict=verdict,entity=c.id,unit='artifact',shot='all',frames=None,
                 units=[c.id] if verdict=='PASS' else [],missing_units=[] if verdict=='PASS' else [c.id],
                 observed=why,expected='Exact registered source and current measured PDR-01 evidence',
                 evidence=dict(kind='measured',source='Independent replay of the generated tool validation',
                               checker=WORKER,checker_version=RULES,artifact=c.id,version=a.get('version'),
                               fingerprint=a.get('fp'),sha256=a.get('sha256')))]


REGISTRY = [dict(id='PTV-01',family='provider-tool-validation',department='studio',severity='blocking',
                 purpose='Generated metadata matches one signed original tool and current source-record witness',
                 applies_to=['studio'],checker=WORKER+':gate',inputs=[*PDR.TOOL,KIND],unit='artifact',
                 tolerance='exact',tolerance_source='registered source, current PDR-01 and runner receipt',
                 controls=[],no_control_reason='A signed live tool and in-process source gate are unavailable in data-only tests.',
                 faults=['provider_tool_validation:test_wrong_source_refused',
                         'provider_tool_validation:test_missing_witness_refused',
                         'provider_tool_validation:test_substituted_receipt_refused'])]
