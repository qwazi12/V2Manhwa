"""Existing editorial/semantic chain plus actual loose model, no media."""
import copy,sys,unittest
from pathlib import Path
sys.path[:0]=[str(Path(__file__).resolve().parents[1]),str(Path(__file__).resolve().parent)]
from sound_loose_material import fresh
from finish import sound_cause_completeness as C,reviewed_sound as R
import sound_grounded_landing as LG

def empty(ed):
    return [dict(cue=c['id'],asset=None,status='HOLD',reasons=['no asset']) for c in ed['cues']]

class Tests(unittest.TestCase):
    def test_two_source_loose_groups(self):
        for kind,n in [('dust',1),('leaf',2)]:
            source,p,reading,m,s,t,raw,pin,contract,req,h,receipt=fresh(kind)
            w=dict(raw=raw,pin=pin,contract=contract)
            no=C.holds(source,p,reading,m,w,[],[],[],None)
            yes=C.holds(source,p,reading,m,w,[],[],[],(s,t,req,receipt))
            self.assertEqual(len(no),1);self.assertEqual(no[0]['id'],yes[0]['id'])
            self.assertTrue(no[0]['native_group']['diagnostic_missing'])
            self.assertEqual(len(yes[0]['native_group']['model_response']['parcels']),n)
            ed=dict(cues=[],source_events=[],environment=yes,object_events=[],unheard=[],voice_slots=[])
            T=R.obligations(ed,{},[]);self.assertEqual(len(T),1);self.assertEqual(T[0]['allowed'],[])
            self.assertEqual(yes[0]['cues'],[])
            bad=copy.deepcopy(receipt);bad['rows'].clear()
            with self.assertRaises(ValueError):C.holds(source,p,reading,m,w,[],[],[],(s,t,req,bad))
    def test_selected_exact_air_role_bundle(self):
        from source_ambient_response import AmbientTests
        import tempfile
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp).resolve();m,ids,entries=AmbientTests().registered(root,'leaf')
            snap=entries(m,ids);roles=dict(source='source',reading='reading',plan='plan',motion='motion',wind_source='wind',wind_contract='contract',wind_pin='pin')
            v,used=C.selected_ambient(snap,roles)
            self.assertEqual(used,{'spec','tracks','request'})
            self.assertEqual(v[-1]['rows'][0]['numeric'],'MEASURED_MODEL_GUST_RESPONSE')
            with self.assertRaises(ValueError):C.selected_ambient({k:r for k,r in snap.items() if k!='tracks'},roles)
            bad=copy.deepcopy(snap);bad['tracks']['sha256']='0'*64
            with self.assertRaises(ValueError):C.selected_ambient(bad,roles)
    def test_unbound_slide_group_no_cue_still_held(self):
        from sound_relative_slide import numeric_skeleton,scene,S,SK,W,E
        import tempfile,json
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp).resolve();rig=Path(numeric_skeleton(root,'tall'));stage=scene()
            for p in stage['people']:p.pop('source_living',None)
            motion,why=S.solve(stage,{'tall':str(rig)});self.assertIsNotNone(motion,why)
            sk={a:json.loads(rig.read_bytes()) for a in motion['skeletons']}
            slides=W.sliding_occurrences(dict(timing=dict(hz=[24,1])),stage,motion,{}, {},sk)
            # Source of this hand-authored native control is unbound; no source
            # identity borrowed from the unrelated original source AIR tests.
            self.assertTrue(slides);self.assertTrue(all(x['source_event'] is None for x in slides))
            # Use only group projection, never attach this foreign motion to a
            # source ledger. The helper validates actual source clock upstream.
            # Use a no-gust original source to inspect existing group work orders.
            from plan import story,planner
            source=story.text_source('A guard waits in a yard.');reading=story.OfflineReader().read(source);plan=planner.make(source,seconds=6)
            env=C.holds(source,plan,reading,motion,None,slides,[],[],None)
            ed=dict(cues=[],source_events=[],environment=env,object_events=[],unheard=[],voice_slots=[],relative_slides=slides)
            T=R.obligations(ed,{},[]);self.assertEqual(len(T),len(slides));self.assertTrue(all(not q['allowed'] for q in T))
            bad=copy.deepcopy(ed);bad['environment'].pop()
            with self.assertRaises(ValueError):R.obligations(bad,{},[])
    def test_real_landing_group_mandatory(self):
        LG.Tests.setUpClass()
        try:
            for p,st,m,sh,sk,sp,ed,ev,ac in LG.Tests.data:
                x=ed['grounded_landings'][0]
                group=next(q for q in ed['environment'] if q['id']=='cause:'+x['id'])
                self.assertEqual(group['native_group'],x)
                T={r['id']:r for r in R.obligations(ed,{},empty(ed))}
                self.assertEqual(T['environment:'+group['id']]['allowed'],[])
                for c in ed['cues']:
                    if c.get('grounded_landing'):self.assertEqual(T['cue:'+c['id']]['allowed'],[])
                bad=copy.deepcopy(ed);bad['environment'].remove(group)
                with self.assertRaisesRegex(ValueError,'held native occurrence'):R.obligations(bad,{},empty(bad))
        finally:LG.Tests.tearDownClass()
if __name__=='__main__':unittest.main()
