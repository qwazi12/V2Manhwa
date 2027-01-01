"""Two source-native background casting/acoustic context controls; no audio."""
import copy,json,sys,tempfile,unittest
from pathlib import Path
R=Path(__file__).resolve().parents[1];sys.path[:0]=[str(R/'regress'),str(R/'studio'),str(R)]
from f6_motion import numeric_skeleton,S,ST
from plan import planner,story
from finish import sound_editorial as E,sound_spatial_context as C,reviewed_sound as Q,sound_assets as A,procedural_sound_source as PS
from world import wind_adapter as WA
TEXTS=('In a stone corridor, a guard waits. A clerk walks along the corridor. The guard looks at the clerk.',
       'In a wooden hall, a clerk waits. A guard walks along the hall. The clerk nods.')
class Tests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp=tempfile.TemporaryDirectory();h=Path(cls.tmp.name);cls.rows=[]
        paths={n:numeric_skeleton(h,n) for n in ('tall','small')}
        for k,t in enumerate(TEXTS):
            p=planner.make(story.text_source(t),seconds=8,delivery_rates=(24,48,60));assert not p['unresolved'],p['unresolved']
            surf=p['places'][0]['surfaces'][0]['id'];who=[a['id'] for a in p['characters']]
            l=dict(people={a:dict(skeleton=('tall' if i==0 else 'small'),at=([0,0] if i==0 else [1.5,2.]),surface=surf,facing=0) for i,a in enumerate(who)},surfaces={surf:dict(object='floor',friction=dict(value=.8,source='synthetic exact metric fixture'),local=[[-6,0,-6],[-6,0,6],[6,0,6],[6,0,-6]])},objects=[dict(id='floor',static=True,p=[0,0,0],q=[1,0,0,0])],requests={a['id']:dict(target=dict(distance=.4),part='R') for a in p['actions'] if a['verb']=='walk'})
            st=ST.from_plan(p,l);assert not ST.problems(st),ST.problems(st)
            m,why=S.solve(st,paths);assert m is not None,why
            I=dict(format='audio-intent-1',narration='wordless',effects=True,reason='original numerical diagnostic')
            sh=E.SH.derive(p,st,m,I);raw=E.W.canon(dict(format='wind-1',spans=[dict(id='calm',i=[0,m['samples_n']-1],speed=0.,direction=[1,0,0])]))
            pin=dict(id='fixture',version='1',commit='a'*40,sha256=E.W.sha(raw));contract=dict(format=WA.CONTRACT,source=pin,motion_sha256=WA.digest(m),units='m/s',basis='rh-yup-m',hz=m['hz'],samples_n=m['samples_n'],span_convention='inclusive-native-partition',between_samples='linear-native-explicit',events=[],gusts=[],ramps=[])
            wind=dict(raw=raw,pin=dict(source=pin,contract_sha256=WA.digest(contract)),contract=contract)
            sk={a:json.loads(Path(paths[l['people'][a]['skeleton']]).read_bytes()) for a in who};ms=E.W.sha(E.W.canon(m))
            sound=E.SP.build(m,sh,wind,sk,ms);ed=E.build_ledger(p['source'],p,None,st,m,sh,I,sound,ms,wind,sk)
            cls.rows.append((p,st,m,sh,ed))
    @classmethod
    def tearDownClass(cls):cls.tmp.cleanup()
    def test_two_actual_background_actors(self):
        for k,(p,st,m,sh,ed) in enumerate(self.rows):
            walks=[a for a in ed['source_events'] if a['verb']=='walk'];self.assertEqual(len(walks),1);w=walks[0]
            cues=[q for q in ed['cues'] if q['id'] in w['candidate_cues']];self.assertTrue(cues)
            roles=set()
            for q in cues:
                c=q['source_spatial_context'];self.assertEqual(c['source_event_ids'],[w['id']]);self.assertEqual(c['actor'],w['actor']);self.assertIsNone(c['actual_pixel_visibility']);self.assertIsNone(c['acoustic_emitter_position']);self.assertIsNone(c['acoustic_pan']);self.assertEqual(sum(x['samples'][1]-x['samples'][0] for x in c['shot_intersections']),q['samples'][1]-q['samples'][0])
                roles.update(s['planned_role'] for s in c['shot_intersections'])
                if any(s['planned_role']=='OFF_CAMERA' for s in c['shot_intersections']):self.assertEqual(q['status'],'HOLD')
            self.assertIn('BACKGROUND_EXTRA' if k==0 else 'OFF_CAMERA',roles)
            self.assertFalse(ed['production_eligible']);self.assertFalse(any(q['kind']=='wind' for q in ed['cues']))
            print(k,w['actor'],len(cues),roles,[(q['native_i'],q['status']) for q in cues])
    def test_procedural_nonspatial_profile_refuses_background(self):
        for _,_,_,_,ed in self.rows:
            q=next(q for q in ed['cues'] if q['kind']=='footstep')
            ctx=q['source_spatial_context']
            with self.assertRaises(ValueError):PS.require_focused_contact(q,ctx['source_event_ids'])
    def test_foreign_actor_clock_receiver_and_presence(self):
        for p,_,m,sh,ed in self.rows:
            for fault in ('lead','onset','material','presence','cut','overlap'):
                n=copy.deepcopy(m);ss=copy.deepcopy(sh);pp=copy.deepcopy(p);cs=copy.deepcopy(ed['cues']);src=copy.deepcopy(ed['source_events']);q=next(q for q in cs if q['kind']=='footstep');who=q['actor']
                if fault=='lead':q['actor']=next(x['id'] for x in p['characters'] if x['id']!=who)
                elif fault=='onset':q['native_i']+=1
                elif fault=='material':q['material']='false'
                elif fault=='presence':n['presence'][who][0]['state']='absent'
                elif fault=='cut':ss['shots'][0]['i'][1]+=1
                else:
                    target=next(x for x in pp['shots'] if x['id']==q['source_spatial_context']['shot_intersections'][0]['shot']);target['focus']=who;target['extra']=[who]
                with self.subTest(fault=fault),self.assertRaises(ValueError):C.derive(pp,n,ss,src,cs)
            src=copy.deepcopy(ed['source_events']);cs=ed['cues'];q=next(q for q in cs if q['kind']=='footstep')
            for x in src:x['candidate_cues']=[i for i in x['candidate_cues'] if i!=q['id']]
            self.assertIn('no unique exact source action owner for contact cue',C.derive(p,m,sh,src,cs)[q['id']]['reasons'])
if __name__=='__main__':unittest.main()
