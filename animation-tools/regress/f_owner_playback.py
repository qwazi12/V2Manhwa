"""Inert source/film metadata, disposable operator keys, no actual media."""
import copy,sys,tempfile,unittest
from pathlib import Path
from unittest.mock import patch
R=Path(__file__).resolve().parents[1];sys.path[:0]=[str(R/'regress'),str(R/'studio'),str(R/'film'),str(R)]
import f_semantic_manual_review as Fixture
sys.path.insert(0,str(R/'studio'))
import gateset as GS,policy as PL
from film import owner_playback as OP
from studio import lineage as LN

class Tests(unittest.TestCase):
    def setup(self,root,k):
        m,c,people,E=Fixture.Tests().setup(root,k)
        # Restrict the inert upstream policy to this test's declared data roles.
        P=copy.deepcopy(PL.POLICY);P['raw']+=['plan-2','shot-plan','motion'];P['gates']['renderrequest']={'render':P['gates']['renderrequest']['render']};P['gates']['film']['playback']=OP.RULES
        a=m.d['artifacts']['film'];N=E[0]['units'][0][1]+1
        route=GS.routed('film','final-decoded');rv=P['gates']['film']['final-decoded']
        f=GS.shaped([dict(rule='FIN-05',verdict='NEEDS REVIEW',entity='film',unit='frames',units=[[0,N-1]],missing_units=[],observed='inert complete decoder playback review scope',evidence=dict(kind='proxy',checker='film/final_on_record.py'))],dict(artifact='film',version=a['version'],fingerprint=a['fp'],sha256=a['sha256']),route[1][0],rv,allowed_checkers=route[1])[0]
        m.record('film','final-decoded','NEEDS REVIEW',E+[f],rv,tool='final-decoded@'+GS.ident(route[1]))
        # Only the already-reviewed semantic gate rows are mocked here:
        # real semantic and geometry work, and final decode, are not exercised.
        for g in ('timeline','sequence','shot'):
            rv=P['gates']['film'][g];route=GS.routed('film',g)
            raw=dict(rule='inert-'+g,verdict='PASS',entity='film',unit='frames',units=[[0,N-1]],missing_units=[],observed='inert gate metadata only',evidence=dict(kind='measured' if g=='timeline' else 'reviewed',checker=route[1][0]))
            if g!='timeline':
                # Inert exact signed semantic observation (not an actual
                # semantic machine scope or actual visual review).
                obs=dict(id='film',verdict='PASS');signed=dict(rule='SEM-HUMAN',verdict='PASS',observed='inert mock complete semantic scope',request_sha256='a'*64,observation=obs)
                m.record('film',OP.MR.GATES[g],'PASS',[signed],OP.MR.RULES,by=people['reviewer'])
                hv=m.verdict('film',OP.MR.GATES[g],OP.MR.RULES)
                raw['human_review']=dict(gate=OP.MR.GATES[g],rule_version=OP.MR.RULES,request_sha256=signed['request_sha256'],review_event=hv['event'],reviewer=hv['by'],key_id=hv['key_id'],verdict_sha256=OP.digest(hv));raw['semantic_observation']=obs
            rows=GS.shaped([raw],dict(artifact='film',version=a['version'],fingerprint=a['fp'],sha256=a['sha256']),route[1][0],rv,allowed_checkers=route[1]);m.record('film',g,'PASS',rows,rv,tool=g+'@'+GS.ident(route[1]))
        return m,c,people,P
    def row(self,q):
        return dict(request_sha256=OP.digest(q),frames=q['frames'],rate=q['rate'],samples_per_channel=q['samples_per_channel'],examined=True,normal_speed=True,picture='Disposable test operator metadata not an actual picture review.',sound='Disposable test operator metadata not an actual sound review.',decision='PASS',defects=[])
    def test_two_exact_owner_scopes(self):
        for k in (0,1):
            with self.subTest(k=k),tempfile.TemporaryDirectory() as t,patch.object(LN,'proven',return_value=True):
                m,c,people,P=self.setup(Path(t),k)
                with self.assertRaises(ValueError):OP.request(c,P)
                q=OP.independent_request(c,P);row=self.row(q)
                with self.assertRaises(ValueError):OP.independent_submit(c,P,q,row,people['source'])
                self.assertFalse(OP.independent_submit(c,P,q,row,people['reviewer'])['release'])
                q=OP.request(c,P);row=self.row(q)
                for fault in ('reviewer','other-owner','rate','sample','unexamined','foreign-work','defect','normal-speed'):
                    r=copy.deepcopy(row);req=copy.deepcopy(q);person=people['source']
                    if fault=='reviewer':person=people['reviewer']
                    if fault=='other-owner':person=people['producer']
                    if fault=='rate':r['rate']=60
                    if fault=='sample':r['samples_per_channel'][1]+=1
                    if fault=='unexamined':r['examined']=False
                    if fault=='foreign-work':req['closure_sha256']='x'
                    if fault=='defect':r['defects']=[{'frame':0,'observed':'inert defect'}]
                    if fault=='normal-speed':r['normal_speed']=False
                    with self.subTest(fault=fault),self.assertRaises(ValueError):OP.submit(c,P,req,r,person)
                m.record('film','playback','PASS',[dict(rule='inert-generic',verdict='PASS',observed='generic signed summary')],OP.RULES,by=people['source'])
                self.assertTrue(OP.validate_record(m,'film',P));self.assertTrue(any(e['code']=='OWNER PLAYBACK SCOPE' for e in m.own('film',P)))
                self.assertFalse(OP.submit(c,P,q,row,people['source'])['release']);self.assertEqual(OP.validate_record(m,'film',P),'');self.assertFalse(m.own('film',P))
                v=m.verdict('film','timeline',P['gates']['film']['timeline']);E=copy.deepcopy(v['evidence']);E[0]['observed']+=' changed current proof';m.record('film','timeline','PASS',E,v['rule_version'],tool=v['tool'])
                self.assertTrue(OP.validate_record(m,'film',P))
    def test_independent_defect_persists(self):
        with tempfile.TemporaryDirectory() as t,patch.object(LN,'proven',return_value=True):
            m,c,people,P=self.setup(Path(t),0);q=OP.independent_request(c,P);row=self.row(q);row['decision']='FAIL';row['defects']=[dict(frame=0,observed='inert failure fixture')]
            OP.independent_submit(c,P,q,row,people['reviewer'])
            with self.assertRaises(ValueError):OP.independent_submit(c,P,q,self.row(q),people['reviewer'])
            with self.assertRaises(ValueError):OP.request(c,P)
if __name__=='__main__':unittest.main(verbosity=2)
