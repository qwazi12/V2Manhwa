"""Native C2/C3 reviewer issuance with actual disposable signatures and
numeric full-role candidate fixtures. No pixels, providers, observer or art.
Technical acquisition/ordinary producer receipts are explicit mocked input;
pure current metadata recipes and real signature intake are exercised.
"""
import copy,json,sys,tempfile,unittest,uuid
from pathlib import Path
from contextlib import ExitStack
from unittest.mock import patch
R=Path(__file__).resolve().parents[1];sys.path[:0]=[str(R/'studio'),str(R),str(R/'regress')]
from studio import design_independent_review_work_order as O,signer as SG
from assets import design_review_identity as DI,generated_design_observation as GO,design_adoption as DA,component_catalog as CC,design_dispatch as DD,design_returns as DR,design_jobs as DJ
from finish import production_cels as PC,art_dispatch as AD
from character import sheet as SH
from manifest import Manifest
from motion import worker as W
from regress import f_design_adoption as FD,f_component_catalog as FC,keys
from studio.art_terminal_verifier import signed
import run as RUN,gateset as GS,lineage as LN,policy as PL
class Tests(unittest.TestCase):
    def fixture(self,mode):
        self.mode=mode;t=tempfile.TemporaryDirectory();self.addCleanup(t.cleanup);h=Path(t.name).resolve();self.root=h/'p';self.root.mkdir();trust,self.people=keys.make(h/'keys',{'source-owner':'owner','design-owner':'owner','reviewer':'reviewer','other-reviewer':'reviewer'})
        self.m=Manifest(self.root/'manifest.json',project='design-review-'+mode,trust=trust);self.p=self.root/'project.json';self.expected={};m=self.m
        def put(i,k,d,parents=()):
            p=self.root/(i+'.json');p.write_bytes(W.canon(d)+b'\n');m.register(i,k,p.relative_to(self.root).as_posix(),parents=parents)
            a=m.d['artifacts'][i];self.expected[i]=dict(kind=k,file=None,inputs=set(parents),guards=set(),st={'id':'producer-'+i}) if parents else dict(kind=k,file=p,inputs=set(),guards=set())
            return a
        self.put=put;put('original','data',{'source':'inert synthetic metadata'})
        if mode==GO.C2:
            obs,pack,jobs,asof=FD.data();jobs['format']=DD.FORMAT;asof['answer_sha256']='5'*64
            raw=put('chapter','data',{'request':{'chapter_context':{'world_reference':{'catalog_as_of':asof}}}});put('source-record','chapter-source-record',dict(package={k:AD.ref(raw)[k] for k in ('id','version','fingerprint','sha256')},as_of_sha256=asof['answer_sha256']),['chapter'])
            extra=['source-record','chapter'];job_parents=extra
        else:
            jobs,pack,obs,S,K,D,pins=FC.data();D['approval']={'fixture':'synthetic metadata owner decision stand-in only'};db=put('design','c2-design-set',D,['original']);mb=put('model','c2-model-sheet',{'fixture':'numeric model metadata'},['original'])
            S.update(design_set=dict(file=db['path'],sha256=db['sha256']),model_sheet=dict(file=mb['path'],sha256=mb['sha256']));S=SH.sign(S,self.people['source-owner'],'2026-12-31T00:00:00Z',uuid.uuid4().hex)
            sb=put('sheet','character-sheet',S,['design','model']);kb=put('skeleton','skeleton',K,['sheet']);jobs['component_basis']['sheet']=PC.pin(sb);jobs['component_basis']['skeleton']=PC.pin(kb);extra=['sheet','skeleton'];job_parents=extra
            pack['art_approved']=False;pack['production_release']=False
        jb=put('jobs',DD.JOB_KIND,jobs,job_parents);jp=PC.pin(jb);pack['job_set']=jp;obs['job_set']=jp
        roster=obs['roles'] if mode==GO.C2 else obs['items'];by={x['job']:x for x in roster};rawids=[]
        # Complete numeric 196-direction component roster, but actual
        # "raw" bytes are inert JSON fixture metadata, never an image.
        with m._tx():
            for n,x in enumerate(pack['items']):
                i='raw-'+str(n);a=put(i,DD.RAW_KIND,dict(inert_fixture=x['job']),['jobs']);pin=PC.pin(a);rawids.append(i);x['raw']=pin;x['measurement']['sha256']=pin['sha256'];by[x['job']]['raw']=pin
        pb=put('pack',DR.PACK_KIND,pack,['jobs',*rawids]);obs['pack']=PC.pin(pb)
        m.source('exact disposable original source authority',True,self.people['source-owner']);m.record('jobs',AD.AUTH_GATE,'PASS',[dict(rule='fixture',verdict='PASS',observed='synthetic source designer approved work metadata')],AD.AUTH_RULES,by=self.people['design-owner'])
        self.ids=['pack','jobs',*extra];self.st=dict(id='observation-producer',department='assets',needs=['fixture'],inputs=self.ids,run=['{py}',GO.WORKER,mode],makes=[GO.declaration(mode,'obs')]);self.P=dict(name=m.project,stages=[self.st]);self.p.write_bytes(W.canon(self.P));self.sha=W.sha(self.p.read_bytes());self.expected['obs']=dict(kind=self.st['makes'][0]['kind'],file=None,inputs=set(self.ids),guards=set(),st=self.st)
        self.record('pack','design-candidate-pack',DR.PACK_FORMAT,'DCP-01')
        supplemental={}
        if mode==GO.C2:
            for z in obs['roles']:
                if z['role'].startswith('foot:'):supplemental[z['role']]=dict(ankle=[1,2],heel=[3,4],toe=[5,6])
                elif z['role'].startswith('expression:'):supplemental[z['role']]=dict(left_eye=[1,2],right_eye=[3,4],mouth_center=[5,6])
        self.packet=dict(format=GO.INPUT,mode=mode,inputs=sorted([PC.pin(m.d['artifacts'][i]) for i in self.ids],key=lambda p:p['id']),observation=obs,supplemental_landmarks=supplemental)
    def record(self,i,gate,rv,rule):
        a=self.m.d['artifacts'][i];route=GS.routed(a['kind'],gate);rows=[dict(rule=rule,verdict='PASS',units=[i],observed='explicit synthetic independent technical fixture; no pixel proof',evidence=dict(kind='measured',artifact=i,sha256=a['sha256'],version=a['version'],fingerprint=a['fp']))]
        self.m.record(i,gate,'PASS',rows,rule_version=rv,tool=gate+'@'+GS.ident(route[1]))
    def call(self,fn,phase,*a,private=True):
        with ExitStack() as st:
            st.enter_context(patch.object(RUN,'load',return_value=(self.P,self.root,self.root)))
            st.enter_context(patch.object(LN,'required',return_value=(self.P,self.root,self.root,self.expected,[])))
            st.enter_context(patch.object(LN,'proven',return_value=True));st.enter_context(patch.object(Manifest,'problems',return_value=[]))
            st.enter_context(patch.object(O.MA,'active',side_effect=None if private else O.MA.Refused('no signed observation scope')))
            st.enter_context(patch.object(O.MA,'require'))
            return fn(self.m,self.p,self.sha,'obs',phase,*a)
    def measure(self):
        q=self.call(O.request,'packet');d=O.decision_for(q,self.packet);z=self.call(O.submit,'packet',q,self.packet,d,self.people['reviewer']);self.assertFalse(z['art_approved'])
        rec={i:(self.m.file(i),self.m.d['artifacts'][i]) for i in self.ids}
        obs,packet,bind,_=GO.signed_packet(self.m,rec,self.ids,self.mode)
        self.assertEqual(packet,self.packet);return {**obs,'measurement_intake':bind}
    def observed(self,d):
        kind,g,v,r,_,_=O.OBS[self.mode];a=self.put('obs',kind,d,self.ids);self.m.register('obs',kind,a['path'],parents=self.ids,note='key '+LN.key_of(self.st,a));self.expected['obs']=dict(kind=kind,file=None,inputs=set(self.ids),guards=set(),st=self.st)
        self.record('obs',g,v,r)
    def test_actual_two_unrelated_c2_c3_scoped_signatures(self):
        for mode in GO.MODES:
            with self.subTest(mode=mode):
                self.fixture(mode);d=self.measure();self.observed(d);q=self.call(O.request,'observation');submission={'note':'Independent human reviewer fixture attests exact current source and observed role metadata.'}
                z=self.call(O.submit,'observation',q,submission,O.decision_for(q,submission),self.people['other-reviewer']);self.assertFalse(z['art_approved']);a=self.m.d['artifacts']['obs'];v=signed(self.m,a,q['gate'],q['rule_version'],'reviewer');self.assertEqual(GO.reviewed_observation(d,v),v)
                self.assertFalse(z['provider_invoked']);self.assertFalse(z['release_authorized'])
    def test_incomplete_wrong_actor_and_wrong_raw_measurements_refused(self):
        for mode in GO.MODES:
            self.fixture(mode);q=self.call(O.request,'packet');k='roles' if mode==GO.C2 else 'items'
            for mutation in ('missing','foreign-raw','wrong-source'):
                x=copy.deepcopy(self.packet)
                if mutation=='missing':x['observation'][k].pop()
                elif mutation=='foreign-raw':x['observation'][k][0]['raw']['sha256']='f'*64
                else:x['inputs'][0]['fp']='f'*64
                with self.assertRaises(ValueError):self.call(O.submit,'packet',q,x,O.decision_for(q,x),self.people['reviewer'])
            if mode==GO.C2:
                x=copy.deepcopy(self.packet);role=next(iter(x['supplemental_landmarks']));k=next(iter(x['supplemental_landmarks'][role]));x['supplemental_landmarks'][role][k]=[99999,2]
                with self.assertRaisesRegex(ValueError,'outside exact returned'):self.call(O.submit,'packet',q,x,O.decision_for(q,x),self.people['reviewer'])
            self.assertIsNone(self.m.verdict('pack',GO.GATE,GO.RULES))
    def test_no_owner_alias_stale_authority_or_generic_observation(self):
        self.fixture(GO.C2)
        with patch.object(O.RI,'metadata',side_effect=AssertionError('unauthorized metadata read')),self.assertRaisesRegex(ValueError,'no signed observation scope'):self.call(O.request,'packet',private=False)
        q=self.call(O.request,'packet')
        for who in ('source-owner','design-owner'):
            with self.assertRaises(ValueError):self.call(O.submit,'packet',q,self.packet,O.decision_for(q,self.packet),self.people[who])
        d=self.measure();self.observed(d);v=dict(evidence=[dict(rule='generic',verdict='PASS',observed='generic fixture reviewer decision')])
        with self.assertRaises(ValueError):GO.reviewed_observation(d,v)
        # A new signed packet event invalidates the same previously measured
        # observation, even if the reviewer supplies byte-identical numbers.
        self.m.record('pack',GO.GATE,'PASS',GO.evidence(self.packet),rule_version=GO.RULES,by=self.people['reviewer'])
        with self.assertRaisesRegex(ValueError,'differs from currently signed'):self.call(O.request,'observation')
if __name__=='__main__':unittest.main(verbosity=2)
