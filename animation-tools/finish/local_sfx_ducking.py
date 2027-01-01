"""Separate optional narration-protected local-source ducking intent.
No code path here writes audio, generates music/voice, or authorizes media.
Default local and procedural no-overlap routes remain unchanged.
"""
from fractions import Fraction
import numpy as np
from finish import sound_assets as A,sound_editorial as E,sound_master as SM,local_sfx_mix as L,sound_review_handoff as H
from studio.manifest import Manifest
RULES='local-sfx-narration-duck-intent-1';KIND='local-sfx-duck-intent';PATH='local-sfx-duck-intent.json';OWNER='local-sfx-duck-owner-intent';REVIEW='local-sfx-duck-independent-review'
RATE=48000;Q=32768;BLOCK=960;VOICE_REASON='protected voice overlap: independent sound mix decision required'
BIND_OVERLAP={VOICE_REASON,'editorial cue is not independently resolved','protected voice slot; no mix or shift'}

def need(ok,msg):
    if not ok:raise ValueError(msg)
def sha(x):return SM.sha(SM.enc(x))
def exact(d,fields):need(type(d) is dict and set(d)==set(fields.split()),'unexpected/missing exact duck metadata fields')
def pin(m,i):return SM.pin(i,m.d['artifacts'][i])

def parameters(p):
    exact(p,'format outside_q15 protected_q15 guard_samples ramp_samples min_voice_to_fx_energy_ratio zero_voice_fx_peak max_mix_peak')
    need(p['format']=='fixed-protected-duck-q15-1' and all(type(v) is int for k,v in p.items() if k!='format'),'explicit integer duck policy required')
    need(0<p['protected_q15']<=2048 and p['protected_q15']<=p['outside_q15']<=Q,'unsafe/unapproved duck gain')
    need(BLOCK<=p['guard_samples']<=4800 and BLOCK<=p['ramp_samples']<=4800 and 16<=p['min_voice_to_fx_energy_ratio']<=256 and 0<=p['zero_voice_fx_peak']<=512 and 8192<=p['max_mix_peak']<=30000,'unsafe guard/ramp, protected energy or headroom policy')
    return dict(p)

def source_candidate(ed,assets,bindings,voice,p):
    """Pure exact candidate from trusted rederived editorial/source catalog.
    No waiver of causal/material/lexical/unknown source event. The only
    currently supported overlaps are otherwise-known footstep/contact-slide.
    """
    p=parameters(p);N=ed['samples_per_channel']
    need(ed['format']==E.FORMAT and ed['version']==E.RULES and ed['sample_rate']==RATE and ed['rates']==[24,48,60] and type(N) is int and BLOCK<=N<=L.MAX_N,'foreign exact film clock')
    need(not ed['object_events'] and not ed['unlinked_native_cues'] and all(x['field']=='place_acoustics' for x in ed['environment']),'unknown source object, environment, material or unlinked effects')
    slots=sorted(ed['voice_slots'],key=lambda q:q['samples']);need(slots and len({s['id'] for s in slots})==len(slots),'spoken original narration required');end=0
    for s in slots:
        a,b=s['samples'];need(s['kind']=='narration' and type(a) is int and type(b) is int and end<=a<b<=N,'foreign/overlapping voice or exact sample window');end=b
    exact(voice,'shot_plan narration_set narration_audio archive_sources timing_sha256 slots_sha256 samples_per_channel')
    need(voice['samples_per_channel']==N and voice['slots_sha256']==sha(slots) and set(voice['archive_sources'])=={'text','audio','words','scope','plan'} and voice['archive_sources']['audio']==voice['narration_audio'],'foreign narrator/word/shot scope')
    for r in [voice['shot_plan'],voice['narration_set'],voice['narration_audio'],*voice['archive_sources'].values()]:
        exact(r,'id version fingerprint sha256');need(type(r['version']) is int and r['version']>0 and isinstance(r['id'],str) and r['id'] and all(isinstance(r[k],str) and len(r[k])==64 and all(c in '0123456789abcdef' for c in r[k]) for k in ('sha256','fingerprint')),'invalid exact voice source pin')
    need(len({x['id'] for x in voice['archive_sources'].values()})==5 and isinstance(voice['timing_sha256'],str) and len(voice['timing_sha256'])==64 and all(c in '0123456789abcdef' for c in voice['timing_sha256']),'ambiguous exact original narration archive timing')
    need(len(ed['scope'])==2 and ed['scope'][0]==0 and type(ed['scope'][1]) is int and ed['scope'][1]>0,'invalid native terminal clock');tick=Fraction(N,ed['scope'][1])
    shot=[r for r in ed['parents'].values() if r['kind']=='shot-plan'];need(len(shot)==1 and voice['shot_plan']==dict(id=shot[0]['id'],version=shot[0]['version'],fingerprint=shot[0]['fp'],sha256=shot[0]['sha256']),'foreign original narration shot parent')
    cs={c['id']:c for c in ed['cues']};rows={r['cue']:r for r in bindings};need(len(cs)==len(ed['cues'])==len(rows)==len(bindings) and set(cs)==set(rows),'duplicate/missing exact cue bindings')
    links={i:[] for i in cs}
    for e in ed['source_events']:
        need(not e.get('source_acoustic_holds'),'explicit source acoustic meaning unresolved')
        candidates=e['candidate_cues']
        if e['status']=='NO_INTRINSIC_CUE':need(not candidates,'unbound native cue');continue
        need(e['family']=='footsteps' and candidates and len(candidates)==len(set(candidates)) and set(candidates)<=set(cs),'unsupported or ambiguous source event '+e['id'])
        for i in candidates:
            q=cs[i];need(q['actor']==e['actor'] and e['native_window'][0]<=q['native_i']<e['native_window'][1],'native cue outside exact source actor/event scope');links[i].append(e['id'])
    credits=A.attribution_requirements(assets,bindings);need(not credits,'required delivery attribution unfulfilled')
    result=[];causes=set();over_count=0
    for i,c in cs.items():
        r=rows[i];a,b=c['samples'];need(type(a) is int and type(b) is int and 0<=a<b<=N,'late/malformed native cue')
        need(type(c['native_i']) is int and c['cause']['i']==c['native_i'] and tick*c['native_i']==a,'shifted native causal onset')
        overlap=[s['id'] for s in slots if max(a,s['samples'][0])<min(b,s['samples'][1])]
        k=(c['cause']['type'],c['cause']['id']);need(k[0]=='contact' and k not in causes and c['kind'] in ('footstep','slide') and len(links[i])==1,'unknown, shared, duplicate or unsupported native cause');causes.add(k)
        need(c['voice_overlap']==overlap,'stale source voice overlap/cue timing')
        if overlap:
            need(c['status']=='HOLD' and c['reasons']==[VOICE_REASON] and r['status']=='HOLD' and set(r['reasons'])==BIND_OVERLAP and len(r['reasons'])==len(BIND_OVERLAP),'unsupported acoustic/asset hold cannot be ducked');over_count+=1
        else:need(c['status']=='CANDIDATE_EXACT_CAUSE' and not c['reasons'] and r['status']=='CANDIDATE_LOCAL_BINDING' and not r['reasons'],'unsupported unprotected cue')
        asset=assets[r['asset']]
        need(not asset['issues'] and asset['measured_pcm'] and asset['class']==c['kind'] and c.get('material') is not None and asset.get('material')==c['material'],'missing exact material or local source PCM proof')
        need(r['asset_source']==asset['blob'] and r['rights_source']==asset['rights'] and r['cause']==c['cause'] and r['film_samples']==[a,b],'foreign cue, cause, rights or source assignment')
        x,y=r['asset_samples'];length=asset['measured_pcm']['samples_per_channel']
        need(type(x) is int and type(y) is int and x==asset['onset_sample'] and 0<=x<y<=length and length==asset['duration_samples'] and y-x==b-a,'wrong causal onset, late tail, asset offset or duration')
        result.append(dict(id=i,cause=c['cause'],source_event=links[i][0],native_i=c['native_i'],kind=c['kind'],material=c['material'],asset=asset['blob'],rights=asset['rights'],rights_record_sha256=sha(asset['rights_record']),asset_duration=length,film_samples=[a,b],asset_samples=[x,y],voice_overlap=overlap))
    need(over_count>0,'optional ducking requires actual protected source overlap; default no-overlap route unchanged')
    return dict(format=RULES,authority='OPTIONAL_LOCAL_SOURCE_DUCK_INTENT_METADATA_ONLY',editorial_sha256=sha(ed),catalog_sha256=sha(assets),bindings_sha256=sha(bindings),voice=voice,slots=slots,cues=result,parameters=p,sample_rate=RATE,samples_per_channel=N,native_scope=ed['scope'],rates=[24,48,60],attribution_requirements=credits,production_eligible=False,media_authorized=False)

def read_narrator_scope(m,ed):
    """Replay exact original archive/word/cuts and prior independent language
    review. Future authorized existing inputs only; never create a voice."""
    from finish import shot_plan as SH,speech_performance as SP,narrator_inputs as NI
    sid=[i for i,r in ed['parents'].items() if r['kind']=='shot-plan'];need(len(sid)==1,'exact native shot role missing');sid=sid[0]
    entries=L.entries(m,L.ids(m,sid));roles,n=SH.picks(entries);need(n is not None,'original supplied narrator missing')
    expected,aligned=SH.compile_entries(entries,roles,n);need(SH.canon(expected)==SH.canon(L.doc(m,sid)),'original narration cuts/words/clock changed')
    intent=L.doc(m,roles['intent']);need(intent['narration']=='spoken' and intent.get('source_speech')!='diegetic_dialogue','narrator-only exact source scope required')
    _,proof,_=SP.reviewed_voice(m,roles['plan'],n);need(not proof['witness']['review'].get('diegetic'),'actor dialogue cannot replace narrator')
    if intent.get('source_speech'):SP.reviewed_narrator(m,roles['plan'],roles['intent'],n)
    chosen=NI.select(L.doc(m,n),m.d['artifacts'][n]['parents'],m.d['artifacts'],entries,need=need)
    refs={k:pin(m,i) for k,i in chosen.items()};need(chosen==expected['registered']['narration']['inputs'],'foreign original archive source role')
    slots=sorted(ed['voice_slots'],key=lambda x:x['samples'])
    need(SH.aligned_slots(expected['shots'],aligned,SH.MotionClock.from_motion(L.doc(m,roles['motion'])))==expected['narration'],'original word and full slot mismatch')
    return dict(shot_plan=pin(m,sid),narration_set=pin(m,n),narration_audio=refs['audio'],archive_sources=refs,timing_sha256=SM.sha(SH.canon(aligned)),slots_sha256=sha(slots),samples_per_channel=ed['samples_per_channel'])

def unsigned_intent(m,selected,request,p):
    """Exact request route reusing existing local asset documentary rights,
    source-independent listening, exact source and local assignment timing.
    No actual signed record is made here."""
    m=Manifest(m.path,project=m.project,trust=m.trust);need(m.source_ok(),'exact current owner source grant required');before=SM.security_closure(m,selected);i,ed,assets,rows,base=H.source_plan(m,selected,request)
    scope=read_narrator_scope(m,ed);plan=source_candidate(ed,assets,rows,scope,p)
    need(before==SM.security_closure(m,selected) and Manifest(m.path,project=m.project,trust=m.trust).d==m.d,'source changed during optional intent rebuild')
    return dict(rule='DUCK-OWNER',verdict='PASS',observed='Exact optional narration-protected local-source gain and timing intent only; no media or release.',payload=dict(scope_id=m.d['scope_id'],source_scope_sha256=sha(m.d['source']['scope']),carrier=pin(m,i),base_request=base,plan=plan))

def signed(m,i,gate,role,row):
    v=m.verdict(i,gate,RULES);need(v and v['verdict']=='PASS' and v['evidence']==[row],'missing exact signed '+gate)
    need(not m._signed(v,role,action='verdict',i=i,gate=gate,rule_version=RULES,finding='',decision='PASS',evidence=v['evidence']),'invalid exact intent signer')
    from studio.art_terminal_verifier import read
    need(read(m.trust/'roles.json').get(v['by'])==role,'wrong exact role')
    return dict(by=v['by'],key_id=v['key_id'],event=v['event'],decision_sha256=sha(v))

def reviewer_intent(m,selected,request,p,reason):
    need(isinstance(reason,str) and len(reason.strip())>=20,'independent causal narration/level review explanation required')
    owner=unsigned_intent(m,selected,request,p);o=signed(m,owner['payload']['carrier']['id'],OWNER,'owner',owner)
    return dict(rule='DUCK-REVIEW',verdict='PASS',observed='Independent exact causal source and proposed ducking intent review, actual mix listening still required.',payload=dict(owner=o,owner_intent_sha256=sha(owner),reason=reason))

def reviewed_intent(m,selected,request,p,reason):
    owner=unsigned_intent(m,selected,request,p);r=reviewer_intent(m,selected,request,p,reason);o=r['payload']['owner'];v=signed(m,owner['payload']['carrier']['id'],REVIEW,'reviewer',r)
    need(all(o[k]!=v[k] for k in ('by','key_id','event')),'separate owner/independent reviewer required')
    need(Manifest(m.path,project=m.project,trust=m.trust).d==m.d,'source or review changed')
    return dict(format=RULES,plan=owner['payload']['plan'],owner=o,reviewer=v,authority='REVIEWED_OPTIONAL_DUCK_INTENT_NO_ACTUAL_PCM_OR_LISTENING_APPROVAL',production_eligible=False,media_authorized=False)

def envelope(P,i,j):
    """Exact integer minimum of the per-slot guard/ramp envelopes.
    Ramps are wholly outside protection+guard, no word/VAD inference."""
    p=P['parameters'];lo=p['protected_q15'];hi=p['outside_q15'];g=p['guard_samples'];r=p['ramp_samples']
    t=np.arange(i,j,dtype=np.int64);gain=np.full(j-i,hi,dtype=np.int64);mask=np.zeros(j-i,bool)
    for s in P['slots']:
        a,b=s['samples']
        if max(i,a)<min(j,b):mask[max(i,a)-i:min(j,b)-i]=True
        if j<=a-g-r or i>=b+g+r:continue
        # Distance from half-open [a-g,b+g) with endpoint ramp on each side.
        # At first sample outside left/right guard gain is still conservative.
        d=np.maximum(np.maximum(a-g-1-t,t-(b+g)),0)
        candidate=lo+((hi-lo)*np.minimum(d,r))//r
        gain=np.minimum(gain,candidate)
    need(np.all(gain[mask]==lo),'protected gain unexpectedly changed')
    return gain,mask

def validate_buffers(P,source,voice):
    need(P['format']==RULES and P['authority']=='OPTIONAL_LOCAL_SOURCE_DUCK_INTENT_METADATA_ONLY' and P['attribution_requirements']==[] and P['sample_rate']==RATE and P['rates']==[24,48,60] and P['production_eligible'] is False and P['media_authorized'] is False,'wrong optional duck contract')
    parameters(P['parameters']);N=P['samples_per_channel'];need(type(N) is int and BLOCK<=N<=L.MAX_N,'invalid bounded native clock')
    need(isinstance(voice,np.ndarray) and voice.dtype==np.dtype('<i2') and voice.shape==(N,2),'exact original stereo PCM samples required')
    need(P['voice']['samples_per_channel']==N and P['voice']['slots_sha256']==sha(P['slots']),'foreign original voice clock or protected slot')
    seen=set();end=0
    for s in P['slots']:
        a,b=s['samples'];need(s['kind']=='narration' and s['id'] not in seen and type(a) is int and type(b) is int and end<=a<b<=N,'foreign or overlapping original narration slots');end=b;seen.add(s['id'])
    need(P['slots'] and set(source)=={c['asset']['id'] for c in P['cues']},'foreign/missing exact source arrays')
    need(len(P['native_scope'])==2 and P['native_scope'][0]==0 and type(P['native_scope'][1]) is int and P['native_scope'][1]>0,'invalid native duck clock');tick=Fraction(N,P['native_scope'][1])
    refs={};seen=set();causes=set()
    for c in P['cues']:
        k=(c['cause']['type'],c['cause']['id']);a,b=c['film_samples'];x,y=c['asset_samples'];z=source[c['asset']['id']]
        need(c['id'] not in seen and k[0]=='contact' and k not in causes and c['kind'] in ('footstep','slide') and c['source_event'],'duplicate/unsupported exact source cause')
        seen.add(c['id']);causes.add(k);ref=sha(dict(asset=c['asset'],rights=c['rights'],rights_record_sha256=c['rights_record_sha256'],duration=c['asset_duration']))
        need(refs.get(c['asset']['id'],ref)==ref,'same source reused with altered exact identity/rights');refs[c['asset']['id']]=ref
        need(isinstance(z,np.ndarray) and z.dtype==np.dtype('<i2') and z.ndim==2 and z.shape[1] in (1,2) and len(z)==c['asset_duration'],'invalid exact existing source array')
        need(all(type(t) is int for t in (a,b,x,y)) and 0<=a<b<=N and 0<=x<y<=len(z) and b-a==y-x,'late/shifted source cue or invalid sample interval')
        need(type(c['native_i']) is int and c['cause']['i']==c['native_i'] and tick*c['native_i']==a,'changed native cue onset')
        need(c['voice_overlap']==[s['id'] for s in P['slots'] if max(a,s['samples'][0])<min(b,s['samples'][1])],'late or changed voice overlap')
        q=z[x:y];need(np.any(q) and np.max(np.abs(q.astype(np.int32)))<32767,'source slice silent/clips')
    need(any(c['voice_overlap'] for c in P['cues']),'no optional protected overlap')
    return N

def chunk(P,source,voice,i,j):
    """One bounded exact integer source-slice and gain replay."""
    fx=np.zeros((j-i,2),dtype=np.int64)
    for c in P['cues']:
        a,b=c['film_samples'];x,_=c['asset_samples'];lo,hi=max(a,i),min(b,j)
        if lo<hi:
            z=source[c['asset']['id']][x+lo-a:x+hi-a].astype(np.int64)
            fx[lo-i:hi-i]+=z  # explicit mono duplicates both channels
    v=voice[i:j].astype(np.int64);g,mask=envelope(P,i,j)
    need(not np.any(v[~mask]),'original voice outside reviewed slots; no edits or silence inference')
    need(np.max(np.abs(v))<32767 and np.max(np.abs(fx))<32767,'original voice/raw effects clips; no hidden cancellation/normalization')
    product=fx*g[:,None];duck=np.sign(product)*(np.abs(product)//Q);mix=v+duck
    need(np.max(np.abs(mix))<=P['parameters']['max_mix_peak'],'insufficient exact mix headroom or clipping; choose a revised signed intent')
    return dict(voice=v,effects_raw=fx,effects_ducked=duck,mix=mix),g,mask

def verify_arrays(P,source,voice,actual):
    """Independent exact source-slice/gain, stem and level readback.
    Inputs are in-memory numeric PCM arrays only; no listening, codec or I/O.
    It never accepts a producer's claimed proof or altered narrator samples."""
    N=validate_buffers(P,source,voice)
    need(set(actual)=={'voice','effects_raw','effects_ducked','mix'} and all(isinstance(z,np.ndarray) and z.dtype==np.dtype('<i2') and z.shape==(N,2) for z in actual.values()),'missing/foreign exact four sample buffers')
    need(np.array_equal(actual['voice'],voice),'original narrator sample loss/change')
    import hashlib
    gh=hashlib.sha256();peaks={k:0 for k in actual};tested=0;zero_blocks=0;protected=0;worst_ratio=None
    # Chunk size is an exact multiple of BLOCK, so the fixed global 20ms
    # assessment blocks do not split at worker buffer boundaries.
    for i in range(0,N,RATE*5):
        j=min(N,i+RATE*5);expected,g,mask=chunk(P,source,voice,i,j);gh.update(g.astype('<i4').tobytes());protected+=int(mask.sum())
        for k,z in expected.items():
            need(np.array_equal(actual[k][i:j],z),'changed exact source/duck/voice/mix samples '+k);peaks[k]=max(peaks[k],int(np.max(np.abs(z))))
        v=expected['voice'];d=expected['effects_ducked']
        for k in range(0,j-i,BLOCK):
            m=mask[k:k+BLOCK]
            if not m.any():continue
            tested+=1;V=v[k:k+BLOCK][m];F=d[k:k+BLOCK][m]
            # Both channels must individually preserve speech-to-effect
            # energy; a loud left voice must not mask a quiet right speaker.
            for ch in (0,1):
                ve=int(np.sum(V[:,ch]*V[:,ch],dtype=np.int64));fe=int(np.sum(F[:,ch]*F[:,ch],dtype=np.int64))
                if ve==0:
                    zero_blocks+=1;need(int(np.max(np.abs(F[:,ch])))<=P['parameters']['zero_voice_fx_peak'],'excess effect on digitally zero protected voice block')
                elif fe:
                    need(ve>=P['parameters']['min_voice_to_fx_energy_ratio']*fe,'effect masks protected measured speech energy; no normalization')
                    ratio=Fraction(ve,fe);worst_ratio=ratio if worst_ratio is None else min(worst_ratio,ratio)
    return dict(authority='EXACT_NUMERIC_PCM_AND_LEVEL_PROOF_ONLY_NOT_INTELLIGIBILITY_OR_LISTENING',plan_sha256=sha(P),samples_per_channel=N,sample_rate=RATE,protected_samples=protected,protected_blocks=tested,digital_zero_channel_blocks=zero_blocks,
        worst_nonzero_voice_to_effect_energy_ratio=None if worst_ratio is None else [worst_ratio.numerator,worst_ratio.denominator],max_abs_pcm16=peaks,gain_envelope_q15_sha256=gh.hexdigest(),source_pcm_sha256={i:SM.pcm_hash(z) for i,z in source.items()},original_voice_pcm_sha256=SM.pcm_hash(voice),stems_pcm_sha256={k:SM.pcm_hash(z) for k,z in actual.items()},production_eligible=False,media_authorized=False)

def numerical_candidate(P,source,voice):
    """Pure array candidate, NOT media generation authority. Never writes
    samples anywhere. Model execution remains held under owner instructions."""
    N=validate_buffers(P,source,voice);out={k:np.empty((N,2),dtype='<i2') for k in ('voice','effects_raw','effects_ducked','mix')}
    for i in range(0,N,RATE*5):
        j=min(N,i+RATE*5);d,_,_=chunk(P,source,voice,i,j)
        for k,z in d.items():out[k][i:j]=z
    verify_arrays(P,source,voice,out)
    return out

def verify_existing(m,selected,request,p,reason,actual):
    """Future independent readback of already supplied authorized exact
    local/narrator PCM only. Output arrays are not trusted media artifacts;
    this function does NOT author or publish stems, approve a film or listen.
    The complete current reviewed intent must be independently reconstructed.
    """
    m=Manifest(m.path,project=m.project,trust=m.trust);before=SM.security_closure(m,selected)
    R=reviewed_intent(m,selected,request,p,reason);P=R['plan'];source={}
    for c in P['cues']:
        a=c['asset'];i=a['id'];v=m.d['artifacts'][i]
        need(v['kind']=='local-sfx-source' and v['version']==a['version'] and v['fp']==a['fp'] and v['sha256']==a['sha256'],'foreign exact selected local asset')
        if i not in source:
            raw=SM.read(m.file(i),v['sha256']);meta=A.pcm_header(raw);need(meta and meta['samples_per_channel']==c['asset_duration'],'changed original licensed PCM')
            import io,wave
            with wave.open(io.BytesIO(raw),'rb') as f:source[i]=np.frombuffer(f.readframes(c['asset_duration']),'<i2').reshape(c['asset_duration'],meta['channels'])
    n=P['voice']['narration_audio'];i=n['id'];need(pin(m,i)==n and m.d['artifacts'][i]['kind']=='narration-source-audio','foreign original narrator')
    voice=SM.pcm(SM.read(m.file(i),n['sha256']),P['samples_per_channel'],mono=True)
    proof=verify_arrays(P,source,voice,actual)
    need(before==SM.security_closure(m,selected) and Manifest(m.path,project=m.project,trust=m.trust).d==m.d and reviewed_intent(m,selected,request,p,reason)==R,'source/reviewer changed during independent PCM replay')
    return dict(intent=R,proof=proof,authority='EXACT_PCM_READBACK_REQUIRES_INDEPENDENT_ACTUAL_LISTENING_AND_TYPED_FINAL_PACKAGING',production_eligible=False,media_authorized=False)

def from_live(m,selected):
    """Existing sound-plan is the exact decision carrier, no new source root.
    Read stored independently signed owner/reviewer *requests* and replay
    their exact data instead of trusting the recorded payload."""
    m=Manifest(m.path,project=m.project,trust=m.trust)
    need(len(selected)==len(set(selected)) and all(i in m.d['artifacts'] for i in selected),'duplicate or foreign live duck input')
    hit=[i for i in selected if m.d['artifacts'][i]['kind']=='sound-plan'];need(len(hit)==1,'exact current sound plan carrier required');i=hit[0]
    owner=m.verdict(i,OWNER,RULES);r=m.verdict(i,REVIEW,RULES)
    need(owner and r and len(owner['evidence'])==len(r['evidence'])==1,'missing separate owner/reviewer optional duck intent')
    q=owner['evidence'][0]['payload'];request=q['base_request']['request'];p=q['plan']['parameters'];reason=r['evidence'][0]['payload']['reason']
    return reviewed_intent(m,selected,request,p,reason)

def gate(c):
    """Independent optional diagnostic metadata gate (registration hook).
    Never a production dependency or substitute for existing sound-master."""
    from world import state_gate as WG
    def row(rule,v,o):
        return dict(rule=rule,verdict=v,shot='all',frames=None,observed=str(o)[:400],expected='exact independently reviewed optional metadata only; no actual audio or final listening')
    try:
        from studio import media_authority as MA
        MA.active(KIND)
        m,S=WG.snapshot(c);a=S[c.id][0];need(a['kind']==KIND and a.get('draft') is True,'distinct diagnostic optional intent required')
        selected=[p['id'] for p in a['parents'] if S[p['id']][0]['kind']!='code'];D=from_live(m,selected)
        need(SM.enc(D)==SM.enc(WG.read(c.file)) and WG.snapshot(c)[1]==S,'stale or substituted optional duck intent')
        return [row('DUCK-01','PASS','exact source, clock, current rights, owner and independently reviewed ducking metadata'),row('DUCK-02','NEEDS REVIEW','actual authorized PCM sample proof, separately listened mix and final typed packaging remain missing; no production authority')]
    except (ValueError,KeyError,TypeError,OSError,ArithmeticError) as e:return [row('DUCK-01','FAIL',e)]

MODE=KIND;COMMAND='finish/local_sfx_ducking.py'
def desk_inventory(m,selected,inventory_id):
    """Reuse the existing registered local inventory, never search/fetch
    audio. Metadata source/rights proof only; actual source reads are future
    authorized supplied inputs. The selected inventory is not promoted.
    """
    m=Manifest(m.path,project=m.project,trust=m.trust);need(m.source_ok(),'current exact source permission required')
    ids=list(selected);need(len(ids)==len(set(ids)) and inventory_id not in ids and m.d['artifacts'][inventory_id]['kind']=='data','exact separate local inventory')
    before=SM.security_closure(m,[*ids,inventory_id]);inventory=L.doc(m,inventory_id);exact(inventory,'format assets');need(inventory['format']=='sound-procurement-inventory-1','wrong exact existing inventory')
    D=L.entries(m,ids);catalog,used=A.catalog(D,inventory['assets']);native=[i for i in ids if i not in used];ed=E.selected({i:D[i] for i in native})
    need(set(ed['parents'])==set(native),'unexpected selected source/inventory record')
    need(before==SM.security_closure(m,[*ids,inventory_id]) and Manifest(m.path,project=m.project,trust=m.trust).d==m.d,'local inventory changed')
    return m,native,ed,catalog

def desk_options(m,selected,inventory_id):
    """Exact choices only, not an assignment. Caller can present these to
    owner. Unsupported or unresolved cues cannot become procurement by guess."""
    m,native,ed,cat=desk_inventory(m,selected,inventory_id);out=[]
    global_hold=bool(ed['object_events'] or ed['unlinked_native_cues'] or any(x['field']!='place_acoustics' for x in ed['environment']) or any(x.get('source_acoustic_holds') or x['status']!='NO_INTRINSIC_CUE' and (x['family']!='footsteps' or not x['candidate_cues']) for x in ed['source_events']))
    for c in ed['cues']:
        options=[]
        linked=[e for e in ed['source_events'] if c['id'] in e['candidate_cues']]
        eligible_source=not global_hold and len(linked)==1 and linked[0]['family']=='footsteps' and linked[0]['actor']==c['actor'] and linked[0]['native_window'][0]<=c['native_i']<linked[0]['native_window'][1]
        for i,a in (sorted(cat.items()) if eligible_source else []):
            if a['class']!=c['kind'] or a.get('material')!=c.get('material'):continue
            b=A.bind(dict(ed,cues=[c]),cat,[dict(cue=c['id'],asset=i,asset_offset_samples=a['onset_sample'])])[0]
            overlaps=bool(c['voice_overlap']);allowed=(set(b['reasons'])==BIND_OVERLAP and c['reasons']==[VOICE_REASON]) if overlaps else b['status']=='CANDIDATE_LOCAL_BINDING'
            if not allowed or c['kind'] not in ('footstep','slide') or c['cause']['type']!='contact':continue
            try:
                A.verify_source_reviews(m,{k:a[k] for k in ('id','blob','rights','class','material','supplied_by','original_locator','acquired_on','duration_samples','onset_sample')});status='EXACT_EXISTING_RIGHTS_LISTENING_OPTION_ONLY'
            except (ValueError,TypeError,KeyError,OSError):status='HOLD_SOURCE_RIGHTS_OR_INDEPENDENT_LISTENING'
            options.append(dict(asset=i,blob=a['blob'],rights=a['rights'],required_film_samples=b['film_samples'],asset_samples=b['asset_samples'],status=status))
        out.append(dict(cue=c['id'],kind=c['kind'],voice_overlap=c['voice_overlap'],source_reasons=c['reasons'],options=options))
    need(Manifest(m.path,project=m.project,trust=m.trust).d==m.d,'source review changed during option enumeration')
    return dict(format=RULES,editorial_sha256=sha(ed),inventory=pin(m,inventory_id),native_ids=native,source_obligations_held=global_hold,choices=out,authority='READ_ONLY_EXPLICIT_ASSET_OPTIONS_NOT_ASSIGNMENT_NO_MEDIA')

def prepare_choices(m,selected,inventory_id,choices,p):
    """No hand-authored source JSON: accept explicit cue->asset choices from
    the desk, derive exact request and the unsigned scoped policy row.
    No automatic asset selection, normalization or signature.
    """
    m,native,ed,cat=desk_inventory(m,selected,inventory_id);cs={c['id']:c for c in ed['cues']};need(type(choices) is list and len(choices)==len(cs),'complete explicit cue selections required')
    seen=set();chosen={};rows=[];parents=set(native)
    for q in choices:
        exact(q,'cue asset');i,k=q['cue'],q['asset'];need(i in cs and i not in seen and k in cat,'unknown/duplicate cue or local asset choice');seen.add(i)
        a=cat[k];chosen[k]={x:a[x] for x in ('id','blob','rights','class','material','supplied_by','original_locator','acquired_on','duration_samples','onset_sample')}
        rows.append(dict(cue=i,asset=k,asset_offset_samples=a['onset_sample']));parents.update([a['blob']['id'],a['rights']['id'],a['rights_record']['proof']['id']])
    request=dict(format='reviewed-sfx-request-1',editorial_sha256=sha(ed),assets=list(chosen.values()),assignments=rows)
    # Full exact source/native, cue, rights, credit, original voice and level
    # metadata validation; no partial/unsupported source work is approved.
    ids=sorted(parents);row=unsigned_intent(m,ids,request,p)
    return dict(format=RULES,source_ids=ids,request=request,policy=parameters(p),owner_review=dict(carrier=row['payload']['carrier'],gate=OWNER,rule_version=RULES,evidence=row),reviewer_gate=REVIEW,authority='UNSIGNED_EXACT_DUCK_INTENT_REQUEST_ONLY',media_authorized=False,production_eligible=False)

def stage(m,root,project,selected,guards,output,declared,*,code_only=True):
    """Trusted ordinary diagnostic route; JSON metadata only, no media."""
    from finish import production_cel_worker as CW,production_cels as PC,art_dispatch as AD
    need(type(code_only) is bool,'explicit diagnostic metadata mode')
    if code_only:
        need(output is None,'code-only preview cannot target output');return dict(format=RULES,authority='CODE_ONLY_NO_OUTPUT',media_authorized=False,production_eligible=False)
    exact(declared,'id kind path');need(declared['kind']==KIND and declared['path']==PATH and AD.ident(declared['id']),'wrong exact optional intent output declaration')
    hits=[s for s in project['stages'] if declared['id'] in [o['id'] for o in s.get('makes',[])]]
    need(len(hits)==1 and hits[0].get('run')==['{py}',COMMAND,MODE] and hits[0].get('diagnostic') is True and hits[0].get('cwd','.')=='.' and hits[0]['makes']==[declared],'optional signed duck metadata must remain diagnostic')
    from studio import media_authority as MA
    MA.active(KIND) # metadata derives from actual already-authorized source PCM bytes
    p=CW.attempt_folder(m,output);live,c,rec=CW.selected_tree(m,root,project,selected,guards)
    ids=[i for i in selected if rec[i][1]['kind']!='code'];need(set(ids)==set(hits[0]['inputs']),'exact direct duck source roles differ')
    d=from_live(live,ids)
    def fresh():
        again,_,rows=CW.selected_tree(live,root,project,selected,guards);need(rows==rec and again.d==live.d,'source or signed metadata changed')
    fresh();raw=E.W.canon(d)+b'\n';E.W.atomic_output(p,{PATH:raw});f=p/PATH
    try:fresh();need(f.is_file() and not f.is_symlink() and SM.sha(f.read_bytes())==SM.sha(raw),'optional metadata changed')
    except Exception:
        if f.is_file() and not f.is_symlink() and SM.sha(f.read_bytes())==SM.sha(raw):f.unlink()
        raise
    return dict(format=RULES,authority='STAGED_DIAGNOSTIC_OPTIONAL_DUCK_INTENT_ONLY',output=dict(**declared,sha256=SM.sha(raw)),selected=[PC.pin(rec[i][1]) for i in selected],guards=[PC.pin(rec[i][1]) for i in guards],media_authorized=False,production_release=False)

REGISTRY=[dict(id=i,family='optional-local-sfx-ducking',department='sound',purpose=p,applies_to=['studio','sound-cue'],checker='finish/local_sfx_ducking.py:gate',inputs=['sound-plan-2','story-source-1','narration-set-1','local-sfx-rights-1'],unit='artifact',tolerance='exact current independent rights, intent and source/native clock; explicit no media/listening authority',tolerance_source='registered source and exact scoped owner/reviewer metadata',severity='blocking',controls=['local_sfx_ducking:test_two_exact_optional_controls','local_sfx_ducking:test_desk_builds_unsigned_request_no_manual_json'],faults=['local_sfx_ducking:test_faults_no_masking_or_late_cue','local_sfx_ducking:test_no_unsigned_or_missing_decision_as_authority']) for i,p in [('DUCK-01','exact independently signed optional source/narration duck intent on current ledger'),('DUCK-02','actual mix readback, independent listening and final packaging remain held')]]
if __name__=='__main__':raise SystemExit('trusted optional diagnostic metadata coordinator only; no audio execution')
