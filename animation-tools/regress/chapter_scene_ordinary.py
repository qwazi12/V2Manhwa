"""Actual ordinary chapter-local numeric proof; source approvals are inert test scope."""
import copy,tempfile,unittest,sys
from pathlib import Path
from types import SimpleNamespace as NS
from unittest.mock import patch
ROOT=Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT),str(ROOT/'studio'),str(ROOT/'regress')]
from studio import chapter_scene_ordinary as O
from motion import chapter_scene_runtime as R,worker as W
from regress.chapter_scene_runtime import case
from regress.chapter_scene_local_metric import cases
class Tests(unittest.TestCase):
    def test_two_chapter_ordinary_scopes(self):
        with tempfile.TemporaryDirectory() as t:
            for series,who,places,props in [('birch','Rina',['gallery'],['cup']),('teak','Niko',['station','hall'],['lamp','bench'])]:
                h=Path(t).resolve()/series;h.mkdir()
                for raw in cases(h,series,who,places,props):
                    # Unspecified generic phases are correctly held. Supply
                    # explicit independently authored numerical idle calibration
                    # in this disposable fixture, never as a generic default.
                    a,b=case(raw);runtime,rp,metric,mp,kit=b
                    d=R.numeric_stage(*b);p=runtime['scope']['plan'];layout=metric['proof']['layout']
                    self.assertRaisesRegex(O.PC.Hold,'source action/phase authority held',O.stage_scope,W.canon(p),runtime,rp,metric,mp,kit,layout,d)
                    for action in p['actions']:
                        self.assertEqual(action['verb'],'wait');i,j=p['timing']['actions'][action['id']]['f']
                        raw[5]['action_bindings'][action['id']]=dict(source='explicit independently authored idle phase numerical fixture',motion_phases={'breathe':[10*i,10*j]})
                    fields=[];values={}
                    for role,obj in [('kit',raw[5]),('bindings',raw[6]),('props',raw[7])]:
                        for path,v in R.L.LA.leaves(obj):
                            k=role+path;values[k]=v;fields.append(dict(role=role,path=path,calibration='cal',measurement=k))
                    raw[9]['fields']=fields;raw[10]['cal']['values']=values
                    a,b=case(raw);q,S,rd,work,wp,metric,mp=a;runtime,rp,metric,mp,kit=b;doc=R.numeric_stage(*b)
                    p=O.plan_scope(*a,runtime,rp,work['source_event']);self.assertEqual(p,metric['proof']['source_plan'])
                    ar=[W.canon(p),runtime,rp,metric,mp,kit];layout=O.layout_scope(*ar)
                    stage=O.stage_scope(*ar,layout,doc);self.assertEqual(stage,metric['proof']['stage']);self.assertTrue(all('material_source' in s for s in stage['surfaces'] if s['id'] in metric['proof']['environment_material_proof']['environment_surface_materials']))
                    # Local source reader remains projection; no new independent live signature.
                    self.assertEqual(p['reader']['recorded_as'],'fixture')
                    rows=O.OP.source_findings(p,dict(origin='canonical-chapter-panels',source_panels=runtime['scope']['source_panels']));self.assertFalse(any(x['rule']=='PLN-18' and x['verdict']!='PASS' for x in rows))
                    for fault in ('plan','scene','kit','stage','layout'):
                        z=copy.deepcopy(ar+[layout,doc])
                        if fault=='plan':z[0]+=b'\n'
                        elif fault=='scene':z[1]['scope']['scene']='another';z[2]['sha256']=W.sha(W.canon(z[1])+b'\n')
                        elif fault=='kit':z[5]['objects'][0]['p'][0]+=1
                        elif fault=='stage':z[-1]['stage']['surfaces'][0]['material']='foreign'
                        else:z[-2]['layout']['people'][next(iter(z[-2]['layout']['people']))]['facing']+=10
                        self.assertRaises(ValueError,O.stage_scope,*z)
    def test_private_scope(self):
        for mode in O.MODES:
            with patch.object(O.MA,'active',side_effect=O.MA.Refused('no exact source scope')),patch.object(O.PC,'exact') as read,patch.object(O.TREE,'selected_tree') as tree:
                c=NS(m=NS(d={'artifacts':{'x':dict(kind=O.KINDS[mode],draft=False,version=1,sha256='a'*64,fp='b'*64)}}),project={'stages':[dict(run=['{py}',O.WORKER,mode],makes=[O.declaration(mode,'x')])]},id='x')
                self.assertEqual(O.gate(c)[0]['verdict'],'NEEDS REVIEW');self.assertRaises(ValueError,O.stage_metadata,None,None,None,[],[],None,{},mode=mode,approved_media=True);read.assert_not_called();tree.assert_not_called()
        self.assertTrue(O.roles(O.PLAN,[R.PLAN]));self.assertFalse(O.roles(O.PLAN,['approved-typed-scene-runtime-plan']));self.assertTrue(O.roles(O.LAYOUT,['plan-2',R.L.RETURN]));self.assertTrue(O.roles(O.STAGE,['plan-2','metric-layout',R.STAGE]))
if __name__=='__main__':unittest.main(verbosity=2)
