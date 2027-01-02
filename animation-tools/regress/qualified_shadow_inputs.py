"""Inert geometry and numeric measurement records only. No instruments or media."""
from copy import deepcopy
from pathlib import Path
import math
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT),str(ROOT/'studio'),str(ROOT/'gates'),str(ROOT/'render')]
from regress import environment_light_calibration as E
from render import qualified_shadow_inputs as Q, ordinary_auxiliary as OA


def fixture():
    layout,states,packet,ref = E.fixture(False)
    state = dict(states[(layout.loc,'day')],location=layout.loc,state='day',
                 lighting='sun',opacity_u8=109)
    g = layout.geometry(layout.loc,0)
    src = {k:dict(material=material,layout=ref,package='inert') for k,material in layout.mat.items()}
    src['part'] = dict(material='inert-actor',reference='synthetic')
    posed = deepcopy(packet['samples'][0])
    posed['materials']['part'] = dict(posed['materials']['caster'],material='inert-actor')
    for k,v in src.items():
        posed['materials'][k]['source'] = v
    posed['receivers']['receiver'].update(irradiance=10.,radiance=5./math.pi,shadow='BLOCKED')
    design = dict(physical=packet,layout=ref)
    # A closed tetrahedron crossing only the receiver's vertical ray.
    opaque = dict(vertices=[[-1.,-.5,3.],[1.,-.5,3.],[0.,1.,3.],[.1,.2,4.]],
                  triangles=[[0,2,1],[0,1,3],[1,2,3],[2,0,3]])
    return state,g,dict(part=opaque),src,design,posed


class Tests(unittest.TestCase):
    def test_calibrated_source_and_posed_receiver_are_separate(self):
        field = Q._photometry(*fixture())
        self.assertEqual(field['baseline']['receiver']['shadow'],'CLEAR')
        self.assertEqual(field['posed']['receiver']['shadow'],'BLOCKED')
        self.assertEqual(field['authority'],'NECESSARY_CONSISTENCY_ONLY')
        self.assertNotIn('rgba_u8',field)
        self.assertNotIn('opacity_u8',field)

    def test_missing_or_conflicting_physical_evidence(self):
        for fault in ('unsigned-style-only','duplicate','geometry','state','light','world',
                      'missing','roster','caster','receiver','material','uncertainty','layout'):
            state,g,parts,src,design,posed = fixture()
            srcrow = design['physical']['samples'][0]
            if fault=='unsigned-style-only':
                design['physical'] = None
            elif fault=='duplicate':
                design['physical']['samples'].append(deepcopy(srcrow))
            elif fault=='geometry':
                srcrow['geometry_sha256'] = 'a'*64
            elif fault=='state':
                state['state'] = 'different'
            elif fault=='light':
                # Each field independently explains a blocked receiver.
                # They disagree on measured direct irradiance at the same tick.
                posed['light']['direct'] += 20.
                for p in posed['light']['probes']:
                    if p['normal']==[0,0,1]:
                        p['irradiance'] += 20.
            elif fault=='world':
                state['casters']['receiver']['material'] = 'foreign'
            elif fault=='missing':
                del posed['materials']['part']
            elif fault=='roster':
                parts.clear()
            elif fault=='caster':
                state['casters']['caster']['opacity'] = 'unknown'
            elif fault=='receiver':
                posed['receivers'].clear()
            elif fault=='material':
                posed['materials']['caster']['reflectance'] = .33
            elif fault=='uncertainty':
                posed['light']['direct_error'] = 12.
            elif fault=='layout':
                design['layout'] = dict(design['layout'],version=2)
            with self.subTest(fault=fault),self.assertRaises(ValueError):
                Q._photometry(state,g,parts,src,design,posed)

    def test_authored_opacity_never_substitutes_for_measured_transfer(self):
        state,*_ = fixture()
        layer = dict(id='layer',kind='shadow',actor='person')
        doc = dict(format=OA.DESIGN_RULE,layer='layer',shot='view',i=0,source_note='Inert style',
                   style=dict(mode='hard-directional-shadow',receiver='receiver',
                              toward_world=[0.,0.,1.],rgba_u8=[0,0,0,109],
                              baseline_excludes_actor_shadow=True,
                              static_casters=dict(receiver='opaque',caster='opaque')))
        frame = dict(output=dict(shot='view',frames=[0,0]),authored_state=state,
                     light='inert',visibility=dict(visible={'person':[[1,True]]}),
                     measured_field=dict(geometry_sha256='a'*64))
        value = Q._style(doc,layer,frame)
        self.assertTrue(Q.PC.hx(value))
        rates = ('24','48','60')
        same = dict.fromkeys(rates,value)
        with self.assertRaisesRegex(OA.Hold,'encoded shadow'):
            Q._transfer(rates,same)
        for bad in ({'24':value},{**same,'60':'b'*64}):
            with self.assertRaisesRegex(ValueError,'Different shadow'):
                Q._transfer(rates,bad)
        for change in (dict(receiver='other'),dict(toward_world=[1.,0.,0.]),
                       dict(static_casters=dict(receiver='opaque')),dict(rgba_u8=[0,0,0,108]),
                       dict(baseline_excludes_actor_shadow=False)):
            with self.subTest(change=change),self.assertRaises(ValueError):
                Q._style(dict(doc,style=dict(doc['style'],**change)),layer,frame)
        self.assertRaises(ValueError,Q._style,doc,dict(layer,actor='other'),frame)
        self.assertRaises(ValueError,Q._style,dict(doc,i=20),layer,frame)
        self.assertFalse(Q.ELC.ENROLLED or Q.S.CAPABILITIES or Q.L.CAPABILITIES)
        self.assertRaises(OA.Hold,Q.require_style,None,None,{}, {},[dict(rate='24')])
        self.assertRaises(ValueError,Q.qualify,None,None,{},[],{})


if __name__=='__main__':
    unittest.main()
