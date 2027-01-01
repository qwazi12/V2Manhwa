"""Separate local-source sound stem/master packaging. No procedural masquerade.
Only existing approved source WAVs and exact source-clock plan are eligible.
Independent sample-by-sample checker does not call the numerical mix worker.
Actual media execution is future explicit owner-authorized only; no codec.
"""
import json,sys,os
from pathlib import Path
import numpy as np
ROOT=Path(__file__).resolve().parents[1]
for d in (ROOT,ROOT/'finish',ROOT/'studio',ROOT/'film',ROOT/'gates'):
    if str(d) not in sys.path:sys.path.insert(0,str(d))
from studio import media_authority as MA
from finish import local_sfx_mix as L,sound_master as SM,production_cel_worker as CW,production_cels as PC,sound_coordinator as SC,sound_waveform_qc as WF
import mux_coordinator as MC
import sound_worker as SW
from manifest import Manifest
from rendered import finding
from world import state_gate as WG
RULES='local-sfx-package-5';PCM_RULES='local-sfx-pcm-4';LISTEN_RULES='local-sfx-package-listening-5';MASTER_RULES='local-sfx-master-5'
REPORT='local-sfx-stem-report';PCM='local-sfx-stem-pcm';MASTER='local-sfx-master'
COMMAND='finish/local_sfx_package.py'
BASE='sound/local-stems/'
FILES={BASE+k+'.wav':PCM for k in ('effects','voice','mix')}|{BASE+'local-sfx-stem-report.json':REPORT}
MASTER_PATH='sound/local-master/local-sfx-master.json'
RATE=48000
def need(ok,why):
    if not ok:raise ValueError(why)
def pin(m,i):return SM.pin(i,m.d['artifacts'][i])
def same(a,b):return SM.enc(a)==SM.enc(b)
def present(x,N):
    need(isinstance(x,np.ndarray) and x.dtype==np.dtype('<i2') and x.shape==(N,2),'invalid exact stereo PCM16 scope')

def verify_arrays(P,source,original,stems,*,partial=False):
    """Independent bounded chunked integer accumulation. Verify exact source
    slices including overlapping cues, not just mix = effects + voice."""
    need(P['format']==L.FORMAT and P['authority']=='LOCAL_SOURCE_MIX_INTENT_NO_OUTPUT_OR_RELEASE','foreign local mix intent')
    need(P.get('attribution_requirements')==[],'missing or unfulfilled exact delivery attribution roster')
    N=P['samples_per_channel'];need(type(N) is int and 0<N<=L.MAX_N and P['sample_rate']==RATE and P['rates']==[24,48,60],'invalid exact rate or duration')
    need(set(stems)=={'effects','voice','mix'} or partial is True and len(stems)==1 and set(stems)<={'effects','voice','mix'},'missing/foreign stem roster')
    present(original,N)
    for z in stems.values():present(z,N)
    need(set(source)=={c['asset']['id'] for c in P['cues']},'missing/foreign exact PCM asset roster')
    slots=[];ordered=sorted(P['slots'],key=lambda s:s['samples']);cursor=0
    for s in ordered:
        a,b=s['samples'];need(type(a) is int and type(b) is int and cursor<=a<b<=N,'invalid protected voice samples');slots.append((a,b));cursor=b
    cues=[];seen=set();causes=set();asset_refs={};source_metrics={}
    for c in P['cues']:
        a,b=c['film_samples'];x,y=c['asset_samples'];z=source[c['asset']['id']];cause=c['cause'];key=(cause['type'],cause['id'])
        need(c['id'] not in seen and key not in causes and c['gain']==[1,1],'duplicate causal cue or unauthorized gain');seen.add(c['id']);causes.add(key)
        asset=c['asset'];ref=SM.enc(dict(asset=asset,duration=c['asset_duration']));i=asset['id']
        need(i not in asset_refs or asset_refs[i]==ref,'same source ID reused with different exact asset version/hash/duration')
        asset_refs[i]=ref
        need(type(z) is np.ndarray and z.dtype==np.dtype('<i2') and z.ndim==2 and z.shape[1] in (1,2) and len(z)==c['asset_duration'],'source PCM geometry mismatch')
        need(all(type(i) is int for i in (a,b,x,y)) and 0<=a<b<=N and 0<=x<y<=len(z) and b-a==y-x and not any(max(a,s)<min(b,t) for s,t in slots),'cue bounds, duration or protected voice conflict')
        if i not in source_metrics:source_metrics[i]=dict(asset=asset,transfer_pcm=WF.metrics(z))
        clip=z[x:y];need(np.any(clip),'silent assigned effect: actual onset/acoustic content missing')
        source_peak=int(np.max(np.abs(clip.astype(np.int32))))
        need(source_peak<32767,'assigned source slice clips despite aggregate level; no hidden normalization')
        # Exact contribution edges only: another simultaneous cue may
        # change the summed transition. These integers do not prove audible
        # clicks or listener approval; no unauthorized fades are added.
        stereo=lambda row:[int(row[0]),int(row[-1])]
        cues.append(dict(id=c['id'],cause=cause,asset=c['asset'],film_samples=[a,b],asset_samples=[x,y],
            asset_pcm_sha256=SM.pcm_hash(clip),source_slice_peak_abs_pcm16=source_peak,
            entry_step_from_zero_pcm16=stereo(clip[0]),exit_step_to_zero_pcm16=[-v for v in stereo(clip[-1])],
            boundary_authority='EXACT_CUE_CONTRIBUTION_ONLY_NO_AUDIBLE_CLICK_OR_LISTENING_CLAIM',digital_activity=WF.contribution_activity(clip,a)))
    peak=0;protected=0
    for i in range(0,N,RATE*5):
        j=min(i+RATE*5,N);fx=np.zeros((j-i,2),dtype=np.int64);mask=np.zeros(j-i,bool)
        for c in cues:
            a,b=c['film_samples'];x,_=c['asset_samples'];lo,hi=max(i,a),min(j,b)
            if lo<hi:
                # Explicit mono duplication or unchanged stereo, no pan/gain.
                z=source[c['asset']['id']][x+lo-a:x+hi-a].astype(np.int64)
                if z.shape[1]==1:fx[lo-i:hi-i,0]+=z[:,0];fx[lo-i:hi-i,1]+=z[:,0]
                else:fx[lo-i:hi-i]+=z
        for a,b in slots:
            lo,hi=max(i,a),min(j,b)
            if lo<hi:mask[lo-i:hi-i]=True
        v=original[i:j].astype(np.int64);mix=fx+v
        need(not np.any(v[~mask]) and not np.any(fx[mask]),'unauthorized voice or protected narration changed')
        need(np.max(np.abs(v))<32767 and np.max(np.abs(fx))<32767 and np.max(np.abs(mix))<32767,'source/effect/mix clips')
        expected={'effects':fx,'voice':v,'mix':mix};need(all(np.array_equal(z[i:j],expected[k]) for k,z in stems.items()),'actual PCM not exact authorized cue slices plus original narrator')
        peak=max(peak,int(np.max(np.abs(mix))));protected+=int(mask.sum())
    return dict(samples_per_channel=N,channels=2,sample_rate=RATE,rates=[24,48,60],cue_scope=cues,source_transfer_waveforms=[source_metrics[i] for i in sorted(source_metrics)],voice_slots=P['slots'],protected_samples=protected,peak=peak,pcm_sha256={k:SM.pcm_hash(z) for k,z in stems.items()})

def exact_plan(m,plan_id):
    need(m.d['artifacts'][plan_id]['kind']==L.KIND,'wrong local mix plan role')
    b,rev=L.selected(m,plan_id);P=L.derive(m,b,rev);need(same(P,L.doc(m,plan_id)),'local mix plan stale or altered')
    return P,b,rev
def existing_sources(m,P,bid):
    D,ed,_=L.live_catalog(m,bid);source={}
    for c in P['cues']:
        i=c['asset']['id'];a=m.d['artifacts'][i]
        need(a['kind']=='local-sfx-source' and all(a[k]==c['asset'][k] for k in ('version','fp','sha256')),'foreign source PCM role')
        if i not in source:source[i]=SM.pcm(SM.read(m.file(i),a['sha256']),c['asset_duration'],mono=True)
    return source,L._voice(m,ed,P['samples_per_channel'])

def source_lineage(m,bid):
    """Exact original native sound/visual clock and supplied narration pins.
    Derived from the independently rederived editorial source, not a caller
    selecting a replacement voice or another already-valid sound plan."""
    D,ed,_=L.live_catalog(m,bid)
    roles={}
    for role,kind in [('motion','motion'),('shots','shot-plan'),('sound_plan','sound-plan')]:
        hit=[i for i,r in ed['parents'].items() if r['kind']==kind];need(len(hit)==1,'missing exact local original '+role);roles[role]=pin(m,hit[0])
    shot=L.doc(m,roles['shots']['id']);n=(shot.get('registered') or {}).get('narration')
    voice=None
    if ed['voice_slots']:
        need(isinstance(n,dict) and n.get('inputs',{}).get('audio'),'exact original narration archive missing')
        i=n['inputs']['audio'];need(n['id'] in m._upstream(roles['shots']['id']) and i in m._upstream(n['id']),'narration not in current exact shot ancestry')
        voice=dict(set=pin(m,n['id']),audio=pin(m,i))
    else:need(n is None,'foreign narrator in wordless local source')
    return dict(roles=roles,source_voice=voice)
def report_data(P,plan_pin,evidence,byte_refs,lineage):
    need(set(byte_refs)=={'effects','voice','mix'},'wrong stem byte roster')
    need(P.get('attribution_requirements')==[],'missing or unfulfilled exact delivery attribution roster')
    return dict(format=REPORT+'-1',version=RULES,authority='EXACT_LOCAL_SOURCE_STEMS_CANDIDATE_NO_FILM_OR_RELEASE',mode='LOCAL_AUTHORIZED_SOURCE_ONLY',plan=plan_pin,source_lineage=lineage,clock=dict(sample_rate=RATE,channels=2,samples_per_channel=P['samples_per_channel'],rates=[24,48,60]),stems={k:dict(path=k+'.wav',sha256=byte_refs[k],pcm_sha256=evidence['pcm_sha256'][k]) for k in sorted(byte_refs)},common_mix={str(r):byte_refs['mix'] for r in (24,48,60)},evidence=evidence,unresolved_editorial=P['unresolved_editorial'],attribution_requirements=P['attribution_requirements'],status='NEEDS REVIEW',production_eligible=False)
def plan_parent(m,i):
    parents=L.ids(m,i);got=[p for p in parents if m.d['artifacts'][p]['kind']==L.KIND]
    need(len(got)==1 and all(p in got or m.d['artifacts'][p]['kind']=='code' for p in parents),'exact direct local mix plan only')
    return got[0]
def work_siblings(m,rid,R):
    a=m.d['artifacts'][rid];base=m.file(rid).resolve().parent;need(m.file(rid).name=='local-sfx-stem-report.json','foreign local package report path')
    out={}
    for k,r in R['stems'].items():
        hits=[i for i,b in m.d['artifacts'].items() if b['kind']==PCM and b['sha256']==r['sha256'] and m.file(i).resolve()==base/(k+'.wav') and b['parents']==a['parents'] and b.get('guard_parents',[])==a.get('guard_parents',[])]
        need(len(hits)==1,'missing/ambiguous local same-generation '+k+' stem');out[k]=hits[0]
    need(set(out)=={'effects','voice','mix'} and len(set(out.values()))==3,'invalid local stem roles')
    return out

def current_report(m,rid):
    m=Manifest(m.path,project=m.project,trust=m.trust);a=m.d['artifacts'][rid];need(a['kind']==REPORT,'wrong local report kind')
    before=SM.security_closure(m,[rid]);pid=plan_parent(m,rid);P,b,rev=exact_plan(m,pid);R=L.doc(m,rid);st=work_siblings(m,rid,R)
    complete=SM.security_closure(m,[rid,*st.values()]);sources,voice=existing_sources(m,P,b)
    hashes={k:m.d['artifacts'][i]['sha256'] for k,i in st.items()};actual={k:SM.pcm(SM.read(m.file(i),hashes[k]),P['samples_per_channel']) for k,i in st.items()}
    E=verify_arrays(P,sources,voice,actual);expected=report_data(P,pin(m,pid),E,hashes,source_lineage(m,b))
    need(same(R,expected),'local report differs from independent exact source/PCM byte replay')
    need(complete==SM.security_closure(m,[rid,*st.values()]) and m.source_ok(),'local PCM/rights/authority changed during review')
    return m,P,R,st,pid
def _f(rule,verdict,why,R=None,review=False):
    rv=LISTEN_RULES if rule.startswith('LSL') else PCM_RULES if rule.startswith('LSP') else MASTER_RULES if rule.startswith('LSM') else RULES
    if R is None:return finding(rule,verdict,why,'exact local registered source/PCM and independent review',entity='all',units=(),required=('exact scope',),unit='sample',kind='declared' if verdict=='NEEDS REVIEW' else 'measured',source='local source package evidence missing',checker=('finish/local_sfx_package.py',rv))
    N=R['clock']['samples_per_channel'];scope=dict(sample_scope=[0,N],sample_rate=RATE,channels=2,pcm_sha256=R['evidence']['pcm_sha256'],cue_sha256=SM.sha(SM.enc(R['evidence']['cue_scope'])),report_sha256=SM.sha(SM.enc(R)))
    f=finding(rule,verdict,why,'exact local registered source/PCM and independent review',entity='all',units=((0,N-1),),unit='stereo sample range inclusive',kind='proxy' if review else 'measured',source='independent source slices and actual PCM bytes; listening not inferred',checker=('finish/local_sfx_package.py',rv),at=f'samples:0:{N}',**scope);f['units']=[[0,N-1]];return f
def pcm_gate(c):
    try:
        m=Manifest(c.m.path,project=c.m.project,trust=c.m.trust);a=m.d['artifacts'][c.id];need(a['kind']==PCM,'wrong local PCM kind');before=SM.security_closure(m,[c.id]);pid=plan_parent(m,c.id);P,b,rev=exact_plan(m,pid);S,V=existing_sources(m,P,b);name=Path(c.file).stem;need(name in ('effects','voice','mix'),'unknown local PCM stem')
        N=P['samples_per_channel'];actual=SM.pcm(SM.read(c.file,a['sha256']),N)
        ev=verify_arrays(P,S,V,{name:actual},partial=True)
        need(before==SM.security_closure(m,[c.id]) and m.source_ok(),'source changed during independent PCM readback')
        return [_f('LSP-01','PASS',f'{name}: exact {N} local source samples/channel')]
    except (Exception,SystemExit) as e:return [_f('LSP-01','FAIL',str(e)[:500])]
def report_gate(c):
    try:
        _,P,R,st,pid=current_report(c.m,c.id);return [_f('LSR-01','PASS','all three local stems exact source replay and same-generation package',R)]
    except (Exception,SystemExit) as e:return [_f('LSR-01','FAIL',str(e)[:500])]
def listening_gate(c):
    try:
        _,P,R,st,pid=current_report(c.m,c.id)
        out=[_f('LSL-01','PASS','exact registered local mix scope and source PCM',R)]
        if R['unresolved_editorial']:out.append(_f('LSL-03','NEEDS REVIEW','unresolved source/editorial obligations require completion; no listening waiver'))
        out.append(_f('LSL-02','NEEDS REVIEW','independent enrolled reviewer must listen to exact full local mix, cue/source scopes and measured digital onset/last-activity and source-slice insertion/end transitions; confirm exact cue timing independently; no automatic audible onset/click/quiet judgment',R,review=True))
        return out
    except (Exception,SystemExit) as e:return [_f('LSL-01','FAIL',str(e)[:500])]

def independent_listening(m,rid,*,replayed_rows=None):
    from gateset import witness_rows
    import signer as SG
    a=m.d['artifacts'][rid];v=m.verdict(rid,'listening',LISTEN_RULES)
    rows=witness_rows(m,rid,a['version'],a['fp'],'listening',LISTEN_RULES) if replayed_rows is None else replayed_rows
    # A separate final decoder can supply independently rederived canonical
    # rows only after exact comparison with the actual current gate record.
    if replayed_rows is not None:need(v is not None and same(replayed_rows,v['evidence']),'independent replay differs from current listening gate')
    need(rows and v and any(x['rule']=='LSL-01' and x['verdict']=='PASS' for x in rows) and not any(x['verdict']=='FAIL' or x['rule']=='LSL-03' for x in rows),'current complete postmix machine/listening scope missing')
    found=[x for x in rows if x['rule']=='LSL-02' and x['verdict']=='NEEDS REVIEW'];need(len(found)==1,'exact independent postmix listening finding missing')
    e=found[0];roles=json.loads((m.trust/'roles.json').read_text())
    ok=[]
    for r in m.d['resolutions']:
        if (r['artifact'],r['gate'],r['version'],r['fp'],r['rule_version'],r['finding'])!=(rid,'listening',a['version'],a['fp'],LISTEN_RULES,e['finding']):continue
        if roles.get(r['by'])!='reviewer':continue
        if m._signed(r,'reviewer',action='resolve',i=rid,gate='listening',rule_version=LISTEN_RULES,finding=e['finding'],decision='resolved',evidence=dict(reason=r.get('reason'),evidence=r.get('evidence')))=='':
            ok.append(dict(signer=r['by'],event=r['event'],finding=r['finding'],key_id=r['key_id']))
    need(len(ok)==1,'one actual independently enrolled reviewer postmix decision required');return ok[0]
def master_data(c,m,rid):
    live,P,R,st,pid=current_report(m,rid)
    need(not R['unresolved_editorial'],'unresolved source/editorial obligations cannot be waived by listening')
    PC.approved(c,live,[rid,pid,*st.values()]);listener=independent_listening(live,rid)
    return master_descriptor(live,rid,P,R,st,pid,listener)
def master_descriptor(live,rid,P,R,st,pid,listener):
    need(P.get('attribution_requirements')==R.get('attribution_requirements')==[],'missing or unfulfilled exact delivery attribution roster')
    refs={'report':pin(live,rid),'plan':pin(live,pid),**{k:pin(live,i) for k,i in st.items()}}
    return dict(format=MASTER+'-1',version=MASTER_RULES,authority='EXACT_APPROVED_LOCAL_SOURCE_PCM_MASTER_INTERNAL_ONLY',mode='LOCAL_AUTHORIZED_SOURCE_ONLY',roles=refs,clock=R['clock'],pcm=R['evidence'],common_mix=R['common_mix'],source_lineage=R['source_lineage'],attribution_requirements=R['attribution_requirements'],listening=listener,report_sha256=live.d['artifacts'][rid]['sha256'],production_eligible=False)
def master_gate(c):
    try:
        m,S=WG.snapshot(c);a=S[c.id][0];need(a['kind']==MASTER,'wrong local master kind');G=L.doc(m,c.id)
        roles={k:r['id'] for k,r in G['roles'].items()};need(set(roles)=={'report','plan','effects','voice','mix'},'wrong exact local master roles')
        direct={i for i in L.ids(m,c.id) if m.d['artifacts'][i]['kind']!='code'};need(direct==set(roles.values()),'missing direct local master role or foreign parent')
        D=master_data(c,m,roles['report']);need(same(D,G) and WG.snapshot(c)[1]==S,'local master differs from independent live exact replay')
        return [_f('LSM-01','PASS','local-source internal master exact signed source and independent postmix listening; no film release')]
    except (Exception,SystemExit) as e:return [_f('LSM-01','FAIL',str(e)[:500])]

def declarations(project,mode,declared):
    need(mode in ('local-stems','local-master'),'unknown local package mode')
    L0=declared if isinstance(declared,list) else [declared];expected=FILES if mode=='local-stems' else {MASTER_PATH:MASTER}
    need(len(L0)==len(expected) and all(type(o) is dict and set(o)=={'id','kind','path'} for o in L0) and {o['path']:o['kind'] for o in L0}==expected and len({o['id'] for o in L0})==len(L0),'wrong exact local package declaration')
    ips={o['id'] for o in L0};hit=[s for s in project['stages'] if ips&{o['id'] for o in s.get('makes',[])}]
    need(len(hit)==1,'missing exact local package stage');s=hit[0];need(s.get('run')==['{py}',COMMAND,mode] and s.get('makes')==L0 and s.get('cwd','.')=='.' and not s.get('diagnostic'),'wrong trusted local package stage')
    return s,L0
def prepare(m,root,project,selected,guards,output,declared,mode):
    s,L0=declarations(project,mode,declared);p=CW.attempt_folder(m,output);live,c,rec=CW.selected_tree(m,root,project,selected,guards)
    need({i for i in selected if rec[i][1]['kind']!='code'}==set(s['inputs']),'direct local package selected roles differ')
    code={Path(rec[i][0]).resolve() for i in [*selected,*guards] if rec[i][1]['kind']=='code'}
    need({Path(root).resolve()/x for x in (COMMAND,'finish/local_sfx_mix.py','finish/sound_assets.py','finish/sound_master.py','finish/sound_worker.py','finish/sound_waveform_qc.py')}<=code,'missing exact local package independent checker code')
    PC.approved(c,live,[*selected,*guards]);CW.snapshot_same(live,c,rec,selected,guards);CW.attempt_folder(live,p)
    return p,live,c,rec,s,L0
def run_stems(m,root,project,selected,guards=(),output=None,*,declared=None,approved_media=False):
    """Future owner-approved media route only. Not invoked by metadata tests."""
    need(approved_media is True,'build-only hold: no local sound stem materialization')
    MA.active('local-stems')
    p,m,c,rec,s,L0=prepare(m,root,project,selected,guards,output,declared,'local-stems');roles=[i for i in selected if rec[i][1]['kind']!='code'];need(len(roles)==1 and rec[roles[0]][1]['kind']==L.KIND,'one exact direct local mix intent required');pid=roles[0]
    P,b,rev=exact_plan(m,pid);need(not P['unresolved_editorial'],'unresolved editorial work blocks actual local production')
    out=SW.compute_local(c,m,pid,approved_media=True)
    S,V=existing_sources(m,P,b);E=verify_arrays(P,S,V,out)
    q=MC.target(p,{'path':BASE+'local-sfx-stem-report.json'});MC.create_parent(p,q)
    refs={}
    # Only after verified owner authority and independent exact numeric check.
    for k,z in out.items():
        path=q.parent/(k+'.wav');data=SW.wav_bytes(z)
        with path.open('xb') as f:f.write(data);f.flush();os.fsync(f.fileno())
        refs[k]=SM.sha(data)
    # Independent readback of actual staged bytes, not writer claims.
    actual={k:SM.pcm(SM.read(q.parent/(k+'.wav'),h),P['samples_per_channel']) for k,h in refs.items()}
    need(verify_arrays(P,S,V,actual)==E,'staged local PCM differs')
    R=report_data(P,pin(m,pid),E,refs,source_lineage(m,b))
    with q.open('xb') as f:f.write(SM.enc(R));f.flush();os.fsync(f.fileno())
    outs=SC.assert_package(p,L0);need(R==json.loads(q.read_bytes()),'staged local report changed')
    CW.snapshot_same(m,c,rec,selected,guards);need(exact_plan(m,pid)[0]==P and m.source_ok(),'local source changes during staging')
    return dict(format=RULES,mode='local-stems',authority='STAGED_LOCAL_SOURCE_STEMS_ONLY',release=False,provider_authorized=False,selected=MC.selected_pins(rec,selected),guards=MC.selected_pins(rec,guards),outputs=outs,requires_independent_listening=True,production_approved=False)
def run_master(m,root,project,selected,guards=(),output=None,*,declared=None,code_only=True):
    need(type(code_only) is bool,'explicit local master metadata switch')
    if code_only:
        need(output is None,'code-only preview cannot stage output');return dict(format=MASTER+'-preview-1',release=False)
    p,m,c,rec,s,L0=prepare(m,root,project,selected,guards,output,declared,'local-master')
    actual=[i for i in selected if rec[i][1]['kind']!= 'code'];reports=[i for i in actual if rec[i][1]['kind']==REPORT];need(len(reports)==1,'one exact report direct parent required')
    D=master_data(c,m,reports[0]);need(set(actual)=={r['id'] for r in D['roles'].values()},'exact local master direct roles differ')
    q=MC.target(p,L0[0]);raw=SM.enc(D);MC.create_parent(p,q)
    try:
        with q.open('xb') as f:f.write(raw);f.flush();os.fsync(f.fileno())
        outs=SC.assert_package(p,L0);need(SM.sha(q.read_bytes())==SM.sha(raw),'local master descriptor changed');CW.snapshot_same(m,c,rec,selected,guards)
    except Exception:
        MC.cleanup_exact(p,q,SM.sha(raw));raise
    return dict(format=RULES,mode='local-master',authority='STAGED_LOCAL_SOURCE_MASTER_ONLY',release=False,provider_authorized=False,selected=MC.selected_pins(rec,selected),guards=MC.selected_pins(rec,guards),outputs=outs,requires_gate=MASTER_RULES,production_approved=False)
REGISTRY=[dict(id=i,family='local-sfx-package',department='sound',purpose=p,applies_to=['studio','sound-cue'],checker='finish/local_sfx_package.py:'+g,inputs=['local-sfx-mix-plan-1','local-sfx-source',REPORT+'-1',PCM],unit='stereo sample range',tolerance='exact source PCM slices and sample clock; rights/listening independent',tolerance_source='source bytes and registered current local mix intent',severity='review' if i=='LSL-02' else 'blocking',controls=['local_sfx_package:test_exact_numeric'],faults=['local_sfx_package:test_wrong_numeric','local_sfx_package:test_cancelled_clipped_source_and_silent_cue','local_sfx_package:test_conflicting_reused_asset_identity']) for i,p,g in [('LSP-01','exact individual local PCM source replay','pcm_gate'),('LSR-01','exact local stem package and common mix','report_gate'),('LSL-01','exact current local mix listening scope','listening_gate'),('LSL-02','independent postmix listening exact PCM','listening_gate'),('LSL-03','unresolved source editorial conditions cannot be waived','listening_gate'),('LSM-01','current independently accepted local-source internal master','master_gate')]]
if __name__=='__main__':raise SystemExit('trusted in-process local sound packaging only; no standalone media execution')
