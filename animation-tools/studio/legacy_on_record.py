"""Explicit legacy compatibility gates. Never execute a producer's Python plan.

A registered legacy plan is JSON (legacy-plan-1), based on a separately
registered legacy-panel-ledger-1 with the actual registered source panel
artifacts and script panel ledger. The old checks are re-used, not bypassed.
Legacy image/audio artifacts remain diagnosis until current typed ancestry
and exact evidence exist. They are never promoted merely because they decode.
"""
import sys,json,re,hashlib
from pathlib import Path
ROOT=Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:sys.path.insert(0,str(ROOT))
from plan.coverage import coverage as _coverage
from gates.timeline import check_rows
from world.state_gate import snapshot,read,need,Refused
VERSION=RULES='legacy-on-record-1'
PANEL=re.compile(r'^[0-9]{3}_[0-9]{3}$')
PAIRS={'sheet':('character-sheet','skeleton','articulation'),'cel':('cel-job-set','cel-return-set','cel-candidate'),
       'plate':('background-layout','background-plate-catalog','background-requests'),'sound':('sound-plan','sound-worker-report','sound-master')}
def rec(c,rule,v,who,obs,units,kind='measured',unit='item'):
    a=c.m.d['artifacts'].get(c.id,{}) if c.m else {}
    return dict(rule=rule,verdict=v,entity=str(who),shot=a.get('shot') or 'all',unit=unit,units=units if v=='PASS' else [],
                missing_units=[] if v=='PASS' else units,expected='checked current registered legacy evidence or explicit migration',observed=str(obs),
                evidence=dict(kind=kind,source='current manifest and actual legacy checker',checker='studio/legacy_on_record.py',checker_version=VERSION,
                artifact=c.id,version=a.get('version'),fingerprint=a.get('fp'),sha256=a.get('sha256')))
def exact_plan(c):
    m,S=snapshot(c);a=S[c.id][0]
    need(a.get('kind')=='plan','legacy plan gate received other kind')
    p=read(c.file)
    need(isinstance(p,dict) and p.get('format')=='legacy-plan-1','old Python plan must be explicitly converted to registered legacy-plan-1 data; never executed by gate')
    need(set(p)=={'format','rows','excluded','carried','fps'},'legacy plan must have complete exact fields')
    R=p['rows'];need(isinstance(R,list) and bool(R),'no shot rows')
    ids=[r.get('id') for r in R if isinstance(r,dict)]
    need(len(ids)==len(R)==len(set(ids)) and all(isinstance(i,str) and i.strip() for i in ids),'missing/duplicate shot ID')
    used=set()
    for r in R:
        v=r.get('panel');need(isinstance(v,str),'shot missing panel assignment')
        if v=='NEW':continue
        n=[x.strip() for x in v.split(',')];need(all(PANEL.fullmatch(x) for x in n) and len(n)==len(set(n)),'invalid/duplicate source panel in row')
        used.update(n)
    X,C=p['excluded'],p['carried'];need(isinstance(X,dict) and isinstance(C,dict),'excluded/carried must be explicit records')
    need(not set(X)&used and not set(C)&used and not set(X)&set(C),'same panel has conflicting coverage assignments')
    parents=[r['id'] for r in a['parents']]
    ledgers=[]
    for i in parents:
        x,path=S[i];f=Path(path)
        if f.suffix.lower()!='.json':continue
        d=read(f)
        if isinstance(d,dict) and d.get('format')=='legacy-panel-ledger-1':ledgers.append((i,d))
    need(len(ledgers)==1,'exactly one independently registered legacy panel ledger required')
    lid,l=ledgers[0];need(set(l)=={'format','panels','script_panels','source_note'},'legacy ledger fields incomplete')
    need(isinstance(l['source_note'],str) and any(k.isalnum() for k in l['source_note']),'ledger source provenance missing')
    panels=l['panels'];need(isinstance(panels,list) and all(isinstance(x,dict) and set(x)=={'id','artifact','sha256'} and PANEL.fullmatch(str(x.get('id'))) for x in panels),'panel ledger invalid')
    ps=[x['id'] for x in panels];aid=[x['artifact'] for x in panels]
    need(bool(ps) and ps==sorted(ps) and len(ps)==len(set(ps))==len(set(aid)),'panel ledger missing, duplicated or not in reading order')
    direct={z['id'] for z in S[lid][0]['parents']}
    need(set(aid)=={i for i in direct if S[i][0]['kind']=='panel'},'ledger does not match exact independently registered panel parents')
    for x in panels:
        need(S[x['artifact']][0]['sha256']==x['sha256'],'stale or foreign panel '+x['id'])
    script=l['script_panels'];need(isinstance(script,list) and all(isinstance(i,str) and i in ps for i in script),'script references unknown panel')
    need(len(script)==len(set(script)),'script panel ledger duplicates')
    return m,S,p,ps,script
def coverage(c):
    try:
        m,S,p,ps,script=exact_plan(c);L=_coverage(ps,script,p['rows'],p['excluded'],p['carried'])
        F=[rec(c,x['rule'],x['verdict'],x['shot'],x['observed'],script if x['rule']=='COV-01' else ps if x['rule']=='COV-02' else [x['shot']],unit='panel') for x in L]
        if not script:
            F=[x for x in F if x['rule']!='COV-01']+[rec(c,'COV-01','NEEDS REVIEW',c.id,'wordless/empty script scope needs explicit current narration decision',[c.id],kind='declared')]
        need(snapshot(c)[1]==S,'registered legacy source changed during check')
        return F
    except (Refused,ValueError,TypeError,KeyError,AttributeError,OSError) as e:return [rec(c,'LEG-PLAN','FAIL',c.id,str(e),[c.id])]
def frames(c):
    try:
        m,S,p,ps,script=exact_plan(c);L=check_rows(p['rows'],p['fps'])
        F=[rec(c,x['rule'],x['verdict'],x['shot'],x['observed'],[r['id'] for r in p['rows']],unit='shot') for x in L]
        if not all('sec_authored' in r for r in p['rows']) and not any(f['rule']=='TL-06' for f in F):
            F.append(rec(c,'TL-06','NEEDS REVIEW',c.id,'independent authored shot boundaries missing',[c.id],kind='declared'))
        need(snapshot(c)[1]==S,'registered legacy source changed during check')
        return F
    except (Refused,ValueError,TypeError,KeyError,AttributeError,OSError) as e:return [rec(c,'LEG-PLAN','FAIL',c.id,str(e),[c.id])]
def artifact(c):
    """Exact current old artifact identity; migration hold, never old-data release."""
    try:
        m,S=snapshot(c);a=S[c.id][0];kind=a['kind'];need(kind in PAIRS,'unknown legacy asset kind')
        # No appearance, role or sound is inferred from a filename or hash.
        # The existing native typed gates cover the actual destination.
        ancestry={x[0]['kind'] for i,x in S.items() if i!=c.id}
        missing=[k for k in PAIRS[kind] if k not in ancestry]
        say='old registered asset is only a reference; migrate and acquire exact current typed visual/audio and source approval'
        if missing:say+='; missing current ancestry: '+', '.join(missing)
        return [rec(c,'LEG-ASSET','PASS',c.id,'the existing legacy file bytes and ancestry were checked',[c.id]),rec(c,'LEG-MIGRATE','NEEDS REVIEW',c.id,say,[c.id],kind='declared')]
    except (Refused,ValueError,TypeError,KeyError,AttributeError,OSError) as e:return [rec(c,'LEG-ASSET','FAIL',c.id,str(e),[c.id])]
def _r(i,p,scope,control,fault):return dict(id=i,family='legacy',purpose=p,applies_to=scope,inputs=['legacy registered evidence','manifest.json'],unit='item',tolerance='exact',tolerance_source='current source/registry',department='compatibility',severity='blocking',controls=['legacy_on_record:'+control],faults=['legacy_on_record:'+fault],checker='studio/legacy_on_record.py')
REGISTRY=[
 _r('LEG-PLAN','legacy data plan must be source-bound and never executed',['studio'],'test_valid_plan','test_unknown_panel_or_parent'),
 _r('LEG-ASSET','registered legacy identity not confused with production proof',['studio'],'test_legacy_asset_migration_hold','test_changed_asset'),
 _r('LEG-MIGRATE','legacy artifact requires current typed revalidation',['studio'],'test_legacy_asset_migration_hold','test_changed_asset')]
