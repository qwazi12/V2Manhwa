"""Original metadata-only qualification; source and observer are not enrolled."""
import sys,unittest,copy
from pathlib import Path
from unittest.mock import patch
ROOT=Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT),str(ROOT/'studio'),str(ROOT/'regress')]
from render import optical_qualification as Q
from finish import production_cels as PC
from studio import media_authority as MA
from regress.native_raster_plan import pin
from regress.f_semantic_on_record import case

def observations(units):
    return [dict(id=i,scope_sha256=Q.B.digest(units[i]),verdict='PASS',evidence_sha256='a'*64) for i in sorted(units)]

def fixture(k):
    plan,shots,q,m,rate=case(k);q['size']=[16,9];m['samples']=[dict(i=i) for i in range(m['samples_n'])];refs=[pin(str(i),kind) for i,kind in enumerate(Q.ROLES)]
    rows={('24',f['n']):dict(rate='24',**f,units=list(Q.SOURCE_UNITS),frame_scope_sha256='c'*64,owed_part_units=['actor/hand/identity']) for f in Q.RW.roster(q,m)['24']}
    sem=[dict(x,id=f"24/{x['id']}") for x in Q.SEM.scope(plan,shots,q,m,rate)]
    src=dict(format=Q.SOURCE+'-1',request=refs[0],baseline=refs[1],plan=refs[2],shots=refs[3],frames=[],authority='INDEPENDENT_APPROVED_NATIVE_OPTICAL_SOURCE_ONLY')
    exe=dict(format=Q.EXECUTION+'-1',request=refs[0],source=refs[4],frames=[],runtime_sha256='d'*64,authority='ACTUAL_APPROVED_INPUT_OPTICAL_EXECUTION_ONLY')
    rev=dict(format=Q.REVIEW+'-1',request=refs[0],source=refs[4],execution=refs[5],frame_observations=[],sequence_observations=observations({x['id']:dict(scope=x,execution=refs[5],source=refs[4]) for x in sem}),authority='INDEPENDENT_ACTUAL_PRODUCTION_OPTICAL_REVIEW_ONLY')
    for (r,n),w in rows.items():
        c={p:w[p] for p in ('rate','n','i','shot','time','t_ns')};s=dict(clock=c,baseline_frame_sha256='b'*64,approved_frame_sha256='e'*64,frame_scope_sha256=w['frame_scope_sha256'],raw=pin(f'raw-{n}','production-optical-source-frame'),attestation=pin(f'att-{n}','production-optical-frame-attestation'),occlusion=pin(f'noc-{n}','native-occlusion-observation'),physical_light=pin(f'light-{n}','optical-physical-light-proof'))
        s['source_evidence']=observations({i:dict(clock=c,requirement=i,frame_scope_sha256=w['frame_scope_sha256'],baseline_frame_sha256=s['baseline_frame_sha256'],approved_frame_sha256=s['approved_frame_sha256']) for i in Q.SOURCE_UNITS})
        src['frames'].append(s);e=dict(clock=c,image_sha256='f'*64,decoded_rgba_sha256='e'*64,decoded_bgr_sha256='d'*64,path=f'{r}/f{n}.png',bytes=100,width=16,height=9,source_frame_sha256=Q.B.digest(s));exe['frames'].append(e)
        rev['frame_observations'].append(dict(clock=c,execution_frame_sha256=Q.B.digest(e),observations=observations({i:dict(clock=c,unit=i,execution_frame_sha256=Q.B.digest(e),frame_scope_sha256=w['frame_scope_sha256']) for i in ['full-frame-optical-pixel-and-semantic',*w['owed_part_units']]})))
    return refs,q,{},rows,sem,src,exe,rev

class T(unittest.TestCase):
    def test_complete_join(self):
        for k in (0,1):
            f=fixture(k);d=Q.join(*f);self.assertFalse(d['release_authority']);self.assertEqual(len(d['frames']),len(f[3]));self.assertTrue(d['sequence_scope_sha256'])
    def test_bad_join(self):
        for k in (0,1):
            f=fixture(k)
            for change in (lambda x:x[5]['frames'].pop(),lambda x:x[6]['frames'][0].update(decoded_rgba_sha256='1'*64),lambda x:x[7]['frame_observations'][0]['observations'].pop(),lambda x:x[7]['sequence_observations'].pop(),lambda x:x[6]['frames'][0]['clock'].update(i=999),lambda x:x[5]['frames'][0].pop('physical_light'),lambda x:x[5]['frames'][0]['physical_light'].update(kind='actor-shadow-geometry')):
                x=copy.deepcopy(f);change(x)
                with self.assertRaises(PC.Invalid):Q.join(*x)
            x=copy.deepcopy(f);x[7]['frame_observations'][0]['observations'][0]['verdict']='NEEDS REVIEW'
            with self.assertRaises(PC.Hold):Q.join(*x)
    def test_draft_ancestry(self):
        Q.no_drafts({'approved':(None,dict(kind='renderrequest',draft=False))})
        for a in (dict(kind='anything',draft=True),dict(kind='optical-render-candidate',draft=False)):
            with self.assertRaises(PC.Invalid):Q.no_drafts({'guard':(None,a)})
    def test_no_scope(self):
        from studio import run as R,department_graph as D,studio_app as APP,policy as P,registry as REG
        w,_,os=D.declaration(Q.MODE,'q',dict(output_id='q'));s=dict(id='q',run=['{py}',w,Q.MODE],inputs=list('abcdefg'),makes=os)
        self.assertEqual(R.coordinator_mode(s),Q.MODE);self.assertEqual(MA.roster({'stages':[s]},['q'],R.coordinator_mode,R.MEDIA_MODES)[0]['mode'],Q.MODE)
        with self.assertRaises(ValueError):APP.verify_data_graph({'stages':[s]})
        with self.assertRaises(ValueError):R.coordinator_mode(dict(s,diagnostic=True))
        with patch.object(Q.CW,'selected_tree') as tree:
            with self.assertRaises(MA.Refused):R.coordinator_call(Q.MODE,None,{'stages':[s]},s['inputs'],[],None,declared=os[0],approved_media=True)
            tree.assert_not_called()
        self.assertEqual(P.POLICY['gates']['production-optical-master-intent']['production-optical-master-owner'],'owner-1')
        with patch.object(Q,'CAPABILITIES',{}),self.assertRaisesRegex(PC.Hold,'not enrolled'):Q.verify_capabilities(None,{'s':(None,dict(kind=Q.SOURCE,version=1,fp='a'*64,sha256='b'*64))},['s'],{})
        from studio import lineage as L
        selected=[dict(id=i,kind=k) for i,k in zip(s['inputs'],Q.ROLES)]
        w=dict(format=Q.RULES,mode=Q.MODE,output=os[0]|{'sha256':'a'*64},selected=selected,production_eligible=False,authority='QUALIFIED_CURRENT_APPROVED_INPUT_TECHNICAL_SOURCE_ONLY')
        f={os[0]['path']:{'sha256':'a'*64}};self.assertTrue(L.environment_matches(s,w,f));self.assertFalse(L.environment_matches(dict(s,diagnostic=True),w,f));self.assertFalse(L.environment_matches(s,dict(w,selected=selected[:-1]),f))

        for r in Q.REGISTRY:self.assertFalse(REG.checker_problem(r))
if __name__=='__main__':unittest.main()
