"""Data-only manifest authorization/roster controls, no production artwork.
Fixture owner/reviewer keys and explicitly mocked current upstream picture
witnesses isolate the actual RQ transition; no genuine media gate is run.
"""
import copy,sys,tempfile,unittest
from pathlib import Path
from unittest.mock import patch
R=Path(__file__).resolve().parents[1];sys.path[:0]=[str(R/'studio'),str(R),str(R/'regress')]
import run,gateset as GS,policy as PL,keys
from manifest import Manifest,now
from motion import worker as W
from assets import pack as PK,pack_gate as PG,pack_visual_review as PAV
from render import request as Q
from finish import cel_on_record as CEL

class Tests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory();root=Path(self.tmp.name).resolve();self.root=root/'project';self.root.mkdir();trust,self.people=keys.make(root/'signers',{'fixture-owner':'owner','fixture-reviewer':'reviewer'});self.m=Manifest(self.root/'manifest.json',project='test metadata only',trust=trust);self.policy=copy.deepcopy(PL.POLICY)
        # All real pack/sheet policy versions retained. Nonpack inputs use
        # bounded fixture-only numerical gate records, no live physical claims.
        for kind in ('motion','camera','xsheet','picture-plan','skeleton'):
            self.policy['gates'][kind]={'fixture-numeric':'test-metadata-1'}
        self.make_actor('a');self.make_actor('b');self.make_motion()
        self.m.source('disposable test metadata only, no art or release',True,self.people['fixture-owner'])
        self.with_scope()
        self.p1=patch.object(GS,'witness_rows',side_effect=self.witness_rows);self.p1.start();self.p2=patch.object(GS,'witness',return_value=lambda i,v,fp,g,rv:(self.m.verdict(i,g,rv) or {}).get('verdict') if self.witness_rows(self.m,i,v,fp,g,rv) else None);self.p2.start()
    def tearDown(self):
        self.p2.stop();self.p1.stop();GS.reset_witness(self.m);self.tmp.cleanup()
    def put(self,i,k,d,parents=(),guards=()):
        f=self.root/(i+'.json');f.write_bytes(W.canon(d)+b'\n');self.m.register(i,k,f.name,parents=parents,guard_parents=guards,draft=False);return self.m.d['artifacts'][i]['sha256']
    def make_actor(self,a,foreign=False):
        owner=self.people['fixture-reviewer' if foreign else 'fixture-owner']
        S=dict(format=PK.SH.FORMAT,id=a+'-sheet',version=1,character=a,fixture=False,design_set={'sha256':'1'*64},model_sheet={'sha256':'2'*64},approval=None)
        S=PK.SH.sign(S,owner,now(),a+'-fixture-sheet-'+str(foreign));sh=self.put(a+'-sh','character-sheet',S)
        K=dict(format='skeleton-1',character=a,sheet={'sha256':sh});kh=self.put(a+'-rig','skeleton',K,[a+'-sh'])
        C=dict(format=PK.CATALOG,id=a+'-catalog',version=1,actor=a,sheet_sha256=sh,skeleton_sha256=kh,approval=None)
        C['approval']=PK.CM.signed(PK.approval_facts(C),owner,now(),a+'-fixture-catalog-'+str(foreign));ch=self.put(a+'-cat','asset-catalog',C,[a+'-sh',a+'-rig'])
        self.put(a+'-pack','asset-pack',dict(format=PK.PACK,actor=a,active_state='ordinary',sheet=dict(sha256=sh,id=S['id'],version=1),skeleton=dict(sha256=kh),catalog=dict(sha256=ch,id=C['id'],version=1)),[a+'-sh',a+'-rig',a+'-cat'])
    def make_motion(self):
        A=self.m.d['artifacts'];self.M=dict(format='motion-3',skeletons={a:dict(sha256=A[a+'-rig']['sha256']) for a in ('a','b')});mh=self.put('movement','motion',self.M,['a-rig','b-rig']);ch=self.put('camera','camera',dict(format='camera-1'),['movement']);xh=self.put('xsheet','xsheet',dict(format='xsheet-2',motion={'sha256':mh},rates={'24':dict(fps=[24,1],frames_n=1,frames=[dict(n=0,i=0,shot='s')])}),['movement']);self.put('picture','picture-plan',dict(format='picture-plan-2',motion={'sha256':mh},camera={'sha256':ch},xsheet={'sha256':xh},skeletons=self.M['skeletons'],expected={'24':[]},size=[64,64],layers=[dict(id='background')]),['movement','camera','xsheet','a-rig','b-rig'])
        self.roles=dict(movement='movement',camera='camera',xsheet='xsheet',layerplan='picture',designs=['a-pack','b-pack'])
    def with_scope(self):
        self.mocked=set()
        for i,a in self.m.d['artifacts'].items():
            for g,rv in self.policy['gates'].get(a['kind'],{}).items():
                if g=='character-sheet':rr=['SHT-09']
                elif g in ('catalog','pack'):rr=['PAC-01','PAC-02']
                elif g=='visual-art':rr=['PAV-01','PAV-02']
                else:rr=['fixture-numeric']
                rows=[]
                for r in rr:
                    v='NEEDS REVIEW' if r=='PAV-02' else 'PASS';rows.append(dict(rule=r,verdict=v,observed='explicit data-only fixture upstream witness, no image',entity=i,unit='asset',units=[i],missing=[],evidence={'kind':'proxy' if r=='PAV-02' else 'measured'}))
                self.m.record(i,g,'NEEDS REVIEW' if 'PAV-02' in rr else 'PASS',rows,rule_version=rv,tool='test-only mocked gate')
                if 'PAV-02' in rr:
                    v=self.m.verdict(i,g,rv);q=next(x for x in v['evidence'] if x['rule']=='PAV-02');self.m.resolve(i,g,q['finding'],self.people['fixture-reviewer'],'fixture metadata only','mocked upstream visual scope; not actual art',rv)
                self.mocked.add((i,a['version'],a['fp'],g,rv))
    def witness_rows(self,m,i,version,fp,g,rv):
        if (i,version,fp,g,rv) not in self.mocked:return None
        return (m.verdict(i,g,rv) or {}).get('evidence')
    def test_exact_owner_pack_and_independent_visual_scope(self):
        self.assertFalse(Q._approved(self.m,self.policy,'design','a-pack',owner=True));q=Q.build(self.m,self.policy,self.roles);self.assertEqual(len(q['inputs']['designs']),2);self.assertFalse(Q.verify(self.m,self.policy,q));self.assertEqual(q['may'],['draw'])
        # No owner gate was added to deterministic pack itself.
        self.assertFalse(any(self.policy['human'].get(g)=='owner' for g in self.policy['gates']['asset-pack']))
    def test_duplicate_missing_foreign_roster(self):
        for roster in (['a-pack'],['a-pack','a-pack'],['a-pack','a-cat']):
            with self.assertRaises(Q.Refused):Q.build(self.m,self.policy,dict(self.roles,designs=roster))
        M=copy.deepcopy(self.M);M['skeletons']['a']['sha256']=self.M['skeletons']['b']['sha256']
        self.assertIn('foreign selected motion rig',str(Q.pack_roster(self.m,self.policy,'movement',M,['a-pack','b-pack'])))
    def test_no_fresh_visual_witness(self):
        self.mocked={x for x in self.mocked if x[3]!='visual-art'}
        with self.assertRaisesRegex(Q.Refused,'fresh current visual-art'):Q.build(self.m,self.policy,self.roles)
    def test_current_visual_review_not_blanket_signed_and_legacy_owner_stays_required(self):
        self.put('legacy','design',{'fixture':'legacy owner test'})
        self.policy['gates']['design']={'design':'test-owner-design-1'}
        # The original human gate genuinely requires its own owner signature.
        self.assertTrue(Q._approved(self.m,self.policy,'design','legacy',owner=True))
        self.m.record('legacy','design','PASS',[dict(rule='fixture-design',verdict='PASS',observed='temporary test only')],rule_version='test-owner-design-1',by=self.people['fixture-owner'])
        self.assertFalse(Q._approved(self.m,self.policy,'design','legacy',owner=True))
        rv=PAV.RULES;v=self.m.verdict('a-pack','visual-art',rv);rows=copy.deepcopy(v['evidence'])
        next(x for x in rows if x['rule']=='PAV-02')['units']=['changed-visual-scope']
        for x in rows:x.pop('finding',None)
        self.m.record('a-pack','visual-art','NEEDS REVIEW',rows,rule_version=rv,tool='test-only changed exact upstream visual scope')
        with self.assertRaises(Q.Refused):Q.build(self.m,self.policy,self.roles)
    def review_with(self,reviewer):
        # Change finding identity so the original fixture reviewer resolution
        # no longer applies, then issue a genuine disposable signed review.
        rv=PAV.RULES;v=self.m.verdict('a-pack','visual-art',rv);rows=copy.deepcopy(v['evidence'])
        next(x for x in rows if x['rule']=='PAV-02')['units']=['new-visual-review-unit']
        for x in rows:x.pop('finding',None)
        self.m.record('a-pack','visual-art','NEEDS REVIEW',rows,rule_version=rv,tool='test-only changed exact upstream visual scope')
        q=next(x for x in self.m.verdict('a-pack','visual-art',rv)['evidence'] if x['rule']=='PAV-02');self.m.resolve('a-pack','visual-art',q['finding'],reviewer,'disposable fixture metadata review','test only; no actual art',rv)
        self.assertFalse(self.m.findings('a-pack','visual-art',rule_version=rv))
        return q
    def test_owner_self_review_refused_despite_generic_resolution(self):
        self.review_with(self.people['fixture-owner'])
        with self.assertRaisesRegex(Q.Refused,'distinct independently enrolled reviewer'):Q.build(self.m,self.policy,self.roles)
    def enroll_fixture_alias(self,name,person):
        import json,signer as SG
        role=self.m.trust/'roles.json';roles=json.loads(role.read_text());roles[name]='reviewer';role.write_text(json.dumps(roles))
        pub=Path(str(person.key)+'.pub').read_text().split()[:2]
        with (self.m.trust/'allowed_signers').open('a') as f:f.write(f'{name} namespaces="{SG.NS}" {pub[0]} {pub[1]}\n')
        return SG.Signer(person.key,name)
    def test_different_reviewer_name_same_owner_key_refused(self):
        alias=self.enroll_fixture_alias('not-owner-but-same-key',self.people['fixture-owner']);self.review_with(alias)
        with self.assertRaisesRegex(Q.Refused,'distinct independently enrolled reviewer'):Q.build(self.m,self.policy,self.roles)
    def test_normalized_owner_alias_with_distinct_key_refused(self):
        alias=self.enroll_fixture_alias('fixture.owner',self.people['fixture-reviewer']);self.review_with(alias)
        with self.assertRaisesRegex(Q.Refused,'distinct independently enrolled reviewer'):Q.build(self.m,self.policy,self.roles)
    def test_independent_reviewer_can_resolve_after_owner_self_review(self):
        q=self.review_with(self.people['fixture-owner']);self.m.resolve('a-pack','visual-art',q['finding'],self.people['fixture-reviewer'],'separate actual fixture reviewer','disposable metadata only',PAV.RULES)
        self.assertFalse(Q._approved(self.m,self.policy,'design','a-pack',owner=True));self.assertEqual(len(Q.build(self.m,self.policy,self.roles)['inputs']['designs']),2)
    def author_work(self,allowed):
        # Actual production _derive entrypoint and actual recursive approved()
        # guard using this disposable signed metadata manifest. Stand in only
        # for already measured geometry/CEL compilation, which cannot run on
        # these metadata-only fixtures. No media or provider is invoked.
        from types import SimpleNamespace
        from finish import production_cels as PC
        from regress.production_cels import data
        n,*_=data();a=dict(parents=[{k:self.m.d['artifacts'][i][k] for k in ('id','version','fp','sha256')} for i in ('a-pack','b-pack')],guard_parents=[])
        rec={i:(self.m.file(i),v) for i,v in self.m.d['artifacts'].items()};c=SimpleNamespace(id=None,project={})
        with patch.object(PL,'POLICY',self.policy),patch.object(CEL,'derive',return_value=n) as geometry:
            if allowed:
                q=PC._derive(c,self.m,rec,a);geometry.assert_called_once();self.assertFalse(q['provider_authorized']);self.assertFalse(q['art_approved'])
            else:
                with self.assertRaisesRegex(PC.Hold,'current independent source pack review blocked.*distinct independently enrolled reviewer'):PC._derive(c,self.m,rec,a)
                geometry.assert_not_called()
    def test_production_job_stops_self_review_before_geometry(self):
        self.review_with(self.people['fixture-owner']);self.author_work(False)
    def test_production_job_stops_shared_owner_key_before_geometry(self):
        self.review_with(self.enroll_fixture_alias('fixture-shared-owner-key',self.people['fixture-owner']));self.author_work(False)
    def test_production_job_current_independent_review_reaches_geometry(self):
        self.author_work(True)
    def test_wrong_owner_not_laundered_by_mock_machine(self):
        self.make_actor('a',foreign=True);self.make_motion();self.m.source('data-only new exact synthetic source decision',True,self.people['fixture-owner']);self.with_scope()
        with self.assertRaisesRegex(Q.Refused,'owner-signed character sheet'):Q.build(self.m,self.policy,self.roles)
    def test_guard_only_owner_ancestor(self):
        a=self.m.d['artifacts']['a-pack'];self.m.register('a-pack','asset-pack',a['path'],parents=['a-rig','a-cat'],guard_parents=['a-sh'],draft=False);self.with_scope()
        with self.assertRaisesRegex(Q.Refused,'exact direct selected character-sheet'):Q.build(self.m,self.policy,self.roles)
    def test_adopted_pack_state_cannot_be_relabelled(self):
        # Reuse actual canonical actor scope mapping adapter contract, mock
        # only its already approved current review/constraint lineage.
        A=self.m.d['artifacts'];pin=lambda i:CEL.pin(A[i]);identity={a:dict(asset_actor=a,state='ordinary',rig=pin(a+'-rig'),adoption={'id':a+'-adopt'}) for a in ('a','b')}
        for a in ('a','b'):self.put(a+'-adopt','data',dict(asset_pack=pin(a+'-pack')))
        with patch.object(CEL,'actor_scope',return_value=identity):
            self.assertFalse(Q.pack_roster(self.m,self.policy,'movement',self.M,['a-pack','b-pack']));identity['a']['state']='alternate'
            self.assertIn('stable adopted asset/state/rig',str(Q.pack_roster(self.m,self.policy,'movement',self.M,['a-pack','b-pack'])))
if __name__=='__main__':unittest.main(verbosity=2)
