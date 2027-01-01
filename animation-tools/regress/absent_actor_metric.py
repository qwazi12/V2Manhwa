"""Actual source absence/XS/LP/CEL numeric controls, no media decoding.
Exact registered transparent source witness is simulated as measured
metadata in disposable fixture only. Real caller must independently read
and verify actual zero-channel raster under authorized scope.
"""
import copy,sys,unittest,tempfile,uuid
from pathlib import Path
from types import SimpleNamespace as NS
from unittest.mock import patch
R=Path(__file__).resolve().parents[1];sys.path[:0]=[str(R/'studio'),str(R),str(R/'regress')]
import run,gateset as GS,policy as PL
from finish import cel_independent_observer as IO,production_cels as PC,cel_on_record as CEL,cel_visual_review as CVR,production_cel_delivery as CD
from assets import pack as PK
from character import fixture as FX,skeleton as SK
from regress import f_component_jobs as CT
from motion import worker as W
from render import absent_actor_metric as AAM,optical_metric_proof as MP,optical_metric_worker as MW
from manifest import Manifest
import keys
from character.common import signed
from world import background_plan as B
def native_fixture(k):
    # Actual XS and LP build/check plus CEL numeric work order, on two
    # different rigs. Only the already-approved pack/identity stand-in is
    # mocked; no images or new approval are used.
    docs={};rec={};actors=('warehouse-guard','porter') if k==0 else ('river-clerk','visitor');absent={actors[k]};rigs={};packs={};pos={};H='1'*64
    def put(i,k,d,parents=()):
        p=Path(i+'.json');docs[p]=d;rec[i]=(p,dict(id=i,kind=k,version=1,fp=H,sha256=CEL.digest(d),parents=[{'id':v} for v in parents]));return rec[i][1]['sha256']
    for a,shape in zip(actors,('tall','small')):
        s,_,*_=CT.data();b=FX.BODIES[shape];s.update(character=a,height=b['height'],offsets=FX.offsets(b),widths=FX.widths(b));K=SK.build(s,H,1);rigs[a]=K;kh=put(a+'-rig','skeleton',K);r=SK.Skeleton(K);pose=r.grounded({});pos[a]={k:v.tolist() for k,v in r.fk(pose).items()};p=dict(format=PK.PACK,actor=a,skeleton={'sha256':kh},body=[dict(part=i,actor=a,side=PK.side_of(i),art={},material=PK.palette_name(i)) for i in K['parts']],source_views={});put(a+'-pack','asset-pack',p,[a+'-rig']);packs[a]=(a+'-pack',p,a+'-rig')
    mh={a:rec[a+'-rig'][1]['sha256'] for a in actors};M=dict(format='motion-3',basis='rh-yup-m',hz=240,samples_n=21,skeletons={a:dict(sha256=mh[a]) for a in actors},contacts=[],objects=[],surfaces=[],presence={a:[dict(i=[0,20],state='absent' if a in absent else 'present',reason='exact synthetic source interval')] for a in actors},samples=[dict(i=i,actors={a:dict(joints=pos[a],root=dict(p=[0,0,0],q=[1,0,0,0]),local={}) for a in actors if a not in absent}) for i in range(21)])
    mo=put('motion','motion',M,[a+'-rig' for a in actors]);C=dict(format='camera-1',samples={'S':[dict(i=i,matrix=CEL.RD.camera_matrix([0,1,4] if not k else [3,1.5,5],[0,1,0],50 if not k else 42,128,72).tolist()) for i in range(20)]});ca=put('camera','camera',C,['motion']);shots=dict(format='shots-1',shots=[dict(id='S',i=[0,20])]);put('shots','data',shots);X=CEL.XS.build(M,shots,motion_sha=mo);xs=put('xsheet','xsheet',X,['motion','shots']);P=CEL.LP.build(M,C,X,rigs,(128,72),hashes=dict(motion=mo,camera=ca,xsheet=xs,skeletons=mh));put('picture','picture-plan',P,['motion','camera','xsheet',*[a+'-rig' for a in actors]]);put('model','data',dict(format=CEL.MODEL,provider='fixture',model='none',version='1',adapter='fixture'))
    ids=['motion','camera','xsheet','picture','shots','model',*[a+'-pack' for a in actors]];a={'parents':[{'id':i} for i in ids]}
    with patch.object(CEL,'read',side_effect=docs.__getitem__),patch.object(CEL,'actor_scope',return_value={}),patch.object(CEL,'available_packs',return_value=packs):out=CEL.derive(None,None,rec,a)
    return M,C,X,P,out,absent


class Tests(unittest.TestCase):
    def test_two_absent_native_sources_and_actual_metric_gate_frontier(self):
        for k in (0,1):
            M,C,X,P,out,absent=native_fixture(k);actor=next(iter(absent));j=next(j for j in out['jobs'] if j['actor']==actor and j['i']==0)
            self.assertEqual(j['state'],'absent');self.assertEqual(IO.blank_scope(j)['reason'],'EXACT_SOURCE_ACTOR_ABSENCE')
            l=next(x for x in P['layers'] if x['id']==j['layer']);s=X['rates']['24']['frames'][0];e=dict(layer=l,part=None,entry=dict(rate='24',i=s['i'],shot=s['shot'],n=s['n'],s=s))
            self.assertTrue(AAM.absent_scope(e,M))
            for state in ('out','visible','partial','occluded'):
                self.assertFalse(AAM.absent_scope(dict(e,part={'state':state}),M))
            wrong=copy.deepcopy(M);wrong['presence'][actor][0]['state']='present'
            with self.assertRaises(PC.Invalid):AAM.absent_scope(e,wrong)
            wrong=copy.deepcopy(e);wrong['entry']['s']['show'][actor]='foreign'
            with self.assertRaises(PC.Invalid):AAM.absent_scope(wrong,M)
            with tempfile.TemporaryDirectory() as t:
                root=Path(t).resolve();home=root/'project';home.mkdir();trust,people=keys.make(root/'keys',{'owner':'owner','reviewer':'reviewer'});m=Manifest(home/'manifest.json',project='absence-fixture-'+str(k),trust=trust)
                def put(i,kind,d,parents=(),**kw):
                    f=home/(i+'.json');f.write_bytes(W.canon(d)+b'\n');m.register(i,kind,f.name,parents=parents,**kw);return f
                def pin(i):return PC.pin(m.d['artifacts'][i])
                put('source','data',dict(world='warehouse' if not k else 'river',fixture=True));m.source('DISPOSABLE numeric test only',True,people['owner'])
                put('motion','motion',M,['source']);put('camera','camera',C,['motion']);put('xsheet','xsheet',X,['motion']);put('picture','picture-plan',P,['motion','camera','xsheet'])
                q={'size':j['canvas'],'inputs':{v:pin(i) for v,i in (('movement','motion'),('camera','camera'),('layerplan','picture'),('xsheet','xsheet'))}}
                put('request','renderrequest',q,['motion','camera','xsheet','picture']);put('package',MP.ER.KIND,dict(fixture=True),['request'])
                put('jobs',PC.JOB_KIND,PC.recipe(out,[pin('picture')],[]),['picture'])
                put('cel',PC.CEL_KIND,dict(fixture_zero_rgba_witness=True),['jobs'],draws=dict(actor=j['actor'],side=j['side'],part=j['part'],item=j['id']),shot=j['shot'],frames=[j['i'],j['i']+1])
                put('returns',PC.RETURN_KIND,dict(format=PC.RETURN_FORMAT,job_set=pin('jobs'),returns=[dict(job=j['id'],cel=pin('cel'))]),['jobs','cel'])
                put('raster','bloodshot-raster',dict(fixture_zero_raster=True),['request','cel','returns'])
                common={k:pin(i) for k,i in (('request','request'),('raster','raster'),('cel','cel'))};common.update(rate='24',shot=j['shot'],i=j['i'],layer=j['layer'])
                n=j['canvas'][0]*j['canvas'][1];shape=(j['canvas'][1],j['canvas'][0])
                cd=dict(format=MP.N.COVER+'-1',**common,plan=pin('picture'),expected_part_sha256=B.digest(None),scope_sha256=B.digest({}),source_basis='INDEPENDENT_EXPECTED_SUPPORT',support_runs=[[n,False]],independent_coverage_witness=None,reviewer=None)
                cd['reviewer']=signed(MP.N.cover_facts(m.project,cd,m.d['artifacts']['raster']),people['reviewer'],'2027-01-01T00:00:00Z',uuid.uuid4().hex)
                put('coverage',MP.N.COVER,cd,['request','raster','picture','package'],shot=j['shot'],frames=[j['i'],j['i']])
                dd=dict(format=MP.N.DEPTH+'-1',**common,scope_sha256=B.digest({}),coverage=pin('coverage'),observed_alpha_known_runs=[[n,True]],near_runs=[[n,None]],far_runs=[[n,None]],metric_depth_witness=None,observer=None)
                put('depth',MP.N.DEPTH,dd,['request','raster','coverage','package'],shot=j['shot'],frames=[j['i'],j['i']])
                ob=dict(id='coverage',kind=MP.N.COVER,path='optical-metric/coverage.json',fps=24,shot=j['shot'],frames=[j['i'],j['i']],logical=j['layer'])
                decl=CD.declaration(CD.TRANSPARENT,'cel',j)
                project=dict(stages=[dict(id='blank-stage',run=['{py}',CD.WORKER,CD.TRANSPARENT],inputs=['jobs'],makes=[decl])])
                c=NS(m=m,root=R,project=project,id='coverage',file=m.file('coverage'))
                rec={i:(m.file(i),a) for i,a in m.d['artifacts'].items()}
                cc=NS(m=m,id='cel')
                rows=[CVR.finding(cc,'CELV-01','PASS','disposable simulated current measured RGBA identity',j['id'],'measured'),CVR.finding(cc,'CELV-02','PASS','disposable simulated current measured zero RGBA',j['id']+'/transparent','measured')]
                with patch.object(PC,'approved'),patch.object(GS,'witness_rows',return_value=rows):
                    self.assertEqual(AAM.source(m,c,rec,common,e,M),j);self.assertTrue(AAM.measurements(cd,dd,shape))
                    AAM.measurement_scope(cd,dd,dict(common,plan=pin('picture')),{},pin('coverage'))
                    with self.assertRaises(PC.Invalid):AAM.measurement_scope(dict(cd,layer='foreign'),dd,dict(common,plan=pin('picture')),{},pin('coverage'))
                    for bad in (dict(cd,support_runs=[[n,True]]),dict(cd,support_runs=[[n-1,False]]),dict(cd,independent_coverage_witness={'reference':{}})):
                        with self.assertRaises(PC.Invalid):AAM.measurements(bad,dd,shape)
                    for bad in (dict(dd,observed_alpha_known_runs=[[n,False]]),dict(dd,near_runs=[[n,1.]]),dict(dd,metric_depth_witness={}),dict(dd,observer={})):
                        with self.assertRaises(PC.Invalid):AAM.measurements(cd,bad,shape)
                    with self.assertRaises(PC.Invalid):AAM.measurements(cd,dd,shape,['reference'])
                    project['stages'][0]['run'][-1]=CD.PAINT
                    with self.assertRaises(PC.Invalid):AAM.source(m,c,rec,common,e,M)
                    project['stages'][0]['run'][-1]=CD.TRANSPARENT
                    with patch.object(GS,'witness_rows',return_value=None),self.assertRaisesRegex(ValueError,'zero|RGBA|transparent'):AAM.source(m,c,rec,common,e,M)
                    # Actual conditional gate reaches only future required
                    # pixel read boundary, not automatic absent-source PASS.
                    # Old gate held before media because REF was missing.
                    F=dict(movement=M,camera=C,xsheet=X,layerplan=P)
                    with patch.object(MP,'selected',return_value=(m,c,rec,['request','raster','picture','package'],[],ob)),patch.object(MP,'output_bytes',return_value=W.canon(cd)),patch.object(MP.Q.D,'verified_request',return_value=(q,F)),patch.object(MW,'actor_scope',return_value=(dict(common),e)),patch.object(MW,'expected_environment',return_value=(None,None,None,{})),patch.object(MP.RPV,'decode_image',side_effect=AssertionError('no decoder')) as decoder:
                        orig=MP.RPV.stable
                        def stable(rec,i,cap=MP.P.MAX_JSON):
                            if cap==MP.P.MAX_PNG:raise PC.Hold('actual source-absent RGBA read deferred in code-only control')
                            return orig(rec,i,cap)
                        with patch.object(MP.RPV,'stable',side_effect=stable):
                            g=MP.actor_gate(c);self.assertEqual(g[0]['verdict'],'NEEDS REVIEW');self.assertIn('RGBA read deferred',g[0]['observed']);decoder.assert_not_called()
                    # Same future read boundary for the paired depth gate.
                    depout=dict(ob,id='depth',kind=MP.N.DEPTH)
                    dc=NS(m=m,root=R,project=project,id='depth',file=m.file('depth'))
                    with patch.object(MP,'selected',return_value=(m,dc,rec,['request','raster','coverage','package'],[],depout)),patch.object(MP,'output_bytes',return_value=W.canon(dd)),patch.object(MP.Q.D,'verified_request',return_value=(q,F)),patch.object(MW,'actor_scope',return_value=(dict(common),e)),patch.object(MW,'expected_environment',return_value=(None,None,None,{})),patch.object(MP.RPV,'decode_image',side_effect=AssertionError('no decoder')) as decoder,patch.object(MP.RPV,'stable',side_effect=stable):
                        g=MP.actor_gate(dc);self.assertEqual(g[0]['verdict'],'NEEDS REVIEW');self.assertIn('RGBA read deferred',g[0]['observed']);decoder.assert_not_called()
                    # Present/offscreen/occluded parts still owe actual
                    # calibrated geometry, even when a painted layer is zero.
                    for state in ('out','occluded','visible'):
                        visible=dict(e,part={'state':state})
                        with patch.object(MP,'selected',return_value=(m,c,rec,['request','raster','picture','package'],[],ob)),patch.object(MP,'output_bytes',return_value=W.canon(cd)),patch.object(MP.Q.D,'verified_request',return_value=(q,F)),patch.object(MW,'actor_scope',return_value=(dict(common),visible)),patch.object(MW,'expected_environment',return_value=(None,None,None,{})),patch.object(MP.RPV,'decode_image',side_effect=AssertionError('no decoder')) as decoder:
                            g=MP.actor_gate(c);self.assertEqual(g[0]['verdict'],'NEEDS REVIEW');self.assertIn('calibrated actor reference unavailable',g[0]['observed']);decoder.assert_not_called()
                print('ABSENT ACTOR METRIC',k,actor,j['part'],'exact current numeric source/job/witness; real pixel decode not executed',flush=True)
if __name__=='__main__':unittest.main(verbosity=2)
