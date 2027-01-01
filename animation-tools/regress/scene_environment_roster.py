"""Two unrelated complete original source scene environments. Actual canonical
metric, native motion/camera and finite view guides, metadata controls only.
No media, provider, real keys, or source/appearance authority.
"""
import copy,sys,tempfile,unittest
from pathlib import Path
from types import SimpleNamespace as NS
from unittest.mock import patch
ROOT=Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT),str(ROOT/'studio'),str(ROOT/'regress')]
from world import scene_environment_roster as G,scene_environment_input as E,scene_environment_views as V
from motion import scene_runtime as T,scene_local_metric as L,scene_runtime_motion as N,scene_runtime_camera as C,worker as W
from plan import scene_metric_work as M,scene_intrinsic_binding as I,story_scene_assembly as SA
from character import skeleton as SK
from regress.scene_intrinsic_binding import fixture,pin
from regress.typed_story_scene_assembly import A,B,pair
from regress.layout_requirements import fixture as metric_fixture

def complete(text,home,source_pair=None):
    source,reading,*_=pair(text) if source_pair is None else source_pair;wk,wp0,actor,ap,prop,prp=fixture(text,source,reading);sp=pin('story-source','story-source');rp=pin('story-reading','story-reading');wk.update(normalized=sp,reading=rp)
    assembly=SA.compile(source,reading);fixtures=[];rig={};pr={}
    for j,s in enumerate(assembly['scenes']):
        h=home/str(j);h.mkdir();K,B0,Pr,ss=metric_fixture(s['plan'],h);fixtures.append((s,K,B0,Pr,ss))
        for who,key in B0['bindings'].items():
            raw=ss[key];z=(W.sha(raw),SK.Skeleton(W.exact_json(raw,'fixture')).height)
            assert rig.setdefault(who,z)==z,'repeated actor intrinsic rig changed'
        for oid,z in Pr['props'].items():assert pr.setdefault(oid,L.sha(z))==L.sha(z),'repeated intrinsic prop changed'
    for q in actor['actors']:
        sh,height=rig[q['source_entity']];q['rig']['sha256']=q['source_geometry_sha256']=sh;q['height_m']=height
    if prop:
        for q in prop['fields']:q['intrinsic_sha256']=pr[q['entity']]
    combined=I.combine(wk,wp0,actor,ap,prop,prp);work=M.compile(source,reading,sp,rp,wk,wp0,combined,pin('intrinsic',I.KIND));wp=pin('global-work',M.KIND)
    envs=[];views=[]
    for j,(s,K,B0,Pr,ss) in enumerate(fixtures):
        intent=L.intent(work,work['scenes'][j]);pkt=dict(format=L.PACKET,intent=intent,kit='kit',binding='binding',claims='claims',calibrations=['cal']);fields=[];values={};u=s['source']['units'][0]
        for role,obj in [('kit',K),('bindings',B0),('props',Pr)]:
            for path,v in L.LA.leaves(obj):
                name=role+path;values[name]=v;fields.append(dict(role=role,path=path,calibration='cal',measurement=name))
        cal=dict(format=L.LA.CAL,origin='synthetic numeric original fixture only',basis='rh-yup-m',units=W.UNITS,source_unit=u['id'],quote=u['text'],span=[0,len(u['text'])],method='surveyed-metric',values=values,scene_intent=intent)
        z=L.numeric(source,reading,work,pkt,K,B0,Pr,ss,dict(format=L.LA.CLAIMS,fields=fields),{'cal':cal});mp=pin('metric-'+str(j),L.RETURN)
        met=dict(format=L.AR,authority='CURRENT_SIGNED_LOCAL_DOCUMENTARY_NUMERIC_SCOPE_ONLY',work=wp,source_event=work['source_event'],proof=z,physical_state_verified=False,physical_support_verified=False,production_release=False)
        r=T.source_plan(source,reading,work,wp,met,mp);p=dict(format=T.rules(T.PLAN),authority='CURRENT_SIGNED_SOURCE_LOCAL_RUNTIME_PLAN_ONLY',scope=r);pp=pin('plan-'+str(j),T.PLAN);stage=T.numeric_stage(p,pp,met,mp);stp=pin('stage-'+str(j),T.STAGE)
        n=N.scope(p,pp,stage,stp,met,mp,ss,W.MODEL.read_bytes());assert n['status']=='NUMERIC_CANDIDATE',n['refusals'];np=pin('native-'+str(j),N.KIND);e=E.source_inputs(p,pp,stage,stp,met,mp);ep=pin('env-'+str(j),E.KIND)
        rigs={q['id']:ss[q['skeleton']] for q in stage['stage']['people']};c=C.scope(p,pp,stage,stp,n,np,rigs,[160,120]);v=V.prepare(e,ep,c,pin('camera-'+str(j),C.KIND),n,np,p,stage,met);vp=pin('view-'+str(j),V.KIND)
        envs.append((ep,e));views.append((vp,v))
    return [work,wp,source,reading,envs,views]
def single_source():
    from plan import readings as RD,story
    from regress.typed_story_scene_assembly import T as STAMP
    text='In a conservatory, Ivo waits. Ivo looks at a clock.'
    raws=[];reg=RD.new_register(text)
    for p in ('a','b'):
        def row(i,t,u,q,**kw):return dict(id=p+i,type=t,unit=f'000_{u:03d}',quote=q,**kw)
        rows=[row('place','entity',1,'a conservatory',what='place',name='conservatory'),row('ivo','entity',1,'Ivo',what='person',name='Ivo'),row('wait','event',1,'waits',actor=p+'ivo',verb='wait',places=[['in',p+'place']]),row('ref','reference',2,'Ivo',means=[p+'ivo'],among=[p+'ivo']),row('clock','entity',2,'a clock',what='thing',name='clock'),row('look','event',2,'looks',actor=p+'ivo',verb='look',target=p+'clock',places=[['at',p+'clock']])]
        raw=W.canon(dict(format=RD.FORMAT,reader='fixture-reader-'+p,kind='person',recorded_as='live',made_at=STAMP,source_sha256=W.sha(text.encode()),records=rows));RD.register(reg,raw,text,STAMP);raws.append(raw)
    compared=RD.compare(text,raws,reg);assert not compared['reading']['unresolved'] and not compared['disagreements'] and not compared['ungrounded'],compared
    return text,story.text_source(text,'typed story'),compared['reading']

class Tests(unittest.TestCase):
    def test_two_complete_source_environments(self):
        with tempfile.TemporaryDirectory() as t:
            for k,text in enumerate((A,B)):
                h=Path(t)/str(k);h.mkdir();args=complete(text,h);d=G.scope(*args);self.assertEqual(len(d['scenes']),2);self.assertEqual(len(d['cuts']),1);self.assertFalse(d['actual_plate_verified']);self.assertFalse(d['actual_visibility_verified']);self.assertFalse(d['cross_scene_material_or_geometry_reuse_verified']);self.assertFalse(d['production_release']);self.assertFalse(d['provider_authorized'])
                self.assertEqual(d['scenes'][0]['global_native_range'][1],d['scenes'][1]['global_native_range'][0]);self.assertNotEqual(d['scenes'][0]['location'],d['scenes'][1]['location']);self.assertFalse(d['cuts'][0]['material_state_carry_authorized']);self.assertFalse(d['cuts'][0]['lighting_weather_carry_authorized']);self.assertTrue(all(s['appearance_state'] is None and s['actual_weather'] is None and s['actual_lighting'] is None for s in d['scenes']))
                self.assertEqual([i for s in d['scenes'] for i in s['source_units']],[u['id'] for u in args[2]['units']]);self.assertEqual({x for s in d['scenes'] for x in s['source_events']},{x['id'] for x in args[3]['events']})
                for rate,n in d['clock']['exports'].items():self.assertEqual([x['global_frame'] for x in d['delivery_uses'] if x['rate']==int(rate)],list(range(n)))
                refs=d['reference_groups'];self.assertTrue(all(not q['art_reuse_authorized'] and not q['cross_scene_reuse_authorized'] for q in refs));self.assertEqual(len({q['id'] for q in refs}),len(refs));self.assertEqual(d['counts']['finite-source-face-material'],sum(len(z['surfaces']) for _,z in args[4]))
                material=[q for q in refs if q['role']=='finite-source-face-material'];self.assertEqual(len(material),2);self.assertNotEqual(material[0]['id'],material[1]['id']);self.assertNotEqual(material[0]['canonical_location'],material[1]['canonical_location']);self.assertTrue(any(len(q['dependent_work_ids'])>1 for q in material));self.assertEqual(G.scope(*args),d)
                single=copy.deepcopy(args);single[4].pop();single[5].pop();self.assertTrue(G.roles([M.KIND,E.KIND,V.KIND]));self.assertRaises(ValueError,G.scope,*single)
                z=copy.deepcopy(args);z[4].reverse();z[5].reverse();self.assertEqual(G.scope(*z),d) # selected order does not change the original source order
                for fault in ('missing-env','missing-view','duplicate-scene','foreign-work','foreign-location','foreign-view','source-event','foreign-source','global-use','early-clock','unknown-state','cross-scene-art'):
                    z=copy.deepcopy(args)
                    if fault=='missing-env':z[4].pop()
                    elif fault=='missing-view':z[5].pop()
                    elif fault=='duplicate-scene':z[4][1][1]['scene']=z[4][0][1]['scene']
                    elif fault=='foreign-work':z[4][1][1]['work']={**z[4][1][1]['work'],'id':'foreign'}
                    elif fault=='foreign-location':z[4][1][1]['location']=z[4][0][1]['location']
                    elif fault=='foreign-view':z[5][1][1]['environment_input']=z[4][0][0]
                    elif fault=='source-event':z[5][1][1]['source_event']='foreign'
                    elif fault=='foreign-source':z[2]['units'][0]['text']+=' invented'
                    elif fault=='global-use':z[5][1][1]['uses'][0]['global_native_i']-=1
                    elif fault=='early-clock':z[4][1][1]['global_native_range'][0]-=1
                    elif fault=='unknown-state':z[5][1][1]['geometry_jobs'][0]['geometry']['appearance_state']='same-as-other'
                    elif fault=='cross-scene-art':z[5][1][1]['visual_verified']=True
                    with self.subTest(story=k,fault=fault):self.assertRaises(ValueError,G.scope,*z)
                print('SOURCE ENV',k,len(d['scenes']),len(d['requirements']),len(d['reference_groups']),len(d['delivery_uses']))
    def test_single_canonical_source_environment(self):
        text,source,reading=single_source()
        self.assertFalse(SA.requires_scene_assembly(reading)) # no forced legacy routing
        with tempfile.TemporaryDirectory() as t:
            args=complete(text,Path(t),[source,reading]);d=G.scope(*args)
            self.assertEqual(len(d['scenes']),1);self.assertEqual(d['cuts'],[]);self.assertEqual(d['scenes'][0]['global_native_range'],[0,d['clock']['native_samples']-1]);self.assertEqual(d['scenes'][0]['source_units'],[x['id'] for x in source['units']]);self.assertFalse(d['physical_verified']);self.assertFalse(d['actual_plate_verified']);self.assertFalse(d['production_release']);self.assertFalse(d['actual_visibility_verified'])
            for rate,n in d['clock']['exports'].items():self.assertEqual([x['global_frame'] for x in d['delivery_uses'] if x['rate']==int(rate)],list(range(n)))
            for which in (4,5):
                z=copy.deepcopy(args);z[which]=[]
                with self.subTest(missing=which),self.assertRaises(ValueError):G.scope(*z)
            z=copy.deepcopy(args);z[4].append((pin('foreign-env',E.KIND),{**z[4][0][1],'scene':'foreign'}));z[5].append((pin('foreign-view',V.KIND),{**z[5][0][1],'scene':'foreign'}))
            self.assertRaises(ValueError,G.scope,*z)
            print('SINGLE SOURCE ENV',len(d['scenes']),len(d['requirements']),len(d['reference_groups']),len(d['delivery_uses']))

    def test_declared_route_and_no_scope(self):
        from studio import run as RUN,department_graph as DG,media_authority as MA,studio_app as APP,policy as PL,gateset as GS
        from regress.scene_environment_graph import graph
        self.assertTrue(G.roles([M.KIND,E.KIND,V.KIND]));self.assertTrue(G.roles([M.KIND,E.KIND,V.KIND,E.KIND,V.KIND]));self.assertFalse(G.roles([M.KIND,E.KIND,V.KIND,E.KIND,E.KIND]));self.assertFalse(G.roles([E.KIND,V.KIND,E.KIND,V.KIND]))
        sel=['metric-work','first-env','first-views','other-env','other-views'];st=dict(id='env-roster',run=['{py}',G.WORKER,G.MODE],inputs=sel,needs=sel,makes=[G.declaration('env-roster')],diagnostic=True)
        self.assertEqual(RUN.coordinator_mode(st),G.MODE);self.assertTrue(RUN.media_stage(st));self.assertIn(G.MODE,RUN.PRIVATE_GATE_READ_MODES);self.assertIn(G.MODE,RUN.CODE_GUARD_MODES);self.assertIs(GS.ROUTES[G.KIND]['scene-environment-roster'][0],G.gate);self.assertIn(G.KIND,PL.POLICY['internal']);self.assertEqual(DG.declaration(G.MODE,'env-roster',{'output_id':'env-roster'})[2],st['makes'])
        for bad in (dict(st,diagnostic=False),dict(st,guard_inputs=['other-env']),dict(st,inputs=sel[:-1]),dict(st,inputs=sel[:-1]+[sel[0]])):self.assertRaises(ValueError,RUN.coordinator_mode,bad)
        with tempfile.TemporaryDirectory() as tmp:
            h=Path(tmp).resolve();q=graph(h,A);q['stages'].append(st);path=h/'project.json';path.write_bytes(W.canon(q));self.assertEqual(RUN.load(path,h/'out')[0],q)
            # Static one-pair route is structurally valid; a true multi-source
            # omission still fails the independent live source roster below.
            one=copy.deepcopy(q);one['stages'][-1]['inputs']=sel[:3];one['stages'][-1]['needs']=sel[:3];self.assertEqual(RUN.coordinator_mode(one['stages'][-1]),G.MODE);path.write_bytes(W.canon(one));self.assertEqual(RUN.load(path,h/'out')[0],one)
            bad=copy.deepcopy(q);bad['stages'][-1]['run']=['{py}','regress/scene_environment_roster.py'];path.write_bytes(W.canon(bad));self.assertRaises(RUN.Invalid,RUN.load,path,h/'out')
            # Exact producer with same-kind but foreign M identity is not the
            # selected current global metric work of ENV first/other branches.
            bad=copy.deepcopy(q);alt=copy.deepcopy(next(x for x in bad['stages'] if x['id']=='metric-work'));alt['id']='other-metric-work';alt['makes']=[M.declaration('other-metric-work')];bad['stages'].insert(-1,alt);bad['stages'][-1]['inputs'][0]='other-metric-work';bad['stages'][-1]['needs'][0]='other-metric-work';path.write_bytes(W.canon(bad))
            with self.assertRaisesRegex(RUN.Invalid,'foreign local environment metric work'):RUN.load(path,h/'out')
            tiny=dict(name='fixture',stages=[st]);path.write_bytes(W.canon(tiny));self.assertEqual(MA.roster(tiny,[st['id']],RUN.coordinator_mode,RUN.MEDIA_MODES)[0]['mode'],G.MODE)
            with self.assertRaises(APP.Held):APP.verify_data_graph(tiny)
            with patch.object(RUN,'load',side_effect=AssertionError('source accessed')),patch.object(RUN,'_run',side_effect=AssertionError('unauthorized environment roster')):
                r,status=RUN.run(path,quiet=True,approved_media=True);self.assertEqual(status,3);self.assertTrue(r['release']['blocked'])
        with patch.object(G.TREE,'selected_tree',side_effect=AssertionError('private tree accessed')) as tree,patch.object(G.PC,'exact') as read:
            with self.assertRaises(MA.Refused):G.stage_metadata(None,None,None,[],[],None,{},approved_media=True)
            c=NS(m=NS(d={'artifacts':{'x':dict(kind=G.KIND,draft=True,version=1,sha256='a'*64,fp='b'*64)}}),id='x');self.assertEqual(G.gate(c)[0]['verdict'],'NEEDS REVIEW');tree.assert_not_called();read.assert_not_called()
        p=[pin(i,k) for i,k in zip(sel,[M.KIND,E.KIND,V.KIND,E.KIND,V.KIND])];o=st['makes'][0];r=G.receipt(o,'e'*64,p,[]);self.assertEqual(r['selected'],p);self.assertFalse(r['production_release']);self.assertRaises(ValueError,G.receipt,o,'e'*64,p+[p[0]],[])
if __name__=='__main__':unittest.main(verbosity=2)
