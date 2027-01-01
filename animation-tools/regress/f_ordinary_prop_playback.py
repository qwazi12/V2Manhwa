"""Pure inert source and numeric frame/timing controls, never media."""
import sys,unittest,copy
from pathlib import Path
R=Path(__file__).resolve().parents[1];sys.path[:0]=[str(R),str(R/'studio'),str(R/'gates'),str(R/'regress')]
import run
from film import ordinary_prop_playback as P,ordinary_prop_master as PM
from finish import production_cels as PC
from unittest.mock import patch
from regress import finished_review as FX
from finish import department_duties as DD
def pin(kind,id):return dict(id=id,kind=kind,sha256=PC.digest([id,'bytes']),fp=PC.digest([id,'lineage']),version=1)
def fixture(rate=24,spoken=False,local=False):
    # Two unrelated real plans, each cut into three shots.
    plan,shots,_,mo=FX.split(int(spoken),rate);N=mo['samples_n']-1;seconds=N//240;motion=dict(format='motion-3',hz=240,samples_n=N+1,samples=[dict(i=i) for i in range(N+1)])
    audio=dict(format='audio-intent-1',narration='spoken' if spoken else 'wordless',effects=True)
    narration={'format':'narration-set-1'} if spoken else None
    sound=dict(format='sound-plan-2',sample_rate=48000,rates=[24,48,60],seconds_exact=[seconds,1],slots=[dict(id='voice-slot',kind='narration',i=[100,200],text='Clerk speaks.')] if spoken else [],unheard=[],cues=[dict(id='foot',kind='footstep',i=300,cause=dict(i=300,id='footfall'),event='footfall',t_exact=[5,4],source=dict(seconds_min=.2))])
    refs={k:pin(v,k) for k,v in P.BASE.items()};refs['sound_master']=pin(PM.LOCAL['sound_master'] if local else PM.PROCEDURAL['sound_master'],'sound-master')
    if narration:refs['narration']=pin('narration','narration')
    grant='b'*64;rol={k:refs[v] for k,v in [('visual','visual'),('sound_master','sound_master'),('plan','sound_plan'),('motion','motion'),('shots','shots')]}
    rol.update(report=pin(PM.LOCAL['report'] if local else PM.PROCEDURAL['report'],'report'),mix=pin(PM.LOCAL['mix'] if local else PM.PROCEDURAL['mix'],'mix'))
    intent=dict(roles=rol,rate=[rate,1],frames_n=seconds*rate,samples_per_channel=seconds*48000,seconds_exact=[seconds,1],pcm_sha256='c'*64)
    d=dict(format=PM.RULES,kind=PM.DECODED,authority='ACTUAL_INDEPENDENT_DECODED_PROP_MIXED_MASTER_TECHNICAL_ONLY',production_release=False,owner_release=False,master=refs['master'],intent=refs['intent'],roles=rol,measurement=dict(rate=[rate,1],frames=seconds*rate,samples_per_channel=seconds*48000,seconds_exact=[seconds,1],pcm_sha256='c'*64,exact_sync=True,master_identity={'sha256':refs['master']['sha256']},video_pts_sha256='d'*64,audio_pts_sha256='e'*64,frame_hashes_sha256='f'*64))
    visual=dict(story_review=refs['visual_review'],source_grant_sha256=grant,visual_only=True)
    review=dict(source_grant_sha256=grant,audio_verified=False)
    prior=dict(principal='prior',key_id='key');actual=dict(listener=dict(signer='prior',key_id='key',event='e',finding='f'),report=rol['report'],mix=rol['mix'],master=refs['sound_master'],cues=[dict(id='foot',cause=sound['cues'][0]['cause'],samples=[60000,69600],decision='USE_EXACT_LOCAL_CUE' if local else 'USE_EXACT_PROCEDURAL_CUE',proof_sha256='d'*64)])
    return rate,refs,d,intent,visual,review,plan,motion,shots,sound,audio,narration,grant,[prior],actual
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
    def test_exact_prior_sound_listener_and_approved_cues(self):
        from finish import sound_master as SM,local_sfx_package as LP,local_sfx_mix as L
        from film import mux_worker as MW
        for local in (False,True):
            z=list(fixture(local=local));d=z[2];sound=z[9];c=sound['cues'][0]
            mid=z[1]['sound_master']['id'];rid=d['roles']['report']['id'];mix=d['roles']['mix']['id']
            rec={p['id']:(None,p) for p in [z[1]['sound_master'],d['roles']['report'],d['roles']['mix']]}
            actual=dict(signer='real-prior-listener',key_id='prior-key',event='signed-resolution',finding='actual-current-finding')
            master=dict(roles={k:SM.pin(i,rec[i][1]) for k,i in [('report',rid),('mix',mix)]})
            raw=dict(id='foot',cause=c['cause'],samples=[60000,69600])
            binding=None
            if local:
                master.update(listening=actual,pcm=dict(cue_scope=[]));master['roles']['plan']={'id':'exact-plan'}
                binding=dict(unresolved=[],authority='REVIEWED_LOCAL_SOURCE_EDITORIAL_BINDING_ONLY',full_editorial={'cues':[raw]},editorial={'cues':[]},dispositions=[dict(id='cue:foot',decision='OMIT_REDUNDANT_AUXILIARY_CONTACT',scope_sha256='b'*64)])
            else:master['cue_scope']=[raw]
            # Only current exact media/readback boundary mocked, no audio or
            # source payloads on disk. Actual helper must use per-finding
            # independent_resolution, not a whole human verdict map.
            with patch.object(P.RPV,'jd',return_value=master),patch.object(MW,'live_master',return_value=([],['exact current listening rows'])),patch.object(SM,'independent_resolution',return_value=actual) as proc,patch.object(LP,'independent_listening',return_value=actual) as loc,patch.object(LP,'exact_plan',return_value=({},'binding',{})),patch.object(L,'live_catalog',return_value=(binding,{},'binding')):
                a=P.actual_sound_review(None,rec,d,mid,sound);self.assertEqual(a['listener'],actual);self.assertEqual((proc.call_count,loc.call_count),(0,1) if local else (1,0))
                z[-1]=a
                with self.assertRaises(PC.Invalid):P.build_job(*z)
                z[-2].append(dict(principal=actual['signer'],key_id=actual['key_id']))
                q=P.build_job(*z);u=[x for x in q['scope']['units'] if x['kind'] in ('cue','no-added-cue')];self.assertEqual(len(u),1);self.assertEqual(u[0]['kind'],'no-added-cue' if local else 'cue')
                self.assertEqual(u[0]['samples'],[60000,69600])
                changed=copy.deepcopy(z);changed[-1]['cues'][0]['samples'][0]+=1
                with self.assertRaises(PC.Invalid):P.build_job(*changed)
                changed=copy.deepcopy(z);changed[-1]['cues']=[]
                with self.assertRaises(PC.Invalid):P.build_job(*changed)
                bad=copy.deepcopy(master);bad['roles']['mix']['sha256']='f'*64
                with patch.object(P.RPV,'jd',return_value=bad),self.assertRaises(PC.Invalid):P.actual_sound_review(None,rec,d,mid,sound)
    def test_current_signed_listener_resolution_not_generic_owner(self):
        import tempfile
        from regress.sound_listening_work_order import Cases as Intake
        from finish import sound_master as SM, local_sfx_package as LP,local_sfx_mix as L
        from film import mux_worker as MW
        for local in (False,True):
            with tempfile.TemporaryDirectory() as t:
                m,project,people=Intake().fixture(Path(t),local);z=list(fixture(local=local));sound=z[9]
                # Add only inert derived master metadata. Current recorded
                # natural listening gate has an exact typed per-finding scope.
                row=m.verdict('report','listening',LP.LISTEN_RULES if local else SM.LISTEN_RULES);rv=row['rule_version'];f=row['evidence'][1]
                m.resolve('report','listening',f['finding'],people['source-test'],'metadata owner fixture','inert exact test scope',rv)
                kind=LP.MASTER if local else 'sound-master';p=m.root/'master.json';p.write_text('{}');m.register('sound-master',kind,p.name,parents=['report','mix'])
                rec={i:(m.file(i),m.d['artifacts'][i]) for i in ('sound-master','report','mix')}
                d={'roles':{k:PC.pin(rec[i][1]) for k,i in [('sound_master','sound-master'),('report','report'),('mix','mix')]}}
                cue=dict(id='foot',cause=sound['cues'][0]['cause'],samples=[60000,69600])
                master=dict(roles={k:SM.pin(i,rec[i][1]) for k,i in [('report','report'),('mix','mix')]},cue_scope=[cue])
                binding=None
                if local:
                    master.update(pcm={'cue_scope':[dict(id='foot',cause=cue['cause'],film_samples=cue['samples'])]},roles=master['roles']|{'plan':{'id':'binding-plan'}})
                    binding=dict(unresolved=[],authority='REVIEWED_LOCAL_SOURCE_EDITORIAL_BINDING_ONLY',full_editorial={'cues':[cue]},editorial={'cues':[cue]},dispositions=[dict(id='cue:foot',decision='USE_EXACT_LOCAL_CUE')])
                with patch.object(P.RPV,'jd',return_value=master),patch.object(MW,'live_master',return_value=([],row['evidence'])),patch.object(LP,'exact_plan',return_value=({},'binding',{})),patch.object(L,'live_catalog',return_value=(binding,{},'binding')):
                    # Although generic Manifest reviewer is now resolved by
                    # owner, actual independent prior listener is still absent.
                    self.assertFalse(m.findings('report','listening',rule_version=rv))
                    with self.assertRaises(ValueError):P.actual_sound_review(m,rec,d,'sound-master',sound)
                    m.resolve('report','listening',f['finding'],people['review-test'],'metadata independent fixture','inert exact test scope',rv)
                    r=m.d['resolutions'][-1];expected=dict(signer=r['by'],key_id=r['key_id'],event=r['event'],finding=r['finding'])
                    if local:master['listening']=expected
                    result=P.actual_sound_review(m,rec,d,'sound-master',sound);self.assertEqual(result['listener'],expected)
    def test_continuity_units_owed_all_rates(self):
        for rate in (24,48,60):
            for spoken in (False,True):
                f=fixture(rate,spoken);U=P.build_job(*f)['scope']['units'];by=lambda k:[x for x in U if x['kind']==k]
                self.assertEqual([x['frames'] for x in by('finished-state')],[[0,rate],[rate,2*rate],[2*rate,3*rate]])
                self.assertEqual([x['source']['frame_ids'] for x in by('finished-cut')],[[rate-1,rate],[2*rate-1,2*rate]])
                self.assertEqual(len(by('duty-occlusion')),3 if spoken else 0)          # only the story whose props share the frame owes it
                self.assertFalse(by('duty-lighting-change')+by('duty-effects-weather'))
    def test_owed_duty_cannot_be_left_out(self):
        j=P.build_job(*fixture(24,True));a=answers(j);self.assertEqual(P.observations(j,a)['missing'],[])
        for k in ('finished-state','finished-cut','duty-occlusion'):
            short=[x for x in a if not x['id'].startswith(k+':')];self.assertTrue(all(x.startswith(k+':') for x in P.observations(j,short)['missing']) and P.observations(j,short)['missing'])
            b=copy.deepcopy(a);z=next(x for x in b if x['id'].startswith(k+':'));z['observations']={P.CHECKS[0]:'An answer to some other question entirely.'}
            with self.assertRaises(PC.Invalid):P.observations(j,b)
    def test_unsettled_duty_holds_and_foreign_plan_refused(self):
        row=dict(duty='lighting-change',because=['cannot be read'],plan_records=[],shots=None)
        with patch.object(DD,'derive',return_value=[dict(row,owed=DD.HELD)]):
            with self.assertRaises(PC.Hold):P.build_job(*fixture())
        with patch.object(DD,'derive',return_value=[dict(row,owed=DD.OWED)]):self.assertEqual(sum(x['kind']=='duty-lighting-change' for x in P.build_job(*fixture())['scope']['units']),3)
        for edit in ('seal','other story','shot name'):
            z=list(fixture());z[6]=copy.deepcopy(z[6]);z[8]=copy.deepcopy(z[8])
            if edit=='seal':z[6]['title']='changed after sealing'
            elif edit=='other story':z[6]=fixture(spoken=True)[6];z[6]['shots'][0]['id']='elsewhere'
            else:z[8]['shots'][1]['id']='elsewhere'
            with self.assertRaises(ValueError,msg=edit):P.build_job(*z)
    def test_planned_silence_is_checked(self):
        z=list(fixture());e=z[6]['actions'][0]['id'];z[9]['unheard']=[dict(event=e,reason='too slow to sound')]
        U=[x for x in P.build_job(*z)['scope']['units'] if x['kind']=='unheard'];self.assertEqual([x['entity'] for x in U],[e])
    def test_no_scope(self):
        self.assertFalse(P.REVIEWERS)
        for mode in P.MODES:
            with patch.object(P.CW,'selected_tree',side_effect=AssertionError('no media/source reads')):
                with self.assertRaises(PC.Invalid):P.stage(None,None,None,[],[],None,P.declaration(mode,'fixture',24),mode=mode)
if __name__=='__main__':unittest.main()
