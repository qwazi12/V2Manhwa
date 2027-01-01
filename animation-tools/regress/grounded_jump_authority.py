"""Disposable source/reviewer signature controls; no live rig/art or measurement.
Actual source plan and exact ST rederive, but upstream source/design/layout
standing is MOCKED only for these isolated temporary key fixtures.
"""
import copy,os,sys,tempfile,unittest
from pathlib import Path
from unittest.mock import patch
R=Path(__file__).resolve().parents[1];sys.path[:0]=[str(R),str(R/'studio'),str(R/'regress')]
from f6_grounded_jump import fixture
from motion import grounded_jump_authority as GJA,approved_native as AN,layout_approved as AAG,worker as W
from manifest import Manifest
from gateset import Ctx
import gateset as GS,policy as PL,run as RUN
from studio import native_gates as NG,production_contract as PC
import keys
class Tests(unittest.TestCase):
    def fixture(self,k,motion=False):
        t=tempfile.TemporaryDirectory();self.addCleanup(t.cleanup);base=Path(t.name).resolve();h=base/'project';h.mkdir()
        trust,sign=keys.make(base/'keys-temp',{'fixture-owner':'owner','fixture-reviewer':'reviewer'})
        m=Manifest(h/'manifest.json',project='synthetic-jump-authority-control',trust=trust)
        p,L,_,rigs,a=fixture(base,k);who=a['actor'];aid=a['id'];key=L['people'][who]['skeleton'];L['people'][who]['posture']='standing'
        rawp=W.canon(p)+b'\n';rig=W.exact_json(Path(rigs[key]).read_bytes(),key)
        # Isolated schema control only. Actual future non-fixture rig standing
        # cannot be fabricated by these disposable keys/mocked upstream gates.
        rig['fixture']=False
        for j in ('Lfoot','Ltoes','Rfoot','Rtoes'):
            rig['parts'][j]['material_envelope_evidence'].update(kind='calibration',source='DISPOSABLE synthetic exact envelope fixture; not real calibration')
        sheet=W.canon(dict(format='character-sheet-1',character=rig['character'],fixture_note='DISPOSABLE numeric source review control only, no actual approved artwork'))+b'\n'
        if motion:
            rig['sheet']['sha256']=W.sha(sheet);L['people'][who]['character_id']=rig['character']
        rawr=W.canon(rig)+b'\n'
        d=L['requests'][aid]['params']['grounded_jump'];d['rig_sha256']=W.sha(rawr);d['evidence'].update(kind='metric-draft',description='DISPOSABLE synthetic data test schema, no real measurement')
        for q in p['actions']:
            if q['verb']=='wait':
                L['requests'][q['id']]=dict(motion_phases=dict(breathe=[i*10 for i in p['timing']['actions'][q['id']]['f']]))
        layout=dict(format=W.LAYOUT,basis='rh-yup-m',unit='m',units=W.UNITS,source='synthetic adaptive-layout-author-1 isolated fixture only',plan_sha256=W.sha(rawp),plan_semantic_sha256=p['plan_sha256'],layout=L)
        _,rows=GJA.scope_rows(p,layout,{key:rawr});row=rows[aid];ev={k:row[k] for k in ('measurement','ground','body','source')}
        ev.update(format=GJA.EVIDENCE,action=aid,method='surveyed-metric',source_ref='DISPOSABLE synthetic fixture exact field values; not actual source calibration',source_class='MEASURED_CALIBRATION')
        evraw=W.canon(ev)+b'\n';d['evidence']['sha256']=W.sha(evraw)
        project={'name':m.project,'stages':([dict(id='model-source',files=[str(W.MODEL.resolve())])] if motion else [])}
        def put(i,kind,v,parents=(),guards=(),draft=False):
            f=h/(i+'.json');f.write_bytes(v if type(v) is bytes else W.canon(v)+b'\n');m.register(i,kind,f.name,parents=parents,guard_parents=guards,draft=draft)
            return Ctx(R,project,f,m=m,id=i)
        put('raw-plan','data',rawp);put('plan','plan-2',rawp,['raw-plan'])
        put('raw-rig','data',rawr)
        if motion:
            put('sheet','character-sheet',sheet);put('rig','skeleton',rawr,['raw-rig','sheet']);put('art','articulation',dict(format='articulation-1',fixture_note='mocked upstream actual visual standing only'),['rig','sheet']);m.register('segment-model','data',str(W.MODEL.resolve()))
        else:put('rig','skeleton',rawr,['raw-rig']);put('art','articulation',{},['rig'])
        put('constraint','approved-adaptive-constraints',dict(actors={who:dict(skeleton=key,skeleton_sha256=W.sha(rawr))}),['plan','rig'],['art'])
        put('layout','metric-layout',layout,['plan','constraint','rig'],['art']);put('calibration','data',evraw)
        m.source('DISPOSABLE synthetic fixture source scope only',True,sign['fixture-owner'])
        ids=['plan','layout','rig','calibration'];guards=['art']
        def stage(module,mode,i,selected,guards):
            o=module.declaration(mode,i);q=dict(id=i+'-stage',run=['{py}',module.WORKER,mode],inputs=selected,guard_inputs=guards,makes=[o]);project['stages'].append(q)
            self.assertEqual(RUN.coordinator_mode(q),mode)
            if mode in GJA.MODES:self.assertEqual(RUN.articulation_guard_worker(q),mode)
            path=h/'.staging'/('fixture-'+str(os.getpid()))/(i+'-1');path.mkdir(parents=True)
            module.stage_metadata(m,R,project,selected,guards,path,o,mode=mode,code_only=False)
            return put(i,o['kind'],(path/o['path']).read_bytes(),selected,guards)
        return m,project,put,stage,ids,guards,sign,layout,p,rawr
    def test_two_current_source_calibration_review_and_stage(self):
        for k in (0,1):
            m,project,put,stage,ids,guards,sign,L,P,rig=self.fixture(k)
            with patch.object(AAG.PC,'approved'),patch.object(AAG,'rig_guard'),patch.object(AAG,'layout',return_value=L):
                r=stage(GJA,GJA.REVIEW,'review',ids,guards);d=GJA.data({r.id:(r.file,m.d['artifacts'][r.id])},r.id)
                self.assertEqual(GJA.gate(r)[0]['verdict'],'PASS',GJA.gate(r))
                m.record('review',GJA.RG,'PASS',GJA.decision(GJA.RG,d),GJA.RR,by=sign['fixture-reviewer'])
                m.record('review',GJA.OG,'PASS',GJA.decision(GJA.OG,d),GJA.OR,by=sign['fixture-owner'])
                c=stage(GJA,GJA.KIND,'auth',[*ids,'review'],guards);self.assertEqual(GJA.gate(c)[0]['verdict'],'PASS',GJA.gate(c))
                self.assertEqual(GS.run_gates(m,'auth',PL.POLICY,c)[GJA.SG],'PASS')
                s=stage(AN,AN.STAGE,'stage',['plan','layout','auth'],[]);self.assertEqual(NG.stage(s)[0]['verdict'],'PASS',NG.stage(s))
                self.assertEqual([q['verb'] for q in AAG.CEL.read(s.file)['requests']],['idle','grounded_jump'])
                self.assertFalse(AAG.CEL.read(c.file)['physical_force_approved']);self.assertFalse(AAG.CEL.read(c.file)['production_release'])
                self.assertTrue(m.source_ok());self.assertNotIn('motion',m.d['artifacts'])
    def test_missing_wrong_stale_and_synthetic_scope_refused(self):
        m,project,put,stage,ids,guards,sign,L,P,rig=self.fixture(0)
        with patch.object(AAG.PC,'approved'),patch.object(AAG,'rig_guard'),patch.object(AAG,'layout',return_value=L):
            r=stage(GJA,GJA.REVIEW,'review',ids,guards);d=AAG.CEL.read(r.file)
            m.record('review',GJA.RG,'PASS',GJA.decision(GJA.RG,d),GJA.RR,by=sign['fixture-owner'])
            m.record('review',GJA.OG,'PASS',GJA.decision(GJA.OG,d),GJA.OR,by=sign['fixture-owner'])
            with self.assertRaises(Exception):stage(GJA,GJA.KIND,'wrong',[*ids,'review'],guards)
            m.record('review',GJA.RG,'PASS',GJA.decision(GJA.RG,d),GJA.RR,by=sign['fixture-reviewer'])
            c=stage(GJA,GJA.KIND,'auth',[*ids,'review'],guards)
            with self.assertRaises(Exception):stage(AN,AN.STAGE,'missing-authority',['plan','layout'],[])
            with self.assertRaises(Exception):stage(AN,AN.STAGE,'guard-only',['plan','layout'],['auth'])
            q=put('guard-calibration',GJA.REVIEW,d,[i for i in ids if i!='calibration'],[*guards,'calibration'])
            self.assertEqual(GJA.gate(q)[0]['verdict'],'FAIL')
            fake=copy.deepcopy(L);a=next(iter(d['jumps']));fake['layout']['requests'][a]['params']['grounded_jump']['evidence']['kind']='synthetic-fixture'
            with self.assertRaises(Exception):GJA.scope_rows(P,fake,{next(iter(d['rigs'])):rig})
            wrong=AAG.CEL.read(m.file('calibration'));wrong['measurement']['compression_m']*=2;put('calibration','data',wrong)
            self.assertFalse(m.source_ok());self.assertNotEqual(GJA.gate(c)[0]['verdict'],'PASS')
    def test_closed_native_production_roles(self):
        q=PC.requirements('typed-text','wordless',['hero'],[24],character_mode='native-generated')
        self.assertTrue(q[GJA.KIND].optional);self.assertIn(GJA.KIND,q['stage'].direct)
        self.assertEqual(PC.expected_coordinator(GJA.KIND,character_mode='native-generated'),GJA.KIND)
        legacy=PC.requirements('typed-text','wordless',['hero'],[24]);self.assertNotIn(GJA.KIND,legacy)
if __name__=='__main__':unittest.main(verbosity=2)
