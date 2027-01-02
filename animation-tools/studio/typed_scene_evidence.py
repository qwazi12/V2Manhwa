"""Typed source, effects and physical evidence for ordinary scene completion.

The completion worker owns the execution scope, live receipts, selected role
checks and final holds. Reconstruct the original job here, without manufacturing
a chapter scope, panel coverage, new approval or any media.
"""
from assets import original_authoring as OA
from finish import scene_local_audio_intent as I, scene_local_effects_master as LM
from world import scene_global_state_admission as G

W, MW, RT, need = G.W, G.MW, G.RT, G.need


def _projection(source,reading,metric,wp,runtime,rp,pp,event):
    """Pure metadata projection. The original one-world job fixes all clocks."""
    G.docpin(wp,MW.KIND,metric)
    for key,kind,doc in (('source','story-source',source),('reading','story-reading',reading)):
        p = metric[key]
        MW.I.pin_shape(p,kind)
        need(p['sha256']==W.sha(W.canon(doc,ascii=False)+b'\n'),'different normalized typed '+key)
    assembly = G.SA.compile(source,reading)
    jobs = G.SJ.compile(source,reading,assembly)
    need(len(assembly['scenes'])==len(jobs['scenes'])==len(metric['scenes'])==1
         and metric['format']==MW.RULES and metric['source_event']==event
         and metric['assembly_sha256']==assembly['assembly_sha256']
         and metric['clock']==assembly['clock'] and metric['production_release'] is False
         and metric['physical_state_verified'] is False
         and metric['work_sha256']==G.X.sha({k:v for k,v in metric.items() if k!='work_sha256'}),
         'wrong typed metric work, scene count or source event')
    projected,job,local = assembly['scenes'][0],jobs['scenes'][0],metric['scenes'][0]
    window = job['window']
    canonical = OA.entity(metric['raw_source']['sha256'],job['location'])
    expected = dict(scene=job['scene'],scene_job_sha256=job['job_sha256'],
        source_location=job['location'],canonical_location=canonical,source_units=job['source_units'],
        source_events=job['source_events'],global_frames=projected['global_frames'],
        native_range=window['native_range'],source_plan_sha256=job['plan_sha256'])
    need(W.canon({k:local[k] for k in expected})==W.canon(expected)
         and runtime['scope']['work']==wp and runtime['scope']['source']==metric['source']
         and runtime['scope']['reading']==metric['reading'] and runtime['scope']['location']==job['location']
         and runtime['scope']['source_events']==job['source_events'],
         'different original scene, source job, metric, location or timing')
    plan = G.OP.scope(runtime,rp,source,reading,event)
    G.docpin(pp,'plan-2',plan)
    lo,hi = window['native_range']
    need(lo==0 and hi==assembly['clock']['native_samples']-1 and hi>0
         and set(window['exports'])=={'24','48','60'},'incomplete original story interval')
    src = dict(source_event=event,source_work=wp,source=metric['source'],reading=metric['reading'],
               assembly_sha256=assembly['assembly_sha256'])
    scene = dict(scene=job['scene'],canonical_location=canonical,source_units=job['source_units'],
                 source_events=job['source_events'],local_native_range=[0,hi],global_native_range=[lo,hi],
                 local_samples=[0,hi*200],global_samples=[0,hi*200],exports=window['exports'],
                 plan=pp,runtime=rp)
    return src,scene,projected,job


def _audio(source,reading,runtime,rp,original,op,intent,ip,mix,refs):
    """Replay the original effects-only projection and exact local references."""
    need(original['narration']=='wordless' and intent['format']==I.RULES
         and W.canon(intent)==W.canon(I.scope(source,reading,runtime,rp,original,op)),
         'foreign original audio intent, scene or clock')
    G.docpin(ip,I.KIND,intent)
    need(W.canon(mix)==W.canon(LM.scope(intent,ip,mix['master'],refs)),
         'foreign scene-local effects master')


def current(m,c,rec,z,intent,mix):
    """Called only after the completion worker checks the signed live parents."""
    from studio import chapter_scene_completion as C, native_role_selection as NRS
    G.MA.active(C.MODE)
    need(m.project==c.project['name'] and m.source_ok(),'current typed source required')
    pin = lambda i: G.pin(rec,i)
    read = lambda i: G.read(rec,i)
    selected = lambda i: G.selected(rec,i)
    parent = lambda i,k: G.one(rec,selected(i),k)
    ri,pi,ji = z['runtime_plan'],z['plan'],z['state_join']
    review = parent(ri,RT.REVIEW)
    returned = parent(review,RT.L.RETURN)
    wi = parent(parent(returned,RT.L.REVIEW),MW.KIND)
    si,di = parent(wi,'story-source'),parent(wi,'story-reading')
    G.PC.wait(NRS.witness_default(m,wi,'local-metric-work') and NRS.witness_default(m,ji,'native-state-join'),
              'missing registered metric or native state evidence')
    runtime,metric,source,reading = map(read,(ri,wi,si,di))
    need(runtime['review']==pin(review) and runtime['scope']==read(review)
         and runtime['scope']['metric_return']==pin(returned)
         and selected(pi)==[ri] and metric['source']==pin(si) and metric['reading']==pin(di)
         and metric['raw_source']==pin(metric['raw_source']['id']),
         'different selected runtime, original metric work or source')
    src,scene,projected,job = _projection(source,reading,metric,pin(wi),runtime,pin(ri),pin(pi),
                                        m.d['source']['event'])
    ai,mi = z['audio_intent'],z['effects_master']
    oi = parent(ai,'audio-intent')
    ids = {k:p['id'] for k,p in mix['master']['roles'].items()}
    need(selected(ai)==[ri,oi] and set(ids)==set(LM.SM.BASE)
         and len(set(ids.values()))==len(ids)==len(selected(mi)) and set(ids.values())==set(selected(mi))
         and ids['audio_intent']==ai and ids['motion']==z['motion'] and ids['shots']==z['shot_plan']
         and ids['sound_plan']==z['sound_plan'],'foreign or incomplete selected local effects package')
    refs = {k:LM.SM.pin(i,rec[i][1]) for k,i in ids.items()}
    _audio(source,reading,runtime,pin(ri),read(oi),pin(oi),intent,pin(ai),mix,refs)
    G.docpin(pin(mi),LM.KIND,mix)
    join = read(ji)
    need(all(p['id'] in selected(ji) and pin(p['id'])==p for p in join['roles'].values()),
         'foreign or guard-only typed state role')
    items = dict(runtime=ri,plan=pi,stage=z['stage'],motion=z['motion'],camera=z['camera'],
                 tracks=join['roles']['actor-tracks']['id'],air=join['roles']['air-tracks']['id'],
                 prop_proof=join['roles']['prop-proof']['id'])
    payload = {k:read(i) for k,i in items.items() if k!='runtime'}
    payload['runtime'] = runtime
    payload.update({('prop' if k=='prop_proof' else k)+'_pin':pin(i) for k,i in items.items()})
    payload.update(join=join,join_pin=pin(ji),physical_witnesses=G.physical_witnesses(m,z['motion'],rec))
    state = G.local(metric,pin(wi),projected,job,payload)
    G.MA.active(C.MODE)
    return src,scene,state
