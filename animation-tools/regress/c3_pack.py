"""Synthetic C3 tests only. Disposable test keys; no real artwork or approvals."""
import copy,json,sys,tempfile,unittest,shutil
from pathlib import Path
import cv2,numpy as np
R=Path(__file__).resolve().parents[1];sys.path[:0]=[str(R),str(R/'character'),str(R/'regress')]
from assets import pack as P
import common as CM, fixture as X, keys, skeleton as SK, sheet as SH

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
        if sign:q['approval']=CM.signed(P.approval_facts(q),cls.people[person],'2000-01-01T00:00:00Z','TEST-catalog')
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
            dp.write_bytes(P.canon(d));X.settle(sp,self.people['owner']);s=P.read_json(sp);SK.save(SK.build(s,CM.sha_file(sp)),kp);k=P.read_json(kp)
            artfile=b/'prop-layer.png';img[1:6,4:8]=(19,22,34,255);cv2.imwrite(str(artfile),img)
            ref=dict(id='design:'+row['id'],sha256=row['sha256'])
            c=copy.deepcopy(self.catalog);c.update(sheet_sha256=CM.sha_file(sp),skeleton_sha256=CM.sha_file(kp),props=[
                dict(id='lantern-test',owner=s['character'],side='L',socket='Lwrist',grip_patch='Lpalm',hand_grip_point=k['patches']['Lpalm']['center'],prop_grip_point=[0.0,0.0,0.0],source=ref,
                     art=dict(file=artfile.name,sha256=CM.sha_file(artfile),size=[28,24],sources=[ref],reason='synthetic separate prop layer'))])
            def run(c):
                c=copy.deepcopy(c);c['approval']=CM.signed(P.approval_facts(c),self.people['owner'],'2000-01-01T00:00:00Z','TEST-prop-catalog');cp.write_bytes(P.canon(c))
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
if __name__=='__main__':unittest.main(verbosity=2)
