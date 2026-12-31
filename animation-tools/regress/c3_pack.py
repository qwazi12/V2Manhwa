"""Synthetic C3 tests only. Disposable test keys; no real artwork or approvals."""
import copy,json,sys,tempfile,unittest,shutil
from pathlib import Path
import cv2,numpy as np
R=Path(__file__).resolve().parents[1];sys.path[:0]=[str(R),str(R/'character'),str(R/'regress')]
from assets import pack as P
import common as CM, fixture as X, keys, skeleton as SK, sheet as SH

def sign_catalog(c,person):
    # A fresh synthetic decision gets a fresh event. Identical decisions replay.
    facts=P.approval_facts(c)
    event='TEST-catalog-'+P.digest([facts,person.id])
    return CM.signed(facts,person,'2000-01-01T00:00:00Z',event)


def settle_sheet(path,owner):
    # fixture.settle normally reuses a single event across all variants.
    X.settle(path)
    sheet=P.read_json(path)
    event='TEST-sheet-'+P.digest(SH.approval_facts(sheet))
    path.write_bytes(P.canon(SH.sign(sheet,owner,'2000-01-01T00:00:00Z',event)))


class Tests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp=tempfile.TemporaryDirectory();cls.root=Path(cls.tmp.name)
        cls.trust,cls.people=keys.make(cls.root/'TEST-keys',{'owner':'owner','reviewer':'reviewer','unregistered':None})
        cls.base=cls.root/'TEST-project'
        cls.sheet_path=X.write_sheet(cls.base,'tall',cls.people['owner'])
        cls.sheet=P.read_json(cls.sheet_path);cls.skeleton_path=cls.base/'skeleton.json'
        SK.save(SK.build(cls.sheet,CM.sha_file(cls.sheet_path)),cls.skeleton_path)
        cls.skeleton=P.read_json(cls.skeleton_path);cls.catalog_path=cls.base/'catalog.json'
        d=P.read_json(cls.base/'set.json');src={'id':'design:'+d['assets'][0]['id'],'sha256':d['assets'][0]['sha256']}
        cls.n=0
        def art():
            n=cls.n;cls.n+=1
            im=np.zeros((16,20,4),np.uint8);im[2:14,3:14]=(n+5, 70, 130,255);im[3:8,4:6]=(50, n+10,100,255)
            path=cls.base/f'test-piece-{n}.png';cv2.imwrite(str(path),im)
            return dict(file=path.name,sha256=CM.sha_file(path),size=[20,16],sources=[src],reason='synthetic fixture only')
        sk=cls.skeleton;s=cls.sheet
        cls.catalog=dict(format=P.CATALOG,id='test-actor-catalog',version=1,actor=s['character'],
                         sheet_sha256=CM.sha_file(cls.sheet_path),skeleton_sha256=CM.sha_file(cls.skeleton_path),
                         materials={p:P.material(p,s) for p in s['palette']['neutral']},
                         body=[dict(actor=s['character'],part=p,side=P.side_of(p),socket=q['frame'],geometry=q,material=P.palette_name(p),art=art()) for p,q in sk['parts'].items()],
                         feet=[dict(side=side,view=v,part=side+'foot',socket=side+'ankle',art=art()) for side in 'LR' for v in ('sole','profile')],
                         states=[dict(id='neutral',costume=[dict(**t,material=t['name'],art=art()) for t in s['costume']],
                                      hair=dict(status='absent',anchor='head',material=None,art=None,sources=[src],reason='synthetic bald fixture'))],
                         props=[],active_state='neutral',approval=None)
        cls.write_catalog(cls.catalog)
        cls.baseline=cls.derive()
        print('signed synthetic control: canonical body parts',len(cls.baseline['body']))
    @classmethod
    def tearDownClass(cls):cls.tmp.cleanup()
    @classmethod
    def write_catalog(cls,c,sign=True,person='owner'):
        q=copy.deepcopy(c)
        if sign:q['approval']=sign_catalog(q,cls.people[person])
        cls.catalog_path.write_bytes(P.canon(q))
    @classmethod
    def derive(cls,trust=None):
        return P.derive(cls.base,cls.sheet_path,cls.skeleton_path,cls.catalog_path,panels_dir=cls.base/'panels',trust=trust or cls.trust)
    def tearDown(self):self.write_catalog(self.catalog)
    def fault(self,mutation,why,sign=True,person='owner'):
        c=copy.deepcopy(self.catalog);mutation(c);self.write_catalog(c,sign,person)
        with self.assertRaisesRegex(P.PackError,why):self.derive()
    def test_positive_automatic_repeat_no_pack_signature(self):
        self.write_catalog(self.catalog);a=self.derive();b=self.derive()
        self.assertEqual(P.canon(a),P.canon(b));self.assertNotIn('approval',a);self.assertEqual(a['status'],'NEEDS REVIEW');self.assertFalse(a['production_eligible'])
        self.assertEqual({x['part'] for x in a['body']},set(self.skeleton['parts']))
        self.assertEqual(len(a['source_views']['hands']),4);self.assertEqual(len(a['feet']),4)
        self.assertEqual(set(a['source_views']['turnarounds']),{'front','back','side','threequarter'})
        p=self.base/'pack.json';p.write_bytes(P.canon(a));self.assertEqual(a,P.verify(p,self.base,panels_dir=self.base/'panels',trust=self.trust))
        a['actor']='wrong';p.write_bytes(P.canon(a))
        with self.assertRaisesRegex(P.PackError,'not exact'):P.verify(p,self.base,panels_dir=self.base/'panels',trust=self.trust)
    def test_current_c2_adapter_pins_and_measured_source_details(self):
        P.compat();r=self.derive()
        self.assertEqual(r['sheet_rule_version'],'sht-2');self.assertEqual(r['skeleton_rule_version'],'skl-2')
        self.assertEqual(r['schema_pins'],P.PIN)
        self.assertEqual(r['measured_dimensions']['widths'],self.sheet['widths'])
        self.assertEqual(r['measured_dimensions']['uneven'],self.sheet['uneven'])
        self.assertTrue(all(set(SH.HAND_MARKS)<=set(x['landmarks']) and len(x['size'])==2 for x in r['source_views']['hands']))
        self.assertTrue(any(x['name']=='separate-toes' and x['state']=='absent' for x in r['anatomy_coverage']['not_modelled']))
        self.assertTrue(any(x['name']=='hair' and x['state']=='absent' for x in r['anatomy_coverage']['not_modelled']))
        self.assertIn('finger',r['anatomy_coverage']['modelled'])
        self.assertFalse(r['production_eligible']);self.assertIn('manifest',r['manifest_binding'])
        old=P.PIN['sheet.py']
        try:
            P.PIN['sheet.py']='0'*64
            with self.assertRaisesRegex(P.PackError,'unsupported character schema'):self.derive()
        finally:P.PIN['sheet.py']=old
    def test_current_c2_owner_signed_but_bad_dimensions_or_fingers(self):
        old=self.sheet_path.read_bytes()
        for mutate in (lambda s:s['widths'].update(forearm=s['widths']['forearm']*1.35),
                       lambda s:s['hands'][0]['landmarks'].pop('middle4'),
                       lambda s:s.pop('uneven')):
            s=P.read_json(self.sheet_path);mutate(s)
            try:
                self.sheet_path.write_bytes(P.canon(SH.sign(s,self.people['owner'],'2000-01-01T00:00:00Z','TEST-bad-sheet-'+P.digest(s))))
                with self.assertRaisesRegex(P.PackError,'not currently approved'):self.derive()
            finally:self.sheet_path.write_bytes(old)
    def test_catalog_signature_bound_to_current_checker_rules(self):
        c=P.read_json(self.catalog_path)
        facts=P.approval_facts(c);facts['checker_version']='c3-pack-3'
        c['approval']=CM.signed(facts,self.people['owner'],'2000-01-01T00:00:00Z','TEST-old-rule-approval')
        self.write_catalog(c,False)
        with self.assertRaisesRegex(P.PackError,'approval stale'):self.derive()
    def catalog_binding(self,c):
        return dict(action='approve-actor-asset-catalog',id=c['id'],version=c['version'],actor=c['actor'],
                    catalog_digest=P.digest({k:v for k,v in c.items() if k!='approval'}),
                    sheet_sha256=CM.sha_file(self.sheet_path),skeleton_sha256=CM.sha_file(self.skeleton_path),
                    adapter=P.VERSION,sheet_rule_version=SH.VERSION,skeleton_rule_version=SK.VERSION,
                    schema_pins=dict(P.PIN))

    def test_current_signer_form_and_manifest_boundary(self):
        c=P.read_json(self.catalog_path);a=c['approval']
        self.assertEqual(set(a),set(CM.SG.FORM)|{'sig'})
        self.assertEqual(a['artifact'],c['id'])
        self.assertEqual(a['entity'],c['actor'])
        self.assertEqual(a['fingerprint'],P.digest({k:v for k,v in c.items() if k!='approval'}))
        self.assertEqual(a['evidence'],P.digest(self.catalog_binding(c)))
        pack=self.derive()
        self.assertEqual(pack['schema_adapter'],a['checker_version'])
        self.assertEqual(pack['status'],'NEEDS REVIEW')
        self.assertFalse(pack['production_eligible'])
        self.assertTrue(pack['manifest_binding'].startswith('PENDING'))
        self.assertNotIn('approval',pack)

    def test_signed_wrong_catalog_scope_and_evidence(self):
        for key,value in [('entity','another'),('artifact','foreign'),('decision','rejected'),
                          ('version',True),('units',['body']),('project','foreign-project'),
                          ('fingerprint','0'*64),('gate','production')]:
            c=copy.deepcopy(self.catalog);facts=P.approval_facts(c);facts[key]=value
            c['approval']=CM.signed(facts,self.people['owner'],'2000-01-01T00:00:00Z','TEST-wrong-'+key)
            self.write_catalog(c,False)
            with self.subTest(key=key),self.assertRaisesRegex(P.PackError,'approval stale'):self.derive()
        for key in self.catalog_binding(self.catalog):
            c=copy.deepcopy(self.catalog);facts=P.approval_facts(c)
            stale=self.catalog_binding(c);stale[key]='stale'
            facts['evidence']=P.digest(stale)
            c['approval']=CM.signed(facts,self.people['owner'],'2000-01-01T00:00:00Z','TEST-evidence-'+key)
            self.write_catalog(c,False)
            with self.subTest(evidence=key),self.assertRaisesRegex(P.PackError,'approval stale'):self.derive()

    def test_legacy_catalog_form_with_disposable_signature_rejected(self):
        c=copy.deepcopy(self.catalog);person=self.people['owner']
        legacy=self.catalog_binding(c)
        legacy.update(adapter='c3-pack-3',ns=CM.SG.NS,signer=person.principal,key_id=person.id,
                      at='2000-01-01T00:00:00Z',event='TEST-legacy-catalog')
        c['approval']=dict(legacy,sig=person.sign(CM.SG.canon(legacy)))
        self.write_catalog(c,False)
        with self.assertRaisesRegex(P.PackError,'unknown fields'):self.derive()

    def test_signed_wrong_sheet_scope_and_legacy_envelope(self):
        old=self.sheet_path.read_bytes()
        try:
            for key,value in [('artifact','other'),('unit','catalog'),('units',['other']),
                              ('version',True),('evidence',{}),('shot','foreign')]:
                sheet=copy.deepcopy(self.sheet);facts=SH.approval_facts(sheet);facts[key]=value
                sheet['approval']=CM.signed(facts,self.people['owner'],'2000-01-01T00:00:00Z','TEST-sheet-wrong-'+key)
                self.sheet_path.write_bytes(P.canon(sheet))
                with self.subTest(key=key),self.assertRaisesRegex(P.PackError,'incorrectly scoped'):self.derive()
        finally:self.sheet_path.write_bytes(old)
        c=P.read_json(self.catalog_path);a=c['approval'];a['at']=a.pop('time')
        self.write_catalog(c,False)
        with self.assertRaisesRegex(P.PackError,'unknown fields'):self.derive()

    def test_reused_event_cannot_authorize_changed_catalog_or_cross_action(self):
        c=P.read_json(self.catalog_path);original=self.derive()
        for event in (c['approval']['event'],self.sheet['approval']['event']):
            revised=copy.deepcopy(c);revised['version']+=1
            revised['approval']=CM.signed(P.approval_facts(revised),self.people['owner'],'2000-01-01T00:00:00Z',event)
            self.write_catalog(revised,False)
            with self.assertRaisesRegex(P.PackError,'replay'):self.derive()
        self.write_catalog(revised)
        self.assertEqual(self.derive()['catalog']['version'],revised['version'])
        self.write_catalog(c,False)
        self.assertEqual(self.derive(),original)

    def test_foreign_signature_and_unregistered_sigil(self):
        c=P.read_json(self.catalog_path);other=copy.deepcopy(c);other['id']='other'
        c['approval']['sig']=sign_catalog(other,self.people['owner'])['sig']
        self.write_catalog(c,False)
        with self.assertRaisesRegex(P.PackError,'owner approval invalid'):self.derive()
        self.fault(lambda q:q.update(sigil='unregistered'),'unknown fields')

    def test_c2_sht10_reviews_are_independent_current_and_scoped(self):
        # SHT-10 unmeasurable dimensions follow the exact C2 synthetic fixture:
        # cloth obscures the shin gap; existing picture hash and model parents
        # are rebound under a disposable owner's key. No real approval.
        import provenance as PV
        with tempfile.TemporaryDirectory(dir=self.root) as tmp:
            b=Path(tmp)/'review-project';shutil.copytree(self.base,b);sp=b/'sheet.json';kp=b/'skeleton.json';cp=b/'catalog.json';dp=b/'set.json'
            d=P.read_json(dp);s=P.read_json(sp);img=cv2.imread(str(b/'front.png'));lm=s['views']['front']['landmarks']
            a,z=(np.array(lm[k],int) for k in ('Lknee','Rankle'));img[a[1]:z[1],z[0]:a[0]]=(90,90,90);cv2.imwrite(str(b/'front.png'),img)
            for q in d['assets']:q['sha256']=CM.sha_file(b/q['file'])
            d['approval']=dict(assets=[dict(asset=q['id'],sha256=q['sha256']) for q in d['assets']],set_sha256=PV.digest(d),by='synthetic test only')
            dp.write_bytes(P.canon(d));m=P.read_json(b/'model.json')
            for q in m['parents']:q['sha256']=next(v['sha256'] for v in d['assets'] if v['id']==q['asset'])
            (b/'model.json').write_bytes(P.canon(m));settle_sheet(sp,self.people['owner']);s=P.read_json(sp);SK.save(SK.build(s,CM.sha_file(sp)),kp)
            c=copy.deepcopy(self.catalog);c.update(sheet_sha256=CM.sha_file(sp),skeleton_sha256=CM.sha_file(kp))
            # Every component fixture cites the previous front source; refresh
            # provenance explicitly to the changed source record under test.
            new_front=next(q['sha256'] for q in d['assets'] if q['id']=='front')
            def refresh(x):
                if isinstance(x,dict):
                    if x.get('id')=='design:front':x['sha256']=new_front
                    for v in x.values():refresh(v)
                elif isinstance(x,list):
                    for v in x:refresh(v)
            refresh(c);c['approval']=sign_catalog(c,self.people['owner']);cp.write_bytes(P.canon(c))
            F,state=SH.state(sp,b/'panels',self.trust)
            open_=[f for f in F if f['verdict']=='NEEDS REVIEW']
            self.assertEqual(state,'draft');self.assertEqual({f['rule'] for f in open_},{'SHT-10'})
            def derive(**kw):return P.derive(b,sp,kp,cp,panels_dir=b/'panels',trust=self.trust,**kw)
            with self.assertRaisesRegex(P.PackError,'not currently approved'):derive()
            rp=b/'review-records.json'
            rev=[CM.signed(CM.review_facts(f),self.people['reviewer'],'2000-01-01T00:00:00Z','TEST-sht10-'+str(n)) for n,f in enumerate(open_)]
            rp.write_bytes(P.canon(rev));ref=CM.sha_file(rp)
            with self.assertRaisesRegex(P.PackError,'independent SHA'):derive(reviews_path=rp)
            with self.assertRaisesRegex(P.PackError,'stale SHT-10 review bytes'):derive(reviews_path=rp,reviews_sha256='0'*64)
            pack=derive(reviews_path=rp,reviews_sha256=ref);self.assertEqual(pack['sheet_reviews']['sha256'],ref);self.assertFalse(pack['production_eligible'])
            path=b/'review-pack.json';path.write_bytes(P.canon(pack))
            self.assertEqual(pack,P.verify(path,b,panels_dir=b/'panels',trust=self.trust,reviews_path=rp,reviews_sha256=ref))
            with self.assertRaisesRegex(P.PackError,'not currently approved'):P.verify(path,b,panels_dir=b/'panels',trust=self.trust)
            # Correctly signed review of wrong rule cannot grant approval.
            bad=copy.deepcopy(CM.review_facts(open_[0]));bad['rule']='SHT-09'
            rp.write_bytes(P.canon([CM.signed(bad,self.people['reviewer'],'2000-01-01T00:00:00Z','TEST-wrong-rule')]))
            with self.assertRaisesRegex(P.PackError,'only scoped SHT-10'):derive(reviews_path=rp,reviews_sha256=CM.sha_file(rp))
            # A genuine reviewer signature for another scope is still inapplicable.
            for key,value in [('version',True),('unit','wrong'),('units',[]),('shot','unrelated'),
                              ('fingerprint','0'*64),('decision','FAIL')]:
                bad=CM.review_facts(open_[0]);bad[key]=value
                changed=CM.signed(bad,self.people['reviewer'],'2000-01-01T00:00:00Z','TEST-size-wrong-'+key)
                rp.write_bytes(P.canon([changed]+rev[1:]))
                with self.subTest(key=key),self.assertRaisesRegex(P.PackError,'review is stale'):
                    derive(reviews_path=rp,reviews_sha256=CM.sha_file(rp))
            rp.write_bytes(P.canon(rev+[rev[0]]))
            with self.assertRaisesRegex(P.PackError,'reused'):derive(reviews_path=rp,reviews_sha256=CM.sha_file(rp))
            # Same old valid signature attached to a new exact sheet is stale.
            rp.write_bytes(P.canon(rev));s=P.read_json(sp);s['version']+=1;sp.write_bytes(P.canon(SH.sign(s,self.people['owner'],'2000-01-01T00:00:00Z','TEST-revised-sheet')))
            with self.assertRaisesRegex(P.PackError,'review is stale'):derive(reviews_path=rp,reviews_sha256=ref)
    def test_wrong_actor(self):self.fault(lambda c:c['body'][0].update(actor='wrong'),'wrong actor/side/socket')
    def test_wrong_side(self):self.fault(lambda c:c['body'][0].update(side='R'),'wrong actor/side/socket')
    def test_wrong_socket(self):self.fault(lambda c:c['body'][0].update(socket='Lwrist'),'wrong actor/side/socket')
    def test_geometry_wrong(self):self.fault(lambda c:c['body'][0]['geometry'].update(radius=9),'local geometry')
    def test_wrong_sheet_or_skeleton_version_hash(self):
        for k in ('sheet_sha256','skeleton_sha256'):self.fault(lambda c:c.update({k:'0'*64}),'stale sheet/skeleton')
    def test_missing_part(self):self.fault(lambda c:c['body'].pop(),'missing canonical body')
    def test_extra_or_misrepresented_part(self):self.fault(lambda c:c['body'][0].update(part='third-arm'),'unregistered or duplicate')
    def test_duplicate_part(self):self.fault(lambda c:c['body'].append(copy.deepcopy(c['body'][0])),'unregistered or duplicate')
    def test_occlusion_no_excuse(self):self.fault(lambda c:c['body'][0].update(occluded=True),'missing or unknown')
    def test_missing_feet_view(self):self.fault(lambda c:c['feet'].pop(),'missing independent foot')
    def test_duplicate_or_mirrored_art(self):
        self.fault(lambda c:c['body'][1].update(art=copy.deepcopy(c['body'][0]['art'])),'copied or exactly mirrored')
        c=copy.deepcopy(self.catalog);a=c['body'][0]['art'];p=self.base/'TEST-mirror.png';cv2.imwrite(str(p),cv2.imread(str(self.base/a['file']),cv2.IMREAD_UNCHANGED)[:,::-1])
        self.fault(lambda c:c['body'][1]['art'].update(file=p.name,sha256=CM.sha_file(p)),'copied or exactly mirrored')
    def test_same_logical_costume_reuse_across_states_allowed(self):
        c=copy.deepcopy(self.catalog)
        second=copy.deepcopy(c['states'][0]);second['id']='second';c['states'].append(second)
        self.write_catalog(c)
        r=self.derive();self.assertEqual(len(r['states']),2);self.assertFalse(r['production_eligible'])
    def test_cross_state_unrelated_costume_hair_alias_refused(self):
        c=copy.deepcopy(self.catalog);second=copy.deepcopy(c['states'][0]);second['id']='second'
        shared=copy.deepcopy(second['costume'][0]['art'])
        second['hair'].update(status='present',material='head',art=shared)
        c['states'].append(second);self.write_catalog(c)
        with self.assertRaisesRegex(P.PackError,'copied or exactly mirrored'):self.derive()
    def test_near_empty_and_invisible_alpha_refused_tiny_sprite_explicit(self):
        for alpha,pixels in ((1,20),(255,1)):
            im=np.zeros((16,20,4),np.uint8);im.reshape(-1,4)[:pixels]=[50,100,120,alpha]
            path=self.base/f'TEST-near-empty-{alpha}.png';cv2.imwrite(str(path),im)
            self.fault(lambda c:c['body'][0]['art'].update(file=path.name,sha256=CM.sha_file(path)),'invisible or near-empty')
        im=np.zeros((2,2,4),np.uint8);im[0,0]=[10,50,100,255]
        path=self.base/'TEST-tiny-sprite.png';cv2.imwrite(str(path),im)
        c=copy.deepcopy(self.catalog);c['body'][0]['art'].update(file=path.name,sha256=CM.sha_file(path),size=[2,2]);self.write_catalog(c)
        self.assertFalse(self.derive()['production_eligible'])
    def test_source_roles_reject_unrelated_or_wrong_side_hand(self):
        h=next(a for a in self.sheet['hands'] if a['side']=='R')
        ref=dict(id='hand:'+h['id'],sha256=h['sha256'])
        def change(c,part):
            next(b for b in c['body'] if b['part']==part)['art']['sources']=[ref]
        self.fault(lambda c:change(c,'head'),'unrelated or opposite-side hand')
        self.fault(lambda c:change(c,'Lhand'),'unrelated or opposite-side hand')
        c=copy.deepcopy(self.catalog);change(c,'Rhand');self.write_catalog(c)
        self.assertFalse(self.derive()['production_eligible'])
    def test_signed_art_swap_requires_independent_visual_review(self):
        c=copy.deepcopy(self.catalog)
        L=next(f for f in c['feet'] if f['side']=='L' and f['view']=='profile')
        R=next(f for f in c['feet'] if f['side']=='R' and f['view']=='profile')
        L['art'],R['art']=R['art'],L['art'];self.write_catalog(c)
        # A signed semantic relabel is not independently observable by an identity
        # checker. Never describe this structural result as correct anatomy.
        x=self.derive();self.assertEqual(x['status'],'NEEDS REVIEW');self.assertFalse(x['production_eligible'])
    def test_modified_art_bytes(self):
        p=self.base/self.catalog['body'][0]['art']['file'];old=p.read_bytes()
        try:
            p.write_bytes(old+b'bad')
            with self.assertRaisesRegex(P.PackError,'changed bytes'):self.derive()
        finally:p.write_bytes(old)
    def test_path_escape(self):self.fault(lambda c:c['body'][0]['art'].update(file='../other.png'),'unsafe relative path')
    def test_unregistered_source(self):self.fault(lambda c:c['body'][0]['art']['sources'][0].update(id='design:made-up'),'unregistered')
    def test_source_hash_wrong(self):self.fault(lambda c:c['body'][0]['art']['sources'][0].update(sha256='0'*64),'source hash mismatch')
    def test_material_bad(self):self.fault(lambda c:c['materials']['head']['rgb_by_light'].update(neutral=[255,255,255]),'materials/palette differ')
    def test_state_bad(self):self.fault(lambda c:c.update(active_state='missing'),'active state not declared')
    def test_costume_missing(self):self.fault(lambda c:c['states'][0]['costume'].clear(),'state omits signed costume')
    def test_hair_bad(self):self.fault(lambda c:c['states'][0]['hair'].update(anchor='Lfoot'),'hair attachment')
    def test_undeclared_prop(self):
        p=dict(id='unregistered',owner=self.sheet['character'],side='L',socket='Lwrist',grip_patch='Lpalm',hand_grip_point=[0.,0.,0.],prop_grip_point=[0.,0.,0.],source={},art={})
        self.fault(lambda c:c['props'].append(p),'unregistered/duplicate prop')
    def test_approved_prop_fixture_and_wrong_owner_grip(self):
        # Separate signed synthetic project, with a source prop explicitly approved.
        import provenance as PV
        with tempfile.TemporaryDirectory(dir=self.root) as tmp:
            b=Path(tmp)/'prop-project';shutil.copytree(self.base,b)
            sp=b/'sheet.json';kp=b/'skeleton.json';cp=b/'catalog.json';dp=b/'set.json'
            d=P.read_json(dp);s=P.read_json(sp)
            img=np.zeros((24,28,4),np.uint8);img[8:21,4:16]=(200,45,90,255)
            srcfile=b/'source-prop.png';cv2.imwrite(str(srcfile),img)
            row=dict(id='lantern-test',role='prop:lantern-test',file=srcfile.name,sha256=CM.sha_file(srcfile),size=[28,24],sources=d['assets'][0]['sources'],attaches=dict(subject=s['character'],joint='Lhand'))
            d['assets'].append(row);d['approval']=dict(assets=[dict(asset=x['id'],sha256=x['sha256']) for x in d['assets']],set_sha256=PV.digest(d),by='synthetic test only')
            dp.write_bytes(P.canon(d));settle_sheet(sp,self.people['owner']);s=P.read_json(sp);SK.save(SK.build(s,CM.sha_file(sp)),kp);k=P.read_json(kp)
            artfile=b/'prop-layer.png';img[1:6,4:8]=(19,22,34,255);cv2.imwrite(str(artfile),img)
            ref=dict(id='design:'+row['id'],sha256=row['sha256'])
            c=copy.deepcopy(self.catalog);c.update(sheet_sha256=CM.sha_file(sp),skeleton_sha256=CM.sha_file(kp),props=[
                dict(id='lantern-test',owner=s['character'],side='L',socket='Lwrist',grip_patch='Lpalm',hand_grip_point=k['patches']['Lpalm']['center'],prop_grip_point=[0.0,0.0,0.0],source=ref,
                     art=dict(file=artfile.name,sha256=CM.sha_file(artfile),size=[28,24],sources=[ref],reason='synthetic separate prop layer'))])
            def run(c):
                c=copy.deepcopy(c);c['approval']=sign_catalog(c,self.people['owner']);cp.write_bytes(P.canon(c))
                return P.derive(b,sp,kp,cp,panels_dir=b/'panels',trust=self.trust)
            self.assertEqual(run(c)['props'][0]['grip_patch'],'Lpalm')
            # Active costume aliases prop artwork: all metadata/source refs valid
            # and owner re-signs, but unrelated identities cannot share pixels.
            collision=copy.deepcopy(c);own=collision['states'][0]['costume'][0]['art']
            replacement=copy.deepcopy(own);replacement['sources']=[ref]
            collision['props'][0]['art']=replacement
            with self.assertRaisesRegex(P.PackError,'copied or exactly mirrored'):run(collision)
            # Also reject nonactive-state alias; active-state-only checks miss it.
            collision=copy.deepcopy(c);second=copy.deepcopy(collision['states'][0]);second['id']='other'
            replacement=copy.deepcopy(collision['props'][0]['art']);replacement['sources']=second['costume'][0]['art']['sources']
            second['costume'][0]['art']=replacement;collision['states'].append(second)
            with self.assertRaisesRegex(P.PackError,'copied or exactly mirrored'):run(collision)
            for mutate,why in [(lambda p:p.update(owner='other'),'wrong owner'),(lambda p:p.update(grip_patch='Rpalm'),'wrong socket/grip patch'),
                               (lambda p:p.update(hand_grip_point=[9,9,9]),'not canonical local palm')]:
                z=copy.deepcopy(c);mutate(z['props'][0])
                with self.assertRaisesRegex(P.PackError,why):run(z)
            z=copy.deepcopy(c);z['props']=[]
            with self.assertRaisesRegex(P.PackError,'missing registered prop'):run(z)

    def test_unsigned_approval(self):self.fault(lambda c:c.update(approval=None),'missing or unknown',sign=False)
    def test_stale_signature(self):
        c=P.read_json(self.catalog_path);c['version']+=1;self.write_catalog(c,False)
        with self.assertRaisesRegex(P.PackError,'approval stale'):self.derive()
    def test_reviewer_and_unregistered_approval(self):
        for person in ('reviewer','unregistered'):
            self.fault(lambda c:None,'owner approval invalid',person=person)
    def test_forged_signature(self):
        c=P.read_json(self.catalog_path);c['approval']['sig']='forged';self.write_catalog(c,False)
        with self.assertRaisesRegex(P.PackError,'owner approval invalid'):self.derive()
    def test_sheet_modified_or_approval_missing(self):
        p=self.sheet_path;old=p.read_bytes();s=P.read_json(p);s.pop('approval')
        try:
            p.write_bytes(P.canon(s))
            with self.assertRaisesRegex(P.PackError,'not currently approved'):self.derive()
        finally:p.write_bytes(old)
    def test_changed_design_source_bytes(self):
        d=P.read_json(self.base/'set.json');p=self.base/d['assets'][0]['file'];old=p.read_bytes()
        try:
            p.write_bytes(old+b'bad')
            with self.assertRaisesRegex(P.PackError,'not currently approved'):self.derive()
        finally:p.write_bytes(old)
    def test_changed_skeleton_even_with_same_sheet(self):
        p=self.skeleton_path;old=p.read_bytes();k=P.read_json(p);k['parts']['head']['radius']*=2
        try:
            p.write_bytes(P.canon(k))
            with self.assertRaisesRegex(P.PackError,'differs from canonical'):self.derive()
        finally:p.write_bytes(old)
    def test_signed_inactive_costume_visible_aliases(self):
        def bind(art,img,name):
            path=self.base/name
            self.assertTrue(cv2.imwrite(str(path),img))
            art.update(file=name,sha256=CM.sha_file(path))
        for mode in ('hidden','mirror-hidden','opaque','opaque-mirror','partial'):
            with self.subTest(mode=mode):
                c=copy.deepcopy(self.catalog)
                hand=next(x['art'] for x in c['body'] if x['part']=='Lhand')
                second=copy.deepcopy(c['states'][0]);second['id']='inactive';c['states'].append(second)
                collar=second['costume'][0]['art']
                im=cv2.imread(str(self.base/hand['file']),cv2.IMREAD_UNCHANGED)
                if mode.startswith('opaque'):
                    bind(hand,im[:,:,:3],'test-opaque.png')
                    im[:,:,3]=255
                if 'mirror' in mode:im=im[:,::-1].copy()
                if 'hidden' in mode or mode=='partial':
                    self.assertEqual(im[0,0,3],0)
                    im[0,0,0]=199
                    if mode=='partial':im[0,0,3]=1
                bind(collar,im,'test-inactive.png')
                self.assertNotEqual(hand['sha256'],collar['sha256'])
                self.write_catalog(c)
                if mode!='partial':
                    with self.assertRaisesRegex(P.PackError,'copied or exactly mirrored'):self.derive()
                else:
                    pack=self.derive()
                    self.assertEqual(pack['states'][1]['costume'][0]['art'],collar)
                    self.assertFalse(pack['production_eligible'])
                    self.assertEqual(CM.sha_file(self.base/collar['file']),collar['sha256'])

    def test_same_costume_hidden_rgb_keeps_separate_file_pins(self):
        c=copy.deepcopy(self.catalog);other=copy.deepcopy(c['states'][0]);other['id']='second'
        art=other['costume'][0]['art'];original=art['sha256']
        im=cv2.imread(str(self.base/art['file']),cv2.IMREAD_UNCHANGED)
        im[0,0,:3]=[4,5,6];p=self.base/'test-same-collar.png'
        self.assertTrue(cv2.imwrite(str(p),im));art.update(file=p.name,sha256=CM.sha_file(p))
        c['states'].append(other);self.write_catalog(c);out=self.derive()
        self.assertNotEqual(original,art['sha256'])
        self.assertEqual([x['costume'][0]['art']['sha256'] for x in out['states']],[original,art['sha256']])
        self.assertEqual(out['status'],'NEEDS REVIEW');self.assertFalse(out['production_eligible'])

    def test_visible_reasons_on_signed_art_and_hair(self):
        for value in ('\u200b'*8,'\u115f\u1160\u3164\uffa0'*3,'short'+'\u2800\ufe0f'*8,'........'):
            for kind in ('body','hair'):
                c=copy.deepcopy(self.catalog)
                record=c['body'][0]['art'] if kind=='body' else c['states'][0]['hair']
                record['reason']=value;self.write_catalog(c)
                with self.subTest(kind=kind,value=repr(value)),self.assertRaisesRegex(P.PackError,'visible provenance'):
                    self.derive()
        c=copy.deepcopy(self.catalog);label='캐릭터 원본 참조 자료 \u200d'
        c['body'][0]['art']['reason']=label;self.write_catalog(c)
        self.assertEqual(self.derive()['body'][0]['art']['reason'],label)

    def test_signed_opposite_costume_anchors_block_even_when_parents_agree(self):
        with tempfile.TemporaryDirectory(dir=self.root) as tmp:
            b=Path(tmp)/'sided';shutil.copytree(self.base,b)
            sp=b/'sheet.json';kp=b/'skeleton.json';cp=b/'catalog.json'
            for side,anchor,valid in [('L','Lwrist',True),('R','Rwrist',True),('L','neck',True),
                                      ('L','Rwrist',False),('R','Lwrist',False)]:
                with self.subTest(side=side,anchor=anchor):
                    s=copy.deepcopy(self.sheet);c=copy.deepcopy(self.catalog)
                    part=s['costume'][0];part.update(side=side,anchor=anchor,joins=['hand'])
                    c['states'][0]['costume'][0].update(part)
                    sp.write_bytes(P.canon(s));settle_sheet(sp,self.people['owner'])
                    SK.save(SK.build(P.read_json(sp),CM.sha_file(sp)),kp)
                    c.update(sheet_sha256=CM.sha_file(sp),skeleton_sha256=CM.sha_file(kp))
                    c['approval']=sign_catalog(c,self.people['owner'])
                    cp.write_bytes(P.canon(c))
                    def derive():return P.derive(b,sp,kp,cp,panels_dir=b/'panels',trust=self.trust)
                    if valid:self.assertFalse(derive()['production_eligible'])
                    else:
                        with self.assertRaisesRegex(P.PackError,'opposite-side costume anchor'):derive()

if __name__=='__main__':unittest.main(verbosity=2)
