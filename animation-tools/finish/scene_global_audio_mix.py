"""Future explicitly signed whole-source PCM execution and independent master.

No invocation is authorized by importing this module. Existing approved
effects and supplied original narrator only. No generation, music, synthesis,
codec process, normalization, arbitrary fades or automatic cut tail.
"""
from pathlib import Path
from collections import Counter
from fractions import Fraction
from manifest import Manifest
from finish import scene_global_audio_production as A,sound_master as SM,sound_worker as SW,production_cels as PC,production_cel_worker as CW
from narration import source_review as SR,global_narrator_production as G
from studio import media_authority as MA,role_output as RO
from motion import scene_runtime as RT,worker as W
from world import precipitation_coordinator as TREE
WORKER='finish/scene_global_audio_mix.py';PCM='approved-scene-global-audio-pcm';MASTER='approved-scene-global-audio-master';MODES=(PCM,MASTER)
LISTEN='global-audio-independent-listening';LISTEN_RULES=LISTEN+'-1'
VERSION='global-scene-audio-mix-module-1'
need=PC.need
def rules(mode):
    need(mode in MODES,'unknown whole-source audio mode')
    return mode+'-1'
def declaration(mode,i):
    need(mode in MODES and PC.AD.ident(i),'invalid exact global audio mode/identity')
    return dict(id=i,kind=mode,path=RO.scoped(i,mode+('.wav' if mode==PCM else '.json')))
def roles(mode,kinds):
    C=Counter(kinds)
    if mode==MASTER:return C==Counter({A.KIND:1,PCM:1})
    if mode!=PCM:return False
    n=C.pop('sound-worker-pcm',0);v=C.pop(G.AUDIO,0)
    return n>=1 and v in (0,1) and C==Counter({A.KIND:1})
def selected_pcm(admission):
    need(admission['format']==A.RULES and admission['authority']=='CURRENT_APPROVED_WHOLE_SOURCE_EXACT_LOCAL_EFFECTS_AND_ORIGINAL_NARRATOR_ADMISSION_ONLY' and admission['actual_mix_verified'] is False and admission['production_release'] is False,'foreign approved whole-source audio admission')
    total=admission['global_samples'][1];need(admission['global_samples']==[0,total] and type(total) is int and 0<total<=SM.MAX_N,'wrong whole-source PCM clock')
    cursor=0;out=[]
    for s in admission['scenes']:
        a,b=s['global_samples'];need(a==cursor<b<=total and s['local_samples']==[0,b-a] and s['local_voice_included'] is False and s['tail_imported'] is False and s['gain']==[1,1] and s['resample'] is False and s['fade'] is False,'foreign exact canonical local effect clip')
        out.append(G.pin_shape(s['effects'],'sound-worker-pcm'));cursor=b
    voice=admission['original_narrator']
    if voice is not None:
        need(voice['once'] is True and voice['source_samples']==voice['destination_samples']==[0,total] and voice['retime'] is False and voice['gain']==[1,1] and voice['channel_mapping']==('DUPLICATE_MONO_EXACT' if voice['channels']==1 else 'UNCHANGED_STEREO') and voice['channels'] in (1,2),'foreign original narrator once-only sample mapping')
        out.append(G.pin_shape(voice['source_audio'],G.AUDIO))
    need(cursor==total and len({p['id'] for p in out})==len(out),'incomplete or duplicate exact global audio source')
    return out
def selected_check(admission,actual):
    expected=selected_pcm(admission);need(type(actual) is list and actual==expected,'missing, wrong, stale, reordered or duplicate exact global audio PCM input')
    return expected

def chapter_admission(admission, pin):
    """Recheck the admitted cue order and exact half-open sample placement.

    The original admission is pinned independently of the mixer. Its local
    effects masters and the full source sound plans are replayed separately.
    Overlapping effects are legal. The sound planner orders equal onsets by ID.
    """
    from studio import chapter_global_source_scope as CG
    G.pin_shape(pin, A.KIND)
    CG.docpin(admission, pin, A.KIND)
    need(admission.get('origin') == 'canonical-chapter-panels' and admission['sample_rate'] == 48000
         and admission['rates'] == [24, 48, 60] and admission['channels'] == 2
         and admission['global_samples'] == [tick * 200 for tick in admission['global_native_range']],
         'wrong chapter audio source, rates or sample clock')
    selected_pcm(admission)
    scenes = set()
    for scene in admission['scenes']:
        start, end = scene['global_samples']
        need(scene['scene'] not in scenes and type(start) is type(end) is int
             and all(type(tick) is int for tick in scene['global_native_range'])
             and [tick * 200 for tick in scene['global_native_range']] == [start, end]
             and type(scene.get('cues')) is list,
             'duplicate scene, missing cue roster or invalid chapter audio clock')
        scenes.add(scene['scene'])
        ids, causes = set(), set()
        previous = None
        for cue in scene['cues']:
            name = cue['id']
            cause = cue['cause']
            key = (cause['type'], cause['id'])
            lo, hi = cue['local_samples']
            need(type(name) is str and name and name not in ids and key not in causes
                 and type(lo) is type(hi) is int and 0 <= lo < hi <= end - start
                 and type(cause.get('i')) is int and lo == cause['i'] * 200
                 and all(type(n) is int for n in cue['global_samples'])
                 and cue['global_samples'] == [start + lo, start + hi]
                 and W.ishex(cue['asset_pcm_sha256']),
                 'duplicate, shifted or foreign chapter sound cue')
            order = (lo, name)
            need(previous is None or previous < order, 'reordered chapter sound cues')
            previous = order
            ids.add(name)
            causes.add(key)

def transition(m,aid,admission,ap):
    v=m.verdict(aid,A.REVIEW,A.REVIEW_RULES);PC.wait(v is not None and v['verdict']=='PASS' and len(v['evidence'])==1,'actual independent current source acoustic transition approval required before global PCM')
    review=v['evidence'][0]['witness']['review'];expected=A.transition_witness(admission,ap,review)
    return A.independent(m,aid,A.REVIEW,A.REVIEW_RULES,expected)
def listening_witness(admission,ap,pcm,pp,transition_identity,review):
    G.pin_shape(ap,A.KIND);G.pin_shape(pp,PCM)
    N=admission['global_samples'][1]
    need(type(pcm) is dict and set(pcm)=={'raw_sha256','pcm_sha256','channels','rate','width','samples_per_channel','duration'} and pcm['raw_sha256']==pp['sha256'] and W.ishex(pcm['pcm_sha256']) and pcm['channels']==2 and pcm['rate']==48000 and pcm['width']==2 and pcm['samples_per_channel']==N and pcm['duration']==[Fraction(N,48000).numerator,Fraction(N,48000).denominator],'foreign actual exact global PCM review scope')
    need(type(review) is dict and set(review)=={'sample_scope','decision','scenes','cuts','original_narrator','observed'} and review['sample_scope']==[0,N] and review['decision']=='ACTUAL_FULL_MIX_INDEPENDENTLY_LISTENED_AND_EXACT_SOURCE_SYNC_CONFIRMED','complete actual independent global audio listening required')
    need(type(review['scenes']) is list and len(review['scenes'])==len(admission['scenes']) and type(review['cuts']) is list and len(review['cuts'])==len(admission['cuts']),'missing actual independent scene/cut listening scope')
    for s,x in zip(admission['scenes'],review['scenes']):
        need(type(x) is dict and set(x)=={'scene','global_samples','local_effects_master','decision','observed'} and x['scene']==s['scene'] and x['global_samples']==s['global_samples'] and x['local_effects_master']==s['local_effects_master'] and x['decision']=='ACTUAL_SCENE_CAUSAL_SOUND_AND_AUDIO_SCOPE_CONFIRMED','foreign actual scene listening evidence')
        SR.statement(x['observed'])
    for c,x in zip(admission['cuts'],review['cuts']):
        need(type(x) is dict and set(x)=={'cut','global_sample','decision','observed'} and x['cut']==c['cut'] and x['global_sample']==c['global_sample'] and x['decision']=='ACTUAL_SOURCE_HARD_BOUNDARY_SOUND_NO_CARRY_CONFIRMED','foreign actual exact source boundary listening evidence')
        SR.statement(x['observed'])
    expected=admission['original_narrator'];z=review['original_narrator']
    if expected is None:need(z is None,'invented original narrator listening scope')
    else:
        need(type(z) is dict and set(z)=={'original_narrator','decision','observed'} and z['original_narrator']==expected['original_narrator'] and z['decision']=='ORIGINAL_NARRATOR_ONCE_EXACT_AND_REVIEWED_SOURCE_MEANING_CONFIRMED','missing exact original narrator listening identity')
        SR.statement(z['observed'])
    SR.statement(review['observed'])
    return dict(rule='GLOBAL-AUDIO-LISTENING-WITNESS',verdict='PASS',observed='Actual independent complete source-global mixed audio listening, cue/cut/source synchronization and original narrator once for exact PCM only.',witness=dict(format=LISTEN_RULES,admission=ap,pcm=pp,pcm_measurement=pcm,transition_review=transition_identity,source_event=admission['source_event'],source_scope_sha256=admission['source_scope_sha256'],join_sha256=admission['join_sha256'],review=review))
def compose(m,project,declared,admission,rec,ids):
    """Actual future deterministic in-memory PCM composition. No codec.
    Must only be called within exact signed PCM execution stage; tests use
    metadata mapping/scalar controls, not this media method."""
    MA.active(PCM);MA.require(m,project,PCM,declared)
    st=[q for q in project['stages'] if q.get('run')==['{py}',WORKER,PCM] and q.get('makes')==[declared]]
    need(len(st)==1,'exact currently authorized whole-source PCM declaration required')
    A0=m.d['artifacts'];selected=st[0]['inputs'];aid=[i for i in selected if A0[i]['kind']==A.KIND];need(len(aid)==1 and [i for i in selected if i!=aid[0]]==ids,'whole-source PCM source list differs from authorized stage')
    # The admission itself is an exact current selected registered artifact,
    # never free caller-supplied source metadata or arbitrary PCM bytes/path.
    aid=aid[0];need(rec[aid][1]==A0[aid] and rec[aid][0]==m.file(aid).resolve() and admission==RT.read(rec,aid),'foreign current approved global audio admission bytes')
    transition(m,aid,admission,RT.pin(rec,aid))
    pins=selected_check(admission,[RT.pin(rec,i) for i in ids])
    need(all(rec[p['id']][1]==A0[p['id']] and rec[p['id']][0]==m.file(p['id']).resolve() and not A0[p['id']]['draft'] for p in pins),'foreign exact selected global PCM source path or artifact')
    import numpy as np
    N=admission['global_samples'][1];out=np.empty((N,2),dtype='<i2')
    for s,p in zip(admission['scenes'],pins):
        lo,hi=s['global_samples'];raw=SM.read(rec[p['id']][0],p['sha256']);E=SM.pcm(raw,hi-lo)
        need(SM.pcm_hash(E)==s['effects_pcm_sha256'] and np.max(np.abs(E.astype(np.int32)))<32767,'actual approved local effects PCM bytes or level differs')
        out[lo:hi]=E
    for lo,hi in admission['protected_original_narrator_samples']:
        need(0<=lo<hi<=N and not np.any(out[lo:hi]),'actual local effect in protected original narrator samples')
    original=admission['original_narrator']
    if original is not None:
        p=pins[-1];raw=SM.read(rec[p['id']][0],p['sha256']);proof=SR.pcm_proof(raw)
        need(proof['raw_sha256']==p['sha256'] and proof['pcm_sha256']==original['pcm_sha256'] and proof['channels']==original['channels'] and proof['samples_per_channel']==N,'actual original narrator identity/clock differs')
        V=SM.pcm(raw,N,mono=True)
        for lo in range(0,N,48000):
            hi=min(N,lo+48000);v=V[lo:hi].astype(np.int32);e=out[lo:hi].astype(np.int32);y=v+e
            need(np.max(np.abs(v))<32767 and np.max(np.abs(y))<32767,'global original narrator or mix clipped; no automatic gain or normalization')
            out[lo:hi]=y.astype('<i2')
    MA.active(PCM)
    return SW.wav_bytes(out)

def declared_scope(project,mode,o,s,g,rec):
    need(RO.matches(o,declaration(mode,o['id'])),'wrong exact global audio execution declaration')
    ids=[i for i in s if rec[i][1]['kind']!='code']
    hits=[st for st in project['stages'] if st.get('run')==['{py}',WORKER,mode] and st.get('makes')==[o]]
    from studio import chapter_sound_requests as sound
    extra = [i for i in g if rec[i][1]['kind']!='code']
    need(len(hits)==1 and not hits[0].get('diagnostic') and hits[0]['inputs']==ids
         and hits[0].get('guard_inputs',[])==sorted(extra) and roles(mode,[rec[i][1]['kind'] for i in ids]),
         'exact signed whole-source audio execution selected scope required')
    if extra:
        need(mode==PCM and sound.pcm_guard_shape(hits[0]) and sound.pcm_siblings(project['stages'],ids,extra),
             'only exact effects package siblings may guard the whole chapter mix')
    return hits[0]
def preflight(m,root,project,mode,declared,selected):
    MA.active(mode);MA.require(m,project,mode,declared)
    B=m.d['artifacts'];ids=[i for i in selected if B[i]['kind']!='code'];need(roles(mode,[B[i]['kind'] for i in ids]) and all(not B[i]['draft'] for i in ids),'wrong selected non-draft whole-source audio execution')
    aid=next(i for i in ids if B[i]['kind']==A.KIND);ap=PC.pin(B[aid]);q=W.exact_json(SM.read(m.file(aid),ap['sha256']),'exact approved global audio admission metadata')
    if q.get('origin')=='canonical-chapter-panels':chapter_admission(q,ap)
    t=transition(m,aid,q,ap)
    if mode==PCM:selected_check(q,[PC.pin(B[i]) for i in ids if i!=aid])
    else:
        p=next(i for i in ids if B[i]['kind']==PCM);v=m.verdict(p,LISTEN,LISTEN_RULES)
        PC.wait(v is not None and v['verdict']=='PASS' and len(v['evidence'])==1,'independent full global mix listening required before master PCM read')
        need(aid in PC.selected(B[p]),'global PCM does not select exact approved whole-source admission')
    MA.active(mode);return aid,q,t
def derive(m,c,rec,s,g,mode,declared):
    aid,q,t=preflight(m,c.root,c.project,mode,declared,s);declared_scope(c.project,mode,declared,s,g,rec)
    ids=[i for i in s if rec[i][1]['kind']!='code'];need(all(not a['draft'] for _,a in rec.values()),'diagnostic ancestry cannot enter global audio execution')
    PC.approved(c,m,ids+[i for i in g if rec[i][1]['kind']!='code'])
    from gateset import Ctx
    with MA.stage_scope(m,c.project,A.MODE,A.declaration(aid)):
        F=A.gate(Ctx(c.root,c.project,rec[aid][0],m=m,id=aid));PC.wait([(x['rule'],x['verdict']) for x in F]==[('GAA-01','PASS')],'current independently approved whole-source admission held')
    MA.active(mode)
    if mode==PCM:return compose(m,c.project,declared,q,rec,[i for i in ids if i!=aid])
    pi=next(i for i in ids if rec[i][1]['kind']==PCM);ap=RT.pin(rec,aid);pp=RT.pin(rec,pi)
    with MA.stage_scope(m,c.project,PCM,declaration(PCM,pi)):
        F=gate(Ctx(c.root,c.project,rec[pi][0],m=m,id=pi));PC.wait([(x['rule'],x['verdict']) for x in F]==[('GAM-01','PASS')],'global PCM exact source replay held')
    MA.active(mode)
    pcm=SR.pcm_proof(SM.read(rec[pi][0],pp['sha256']));v=m.verdict(pi,LISTEN,LISTEN_RULES)
    expected=listening_witness(q,ap,pcm,pp,t,v['evidence'][0]['witness']['review'])
    listener=A.independent(m,pi,LISTEN,LISTEN_RULES,expected)
    return W.canon(dict(**({k:q[k] for k in ('origin','source_work','metric_work','chapter_scope_sha256','assembly_sha256','normalized','chapter_record','canonical_panels','credit_only_panels')} if q.get('origin')=='canonical-chapter-panels' else {}),format=rules(MASTER),authority='CURRENT_APPROVED_GLOBAL_SCENE_PCM_AND_INDEPENDENT_LISTENING_ONLY_NO_MUX_OR_RELEASE',source=q['source'],reading=q['reading'],source_event=q['source_event'],source_scope_sha256=q['source_scope_sha256'],join_sha256=q['join_sha256'],global_native_range=q['global_native_range'],global_samples=q['global_samples'],sample_rate=48000,channels=2,rates=[24,48,60],admission=ap,pcm=pp,pcm_measurement=pcm,scene_clocks=[dict(scene=s['scene'],global_native_range=s['global_native_range'],global_samples=s['global_samples'],effects_master=s['local_effects_master']) for s in q['scenes']],original_narrator=q['original_narrator'],transition_review=t,independent_listening=listener,actual_mix_verified=True,production_release=False))+b'\n'
def stage_metadata(m,root,project,selected,guards,output,declared,*,mode,approved_media=False):
    need(mode in MODES and approved_media is True,'explicit separate signed whole-source audio mode required')
    preflight(m,root,project,mode,declared,selected)
    folder=CW.attempt_folder(m,output);live,c,rec=TREE.selected_tree(m,root,project,selected,guards)
    raw=derive(live,c,rec,selected,guards,mode,declared)
    def fresh():
        n,ct,re=TREE.selected_tree(live,root,project,selected,guards);need(re==rec and n.d==live.d,'whole-source PCM/review ancestry changed')
    fresh();MA.active(mode);W.atomic_output(folder,{declared['path']:raw});f=folder/declared['path']
    try:fresh();need(f.read_bytes()==raw,'whole-source audio output changed')
    except Exception:
        if f.is_file() and not f.is_symlink() and f.read_bytes()==raw:f.unlink()
        raise
    from studio import scene_runtime_receipts as RR
    return RR.build(mode,False,declared,raw,rec,selected,guards)
def gate(c):
    a=c.m.d['artifacts'][c.id];mode=a['kind'];rule='GAM-01' if mode==PCM else 'GAM-02'
    def row(v,msg):return dict(rule=rule,verdict=v,entity=c.id,shot='all',unit='artifact',units=[c.id] if v=='PASS' else [],missing_units=[] if v=='PASS' else [c.id],observed=str(msg)[:300],expected='exact actual whole-source PCM arithmetic and independently reviewed transitions/listening; no final film release',evidence=dict(kind='measured',source='actual exact independently approved input sources and full PCM replay',checker=WORKER,checker_version=rules(mode),artifact=c.id,version=a['version'],fingerprint=a['fp'],sha256=a['sha256']))
    try:
        need(mode in MODES and not a['draft'],'new non-draft global audio output role required')
        o=declaration(mode,c.id);s=PC.selected(a);g=PC.guarded(a);preflight(c.m,c.root,c.project,mode,o,s)
        m=Manifest(c.m.path,project=c.m.project,trust=c.m.trust);rec=PC.exact(m,c,c.id);need(rec[c.id][1]==a,'stale whole-source audio output')
        st=declared_scope(c.project,mode,o,s,g,rec);rel=Path(a['path']);want=Path(o['path']);scoped=rel.parts==want.parts or (len(rel.parts)==len(want.parts)+3 and rel.parts[:2]==('.store',st['id']) and rel.parts[3:]==want.parts)
        need(not rel.is_absolute() and '..' not in rel.parts and scoped and rec[c.id][0]==m.root.resolve()/rel==Path(c.file).resolve(),'foreign whole-source audio output path')
        d=derive(m,c,rec,s,g,mode,o);need(c.file.read_bytes()==d,'whole-source output != actual deterministic source replay')
        need(PC.exact(Manifest(m.path,project=m.project,trust=m.trust),c,c.id)==rec,'whole-source output source/review changed')
        return [row('PASS','exact actual global PCM deterministic source composition; independent full listening separate' if mode==PCM else 'exact actual global PCM and independent source scene/cut/listening proof; no audiovisual release')]
    except (PC.Hold,MA.Refused) as e:return [row('NEEDS REVIEW',e)]
    except (Exception,SystemExit) as e:return [row('FAIL',e)]
REGISTRY=[dict(id=i,family='typed-scene-runtime-sound',department='sound',purpose=p,applies_to=['studio'],inputs=[A.KIND,'sound-worker-pcm',G.AUDIO,PCM],unit='artifact',tolerance='exact canonical source sample mapping and original narrator once, zero protected effect, no gain/clipping',tolerance_source='independent actual local effect PCM, original narrator and whole-source transition/listening approval',severity='blocking',checker=WORKER+':gate',controls=[],no_control_reason='actual approved source/PCM and independent enrolled listening not authorized; metadata only',faults=['scene_global_audio_mix:test_two_source_mappings','scene_global_audio_mix:test_no_scope']) for i,p in [('GAM-01','actual global PCM deterministic exact source composition'),('GAM-02','actual global PCM independently listened current whole-source master')]]
