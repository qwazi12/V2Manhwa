"""Future exact whole-source visual-only clip and independent decoded master.

No invocation on import. Only ordinary signed private stage scope can copy
current local clips or use the isolated, pinned codec. All local visual and
source authority remains unchanged; no whole-source artistic transition
review, audio, mux approval, or release is claimed by either mode.
"""
import shutil,tempfile,time
from collections import Counter
from fractions import Fraction
from pathlib import Path
from manifest import Manifest
from film import scene_global_visual_admission as V,visual_video as VV,mux_coordinator as MC
from finish import production_cels as PC,production_cel_worker as CW
from assets import design_adoption as DA
from motion import worker as W
from studio import media_authority as MA,role_output as RO,signer as SG
from world import precipitation_coordinator as TREE
WORKER='film/scene_global_visual_master.py'
CLIP='scene-global-visual-clip';MASTER='approved-scene-global-visual-master';MODES=(CLIP,MASTER)
CLIP_RULE=CLIP+'-1';MASTER_RULE=MASTER+'-1'
need=PC.need;hold=PC.wait

def declaration(mode,i,rate):
    need(mode in MODES and PC.AD.ident(i) and type(rate) is int and rate in V.RATES,'invalid exact whole-source visual declaration')
    base=f'global-visual-{rate}.mov' if mode==CLIP else 'global-visual-master.json'
    return dict(id=i,kind=mode,path=RO.scoped(i,base),fps=rate)
def roles(mode,kinds):
    q=Counter(kinds)
    if mode==CLIP:
        return any(q[k]>=1 and q==Counter({V.KIND:1,k:q[k]}) for k in ('video',V.PROP_VIDEO))
    return mode==MASTER and q==Counter({V.KIND:1,CLIP:1})

def prop_clip_inputs(stages,chosen,rate):
    """Replay the selected per-scene clip order using declarations only.

    A count and an fps match alone permit swapping scenes or replacing an
    admitted clip with another production from the same rate.
    """
    from film import ordinary_prop_visual_video as PV
    need(type(rate) is int and rate in V.RATES and len(chosen)>1 and
         len(set(chosen))==len(chosen),'invalid prop global clip selection')
    by={}
    for st in stages:
        for o in st.get('makes',[]):
            need(o['id'] not in by,'ambiguous declared visual role')
            by[o['id']]=st,o
    ai=chosen[0]
    need(ai in by,'missing selected global visual admission')
    a,o=by[ai]
    ids=a.get('inputs',[])
    need(o==V.declaration(ai) and a['makes']==[o] and not a.get('diagnostic')
         and not a.get('guard_inputs') and a.get('run')==['{py}',V.WORKER,V.MODE]
         and len(ids)==len(set(ids)) and set(ids)<=by.keys(),
         'missing or foreign exact prop visual admission producer')
    kinds={i:by[i][1]['kind'] for i in ids}
    need(V.roles(kinds.values(),profile='ordinary-prop'),'typed prop visual admission required')
    videos={};sources={}
    required=Counter([V.PROP_CANDIDATE,'motion','shot-plan',PV.OPA.ALL])
    for i,k in kinds.items():
        if k!=V.PROP_VIDEO:continue
        st,o=by[i]
        inputs=st.get('inputs',[])
        need(st.get('run')==['{py}',PV.WORKER,PV.MODE] and not st.get('diagnostic')
             and not st.get('guard_inputs') and st['makes']==[PV.declaration(o)]
             and set(inputs)<=by.keys() and Counter(by[j][1]['kind'] for j in inputs)==required,
             'foreign local prop visual clip producer')
        videos[i]=o['fps']
        sources[i]={by[j][1]['kind']:j for j in inputs}
    motions=[i for i,k in kinds.items() if k=='motion']
    shots=[i for i,k in kinds.items() if k=='shot-plan']
    expected=[ai];used=set()
    for i,k in kinds.items():
        if k!=V.PROP_RENDERED:continue
        st,o=by[i]
        inputs=st.get('inputs',[])
        local=[j for j in inputs if j in by and by[j][1]['kind']==V.PROP_VIDEO]
        need(st.get('run')==['{py}',PV.B.WORKER,k] and not st.get('diagnostic')
             and st['makes']==[PV.B.declaration(k,i)]
             and set(local)<=videos.keys()
             and sorted(videos[j] for j in local)==sorted(V.RATES) and not used.intersection(local),
             'missing, repeated or foreign exact local prop visual rate')
        src=sources[local[0]]
        index=len(expected)-1
        need(all(sources[j]==src for j in local) and src['motion']==motions[index]
             and src['shot-plan']==shots[index]
             and {src['motion'],src[V.PROP_CANDIDATE],src[PV.OPA.ALL]}<=set(inputs),
             'local prop clip does not belong to this exact scene and candidate')
        used.update(local)
        expected.extend(j for j in local if videos[j]==rate)
    need(used==set(videos) and list(chosen)==expected,
         'missing, swapped or substituted admitted source-local prop clips')
    return True

def role_ids(rec,s,g,mode):
    ids=[i for i in s if rec[i][1]['kind']!='code']
    need(roles(mode,(rec[i][1]['kind'] for i in ids)) and not [i for i in g if rec[i][1]['kind']!='code'] and len(ids)==len(set(ids)) and all(a.get('draft') is False for _,a in rec.values()),'exact non-draft selected whole-source visual media roles required')
    return ids
def registered_scope(project,o,s,g,rec):
    mode=o['kind'];need(o==declaration(mode,o['id'],o['fps']),'wrong artifact-ID scoped whole visual output')
    hs=[st for st in project['stages'] if st.get('run')==['{py}',WORKER,mode] and st.get('makes')==[o]]
    need(len(hs)==1 and not hs[0].get('diagnostic') and hs[0].get('inputs')==role_ids(rec,s,g,mode) and not hs[0].get('guard_inputs'),'exact ordered signed whole-source visual media declaration required')
    return hs[0]
def _clip_kind(a):
    if 'visual_profile' not in a:
        for s in a['scenes']:
            need(s.get('roles',{}).get('rendered',{}).get('kind')!=V.PROP_RENDERED
                 and s.get('candidate',{}).get('kind')!=V.PROP_CANDIDATE
                 and all(z['clip']['kind']!=V.PROP_VIDEO for z in s['rates'].values()),
                 'ordinary-prop source cannot omit its visual profile')
        return 'video'
    need(a['visual_profile']=='ordinary-prop' and 'origin' not in a,
         'unknown or mixed whole visual profile')
    V.fullpin(a['source_work'],V.M.KIND)
    V.fullpin(a['source'],'story-source')
    V.fullpin(a['reading'],'story-reading')
    rates={str(r) for r in V.RATES}
    need(set(a['rates'])==set(a['clock']['exports'])==rates,'missing prop delivery rate')
    used=set()
    for s in a['scenes']:
        need(set(s['rates'])==rates,'missing local prop delivery rate')
        pins=[V.fullpin(s['roles']['rendered'],V.PROP_RENDERED),
              V.fullpin(s['candidate'],V.PROP_CANDIDATE),
              *(V.fullpin(s['rates'][k]['clip'],V.PROP_VIDEO) for k in rates)]
        for p in pins:
            need(p['id'] not in used,'duplicate prop visual identity across scenes or rates')
            used.add(p['id'])
    return V.PROP_VIDEO

def expected_rows(admission,rate):
    """Pure complete expected RGB/PTS roster, no actual frame decoding."""
    need(admission['format']==V.RULES and admission['authority']=='EXACT_CURRENT_LOCAL_VISUAL_SOURCE_ASSEMBLY_ADMISSION_ONLY' and admission['actual_video_written'] is False and admission['whole_video_decoded'] is False and admission['whole_visual_reviewed'] is False and admission['audio_verified'] is False and admission['production_release'] is False and type(rate) is int and rate in V.RATES,'wrong current complete visual admission scope')
    kind=_clip_kind(admission)
    if admission.get('origin')=='canonical-chapter-panels':V.verify_chapter_frames(admission,rate)
    if kind==V.PROP_VIDEO:V.verify_prop_frames(admission,rate)
    k=str(rate);rows=[];scene_ids=set();cursor=0;clips=set();native=0
    w,h=admission['canvas'];need(type(w) is int and type(h) is int and w>0 and h>0,'invalid exact visual assembly canvas')
    for s in admission['scenes']:
        z=s['rates'][k];lo,hi=z['destination_frames'];nl,nh=s['global_native_range'];p=V.fullpin(z['clip'],kind);need(p['id'] not in clips and s['scene'] not in scene_ids and type(lo) is type(hi) is int and lo==cursor and lo<hi and nl==native and nh>nl and [nl,nh]==z['global_native_range'] and z['native_step']==240//rate and [nl,nh]==[lo*z['native_step'],hi*z['native_step']] and z['source_frames']==[0,hi-lo] and z['source_native_range']==[0,nh-nl],'foreign/duplicate/missing scoped source scene/clip')
        need(z['frame_count']==hi-lo==len(z['ordered_bgr_sha256']) and all(PC.hx(x) for x in z['ordered_bgr_sha256']) and z['frame_roster_sha256']==V.hashrows(z['ordered_bgr_sha256']),'invalid exact per-scene ordered BGR roster')
        clips.add(p['id']);scene_ids.add(s['scene']);rows.extend(dict(decoded_bgr_sha256=x) for x in z['ordered_bgr_sha256']);cursor=hi;native=nh
    duration=Fraction(cursor,rate);r=admission['rates'][k]
    need(rows and cursor<=VV.MAX_FRAMES and r['frames']==cursor and r['fps']==[rate,1] and r['native_step']==240//rate and Fraction(*r['duration'])==duration and admission['clock']['exports'][k]==cursor and admission['global_native_range']==[0,native] and admission['global_samples']==[0,native*200],'exact global visual terminal/clock mismatch')
    return [w,h],rows

def ordered_clips(expected, actual):
    need(actual == expected and len({p['id'] for p in actual}) == len(expected),
         'missing, stale, repeated or reordered source-local visual clips')

def _prop_sources(project,m,rec,ids,o,ai):
    """Check the actual direct clip inputs again for the separate master."""
    from film import ordinary_prop_visual_video as PV
    MA.require(m,project,o['kind'],o)
    rate=o['fps']
    if o['kind']==MASTER:
        ci=next(i for i in ids if rec[i][1]['kind']==CLIP)
        output=declaration(CLIP,ci,rate)
        MA.require(m,project,CLIP,output)
        selected=PC.selected(rec[ci][1])
        registered_scope(project,output,selected,PC.guarded(rec[ci][1]),rec)
        ids=role_ids(rec,selected,PC.guarded(rec[ci][1]),CLIP)
    need(ids[0]==ai,'foreign whole-source prop clip admission lineage')
    prop_clip_inputs(project['stages'],ids,rate)
    MA.require(m,project,V.MODE,V.declaration(ai))
    for i in ids[1:]:
        try:d=PV.HA.require_read_scope(m,project,i,PV.WORKER,PV.MODE)
        except PV.HA.Hold as e:raise PC.Hold('current owner-authorized local prop clip required') from e
        need(PV.declaration(d)['fps']==rate,'wrong authorized prop clip delivery rate')
        PV.B.live_gate(m,rec,i,'delivered',PV.RULES,['PVV-01'])

def scope(c,m,rec,s,g,o):
    mode=o['kind'];MA.active(mode);registered_scope(c.project,o,s,g,rec);ids=role_ids(rec,s,g,mode)
    ai=next(i for i in ids if rec[i][1]['kind']==V.KIND)
    prop=c.project.get('render_mode')=='ordinary-prop'
    if mode==CLIP:
        need(all(rec[i][1]['kind']==(V.PROP_VIDEO if prop else 'video') for i in ids if i!=ai),
             'wrong source-local visual clip profile')
    if prop:_prop_sources(c.project,m,rec,ids,o,ai)
    PC.approved(c,m,ids);a=V.read(rec,ai)
    need(prop==('visual_profile' in a),'foreign whole-source visual admission profile')
    need(a['source_event']==m.d['source']['event'] and m.source_ok(),'foreign current whole-source visual admission grant');hold(DA.approved_live(m,ai,'global-visual-admission'),'current independent whole-source visual admission witness missing')
    size,rows=expected_rows(a,o['fps']);expected=[x['rates'][str(o['fps'])]['clip'] for x in a['scenes']]
    if mode==CLIP:
        ordered_clips(expected,[V.pins(rec,i) for i in ids if i!=ai])
        for x in expected:hold(DA.approved_live(m,x['id'],'delivered'),'current independently decoded local visual clip missing')
        return ai,a,size,rows,expected
    ci=next(i for i in ids if rec[i][1]['kind']==CLIP);hold(DA.approved_live(m,ci,'global-visual-clip'),'current independently decoded whole visual clip gate missing')
    d=RO.declared_output(c.project,ci,CLIP);need(d==declaration(CLIP,ci,o['fps']),'foreign whole-source actual clip rate or path')
    actual=[i for i in PC.selected(rec[ci][1]) if rec[i][1]['kind']!='code']
    need(actual.count(ai)==1,'foreign exact whole-source clip/admission role lineage')
    ordered_clips(expected,[V.pins(rec,i) for i in actual if i!=ai])
    return ai,a,size,rows,V.pins(rec,ci)

def concat_command(exe,rate,output):
    """Fixed private input roster only: use actual ordinal decoded frames and
    exact global rational PTS, never the demuxer's accumulated rounded cut
    times; independent post-decode checks reject any drop/duplicate/order."""
    need(type(rate) is int and rate in V.RATES and isinstance(exe,str) and Path(exe).is_absolute(),'wrong exact codec executable/rate')
    return [exe,'-nostdin','-v','error','-n','-protocol_whitelist','file,pipe','-f','concat','-safe','1','-i','concat.txt','-map','0:v:0','-an','-sn','-dn','-map_metadata','-1','-map_chapters','-1','-vf',f'settb=1/24000,setpts=N*{24000//rate}','-c:v','libx264rgb','-crf','0','-pix_fmt','rgb24','-fps_mode','passthrough','-video_track_timescale','24000','-f','mov',str(output)]
def concat_list(n):
    need(type(n) is int and 0<n<=VV.MAX_FRAMES,'invalid source clip count')
    return ('ffconcat version 1.0\n'+''.join(f'file s{i}.mov\n' for i in range(n))).encode('ascii')
def private_copy(src,dst,pin,mode):
    MA.active(mode);src=Path(src);dst=Path(dst);need(src.resolve()==src and src.is_file() and not src.is_symlink() and dst.resolve()==dst and not dst.exists(),'unsafe actual registered visual copy path')
    before=MC.MW._file_identity(src);need(before['sha256']==pin['sha256'],'actual current source visual bytes differ')
    with src.open('rb') as f,dst.open('xb') as out:shutil.copyfileobj(f,out)
    need(MC.MW._file_identity(src)==before==MC.MW._file_identity(dst),'source visual clip changed during private copy')
    return before

def descriptor(a,ap,cp,rate,identity,tool_pins,source_scope_sha256):
    """Contract shape only. Called by actual separate master readback,
    never a self-sufficient decoder or verifier."""
    size,rows=expected_rows(a,rate);V.fullpin(ap,V.KIND);V.fullpin(cp,CLIP)
    if 'visual_profile' in a:
        need(ap['id']!=cp['id'] and ap['sha256']==W.sha(W.canon(a)+b'\n'),
             'changed whole-source prop admission or substituted clip identity')
    need(type(identity) is dict and set(identity)=={'sha256','bytes'} and identity['sha256']==cp['sha256'] and type(identity['bytes']) is int and identity['bytes']>0 and PC.hx(source_scope_sha256),'wrong measured current global visual clip identity/scope')
    n=len(rows);hashes=[r['decoded_bgr_sha256'] for r in rows]
    return dict(**({'visual_profile':a['visual_profile']} if 'visual_profile' in a else {}),**({k:a[k] for k in ('origin','normalized','chapter_record','metric_work','chapter_scope_sha256','canonical_panels','credit_only_panels',*(['narration_timing','narration_clock_binding','original_narrator_clock_verified'] if 'narration_timing' in a else []))} if a.get('origin')=='canonical-chapter-panels' else {}),format=MASTER_RULE,authority='CURRENT_INDEPENDENT_DECODED_VISUAL_MASTER_INPUT_ONLY',admission=ap,clip=cp,source=a['source'],reading=a['reading'],source_event=a['source_event'],source_scope_sha256=source_scope_sha256,source_work=a['source_work'],join_sha256=a['join_sha256'],assembly_sha256=a['assembly_sha256'],global_native_range=a['global_native_range'],global_samples=a['global_samples'],rate=[rate,1],size=size,frames_n=n,frames_sha256=a['rates'][str(rate)]['ordered_frame_roster_sha256'],measurement=dict(clip_identity=identity,ordered_decoded_bgr_sha256=V.hashrows(hashes),pts_roster_sha256=V.hashrows([[i*24000//rate,24000//rate] for i in range(n)]),streams=1,pixel_format='decoded-bgr24',time_base=[1,24000],codec_tools_sha256=SG.digest(tool_pins)),cut_review=a['cut_review'],actual_video_decoded=True,visual_reviewed=False,audio_verified=False,production_release=False)

def stage_clip(m,root,project,s,g,output,declared,*,approved_media=False,timeout=1800):
    need(approved_media is True,'exact separate signed private whole-source visual assembly scope required');MA.active(CLIP);MA.require(m,project,CLIP,declared)
    folder=CW.attempt_folder(m,output);live,c,rec=TREE.selected_tree(m,root,project,s,g);ai,a,size,rows,clips=scope(c,live,rec,s,g,declared);tools=VV.active_tools(CLIP);deadline=time.monotonic()+min(timeout,1800);out=MC.target(folder,declared)
    with tempfile.TemporaryDirectory() as tmp:
        private=Path(tmp).resolve()
        for ix,p in enumerate(clips):
            movie=private/f's{ix}.mov';private_copy(rec[p['id']][0],movie,p,CLIP)
            local=[dict(decoded_bgr_sha256=x) for x in a['scenes'][ix]['rates'][str(declared['fps'])]['ordered_bgr_sha256']]
            VV.readback(private,movie,tools,declared['fps'],size,local,deadline,mode=CLIP)
        (private/'concat.txt').write_bytes(concat_list(len(clips)));movie=private/'whole.mov'
        VV.isolated(concat_command(tools['ffmpeg']['path'],declared['fps'],movie),private,tools,deadline,mode=CLIP)
        actual=VV.readback(private,movie,tools,declared['fps'],size,rows,deadline,mode=CLIP)
        CW.snapshot_same(live,c,rec,s,g);MA.active(CLIP);MC.create_parent(folder,out)
        with movie.open('rb') as f,out.open('xb') as dst:shutil.copyfileobj(f,dst)
        need(MC.MW._file_identity(out)==actual,'published whole-source visual clip differs from independently decoded bytes')
    MC.assert_only(folder,out);CW.snapshot_same(live,c,rec,s,g)
    return MC.result(CLIP,rec,s,g,declared,actual)

def readback(c,m,rec,s,g,o):
    ai,a,size,rows,cp=scope(c,m,rec,s,g,o);tools=VV.active_tools(MASTER);deadline=time.monotonic()+1800
    with tempfile.TemporaryDirectory() as tmp:
        p=Path(tmp).resolve();movie=p/'whole.mov';private_copy(rec[cp['id']][0],movie,cp,MASTER)
        identity=VV.readback(p,movie,tools,o['fps'],size,rows,deadline,mode=MASTER)
    return descriptor(a,V.pins(rec,ai),cp,o['fps'],identity,tools,SG.digest(m.source_scope()))

def stage_metadata(m,root,project,s,g,output,declared,*,approved_media=False):
    need(approved_media is True,'exact separately signed private decoded whole-source visual master scope required');MA.active(MASTER);MA.require(m,project,MASTER,declared)
    folder=CW.attempt_folder(m,output);live,c,rec=TREE.selected_tree(m,root,project,s,g);d=readback(c,live,rec,s,g,declared);CW.snapshot_same(live,c,rec,s,g);raw=W.canon(d)+b'\n';W.atomic_output(folder,{declared['path']:raw});f=folder/declared['path']
    try:CW.snapshot_same(live,c,rec,s,g);need(f.read_bytes()==raw,'global visual master metadata changed')
    except Exception:
        if f.is_file() and not f.is_symlink() and f.read_bytes()==raw:f.unlink()
        raise
    from studio import scene_runtime_receipts as REC
    return REC.build(MASTER,False,declared,raw,rec,s,g)

def gate(c):
    a=c.m.d['artifacts'][c.id];mode=a['kind'];rule='TSGVC-01' if mode==CLIP else 'TSGVM-01';ver=CLIP_RULE if mode==CLIP else MASTER_RULE
    def row(v,msg):return [dict(rule=rule,verdict=v,entity=c.id,shot='all',unit='artifact',units=[c.id] if v=='PASS' else [],missing_units=[] if v=='PASS' else [c.id],observed=str(msg)[:300],expected='exact actual independent whole visual RGB/PTS decoding; actual transition/visual review/audio/release separate',evidence=dict(kind='declared' if v=='NEEDS REVIEW' else 'measured',source='isolated pinned codec actual readback against complete independent local BGR pixels and original source clock',checker=WORKER,checker_version=ver,artifact=c.id,version=a['version'],fingerprint=a['fp'],sha256=a['sha256']))]
    try:
        need(mode in MODES and a['draft'] is False,'wrong actual whole visual kind');MA.active(mode);o=RO.declared_output(c.project,c.id,mode);need(o==declaration(mode,c.id,o['fps']),'wrong exact global visual output');MA.require(c.m,c.project,mode,o)
        m=Manifest(c.m.path,project=c.m.project,trust=c.m.trust);rec=PC.exact(m,c,c.id);s=PC.selected(a);g=PC.guarded(a);st=registered_scope(c.project,o,s,g,rec);rel=Path(a['path']);want=Path(o['path']);scoped=rel.parts==want.parts or (len(rel.parts)==len(want.parts)+3 and rel.parts[:2]==('.store',st['id']) and rel.parts[3:]==want.parts)
        need(rec[c.id][1]==a and scoped and not rel.is_absolute() and '..' not in rel.parts and rec[c.id][0]==m.root.resolve()/rel==Path(c.file).resolve(),'foreign global visual output path')
        if mode==CLIP:
            ai,d,size,rows,clips=scope(c,m,rec,s,g,o);tools=VV.active_tools(CLIP)
            with tempfile.TemporaryDirectory() as tmp:
                p=Path(tmp).resolve();movie=p/'whole.mov';private_copy(c.file,movie,V.pins(rec,c.id),CLIP);VV.readback(p,movie,tools,o['fps'],size,rows,time.monotonic()+1800,mode=CLIP)
        else:
            d=readback(c,m,rec,s,g,o);need(c.file.read_bytes()==W.canon(d)+b'\n','foreign independently decoded whole visual master evidence')
        need(PC.exact(Manifest(m.path,project=m.project,trust=m.trust),c,c.id)==rec,'current whole visual source changed')
        return row('PASS','all actual independently decoded whole-source RGB/PTS rows exactly match local current source order; no global visual/audio approval')
    except (PC.Hold,MA.Refused) as e:return row('NEEDS REVIEW',e)
    except (Exception,SystemExit) as e:return row('FAIL',e)
REGISTRY=[dict(id=i,family='source-global-visual-master',department='final',purpose=p,applies_to=['studio'],inputs=[V.KIND,'video',V.PROP_VIDEO,CLIP],unit='artifact',tolerance='exact complete independently decoded RGB hashes and global source PTS, no inferred visual review',tolerance_source='actual exact current locally approved visual input and isolated independent codec',severity='blocking',checker=WORKER+':gate',controls=[],no_control_reason='actual authorized whole-source media and isolated codec not enrolled or run',faults=['scene_global_visual_master:test_exact_two_source_clip_descriptor','scene_global_visual_master:test_no_private_scope']) for i,p in [('TSGVC-01','exact whole-source visual-only lossless clip'),('TSGVM-01','separate independently decoded whole-source visual-master metadata')]]
