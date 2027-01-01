"""Whole-source visual-only composition admission for ordinary source-local
scenes. All selected inputs must already have current independent local
visual and native clock witnesses. This stage reads metadata under a
separately authorized scope; it neither decodes nor produces a film, approves
a cross-cut, changes source timing, mixes audio, or grants release.
"""
from collections import Counter
from fractions import Fraction
from pathlib import Path
from manifest import Manifest
from plan import scene_metric_work as M,story_scene_assembly as SA,story_scene_jobs as J,story_scene_join as JOIN,schema as X
from studio import media_authority as MA,role_output as RO,native_obligation_intent as NOI,scene_ordinary_plan as OP
from motion import worker as W,scene_runtime as RT
from assets import scene_ordinary_actor_binding as AB,design_adoption as DA
from finish import production_cels as PC,production_cel_worker as CW
from film import visual_video as VV
from render import proof_on_record as RPO
from world import precipitation_coordinator as TREE
from grey3d.motion3_clock import MotionClock
WORKER='film/scene_global_visual_admission.py';MODE=KIND='approved-scene-global-visual-admission';RULES=MODE+'-1'
RATES=(24,48,60);LOCAL=('plan-2','motion','camera','shot-plan',NOI.KIND,'rendered')
need=PC.need;hold=PC.wait
def declaration(i):
    need(PC.AD.ident(i),'invalid whole-source visual output ID');return dict(id=i,kind=KIND,path=RO.scoped(i,KIND+'.json'))
def roles(kinds):
    q=Counter(kinds);n=q.pop('plan-2',0)
    return n>=1 and q==Counter({M.KIND:1,**{k:n for k in LOCAL if k!='plan-2'},'video':3*n})
def fullpin(p,k=None):
    need(type(p) is dict and set(p)=={'id','kind','version','fp','sha256'} and type(p['id']) is str and p['id'] and type(p['version']) is int and p['version']>=1 and W.ishex(p['fp']) and W.ishex(p['sha256']) and (k is None or p['kind']==k),'invalid exact registered visual role pin');return p
def hashrows(rows):return W.sha(W.canon(rows))
def pins(rec,i):return fullpin(PC.pin(rec[i][1]))
def selected(rec,i,k):return [x['id'] for x in rec[i][1]['parents'] if rec[x['id']][1]['kind']==k]
def only(rec,i,k):
    rows=selected(rec,i,k);need(len(rows)==1,'exact selected '+k+' required');return rows[0]
def read(rec,i):return W.exact_json(rec[i][0].read_bytes(),'exact whole-source visual metadata role')
def exact_parents(rec,i,k,wanted):
    a=selected(rec,i,k);need(len(a)==len(set(a)) and set(a)==set(wanted),'foreign/guard-only exact local '+k+' lineage')

def scope(source,reading,sourcepin,readingpin,metric,mp,locals):
    """Independent pure metadata and exact ordered-frame assembly kernel.
    Actual local witnessed authority belongs to derive(), never this utility.
    Every rate carries its own contiguous source-native export addresses;
    the terminal physical sample is not an additional delivered frame.
    """
    fullpin(sourcepin,'story-source');fullpin(readingpin,'story-reading');fullpin(mp,M.KIND)
    A=SA.compile(source,reading);jobs=J.compile(source,reading,A);join=JOIN.compile(source,reading,A,jobs)
    need(metric['format']==M.RULES and metric['authority']=='EXACT_SOURCE_INTRINSIC_TO_LOCAL_METRIC_PROCUREMENT_ONLY' and metric['production_release'] is False and metric['source']==sourcepin and metric['reading']==readingpin and metric['assembly_sha256']==A['assembly_sha256'] and metric['clock']==A['clock'],'foreign current original source/metric scene clock')
    need([r['scene'] for r in metric['scenes']]==[s['id'] for s in A['scenes']]==[r['scene'] for r in locals],'missing, reordered, duplicate or foreign local visual scene')
    clock=A['clock'];native_end=clock['native_samples']-1;need(clock['native_hz']==240 and native_end==clock['plan_frames']*10,'unsupported original source global clock')
    need(set(clock['exports'])=={str(r) for r in RATES} and all(type(clock['exports'][str(r)]) is int and 0<clock['exports'][str(r)]<=VV.MAX_FRAMES for r in RATES),'wrong bounded complete global delivery rates')
    out=[];used=set();end=0;canvas=None;rate_digests={str(r):[] for r in RATES}
    for a,j,ms,L in zip(A['scenes'],jobs['scenes'],metric['scenes'],locals):
        sid=a['id'];lo,hi=a['window']['native_range'];n=hi-lo;need(lo==end and 0<=lo<hi<=native_end and ms['scene_job_sha256']==j['job_sha256'] and ms['source_location']==j['location'] and ms['global_frames']==a['global_frames'] and ms['native_range']==[lo,hi] and ms['source_units']==j['source_units'] and ms['source_events']==j['source_events'] and ms['source_plan_sha256']==a['plan']['plan_sha256'],'foreign source scene work partition');end=hi
        keys={'scene','pins','runtime','plan','motion','camera','shots','intent','rendered','candidate','request','clips','candidate_pin','request_pin','binding'}
        need(set(L)==keys and set(L['pins'])=={'runtime','plan','motion','camera','shots','intent','rendered','binding'},'wrong exact local visual record')
        p=L['pins'];kinds={'runtime':RT.PLAN,'plan':'plan-2','motion':'motion','camera':'camera','shots':'shot-plan','intent':NOI.KIND,'rendered':'rendered','binding':AB.KIND}
        for k,v in kinds.items():fullpin(p[k],v)
        fullpin(L['candidate_pin'],'bloodshot-render-candidate');fullpin(L['request_pin'],'renderrequest')
        # Source-local plan scope independently replayed, not a local alias
        # or a different clip that happens to have equal duration/pixels.
        P=OP.scope(L['runtime'],p['runtime'],source,reading,metric['source_event'])
        need(P==L['plan']==a['plan'] and p['plan']['sha256']==W.sha(W.canon(P)) and L['runtime']['scope']['work']==mp,'foreign approved runtime plan or metric source')
        b=L['binding'];need(b['format']==AB.RULES and b['scene']==sid and b['plan']==p['plan'] and b['runtime_plan']==p['runtime'] and b['source_event']==metric['source_event'] and b['work']==mp and b['global_frames']==a['global_frames'] and b['native_range']==[lo,hi] and b['source_units']==j['source_units'] and b['source_events']==j['source_events'] and b['production_release'] is False,'foreign current source actor binding/local scene')
        motion=L['motion'];cam=L['camera'];shots=L['shots'];noi=L['intent'];rend=L['rendered'];candidate=L['candidate'];Q=L['request'];C=MotionClock.from_motion(motion)
        need(motion['format']=='motion-3' and C.hz==240 and C.terminal_i==n and cam['format']=='camera-1' and cam['samples_n']==C.samples_n and cam['hz']==[240,1],'foreign local movement/camera clock')
        expected_shots=[dict(id=x['local_shot'],i=[x['window']['native_range'][0]-lo,x['window']['native_range'][1]-lo]) for x in A['global_shots'] if x['scene']==sid]
        marker=shots.get('local_audio_scope',{});need(marker.get('scene')==sid and marker.get('source_event')==metric['source_event'] and marker.get('local_samples')==[0,n*200] and marker.get('global_samples')==[lo*200,hi*200] and marker.get('global_narration') in ('spoken','wordless') and marker.get('local_voice_authorized') is False and shots['narration']==shots['dialogue']==[],'foreign local visual source/narrator partition')
        need(shots['format']=='shots-1' and shots['shots']==expected_shots and set(cam['samples'])=={x['id'] for x in expected_shots},'foreign shot/camera partition')
        need(noi['format']==NOI.RULES and noi['authority']=='NATIVE_EXPECTED_OBLIGATIONS_ONLY_NOT_MEASURED_OUTPUT' and noi['production_release'] is False and noi['roles']['plan']==p['plan'] and noi['roles']['motion']==p['motion'],'foreign local native obligation source')
        need(rend['format']=='rendered-2' and set(rend['rates'])==set(candidate['rates'])==set(noi['rates'])==set(Q['rates'])=={str(r) for r in RATES} and set(L['clips'])=={str(r) for r in RATES},'complete distinct independently observed local all-rate visual clips required')
        need(Q['inputs']['movement']['id']==p['motion']['id'] and Q['inputs']['camera']['id']==p['camera']['id'] and Q['inputs']['layerplan']['id']==noi['roles']['picture']['id'],'foreign exact local render request/camera/obligations')
        need(candidate['format']==RPO.FORMAT and candidate['authority']==RPO.CA and (candidate['request']['request_id'],candidate['request']['request_sha256'],candidate['request']['request_fp'])==(L['request_pin']['id'],L['request_pin']['sha256'],L['request_pin']['fp']) and candidate['size']==Q['size']==[cam['width'],cam['height']],'foreign actual ordinary Bloodshot candidate request/canvas')
        size=Q['size'];need(len(size)==2 and all(type(x) is int and x>0 for x in size),'invalid local canvas')
        if canvas is None:canvas=size
        need(canvas==size,'whole-source visual assembly cannot resize or add bars')
        ids=[v['id'] for v in p.values()]+[L['candidate_pin']['id'],L['request_pin']['id']]
        rate_rows={};native_pixels={}
        for rate in RATES:
            r=str(rate);clip=L['clips'][r];need(set(clip)=={'pin','path'},'wrong exact local clip metadata');cp=fullpin(clip['pin'],'video');ids.append(cp['id'])
            st=C.export_step(rate);start,stop=j['window']['exports'][r];ticks=list(C.full_export(rate));need(lo%st==hi%st==0 and start==lo//st and stop==hi//st and stop-start==len(ticks),'scene boundary off exact delivery-rate grid')
            count=len(ticks);need(noi['rates'][r]==dict(fps=rate,frames=count,clock_sha256=PC.digest(ticks)),'independent local native obligation export disagrees')
            sz,rows=VV.roster(candidate,motion,shots,Q,rate);obs=rend['rates'][r];need(sz==canvas and obs['video']==dict(path=clip['path'],sha256=cp['sha256']) and len(obs['frames'])==count,'foreign observed render clip reference or frame count')
            hashes=[];first_last=[]
            for z,f in zip(rows,obs['frames']):
                i=z['i'];pix=z['decoded_bgr_sha256'];n0=z['n'];shot=z['shot']
                need(f['format']=='parts-2' and f['fps']==[rate,1] and f['frame']==n0 and f['i']==i and f['shot']==shot and f['image']['sha256']==z['image_sha256'] and [f['image']['width'],f['image']['height']]==canvas and f['observed']['source']=='observer' and f['observed']['receipt']['picture']==z['image_sha256'] and f['observed']['receipt']['pixels']==pix,'foreign actual independently observed local frame identity')
                need(i not in native_pixels or native_pixels[i]==pix,'same physical source tick differs across delivery rates')
                native_pixels[i]=pix;hashes.append(pix);rate_digests[r].append([sid,start+n0,lo+i,shot,pix])
                if n0 in (0,count-1):first_last.append(dict(local_frame=n0,global_frame=start+n0,global_native_i=lo+i,shot=shot,picture_sha256=z['image_sha256'],pixels_sha256=pix))
            rate_rows[r]=dict(clip=cp,source_frames=[0,count],destination_frames=[start,stop],native_step=st,source_native_range=[0,n],global_native_range=[lo,hi],frame_count=count,ordered_bgr_sha256=hashes,frame_roster_sha256=hashrows(hashes),boundary_frames=first_last)
        need(len(ids)==len(set(ids)) and not used&set(ids),'duplicate or same-byte cross-scene artifact identity substitution');used.update(ids)
        out.append(dict(scene=sid,location=j['location'],source_units=j['source_units'],source_events=j['source_events'],global_frames=a['global_frames'],global_native_range=[lo,hi],global_samples=[lo*200,hi*200],roles=p,candidate=L['candidate_pin'],request=L['request_pin'],rates=rate_rows))
    need(end==native_end,'whole-source scene coverage incomplete')
    rates={}
    for r in RATES:
        k=str(r);rr=rate_digests[k];need(len(rr)==clock['exports'][k] and all(x[1]==i and x[2]==i*240//r for i,x in enumerate(rr)),'missing/duplicated/reordered global native export frame')
        rates[k]=dict(fps=[r,1],frames=len(rr),native_step=240//r,ordered_frame_roster_sha256=hashrows(rr),duration=[Fraction(len(rr),r).numerator,Fraction(len(rr),r).denominator])
    by={x['scene']:x for x in out};reviews=[]
    for c in join['cuts']:
        l,r=by[c['from_scene']],by[c['to_scene']];need(l['global_native_range'][1]==r['global_native_range'][0]==c['native_tick'],'foreign editorial source cut')
        reviews.append(dict(id='cut:'+c['id'],kind='source-cut',source=c,per_rate={str(r0):[l['rates'][str(r0)]['boundary_frames'][-1],r['rates'][str(r0)]['boundary_frames'][0]] for r0 in RATES},actual_cross_cut_reviewed=False,required='INDEPENDENT_VISUAL_BOUNDARY_REVIEW_WITH_EXACT_SOURCE_STATE_NO_INFERRED_TRANSIT'))
    for c in join['recurrences']:
        l,r=by[c['from_scene']],by[c['to_scene']];reviews.append(dict(id='return:'+c['entity']+':'+c['from_scene']+':'+c['to_scene'],kind='source-recurrence',source=c,per_rate={str(r0):[l['rates'][str(r0)]['boundary_frames'][-1],r['rates'][str(r0)]['boundary_frames'][0]] for r0 in RATES},actual_cross_cut_reviewed=False,required='INDEPENDENT_RETURN_IDENTITY_COSTUME_PROP_STATE_AND_GAP_REVIEW'))
    return dict(format=RULES,authority='EXACT_CURRENT_LOCAL_VISUAL_SOURCE_ASSEMBLY_ADMISSION_ONLY',source_work=mp,source=sourcepin,reading=readingpin,source_event=metric['source_event'],join_sha256=join['join_sha256'],assembly_sha256=A['assembly_sha256'],clock=clock,canvas=canvas,global_native_range=[0,native_end],global_samples=[0,native_end*200],scenes=out,rates=rates,cut_review=reviews,assembly_method='EXACT_LOSSLESS_ORDERED_FRAMES_NO_RESIZE_FADE_DROP_DUPLICATE_OR_RETIME',actual_video_written=False,whole_video_decoded=False,whole_visual_reviewed=False,audio_verified=False,production_release=False)

def verify_decoded_rows(intent,rate,rows):
    """Future isolated global decoder must supply its actual framehash list.
    This pure kernel validates every source-derived BGR digest and timestamp.
    It is not a codec invocation, evidence enrollment, or final visual gate."""
    need(intent['format']==RULES and intent['actual_video_written'] is False and rate in RATES,'wrong exact visual assembly source intent/rate')
    k=str(rate);expect=[pix for s in intent['scenes'] for pix in s['rates'][k]['ordered_bgr_sha256']]
    need(len(rows)==len(expect)==intent['rates'][k]['frames'],'global decoded frame count differs')
    w,h=intent['canvas']
    for n,(row,pix) in enumerate(zip(rows,expect)):
        pts,duration,bytes_n,sha=row
        need(pts==Fraction(n,rate) and duration==Fraction(1,rate) and type(bytes_n) is int and bytes_n==w*h*3 and sha==pix,'global decoded BGR/PTS differs at '+str(n))
    return hashrows(expect)

def derive(m,c,rec,s,g):
    MA.active(MODE)
    ids=[i for i in s if rec[i][1]['kind']!='code']
    need(roles(rec[i][1]['kind'] for i in ids) and not any(rec[i][1]['kind']!='code' for i in g) and all(a.get('draft') is False for _,a in rec.values()) and m.source_ok(),'exact current non-draft ordinary whole-source visual role roster required')
    PC.approved(c,m,ids)
    by={k:[i for i in ids if rec[i][1]['kind']==k] for k in (*LOCAL,M.KIND,'video')}
    mi=by[M.KIND][0];metric=read(rec,mi);mp=pins(rec,mi);si,ri=(metric[k]['id'] for k in ('source','reading'))
    need(metric['source_event']==m.d['source']['event'] and metric['source']==pins(rec,si) and metric['reading']==pins(rec,ri),'foreign original source grant/pins')
    exact_parents(rec,mi,'story-source',[si]);exact_parents(rec,mi,'story-reading',[ri])
    source,reading=read(rec,si),read(rec,ri);A=SA.compile(source,reading)
    need(set(c.project.get('fps',[]))==set(RATES),'whole-source visual assembly requires exact 24/48/60 production delivery rates')
    need(c.project.get('render_mode')=='bloodshot','standard ordinary visual admission only; explicit distinct prop/optical profile required')
    docs={};all_used={mi}
    def wants(k,owner,kind):
        q=[i for i in by[k] if owner in selected(rec,i,kind)]
        need(len(q)==1,'missing/ambiguous exact current local '+k+' for '+owner)
        return q[0]
    for pi in by['plan-2']:
        rt=only(rec,pi,RT.PLAN);runtime=read(rec,rt);sid=runtime['scope']['scene'];need(sid not in docs and runtime['scope']['work']==mp,'foreign/duplicate local runtime scene')
        hold(DA.approved_live(m,pi,'plan'),'current independent local plan witness missing')
        p=read(rec,pi);mid=wants('motion',pi,'plan-2');M0=read(rec,mid);ci=wants('camera',mid,'motion');cam=read(rec,ci);sh=wants('shot-plan',mid,'motion');shots=read(rec,sh);oi=wants(NOI.KIND,mid,'motion');noi=read(rec,oi);rei=wants('rendered',mid,'motion');rend=read(rec,rei)
        exact_parents(rec,ci,'plan-2',[pi]);exact_parents(rec,sh,'plan-2',[pi]);exact_parents(rec,oi,'plan-2',[pi]);exact_parents(rec,rei,'camera',[ci])
        bi=only(rec,mid,AB.KIND);b=read(rec,bi);exact_parents(rec,ci,AB.KIND,[bi]);AB.consumer_scope(c,m,rec,mid,M0)
        exact_parents(rec,rei,'picture-plan',[noi['roles']['picture']['id']]);cai=only(rec,rei,'bloodshot-render-candidate');cand=read(rec,cai);qi=only(rec,cai,'renderrequest');Q=read(rec,qi)
        exact_parents(rec,qi,'motion',[mid]);exact_parents(rec,qi,'camera',[ci]);exact_parents(rec,qi,'picture-plan',[noi['roles']['picture']['id']])
        # No digest-only or renderer self-certification: complete current
        # signed machine gate (includes independent RND body/scene evidence)
        # and all actual decoded local visual clip witnesses are mandatory.
        hold(DA.approved_live(m,rei,'rendered'),'current independent locally observed complete rendered gate missing')
        clips={};vids=selected(rec,rei,'video');need(len(vids)==3 and len(set(vids))==3 and set(vids)<=set(by['video']),'foreign/incomplete direct observed local visual roster')
        for vi in vids:
            hold(DA.approved_live(m,vi,'delivered'),'current independent decoded local visual video witness missing')
            o=VV.declaration(RO.declared_output(c.project,vi,'video'));r=str(o['fps']);need(r not in clips,'duplicate local visual rate')
            hs=[st for st in c.project['stages'] if st.get('makes')==[o] and st.get('run')==['{py}','film/visual_video.py',VV.MODE] and not st.get('diagnostic')]
            need(len(hs)==1,'actual typed ordinary visual-only producer required')
            exact_parents(rec,vi,'motion',[mid]);exact_parents(rec,vi,'shot-plan',[sh]);exact_parents(rec,vi,'bloodshot-render-candidate',[cai]);clips[r]=dict(pin=pins(rec,vi),path=rec[vi][0].relative_to(m.root).as_posix())
        used={pi,mid,ci,sh,oi,rei,*vids};need(len(used)==9 and not used&all_used,'duplicate/foreign same-source local visual role');all_used|=used
        docs[sid]=dict(scene=sid,pins={k:pins(rec,i) for k,i in dict(runtime=rt,plan=pi,motion=mid,camera=ci,shots=sh,intent=oi,rendered=rei,binding=bi).items()},runtime=runtime,plan=p,motion=M0,camera=cam,shots=shots,intent=noi,rendered=rend,candidate=cand,request=Q,clips=clips,candidate_pin=pins(rec,cai),request_pin=pins(rec,qi),binding=b)
    need(all_used==set(ids) and set(docs)=={x['id'] for x in A['scenes']},'whole-source visual scene coverage incomplete; no singleton or scene mixing fallback')
    return scope(source,reading,pins(rec,si),pins(rec,ri),metric,mp,[docs[x['id']] for x in A['scenes']])

def declared_scope(project,o,s,g,rec):
    need(o==declaration(o['id']),'wrong exact whole-source visual admission declaration')
    ids=[i for i in s if rec[i][1]['kind']!='code'];hs=[st for st in project['stages'] if st.get('run')==['{py}',WORKER,MODE] and st.get('makes')==[o]]
    need(len(hs)==1 and not hs[0].get('diagnostic') and set(hs[0].get('inputs',[]))==set(ids) and not hs[0].get('guard_inputs') and not any(rec[i][1]['kind']!='code' for i in g) and roles(rec[i][1]['kind'] for i in ids),'exact non-draft whole-source visual admission scope required')
    return hs[0]
def stage_metadata(m,root,project,s,g,output,declared,*,approved_media=False):
    need(approved_media is True,'exact separate signed whole-source private visual source read required');MA.active(MODE);MA.require(m,project,MODE,declared)
    folder=CW.attempt_folder(m,output);live,c,rec=TREE.selected_tree(m,root,project,s,g);declared_scope(project,declared,s,g,rec);d=derive(live,c,rec,s,g);b=W.canon(d)+b'\n'
    def fresh():
        n,ct,re=TREE.selected_tree(live,root,project,s,g);need(re==rec and n.d==live.d and n.source_ok(),'whole-source visual input changed during publication')
    fresh();W.atomic_output(folder,{declared['path']:b});f=folder/declared['path']
    try:fresh();need(f.read_bytes()==b,'whole-source visual admission bytes changed')
    except Exception:
        if f.is_file() and not f.is_symlink() and f.read_bytes()==b:f.unlink()
        raise
    from studio import scene_runtime_receipts as R
    return R.build(MODE,False,declared,b,rec,s,g)
def gate(c):
    a=c.m.d['artifacts'][c.id]
    def row(v,msg):
        return [dict(rule='TSGVA-01',verdict=v,entity=c.id,shot='all',unit='artifact',units=[c.id] if v=='PASS' else [],missing_units=[] if v=='PASS' else [c.id],observed=str(msg)[:300],expected='exact whole-source local independent visual input identities/all-rate frame assembly only, actual global playback and continuity still owed',evidence=dict(kind='declared' if v=='NEEDS REVIEW' else 'measured',source='current original source and independent local visual/decoded evidence; no assembled media',checker=WORKER,checker_version=RULES,artifact=c.id,version=a['version'],fingerprint=a['fp'],sha256=a['sha256']))]
    try:
        need(a['kind']==KIND and a['draft'] is False,'wrong whole-source visual admission kind or draft');MA.active(MODE);o=declaration(c.id);MA.require(c.m,c.project,MODE,o)
        m=Manifest(c.m.path,project=c.m.project,trust=c.m.trust);rec=PC.exact(m,c,c.id);s=PC.selected(a);g=PC.guarded(a);st=declared_scope(c.project,o,s,g,rec);rel=Path(a['path']);want=Path(o['path']);scoped=rel.parts==want.parts or (len(rel.parts)==len(want.parts)+3 and rel.parts[:2]==('.store',st['id']) and rel.parts[3:]==want.parts)
        need(rec[c.id][1]==a and scoped and not rel.is_absolute() and '..' not in rel.parts and rec[c.id][0]==m.root.resolve()/rel==Path(c.file).resolve(),'foreign whole-source visual admission path')
        d=derive(m,c,rec,s,g);need(c.file.read_bytes()==W.canon(d)+b'\n' and PC.exact(Manifest(m.path,project=m.project,trust=m.trust),c,c.id)==rec,'stale current source/visual assembly input')
        return row('PASS','all canonical source scene/rate current independent local visual input scope; global decoding, continuity and audio review still owed')
    except (PC.Hold,MA.Refused) as e:return row('NEEDS REVIEW',e)
    except (Exception,SystemExit) as e:return row('FAIL',e)
REGISTRY=[dict(id='TSGVA-01',family='source-global-visual-admission',department='final',purpose='exact complete source-local independently reviewed visuals, original global source native clock and future continuity review obligations',applies_to=['studio'],inputs=[M.KIND,*LOCAL,'video'],unit='artifact',tolerance='exact all-scene and all-rate ordered native frame/pixel identity; no resize, retiming or actual global decode claim',tolerance_source='current original independently approved source and local visual gate witnesses',severity='blocking',checker=WORKER+':gate',controls=[],no_control_reason='no actual authorized independently observed local visual or global decoded film enrolled',faults=['scene_global_visual_admission:test_two_source_global_visual_scope','scene_global_visual_admission:test_no_private_scope'])]
