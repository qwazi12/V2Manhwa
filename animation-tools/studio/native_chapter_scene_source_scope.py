"""Exact source-local canonical chapter alias reconciliation.

Legacy story ledger names raw panel short IDs, while the verified independent
chapter reader names original source units. This adapter only recognizes the
one proven zero-unread alias defect during exact source-only retry/replay.
No coverage waiver, no absent reading bootstrap, no visual/film approval.
"""
from plan import chapter_scene_record as SR,chapter_native_record as NR
from series import chapter_coverage_record as COV,source_text,chapter_scene_asset_source as CAS
from motion import worker as W
from finish import production_cels as PC
from series.core import short,long
MODES={SR.REPLAY,'series-research','normalize-source','normalize-reading',CAS.SOURCE,CAS.WORK}
LATER={'bake','motion','rendered','video','film','soundtrack','raw-video','audio-master','production-optical-visual-video','native-raster'}

def need(ok,why):
    if not ok:raise ValueError(why)
def aliases(q,source,reading,raw_manifest,coverage):
    """Exact current metadata relation, not an independent gate by itself."""
    from studio import obligations as O
    ctx=q['chapter_context'];panels=ctx['ordered_panels'];rows=coverage['coverage']['rows'];old=raw_manifest['panels'];units=source['units']
    need(raw_manifest['manifest_sha256']==ctx['manifest_sha256'] and raw_manifest['series_id']==ctx['series_id'] and str(raw_manifest['chapter'])==str(ctx['chapter']) and [p['id'] for p in old]==panels and [p['short'] for p in old]==[short(i) for i in panels],'foreign raw chapter panel alias identity')
    need(len(set(panels))==len(panels) and [r['unit'] for r in rows]==panels and all(r['status']=='covered' and r['authorization']=='authorized' and r['detail'] and all(a.startswith('shot:') for a in r['detail']) for r in rows),'missing, omitted, unauthorized or unmapped current chapter panel; alias not deferrable')
    need(coverage['request_sha256']==q['request_sha256'] and not reading['unresolved'] and reading['source_sha256']==source['sha256'] and reading['recorded_as']=='live' and reading['review'],'current independently reviewed chapter reading required')
    need(not source.get('excluded') and not coverage['downstream']['omitted'],'omissions require separate canonical source coverage adjudication')
    cross={p['short']:dict(panel=p['id'],reader_units=[v['id'] for v in coverage['downstream']['reader_units'] if v['panel']==p['id']],shots=[v.partition(':')[2] for v in r['detail']]) for p,r in zip(old,rows)}
    need(all(long(k)==v['panel'] and v['reader_units'] and v['shots'] for k,v in cross.items()),'missing or ambiguous canonical panel-to-reader/shot crosswalk')
    expected=[dict(id=x['unit'],panel=x['panel']) for x in ctx['reader_unit_map']]
    actual=[{k:x[k] for k in ('id','panel')} for x in coverage['downstream']['reader_units']]
    need(expected==actual and set(u['id'] for u in units)=={x['id'] for x in actual} and len(actual)==len({x['id'] for x in actual}),'reader unit cohort not exact current canonical panel map')
    # Verify the complete actual legacy silent set, not only a truncated
    # printed prefix which could conceal a genuine unread source unit.
    told=set(cross)|{u['id'] for u in units};need(len(told)==len(cross)+len(units),'legacy short/source unit identity collision')
    silent=told-{str(u) for u in O.units_in({k:v for k,v in reading.items() if k!='account'})}
    need(silent==set(cross),'legacy missing reader units are not exactly the canonical short-panel aliases')
    return cross

def exact_problem(p,cross):
    detail='0 piece(s) of the story were not understood; nothing at all was read out of '+', '.join(sorted(cross)[:6])
    return p.get('code')=='STORY NOT READ' and p.get('about')=='story' and p.get('role')=='story' and p.get('detail')==detail[:300]

def scope(m,project,root,pack,problems,construction,inputs,direct_inputs,direct_guards,far):
    """Current exact prior source replay only; all failures remain raw."""
    from studio import run as RUN,lineage
    from gateset import Ctx
    from studio import source_normalization as SN
    from series import chapter_source_record as CSR,research_record as RR
    if inputs is None or construction not in MODES or direct_inputs is None or direct_guards is None:return None
    if not any(p.get('code')=='STORY NOT READ' and p.get('role')=='story' and str(p.get('detail','')).startswith('0 piece(s) of the story were not understood;') for p in problems):return None
    try:
        A=m.d['artifacts'];need(m.source_ok() and not ({A[i]['kind'] for i in A}&LATER),'source-only exact authorized chapter replay required')
        need(len(set(direct_inputs))==len(direct_inputs) and len(set(direct_guards))==len(direct_guards) and not set(direct_inputs)&set(direct_guards),'duplicate or ambiguous current constructor scope')
        semantic=lambda xs:{i for i in xs if A[i]['kind']!='code'}
        di=semantic(direct_inputs);dg=semantic(direct_guards)
        stages=[st for st in project['stages'] if RUN.coordinator_mode(st)==construction and not st.get('diagnostic') and set(st.get('inputs',[]))==di and set(st.get('guard_inputs',[]))==dg]
        need(len(stages)==1,'not exact selected current canonical source constructor');current=stages[0]
        # Opt-in graph has a producer-derived four-role semantic source,
        # explicit canonical assembly and coverage, and exact seven-role
        # source-keyed natural schedule. The legacy raw plan route cannot use it.
        def producer(mode,kind,draft,count):
            st=[s for s in project['stages'] if RUN.coordinator_mode(s)==mode and s.get('diagnostic',False) is draft and len(s.get('inputs',[]))==count and len(s.get('makes',[]))==1 and s['makes'][0]['kind']==kind]
            need(len(st)==1,'missing exact opted-in canonical source scene producer '+mode)
            st=st[0];i=st['makes'][0]['id'];a=A[i];need(a['kind']==kind and a['draft'] is draft and set(st['inputs'])==semantic(PC.selected(a)) and set(st.get('guard_inputs',[]))==semantic(PC.guarded(a)) and lineage.proven(m,i,st) and W.sha(m.file(i).read_bytes())==a['sha256'],'missing stale or substituted registered source scene producer '+mode)
            return st,i
        ps,pi=producer(SR.SOURCE,SR.SOURCE,True,4);cs,ci=producer(SR.KIND,SR.KIND,True,3);vs,vi=producer(COV.KIND,COV.KIND,True,5);ns,ni=producer(NR.SCHEDULE,NR.SCHEDULE,True,7)
        ss=SR.classify(m,ps['inputs']);need(set(ss)=={'package','chapter-source-record','story-source','story-reading'},'exact original chapter source scope mismatch')
        pkg,cr,si,ri=(ss[k] for k in ('package','chapter-source-record','story-source','story-reading'))
        need(set(cs['inputs'])=={pkg,cr,pi} and {pkg,cr,pi,ci}<=set(vs['inputs']),'foreign canonical chapter assembly/coverage scope')
        rr=next(i for i in vs['inputs'] if A[i]['kind']==RR.KIND);need(set(vs['inputs'])=={pkg,cr,pi,ci,rr} and set(ns['inputs'])=={pkg,pi,vi,cr,si,ri,rr},'wrong exact independently covered source-local natural schedule')
        # Current selected constructor is bound to this same chapter, not a
        # future or unrelated producer with equal legacy panel ordinal.
        if construction==SR.REPLAY:need(current['makes'][0]['id']==cr and set(current['inputs'])==semantic(PC.selected(A[cr])) and pkg in di,'foreign current chapter replay constructor')
        elif construction=='series-research':need(current['makes'][0]['id']==rr and di=={pkg,cr},'foreign current series research constructor')
        elif construction=='normalize-source':need(current['makes'][0]['id']==si and di=={pkg,cr},'foreign current normalized chapter source constructor')
        elif construction=='normalize-reading':need(current['makes'][0]['id']==ri and {pkg,si}<=di and di==semantic(PC.selected(A[ri])),'foreign current normalized chapter reader constructor')
        elif construction==CAS.SOURCE:need(di=={pkg,cr,rr,si,ri},'foreign canonical chapter asset source')
        else:
            need(len(di)==1,'foreign exact canonical chapter source asset work')
            source_id=next(iter(di));need(A[source_id]['kind']==CAS.SOURCE and {pkg,cr,rr,si,ri}==semantic(PC.selected(A[source_id])),'foreign exact current chapter asset authority')
        need((di|dg)<=set(far),'selected constructor outside exact local source ancestor scope')
        # Independently replay actual current approved permission, source
        # semantics and catalog coverage. Draft assembly/schedule retain all
        # independent metric, visual, narrative and release holds.
        for i,fn in ((cr,CSR.gate),(rr,RR.gate),(si,SN.source_gate),(ri,SN.reading_gate)):
            need(A[i]['draft'] is False,'current independent source/reader/replay authority must be non-draft')
            fs=fn(Ctx(root,project,m.file(i),m=m,id=i));need(fs and all(r['verdict']=='PASS' for r in fs),'actual current source/read/research gate held')
        c=COV.selected(m,root,project,vs['inputs']);NR.exact(m,vi,c)
        need(not any(r['verdict']=='FAIL' for r in c['coverage']['findings']+c['semantic_findings']),'actual canonical source coverage failure')
        NR.schedule_record(m,root,project,ni)
        _,q=source_text.source_text(m.file(pkg).read_bytes(),'chapter-package')
        S=NR.read(m,si);R=NR.read(m,ri)
        for d,fmt in ((S,'story-source-1'),(R,'reading-1')):
            need([x for x in pack['story'] if x.get('format')==fmt]==[d],'missing foreign or duplicate registered normalized source in old ledger')
        raw=[x for x in pack['story'] if x.get('format')=='series-chapter-manifest-1'];need(len(raw)==1,'missing or ambiguous exact raw chapter manifest')
        # Bind the manifest itself to actual current original registered source
        # bytes, in addition to matching its internal chapter hash.
        original=[i for i in PC.selected(A[cr]) if A[i]['kind']=='data' and m.file(i).suffix=='.json' and aformat(m,i)=='series-chapter-manifest-1']
        need(len(original)==1 and NR.read(m,original[0])==raw[0],'foreign exact original registered manifest bytes')
        cross=aliases(q,S,R,raw[0],c);p=[x for x in problems if exact_problem(x,cross)];need(len(p)==1,'actual legacy alias row not uniquely exact')
        return dict(authority='CURRENT_SOURCE_LOCAL_CHAPTER_ALIAS_ONLY_NOT_FILM_COVERAGE',construction=construction,stage=current['id'],source=PC.pin(A[pkg]),source_record=PC.pin(A[cr]),source_reading=PC.pin(A[ri]),coverage=PC.pin(A[vi]),schedule=PC.pin(A[ni]),panel_aliases=cross,raw_problem=p[0],legacy_row_retained=True)
    except (Exception,SystemExit) as ex:return dict(authority='CHAPTER_LOCAL_SOURCE_ALIAS_NOT_APPLIED',construction=construction,reason=str(ex)[:300],legacy_row_retained=True)

def aformat(m,i):
    try:return W.exact_json(m.file(i).read_bytes(),'current registered source root').get('format')
    except (ValueError,TypeError,AttributeError):return None
