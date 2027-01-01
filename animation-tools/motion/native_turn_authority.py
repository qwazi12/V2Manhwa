"""Typed source-review and owner-calibration successors for native loaded turns.

The original author and native proof remain DRAFT. No forward lookup, generic
waiver, new raw source root, source re-sign or production clearance is created.
The signed authority successor is narrowly scoped to exact source/calibration
records and actual current independently reproduced native motion.
"""
import json,hashlib,sys,re
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:sys.path.insert(0,str(ROOT))
from motion import native_turn_record as NT,worker as W,native_turn_source_lifecycle as LC
from studio.manifest import Manifest,record_fingerprint,dependency_refs
REVIEW='native-turn-source-review';OWNER='native-turn-owner-calibration';KIND='native-turn-source-authority'
FORMAT=KIND+'-1';EVIDENCE='native-turn-calibration-evidence-1'
RG='native-turn-source-reviewer';OG='native-turn-calibration-owner';SG='source-authority'
RR='native-turn-source-review-1';OR='native-turn-owner-calibration-1';RULES='native-turn-source-authority-1'
ROLES=('object-angular','holder-body','grip-load')
REVIEW_AREAS=('source-sequence','metric-geometry','calibration-measurements','native-motion')
def need(x,msg):
    if not x:raise ValueError(msg)
def canon(d):return W.canon(d)
def digest(d):return W.sha(canon(d))
def exact(d,fields,msg):need(type(d) is dict and set(d)==set(fields.split()),msg)
def text(s):return isinstance(s,str) and bool(s.strip())
def pin(m,i,kind=None):
    a=m.d['artifacts'][i];p=m.file(i);need(p.is_file() and not p.is_symlink() and record_fingerprint(a)==a['fp'] and W.sha(p.read_bytes())==a['sha256'],'stale exact artifact '+i)
    need(kind is None or a['kind']==kind,'wrong exact source artifact kind '+i)
    return dict(id=i,kind=a['kind'],version=a['version'],fp=a['fp'],sha256=a['sha256'])
def ref(m,r):
    q=pin(m,r['id']);need({k:q[k] for k in ('id','version','fp','sha256')}==r,'stale dependency '+r['id']);return q
def ancestry(m,i,seen=None):
    seen=set() if seen is None else seen
    if i in seen:return
    pin(m,i);seen.add(i)
    for r in dependency_refs(m.d['artifacts'][i]):ref(m,r);ancestry(m,r['id'],seen)
def read(m,i,kind=None):
    q=pin(m,i,kind);d=W.exact_json(m.file(i).read_bytes(),i);need(type(d) is dict,'typed record must be object');return q,d
def direct(m,i):
    a=m.d['artifacts'][i];return {q['id']:ref(m,q) for q in a['parents']}
def data_ids(m,ids):
    need(len(ids)==len(set(ids)),'duplicate selected data input');return [i for i in ids if m.d['artifacts'][i]['kind']!='code']
def one(m,ids,kind):
    out=[i for i in ids if m.d['artifacts'][i]['kind']==kind];need(len(out)==1,'exact one selected '+kind+' required');return out[0]
def exact_parent_roles(m,i,ids):
    want=set(data_ids(m,ids));have=set(data_ids(m,list(direct(m,i))));need(have==want,'missing/foreign/guard-only exact direct source authority parents')
def live(m,i,gate,version):
    # Machine evidence must come from an actual current independent run in
    # this process. A copied manifest PASS is never enough.
    import gateset as GS
    a=m.d['artifacts'][i];rows=GS.witness_rows(m,i,a['version'],a['fp'],gate,version)
    need(bool(rows) and any(v['verdict']=='PASS' for v in rows) and not any(v['verdict']!='PASS' for v in rows),'missing current independent technical gate '+gate)
    v=m.verdict(i,gate,version)
    return dict(gate=gate,rule_version=version,tool=v['tool'],evidence_sha256=digest(rows))
def calibration_payload(c):
    return {k:v for k,v in c.items() if k!='evidence'}
def scope(m,ids):
    ids=data_ids(m,ids);need(m.source_ok(),'current exact owner-signed source-root permission required')
    ai=one(m,ids,NT.AUTHOR);pi=one(m,ids,NT.PROOF);a,A=read(m,ai,NT.AUTHOR);p,P=read(m,pi,NT.PROOF)
    ancestry(m,ai);ancestry(m,pi)
    need(A['format']=='native-turn-authoring-record-1' and A['production_eligible'] is False and A['source_authority']=='UNVERIFIED' and P['format']=='native-turn-motion-proof-1' and P['production_eligible'] is False and P['source_authority']=='UNVERIFIED','original native records must stay diagnostic')
    need(m.d['artifacts'][ai]['draft'] is True and m.d['artifacts'][pi]['draft'] is True,'original native records not draft')
    ad=direct(m,ai);pd=direct(m,pi);need(pd.get(ai)==a and P['parents'].get(ai)==a,'proof is not made from exact selected turn author')
    # Exact original selected semantic input pins, not later unrelated guard
    # records. Geometry/feet/route selection and all rig/model refs are tied.
    need(all(ad.get(i)==q for i,q in A['parents'].items()) and all(pd.get(i)==q for i,q in P['parents'].items()),'original source/physical proof pins differ')
    roles={k:one(m,list(P['parents']),k) for k in ('plan-2','metric-layout','stage','motion')}
    for k in ('plan','layout'):need(A[k]==pd[roles['plan-2' if k=='plan' else 'metric-layout']],'proof plan/layout does not match original author')
    st,ST=read(m,roles['stage'],'stage');mo,M=read(m,roles['motion'],'motion')
    need(P['motion_sha256']==mo['sha256'] and P['native_checks']['failed']==0 and M['solver']['independent_native_checks']['failed']==0,'actual native proof mismatch or physical failure')
    need(M['parents']['stage']==W.sha(W.canon(ST)) and A['stage_sha256']==W.sha(W.canon(ST)),'actual native stage not exact authored source')
    need(ST['native_loaded_turn']['contract']==A['contract'],'actual native stage contract differs')
    _,PL=read(m,roles['plan-2'],'plan-2');_,L=read(m,roles['metric-layout'],'metric-layout')
    C=A['contract'];w=C['author']['source_witness'];actor,obj=w['actor'],w['target'];rigs=A['rigs']
    for key,q in rigs.items():need(ad.get(q['id'])==q and pd.get(q['id'])==q,'exact source rig differs')
    rigkey=L['layout']['people'][actor]['skeleton'];rig=rigs[rigkey];need(M['skeletons'][actor]['sha256']==rig['sha256'],'actual native actor rig differs')
    load=L['layout']['requests'][w['lift']]['params']['load_calibration'];calibrations={'object-angular':C['calibration'],'holder-body':C['body_calibration'],'grip-load':load}
    # Evidence was already an owner-signed original source root. An authority
    # successor is never permitted to register new raw measurement files.
    sources={r['id']:r for r in m.d['source']['scope']['inputs']}
    evidence={}
    selected=[i for i in ids if i not in (ai,pi)]
    need(len(selected)==len(ROLES),'exact three separate calibration evidence roles required')
    for i in selected:
        q,e=read(m,i,'data');need(i in sources and sources[i]['sha256']==q['sha256'] and sources[i]['fp']==q['fp'],'calibration evidence is not in current signed original source scope')
        exact(e,'format role actor object rig_sha256 measurement method source_ref source_class','typed original calibration evidence required')
        k=e['role'];need(e['format']==EVIDENCE and k in ROLES and k not in evidence and e['actor']==actor and e['object']==obj and e['rig_sha256']==rig['sha256'],'foreign or duplicate source calibration role')
        v=calibrations[k];need(q['sha256']==v['evidence']['sha256'] and e['measurement']==calibration_payload(v) and text(e['method']) and text(e['source_ref']),'calibration evidence bytes do not match measured authored values')
        cls=e['source_class'];need(cls in ('SYNTHETIC_CONTROL','MEASURED_CALIBRATION'),'unknown physical calibration source class')
        if cls=='MEASURED_CALIBRATION':need(v['evidence']['kind'] in ('calibration','unverified-calibration'),'synthetic calibration cannot become measured by declaration')
        evidence[k]=dict(pin=q,source_class=cls,measurement_sha256=digest(e['measurement']),method=e['method'],source_ref=e['source_ref'])
    need(set(evidence)==set(ROLES),'missing calibration role')
    _,rd=read(m,rig['id'],'skeleton')
    fixture=rd.get('fixture') is not False or PL.get('reader',{}).get('recorded_as')!='live' or any(v['source_class']!='MEASURED_CALIBRATION' for v in evidence.values())
    lifecycle=LC.compare(PL,L['layout'],w,M)
    need(fixture or lifecycle['status']=='MATCH','measured source authority blocked: actual native acquisition/support/release contradicts exact source effect boundaries')
    # Exact source/rig review cannot be claimed from synthetic data. For
    # measured scope, actual current approved source-plan and skeleton checks
    # are required in addition to both signatures.
    actual=[]
    if not fixture:
        import policy as POL
        for k,g in ((roles['plan-2'],'plan'),(rig['id'],'skeleton')):
            rv=POL.POLICY['gates'][m.d['artifacts'][k]['kind']][g];actual.append(live(m,k,g,rv));need(m.d['artifacts'][k]['draft'] is False,'draft source plan/rig not actual owner calibration')
    return dict(author=a,proof=p,plan=A['plan'],layout=A['layout'],stage=st,motion=mo,rigs=rigs,original_author_parents=A['parents'],original_proof_parents=P['parents'],source_scope_sha256=digest(m.d['source']['scope']),source_permission_sha256=digest(m.d['source']),source_contact_lifecycle=lifecycle,source_reader_names=[x['name'] for x in PL['reader'].get('readers',[])],actor=actor,object=obj,source_witness=w,metric_intent_sha256=C['author']['intent_sha256'],native_window=C['author']['absolute_native_i'],calibration=evidence,technical=[live(m,ai,'turn-author',NT.RULES),live(m,pi,'turn-proof',NT.PROOF_RULES)],actual_source_checks=actual,scope_class='SYNTHETIC_CONTROL' if fixture else 'MEASURED_CALIBRATION')
def review_payload(m,ids,observations):
    q=scope(m,ids);need(type(observations) is dict and set(observations)==set(REVIEW_AREAS),'independent reviewer must cover each source semantic/metric/native area')
    for k,r in observations.items():
        exact(r,'decision observed','review observation')
        want='FIXTURE_MISMATCH_ACKNOWLEDGED' if k=='native-motion' and q['scope_class']=='SYNTHETIC_CONTROL' and q['source_contact_lifecycle']['status']!='MATCH' else 'CONFIRMED_EXACT_SCOPE'
        need(r['decision']==want and text(r['observed']),'reviewer has not explicitly confirmed or acknowledged exact '+k)
    return dict(format=REVIEW+'-1',scope=q,observations=observations,production_eligible=False)
def review_row(m,i):
    _,r=read(m,i,REVIEW);exact(r,'format scope observations production_eligible','invalid typed source reviewer record');need(m.d['artifacts'][i]['draft'] is False,'draft reviewer response cannot establish source scope')
    want=review_payload(m,list(direct(m,i)),r['observations']);need(canon(want)==canon(r),'reviewer evidence stale/foreign scope')
    return dict(rule='NTSA-REVIEW',verdict='PASS',observed='Independent reviewer confirms exact source semantics, metric geometry, calibration evidence and reproduced native turn scope only',witness=dict(review=pin(m,i),scope_sha256=digest(r['scope']),observations=r['observations']))
def signed(m,i,gate,version,role,row):
    v=m.verdict(i,gate,version);need(v and v['verdict']=='PASS' and v['evidence']==[row],'missing/stale exact signed '+role+' witness')
    roles=json.loads((m.trust/'roles.json').read_text());need(roles.get(v['by'])==role and m._signed(v,role,action='verdict',i=i,gate=gate,rule_version=version,finding='',decision='PASS',evidence=v['evidence'])=='','wrong or invalid exact '+role+' signature')
    return v
def owner_payload(m,ids,observations):
    ids=data_ids(m,ids);ri=one(m,ids,REVIEW);base=[i for i in ids if i!=ri];q=scope(m,base);exact_parent_roles(m,ri,base);rr=review_row(m,ri);rv=signed(m,ri,RG,RR,'reviewer',rr)
    norm=lambda x:re.sub(r'\W+','',str(x).casefold())
    need(norm(rv['by']) not in {norm(n) for n in q['source_reader_names']},'source authority reviewer cannot be one of original independent readers')
    need(type(observations) is dict and set(observations)==set(ROLES),'owner must explicitly confirm each material calibration role')
    for k,r in observations.items():
        exact(r,'decision evidence_sha256 observed','owner calibration observation');need(r['decision']=='CONFIRMED_EXACT_CALIBRATION_SCOPE' and r['evidence_sha256']==q['calibration'][k]['pin']['sha256'] and text(r['observed']),'owner calibration not exact current role '+k)
    return dict(format=OWNER+'-1',scope=q,review=pin(m,ri),review_signature_sha256=digest(rv),observations=observations,production_eligible=False)
def owner_row(m,i):
    _,r=read(m,i,OWNER);exact(r,'format scope review review_signature_sha256 observations production_eligible','invalid typed owner calibration record');need(m.d['artifacts'][i]['draft'] is False,'draft owner calibration cannot establish signed source scope')
    want=owner_payload(m,list(direct(m,i)),r['observations']);need(canon(want)==canon(r),'owner calibration evidence stale/foreign scope')
    return dict(rule='NTSA-OWNER',verdict='PASS',observed='Owner confirms exact independently reviewed source calibration evidence, no motion/art/release waiver',witness=dict(owner=pin(m,i),scope_sha256=digest(r['scope']),review=r['review'],review_signature_sha256=r['review_signature_sha256'],observations=r['observations']))
def selected(m,ids):
    ids=data_ids(m,ids);ri=one(m,ids,REVIEW);oi=one(m,ids,OWNER);base=[i for i in ids if i not in (ri,oi)];q=scope(m,base)
    exact_parent_roles(m,ri,base);exact_parent_roles(m,oi,[*base,ri]);rr=review_row(m,ri);orow=owner_row(m,oi);rv=signed(m,ri,RG,RR,'reviewer',rr);ov=signed(m,oi,OG,OR,'owner',orow)
    need(rv['by']!=ov['by'],'reviewer and calibration owner must be separate enrolled principals')
    need(rv.get('key_id')!=ov.get('key_id'),'reviewer and calibration owner must use distinct keys')
    need(m.source_ok(),'source permission changed during authority derivation')
    return dict(format=FORMAT,status='SIGNED_EXACT_SOURCE_SCOPE_ONLY' if q['scope_class']=='MEASURED_CALIBRATION' else 'SIGNED_SYNTHETIC_SCOPE_ONLY',source_authority='MEASURED_CALIBRATION_SCOPE_VERIFIED' if q['scope_class']=='MEASURED_CALIBRATION' else 'FIXTURE_SCOPE_ONLY',production_eligible=False,scope=q,review=pin(m,ri),owner=pin(m,oi),review_signature_sha256=digest(rv),owner_signature_sha256=digest(ov))
def gate(c):
    def row(v,why):
        a=c.m.d['artifacts'][c.id];return dict(rule='NTSA-01',verdict=v,entity=c.id,shot='all',frames=None,unit='item',units=[c.id] if v=='PASS' else [],missing_units=[] if v=='PASS' else [c.id],observed=str(why)[:600],expected='exact current distinct independent reviewer and owner calibration successors, no production clearance',evidence=dict(kind='measured',source='live direct signed source authority graph',checker='motion/native_turn_authority.py',checker_version=RULES,artifact=c.id,sha256=a['sha256'],version=a['version'],fingerprint=a['fp']))
    try:
        m=Manifest(c.m.path,project=c.m.project,trust=c.m.trust);a=m.d['artifacts'][c.id];need(a['kind']==KIND and a['draft'] is True,'typed native turn authority successor must remain draft')
        ancestry(m,c.id);out=selected(m,list(direct(m,c.id)));need(c.file.read_bytes()==canon(out)+b'\n','authority successor not exact independent registered signed derivation')
        return [row('PASS','distinct reviewed and owner-signed '+out['source_authority']+'; original native drafts and production hold remain')]
    except (Exception,SystemExit) as e:return [row('FAIL',e)]
def production_hold(m,ids,makes):
    A=m.d['artifacts'];out=[]
    for i in ids:
        if A[i]['kind']!='motion':continue
        stages=[p['id'] for p in A[i]['parents'] if A[p['id']]['kind']=='stage']
        try:is_turn=any('native_loaded_turn' in read(m,s,'stage')[1] for s in stages)
        except (ValueError,KeyError,TypeError,OSError):is_turn=False
        if not is_turn:continue
        ok=[]
        for j in ids:
            if A[j]['kind']!=KIND:continue
            try:
                _,x=read(m,j,KIND);q=x['scope']['motion'];need(q==pin(m,i,'motion'),'foreign turn motion successor')
                # Current exact successor selected in data ancestry only;
                # even measured source review never authorizes production.
                import gateset as GS
                a=A[j];f=GS.witness_rows(m,j,a['version'],a['fp'],SG,RULES)
                if f and all(v['verdict']=='PASS' for v in f):ok.append(x['source_authority'])
            except (ValueError,KeyError,TypeError,OSError):continue
        out.append(dict(code='NATIVE TURN SOURCE HOLD',artifact=i,gate=SG,detail=('Current exact source authority successor '+ok[0]+' exists; independent production motion/art/owner approval still required' if len(ok)==1 else 'Missing exact current selected native turn source-review and owner-calibration successor')))
    return out
REGISTRY=[dict(id='NTSA-01',family='native-turn-source-authority',purpose='live exact signed independent source and owner material calibration successor',applies_to=['studio'],inputs=[NT.AUTHOR,NT.PROOF,REVIEW,OWNER,EVIDENCE],unit='item',tolerance='exact signatures, source permission and direct parents',tolerance_source='current source graph and enrolled distinct independent people',department='movement',severity='blocking',checker='motion/native_turn_authority.py:gate',controls=['f6_turn_authority:test_distinct_signed_exact_source_successor'],faults=['f6_turn_authority:test_wrong_stale_guard_and_owner_only_refused'])]

def declaration(d):
    exact(d,'id kind path','exact typed native turn authority output')
    need(d['kind']==KIND and d['path']=='native-turn-source-authority.json' and text(d['id']),'wrong typed native turn authority output role')
def stage_metadata(m,root,project,selected_ids,guards,output,declared,*,code_only=False):
    """Closed in-process coordinator; only selected registered data inputs."""
    declaration(declared);need(code_only is True or code_only is False,'invalid scope')
    d=selected(m,selected_ids)
    fresh=Manifest(m.path,project=m.project,trust=m.trust);need(fresh.d==m.d and fresh.source_ok(),'source/authority graph changed during stage')
    f=Path(output)/declared['path'];need(not f.exists(),'never overwrite source authority output');f.write_bytes(canon(d)+b'\n')
    return dict(status=d['status'],production_eligible=False,sha256=W.sha(f.read_bytes()))
if __name__=='__main__':
    raise SystemExit('Use the closed ordinary studio coordinator; signatures require live registered Manifest authority.')
