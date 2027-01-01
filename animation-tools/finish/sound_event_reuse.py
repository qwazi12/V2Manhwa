"""Independent source/native contact identity and local library reuse work.
Metadata only: no audio file reads/hashes, copies, approval transfer, cue
scheduling, source permission, listening, or production authority.
"""
from pathlib import Path
from finish import sound_editorial as E,sound_assets as A,reviewed_sound as RS,sound_master as SM
from world import record_worker as REC
from studio.manifest import Manifest,record_fingerprint,dependency_refs
RULES='sound-event-reuse-work-1';ARCHIVE='sound-library-event-archive-1'
def need(ok,msg):
    if not ok:raise ValueError(msg)
def sha(o):return SM.sha(SM.enc(o))
def unique(rows,key):
    q={x[key]:x for x in rows};need(len(q)==len(rows),'duplicate source/native/library identity');return q
def exact_ref(r):
    need(type(r) is dict and set(r)=={'id','version','fp','sha256'} and isinstance(r['id'],str) and r['id'] and type(r['version']) is int and r['version']>0 and all(isinstance(r[k],str) and len(r[k])==64 and all(c in '0123456789abcdef' for c in r[k]) for k in ('fp','sha256')),'invalid exact registered metadata pin')
    return r

def metadata_closure(m,ids):
    """Only registered record metadata, NOT source file verification.
    Deliberately never call source_ok/security_closure/asset catalog on an
    archived sound input: they hash or open audio bytes."""
    A0=m.d['artifacts'];seen={};active=set()
    def visit(i):
        need(i not in active and i in A0,'missing or cyclic exact archive record')
        if i in seen:return
        a=A0[i];need(a['id']==i and record_fingerprint(a)==a['fp'],'altered registered metadata fingerprint')
        active.add(i)
        for r in dependency_refs(a):
            k=r['id'];need(k in A0 and all(A0[k][z]==r[z] for z in ('version','fp','sha256')),'stale registered metadata reference '+k);visit(k)
        active.remove(i);seen[i]=a
    for i in ids:visit(i)
    need(Manifest(m.path,project=m.project,trust=m.trust).d==m.d,'registered metadata changed')
    return seen

def native_snapshot(m,refs):
    """Explicit exact native JSON parents only. No local audio or voice archive
    sources are selected/read by this code-only index."""
    out={}
    allowed={k for ks,_ in E.ROLES.values() for k in ks}|{'skeleton','air-spec','air-tracks'}
    for i,p in refs.items():
        a=m.d['artifacts'][i];need(a['kind'] in allowed and not a.get('draft') and a['kind']==p['kind'] and all(a[k]==p[k] for k in ('version','fp','sha256')),'foreign/stale selected native metadata')
        path=m.file(i).resolve();need(path.suffix=='.json','native source roles must be actual metadata JSON')
        out[i]=dict(path=str(path),kind=a['kind'],version=a['version'],fingerprint=a['fp'],sha256=a['sha256'],parents=a['parents'],draws=a.get('draws'),draft=a.get('draft',False))
    return out

def index(snapshot):
    # Reject audio-bearing inputs rather than silently ignoring a selected
    # source, and do not accept prior cue IDs as stable causal identities.
    allowed={k for ks,_ in E.ROLES.values() for k in ks}|{'skeleton','air-spec','air-tracks'}
    need(all(a['kind'] in allowed and Path(a['path']).suffix=='.json' for a in snapshot.values()),'only explicit native metadata; audio reads prohibited')
    ed=E.selected(snapshot);need(set(ed['parents'])==set(snapshot),'unexpected exact native metadata parent')
    motion=REC.pick(snapshot,('motion',),('motion-3',))[1];shots=REC.pick(snapshot,('shot-plan',),('shots-1',))[1]
    source=REC.pick(snapshot,('story-source','data'),('story-source-1',))[1]
    C=E.SP.XS.Motion(motion).clock;N=ed['samples_per_channel'];need(N==E.SW.at(C.duration),'wrong exact native sample clock')
    contacts=unique(motion.get('contacts',[]),'id');surfaces=unique(motion.get('surfaces',[]),'id');events=unique(ed['source_events'],'id');units=unique(source['units'],'id')
    edition=sha({k:ed['source_binding'][k] for k in ('registered_source_sha256','plan_source_sha256','same_units_sha256')});group={};source_keys={};incomplete=set()
    for i,e in events.items():
        a=e['source'];u=units[a['unit']]
        # Original source words and edition are the stable boundary; no
        # normalized title, frame number, contact ID or scene guess.
        source_key=dict(edition=edition,unit=a['unit'],unit_text_sha256=SM.sha(u['text'].encode()),anchor=E.SSE.source_anchor(units,a['unit'],a['quote'],a['span']),actor=e['actor'],verb=e['verb'],target=e.get('target'))
        key=sha(source_key);source_keys[i]=(key,source_key);group.setdefault(key,[]).append(i)
    rows=[]
    for q in ed['cues']:
        k=q['cause'];a,b=q['samples'];need(a==E.SW.at(C.time(q['native_i'])),'shifted source/native cue onset')
        linked=[i for i,e in events.items() if q['id'] in e['candidate_cues']]
        status='HOLD_UNBOUND_OR_UNSUPPORTED_SOURCE_CONTACT';role=None;sk=None;source_context=None
        if len(linked)!=1:
            suspect=linked or [i for i,e in events.items() if q.get('actor')==e['actor'] and e['native_window'][0]<=q['native_i']<e['native_window'][1]]
            incomplete.update(source_keys[i][0] for i in suspect)
        if len(linked)==1:
            sk,source_context=source_keys[linked[0]]
            if k['type']=='contact' and q['kind'] in ('footstep','slide'):
                t=contacts[k['id']];s=surfaces.get(t['b'].get('surface'))
                need(t['i']['acquire']==k['i']==q['native_i'] and t['a'].get('actor')==q['actor']==events[linked[0]]['actor'],'wrong exact source actor or native contact onset')
                need(s is not None and s.get('object')==t['b'].get('object') and s.get('material')==q['material'],'wrong exact native receiver/material')
                role=dict(kind=q['kind'],actor=q['actor'],mode=t['mode'],part=t['a'].get('part'),patch=t['a'].get('patch'),object=t['b'].get('object'),surface=t['b'].get('surface'),material=q['material'])
                if (len(group[sk])==1 and not source_context['anchor']['ambiguous'] and source_context['anchor']['span'] is not None and events[linked[0]]['family']=='footsteps' and not events[linked[0]].get('source_acoustic_holds') and q['status']=='CANDIDATE_EXACT_CAUSE' and not q['reasons'] and not q['voice_overlap'] and q['material'] is not None and role['part'] and role['patch']):
                    status='EXACT_SOURCE_NATIVE_CONTACT_CANDIDATE'
        cut=[]
        for t in shots['shots']:
            lo,hi=[E.SW.at(C.time(i)) for i in t['i']]
            x,y=max(a,lo),min(b,hi)
            if x<y:cut.append(dict(shot=t['id'],samples=[x,y]))
        if 0<=a<b<=N:need(sum(x['samples'][1]-x['samples'][0] for x in cut)==b-a,'uncovered exact cue cut interval')
        rows.append(dict(cue=q['id'],cause=k,cue_sha256=sha(q),kind=q['kind'],actor=q.get('actor'),material=q['material'],native_i=q['native_i'],samples=[a,b],source_event_ids=linked,stable_source_event=sk,source_context=source_context,contact_role=role,shot_sample_intersections=cut,voice_overlap=q['voice_overlap'],status=status,ordinal=None))
    # Ordinal is usable only for the COMPLETE same source-event contact-role
    # sequence; missing/extra/ambiguous cues later invalidate all pairings.
    for key in group:
        r=sorted([x for x in rows if x['stable_source_event']==key],key=lambda x:(x['native_i'],x['cue']))
        collision=len({(x['native_i'],sha(x['contact_role'])) for x in r})!=len(r)
        for j,x in enumerate(r):
            if collision or len(group[key])!=1 or key in incomplete:x['status']='HOLD_AMBIGUOUS_SOURCE_CONTACT_SEQUENCE'
            x['ordinal']=j
    return dict(format=RULES,source_edition=edition,editorial_sha256=sha(ed),parents=ed['parents'],scope=ed['scope'],sample_rate=48000,samples_per_channel=N,rows=rows,authority='SOURCE_CONTACT_REUSE_INDEX_ONLY_NO_AUDIO_READ_OR_APPROVAL'),ed

def library_identity(a):
    """Exact asset/content/documentary metadata identity. Do not verify WAV
    bytes or infer broad rights from a matching filename/type."""
    for r in (a['blob'],a['rights'],a['rights_record']['proof']):exact_ref(r)
    credit=A.attribution_record(a);need(A.W.canon(a['attribution_requirement'])==A.W.canon(credit),'changed documentary attribution')
    need(a['class'] in A.CLASSES and isinstance(a['material'],str) and a['material'] and type(a['duration_samples']) is int and type(a['onset_sample']) is int and 0<=a['onset_sample']<a['duration_samples'] and a['measured_pcm'] and a['measured_pcm']['samples_per_channel']==a['duration_samples'] and not a['issues'],'unknown asset class/material/metadata')
    need(a['rights_record']['asset_sha256']==a['blob']['sha256'],'documentary rights for different bytes')
    identity=dict(blob_sha256=a['blob']['sha256'],rights_sha256=a['rights']['sha256'],proof_sha256=a['rights_record']['proof']['sha256'],rights_record_sha256=sha(a['rights_record']),class_=a['class'],material=a['material'],duration_samples=a['duration_samples'],onset_sample=a['onset_sample'],pcm_metadata=a['measured_pcm'],attribution_text=credit['text'],original_locator=a['original_locator'],supplied_by=a['supplied_by'],acquired_on=a['acquired_on'])
    return dict(library_key=sha(identity),identity=identity,prior_asset_id=a['id'],prior_blob=a['blob'],prior_rights=a['rights'],prior_proof=a['rights_record']['proof'],credit_status=credit['status'],audio_bytes_verified=False,prior_approval_transferred=False)

def archive_data(idx,ed,catalog,bindings,origin):
    """Candidate archive from exact freshly rederived native index and prior
    binding metadata. All old asset structure/rights/listening claims remain
    documentary metadata only until current source gates rerun."""
    need(idx['editorial_sha256']==sha(ed),'foreign source event index')
    b=unique(bindings,'cue');cs=unique(ed['cues'],'id');need(set(b)<=set(cs),'phantom prior asset assignment')
    assets=unique(catalog,'id');lib={};uses=[]
    for i,r in b.items():
        q=cs[i];need(r['asset'] in assets,'missing exact historical asset')
        a=assets[r['asset']];key=library_identity(a)
        expected=A.bind(dict(ed,cues=[q]),assets,[dict(cue=i,asset=a['id'],asset_offset_samples=a['onset_sample'])])[0]
        need(expected==r and r['status']=='CANDIDATE_LOCAL_BINDING' and not r['reasons'],'unsupported prior assignment cannot enter reuse library')
        # No aliases under different names for the same original bytes.
        need(all(z['identity']['blob_sha256']!=key['identity']['blob_sha256'] or z==key for z in lib.values()),'alias/changed rights for same original source bytes')
        lib[key['library_key']]=key;uses.append(dict(prior_cue=i,library_key=key['library_key'],prior_asset_samples=r['asset_samples'],prior_film_samples=r['film_samples']))
    return dict(format=ARCHIVE,origin=origin,event_index=idx,library=sorted(lib.values(),key=lambda x:x['library_key']),previous_uses=uses,authority='HISTORICAL_DOCUMENTARY_CANDIDATES_ONLY',source_permission_reverified=False,audio_bytes_verified=False,prior_approval_transferred=False,production_eligible=False)

def archive_from_reviewed(m,bid):
    """Actual prior registered reviewed-binding JSON is read; audio never
    opened. Prior human status is not independently accepted here."""
    m=Manifest(m.path,project=m.project,trust=m.trust);before=metadata_closure(m,[bid]);a=before[bid]
    need(a['kind']==RS.KIND and a.get('draft') is False and m.file(bid).suffix=='.json','exact historical reviewed binding metadata required')
    d=RS.doc(m,bid);need(d['format']==RS.FORMAT and d['authority']=='REVIEWED_LOCAL_SOURCE_EDITORIAL_BINDING_ONLY' and d['unresolved']==[],'historical binding metadata unresolved/foreign')
    ed=d['full_editorial'];refs=ed['parents'];need(set(refs)<=m._upstream(bid),'native metadata absent from prior direct content ancestry')
    idx,current=index(native_snapshot(m,refs));need(E.same(ed,current),'historical source/native ledger stale')
    catalog=unique(d['catalog'],'id');full=unique(d['full_bindings'],'cue')
    choices=[dict(cue=i,asset=r['asset'],asset_offset_samples=r['asset_samples'][0]) for i,r in full.items() if r['asset'] is not None]
    need(A.bind(ed,catalog,choices)==d['full_bindings'],'historical assignment metadata differs from exact source ledger')
    decisions=unique(d['dispositions'],'id')
    use=[r for r in full.values() if decisions['cue:'+r['cue']]['decision']=='USE_EXACT_LOCAL_CUE']
    need(use==d['bindings'],'historical active assignment differs from original reviewed disposition')
    for z in catalog.values():
        for r,k in ((z['blob'],'local-sfx-source'),(z['rights'],'data'),(z['rights_record']['proof'],'data')):
            i=r['id'];need(i in before and i in m._upstream(bid) and before[i]['kind']==k and all(before[i][j]==r[j] for j in ('version','fp','sha256')),'historical exact source/right/proof metadata missing')
        rpath=m.file(z['rights']['id']);need(rpath.suffix=='.json','documentary rights must be explicit JSON metadata')
        need(E.W.exact_json(SM.read(rpath,z['rights']['sha256'],limit=1024*1024),'prior documentary rights')==z['rights_record'],'historical documentary rights JSON differs')
    result=archive_data(idx,ed,d['catalog'],use,dict(project_scope=m.d['scope_id'],prior_binding=exact_ref({k:a[k] for k in ('id','version','fp','sha256')})))
    need(before==metadata_closure(m,[bid]),'historical metadata changed')
    return result

def candidate_roster(m,ids):
    """Registered current original asset root refs only, no byte reads.
    Explicit caller picks IDs; do not enumerate user's library."""
    m=Manifest(m.path,project=m.project,trust=m.trust);need(len(ids)==len(set(ids)),'duplicate selected current library role')
    A0=metadata_closure(m,ids);out=[]
    for i in ids:
        a=A0[i];need(a['kind'] in ('local-sfx-source','data') and not a.get('draft') and not a['parents'] and not a.get('guard_parents'),'current local candidate must be exact original root metadata')
        out.append(dict(kind=a['kind'],ref=exact_ref({k:a[k] for k in ('id','version','fp','sha256')})))
    return out

def reuse_work(current,archive,roster):
    """Old timing never copied; archive identity choices require current actual
    source permission, bytes, documentary rights, listening and assignment."""
    need(current['format']==RULES and archive['format']==ARCHIVE and archive['authority']=='HISTORICAL_DOCUMENTARY_CANDIDATES_ONLY' and archive['prior_approval_transferred'] is False and archive['audio_bytes_verified'] is False,'wrong archive metadata authority')
    prior=archive['event_index'];lib=unique(archive['library'],'library_key');uses=unique(archive['previous_uses'],'prior_cue');old=unique(prior['rows'],'cue');new=unique(current['rows'],'cue')
    need(set(uses)<=set(old) and all(x['library_key'] in lib for x in uses.values()),'phantom old library use')
    need(len({v['identity']['blob_sha256'] for v in lib.values()})==len(lib),'ambiguous historical source bytes/rights aliases')
    for k,v in lib.items():
        need(k==sha(v['identity']) and v['audio_bytes_verified'] is False and v['prior_approval_transferred'] is False,'altered archive candidate identity')
        for role,h in (('prior_blob','blob_sha256'),('prior_rights','rights_sha256'),('prior_proof','proof_sha256')):need(exact_ref(v[role])['sha256']==v['identity'][h],'altered historical library record pin')
    for i,r in uses.items():
        q=old[i];a=lib[r['library_key']]['identity'];x,y=r['prior_asset_samples']
        need(r['prior_film_samples']==q['samples'] and a['class_']==q['kind'] and a['material']==q['material'] and x==a['onset_sample'] and 0<=x<y<=a['duration_samples'] and y-x==q['samples'][1]-q['samples'][0],'foreign historical cue/asset timing metadata')
    refs={}
    for q in roster:
        need(q['kind'] in ('local-sfx-source','data'),'foreign current candidate kind');r=exact_ref(q['ref']);need(r['id'] not in refs,'duplicate current candidate ref');refs[r['id']]=q
    def matching(z):
        ident=z['identity'];result={};ambiguous=False
        for role,k,h in (('blob','local-sfx-source','blob_sha256'),('rights','data','rights_sha256'),('proof','data','proof_sha256')):
            matches=[q['ref'] for q in refs.values() if q['kind']==k and q['ref']['sha256']==ident[h]]
            if len(matches)>1:ambiguous=True
            result[role]=matches[0] if len(matches)==1 else None
        if len({r['id'] for r in result.values() if r})!=sum(r is not None for r in result.values()):ambiguous=True
        status='HOLD_AMBIGUOUS_CURRENT_METADATA_ALIAS' if ambiguous else 'HOLD_REQUIRED_DELIVERY_CREDIT' if ident['attribution_text'] is not None else 'HOLD_MISSING_EXACT_CURRENT_REGISTERED_BYTE_REFS' if not all(result.values()) else 'HOLD_CURRENT_DOCUMENTARY_PROOF_PIN_REBIND_REQUIRED' if result['proof']!=z['prior_proof'] else 'EXACT_REGISTERED_BYTE_REF_CANDIDATE_REQUIRES_CURRENT_SOURCE_GATES'
        return dict(library_key=z['library_key'],identity=ident,current_refs=result,status=status,audio_bytes_verified=False,current_approval=False)
    def seq(rows,key):return sorted([x for x in rows.values() if x['stable_source_event']==key],key=lambda x:x['ordinal'])
    same_edition=current['source_edition']==prior['source_edition'];pairs={};blocked=set()
    if same_edition:
        keys={r['stable_source_event'] for r in old.values() if r['stable_source_event'] is not None}|{r['stable_source_event'] for r in new.values() if r['stable_source_event'] is not None}
        for k in keys:
            a,b=seq(old,k),seq(new,k)
            if not a or not b:continue
            if len(a)!=len(b) or [x['contact_role'] for x in a]!=[x['contact_role'] for x in b] or any(x['status']!='EXACT_SOURCE_NATIVE_CONTACT_CANDIDATE' for x in a+b):
                blocked.add(k);continue
            pairs.update({y['cue']:x['cue'] for x,y in zip(a,b)})
    out=[]
    for i,q in new.items():
        prior_i=pairs.get(i);status='NEW_SOURCE_EVENT_NO_OLD_TIMING'
        if q['status']!='EXACT_SOURCE_NATIVE_CONTACT_CANDIDATE':status='HOLD_CURRENT_SOURCE_NATIVE_OR_VOICE'
        elif q['stable_source_event'] in blocked:status='HOLD_CHANGED_OR_AMBIGUOUS_CONTACT_SEQUENCE'
        elif prior_i:status='UNCHANGED_SAMPLE_SCOPE' if q['samples']==old[prior_i]['samples'] else 'MOVED_NATIVE_EVENT_REQUIRES_CURRENT_ASSIGNMENT'
        options=[]
        if q['status']=='EXACT_SOURCE_NATIVE_CONTACT_CANDIDATE' and q['stable_source_event'] not in blocked:
            for z in lib.values():
                a=z['identity'];duration=q['samples'][1]-q['samples'][0]
                if a['class_']==q['kind'] and a['material']==q['material'] and a['duration_samples']-a['onset_sample']>=duration:
                    options.append(dict(matching(z),candidate_asset_samples=[a['onset_sample'],a['onset_sample']+duration],candidate_film_samples=q['samples'],assignment_authorized=False))
        oldasset=uses.get(prior_i,{}).get('library_key')
        compatible=[z for z in options if z['library_key']==oldasset and z['status']=='EXACT_REGISTERED_BYTE_REF_CANDIDATE_REQUIRES_CURRENT_SOURCE_GATES']
        out.append(dict(cue=i,status=status,current_cue_sha256=q['cue_sha256'],current_cause=q['cause'],current_contact_role=q['contact_role'],current_source_context=q['source_context'],current_voice_overlap=q['voice_overlap'],current_samples=q['samples'],current_shot_scope=q['shot_sample_intersections'],prior_shot_scope=old[prior_i]['shot_sample_intersections'] if prior_i else None,visual_cut_changed=(q['shot_sample_intersections']!=old[prior_i]['shot_sample_intersections']) if prior_i else None,source_event=q['stable_source_event'],prior_cue=prior_i,prior_asset_candidate=oldasset if compatible else None,prior_asset_metadata_hold=oldasset if oldasset and not compatible else None,options=options,scheduled_asset=None,prior_timing_adopted=False))
    historical=[dict(prior_cue=i,status='NO_EXACT_CURRENT_EVENT_PAIR_SUPPRESSED_OR_UNCERTAIN',prior_asset=uses.get(i,{}).get('library_key'),historical_recorded_samples=old[i]['samples'],historical_source_event=old[i]['stable_source_event']) for i in old if i not in set(pairs.values())]
    return dict(format=RULES,current_index_sha256=sha(current),archive_sha256=sha(archive),same_exact_source_edition=same_edition,rows=out,unpaired_historical=historical,authority='REUSE_WORK_ORDERS_ONLY_NO_SCHEDULE_OR_RIGHTS_TRANSFER',audio_bytes_verified=False,historical_archive_provenance_reverified=False,current_source_review_required=True,production_eligible=False)

def reuse_live(m,native_ids,archive_id,current_asset_ids):
    """Read exact currently registered archive JSON and current native JSON.
    Current local asset records are metadata-only explicit refs; audio bytes,
    prior/current source permission and signature verification stay pending.
    No ordinary live gate (which hashes media ancestry) is invoked here.
    """
    m=Manifest(m.path,project=m.project,trust=m.trust)
    all_ids=[*native_ids,archive_id,*current_asset_ids];need(len(all_ids)==len(set(all_ids)),'aliased reuse source roles')
    before=metadata_closure(m,all_ids);a=before[archive_id]
    need(a['kind']=='data' and m.file(archive_id).suffix=='.json' and not a.get('draft'),'explicit original archive JSON metadata required')
    archive=E.W.exact_json(SM.read(m.file(archive_id),a['sha256'],limit=16*1024*1024),'sound event archive')
    refs={i:dict(id=i,kind=before[i]['kind'],version=before[i]['version'],fp=before[i]['fp'],sha256=before[i]['sha256']) for i in native_ids}
    curr,ed=index(native_snapshot(m,refs));roster=candidate_roster(m,current_asset_ids);D=reuse_work(curr,archive,roster)
    need(before==metadata_closure(m,all_ids),'registered reuse metadata changed')
    D.update(archive_ref=exact_ref({k:a[k] for k in ('id','version','fp','sha256')}),current_native_parents=curr['parents'],current_candidate_metadata=roster)
    return D
