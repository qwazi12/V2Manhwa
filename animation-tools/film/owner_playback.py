"""Explicit owner playback work order for one exact current final film.
No playback, media generation, release, or automatic owner signature.
"""
import copy,json,sys
from pathlib import Path
R=Path(__file__).resolve().parents[1]
for p in (R,R/'studio',R/'film'):
    if str(p) not in sys.path:sys.path.insert(0,str(p))
import signer as SG
from manifest import Manifest,dependency_refs,record_fingerprint,gates_for
from film import semantic_manual_review as MR, semantic_on_record as SEM
RULES='owner-playback-2'
GATE='playback'
def need(ok,why):
    if not ok:raise ValueError(why)
def digest(x):return SG.digest(x)

INDEPENDENT='film-independent-playback-review'
INDEPENDENT_RULE='independent-playback-1'

def independent_scope(m,i,policy):
    import gateset as GS
    from grey3d.motion3_clock import MotionClock
    from world.state_gate import read,sha
    a=m.d['artifacts'][i];need(a['kind']=='film' and not a['draft'] and m.source_ok(),'current production film and source permission required')
    ancestors=m._all_upstream(i);need(not m.problems(sorted(ancestors),policy),'upstream source/audio/visual requirements still blocked')
    A=m.d['artifacts'];pins={}
    for j in sorted(ancestors|{i}):
        b=A[j];need(record_fingerprint(b)==b['fp'] and m.file(j).is_file() and not m.file(j).is_symlink() and sha(m.file(j))==b['sha256'],'current registered source bytes required')
        for r in dependency_refs(b):need(all(r[k]==A[r['id']][k] for k in ('version','fp','sha256')),'stale selected/guard parent')
        pins[j]=MR.pin(b)
    rv=policy['gates']['film']['final-decoded'];v=m.verdict(i,'final-decoded',rv);route=GS.routed('film','final-decoded')
    need(v and route and v.get('tool')=='final-decoded@'+GS.ident(route[1]),'current exact final decoder required')
    live=v['evidence'];rates=[e['unit_id'] for e in live if e['rule']=='FIN-01'];need(len(rates)==1 and rates[0] in ('24','48','60'),'exact delivery rate required');rate=int(rates[0])
    motion=[read(m.file(j)) for j in m._upstream(i) if A[j]['kind']=='motion']
    need(len(motion)==1 and SEM.technical_complete(live,motion[0],rate),'complete exact decoded image/PTS/PCM coverage required')
    z=[e for e in live if e['rule']=='FIN-06'];need(len(z)==1 and z[0]['verdict']=='PASS' and z[0]['evidence']['kind']=='measured','current source-policy proof required')
    C=MotionClock(motion[0]['hz'],motion[0]['samples_n']);N=len(C.full_export(rate))
    f=[e for e in live if e['rule']=='FIN-05'];need(len(f)==1 and f[0]['verdict']=='NEEDS REVIEW' and f[0]['evidence']['kind']=='proxy' and f[0]['units']==[[0,N-1]] and not f[0]['missing_units'],'complete exact independent playback finding required')
    return dict(format=INDEPENDENT_RULE,project=m.project,scope_id=m.d['scope_id'],source_event=m.d['source']['event'],source_scope_sha256=digest(m.d['source']['scope']),film=pins[i],rate=rate,frames=[0,N],samples_per_channel=[0,int(C.duration*48000)],closure_sha256=digest(pins),decoder_sha256=digest(live),finding=f[0]['finding'],decoder_rule=rv,excluded_owners=MR.owners(m,i,policy),authority='EXACT_INDEPENDENT_PLAYBACK_WORK_ORDER_ONLY',release=False)

def allowed_reviewer(m,q,who,key):
    import unicodedata
    norm=lambda x:unicodedata.normalize('NFKC',x).strip().casefold()
    roles=json.loads((m.trust/'roles.json').read_text())
    need(roles.get(who)=='reviewer' and not any(norm(who)==norm(x['principal']) or key==x['key_id'] for x in q['excluded_owners']),'independent reviewer must be distinct from source and production owners')

def independent_current(m,i,policy):
    q=independent_scope(m,i,policy);v=m.verdict(i,INDEPENDENT,INDEPENDENT_RULE)
    need(v and v['verdict']=='PASS','complete signed independent audiovisual playback missing')
    allowed_reviewer(m,q,v['by'],v['key_id'])
    need(not m._signed(v,'reviewer',action='verdict',i=i,gate=INDEPENDENT,rule_version=INDEPENDENT_RULE,finding='',decision='PASS',evidence=v['evidence']),'current independent playback signature invalid')
    need(len(v['evidence'])==1 and observation(q,v['evidence'][0]['observation'])==v['evidence'],'stale or foreign signed independent playback scope')
    a=m.d['artifacts'][i]
    for old in m.d['verdicts']:
        if (old.get('artifact'),old.get('gate'),old.get('rule_version'),old.get('version'),old.get('fp'),old.get('verdict'))!=(i,INDEPENDENT,INDEPENDENT_RULE,a['version'],a['fp'],'FAIL'):continue
        try:allowed_reviewer(m,q,old['by'],old['key_id'])
        except ValueError:continue
        need(bool(m._signed(old,'reviewer',action='verdict',i=i,gate=INDEPENDENT,rule_version=INDEPENDENT_RULE,finding='',decision='FAIL',evidence=old['evidence'])),'independent playback recorded a defect; changed film required')
    return q,v

def independent_request(c,policy):
    MR.require_producer(c);q=independent_scope(c.m,c.id,policy)
    rates=[o.get('fps') for st in c.project['stages'] for o in st.get('makes',[]) if o['id']==c.id];need(rates==[q['rate']],'current declared film rate differs')
    return q

def independent_submit(c,policy,expected,row,reviewer):
    m=c.m;need(isinstance(reviewer,SG.Signer),'explicit existing independent reviewer signer required');q=independent_request(c,policy)
    need(q==expected,'stale/foreign exact independent playback work order');allowed_reviewer(m,q,reviewer.principal,reviewer.id)
    E=observation(q,row);snap=copy.deepcopy(m.d);stamp=SG.stamp(m.trust)
    with m._tx():
        need(m.d==snap and SG.stamp(m.trust)==stamp and independent_scope(m,c.id,policy)==q,'source or current review scope changed')
        m._record(c.id,INDEPENDENT,row['decision'],E,INDEPENDENT_RULE,'manual-exact-independent-playback',reviewer)
        v=m.verdict(c.id,INDEPENDENT,INDEPENDENT_RULE)
        if row['decision']=='PASS':
            independent_current(m,c.id,policy)
            m._resolve(c.id,'final-decoded',q['finding'],reviewer,'Exact current full audiovisual independent review',dict(review_event=v['event'],request_sha256=digest(q),verdict_sha256=digest(v)),q['decoder_rule'])
    return dict(format=INDEPENDENT_RULE,status='INDEPENDENT_DECISION_RECORDED',decision=v['verdict'],event=v['event'],release=False)

def current_scope(m,i,policy):
    """Record-level scope, callable by Manifest.own without self recursion.
    Release still requires ordinary same-process machine witness for every gate.
    """
    import gateset as GS
    from grey3d.motion3_clock import MotionClock
    from world.state_gate import read,sha
    need(m.source_ok(),'current registered source owner permission required')
    a=m.d['artifacts'][i]
    need(a['kind']=='film' and not a['draft'] and policy['gates']['film'][GATE]==RULES,'exact current owner playback film policy required')
    ancestors=sorted(m._all_upstream(i));need(not m.problems(ancestors,policy),'upstream source/audio/visual requirements still blocked')
    A=m.d['artifacts'];pins={}; proofs={}; finals={}
    for j in [*ancestors,i]:
        q=A[j];need(record_fingerprint(q)==q['fp'] and m.file(j).is_file() and not m.file(j).is_symlink() and sha(m.file(j))==q['sha256'],'current exact registered file required '+j)
        for r in dependency_refs(q):
            need(all(r[k]==A[r['id']][k] for k in ('version','fp','sha256')),'stale exact selected/guard parent '+r['id'])
        pins[j]=MR.pin(q)
        gates,bad=gates_for(policy,q['kind']);need(not bad,'unknown current gate role '+j)
        for g,rv in gates.items():
            if j==i and g==GATE:continue
            v=m.verdict(j,g,rv);need(v and v.get('sha256')==q['sha256'] and not str(rv).startswith('not-') and v['verdict'] not in ('FAIL',),'required gate missing/failed '+j+'/'+g)
            human=policy.get('human',{}).get(g)
            if human:
                need(not m._signed(v,human,action='verdict',i=j,gate=g,rule_version=rv,finding='',decision=v['verdict'],evidence=v['evidence']),'invalid current signed gate '+j+'/'+g)
                body=v
            else:
                route=GS.routed(q['kind'],g);need(route and v.get('tool')==g+'@'+GS.ident(route[1]),'stale current required machine checker '+j+'/'+g)
                body={k:v[k] for k in ('gate','rule_version','verdict','tool','evidence')}
            resolved=[]
            for e in v['evidence']:
                need(e['verdict']!='FAIL','failed exact gate finding '+j+'/'+g)
                if e['verdict']=='NEEDS REVIEW':
                    need(m._resolved(j,v,e),'unresolved exact gate finding '+j+'/'+g)
                    R=[r for r in m.d['resolutions'] if (r.get('artifact'),r.get('gate'),r.get('rule_version'),r.get('version'),r.get('fp'),r.get('finding'))==(j,g,rv,q['version'],q['fp'],e['finding']) and not m._signed(r,'reviewer',action='resolve',i=j,gate=g,rule_version=rv,finding=e['finding'],decision='resolved',evidence=dict(reason=r.get('reason'),evidence=r.get('evidence')))]
                    need(R,'missing exact current scoped review '+j+'/'+g);resolved.extend(R)
            if j==i:
                finals[g]=v
                if g=='timeline':need(v['verdict']=='PASS' and v['evidence'],'complete exact final timeline required')
                # The final semantic gate must have completed actual signed
                # scoped observations, never generic proxy resolutions.
                if g in MR.ALL_GATES:
                    need(v['verdict']=='PASS' and v['evidence'] and all(e['verdict']=='PASS' and e.get('evidence',{}).get('kind')=='reviewed' and e.get('human_review') for e in v['evidence']),'complete independently reviewed final semantic scope required')
                    # The current human record must still be the exact one
                    # consumed by every machine-reviewed semantic finding.
                    hv=m.verdict(i,MR.ALL_GATES[g],MR.RULES)
                    need(hv and hv['verdict']=='PASS' and not m._signed(hv,'reviewer',action='verdict',i=i,gate=MR.ALL_GATES[g],rule_version=MR.RULES,finding='',decision='PASS',evidence=hv['evidence']),'current exact independent semantic signature required')
                    allowed_reviewer(m,dict(excluded_owners=MR.owners(m,i,policy)),hv['by'],hv['key_id'])
                    signed_rows={x['observation']['id']:x for x in hv['evidence']}
                    need(len(signed_rows)==len(hv['evidence'])==len(v['evidence']),'incomplete/duplicate current semantic human observation roster')
                    for e in v['evidence']:
                        x=signed_rows[e['entity']]
                        want=dict(gate=MR.ALL_GATES[g],rule_version=MR.RULES,request_sha256=x['request_sha256'],review_event=hv['event'],reviewer=hv['by'],key_id=hv['key_id'],verdict_sha256=digest(hv))
                        need(e['human_review']==want and e['semantic_observation']==x['observation'] and x['verdict']=='PASS' and x['observation']['verdict']=='PASS','stale or foreign exact signed semantic observation')
                    proofs[j+'/'+g+'-human']=digest(hv)
                elif g=='final-decoded':
                    f=[e for e in v['evidence'] if e['rule']=='FIN-05'];need(len(f)==1,'missing unique independent final playback finding')
                    iq,iv=independent_current(m,i,policy)
                    need(any(r['finding']==iq['finding'] and r['by']==iv['by'] and r['key_id']==iv['key_id'] and r.get('evidence')==dict(review_event=iv['event'],request_sha256=digest(iq),verdict_sha256=digest(iv)) for r in resolved),'current exact independent playback finding resolution required')
                    proofs[j+'/independent-playback']=digest(iv)
            proofs[j+'/'+g]=digest(dict(verdict=body,resolutions=resolved))
    need({'timeline','final-decoded',*MR.ALL_GATES}<=set(finals),'missing exact final gate family')
    live=finals['final-decoded']['evidence'];rs=[e['unit_id'] for e in live if e['rule']=='FIN-01']
    need(len(rs)==1 and rs[0] in ('24','48','60'),'exact final delivery rate required');rate=int(rs[0])
    motion=[read(m.file(j)) for j in m._upstream(i) if A[j]['kind']=='motion']
    need(len(motion)==1 and SEM.technical_complete(live,motion[0],rate),'complete exact decoded image/PTS/PCM coverage required')
    z=[e for e in live if e['rule']=='FIN-06'];need(len(z)==1 and z[0]['verdict']=='PASS' and z[0]['evidence']['kind']=='measured','current registered source-policy proof required')
    C=MotionClock(motion[0]['hz'],motion[0]['samples_n']);N=len(C.full_export(rate));samples=C.duration*48000
    f=next(e for e in live if e['rule']=='FIN-05')
    need(f['units']==[[0,N-1]] and not f['missing_units'],'independent playback must encompass every current frame')
    return dict(format=RULES,project=m.project,scope_id=m.d['scope_id'],source_event=m.d['source']['event'],source_scope_sha256=digest(m.d['source']['scope']),film=pins[i],rate=rate,frames=[0,N],samples_per_channel=[0,int(samples)],closure_sha256=digest(pins),prerequisites_sha256=digest(proofs),source_owner=dict(principal=m.d['source']['by'],key_id=m.d['source']['key_id']),authority='EXACT_OWNER_PLAYBACK_WORK_ORDER_ONLY',release=False)

def request(c,policy):
    MR.require_producer(c);q=current_scope(c.m,c.id,policy)
    rates=[o.get('fps') for st in c.project['stages'] for o in st.get('makes',[]) if o['id']==c.id]
    need(rates==[q['rate']],'current registered final declared rate differs')
    need(Manifest(c.m.path,c.m.project,trust=c.m.trust).d==c.m.d,'manifest changed while reviewing scope')
    return q

def observation(q,row):
    need(type(row) is dict and set(row)=={'request_sha256','frames','rate','samples_per_channel','examined','normal_speed','picture','sound','decision','defects'},'exact explicit owner audiovisual observation required')
    need(row['request_sha256']==digest(q) and all(row[k]==q[k] for k in ('frames','rate','samples_per_channel')) and row['examined'] is True and row['normal_speed'] is True,'owner must examine entire exact film and audio at actual rate')
    v=row['decision'];need(v in ('PASS','FAIL','NEEDS REVIEW') and all(type(row[k]) is str and len(row[k].strip())>=20 for k in ('picture','sound')) and type(row['defects']) is list,'explicit owner observation and decision required')
    need((v!='PASS' or not row['defects']) and (v!='FAIL' or row['defects']),'owner decision contradicts observed defects')
    for x in row['defects']:
        need(type(x) is dict and set(x)=={'frame','observed'} and type(x['frame']) is int and q['frames'][0]<=x['frame']<q['frames'][1] and type(x['observed']) is str and x['observed'].strip(),'owner defect outside exact current film')
    return [dict(rule='OWNER-PLAYBACK',verdict=v,observed=row['picture']+' / '+row['sound'],request=q,observation=row)]

def validate_record(m,i,policy):
    """Exact required record validation; no invocation of own() on film."""
    try:
        q=current_scope(m,i,policy);v=m.verdict(i,GATE,RULES)
        need(v and v['verdict']=='PASS' and not m._signed(v,'owner',action='verdict',i=i,gate=GATE,rule_version=RULES,finding='',decision='PASS',evidence=v['evidence']),'current valid exact owner signature required')
        need((v['by'],v['key_id'])==(q['source_owner']['principal'],q['source_owner']['key_id']),'exact current owner must personally decide')
        need(len(v['evidence'])==1 and observation(q,v['evidence'][0]['observation'])==v['evidence'],'stale or foreign owner playback evidence')
        return ''
    except (Exception,SystemExit) as e:return str(e)[:260]

def submit(c,policy,expected,row,owner):
    m=c.m;need(isinstance(owner,SG.Signer),'explicit existing owner signer required')
    q=request(c,policy);need(q==expected,'stale or foreign owner playback work order')
    need((owner.principal,owner.id)==(q['source_owner']['principal'],q['source_owner']['key_id']),'exact current source owner must personally decide')
    E=observation(q,row);snap=copy.deepcopy(m.d);stamp=SG.stamp(m.trust)
    with m._tx():
        need(m.d==snap and SG.stamp(m.trust)==stamp and current_scope(m,c.id,policy)==q,'source, gate or current trust changed before owner decision')
        m._record(c.id,GATE,row['decision'],E,RULES,'manual-exact-owner-playback',owner)
        v=m.verdict(c.id,GATE,RULES)
        need(not m._signed(v,'owner',action='verdict',i=c.id,gate=GATE,rule_version=RULES,finding='',decision=v['verdict'],evidence=v['evidence']),'signed owner decision refused')
    return dict(format=RULES,status='OWNER_DECISION_RECORDED_CURRENT_RELEASE_RECHECK_REQUIRED',film=q['film'],decision=v['verdict'],event=v['event'],release=False)

def main(argv=None):
    import argparse
    from studio import production_launch as PL
    import gateset as GS,policy
    a=argparse.ArgumentParser(description=__doc__);sub=a.add_subparsers(dest='action',required=True)
    for cmd in ('request','submit','independent-request','independent-submit'):
        p=sub.add_parser(cmd)
        for k in ('project','project-sha256','manifest','manifest-sha256','film'):p.add_argument('--'+k,required=True)
        if cmd.endswith('submit'):
            for k in ('request','request-sha256','observation','observation-sha256','principal','key'):p.add_argument('--'+k,required=True)
    n=a.parse_args(argv)
    try:
        p,raw=PL.pinned(n.project,n.project_sha256);mp,mraw=PL.pinned(n.manifest,n.manifest_sha256);P=PL.PC.strict(raw);m=Manifest(mp,P['name'],trust=SG.PINNED);c=GS.Ctx(p.parent,P,m.file(n.film),m=m,id=n.film)
        ind=n.action.startswith('independent-');q=(independent_request if ind else request)(c,policy.POLICY);need(p.read_bytes()==raw and mp.read_bytes()==mraw,'current pinned project/manifest changed')
        if n.action.endswith('submit'):
            req=PL.PC.strict(PL.pinned(n.request,n.request_sha256)[1]);row=PL.PC.strict(PL.pinned(n.observation,n.observation_sha256)[1])
            need(q==req,'foreign/stale owner work order');q=(independent_submit if ind else submit)(c,policy.POLICY,req,row,SG.Signer(n.key,n.principal))
        print(json.dumps(q,indent=1));return 0
    except (Exception,SystemExit) as e:print(json.dumps(dict(status='BLOCKED',reason=str(e)[:300],release=False)));return 3
if __name__=='__main__':raise SystemExit(main())
