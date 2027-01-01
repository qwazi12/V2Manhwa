"""Pure metadata/scalar review and admission; no actual media/observer process."""
import sys,unittest,copy
from pathlib import Path
from unittest.mock import patch
ROOT=Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT),str(ROOT/'studio'),str(ROOT/'regress')]
from render import optical_review as O
from finish import production_cels as PC
from studio import media_authority as MA
from regress.optical_qualification import fixture
from regress.f_semantic_on_record import case
from regress.native_raster_plan import pin

def make(k=0):
    refs,q,_,rows,sem,src,exe,review=fixture(k)
    plan,shots,qq,m,rate=case(k);m['samples']=[dict(i=i) for i in range(m['samples_n'])]
    F=dict(movement=m)
    qual=O.Q.join(refs,q,F,rows,sem,src,exe,review)
    r=[refs[i] for i in (0,2,3,4,5)]
    intent=dict(review,format=O.INTENT+'-1',plan=refs[2],shots=refs[3],frame_witnesses=[dict(clock=x['clock'],capability='unavailable',record=None) for x in review['frame_observations']],sequence_capabilities={'24':'unavailable'},owner=None,reviewer=None)
    a=[refs[i] for i in (0,3,4,5,6)]+[pin('qual',O.Q.KIND),pin('parts','production-optical-part-observation')]
    parts=dict(format='production-optical-part-observation-1',authority='INDEPENDENT_ACTUAL_OPTICAL_PART_OBSERVATION_ONLY',request=refs[0],source=refs[4],execution=refs[5],review=refs[6],rates={'24':dict(frames=[dict(format='optical-parts-1',rate='24',frame=x['clock']['n'],i=x['clock']['i'],shot=x['clock']['shot'],image=dict(sha256=x['image_sha256'])) for x in exe['frames']])})
    return r,rows,sem,src,exe,intent,a,q,F,shots,review,qual,parts

class T(unittest.TestCase):
    def test_review_and_admission(self):
        for k in (0,1):
            r,rows,sem,s,e,d,a,q,F,shots,review,qual,parts=make(k)
            work,want=O.review_shape(d,r,rows,sem,s,e);self.assertEqual(len(work),len(rows))
            self.assertEqual(len(want),len(sem))
            desc=O.admitted_descriptor(24,a,q,F,shots,s,e,review,qual,parts)
            self.assertEqual(desc['frames_n'],len(rows));self.assertEqual(desc['rate'],[24,1]);self.assertFalse(desc['release_authority']);self.assertEqual(desc['execution']['kind'],O.Q.EXECUTION)
            self.assertNotEqual(desc['format'],'bloodshot-render-candidate-1')
            with patch.object(O.MA,'active'),patch.object(O.RW,'read_png') as read:
                with self.assertRaisesRegex(PC.Hold,'not enrolled'):O.check_frame(None,work[0],None)
                read.assert_not_called()
            with self.assertRaisesRegex(PC.Hold,'not enrolled'):O.sequence_observer_entry('unavailable')
    def test_bad_frame_or_lineage(self):
        r,rows,sem,s,e,d,a,q,F,shots,review,qual,parts=make()
        for key in ('frame_observations','frame_witnesses','sequence_observations'):
            x=copy.deepcopy(d);x[key].pop()
            with self.assertRaises(PC.Invalid):O.review_shape(x,r,rows,sem,s,e)
        with self.assertRaises(PC.Invalid):O.review_shape(dict(d,execution=pin('bad',O.Q.EXECUTION)),r,rows,sem,s,e)
        z=copy.deepcopy(e);z['frames'][0]['path']='wrong.png'
        with self.assertRaises(PC.Invalid):O.admitted_descriptor(24,a,q,F,shots,s,z,review,qual,parts)
        z=copy.deepcopy(qual);z['frames'][0]['review_frame_sha256']='a'*64
        with self.assertRaises(PC.Invalid):O.admitted_descriptor(24,a,q,F,shots,s,e,review,z,parts)
        with self.assertRaises(PC.Invalid):O.admitted_descriptor(24,a[:-1]+[pin('draft','optical-render-candidate')],q,F,shots,s,e,review,qual,parts)
    def test_no_scope(self):
        from studio import run as R,department_graph as D,studio_app as APP,policy as P,registry as REG,lineage as L
        for mode in (O.REVIEW,O.ADMISSION):
            par=dict(output_id='result') if mode==O.REVIEW else dict(output_id='result',fps=24)
            worker,_,os=D.declaration(mode,'result',par);s=dict(id='result',inputs=list('abcdefg' if mode==O.ADMISSION else 'abcdef'),run=['{py}',worker,mode],makes=os)
            self.assertEqual(R.coordinator_mode(s),mode);self.assertEqual(MA.roster({'stages':[s]},['result'],R.coordinator_mode,R.MEDIA_MODES)[0]['mode'],mode)
            with self.assertRaises(ValueError):APP.verify_data_graph({'stages':[s]})
            with self.assertRaises(ValueError):R.coordinator_mode(dict(s,diagnostic=True))
            with patch.object(O.CW,'selected_tree') as tree:
                with self.assertRaises(MA.Refused):R.coordinator_call(mode,None,{'stages':[s]},s['inputs'],[],None,declared=os[0],approved_media=True)
                tree.assert_not_called()
            selected=[dict(id=i,kind=k) for i,k in zip(s['inputs'],O.ROLES if mode==O.REVIEW else O.ADMISSION_ROLES)]
            w=dict(format=O.RULES if mode==O.REVIEW else O.ADMISSION_RULES,mode=mode,output=os[0]|{'sha256':'a'*64},selected=selected,production_eligible=False,authority='INDEPENDENT_ACTUAL_PRODUCTION_OPTICAL_REVIEW_ONLY' if mode==O.REVIEW else 'APPROVED_OPTICAL_FLATTENED_INPUT_ONLY')
            f={os[0]['path']:{'sha256':'a'*64}};self.assertTrue(L.environment_matches(s,w,f));self.assertFalse(L.environment_matches(s,dict(w,selected=selected[:-1]),f))
        self.assertEqual(P.POLICY['gates']['production-optical-master-intent']['production-optical-master-owner'],'owner-1')
        self.assertFalse(O.FRAME_CAPABILITIES);self.assertFalse(O.SEQUENCE_CAPABILITIES)
        for r in O.REGISTRY:self.assertFalse(REG.checker_problem(r))
if __name__=='__main__':unittest.main()
