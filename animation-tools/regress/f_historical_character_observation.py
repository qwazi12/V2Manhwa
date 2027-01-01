"""Actual current historical geometry constructors on numeric metadata only.
No media, provider, decoder or observer invocation."""
import sys,copy,unittest
from pathlib import Path
from unittest.mock import patch
R=Path(__file__).resolve().parents[1];sys.path[:0]=[str(R/'studio'),str(R),str(R/'character')]
from assets import historical_character_observation as A,historical_character_archive as H,historical_character_readoption as HCR,design_view_materialization as VM,component_jobs as CJ
from motion import worker as W
import f_design_adoption as F, f_component_jobs as FC
class Tests(unittest.TestCase):
    def data(self):
        o,p,j,f=F.data();wp=F.pin('historical-jobs',HCR.KIND);ap=F.pin('historical-archive',H.ARCHIVE);rows=[];jobs=[]
        for x,z,jr in zip(p['items'],o['roles'],j['jobs']):
            raw=dict(x['raw'],kind=H.CANDIDATE);z=dict(z,raw=raw);role=dict(kind='design-view-materialized',role=x['role'],side=None,view=None)
            q=dict(candidate=raw,role=role,current_source_spans=jr['source_spans'],independent_review_required=True,prior_measurements_accepted=False);q['job']=W.sha(W.canon(q));z['job']=q['job'];jobs.append(q)
            rows.append((dict(observation=z,measurement=x['measurement']),q))
        WO=dict(format=HCR.RULES,archive=ap,entity=o['canonical_entity'],actor=o['actor'],state=o['state'],jobs=jobs,missing_current_roles=[],art_approved=False,production_release=False)
        glob=dict(format=A.GLOBAL,work_orders=wp,**{k:o[k] for k in ('version','level','calibration','geometry','palette_samples')})
        return WO,wp,glob,rows,f
    def test_current_c2_constructor_and_binding(self):
        WO,wp,g,rows,f=self.data();obs,recipe=A.c2_shape(WO,wp,g,rows,f)
        self.assertEqual(recipe['job_set'],wp);self.assertEqual(recipe['pack'],WO['archive']);self.assertTrue(all(x['raw']['kind']==H.CANDIDATE for x in recipe['bindings']));self.assertFalse(recipe['art_approved']);self.assertNotIn('approval',recipe['design_set'])
        b=recipe['bindings'][0];self.assertEqual(VM.binding(recipe,b['file'],b['raw']),b)
        with self.assertRaises(ValueError):VM.binding(dict(recipe,job_set=F.pin('fake','design-art-job-set')),b['file'],b['raw'])
        for bad in ('palette','calibration','missing'):
            WO,wp,g,rows,f=self.data()
            if bad=='palette':g['palette_samples'][0]['rgb']=[0,0,0]
            if bad=='calibration':f['facts']=[]
            if bad=='missing':rows.pop()
            with self.assertRaises(ValueError):A.c2_shape(WO,wp,g,rows,f)
    def test_individual(self):
        WO,wp,g,rows,f=self.data();d,x=next((d,x) for d,x in rows if x['role']['role'].startswith('foot:'));o=d['observation']
        raw=dict(format=A.INPUT,work_orders=wp,job=x['job'],candidate=x['candidate'],canvas=[640,640],role_observation=o,extra_landmarks=dict(ankle=[1,1],heel=[2,2],toe=[3,3]),component_job_set=None)
        self.assertEqual(A.input_shape(WO,wp,x,raw)[0],o)
        for key,v in (('candidate',{'id':'foreign'}),('extra_landmarks',{'ankle':[1,1]}),('job','foreign'),('canvas',[0,0])):
            with self.assertRaises(ValueError):A.input_shape(WO,wp,x,dict(raw,**{key:v}))
        bad=copy.deepcopy(raw);bad['role_observation']['sources'][0]['panel']='other'
        with self.assertRaises(ValueError):A.input_shape(WO,wp,x,bad)
    def test_component_geometry_without_provider(self):
        S,K,D,O,f,I,pins,refs=FC.data();I.pop('model');I['format']=CJ.HISTORICAL_INTENT
        got=CJ.recipe(S,K,D,O,f,I,pins,refs,historical=True);self.assertEqual(got['format'],A.GEOM_RULE);self.assertIsNone(got['model']);self.assertFalse(got['provider_authorized'])
        with self.assertRaises(ValueError):CJ.recipe(S,K,D,O,f,dict(I,model={'provider':'fake'}),pins,refs,historical=True)
        with self.assertRaises(ValueError):CJ.recipe(S,K,D,O,f,I,pins,refs)
    def test_current_c3_constructor(self):
        S,K,D,O,f,I,pins,refs=FC.data();I.pop('model');I['format']=CJ.HISTORICAL_INTENT;J=CJ.recipe(S,K,D,O,f,I,pins,refs,historical=True)
        wp=F.pin('historical-jobs',HCR.KIND);jp=F.pin('geometry',A.GEOM);rows=[]
        for n,j in enumerate(J['jobs']):
            raw=F.pin('hist-'+str(n),H.CANDIDATE,'%064x'%(n+1000));pix='%064x'%(n+2000);role=dict(kind='component-materialized',role=j['role'],side=j['side'],view=j['view'])
            x=dict(candidate=raw,role=role);o=dict(job=j['id'],raw=raw,role=j['role'],side=j['side'],view=j['view'],decoded_pixel_sha256=pix,anchor_xy=[10,10],reason='synthetic observed geometry control',source_roles=j['component']['source_roles'])
            rows.append((dict(observation=o,component_job_set=jp,measurement=dict(sha256=raw['sha256'],decoded_pixel_sha256=pix,canvas=j['canvas'],channels=4,visible_pixels=100)),x))
        obs,recipe=A.c3_shape({},wp,jp,J,S,K,D,rows,pins['sheet'],pins['skeleton'])
        self.assertEqual(recipe['multiview']['candidate_pack'],wp);self.assertTrue(all(e['raw']['kind']==H.CANDIDATE for e in recipe['multiview']['entries']));self.assertFalse(recipe['art_approved']);self.assertNotIn('approval',recipe['base_catalog'])
        with self.assertRaises(ValueError):A.c3_shape({},wp,jp,J,S,K,D,rows[:-1],pins['sheet'],pins['skeleton'])
        bad=copy.deepcopy(rows);bad[0][0]['observation']['source_roles']=[]
        with self.assertRaises(ValueError):A.c3_shape({},wp,jp,J,S,K,D,bad,pins['sheet'],pins['skeleton'])
    def test_no_signed_media_no_read(self):
        with patch.object(A.CW,'selected_tree') as read,patch.object(A,'actual_pixels') as pixels:
            for mode in A.MODES:
                for yes in (False,True):
                    with self.assertRaises(ValueError):A.stage(None,None,None,[],[],None,{},mode=mode,approved_media=yes)
            read.assert_not_called();pixels.assert_not_called()
    def test_relevant_source_extension(self):
        pin={'id':'intent','version':1};base=dict(identity={'project':'p'},inputs=[pin]);m=type('M',(),{'source_ok':lambda s:True,'source_scope':lambda s:base,'d':{'source':{'by':'owner','key_id':'key'}}})();rec={'intent':(None,{'parents':[],'kind':'data'})}
        old=H.relevant_permission_digest(m,rec);base['inputs'].append({'id':'new-observation','version':1});self.assertEqual(H.relevant_permission_digest(m,rec),old)
        base['inputs'][0]['version']=2;self.assertNotEqual(H.relevant_permission_digest(m,rec),old)
        base['inputs'][0]['version']=3;self.assertNotEqual(H.relevant_permission_digest(m,rec),old) # reverted bytes but new immutable root version
        base['inputs'][0]['version']=1;m.d['source']['note']='changed rights';self.assertNotEqual(H.relevant_permission_digest(m,rec),old)
        m.d['source']['note']=None;m.d['source']['by']='other';self.assertNotEqual(H.relevant_permission_digest(m,rec),old)
        m.source_ok=lambda:False
        with self.assertRaises(ValueError):H.relevant_permission_digest(m,rec)
if __name__=='__main__':unittest.main()
