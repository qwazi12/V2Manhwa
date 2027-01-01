"""Pure numerical world/action/request metadata; no media."""
import copy,sys,unittest
from pathlib import Path
R=Path(__file__).resolve().parents[1];sys.path[:0]=[str(R),str(R/'studio'),str(R/'regress'),str(R/'render')]
from render import prop_raster_requests as P
from f_prop_layer_scope import setup as S,SHAPES,H,pin
from unittest.mock import patch
def fixture(name,shape):
    work,q,F,wp,rp,arts=S(name,shape)
    pic=F['layerplan'];q['size']=pic['size'];q['layers']=['background','wallface','actor.head']
    pic['layers'][2].update(actor='actor',side='C',part='head')
    for rate,rows in pic['expected'].items():
        for row in rows:
            row['parts'][0].update(layer='actor.head',actor='actor',side='C',name='head',state='visible',depth=[6.0,6.1],order=0)
    scope=P.PLS.plan(work,q,F,wp,rp);refs=dict(work=wp,request=rp,layer_scope=pin(P.PLS.KIND))
    return work,scope,q,F,refs
class Tests(unittest.TestCase):
    def test_two_numerical_worlds(self):
        for shape in SHAPES:
            f=fixture(*shape);a=P.plan(*f,'bloodshot');b=P.plan(*f,'optical')
            self.assertEqual(len(a['frames']),11);self.assertEqual(len(b['frames']),11);self.assertFalse(a['production_release'])
            self.assertEqual(a['declarations'],b['declarations'])
            self.assertEqual(len({d['id'] for d in a['declarations']}),len(a['declarations']))
            first=a['frames'][0];self.assertEqual(first['ordinary_numeric_order'],['background','wallface','actor.head','prop.'+shape[0]])
            u=first['props'][0];self.assertFalse(u['ordinary']['actual_raster_role_available']);self.assertIn('actual-owner-hand-prop-contact-or-rest-support',u['assembled_region']['measure'])
            self.assertEqual(set(x['face'] for x in u['optical']['faces']),set(u['scope']['faces']))
            self.assertTrue(any(x['activation']=='INDEPENDENT_VISIBILITY_OR_NEW_APPROVED_SOURCE_ART_REQUIRED' for x in u['optical']['faces']))
    def test_exact_project_profiles_and_ordinary_holds(self):
        f=fixture(*SHAPES[0])
        ordinary=dict(render_mode='ordinary-prop',stages=[dict(id='set',makes=[P.declaration('set')]),
                    dict(id='proof',makes=[dict(kind='ordinary-prop-amodal-complete')])])
        before=copy.deepcopy(ordinary)
        packet=P.project_plan(ordinary,*f)
        self.assertEqual(ordinary,before)
        self.assertEqual(packet,P.plan(*f,'bloodshot'))
        self.assertFalse(packet['provider_authorized'] or packet['production_release'])
        self.assertTrue(any(r['ordinary_holds'] for r in packet['frames']))
        self.assertEqual(P.project_plan(dict(render_mode='optical',stages=[]),*f),P.plan(*f,'optical'))
        for other in (None,'unknown','optical','bloodshot'):
            with self.assertRaises(ValueError):
                P.project_plan(dict(ordinary,render_mode=other),*f)
        for foreign in ('bloodshotlayers','film','production-optical-render-execution'):
            stages=ordinary['stages']+[dict(id='foreign',makes=[dict(kind=foreign)])]
            with self.assertRaises(ValueError):
                P.project_plan(dict(ordinary,stages=stages),*f)
        changed=list(copy.deepcopy(f))
        changed[1]['frames'].pop()
        with self.assertRaisesRegex(ValueError,'stale/forged'):
            P.project_plan(ordinary,*changed)
    def test_forged_stale_or_omitted_work(self):
        f=fixture(*SHAPES[0])
        for change in (lambda x:x['frames'][0]['units'][0]['source']['asset'].update(id='same-hash-foreign'),lambda x:x['frames'][0]['units'][0]['contact'].update(actor='wrong'),lambda x:x['frames'].pop(0),lambda x:x['frames'][0]['units'][0]['ordinary'].update(must_be_after=[])):
            b=list(copy.deepcopy(f));b[1]=copy.deepcopy(b[1]);change(b[1])
            for frame in b[1]['frames']:
                for u in frame['units']:u['scope_sha256']=P.PC.digest({k:v for k,v in u.items() if k!='scope_sha256'})
            with self.assertRaisesRegex(ValueError,'stale/forged'):P.plan(*b,'optical')
        b=list(copy.deepcopy(f));b[4]=copy.deepcopy(b[4]);b[4]['request']['sha256']='f'*64
        with self.assertRaisesRegex(ValueError,'foreign exact current prop'):P.plan(*b,'optical')
    def test_unknown_or_cycle_held(self):
        a=P.plan(*fixture(*SHAPES[0]),'bloodshot')
        r=next(f for f in a['frames'] if f['clock']['rate']=='60' and f['clock']['i']==4)
        self.assertIsNone(r['ordinary_numeric_order']);self.assertTrue(any('held drawing conflicts' in h for h in r['ordinary_holds']))
        base=['background','a','b'];u=dict(logical_id='prop.one',holds=[],source={'proof':'fixture'},ordinary=dict(must_be_before=['a'],must_be_after=['b'],unknown=[]))
        o,h=P.topo(base,[u]);self.assertIsNone(o);self.assertTrue('cyclic' in h[0])
        u['ordinary']['unknown']=['a'];o,h=P.topo(base,[u]);self.assertIsNone(o);self.assertIn('uncertain',h[0])
        u['ordinary']=dict(must_be_before=[],must_be_after=['missing'],unknown=[]);self.assertIsNone(P.topo(base,[u])[0])
    def test_exact_optical_declaration_and_readback(self):
        f=fixture(*SHAPES[1]);a=P.plan(*f,'optical');r=a['frames'][0]['props'][0];face=next(x for x in r['optical']['faces'] if x['raw_declaration'])
        out=face['raw_declaration'];self.assertEqual(P.match_optical(a,out,f[-1]['request'])['scope'],r['scope'])
        with self.assertRaises(ValueError):P.match_optical(a,dict(out,id='same-view-but-other-source'),f[-1]['request'])
        hidden=next(x for x in r['optical']['faces'] if not x['raw_declaration'])
        with self.assertRaisesRegex(ValueError,'unmeasured prop face'):P.match_optical(a,dict(out,logical=hidden['face']),f[-1]['request'])
        proof=r['assembled_region']['declaration'];raw=pin('bloodshot-render-candidate');frame_receipt=dict(clock=r['scope']['clock'],candidate=raw,image_sha256=H,decoded_rgba_sha256=H,canvas=r['scope']['canvas']);z=dict(format='prop-rendered-region-observation-1',request=proof,scope_sha256=r['scope_sha256'],source=r['scope']['source'],assembled_pixels=raw,assembled_frame=frame_receipt,observer={'receipt':{'fixture':'not actual'}},actual_units=[dict(unit=u,status='OBSERVED',evidence_sha256=H) for u in r['assembled_region']['measure']],authority='INDEPENDENT_ACTUAL_RENDERED_REGION_ONLY')
        self.assertEqual(P.review_scope(a,proof,raw,frame_receipt,z)['verdict'],'NEEDS REVIEW')
        for mut in (lambda x:x.update(scope_sha256='f'*64),lambda x:x.update(authority='RENDERER_ALPHA_SELF_REPORT'),lambda x:x['actual_units'].pop()):
            b=copy.deepcopy(z);mut(b)
            with self.assertRaises(ValueError):P.review_scope(a,proof,raw,frame_receipt,b)
        with patch.object(P.CW,'selected_tree') as c:
            with self.assertRaises(ValueError):P.stage(None,None,None,[],[],None,{},approved_media=False)
            c.assert_not_called()
if __name__=='__main__':unittest.main()
