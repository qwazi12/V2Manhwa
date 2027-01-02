"""Unsigned document pins and symbolic clock records only."""
from motion import worker as W
from regress.source_fixture_helpers import pin
from studio import typed_sound_requests as S

CS,PC = S.CS,S.PC


def docpin(i,k,d,nl=True):return pin(i,k,W.sha(W.canon(d)+(b'\n' if nl else b'')))


def unsigned_clocks(graph,record,row):
    local,roles = record['local'],record['global_roles']
    pins = {o['id']:pin(o['id'],o['kind'],PC.digest(o['id']))
            for items in graph[1].values() for o in items}
    clocks = dict(global_native_range=row['native_range'],global_samples=[0,row['native_range'][1]*200])
    common = dict(**clocks,source=pins[graph[1]['source-normalization'][0]['id']],
        reading=pins[graph[1]['reading-normalization'][0]['id']],source_event='unsigned-test-only',
        source_scope_sha256='c'*64,join_sha256='d'*64,sample_rate=48000,channels=2,
        rates=[24,48,60],original_narrator=None,production_release=False)
    scene = dict(**clocks,scene=row['scene'],location=row['location'],
        source_plan_sha256=row['source_plan_sha256'],ordinary_plan=pins[local['plan']],
        native_motion=pins[local['motion']],local_audio_intent=pins[local['audio_intent']],
        local_effects_master=pins[local['effects_master']],effects=pins[local['sound_stems'][CS.EFFECTS]],
        local_samples=clocks['global_samples'],local_voice_included=False,tail_imported=False,
        gain=[1,1],resample=False,fade=False)
    admission = dict(**common,format=CS.A.RULES,actual_mix_verified=False,cuts=[],scenes=[scene],
        authority='CURRENT_APPROVED_WHOLE_SOURCE_EXACT_LOCAL_EFFECTS_AND_ORIGINAL_NARRATOR_ADMISSION_ONLY')
    master = dict(**common,format=CS.MIX.rules(CS.MIX.MASTER),actual_mix_verified=True,
        authority='CURRENT_APPROVED_GLOBAL_SCENE_PCM_AND_INDEPENDENT_LISTENING_ONLY_NO_MUX_OR_RELEASE',
        admission=pins[roles['audio_admission']],pcm=pins[roles['audio_pcm']],
        scene_clocks=[dict(**clocks,scene=row['scene'],effects_master=scene['local_effects_master'])])
    return pins,admission,master
