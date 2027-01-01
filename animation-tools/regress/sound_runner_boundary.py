"""Closed multi-output sound declaration and receipt controls: no codec or media."""
import copy,sys,tempfile,unittest,json
from pathlib import Path
from unittest.mock import patch
ROOT=Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT),str(ROOT/'studio')]
import run as R,lineage as L
from finish import sound_coordinator as S
class Tests(unittest.TestCase):
    def stage(self,mode):
        d=S.STEMS if mode=='sound-stems' else {S.MASTER:'sound-master'}
        return dict(id='sound',needs=['data'],inputs=['input'],run=['{py}',R.SOUND_WORKER,mode],makes=[dict(id='out'+str(i),kind=k,path=p) for i,(p,k) in enumerate(d.items())])
    def test_exact_multi_output_declaration(self):
        s=self.stage('sound-stems')
        self.assertEqual(R.coordinator_mode(s),'sound-stems')
        self.assertEqual(R.coordinator_execution('sound-stems'),'in-process-sound')
        self.assertEqual(R.coordinator_mode(self.stage('sound-master')),'sound-master')
        for fault in ('missing','extra','wrong','duplicate','diagnostic','implicit'):
            t=copy.deepcopy(s)
            if fault=='missing':t['makes'].pop()
            if fault=='extra':t['makes'].append(dict(id='new',kind='data',path='added.json'))
            if fault=='wrong':t['makes'][0]['kind']='data'
            if fault=='duplicate':t['makes'][1]['id']=t['makes'][0]['id']
            if fault=='diagnostic':t['diagnostic']=True
            if fault=='implicit':t['inputs']=[]
            with self.subTest(fault=fault),self.assertRaises(ValueError):R.coordinator_mode(t)
    def test_actual_dispatch_code_only_refuses_before_worker(self):
        s=self.stage('sound-stems')
        for auth in (False,None,1):
            with patch.object(S,'run_stems',side_effect=AssertionError('forbidden')) as w,self.assertRaisesRegex(ValueError,'code-only'):
                R.coordinator_call('sound-stems',None,{},[],[],None,declared=s['makes'],approved_media=auth)
            w.assert_not_called()
    def test_full_runner_default_replay_scope(self):
        from finish import sound_worker as SW
        def run_probe(*a,**kw):
            with self.assertRaisesRegex(SW.ST.Bad,'code-only'):
                SW.ST._codec('ffprobe',['forbidden'],text=True)
            with patch.object(SW.ST,'_pin',return_value='/fake'):
                with self.assertRaisesRegex(SW.ST.Bad,'code-only'):
                    with SW.ST.codec_scope({'ffmpeg':{},'ffprobe':{}},SW.ST.time.monotonic()+1):pass
            return 'safe',0
        with patch.object(R,'_run',side_effect=run_probe),patch.object(SW.ST.subprocess,'run') as proc:
            self.assertEqual(R.run('fixture.json'),('safe',0))
            proc.assert_not_called()
    def test_exact_all_output_receipt(self):
        for mode in ('sound-stems','sound-master'):
            s=self.stage(mode)
            files={o['path']:dict(sha256='a'*64,bytes=8) for o in s['makes']}
            from finish import procedural_sound_source as PS
            roles=([*S.BASE.values(),*sorted(PS.EXTRA),'wind-source','wind-contract','wind-pin','wind-field','skeleton'] if mode=='sound-stems' else list(S.SM.BASE.values()))
            I=[dict(id='in'+str(i),kind=k,version=1,fp='b'*64,sha256='c'*64) for i,k in enumerate(roles)];s['inputs']=[p['id'] for p in I]
            more=dict(tools={k:dict(path='/inert/'+k,sha256='a'*64) for k in ('ffmpeg','ffprobe')},samples_per_channel=48,report_sha256=files[next(o['path'] for o in s['makes'] if o['kind']=='sound-worker-report')]['sha256'],unresolved=[],requires_independent_listening=True,codec_supervision='exact pinned executable before/after each invocation; shared monotonic child-process deadline') if mode=='sound-stems' else dict(samples_per_channel=48,requires_gate=S.SM.RULES)
            w=dict(format=S.RULES,mode=mode,authority='STAGED_UNAPPROVED_SOUND_METADATA_OR_STEMS_ONLY',selected=I,guards=[],production_approved=False,provider_authorized=False,release=False,**more,outputs={o['id']:dict(kind=o['kind'],path=o['path'],**files[o['path']]) for o in s['makes']})
            self.assertTrue(L.sound_proof_matches(s,w,files,I,[]))
            for fault in ('missing','foreign','wrong_hash','wrong_size','released'):
                q=copy.deepcopy(w)
                k=s['makes'][-1]['id']
                if fault=='missing':q['outputs'].pop(k)
                if fault=='foreign':q['outputs'][k]['path']='foreign.wav'
                if fault=='wrong_hash':q['outputs'][k]['sha256']='b'*64
                if fault=='wrong_size':q['outputs'][k]['bytes']=9
                if fault=='released':q['release']=True
                self.assertFalse(L.sound_proof_matches(s,q,files,I,[]))
if __name__=='__main__':unittest.main()
