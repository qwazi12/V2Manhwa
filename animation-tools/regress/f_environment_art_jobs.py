"""Pure numeric/metadata only; no images/keys/provider/codec."""
import sys,copy,unittest
from pathlib import Path
from unittest.mock import patch
R=Path(__file__).resolve().parents[1];sys.path[:0]=[str(R),str(R/'regress')]
from e3_backgrounds import Fixtures
from world import environment_art_jobs as J,environment_art_dispatch as D,environment_art_returns as E
from studio import run as RUN,department_graph as DG,studio_app as APP
H='a'*64
class Tests(unittest.TestCase):
    def setUp(self):
        self.f=Fixtures('/tmp',None);self.ref=dict(id='source',version=1,sha256=H,fingerprint=H)
        self.proof={'claims':{'/locations/0/id':{'scope':[0,40],'value_sha256':H,'relation':'source-quote','evidence':{'artifact':self.ref,'unit':'u'}}}}
        for n,a in enumerate(self.f.l['anchors']):
            for k in ('id','surface','local'):
                self.proof['claims'][f'/anchors/{n}/{k}']=dict(scope=[0,40],value_sha256=J.SP.digest(a[k]),relation='engineering-assumption',evidence={'artifact':self.ref,'unit':'u'})
        self.stage={'things':[{'id':'cart','material':'wood','shape':{'width_m':.4}}]}
        self.tracks={'props':[{'id':'cart','samples':[{'i':i,'state':{'mode':'free','owner':None,'attachment':None,'source':'story'}} for i in range(41)]}]}
    def work(self):
        f=self.f;return J.recipe(f.m,f.c,f.p,f.l,self.proof,{},stage=self.stage,tracks=self.tracks)
    def test_work_exact_reuse(self):
        w=self.work();bg=[j for j in w['jobs'] if j['scope']['role']=='background'];props=[j for j in w['jobs'] if j['scope']['role']=='prop']
        self.assertEqual(len(bg),2);self.assertEqual(sum(len(j['uses']) for j in bg),22)
        self.assertEqual(sum(len(j['uses']) for j in props),22);self.assertTrue(all(j['scope']['prop']['owner'] is None for j in props))
        self.assertEqual(w,self.work())
    def test_missing_prop_material(self):
        self.stage['things'][0]['material']=None
        with self.assertRaisesRegex(ValueError,'material'):self.work()
    def test_missing_source(self):
        self.proof['claims'].clear()
        with self.assertRaisesRegex(ValueError,'sourced'):self.work()
    def dispatch(self):
        w=self.work();i=dict(format=D.INTENT,model=dict(provider='provider',model='model',version='one',adapter='adapter',tool='tool',executable_sha256=H),work_jobs=sorted(j['id'] for j in w['jobs']))
        return w,i
    def test_dispatch_exact(self):
        w,i=self.dispatch();a=D.recipe(w,self.ref,i,self.ref,[self.ref]);self.assertEqual(len(a['jobs']),len(w['jobs']));self.assertFalse(a['provider_authorized'])
        with self.assertRaisesRegex(ValueError,'source ref'):D.recipe(w,self.ref,i,self.ref,[])
    def test_dispatch_tamper(self):
        w,i=self.dispatch();w['jobs'][0]['scope']['palette']={}
        with self.assertRaisesRegex(ValueError,'edited'):D.recipe(w,self.ref,i,self.ref,[self.ref])
    def packet(self):
        w,i=self.dispatch();a=D.recipe(w,self.ref,i,self.ref,[self.ref]);jobs={j['id']:j for j in a['jobs']}
        p=dict(format=E.PACKET,job_set=self.ref,candidate_pack=self.ref,observations=[dict(job=id,raw=self.ref,use=j['uses'][0],surface_runs={},rgba_sha256=H,surface_rgba={},source_refs=j['guide']['source_refs'],landmarks=[dict(id=z['id'],object=z['object'],surface=z['surface'],status='OBSERVED_MATCH' if z['status']=='VISIBLE' else 'NOT_VISIBLE',pixel=z['pixel'] if z['status']=='VISIBLE' else None,patch_sha256=H if z['status']=='VISIBLE' else None,claims_sha256=J.SP.digest(z['claims'])) for z in j['guide']['landmark_checks']],review=dict.fromkeys(('source_design','palette_and_light','actor_prop_free','visible_surface_ownership'),'OBSERVED_MATCH')) for id,j in jobs.items()])
        return p,jobs
    def test_packet_scope(self):
        p,j=self.packet();self.assertEqual(set(E.packet_scope(p,self.ref,self.ref,j)),set(j))
        p['observations'][0]['review']['source_design']='UNKNOWN'
        with self.assertRaisesRegex(ValueError,'unresolved'):E.packet_scope(p,self.ref,self.ref,j)
    def test_no_media_scope(self):
        with patch.object(E.CW,'selected_tree') as r,patch.object(E.MA,'active') as ma:
            with self.assertRaises(ValueError):E.stage(None,None,None,[],[],None,{},mode=E.OBS,approved_media=False)
            ma.assert_not_called();r.assert_not_called()
    def test_route(self):
        for mode in RUN.ENV_ART_JOBS_MODES+RUN.ENV_ART_RETURN_MODES:
            p={'output_id':'asset'}
            if mode in E.MODES:p['job']=H
            if mode in (E.PLATE,E.PROP):p['use']=dict(rate='24',frame=0,i=0,shot='first',source_claims_sha256=H)
            worker,dep,outs=DG.declaration(mode,'stage',p)
            n=5 if mode in RUN.ENV_ART_JOBS_MODES or mode==E.CATALOG else 4 if mode==E.OBS else 7
            st=dict(id='stage',run=['{py}',worker,mode],inputs=[str(i) for i in range(n)],makes=outs)
            self.assertEqual(RUN.coordinator_mode(st),mode)
            if mode in RUN.ENV_ART_RETURN_MODES:
                with self.assertRaises(APP.Held):APP.verify_data_graph({'stages':[st]})
if __name__=='__main__':unittest.main()
