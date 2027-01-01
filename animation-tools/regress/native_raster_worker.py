"""Pure original numerical metadata and staging path tests. NO PNG encoding,
pixel file, media execution, real signatures or production authorization."""
import copy,os,sys,tempfile,unittest
from pathlib import Path
R=Path(__file__).resolve().parents[1];sys.path[:0]=[str(R),str(R/'studio'),str(R/'regress'),str(R/'render')]
from render import native_raster_worker as W
from regress.native_raster_plan import fixture,pin
from finish import production_cels as PC
from manifest import Manifest
from unittest.mock import patch
H='1'*64;H2='2'*64
def controls(complete=False):
    q,M,X,P,C,o,rr,ret,plates,_=fixture()
    if complete:q['layers'].remove('fx');P['layers']=[x for x in P['layers'] if x['id']!='fx']
    F=dict(movement=M,xsheet=X,layerplan=P,camera=C);entries=W.native(q,F);qref=pin('req','renderrequest');sources=[]
    by={x['job']:x for x in rr}
    for j in o['jobs']:
        x=by[j['id']];r=dict(operation='COPY_FULL_CANVAS_RGBA',source=dict(kind='part',cel=x['cel'],return_set=ret,job=j['id'],decoded_bgra_sha256=x['measurements']['decoded_bgra_sha256']))
        s=W.spec(qref,r,W.part_uses(q,F,entries,j));sources.append((s,dict(pin(s['id'],'bloodshot-raster'),draft=False)))
    if complete:
        ii={x['i'] for v in q['rates'].values() for x in v['frames']}
    else:ii={0}
    for i in sorted(ii):
        p=dict(guide_shot='s',guide_i=i,size=q['size'],role='background-only',actor_placeholders=False)
        r=dict(operation='COPY_OR_ADD_OPAQUE_ALPHA',source=dict(kind='background',plate=pin('plate-'+str(i),'plate'),catalog=pin('catalog','background-plate-catalog')))
        s=W.spec(qref,r,W.plate_uses(q,entries,p));sources.append((s,dict(pin(s['id'],'bloodshot-raster'),draft=False)))
    return q,F,sources,o
class Tests(unittest.TestCase):
    def test_recipe_exact_pair(self):
        q,F,rows,o=controls()
        for s,a in rows:
            kinds={p['kind'] for p in s['parents']}
            self.assertIn(kinds,({'renderrequest','production-cel','production-cel-return-set'},{'renderrequest','plate','background-plate-catalog'}))
            self.assertNotIn('native-raster-plan',kinds)
            self.assertTrue(s['path'].startswith('rasters/native-raster-'))
    def test_incomplete_ledger_blocked(self):
        q,F,rows,o=controls()
        with self.assertRaisesRegex(PC.Hold,'19 required'):W.ledger_recipe(q,F,rows)
    def test_complete_hypothetical_ledger(self):
        q,F,rows,o=controls(True);d,s=W.ledger_recipe(q,F,rows)
        self.assertEqual(d['request'],q['id']);self.assertEqual(len(s),len(rows))
        for r in q['rates']:self.assertEqual(len(d['rates'][r]),q['rates'][r]['frames_n'])
        self.assertEqual(len({d['rates'][r][0]['layers'][1]['raster']['id'] for r in q['rates']}),1)
    def test_missing_duplicate_and_foreign(self):
        q,F,rows,o=controls(True)
        with self.assertRaises(PC.Hold):W.ledger_recipe(q,F,rows[:-1])
        with self.assertRaisesRegex(ValueError,'duplicate'):W.ledger_recipe(q,F,rows+[rows[0]])
        rows[0][1]['draft']=True
        with self.assertRaisesRegex(ValueError,'draft'):W.ledger_recipe(q,F,rows)
    def test_wrong_job_clock(self):
        q,F,rows,o=controls();j=copy.deepcopy(o['jobs'][0]);j['uses'][0]['i']=999
        with self.assertRaisesRegex(ValueError,'native part'):W.part_uses(q,F,W.native(q,F),j)
    def test_wrong_palette_guide(self):
        q,F,rows,o=controls()
        p=dict(guide_shot='s',guide_i=999,size=q['size'],role='background-only',actor_placeholders=False)
        with self.assertRaisesRegex(ValueError,'exact requested'):W.plate_uses(q,W.native(q,F),p)
    def test_raster_source_alias(self):
        q,F,rows,o=controls(True)
        s,a=copy.deepcopy(rows[0]);s['uses'][0]['layer']='bg';rows[0]=(s,a)
        with self.assertRaisesRegex(ValueError,'wrong source'):W.ledger_recipe(q,F,rows)
    def test_code_only_no_media(self):
        with patch.object(W,'stage_scope',side_effect=AssertionError('must not read or stage media')),patch.object(W,'encode_recipe',side_effect=AssertionError('must not encode')):
            for call in (W.staged_recipe,W.staged_ledger):
                with self.assertRaisesRegex(ValueError,'code-only'):call(None,None,None,[],[],None,{})
    def test_atomic_metadata_path_no_pixels(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d).resolve();m=Manifest(root/'manifest.json',project='original');dest=root/'.staging'/f'run-{os.getpid()}'/'ledger-1';dest.mkdir(parents=True)
            with self.assertRaisesRegex(ValueError,'unsafe'):W.atomic_stage(m,dest,'../wrong.json',b'{}')
            f=W.atomic_stage(m,dest,'ledger.json',b'{"test":true}')
            self.assertEqual(f.read_bytes(),b'{"test":true}')
            with self.assertRaisesRegex(ValueError,'empty'):W.atomic_stage(m,dest,'ledger.json',b'{}')
    def test_actual_unsigned_source_refused(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d).resolve();m=Manifest(root/'manifest.json',project='original');(root/'input.json').write_text('{}');m.register('req','renderrequest','input.json')
            dest=root/'.staging'/f'run-{os.getpid()}'/'raster-1';dest.mkdir(parents=True)
            with patch.object(W,'encode_recipe',side_effect=AssertionError('must not encode')):
                with self.assertRaises((PC.Hold,ValueError)):W.staged_recipe(m,R,{'name':'original'},['req'],[],dest,{},code_only=False)
            self.assertEqual(list(dest.iterdir()),[])
if __name__=='__main__':unittest.main()
