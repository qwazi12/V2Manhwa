"""Exact, source-only crowd resolution work requirements (no visual/model access).
Works before a complete plan or even a reading exists. A work order requests
independent evidence; it does not create a person, infer a crowd count, count
hidden people, approve a reading, or grant permission to contact a provider.
"""
import argparse,copy,hashlib,json,re
from pathlib import Path
try:from . import schema as X,story,readings as RD,source_population as POP
except ImportError:import schema as X,story,readings as RD,source_population as POP
FORMAT='source-population-work-order-1'
class Refused(ValueError):pass

def need(ok,why):
    if not ok:raise Refused(why)
def digest(raw):return hashlib.sha256(raw).hexdigest()
def canon(d):return json.dumps(d,sort_keys=True,separators=(',',':'),ensure_ascii=False,allow_nan=False).encode()+b'\n'
def parse(raw,label):
    need(type(raw) is bytes and bool(raw),label+' exact bytes required')
    def pairs(rows):
        d={}
        for k,v in rows:need(k not in d,label+' duplicate field '+k);d[k]=v
        return d
    try:return json.loads(raw.decode('utf-8'),object_pairs_hook=pairs,parse_constant=lambda z:(_ for _ in ()).throw(Refused(label+' nonfinite constant')))
    except (ValueError,UnicodeError,RecursionError) as e:raise Refused(label+' malformed JSON: '+str(e)) from e

def source_record(raw):
    s=parse(raw,'source');need(isinstance(s,dict) and s.get('format')=='story-source-1' and s.get('kind') in ('text','chapter'),'exact source type')
    U=s.get('units');need(isinstance(U,list) and bool(U) and s.get('sha256')==X.sha(U),'source unit seal differs')
    ids=[];end=0
    for u in U:
        need(isinstance(u,dict) and isinstance(u.get('id'),str) and u['id'] and isinstance(u.get('text'),str) and u['text'],'malformed source unit');ids.append(u['id'])
        if s['kind']=='text':
            a=u.get('at');need(type(a) is list and len(a)==2 and all(type(x) is int for x in a) and end<=a[0]<a[1] and a[1]-a[0]==len(u['text']),'malformed/reordered source offsets');end=a[1]
        else:
            need(u.get('kind') in ('panel','carried'),'unknown chapter unit scope')
            if u['kind']=='panel' and u.get('record_sha256') is not None:need(re.fullmatch('[0-9a-f]{64}',u['record_sha256'] or ''),'malformed panel analysis pin')
    need(len(ids)==len(set(ids)),'duplicate source unit identity')
    return s

def anchor(u,span,ctx):
    a,b=span;need(type(a) is int and type(b) is int and 0<=a<b<=len(u['text']),'bad population work source span')
    r=dict(unit=u['id'],span=[a,b],quote=u['text'][a:b],unit_sha256=X.sha(u),canonical_panel=None,source_evidence=[])
    if u.get('at') is not None:r['document_span']=[u['at'][0]+a,u['at'][0]+b]
    else:r['document_span']=None
    if ctx is not None:
        m=next(x for x in ctx['reader_unit_map'] if x['unit']==u['id']);p=next(x for x in ctx['panels'] if x['panel']==m['panel']);lo,hi=r['document_span']
        hits=[q for q in p['spans'] if q['at'][0]<=lo<hi<=q['at'][1]];need(hits and len({(tuple(h['at']),h['text']) for h in hits})==1,'population source span not bound to exact canonical panel evidence')
        need(all(re.fullmatch('[0-9a-f]{64}',h.get('record_sha256') or '') for h in hits),'canonical panel claim missing exact record hash');r['canonical_panel']=dict(series_id=ctx['series_id'],chapter=ctx['chapter'],panel=p['panel'],crop_sha256=p['crop_sha256'],description_record_sha256=p['description_record_sha256'],analysis_sha256=p['analysis_sha256'],context_sha256=ctx['context_sha256'])
        r['source_evidence']=[dict(field=h['field'],span=h['at'],source_kind=h['source_kind'],record_sha256=h['record_sha256'],claim_sha256=X.sha(h),panel_sha256=X.sha(p)) for h in hits]
    elif u.get('kind') in ('panel','carried'):
        r['canonical_panel']=dict(panel=u['id'],analysis_sha256=u.get('record_sha256'),authority='LEGACY_PANEL_RECORD_POINTER_ONLY')
    return r

def candidates(s):
    """Bounded noun-phrase fallback for omitted crowd entities. This is a
    candidate work request, not independent source understanding. No bare
    ambiguous singular noun, names, quoted speech interpretation or count.
    """
    for u in s['units']:
        if u.get('role')=='credits':continue
        text=u['text'];T=story.tokens(text)
        for i,t in enumerate(T):
            if t.k!='w':continue
            h=t.l;n=X.stem(h);collective=n in POP.GROUPS;plural=h!=n and n in story.PEOPLE
            if not collective and not plural:continue
            # Only a determiner or a bounded lexical plural quantity directly
            # preceding the head, optionally known descriptive adjectives.
            j=i-1
            while j>=0 and i-j<=3 and T[j].k=='w' and T[j].l in story.ADJ:j-=1
            if j<0 or T[j].k!='w':continue
            pre=T[j].l
            if pre in POP.NUM or pre.isdigit():
                if n not in POP.GROUPS-{'people'}:continue # existing quantitative roster owns these
            elif pre not in ('a','an','the','some','many','several','these','those'):continue
            if plural and pre in ('a','an') and not collective:continue
            if any(not text[T[k].e:T[k+1].s].isspace() for k in range(j,i)):continue
            yield u,[T[j].s,t.e]
        # Legacy panel labels may be a bare "crowd" with no determiner.
        for f in u.get('figures',[]):
            name=f.get('who');at=f.get('at')
            if not isinstance(name,str) or not name or type(at) is not int:continue
            span=[at,at+len(name)]
            need(text[slice(*span)]==name,'legacy panel figure quote differs')
            c=POP.classify(text,span,name,X.stem,story.PEOPLE)
            if c and c['kind']!='SINGLE_ACTOR_MENTION':yield u,c['span']

def panel_figure_candidates(s,ctx):
    if ctx is None:return
    U={u['id']:u for u in s['units']}
    for p in ctx['panels']:
        if p['credit_only']:continue
        for f in p['figures']:
            name=f.get('label');i=f.get('index')
            if not isinstance(name,str) or not name or type(i) is not int:continue
            field=f'characters[{i}].who + action_now';hits=[q for q in p['spans'] if q['field']==field]
            if len(hits)!=1:continue # absent textual observation remains upstream context hold
            h=hits[0];need(h['text'].startswith(name+': '),'canonical figure label span not exact')
            lo=h['at'][0];hi=lo+len(name);m=[q for q in ctx['reader_unit_map'] if q['panel']==p['panel'] and q['at'][0]<=lo<hi<=q['at'][1]]
            need(len(m)==1,'canonical figure label not bound to reader unit');u=U[m[0]['unit']];span=[lo-u['at'][0],hi-u['at'][0]]
            c=POP.classify(u['text'],span,name,X.stem,story.PEOPLE)
            if c and c['kind']!='SINGLE_ACTOR_MENTION':yield u,c['span']

def requirements(*,expected,has_panel,action_only,voice):
    rows=[]
    def add(k,asks,authority):rows.append(dict(kind=k,evidence_fields=asks,required_authority=authority,required=k!='optional_authored_population',status='OPEN'))
    if not action_only:
        if expected is None:
            add('population_count', ['exact source span or independently observed visible-member roster','minimum visible count if count is incomplete','occluded/unknown members and count limitations','explicit exact total only if independently established'], 'INDEPENDENT_SOURCE_INTERPRETATION; UNKNOWN TOTAL REMAINS HELD')
            if has_panel:add('panel_member_observation',['current canonical panel/crop and record hashes','per-member visible regions or traceable annotation IDs','occlusion/partial-body uncertainty and observer identity','do not claim total hidden people from visible count'],'INDEPENDENT_AUTHORIZED_VISUAL_SOURCE_REVIEW, NOT THIS TOOL')
            add('optional_authored_population',['explicit selected count and reason only if original source does not settle it','owner-authorized adaptation decision separately identified as authored','scope to exact source/panel/cut; no canonical source fact inferred'],'SEPARATE OWNER APPROVAL REQUIRED; NOT AN AUTOMATIC RESOLUTION')
        else:add('population_cardinality_reconcile',['exact stated number and noun span','one distinct anonymous member ID per stated slot','resolve missing/duplicated/clipped entity evidence, no added count'],'INDEPENDENT_SOURCE_READERS AND EXACT CURRENT SOURCE REVIEW')
        add('individual_membership',['distinct source-local member IDs or explicit unresolved identities','exact introducing/referring spans and evidence for each identity','same/different member across panels/cuts only where proven','no invented personal names or pooled actor proxy'],'INDEPENDENT SOURCE/IDENTITY REVIEW')
    add('member_action_scope',['exact per-member action/event or explicit unknown member activity','individual presence/absence and response/order evidence','shared group predicate distinguished from individual physical pose; no copied action timing'],'INDEPENDENT READERS AND SOURCE-SEMANTIC REVIEW')
    add('individual_performance_scope',['individual body/pose, gaze, attention and movement obligations for each authorized member','independent identity/rig/art and physical visibility across cuts','distinct responses or source-supported intended group synchrony with separate review'],'DOWNSTREAM INDEPENDENT NATIVE AND VISUAL REVIEW; NOT PROVIDED HERE')
    if voice:add('collective_voice_disposition',['exact speech words/event and individual speakers or authorized chorus scope','independently reviewed narration/diegetic treatment','separate native body/lip/audio timing evidence; no duplicated single voice'],'INDEPENDENT SOURCE AND AUDIO/PERFORMANCE REVIEW')
    return rows

def derive(source_raw,reading_raw=None,chapter_request_raw=None):
    s=source_record(source_raw);U={u['id']:u for u in s['units']};r=None;ctx=None
    if reading_raw is not None:
        r=parse(reading_raw,'reading');need(isinstance(r,dict) and r.get('source_sha256')==s['sha256'] and not story.check_reading(r,s),'reading is not exact current structurally valid source reading')
    if chapter_request_raw is not None:
        req=parse(chapter_request_raw,'chapter request');need(s['kind']=='text' and isinstance(req.get('text'),str) and story.text_source(req['text'])['units']==s['units'],'foreign chapter request source units')
        ctx=RD.chapter_contract(req,req['text'])
    actors=[a for a in (r or {}).get('entities',[]) if a['kind']=='character'];events=(r or {}).get('events',[])
    population,_=POP.roster(s,actors,X.stem,known_people=story.PEOPLE);actions,_=POP.group_actions(s,population,events,X.VERB_FORMS)
    open_scope={};known=[]
    def scope(u,span):
        key=(u['id'],*span)
        return open_scope.setdefault(key,dict(anchor=anchor(u,span,ctx),expected_count=None,reader_candidates=[],reader_candidate_counts=[],reasons=[],action_rows=[],population_kind='CANDIDATE_UNQUANTIFIED_MENTION',count_authority='NOT_ESTABLISHED'))
    for g in population:
        if g['status']=='EXACT_SOURCE_MEMBER_ROSTER':
            if g['kind']=='EXACT_QUANTIFIED_MEMBERS':known.append(dict(anchor=anchor(U[g['unit']],g['span'],ctx),expected_count=g['expected'],member_ids=g['members'],authority='EXACT_TEXTUAL_MEMBER_SLOTS_ONLY',individual_native_approved=False))
            continue
        q=scope(U[g['unit']],g['span']);q.update(expected_count=g['expected'],reader_candidates=list(g['members']),reader_candidate_counts=list(g['counts']),population_kind=g['kind'],count_authority='SOURCE_NUMBER_NOT_MEMBER_PROOF' if g['expected'] is not None else 'NOT_ESTABLISHED');q['reasons'].append(g['why'])
    for g in actions:
        if g['status']!='HOLD':continue
        q=scope(U[g['unit']],g['population_span']);q['action_rows'].append(copy.deepcopy(g));q['reasons'].append(g['why'])
        base=next((v for v in population if v['unit']==g['unit'] and v['span']==g['population_span']),None)
        if base:q.update(expected_count=base['expected'],reader_candidates=list(base['members']),reader_candidate_counts=list(base['counts']),population_kind=base['kind'],count_authority='SOURCE_NUMBER_NOT_MEMBER_PROOF' if base['expected'] is not None else 'NOT_ESTABLISHED')
    for u,span in [*candidates(s),*panel_figure_candidates(s,ctx)]:
        if any(k['anchor']['unit']==u['id'] and k['anchor']['span']==span for k in known):continue
        q=scope(u,span)
        if not q['reasons']:q['reasons'].append('unquantified collective or uncertain member mention requires independent source resolution; no assumed group identity or actor count')
    jobs=[];pins=dict(source_sha256=digest(source_raw),reading_sha256=digest(reading_raw) if reading_raw is not None else None,chapter_request_sha256=digest(chapter_request_raw) if chapter_request_raw is not None else None)
    for key,q in sorted(open_scope.items(),key=lambda item:(list(U).index(item[0][0]),*item[0][1:])):
        action_only=bool(q['action_rows']) and q['expected_count'] is not None and len(q['reader_candidates'])==q['expected_count'] and q['population_kind']=='EXACT_QUANTIFIED_MEMBERS' and all(x['why'] in q['reasons'] for x in q['action_rows']) and len(q['reasons'])==len(q['action_rows'])
        voice=any('collective speech' in why for why in q['reasons'])
        jobs.append(dict(id='population-'+digest(canon(dict(inputs=pins,anchor=q['anchor'])))[:20],**q,requirements=requirements(expected=q['expected_count'],has_panel=q['anchor']['canonical_panel'] is not None,action_only=action_only,voice=voice),status='HOLD',job_is_source_mention_not_distinct_population=True,person_count_authorized=False,source_or_visual_approval=False,provider_authorized=False))
    return dict(format=FORMAT,inputs=pins,source_semantic_sha256=s['sha256'],source_kind='canonical-chapter-context' if ctx is not None else s['kind'],source_reading_present=r is not None,authority='SOURCE_ONLY_POPULATION_EVIDENCE_REQUESTS_NOT_APPROVAL',status='HOLD' if jobs else 'NO_BOUNDED_POPULATION_HOLD_FOUND',known_textual_rosters=known,jobs=jobs,production_eligible=False,model_provider_authorized=False,visual_source_reviewed=False,limitations=['bounded lexical candidates and existing source relation roster only; not full source comprehension','one job is one unresolved source mention, not an invented distinct population or member count','source reader review and independently authorized current panel evidence remain required'])

def from_source_artifacts(original_raw,normalized_raw,comparison_raw=None):
    """Adapter for current ordinary source/reader artifacts. Caller must
    verify actual registration/permission and comparison replay independently.
    The exact original+normalized bytes and optional comparison are retained.
    Works with a blocked source reading comparison, not an approved plan.
    """
    from series.source_text import source_text
    need(type(original_raw) is bytes and bool(original_raw),'exact original source bytes required')
    try:obj=parse(original_raw,'original source')
    except Refused:
        need(b'chapter-reader-package-1' not in original_raw or not original_raw.lstrip().startswith(b'{'),'malformed declared chapter source package')
        obj=None
    mode='chapter-package' if isinstance(obj,dict) and obj.get('format')=='chapter-reader-package-1' else 'typed-text'
    text,request=source_text(original_raw,mode);s=source_record(normalized_raw)
    need(s==story.text_source(text,'typed story'),'normalized source differs from exact original source')
    reading=None
    if comparison_raw is not None:
        c=parse(comparison_raw,'reader comparison');need(isinstance(c,dict) and c.get('format')=='readings-compared-1' and c.get('source_sha256')==digest(text.encode('utf-8')) and isinstance(c.get('reading'),dict),'foreign reader comparison artifact')
        need((request is None and not any(k in c for k in ('request_sha256','chapter_context_sha256'))) or (request is not None and c.get('request_sha256')==request['request_sha256'] and c.get('chapter_context_sha256')==request['chapter_context']['context_sha256']),'reader comparison chapter scope differs')
        reading=canon(c['reading'])
    d=derive(normalized_raw,reading,canon(request) if request is not None else None)
    d['ordinary_source_inputs']=dict(original_sha256=digest(original_raw),normalized_sha256=digest(normalized_raw),comparison_sha256=digest(comparison_raw) if comparison_raw is not None else None,authority='EXACT_INPUT_BYTES_ONLY_CALLER_MUST_VERIFY_CURRENT_REGISTERED_SCOPE')
    # A changed raw source or comparison byte receipt cannot reuse a work ID.
    for j in d['jobs']:j['id']='population-'+digest(canon(dict(inputs=d['ordinary_source_inputs'],source=j['anchor'])))[:20]
    return d

def verify_artifacts(original_raw,normalized_raw,comparison_raw,output_raw):
    need(type(output_raw) is bytes and canon(from_source_artifacts(original_raw,normalized_raw,comparison_raw))==output_raw,'ordinary source population work order differs from exact replay');return True

def verify(source_raw,reading_raw,chapter_request_raw,output_raw):
    need(type(output_raw) is bytes and canon(derive(source_raw,reading_raw,chapter_request_raw))==output_raw,'population work order differs from exact independent source replay');return True

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--source',required=True,type=Path);p.add_argument('--reading',type=Path);p.add_argument('--chapter-request',type=Path);p.add_argument('--output',type=Path);a=p.parse_args()
    raw=canon(derive(a.source.read_bytes(),a.reading.read_bytes() if a.reading else None,a.chapter_request.read_bytes() if a.chapter_request else None))
    if a.output:a.output.write_bytes(raw)
    else:print(raw.decode(),end='')
if __name__=='__main__':main()
