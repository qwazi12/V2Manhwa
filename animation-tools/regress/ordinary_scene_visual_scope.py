"""Two unrelated source-local numeric identity and exposure/readback roster
controls. No media/provider, real keys, source image or visual acceptance."""
import copy,tempfile,sys,unittest
from pathlib import Path
from types import SimpleNamespace as NS
from unittest.mock import patch
ROOT=Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT),str(ROOT/'studio'),str(ROOT/'regress')]
from regress.scene_ordinary_actor_binding import case,pin
from finish import scene_ordinary_visual_scope as V,production_cels as PC,native_guides as NG,cel_on_record as CEL
from motion import preview_technical as PVT
from assets import scene_ordinary_actor_binding as B

def fixture(n,h):
    v=case(n,h);d=B.scope(*v);by={r['plan_actor']:r for r in d['actors']}
    rec={};docs={}
    def add(p,parents=(),draft=False,doc=None):
        rec[p['id']]=(None,dict(p,draft=draft,parents=[{'id':i} for i in parents],guard_parents=[]))
        docs[p['id']]=doc
    for r in d['actors']:
        for k in B.ROLES:add(r[k])
    for k in (1,3,5,15):add(v[k])
    add(pin('runtime',B.RT.PLAN));rec['plan'][1]['parents']=[{'id':'runtime'}]
    add(pin('binding',B.KIND),[v[k]['id'] for k in (1,3,5,15)]+[r[k]['id'] for r in d['actors'] for k in B.ROLES],doc=d)
    bodies=list(by.values());rigs=[r['rig']['id'] for r in bodies];sheets=[r['sheet']['id'] for r in bodies];arts=[r['articulation']['id'] for r in bodies]
    M={'skeletons':{a:{'sha256':r['rig']['sha256'],'character':r['asset_actor']} for a,r in by.items()}}
    add(pin('motion','motion'),['plan','layout','stage','binding',*rigs,*sheets,*arts],doc=M)
    add(pin('camera','camera'),['plan','stage','motion','binding',*rigs])
    add(pin('shots','shot-plan'),['plan','stage','motion'])
    add(pin('xs','xsheet'),['motion','shots','plan'],doc={'rates':{str(i):{} for i in (24,48,60)}})
    add(pin('picture','picture-plan'),['motion','camera','xs',*rigs])
    m=NS(d={'source':{'event':d['source_event']},'artifacts':{i:a for i,(_,a) in rec.items()}},_all_upstream=lambda i:{'guide'} if i.startswith('review') else set())
    return rec,docs,by,M,m

class Tests(unittest.TestCase):
    def test_two_actual_local_numeric_identities_and_foreign_exact_roles(self):
        with tempfile.TemporaryDirectory() as t:
            for n in (0,1):
                h=Path(t)/str(n);h.mkdir();rec,docs,by,M,m=fixture(n,h)
                with patch.object(B.DA,'approved_live',return_value=True),patch.object(PC,'approved'),patch.object(B,'read',side_effect=lambda r,i:docs[i]):
                    expected=V.verify(None,m,rec,'motion','camera','xs','picture',M,by)
                    self.assertEqual(expected['actor_binding']['id'],'binding');self.assertEqual(expected['shots']['id'],'shots')
                    for owner,k in [('camera','binding'),('camera','motion'),('camera','stage'),('camera','plan'),('xs','shots'),('xs','plan'),('picture','camera'),('picture','xs'),('shots','motion'),('shots','stage')]:
                        q=copy.deepcopy(rec);r=q[owner][1];z=next(x for x in r['parents'] if x['id']==k)
                        foreign='same-bytes-foreign-'+k;q[foreign]=(None,dict(q[k][1],id=foreign));z['id']=foreign
                        if k=='shots':q[foreign][1]['parents']=[{'id':'stage'},{'id':'motion'}] # actual foreign source shot lineage
                        self.assertRaises(ValueError,V.verify,None,m,q,'motion','camera','xs','picture',M,by)
                        z['id']=k;r['parents'].remove(z);r['guard_parents'].append(z)
                        self.assertRaises(ValueError,V.verify,None,m,q,'motion','camera','xs','picture',M,by)
                    q=copy.deepcopy(rec);rig=next(iter(by.values()))['rig']['id'];q['picture'][1]['parents'].remove({'id':rig});q['foreign']=(None,dict(q[rig][1],id='foreign'));q['picture'][1]['parents'].append({'id':'foreign'})
                    self.assertRaises(ValueError,V.verify,None,m,q,'motion','camera','xs','picture',M,by)
                    with patch.object(PC,'approved',side_effect=PC.Hold('physics held')):self.assertRaises(ValueError,V.verify,None,m,rec,'motion','camera','xs','picture',M,by)
    def test_actual_exposure_and_picture_gate_precheck(self):
        from finish import xsheet as XS,layerplan as LP
        with tempfile.TemporaryDirectory() as t:
            for n in (0,1):
                h=Path(t)/str(n);h.mkdir();rec,docs,by,M,m=fixture(n,h)
                # Numeric fixture gate parent reads explicitly mocked, but
                # the actual registered graph precheck is never mocked.
                # No actual private geometry media, owner/reviewer or art.
                c=NS(id='xs',m=m,file=None);rows={'motion-3':(None,M),'shots-1':(None,{}),'plan-2':(None,{})}
                with patch.object(XS,'on_record',return_value=('xs','a'*64,1,'b'*64)),patch.object(XS,'parent',side_effect=lambda c,k:rows[k]),patch.object(XS,'check',side_effect=AssertionError('must reject before numeric exposure check')):
                    rec['shots'][1]['parents'].remove({'id':'motion'})
                    self.assertEqual(XS.gate(c)[0]['verdict'],'FAIL')
                    rec['shots'][1]['parents'].append({'id':'motion'})
                c=NS(id='picture',m=m,file=None);rows=dict(rows,**{'camera-1':(None,{}),'xsheet-2':(None,{})})
                with patch.object(LP,'on_record',return_value=('picture','a'*64,1,'b'*64)),patch.object(LP,'parent',side_effect=lambda c,k:rows[k]),patch.object(LP,'check',side_effect=AssertionError('must reject before numeric picture check')):
                    rec['camera'][1]['parents'].remove({'id':'binding'})
                    self.assertEqual(LP.gate(c)[0]['verdict'],'FAIL')
    def test_local_never_skips_preview_independent_guard(self):
        with tempfile.TemporaryDirectory() as t:
            for n in (0,1):
                h=Path(t)/str(n);h.mkdir();rec,docs,by,M,m=fixture(n,h)
                a=dict(parents=[dict(id=i) for i in ('motion','camera','xs','picture')]+[dict(id=r['pack']['id']) for r in by.values()],guard_parents=[])
                c=NS(project={'fps':[24,48,60]})
                self.assertRaisesRegex(ValueError,'preview acceptance guards',PVT.require_drawing_guard,c,m,rec,a)
                with patch.object(B.DA,'approved_live',return_value=True),patch.object(PC,'approved'),patch.object(B,'read',side_effect=lambda r,i:docs[i]):scope=V.verify(c,m,rec,'motion','camera','xs','picture',M,by)
                guide=pin('guide',NG.NUMERICAL_KIND);rec['guide']=(Path('guide'),dict(guide,draft=False,parents=[]))
                d=dict(scope={'full_export_union':True},inputs={k:scope['picture_plan' if k=='plan' else k] for k in ('motion','camera','xsheet','plan')},ordinary_scene_scope=scope)
                files={'guide':d,'xs':docs['xs']}
                for rate in (24,48,60):
                    for pose in ('physical','drawing'):
                        i=f'review{rate}{pose}';rec[i]=(Path(i),dict(pin(i,PVT.ACCEPT),draft=False,parents=[]));a['guard_parents'].append({'id':i})
                        files[i]=dict(format='native-preview-acceptance-1',guide=guide,rate=rate,pose=pose,authority='PRIVATE_MEASURED_PREVIEW_ALIGNMENT_ONLY',visuals=[dict(n=0)],alignments=[dict(n=0)])
                rec['xs']=(Path('xs'),rec['xs'][1])
                with patch.object(NG.CEL,'read',side_effect=lambda p:files[p.name]):
                    PVT.require_drawing_guard(c,m,rec,a) # inert shape only; PC.approved mandatory in actual producer
                    old=d.pop('ordinary_scene_scope');self.assertRaises(ValueError,PVT.require_drawing_guard,c,m,rec,a);d['ordinary_scene_scope']=dict(old,actor_binding=dict(old['actor_binding'],id='foreign'))
                    self.assertRaises(ValueError,PVT.require_drawing_guard,c,m,rec,a);d['ordinary_scene_scope']=old;a['guard_parents'].pop()
                    self.assertRaises(ValueError,PVT.require_drawing_guard,c,m,rec,a)
if __name__=='__main__':unittest.main(verbosity=2)
