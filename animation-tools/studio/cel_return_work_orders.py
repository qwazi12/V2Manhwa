"""Propose exact downstream cel stage declarations from completed settled work.

No provider launch, media readback/decoding, rendering, reservation, authorization
or release. Actual preparation requires the *existing* independent live journal
verifier. Pure declaration controls never certify a settlement.
"""
import argparse,json,sys
from pathlib import Path
from studio import cel_work_orders as J,production_contract as C,department_graph as DG
from finish import production_cels as P,production_cel_delivery as D,cel_independent_observer as O
from motion import worker as W
from manifest import Manifest
RULES='cel-return-work-orders-1'
need=J.need
ROLE={'job_set':'cel-jobs','authorization':'art-authorization','terminal_evidence':'art-terminal-content','terminal_attestation':'art-terminal','charge_evidence':'art-charge','settlement_attestation':'art-settlement'}

def propose(jobset,x,t,h,sw,pins,producers,observer=None):
    """Typed declaration construction only: never verifies signatures or bytes."""
    need(set(pins)==set(producers)==set(ROLE),'exact six source evidence roles')
    need(all(pins[k]['kind']==D.EVIDENCE[k] and P.AD.ident(producers[k]) and pins[k]['id'] for k in ROLE),'wrong exact source evidence kind/producer')
    need(len({v['id'] for v in pins.values()})==len(ROLE),'aliased source evidence roles')
    P.auth_shape(x);need(x['job_set']==pins['job_set'],'wrong exact authorization jobset pin')
    jobs={r['id']:r for r in P.numeric_view(jobset)['jobs']};need(len(jobs)==len(jobset['jobs']) and 0<len(x['jobs'])<=128 and len(set(x['jobs']))==len(x['jobs']),'bounded unique exact paint attempt')
    rows=t['files'];need(type(rows) is list and [r['job'] for r in rows]==sorted(x['jobs']),'exact terminal paint roster required')
    attempt=x['reservation']['attempt_id'];seed=P.digest(dict(jobset=x['job_set'],authorization=x['authorization_sha256'],attempt=attempt))
    receipt='delivery-'+seed[:40];raw=[];obs=[];paint=[];receipts=[]
    selected=[pins[k]['id'] for k in ROLE];parents=list(dict.fromkeys(producers[k] for k in ROLE))
    def req(sid,mode,needs,inputs,**params):return dict(id=sid,mode=mode,needs=list(dict.fromkeys(needs)),inputs=inputs,params=dict(output_id=sid,**params))
    for r in rows:
        jid=r['job'];need(jid in jobs,'foreign native job');j=jobs[jid];role={k:j[k] for k in ('id','actor','side','part','shot','i')}
        need(jid==P.digest({k:v for k,v in j.items() if k not in ('id','uses')}),'stale numeric job identity')
        rawid='raw-'+jid[:40];obid='obs-'+jid[:40];paintid='paint-'+jid[:40]
        dec=D.declaration(D.RAW,rawid,role);D.raw_want(dec,jobset,x,t,h)
        raw.append(req(rawid,D.RAW,parents,selected,job=role))
        # A prospective pin is only an internal structural check. Never emit
        # it as a receipt, registered artifact, or actual materialization.
        receipts.append(dict(**r,raw=dict(id=rawid,kind=P.RAW_KIND,version=1,fp='0'*64,sha256=r['sha256'])))
        if observer is not None:
            cap,cp=observer;need(cap['kind']==O.CAP and P.AD.ident(cp) and cap['id'] not in selected and cp not in producers.values(),'observer capability requires a separate producer and artifact')
            obs.append(req(obid,O.OBS,[producers['job_set'],cp,receipt,rawid],[pins['job_set']['id'],cap['id'],receipt,rawid],job=jid))
            paint.append(req(paintid,D.PAINT,[producers['job_set'],receipt,obid],[pins['job_set']['id'],receipt,obid],job=role))
    d=dict(format=P.DELIVERY_FORMAT,version=P.RULES,job_set=x['job_set'],authorization=pins['authorization'],authorization_sha256=x['authorization_sha256'],attempt_id=attempt,scope_sha256=x['scope_sha256'],reservation_event_sha256=sw['reservation_event_sha256'],terminal_event_sha256=sw['terminal_event_sha256'],store_head_sha256=sw['terminal_event_sha256'],terminal_evidence=pins['terminal_evidence'],terminal_attestation=pins['terminal_attestation'],settlement_attestation=pins['settlement_attestation'],charge_evidence=pins['charge_evidence'],charged_micro=h['charged_micro'],files=receipts,fixture=False,art_approved=False)
    P.delivery_shape(d,x,jobset);P.terminal_claim(d,x,t,h);P.settlement_shape(sw,d,x)
    delivery=req(receipt,D.DELIVERY,[*parents,*[q['id'] for q in raw]],[*selected,*[q['id'] for q in raw]])
    return dict(format=RULES,attempt=attempt,job_ids=sorted(x['jobs']),requests=[*raw,delivery,*obs,*paint],bindings={'cel-raw':[q['id'] for q in raw],'cel-delivery':[receipt],'cel-observed':[q['id'] for q in obs],'cel-painted':[q['id'] for q in paint]},observer_followup_required=observer is None,execution_authorized=False,media_authorized=False,art_approved=False,release_authorized=False,authority='STRUCTURAL_UNEXECUTED_DECLARATIONS_ONLY')

def prepare(project_raw,scope_raw,scope_sha,m,home,settlement_id,settlement_sha):
    from studio import art_terminal_verifier as V,signer as SG
    import policy,run as RUN
    p=C.strict(project_raw);s=C.scope_data(scope_raw,scope_sha,project_raw,p)
    need(p['name']==m.project and m.trust.resolve()==SG.PINNED.resolve() and m.source_ok(),'current exact source grant and enrolled live trust required')
    by,out,*_=C.project_structure(p,policy.POLICY,J.ROOT,Path(home).resolve())
    A=m.d['artifacts'];sa=A.get(settlement_id);need(sa and sa['kind']==D.EVIDENCE['settlement_attestation'] and sa.get('draft') is False and sa['sha256']==settlement_sha,'missing exact current non-draft settlement')
    def read(i,k):
        a=A[i];f=m.file(i);need(a['kind']==k and a.get('draft') is False and f.is_file() and not f.is_symlink() and f.suffix.lower()=='.json' and f.resolve().is_relative_to(Path(m.root).resolve()),'exact current private metadata only')
        b=f.read_bytes();need(W.sha(b)==a['sha256'],'changed exact metadata bytes')
        return W.exact_json(b,'current settled cel metadata')
    sw=read(settlement_id,D.EVIDENCE['settlement_attestation'])
    ids={'settlement_attestation':settlement_id}
    direct=[i['id'] for i in sa['parents'] if A[i['id']]['kind']!='code']
    for k in ('authorization','terminal_evidence','terminal_attestation','charge_evidence'):
        hits=[i for i in direct if A[i]['kind']==D.EVIDENCE[k]];need(len(hits)==1,'exact settlement direct '+k+' parent required');ids[k]=hits[0]
    need(set(direct)==set(ids.values())-{settlement_id},'foreign settlement parent')
    x=read(ids['authorization'],D.EVIDENCE['authorization']);P.auth_shape(x);ids['job_set']=x['job_set']['id']
    jobset=read(ids['job_set'],P.JOB_KIND);t=read(ids['terminal_evidence'],D.EVIDENCE['terminal_evidence']);h=read(ids['charge_evidence'],D.EVIDENCE['charge_evidence'])
    pins={k:P.pin(A[i]) for k,i in ids.items()};producers={}
    for k,i in ids.items():
        matches=[b for b in s['bindings'].get(ROLE[k],[]) if b in by and any(o['id']==i and o['kind']==D.EVIDENCE[k] for o in out[b])]
        need(len(matches)==1,'unscoped/aliased registered '+k+' producer');producers[k]=matches[0]
    # Real verifier independently replays prior durable terminal, charge and
    # enrollment. It reads existing source/transport evidence, never invokes
    # a provider or acquires raw returned pixels. Missing/unknown fails closed.
    live,_,bundle,_=V.cel_delivery_context(m,x,ids)
    need(live.d==m.d and bundle['delivery_payload']==t and bundle['charge_payload']==h and bundle['job_set']==pins['job_set'],'verified exact live terminal evidence differs')
    cap=None;cb=s['bindings'].get('cel-observer-capability',[])
    if cb:
        need(len(cb)==1 and cb[0] in by and cb[0] not in producers.values(),'invalid or aliased independent observer producer binding')
        hits=[o['id'] for o in out[cb[0]] if o['kind']==O.CAP and o['id'] in A]
        if hits:
            need(len(hits)==1,'ambiguous current observer capability')
            # Not a capability admission: its actual readback gate remains
            # mandatory before future observation. Only exact registered pin.
            a=A[hits[0]];need(a.get('draft') is False,'draft observer cannot be selected');cap=(P.pin(a),cb[0])
    z=propose(jobset,x,t,h,sw,pins,producers,cap)
    new=[];already=[]
    for q in z['requests']:
        if q['id'] not in by:new.append(q);continue
        old=by[q['id']];worker,dept,makes=DG.declaration(q['mode'],q['id'],q['params'])
        need(RUN.coordinator_mode(old)==q['mode'] and old.get('department')==dept and old.get('makes')==makes and old.get('needs')==q['needs'] and old.get('inputs')==q['inputs'],'existing return stage collision or alternate attempt')
        already.append(q['id'])
    if new:DG.extend(p,new,home)
    need(Manifest(m.path,m.project,trust=m.trust).d==m.d and all(read(ids[k],D.EVIDENCE[k]) is not None for k in ids),'source metadata changed during declaration planning')
    return dict(z,requests=new,existing_stages=already,authority='UNEXECUTED_VERIFIED_SETTLEMENT_DECLARATIONS_ONLY',project_sha256=C.sha(project_raw),scope_sha256=scope_sha,settlement=pins['settlement_attestation'])

def main(argv=None):
    a=argparse.ArgumentParser(description=__doc__)
    for k in ('project','project-sha256','scope','scope-sha256','manifest','manifest-sha256','settlement-id','settlement-sha256'):a.add_argument('--'+k,required=True)
    n=a.parse_args(argv)
    try:
        from studio.production_launch import pinned
        p,raw=pinned(n.project,n.project_sha256);_,sr=pinned(n.scope,n.scope_sha256,p.parent);mp,mraw=pinned(n.manifest,n.manifest_sha256,p.parent)
        m=Manifest(mp,C.strict(raw)['name']);z=prepare(raw,sr,n.scope_sha256,m,p.parent,n.settlement_id,n.settlement_sha256)
        need(mp.read_bytes()==mraw,'manifest pin changed');print(json.dumps(z,indent=1));return 0
    except (ValueError,KeyError,TypeError,OSError) as e:print(json.dumps(dict(status='BLOCKED',reason=str(e)[:200],execution_authorized=False)),file=sys.stderr);return 3
if __name__=='__main__':raise SystemExit(main())
