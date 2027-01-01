"""Pure source-role/profile and fail-before-read controls. No image/codec,
observer/model invocation, actual signing or media."""
import sys,unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch
R=Path(__file__).resolve().parents[1];sys.path[:0]=[str(R),str(R/'regress')]
from studio import run,production_contract as P,optical_profile as O,media_authority as MA
from assets import historical_character_archive as HA
from render import native_environment_package as NEP,environment_visual as EV,environment_recipe as ER,optical_metric_worker as OMW,native_occlusion_record as NOC
class Tests(unittest.TestCase):
    def test_native_optical_single_actual_package_existing_aggregate(self):
        for src,mode in (('typed-text','native-generated'),('chapter-package','native-generated'),('chapter-package','native-reuse')):
            q=P.requirements(src,'wordless',['actor'],[24,48,60],character_mode=mode,render_mode='optical')
            role=q['optical-environment-package']
            self.assertEqual(role.workers,(NEP.WORKER,));self.assertNotIn('optical-environment-package-intent',q);self.assertNotIn('optical-environment-props',q);self.assertNotIn('native-environment-surface-package',q)
            self.assertIn('environment-props',role.any_direct)
            if src=='typed-text':self.assertIn('source',role.direct);self.assertIn('source-normalized',role.direct)
            else:self.assertIn('chapter-panels',role.any_direct);self.assertIn('chapter-source-archives',role.any_direct)
            self.assertEqual(P.expected_coordinator('optical-environment-package',character_mode=mode,render_mode='optical'),NEP.MODE)
            self.assertIn('optical-environment-package',q['optical-environment-layer'].direct)
            self.assertIn('optical-environment-package',q['optical-environment-observation'].direct)
            self.assertIn('optical-environment-observation',q['optical-occlusion'].any_direct)
            self.assertNotIn('environment-frame-plan',q)
    def test_legacy_supplied_and_ordinary_preserved(self):
        q=P.requirements('typed-text','wordless',['actor'],[24,48,60],character_mode='supplied',render_mode='optical')
        self.assertEqual(q['optical-environment-package'].workers,(OMW.WORKER,));self.assertIn('optical-environment-package-intent',q);self.assertIn('optical-environment-props',q)
        self.assertEqual(P.expected_coordinator('optical-environment-package',character_mode='supplied',render_mode='optical'),ER.KIND)
        ordinary=P.requirements('typed-text','wordless',['actor'],[24,48,60],character_mode='native-generated')
        self.assertIn('native-environment-surface-package',ordinary);self.assertNotIn('optical-environment-package',ordinary);self.assertTrue(ordinary['native-environment-surface-package'].optional)
    def test_exact_native_and_legacy_source_roles(self):
        core=['renderrequest','background-layout','background-plate-catalog']
        for refs in (['data','story-source'],['data','panel',ER.PROP_KIND]):
            self.assertTrue(O.exact_roles('optical-environment-package',core+refs,native=True))
            with self.assertRaises(ValueError):O.exact_roles('optical-environment-package',core+refs)
        for wrong in (core,core+['data','optical-metric-observation-intent'],core+['data','background-layout'],core+['data','environment-layer-rgba']):
            self.assertFalse(O.exact_roles('optical-environment-package',wrong,native=True))
        old=core+['data','optical-metric-observation-intent'];self.assertTrue(O.exact_roles('optical-environment-package',old));self.assertFalse(O.exact_roles('optical-environment-package',old,native=True))
    def test_selected_source_sibling_guards_only(self):
        selected={'source':('panel-stage',{'kind':'panel'}),'request':('request-stage',{'kind':'renderrequest'})}
        guards={'unused':('panel-stage',{'kind':'panel'}),'code':('tool',{'kind':'code'})}
        self.assertEqual(O.unexpected_guards('optical-environment-package',selected,guards,native=True),[])
        self.assertEqual(len(O.unexpected_guards('optical-environment-package',selected,guards)),1)
        foreign={**guards,'foreign':('other-panel-stage',{'kind':'panel'}),'actor':('panel-stage',{'kind':'bloodshot-raster'})}
        self.assertEqual(len(O.unexpected_guards('optical-environment-package',selected,foreign,native=True)),2)
        self.assertEqual(len(O.unexpected_guards('optical-environment-observation',selected,guards,native=True)),1)
    def fake(self):
        A={'obs':dict(kind=EV.KIND,id='obs',version=1,fp='a'*64,sha256='b'*64,parents=[{'id':i} for i in ('pkg','req','raw','meas')]),'pkg':{'kind':ER.KIND},'req':{'kind':'renderrequest'},'raw':{'kind':EV.RAW_KIND},'meas':{'kind':EV.OBS_KIND}}
        return SimpleNamespace(m=SimpleNamespace(d={'artifacts':A}),id='obs',project={})
    def test_source_read_fenced_before_hash_and_decode(self):
        c=self.fake()
        with patch.object(MA,'active',side_effect=MA.Refused('missing')),patch.object(EV.G,'closure',side_effect=AssertionError('private bytes')),patch.object(HA,'require_read_scope') as original:
            f=EV.gate(c);self.assertEqual(f[0]['verdict'],'NEEDS REVIEW');original.assert_not_called()
        with patch.object(MA,'active',return_value=EV.KIND),patch.object(HA,'require_read_scope',side_effect=HA.Hold('missing')) as original,patch.object(EV.G,'closure',side_effect=AssertionError('private bytes')):
            f=EV.gate(c);self.assertEqual(f[0]['verdict'],'NEEDS REVIEW');original.assert_called_once_with(c.m,c.project,'obs',OMW.WORKER,EV.KIND)
        c.m.d['artifacts']['raw']['kind']='untyped'
        with patch.object(MA,'active',side_effect=AssertionError('malformed role before scope')),patch.object(EV.G,'closure',side_effect=AssertionError('private bytes')):
            f=EV.gate(c);self.assertEqual(f[0]['verdict'],'FAIL')
    def test_actor_occlusion_source_fenced_before_hash_decode(self):
        for kind,parents,gate in (
            (NOC.KIND,['renderrequest',ER.KIND,EV.KIND,'bloodshot-raster',NOC.COVER,NOC.DEPTH],NOC.gate),
            (NOC.COVER,['renderrequest','bloodshot-raster','picture-plan'],NOC.coverage_gate),
            (NOC.DEPTH,['renderrequest','bloodshot-raster',NOC.COVER],NOC.depth_gate)):
            c=self.fake();A={str(i):{'kind':k} for i,k in enumerate(parents)};a=c.m.d['artifacts']['obs'];a.update(kind=kind,parents=[{'id':i} for i in A]);A['obs']=a;c.m.d['artifacts']=A
            with patch.object(MA,'active',side_effect=MA.Refused('missing')),patch.object(NOC.G,'closure',side_effect=AssertionError('private bytes')),patch.object(HA,'require_read_scope') as original:
                f=gate(c);self.assertEqual(f[0]['verdict'],'NEEDS REVIEW');original.assert_not_called()
            with patch.object(MA,'active',return_value=kind),patch.object(HA,'require_read_scope',side_effect=HA.Hold('missing')) as original,patch.object(NOC.G,'closure',side_effect=AssertionError('private bytes')):
                f=gate(c);self.assertEqual(f[0]['verdict'],'NEEDS REVIEW');original.assert_called_once_with(c.m,c.project,'obs',OMW.WORKER,kind)
if __name__=='__main__':unittest.main()
