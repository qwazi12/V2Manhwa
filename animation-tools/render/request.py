"""RENDER REQUEST (render-1). The only thing a rendering backend is ever given.

  python3 render/request.py build MANIFEST.json OUT.json movement=ID xsheet=ID layerplan=ID camera=ID design=ID [design=ID ...]

A request is built only from files the project's manifest holds as CURRENT and APPROVED: for each one the manifest is asked for every
problem of that file and of everything it was made from (studio/manifest.py problems), under the standing policy. One problem of any
kind refuses the request, with the exact code, file and gate: not registered, missing, changed, stale input, draft, never checked, failed,
needs review, unsigned. On top of that:
  - a file of a raw kind, or of a kind no gate is required of, has been checked by nothing and is refused;
  - a design counts only if a gate of its kind is the owner's to sign (policy `human`: owner), and that signature verifies now;
  - every file is in the format its role needs, and they are bound to each other by hash: sheet -> movement; layer plan -> movement,
    camera and sheet; the movement's skeletons are the layer plan's.
The request names every input by id, kind, version, fingerprint and sha256, the frames of every rate, and the layers that must come back.
It says what a backend may do (draw) and may not (movement, timing, camera). verify() repeats all of it against the manifest as it
stands, so a request goes stale with any of its inputs.

render-1 {format, id, project, manifest_rev, inputs:{role:{id, kind, version, fingerprint, sha256} or [..] for designs},
          size:[w,h], rates:{"24":{fps:[24,1], frames_n, frames:[{n, i, shot}]}}, layers:[ids], may:["draw"], may_not:["movement","timing","camera"]}

A project policy gives a request its own kind with two gates: `request` (machine: gate() below, verify against the record) and
`render` (the owner's signed approval of this render). permitted() is what an external backend needs on top: see backends.py."""
import sys,json
from pathlib import Path
ROOT=Path(__file__).resolve().parent.parent
for _d in('studio','gates','grey3d','finish'):
    if str(ROOT/_d) not in sys.path: sys.path.insert(0,str(ROOT/_d))
from manifest import Manifest,gates_for,sha
from rendered import finding as _finding,digest,stamp_all,on_record

VERSION='rq-1.0'; RULES='rq-1.2'; FORMAT='render-1'
ROLES=dict(movement='motion-3',xsheet='xsheet-2',layerplan='picture-plan-2',camera='camera-1')      # role -> the format its file must have; `designs` is a list of approved design packs
MAY=['draw']; MAY_NOT=['movement','timing','camera']
class Refused(Exception):
    """the request is not made. reasons: every exact reason, one line each"""
    def __init__(s,reasons): s.reasons=list(reasons); super().__init__('render request refused:\n'+'\n'.join('  '+r for r in s.reasons))

def independent_pack_review(m,i,rows,rv,owners):
    """Each *actual* proxy visual finding needs a current independent
    reviewer signature. Generic Manifest resolution permits owners for other
    kinds of review; that rule is not sufficient for independent art proof.
    An alias principal or reused key never establishes independence.
    """
    from studio.reader_attestation import principal_identity
    from manifest import reviewable
    def need(ok,msg):
        if not ok:raise ValueError(msg)
    names={principal_identity(n) for n,k in owners};keys={k for n,k in owners}
    need(all(n and k for n,k in owners) and '' not in names,'exact source/sheet/catalog approving principal and key roster absent')
    roles=json.loads((m.trust/'roles.json').read_text());need(isinstance(roles,dict),'independent reviewer enrollment unavailable')
    a=m.d['artifacts'][i];v=m.verdict(i,'visual-art',rv)
    need(v and v['version']==a['version'] and v['fp']==a['fp'] and v['sha256']==a['sha256'] and v['evidence']==rows,'current exact PAV witness differs from registered verdict')
    owed=[e for e in rows if e['rule']=='PAV-02']
    need(owed and all(reviewable(e) and e.get('finding') for e in owed) and len({e['finding'] for e in owed})==len(owed),'exact distinct reviewable PAV-02 units missing')
    for e in owed:
        matches=[r for r in m.d['resolutions'] if r['artifact']==i and r['gate']=='visual-art' and r['version']==a['version'] and r['fp']==a['fp'] and r['rule_version']==rv and r['finding']==e['finding']]
        valid=False
        for r in matches:
            by,key=r.get('by'),r.get('key_id');who=principal_identity(by) if isinstance(by,str) else ''
            if roles.get(by)!='reviewer' or not who or who in names or not isinstance(key,str) or not key or key in keys:continue
            if m._signed(r,'reviewer',action='resolve',i=i,gate='visual-art',rule_version=rv,finding=e['finding'],decision='resolved',evidence=dict(reason=r.get('reason'),evidence=r.get('evidence')))=='':
                valid=True;break
        need(valid,'current PAV-02 unit lacks distinct independently enrolled reviewer signature: '+e['finding'])

def pack_authority(m,policy,i):
    """C3 is a deterministic derivative, not a second owner decision.
    Its exact current selected catalog and sheet carry the owner signatures;
    the actual technical gate independently re-derives those bytes and the
    separate visual gate requires current signed per-finding reviews.
    No raw pack claim or on-record-only machine verdict grants authority.
    """
    from assets import pack as PK,pack_gate as PG,pack_visual_review as PAV
    import gateset as GS
    def need(ok,msg):
        if not ok:raise ValueError(msg)
    try:
        A=m.d['artifacts'];a=A[i]
        def only(parent,kind):
            ids=[r['id'] for r in A[parent]['parents'] if A[r['id']]['kind']==kind]
            need(len(ids)==1,'exact direct selected '+kind+' required');return ids[0]
        need(a['kind']=='asset-pack' and a.get('draft') is False,'current non-draft C3 pack required')
        sid,kid,cid=(only(i,k) for k in ('character-sheet','skeleton','asset-catalog'))
        need(only(cid,'character-sheet')==sid and only(cid,'skeleton')==kid and only(kid,'character-sheet')==sid,'pack and catalog have foreign selected sheet/rig ancestors')
        p,S,K,C=[json.loads(m.file(j).read_text()) for j in (i,sid,kid,cid)]
        need(p['format']==PK.PACK and p['actor']==S['character']==K['character']==C['actor'] and S['fixture'] is False,'foreign or fixture pack/sheet/catalog actor')
        need(p['sheet']['sha256']==A[sid]['sha256']==C['sheet_sha256'] and p['skeleton']['sha256']==A[kid]['sha256']==C['skeleton_sha256'] and p['catalog']['sha256']==A[cid]['sha256'],'pack references foreign signed catalog, sheet or rig bytes')
        need(p['sheet']['id']==S['id'] and p['sheet']['version']==S['version'] and p['catalog']['id']==C['id'] and p['catalog']['version']==C['version'],'pack source identity/version differs')
        # Embedded approval facts are independently checked by PG; recheck the
        # actual owner role and exact signature envelope against current metadata.
        ledger=dict(m.ledger())
        need(PK.decision_matches(S.get('approval'),PK.SH.approval_facts(S)) and not PK.CM.signature_problem(S['approval'],'owner',m.trust,ledger),'current exact owner-signed character sheet absent')
        need(PK.decision_matches(C.get('approval'),PK.approval_facts(C)) and not PK.CM.signature_problem(C['approval'],'owner',m.trust,ledger),'current exact owner-signed asset catalog absent')
        need(m.source_ok(),'current owner source authorization missing')
        # The shipped gates, not a Caller-specified PASS or a user-added human
        # gate on the pack itself, attest actual source bytes and completeness.
        def rows(j,g,rv,fn):
            b=A[j];r=GS.routed(b['kind'],g)
            need(policy.get('gates',{}).get(b['kind'],{}).get(g)==rv and r and r[0] is fn,'exact current trusted '+g+' route not installed')
            q=GS.witness_rows(m,j,b['version'],b['fp'],g,rv)
            need(q and not any(x['verdict']=='FAIL' for x in q),'fresh current '+g+' machine witness absent or failed');return q
        # Bare-name bindings used by the runner may resolve to the same module
        # by a different import path; use the actual registered callback module.
        import bodies as BODY
        sh=rows(sid,'character-sheet',PK.SH.VERSION,BODY.character_sheet)
        need(any(x['rule']=='SHT-09' and x['verdict']=='PASS' for x in sh),'fresh sheet owner-approval witness missing')
        for j,g,f in ((cid,'catalog',PG.catalog),(i,'pack',PG.gate)):
            q=rows(j,g,PG.RULES,f)
            need(all(any(x['rule']==rule and x['verdict']=='PASS' for x in q) for rule in ('PAC-01','PAC-02')),'exact technical pack/catalog witness missing')
        q=rows(i,'visual-art',PAV.RULES,PAV.gate)
        need(any(x['rule']=='PAV-01' and x['verdict']=='PASS' for x in q) and any(x['rule']=='PAV-02' for x in q) and not any(x['rule']=='PAV-03' for x in q),'complete current independently reviewed pack visual scope absent')
        # problems() verifies every exact finding resolution signature and all
        # ancestors. A PAV NEEDS REVIEW is not waived wholesale.
        need(not m.findings(i,'visual-art',rule_version=PAV.RULES),'unresolved current pack visual findings')
        independent_pack_review(m,i,q,PAV.RULES,[(m.d['source']['by'],m.d['source']['key_id']),*( (z['signer'],z['key_id']) for z in (S['approval'],C['approval']) )])
        need(not m.unwitnessed([i],policy,GS.witness(m)),'pack ancestor has no current independent witness')
        return []
    except (Exception,SystemExit) as e:return ['design: '+i+': '+str(e)]

def pack_roster(m,policy,motion_id,M,designs):
    """Use the same canonical actor/adoption/rig mapping as CEL preparation.
    A separately approved foreign same-shape pack cannot replace a source role.
    """
    from finish import cel_on_record as CEL
    from assets import pack as PK
    A=m.d['artifacts']
    def need(ok,msg):
        if not ok:raise ValueError(msg)
    try:
        need(len(designs)==len(set(designs)) and all(A[i]['kind']=='asset-pack' for i in designs),'native pack roster contains duplicate/mixed design roles')
        scope={motion_id,*m._all_upstream(motion_id)}
        for i in designs:scope|={i}|m._all_upstream(i)
        rec={i:(m.file(i),A[i]) for i in scope};identity=CEL.actor_scope(None,m,rec,motion_id,M);seen=set()
        for i in designs:
            p=json.loads(m.file(i).read_text());stable=p['actor'];matches=[a for a in M['skeletons'] if CEL.asset_actor(a,identity)==stable]
            need(p['format']==PK.PACK and len(matches)==1 and matches[0] not in seen,'foreign or duplicate native source actor pack')
            actor=matches[0];seen.add(actor);kid=CEL.one(A[i],rec,'skeleton')
            need(kid in CEL.direct(A[motion_id],rec,'skeleton') and p['skeleton']['sha256']==A[kid]['sha256']==M['skeletons'][actor]['sha256'],'foreign selected motion rig for native pack')
            if identity:
                row=identity[actor];ad=json.loads(m.file(row['adoption']['id']).read_text())
                CEL.match_adopted_pack(actor,identity,p,CEL.pin(A[i]),CEL.pin(A[kid]),ad)
        need(seen==set(M['skeletons']),'missing native source actor pack')
        return []
    except (Exception,SystemExit) as e:return ['designs: '+str(e)]

def _approved(m,policy,role,i,owner=False):
    """reasons why this file on record is not current and approved (none: it is)"""
    a=m.d['artifacts'].get(i)
    if not a: return [f'{role}: {i} is not in the manifest']
    R=[f"{role}: {p['code']} {p['artifact']}"+(f" [{p['gate']}]" if p.get('gate') else '')+f": {p['detail'][:160]}" for p in m.problems([i],policy)]
    G,_=gates_for(policy,a['kind'])
    if a['kind'] in policy.get('raw',[]) or not G: R.append(f"{role}: {i} is of kind '{a['kind']}', which no gate checks: it is registered, not approved")
    if owner and a['kind']=='asset-pack':
        if not R:R+=pack_authority(m,policy,i)
    elif owner and not any(policy.get('human',{}).get(g)=='owner' for g in G): R.append(f"{role}: no gate of kind '{a['kind']}' is the owner's to sign, so {i} cannot have been approved as a design")
    return R
def _read(m,i):
    try: return json.loads(m.file(i).read_text())
    except Exception: return None
def _name(m,i): a=m.d['artifacts'][i]; return dict(id=i,kind=a['kind'],version=a['version'],fingerprint=a['fp'],sha256=a['sha256'])
def collect(m,policy,roles):
    """(inputs by role, the files read, reasons). Nothing is trusted from the caller but the ids."""
    R=[]; D={}; designs=list(roles.get('designs') or [])
    for role in ROLES:
        if not roles.get(role): R.append(f'{role}: no file was named')
    if not designs: R.append('designs: no approved design pack was named')
    for role in set(roles)-set(ROLES)-{'designs'}: R.append(f'{role}: a request has no such input')
    for role,i in [(r,roles[r]) for r in ROLES if roles.get(r)]+[('design',i) for i in designs]: R+=_approved(m,policy,role,i,owner=role=='design')
    if R: return None,None,R
    for role,fmt in ROLES.items():
        D[role]=_read(m,roles[role])
        if not isinstance(D[role],dict) or D[role].get('format')!=fmt: R.append(f'{role}: {roles[role]} is not in the format {fmt}')
    if R: return None,None,R
    h={r:m.d['artifacts'][roles[r]]['sha256'] for r in ROLES}; X,P,M=D['xsheet'],D['layerplan'],D['movement']
    if X['motion'].get('sha256')!=h['movement']: R.append('xsheet: it was made for another movement file than the one named')
    for k,r in (('motion','movement'),('camera','camera'),('xsheet','xsheet')):
        if (P.get(k) or {}).get('sha256')!=h[r]: R.append(f'layerplan: it was made for another {r} file than the one named')
    if {a:s.get('sha256') for a,s in P.get('skeletons',{}).items()}!={a:s.get('sha256') for a,s in M.get('skeletons',{}).items()}: R.append('layerplan: its skeletons are not the ones the movement names')
    if set(X.get('rates',{}))!=set(P.get('expected',{})): R.append('layerplan: it does not cover the rates of the exposure sheet')
    if any(m.d['artifacts'][i]['kind']=='asset-pack' for i in designs): R+=pack_roster(m,policy,roles['movement'],M,designs)
    return dict({r:_name(m,roles[r]) for r in ROLES},designs=[_name(m,i) for i in designs]),D,R
def build(m,policy,roles):
    """-> render-1, or raises Refused with every exact reason. roles: {movement, xsheet, layerplan, camera: artifact id; designs: [ids]}"""
    I,D,R=collect(m,policy,roles)
    if R: raise Refused(R)
    X,P=D['xsheet'],D['layerplan']
    q=dict(format=FORMAT,version=VERSION,project=m.d.get('project',''),manifest_rev=m.d.get('rev'),inputs=I,size=P['size'],
           rates={r:dict(fps=v['fps'],frames_n=v['frames_n'],frames=[dict(n=f['n'],i=f['i'],shot=f['shot']) for f in v['frames']]) for r,v in X['rates'].items()},
           layers=[l['id'] for l in P['layers']],may=MAY,may_not=MAY_NOT)
    q['id']=digest({k:v for k,v in q.items() if k!='manifest_rev'})[:24]; return q
def verify(m,policy,q):
    """reasons why this request no longer stands against the manifest (none: it stands). A request edited by hand does not stand."""
    if not isinstance(q,dict) or q.get('format')!=FORMAT or not isinstance(q.get('inputs'),dict): return ['the request is not in the format render-1']
    try: roles=dict({r:q['inputs'][r]['id'] for r in ROLES},designs=[d['id'] for d in q['inputs']['designs']]); now=build(m,policy,roles)
    except Refused as x: return x.reasons
    except (KeyError,TypeError): return ['the request does not name its inputs']
    return [f'{k}: the request does not say what the files on record give (it was edited, or an input has a new version)' for k in sorted(set(now)|set(q)) if k!='manifest_rev' and now.get(k)!=q.get(k)]
def files(m,q):
    """the inputs of a verified request as read from the record: {role: contents}, designs left out (a backend reads them by path)"""
    return {r:_read(m,q['inputs'][r]['id']) for r in ROLES}
def permitted(m,policy,request_id):
    """reasons why an EXTERNAL backend may not be run on this request (none: it may). It needs all three:
    the request is on record with no problem (its own gates include the owner's signed approval of the render), it still stands
    against its inputs, and the owner's release-level permission for the source is on record and verifies."""
    a=m.d['artifacts'].get(request_id)
    if not a: return [f'{request_id} is not in the manifest: a request that is not on record is not approved']
    R=_approved(m,policy,'request',request_id); G,_=gates_for(policy,a['kind'])
    if not any(policy.get('human',{}).get(g)=='owner' for g in G): R.append(f"request: no gate of kind '{a['kind']}' is the owner's to sign, so this render cannot have been approved")
    R+=verify(m,policy,_read(m,request_id))
    if not m.source_ok(): R.append('permission: no release-level permission signed by the owner is on record for the source')
    return R
WHAT='a request that says exactly what the approved files on record give'
def gate(c):
    """for studio/gateset.py (kind of a request, gate `request`): the render-1 file c.file against the manifest as it stands"""
    import policy as PL
    me=on_record(c.m,c.id,c.file); f=lambda v,o,fault='':_finding('RQ-01',v,o,WHAT,entity='request',units=['request'],unit='request',source='the request against the manifest',checker=('render/request.py',RULES),artifact=me,fault=fault,at=fault or 'request')
    try: q=json.loads(Path(c.file).read_text())
    except ValueError: return stamp_all([f('FAIL','the request cannot be read','format')],me)
    R=verify(c.m,PL.POLICY,q); par={p['id'] for p in c.m.d['artifacts'][c.id]['parents']}
    if not R: R=[f"{d['id']} is an input of the request and not an input on record of this file" for d in [q['inputs'][r] for r in ROLES]+q['inputs']['designs'] if d['id'] not in par]
    return stamp_all([f('FAIL',r,'refused') for r in R[:20]] or [f('PASS',f"request {q['id']}: {len(ROLES)+len(q['inputs']['designs'])} inputs, each current and approved; {sum(v['frames_n'] for v in q['rates'].values())} frames, {len(q['layers'])} layers")],me)
REGISTRY=[dict(id='RQ-01',family='render',purpose=WHAT,applies_to=['studio'],inputs=['render-1','manifest'],unit='request',tolerance='exact',tolerance_source='contract 2.1 item 4',department='render',severity='blocking',
               controls=['f8:RQ-OK','render_request_pack_authority:test_exact_owner_pack_and_independent_visual_scope'],faults=['f8:'+x for x in ['RQ-UNAPPROVED-DESIGN','RQ-STALE-MOVEMENT','RQ-DRAFT','RQ-MISSING','RQ-RAW','RQ-FAILED','RQ-EDITED','RQ-OTHER-CAMERA']]+['render_request_pack_authority:'+x for x in ('test_duplicate_missing_foreign_roster','test_no_fresh_visual_witness','test_current_visual_review_not_blanket_signed_and_legacy_owner_stays_required','test_wrong_owner_not_laundered_by_mock_machine','test_guard_only_owner_ancestor','test_adopted_pack_state_cannot_be_relabelled')],checker='render/request.py:gate')]
if __name__=='__main__':
    a=sys.argv[1:]
    if a[:1]!=['build'] or len(a)<4: print(__doc__.split('\n\n')[0]); sys.exit(2)
    import policy as PL
    roles={'designs':[]}
    for x in a[3:]:
        k,_,v=x.partition('=')
        if k=='design': roles['designs'].append(v)
        else: roles[k]=v
    try: Path(a[2]).write_text(json.dumps(build(Manifest(a[1]),PL.POLICY,roles))); print('request written')
    except Refused as x: print(x); sys.exit(2)
