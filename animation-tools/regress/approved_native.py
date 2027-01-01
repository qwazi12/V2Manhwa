"""Data-only signed source/geometry fixture. Actual solve/F3/camera.

Existing C2/C3/art standing is MOCKED solely for numeric controls; no live
approval or media. Temporary disposable keys are never actual enrollment.
"""
import copy,tempfile,sys,unittest,os,json
from unittest.mock import patch
from pathlib import Path
R=Path(__file__).resolve().parents[1];sys.path[:0]=[str(R/'regress'),str(R/'studio'),str(R)]
from f5_generality import authored,contract,numeric_skeleton
from motion import approved_native as N,layout_approved as A,worker as W
from manifest import Manifest
from gateset import Ctx
from studio import native_gates as NG,run as RUN,production_contract as PC
from gates import motion_camera
import keys
class Tests(unittest.TestCase):
    def fixture(self,case,wait=False,respiration=None):
        t=tempfile.TemporaryDirectory();self.addCleanup(t.cleanup);base=Path(t.name).resolve();h=base/'project';h.mkdir()
        trust,sign=keys.make(base/'keys-temp',{'fixture-owner':'owner','fixture-reviewer':'reviewer','fixture-author':'reviewer'})
        project={'name':'fixture-approved-native','size':[160,120],'stages':[dict(id='model-source',files=[str(W.MODEL.resolve())])]}
        m=Manifest(h/'manifest.json',project=project['name'],trust=trust);p=authored(case['text'])
        def put(i,k,d,parents=(),guards=(),draft=False):
            f=h/(i+'.json');f.write_bytes(d if type(d) is bytes else W.canon(d)+b'\n');m.register(i,k,f.name,parents=parents,guard_parents=guards,draft=draft);return Ctx(R,project,f,m=m,id=i)
        put('story','story-source',p['source']);put('plan','plan-2',p,['story']);put('src-record','original-story-source-record',{},['story','plan'])
        rigs=[];sheets=[];arts=[];paths={}
        for i in {x[0] for x in case['actors'].values()}:
            f=Path(numeric_skeleton(base,i));d=json.loads(f.read_text());sheet=put('sheet-'+i,'character-sheet',dict(format='character-sheet-1',character=d['character'],fixture_note='NOT approved visual art; numeric test only'))
            d['fixture']=False;d['sheet']['sha256']=W.sha(sheet.file.read_bytes());f.write_bytes(W.canon(d)+b'\n');paths[i]=str(f)
            put('rig-'+i,'skeleton',f.read_bytes(),['sheet-'+i]);put('art-'+i,'articulation',dict(format='articulation-1',fixture_note='mocked upstream visual readiness only'),['sheet-'+i,'rig-'+i]);rigs.append('rig-'+i);sheets.append('sheet-'+i);arts.append('art-'+i)
        # Geometry-only disposable fixture. Actual adopted source actor
        # mapping is verified separately by f_adopted_actor_binding.
        put('fixture-design-jobs','design-job-set',{});adoptions=[]
        for i in rigs:
            a='fixture-adoption-'+i;put(a,'candidate-design-adoption',{});adoptions.append(a)
        pb,c,ss=contract(p,case,paths);self.assertEqual(pb,m.file('plan').read_bytes())
        anchors=copy.deepcopy(c['anchors'])
        for a in anchors.values():
            if a['role']=='actor spawn':a['role']='entry'
        action={}
        for a in p['actions']:
            i,j=[x*10 for x in p['timing']['actions'][a['id']]['f']]
            if a['verb']=='walk':
                ta=round(min(1.,.35*(j-i)/240)*240);action[a['id']]=dict(source='explicit synthetic independently reviewed action timing and first-foot fixture',part='L',motion_phases=dict(start=[i,i+ta],cycle=[i+ta,j-ta],settle=[j-ta,j]))
                if respiration is not None:
                    from motion import moving_respiration as MR
                    from character import skeleton as SK
                    rigkey=case['actors'][a['actor']][0];raw=ss[rigkey];sk=SK.Skeleton(json.loads(raw))
                    action[a['id']]['params']={MR.PARAM:dict(format=MR.FORMAT,actor=a['actor'],action=a['id'],plan_sha256=p['plan_sha256'],rig_sha256=W.sha(raw),source=copy.deepcopy(a['prov']),torso_length_m=sum(sk.length(j) for j in ('spine1','spine2','chest')),amplitude_deg=respiration['amplitude_deg'],period_s=respiration['period_s'],phase_rad=respiration['phase_rad'],chest_excursion_m=respiration['chest_excursion_m'],calibration='disposable synthetic metric posture calibration; not observed human tissue or actual source art')}
            elif wait:action[a['id']]=dict(source='explicit synthetic source idle interval',motion_phases=dict(breathe=[i,j]))
        K=dict(format=A.LA.FORMAT,source='synthetic finite current metric geometry fixture',clearance_m=c['clearance_m'],objects=c['objects'],surfaces=c['surfaces'],anchors=anchors,routes=c['routes'],default_facing={x['anchor']:x['facing'] for x in c['actors'].values()},action_bindings=action)
        B=dict(format=A.LR.FORMAT,bindings={x:y['skeleton'] for x,y in c['actors'].items()},rig_sha256={k:W.sha(v) for k,v in ss.items()})
        Pr=dict(format='metric-prop-geometry-1',props={p:{k:v for k,v in a.items() if k!='anchor'} for p,a in c['props'].items()})
        vals={};rows=[];u=p['source']['units'][0]
        for role,d in [('kit',K),('bindings',B),('props',Pr)]:
            for tag,v in A.leaves(d):
                key=role+tag;vals[key]=v;rows.append(dict(role=role,path=tag,calibration='calibration',measurement=key))
        cal=dict(format=A.CAL,origin='disposable synthetic calibration ledger; NOT measured physical source artwork',basis='rh-yup-m',units=W.UNITS,source_unit=u['id'],quote=u['text'],span=[0,len(u['text'])],method='surveyed-metric',values=vals)
        for i,d in [('kit',K),('bindings',B),('props',Pr),('claims',dict(format=A.CLAIMS,fields=rows)),('calibration',cal)]:put(i,'data',d)
        m.register('segment-model','data',str(W.MODEL.resolve()))
        m.source('synthetic fixture data source only',True,sign['fixture-owner'])
        def stage(module,mode,i,selected,guards):
            o=module.declaration(mode,i);q=dict(id=i+'-stage',run=['{py}',module.WORKER,mode],inputs=selected,guard_inputs=guards,makes=[o]);# The fixture can deliberately replay the same declared
            # artifact after a fresh disposable source grant.
            project['stages']=[x for x in project['stages'] if x['id']!=q['id']]+[q]
            self.assertEqual(RUN.coordinator_mode(q),mode)
            version=m.d['artifacts'].get(i,{}).get('version',0)+1
            path=h/'.staging'/('fixture-'+str(os.getpid()))/(i+'-'+str(version));path.mkdir(parents=True)
            module.stage_metadata(m,R,project,selected,guards,path,o,mode=mode,code_only=False)
            return put(i,o['kind'],(path/o['path']).read_bytes(),selected,guards)
        # Current native adaptive source profile requires the actual
        # independently replayed metric procurement candidate as a guard
        # on final layout. It uses exactly the same documentary role set
        # as the owner/reviewer-confirmed review.
        from motion import layout_requirements_record as MR
        selected=['story','plan','src-record','kit','bindings','props','claims','calibration','fixture-design-jobs',*adoptions,*rigs]
        work=stage(MR,MR.REQUEST,'metric-work',['story','plan','src-record'],[])
        self.assertEqual(MR.gate(work)[0]['verdict'],'PASS',MR.gate(work))
        candidate=stage(MR,MR.CANDIDATE,'metric-candidate',['metric-work',*selected],arts)
        self.assertEqual(MR.gate(candidate)[0]['verdict'],'PASS',MR.gate(candidate))
        review=stage(A,A.REVIEW,'review',selected,arts)
        d=A.CEL.read(review.file)
        for gate,rule,who in [(A.OWNER,A.OWNER_RULE,'fixture-owner'),(A.REVIEWER,A.SRC_RULE,'fixture-reviewer')]:
            m.record('review',gate,'PASS',A.decision(gate,d),rule,by=sign[who])
        stage(A,A.CONSTRAINT,'constraints',['plan','review',*rigs],arts)
        stage(A,A.LAYOUT,'layout',['plan','constraints',*rigs],[*arts,'metric-candidate'])
        return m,project,put,stage,rigs,sheets,arts
    def test_actual_walk_stage_motion_hold(self):
        cases=[dict(text='A courier walks along a path.',actors={'courier':('tall',0,0,0)},props={},route=('path',0,.4)),dict(text='A clerk walks along a hallway.',actors={'clerk':('small',0,0,0)},props={},route=('hallway',0,.3))]
        for case in cases:
            with patch.object(A.PC,'approved'),patch.object(A,'rig_guard'),patch.object(A,'current_actor_bindings',return_value=[]):
                m,p,put,stage,rigs,sheets,arts=self.fixture(case)
                ctx=stage(N,N.STAGE,'stage',['plan','layout'],[]);self.assertEqual(NG.stage(ctx)[0]['verdict'],'PASS',NG.stage(ctx))
                self.assertEqual(A.CEL.read(ctx.file)['declared'],A.CEL.read(m.file('layout'))['layout']['declared'])
                with self.assertRaisesRegex(Exception,'unrecognized non-code native motion guard'):
                    stage(N,N.MOTION,'motion-wrong-guard',['plan','layout','stage',*rigs,*sheets,*arts,'segment-model'],['calibration'])
                # Existing solver genuinely runs and discovers unproved
                # moving respiration; no publication or camera promotion.
                with self.assertRaisesRegex(Exception,'idle_weight_breathing'):stage(N,N.MOTION,'motion',['plan','layout','stage',*rigs,*sheets,*arts,'segment-model'],[])
                self.assertNotIn('motion',m.d['artifacts'])
                self.assertFalse(any((m.root/'.staging').rglob('motion.json')))
                # A staged unapproved raw label cannot substitute source
                # motion for the exact approved camera ancestor.
                bogus=dict(format='motion-3',unknown=[dict(field='idle_weight_breathing',why='unproved physiology')])
                parents=['plan','layout','stage',*rigs,*sheets,*arts,'segment-model']
                put('motion','motion',bogus,parents,draft=True)
                with self.assertRaises(Exception):stage(N,N.CAMERA,'camera',['plan','stage','motion',*rigs],arts)
                # Changing only draft flag is not a source/physical approval.
                q=put('motion','motion',bogus,parents)
                self.assertEqual(N.motion_bound(q)['verdict'],'FAIL')
                with self.assertRaises(Exception):stage(N,N.CAMERA,'camera-foreign',['plan','stage','motion',*rigs],arts)
    def test_unreviewed_phase_and_idle_hold(self):
        with patch.object(A.PC,'approved'),patch.object(A,'rig_guard'),patch.object(A,'current_actor_bindings',return_value=[]):
            m,p,put,stage,rigs,sheets,arts=self.fixture(dict(text='In a hallway, a clerk waits.',actors={'clerk':('small',0,0,0)},props={}),wait=True)
            P=A.CEL.read(m.file('plan'));L=A.CEL.read(m.file('layout'));bad=copy.deepcopy(L);bad['layout']['requests']['a01']['motion_phases']={}
            with self.assertRaises(Exception):N.stage_scope(P,bad)
            stage(N,N.STAGE,'stage',['plan','layout'],[])
            with self.assertRaisesRegex(Exception,'unknown/default/independently unreviewed'):stage(N,N.MOTION,'motion',['plan','layout','stage',*rigs,*sheets,*arts,'segment-model'],[])
    def test_source_literal_material_remains_held_by_metric_candidate(self):
        from motion import layout_requirements as MR
        for text in ('A courier walks along a stone path.','A clerk walks along a wooden hallway.'):
            p=authored(text);d=MR.request(W.canon(p['source']),W.canon(p))
            self.assertTrue(any(x.get('field')=='material' for x in d['holds']),d['holds'])
    def test_native_profile_routes(self):
        q=PC.requirements('typed-text','wordless',['actor'],[24],character_mode='native-generated')
        for k in ('stage','motion','camera'):self.assertEqual(PC.expected_coordinator(k,character_mode='native-generated'),'approved-native-'+k)
        self.assertIn('native-segment-model',q['motion'].direct)
if __name__=='__main__':unittest.main(verbosity=2)
