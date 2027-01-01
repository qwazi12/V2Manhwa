"""Design raster provenance/complete candidate pack data controls. No real
media created, decoded or copied; malformed nonplayable bytes only."""
import copy,sys,tempfile,unittest,importlib.util
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT),str(ROOT/'studio')]
from assets import design_returns as R,design_dispatch as D
from finish import art_dispatch as AD
_s=importlib.util.spec_from_file_location('design_fixture',ROOT/'regress/f_design_dispatch.py');F=importlib.util.module_from_spec(_s);_s.loader.exec_module(F)

class Tests(unittest.TestCase):
    def test_exact_identity(self):
        a,d,jobs=F.authret();j=jobs['jobs'][0]
        self.assertEqual(R.job_for(jobs,j['id']),j)
        raw=R.declaration(j,'raw-candidate');orig=R.original_declaration(j,'derived-return')
        self.assertEqual(raw['draws'],orig['draws']);self.assertEqual(raw['draws']['actor'],'actor')
        self.assertNotIn('frames',raw);self.assertNotIn('shot',raw);self.assertEqual(raw['draws']['item'],j['id'])
        self.assertEqual(orig['kind'],R.SOURCE_KIND)
    def test_wrong_role_or_duplicate(self):
        a,d,jobs=F.authret();j=jobs['jobs'][0];b=F.fixture.pin('batch',D.RETURN_KIND)
        r=F.fixture.pin('raw',D.RAW_KIND);measure=dict(sha256=r['sha256'],canvas=j['canvas'],decoded_pixel_sha256='2'*64)
        with self.assertRaises(ValueError):R.complete_document(a['job_set'],jobs,[(b,[(j,r,measure)])])
        rows=[]
        for n,j in enumerate(jobs['jobs']):
            r=F.fixture.pin('raw-'+str(n),D.RAW_KIND,sha=('%064x'%(n+1)))
            measure=dict(sha256=r['sha256'],canvas=j['canvas'],decoded_pixel_sha256=('%064x'%(n+100)))
            rows.append((j,r,measure))
        pack=R.complete_document(a['job_set'],jobs,[(b,rows)])
        self.assertEqual(len(pack['items']),len(jobs['jobs']));self.assertFalse(pack['art_approved'])
        bad=copy.deepcopy(rows);bad[1][2]['decoded_pixel_sha256']=bad[0][2]['decoded_pixel_sha256']
        with self.assertRaises(ValueError):R.complete_document(a['job_set'],jobs,[(b,bad)])
        with self.assertRaises(ValueError):R.complete_document(a['job_set'],jobs,[(b,rows+[rows[0]])])
    def test_actual_byte_scope_wrong_side(self):
        a,d,jobs=F.authret();j=jobs['jobs'][0];x=d['files'][0]
        terminal=dict(format=F.PC.RECEIPT_EVIDENCE,status='completed',**{k:a[k] for k in ('project','authorization_sha256','provider_request_sha256','adapter','executable_sha256','command_sha256')},attempt_id=a['reservation']['attempt_id'],files=[{k:x[k] for k in ('job','canvas','sha256','bytes')}])
        charge=dict(format='provider-art-charge-1',status='completed',attempt_id=a['reservation']['attempt_id'],charged_micro=1,**{k:a[k] for k in ('project','authorization_sha256','provider_request_sha256')})
        raw=dict(kind=D.RAW_KIND,draft=False,draws=R.draws(j),sha256=x['sha256'],shot=None,frames=None)
        self.assertEqual(R.byte_binding(raw,j,a,terminal,charge,x['bytes']),terminal['files'][0])
        raw['draws']['side']='R' if raw['draws']['side']!='R' else 'L'
        with self.assertRaises(ValueError):R.byte_binding(raw,j,a,terminal,charge,x['bytes'])
    def test_no_media_without_approval(self):
        with self.assertRaises(ValueError):R.stage_original(None,None,None,[],[],None,{})
        with self.assertRaises(ValueError):R.stage_raw(None,None,None,[],[],None,{})
        self.assertFalse(R.stage_metadata(None,None,None,[],[],None,{},mode='design-candidate-pack',code_only=True)['provider_authorized'])
    def test_nonplayable_bytes_refused_before_decode(self):
        _,_,jobs=F.authret()
        with tempfile.TemporaryDirectory() as tmp:
            p=Path(tmp).resolve()/'not-media.png';p.write_bytes(b'not a PNG')
            with self.assertRaises(ValueError):R.measure_png(p,jobs['jobs'][0])
    def test_no_enrolled_return_readback(self):
        from studio.art_terminal_verifier import read_design_return_source
        a,d,jobs=F.authret()
        with self.assertRaises((ValueError,AttributeError)):read_design_return_source(None,a,{},{})

if __name__=='__main__':unittest.main()
