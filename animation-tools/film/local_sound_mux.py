"""Distinct local-source sound master seam for lossless final mux v3.
No rendering, codec execution, relabeling as procedural, or output writing.
Live gate replays exact original PCM/source and signed local listening.
"""
from pathlib import Path
from fractions import Fraction
import numpy as np,sys
ROOT=Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:sys.path.insert(0,str(ROOT))
from finish import sound_master as SM
FORMAT='final-mux-intent-3';MODE='LOCAL_AUTHORIZED_SOURCE_ONLY'
KINDS={'sound_report':'local-sfx-stem-report','sound_master':'local-sfx-master','mix':'local-sfx-stem-pcm'}
FORMATS={k:KINDS[k]+'-1' for k in ('sound_report','sound_master')}
def need(ok,why):
    if not ok:raise ValueError(why)
def local(I):return I.get('format')==FORMAT and I.get('sound_mode')==MODE

def binding(I,plan,report,master,N,mix_sha,motion=None):
    from finish import local_sfx_package as LP
    need(local(I),'explicit distinct local sound mux v3 mode required')
    need(report.get('format')==FORMATS['sound_report'] and report.get('version')==LP.RULES and report.get('mode')==MODE and report.get('authority')=='EXACT_LOCAL_SOURCE_STEMS_CANDIDATE_NO_FILM_OR_RELEASE' and report.get('status')=='NEEDS REVIEW' and report.get('unresolved_editorial')==[],'unresolved or foreign local SFX report')
    need(master.get('format')==FORMATS['sound_master'] and master.get('version')==LP.MASTER_RULES and master.get('mode')==MODE and master.get('authority')=='EXACT_APPROVED_LOCAL_SOURCE_PCM_MASTER_INTERNAL_ONLY','foreign or stale local master schema')
    need(report.get('attribution_requirements')==master.get('attribution_requirements')==[],'missing or unfulfilled exact local source delivery attribution')
    clock=dict(sample_rate=48000,channels=2,samples_per_channel=N,rates=[24,48,60])
    need(report['clock']==master['clock']==clock,'local master/report exact PCM clock differs')
    lin=report['source_lineage'];need(lin==master['source_lineage'] and set(lin['roles'])=={'motion','shots','sound_plan'},'original local source lineage differs')
    refs=I['roles'];need(all(lin['roles'][k]==refs[k] for k in lin['roles']),'local source belongs to other movement/shot/plan')
    mr=master['roles'];need(set(mr)=={'report','plan','effects','voice','mix'} and mr['report']==refs['sound_report'] and mr['mix']==refs['mix'] and mr['plan']==report['plan'] and master['report_sha256']==refs['sound_report']['sha256'],'local master belongs to different exact source or report')
    E=report['evidence'];need(E==master['pcm'] and E['samples_per_channel']==N and E['channels']==2 and E['sample_rate']==48000 and E['rates']==[24,48,60],'local exact measured PCM evidence differs')
    st=report['stems'];need(set(st)=={'effects','voice','mix'} and all(st[k]['path']==k+'.wav' and st[k]['sha256']==mr[k]['sha256'] and st[k]['pcm_sha256']==E['pcm_sha256'][k] for k in st) and st['mix']['sha256']==mix_sha,'local stem bytes/PCM identity differs')
    need(report['common_mix']==master['common_mix']=={str(k):mix_sha for k in (24,48,60)},'local delivery rates are not same exact PCM')
    listener=master.get('listening') or {};need(set(listener)=={'signer','event','finding','key_id'} and all(isinstance(x,str) and x for x in listener.values()),'exact independent local postmix listening missing')
    # Native slot clock/ownership (motion native hz known to actual caller).
    slots=plan.get('slots',[]);voice=lin['source_voice'];vs=E['voice_slots']
    need(bool(slots)==bool(vs)==bool(voice),'local protected voice scope differs from source plan')
    if slots:
        need(motion is not None,'missing exact native voice clock')
        from grey3d.motion3_clock import MotionClock
        C=MotionClock.from_motion(motion);want=[dict(id=s['id'],kind=s['kind'],samples=[SM.at(C.time(i)) for i in s['i']]) for s in slots]
        need(vs==want and all(s['kind']=='narration' for s in vs) and set(voice)=={'set','audio'},'local protected original voice slots mismatch')
    return True

def live(m,policy,mid,rid):
    # Fresh, independently re-derived package+master and current post-mix
    # reviewer proof. No legacy procedural master checker is invoked.
    from finish import local_sfx_package as LP
    from gateset import Ctx
    import mux_worker as MX
    need(policy['gates'][LP.MASTER].get('master')==LP.MASTER_RULES and policy['gates'][LP.REPORT].get('listening')==LP.LISTEN_RULES,'current local typed master/listening gate missing')
    # Recompute from actual bytes and exact current signed source/semantic
    # decisions in this process. Child decoder has no parent process cache.
    lm,P,R,st,pid=LP.current_report(m,rid)
    need(not R['unresolved_editorial'],'local source editorial obligations unresolved')
    r=Ctx(ROOT,{},m.file(rid),m=m,id=rid)
    F,old=MX._current_rows(m,rid,'listening',LP.LISTEN_RULES,LP.listening_gate(r),checker='finish/local_sfx_package.py')
    need(old['verdict']=='NEEDS REVIEW' and [f['verdict'] for f in F]==['PASS','NEEDS REVIEW'] and all(f.get('units') and not f.get('missing_units') and not f.get('legacy') for f in F),'local actual independent listening scope missing')
    need(not m.findings(rid,'listening',rule_version=LP.LISTEN_RULES),'local actual listening remains open')
    listener=LP.independent_listening(m,rid,replayed_rows=F)
    expected=LP.master_descriptor(lm,rid,P,R,st,pid,listener)
    need(SM.enc(expected)==SM.read(m.file(mid),m.d['artifacts'][mid]['sha256']),'local master differs from current exact approved source and PCM')
    need(not m.problems([mid,rid,pid,*st.values()],policy),'local master selected or guard approval blocked')
    raw=[LP._f('LSM-01','PASS','local-source internal master exact signed source and independent postmix listening; no film release')]
    A,V=MX._current_rows(m,mid,'master',LP.MASTER_RULES,raw,checker='finish/local_sfx_package.py')
    need(V['verdict']=='PASS' and A and all(f['verdict']=='PASS' for f in A),'local master independent gate not accepted')
    return A,F

def protected_voice(m,report):
    """Final decoder independently re-reads original source PCM, never output
    voice stem or the source mix as a proxy for original narration."""
    E=report['evidence'];N=report['clock']['samples_per_channel'];v=report['source_lineage']['source_voice']
    if v is None:
        need(not E['voice_slots'],'unexpected local narrator slots');return dict(slots=[],original=None)
    sid=v['set']['id'];aid=v['audio']['id'];a=m.d['artifacts'][aid];n=m.d['artifacts'][sid]
    need(SM.pin(sid,n)==v['set'] and SM.pin(aid,a)==v['audio'] and n['kind']=='narration' and aid in m._upstream(sid),'stale local original narrator identity')
    raw=SM.read(m.file(aid),a['sha256']);original=SM.pcm(raw,N,mono=True);need(SM.pcm_hash(original)==E['pcm_sha256']['voice'],'original narrator PCM differs from local approved stem')
    return dict(slots=E['voice_slots'],original=original)

def verify_protected(decoded,proof,N):
    need(isinstance(proof,dict) and set(proof)=={'slots','original'},'missing independent local narration proof')
    need(decoded.dtype==np.dtype('<i2') and decoded.shape==(N,2),'decoded local PCM shape differs')
    slots=proof['slots'];v=proof['original'];prev=0
    if not slots:need(v is None,'unexpected source narrator');return 0
    need(isinstance(v,np.ndarray) and v.dtype==np.dtype('<i2') and v.shape==(N,2),'exact original narrator bytes missing')
    count=0
    for s in slots:
        a,b=s['samples'];need(s['kind']=='narration' and type(a) is int and type(b) is int and prev<=a<b<=N,'wrong protected sample scope');need(np.array_equal(decoded[a:b],v[a:b]),'decoded final audio changed protected original narration');prev=b;count+=b-a
    return count
