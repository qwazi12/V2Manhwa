"""Independent native source/contact ownership, pure numerical metadata."""
import copy,json,sys,tempfile,unittest,numpy as np
from pathlib import Path
R=Path(__file__).resolve().parents[1];sys.path[:0]=[str(R/'regress'),str(R/'studio'),str(R)]
from f6_motion import fixture,numeric_skeleton,S
from motion import stage as ST
from finish import sound_editorial as E,reviewed_sound as RS

class Tests(unittest.TestCase):
    def test_two_actual_unlinked_impact_candidates(self):
        with tempfile.TemporaryDirectory() as d:
            for text,name in [('A guard walks along a stone corridor.','tall'),('A clerk walks in a concrete room.','small')]:
                with self.subTest(source=text):
                    P,L,_=fixture(0,text);who=P['characters'][0]['id'];L['people'][who]['skeleton']=name;st=ST.from_plan(P,L)
                    path=numeric_skeleton(Path(d),name);M,why=S.solve(st,{name:path});self.assertIsNotNone(M,why)
                    sk={who:json.loads(Path(path).read_bytes())};A=dict(format='audio-intent-1',narration='wordless',effects=True,reason='numerical control')
                    def ledger(m):
                        sh=E.SH.derive(P,st,m,A);ms=E.W.sha(E.W.canon(m));sp=E.SP.build(m,sh,None,sk,ms)
                        return sp,E.build_ledger(P['source'],P,None,st,m,sh,A,sp,ms,None,sk)
                    sp,D=ledger(M);q=next(c for c in D['cues'] if c['kind']=='footstep' and c['status']=='CANDIDATE_EXACT_CAUSE')
                    self.assertEqual(len(q['source_contact_owner_ids']),1)
                    # Planted unrelated transient contact at actual swing
                    # velocity; solver motion itself is NOT approved here.
                    m=copy.deepcopy(M);ct=copy.deepcopy(next(c for c in m['contacts'] if c['id']==q['cause']['id']));ct['mode']='touch';ct['id']='unowned-touch'
                    x=E.SP.XS.Motion(m);names,rows=x.joints(who);j=names.index(sk[who]['parts'][ct['a']['part']]['frame'])
                    v=np.linalg.norm(np.diff(rows[:,j],axis=0),axis=1)*float(x.hz);i=int(np.argmax(v))+1
                    self.assertGreater(v[i-1],.5);ct['i']=dict(approach=i-1,acquire=i,hold=[i,i],release=i);m['contacts'].append(ct)
                    sp,out=ledger(m);n=next(c for c in sp['cues'] if c['id']=='impact:unowned-touch');r=next(c for c in out['cues'] if c['id']==n['id'])
                    self.assertTrue(E.SW.profile(n)[0]);self.assertEqual(r['cause'],n['cause'])
                    self.assertIn(r['id'],out['unlinked_native_cues']);self.assertEqual(r['source_contact_owner_ids'],[])
                    self.assertEqual(r['status'],'HOLD');self.assertIn('no unique exact source action owner for contact cue',r['reasons'])
                    # Even hypothetical compatible local binding metadata
                    # does not acquire source approval. No asset/audio read.
                    bindings=[dict(cue=c['id'],asset=None,status='CANDIDATE_LOCAL_BINDING' if c['id']==r['id'] else 'HOLD',reasons=[]) for c in out['cues']]
                    tasks=RS.obligations(out,{},bindings)
                    self.assertEqual(next(t for t in tasks if t['id']=='cue:'+r['id'])['allowed'],[])
                    self.assertFalse(out['production_eligible'])

    def test_named_contact_receiver_scope(self):
        for event,family,ct in [
            (dict(actor='cook',target='cup'),'handling',dict(b=dict(object='cup',surface='cup_side0'))),
            (dict(actor='clerk',target='friend'),'impact',dict(b=dict(actor='friend',part='arm'))),
        ]:
            self.assertTrue(E.contact_source_target_matches(event,family,ct))
            wrong=copy.deepcopy(ct);wrong['b']=dict(object='other',surface='different')
            self.assertFalse(E.contact_source_target_matches(event,family,wrong))
            self.assertTrue(E.contact_source_target_matches(dict(event,target=None),family,wrong))
            self.assertTrue(E.contact_source_target_matches(dict(event,target='room'),'footsteps',wrong))

if __name__=='__main__':unittest.main(verbosity=2)
