"""Exact independently signed final semantic observation intake.
The machine verifies scope and signature, not visual judgment. Actual
decoded film review is human-supplied; no generic waiver or automatic PASS.
"""
import copy,json,hashlib,sys,unicodedata
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
for p in (ROOT,ROOT/'studio',ROOT/'film'):
    if str(p) not in sys.path:sys.path.insert(0,str(p))
import signer as SG
from manifest import Manifest
try:import semantic_on_record as SEM
except ImportError:from film import semantic_on_record as SEM
RULES='final-semantic-human-review-1'
GATES={'sequence':'film-semantic-sequence-review','shot':'film-semantic-shot-review'}
RULE={'sequence':'SEM-SEQ','shot':'SEM-SHOT'}
# The finished-film gates (film/finished_review.py) use the same signed intake.
# Callers that count semantic coverage iterate GATES and RULE only.
ALL_GATES=dict(GATES,**{'continuity':'film-finished-continuity-review','audiovisual-review':'film-finished-audiovisual-review'})
ALL_RULE=dict(RULE,**{'continuity':'FIN-CONT','audiovisual-review':'FIN-AV'})
def scope_rows(c,family,**kw):
    if family in ('sequence','shot'):return SEM.scope_rows(c,family,RULE[family],**kw)
    from film import finished_review as FR
    return FR.scope_rows(c,family,ALL_RULE[family],**kw)
def need(ok,why):
    if not ok:raise ValueError(why)
def sha(x):return SG.digest(x)
def pin(a):return {k:a[k] for k in ('id','kind','version','fp','sha256')}
def owners(m,i,policy):
    need(m.source_ok(),'current exact owner source grant required')
    q=m.d['source'];out={(q['by'],q['key_id'])}
    for j in m._all_upstream(i):
        a=m.d['artifacts'][j]
        for g,rv in policy['gates'].get(a['kind'],{}).items():
            if policy.get('human',{}).get(g)!='owner':continue
            v=m.verdict(j,g,rv)
            need(v and v['verdict']=='PASS' and not m._signed(v,'owner',action='verdict',i=j,gate=g,rule_version=rv,finding='',decision='PASS',evidence=v['evidence']),'current exact production owner decision missing '+j+'/'+g)
            out.add((v['by'],v['key_id']))
    return [dict(principal=n,key_id=k) for n,k in sorted(out)]

def request(c,family,F,live):
    """Exact scope from a machine record or same-process actual decoder
    witness. The caller determines whether actual runtime replay is live."""
    from studio import policy as PL
    m=c.m;need(family in ALL_GATES and live and F and not any(x['verdict']=='FAIL' for x in F+live),'complete exact decoded source scope required')
    a=m.d['artifacts'][c.id];need(a['kind']=='film' and not a['draft'],'current production film required, no draft waiver')
    # FIN06 is the actual registered source-policy proof. FIN05 independent
    # playback remains distinct and is never resolved by these observations.
    z=[x for x in live if x['rule']=='FIN-06'];need(len(z)==1 and z[0]['verdict']=='PASS' and z[0]['evidence']['kind']=='measured','exact current source approval witness required')
    owed=[];held=[]
    for x in F:
        need(x['rule']==ALL_RULE[family] and x['verdict']=='NEEDS REVIEW','foreign semantic scope')
        ev=x['evidence'];need(ev['artifact']==c.id and ev['version']==a['version'] and ev['fingerprint']==a['fp'] and ev['sha256']==a['sha256'],'foreign semantic film/version')
        q=dict(id=x['entity'],scope=x.get('semantic_scope'),scope_sha256=x.get('scope_sha256'),frames=x.get('frames'),rate=x.get('rate'),question=x['observed'])
        if ev['kind']=='declared':held.append(q);continue
        need(ev['kind']=='proxy' and x['units']==[] and x['missing_units']==[x['entity']] and isinstance(q['scope'],dict) and SEM.sha(q['scope'])==q['scope_sha256'],'invalid exact proxy review question')
        q['frame_ids_sha256']=sha(q['scope'].get('frame_ids',list(range(*q['frames']))));owed.append(q)
    need(owed and len({x['id'] for x in owed+held})==len(owed)+len(held),'missing or duplicate semantic review roster')
    rates={x['rate'] for x in owed};need(len(rates)==1,'mixed semantic review rates')
    for q in live:
        e=q.get('evidence',{});need(e.get('artifact')==c.id and e.get('version')==a['version'] and e.get('fingerprint')==a['fp'] and e.get('sha256')==a['sha256'],'foreign exact decoded witness version')
    m0,S=SEM.snapshot(c);need(m0.d==m.d,'manifest changed before semantic review scope')
    closure={i:pin(r) for i,(r,_) in S.items()}
    return dict(format=RULES,project=m.project,project_sha256=sha(c.project),scope_id=m.d['scope_id'],source_event=m.d['source']['event'],source_scope_sha256=sha(m.d['source']['scope']),film=pin(a),rate=next(iter(rates)),family=family,gate=ALL_GATES[family],rule_version=RULES,decoded_witness_sha256=sha(live),closure_sha256=sha(closure),units=owed,unwaivable=held,excluded_owners=owners(m,c.id,PL.POLICY),authority='EXACT_ACTUAL_FILM_REVIEW_WORK_ORDER_ONLY_NO_MEDIA_OR_RELEASE',approved=False,release=False)

def validate_observations(req,rows):
    need(type(rows) is list,'explicit actual per-unit human observations required')
    E={x['id']:x for x in req['units']};seen={}
    for x in rows:
        need(type(x) is dict and set(x)=={'id','scope_sha256','frames','frame_ids_sha256','rate','examined','verdict','observed','defects'} and x['id'] in E and x['id'] not in seen,'foreign/duplicate/malformed actual semantic unit')
        q=E[x['id']];need(all(x[k]==q[k] for k in ('scope_sha256','frames','frame_ids_sha256','rate')) and x['examined'] is True,'stale source/frame/rate/semantic scope')
        need(x['verdict'] in ('PASS','FAIL','NEEDS REVIEW') and isinstance(x['observed'],str) and len(x['observed'].strip())>=20 and isinstance(x['defects'],list),'actual independent observation and explicit verdict required')
        need((x['verdict']!='PASS' or not x['defects']) and (x['verdict']!='FAIL' or x['defects']),'semantic observation contradicts defect verdict')
        for d in x['defects']:
            need(type(d) is dict and set(d)=={'frame','observed'} and type(d['frame']) is int and q['frames'][0]<=d['frame']<q['frames'][1] and ('frame_ids' not in q['scope'] or d['frame'] in q['scope']['frame_ids']) and type(d['observed']) is str and d['observed'].strip(),'defect outside exact source-visible frame scope')
        seen[x['id']]=x
    need(set(seen)==set(E),'complete exact owed observation roster required; missing cannot be signed away')
    # Whole signed decision includes exact request hash in every unit row;
    # uncertainty / defects are recorded as such, never normalized to PASS.
    return [dict(rule='SEM-HUMAN',verdict=seen[q['id']]['verdict'],observed=seen[q['id']]['observed'],request_sha256=sha(req),observation=seen[q['id']]) for q in req['units']]

def reviewer_allowed(m,req,principal,key):
    roles=json.loads((m.trust/'roles.json').read_text())
    norm=lambda x:unicodedata.normalize('NFKC',x).strip().casefold()
    need(roles.get(principal)=='reviewer' and not any(norm(principal)==norm(x['principal']) or key==x['key_id'] for x in req['excluded_owners']),'actual independently enrolled reviewer must be distinct from source/production owner principal and key')

def prior_defect(m,i,family,req):
    """A verified human FAIL on unchanged exact film cannot be overwritten
    by an affirmative review. Retake must register a changed film version."""
    a=m.d['artifacts'][i];gate=ALL_GATES[family]
    for v in m.d['verdicts']:
        if (v.get('artifact'),v.get('gate'),v.get('rule_version'),v.get('version'),v.get('fp'),v.get('verdict'))!=(i,gate,RULES,a['version'],a['fp'],'FAIL'):continue
        try:
            reviewer_allowed(m,req,v['by'],v['key_id'])
            if not m._signed(v,'reviewer',action='verdict',i=i,gate=gate,rule_version=RULES,finding='',decision='FAIL',evidence=v['evidence']):return v
        except (ValueError,KeyError,TypeError):continue
    return None

def consume(c,family,F,live):
    """Only the required final-film gates consume the current signed source
    review. No signed observation means the exact old hold remains."""
    m=c.m
    try:
        v=m.verdict(c.id,ALL_GATES[family],RULES)
        if not v:return F
        if not live or not any(x['evidence'].get('kind')=='proxy' for x in F):return F
        req=request(c,family,F,live)
        v=prior_defect(m,c.id,family,req) or v
        reviewer_allowed(m,req,v['by'],v['key_id'])
        need(v['verdict'] in ('PASS','FAIL','NEEDS REVIEW') and not m._signed(v,'reviewer',action='verdict',i=c.id,gate=ALL_GATES[family],rule_version=RULES,finding='',decision=v['verdict'],evidence=v['evidence']),'invalid exact current independent semantic signature')
        def clean(x):return {k:y for k,y in x.items() if k!='finding'}
        rows=[x['observation'] for x in v['evidence']];expected=validate_observations(req,rows)
        need([clean(x) for x in v['evidence']]==expected,'foreign or stale signed semantic review evidence')
        verdict='FAIL' if any(x['verdict']=='FAIL' for x in rows) else 'NEEDS REVIEW' if any(x['verdict']=='NEEDS REVIEW' for x in rows) else 'PASS'
        need(v['verdict']==verdict,'signed semantic verdict differs from complete observation roster')
        seen={x['id']:x for x in rows};out=[]
        for f in F:
            if f['entity'] not in seen:out.append(f);continue
            x=seen[f['entity']];q=copy.deepcopy(f);q['verdict']=x['verdict'];q['observed']=x['observed'];q['semantic_observation']=x
            q['human_review']=dict(gate=ALL_GATES[family],rule_version=RULES,request_sha256=sha(req),review_event=v['event'],reviewer=v['by'],key_id=v['key_id'],verdict_sha256=sha(v))
            # The actual judgment is human-reviewed, not machine-derived.
            if q['verdict']=='PASS':q['units']=[q['entity']];q['missing_units']=[];q['evidence']['kind']='reviewed'
            out.append(q)
        need(Manifest(m.path,m.project,trust=m.trust).d==m.d and request(c,family,F,live)==req,'review/source scope changed during gate')
        return out
    except (Exception,SystemExit) as e:
        # A current signed FAIL must never turn into a generic waiver.
        return F+[SEM.finding(c,ALL_RULE[family],'FAIL',c.id,'current signed semantic review refused: '+str(e)[:220],[c.id],'measured')]

def submit(c,family,expected,rows,reviewer):
    """Explicit human operator submits actual observations; no automatic
    choice, enrollment, media approval or machine verdict."""
    m=c.m;need(isinstance(reviewer,SG.Signer),'explicit existing reviewer signer required')
    require_producer(c);F,live=scope_rows(c,family,recorded=True);req=request(c,family,F,live)
    need(req==expected,'stale/foreign exact semantic review work order')
    reviewer_allowed(m,req,reviewer.principal,reviewer.id);need(prior_defect(m,c.id,family,req) is None,'verified signed semantic FAIL requires changed film retake, never another approval');E=validate_observations(req,rows)
    v='FAIL' if any(x['verdict']=='FAIL' for x in rows) else 'NEEDS REVIEW' if any(x['verdict']=='NEEDS REVIEW' for x in rows) else 'PASS'
    snap=copy.deepcopy(m.d);stamp=SG.stamp(m.trust)
    with m._tx():
        need(m.d==snap and m.source_ok() and SG.stamp(m.trust)==stamp and request(c,family,F,live)==req,'source/manifest/trust changed')
        m._record(c.id,ALL_GATES[family],v,E,RULES,'manual-independent-final-semantic-observation',reviewer)
        R=m.verdict(c.id,ALL_GATES[family],RULES)
        need(not m._signed(R,'reviewer',action='verdict',i=c.id,gate=ALL_GATES[family],rule_version=RULES,finding='',decision=v,evidence=R['evidence']),'manual semantic signature refused')
    return dict(format=RULES,status='SIGNED_HUMAN_OBSERVATIONS_RECORDED_CURRENT_DECODER_REPLAY_REQUIRED',film=req['film'],family=family,verdict=v,review_event=R['event'],machine_gate_approved=False,release=False)


def require_producer(c):
    from studio import lineage as LN
    from film import mux_coordinator as MC,optical_master as OM
    m=c.m;a=m.d['artifacts'][c.id];hits=[(st,o) for st in c.project['stages'] for o in st.get('makes',[]) if o['id']==c.id]
    need(len(hits)==1,'exact current declared film production stage required');st,o=hits[0]
    need(o['kind']=='film' and not st.get('diagnostic'),'actual current film output required')
    if st.get('run')==['{py}',MC.COMMAND,'master']:MC.declaration('master',c.project,o)
    elif st.get('run')==['{py}','film/optical_master.py',OM.MASTER]:OM.declaration(OM.MASTER,o)
    else:raise ValueError('unknown exact ordinary/optical final film production route')
    need(LN.proven(m,c.id,st) and a.get('note','').endswith('key '+LN.key_of(st,a)),'current immutable final film producer receipt absent/stale')

def manual_request(c,family):
    require_producer(c);F,live=scope_rows(c,family,recorded=True)
    return request(c,family,F,live)

def main(argv=None):
    import argparse,sys
    from studio import production_launch as PL
    import gateset as GS
    a=argparse.ArgumentParser(description=__doc__);sub=a.add_subparsers(dest='action',required=True)
    for cmd in ('request','submit'):
        p=sub.add_parser(cmd)
        for k in ('project','project-sha256','manifest','manifest-sha256','film','family'):p.add_argument('--'+k,required=True)
        if cmd=='submit':
            for k in ('request','request-sha256','observations','observations-sha256','reviewer-principal','reviewer-key'):p.add_argument('--'+k,required=True)
    n=a.parse_args(argv)
    try:
        pp,praw=PL.pinned(n.project,n.project_sha256);mp,mraw=PL.pinned(n.manifest,n.manifest_sha256);P=PL.PC.strict(praw);m=Manifest(mp,P['name'],trust=SG.PINNED);c=GS.Ctx(pp.parent,P,m.file(n.film),m=m,id=n.film)
        q=manual_request(c,n.family);need(pp.read_bytes()==praw and mp.read_bytes()==mraw,'pinned project/manifest changed')
        if n.action=='request':out=q
        else:
            req=PL.PC.strict(PL.pinned(n.request,n.request_sha256)[1]);rows=PL.PC.strict(PL.pinned(n.observations,n.observations_sha256)[1]);need(req==q,'stale exact semantic review packet')
            reviewer=SG.Signer(n.reviewer_key,n.reviewer_principal);out=submit(c,n.family,req,rows,reviewer)
        print(json.dumps(out,indent=1));return 0
    except (Exception,SystemExit) as e:print(json.dumps(dict(status='BLOCKED',reason=str(e)[:300],release=False)));return 3
if __name__=='__main__':raise SystemExit(main())
