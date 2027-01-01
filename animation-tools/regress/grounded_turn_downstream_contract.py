"""Source-only static turn authority scope controls, never real clearance."""
import copy,sys,tempfile,unittest
from pathlib import Path
from unittest.mock import patch
ROOT=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(ROOT/'studio'),str(ROOT/'finish'),str(ROOT)]
import run as RUN,policy as PL,gateset as GS
from studio import production_contract as PC
from motion import grounded_turn_force_authority as TF
from studio.manifest import Manifest
from world import source_proof as WSP

class Controls(unittest.TestCase):
    def test_frontier_roles_and_no_turn_parity(self):
        frontier=('camera','world-directive-evidence','approved-continuity-compile','wind-transition-evidence','shots')
        for src,char in (('typed-text','native-generated'),('chapter-package','native-reuse')):
            for renderer in ('bloodshot','optical','ordinary-prop'):
                q=PC.requirements(src,'wordless',['Nia','Oren'],[24,48,60],character_mode=char,render_mode=renderer)
                for k in frontier:
                    self.assertIn(TF.KIND,q[k].guard_direct)
                    self.assertNotIn(TF.KIND,q[k].direct)
                for k in ('stage','motion',TF.WORK,TF.REVIEW):
                    self.assertNotIn(TF.KIND,q[k].guard_direct+q[k].direct)
                for k in (TF.WORK,TF.REVIEW,TF.KIND,TF.DIAG_WORK,'grounded-turn-force-source-documents'):
                    self.assertTrue(q[k].optional)
                self.assertEqual(q[TF.DIAG_WORK].mode,'diagnostic')
                self.assertEqual(dict(q[TF.WORK].exact_parent_kinds)['skeleton'],2)
                self.assertEqual(set(q[TF.WORK].guard_direct),{'articulation@Nia','articulation@Oren'})
                self.assertEqual(q[TF.KIND].direct,('motion',TF.WORK,TF.REVIEW))
                self.assertEqual(PC.expected_coordinator(TF.KIND,character_mode=char),TF.KIND)
                self.assertEqual(PC.GATE_FLOOR[TF.REVIEW],{TF.QG,TF.RG,TF.OG})
        old=PC.requirements('typed-text','wordless',['Nia'],[24])
        self.assertNotIn(TF.KIND,old)
        self.assertNotIn(TF.KIND,old['camera'].guard_direct)
    def test_declared_frontier_guard_and_full_scene_scope(self):
        # Partial real declaration (all omitted departments deliberately HOLD).
        # No source, authority or native motion is executed.
        with tempfile.TemporaryDirectory() as td:
            home=Path(td).resolve();stages=[];bindings={};outputs={}
            source=PC.sha(b'disposable')
            def given(role,kind='data'):
                i=role.replace('@','-');f=str(home/(i+'.json'))
                st=dict(id=i,department='intake' if role=='source' else 'motion',files=[f],kind=kind,assets={f:{'sha256':source}})
                stages.append(st);bindings[role]=[i];outputs[role]=PC.source_outputs(st,home,PL.POLICY,ROOT)[0]['id']
            Q=PC.requirements('typed-text','wordless',['Nia','Oren'],[24],character_mode='native-generated')
            def made(role,roles,guards=()):
                i=role.replace('@','-');v=Q[role];k=v.kinds[0][0]
                dep=[bindings[x][0] for x in (*roles,*guards)];o=dict(id=i+'-out',kind=k,path=i+'/out.json')
                run=['{py}','studio/run.py','{inputs}','{stage}']
                if role in TF.MODES:
                    o=TF.declaration(role,o['id']);run=['{py}',TF.WORKER,role]
                if role=='camera':
                    from motion import approved_native as AN
                    o=AN.declaration(AN.CAMERA,o['id']);run=['{py}',AN.WORKER,AN.CAMERA]
                st=dict(id=i,department=v.department,needs=dep,inputs=[outputs[x] for x in roles],run=run,makes=[o],diagnostic=v.mode=='diagnostic')
                if guards:st['guard_inputs']=[outputs[x] for x in guards]
                stages.append(st);bindings[role]=[i];outputs[role]=o['id']
                return st
            given('source');given('native-segment-model');given('grounded-turn-force-source-documents')
            made('plan',('source',))
            for a in ('Nia','Oren'):
                made('skeleton@'+a,('plan',));made('articulation@'+a,('skeleton@'+a,))
            made('layout',('plan','skeleton@Nia','skeleton@Oren'))
            made('stage',('plan','layout'))
            made('motion',('plan','layout','stage','skeleton@Nia','skeleton@Oren'))
            work=made(TF.WORK,Q[TF.WORK].direct,Q[TF.WORK].guard_direct)
            made(TF.REVIEW,Q[TF.REVIEW].direct)
            made(TF.KIND,Q[TF.KIND].direct)
            camera=made('camera',Q['camera'].direct,Q['camera'].guard_direct)
            project=dict(name='disposable-turn-contract',fps=[24],stages=stages)
            scope=dict(format=PC.FORMAT,project=project['name'],project_sha256='',source_mode='typed-text',source_sha256=source,audio_mode='wordless',cast=['Nia','Oren'],rates=[24],bindings=bindings,auxiliary=[],character_mode='native-generated')
            def faults(p=project):
                raw=PC.canon(p);ss=dict(scope,project_sha256=PC.sha(raw));s=PC.canon(ss)
                r=PC.examine(raw,s,PC.sha(s),policy=PL.POLICY,routes=GS.ROUTES,root=ROOT,home=home)
                self.assertFalse(r['production_ready']);return r['structural_faults']
            self.assertFalse([x for x in faults() if x['code'].startswith('TURN_FORCE')],faults())
            def attack(stage,fn):
                p=copy.deepcopy(project);fn(next(x for x in p['stages'] if x['id']==stage['id']));return faults(p)
            kid=outputs[TF.KIND]
            def substitute(st):
                st['guard_inputs'].remove(kid);st['inputs'].append(kid)
            self.assertTrue(any(x['code']=='TURN_FORCE_SEMANTIC_SUBSTITUTION' for x in attack(camera,substitute)))
            def drop(st):
                st['guard_inputs'].remove(kid);st['needs'].remove(bindings[TF.KIND][0])
            self.assertTrue(any(x['role']=='camera' and x['code']=='MISSING_DIRECT_INPUT' for x in attack(camera,drop)))
            def omit_rig(st):
                st['needs'].remove(bindings['skeleton@Oren'][0]);st['inputs'].remove(outputs['skeleton@Oren'])
            self.assertTrue(any(x['code']=='TURN_FORCE_EXACT_RIG_SCOPE' for x in attack(work,omit_rig)))

    def test_scope_guard_not_measurement(self):
        # Actual registered disposable data, not a real measured authority.
        with tempfile.TemporaryDirectory() as td:
            home=Path(td);m=Manifest(home/'manifest.json',project='disposable-turn-scope')
            def reg(i,k,d,parents=(),guards=()):
                f=home/(i+'.json');f.write_bytes(PC.canon(d));m.register(i,k,str(f),parents=list(parents),guard_parents=list(guards),draft=False)
            reg('stage','stage',{'requests':[{'params':{'grounded_target_turn':{}}}]})
            reg('motion','motion',{},['stage'])
            reg('other','data',{})
            reg('authority',TF.KIND,{'motion':TF.N.pin(m,'motion')},['motion'])
            reg('guard-only','data',{},['other'],['motion'])
            rec={i:(m.file(i),a) for i,a in m.d['artifacts'].items()}
            with self.assertRaisesRegex(ValueError,'missing exact grounded turn'):WSP.exact_wsp_guards(m,rec,['motion'],[])
            with self.assertRaises(ValueError):WSP.exact_wsp_guards(m,rec,['motion'],['authority'])
            with self.assertRaises(ValueError):WSP.exact_wsp_guards(m,rec,['motion'],['other'])
            # Mock deliberately applies only to the final already-tested
            # physics verifier. This establishes routing, not approval.
            with patch.object(TF,'verified_authority',return_value=True):
                self.assertEqual(WSP.exact_wsp_guards(m,rec,['motion'],['authority']),('authority',))
                for selected,guards in ((['other'],['authority']),(['guard-only'],['authority']),(['motion'],['authority','authority']),(['motion'],['authority','other'])):
                    with self.assertRaises(ValueError):WSP.exact_wsp_guards(m,rec,selected,guards)
            self.assertTrue(TF.production_hold(m,['motion'],[],qualification_scope=['authority']))
            # Paired no-turn is not held, even with unrelated authority in
            # the manifest; explicitly selecting a foreign guard is refused.
            reg('ordinary-stage','stage',{'requests':[{'verb':'idle','params':{}}]})
            reg('ordinary-motion','motion',{},['ordinary-stage'])
            rec={i:(m.file(i),a) for i,a in m.d['artifacts'].items()}
            self.assertEqual(WSP.exact_wsp_guards(m,rec,['ordinary-motion'],[]),())
            self.assertFalse(TF.production_hold(m,['ordinary-motion'],[],qualification_scope=[]))
            with self.assertRaisesRegex(ValueError,'foreign grounded turn'):WSP.exact_wsp_guards(m,rec,['ordinary-motion'],['authority'])
    def test_actual_source_jump_and_turn_conditional_frontiers(self):
        from regress import f6_grounded_jump as J, f6_grounded_turn as T
        from motion import approved_native as AN,solve as SOL
        with tempfile.TemporaryDirectory() as td:
            home=Path(td)
            for k in (0,1):
                h=home/str(k);h.mkdir()
                jh=h/'jump';jh.mkdir();P,L,S,rig,a=J.fixture(jh,k)
                with self.assertRaisesRegex(ValueError,'requires exact selected reviewed pre-motion geometry authority'):AN.stage_scope(P,{'layout':L})
                # Exact source with no jump; independent explicit idle
                # phases and same surveyed support case, no authority owed.
                p=J.F.planner.make(J.F.story.text_source(('A guard waits in a corridor.','A gardener waits in a garden.')[k]),seconds=5,delivery_rates=(24,48,60))
                l=copy.deepcopy(L);l['requests']={v['id']:{'motion_phases':{'breathe':[f*10 for f in p['timing']['actions'][v['id']]['f']]}} for v in p['actions']}
                idle=AN.stage_scope(p,{'layout':l});self.assertEqual([r['verb'] for r in idle['requests']],['idle'])
                m0,err=SOL.solve(idle,rig);self.assertIsNotNone(m0,err)
                th=h/'turn';th.mkdir();p1,l1,turn,rig1,a1=T.fixture(th,k)
                m1,err=SOL.solve(turn,rig1);self.assertIsNotNone(m1,err)
                m=Manifest(h/'manifest.json',project='numeric-source-frontier-'+str(k))
                def reg(i,kind,d,parents=(),guards=()):
                    f=h/(i+'.json');f.write_bytes(TF.W.canon(d)+b'\n');m.register(i,kind,str(f),parents=list(parents),guard_parents=list(guards),draft=False)
                for i,plan,stage,motion in (('idle',p,idle,m0),('turn',p1,turn,m1)):
                    reg(i+'-plan','plan-2',plan);reg(i+'-stage','stage',stage,[i+'-plan']);reg(i+'-motion','motion',motion,[i+'-plan',i+'-stage'])
                rec={i:(m.file(i),a) for i,a in m.d['artifacts'].items()}
                self.assertEqual(WSP.exact_wsp_guards(m,rec,['turn-stage'],[]),()) # pre-motion source procurement
                self.assertEqual(WSP.exact_wsp_guards(m,rec,['idle-motion'],[]),())
                self.assertFalse(TF.production_hold(m,['idle-motion'],[],qualification_scope=[]))
                with self.assertRaisesRegex(ValueError,'missing exact grounded turn'):WSP.exact_wsp_guards(m,rec,['turn-motion'],[])
                self.assertTrue(TF.production_hold(m,['turn-motion'],[],qualification_scope=[]))
                # Registered but out-of-scope or forged guard cannot qualify.
                reg('foreign-authority',TF.KIND,{'motion':TF.N.pin(m,'idle-motion')},['idle-motion'])
                rec={i:(m.file(i),a) for i,a in m.d['artifacts'].items()}
                with self.assertRaises(ValueError):WSP.exact_wsp_guards(m,rec,['turn-motion'],['foreign-authority'])
                with self.assertRaisesRegex(ValueError,'foreign grounded turn'):WSP.exact_wsp_guards(m,rec,['idle-motion'],['foreign-authority'])
                print('actual source conditional frontiers',k,'idle native samples',m0['samples_n'],'turn native strict failures',m1['solver']['independent_native_checks']['failed'],flush=True)
if __name__=='__main__':unittest.main(verbosity=2)
