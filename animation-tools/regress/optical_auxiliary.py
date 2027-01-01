import sys,unittest,copy
from pathlib import Path
from unittest.mock import patch
R=Path(__file__).resolve().parents[1];sys.path[:0]=[str(R),str(R/'studio'),str(R/'gates')]
from render import optical_auxiliary as A
from studio import run as RUN,department_graph as DG
class Tests(unittest.TestCase):
    def case(self):
        s=dict(approved_frame_sha256='a'*64,baseline_frame_sha256='a'*64)
        scope=dict(logical=dict(background=dict(kind='background',source={'id':'plate'},catalog={'id':'catalog'}),part=dict(kind='part')))
        e=dict(foreground=[],missing_set_geometry=[])
        return s,scope,e,{'id':'plate'},{'id':'catalog'}
    def test_unchanged_scope(self):
        self.assertEqual(A.unchanged_scope(*self.case())['kind'],'background')
    def test_reject_changes(self):
        for change in ('digest','shadow','foreground','foreign','unknown'):
            args=self.case();s,z,e,p,c=args
            if change=='digest':s['approved_frame_sha256']='b'*64
            elif change=='shadow':z['logical']['shadow']=dict(kind='shadow')
            elif change=='foreground':e['foreground']=['rain']
            elif change=='foreign':p['id']='other'
            else:e['missing_set_geometry']=['unknown']
            with self.assertRaises(ValueError):A.unchanged_scope(*args)
    def test_clip_clock(self):
        w=dict(n=0,i=0,shot='a',time=[0,1],t_ns=0);q=dict(size=[2,3])
        row=dict(clock=dict(rate='24',**w),path='24/f0.png',width=2,height=3,bytes=100,image_sha256='a'*64,decoded_bgr_sha256='b'*64)
        with patch.object(A.RW,'roster',return_value={'24':[w]}):
            self.assertEqual(A.clip_rows(q,{'movement':{}},dict(frames=[row]),24)[0]['n'],0)
            for bad in (dict(row,path='24/f1.png'),dict(row,clock=dict(row['clock'],i=1)),dict(row,decoded_bgr_sha256='fake')):
                with self.assertRaises(ValueError):A.clip_rows(q,{'movement':{}},dict(frames=[bad]),24)
    def test_no_scope(self):
        with patch.object(A.CW,'selected_tree',side_effect=AssertionError('source touched')),patch.object(A.VV.subprocess,'Popen',side_effect=AssertionError('codec touched')):
            for k in A.MODES:
                with self.assertRaises(ValueError):A.stage(None,None,None,[],[],None,dict(kind=k),mode=k,approved_media=True)
    def test_declaration(self):
        for k in A.MODES:
            params=dict(output_id='aux',fps=24)
            if k==A.PLATE:params.update(shot='a',i=5,frame=1)
            worker,dept,makes=DG.declaration(k,'aux',params);s=dict(id='aux',run=['{py}',worker,k],inputs=[str(i) for i in range(len(A.roles(k)))],makes=makes)
            self.assertEqual(RUN.coordinator_mode(s),k)
            from studio import registry as REG
            for r in A.REGISTRY:self.assertFalse(REG.checker_problem(r))
            self.assertIn(k,RUN.MEDIA_MODES);self.assertIn(k,RUN.PRIVATE_GATE_READ_MODES)
            with self.assertRaises(ValueError):RUN.coordinator_mode(dict(s,diagnostic=True))
            with self.assertRaises(ValueError):RUN.coordinator_mode(dict(s,inputs=[]))
    def test_no_independent_plate(self):
        p=[{}]*6;d=dict(format=A.INTENT+'-1',clock={},parents=p,image={},capability='unverified',observer={},facts={u:'OBSERVED_MATCH' for u in A.UNITS},owner={},reviewer={})
        with patch('render.optical_production.signatures'):
            with self.assertRaises(A.PC.Hold):A.independent_plate(None,d,{},p,{})
        d['facts'].pop('actor_and_cast_shadow_free')
        with self.assertRaises(ValueError):A.independent_plate(None,d,{},p,{})
if __name__=='__main__':unittest.main()
