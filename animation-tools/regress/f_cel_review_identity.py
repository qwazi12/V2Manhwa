"""Real disposable owner/reviewer metadata signatures; no actual image or art.
Tests current signed native sequence and picture review acceptance boundary.
Upstream art/geometry is represented only by inert typed metadata fixtures.
"""
import copy,json,sys,tempfile,unittest
from pathlib import Path
from types import SimpleNamespace as NS
R=Path(__file__).resolve().parents[1];sys.path[:0]=[str(R/'studio'),str(R),str(R/'regress')]
import run,keys,signer as SG
from manifest import Manifest,now
from motion import worker as W
from assets import pack as PK
from finish import production_cels as PC,art_dispatch as AD,cel_independent_observer as IO,cel_picture_observation as CO,cel_review_identity as RI

class Tests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory();r=Path(self.tmp.name).resolve();self.root=r/'project';self.root.mkdir();trust,self.people=keys.make(r/'keys',{'source-owner':'owner','art-owner':'owner','design-owner':'owner','independent-reviewer':'reviewer'});self.m=Manifest(self.root/'manifest.json',project='test metadata only',trust=trust)
        self.actor('visitor');self.actor('clerk')
        A=self.m.d['artifacts'];pins={a:PC.pin(A[a+'-pack']) for a in ('visitor','clerk')};self.jobs=[dict(id=a,actor=a,design=pins[a]) for a in pins]
        self.put('jobs',PC.JOB_KIND,dict(format=PC.JOB_FORMAT,version=PC.RULES,packs=pins,jobs=self.jobs),['visitor-pack','clerk-pack'])
        self.put('cel',PC.CEL_KIND,{'fixture':'no raster'},['jobs']);self.scope=dict(unit='native-part-exact-sequence',scope_sha256='1'*64)
        self.sequence=dict(job_set=PC.pin(self.m.d['artifacts']['jobs']),review_scope=[self.scope]);self.put('sequence',IO.SEQ,self.sequence,['jobs','cel'])
        self.m.source('disposable source authority on typed fixtures only',True,self.people['source-owner'])
        self.m.record('jobs',AD.AUTH_GATE,'PASS',[dict(rule='fixture-dispatch',verdict='PASS',observed='metadata-only owner dispatch signature control')],rule_version=AD.AUTH_RULES,by=self.people['art-owner'])
    def tearDown(self):self.tmp.cleanup()
    def put(self,i,k,d,parents=()):
        p=self.root/(i+'.json');p.write_bytes(W.canon(d)+b'\n');self.m.register(i,k,p.name,parents=parents,draft=False);return self.m.d['artifacts'][i]['sha256']
    def actor(self,a):
        own=self.people['design-owner'];S=dict(format=PK.SH.FORMAT,id=a+'-sh',version=1,character=a,fixture=False,design_set={'sha256':'1'*64},model_sheet={'sha256':'2'*64},approval=None);S=PK.SH.sign(S,own,now(),a+'-test-sheet');sh=self.put(a+'-sh','character-sheet',S)
        kh=self.put(a+'-rig','skeleton',dict(character=a),[a+'-sh']);C=dict(format=PK.CATALOG,id=a+'-cat',version=1,actor=a,sheet_sha256=sh,skeleton_sha256=kh,approval=None);C['approval']=PK.CM.signed(PK.approval_facts(C),own,now(),a+'-test-catalog');ch=self.put(a+'-cat','asset-catalog',C,[a+'-sh',a+'-rig']);self.put(a+'-pack','asset-pack',dict(format=PK.PACK,actor=a,sheet={'sha256':sh},skeleton={'sha256':kh},catalog={'sha256':ch}),[a+'-sh',a+'-rig',a+'-cat'])
    def alias(self,name,person):
        role=self.m.trust/'roles.json';roles=json.loads(role.read_text());roles[name]='reviewer';role.write_text(json.dumps(roles));pub=Path(str(person.key)+'.pub').read_text().split()[:2]
        with (self.m.trust/'allowed_signers').open('a') as f:f.write(f'{name} namespaces="{SG.NS}" {pub[0]} {pub[1]}\n')
        return SG.Signer(person.key,name)
    def seq(self,signer):
        v=IO.sequence_review_evidence(self.sequence,[dict(**self.scope,verdict='PASS',observed='disposable metadata-only exact sequence review')]);self.m.record('sequence',IO.SEQ_REVIEW,'PASS',v,rule_version=IO.SEQ_REVIEW_RULE,by=signer)
        return IO.sequence_review(self.m,self.m.d['artifacts']['sequence'],self.sequence)
    def pic(self,signer):
        rows=[dict(verdict='NEEDS REVIEW',unit_id='native-pose-and-source',visual_scope_sha256='2'*64,evidence={'kind':'proxy'})];v=CO.evidence(rows,[dict(unit='native-pose-and-source',scope_sha256='2'*64,verdict='PASS',observed='disposable metadata-only exact picture review')]);self.m.record('cel',CO.GATE,'PASS',v,rule_version=CO.RULES,by=signer);return CO.apply(NS(m=self.m,id='cel'),self.jobs[0],self.m.d['artifacts']['cel'],{},rows)
    def test_distinct_independent_reviewer_accepts_exact_sequence_and_picture(self):
        self.assertTrue(self.seq(self.people['independent-reviewer']));r=self.pic(self.people['independent-reviewer']);self.assertTrue(all(x['verdict']=='PASS' for x in r))
    def test_current_owner_role_is_not_independent_reviewer(self):
        with self.assertRaises(ValueError):self.seq(self.people['source-owner'])
        self.assertTrue(any(x.get('rule')=='CELV-07' and x['verdict']=='NEEDS REVIEW' and x['evidence']['kind']=='declared' for x in self.pic(self.people['source-owner'])))
    def test_owner_key_aliases_fail_even_under_distinct_enrolled_reviewer_names(self):
        for owner in ('source-owner','art-owner','design-owner'):
            alias=self.alias('separate-review-'+owner,self.people[owner]);
            with self.assertRaisesRegex(ValueError,'independent cel reviewer aliases'):self.seq(alias)
            self.assertTrue(any(x.get('rule')=='CELV-07' and x['verdict']=='NEEDS REVIEW' for x in self.pic(alias)))
    def test_normalized_owner_alias_even_distinct_key_refused(self):
        alias=self.alias('Source.Owner',self.people['independent-reviewer'])
        with self.assertRaisesRegex(ValueError,'independent cel reviewer aliases'):self.seq(alias)
        self.assertTrue(any(x.get('rule')=='CELV-07' and x['verdict']=='NEEDS REVIEW' for x in self.pic(alias)))
    def test_foreign_jobset_and_picture_job_scope_refused(self):
        self.seq(self.people['independent-reviewer']);bad=copy.deepcopy(self.sequence);bad['job_set']['id']='another'
        with self.assertRaisesRegex(ValueError,'changed exact registered sequence review scope'):IO.sequence_review(self.m,self.m.d['artifacts']['sequence'],bad)
        with self.assertRaisesRegex(ValueError,'foreign exact cel review job/design'):RI.owners(self.m,self.m.d['artifacts']['cel'],job=dict(self.jobs[0],design=self.jobs[1]['design']))
    def test_capability_source_owner_key_alias_refused_before_use(self):
        from unittest.mock import patch
        tests={'code':'1'*64,'visible-region':{'controls':[],'faults':[]}};cap=dict(code='1'*64,capabilities=['visible-region'],tested_sha256=W.sha(W.canon(tests)));entry={'cel_tested':tests};self.put('cap',IO.CAP,cap);self.m.source('new disposable exact source root scope',True,self.people['source-owner'])
        alias=self.alias('separate-cap-reviewer',self.people['source-owner']);row=IO.capability_review_evidence(cap,entry,[dict(unit=u['unit'],scope_sha256=u['scope_sha256'],verdict='PASS',observed='disposable metadata-only review') for u in IO.capability_review_units(cap,entry)])
        for signer,allowed in ((alias,False),(self.people['independent-reviewer'],True)):
            self.m.record('cap',IO.REVIEW,'PASS',row,rule_version=IO.REVIEW_RULE,by=signer);rec={'cap':(self.m.file('cap'),self.m.d['artifacts']['cap'])}
            # Do not run actual observer qualification or any media. Tests
            # isolate the actual capability signature boundary after its own
            # independent technical enrollment check has returned.
            with patch.object(IO,'capability',return_value=entry):
                if allowed:self.assertEqual(IO.cap_scope(self.m,rec,'cap'),cap)
                else:
                    with self.assertRaisesRegex(ValueError,'independent cel reviewer aliases'):IO.cap_scope(self.m,rec,'cap')
    def test_guard_only_pack_cannot_supply_owner_identity(self):
        self.seq(self.people['independent-reviewer']);a=self.m.d['artifacts']['jobs'];self.m.register('jobs',PC.JOB_KIND,a['path'],parents=['visitor-pack'],guard_parents=['clerk-pack'],draft=False)
        with self.assertRaisesRegex(ValueError,'stale selected'):RI.owners(self.m,self.m.d['artifacts']['sequence'])
if __name__=='__main__':unittest.main(verbosity=2)
