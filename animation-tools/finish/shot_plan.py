"""Native shots-1 compilation from a registered plan, stage, motion and intent.
Spoken mode replays exact narration-set bytes using existing alignment kernel;
metadata only, no generation, no ASR, no fabricated voice or cut.
"""
import argparse,hashlib,json,sys
from fractions import Fraction
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
for d in (ROOT,ROOT/'motion',ROOT/'grey3d',ROOT/'gates',ROOT/'narration'):
    if str(d) not in sys.path:sys.path.append(str(d))
from motion import worker as W
from grey3d.motion3_clock import MotionClock,ShotClock,validate_partition,exact_index,rational
from narration import align as AL
from rendered import finding,on_record
RULES=VERSION='native-shots-5'
FORMAT='shots-1'
RATES=(24,48,60)
ROLES={'plan':('plan-2','plan-2'),'stage':('stage','stage-1'),'motion':('motion','motion-3'),'intent':('audio-intent','audio-intent-1')}
class Refused(ValueError):pass
def need(ok,msg):
    if not ok:raise Refused(msg)
def canon(d):return W.canon(d)
def semantic_plan(p):return W.sha(W.canon({k:v for k,v in p.items() if k!='plan_sha256'},ascii=False))
def aligned_slots(shots,aligned,C):
    """Canonical full-shot narration slots from exactly mapped source words.
    A slot may not be narrowed to word timestamps, merged across a cut, or
    silently moved into another shot even if the literal words still fit.
    Independently replayed AL timing is required by the caller.
    """
    need(isinstance(aligned,dict) and aligned.get('format')=='narration-aligned-timing-1','spoken intent needs actual aligned narration source')
    need(type(aligned.get('samples_n')) is int and aligned['samples_n']==C.samples_n and rational(aligned['hz'],positive=True)==C.hz and rational(aligned['duration'],positive=True)==C.duration,'narration must share exact native clock: replan')
    ashot=aligned.get('shots');words=aligned.get('words')
    need(isinstance(shots,list) and shots and isinstance(ashot,list) and len(ashot)==len(shots) and isinstance(words,list),'narration shot/word roster differs')
    need([w.get('i') for w in words]==list(range(len(words))) and all(type(w.get('i')) is int for w in words),'invalid exact word roster')
    cursor=0;part=[];seen=set();result=[];previous=Fraction(0)
    for q,s in zip(ashot,shots):
        sid=s['id'];need(isinstance(sid,str) and sid and sid not in seen,'duplicate native shot identity');seen.add(sid)
        need(q['id']==sid and q['native_range']==s['i'],'narration cut or shot differs: replan '+sid)
        a,b=[C.sample_i(x) for x in s['i']];part.append(ShotClock(C,C,a,b,a))
        x,y=q['word_range'];need(type(x) is int and type(y) is int and x==cursor and x<=y<=len(words),'word coverage differs')
        for w in words[x:y]:
            t,u=[rational(v) for v in w['time']]
            need(w.get('shot_id')==sid and isinstance(w.get('text'),str) and w['text'].strip() and previous<=t<u and C.time(a)<=t and u<=C.time(b),'word time or identity crosses exact source shot cut')
            previous=u
        if y>x:result.append(dict(id='narration:'+sid,text=' '.join(w['text'] for w in words[x:y]),i=[a,b]))
        cursor=y
    for rate in RATES:validate_partition(C,part,rate)
    need(cursor==len(words) and bool(result),'missing spoken words')
    return result

def verify_sound_narration(shots,sound,aligned,C):
    """Downstream sound worker/master independent exact shot clock readback.
    No new narration, silence inference, or acoustic approval.
    """
    need(shots.get('format')==FORMAT and shots.get('version')==VERSION and shots.get('narration_timing_sha256')==W.sha(canon(aligned)),'stale or foreign exact aligned narration timing in shot plan')
    expected=aligned_slots(shots['shots'],aligned,C)
    need(shots.get('narration')==expected and shots.get('dialogue')==[],'shot plan narration slots differ from exact aligned shot partition')
    slots=sound['slots']
    need(all(s.get('kind')=='narration' and not s.get('speaker') for s in slots),'foreign dialogue or speaker in narrator-only plan')
    need([dict(id=s['id'],text=s['text'],i=s['i']) for s in slots]==expected,'sound plan narration slots differ from exact full-shot archive ownership')
    return expected

def derive(plan,stage,motion,intent,*,aligned=None):
    need(plan.get('format')=='plan-2' and stage.get('format')=='stage-1' and motion.get('format')=='motion-3','canonical typed plan, stage and motion required')
    need(plan.get('plan_sha256')==semantic_plan(plan)==stage.get('source',{}).get('plan_sha256'),'wrong canonical plan seal or stage source')
    need(motion.get('parents',{}).get('stage')==W.sha(canon(stage)),'movement is from other stage')
    from finish import local_audio_scope as LA
    local=LA.local(intent);has_voice=LA.voice_required(intent)
    C=MotionClock.from_motion(motion);r=plan.get('fps');need(type(r) is list and len(r)==2 and all(type(x) is int for x in r) and r[0]>0 and r[1]>0,'plan fps must be exact rational');fps=Fraction(*r);need(fps in RATES,'plan fps must be supported')
    plan_shots=plan.get('shots');st_shots=stage.get('shots');need(type(plan_shots) is list and bool(plan_shots) and type(st_shots) is list and len(plan_shots)==len(st_shots),'plan/stage shot inventory differs')
    shots=[];clocks=[];seen=set()
    for p,s in zip(plan_shots,st_shots):
        i=p.get('id');f=p.get('f');need(isinstance(i,str) and i and i not in seen and i==s.get('id'),'duplicate, missing or wrong stage shot ID');seen.add(i)
        need(type(f) is list and len(f)==2 and all(type(x) is int and x>=0 for x in f),'invalid author cut range')
        tick=[exact_index(Fraction(x)*C.hz/fps,'shot cut native index') for x in f]
        need(s.get('i')==tick,'shot cut differs from stage: '+i)
        clocks.append(ShotClock(C,C,*tick,tick[0]));shots.append(dict(id=i,i=tick))
    for r in RATES:validate_partition(C,clocks,r)
    # Dialogue requires separately sourced and aligned voices; the current
    # canonical supplied narrator format deliberately supports one narrator.
    from finish import speech_performance as SP
    speech=LA.speech(plan,intent,samples=int(C.duration*48000))
    need(speech['mode'] in ('narrator_only','no_source_speech') and (not speech['events'] or speech['mode']=='narrator_only'),'explicit diegetic/silent source speech requires separate verified source treatment; no actual dialogue slots supported')
    # Source speech event is not necessarily a diegetic soundtrack voice.
    # This metadata role is explicit; the independent gate below must replay
    # exact signed source-event and spoken-word review before production.
    narration=[]
    if not has_voice:need(aligned is None,'effects-only intent conflicts with local narration source')
    else:
        narration=aligned_slots(shots,aligned,C)
        need(all(q['source_ids']==p.get('units') for q,p in zip(aligned['shots'],plan_shots)),'narration source obligations differ: replan')
    from finish import mix_requirements as MIX
    mix=MIX.declared(intent.get('mix_requirements'),C,shots,plan_shots)
    return dict(format=FORMAT,version=VERSION,shots=shots,narration=narration,dialogue=[],parents=dict(plan=semantic_plan(plan),stage=W.sha(canon(stage)),motion=W.sha(canon(motion)),intent=W.sha(canon(intent))),narration_timing_sha256=W.sha(canon(aligned)) if aligned else None,**({'source_speech':speech} if intent.get('source_speech') is not None else {}),**({'local_audio_scope':LA.marker(intent)} if local else {}),**({'mix_requirements':mix} if mix is not None else {}))

def compile_entries(E,ids,narration=None):
    docs={};refs={}
    for k,(kind,fmt) in ROLES.items():
        i=ids[k]
        if k=='intent':
            from finish import local_audio_scope as LA
            if E[i]['kind']==LA.KIND:kind,fmt=LA.KIND,LA.FORMAT
        d,raw=W.read_json(E,i,{kind});need(d.get('format')==fmt,'wrong '+k+' format');docs[k]=d;refs[k]=dict(id=i,version=E[i]['version'],fingerprint=E[i]['fingerprint'],sha256=E[i]['sha256'])
    aligned=None;source=None
    if narration is not None:
        n,_=W.read_json(E,narration,{'narration'});need(n.get('format')=='narration-set-1','wrong registered narration format');keys=('text','audio','words','scope','plan');parents={x['id']:x for x in E[narration]['parents']};raws={};use={}
        for k in keys:
            hits=[i for i in parents if i in E and E[i]['sha256']==n.get(k)];need(len(hits)==1,'narration source missing or ambiguous: '+k);i=hits[0];need(W.ref_matches(parents[i],i,E),'stale narration source: '+k);h,b=W.regular(E[i]['path'],i,capture=True);need(h==n[k],'changed narration bytes');raws[k]=b;use[k]=i
        need(set(use.values())==set(parents),'foreign narration source parent')
        aligned=AL.align(*(raws[k] for k in keys),{k:n[k] for k in keys},docs['motion']['hz'])
        source=dict(id=narration,sha256=E[narration]['sha256'],version=E[narration]['version'],fingerprint=E[narration]['fingerprint'],inputs=use)
    d=derive(**docs,aligned=aligned);d['registered']=dict(roles=refs,narration=source)
    return d,aligned

def registered(c):
    A=c.m.d['artifacts'];E={}
    for r in A[c.id]['parents']:
        i=r['id'];a=A[i];need((r['version'],r['fp'],r['sha256'])==(a['version'],a['fp'],a['sha256']),'stale direct input '+i);p=c.m.file(i).resolve();h,_=W.regular(str(p),i);need(h==a['sha256'],'changed direct input bytes '+i)
        E[i]=dict(path=str(p),kind=a['kind'],version=a['version'],fingerprint=a['fp'],sha256=a['sha256'],draws=a.get('draws'),draft=bool(a.get('draft')),parents=a['parents'])
    return E
def picks(E):
    ids={}
    for name,(kind,_) in ROLES.items():
        kinds={kind}
        if name=='intent':
            from finish import local_audio_scope as LA
            kinds.add(LA.KIND)
        hit=[i for i,a in E.items() if a['kind'] in kinds];need(len(hit)==1,'exactly one direct '+kind+' required');ids[name]=hit[0]
    ns=[i for i,a in E.items() if a['kind']=='narration'];need(len(ns)<=1,'ambiguous registered narration')
    return ids,ns[0] if ns else None
def gate(c):
    def row(v,msg,kind='measured'):return finding('NATIVE-SHOTS',v,msg,'exact registered plan/stage/motion, native cuts, explicit audio intent and narration source',entity=c.id,units=[c.id] if v=='PASS' else [],required=[c.id],unit='artifact',kind=kind,source='independent shot replay',checker=('finish/shot_plan.py',RULES),artifact=on_record(c.m,c.id,c.file),fault='input' if v=='FAIL' else '')
    try:
        from finish import local_audio_scope as LA
        parents=[q['id'] for q in c.m.d['artifacts'][c.id]['parents']];A=c.m.d['artifacts'];local=[i for i in parents if A[i]['kind']==LA.KIND]
        if local:
            from studio import media_authority as MA
            from finish import production_cels as PC,scene_local_audio_intent as LI
            from gateset import Ctx
            pids=[i for i in parents if A[i]['kind']=='plan-2'];need(len(local)==len(pids)==1,'missing exact local source shot roles')
            LA.registered_bind(c.m,c.project,pids[0],local[0])
            with MA.stage_scope(c.m,c.project,LI.MODE,LI.declaration(local[0])):
                PC.approved(c,c.m,[local[0],pids[0]])
                rows=LI.gate(Ctx(c.root,c.project,c.m.file(local[0]),m=c.m,id=local[0]));need([(x['rule'],x['verdict']) for x in rows]==[('TSLAI-01','PASS')],'independently approved scene-local audio scope held')
        E=registered(c);ids,n=picks(E)
        from motion import grounded_turn_force_authority as GTRF
        a=c.m.d['artifacts'][c.id]
        guards=[q['id'] for q in a.get('guard_parents',[])]
        if any(c.m.d['artifacts'][j]['kind']==GTRF.KIND for j in guards):GTRF.verified_qualification_guards(c.m,list(E),guards)
        if not a['draft'] and GTRF.production_hold(c.m,[ids['motion']],['shot-plan'],qualification_scope=list(c.m._all_upstream(c.id))):
            return [row('NEEDS REVIEW','exact current measured source turn force qualification is missing for this native shot plan','declared')]
        d,al=compile_entries(E,ids,n)
        need(canon(d)==canon(W.exact_json(c.file.read_bytes(),c.id)),'shot plan differs from exact registered replay')
        result=[row('PASS','exact registered shot IDs, all 24/48/60 cuts and source intent replayed')]
        if al:
            from narration import source_review as SR
            e=SR.verify(c.m,n)
            if e is None:result.append(row('NEEDS REVIEW','supplied narration requires independently signed exact words, source meanings and time witness','declared'))
            else:
                from finish import speech_performance as SP
                p,proof,timing=SP.reviewed_voice(c.m,ids['plan'],n)
                need(not proof['witness']['review'].get('diegetic'),'separately reviewed actor dialogue cannot become narrator soundtrack')
                if d.get('source_speech'):
                    SP.reviewed_narrator(c.m,ids['plan'],ids['intent'],n)
                    result.append(row('PASS','explicit narrator-only recap preserves independently reviewed source speech meanings without diegetic actor lip sync'))
                else:result.append(row('PASS','exact current independently signed narration witness and adopted retiming reproduced'))
        return result
    except (ValueError,TypeError,KeyError,AttributeError,OSError) as e:return [row('FAIL',str(e))]
def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--inputs',required=True);p.add_argument('--output',required=True);a=p.parse_args()
    try:
        path,h,E=W.snapshot(a.inputs);ids,n=picks(E);d,_=compile_entries(E,ids,n);W.fresh(path,h,E);out=Path(a.output);W.atomic_output(out,{'shots.json':canon(d)+b'\n'})
    except (ValueError,KeyError,TypeError,OSError) as e:print('REFUSED:',e);return 2
    return 0
REGISTRY=[dict(id='NATIVE-SHOTS',family='native-shots',purpose='exact reusable source and narration to native cuts',applies_to=['studio'],inputs=['plan-2','stage-1','motion-3','audio-intent-1','narration-set-1'],unit='artifact',tolerance='exact native frame and source lineage',tolerance_source='canonical registered input replay',department='planning',severity='blocking',checker='finish/shot_plan.py',controls=['shot_plan:test_wordless_registered','sound_editorial:test_source_authored_mix_targets_two_native_scopes'],faults=['sound_editorial:test_source_authored_mix_targets_two_native_scopes','shot_plan:test_faults','shot_plan:test_spoken_cross_cut_rejected','shot_plan:test_unrelated_turn_authority_guard_cannot_supply_native_shots'])]
if __name__=='__main__':raise SystemExit(main())
