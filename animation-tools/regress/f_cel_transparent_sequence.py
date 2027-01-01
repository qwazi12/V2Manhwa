"""Independent data-only absent/offscreen actor and mandatory review controls.
Native numeric geometry, exposure and work-order replay; real throwaway
metadata signatures, no actual picture/codec/provider. Actual zero-RGBA gate
witnesses in fixtures explicitly stand in for already observed media evidence.
"""
import copy,sys,unittest
from pathlib import Path
from types import SimpleNamespace as NS
from unittest.mock import patch
import numpy as np
R=Path(__file__).resolve().parents[1];sys.path[:0]=[str(R/'studio'),str(R),str(R/'regress')]
import run,gateset as GS,policy as PL
from finish import cel_independent_observer as IO,production_cels as PC,cel_on_record as CEL,cel_visual_review as CVR
from assets import pack as PK
from character import fixture as FX,skeleton as SK
from regress import f_component_jobs as CT,f_cel_independent_review_work_order as WT
from motion import worker as W

def native(absent):
    # Actual XS and LP build/check plus CEL numeric work order, on two
    # different rigs. Only the already-approved pack/identity stand-in is
    # mocked; no images or new approval are used.
    docs={};rec={};actors=('visitor','clerk');rigs={};packs={};pos={};H='1'*64
    def put(i,k,d,parents=()):
        p=Path(i+'.json');docs[p]=d;rec[i]=(p,dict(id=i,kind=k,version=1,fp=H,sha256=CEL.digest(d),parents=[{'id':v} for v in parents]));return rec[i][1]['sha256']
    for a,shape in zip(actors,('tall','small')):
        s,_,*_=CT.data();b=FX.BODIES[shape];s.update(character=a,height=b['height'],offsets=FX.offsets(b),widths=FX.widths(b));K=SK.build(s,H,1);rigs[a]=K;kh=put(a+'-rig','skeleton',K);r=SK.Skeleton(K);pose=r.grounded({});pos[a]={k:v.tolist() for k,v in r.fk(pose).items()};p=dict(format=PK.PACK,actor=a,skeleton={'sha256':kh},body=[dict(part=i,actor=a,side=PK.side_of(i),art={},material=PK.palette_name(i)) for i in K['parts']],source_views={});put(a+'-pack','asset-pack',p,[a+'-rig']);packs[a]=(a+'-pack',p,a+'-rig')
    mh={a:rec[a+'-rig'][1]['sha256'] for a in actors};M=dict(format='motion-3',basis='rh-yup-m',hz=240,samples_n=21,skeletons={a:dict(sha256=mh[a]) for a in actors},contacts=[],objects=[],surfaces=[],presence={a:[dict(i=[0,20],state='absent' if a in absent else 'present',reason='exact synthetic source interval')] for a in actors},samples=[dict(i=i,actors={a:dict(joints=pos[a],root=dict(p=[0,0,0],q=[1,0,0,0]),local={}) for a in actors if a not in absent}) for i in range(21)])
    mo=put('motion','motion',M,[a+'-rig' for a in actors]);C=dict(format='camera-1',samples={'S':[dict(i=i,matrix=CEL.RD.camera_matrix([0,1,4],[0,1,0],50,128,72).tolist()) for i in range(20)]});ca=put('camera','camera',C,['motion']);shots=dict(format='shots-1',shots=[dict(id='S',i=[0,20])]);put('shots','data',shots);X=CEL.XS.build(M,shots,motion_sha=mo);xs=put('xsheet','xsheet',X,['motion','shots']);P=CEL.LP.build(M,C,X,rigs,(128,72),hashes=dict(motion=mo,camera=ca,xsheet=xs,skeletons=mh));put('picture','picture-plan',P,['motion','camera','xsheet',*[a+'-rig' for a in actors]]);put('model','data',dict(format=CEL.MODEL,provider='fixture',model='none',version='1',adapter='fixture'))
    ids=['motion','camera','xsheet','picture','shots','model',*[a+'-pack' for a in actors]];a={'parents':[{'id':i} for i in ids]}
    with patch.object(CEL,'read',side_effect=docs.__getitem__),patch.object(CEL,'actor_scope',return_value={}),patch.object(CEL,'available_packs',return_value=packs):out=CEL.derive(None,None,rec,a)
    return X,P,out

class Tests(unittest.TestCase):
    def test_actual_mixed_and_empty_numeric_scope(self):
        for absent in ({'visitor'},{'visitor','clerk'}):
            X,P,o=native(absent);jobs=o['jobs'];self.assertTrue(jobs)
            for a in absent:
                self.assertEqual(X['drawings'][a],[]);self.assertTrue(all(j['state']=='absent' and j['disposition']=='TRANSPARENT_ONLY' for j in jobs if j['actor']==a));self.assertTrue(all(IO.blank_scope(j)['reason']=='EXACT_SOURCE_ACTOR_ABSENCE' for j in jobs if j['actor']==a))
            self.assertEqual(any(j['disposition']=='PAINT_CANDIDATE' for j in jobs),len(absent)==1)
        print('actual XS/LP/CEL complete absence mixed and all-blank without artwork')
    def test_blank_witness_required_and_visible_sliver_not_blank(self):
        # Continuous capsule barely enters frame, although rounded sampled
        # share can be zero. Numeric projection must classify paint/partial.
        cam=np.array([[32,0,32,0],[0,32,32,0],[0,0,1,0]],float);p=dict(id='a.head',name='head',side='C',bone=['a','b'],width=.2);P=dict(size=[64,64],actors={'a':dict(parts=[p])});J={'a':{'a':[-1.09,0,1],'b':[-1.09,.25,1]}}
        q=CEL.LP.frame_parts(P,None,cam,J,{'a':0},[])[0];self.assertEqual(q['state'],'partial');self.assertLessEqual(q['inside'],.1);self.assertNotIn('out_geometry',q)
        J={'a':{'a':[-4,0,1],'b':[-4,.25,1]}};q=CEL.LP.frame_parts(P,None,cam,J,{'a':0},[])[0];self.assertEqual(q['state'],'out');self.assertEqual(q['inside'],0);self.assertTrue(q['out_geometry'])
        _,_,o=native({'visitor','clerk'});j=o['jobs'][0];bad=copy.deepcopy(j);bad['state']='out';bad['drawing']='drawing';bad['drawn_i']=0;bad['expected']=dict(q,inside=.001)
        with self.assertRaisesRegex(ValueError,'outside camera'):IO.blank_scope(bad)
        a=dict(id='blank',version=1,fp='1'*64,sha256='2'*64)
        with patch.object(GS,'witness_rows',return_value=None),self.assertRaisesRegex(ValueError,'zero|RGBA|transparent'):IO.witnessed_blank(None,a,j)
    def setUp(self):
        self.work=WT.Tests();self.work.setUp();self.m=self.work.m;self.policy=self.work.policy
    def tearDown(self):self.work.tearDown()
    def blank_fixture(self):
        w=self.work;m=w.m;w.i='blank-seq';A=m.d['artifacts'];packs={a:PC.pin(A[a+'-pack']) for a in ('visitor','clerk')};n,*_=WT.data();n['packs']=packs;jobs=[]
        for actor in packs:
            j=Fj();j.update(actor=actor,design=packs[actor],state='absent',disposition='TRANSPARENT_ONLY',expected=None,drawn_i=None,drawing=None,geometry=None);j['id']=PC.digest({k:v for k,v in j.items() if k not in ('id','uses')});jobs.append(j)
        n['jobs']=jobs;order=PC.recipe(n,list(packs.values()),[]);w.fx.put('jobs',PC.JOB_KIND,order,['visitor-pack','clerk-pack']);inputs=['jobs'];self.rows={}
        for ix,j in enumerate(jobs):
            i='blank'+str(ix);f=w.root/(i+'.json');f.write_text('nonplayable fixture metadata only; no actual RGBA');m.register(i,PC.CEL_KIND,f.name,parents=['jobs'],draws=dict(actor=j['actor'],side=j['side'],part=j['part'],item=j['id']),shot=j['shot'],frames=[j['i'],j['i']+1]);inputs.append(i);c=NS(m=m,id=i);self.rows[i]=[CVR.finding(c,'CELV-01','PASS','fixture stand-in actual measured RGBA authority',j['id'],'measured'),CVR.finding(c,'CELV-02','PASS','fixture stand-in measured zero RGBA',j['id']+'/transparent','measured')]
        rec={i:(m.file(i),m.d['artifacts'][i]) for i in inputs};d=IO.sequence_content(m,rec,inputs);w.fx.put(w.i,IO.SEQ,d,inputs);w.seq=d;m.source('disposable metadata-only exact source authority',True,w.people['source-owner']);self.order=order;return d
    def gate(self,rows=None):
        w=self.work;m=w.m;i=w.i;a=m.d['artifacts'][i];rec={k:(m.file(k),m.d['artifacts'][k]) for k in {i}|m._all_upstream(i)};c=NS(m=m,id=i,file=m.file(i),root=R,project={})
        with patch.object(IO,'read_scope'),patch.object(PC,'exact',return_value=rec),patch.object(PC,'approved'),patch.object(PL,'POLICY',self.policy),patch.object(GS,'witness_rows',side_effect=lambda m,i,*x:(rows or {}).get(i)):
            return IO.gate(c)
    def test_all_blank_exact_current_gate_and_consumer_no_human(self):
        d=self.blank_fixture();self.assertEqual(d['review_scope'],[]);self.assertEqual(len(d['transparent_review_scope']),2);g=self.gate(self.rows);self.assertEqual([(x['rule'],x['verdict']) for x in g],[('CCO-05','PASS'),('CCO-06','PASS')]);self.assertEqual(g[-1]['units'],[b['job'] for b in d['transparent_review_scope']]);self.assertIsNone(self.m.verdict(self.work.i,IO.SEQ_REVIEW,IO.SEQ_REVIEW_RULE))
        a=self.m.d['artifacts'][self.work.i]
        with patch.object(GS,'witness_rows',return_value=g):self.assertTrue(IO.sequence_review(self.m,a,d))
        with patch.object(GS,'witness_rows',return_value=None),self.assertRaisesRegex(ValueError,'zero RGBA sequence witness'):IO.sequence_review(self.m,a,d)
        self.assertEqual(self.gate({})[0]['verdict'],'FAIL')
    def test_visible_requires_exact_independent_review_and_no_waiver(self):
        w=self.work;w.sequence();g=self.gate();self.assertEqual([(r['rule'],r['verdict']) for r in g],[('CCO-05','PASS'),('CCO-06','NEEDS REVIEW')]);self.assertEqual(g[-1]['evidence']['kind'],'declared')
        ev=IO.sequence_review_evidence(w.seq,[dict(unit=u['unit'],scope_sha256=u['scope_sha256'],verdict='PASS',observed='disposable exact independent metadata review') for u in w.seq['review_scope']]);self.m.record(w.i,IO.SEQ_REVIEW,'PASS',ev,rule_version=IO.SEQ_REVIEW_RULE,by=w.people['independent-reviewer']);self.assertEqual(self.gate()[-1]['verdict'],'PASS')
    def test_conditional_owner_dispatch(self):
        d=self.blank_fixture();m=self.m;a=m.d['artifacts']['jobs'];self.assertIsNone(PC.dispatch_scope(m,a,self.order));c=NS(m=m,id='jobs',file=m.file('jobs'))
        with patch.object(PC,'make_jobs',return_value=self.order),patch.object(PL,'POLICY',self.policy):g=PC.jobs_gate(c);self.assertEqual(g[-1]['verdict'],'PASS');self.assertIn('NOT OWED',g[-1]['observed']);self.assertIsNone(m.verdict('jobs',PC.AD.AUTH_GATE,PC.AD.AUTH_RULES))
        rec={k:(m.file(k),m.d['artifacts'][k]) for k in {'jobs'}|m._all_upstream('jobs')}
        # Even pretending all upstream technical gates passed cannot grant
        # the live dispatch of a zero-paint job or an omitted job roster.
        with patch.object(PC,'make_jobs',return_value=self.order),patch.object(PC,'exact',return_value=rec),patch.object(PC,'approved'),patch.object(PL,'POLICY',self.policy),patch.object(GS,'witness_rows',return_value=g):
            for ask in ([],[self.order['jobs'][0]['id']]):
                faults,facts=PC.standing(m,'jobs',R,{},ask)
                self.assertTrue(any('no paint work exists' in f['detail'] for f in faults),faults);self.assertNotIn('jobs',facts)
        # A single visible job cannot use empty-paint exception. Real signed
        # fixture owner decision and exact current painter model required.
        q=copy.deepcopy(self.order);j=q['jobs'][0];j.update(disposition='PAINT_CANDIDATE',state='visible');p=wmodel={'format':CEL.MODEL,'provider':'fixture','model':'test','version':'1','adapter':'fixture'};self.work.fx.put('fixturemodel','data',p);q['painter_model']=PC.pin(m.d['artifacts']['fixturemodel']);self.work.fx.put('jobs',PC.JOB_KIND,q,['visitor-pack','clerk-pack','fixturemodel']);a=m.d['artifacts']['jobs'];m.source('new disposable metadata source authority',True,self.work.people['source-owner'])
        with patch.object(PC,'make_jobs',return_value=q),patch.object(PL,'POLICY',self.policy):
            g=PC.jobs_gate(NS(m=m,id='jobs',file=m.file('jobs')));self.assertEqual(g[-1]['verdict'],'NEEDS REVIEW');self.assertEqual(g[-1]['evidence']['kind'],'declared')
        rec={k:(m.file(k),m.d['artifacts'][k]) for k in {'jobs'}|m._all_upstream('jobs')}
        fake_pass=copy.deepcopy(g);fake_pass[-1]['verdict']='PASS';fake_pass[-1]['evidence']['kind']='measured'
        with patch.object(PC,'make_jobs',return_value=q),patch.object(PC,'exact',return_value=rec),patch.object(PC,'approved'),patch.object(PL,'POLICY',self.policy),patch.object(GS,'witness_rows',return_value=fake_pass):
            faults,facts=PC.standing(m,'jobs',R,{},[j['id']])
            self.assertTrue(any('owner' in f['detail'] for f in faults),faults);self.assertNotIn('jobs',facts)
        ev=PC.AD.authorization_evidence(jobs=[j['id']],provider='fixture',model='test',provider_version='1',adapter='fixture',scope_sha256='1'*64,max_ceiling_micro=0,max_attempts=1);m.record('jobs',PC.AD.AUTH_GATE,'PASS',ev,rule_version=PC.AD.AUTH_RULES,by=self.work.people['art-owner']);
        with self.assertRaisesRegex(ValueError,'exact current source owner'):PC.dispatch_scope(m,a,q)
        m.record('jobs',PC.AD.AUTH_GATE,'PASS',ev,rule_version=PC.AD.AUTH_RULES,by=self.work.people['source-owner']);self.assertIsNotNone(PC.dispatch_scope(m,a,q))

def Fj():return WT.F.j()
if __name__=='__main__':unittest.main(verbosity=2)
