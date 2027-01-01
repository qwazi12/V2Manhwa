"""Pure rank pass matrices and source/clock metadata tests; no media."""
import sys,unittest,copy,tempfile
from pathlib import Path
import numpy as np
ROOT=Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT),str(ROOT/'studio'),str(ROOT/'regress')]
from render import depth_rank_consumer as C,native_occlusion_record as N,native_occlusion as O
from regress.native_occlusion import scene,run
from regress.native_raster_worker import controls
from regress.native_raster_plan import pin
from finish import background_observation as V,production_cels as PC
from manifest import Manifest
from gateset import Ctx
from unittest.mock import patch

def sample(depth=(2.,2.1)):
    x=scene(depth=depth,alpha=128);r=run(x);L,g,ls,out,m,a,req,ob=x
    passes,owners=N.depth_passes({**O.env_layers(g,ls),'actor:left:torso':a},r)
    qref=pin('req','renderrequest');oref=pin('occlusion',N.KIND)
    e=dict(lineage=dict(request=qref,observation=oref,scope=out['target']),layers=r['layer_ids'],
        display_known_sha256=V.digest(r['display_known']),rgba_sha256=V.digest(r['rgba']),
        unresolved_pixels=int(r['ambiguous_or_unknown'].sum()),holds=['independent observer missing'],
        passes=[dict(rank=i,rgba_sha256=V.digest(a),ownership_sha256=V.digest(b.astype('<i4'))) for i,(a,b) in enumerate(zip(passes,owners))])
    key=dict(rate='24',n=out['target']['frame'],i=out['target']['i'],shot=out['target']['shot'])
    rows=[];records={};actual={}
    for j,z in enumerate(e['passes']):
        s=C.rank_spec(qref,oref,key['rate'],key['n'],key['i'],key['shot'],z);rid=s['id']
        a=dict(pin(rid,C.RASTER),draft=True,shot=key['shot'],frames=[key['i'],key['i']],draws={k:s[k] for k in ('rate','n','i','rank')},parents=[{'id':qref['id']},{'id':oref['id']}])
        rows.append(dict(rank=j,raster=C.pin(a)));records[rid]=a;actual[rid]=passes[j]
    return qref,oref,key,e,rows,records,actual,owners

class Test(unittest.TestCase):
    def test_independent_rank_replay(self):
        for z in [(2.,2.1),(4.,4.1),(2.9,3.1)]:
            r=C.frame_recipe(*sample(z))
            self.assertTrue(r['holds']);self.assertEqual(r['rate'],'24')
    def test_rank_raster_swap(self):
        q,o,k,e,rows,records,actual,owners=sample();rows[0]['raster']['sha256']='0'*64
        with self.assertRaisesRegex(PC.Invalid,'stale/foreign'):C.frame_recipe(q,o,k,e,rows,records,actual,owners)
    def test_rank_pixels_changed(self):
        q,o,k,e,rows,records,actual,owners=sample();a=actual[rows[0]['raster']['id']];a[0,0,0]^=1
        with self.assertRaisesRegex(PC.Invalid,'pixels or independent ownership'):C.frame_recipe(q,o,k,e,rows,records,actual,owners)
    def test_wrong_owner_map(self):
        q,o,k,e,rows,records,actual,owners=sample();owners[0][0,0]=2
        with self.assertRaisesRegex(PC.Invalid,'independent ownership'):C.frame_recipe(q,o,k,e,rows,records,actual,owners)
    def test_wrong_clock(self):
        q,o,k,e,rows,records,actual,owners=sample();k['i']+=1
        with self.assertRaisesRegex(PC.Invalid,'another frame'):C.frame_recipe(q,o,k,e,rows,records,actual,owners)
    def test_fixed_order_refused(self):
        q,o,k,e,rows,records,actual,owners=sample();rows.reverse()
        with self.assertRaisesRegex(PC.Invalid,'order changed'):C.frame_recipe(q,o,k,e,rows,records,actual,owners)
    def test_wrong_production_kind(self):
        q,o,k,e,rows,records,actual,owners=sample();records[rows[0]['raster']['id']]['draft']=False
        with self.assertRaisesRegex(PC.Invalid,'draft role'):C.frame_recipe(q,o,k,e,rows,records,actual,owners)
    def test_native_multirate_mapping(self):
        q,F,_,_=controls(True);q['size']=[16,9]
        want=C.expected_frames(q,F);rows={}
        for key,f in want.items():
            rate,n=key;rows[key]=dict(**f,passes=[dict(rank=0,raster=pin('rank-'+rate+'-'+str(n),C.RASTER))],rgba_sha256='1'*64,unresolved_pixels=0,holds=[])
        d=C.hybrid2_mapping(q,F,rows)
        self.assertEqual(set(d['rates']),set(q['rates']))
        for rate,z in d['rates'].items():
            self.assertEqual(sum(len(c['commands']) for c in z['chunks']),q['rates'][rate]['frames_n'])
            self.assertEqual(z['chunks'][0]['commands'][0]['draw'],[1,1,960,540,0,0,1,0,1,0])
        self.assertFalse(d['production_eligible'])
        with patch.object(C.BS,'MAX_IMAGES',2):
            chunks=C.hybrid2_mapping(q,F,rows)
        for rate,z in chunks['rates'].items():
            self.assertTrue(all(len(c['slots'])<=2 for c in z['chunks']))
            self.assertEqual([f['n'] for c in z['chunks'] for f in c['commands']],list(range(z['frames_n'])))
        partial=dict(rows);partial.pop(next(iter(partial)))
        with self.assertRaisesRegex(PC.Invalid,'coverage'):C.hybrid2_mapping(q,F,partial)
    def test_rank_gate_missing(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp);m=Manifest(root/'manifest.json',project='original');p=root/'rank.json';p.write_text('{}');m.register('rank',C.RASTER,'rank.json',draft=True)
            c=Ctx(ROOT,{'name':'original'},p,m=m,id='rank')
            f=C.rank_gate(c)
            self.assertEqual(f[0]['verdict'],'FAIL');self.assertEqual(f[0]['rule'],C.RASTER_RULE)
    def test_actual_source_role_proof(self):
        # Real manifest lineage with metadata placeholders; not real pixels,
        # approval, returned art or renderer proof.
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp);m=Manifest(root/'manifest.json',project='original')
            def reg(id,kind,parents=()):
                (root/(id+'.json')).write_text('{}');m.register(id,kind,id+'.json',parents)
            reg('q','renderrequest');reg('p',N.ER.KIND);reg('e',N.EV.KIND)
            reg('cel',PC.CEL_KIND);reg('ret',PC.RETURN_KIND);reg('raw','bloodshot-raster',['q','cel','ret'])
            reg('cover',N.COVER,['q','raw']);reg('depth',N.DEPTH,['q','raw','cover'])
            reg('obs',N.KIND,['q','p','e','raw','cover','depth'])
            rec={i:(m.file(i),a) for i,a in m.d['artifacts'].items()};p=lambda i:C.pin(rec[i][1])
            expected=dict(lineage=dict(request=p('q'),package=p('p'),environment_observation=p('e'),actor_sources={'arm':dict(raster=p('raw'),coverage=p('cover'),depth=p('depth'),recipe='3'*64)},scope={},observation=p('obs')))
            self.assertTrue(PC.hx(C.rank_source_lineage(m,rec,p('q'),p('obs'),expected)))
            m.register('raw','bloodshot-raster','raw.json',['q'])
            m.register('cover',N.COVER,'cover.json',['q','raw']);m.register('depth',N.DEPTH,'depth.json',['q','raw','cover'])
            m.register('obs',N.KIND,'obs.json',['q','p','e','raw','cover','depth'])
            rec={i:(m.file(i),a) for i,a in m.d['artifacts'].items()}
            expected['lineage']['actor_sources']['arm'].update(raster=p('raw'),coverage=p('cover'),depth=p('depth'))
            expected['lineage']['observation']=p('obs')
            with self.assertRaisesRegex(PC.Invalid,'production BSR/RPV'):C.rank_source_lineage(m,rec,p('q'),p('obs'),expected)
    def test_actual_unsigned_request_refused(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp);m=Manifest(root/'manifest.json',project='original');p=root/'q.json';p.write_text('{}');m.register('q','renderrequest','q.json')
            c=Ctx(ROOT,{'name':'original'},p,m=m,id='q')
            with self.assertRaises(PC.Hold):C.verified_request(m,c,{'q':(p,m.d['artifacts']['q'])},'q')
    def test_registered_missing(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp);m=Manifest(root/'manifest.json',project='original');p=root/'ledger.json';p.write_text('{}');m.register('ledger',C.KIND,'ledger.json',draft=True)
            c=Ctx(ROOT,{'name':'original'},p,m=m,id='ledger')
            with patch.object(C.RPV,'decode_image',side_effect=AssertionError('must not decode')):
                f=C.gate(c)
            self.assertEqual(f[0]['verdict'],'FAIL');self.assertIn('exact selected',f[0]['observed'])
    def test_export_held(self):
        with patch.object(C,'inspect',return_value=({'holds':['backend unproven']},{})):
            with self.assertRaises(PC.Hold):C.export_mapping(None)
if __name__=='__main__':unittest.main()
