"""Native C2/C3 operator metadata tests. No art files/decoders/providers.
Current technical observation and original registered producer are fixture
stand-ins only; actual detached and manifest signatures are disposable.
"""
import copy,json,sys,tempfile,unittest
from pathlib import Path
from contextlib import ExitStack
from unittest.mock import patch
R=Path(__file__).resolve().parents[1];sys.path[:0]=[str(R/'studio'),str(R),str(R/'regress'),'character']
from studio import design_owner_work_order as O,signer as SG
from assets import c2_package as C2,c2_metadata as M,component_catalog as CC,pack as PK,rig_successors as RS,design_review_identity as RI,design_dispatch as DD
from character import common as CM,sheet as SH
from finish import production_cels as PC,art_dispatch as AD
from manifest import Manifest
from motion import worker as W
from regress import f_c2_package as F,keys
import run as RUN,gateset as GS,lineage as LN
class Tests(unittest.TestCase):
    def fixture(self,actor):
        t=tempfile.TemporaryDirectory();self.addCleanup(t.cleanup);h=Path(t.name).resolve();self.root=h/'p';self.root.mkdir();trust,self.people=keys.make(h/'keys',{'owner':'owner','other':'owner','reviewer':'reviewer','design-owner':'owner'})
        self.m=Manifest(self.root/'manifest.json',project='native-design-'+actor,trust=trust);self.p=self.root/'project.json';self.P=dict(name=self.m.project,stages=[]);self.expected={}
        self.put('source','data',{'story':'inert independent '+actor})
        r,refs=F.Tests().args();pack=C2.recipe(r,self.root,refs);old=pack['actor'];renamed='actor-'+(actor*40)[:40];pack=json.loads(json.dumps(pack).replace(old,renamed));self.actor=renamed;self.pack=pack
        self.put('independent','data',{'fixture':'already independently reviewed source metadata, no picture proof'},['source'])
        self.put('package',C2.KIND,pack,['independent']);self.put_target('draft',M.DRAFT,pack['design_set'],['package'])
        self.m.source('exact synthetic already-authorized source',True,self.people['owner']);self.write_project()
    def write_project(self):
        self.p.write_bytes(W.canon(self.P));self.sha=W.sha(self.p.read_bytes())
    def put(self,i,k,d,parents=(),path=None,note=''):
        p=self.root/(i+'.json') if path is None else self.root/path;p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(W.canon(d)+b'\n');self.m.register(i,k,p.relative_to(self.root).as_posix(),parents=parents,note=note);return self.m.d['artifacts'][i]
    def put_target(self,i,k,d,parents):
        worker='assets/c2_metadata.py' if k!=CC.MULTI_KIND else 'assets/component_catalog.py'
        # Actual native stage command belongs to studio/run.py coordinator;
        # receipt itself is fixture stand-in, metadata replay remains real.
        worker=RUN.C2_METADATA_WORKER if k!=CC.MULTI_KIND else RUN.COMPONENT_WORKER
        st=dict(id='stage-'+i,department='assets',needs=['fixture'],inputs=list(parents),run=['{py}',worker,k],makes=[M.declaration(k,i) if k!=CC.MULTI_KIND else dict(id=i,kind=k,path='multiview-component-catalog.json')])
        a=self.put(i,k,d,parents);self.m.register(i,k,a['path'],parents=parents,note='key '+LN.key_of(st,a));a=self.m.d['artifacts'][i];self.P['stages'].append(st);self.expected[i]=dict(kind=k,st=st,inputs=set(parents),guards=set())
        machine,version,rule,_,_=O.ROLES[k];route=GS.routed(k,machine)
        row=dict(rule=rule,verdict='PASS',units=[i],observed='explicit metadata fixture stand-in for independent actual design gate',evidence=dict(kind='measured',artifact=i,sha256=a['sha256'],version=a['version'],fingerprint=a['fp']))
        self.m.record(i,machine,'PASS',[row],rule_version=version,tool=machine+'@'+GS.ident(route[1]))
        return a
    def invoke(self,fn,i,*args):
        with ExitStack() as st:
            st.enter_context(patch.object(RUN,'load',return_value=(self.P,self.root,self.root)))
            st.enter_context(patch.object(LN,'required',return_value=(self.P,self.root,self.root,self.expected,[])))
            st.enter_context(patch.object(LN,'proven',return_value=True))
            st.enter_context(patch.object(Manifest,'problems',return_value=[]))
            # Exact coordinator validation is a separate actual suite; these
            # symbolic metadata fixture declarations do not run any workers.
            st.enter_context(patch.object(RUN,'coordinator_mode',side_effect=lambda d:d['run'][2]))
            return fn(self.m,self.p,self.sha,i,*args)
    def approve(self,i):
        q=self.invoke(O.request,i);z=self.invoke(O.submit,i,q,O.decision_for(q),self.people['owner']);self.assertFalse(z['provider_invoked']);return q,z
    def make_sheet(self):
        self.approve('draft');v=self.m.verdict('draft',M.OWNER_D,M.OWNER_D_RULE);D=M.owner_design(self.pack['design_set'],v)
        db=self.put('design',M.DESIGN,D,['package','draft']);mb=self.put('model',M.MODEL,self.pack['model_sheet'],['package']);S=C2.bind_sheet(self.pack,self.root,dict(path=db['path'],sha256=db['sha256']),dict(path=mb['path'],sha256=mb['sha256']))
        self.put_target('sheet-unsigned',M.SHEET,S,['package','design','model']);self.write_project();return S,D
    def make_catalog(self):
        S,D=self.make_sheet();self.approve('sheet-unsigned');v=self.m.verdict('sheet-unsigned',M.OWNER_S,M.OWNER_S_RULE);x=M.detached(S,D,v,self.m.trust)
        sb=self.put('sheet','character-sheet',dict(S,approval=x),['sheet-unsigned'])
        sp=PC.pin(sb);K=RS.skeleton(dict(S,approval=x),sp);kb=self.put('rig','skeleton',K,['sheet']);kp=PC.pin(kb)
        # Minimal explicit component roster represents already-passed numeric
        # materialization in this signing-unit fixture only. Actual complete
        # 196-component recipe and gate remain separate tested obligations.
        self.put('jobs',DD.JOB_KIND,{'fixture':'candidate jobs'},['sheet','rig'])
        self.put('returned','data',{'fixture':'candidate return metadata'},['jobs'])
        jp=PC.pin(self.m.d['artifacts']['jobs']);rp=PC.pin(self.m.d['artifacts']['returned']);entries=[];body=[];mats=[]
        for ix,part in enumerate(('head','Lhand')):
            raw=self.put('raw'+str(ix),'data',dict(dummy=part),['returned']);art=dict(file='old-'+part+'.json',sha256=raw['sha256']);entries.append(dict(role='component:'+part,raw=PC.pin(raw),art=art.copy()));body.append(dict(part=part,art=art.copy()))
            self.put('material'+str(ix),CC.MATERIALIZED_KIND,dict(dummy=part),[raw['id']]);mats.append('material'+str(ix))
        cat=dict(format=PK.CATALOG,id=self.actor+'-catalog',version=1,actor=self.actor,active_state='coat',sheet_sha256=sp['sha256'],skeleton_sha256=kp['sha256'],body=body,feet=[],props=[],states=[])
        multi=dict(format=CC.MULTI,actor=self.actor,state='coat',sheet=sp,skeleton=kp,job_set=jp,candidate_pack=rp,base_catalog_digest=PK.digest(cat),entries=entries,art_approved=False,production_release=False)
        self.put('recipe',CC.RECIPE_KIND,dict(format=CC.RECIPE,art_approved=False,base_catalog=cat,multiview=multi),['sheet','rig','jobs','returned'])
        newcat=copy.deepcopy(cat);newmulti=copy.deepcopy(multi)
        for ix,mid in enumerate(mats):
            path=self.m.d['artifacts'][mid]['path'];newcat['body'][ix]['art']['file']=path;newmulti['entries'][ix]['art']['file']=path
        newmulti.update(base_catalog_digest=PK.digest(newcat),materialized_base_catalog=newcat,catalog_root_policy='exact registered project-root component paths; actual signed base catalog derives from current owner-approved directional record')
        self.put_target('multi',CC.MULTI_KIND,newmulti,['recipe',*mats]);self.write_project();return newcat
    def test_actual_owner_c2_and_c3_signatures_two_unrelated(self):
        for actor in ('pilot','baker'):
            with self.subTest(actor=actor):
                self.fixture(actor);cat=self.make_catalog();q,z=self.approve('multi');self.assertEqual(q['subject']['actor'],self.actor);v=self.m.verdict('multi',O.MULTI_OWNER,O.MULTI_OWNER_RULE);self.assertTrue(RS.catalog_signature(cat,v,self.m.trust)['approval']['sig'])
                self.assertFalse(z['release_authorized'])
    def test_owner_alias_forged_missing_independent_stale(self):
        self.fixture('guard');q=self.invoke(O.request,'draft')
        for who in ('other','reviewer'):
            with self.assertRaisesRegex(ValueError,'source owner principal/key'):self.invoke(O.submit,'draft',q,O.decision_for(q),self.people[who])
        v=O.decision_for(q);v['subject_sha256']='0'*64
        with self.assertRaisesRegex(ValueError,'explicit source-owner'):self.invoke(O.submit,'draft',q,v,self.people['owner'])
        self.m.record('draft',M.OWNER_D,'PASS',[dict(rule='manual',verdict='PASS',observed='fixture alternate owner')],rule_version=M.OWNER_D_RULE,by=self.people['other'])
        with self.assertRaisesRegex(ValueError,'exact current source owner'):RI.source_owner(self.m,self.m.d['artifacts']['draft'],M.OWNER_D,M.OWNER_D_RULE)
        with patch.object(O,'scope_current',side_effect=ValueError('current independent evidence missing')),self.assertRaisesRegex(ValueError,'independent evidence'):self.invoke(O.request,'draft')
        self.m.file('package').write_text('{}')
        with self.assertRaises(ValueError):self.invoke(O.submit,'draft',q,O.decision_for(q),self.people['owner'])
    def test_generated_reviewer_same_key_alias_prohibited(self):
        self.fixture('farmer');m=self.m;j=self.put('jobs',DD.JOB_KIND,{'fixture':'generated design jobs'},['source']);m.record('jobs',AD.AUTH_GATE,'PASS',[dict(rule='fixture',verdict='PASS',observed='fixture design permission')],rule_version=AD.AUTH_RULES,by=self.people['design-owner']);rec={'jobs':(m.file('jobs'),j)}
        self.assertTrue(RI.independent_generated(m,dict(by='reviewer',key_id=self.people['reviewer'].id),rec,['jobs'],'jobs'))
        for who in ('owner','design-owner'):
            # Enroll a reviewer alias of exact owner key, not an independent principal.
            person=self.people[who];name='reviewer-alias-'+who;roles=m.trust/'roles.json';d=json.loads(roles.read_text());d[name]='reviewer';roles.write_text(json.dumps(d));pub=Path(str(person.key)+'.pub').read_text().split()[:2]
            with (m.trust/'allowed_signers').open('a') as f:f.write(f'{name} namespaces="{SG.NS}" {pub[0]} {pub[1]}\n')
            with self.assertRaisesRegex(ValueError,'aliases an owner|shares an owner key'):RI.independent_generated(m,dict(by=name,key_id=person.id),rec,['jobs'],'jobs')
        # A legitimately different prior source sheet owner remains distinct
        # from the reviewer too, even where current source owner differs.
        S,D=self.make_sheet();prior=SH.sign(S,self.people['other'],'2026-12-31T00:00:00Z','prior-sheet-signature');a=self.put('prior-sheet','character-sheet',prior,['sheet-unsigned']);rec['prior-sheet']=(m.file('prior-sheet'),a)
        self.assertTrue(RI.independent_generated(m,dict(by='reviewer',key_id=self.people['reviewer'].id),rec,['jobs','prior-sheet'],'jobs',sheet_id='prior-sheet'))
        who=self.people['other'];name='reviewer-alias-prior-sheet';roles=m.trust/'roles.json';d=json.loads(roles.read_text());d[name]='reviewer';roles.write_text(json.dumps(d));pub=Path(str(who.key)+'.pub').read_text().split()[:2]
        with (m.trust/'allowed_signers').open('a') as f:f.write(f'{name} namespaces="{SG.NS}" {pub[0]} {pub[1]}\n')
        with self.assertRaisesRegex(ValueError,'shares an owner key'):RI.independent_generated(m,dict(by=name,key_id=who.id),rec,['jobs','prior-sheet'],'jobs',sheet_id='prior-sheet')
if __name__=='__main__':unittest.main(verbosity=2)
