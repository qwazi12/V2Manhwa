"""Pure numerical original fixture, no images written or render/model invoked."""
import sys,unittest,copy
from pathlib import Path
R=Path(__file__).resolve().parents[1];sys.path[:0]=[str(R),str(R/'regress'),str(R/'render')]
from render import native_raster_plan as N
from finish import production_cels as PC,cel_on_record as CEL
from e5_render_on_record import Fixture
H='1'*64;H2='2'*64
def pin(i,k):return dict(id=i,kind=k,version=1,fp=H,sha256=H2)
def qpin(i,k):
    x=pin(i,k);x['fingerprint']=x.pop('fp');return x
def fixture():
    f=Fixture();q=f.q;q['format']='render-1';M,X,P=f.F['movement'],f.F['xsheet'],f.F['layerplan'];P['size']=q['size']
    q['inputs']={k:qpin(k,v) for k,v in [('movement','motion'),('xsheet','xsheet'),('camera','camera'),('layerplan','picture-plan')]}
    q['inputs']['designs']=[qpin('pack','asset-pack')]
    C=dict(samples={'s':[dict(i=i,matrix=[[20,0,16,0],[0,20,9,0],[0,0,1,0]]) for i in range(20)]})
    jobs={}
    for r,E in P['expected'].items():
        for e,x in zip(E,X['rates'][r]['frames']):
            for p in e['parts']:
                j=dict(actor='h',side='L',part=p['name'],layer=p['layer'],shot=e['shot'],i=e['i'],drawn_i=p['drawn_i'],drawing=x['show']['h'],state=p['state'],expected=p,canvas=q['size'],camera=C['samples']['s'][e['i']]['matrix'],disposition='TRANSPARENT_ONLY' if p['state']=='out' else 'PAINT_CANDIDATE')
                jid=PC.digest(j)
                jobs.setdefault(jid,dict(j,id=jid,uses=[]))['uses'].append(dict(rate=r,frame=e['n'],i=e['i'],shot=e['shot']))
    inputs={k:N.norm(q['inputs'][v]) for k,v in [('motion','movement'),('xsheet','xsheet'),('plan','layerplan'),('camera','camera')]}
    n=dict(format=CEL.JOBS,version=CEL.RULES,inputs=inputs,shots=pin('shots','data'),painter_model=pin('model','data'),packs={'h':pin('pack','asset-pack')},jobs=list(jobs.values()),
        authority='DIAGNOSTIC_NUMERIC_GUIDE_ONLY',production_eligible=False,provider_authorized=False,
        limitations=['native motion/camera artistic and physical approval not asserted','source shot reference and unseen material must be independently reviewed','legacy whole-actor art_worker request is not a native part-cel adapter'])
    order=PC.recipe(n,list(inputs.values()),[])
    rr=[dict(job=jid,cel=pin('cel-'+jid,PC.CEL_KIND),measurements={'decoded_bgra_sha256':H}) for jid in jobs]
    p=dict(asset=pin('plate','plate'),catalog=pin('catalog','background-plate-catalog'),plate=dict(guide_shot='s',guide_i=0,size=q['size'],role='background-only',actor_placeholders=False))
    return q,M,X,P,C,order,rr,pin('return',PC.RETURN_KIND),[p],{}
class Tests(unittest.TestCase):
    def test_full_roster(self):
        a=fixture();d=N.compile_recipe(*a);self.assertEqual(d['uses_n'],55)
        self.assertEqual(d['blocked_uses'],19) # FX every frame, background except 3 shared first frames
        self.assertFalse(d['production_eligible']);self.assertFalse(d['raster_execution_verified'])
        for r in ('24','48','60'):
            self.assertEqual(d['rates'][r][0]['order'],['bg','out','far','near','fx'])
            self.assertEqual(d['rates'][r][0]['layers'][0]['status'],'SOURCE_IDENTIFIED')
        ids=[d['rates'][r][0]['layers'][1]['materialization_id'] for r in ('24','48','60')]
        self.assertEqual(len(set(ids)),1)
        # Held same actor drawing at a different camera/tick is a different job.
        self.assertNotEqual(d['rates']['48'][0]['layers'][1]['job'],d['rates']['48'][1]['layers'][1]['job'])
    def test_actual_materialization_scope(self):
        d=N.compile_recipe(*fixture());l=dict(request=d['request'],mode='FULL_CANVAS_PREMATTED',rates={})
        for r,rows in d['rates'].items():
            l['rates'][r]=[dict(n=f['n'],i=f['i'],shot=f['shot'],show=f['show'],layers=[dict(id=x['id'],raster={'id':f'{r}-{f["n"]}-{x["id"]}','sha256':H},**({'drawn_i':x['drawn_i']} if x['kind']=='part' else {})) for x in f['layers']]) for f in rows]
        self.assertEqual(len(N.materialization_roster(d,l)),d['uses_n'])
        for mut in (lambda a:a['rates']['24'].pop(),lambda a:a['rates']['24'][0]['layers'].pop(),lambda a:a['rates']['24'][0].update(i=999),lambda a:a.update(request='foreign')):
            bad=copy.deepcopy(l);mut(bad)
            with self.assertRaises(ValueError):N.materialization_roster(d,bad)
    def test_missing_returns(self):
        a=list(fixture());a[6]=[];a[7]=None;d=N.compile_recipe(*a)
        self.assertEqual(d['blocked_uses'],52)
        self.assertIsNone(d['rates']['24'][0]['layers'][3]['source'])
        self.assertIn('sentinel',d['rates']['24'][0]['layers'][3]['reason'])
    def test_partial_return(self):
        a=list(fixture());a[6]=a[6][:-1]
        with self.assertRaisesRegex(ValueError,'partial'):N.compile_recipe(*a)
    def test_foreign_job(self):
        a=list(fixture());a[5]['jobs'][0]['actor']='alien'
        with self.assertRaises(ValueError):N.compile_recipe(*a)
    def test_stale_camera(self):
        a=list(fixture());a[4]=copy.deepcopy(a[4]);a[4]['samples']['s'][0]['matrix'][0][0]+=1
        with self.assertRaisesRegex(ValueError,'camera differs'):N.compile_recipe(*a)
    def test_foreign_pack(self):
        a=list(fixture());a[0]['inputs']['designs'][0]['sha256']='0'*64
        with self.assertRaisesRegex(ValueError,'pack roster'):N.compile_recipe(*a)
    def test_missing_plate(self):
        a=list(fixture());a[8]=[];d=N.compile_recipe(*a)
        self.assertEqual(d['blocked_uses'],22)
    def test_candidate_cannot_replace_missing(self):
        a=list(fixture());a[9]={('24',1,'bg'):dict(ref=pin('preflight','background-projection-preflight'),authority='ADVISORY_ONLY_NOT_RASTER')}
        d=N.compile_recipe(*a);v=d['rates']['24'][1]['layers'][0];self.assertEqual(v['status'],'BLOCKED');self.assertIsNone(v['source']);self.assertIsNotNone(v['candidate'])
    def test_wrong_candidate_role(self):
        a=list(fixture());a[9]={('24',0,'far'):dict(ref=pin('preflight','background-projection-preflight'))}
        with self.assertRaisesRegex(ValueError,'cannot replace'):N.compile_recipe(*a)
    def test_extra_candidate(self):
        a=list(fixture());a[9]={('24',999,'bg'):dict(ref=pin('preflight','background-projection-preflight'))}
        with self.assertRaisesRegex(ValueError,'unused/foreign'):N.compile_recipe(*a)
if __name__=='__main__':unittest.main()
