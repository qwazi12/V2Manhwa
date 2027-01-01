"""Independent optical coverage metadata only: no raster, observer or codec."""
import sys,unittest,copy
from pathlib import Path
from unittest.mock import patch
ROOT=Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT),str(ROOT/'studio'),str(ROOT/'regress'),str(ROOT/'gates')]
from render import optical_parts as O
from finish import production_cels as PC
from studio import media_authority as MA,obligations as B
from regress.semantic_frame_scope import case
from regress.native_raster_plan import pin
def fixture(k):
    p,m,c=case(k);f=p['expected']['24'][0]
    # The legacy numerical fixture lacks explicit native layer IDs; derive
    # fixture names from the exact independent expected identities only.
    for actor,a in p['actors'].items():
        for x in a['parts']:x.setdefault('layer',x['id'])
    for r in f['parts']:r.setdefault('layer',r['id']);r.setdefault('occluded_by',[])
    scope=O.expected_scope(p,m,c,'24',0,0,'s',f)
    image=dict(path='optical/24/f0.png',sha256='b'*64,width=p['size'][0],height=p['size'][1]);bound=dict(optical_execution=pin('exec',O.Q.EXECUTION),motion='a'*64,camera='b'*64,plan='c'*64)
    d=dict(format=O.FRAME_FORMAT,rate='24',frame=0,i=0,shot='s',fps=[24,1],image=image,bound_to=bound,expected=dict(source='plan+projection',parts=scope['parts']),projection=dict(matrix=scope['projection']),observed=dict(source='observer',parts=[dict(id=x,visible=None,amodal=None,landmarks={}) for x in scope['owed']]),plate=None,capability='missing')
    return scope,image,bound,d
class T(unittest.TestCase):
    def test_exact_frame_scope(self):
        for k in (0,1,2):
            s,im,b,d=fixture(k);self.assertEqual(O.frame_shape(d,s,im,b),s['owed'])
            self.assertTrue(s['parts']);self.assertTrue(all(x['actor'] and x['side'] for x in s['parts']))
            x=s['parts'][0];execution=b['optical_execution'];item=O.B.digest(dict(format=O.RULES,execution=execution,clock=s['clock'],part=x['id'],role='visible'))
            a=dict(kind=O.MASK,draft=False,shot='s',frames=[0,0],draws=dict(actor=x['actor'],side=x['side'],part=x['name'],item=item))
            O.mask_scope(a,s,x['id'],'visible',execution)
            with self.assertRaises(PC.Invalid):O.mask_scope(a,s,x['id'],'amodal',execution)
    def test_foreign_or_missing_scope(self):
        s,im,b,d=fixture(0)
        for mod in (lambda z:z.update(frame=1),lambda z:z['observed']['parts'].pop(),lambda z:z['observed'].update(source='renderer'),lambda z:z['expected']['parts'][0].update(actor='other')):
            x=copy.deepcopy(d);mod(x)
            # scope is shared by fixture d expected list; deep-copy first.
            with self.assertRaises(PC.Invalid):O.frame_shape(x,s,im,b)
        with self.assertRaises(PC.Hold):O.frame_shape(d,dict(s,missing_set_geometry=['foreground']),im,b)
        with patch.object(O.MA,'active'):
            with self.assertRaisesRegex(PC.Hold,'not enrolled'):O.witnessed_frame(None,d,s,None,{})
    def test_coverage_exact_rate_no_waiver(self):
        s,im,b,d=fixture(0);p=s['parts'][0];i='optical-parts'
        pack=dict(artifacts={'pictures':i},files={i:dict(kind=O.KIND,version=1,fingerprint='a'*64,sha256='b'*64,stale='')},export=dict(fps=24,frames=2,id='export'),parts=[dict(d,held_in=i)])
        evidence=dict(artifact=i,version=1,fingerprint='a'*64,sha256='b'*64,checker_version='rnd-2.4',checker='gates/rendered.py',kind='measured')
        def row(rate,verdict='PASS',rule='RND-03',entity=p['id'],units=None):
            units=[[0,1]] if units is None else units
            return dict(rule=rule,entity=entity,rate=str(rate),unit=f'frames at {rate}',units=units,verdict=verdict,gate='optical-rnd',not_run='',evidence=evidence,key='|'.join((rule,entity,'u',i,'1','a'*64,'b'*64,'rnd-2.4','rnd-2.4')))
        a=row(24);out=B.optical_coverage_findings(pack,[a,row(48),row(60,'FAIL')]);self.assertEqual(len(out),2);self.assertEqual(out[0]['entity'],B.part_name(p));self.assertEqual(out[0]['units'],[0,1]);self.assertEqual(out[1]['verdict'],'FAIL');self.assertEqual(out[0]['optical_original_key'],a['key'])
        self.assertEqual(B.optical_coverage_findings(pack,[dict(a,not_run='missing')])[0]['unit'],'frames at 24')
        self.assertEqual(B.optical_coverage_findings(pack,[dict(a,evidence=dict(evidence,kind='reviewed'))])[0]['unit'],'frames at 24')
        exp=row(24,rule='RND-12',entity='film');self.assertEqual(B.optical_coverage_findings(pack,[exp])[0]['units'],['export'])
        short=row(24,rule='RND-12',entity='film',units=[0]);self.assertEqual(B.optical_coverage_findings(pack,[short])[0]['unit'],'frames at 24')
    def test_no_scope(self):
        from studio import run as R,department_graph as D,studio_app as APP,registry as REG,policy as P
        for mode in (O.MASK,O.KIND):
            params=dict(output_id='output',shot='s',i=0,fps=24,draws=dict(actor='a',side='L',part='p',item='a'*64)) if mode==O.MASK else dict(output_id='output')
            w,_,os=D.declaration(mode,'s',params);s=dict(id='s',run=['{py}',w,mode],inputs=list('abcd' if mode==O.MASK else 'abcdef'),makes=os)
            self.assertEqual(R.coordinator_mode(s),mode);self.assertEqual(MA.roster({'stages':[s]},['s'],R.coordinator_mode,R.MEDIA_MODES)[0]['mode'],mode)
            with self.assertRaises(ValueError):APP.verify_data_graph({'stages':[s]})
            with self.assertRaises(ValueError):R.coordinator_mode(dict(s,diagnostic=True))
            with patch.object(O.CW,'selected_tree') as tree:
                with self.assertRaises(MA.Refused):R.coordinator_call(mode,None,{'stages':[s]},s['inputs'],[],None,declared=os[0],approved_media=True)
                tree.assert_not_called()
        self.assertIn('optical-rnd',P.POLICY['gates'][O.KIND]);self.assertEqual(P.POLICY['gates'][O.PLATE]['optical-empty-plate-proof'],'optical-auxiliary-1');from render import optical_auxiliary as A;self.assertFalse(A.CAPABILITIES)
        for r in O.REGISTRY:self.assertFalse(REG.checker_problem(r))
if __name__=='__main__':unittest.main()
