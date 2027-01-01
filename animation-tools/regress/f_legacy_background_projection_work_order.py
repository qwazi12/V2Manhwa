"""Two unrelated registered metadata-only work-order fixtures; no media."""
import copy,contextlib,io,json,tempfile,unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch
from finish import background_projection_work_order as W
from manifest import Manifest

class Tests(unittest.TestCase):
    def fixture(self,root,k):
        project='reading-room' if not k else 'market-garden';m=Manifest(root/'manifest.json',project=project)
        def put(i,kind,d,parents=(),draft=False):
            p=root/(i+'.json');p.write_text(json.dumps(d));m.register(i,kind,p.name,parents=parents,draft=draft);return m.d['artifacts'][i]
        shot='shelves' if not k else 'orchard';size=[32,18] if not k else [40,24];rates=[24,48,60] if k else [24,60]
        spans={str(r):[dict(n=n,i=n*(240//r),shot=shot) for n in range(r//12)] for r in rates}
        camrows=[dict(i=i,matrix=[[20,0,size[0]/2,0],[0,20,size[1]/2,0],[0,0,1,float(i)]]) for i in sorted({f['i'] for rows in spans.values() for f in rows})]
        mo=put('motion','motion',{'format':'motion-3','hz':[240,1],'samples_n':21,'samples':[{'i':i} for i in range(21)],'source':project})
        ca=put('camera','camera',{'format':'camera-1','samples':{shot:camrows}})
        pi=put('picture','picture-plan',{'format':'picture-plan-2','size':size,'fps':[[r,1] for r in rates],'layers':[{'id':'background'}],'expected':spans})
        xs=put('xsheet','xsheet',{'format':'xsheet-2','rates':{r:dict(fps=[int(r),1],frames_n=len(f),frames=f) for r,f in spans.items()}})
        design=put('design','design',{'fixture':'numeric metadata only'})
        q=dict(format=W.RQ.FORMAT,version=W.RQ.VERSION,project=project,manifest_rev=0,inputs={'movement':W.requestpin(mo),'camera':W.requestpin(ca),'layerplan':W.requestpin(pi),'xsheet':W.requestpin(xs),'designs':[W.requestpin(design)]},size=size,rates={r:dict(fps=[int(r),1],frames_n=len(f),frames=f) for r,f in spans.items()},layers=['background'],may=W.RQ.MAY,may_not=W.RQ.MAY_NOT)
        q['id']=W.RQ.digest({i:v for i,v in q.items() if i!='manifest_rev'})[:24]
        put('req','renderrequest',q,['motion','camera','picture','xsheet','design'])
        parents={k:W.BG.pin(a) for k,a in [('motion',mo),('camera',ca),('plan',pi)]}
        l=put('layout','background-layout',{'format':W.B.LAYOUT,'parents':parents},['motion','camera','picture'])
        common=['motion','camera','picture','layout']
        # Inert JSON bytes registered as a plate-role fixture only. They are
        # deliberately not image files and must never be read by work order.
        plate=put('plate','plate',{'not':'raster'},common)
        row=dict(id='plate',version=plate['version'],asset=W.BG.pin(plate),parents=dict(parents,layout=W.BG.pin(l)),scene=project,location=project,state='declared-day',guide_shot=shot,guide_i=0,size=size,surfaces=['wall'],role='background-only',actor_placeholders=False,approval=None)
        put('cat','background-plate-catalog',{'format':W.B.PLATES,'plates':[row]},common+['plate'])
        return m,put,q,row,spans
    def test_two_exact_metadata_work_orders_and_held_missing_projection(self):
        for k in (0,1):
            with self.subTest(project=k),tempfile.TemporaryDirectory() as t:
                root=Path(t);m,put,q,row,spans=self.fixture(root,k);ids=dict(request='req',layout='layout',catalog='cat')
                real=Path.read_bytes
                def no_plate(path):
                    if path.name=='plate.json':raise AssertionError('plate read forbidden')
                    return real(path)
                with patch.object(Path,'read_bytes',no_plate):d=W.derive(m,ids,'optical' if k else 'bloodshot')
                self.assertEqual(d['status'],'NEEDS REVIEW');self.assertFalse(d['production_eligible']);self.assertFalse(d['observer_verified'])
                self.assertEqual(len(d['frames']),sum(map(len,spans.values())))
                self.assertEqual(len({x['id'] for x in d['frames']}),len(d['frames']))
                self.assertEqual({x['scope']['rate'] for x in d['frames']},set(spans))
                self.assertTrue(all(x['same_view_candidates']==['plate'] for x in d['frames'] if x['scope']['native_i']==0))
                self.assertTrue(all(x['disposition']=='ACTUAL_REPROJECTION_OR_NEW_APPROVED_SOURCE_ART_REQUIRED' for x in d['frames'] if x['scope']['native_i']>0))
                self.assertTrue(all(not x['actual_raster_proof'] and x['independent_occlusion_kind']=='native-occlusion-observation' for x in d['frames']))
                self.assertFalse(d['plate_candidates']['plate']['actual_source_verified'])
                put('work',W.KIND,d,['req','layout','cat'],draft=True)
                c=SimpleNamespace(m=m,id='work',file=root/'work.json')
                with patch.object(Path,'read_bytes',no_plate):rows=W.gate(c)
                self.assertEqual([(r['rule'],r['verdict']) for r in rows],[('LBPW-01','PASS'),('LBPW-02','NEEDS REVIEW')])
                bad=copy.deepcopy(d);bad['frames'].pop();put('work',W.KIND,bad,['req','layout','cat'],draft=True)
                self.assertEqual(W.gate(c)[0]['verdict'],'FAIL')
                # Fresh empty catalog no source art, not a false eligible hold.
                put('cat','background-plate-catalog',{'format':W.B.PLATES,'plates':[]},['motion','camera','picture','layout'])
                e=W.derive(m,ids,'bloodshot');self.assertTrue(all(x['disposition']=='NO_REGISTERED_NON_DRAFT_PLATE_CANDIDATE' for x in e['frames']))
    def test_unified_app_metadata_only_and_wrong_project_hold(self):
        from studio import studio_app as A
        for k in (0,1):
            with self.subTest(project=k),tempfile.TemporaryDirectory() as t:
                root=Path(t).resolve();m,_,_,_,spans=self.fixture(root,k)
                args=['background-projection-work-order',str(m.path),'--request','req','--layout','layout','--catalog','cat','--profile','optical' if k else 'bloodshot']
                before=m.path.read_bytes()
                read=Path.read_bytes
                def no_plate(path):
                    if path.name=='plate.json':raise AssertionError('plate read forbidden')
                    return read(path)
                with patch.object(Path,'read_bytes',no_plate),contextlib.redirect_stdout(io.StringIO()) as out:
                    self.assertEqual(A.main(args+['--project',m.project]),0)
                proof=json.loads(out.getvalue())
                self.assertEqual(proof['status'],'NEEDS REVIEW')
                self.assertFalse(proof['production_eligible'])
                self.assertEqual(len(proof['frames']),sum(map(len,spans.values())))
                with contextlib.redirect_stdout(io.StringIO()) as out:
                    self.assertEqual(A.main(args+['--project','wrong-project']),1)
                self.assertEqual(json.loads(out.getvalue())['status'],'HOLD')
                self.assertEqual(m.path.read_bytes(),before)
    def test_foreign_stale_clock_catalog_and_draft_refused(self):
        for k in (0,1):
            with self.subTest(project=k),tempfile.TemporaryDirectory() as t:
                root=Path(t);m,put,q,row,_=self.fixture(root,k);ids=dict(request='req',layout='layout',catalog='cat')
                with self.assertRaises(ValueError):W.derive(m,dict(ids,catalog='layout'),'bloodshot')
                bad=copy.deepcopy(row);bad['guide_i']=99999
                put('cat','background-plate-catalog',{'format':W.B.PLATES,'plates':[bad]},['motion','camera','picture','layout','plate'])
                with self.assertRaises(ValueError):W.derive(m,ids,'bloodshot')
                put('cat','background-plate-catalog',{'format':W.B.PLATES,'plates':[row]},['motion','camera','picture','layout','plate'])
                bad=copy.deepcopy(q);next(iter(bad['rates'].values()))['frames'][0]['i']=1;bad['id']=W.RQ.digest({i:v for i,v in bad.items() if i not in ('id','manifest_rev')})[:24]
                put('req','renderrequest',bad,['motion','camera','picture','xsheet','design'])
                with self.assertRaises(ValueError):W.derive(m,ids,'bloodshot')
                put('req','renderrequest',q,['motion','camera','picture','xsheet','design'],draft=True)
                with self.assertRaises(ValueError):W.derive(m,ids,'bloodshot')
                # Changed and reverted catalog dependency bytes are still
                # newer exact registered identity, not a fresh proof.
                put('req','renderrequest',q,['motion','camera','picture','xsheet','design'])
                p=root/'plate.json';original=p.read_bytes();put('plate','plate',{'different':True},['motion','camera','picture','layout'])
                p.write_bytes(original);m.register('plate','plate',p.name,parents=['motion','camera','picture','layout'])
                with self.assertRaises(ValueError):W.derive(m,ids,'bloodshot')
if __name__=='__main__':unittest.main(verbosity=2)
