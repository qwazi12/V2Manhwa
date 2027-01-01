"""Exact environment work orders in the existing shared art transport.
No second provider route/user credentials, no paint or execution here.
"""
from world import environment_art_jobs as EJ
from assets import design_dispatch as DD
from finish import production_cels as PC,art_dispatch as AD
from motion import worker as W
INTENT='environment-art-dispatch-intent-1'
def need(ok,msg):
    if not ok:raise ValueError(msg)
def recipe(work,wp,intent,ip,references):
    need(type(intent) is dict and set(intent)=={'format','model','work_jobs'} and intent['format']==INTENT,'exact environment dispatch intent')
    model=intent['model'];need(type(model) is dict and set(model)=={'provider','model','version','adapter','tool','executable_sha256'} and all(AD.ident(model[k]) for k in ('provider','model','version','adapter','tool')) and W.ishex(model['executable_sha256']) and model['adapter'] not in ('dry_run','not_enrolled'),'exact future actual shared art tool model')
    need(work['format']==EJ.FORMAT and work['version']==EJ.RULES and work['jobs_sha256']==W.sha(W.canon({k:v for k,v in work.items() if k!='jobs_sha256'})),'edited exact environment work set')
    ids=intent['work_jobs'];need(type(ids) is list and ids and ids==sorted(set(ids)) and all(W.ishex(i) for i in ids),'exact selected environment work IDs')
    by={v['id']:v for v in work['jobs']};need(len(by)==len(work['jobs']) and set(ids)<=set(by),'foreign/duplicate selected environment work')
    jobs=[];wanted={}
    for i in ids:
        j=by[i];need(j['id']==W.sha(W.canon({k:v for k,v in j.items() if k!='id'})) and j['scope_sha256']==W.sha(W.canon(j['scope'])),'work geometry/identity changed')
        s=j['scope'];need(s['role'] in ('background','prop') and s['actor_placeholders'] is False and s['transparent_outside_prop']==(s['role']=='prop'),'wrong independent environment artwork role')
        for r in s['source_refs']:need(wanted.setdefault(r['id'],r)==r,'contradictory exact source artifact version across selected jobs')
        subject=dict(canonical_entity='environment:'+W.sha(W.canon([s['scene'],s['role'],s['identity']]))[:32],kind='environment-'+s['role'])
        item=dict(work_job=i,subject=subject,source_spans=s['source_refs'],requirements_sha256=j['scope_sha256'],role='environment-'+s['role'],state=s['state']['id'],canvas=s['canvas'],environment_art=True,guide=s,uses=j['uses'],disposition='PAINT_CANDIDATE')
        item['id']=AD.digest(item);jobs.append(item)
    need({r['id']:r for r in references}==wanted and len(references)==len(wanted),'exact complete approved independent environment source ref roster required')
    out=dict(format=DD.FORMAT,version=DD.RULES,authority='ENVIRONMENT_CANDIDATE_WORK_ORDER_ONLY',work_order=wp,intent=ip,model=model,references=sorted(references,key=lambda r:r['id']),jobs=sorted(jobs,key=lambda j:j['id']),provider_authorized=False,art_approved=False,production_release=False)
    out['jobs_sha256']=AD.digest(out);return out
def derive_selected(m,c,rec,selected,guards,ii,intent):
    s=[i for i in selected if rec[i][1]['kind']!='code'];wi=[i for i in s if rec[i][1]['kind']==EJ.KIND]
    need(len(wi)==1 and ii in s,'exact environment art work and dispatch intent')
    from world import native_environment_intent as NEI
    w=wi[0];PC.approved(c,m,[*selected,*guards]);refs=set(s)-{w,ii}
    need(rec[ii][1]['kind']==NEI.INTENT and intent is None,'raw or caller-supplied environment dispatch intent refused')
    approved=NEI.replay(m,c,rec,ii)
    need(approved['work_order']==PC.pin(rec[w][1]),'foreign exact independently reviewed intent work order')
    need(refs and refs<=m._upstream(w),'foreign/guard-only independent environment source reference')
    return recipe(EJ.data(rec,w),PC.pin(rec[w][1]),approved['intent'],PC.pin(rec[ii][1]),[PC.pin(rec[i][1]) for i in sorted(refs)])
