"""Pure optical actual source scope/coverage controls; no media or signing."""
import sys,unittest,copy
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch
import numpy as np
ROOT=Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT),str(ROOT/'studio'),str(ROOT/'gates'),str(ROOT/'regress')]
from finish import optical_face_hand as F,production_cels as PC
from render import optical_parts as OP,optical_review as OR
from studio import run as RUN,department_graph as DG,studio_app as APP,production_contract as PR,optical_profile as OPT,media_authority as MA
from assets import historical_character_archive as HA
from f_face_hand_proof import Tests as Native
import policy,gateset
H='a'*64
class Tests(unittest.TestCase):
    def fixture(self):
        m={'format':'motion-3','hz':[240,1],'samples_n':241,'samples':[{'i':i} for i in range(241)]}
        rates={};exe=[]
        for r in (24,48,60):
            rows=[]
            for n in range(r):
                i=n*(240//r);h=f'{r*1000+n:064x}'
                exe.append(dict(clock={'rate':str(r),'n':n,'shot':'s','i':i},image_sha256=h,width=10,height=10))
                rows.append(dict(format=OP.FRAME_FORMAT,rate=str(r),fps=[r,1],shot='s',frame=n,i=i,image={'sha256':h,'width':10,'height':10},observed={'source':'observer'}))
            rates[str(r)]={'frames':rows}
        return m,{'frames':exe},{'format':OP.KIND+'-1','rates':rates}
    def test_wrong_optical_frame_and_roster(self):
        m,e,p=self.fixture();self.assertEqual(len(F.frame_roster(m,e,p)),132)
        for mutate in (lambda x,y:x['frames'].pop(),lambda x,y:x['frames'].append(x['frames'][0]),lambda x,y:y['rates'].pop('60'),lambda x,y:y['rates']['24']['frames'][0].update(format='parts-2'),lambda x,y:y['rates']['24']['frames'][0]['image'].update(sha256=H),lambda x,y:y['rates']['24']['frames'][0].update(i=1),lambda x,y:y['rates']['24']['frames'][0]['observed'].update(source='renderer')):
            ex,pt=copy.deepcopy(e),copy.deepcopy(p);mutate(ex,pt)
            with self.assertRaises(ValueError):F.frame_roster(m,ex,pt)
    def test_raw_foreign_optical_group(self):
        n=Native();a=n.scope();raw=n.raw(a);q={'fps':[24,1],'frame':0,'shot':'s','i':0}
        f={'clock':q,'image':{'sha256':H},'actors':[a]};d={'frames':[f]}
        x=dict(image_sha256=H,clock=q,method='INDEPENDENT_ACTUAL_OPTICAL_GROUP_MEASUREMENT_NO_RENDERER_LABELS_OR_PROJECTED_MARKS',**raw)
        row=dict(rule=F.REVIEW,verdict='PASS',observed='fixture raw optical actual group metadata.',measurement=x);mask=lambda k:lambda *_:np.ones((10,10),bool)
        self.assertEqual(F.review_rows(d,[row],mask),1)
        compact=F.compact(d);self.assertEqual(compact['frames'][0]['actors'],['a']);self.assertNotIn('face',compact['frames'][0])
        with self.assertRaises(PC.Hold):F.review_rows(d,[],mask)
        for mutate in (lambda t:t['measurement'].update(image_sha256='b'*64),lambda t:t['measurement']['clock'].update(i=1),lambda t:t['measurement'].update(method='PROJECTED_EXPECTED_MARKS'),lambda t:t['measurement'].update(actor='foreign'),lambda t:t['measurement']['hands'][0].update(count=6)):
            rr=copy.deepcopy(row);mutate(rr)
            with self.assertRaises(ValueError):F.review_rows(d,[rr],mask)
        with self.assertRaises(ValueError):F.review_rows(d,[row,row],mask)
    def test_route_scope_and_native_optical_admission(self):
        for mode,src in (('native-generated','typed-text'),('native-reuse','chapter-package')):
            q=PR.requirements(src,'wordless',['a'],[24,48,60],character_mode=mode,render_mode='optical')
            self.assertIn('optical-parts',q['optical-face-hand-coverage'].direct)
            for r in (24,48,60):self.assertIn('optical-face-hand-coverage',q[f'optical-admission@{r}'].guard_direct)
        q=PR.requirements('typed-text','wordless',['a'],[24,48,60],character_mode='supplied',render_mode='optical');self.assertNotIn('optical-face-hand-coverage',q)
        self.assertTrue(OPT.exact_roles('optical-face-hand-coverage',list(F.BASE)+['asset-pack','skeleton'],native=True));self.assertFalse(OPT.exact_roles('optical-face-hand-coverage',list(F.BASE)+['asset-pack'],native=True))
        A={'part':{'kind':OP.KIND},'native':{'kind':'c2-unsigned-package'},'g':{'kind':F.KIND}}
        rec={i:(None,z) for i,z in A.items()};m=SimpleNamespace(d={'artifacts':A},_upstream=lambda _:{'native'})
        with self.assertRaises(PC.Hold):OR.face_hand_guard(m,rec,'part',[])
        self.assertEqual(OR.face_hand_guard(m,rec,'part',['g']),['g'])
        with self.assertRaises(ValueError):OR.face_hand_guard(m,rec,'part',['g','g'])
        self.assertEqual(OPT.unexpected_guards('optical-admission@24',{}, {'g':('s',A['g'])},native=True),[])
        self.assertEqual(len(OPT.unexpected_guards('optical-admission@24',{}, {'g':('s',A['g'])},native=False)),1)
        worker,dept,out=DG.declaration(F.KIND,'s',dict(output_id='proof'));st=dict(id='s',run=['{py}',worker,F.KIND],makes=out,inputs=list(map(str,range(8))),department=dept)
        self.assertEqual(RUN.coordinator_mode(st),F.KIND);self.assertTrue(RUN.media_stage(st));self.assertIn(F.KIND,RUN.PRIVATE_GATE_READ_MODES);self.assertIn(F.KIND,gateset.ROUTES)
        with self.assertRaises(APP.Held):APP.verify_data_graph({'stages':[st]})
        self.assertEqual(policy.POLICY['human'][F.REVIEW],'reviewer')
        c=SimpleNamespace(m=object(),project={},id='x')
        with patch.object(MA,'active',side_effect=MA.Refused('missing')),patch.object(HA,'require_read_scope') as old:
            with self.assertRaises(PC.Hold):F.authorized(c,{'parts':'p'})
            old.assert_not_called()
if __name__=='__main__':unittest.main()
