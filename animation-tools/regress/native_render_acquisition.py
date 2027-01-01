import sys,unittest
from pathlib import Path
from unittest.mock import patch
R=Path(__file__).resolve().parents[1];sys.path[:0]=[str(R),str(R/'studio'),str(R/'gates')]
import run as RUN
from render import native_render_acquisition as N
class Tests(unittest.TestCase):
    def fixture(self):
        region=dict(id='anonymous-1',part='hand',side='L',material='unknown',runs=[[0,8]],landmarks={'wrist':dict(state='visible',pixel=[0,0]),'finger':dict(state='visible',pixel=[1,0])},samples=[dict(pixel=[0,0],rgb=[1,2,3])])
        ans=dict(format=N.ANSWER,canvas=[8,8],regions=[region],unknown=[],relations=[])
        g=dict(part='hand',side='L',state='visible',runs=[[0,8]],unknown=None,colours=[[3,2,1]],joints={'wrist':[0,0],'finger':[1,0]})
        return ans,{'actor-one:L:hand':g}
    def test_unique_association(self):
        a,g=self.fixture();d=N.associate(a,g,N.CAPS)
        self.assertEqual(set(d['associated']),set(g));self.assertEqual(d['unknown'],[]);self.assertEqual(d['faults'],[])
    def test_ambiguity_and_missing_never_clear(self):
        a,g=self.fixture();g['actor-two:L:hand']=dict(next(iter(g.values())))
        d=N.associate(a,g,N.CAPS);self.assertFalse(d['associated']);self.assertTrue(any('ambiguous' in x for x in d['unknown']))
        a,g=self.fixture();a['regions'][0]['samples'][0]['rgb']=[255,255,255]
        self.assertTrue(any('palette-mismatch' in x for x in N.associate(a,g,N.CAPS)['unknown']))
        a,g=self.fixture();a['regions']=[];self.assertTrue(N.associate(a,g,N.CAPS)['unknown'])
    def test_no_authority(self):
        with patch.object(N.CW,'selected_tree',side_effect=AssertionError('source touched')),patch.object(N.subprocess,'Popen',side_effect=AssertionError('observer touched')):
            for mode in N.MODES:
                with self.assertRaises(ValueError):N.stage(None,None,None,[],[],None,{},mode=mode,approved_media=True)
        with self.assertRaises(ValueError):N.read_current(None,None,{},'fake')
    def test_exact_declared_rate_tick(self):
        for mode in N.MODES:
            n=6;d=dict(id='a',kind=mode,path=mode+'.json',fps=24,shot='S',frames=[0,1])
            s=dict(id='x',run=['{py}',N.WORKER,mode],inputs=[str(i) for i in range(n)],makes=[d])
            self.assertEqual(RUN.coordinator_mode(s),mode)
            self.assertIn(mode,RUN.PRIVATE_GATE_READ_MODES)
            with self.assertRaises(ValueError):RUN.coordinator_mode(dict(s,diagnostic=True))
            with self.assertRaises(ValueError):N.declaration(mode,dict(d,frames=[0,0]))
if __name__=='__main__':unittest.main()
