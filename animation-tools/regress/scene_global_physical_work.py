"""Two complete unrelated original typed sources, all canonical local native
scenes, one shared intrinsic source scope; numeric diagnostics only.
"""
import copy,sys,tempfile,unittest
from pathlib import Path
from types import SimpleNamespace as NS
from unittest.mock import patch
R=Path(__file__).resolve().parents[1];sys.path[:0]=[str(R),str(R/'studio'),str(R/'regress')]
from plan import story_scene_assembly as SA,scene_metric_work as MW,scene_intrinsic_binding as I
from motion import scene_local_metric as L,scene_runtime as RT,scene_runtime_motion as N,scene_runtime_physical_work as Q,scene_global_physical_work as G,scene_runtime_physical_intake as C,worker as W
from regress.typed_story_scene_assembly import pair,A,B
from regress.scene_intrinsic_binding import fixture,pin
from regress.layout_requirements import fixture as metric_fixture
from regress.scene_runtime_physical_intake import cal_for
from character import skeleton as SK

def docpin(i,k,d,ascii=True):return dict(pin(i,k),sha256=W.sha(W.canon(d,ascii=ascii)+b'\n'))

def build(text,root,with_calibration=False,source_pair=None):
    S,read=source_pair if source_pair is not None else pair(text)[:2];assembly=SA.compile(S,read);wk,wp,act,ap,prop,pp=fixture(text,S,read)
    sourcepin=docpin('story-source','story-source',S,False);readingpin=docpin('story-reading','story-reading',read,False);wk.update(normalized=sourcepin,reading=readingpin)
    local=[];rigseen={};propseen={}
    # All scene-local numeric set/rig scopes assembled under one global
    # intrinsic roster, not separate fixtures pretending shared identity.
    for i,s in enumerate(assembly['scenes']):
        h=root/str(i);h.mkdir();K,B0,Pr,ss=metric_fixture(s['plan'],h);local.append((K,B0,Pr,ss,h))
        for row in act['actors']:
            who=row['source_entity']
            if who in B0['bindings']:
                raw=ss[B0['bindings'][who]];sha=W.sha(raw);assert rigseen.get(who,sha)==sha,'different repeated source actor rig fixture';rigseen[who]=sha;row['rig']['sha256']=sha;row['source_geometry_sha256']=sha;row['height_m']=SK.Skeleton(W.exact_json(raw,'fixture')).height
        if prop:
            for row in prop['fields']:
                who=row['entity']
                if who in Pr['props']:
                    sha=L.sha(Pr['props'][who]);assert propseen.get(who,sha)==sha,'different repeated source prop fixture';propseen[who]=sha;row['intrinsic_sha256']=sha
    assert len(rigseen)==len(act['actors']);z=I.combine(wk,wp,act,ap,prop,pp);work=MW.compile(S,read,sourcepin,readingpin,wk,wp,z,pin('intrinsic',I.KIND));mwp=docpin('global-metric',MW.KIND,work);out=[]
    for i,(scene,j,(K,B0,Pr,ss,h)) in enumerate(zip(assembly['scenes'],work['scenes'],local)):
        intent=L.intent(work,j);packet=dict(format=L.PACKET,intent=intent,kit='kit',binding='binding',claims='claims',calibrations=['cal']);fields=[];values={};u=scene['source']['units'][0]
        for role,obj in [('kit',K),('bindings',B0),('props',Pr)]:
            for path,v in L.LA.leaves(obj):
                m=role+path;values[m]=v;fields.append(dict(role=role,path=path,calibration='cal',measurement=m))
        cal=dict(format=L.LA.CAL,origin='disposable synthetic numeric control only',basis='rh-yup-m',units=W.UNITS,source_unit=u['id'],quote=u['text'],span=[0,len(u['text'])],method='surveyed-metric',values=values,scene_intent=intent)
        proof=L.numeric(S,read,work,packet,K,B0,Pr,ss,dict(format=L.LA.CLAIMS,fields=fields),{'cal':cal});met=dict(format=L.AR,authority='CURRENT_SIGNED_LOCAL_DOCUMENTARY_NUMERIC_SCOPE_ONLY',work=mwp,source_event=work['source_event'],proof=proof,physical_state_verified=False,physical_support_verified=False,production_release=False);mp=docpin('metric-'+str(i),L.RETURN,met)
        scope=RT.source_plan(S,read,work,mwp,met,mp);p=dict(format=RT.rules(RT.PLAN),authority='CURRENT_SIGNED_SOURCE_LOCAL_RUNTIME_PLAN_ONLY',scope=scope,production_release=False,physical_state_verified=False);pp=docpin('plan-'+str(i),RT.PLAN,p);stage=RT.numeric_stage(p,pp,met,mp);sp=docpin('stage-'+str(i),RT.STAGE,stage);n=N.scope(p,pp,stage,sp,met,mp,ss,W.MODEL.read_bytes());assert n['status']=='NUMERIC_CANDIDATE',n['refusals'];cp=docpin('motion-'+str(i),N.KIND,n);q=Q.scope(p,pp,stage,sp,n,cp,met,mp,ss,W.MODEL.read_bytes());qp=docpin('physical-'+str(i),Q.KIND,q);row=dict(plan=p,plan_pin=pp,stage=stage,stage_pin=sp,candidate=n,candidate_pin=cp,work=q,work_pin=qp)
        if with_calibration and i==0:
            order=C.recipe(p['scope']['plan'],stage['stage'],n['motion'],q);cal=cal_for(order,ss,h);ci=docpin('calibration-source-'+str(i),'data',cal);c=C.scope(p,pp,stage,sp,n,cp,q,qp,met,mp,ss,W.MODEL.read_bytes(),cal,ci);row.update(calibration=c,calibration_pin=docpin('calibration-'+str(i),C.KIND,c))
        out.append(row)
    return S,read,work,mwp,out
class Tests(unittest.TestCase):
    def test_two_complete_source_rosters(self):
        with tempfile.TemporaryDirectory() as t:
            for k,text in enumerate((A,B)):
                h=Path(t)/str(k);h.mkdir();args=build(text,h,with_calibration=k==0);d=G.scope(*args);self.assertFalse(d['production_ready']);self.assertFalse(d['physical_measurements_verified']);self.assertIsNone(d['global_physical_world']);self.assertFalse(d['actual_global_transport_verified']);self.assertEqual(len(d['scenes']),len(args[4]));self.assertGreaterEqual(len(d['scenes']),2)
                self.assertEqual(sum(len(v['source_actions']) for v in [q['work'] for q in args[4]]),len(d['actions']));self.assertEqual(sum(len(v['contact_scope']) for v in [q['work'] for q in args[4]]),len(d['contacts']));self.assertEqual(len(d['editorial_cuts']),len(d['scenes'])-1);self.assertTrue(all(r['physical_elapsed'] is None for r in d['editorial_cuts']));self.assertEqual(G.scope(*args),d)
                if k==0:self.assertTrue(d['scenes'][0]['optional_numeric_calibration']);self.assertFalse(d['scenes'][0]['optional_numeric_calibration']['actual_measurements_verified'])
                else:self.assertTrue(all(q['optional_numeric_calibration'] is None for q in d['scenes']))
                for fault in ('missing_scene','reorder','foreign_scene','contact','action','actor','intrinsic_rig','source_event','work_pin','approval','calibration'):
                    b=copy.deepcopy(list(args));row=b[4][0];q=row['work']
                    if fault=='missing_scene':b[4].pop()
                    elif fault=='reorder':b[4].reverse()
                    elif fault=='foreign_scene':q['scene']='foreign'
                    elif fault=='contact':q['contact_scope'].pop(next(iter(q['contact_scope'])))
                    elif fault=='action':q['source_actions'].pop(next(iter(q['source_actions'])))
                    elif fault=='actor':q['actor_scope'].pop(next(iter(q['actor_scope'])))
                    elif fault=='intrinsic_rig':
                        b[2]['scenes'][0]['actor_intrinsics'][0]['rig']['sha256']='0'*64;from plan import schema as X;b[2]['work_sha256']=X.sha({j:v for j,v in b[2].items() if j!='work_sha256'});b[3]=docpin('global-metric',MW.KIND,b[2])
                    elif fault=='source_event':q['source_event']='foreign'
                    elif fault=='work_pin':row['work_pin']['sha256']='0'*64
                    elif fault=='approval':q['physical_support_verified']=True
                    elif fault=='calibration':
                        if 'calibration' in row:row['calibration']['numeric']['measurements_verified']=True;row['calibration_pin']=docpin(row['calibration_pin']['id'],C.KIND,row['calibration'])
                        else:continue
                    if fault!='work_pin':row['work_pin']=docpin(row['work_pin']['id'],Q.KIND,q)
                    with self.subTest(fault=fault):self.assertRaises(ValueError,G.scope,*b)
                print('global exact physical source',k,'scenes',len(d['scenes']),'actions',len(d['actions']),'contacts',len(d['contacts']),flush=True)
    def test_single_canonical_scene_only(self):
        from regress.scene_runtime_sound_roster import single_source
        with tempfile.TemporaryDirectory() as t:
            for k in range(2):
                text,pair0=single_source(k);h=Path(t)/str(k);h.mkdir();args=build(text,h,source_pair=pair0);d=G.scope(*args)
                self.assertEqual(len(d['scenes']),1);self.assertEqual(d['editorial_cuts'],[]);self.assertFalse(d['production_release'])
                broken=copy.deepcopy(list(args));broken[4].clear();self.assertRaises(ValueError,G.scope,*broken)
                broken=copy.deepcopy(list(args));broken[4].append(copy.deepcopy(broken[4][0]));self.assertRaises(ValueError,G.scope,*broken)
                print('single canonical physical source',k,len(d['actions']),len(d['contacts']),flush=True)
    def test_exact_static_private_role_producers(self):
        from studio import run as RUN,department_graph as DG,media_authority as MA
        modes=[(MW,False),(Q,True),(C,True)]
        stages=[]
        for n,(mod,draft) in enumerate(modes):
            o=mod.declaration('out'+str(n));stages.append(dict(id='s'+str(n),run=['{py}',mod.WORKER,mod.MODE],makes=[o],diagnostic=draft,inputs=['in'+str(i) for i in range({MW.KIND:3,Q.KIND:1,C.KIND:2}[mod.KIND])]))
        o=G.declaration('all');s=dict(id='all',run=['{py}',G.WORKER,G.MODE],diagnostic=True,makes=[o],inputs=['out0','out1','out2'],needs=['s0','s1','s2'])
        self.assertEqual(DG.declaration(G.MODE,'all',dict(output_id='all'))[2],[o]);self.assertEqual(MA.roster({'stages':[s]},['all'],RUN.coordinator_mode,RUN.MEDIA_MODES)[0]['mode'],G.MODE)
        self.assertTrue(RUN.global_physical_work_inputs(s,stages,s['inputs']))
        s1=dict(s,inputs=['out0','out1'],needs=['s0','s1']);self.assertTrue(RUN.global_physical_work_inputs(s1,stages,s1['inputs']))
        s2=dict(s,inputs=['out0','out2'],needs=['s0','s2']);self.assertRaises(ValueError,RUN.global_physical_work_inputs,s2,stages,s2['inputs'])
        bad=copy.deepcopy(stages);bad[1]['diagnostic']=False;self.assertRaises(ValueError,RUN.global_physical_work_inputs,s,bad,s['inputs'])
    def test_private_scope_refused(self):
        with patch.object(G.MA,'active',side_effect=G.MA.Refused('no owner scope')),patch.object(G.PC,'exact') as read,patch.object(G.TREE,'selected_tree') as tree:
            c=NS(m=NS(d={'artifacts':{'x':dict(kind=G.KIND,draft=True,version=1,sha256='a'*64,fp='b'*64)}}),id='x');self.assertEqual(G.gate(c)[0]['verdict'],'NEEDS REVIEW')
            with self.assertRaises(ValueError):G.stage_metadata(None,None,None,[],[],None,{},approved_media=True)
            read.assert_not_called();tree.assert_not_called()
        self.assertTrue(G.roles([MW.KIND,Q.KIND,Q.KIND,C.KIND]));self.assertFalse(G.roles([MW.KIND,C.KIND]));self.assertFalse(G.roles([MW.KIND,Q.KIND,C.KIND,C.KIND]))
if __name__=='__main__':unittest.main(verbosity=2)
