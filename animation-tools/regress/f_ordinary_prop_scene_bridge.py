"""Metadata and numeric-only controls. No media, codec, provider or keys."""
import unittest,sys,copy
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch
R=Path(__file__).resolve().parents[1];sys.path[:0]=[str(R),str(R/'studio'),str(R/'gates'),str(R/'regress')]
import run
from render import ordinary_prop_scene_bridge as B
from film import ordinary_prop_visual_video as V,mux_coordinator as MC
from f_ordinary_prop_proof import sample,SHAPES
from f_prop_layer_scope import pin
from regress import mux_worker as X
from film import mux_worker as MW

def example(name,shape):
    q,ledger,req,candidate,src,final=sample(name,shape)
    candidate.update(authority='ACTUAL_ISOLATED_PROP_CANDIDATE_NOT_VISUAL_OR_RELEASE')
    for rate,row in q['rates'].items():row['frames_n']=len(row['frames'])
    cp=pin(B.PP.CANDIDATE,'prop-candidate');op=pin(B.OPA.ALL,'full-prop')
    complete=dict(format=B.OPA.RULES,candidate=cp,holds=[],force_proof=pin('native-prop-contact-force','current-force'))
    entries=[]
    for r,rows in candidate['rates'].items():
        for v in rows:
            id='proof-'+r+'-'+str(v['n']);entries.append((pin(B.FRAME,id),dict(format=B.RULES,kind=B.FRAME,candidate=cp,prop_complete=op,clock=dict(fps=[int(r),1],frame=v['n'],i=v['i'],shot=v['shot']),image=dict(sha256=v['image_sha256']),production_release=False)))
    return cp,op,q,candidate,complete,entries
class T(unittest.TestCase):
    def test_two_shapes_distinct_source_roster(self):
        for n,s in SHAPES:
            a=example(n,s);self.assertEqual(len(B.coverage(*a)),11)
    def test_omitted_duplicate_foreign_and_stale_frame(self):
        a=example(*SHAPES[0])
        for how in ('missing','duplicate','candidate','prop','tick','pixel','legacy','release'):
            c=copy.deepcopy(a);e=c[-1]
            if how=='missing':e.pop()
            elif how=='duplicate':e.append(e[-1])
            elif how=='candidate':e[0][1]['candidate']=dict(e[0][1]['candidate'],id='foreign')
            elif how=='prop':e[0][1]['prop_complete']=dict(e[0][1]['prop_complete'],sha256='3'*64)
            elif how=='tick':e[0][1]['clock']['i']+=1
            elif how=='pixel':e[0][1]['image']['sha256']='f'*64
            elif how=='legacy':e[0][1]['kind']='native-render-frame-observation'
            elif how=='release':e[0][1]['production_release']=True
            with self.assertRaises((ValueError,B.PC.Hold),msg=how):B.coverage(*c)
    def test_prop_only_force_hold(self):
        a=example(*SHAPES[0]);a[4]['force_proof']=None
        with self.assertRaises(ValueError):B.coverage(*a)
    def test_no_source_read(self):
        with patch.object(B.CW,'selected_tree',side_effect=AssertionError('protected source touched')):
            for mode in B.MODES:
                with self.assertRaises(ValueError):B.stage(None,None,None,[],[],None,{},mode=mode)
            with self.assertRaises(ValueError):V.stage(None,None,None,[],[],None,{})
    def test_visual_roster_clock_and_foreign(self):
        a=list(X.fixture());M,S,Q,C=a[1:5];C.update(kind=B.PP.CANDIDATE,format=B.PP.RULES,authority='ACTUAL_ISOLATED_PROP_CANDIDATE_NOT_VISUAL_OR_RELEASE')
        for r,n in ((24,2),(48,4),(60,5)):self.assertEqual(len(V.roster(C,M,S,Q,r)[1]),n)
        c=copy.deepcopy(C);c['rates']['48'][0]['i']=4
        with self.assertRaises(ValueError):V.roster(c,M,S,Q,48)
        c=copy.deepcopy(C);c['kind']='bloodshot-render-candidate'
        with self.assertRaises(ValueError):V.roster(c,M,S,Q,48)

    def test_native_ledger_keeps_full_actor_prop_raster_scope(self):
        from native_layer_provenance import Controls
        f=Controls();f.setUp();w=f.w;A=f.A
        pp=pin('prop-raster-request-set','props');A['props']=dict(pp,parents=[],draft=False)
        base=copy.deepcopy(w.L);d=dict(format=B.LED.FORMAT,version=B.LED.RULES,request=pin('renderrequest','req'),prop_requests=pp,base=base,rates={})
        A['ledger']['kind']=B.LED.KIND;A['ledger']['parents'].append(dict(id='props'))
        for rate,rows in base['rates'].items():
            d['rates'][rate]=[]
            for row in rows:
                src='prop-source-'+rate+'-'+str(row['n']);rid='prop-raster-'+rate+'-'+str(row['n']);h=B.W.sha(src.encode())
                A[src]=dict(pin('environment-prop-rgba',src),sha256=h,parents=[],draft=False)
                A[rid]=dict(pin(B.PR.ORDINARY_RAW,rid),sha256=h,parents=[dict(id=x) for x in ('req','props',src)],draft=False)
                A['ledger']['parents'].append(dict(id=rid))
                layers=[dict(x,kind='base') for x in row['layers']]+[dict(id='prop.box',kind='prop',raster=dict(id=rid,sha256=h),scope_sha256='a'*64)]
                d['rates'][rate].append(dict(clock=dict(rate=rate,n=row['n'],i=row['i'],shot=row['shot']),show=row['show'],layers=layers,order=[x['id'] for x in layers]))
        def derive():return B.NL.scopes(w.q,w.F['movement'],w.F['xsheet'],w.F['layerplan'],d,A,'ledger','req',lambda cid,ret:f.jobs[cid],prop_ledger=True)
        got=derive();self.assertEqual(len(got),11);self.assertTrue(all(x['actual_order'][-1]=='prop.box' and 'prop.box' in x['prop_units'] and 'near' in x['logical'] for x in got.values()))
        r=d['rates']['24'][0]['layers'][-1]['raster']['id'];A[r]['parents'].pop()
        with self.assertRaises(ValueError):derive()
    def test_explicit_mux_profile_no_alias(self):
        self.assertEqual(MW.visual_profile_from_kinds(MW.PROP_VISUAL),'ordinary-prop')
        for k in MW.PROP_VISUAL:
            d=dict(MW.PROP_VISUAL);d[k]=MW.ROLES[k]
            with self.assertRaises(ValueError):MW.visual_profile_from_kinds(d)
        # True current typed candidate + only prop evidence still cannot
        # create a lossless master. No manifest file/codec read permitted.
        A={k:dict(kind=v,id=k,version=1,fp='a'*64,sha256='b'*64,parents=[],draft=False) for k,v in dict(MW.ROLES,**MW.PROP_VISUAL).items()}
        A['complete']=dict(kind=B.OPA.ALL);A['rendered']['parents']=[dict(id=k) for k in ('render_candidate','render_request','complete')]
        m=SimpleNamespace(d=dict(artifacts=A))
        from gateset import witness_rows
        with patch('gateset.witness_rows',return_value=[]),patch.object(B.PC,'exact',side_effect=AssertionError('private source read')):
            with self.assertRaises(B.PC.Hold):MW.reject_unqualified_prop_sources(m,[dict(id=k) for k in MW.ROLES])
        A['rendered']['kind']='rendered'
        with self.assertRaises(ValueError):MW.reject_unqualified_prop_sources(m,[dict(id=k) for k in MW.ROLES])
if __name__=='__main__':unittest.main()
