"""Pure pre-motion timing compiler for a narrow one-source-unit/one-beat/one-shot mode.

Inputs are the exact independently pinned canonical source plan and previously
aligned narration metadata. This does not verify the audio, perform ASR, approve
a reading, or authorize motion. Infeasible timelines are held, never time-warped.
Use exact source identifiers, not guessed equivalence from matching word counts.
"""
import argparse, copy, hashlib, json, math, re, sys
from fractions import Fraction
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:sys.path.insert(0,str(ROOT))
from plan import schema as X, planner as P
from narration import align as AL
from grey3d.motion3_clock import MotionClock, exact_index

class Refused(ValueError):pass
def need(ok,s):
    if not ok:raise Refused(s)
def sha(b):return hashlib.sha256(b).hexdigest()
def canon(o):return AL.canonical(o)
def exact(raw,pin,label):
    need(type(raw) is bytes and isinstance(pin,str) and sha(raw)==pin,'changed '+label+' bytes')
    return AL._json(raw,label)
def intervals(aligned):
    """Independently validate the declared word/silence and cut partitions."""
    need(aligned.get('format')=='narration-aligned-timing-1' and aligned.get('version')==1,'unsupported alignment')
    need(aligned.get('authority')=='timing-only-no-semantic-or-audio-reading-proof' and aligned.get('production_blocking') is True,'alignment authority missing or falsely upgraded')
    w=aligned.get('timing_witness',{})
    need(w.get('status')=='NEEDS REVIEW' and w.get('independent_word_time_witness_required') is True and w.get('independent_verified_transcription_required') is True,'independent timing witness required')
    pins=aligned.get('input_sha256');need(type(pins) is dict and set(pins)=={'text','audio','words','scope','plan'} and all(isinstance(v,str) and re.fullmatch(r'[0-9a-f]{64}',v) for v in pins.values()),'invalid alignment source pin ledger')
    need(aligned.get('verdict')=='PASS' and aligned.get('blocking') is False and aligned.get('findings')==[],'alignment has unresolved timing problems')
    n=aligned['samples_n'];need(type(n) is int and n>=2,'invalid sample total')
    C=MotionClock(Fraction(*aligned['hz']),n); need(C.duration==Fraction(*aligned['duration']),'wrong duration')
    N=exact_index(C.duration*X.FPS,'narration duration at plan fps')
    need(aligned.get('common_cut_step_native')==math.lcm(*(C.export_step(r) for r in (24,48,60))) and aligned.get('export_frames')=={str(r):len(C.full_export(r)) for r in (24,48,60)},'wrong export timing metadata')
    S=aligned['shots'];B=aligned['beats'];W=aligned['words'];Q=aligned['silence_obligations']
    need(all(type(z) is list for z in (S,B,W,Q)) and S and B and W,'missing ordered timing inventory')
    need(len({s['id'] for s in S})==len(S) and len({b['id'] for b in B})==len(B),'duplicate cut/beat')
    # A single original gap may straddle a cut. AL preserves the exact
    # original source list in each resulting fragment, not per-shot attribution.
    gap_roles={}
    for q in Q:
        g=gap_roles.setdefault(q['id'],dict(refs=q['source_ids'],shots=set()))
        need(g['refs']==q['source_ids'],'changed silence source ownership across fragments')
        g['shots'].add(q['shot_id'])
    for g in gap_roles.values():
        need(bool(g['refs']) and set(g['refs'])<={u for s in S if s['id'] in g['shots'] for u in s['source_ids']},'wrong original silence ownership')
    cur=at=0; rows=[]; parts=[]
    for s in S:
        native=s['native_range'];need(type(native) is list and len(native)==2 and all(type(i) is int for i in native),'invalid cut')
        a,b=[exact_index(Fraction(i)*X.FPS/C.hz,'exact narration cut') for i in native]
        need(a==at and a<b<=N,'cut gap, overlap or out of range')
        need(all((native[0]%C.export_step(r)==0 and native[1]%C.export_step(r)==0) for r in (24,48,60)),'incompatible multi-rate cut')
        need(s.get('exposure_requests')=={str(r):dict(frame_range=[native[0]//C.export_step(r),native[1]//C.export_step(r)],frames=(native[1]-native[0])//C.export_step(r),drawing_cadence=None,authority='timing-request-only') for r in (24,48,60)},'wrong exposure request')
        t,u=C.time(native[0]),C.time(native[1]);need([Fraction(*x) for x in s['time']]==[t,u] and Fraction(*s['duration'])==u-t,'stale shot time')
        first,last=s['word_range'];need(type(first) is int and type(last) is int and first==cur and first<=last<=len(W),'word partition gap or overlap')
        for i in range(first,last):
            w=W[i];x,y=[Fraction(*q) for q in w['time']]
            need(w['i']==i and w['shot_id']==s['id'] and w['beat_id']==s['beat_id'] and t<=x<y<=u,'wrong word ownership/cut')
            parts.append((x,y))
        for q in Q:
            if q['shot_id']!=s['id']:continue
            x,y=[Fraction(*v) for v in q['time']]
            need(q['beat_id']==s['beat_id'] and t<=x<y<=u,'wrong silence ownership')
            parts.append((x,y))
        rows.append((s,a,b));cur=last;at=b
    need(cur==len(W) and at==N and all(q['shot_id'] in {s['id'] for s in S} for q in Q),'incomplete word, cut or silence inventory')
    t=Fraction(0)
    for a,b in sorted(parts):
        need(a==t,'word/silence partition gap or overlap');t=b
    need(t==C.duration,'incomplete speech/silence coverage')
    return C,N,rows
def _compile_plan(plan_raw,alignment_raw,pins):
    """Return exact typed plan + non-authorizing timing receipt; no media."""
    need(type(pins) is dict and set(pins)=={'plan','alignment','source'},'exact external input pins required')
    p=exact(plan_raw,pins['plan'],'source plan');al=exact(alignment_raw,pins['alignment'],'alignment')
    need(p.get('format')==X.FORMAT and p.get('plan_sha256')==X.sha({k:v for k,v in p.items() if k!='plan_sha256'}),'invalid source plan seal')
    need(p['source']['sha256']==pins['source']==p['reader']['source_sha256'],'stale source binding')
    need(not p['unresolved'] and p['status']=='COMPLETE','unresolved source cannot be retimed')
    prior=[f for f in X.check(p) if f['verdict']=='FAIL'];need(not prior,'source plan is already invalid: '+str([f['rule'] for f in prior]))
    C,N,rows=intervals(al);B=al['beats']
    # Explicit narrow mode: the semantic partition already came from authorized
    # narration planner. It must match the independent source-unit ledger exactly.
    need(len(B)==len(p['beats'])==len(rows),'one narration shot per source beat needed in this mode')
    windows={};S=[]
    for b,e,(s,a,z) in zip(p['beats'],B,rows):
        need(len(b['units'])==1 and e['id']==b['id']==s['beat_id'] and e['source_ids']==s['source_ids']==b['units'] and e['shot_ids']==[s['id']] and e['native_range']==s['native_range'] and e['word_range']==s['word_range'],'mismatched source/beat/shot partition')
        u=b['units'][0];need(u not in windows and P.SHOT_MIN<=z-a<=P.SHOT_MAX,'duplicate source unit or forbidden shot duration')
        windows[u]=(a,z);S.append((s,a,z,b))
    A=p['actions'];need(all(x['unit'] in windows for x in A),'action outside narrated source')
    starts={a['id']:windows[a['unit']][0] for a in A}
    # Only action durations within library bounds are attempted. Earliest-start
    # solver preserves causal precedence; no global rescaling of an old motion.
    # Trying natural down to minimum is bounded and intentionally incomplete.
    last=[]
    for i in range(64,-1,-1):
        try:s,size,end=P.solve(A,i/64,starts=starts);T=P.close(A,s,size,N)
        except (P.PlanError,ValueError) as ex:last=[str(ex)];continue
        if end>N:continue
        good=True
        for x in A:
            a,b=windows[x['unit']];j=x['id'];t=T[j];f,g=t['f']
            # Ongoing source actions may legitimately continue into a later
            # beat, but their start and initial effect must be inside this beat.
            good &= a<=f<b and a<=t['effect']<b and (X.is_elastic(x) or g<=b)
            good &= X.least(x)<=g-f and (X.most(x) is None or g-f<=X.most(x))
            good &= all(v[1]-v[0]>=max(1,math.floor(P.ACTIONS[x['verb']]['phases'][k]*X.FPS)) for k,v in t['phases'].items()) # inherited fractional-frame rounding, no lost phase
        if not good:continue
        q=copy.deepcopy(p);q['timing'].update(frames=N,samples_n=N+1,actions=T,beats={b['id']:[a,z] for s,a,z,b in S});q['seconds']=N/X.FPS
        q['seconds_prov']=P.designed('exact pinned measured narration windows; independent timing witness still required')
        V=X.View(q)
        for b in q['beats']:b['state']=V.beat_state[b['id']]
        V=X.View(q);q['reactions']=[]
        for a,who,role,verbs,can in P.owes(V):
            b=P.answer(V,a,who,verbs)
            q['reactions'].append(dict(id=f"r{len(q['reactions'])+1:02d}",to=a['id'],actor=who,role=role,by=b and b['id'],none_because=None if b else 'no answer fits in narrated window' if can else 'off their feet and unable to answer',prov=b['prov'] if b else P.inferred('their state at that moment',a['id'],who)))
        part=[]
        for sh,a,z,b in S:
            main=max((x for x in q['actions'] if x['unit']==b['units'][0] and x['role']=='told'),key=lambda x:P.ACTIONS[x['verb']]['weight'])
            part.append((a,z,main))
        light=q['shots'][0]['light']
        q.update(contacts=P.contacts(V),sounds=P.sounds(V),holds=P.holds(V),shots=P.shots(V,q['stage']['order'],q['stage']['axis'],light,partition=part),presence=P.presence(V))
        for shot,(sh,a,z,b) in zip(q['shots'],S):
            shot['id']=sh['id']
            need(shot['units']==sh['source_ids'],'regenerated action coverage differs')
        q=X.seal(json.loads(X.canon(q)))
        findings=X.check(q)
        # Never hide a new temporal, reaction, camera or contact finding.
        last=[(f['rule'],f['observed']) for f in findings if f['verdict'] in ('FAIL','NEEDS REVIEW')]
        if last:continue
        receipt=dict(format='narration-plan-timing-1',version=1,status='NEEDS REVIEW',production_blocking=True,input_sha256=dict(pins),output_sha256=sha(X.canon(q).encode()),alignment_input_sha256=al['input_sha256'],plan_sha256=q['plan_sha256'],mode='one-source-unit-per-beat-and-shot',timing_witness=al['timing_witness'],silence_obligations=al['silence_obligations'],semantic_scope_witness='Pending independent source-to-narration interpretation; equal source IDs alone do not prove meaning.',windows=[dict(shot=sh['id'],source_ids=sh['source_ids'],frames=[a,z]) for sh,a,z,b in S])
        return q,receipt
    raise Refused('no verified feasible action/shot schedule for exact narration windows; revise narration or plan, do not speed blindly: '+str(last[:4]))
def compile_plan(plan_raw,alignment_raw,pins):
    try:return _compile_plan(plan_raw,alignment_raw,pins)
    except Refused:raise
    except (KeyError,TypeError,ValueError,IndexError,ZeroDivisionError,OverflowError) as exc:
        raise Refused('malformed or unplannable input: '+str(exc)) from exc
def verify(plan_raw,alignment_raw,pins,output_raw,receipt_raw):
    expected,record=compile_plan(plan_raw,alignment_raw,pins)
    need(output_raw==X.canon(expected).encode() and receipt_raw==canon(record),'retimed plan or timing receipt differs from independent replay')
    return record
def main():
    ap=argparse.ArgumentParser();ap.add_argument('--plan',required=True);ap.add_argument('--alignment',required=True);ap.add_argument('--plan-sha',required=True);ap.add_argument('--alignment-sha',required=True);ap.add_argument('--source-sha',required=True);ap.add_argument('--out',required=True);ap.add_argument('--receipt',required=True)
    a=ap.parse_args()
    q,r=compile_plan(Path(a.plan).read_bytes(),Path(a.alignment).read_bytes(),dict(plan=a.plan_sha,alignment=a.alignment_sha,source=a.source_sha))
    need(Path(a.out).resolve()!=Path(a.receipt).resolve() and not Path(a.out).exists() and not Path(a.receipt).exists(),'new distinct output and receipt paths required')
    with open(a.out,'xb') as f:f.write(X.canon(q).encode())
    with open(a.receipt,'xb') as f:f.write(canon(r))
if __name__=='__main__':main()
