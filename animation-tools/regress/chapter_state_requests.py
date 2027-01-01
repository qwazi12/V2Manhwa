"""Actual DG extension through all existing local state declarations.

Inert declaration/pin fixtures only; no real source grants, signed reviewer
returns, media, approval, solver or source-specific choreography.
"""
import copy,sys,tempfile,unittest
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT),str(ROOT/'studio')]
from studio import chapter_state_requests as Q,department_graph as DG,production_contract as PC,policy as PL,role_output as RO,run as RUN
from world import approved_native_state_join as NJ,prop_production as PP,air_model_qualification as AQ
from motion import worker as W

def fixture(n,props=True):
    stages=[];out={};pins={};requests=[];holds=[];lanes={}
    def add_source(i,k,source=False):
        stages.append(dict(id=i,department='world',needs=[],run=['{py}','unavailable_state_input.py'],makes=[dict(id=i,kind=k,path=i+'.json')]))
        out[i]=stages[-1]['makes'];p=dict(id=i,kind=k,version=1,fp='a'*64,sha256=W.sha(i.encode()))
        pins[i]=(copy.deepcopy(p),source);return p
    add_source('normalized','story-source');add_source('reading','story-reading')
    for j in range(n):
        sid='scene-'+str(j+1);z={'scene':sid}
        for k,t in [('plan','plan-2'),('stage','stage'),('motion','motion'),('camera','camera')]:
            z[k]=sid+'-'+k;add_source(z[k],t)
        r=sid+'-rig';a=sid+'-art';add_source(r,'skeleton');add_source(a,'articulation')
        evidence={k:add_source(sid+'-'+k.replace('_','-'),'data',True) for k in Q.SINGLE}
        for k in Q.LISTS:
            if k in ('prop_measurements','prop_art') and not props:continue
            evidence[k]=[add_source(sid+'-'+k.replace('_','-'), 'environment-prop-rgba' if k=='prop_art' else 'data',k!='prop_art')]
        lanes[sid]=(z,[r],[a],evidence,720+240*j)
    def role(p,k=None,source=False):
        if p['id'] not in pins or pins[p['id']]!=(p,source) or k!=p['kind']:raise ValueError('foreign/stale exact declared evidence role')
        return p['id']
    def add(scene,suffix,mode,ids,guards=(),params=None):
        i=scene+'-'+suffix;params=dict(params or {},output_id=i)
        worker,dept,makes=DG.declaration(mode,i,params)
        assert [x['id'] for x in makes]==[i]
        # Actual DG extension below verifies the exact full declared dependency
        # and guard complement, not a hand-fabricated coordinator verdict.
        out[i]=makes;requests.append(dict(id=i,mode=mode,needs=[*ids,*guards],inputs=ids,params=params));return i
    return dict(name='chapter state fixture',fps=[24,48,60],stages=stages),requests,holds,lanes,role,add

class Tests(unittest.TestCase):
    def test_actual_dg_one_and_two_complete_state_lanes(self):
        with tempfile.TemporaryDirectory() as t:
            for n in (1,2):
                for props in (False,True):
                    P,qs,holds,lanes,role,add=fixture(n,props);rows=[]
                    for scene,(z,rigs,arts,E,terminal) in lanes.items():
                        row=Q.continue_state(add,z,scene,'normalized','reading',rigs,arts,E,terminal,lambda *v:holds.append(v),role,prop_count=int(props));rows.append(row)
                    self.assertFalse(holds);self.assertTrue(all('state_join' in r for r in rows))
                    p=DG.extend(P,qs,Path(t).resolve())['project'];by,outs,edges,anc,selected,guards=PC.project_structure(p,PL.POLICY,ROOT,Path(t).resolve())
                    self.assertEqual(len({v['path'] for q in p['stages'] for v in q['makes']}),sum(len(q['makes']) for q in p['stages']))
                    for row,(_,rigs,arts,E,terminal) in zip(rows,lanes.values()):
                        j=row['state_join'];proof=row['prop_proof'];vis=row['actor_visibility'];air=row['air_tracks']
                        self.assertEqual({v['kind'] for _,v in selected[j].values()},set(NJ.ROLES.values())|{'skeleton'});self.assertEqual(set(guards[j]),set())
                        self.assertEqual(set(guards[vis]),set(arts));self.assertEqual(set(selected[vis]),{row['motion'],row['camera'],*rigs})
                        self.assertIn(row['air_calibration'],selected[air]);self.assertEqual(by[proof]['makes'][0]['frames'],[0,terminal]);self.assertEqual(by[proof]['makes'][0]['kind'],PP.KIND)
                        self.assertTrue(all(not by[k].get('diagnostic') for k in row.values() if k in by))
                        self.assertEqual(RUN.coordinator_mode(by[j]),NJ.KIND)
                    self.assertFalse(DG.extend(P,qs,Path(t).resolve())['release_authorized'])
    def test_missing_signed_world_field_or_prop_evidence_is_explicit_hold(self):
        for missing in ('continuity_author_review','world_directive_review','wind_review','air_field_reference','air_material_references','prop_review_packet','prop_measurements','prop_art'):
            P,qs,holds,lanes,role,add=fixture(1);scene,(z,rigs,arts,E,terminal)=next(iter(lanes.items()));E.pop(missing)
            row=Q.continue_state(add,z,scene,'normalized','reading',rigs,arts,E,terminal,lambda *v:holds.append(v),role,prop_count=1)
            self.assertTrue(holds,missing);self.assertNotIn('state_join',row,missing);self.assertTrue(any(missing in why for _,why in holds),holds)
            with tempfile.TemporaryDirectory() as t:DG.extend(P,qs,Path(t).resolve())
        P,qs,holds,lanes,role,add=fixture(1);scene,(z,rigs,arts,E,terminal)=next(iter(lanes.items()));E['world_directive_source']['sha256']='b'*64
        with self.assertRaisesRegex(ValueError,'foreign/stale'):Q.continue_state(add,z,scene,'normalized','reading',rigs,arts,E,terminal,lambda *v:holds.append(v),role,prop_count=1)
if __name__=='__main__':unittest.main(verbosity=2)
