"""Narrow source-absent optical layer exception, not an offscreen proxy.

An explicitly absent native actor has no physical posed surface to acquire.
Its exact approved transparent cel and resulting empty raster still need
current source/job/zero-RGBA witness, full known empty mask, and no depth.
Out-of-frame, occluded or visible actors do NOT qualify. No media invocation.
"""
from finish import production_cels as PC,cel_independent_observer as IO,cel_visual_review as CVR,production_cel_delivery as CD
from render import raster_provenance as RPV
from studio import role_output as RO
need=PC.need
WORKER='render/absent_actor_metric.py'

def absent_scope(e,movement):
    p=e['part']
    if p is not None:
        need(p.get('state')!='absent','absent actor may not have posed geometry row')
        return False
    l=e['layer'];a=l['actor'];entry=e['entry'];i=entry['i']
    need(l['kind']=='part' and a in entry['s']['show'] and entry['s']['show'][a] is None,'absent actor has current drawing or foreign layer')
    rows=[r for r in movement['presence'][a] if r['i'][0]<=i<=r['i'][1]]
    need(len(rows)==1 and rows[0]['state']=='absent' and movement['samples'][i]['i']==i and a not in movement['samples'][i]['actors'],'missing/contradictory exact native source actor absence')
    return True

def source(m,c,rec,common,e,movement):
    """Exact current independently witnessed transparent CEL source; no media read."""
    need(absent_scope(e,movement),'only native source actor absence qualifies, never merely offscreen or occluded')
    pin=lambda i:PC.pin(rec[i][1]);read=lambda i:RPV.jd(rec,i)
    qi,ri,ci=(common[k]['id'] for k in ('request','raster','cel'))
    need(all(common[k]==pin(i) for k,i in (('request',qi),('raster',ri),('cel',ci))) and [rec[i][1]['kind'] for i in (qi,ri,ci)]==['renderrequest','bloodshot-raster',PC.CEL_KIND],'foreign current absent actor source')
    roles={rec[i][1]['kind']:i for i in PC.selected(rec[ri][1])}
    need(len(roles)==len(PC.selected(rec[ri][1])) and set(roles)=={'renderrequest',PC.CEL_KIND,PC.RETURN_KIND} and roles['renderrequest']==qi and roles[PC.CEL_KIND]==ci,'absent actor raster lacks exact current production return source')
    ret=roles[PC.RETURN_KIND];js=[i for i in PC.selected(rec[ret][1]) if rec[i][1]['kind']==PC.JOB_KIND]
    need(len(js)==1 and ci in PC.selected(rec[ret][1]) and PC.selected(rec[ci][1])==js,'absent actor lacks exact source-only transparent cel job')
    ji=js[0];PC.approved(c,m,[qi,ri,ci,ret,ji]);d=read(ret);jobset=PC.numeric_view(read(ji));j=CVR.job_for(rec[ci][1],jobset)
    need(d['format']==PC.RETURN_FORMAT and d['job_set']==pin(ji) and sum(x['job']==j['id'] and x['cel']==pin(ci) for x in d['returns'])==1,'absent actor foreign current transparent return')
    l=e['layer'];entry=e['entry'];need(j['actor']==l['actor'] and j['side']==l['side'] and j['part']==l['part'] and j['layer']==common['layer']==l['id'] and j['shot']==common['shot']==entry['shot'] and j['i']==common['i']==entry['i'] and common['rate']==entry['rate'],'absent actor foreign source part/native moment')
    need(sum((u['rate'],u['frame'],u['shot'],u['i'])==(common['rate'],entry['n'],common['shot'],common['i']) for u in j['uses'])==1,'absent actor source use missing/duplicated')
    need(j['state']=='absent' and IO.blank_scope(j)['reason']=='EXACT_SOURCE_ACTOR_ABSENCE','absent layer is not exact transparent source job')
    out=RO.declared_output(c.project,ci,PC.CEL_KIND);producers=[s for s in c.project['stages'] if out in s.get('makes',[])]
    need(len(producers)==1 and producers[0]['run']==['{py}',CD.WORKER,CD.TRANSPARENT] and not producers[0].get('diagnostic') and producers[0]['inputs']==js and RO.matches(out,CD.declaration(CD.TRANSPARENT,ci,j)),'absent source must be actual exact transparent cel producer')
    # Existing independent current all-channel transparent visual-art witness
    # is mandatory; candidate declaration or self-reported zero alpha is not.
    IO.witnessed_blank(m,rec[ci][1],j)
    return j

def runs_equal(runs,n,value):
    need(type(runs) is list and bool(runs),'missing exact absent layer run roster')
    count=0
    for row in runs:
        need(type(row) is list and len(row)==2 and type(row[0]) is int and row[0]>0 and count+row[0]<=n and row[1] is value,'absent layer contains unexpected/unknown support, paint or depth')
        count+=row[0]
    need(count==n,'incomplete exact absent layer pixel run scope')

def measurements(cd,dd,shape,refs=()):
    """Scalar zero-support/known-alpha/no-depth check, never a pixel witness."""
    need(type(shape) in (tuple,list) and len(shape)==2 and all(type(x) is int and x>0 for x in shape),'invalid absent layer canvas')
    need(not refs and cd.get('independent_coverage_witness') is None,'absent actor must not claim a physical posed reference')
    n=shape[0]*shape[1];runs_equal(cd['support_runs'],n,False)
    if dd is not None:
        need(dd.get('metric_depth_witness') is None and dd.get('observer') is None,'absent actor cannot claim depth observation or physical surface')
        runs_equal(dd['observed_alpha_known_runs'],n,True);runs_equal(dd['near_runs'],n,None);runs_equal(dd['far_runs'],n,None)
    return True

def measurement_scope(cd,dd,common,target,coverage=None):
    """Do not let an empty observation for another exact source/time pass."""
    from render import native_occlusion_record as N
    from world import background_plan as B
    want={k:common[k] for k in ('request','raster','cel','rate','shot','i','layer')}
    want['scope_sha256']=B.digest(target)
    PC.keys(cd,'format request plan raster cel rate shot i layer expected_part_sha256 scope_sha256 support_runs source_basis reviewer'+(' independent_coverage_witness' if 'independent_coverage_witness' in cd else ''),'absent actor coverage')
    need(cd['format']==N.COVER+'-1' and cd['source_basis']=='INDEPENDENT_EXPECTED_SUPPORT' and all(PC.same(cd[k],v) for k,v in dict(want,plan=common['plan'],expected_part_sha256=B.digest(None)).items()),'foreign absent actor coverage source/time scope')
    if dd is not None:
        PC.keys(dd,'format request raster cel coverage rate shot i layer scope_sha256 observed_alpha_known_runs near_runs far_runs observer metric_depth_witness','absent actor depth')
        need(coverage is not None and dd['format']==N.DEPTH+'-1' and all(PC.same(dd[k],v) for k,v in dict(want,coverage=coverage).items()),'foreign absent actor depth source/time scope')
