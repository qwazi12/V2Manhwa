"""Pure component catalogue recipe from numeric fixture candidate records.
No bitmap creation, decoding, copying or provider."""
import copy,sys,unittest
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT),str(ROOT/'studio')]
from assets import component_catalog as C,component_jobs as CJ,design_returns as DR,design_dispatch as DD
import f_component_jobs as F

def data():
    S,K,D,O,A,I,pins,refs=F.data();jobs=CJ.recipe(S,K,D,O,A,I,pins,refs)
    pp=dict(pins,jobs=F.pin('jobs',DD.JOB_KIND),pack=F.pin('pack',DR.PACK_KIND))
    items=[];observed=[]
    for n,j in enumerate(jobs['jobs']):
        raw=F.pin('raw-'+str(n),DD.RAW_KIND,sha='%064x'%(n+1000));pix='%064x'%(n+2000)
        items.append(dict(job=j['id'],subject=j['subject'],role=j['role'],state=j['state'],raw=raw,measurement=dict(sha256=raw['sha256'],decoded_pixel_sha256=pix,canvas=j['canvas'],channels=4,visible_pixels=100)))
        observed.append(dict(job=j['id'],raw=raw,role=j['role'],side=j['side'],view=j['view'],decoded_pixel_sha256=pix,anchor_xy=[10,10],reason='synthetic observed control',source_roles=j['component']['source_roles']))
    pack=dict(format=DR.PACK_FORMAT,job_set=pp['jobs'],items=items,art_approved=False)
    obs=dict(format=C.OBS,pack=pp['pack'],job_set=pp['jobs'],items=observed)
    return jobs,pack,obs,S,K,D,pp
class Tests(unittest.TestCase):
    def test_complete_recipe(self):
        args=data();j=args[0];d=C.recipe(*args)
        self.assertEqual(len(d['multiview']['entries']),len(j['jobs']))
        self.assertEqual(len(d['base_catalog']['body']),len(args[4]['parts']))
        self.assertEqual(len(d['base_catalog']['feet']),4)
        self.assertFalse(d['art_approved']);self.assertNotIn('approval',d['base_catalog'])
        self.assertTrue(all('observed_foot' in x['component'] for x in d['multiview']['entries'] if x['role'].startswith('component-foot:')))
    def test_wrong_role_or_pixels(self):
        for mut in (lambda a:a[2]['items'].pop(),lambda a:a[2]['items'][0].update(view='foreign'),lambda a:a[1]['items'][0]['measurement'].update(channels=3),lambda a:a[2]['items'][0].update(raw=F.pin('foreign',DD.RAW_KIND)),lambda a:a[2]['items'][0].update(anchor_xy=[99999,0])):
            a=data();mut(a)
            with self.assertRaises(ValueError):C.recipe(*a)
    def test_duplicate_pixels_rejected(self):
        a=data();p=a[1]['items'][0]['measurement']['decoded_pixel_sha256'];a[1]['items'][1]['measurement']['decoded_pixel_sha256']=p;a[2]['items'][1]['decoded_pixel_sha256']=p
        with self.assertRaises(ValueError):C.recipe(*a)
if __name__=='__main__':unittest.main()
