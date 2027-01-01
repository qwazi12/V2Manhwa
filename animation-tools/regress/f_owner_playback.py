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
    def setup(self,root,k,*,inert_container=False):
        m,c,people,E=Fixture.Tests().setup(root,k,inert_container=inert_container)
        # Restrict the inert upstream policy to this test's declared data roles.
        P=copy.deepcopy(PL.POLICY);P['raw']+=['plan-2','shot-plan','motion'];P['gates']['renderrequest']={'render':P['gates']['renderrequest']['render']};P['gates']['film']['playback']=OP.RULES
        a=m.d['artifacts']['film'];N=E[0]['units'][0][1]+1
        route=GS.routed('film','final-decoded');rv=P['gates']['film']['final-decoded']
        f=GS.shaped([dict(rule='FIN-05',verdict='NEEDS REVIEW',entity='film',unit='frames',units=[[0,N-1]],missing_units=[],observed='inert complete decoder playback review scope',evidence=dict(kind='proxy',checker='film/final_on_record.py'))],dict(artifact='film',version=a['version'],fingerprint=a['fp'],sha256=a['sha256']),route[1][0],rv,allowed_checkers=route[1])[0]
        m.record('film','final-decoded','NEEDS REVIEW',E+[f],rv,tool='final-decoded@'+GS.ident(route[1]))
        # Only the already-reviewed semantic gate rows are mocked here:
        # real semantic and geometry work, and final decode, are not exercised.
        for g in ('timeline',*OP.MR.ALL_GATES):
            rv=P['gates']['film'][g];route=GS.routed('film',g)
            raw=dict(rule='inert-'+g,verdict='PASS',entity='film',unit='frames',units=[[0,N-1]],missing_units=[],observed='inert gate metadata only',evidence=dict(kind='measured' if g=='timeline' else 'reviewed',checker=route[1][0]))
            if g!='timeline':
                # Inert exact signed semantic observation (not an actual
                # semantic machine scope or actual visual review).
                obs=dict(id='film',verdict='PASS');signed=dict(rule='SEM-HUMAN',verdict='PASS',observed='inert mock complete semantic scope',request_sha256='a'*64,observation=obs)
                m.record('film',OP.MR.ALL_GATES[g],'PASS',[signed],OP.MR.RULES,by=people['reviewer'])
                hv=m.verdict('film',OP.MR.ALL_GATES[g],OP.MR.RULES)
                raw['human_review']=dict(gate=OP.MR.ALL_GATES[g],rule_version=OP.MR.RULES,request_sha256=signed['request_sha256'],review_event=hv['event'],reviewer=hv['by'],key_id=hv['key_id'],verdict_sha256=OP.digest(hv));raw['semantic_observation']=obs
            rows=GS.shaped([raw],dict(artifact='film',version=a['version'],fingerprint=a['fp'],sha256=a['sha256']),route[1][0],rv,allowed_checkers=route[1]);m.record('film',g,'PASS',rows,rv,tool=g+'@'+GS.ident(route[1]))
        return m,c,people,P
    def row(self,q):
        return dict(request_sha256=OP.digest(q),frames=q['frames'],rate=q['rate'],samples_per_channel=q['samples_per_channel'],examined=True,normal_speed=True,picture='Disposable test operator metadata not an actual picture review.',sound='Disposable test operator metadata not an actual sound review.',decision='PASS',defects=[])
    def test_two_exact_owner_scopes(self):
        for k in (0,1):
            with self.subTest(k=k),tempfile.TemporaryDirectory() as t,patch.object(LN,'proven',return_value=True):
                m,c,people,P=self.setup(Path(t),k)
                with self.assertRaises(ValueError):OP.request(c,P)
                semantic_before=OP.MR.manual_request(c,'sequence')
                q=OP.independent_request(c,P);row=self.row(q)
                with self.assertRaises(ValueError):OP.independent_submit(c,P,q,row,people['source'])
                self.assertFalse(OP.independent_submit(c,P,q,row,people['reviewer'])['release'])
                # The independent FIN05 resolution appends human evidence,
                # not new decoder rows. Existing SEM review scope must stay
                # identical; changed technical source would still invalidate.
                self.assertEqual(OP.MR.manual_request(c,'sequence'),semantic_before)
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
def transaction_controls(root):
    """Actual copy transaction, inert header bytes and disposable keys ONLY.
    Decoder/semantic records are the explicitly mocked boundary from setup;
    actual signed human scope, source, ancestry, copy/rollback are not mocked.
    Returns individual observed results for the existing M1 TX controls.
    """
    import os,shutil
    from manifest import Manifest,Blocked,promote
    result={}
    for k,name in ((0,'TX-04'),(1,'TX-05'),(0,'TX-06')):
        with tempfile.TemporaryDirectory(dir=root) as t,patch.object(LN,'proven',return_value=True):
            fitter=Tests();m,c,people,P=fitter.setup(Path(t),k,inert_container=True)
            q=OP.independent_request(c,P);OP.independent_submit(c,P,q,fitter.row(q),people['reviewer'])
            q=OP.request(c,P);OP.submit(c,P,q,fitter.row(q),people['source'])
            assert not m.own('film',P),m.own('film',P)
            d=m.root/'test-copy'/'fixture.mov';raw=m.file('film').read_bytes()
            def witness(i,version,fp,g,rv):
                v=m.verdict(i,g,rv)
                return v['verdict'] if v and m.d['artifacts'][i]['version']==version and m.d['artifacts'][i]['fp']==fp else None
            if name=='TX-04':
                promote(m,'film',P,d,witness)
                n=Manifest(m.path,m.project,trust=m.trust)
                result[name]=(d.read_bytes()==raw and d.stat().st_mode&0o222==0 and len(n.d['releases'])==1 and len(list(d.parent.iterdir()))==1,'inert header copied read-only; exact owner review and real transaction exercised')
            elif name=='TX-05':
                real=shutil.copyfile;calls=[]
                def swap(a,b,*args,**kw):
                    calls.append(str(a));Path(a).write_bytes(b'changed inert bytes between check and copy');return real(a,b,*args,**kw)
                with patch.object(shutil,'copyfile',side_effect=swap):
                    try:promote(m,'film',P,d,witness);issues=[]
                    except Blocked as e:issues=e.problems
                n=Manifest(m.path,m.project,trust=m.trust)
                result[name]=(len(calls)==1 and any(x['code']=='CHANGED' for x in issues) and d.parent.exists() and not list(d.parent.iterdir()) and not n.d['releases'],'actual copy attempted once; changed source refused, staged file removed')
            else:
                stale=Manifest(m.path,m.project,trust=m.trust)
                m.record('film','timeline','FAIL',[dict(rule='inert-fault',verdict='FAIL',observed='planted post-snapshot fault')],P['gates']['film']['timeline'])
                try:promote(stale,'film',P,d,witness);issues=[]
                except Blocked as e:issues=e.problems
                result[name]=(any(x['code']=='FAIL' and x['gate']=='timeline' for x in issues) and not d.exists() and not Manifest(m.path,m.project,trust=m.trust).d['releases'],'stale manifest reloaded under lock; newly failed gate blocked copy')
    return result

class TransactionTests(unittest.TestCase):
    def test_actual_inert_copy_transaction(self):
        with tempfile.TemporaryDirectory() as t:
            out=transaction_controls(t)
            self.assertEqual(set(out),{'TX-04','TX-05','TX-06'})
            self.assertTrue(all(ok for ok,_ in out.values()),out)
if __name__=='__main__':unittest.main(verbosity=2)
