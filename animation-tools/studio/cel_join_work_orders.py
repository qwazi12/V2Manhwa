"""Complete dynamic cel roster into exact independent sequence/return stages.

This is plan-only: no reading any returned pixels, no creating media, no
provider or release. The ordinary runner's independent visual gates remain
required. Missing or contradictory declarations are held, not ignored.
"""
import argparse,json
from pathlib import Path
from studio import cel_work_orders as A,production_contract as C,department_graph as DG
from finish import production_cels as P,production_cel_delivery as D,cel_independent_observer as O
from motion import worker as W
from manifest import Manifest
RULES='cel-join-work-orders-1';need=A.need

def build(project,scope,jobset,jobset_id,home):
    import run as RUN,policy
    by,out,_,_,selected,_=C.project_structure(project,policy.POLICY,A.ROOT,Path(home).resolve())
    jobstage=scope['bindings'].get('cel-jobs')
    need(type(jobstage) is list and len(jobstage)==1 and jobstage[0] in by and RUN.coordinator_mode(by[jobstage[0]])=='jobs' and any(o['id']==jobset_id and o['kind']==P.JOB_KIND for o in out[jobstage[0]]),'wrong exact native jobset producer')
    js=jobstage[0];want={j['id']:j for j in P.numeric_view(jobset)['jobs']}
    need(want and len(want)==len(jobset['jobs']),'empty or duplicate native job roster')
    got={};obs={};bindings=scope['bindings']
    def one(sid,kind):
        need(sid in by,'unknown scoped producer');q=by[sid];makes=q.get('makes',[])
        hit=[o for o in makes if o['kind']==kind];need(len(makes)==len(hit)==1,'exact one scoped output');return q,hit[0]
    for role,mode in [('cel-painted',D.PAINT),('cel-transparent',D.TRANSPARENT)]:
        for sid in bindings.get(role,[]):
            st,o=one(sid,P.CEL_KIND);need(RUN.coordinator_mode(st)==mode,'wrong exact cel mode')
            j=D.declared_job(o);jid=j['id'];need(jid in want and jid not in got,'foreign/duplicate cel job')
            w=want[jid];need(all(j[k]==w[k] for k in j) and o==D.declaration(mode,o['id'],j),'wrong exact native cel role geometry or time')
            need(w['disposition']==('PAINT_CANDIDATE' if mode==D.PAINT else 'TRANSPARENT_ONLY') and jobset_id in selected[sid],'wrong paint/blank or selected jobset')
            if mode==D.TRANSPARENT:need(set(selected[sid])=={jobset_id} and w['state'] in ('absent','out'),'implicit blank or foreign parent')
            got[jid]=(sid,o,mode)
    capstages=bindings.get('cel-observer-capability',[])
    if bindings.get('cel-observed'):
        need(len(capstages)==1 and capstages[0] in by,'exact single scoped independent observer capability producer required')
        capstage=capstages[0];caps=[o for o in out[capstage] if o['kind']==O.CAP];need(len(out[capstage])==len(caps)==1,'exact independently scoped singleton observer output required');capid=caps[0]['id']
        other={i for role,rows in bindings.items() if role!='cel-observer-capability' for i in rows};need(capstage not in other,'observer producer aliases another scoped production role')
    for sid in bindings.get('cel-observed',[]):
        st,o=one(sid,O.OBS);need(RUN.coordinator_mode(st)==O.OBS,'wrong independent observation mode')
        path=o['path'];need(path.startswith('cel-observation-') and path.endswith('.json'),'wrong observation path')
        jid=path[len('cel-observation-'):-5];need(jid in want and jid not in obs and want[jid]['disposition']=='PAINT_CANDIDATE' and o==O.declaration(O.OBS,o['id'],jid),'foreign/duplicate independent observation')
        roles={q['kind']:(b,q) for b,q in selected[sid].values()};need(set(roles)=={P.JOB_KIND,P.RAW_KIND,P.DELIVERY_KIND,O.CAP} and len(selected[sid])==4 and roles[P.JOB_KIND][1]['id']==jobset_id,'wrong exact independent observation inputs')
        cp,co=roles[O.CAP];need(cp==capstage and co['id']==capid,'observation selected a foreign or non-scoped independent capability')
        rb,ro=roles[P.RAW_KIND];raws=by[rb].get('makes',[]);need(len(raws)==1 and raws[0]['id']==ro['id'],'raw producer output aliases another selected artifact');dr=raws[0];need(RUN.coordinator_mode(by[rb])==D.RAW and D.declared_job(dr)['id']==jid,'wrong returned raw job')
        db,delivery=roles[P.DELIVERY_KIND];need(RUN.coordinator_mode(by[db])==D.DELIVERY and ro['id'] in selected[db] and jobset_id in selected[db],'delivery not exact raw parent')
        if jid in got:
            cb,_,mode=got[jid];need(mode==D.PAINT and set(selected[cb])=={jobset_id,delivery['id'],o['id']},'paint not bound to exact independent returned observation')
        obs[jid]=(sid,o)
    paint={k for k,j in want.items() if j['disposition']=='PAINT_CANDIDATE'}
    missing_cels=sorted(set(want)-set(got));missing_obs=sorted(paint-set(obs))
    report=dict(format=RULES,jobset=jobset_id,total=len(want),paint=len(paint),missing_cels=missing_cels,missing_observations=missing_obs,requests=[],bindings={},execution_authorized=False,media_authorized=False,release_authorized=False,authority='UNEXECUTED_NATIVE_JOIN_DECLARATIONS_ONLY')
    if missing_cels or missing_obs:return dict(report,status='HOLD_INCOMPLETE_DECLARATIONS')
    ids=[got[j][1]['id'] for j in sorted(got)];stages=[got[j][0] for j in sorted(got)];oi=[obs[j][1]['id'] for j in sorted(obs)];os=[obs[j][0] for j in sorted(obs)]
    seed=P.digest(dict(jobset=jobset_id,jobs=sorted(want),cels=ids,observations=oi))[:40];seq='cel-sequence-'+seed;ret='cel-returns-'+seed
    req=[dict(id=seq,mode=O.SEQ,needs=[js,*stages,*os],inputs=[jobset_id,*ids,*oi],params={'output_id':seq}),dict(id=ret,mode='returns',needs=[js,*stages,seq],inputs=[jobset_id,*ids,seq],params={'output_id':ret})]
    ready=[];already=[]
    for q,role in zip(req,('cel-sequence','cel-returns')):
        bound=bindings.get(role,[])
        need(not bound or bound==[q['id']],'existing aggregate bound to different exact roster')
        if q['id'] not in by:ready.append(q);continue
        old=by[q['id']];w,dept,makes=DG.declaration(q['mode'],q['id'],q['params'])
        need(RUN.coordinator_mode(old)==q['mode'] and old.get('department')==dept and old.get('makes')==makes and old.get('needs')==q['needs'] and old.get('inputs')==q['inputs'],'existing aggregate declaration collision')
        already.append(q['id'])
    if ready:DG.extend(project,ready,home)
    return dict(report,status='DECLARATIONS_COMPLETE_NOT_MEDIA_APPROVED',requests=ready,existing_stages=already,bindings={'cel-sequence':[seq],'cel-returns':[ret]})

def prepare(project_raw,scope_raw,scope_sha,m,home,jobset_id,jobset_sha):
    # Reuse exact project/raw source and current native work-order checks.
    A.prepare(project_raw,scope_raw,scope_sha,m,home,jobset_id,jobset_sha)
    p=C.strict(project_raw);s=C.scope_data(scope_raw,scope_sha,project_raw,p)
    f=m.file(jobset_id);raw=f.read_bytes();need(W.sha(raw)==jobset_sha,'changed current exact jobset')
    z=build(p,s,W.exact_json(raw,'native jobset'),jobset_id,home)
    need(Manifest(m.path,m.project,trust=m.trust).d==m.d and W.sha(f.read_bytes())==jobset_sha,'current metadata changed')
    return dict(z,project_sha256=C.sha(project_raw),scope_sha256=scope_sha,jobset_sha256=jobset_sha)
def main(argv=None):
    a=argparse.ArgumentParser(description=__doc__)
    for k in ('project','project-sha256','scope','scope-sha256','manifest','manifest-sha256','jobset-id','jobset-sha256'):a.add_argument('--'+k,required=True)
    n=a.parse_args(argv)
    try:
        from studio.production_launch import pinned
        p,raw=pinned(n.project,n.project_sha256);_,sr=pinned(n.scope,n.scope_sha256,p.parent);mp,mraw=pinned(n.manifest,n.manifest_sha256,p.parent)
        m=Manifest(mp,C.strict(raw)['name']);z=prepare(raw,sr,n.scope_sha256,m,p.parent,n.jobset_id,n.jobset_sha256)
        need(mp.read_bytes()==mraw,'manifest pin changed');print(json.dumps(z,indent=1));return 0
    except (ValueError,KeyError,TypeError,OSError) as e:print(json.dumps(dict(status='BLOCKED',reason=str(e)[:200],execution_authorized=False)));return 3
if __name__=='__main__':raise SystemExit(main())
