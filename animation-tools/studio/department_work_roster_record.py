"""Exact registered draft source/plan department work-order expansion.
No provider, commands, media, cost approval or owner release.
"""
from manifest import Manifest
from studio import department_work_roster as D,plan_compilation as AP
from plan import story_scene_join_record as CR
from studio import source_normalization as SN,role_output as RO
from motion import worker as W
from finish import production_cels as PC,production_cel_worker as CW
from world import precipitation_coordinator as TREE
WORKER='studio/department_work_roster_record.py';KIND='department-work-roster';MODE=KIND;RULES='department-work-roster-record-5'
need=PC.need
def declaration(i):
    need(PC.AD.ident(i),'invalid department work roster id');return dict(id=i,kind=KIND,path=RO.scoped(i,KIND+'.json'))
def pin(rec,i):return dict(PC.pin(rec[i][1]),draft=rec[i][1]['draft'])
def direct(m,i):return {r['id'] for r in m.d['artifacts'][i]['parents'] if m.d['artifacts'][r['id']]['kind']!='code'}
def independently(c,m,rec,i,fn):
    from gateset import Ctx
    q=fn(Ctx(c.root,c.project,rec[i][0],m=m,id=i))
    need(q and all(x['verdict']=='PASS' for x in q),'independently approved source/read comparison required '+i)
def derive(m,c,rec,s,g):
    need(m.source_ok(),'current exact owner source authorization required')
    ids=[i for i in s if rec[i][1]['kind']!='code'];need(not [i for i in g if rec[i][1]['kind']!='code'],'guard-only department source role forbidden')
    a=[i for i in ids if rec[i][1]['kind']=='data'];need(len(a)==1 and not rec[a[0]][1]['draft'],'exact independently supplied current explicit profile required');profile=W.exact_json(rec[a[0]][0].read_bytes(),'department work profile')
    by=lambda k:[i for i in ids if rec[i][1]['kind']==k]
    join=by(CR.KIND);known={}
    from gateset import Ctx
    def check(i,fn,expected):
        r=fn(Ctx(c.root,c.project,rec[i][0],m=m,id=i));need([x['verdict'] for x in r]==expected,'current exact source/plan proof failed '+i)
    def read(i):return W.exact_json(rec[i][0].read_bytes(),'department source role '+i)
    if join:
        need(len(join)==1 and set(ids)=={join[0],a[0]} and rec[join[0]][1]['draft'],'exact typed draft scene join and explicit profile only')
        j=join[0];check(j,CR.gate,['PASS','NEEDS REVIEW']);z=read(j);si=z['source']['id'];ri=z['reading']['id'];A=read(z['assembly']['id'])['assembly'];J=read(z['jobs']['id'])['roster'];S=read(si);R=read(ri)
        need(profile['source_mode']=='typed-text','typed scene join cannot use chapter/foreign profile')
        known={'source-normalized':pin(rec,si),'reading-comparison':pin(rec,ri),'typed-story-scene-assembly':z['assembly'],'typed-story-scene-jobs':z['jobs'],'typed-story-scene-join':pin(rec,j)}
        roster=D.compile(S,R,None,profile,known,assembly=A,jobs=J,join=z['join'])
    else:
        ns,rs,ps=by(SN.SOURCE),by(SN.READING),by('plan-2');need(len(ns)==len(rs)==len(ps)==1 and set(ids)=={a[0],ns[0],rs[0],ps[0]},'exact source, reading, original plan and explicit profile direct roles')
        si,ri,pi=ns[0],rs[0],ps[0];need(not rec[si][1]['draft'] and not rec[ri][1]['draft'],'source and reading must have actual current independent approval')
        need({si,ri}<=direct(m,pi) and si in direct(m,ri),'plan source and independent reader not direct current roles')
        check(si,SN.source_gate,['PASS']);check(ri,SN.reading_gate,['PASS','PASS']);check(pi,AP.gate,['PASS'])
        raw=[i for i in direct(m,si) if rec[i][1]['kind']=='data'];need(len(raw)==1 and SN.source_mode(rec[raw[0]][0].read_bytes())==profile['source_mode'],'actual typed source mode differs from explicit profile')
        S,R,P=read(si),read(ri),read(pi);known={'source':pin(rec,raw[0]),'source-normalized':pin(rec,si),'reading-comparison':pin(rec,ri)}
        # A source-native original plan is not a measured narration successor.
        timing=[i for i in direct(m,pi) if rec[i][1]['kind']=='reviewed-narration-timing']
        known['plan' if profile['audio_mode']=='wordless' or timing else 'original-plan']=pin(rec,pi)
        if timing:need(profile['audio_mode']=='spoken' and len(timing)==1,'reviewed narration plan cannot be wordless or ambiguous');known['reviewed-narration-timing']=pin(rec,timing[0])
        research=history=chapter_request=None
        if profile['source_mode']=='chapter-package':
            from series import research_record as SR,research_continuity as SH,source_text
            rr=[i for i in direct(m,pi) if rec[i][1]['kind']==SR.KIND];hh=[i for i in direct(m,pi) if rec[i][1]['kind']==SH.KIND];need(len(rr)==1 and len(hh)<=1,'exact current series research/history source roles')
            check(rr[0],SR.gate,['PASS']);research=read(rr[0]);known['series-research']=pin(rec,rr[0])
            if hh:
                rows=SH.gate(Ctx(c.root,c.project,rec[hh[0]][0],m=m,id=hh[0]));need(rows and all(x['verdict']=='PASS' for x in rows),'current canonical source history replay failed');history=read(hh[0]);known['series-research-continuity']=pin(rec,hh[0])
            _,chapter_request=source_text.source_text(rec[raw[0]][0].read_bytes(),'chapter-package')
        roster=D.compile(S,R,P,profile,known,research=research,history=history,chapter_request=chapter_request)
    from studio import production_contract as PC
    need(profile['rates']==PC.rates_of(c.project),'profile delivery rates differ from actual project')
    return dict(format=RULES,profile=pin(rec,a[0]),source_event=m.d['source']['event'],roster=roster,production_blocking=True)
def declared_scope(project,o,s,g,rec):
    need(RO.matches(o,declaration(o['id'])),'wrong exact department roster declaration')
    hits=[a for a in project['stages'] if a.get('makes')==[o] and a.get('run')==['{py}',WORKER,MODE]]
    need(len(hits)==1 and hits[0].get('diagnostic') is True and set(hits[0]['inputs'])=={i for i in s if rec[i][1]['kind']!='code'} and set(hits[0].get('guard_inputs',[]))=={i for i in g if rec[i][1]['kind']!='code'},'exact draft independent department scope required')
def stage_metadata(m,root,project,selected,guards,output,declared,*,mode=MODE,diagnostic=True,code_only=True):
    need(mode==MODE and diagnostic is True and type(code_only) is bool,'department roster is exact draft only')
    if code_only:need(output is None,'code-only no output');return dict(mode=mode,authority='CODE_ONLY_NO_OUTPUT')
    need(m.source_ok(),'current owner source authorization required before department planning')
    folder=CW.attempt_folder(m,output);live,c,rec=TREE.selected_tree(m,root,project,selected,guards);declared_scope(project,declared,selected,guards,rec)
    d=derive(live,c,rec,selected,guards);b=W.canon(d)+b'\n'
    def fresh():
        n,ct,re=TREE.selected_tree(live,root,project,selected,guards);need(re==rec and derive(n,ct,re,selected,guards)==d,'current source or canonical department scope changed')
    fresh();W.atomic_output(folder,{declared['path']:b});f=folder/declared['path']
    try:fresh();need(f.read_bytes()==b,'staged department metadata changed')
    except Exception:
        if f.is_file() and not f.is_symlink() and f.read_bytes()==b:f.unlink()
        raise
    return dict(mode=mode,diagnostic=True,output={**declared,'sha256':W.sha(b)},production_release=False)
def gate(c):
    a=c.m.d['artifacts'][c.id]
    def row(rule,v,msg):
        return dict(rule=rule,verdict=v,entity=c.id,shot='all',unit='artifact',units=[c.id] if v=='PASS' else [],missing_units=[] if v=='PASS' else [c.id],observed=str(msg)[:300],expected='exact current independent source, plan and canonical department role proof; no release authority',evidence=dict(kind='declared' if v=='NEEDS REVIEW' else 'measured',source='registered source/reader, scoped plan and canonical production contract replay',checker=WORKER,checker_version=RULES,artifact=c.id,version=a['version'],fingerprint=a['fp'],sha256=a['sha256']))
    try:
        need(a['kind']==KIND and a['draft'] is True,'department work roster must remain draft')
        m=Manifest(c.m.path,project=c.m.project,trust=c.m.trust);need(m.source_ok(),'current source authorization required');rec=PC.exact(m,c,c.id);need(rec[c.id][1]==a,'stale department metadata')
        s=PC.selected(a);g=PC.guarded(a);declared_scope(c.project,declaration(c.id),s,g,rec);d=derive(m,c,rec,s,g);need(c.file.read_bytes()==W.canon(d)+b'\n','registered department roster replay differs')
        need(PC.exact(Manifest(m.path,project=m.project,trust=m.trust),c,c.id)==rec,'registered source/department ancestry changed')
        return [row('DWR-01','PASS','exact current source/plan and canonical department role expansion'),row('DWR-02','NEEDS REVIEW','actual typed stage bindings, source/design/visual/audio approvals and Desk resources independently owed')]
    except (Exception,SystemExit) as e:return [row('DWR-01','FAIL',e)]
REGISTRY=[dict(id=i,family='canonical-department-work',department='planning',purpose=p,applies_to=['studio'],inputs=['story-source','story-reading','plan-2',CR.KIND,KIND],unit='artifact',tolerance='exact canonical role roster, source cast/locations/props/actions/shots and requested delivery clock',tolerance_source='current immutable source/reader, plan and production contract',severity='blocking',checker=WORKER+':gate',controls=['department_work_roster:test_registered_source_plan_roster','department_turn_conditional:test_two_unrelated_complete_nonturn_native_profiles','department_seat_conditional:test_two_unrelated_nonseat_sources'],faults=['department_work_roster:test_registered_source_plan_roster','department_work_roster:test_scope_and_profiles','department_turn_conditional:test_real_numeric_target_turn_and_exact_stage','department_seat_conditional:test_actual_two_source_seat_stages_and_missing_wrong_chair']) for i,p in [('DWR-01','exact source-derived department work orders'),('DWR-02','no inferred stage output, schedule, budget or production authority')]]
