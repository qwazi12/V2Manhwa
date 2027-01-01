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

VERSION=RULES='rq-1.0'; FORMAT='render-1'
ROLES=dict(movement='motion-3',xsheet='xsheet-2',layerplan='picture-plan-2',camera='camera-1')      # role -> the format its file must have; `designs` is a list of approved design packs
MAY=['draw']; MAY_NOT=['movement','timing','camera']
class Refused(Exception):
    """the request is not made. reasons: every exact reason, one line each"""
    def __init__(s,reasons): s.reasons=list(reasons); super().__init__('render request refused:\n'+'\n'.join('  '+r for r in s.reasons))

def _approved(m,policy,role,i,owner=False):
    """reasons why this file on record is not current and approved (none: it is)"""
    a=m.d['artifacts'].get(i)
    if not a: return [f'{role}: {i} is not in the manifest']
    R=[f"{role}: {p['code']} {p['artifact']}"+(f" [{p['gate']}]" if p.get('gate') else '')+f": {p['detail'][:160]}" for p in m.problems([i],policy)]
    G,_=gates_for(policy,a['kind'])
    if a['kind'] in policy.get('raw',[]) or not G: R.append(f"{role}: {i} is of kind '{a['kind']}', which no gate checks: it is registered, not approved")
    if owner and not any(policy.get('human',{}).get(g)=='owner' for g in G): R.append(f"{role}: no gate of kind '{a['kind']}' is the owner's to sign, so {i} cannot have been approved as a design")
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
    me=on_record(c.m,c.id,c.file); f=lambda v,o,fault='':_finding('RQ-01',v,o,WHAT,entity='request',units=['request'],unit='request',source='the request against the manifest',checker=('render/request.py',VERSION),artifact=me,fault=fault,at=fault or 'request')
    try: q=json.loads(Path(c.file).read_text())
    except ValueError: return stamp_all([f('FAIL','the request cannot be read','format')],me)
    R=verify(c.m,PL.POLICY,q); par={p['id'] for p in c.m.d['artifacts'][c.id]['parents']}
    if not R: R=[f"{d['id']} is an input of the request and not an input on record of this file" for d in [q['inputs'][r] for r in ROLES]+q['inputs']['designs'] if d['id'] not in par]
    return stamp_all([f('FAIL',r,'refused') for r in R[:20]] or [f('PASS',f"request {q['id']}: {len(ROLES)+len(q['inputs']['designs'])} inputs, each current and approved; {sum(v['frames_n'] for v in q['rates'].values())} frames, {len(q['layers'])} layers")],me)
REGISTRY=[dict(id='RQ-01',family='render',purpose=WHAT,applies_to=['studio'],inputs=['render-1','manifest'],unit='request',tolerance='exact',tolerance_source='contract 2.1 item 4',department='render',severity='blocking',
               controls=['f8:RQ-OK'],faults=['f8:'+x for x in ['RQ-UNAPPROVED-DESIGN','RQ-STALE-MOVEMENT','RQ-DRAFT','RQ-MISSING','RQ-RAW','RQ-FAILED','RQ-EDITED','RQ-OTHER-CAMERA']],checker='render/request.py:gate')]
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
