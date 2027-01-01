"""Pure numeric proof controls. No source approval, real signing, art or media."""
import copy,sys,tempfile,unittest,json
from pathlib import Path
import numpy as np
R=Path(__file__).resolve().parents[1];sys.path[:0]=[str(R),str(R/'regress'),str(R/'studio')]
from world import prop_production as Q,prop_continuity as PC
from manifest import Manifest
import gateset as GS

class Tests(unittest.TestCase):
    def test_bounded_static_and_swept_clearance(self):
        for x,h in [(.1,.2),(.3,.06)]:
            V=np.array([[i,j,k] for i in [-x,x] for j in [0,h] for k in [-x,x]])
            floor=np.array([[-2.,0.,-2.],[-2.,0.,2.],[2.,0.,2.],[2.,0.,-2.]])
            static={'floor':(floor,np.array([0,1,0]),{})}
            Q.sweep_axis(V,[np.zeros(3),np.zeros(3)],static,{})
            Q.sweep_axis(V,[np.zeros(3),np.array([0,.5,0]),np.array([0,.5,.8]),np.array([0,0,.8])],static,{})
            with self.assertRaisesRegex(Q.Hold,'cross world support'):
                Q.sweep_axis(V,[np.array([0,.5,0]),np.array([0,-.5,0])],static,{})
            with self.assertRaisesRegex(Q.Hold,'overlap prop'):
                Q.sweep_axis(V,[np.zeros(3),np.array([.8,0,0])],static,{'other':(np.array([.35,-.01,-.2]),np.array([.45,h+.01,.2]))})
            vertical=np.array([[.4,-1.,-1.],[.4,1.,-1.],[.4,1.,1.],[.4,-1.,1.]])
            with self.assertRaisesRegex(Q.Hold,'nonhorizontal'):
                Q.sweep_axis(V,[np.zeros(3),np.array([.8,0,0])],{'wall':(vertical,np.array([1,0,0]),{})},{})
    def test_incomplete_calibration_and_wrong_units(self):
        for pid,material,mass in [('cup','ceramic',.22),('clock','wood',1.1)]:
            row=dict(id=pid,geometry_sha256='a'*64,material=material,mass_kg=mass,shape={'kind':'box','size':[.2,.3,.2]},support_surfaces=['table'],material_source={'sha256':'x'},transport=None)
            raw=dict(format=Q.MEAS,prop=pid,method='synthetic test label only',measured=True,geometry_sha256=row['geometry_sha256'],material=material,mass_kg=mass,shape=row['shape'],support_surfaces=['table'],transport_measurements=None,source_observations=['mock'])
            # Structural/numerical test only; no signature, verified actual
            # source or even real raw observation supplied. Gate not invoked.
            Q.measurement(row,raw,{'sha256':'x'})
            fields={'shape':'m','material':'material-id','mass_kg':'kg','geometry_sha256':'sha256','support_surfaces':'surface-id-set'}
            obs=[dict(format=Q.OBS,prop=pid,field=k,unit=v,measured_value=raw[k],instrument='synthetic test',source_identity='fixture') for k,v in fields.items()]
            Q.observation(raw,obs)
            with self.assertRaisesRegex(Q.Hold,'incomplete'):Q.observation(raw,obs[:-1])
            bad=copy.deepcopy(obs);bad[2]['unit']='g'
            with self.assertRaisesRegex(Q.Invalid,'value/units'):Q.observation(raw,bad)
            bad=copy.deepcopy(raw);bad['mass_kg']+=.1
            with self.assertRaisesRegex(Q.Invalid,'differs'):Q.measurement(row,bad,{'sha256':'x'})
            bad=copy.deepcopy(raw);bad['measured']=False
            with self.assertRaisesRegex(Q.Hold,'measurements missing'):Q.measurement(row,bad,{'sha256':'x'})
    def test_missing_exact_gate_roles(self):
        with tempfile.TemporaryDirectory() as t:
            root=Path(t);m=Manifest(root/'manifest.json',project='synthetic-metadata-control')
            d=dict(format=Q.FORMAT,project_identity={'fixture':'metadata-only'},roles={},measurements={},art={},author='fixture',author_statement=None,approval=None)
            (root/'packet.json').write_text(json.dumps(d));m.register('packet',Q.KIND,'packet.json',frames=[0,240])
            c=GS.Ctx(root,{},root/'packet.json',m=m,id='packet')
            f=Q.gate(c);self.assertEqual(f[0]['verdict'],'FAIL');self.assertIn('incomplete exact native role roster',f[0]['observed'])
            import policy as PL
            self.assertEqual(GS.run_gates(m,'packet',PL.POLICY,c)['production'],'FAIL')
            from studio import production_contract as C,capability_preflight as CP,department_graph as D
            req=C.requirements('typed-text','wordless',['cook'],[24])
            self.assertTrue(req['prop-continuity'].optional);self.assertFalse(req[Q.KIND].optional);self.assertIn(Q.KIND,req['render-request'].guard_direct)
            self.assertEqual(C.GATE_FLOOR[Q.KIND],{'production'});self.assertEqual(CP.GROUPS['props'],{Q.KIND:('production',)})
            w,dept,decl=D.declaration(Q.KIND,'p',dict(output_id='p',terminal_i=240))
            self.assertEqual((w,dept,decl[0]['frames']),('world/prop_production.py','world',[0,240]))
    def test_worker_packet_requires_exact_current_roles(self):
        from motion import worker as W
        from world import record_worker as RW
        with tempfile.TemporaryDirectory() as d:
            root=Path(d);entries={}
            def put(i,kind,o,draft=False):
                f=root/(i+'.json');b=W.canon(o)+b'\n';f.write_bytes(b)
                entries[i]=dict(path=str(f.resolve()),kind=kind,version=1,fingerprint=('a'*64),sha256=W.sha(b),parents=[],draws=None,draft=draft)
            # The worker only copies a source packet; arbitrary stub role bytes
            # never satisfy the independent production gate.
            for role,kind in Q.ROLES.items():put(role,kind,{'fixture':role})
            doc=dict(format=Q.FORMAT,project_identity={'fixture':'metadata-only'},roles={r:RW.pin(r,entries) for r in Q.ROLES},measurements={},art={},author='fixture',author_statement=None,approval=None);put('raw','data',doc)
            self.assertEqual(json.loads(Q.build(entries)[Q.KIND+'.json']),doc)
            import subprocess
            snap=root/'inputs.json';snap.write_bytes(W.canon(entries))
            out=(root/'output').resolve()
            proc=subprocess.run([sys.executable,str(R/'world/prop_production.py'),'--inputs',str(snap),'--output',str(out)],capture_output=True,text=True,timeout=30)
            self.assertEqual(proc.returncode,0,proc.stdout+proc.stderr)
            self.assertEqual(json.loads((out/(Q.KIND+'.json')).read_text()),doc)
            (root/'motion.json').write_text('{}')
            proc=subprocess.run([sys.executable,str(R/'world/prop_production.py'),'--inputs',str(snap),'--output',str((root/'tampered').resolve())],capture_output=True,text=True,timeout=30)
            self.assertEqual(proc.returncode,2);self.assertIn('source bytes differ',proc.stdout);self.assertFalse((root/'tampered').exists())

            for fault in ('stale','draft','extra'):
                e=copy.deepcopy(entries)
                if fault=='stale':e['motion']['version']=2
                elif fault=='draft':e['motion']['draft']=True
                else:e['foreign']=dict(e['raw'],kind='actor-state-plan')
                with self.assertRaises(ValueError):Q.build(e)

    def test_actual_two_adaptive_material_routes(self):
        from f6_metric_layout import contract_fixture
        from motion import layout_author as A,worker as W,stage as ST
        from f6_motion import S
        from f6_plan_world import data,compile
        from world import plan_world as PW,motion3_air as AIR
        with tempfile.TemporaryDirectory() as d:
            root=Path(d)
            for text,material in [('A cook waits by a wooden table. The cook looks at a cup.','ceramic'),('A clerk waits by a wooden counter. The clerk looks at a clock.','metal')]:
                p,raw,c,rigs,paths=contract_fixture(1,root,text)
                kit=dict(format=A.FORMAT,source='synthetic numeric region contract',clearance_m=c['clearance_m'],objects=c['objects'],surfaces=c['surfaces'],anchors=c['anchors'],routes=c['routes'],default_facing={'spawn':{'bearing_deg':0}},action_bindings=c['action_constraints'])
                rb={k:v['skeleton'] for k,v in c['actors'].items()};props={pid:{k:v for k,v in q.items() if k!='anchor'} for pid,q in c['props'].items()}
                for pid,r in props.items():r['material']=dict(id=material,source='synthetic material fixture (not approval)',sha256='1'*64)
                kb=W.canon(kit);_,l,rep=A.compile(raw,kb,pins=dict(plan=W.sha(raw),kit=W.sha(kb)),skeletons=rigs,rig_bindings=rb,prop_assets=props)
                stage=ST.from_plan(p,l['layout']);self.assertFalse(ST.problems(stage));self.assertTrue(all(t['material']==material and t['material_source']==props[t['id']]['material'] for t in stage['things']))
                bad=copy.deepcopy(l['layout']);next(iter(bad['things'].values()))['material']['sha256']='bad'
                self.assertTrue(ST.problems(ST.from_plan(p,bad)))
                bad=copy.deepcopy(props);next(iter(bad.values()))['material']['sha256']='bad'
                with self.assertRaises(ValueError):A.compile(raw,kb,pins=dict(plan=W.sha(raw),kit=W.sha(kb)),skeletons=rigs,rig_bindings=rb,prop_assets=bad)
                m,camera,err=S.solve_bundle(stage,paths);self.assertIsNotNone(m,err)
                self.assertTrue(all(f['material']==material for f in m['surfaces'] if f['object'] in props))
                _,_,d=data(1,text);n=m['samples_n'];who=p['characters'][0]['id'];look=next(a for a in p['actions'] if a['verb']=='look');i=p['timing']['actions'][look['id']]['effect']*10
                d['plan_sha256']=PW.raw_sha(PW.canon(p));d['stage_sha256']=PW.raw_sha(PW.canon(stage))
                actor=d['actors'][who][0];d['actors'][who]=[dict(actor,i=[0,i-1]),dict(actor,i=[i,n-1],attention=dict(kind='prop',prop=look['target']))]
                e=d['air']['entities'][0];a,b=AIR.anchor_rows(PC.ACT.MotionClock.from_motion(m),m,e['anchor'])[:2];e['initial_tip_velocity_mps']=[float((v-u)*240) for u,v in zip(a,b)]
                d['air']['coverage']=[dict(id=q['id'],effects=[e['id']] if q['id']==who else [],source='synthetic fixture',fixture=True,none_reason='rigid fixture') for q in stage['people']+stage['things']+stage['objects']]
                out=compile(p,stage,d,m,diagnostic=True);self.assertTrue(out['actor_state_plan'],out['unresolved']);self.assertTrue(out['air_spec'],out['unresolved'])
                args=[p,stage,m,out['actor_state_plan'],out['tracks']['actor'],out['air_roster'],out['air_spec'],out['tracks']['air'],camera];args=[json.loads(W.canon(x)) for x in args]
                numeric=PC.analyze(*args[:-1],CAM=args[-1]);geometry=Q.prop_geometry(*args[:3],numeric)
                self.assertTrue(all(r['mode']=='STATIONARY_REST' and r['material']==material for r in geometry['props'].values()))
                self.assertFalse(geometry['production_release']);self.assertTrue(geometry['final_visual_review_required'])
                # This structural numeric result is not an approval; no actual
                # measurement/art/source grants or independent reviewer present.

    def test_signature_facts_bind_all_material_and_art(self):
        d=dict(format=Q.FORMAT,project_identity={'fixture':'metadata-only'},roles={'motion':{'id':'m'}},measurements={'cup':{'sha256':'a'*64}},art={'cup':[{'sha256':'b'*64}]},author='author',author_statement=None,approval=None)
        m=dict(id='m',version=1,fp='c'*64,sha256='d'*64);f=Q.facts(d,'original',m)
        for path in ('measurements','art','roles'):
            q=copy.deepcopy(d);q[path]={}
            self.assertNotEqual(Q.facts(q,'original',m)['evidence'],f['evidence'])
        self.assertNotEqual(Q.facts(d,'foreign',m),f)
        self.assertNotEqual(Q.facts(d,'original',{**m,'version':2}),f)
    def signed_packet(self,root):
        import keys,uuid
        from character.common import signed
        trust,people=keys.make(root/'throwaway',{'author':'owner','reviewer':'reviewer','another':'reviewer'})
        d=dict(format=Q.FORMAT,project_identity={'fixture':'metadata-only'},roles={'motion':{'id':'m'}},measurements={'cup':{'sha256':'a'*64}},art={'cup':[{'sha256':'b'*64}]},author='author',author_statement=None,approval=None)
        m=dict(id='m',version=1,fp='c'*64,sha256='d'*64)
        def sign(f,who):return signed(f,who,'2026-12-31T00:00:00Z',uuid.uuid4().hex)
        d['author_statement']=sign(Q.author_facts(d,'original',m),people['author'])
        d['approval']=sign(Q.facts(d,'original',m),people['reviewer'])
        return trust,people,d,m,sign
    def test_independent_signed_author_and_reviewer(self):
        with tempfile.TemporaryDirectory() as t:
            trust,people,d,m,sign=self.signed_packet(Path(t))
            ledger={}
            self.assertTrue(Q.verify_signers(d,'original',m,trust,ledger))
            self.assertTrue(Q.verify_signers(d,'original',m,trust,ledger))
            self.assertEqual(len(ledger),2) # two distinct accountable decisions
    def test_unsigned_stale_and_same_key_author_rejected(self):
        with tempfile.TemporaryDirectory() as t:
            trust,people,d,m,sign=self.signed_packet(Path(t))
            # A formerly unsigned/free-text author never becomes accountable
            # merely because a reviewer can sign the packet.
            q=copy.deepcopy(d);q['author_statement']=None;q['approval']=sign(Q.facts(q,'original',m),people['reviewer'])
            with self.assertRaisesRegex(Q.Hold,'signed accountable'):Q.verify_signers(q,'original',m,trust,{})
            q=copy.deepcopy(d);q['author']='another';q['approval']=sign(Q.facts(q,'original',m),people['reviewer'])
            with self.assertRaisesRegex(Q.Invalid,'author facts'):Q.verify_signers(q,'original',m,trust,{})
            for field in ('measurements','roles','art','project_identity'):
                q=copy.deepcopy(d);q[field]={};q['approval']=sign(Q.facts(q,'original',m),people['reviewer'])
                with self.assertRaisesRegex(Q.Invalid,'author facts'):Q.verify_signers(q,'original',m,trust,{})
            with self.assertRaisesRegex(Q.Invalid,'author facts'):Q.verify_signers(d,'other-project',m,trust,{})
            with self.assertRaisesRegex(Q.Invalid,'author facts'):Q.verify_signers(d,'original',{**m,'version':2},trust,{})
            q=copy.deepcopy(d);q['author_statement']=sign(Q.author_facts(q,'original',m),people['author'])
            with self.assertRaisesRegex(Q.Invalid,'reviewer facts'):Q.verify_signers(q,'original',m,trust,{})
            # Assign a separate test principal to the author's exact same key;
            # principal-only checks would accept an alias.
            roles=json.loads((trust/'roles.json').read_text());roles['author-alias']='reviewer';(trust/'roles.json').write_text(json.dumps(roles))
            line=next(x for x in (trust/'allowed_signers').read_text().splitlines() if x.startswith('author '))
            with (trust/'allowed_signers').open('a') as f:f.write(line.replace('author ','author-alias ',1)+'\n')
            alias=Q.SG.Signer(people['author'].key,'author-alias')
            q=copy.deepcopy(d);q['approval']=sign(Q.facts(q,'original',m),alias)
            with self.assertRaisesRegex(Q.Invalid,'shared signing key'):Q.verify_signers(q,'original',m,trust,{})
            q=copy.deepcopy(d);q['approval']=sign(Q.facts(q,'original',m),people['author'])
            with self.assertRaisesRegex(Q.Invalid,'owner alone'):Q.verify_signers(q,'original',m,trust,{})
            q=copy.deepcopy(d);q['author']='reviewer';q['author_statement']=sign(Q.author_facts(q,'original',m),people['reviewer']);q['approval']=sign(Q.facts(q,'original',m),people['reviewer'])
            with self.assertRaisesRegex(Q.Invalid,'self-authored'):Q.verify_signers(q,'original',m,trust,{})
if __name__=='__main__':unittest.main(verbosity=2)
