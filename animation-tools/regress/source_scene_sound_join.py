"""Two unrelated typed source scene clocks, native motion/camera and cue metadata.
No actual audio, media, or signing keys."""
import copy,sys,tempfile,unittest
from pathlib import Path
R=Path(__file__).resolve().parents[1];sys.path[:0]=[str(R/'studio'),str(R/'regress'),str(R)]
from f5_source_plan_effects import reading,entity,event,ref,rec
from f6_motion import ST,S,numeric_skeleton
from plan import story,story_scene_assembly as SA,story_scene_jobs as J,story_scene_join as JOIN
from finish import source_scene_sound_join as SS,sound_editorial as E
from world import wind_adapter as WA

def source(k,offscreen=False):
    a,b,c,d,m,n=('Nia','Nia','corridor','hall','stone','wood') if k==0 else ('Ivo','Uma','station','courtyard','concrete','stone')
    text=f'In a {m} {c}, {a} walks. In a {n} {d}, {b} walks.'
    rows=[dict(entity('p1',1,'a '+m+' '+c,'place',c),traits=[m]),entity('a1',1,a,'person',a),
          event('w1',1,'walks','walk','a1',places=[['in','p1']]),
          dict(entity('p2',2,'a '+n+' '+d,'place',d),traits=[n]),ref('r2',2,b,'a1') if a==b else entity('a2',2,b,'person',b),
          event('w2',2,'walks','walk','a1' if a==b else 'a2',places=[['in','p2']])]
    if offscreen:
        text=text[:-1]+' unseen.'
        rows.append(rec('off','offscreen',2,'unseen',of='a1' if a==b else 'a2',value='unseen',when='w2'))
    r=reading(text,rows);return story.text_source(text,'typed story'),r

def local(s,j,root,name,with_wind=True):
    p=s['plan'];who=p['characters'][0]['id'];sid=p['places'][0]['surfaces'][0]['id']
    # Reused numeric origins and local object ID are intentional. They do
    # not establish one global floor or shared acoustic position.
    path=numeric_skeleton(root,name)
    L=dict(people={who:dict(skeleton=name,at=[0,0],surface=sid,facing=0)},surfaces={sid:dict(object='floor',friction=dict(value=.8,source='numeric author fixture'),local=[[-6,0,-6],[-6,0,6],[6,0,6],[6,0,-6]])},
      objects=[dict(id='floor',static=True,p=[0,0,0],q=[1,0,0,0])],requests={p['actions'][0]['id']:dict(target=dict(distance=.4),part='R')})
    st=ST.from_plan(p,L);assert not ST.problems(st),ST.problems(st)
    m,cam,why=S.solve_bundle(st,{name:path},width=160,height=120);assert m is not None and cam is not None,why
    wind=None
    if with_wind:
        raw=E.W.canon(dict(format='wind-1',spans=[dict(id='same-local-bed',i=[0,m['samples_n']-1],speed=.5,direction=[1,0,0])]))
        src=dict(id='same-local-wind',version='1',commit='a'*40,sha256=E.W.sha(raw))
        contract=dict(format=WA.CONTRACT,source=src,motion_sha256=WA.digest(m),units='m/s',basis='rh-yup-m',hz=m['hz'],samples_n=m['samples_n'],span_convention='inclusive-native-partition',between_samples='linear-native-explicit',events=[dict(id='authored-local',kind='wind',i=[0,m['samples_n']-1],source='local author diagnostic, not source weather',reason='numeric control')],gusts=[],ramps=[])
        wind=dict(raw=raw,pin=dict(source=src,contract_sha256=WA.digest(contract)),contract=contract)
    return dict(scene=s['id'],job_sha256=j['job_sha256'],stage=st,motion=m,camera=cam,rigs={who:Path(path).read_bytes()},audio_intent=dict(format='audio-intent-1',narration='wordless',effects=True,reason='local no-audio diagnostic'),wind=wind)

class Tests(unittest.TestCase):
    def test_two_exact_scene_sound_join_scopes(self):
        with tempfile.TemporaryDirectory() as t:
            for k in (0,1):
                with self.subTest(source=k):
                    src,r=source(k);a=SA.compile(src,r);j=J.compile(src,r,a);join=JOIN.compile(src,r,a,j)
                    inputs=[local(s,q,Path(t),'tall' if k==0 else 'small') for s,q in zip(a['scenes'],j['scenes'])]
                    out=SS.derive(src,r,a,j,join,inputs);left,right=out['scenes'];cut=out['cuts'][0]
                    self.assertEqual(left['global_sample_scope'][1],right['global_sample_scope'][0]);self.assertEqual(cut['global_sample'],right['global_sample_scope'][0])
                    self.assertEqual(out['global_sample_scope'][1],a['clock']['plan_frames']*2000)
                    self.assertEqual([x['location'] for x in out['scenes']],[x['location'] for x in j['scenes']])
                    for scene,m in zip(out['scenes'],('stone','wood') if k==0 else ('concrete','stone')):
                        self.assertIsNone(scene['global_physical_location']);self.assertIsNone(scene['actual_room_response'])
                        feet=[x for x in scene['cues'] if x['local_receiver']]
                        self.assertTrue(feet);self.assertEqual({x['local_receiver']['material'] for x in feet},{m})
                        self.assertTrue(all(x['local_receiver']['location']==scene['location'] and x['local_receiver']['local_object']=='floor' and not x['scheduled'] for x in feet))
                        offset=scene['global_sample_scope'][0]
                        for q in scene['cues']:
                            self.assertEqual(q['global_requested_samples'],[v+offset for v in q['local_requested_samples']]);self.assertIsNone(q['acoustic_continuity_across_scene']);self.assertFalse(q['cross_scene_reuse_authorized'])
                    self.assertTrue(set(x['local_cue'] for x in left['cues'])&set(x['local_cue'] for x in right['cues']))
                    self.assertFalse(set(x['id'] for x in left['cues'])&set(x['id'] for x in right['cues']))
                    self.assertTrue(cut['prior_terminal_bed_candidates']);self.assertTrue(cut['next_opening_bed_candidates'])
                    self.assertFalse(cut['prior_bed_reused']);self.assertIsNone(cut['acoustic_continuity']);self.assertIsNone(cut['physical_elapsed'])
                    self.assertFalse(out['actual_narration_verified']);self.assertFalse(out['actual_audio_verified']);self.assertFalse(out['production_eligible'])
                    # Exact independent source replay rejects missing, foreign,
                    # reordered scenes, changed cut, foreign camera and material.
                    for fault in ('order','missing','job','camera','material','join'):
                        q=copy.deepcopy(inputs);z=copy.deepcopy(join)
                        if fault=='order':q.reverse()
                        elif fault=='missing':q.pop()
                        elif fault=='job':q[1]['job_sha256']=q[0]['job_sha256']
                        elif fault=='camera':q[1]['camera']=q[0]['camera']
                        elif fault=='material':
                            q[1]['motion']['surfaces'][0]['material']='foreign'
                            q[1]['camera']['parents']['motion_sha256']=SS.CAM.sha(q[1]['motion'])
                            q[1]['wind']=None
                        else:z['cuts'][0]['native_tick']+=1
                        with self.subTest(fault=fault),self.assertRaises(ValueError):SS.derive(src,r,a,j,z,q)
                    # Spoken intent without alignment may never be relabeled
                    # wordless just to get a local candidate.
                    q=copy.deepcopy(inputs);q[1]['audio_intent']['narration']='spoken'
                    v=SS.derive(src,r,a,j,join,q);self.assertEqual(v['scenes'][1]['status'],'HOLD_NO_LOCAL_VOICE_CLOCK');self.assertFalse(v['scenes'][1]['cues'])
                    self.assertTrue(v['scenes'][1]['source_events']);self.assertFalse(v['actual_narration_verified'])
                    print(k,[x['global_sample_scope'] for x in out['scenes']],[[z['local_receiver']['material'] for z in s['cues'] if z['local_receiver']] for s in out['scenes']])
    def test_explicit_offscreen_source_cannot_inherit_global_position(self):
        for k in (0,1):
            src,r=source(k,offscreen=True)
            row=next(x for x in r['relations'] if x['type']=='offscreen')
            unit=next(x for x in src['units'] if x['id']==row['unit'])
            self.assertEqual(unit['text'][slice(*row['span'])],row['quote'])
            self.assertEqual(row['quote'],'unseen')
            self.assertTrue(any(q['words']=='unseen' and q['reason']=='unsupported' for q in r['unresolved']))
            with self.assertRaisesRegex(ValueError,'exact complete independent compared source reading required'):SA.compile(src,r)
if __name__=='__main__':unittest.main(verbosity=2)
