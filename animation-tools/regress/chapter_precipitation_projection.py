"""Canonical chapter precipitation package bind, no actual media/approval."""
import copy,tempfile,unittest,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT/'regress'),str(ROOT/'studio'),str(ROOT)]
from world import precipitation as P,source_proof as SP,precipitation_model_qualification as Q
from finish import qualified_precipitation_work as QW
from motion import worker as W
from regress.chapter_scene_runtime import case
from regress.chapter_scene_local_metric import cases
from regress.precipitation import fixture,raw,repin
from regress.scene_intrinsic_binding import pin

class Tests(unittest.TestCase):
    def test_two_current_canonical_panel_projections(self):
        with tempfile.TemporaryDirectory() as t:
            for label,who,places,props in [('fir','Mira',['gallery'],['cup']),('elm','Niko',['station','hall'],['clock','bench'])]:
                h=Path(t).resolve()/label;h.mkdir()
                for num,args in enumerate(cases(h,label,who,places,props)):
                    a,b=case(args);request,src,reading,work,wp,metric,mp=a;runtime,rp,_,_,_=b;r=runtime['scope'];plan=r['plan']
                    D,pins=fixture(num%2)
                    D.update(source=src,reading=reading,plan=plan)
                    # Explicit source-native tick roster only; transport never
                    # executes for these quiet chapter source fixtures.
                    n=r['local_native_range'][1]+1
                    D['motion']['samples_n']=n;D['motion']['samples']=[dict(i=i) for i in range(n)]
                    for k in ('source','reading','plan','motion'):repin(D,pins,k)
                    pins['source']['kind']='story-source';pins['reading']['kind']='story-reading'
                    D['spec']['parents']['source']=copy.deepcopy(pins['source']);D['spec']['parents']['reading']=copy.deepcopy(pins['reading'])
                    D['chapter-source']=dict(format='chapter-reader-package-1',request=request,request_sha256=request['request_sha256'],source_sha256=request['source_sha256'])
                    pins['chapter-source']=pin('chapter-package','data',P.sha(raw(D)['chapter-source']))
                    D['spec']['parents']['chapter-source']=copy.deepcopy(pins['chapter-source']);repin(D,pins,'spec')
                    scope=SP.chapter_projection_scope(r,rp,src,r['normalized'],r['reading'],plan,r['source_event'])
                    scope.pop('story');scope.update(source=pins['source'],reading=pins['reading'],chapter_source=pins['chapter-source'])
                    docs=P.pinread(raw(D),pins);local,reader=P.projected_source(docs,pins,scope)
                    self.assertEqual(local,plan['source']);self.assertEqual(reader,r['projected_reader'])
                    self.assertRaisesRegex(ValueError,'no explicit source precipitation',P.source_schedule,plan,D['spec'],240)
                    self.assertRaises(ValueError,P.prepare,raw(D),pins,source_projection=scope)
                    for fault in ('panel','scene','source','role','cut','clock','action','origin','missing-package','package-bytes','material-pin'):
                        x=copy.deepcopy(scope);y=copy.deepcopy(docs);z=copy.deepcopy(pins)
                        if fault=='panel':x['source_panels']=['foreign']
                        elif fault=='scene':x['scene']='foreign'
                        elif fault=='source':x['source_units']=['foreign']
                        elif fault=='role':x['source_panel_roles'][0]['analysis_sha256']='a'*64
                        elif fault=='cut':x['global_frames'][1]+=2
                        elif fault=='clock':x['global_native_range'][1]+=10
                        elif fault=='action':x['source_action_map']=[]
                        elif fault=='origin':x['origin']='original-typed-story'
                        elif fault=='missing-package':z.pop('chapter-source')
                        elif fault=='package-bytes':y['chapter-source']['request_sha256']='a'*64
                        else:x['environment_binding']['kind']='data'
                        self.assertRaises(ValueError,P.projected_source,y,z,x)
                    self.assertRaises(ValueError,P.pinread,{**raw(D),'chapter-source':b'{}'},pins)
                    self.assertRaises(ValueError,P.projected_source,docs,pins,None)
                    self.assertRaises(ValueError,QW.rebuild,raw(D),pins,{}, {},dict(source_projection=scope))
                    # Future qualified-work/retention reconstruction must
                    # re-read exactly the same chapter source pin in the
                    # inline model input, not substitute a projected text.
                    bundle=h/('bundle-'+str(num));bundle.mkdir();rec={};roles={}
                    for k,buf in raw(D).items():
                        if k=='spec':continue
                        z=pins[k];f=bundle/(k+'.json');f.write_bytes(buf);rec[z['id']]=(f,z)
                        if k!='chapter-source':roles[k]=z
                    author=dict(format='precipitation-authoring-1',spec={k:v for k,v in D['spec'].items() if k!='parents'})
                    for k,doc in (('intent',author),('stage',{})):
                        f=bundle/(k+'.json');f.write_bytes(W.canon(doc));z=pin(k,'data' if k=='intent' else 'stage',P.sha(f.read_bytes()));roles[k]=z;rec[z['id']]=(f,z)
                    inline=W.canon(dict(author['spec'],parents={k:v for k,v in pins.items() if k!='spec'}))+b'\n'
                    req=dict(roles=roles,scope={'source_projection':scope},inline_spec_sha256=P.sha(inline),rigs=[])
                    restored,rpins,_,_=QW.model_input(rec,req)
                    self.assertEqual(restored['chapter-source'],raw(D)['chapter-source']);self.assertEqual(rpins['chapter-source'],scope['chapter_source'])
                    exact=P.pinread(restored,rpins);self.assertEqual(P.projected_source(exact,rpins,scope),(local,reader))
                    f,z=rec[scope['chapter_source']['id']];f.write_bytes(b'{}')
                    restored,rpins,_,_=QW.model_input(rec,req);self.assertRaises(ValueError,P.pinread,restored,rpins)

    def test_panel_weather_observation_is_not_onset(self):
        from regress.chapter_scene_metric_scope import Tests as F,F as Fixture
        from regress.chapter_environment_work import reseal
        from plan import chapter_scene_native as CN,chapter_scene_metric_scope as CLMS,story,readings as RD,schema as X,planner
        from series import chapter_scene_asset_source as CA
        with tempfile.TemporaryDirectory() as t:
            for label,who,places,props in [('maple','Tari',['yard'],['pail']),('oak','Sora',['station','garden'],['clock','cup'])]:
                h=Path(t).resolve()/label;h.mkdir();q=F().source(h,label,who,'waits',places,props)[0]
                panel=q['chapter_context']['panels'][0];panel['analysis']['weather']='rain';panel['analysis_sha256']=X.sha(panel['analysis'])
                for sp in panel['spans']:
                    if sp['source_kind']=='panel-analysis-claim':sp['record_sha256']=panel['analysis_sha256']
                reseal(q);files,register=Fixture.envelopes(q,who,'waits',places,props)
                reading=RD.compare(q['text'],files,register,chapter_request=q)['reading'];source=story.text_source(q['text'],'typed story')
                p=planner.make(source,reading=reading,delivery_rates=(24,48,60));authority=CA.source_scope(q,source,reading);schedule=CN.propose_schedule(p,reading,q);compiled=CLMS.compile_scope(q,source,reading,authority,CA.jobs(authority),schedule);l=schedule['scenes'][0];r=compiled['scenes'][0]
                package=dict(format='chapter-reader-package-1',request=q,request_sha256=q['request_sha256'],source_sha256=q['source_sha256'])
                local=l['plan'];D=dict(source=source,reading=reading,plan=local,motion=dict(format='motion-3',hz=240,samples_n=r['native_samples'],samples=[dict(i=i) for i in range(r['native_samples'])]),**{'chapter-source':package})
                pins={k:pin(k,{'source':'story-source','reading':'story-reading','chapter-source':'data'}[k],P.sha(W.canon(D[k]))) for k in ('source','reading','chapter-source')}
                projection=dict(origin='canonical-chapter-panels',runtime=pin('runtime','approved-chapter-scene-runtime-plan'),source=pins['source'],reading=pins['reading'],chapter_source=pins['chapter-source'],chapter_record=pin('chapter-record','chapter-source-record'),work=pin('work','chapter-scene-local-metric-work-orders'),metric_return=pin('metric','approved-chapter-scene-local-metric-return'),source_event='inert-control',scene=r['scene'],global_frames=r['new_global_frames'],global_native_range=r['local_native_range'],source_units=r['source_units'],source_panels=r['panels'],source_panel_roles=r['source_panel_roles'],source_action_map=r['source_action_map'],environment_binding=pin('env','approved-chapter-environment-documentary-binding'),environment_material_scope_sha256='e'*64)
                self.assertEqual(P.projected_source(D,pins,projection),(l['source'],l['reading']))
                self.assertEqual(panel['analysis']['weather'],'rain')
                self.assertRaisesRegex(ValueError,'no explicit source precipitation',P.source_schedule,local,{},240)
    def test_absent_chapter_package_never_falls_back_to_prose(self):
        for k in (0,1):
            D,p=fixture(k);q={'origin':'canonical-chapter-panels'}
            self.assertRaises(ValueError,P.projected_source,D,p,q)
            self.assertRaises(ValueError,P.simulate,raw(D),p,source_projection=q)
if __name__=='__main__':unittest.main(verbosity=2)
