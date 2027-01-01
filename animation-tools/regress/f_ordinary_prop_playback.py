"""Pure inert source and numeric frame/timing controls, never media."""
import sys,unittest,copy
from pathlib import Path
R=Path(__file__).resolve().parents[1];sys.path[:0]=[str(R),str(R/'studio'),str(R/'gates'),str(R/'regress')]
import run
from film import ordinary_prop_playback as P,ordinary_prop_master as PM
from finish import production_cels as PC
from unittest.mock import patch
def pin(kind,id):return dict(id=id,kind=kind,sha256=PC.digest([id,'bytes']),fp=PC.digest([id,'lineage']),version=1)
def fixture(rate=24,spoken=False,local=False):
    N=960 if spoken else 720;seconds=N//240;motion=dict(format='motion-3',hz=240,samples_n=N+1,samples=[dict(i=i) for i in range(N+1)])
    shots=dict(format='shots-1',shots=[dict(id='first',i=[0,240]),dict(id='follow',i=[240,N])])
    audio=dict(format='audio-intent-1',narration='spoken' if spoken else 'wordless',effects=True)
    narration={'format':'narration-set-1'} if spoken else None
    sound=dict(format='sound-plan-2',sample_rate=48000,rates=[24,48,60],seconds_exact=[seconds,1],slots=[dict(id='voice-slot',kind='narration',i=[100,200],text='Clerk speaks.')] if spoken else [],unheard=[],cues=[dict(id='foot',kind='footstep',i=300,cause=dict(i=300,id='footfall'),event='footfall',t_exact=[5,4],source=dict(seconds_min=.2))])
    refs={k:pin(v,k) for k,v in P.BASE.items()};refs['sound_master']=pin(PM.LOCAL['sound_master'] if local else PM.PROCEDURAL['sound_master'],'sound-master')
    if narration:refs['narration']=pin('narration','narration')
    grant='b'*64;rol={k:refs[v] for k,v in [('visual','visual'),('sound_master','sound_master'),('plan','sound_plan'),('motion','motion'),('shots','shots')]}
    intent=dict(roles=rol,rate=[rate,1],frames_n=seconds*rate,samples_per_channel=seconds*48000,seconds_exact=[seconds,1],pcm_sha256='c'*64)
    d=dict(format=PM.RULES,kind=PM.DECODED,authority='ACTUAL_INDEPENDENT_DECODED_PROP_MIXED_MASTER_TECHNICAL_ONLY',production_release=False,owner_release=False,master=refs['master'],intent=refs['intent'],roles=rol,measurement=dict(rate=[rate,1],frames=seconds*rate,samples_per_channel=seconds*48000,seconds_exact=[seconds,1],pcm_sha256='c'*64,exact_sync=True,master_identity={'sha256':refs['master']['sha256']},video_pts_sha256='d'*64,audio_pts_sha256='e'*64,frame_hashes_sha256='f'*64))
    visual=dict(story_review=refs['visual_review'],source_grant_sha256=grant,visual_only=True)
    review=dict(source_grant_sha256=grant,audio_verified=False)
    plan=dict(format='plan-2',plan_sha256='a'*64)
    return rate,refs,d,intent,visual,review,plan,motion,shots,sound,audio,narration,grant,[dict(principal='prior',key_id='key')]
def answers(job):
    return [dict(id=u['id'],scope_sha256=u['scope_sha256'],master=job['inputs']['master'],decoded=job['inputs']['decoded'],method=P.METHOD,rate=u['rate'],frames=u['frames'],samples=u['samples'],examined=True,verdict='PASS',observations={k:'Synthetic test observation shape only; not actual playback.' for k in u['checks']},defects=[]) for u in job['scope']['units']]
class T(unittest.TestCase):
    def test_two_sources_all_rates(self):
        for rate in (24,48,60):
            for spoken in (False,True):
                j=P.build_job(*fixture(rate,spoken,spoken));u=[x for x in j['scope']['units'] if x['kind']=='playback']
                self.assertEqual(u[0]['samples'][0],0);self.assertEqual(u[-1]['samples'][1],j['scope']['samples_per_channel'])
                self.assertTrue(all(a['samples'][1]==b['samples'][0] and a['frames'][1]==b['frames'][0] for a,b in zip(u,u[1:])))
                self.assertEqual(sum(x['kind']=='speech' for x in j['scope']['units']),int(spoken))
                self.assertFalse(j['owner_release']);self.assertFalse(j['production_release'])
    def test_wrong_roles(self):
        for spoken in (True,False):
            f=fixture(spoken=spoken);refs=f[1];rec={v['id']:(None,v) for v in refs.values()};ids=list(rec)
            self.assertEqual(P.roles(rec,ids,P.JOB),{k:v['id'] for k,v in refs.items()})
            for k in ('master','decoded','sound_master'):
                with self.assertRaises(PC.Invalid):P.roles(rec,[i for i in ids if i!=refs[k]['id']],P.JOB)
            rec['legacy']=(None,pin('film','legacy'))
            with self.assertRaises(PC.Invalid):P.roles(rec,[*ids,'legacy'],P.JOB)
    def test_foreign_master_and_cues(self):
        for k in ('master','clock','audio','visual','cue','missing-cut'):
            a=list(fixture(spoken=True))
            if k=='master':a[2]['master']=pin(PM.MASTER,'foreign')
            elif k=='clock':a[2]['measurement']['samples_per_channel']-=1
            elif k=='audio':a[10]['narration']='wordless'
            elif k=='visual':a[4]['story_review']=pin(P.VS.REVIEW,'foreign')
            elif k=='cue':a[9]['cues'][0]['cause']['i']+=1
            else:a[8]['shots'].pop()
            with self.assertRaises((PC.Invalid,PC.Hold),msg=k):P.build_job(*a)
    def test_coverage_and_fault(self):
        j=P.build_job(*fixture(48,True));a=answers(j);self.assertEqual(P.observations(j,a)['missing'],[])
        self.assertTrue(P.observations(j,a[:-1])['missing'])
        for k in ('master','rate','samples','examined','check','duplicate','fault'):
            b=copy.deepcopy(a)
            if k=='master':b[0]['master']=pin(PM.MASTER,'foreign')
            elif k=='rate':b[0]['rate']=24
            elif k=='samples':b[0]['samples'][1]-=1
            elif k=='examined':b[0]['examined']=False
            elif k=='check':b[0]['observations'].pop(next(iter(b[0]['observations'])))
            elif k=='duplicate':b.append(b[0])
            else:b[0]['defects']=[dict(frame=0,sample=0,category=P.CHECKS[0],observed='Detached limb')]
            with self.assertRaises(PC.Invalid,msg=k):P.observations(j,b)
        a[0]['verdict']='FAIL';a[0]['defects']=[dict(frame=0,sample=0,category=P.CHECKS[0],observed='Detached limb')]
        self.assertTrue(P.observations(j,a)['failures'])
    def test_no_scope(self):
        self.assertFalse(P.REVIEWERS)
        for mode in P.MODES:
            with patch.object(P.CW,'selected_tree',side_effect=AssertionError('no media/source reads')):
                with self.assertRaises(PC.Invalid):P.stage(None,None,None,[],[],None,P.declaration(mode,'fixture',24),mode=mode)
if __name__=='__main__':unittest.main()
