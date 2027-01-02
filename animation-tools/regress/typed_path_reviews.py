"""Pure test-only review inputs from one original scene's actual declaration grid.

The canvas, every pixel/PCM hash, stream record, cue and state row below is
symbolic. Nothing is decoded, signed, registered, qualified or approved.
"""
from copy import deepcopy
from fractions import Fraction

from regress import typed_review_fixture as S, typed_story_advance as A
from regress.typed_review_fixture import docpin
from studio import typed_review_handoff as H
from world import source_recurrence_review as RR

F,M,VR,PC = H.F,H.M,H.VR,H.PC
V,G = VR.V,VR.G


def _visual(test,graph,row,local,pins,common,assembly,scene):
    # Use only the frame proofs selected by the scene's actual rendered stage.
    by,_,_,_,selected,_ = graph
    rendered, = [s for s in by if any(o['id']==local['rendered'] for o in by[s].get('makes',()))]
    inputs = selected[rendered]
    candidate, = [i for i,(_,o) in inputs.items() if o['kind']==V.PROP_CANDIDATE]
    from render import ordinary_prop_scene_bridge as SB
    shots = [dict(id=q['local_shot'],i=q['window']['native_range']) for q in assembly['global_shots']]
    roles = {k:pins[local[k]] for k in ('plan','motion','camera','rendered')}
    s = dict(scene,roles=roles,candidate=pins[candidate],source_shots=shots,rates={})
    v = dict(common,format=V.RULES,visual_profile='ordinary-prop',canvas=[128,128],
             source_work=pins[row['metric_work']],assembly_sha256=assembly['assembly_sha256'],
             clock=assembly['clock'],scenes=[s],rates={},cut_review=[],actual_video_written=False,
             whole_video_decoded=False,whole_visual_reviewed=False,audio_verified=False,
             production_release=False,authority='EXACT_CURRENT_LOCAL_VISUAL_SOURCE_ASSEMBLY_ADMISSION_ONLY')
    for r in V.RATES:
        k,step = str(r),240//r
        frames = [by[sid]['makes'][0] for sid,o in inputs.values() if o['kind']==SB.FRAME and o['fps']==r]
        n = len(frames)
        test.assertEqual(n,assembly['clock']['exports'][k])
        test.assertEqual([(o['frame'],o['frames'],o['shot']) for o in frames],
                         [(t//step,[t,t+1],q['id']) for q in shots for t in range(*q['i'],step)])
        pixels = [PC.digest(['TEST_ONLY',candidate,o['frames'][0]]) for o in frames]
        rows = [[row['scene'],o['frame'],o['frames'][0],o['shot'],p] for o,p in zip(frames,pixels,strict=True)]
        s['rates'][k] = dict(clip=pins[local['clips'][k]],destination_frames=[0,n],source_frames=[0,n],
            frame_count=n,native_step=step,global_native_range=row['native_range'],
            source_native_range=row['native_range'],ordered_bgr_sha256=pixels,frame_roster_sha256=V.hashrows(pixels))
        v['rates'][k] = dict(frames=n,fps=[r,1],native_step=step,duration=[n,r],
                             ordered_frame_roster_sha256=V.hashrows(rows))
    return v


def _numeric(d,v,output):
    # Existing numeric checker, fed no media and no real decoder observations.
    r,n,total = d['rate'][0],d['frames_n'],d['samples_per_channel']
    w,h = d['size']
    streams = [dict(codec_type='video',codec_name='h264',pix_fmt='gbrp',width=w,height=h,
                    avg_frame_rate=str(r),r_frame_rate=str(r),start_pts=0,time_base='1/24000',
                    duration_ts=n*24000//r),
               dict(codec_type='audio',codec_name='pcm_s16le',sample_rate='48000',channels=2,
                    time_base='1/48000',start_pts=0,duration_ts=total)]
    pts = [dict(media_type='video',pts=i*24000//r,best_effort_timestamp=i*24000//r,
                duration=24000//r) for i in range(n)]
    hashes = [(Fraction(i,r),Fraction(1,r),w*h*3,p) for i,p in enumerate(M.expected_pixels(v,r))]
    samples = [dict(media_type='audio',pts=0,best_effort_timestamp=0,nb_samples=total)]
    pcm = d['pcm_sha256']
    return M.decoded_scope(d,v,streams,pts,hashes,samples,pcm,pcm,total,
                           dict(sha256=output['sha256'],bytes=1))


def _mixed(r,source,reading,v,a,state,soundplans,roles,output,ids):
    total = v['global_samples'][1]
    s, = a['scenes']
    record = dict(s,destination_frames=v['scenes'][0]['rates'][str(r)]['destination_frames'],
                  visual=v['scenes'][0]['rates'][str(r)])
    common = {k:a[k] for k in ('source','reading','source_event','source_scope_sha256',
                               'join_sha256','global_samples','global_native_range')}
    d = dict(common,format=M.rules(M.ADMISSION),rate=[r,1],size=v['canvas'],roles=roles,
        frames_n=v['clock']['exports'][str(r)],seconds_exact=[total,48000],samples_per_channel=total,
        frames_sha256=v['rates'][str(r)]['ordered_frame_roster_sha256'],
        ordered_bgr_sha256=V.hashrows(M.expected_pixels(v,r)),pcm_sha256=roles['audio_pcm']['sha256'],
        scenes=[record],cut_review=[],source_recurrence_review=[],original_narrator=None,
        state_admission=roles['state_admission'],state_recurrence_review=M.state_review_scope(state,None),
        visual_independent_review=roles['visual_review'],audio_transition_review=[],
        audio_independent_listening=roles['audio_master'],actual_mux_written=False,
        actual_final_decoded=False,actual_aggregate_playback_review=False,production_release=False,
        authority='EXACT_CURRENT_APPROVED_WHOLE_SOURCE_AV_MUX_ADMISSION_ONLY')
    ap = docpin(ids['admission'],M.ADMISSION,d)
    aggregate = dict(scenes=d['scenes'],cuts=[],source_recurrences=[],original_narrator=None,
                     state_admission=d['state_admission'],state_recurrence_review=None,
                     visual_review=d['visual_independent_review'],audio_transition_review=[],
                     audio_listening=d['audio_independent_listening'],actual_full_mixed_playback_reviewed=False)
    decoded = dict(common,format=M.rules(M.DECODED),rate=[r,1],admission=ap,mixed_output=output,
                   authority='ACTUAL_INDEPENDENT_GLOBAL_AV_DECODE_TECHNICAL_ONLY',
                   measurement=_numeric(d,v,output),aggregate_review_scope=aggregate,
                   actual_final_aggregate_review=False,production_release=False)
    dp = docpin(ids['decoded'],M.DECODED,decoded)
    return d,decoded,dp,output,ap,v,a,state,source,reading,None,soundplans


def questions(test,graph,documents,row,local,sound,visual,ordered,bound):
    """Run the production question compilers on this exact source and its role IDs."""
    source,reading = documents
    asm = F.SA.compile(source,reading)
    jobs = F.J.compile(source,reading,asm)
    join = F.JOIN.compile(source,reading,asm,jobs)
    job, = jobs['scenes']
    test.assertEqual((job['scene'],job['window']['native_range']),(row['scene'],row['native_range']))
    test.assertEqual((join['cuts'],join['recurrences']),([],[]))
    pins,a,master = S.unsigned_clocks(graph,sound,row)
    master['join_sha256'] = a['join_sha256'] = join['join_sha256']
    S.S._check_clocks(sound,row,pins,a,master)
    common = {k:a[k] for k in ('source','reading','source_event','global_samples',
                               'global_native_range','join_sha256')}
    scene = {k:job[k] for k in ('scene','location','source_units','source_events')}
    scene.update(global_native_range=row['native_range'],global_samples=common['global_samples'])
    v = _visual(test,graph,row,local,pins,common,asm,scene)
    vp = docpin(visual['visual_admission'],V.KIND,v)
    work = dict(format=RR.WORK,source=a['source'],reading=a['reading'],source_event=a['source_event'],
                assembly_sha256=asm['assembly_sha256'],actual_global_transport_verified=False,
                actual_diegetic_elapsed_verified=False,production_release=False,local_debts=[],rows=[])
    state = dict(work,format=F.STATE.RULES,transition_work=work,source_identity_transitions=[],
                 recurring_location_transitions=[],global_physical_world=None,holds=[],
                 status='CURRENT_LOCAL_PHYSICAL_AND_GLOBAL_EDITORIAL_SCOPE_ONLY',
                 metric_work=v['source_work'],global_native_range=row['native_range'],
                 scenes=[dict(scene,global_editorial_i=row['native_range'],local_review_debts=[],
                              roles=v['scenes'][0]['roles'])])
    audio, = a['scenes']
    audio.update(scene)
    # One symbolic cue per told event tests exact source-aligned sample scopes.
    # This is not the actual sound design or an assertion that a cue exists.
    audio['cues'] = []
    for action in asm['global_actions']:
        if action['role']=='told':
            ev = action['event']
            span = [i*2000 for i in action['global_frames']]
            audio['cues'].append(dict(id='test-'+ev,cause=dict(test_only=True,event=ev),
                global_samples=span,local_samples=span,asset_pcm_sha256=PC.digest(['TEST_ONLY',ev])))
    test.assertTrue(audio['cues'])
    sounds = [dict(scene=row['scene'],pin=pins[local['sound_plan']],motion={},
                   master=pins[local['effects_master']],plan=dict(format='sound-plan-2',sample_rate=48000,
                   motion=audio['native_motion'],seconds_exact=[a['global_samples'][1],48000],
                   slots=[],silences=[],unheard=[],cues=[dict(id=q['id'],cause=q['cause']) for q in audio['cues']]))]
    packets = {}
    for rate in V.RATES:
        k = str(rate)
        vis,mix = visual['rates'][k],bound['rates'][rate]
        n = asm['clock']['exports'][k]
        clip = pins[vis['clip']]
        desc = G.descriptor(v,vp,clip,rate,dict(sha256=clip['sha256'],bytes=1),{},a['source_scope_sha256'])
        mp = docpin(vis['master'],G.MASTER,desc)
        units = VR.units(v,desc,vp,mp,clip)
        test.assertEqual([i for u in units for i in u['scope']['frame_ids']],list(range(n)))
        base = dict(source_work=v['source_work'],frames_n=n,rate=rate,approved=False,release=False,
                    maker_opinion='TEST_ONLY_NEVER_EXPOSE',test_only=True)
        packets[vis['review']] = dict(base,format=VR.HUMAN_RULE,units=units,admission=vp,master=mp,clip=clip)
        roles = {key:pins[i] for key,i in zip(M.BASE,ordered[rate],strict=True)}
        test.assertEqual([roles[x]['id'] for x in ('visual_admission','visual_clip','visual_master')],
                         [vp['id'],clip['id'],mp['id']])
        roles.update(visual_admission=vp,visual_master=mp)
        data = _mixed(rate,source,reading,v,a,state,sounds,roles,pins[mix['mixed_output']],mix)
        units = F.units(*data)
        packets[mix['review']] = dict(base,format=F.HUMAN_RULE,units=units,
            decoded=data[2],mixed_output=data[3],admission=data[4])
        for kind in ('mixed-picture-with-sound','mixed-listening'):
            parts = [u['scope'] for u in units if u['scope']['kind']==kind]
            test.assertEqual([i for s in parts for i in s['frame_ids']],list(range(n)))
            test.assertEqual([s['samples'] for s in parts],
                             [[i*(48000//rate) for i in s['frames']] for s in parts])
        test.assertEqual([u['scope']['source_records']['event']['id'] for u in units
                          if u['scope']['kind']=='source-event'],[q['cause']['event'] for q in audio['cues']])
        test.assertEqual([u['scope']['samples'] for u in units if u['scope']['kind']=='actual-causal-sound'],
                         [q['global_samples'] for q in audio['cues']])
        test.assertEqual([u['scope']['samples'] for u in units if u['scope']['kind']=='explicit-source-wordless'],
                         [a['global_samples']])
        # Omitted proof frame, altered PCM length and missing cue cannot be reviewed.
        wrong = deepcopy(v)
        wrong['scenes'][0]['rates'][k]['ordered_bgr_sha256'].pop()
        with test.assertRaises(ValueError):
            VR.units(wrong,desc,vp,mp,clip)
        stale = dict(data[1],measurement=dict(data[1]['measurement'],samples_per_channel=a['global_samples'][1]-1))
        with test.assertRaises(ValueError):
            F.units(data[0],stale,*data[2:])
        broken = deepcopy(sounds)
        broken[0]['plan']['cues'].pop()
        with test.assertRaises(ValueError):
            F.units(*data[:-1],broken)
    test.assertEqual(len(packets),6)
    return packets


def check(test,home,partial,q,req):
    """Exercise the exact blind projection. No grant, assignment or signature is mocked."""
    _,metric,_,ids = H._selection(partial,home,q)
    picture = q['mode']==VR.MODE
    test.assertEqual(req['source_work']['id'],metric)
    test.assertEqual([req[k]['id'] for k in (('admission','clip','master') if picture
                                             else ('admission','mixed_output','decoded'))],ids)
    blind = H.R._payload(req)
    test.assertEqual(set(blind),{'format','work','approved_plan','rate','units'})
    test.assertNotIn('TEST_ONLY_NEVER_EXPOSE',str(blind))
    test.assertEqual(blind['work']['id'],ids[1])
    test.assertEqual(blind['rate'],q['params']['fps'])
    rows = []
    for unit,item in zip(req['units'],blind['units'],strict=True):
        test.assertEqual(item['frame_ids'],unit['scope']['frame_ids'])
        test.assertEqual(item.get('samples'),unit['scope'].get('samples'))
        subject = {k:unit[k] for k in ('id','scope_sha256','frames','frame_ids_sha256','rate')}
        rows.append(dict(subject,examined=True,verdict='NEEDS REVIEW',defects=[],
                         observed='TEST ONLY. Actual observation remains outstanding.'))
    # A simulated fault on the last owed frame is localizable without
    # counterfeiting any independent reviewer decision or live history.
    frame = blind['units'][0]['frame_ids'][-1]
    rows[0].update(verdict='FAIL',defects=[dict(frame=frame,observed='TEST ONLY frame defect')])
    evidence = F.SEM.validate_observations(req,rows)
    test.assertEqual(len(evidence),len(rows))
    test.assertTrue(all(r['verdict']!='PASS' for r in evidence))
    outside = dict(rows[0],defects=[dict(frame=frame+1,observed='TEST ONLY')])
    for bad in (rows[:-1],rows+[rows[0]],[outside,*rows[1:]],
                [dict(rows[0],scope_sha256='0'*64),*rows[1:]]):
        with test.assertRaises(ValueError):
            F.SEM.validate_observations(req,bad)
    with test.assertRaisesRegex(ValueError,'qualified independent assignment'):
        H.stage(None,partial,home,q,reply=dict(test_only=True,answers=rows))

    # Public command still refuses before authorizing any private read.
    p = home/'spec.json'
    entry = dict(path=str(p),sha256=PC.sha(p.read_bytes()))
    report = PC.sha((home/'setup-entry-report.json').read_bytes())
    out = home/'review-refusal'
    out.mkdir(exist_ok=True)
    grant = A.F.ref(home,'test-no-grant.json',dict(test_only=True))
    packet = A.F.ref(home,'test-unsigned-answers.json',dict(test_only=True,answers=rows))
    ref = A.F.ref(home,'test-review-prefix.json',A.APP.FACTORY.canon(partial))
    result = A.Tests.command(test,entry,'--report-sha256',report,'--project',ref['path'],
        '--project-sha256',ref['sha256'],'--out',str(out),
        '--authorization',grant['path'],'--authorization-sha256',grant['sha256'],
        '--review-request',packet['path'],'--review-request-sha256',packet['sha256'])
    test.assertIn('separate signed owner scope',result['reason'])
    test.assertNotIn('continuation',result)
    test.assertFalse(list(out.iterdir()))
    return len(rows)
