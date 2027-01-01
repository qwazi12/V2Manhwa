"""Source comparison is real fixture data; intrinsic gate positives are not fabricated."""
import copy,sys,unittest
from pathlib import Path
from types import SimpleNamespace as NS
from unittest.mock import patch
ROOT=Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT),str(ROOT/'studio'),str(ROOT/'regress')]
from plan import scene_metric_work as M,scene_intrinsic_binding as I
from regress.scene_intrinsic_binding import fixture,pin
from regress.typed_story_scene_assembly import pair,A,B
class Tests(unittest.TestCase):
    def test_two_scoped_source_stories(self):
        for text in (A,B):
            S,R,*_=pair(text);work,wp,actor,ap,prop,pp=fixture(text,S,R)
            sp=pin('story-source','story-source');rp=pin('story-reading','story-reading')
            work.update(normalized=sp,reading=rp)
            z=I.combine(work,wp,actor,ap,prop,pp);ip=pin('intrinsic',I.KIND)
            d=M.compile(S,R,sp,rp,work,wp,z,ip)
            self.assertEqual(len(d['scenes']),2)
            self.assertEqual([u for x in d['scenes'] for u in x['source_units']],[u['id'] for u in S['units']])
            self.assertEqual(len({x['canonical_location'] for x in d['scenes']}),2)
            for s in d['scenes']:
                self.assertIsNone(s['set_geometry']);self.assertIsNone(s['opening_coordinates']);self.assertIsNone(s['physical_transfer']);self.assertFalse(s['production_ready'])
                self.assertTrue(all(a['placement'] is None for a in s['actor_intrinsics']+s['prop_intrinsics']))
                self.assertTrue(s['required'])
            by={}
            for s in d['scenes']:
                for a in s['actor_intrinsics']:
                    key=a['source_entity'];self.assertEqual(by.setdefault(key,a['rig']),a['rig'])
            self.assertEqual(d['actor_binding'],z['actor_binding']);self.assertEqual(d['prop_binding'],z['prop_binding'])
            for fault in ('source','reading','work','actor','prop','placement','foreign'):
                args=copy.deepcopy([S,R,sp,rp,work,wp,z,ip])
                if fault=='source':args[2]={**args[2],'id':'foreign'}
                if fault=='reading':args[3]={**args[3],'id':'foreign'}
                if fault=='work':args[5]={**args[5],'id':'foreign'}
                if fault=='actor':args[6]['actors'].pop()
                if fault=='prop':args[6]['props'].pop()
                if fault=='placement':args[6]['metric_placement']=True
                if fault=='foreign':args[6]['actors'][0]['canonical_entity']='foreign'
                with self.subTest(fault=fault):self.assertRaises(ValueError,M.compile,*args)
            self.assertFalse(M.roles(['story-source','story-reading','typed-story-scene-asset-binding']))
    def test_no_private_scope(self):
        with patch.object(M.MA,'active',side_effect=M.MA.Refused('no current owner scope')),patch.object(M.PC,'exact') as read,patch.object(M.TREE,'selected_tree') as tree:
            c=NS(m=NS(d={'artifacts':{'x':dict(kind=M.KIND,draft=False,version=1,sha256='a'*64,fp='b'*64)}}),id='x')
            self.assertEqual(M.gate(c)[0]['verdict'],'NEEDS REVIEW')
            with self.assertRaises(ValueError):M.stage(None,None,None,[],[],None,{},approved_media=True)
            read.assert_not_called();tree.assert_not_called()
        from studio import run as RUN,department_graph as DG
        st=dict(run=['{py}',M.WORKER,M.MODE],inputs=['source','reading','intrinsic'],guard_inputs=[],makes=[M.declaration('work')])
        self.assertEqual(RUN.coordinator_mode(st),M.MODE);self.assertTrue(RUN.media_stage(st));self.assertIn(M.MODE,RUN.PRIVATE_GATE_READ_MODES)
        self.assertEqual(DG.declaration(M.MODE,'stage',{'output_id':'work'})[2],st['makes'])
        for bad in (dict(st,diagnostic=True),dict(st,inputs=['source','reading']),dict(st,guard_inputs=['intrinsic']),dict(st,inputs=['source','reading','reading'])):
            self.assertRaises(ValueError,RUN.coordinator_mode,bad)
if __name__=='__main__':unittest.main(verbosity=2)
