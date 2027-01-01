"""Scoped independently listened local effects master, never a film mix.

The existing PCM/listening verifier is reused after exact private read scope.
The original global narrator remains outside this artifact; no render, synthesis
or PCM write occurs here. This successor is not an ordinary sound-master alias.
"""
from collections import Counter
from pathlib import Path
from manifest import Manifest
from finish import local_audio_scope as LA,scene_local_audio_intent as I,sound_coordinator as SC,sound_master as SM,production_cels as PC,production_cel_worker as CW
from motion import scene_runtime as RT,worker as W
from studio import media_authority as MA,role_output as RO
from world import precipitation_coordinator as TREE
WORKER='finish/scene_local_effects_master.py';MODE=KIND='approved-scene-local-effects-master';RULES=KIND+'-1'
need=PC.need
def declaration(i):
    need(PC.AD.ident(i),'invalid scene-local effects master identity')
    return dict(id=i,kind=KIND,path=RO.scoped(i,KIND+'.json'))
def roles(kinds):
    c=Counter(kinds);return any(c==Counter({**{v:1 for v in SM.BASE.values() if v not in ('audio-intent','sound-worker-pcm')},k:1,'sound-worker-pcm':3}) for k in LA.KINDS)
def scope(intent,ip,D,refs):
    N=intent['local_samples'][1];need(ip['kind']==LA.kind_for(intent) and LA.local(intent) and not LA.voice_required(intent,samples=N),'local effects source scope invalid')
    need(D['format']==SM.FORMAT and D['version']==SM.VERSION and D['authority']=='EXACT_EXISTING_SOUND_MASTER_INPUT_ONLY_NO_FILM_OR_RELEASE' and D['roles']==refs and set(refs)==set(SM.BASE) and refs['audio_intent']=={k:v for k,v in ip.items() if k not in ('kind','fp')}|{'fingerprint':ip['fp']},'wrong native local master source roster')
    need(D['local_audio_scope']==LA.marker(intent) and D['global_mix_authorized'] is False and D['clock']['sample_rate']==48000 and D['clock']['channels']==2 and D['clock']['samples_per_channel']==N and D['clock']['rates']==[24,48,60] and D['source_voice'] is None and D['voice_slots']==[],'wrong local source master clock, narrator or authority')
    P=D['pcm'];need(P['samples_per_channel']==N and P['protected_samples']==0 and set(P['pcm_sha256'])=={'effects','mix','voice'} and all(W.ishex(x) for x in P['pcm_sha256'].values()) and P['pcm_sha256']['effects']==P['pcm_sha256']['mix'] and type(P['peak']) is int and 0<=P['peak']<32767,'wrong local effects-only PCM descriptor')
    for q in D['cue_scope']:
        a,b=q['samples'];need(type(a) is type(b) is int and 0<=a<b<=N and W.ishex(q['asset_pcm_sha256']),'foreign local cue sample scope')
    need(len({q['id'] for q in D['cue_scope']})==len(D['cue_scope']),'duplicate local effect cue')
    return dict(**({k:intent[k] for k in ('origin','chapter_scope','chapter_scope_sha256','join_sha256','source_work','metric_work','normalized','chapter_record','source_panels','ordinary_plan','reviewed_original_narrator')} if intent['format']==LA.CHAPTER_FORMAT else {}),format=RULES,authority='CURRENT_APPROVED_SCENE_LOCAL_EFFECTS_MASTER_ONLY_NOT_GLOBAL_AUDIO_OR_RELEASE',local_audio_intent=ip,source=intent['source'],reading=intent['reading'],source_event=intent['source_event'],scene=intent['scene'],location=intent['location'],local_samples=intent['local_samples'],global_samples=intent['global_samples'],global_narration=intent['global_narration'],master=D,local_voice_included=False,local_mix_is_effects_only=True,global_narrator_added=False,global_mix_authorized=False,production_release=False)
def declared_scope(project,o,s,g,rec):
    need(RO.matches(o,declaration(o['id'])),'wrong scoped local effects master declaration')
    ids=[i for i in s if rec[i][1]['kind']!='code']
    hits=[st for st in project['stages'] if st.get('run')==['{py}',WORKER,MODE] and st.get('makes')==[o]]
    need(len(hits)==1 and not hits[0].get('diagnostic') and hits[0]['inputs']==ids and not hits[0].get('guard_inputs') and not any(rec[i][1]['kind']!='code' for i in g) and roles(rec[i][1]['kind'] for i in ids),'exact local effects master selected roles required')
    return hits[0]
def preflight(m,root,project,selected,declared):
    MA.active(MODE);MA.require(m,project,MODE,declared)
    A=m.d['artifacts'];ids=[i for i in selected if A[i]['kind']!='code']
    need(roles(A[i]['kind'] for i in ids) and all(not A[i]['draft'] for i in ids),'non-draft exact previously approved local PCM package required')
    ip=next(i for i in ids if A[i]['kind'] in LA.KINDS);shot=next(i for i in ids if A[i]['kind']=='shot-plan');p=[r['id'] for r in A[shot]['parents'] if A[r['id']]['kind']=='plan-2']
    need(len(p)==1 and ip in [r['id'] for r in A[shot]['parents']],'foreign approved local source shot')
    LA.current_scope(m,root,project,ip,p[0]);MA.active(MODE)
def derive(m,c,rec,s,g,declared):
    preflight(m,c.root,c.project,s,declared)
    st=declared_scope(c.project,declared,s,g,rec);ids,P,M=SC.roles(rec,s,st,'sound-master',g)
    need(rec[ids['audio_intent']][1]['kind'] in LA.KINDS,'ordinary global audio intent cannot enter local effects master')
    PC.approved(c,m,[*s,*g])
    actual,_=SM._listening_ids(m,ids['report']);need(actual==ids,'local master selected roster differs from independently listened exact report')
    D=SM.from_snapshot(SC.snap(rec,s),ids);SM.independent_listening(m,ids['report'],D)
    ip=ids['audio_intent'];refs={k:SM.pin(i,rec[i][1]) for k,i in ids.items()}
    return scope(RT.read(rec,ip),RT.pin(rec,ip),D,refs)
def stage_metadata(m,root,project,selected,guards,output,declared,*,approved_media=False):
    need(approved_media is True,'separate signed scene-local effects master source/PCM read scope required')
    preflight(m,root,project,selected,declared)
    folder=CW.attempt_folder(m,output);live,c,rec=TREE.selected_tree(m,root,project,selected,guards)
    d=derive(live,c,rec,selected,guards,declared);raw=W.canon(d)+b'\n'
    def fresh():
        n,ct,re=TREE.selected_tree(live,root,project,selected,guards);need(re==rec and n.d==live.d,'local effects master source/PCM ancestry changed')
    fresh();W.atomic_output(folder,{declared['path']:raw});f=folder/declared['path']
    try:fresh();need(f.read_bytes()==raw,'local effects master bytes changed')
    except Exception:
        if f.is_file() and not f.is_symlink() and f.read_bytes()==raw:f.unlink()
        raise
    from studio import scene_runtime_receipts as RR
    return RR.build(MODE,False,declared,raw,rec,selected,guards)
def gate(c):
    a=c.m.d['artifacts'][c.id]
    def row(v,msg):return dict(rule='TSLEM-01',verdict=v,entity=c.id,shot='all',unit='artifact',units=[c.id] if v=='PASS' else [],missing_units=[] if v=='PASS' else [c.id],observed=str(msg)[:300],expected='current exact independently listened local effects-only PCM, original global narrator separate',evidence=dict(kind='measured',source='approved source + independent exact existing local PCM/listening replay',checker=WORKER,checker_version=RULES,artifact=c.id,version=a['version'],fingerprint=a['fp'],sha256=a['sha256']))
    try:
        need(a['kind']==KIND and not a['draft'],'exact new approved local effects master role required')
        s=PC.selected(a);g=PC.guarded(a);o=declaration(c.id);preflight(c.m,c.root,c.project,s,o)
        m=Manifest(c.m.path,project=c.m.project,trust=c.m.trust);rec=PC.exact(m,c,c.id);need(rec[c.id][1]==a,'stale local effects master')
        st=declared_scope(c.project,o,s,g,rec);rel=Path(a['path']);want=Path(o['path']);scoped=rel.parts==want.parts or (len(rel.parts)==len(want.parts)+3 and rel.parts[:2]==('.store',st['id']) and rel.parts[3:]==want.parts)
        need(not rel.is_absolute() and '..' not in rel.parts and scoped and rec[c.id][0]==m.root.resolve()/rel==Path(c.file).resolve(),'foreign scoped local effects master path')
        d=derive(m,c,rec,s,g,o);need(c.file.read_bytes()==W.canon(d)+b'\n','local effects master differs from exact current approved replay')
        need(PC.exact(Manifest(m.path,project=m.project,trust=m.trust),c,c.id)==rec,'local effects master ancestry changed')
        return [row('PASS','exact approved local effects-only master, independently listened; original global narrator and final mix separate')]
    except (PC.Hold,MA.Refused) as e:return [row('NEEDS REVIEW',e)]
    except (Exception,SystemExit) as e:return [row('FAIL',e)]
REGISTRY=[dict(id='TSLEM-01',family='typed-scene-runtime-sound',department='sound',purpose='actual independently listened local effects-only PCM in exact source scene scope; no global mix or release',applies_to=['studio'],inputs=[I.KIND,'sound-worker-report','sound-worker-pcm','motion','shot-plan','sound-plan','soundtrack'],unit='artifact',tolerance='exact source/native clock and PCM identity, independent actual listening',tolerance_source='existing sound master and current enrolled listening gate',severity='blocking',checker=WORKER+':gate',controls=[],no_control_reason='actual independently approved private PCM/listening scope unavailable; metadata controls only',faults=['scene_local_effects_master:test_metadata_two_sources','scene_local_effects_master:test_no_scope'])]
