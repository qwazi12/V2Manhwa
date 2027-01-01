"""Exact derived C2 view bytes; never create or approve artwork.
Media stage requires independent current owner run authorization, and selected
raw candidate + independently reviewed unsigned design recipe. No supplied path
or guard-only raw can become a design view. The recipe's file role is immutable.
"""
from pathlib import Path
from assets import design_adoption as DA,design_dispatch as DD,design_returns as DR
from finish import production_cels as PC,production_cel_worker as CW
from motion import worker as W
from studio import role_output as RO
from manifest import Manifest
KIND='design-view-materialized';RULES='design-view-materialized-2'
def need(ok,msg):
    if not ok:raise ValueError(msg)

def binding(recipe,path,raw):
    need(recipe.get('format')==DA.RECIPE and recipe.get('art_approved') is False and recipe.get('production_release') is False and recipe.get('holds')==[],'exact unheld unsigned observed design recipe required')
    need(not recipe['design_set'].get('approval') and not recipe['character_sheet'].get('approval'),'candidate recipe cannot carry approval')
    need(type(path) is str and Path(path).name==path,'exact view basename required')
    hits=[b for b in recipe['bindings'] if b['file']==path]
    need(len(hits)==1,'missing/ambiguous candidate view role')
    b=hits[0];need(b['file']==DA.viewfile(b['role']) and b['raw']==raw and raw['kind'] in ({DD.RAW_KIND} if recipe.get('job_set',{}).get('kind')!='historical-character-readoption-jobs' else {'historical-character-asset-candidate'}),'wrong original candidate view bytes, role or type')
    need(b['role'].startswith(('turnaround:','expression:','hand:','foot:')),'not a C2 candidate view role')
    return b

def declaration(b,id):
    need(DA.plain(id) and b['file']==DA.viewfile(b['role']),'wrong exact derived C2 view declaration')
    return dict(id=id,kind=KIND,path=b['file'])

def selected_inputs(m,c,rec,selected,path):
    data=[i for i in selected if rec[i][1]['kind']!='code'];ri=DA._role(rec,data,DA.RECIPE_KIND);R=DA._read(rec,ri);historical=R.get('job_set',{}).get('kind')=='historical-character-readoption-jobs';raw=DA._role(rec,data,'historical-character-asset-candidate' if historical else DD.RAW_KIND)
    need(set(data)=={ri,raw} and len(data)==2 and all(not rec[i][1]['draft'] for i in data),'exact selected recipe and non-draft original candidate required')
    need(DA.approved_live(m,ri,'design-recipe') and DA.approved_live(m,raw,'historical-candidate' if historical else 'raw-provenance'),'current independent recipe and candidate witnesses missing')
    need(raw in m._upstream(ri),'raw candidate outside exact selected recipe ancestry')
    b=binding(R,path,PC.pin(rec[raw][1]))
    a=rec[raw][1];need(historical or type(a.get('draws')) is dict and a['draws'].get('item')==b['job'],'registered raw job differs from exact observed role')
    return b,ri,raw

def stage(m,root,project,selected,guards,output,declared,*,approved_media=False):
    need(approved_media is True,'explicit existing media copy intent required')
    from studio import media_authority as MA
    MA.active(KIND)
    p=CW.attempt_folder(m,output);live,c,rec=CW.selected_tree(m,root,project,selected,guards)
    b,ri,i=selected_inputs(live,c,rec,selected,Path(declared.get('path')).name);need(RO.matches(declared,declaration(b,declared['id'])),'wrong derived view declaration')
    PC.approved(c,live,[*selected,*guards]);h,raw=W.regular(str(rec[i][0].resolve()),'current candidate view bytes',capture=True);need(h==b['raw']['sha256'],'candidate bytes differ')
    CW.snapshot_same(live,c,rec,selected,guards);W.atomic_output(p,{declared['path']:raw});f=p/declared['path']
    try:
        CW.snapshot_same(live,c,rec,selected,guards);need(W.sha(f.read_bytes())==h,'derived view bytes differ')
    except Exception:
        if p.resolve()==p and f.is_file() and not f.is_symlink() and W.sha(f.read_bytes())==h:f.unlink()
        raise
    return dict(format=RULES,mode=KIND,output=dict(declared,sha256=h),role=b['role'],job=b['job'],selected=[PC.pin(rec[i][1]) for i in selected],guards=[PC.pin(rec[i][1]) for i in guards],provider_authorized=False,art_approved=False,production_release=False)

def gate(c):
    a=c.m.d['artifacts'][c.id]
    def row(v,msg):return [dict(rule='DVM-01',verdict=v,entity=c.id,shot='all',unit='item',units=[c.id] if v=='PASS' else [],missing_units=[] if v=='PASS' else [c.id],observed=msg,expected='exact selected independently reviewed C2 recipe and original candidate, identical derived role bytes; not owner art approval',evidence=dict(kind='measured',source='current registered recipe and original candidate view bytes',checker='assets/design_view_materialization.py',checker_version=RULES,artifact=c.id,version=a['version'],fingerprint=a['fp'],sha256=a['sha256']))]
    try:
        m=Manifest(c.m.path,project=c.m.project,trust=c.m.trust);full=PC.exact(m,c,c.id);a=full[c.id][1];rec={i:x for i,x in full.items() if i!=c.id};selected=[r['id'] for r in a['parents']];guards=[r['id'] for r in a.get('guard_parents',[])]
        b,ri,i=selected_inputs(m,c,rec,selected,c.file.name);need(a['kind']==KIND and not a['draft'] and not a.get('draws') and not a.get('shot') and a.get('frames') is None,'wrong derived view kind/metadata')
        need(a['sha256']==b['raw']['sha256'] and c.file.read_bytes()==rec[i][0].read_bytes(),'materialized view differs from exact original candidate bytes')
        PC.approved(c,m,[*selected,*guards]);need(PC.exact(Manifest(m.path,project=m.project,trust=m.trust),c,c.id)==full,'derived candidate or scope stale')
        return row('PASS','exact independently observed original candidate role bytes; no creative approval or release')
    except (Exception,SystemExit):return row('FAIL','derived C2 view role/current source bytes or independent evidence refused')
REGISTRY=[dict(id='DVM-01',family='design-materialization',purpose='exact selected original candidate bytes copied into C2 view role',applies_to=['studio'],inputs=[DA.RECIPE_KIND,DD.RAW_KIND,KIND],unit='item',tolerance='exact approved role/bytes',tolerance_source='independent signed observed candidate recipe and raw provenance',department='assets',severity='blocking',checker='assets/design_view_materialization.py:gate',controls=['f_design_view_materialization:test_exact_binding'],faults=['f_design_view_materialization:test_bad_binding','f_design_view_materialization:test_bare_true_refused'])]
