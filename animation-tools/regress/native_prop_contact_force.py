"""Actual two source-to-native numeric worlds, no media/provider/real keys."""
import copy,sys,tempfile,unittest,json
from pathlib import Path
R=Path(__file__).resolve().parents[1];sys.path[:0]=[str(R),str(R/'regress'),str(R/'studio'),str(R/'gates')]
from world import native_prop_contact_force as F,plan_world as PW
from f6_plan_world import data,compile,numeric_skeleton,S
from unittest.mock import patch

class Tests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp=tempfile.TemporaryDirectory();cls.root=Path(cls.tmp.name);paths={k:numeric_skeleton(cls.root,k) for k in ('small','tall')};cls.controls=[]
        for text in ('A cook waits by a wooden table. The cook looks at a cup.','A clerk waits by a wooden counter. The clerk looks at a clock.'):
            p,s,d=data(1,text);m,c,e=S.solve_bundle(s,paths)
            assert m is not None,e
            who=p['characters'][0]['id'];a=m['samples'][0]['actors'][who]['joints']['head'];b=m['samples'][1]['actors'][who]['joints']['head'];d['air']['entities'][0]['initial_tip_velocity_mps']=[(y-x)*240 for x,y in zip(a,b)]
            # Native look source requires actual named prop attention at exact
            # semantic effect, not arbitrary diagnostic point.
            look=next(q for q in p['actions'] if q['verb']=='look');i=p['timing']['actions'][look['id']]['effect']*10
            actor=d['actors'][who][0];d['actors'][who]=[dict(actor,i=[0,i-1]),dict(actor,i=[i,m['samples_n']-1],attention=dict(kind='prop',prop=look['target']))]
            out=compile(p,s,d,m,diagnostic=True);assert out['actor_state_plan'],out['unresolved']
            cls.controls.append(tuple(json.loads(PW.canon(z)) for z in (p,s,m,out['tracks']['actor'])))
    @classmethod
    def tearDownClass(cls):cls.tmp.cleanup()
    def fixture(self,i=0):return copy.deepcopy(self.controls[i])
    def test_actual_two_noncontact_props(self):
        for k in (0,1):
            q=self.fixture(k);d=F.classify(*q);self.assertFalse(d['holds']);self.assertTrue(d['props'])
            for v in d['props'].values():
                self.assertEqual(v['mode'],'PASSIVE_REST_NO_ACTOR_CONTACT_FORCE_OWED');self.assertFalse(v['unmeasured_actor_force']);self.assertFalse(v['contact_spans']);self.assertTrue(v['support_ids'])
    def actual_contact(self,q,mode='touch',part='Rhand',patch='Rpalm'):
        p,s,m,t=q;pid=s['things'][0]['id'];who=s['people'][0]['id'];f=next(x['id'] for x in m['surfaces'] if x['object']==pid)
        m['contacts'].append(dict(id='actual-interaction-fixture',mode=mode,a=dict(actor=who,part=part,patch=patch),b=dict(object=pid,surface=f),i=dict(hold=[1,7]),load=None))
        t['inputs']['motion_sha256']=F.W.sha(F.W.canon(m));return pid
    def test_braced_or_touched_prop_never_passive(self):
        for k in (0,1):
            for mode,part,patch in [('touch','Rhand','Rpalm'),('plant','Lfoot','Lsole'),('rest','chest','chest')]:
                q=self.fixture(k);pid=self.actual_contact(q,mode,part,patch);d=F.classify(*q);r=d['props'][pid]
                self.assertEqual(r['mode'],'ACTOR_PROP_CONTACT_FORCE_REQUIRED');self.assertTrue(r['unmeasured_actor_force']);self.assertEqual(r['contact_spans'],[[1,7]])
                self.assertTrue(any('unsupported prop contact force' in h['reason'] for h in d['holds']))
    def test_missing_source_contact_cannot_get_exemption(self):
        # Real source planner and native brace currently have no material
        # contact. This is a genuine uncovered source interaction, not an
        # invented source contact or monkeypatched check.
        p,s,d=data(1,'A clerk waits by a wooden counter. The clerk braces against a clock.')
        self.assertFalse(p['unresolved']);m,c,e=S.solve_bundle(s,{'small':numeric_skeleton(self.root,'small')});self.assertIsNotNone(m,e)
        who=p['characters'][0]['id'];a=m['samples'][0]['actors'][who]['joints']['head'];b=m['samples'][1]['actors'][who]['joints']['head'];d['air']['entities'][0]['initial_tip_velocity_mps']=[(y-x)*240 for x,y in zip(a,b)]
        out=compile(p,s,d,m,diagnostic=True);self.assertTrue(out['actor_state_plan'],out['unresolved'])
        args=[json.loads(PW.canon(z)) for z in (p,s,m,out['tracks']['actor'])]
        v=F.classify(*args);pid=next(x['target'] for x in p['actions'] if x['verb']=='brace');q=v['props'][pid]
        self.assertFalse(q['native_contacts']);self.assertTrue(q['unmeasured_actor_force']);self.assertTrue(any('source physical target lacks exact native' in h['reason'] for h in v['holds']))
    def test_floating_and_stale_source(self):
        q=self.fixture();p,s,m,t=q;pid=s['things'][0]['id'];o=next(x for x in m['objects'] if x['id']==pid);o['transforms'][0]['p'][1]+=1;t['inputs']['motion_sha256']=F.W.sha(F.W.canon(m));d=F.classify(*q)
        self.assertEqual(d['props'][pid]['mode'],'PASSIVE_PROP_GEOMETRY_UNRESOLVED');self.assertTrue(d['holds'])
        q=self.fixture();q[3]['inputs']['motion_sha256']='0'*64
        with self.assertRaisesRegex(ValueError,'foreign source actor state'):F.classify(*q)
    def test_exact_grip_digit_transition_not_double_force(self):
        tr=dict(format=F.CAL.PT.FORMAT);material={'grip':dict(actor='cook',object='cup',side='R',transport=tr,support={'source_relation':{'format':'supported-lift-source-1'}},close_i=[1,4],open_i=[11,13])}
        base=dict(actor='cook',side='R',part='Rhand',patch='Rpalm',surface='a',load=dict(claim=None,unit='N'),contact_parent=None,phase=None)
        rows=[dict(base,id='grip',mode='grip',span=[4,10],contact_kind=None),dict(base,id='digit',mode='touch',part='Rthumb3',patch='Rthumb_pad',span=[5,8],contact_kind=None),dict(base,id='close',mode='touch',span=[1,3],contact_kind='grasp_transition',contact_parent='grip',phase='close'),dict(base,id='brush',mode='touch',span=[6,7],surface='b',contact_kind='edge_brush')]
        surfaces={'a':dict(local=[[0,0,0],[0,1,0],[1,1,0],[1,0,0]]),'b':dict(local=[[0,0,0],[0,1,0],[0,1,1],[0,0,1]])}
        g,b=F.assign_groups('cup',rows,material,surfaces);self.assertFalse(b);self.assertEqual(set(g[0]['contact_ids']),{'grip','digit'});self.assertEqual(set(g[0]['nonbearing_contact_ids']),{'close','brush'})
        for kind in ('load','wrong-parent','outside-phase','foreign-side','no-adjacency'):
            x=copy.deepcopy(rows);s=copy.deepcopy(surfaces)
            if kind=='load':x[2]['load']['claim']=2
            elif kind=='wrong-parent':x[2]['contact_parent']='foreign'
            elif kind=='outside-phase':x[2]['span']=[2,4]
            elif kind=='foreign-side':x[2]['side']='L'
            else:s['b']['local']=[[9,0,0],[9,1,0],[9,1,1],[9,0,1]]
            _,b=F.assign_groups('cup',x,material,s);self.assertTrue(b)
    def test_calibration_numeric_not_authority(self):
        group=dict(grip='grip',actor='cook',prop='cup',side='R',span=[2,7],contact_ids=['grip','thumb'])
        scope=dict(clock=dict(samples_n=10),props={'cup':dict(mode='ACTOR_PROP_CONTACT_FORCE_REQUIRED',groups=[group])})
        report=dict(format=F.CAL.REPORT,source_kind='SYNTHETIC_NUMERIC',scope=[0,9],samples_n=10,checked=10,failures=[],full_numeric_coverage=True,work_order_sha256='a'*64,calibration_sha256='b'*64,pressure_peak_Pa={'digit':20.},ground_peak_N={'ground':30.})
        with self.assertRaisesRegex(ValueError,'missing actual independent'):F.qualified_scope(scope,report,'a'*64,group)
        r=dict(report,source_kind='INDEPENDENT_MEASURED',checked=9)
        with self.assertRaisesRegex(ValueError,'not feasible'):F.qualified_scope(scope,r,'a'*64,group)
        r=dict(report,source_kind='INDEPENDENT_MEASURED',scope=[2,7])
        with self.assertRaisesRegex(ValueError,'wrong force report clock'):F.qualified_scope(scope,r,'a'*64,group)
        with patch.object(F.CW,'selected_tree') as call:
            with self.assertRaises(ValueError):F.stage(None,None,None,[],[],None,{},approved_media=False)
            call.assert_not_called()
if __name__=='__main__':unittest.main()
