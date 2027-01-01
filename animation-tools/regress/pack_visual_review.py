"""Metadata-only controls for review scopes, never create art or approve a pack."""
import copy,sys,tempfile,unittest
from pathlib import Path
from unittest.mock import patch
R=Path(__file__).resolve().parents[1];sys.path[:0]=[str(R),str(R/'studio'),str(R/'regress'),str(R/'character')]
from assets import pack_visual_review as V,pack as P
from manifest import reviewable
from f6_motion import numeric_skeleton

def data(skel):
    a='actor';skel['character']=a
    def image(id,**kw):
        return dict(id=id,file=id+'.png',sha256=P.digest(id),size=[20,20],sources=[dict(panel='original',sha256='1'*64,region=[1,2,3,4])],**kw)
    srcs=[image(n,role=r) for n,r in P.SH.VIEWS.items()]+[image(n,role='expression:'+n) for n in P.SH.HEAD]
    srcs.append(image('cup',role='prop:cup'))
    hands=[image(s+f,side=s,face=f,pose='open',landmarks={k:[2,3] for k in P.SH.HAND_MARKS}) for s in 'LR' for f in ('palm','back')]
    def art(n,source='front'):
        p=image(n);p['sources']=[dict(id='design:'+source,sha256=P.digest(source))];return p
    def descriptor(z,space):return dict(id=space+':'+z['id'],sha256=z['sha256'],file=z['file'],size=z['size'])
    body=[dict(actor=a,part=n,side=P.side_of(n),socket=x['frame'],geometry=x,material=P.palette_name(n),art=art(n)) for n,x in skel['parts'].items()]
    palette={x['material']:[10,20,30] for x in body};palette['robe']=[20,30,40];palette['hair']=[50,60,70]
    sheet=dict(character=a,expressions=[],hands=hands,palette={'neutral':palette},costume=[dict(name='robe',side='C',anchor='chest',joins=['pelvis'])])
    pack=dict(format=P.PACK,actor=a,body=body,feet=[dict(side=s,view=v,part=s+'foot',socket=skel['parts'][s+'foot']['frame'],art=art(s+v)) for s in 'LR' for v in ('sole','profile')],
              source_views=dict(turnarounds={n:dict(**descriptor(z,'design'),yaw=0,landmarks={}) for n,z in ((n,next(x for x in srcs if x['role']==r)) for n,r in P.SH.VIEWS.items())},
                                expressions={n:descriptor(next(x for x in srcs if x['role']=='expression:'+n),'design') for n in P.SH.HEAD},
                                hands=[dict(**descriptor(z,'hand'),side=z['side'],face=z['face'],pose=z['pose'],landmarks=z['landmarks']) for z in hands]),
              materials={n:P.material(n,sheet) for n in palette},states=[dict(id='normal',costume=[dict(**sheet['costume'][0],material='robe',art=art('robe'))],hair=dict(status='present',anchor='head',material='hair',art=art('hair'),sources=[dict(id='design:front',sha256=P.digest('front'))]))],
              active_state='normal',props=[dict(id='cup',owner=a,side='L',socket='Lwrist',grip_patch='Lpalm',hand_grip_point=[0,0,0],prop_grip_point=[0,0,0],art=art('cup-piece','cup'),source=dict(id='design:cup',sha256=P.digest('cup')))])
    return pack,sheet,skel,dict(assets=srcs)
def resolve(row,role):return dict(role=role,sha256=row['sha256'],id=row['id'])
def panel(row):return dict(**row,id='original-panel')
class Tests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory();self.addCleanup(self.tmp.cleanup)
        self.data=data(P.read_json(numeric_skeleton(Path(self.tmp.name),'tall')))
    def scopes(self):return V.scope(*self.data,resolve,panel)
    def test_complete_canonical_scopes(self):
        result,missing=self.scopes();keys={x['key'] for x in result};p,s,k,d=self.data
        self.assertFalse(missing);self.assertTrue(all('part:'+n in keys for n in k['parts']))
        self.assertEqual(len([x for x in keys if x.startswith('digit:')]),20)
        self.assertEqual(len([x for x in keys if x.startswith('foot:')]),4)
        self.assertTrue({'hair:normal','costume:normal:C:robe','prop:cup','palette:hair','turnaround:front','expression:neutral'}<=keys)
        self.assertTrue(any(x.startswith('join:') for x in keys))
        self.assertTrue(all(x['sources'] and x['art'] for x in result))
        self.assertEqual(len(result),len(keys))
        self.assertEqual(result,self.scopes()[0])
        print('exact canonical metadata scopes',len(result),'parts',len(k['parts']))
    def test_missing_source_unwaivable(self):
        self.data[3]['assets'][0]['sources']=[]
        result,missing=self.scopes();self.assertTrue(missing);self.assertFalse(any(x['key']=='turnaround:front' for x in result))
        self.assertFalse(reviewable(dict(verdict='NEEDS REVIEW',units=[],missing_units=['turnaround:front'],evidence={'kind':'declared'})))
    def test_original_authored_scopes_no_panel_fiction(self):
        p,s,k,d=self.data;authored={}
        for v in [*s['hands'],*d['assets']]:
            v['sources']=[];v['authored']={'observed-role':v['id'],'source_sha256':'2'*64};authored[v['id']]=v['authored']
        def no_panel(_):raise AssertionError('original text has no source panel artwork')
        result,missing=V.scope(*self.data,resolve,no_panel,authored=authored)
        self.assertFalse(missing)
        self.assertTrue(all(x['sources'] and all(z['panels']==[] and z.get('authored') for z in x['sources']) for x in result))
        self.assertTrue(all('not nonexistent source panel artwork' in x['question'] for x in result))
        bad=copy.deepcopy(authored);bad['front']={'wrong':True}
        result,missing=V.scope(*self.data,resolve,no_panel,authored=bad)
        self.assertTrue(missing);self.assertFalse(any(x['key']=='turnaround:front' for x in result))
    def test_wrong_role_and_missing_canon(self):
        p,s,k,d=self.data
        p['body'][0]['side']='wrong'
        with self.assertRaises(ValueError):self.scopes()
        self.data=data(k);self.data[0]['body'].pop()
        with self.assertRaises(ValueError):self.scopes()
    def test_hand_pose_and_panel_hash_change(self):
        p,s,k,d=self.data
        p['source_views']['hands'][0]['face']='wrong'
        with self.assertRaises(ValueError):self.scopes()
        self.data=data(k);result,_=self.scopes();r0=next(x for x in result if x['key']=='turnaround:front')
        self.data[3]['assets'][0]['sources'][0]['sha256']='2'*64
        r1=next(x for x in self.scopes()[0] if x['key']=='turnaround:front')
        self.assertNotEqual(P.digest(r0),P.digest(r1))
    def test_missing_image_and_exact_role(self):
        def absent(r,role):
            if r['file']=='front.png':raise V.Missing('not on record')
            return resolve(r,role)
        out,missing=V.scope(*self.data,absent,panel)
        self.assertTrue(missing);self.assertFalse(any(x['key']=='turnaround:front' for x in out))
        self.assertTrue(all('reason' in r for r in missing))
    def test_missing_technical_witness_is_unwaivable(self):
        from manifest import Manifest
        import gateset as GS
        h=Path(self.tmp.name);m=Manifest(h/'manifest.json',project='visual-metadata-test')
        q=h/'pack.json';q.write_bytes(P.canon(self.data[0]));m.register('p','asset-pack',q.name)
        row=m.d['artifacts']['p'];c=GS.Ctx(R,{},q,m=m,id='p')
        refs=(m,{'p':(q,row)},h,q,q,q,h,None,None,set(),'sheet','skel','cat')
        # The only mock is closure resolution; no technical gate is run or
        # manufactured. A record-only or absent PASS cannot enable review.
        with patch.object(V.PG,'_record_refs',return_value=refs):
            found=V.gate(c)
        self.assertEqual(found[0]['rule'],'PAV-03');self.assertFalse(reviewable(found[0]))
        self.assertFalse(found[0]['units']);self.assertTrue(found[0]['missing_units'])
if __name__=='__main__':unittest.main(verbosity=2)
