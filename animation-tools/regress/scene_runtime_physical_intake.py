"""Actual two local native numerical calibration/work packets, no real approval/media."""
import copy,sys,tempfile,unittest
from pathlib import Path
from types import SimpleNamespace as NS
from unittest.mock import patch
from contextlib import nullcontext
R=Path(__file__).resolve().parents[1];sys.path[:0]=[str(R),str(R/'studio'),str(R/'regress')]
from regress.scene_runtime_motion import source_case,A,B,pin
from regress.f6_native_loaded_turn import body_model
from motion import scene_runtime_motion as N,scene_runtime_physical_work as Q,scene_runtime_physical_intake as C,worker as W
from character import skeleton as SK

def docpin(i,k,d):return dict(pin(i,k),sha256=W.sha(W.canon(d)+b'\n'))
def cal_for(order,rigs,root):
    rows={}
    for who,q in order['eligible'].items():
        k=next(i for i,b in rigs.items() if W.sha(b)==q['rig_sha256']);raw=rigs[k];f=root/(k+'-body.json');f.write_bytes(raw);sk=SK.Skeleton(W.exact_json(raw,'actual synthetic rig'));body=body_model(sk,who,f);m=body['mass_kg'];surfs={}
        for sid,s in q['surfaces'].items():surfs[sid]=dict(material_binding=s,ground_friction=min(.65,s['friction']['value']),sole_pressure_Pa={'L':250000.,'R':250000.},normal_capacity_N={'L':m*20.,'R':m*20.},sole_contact_m={side:dict(max_gap_m=.006,max_compression_m=.001) for side in 'LR'},evidence=dict(kind='synthetic-fixture',sha256='b'*64))
        rows[who]=dict(rig_sha256=q['rig_sha256'],body_parcels=body,surfaces=surfs)
    return dict(format=C.CAL,source_kind='SYNTHETIC_NUMERIC_DIAGNOSTIC',recipe_sha256=C.digest(order),evidence=dict(source_identity='disposable fixture, not real calibrated source',method='independent synthetic parcel and capacity inputs',sha256='c'*64),actors=rows,production_release=False)
class Tests(unittest.TestCase):
    def test_two_actual_local_calibration_work_packets(self):
        with tempfile.TemporaryDirectory() as td:
            for k,text in enumerate((A,B)):
                h=Path(td)/str(k);h.mkdir();args=source_case(text,h);candidate=N.scope(*args);p,pp,s,sp,metric,mp,rigs,model=args;cp=docpin('candidate',N.KIND,candidate);work=Q.scope(p,pp,s,sp,candidate,cp,metric,mp,rigs,model);wp=docpin('work',Q.KIND,work);order=C.recipe(p['scope']['plan'],s['stage'],candidate['motion'],work);self.assertTrue(order['eligible'],order['held']);cal=cal_for(order,rigs,h);ci=docpin('calibration','data',cal);a=[p,pp,s,sp,candidate,cp,work,wp,metric,mp,rigs,model,cal,ci];d=C.scope(*a)
                self.assertEqual(d['recipe'],order);self.assertFalse(d['production_ready']);self.assertFalse(d['physical_support_verified']);self.assertFalse(d['numeric']['measurements_verified']);self.assertFalse(d['numeric']['actual_observed_force_trace_verified']);self.assertTrue(d['numeric']['full_eligible_native_coverage']);self.assertEqual(set(d['numeric']['actors']),set(order['eligible']))
                packet=d['decision_packet'];self.assertIsNone(packet['reviewer_decision']);self.assertIsNone(packet['owner_decision']);self.assertEqual(packet['numeric_result_sha256'],C.digest(d['numeric']));self.assertFalse(packet['production_release'])
                for who,r in d['numeric']['actors'].items():self.assertEqual([x['i'] for x in r['rows']],list(range(candidate['motion']['samples_n'])));self.assertTrue(all(x['source_contact_ids'] for x in r['rows']))
                for fault in ('wrong_scope','missing_actor','wrong_rig','foreign_surface','faked_measurement','overstated_pressure_band','production'):
                    b=copy.deepcopy(a);cal0=b[12];who=next(iter(cal0['actors']));row=cal0['actors'][who];sid=next(iter(row['surfaces']));s0=row['surfaces'][sid]
                    if fault=='wrong_scope':cal0['recipe_sha256']='0'*64
                    elif fault=='missing_actor':cal0['actors'].pop(who)
                    elif fault=='wrong_rig':row['rig_sha256']='0'*64
                    elif fault=='foreign_surface':s0['material_binding']['geometry_sha256']='0'*64
                    elif fault=='faked_measurement':cal0['source_kind']='UNVERIFIED_INDEPENDENT_MEASUREMENT'
                    elif fault=='overstated_pressure_band':s0['sole_contact_m']['L']['max_gap_m']=.02
                    else:cal0['production_release']=True
                    b[13]=docpin('calibration','data',cal0);self.assertRaises(ValueError,C.scope,*b)
                # Actual low pressure control independently evaluated, not
                # merely a malformed declaration; no fitted force authority.
                bad=copy.deepcopy(cal)
                for row in bad['actors'].values():
                    for sf in row['surfaces'].values():sf['sole_pressure_Pa']={'L':.01,'R':.01}
                with tempfile.TemporaryDirectory() as t:
                    base=Path(t)
                    for x,b in rigs.items():(base/(x+'.json')).write_bytes(b)
                    r=C.numeric(p['scope']['plan'],s['stage'],candidate['motion'],order,bad,base);self.assertFalse(r['model_feasible']);self.assertTrue(r['failures']);self.assertFalse(r['production_release'])
                print('actual local grounded calibration',k,len(d['numeric']['actors']),'feasible',d['numeric']['model_feasible'],'failures',len(d['numeric']['failures']),flush=True)
    def test_private_scope_refused(self):
        with patch.object(C.MA,'active',side_effect=C.MA.Refused('no owner scope')),patch.object(C.PC,'exact') as read,patch.object(C.TREE,'selected_tree') as tree:
            c=NS(m=NS(d={'artifacts':{'x':dict(kind=C.KIND,draft=True,version=1,sha256='a'*64,fp='b'*64)}}),id='x');self.assertEqual(C.gate(c)[0]['verdict'],'NEEDS REVIEW')
            with self.assertRaises(ValueError):C.stage_metadata(None,None,None,[],[],None,{},approved_media=True)
            read.assert_not_called();tree.assert_not_called()
        self.assertTrue(C.roles([Q.KIND,'data']));self.assertFalse(C.roles([Q.KIND]));self.assertFalse(C.roles([N.KIND,'data']))
        from studio import run as RUN,department_graph as DG,studio_app as APP,media_authority as MA,policy as POL
        import gateset as GS
        st=dict(id='calibration',run=['{py}',C.WORKER,C.MODE],inputs=['physical-work','raw-calibration'],makes=[C.declaration('o')],diagnostic=True)
        self.assertEqual(RUN.coordinator_mode(st),C.MODE);self.assertTrue(RUN.media_stage(st));self.assertIn(C.MODE,RUN.PRIVATE_GATE_READ_MODES);self.assertEqual(DG.declaration(C.MODE,'s',{'output_id':'o'})[2],st['makes']);self.assertEqual(POL.POLICY['gates'][C.KIND]['runtime-physical-calibration'],C.RULES);self.assertIs(GS.ROUTES[C.KIND]['runtime-physical-calibration'][0],C.gate)
        self.assertEqual(MA.roster({'stages':[st]},['calibration'],RUN.coordinator_mode,RUN.MEDIA_MODES)[0]['mode'],C.MODE)
        with self.assertRaisesRegex(ValueError,'exact signed private source read scope'):APP.verify_data_graph({'stages':[st]})
        for bad in (dict(st,diagnostic=False),dict(st,guard_inputs=['extra']),dict(st,inputs=[]),dict(st,inputs=['physical-work','physical-work']),dict(st,inputs=['foreign'])):
            self.assertRaises(ValueError,RUN.coordinator_mode,bad);self.assertRaises(ValueError,MA.roster,{'stages':[bad]},['calibration'],RUN.coordinator_mode,RUN.MEDIA_MODES)
        # Inert mock only: do not accept a prior work with its physical HOLD
        # omitted, relabelled PASS or failed. No source data was read.
        wo=Q.declaration('work');pr={'stages':[dict(id='w',run=['{py}',Q.WORKER,Q.MODE],makes=[wo])]};c=NS(root=R,project=pr);m=NS(source_ok=lambda:True);rec={'work':(R/'not-read.json',dict(kind=Q.KIND,draft=True)),'raw':(R/'not-read-raw.json',dict(kind='data',draft=False,parents=[]))}
        for rows in ([dict(rule='TSRP-01',verdict='PASS')],[dict(rule='TSRP-01',verdict='PASS'),dict(rule='TSRP-02',verdict='PASS')],[dict(rule='TSRP-01',verdict='FAIL'),dict(rule='TSRP-02',verdict='NEEDS REVIEW')]):
            with patch.object(C.MA,'active'),patch.object(C.MA,'stage_scope',return_value=nullcontext()),patch.object(Q,'gate',return_value=rows),patch.object(C,'read') as read:
                self.assertRaises(ValueError,C.derive,m,c,rec,['work','raw'],[]);read.assert_not_called()
if __name__=='__main__':unittest.main(verbosity=2)
