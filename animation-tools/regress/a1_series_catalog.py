"""A1 actual source catalog contracts on two unrelated ORIGINAL data fixtures.
No source artwork/media, network, real keys or provider."""
import copy,hashlib,json,sys,tempfile,unittest,uuid
from pathlib import Path
R=Path(__file__).resolve().parents[1];sys.path[:0]=[str(R),str(R/'regress'),str(R/'studio')]
from series import catalog as C,intake
from plan import planner,story
import keys
from studio import signer as SG
T='2027-01-01T00:00:00Z';LATER='2027-02-01T00:00:00Z';BEFORE='2026-12-01T00:00:00Z'
P1='page001_panel_001';P2='page001_panel_002';SECRET=b'original-only-test-secret'

def digest(b):return hashlib.sha256(b).hexdigest()
def verdict(rows,r):return next(x['verdict'] for x in rows if x['rule']==r)
def reseal_answer(x):x['answer_sha256']=C.sha_obj({k:v for k,v in x.items() if k!='answer_sha256'})

class Fixture:
    def __init__(self,root,series,person,trust):
        self.root=Path(root).resolve();self.root.mkdir();self.c=C.new(series);self.map={};self.manifests=[]
        self.doc=('original test permission '+series).encode();C.permit(self.c,'grant','owner',T,digest(self.doc))
        for n in (1,2):
            M=self.manifest(n);self.manifests.append(M)
            self.map.update(C.from_manifest(self.c,M,'supplier',T,'grant',SECRET))
        self.sig=C.permission_facts(self.c,self.c['permissions'][0]);self.sig.update(signer=person.principal,key_id=person.id,event=uuid.uuid4().hex,time=T)
        signature=dict(self.sig,sig=person.sign(SG.canon(self.sig)))
        self.verify=C.VerifiedPermissions(self.c,{'grant':dict(document=self.doc,signature=signature)},trust)
        if series=='harbor':
            C.add_fact(self.c,'early','boat','material','wood',[C.span(self.c,1,P1,[1,3])])
            C.add_fact(self.c,'future','boat','condition','later-repaired',[C.span(self.c,2,P1,[1,4])])
            C.add_event(self.c,'event1','dock-worker',[C.span(self.c,1,P1,[1,3])],props=['rope'])
            C.add_event(self.c,'event2','dock-worker',[C.span(self.c,1,P2,[1,3])],causes=['event1'])
        else:
            C.add_fact(self.c,'early','actor','color','blue',[C.span(self.c,1,P1,[1,3])])
            C.add_fact(self.c,'future','actor','secret','only-later',[C.span(self.c,2,P1,[1,4])])
            C.add_event(self.c,'event1','actor',[C.span(self.c,1,P1,[1,3])],recipient='helper',props=['cup'])
            C.add_event(self.c,'event2','helper',[C.span(self.c,1,P2,[1,3])],causes=['event1'])
        a=self.file('asset','original reusable asset descriptor '+series)
        token=C.locator(a['path'],SECRET);self.map[token]=a['path']
        C.add_asset(self.c,'asset1','boat' if series=='harbor' else 'actor',a['sha256'],[C.span(self.c,1,P1)],token)
    def file(self,name,text):
        p=self.root/name;p.write_bytes(text.encode());raw=p.read_bytes()
        return dict(path=str(p),sha256=digest(raw),bytes=len(raw))
    def manifest(self,n):
        page=dict(id='page001',**self.file(f'page-{n}',f'original page {self.c["series_id"]} {n}'))
        panels=[]
        for i in (1,2):
            record=self.file(f'panel-{n}-{i}',json.dumps(dict(text=f'original data panel {self.c["series_id"]} {n} {i}')))
            panels.append(dict(id=f'page001_panel_{i:03d}',short=f'001_{i:03d}',page=1,n=i,order=i-1,width=10,height=10,record=record,crop=None,analysis=None))
        M=dict(format=intake.FORMAT,series_id=self.c['series_id'],chapter=n,panels=panels,pages=[page],counts=dict(panels=2,pages=1,analysis_records=0,crops_on_disk=0),artifacts={})
        M['manifest_sha256']=C.sha_obj(M);return M
    def resolver(self):return C.LocalResolver(self.map,[self.root])
    def check(self,c=None,**kw):return C.check(c or self.c,T,resolver=self.resolver(),manifests=self.manifests,verify=self.verify,**kw)
    def asof(self,c=None,n=1,at=T):return C.as_of(c or self.c,n,at,resolver=self.resolver(),verify=self.verify,manifests=self.manifests)
    def verify_asof(self,a,c=None,n=1,at=T):return C.check_as_of(c or self.c,n,at,a,resolver=self.resolver(),verify=self.verify,manifests=self.manifests)
    def downstream(self):return dict(reader_units=[dict(id='u1',panel=P1),dict(id='u2',panel=P2)],beats=[dict(id='b1',units=['u1','u2'])],shots=[dict(id='s1',beats=['b1'])],omitted=[])
    def cov(self,d=None,c=None):return C.coverage(c or self.c,1,d or self.downstream(),T,resolver=self.resolver(),verify=self.verify,manifests=self.manifests)
    def plan(self):
        return dict(events=[dict(id='a1',facts=['event1'],spans=[C.span(self.c,1,P1,[1,3])],actor='actor',recipient='helper',props=['cup'],causes=[]),
                            dict(id='a2',facts=['event2'],spans=[C.span(self.c,1,P2,[1,3])],actor='helper',recipient=None,props=[],causes=['a1'])],bindings={},omitted=[])
    def sem(self,p):return C.semantics(self.c,1,p,T,resolver=self.resolver(),verify=self.verify,manifests=self.manifests)

class Tests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp=tempfile.TemporaryDirectory();cls.root=Path(cls.tmp.name).resolve();cls.trust,cls.people=keys.make(cls.root/'test-keys',{'owner':'owner','reviewer':'reviewer'})
    @classmethod
    def tearDownClass(cls):cls.tmp.cleanup()
    def setUp(self):
        self.tmpcase=tempfile.TemporaryDirectory(dir=self.root);self.f=Fixture(Path(self.tmpcase.name)/'orchard','orchard',self.people['owner'],self.trust)
    def tearDown(self):self.tmpcase.cleanup()
    def test_01_control_catalog_passes_only_with_bytes_and_signed_permission(self):
        rows=self.f.check()
        self.assertEqual(C.verdict(rows),'PASS',rows)
        g=Fixture(Path(self.tmpcase.name)/'harbor','harbor',self.people['owner'],self.trust)
        self.assertEqual(C.verdict(g.check()),'PASS')
        self.assertNotEqual(g.c['catalog_sha256'],self.f.c['catalog_sha256'])
        self.assertIn('dock-worker',json.dumps(g.asof()));self.assertNotIn('helper',json.dumps(g.asof()))
    def test_02_declared_permission_or_unread_bytes_never_pass(self):
        rows=C.check(self.f.c,T,verify=lambda p:'owner',manifests=self.f.manifests)
        self.assertEqual(verdict(rows,'CAT-06'),'NEEDS REVIEW')
        self.assertEqual(verdict(rows,'CAT-05'),'NEEDS REVIEW')
        x=C.as_of(self.f.c,1,T,verify=self.f.verify)
        self.assertEqual(x['facts'],[]);self.assertEqual(x['assets'],[])
    def test_03_edited_catalog_and_raising_check_fail(self):
        c=copy.deepcopy(self.f.c);c['revision']+=1
        self.assertEqual(C.verdict(self.f.check(c)),'FAIL')
        self.assertEqual(C.verdict(C.check(self.f.c,'not-time')),'FAIL')
    def test_04_gaps_in_page_and_panel_numbering(self):
        c=copy.deepcopy(self.f.c);c['chapters'][0]['items'].pop(0);C.seal(c)
        self.assertEqual(verdict(self.f.check(c),'CAT-03'),'FAIL')
    def test_05_reordered_and_duplicate_items_in_catalog(self):
        c=copy.deepcopy(self.f.c);c['chapters'][0]['items'].reverse();C.seal(c)
        self.assertEqual(verdict(self.f.check(c),'CAT-03'),'FAIL')
        c=copy.deepcopy(self.f.c);c['chapters'][0]['items'].append(copy.deepcopy(c['chapters'][0]['items'][0]));C.seal(c)
        self.assertEqual(C.verdict(self.f.check(c)),'FAIL')
        c=copy.deepcopy(self.f.c);c['chapters'][0]['items'][0]['sha256']=c['chapters'][1]['items'][0]['sha256'];C.seal(c)
        self.assertEqual(verdict(self.f.check(c),'CAT-04'),'FAIL')
    def test_06_chapter_out_of_order_and_gap(self):
        c=copy.deepcopy(self.f.c);c['chapters'].reverse();C.seal(c)
        self.assertEqual(verdict(self.f.check(c),'CAT-02'),'FAIL')
        c=C.new('gap');C.chapter(c,2)
        self.assertEqual(verdict(C.check(c,T),'CAT-02'),'NEEDS REVIEW')
    def test_07_swapped_bytes_behind_an_unchanged_id(self):
        p=self.f.manifests[0]['pages'][0]['path'];Path(p).write_text('changed')
        self.assertEqual(verdict(self.f.check(),'CAT-05'),'FAIL')
        a=copy.deepcopy(self.f.c['assets'][0]);Path(self.f.map[a['locator']]).write_text('tampered')
        self.assertFalse(self.f.asof()['assets'])
    def test_08_no_permission_expired_and_revoked_block(self):
        c=copy.deepcopy(self.f.c);C.revoke(c,'grant','owner',T,'original test revocation')
        self.assertFalse(self.f.asof(c)['facts'])
        for p in c['permissions']:p['revoked_at']=None;p['revoked_by']=None;p['revoke_reason']=None;p['expires_at']=LATER
        C.seal(c)
        self.assertEqual(C.authorization(c,1,c['chapters'][0]['items'][0],LATER)['state'],'blocked')
        self.assertEqual(C.authorization(c,1,c['chapters'][0]['items'][0],BEFORE)['state'],'blocked')
    def test_09_private_locator_never_enters_the_catalog(self):
        c=copy.deepcopy(self.f.c);c['facts'][0]['value']='descriptive text /Users/private/path';C.seal(c)
        q=self.f.check(c);self.assertEqual(C.verdict(q),'FAIL');self.assertNotIn('/Users/private/path',json.dumps(q))
        c=copy.deepcopy(self.f.c);c['facts'][0]['value']={'secret /Users/private/path':'text'};C.seal(c)
        self.assertEqual(C.verdict(self.f.check(c)),'FAIL')
        loc=next(iter(self.f.map));p=self.f.root/'link';p.symlink_to(self.f.map[loc]);rr=C.LocalResolver({loc:str(p)},[self.f.root]);self.assertIsNone(rr(loc))
        self.assertIsNone(C.LocalResolver({loc:'/etc/passwd'},[self.f.root])(loc))
    def test_10_as_of_gives_only_what_is_established_by_then(self):
        a=self.f.asof();self.assertNotIn('only-later',json.dumps(a));self.assertEqual(C.verdict(self.f.verify_asof(a)),'PASS')
        c=copy.deepcopy(self.f.c);C.add_fact(c,'mixed','actor','mixed','future-secret',[C.span(c,1,P1),C.span(c,2,P1)])
        self.assertNotIn('future-secret',json.dumps(self.f.asof(c)))
        for field in ('assets','facts'):
            b=copy.deepcopy(a);b[field].pop();reseal_answer(b);self.assertEqual(C.verdict(self.f.verify_asof(b)),'FAIL')
        b=copy.deepcopy(a);next(x for x in b['facts'] if x['id']=='event2')['causes']=[];reseal_answer(b)
        self.assertEqual(C.verdict(self.f.verify_asof(b)),'FAIL')
        b=copy.deepcopy(a);b['at']=LATER;reseal_answer(b);self.assertEqual(C.verdict(self.f.verify_asof(b)),'FAIL')
    def test_11_fact_without_span_is_refused(self):
        with self.assertRaises(ValueError):C.add_fact(self.f.c,'none','actor','field','value',[])
        c=copy.deepcopy(self.f.c);c['facts'][0]['spans'][0]['sha256']='0'*64;C.seal(c)
        self.assertEqual(C.verdict(self.f.check(c)),'FAIL')
    def test_12_conflicting_facts_are_surfaced_never_resolved(self):
        c=copy.deepcopy(self.f.c);C.add_fact(c,'conflict','actor','color','red',[C.span(c,1,P2)])
        a=self.f.asof(c);self.assertEqual(len(a['conflicts']),1)
        a['conflicts'][0]['facts'].pop();reseal_answer(a)
        self.assertEqual(C.verdict(self.f.verify_asof(a,c)),'FAIL')
    def test_13_coverage_control_with_a_recorded_omission(self):
        a=self.f.cov();self.assertEqual(a['verdict'],'PASS',a);self.assertEqual(a['counts']['covered'],2)
        d=self.f.downstream();d['beats'][0]['units']=['u1'];d['omitted']=[dict(kind='unit',id='u2',reason='original fixture omission',by='reviewer')]
        a=self.f.cov(d);self.assertEqual(a['counts']['omitted'],1);self.assertEqual(a['verdict'],'NEEDS REVIEW')
    def test_14_dropped_panel_unit_or_beat_is_missing(self):
        d=self.f.downstream();d['beats'][0]['units'].pop();a=self.f.cov(d);self.assertEqual(a['counts']['MISSING'],1);self.assertEqual(a['verdict'],'FAIL')
    def test_15_omission_needs_reason_and_decider(self):
        d=self.f.downstream();d['beats'][0]['units'].pop();d['omitted']=[dict(kind='unit',id='u2',reason='no',by='')]
        self.assertEqual(self.f.cov(d)['verdict'],'FAIL')
    def test_16_unknown_duplicate_and_reordered_use(self):
        for vals in (['u1','u9'],['u1','u1','u2'],['u2','u1']):
            d=self.f.downstream();d['beats'][0]['units']=vals;self.assertEqual(self.f.cov(d)['verdict'],'FAIL')
    def test_17_unauthorized_panel_used_or_left_idle(self):
        c=copy.deepcopy(self.f.c);c['chapters'][0]['items'][1]['provenance']['permission']=None;C.seal(c)
        self.assertEqual(self.f.cov(c=c)['verdict'],'FAIL')
    def test_18_semantics_control(self):
        self.assertEqual(C.verdict(self.f.sem(self.f.plan())),'PASS')
    def test_19_dropped_actor_recipient_prop_cause_event(self):
        for field,val in [('actor','other'),('recipient','other'),('props',[]),('spans',[])]:
            p=self.f.plan();p['events'][0][field]=val
            self.assertEqual(C.verdict(self.f.sem(p)),'FAIL',(field,self.f.sem(p)))
        p=self.f.plan();p['events'][1]['causes']=[]
        self.assertEqual(C.verdict(self.f.sem(p)),'FAIL')
    def test_20_plan_cites_a_future_fact(self):
        p=self.f.plan();p['events'][0]['facts'].append('future')
        self.assertEqual(C.verdict(self.f.sem(p)),'FAIL')
    def test_21_intake_manifest_and_registry_agree_or_block(self):
        c=self.f.c;reg=dict(series_id=c['series_id'],chapters={str(m['chapter']):dict(manifest_sha256=m['manifest_sha256'],panels={p['id']:dict(crop=None,record=p['record']['sha256']) for p in m['panels']}) for m in self.f.manifests})
        self.assertEqual(C.verdict(self.f.check(registry=reg)),'PASS')
        reg['chapters']['1']['manifest_sha256']='f'*64
        self.assertEqual(verdict(self.f.check(registry=reg),'CAT-05'),'FAIL')
    def test_23_late_supply_and_unreviewed_never_read(self):
        c=copy.deepcopy(self.f.c);c['chapters'][0]['items'][1]['provenance']['supplied_at']=LATER;C.seal(c)
        called=[]
        def read(token):called.append(token);return self.f.resolver()(token)
        a=C.as_of(c,1,T,resolver=read,verify=self.f.verify,manifests=self.f.manifests)
        self.assertNotIn(c['chapters'][0]['items'][1]['locator'],called)
        self.assertNotIn('event1',json.dumps(a))
    def test_24_independent_inventory_required_and_no_design_forgery(self):
        a=C.as_of(self.f.c,1,T,resolver=self.f.resolver(),verify=self.f.verify)
        self.assertFalse(a['facts']);self.assertFalse(a['assets'])
        a=self.f.asof();a['designs']=[dict(id='future-design')];reseal_answer(a)
        self.assertEqual(C.verdict(self.f.verify_asof(a)),'FAIL')
        m=copy.deepcopy(self.f.manifests);m[0]['panels'].pop();m[0]['counts']['panels']=1;m[0]['manifest_sha256']=C.sha_obj({k:v for k,v in m[0].items() if k!='manifest_sha256'})
        with self.assertRaises(ValueError):C.as_of(self.f.c,1,T,resolver=self.f.resolver(),verify=self.f.verify,manifests=m)
    def test_22_real_planner_plan_through_the_adapters(self):
        src=story.text_source('A clerk opens a box. The clerk closes the box.');p=planner.make(src,seconds=5)
        # Reader-map text offsets alone never masquerade as raw-panel offsets.
        m=[dict(unit=u['id'],panel=P1 if i==0 else P2,at=u['at']) for i,u in enumerate(src['units'])]
        x=C.plan_events(p,m);self.assertFalse(any(e['spans'] for e in x['events']))
        for u in m:u['catalog_span']=C.span(self.f.c,1,u['panel'],[0,40])
        x=C.plan_events(p,m);self.assertTrue(any(e['spans'] for e in x['events']))
        self.assertEqual(C.verdict(self.f.sem(x)),'FAIL') # unrelated source events cannot be satisfied by a planner's box action

if __name__=='__main__':unittest.main()
