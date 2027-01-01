"""Cold-import actual all supported role graphs, data-only; zero stage execution."""
import sys,unittest
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(ROOT),str(ROOT/'studio')]
# Deliberately import the contract before gates or runner. This used to reveal
# a native optical→source-art→runner→gates→partially initialized dispatch cycle.
import production_contract as C
class Tests(unittest.TestCase):
    def test_every_supported_profile_no_missing_or_cyclic_role(self):
        for mode,src in [('supplied','typed-text'),('supplied','chapter-package'),('native-generated','typed-text'),('native-generated','chapter-package'),('native-reuse','chapter-package')]:
            for render in ('bloodshot','optical'):
                for audio in ('wordless','spoken'):
                    r=C.requirements(src,audio,['guard','clerk'],[24,48,60],sound_mode='local-sfx',character_mode=mode,render_mode=render)
                    done=set();stack=[]
                    def visit(k):
                        if k in done:return
                        self.assertIn(k,r);self.assertNotIn(k,stack,stack+[k]);stack.append(k);v=r[k]
                        for d in (*v.direct,*v.guard_direct,*v.ancestors,*v.any_direct,*v.any_ancestors):visit(d)
                        stack.pop();done.add(k)
                    for k in r:visit(k)
                    self.assertEqual(done,set(r))
                    if mode!='supplied':
                        self.assertIn('reader-work-orders',r)
                        for role in ('reader-commitment-documents','reader-reveal-documents','reader-commitment-set','reader-reveal-set','reader-reveal-register','reader-reveal-comparison'):
                            self.assertFalse(r[role].optional)
                        self.assertNotIn('reader-register',r)
                        self.assertEqual(dict(r['reader-commitment-documents'].kinds),{'data':2})
                        self.assertEqual(dict(r['reading-comparison'].exact_parent_kinds),{'data':5,'story-source':1,'reader-work-orders':1,'reader-reveal-set':1,'reader-reveal-register':1,'reader-reveal-comparison':1})
                        self.assertIn('reader-reveal-register',r['design-work-orders'].direct);self.assertIn('native-obligation-intent',r['render-request'].guard_direct);self.assertFalse(r['native-obligation-intent'].optional);self.assertIn('source-performance-requirements',r['render-request'].guard_direct);self.assertFalse(r['source-performance-requirements'].optional)
                        self.assertIn('approved-continuity-compile',r['world-directives'].guard_direct)
                        self.assertIn('wind-transition-evidence',r['wind-field'].direct)
                        self.assertIn('prop-render-work',r)
    def test_native_light_authoring_reuses_exact_ancestor_not_late_raw_source(self):
        for source in ('typed-text','chapter-package'):
            for profile in ('bloodshot','optical','ordinary-prop'):
                r=C.requirements(source,'wordless',['actor'],[24,48,60],character_mode='native-generated',render_mode=profile);v=r['optical-light-design-intent']
                self.assertEqual(v.mode,'production');self.assertEqual(dict(v.kinds),{'environment-light-authoring-request':1});self.assertEqual(v.direct,('background-layout','world-directive-evidence'))
                anc=C.closure(r,{i:set(q.direct+q.ancestors+q.any_direct+q.any_ancestors+q.guard_direct) for i,q in r.items()});self.assertIn('world-directive-evidence',anc['background-layout']);self.assertNotIn('optical-light-design-intent',anc['background-layout'])
                self.assertEqual(r['optical-light-design'].direct,('background-layout','optical-light-design-intent','world-directive-evidence'))
                from studio import optical_profile as OPT
                if profile=='optical':
                    for role in ('optical-source-frame','optical-source-proof'):
                        self.assertIn('world-directive-evidence',r[role].direct)
                        self.assertNotIn('world-source-evidence',r[role].direct+r[role].any_direct)
                self.assertTrue(OPT.exact_roles('optical-light-design-intent',['background-layout','world-source-evidence'],native=True));self.assertTrue(OPT.exact_roles('optical-light-design',['background-layout','environment-light-authoring-request','world-source-evidence'],native=True));self.assertFalse(OPT.exact_roles('optical-light-design',['background-layout','environment-light-intent','world-source-evidence'],native=True))
                self.assertEqual(dict(r['optical-physical-light-intent'].kinds),{'optical-physical-light-request':1});self.assertEqual(r['optical-physical-light-intent'].mode,'production')
                kinds=[*OPT.L.BASE,OPT.CA.REF];self.assertTrue(OPT.exact_roles('optical-physical-light-intent',kinds,native=True));self.assertTrue(OPT.exact_roles('optical-physical-light-proof',[*kinds,'optical-physical-light-request'],native=True));self.assertFalse(OPT.exact_roles('optical-physical-light-proof',[*kinds,OPT.L.INTENT],native=True))
        old=C.requirements('typed-text','wordless',['actor'],[24,48,60],character_mode='supplied',render_mode='optical')['optical-light-design-intent'];self.assertEqual(old.mode,'supplied');self.assertEqual(dict(old.kinds),{'environment-light-intent':1})
    def test_native_metric_requests_exact_consumer_scope_and_all_profiles(self):
        import copy
        from studio import optical_profile as OPT,department_graph as DG,run as RUN,policy as PL,gateset as GS,registry as REG
        MR=OPT.MR;M=OPT.M
        pairs=(('optical-environment-measurement-intent','optical-environment-measurement',M.EV.OBS_KIND,['renderrequest',M.ER.KIND,M.EV.RAW_KIND],M.EV.BACKGROUND),
               ('optical-actor-coverage-intent','optical-actor-coverage',M.N.COVER,['renderrequest','bloodshot-raster','picture-plan',M.ER.KIND],'actor.head'),
               ('optical-actor-depth-intent','optical-actor-depth',M.N.DEPTH,['renderrequest','bloodshot-raster',M.N.COVER,M.ER.KIND],'actor.head'))
        for src in ('typed-text','chapter-package'):
            for profile in ('bloodshot','optical','ordinary-prop'):
                roles=C.requirements(src,'wordless',['actor'],[24,48,60],character_mode='native-generated',render_mode=profile)
                anc=C.closure(roles,{i:set(v.direct+v.ancestors+v.any_direct+v.any_ancestors+v.guard_direct) for i,v in roles.items()})
                self.assertIn(MR.KIND,OPT.SCOPED);self.assertIn('optical-physical-light-request',OPT.SCOPED)
                for before,after,mode,kinds,logical in pairs:
                    r=roles[before];self.assertEqual(dict(r.kinds),{MR.KIND:1});self.assertEqual(r.mode,'production');self.assertEqual(r.optional,profile!='optical')
                    self.assertIn(before,anc[after]);self.assertNotIn(after,anc[before]);self.assertTrue(OPT.exact_roles(before,kinds,native=True));self.assertTrue(OPT.exact_roles(after,kinds+[MR.KIND],native=True))
                    self.assertFalse(OPT.exact_roles(after,kinds+[M.INTENT],native=True));self.assertTrue(OPT.exact_roles(after,kinds+[M.INTENT],native=False))
                    self.assertEqual(C.expected_coordinator(before,character_mode='native-generated',source_mode=src,render_mode=profile),MR.KIND)
        for rate,shot in ((24,'corridor'),(60,'station')):
            by={};selected={};bound={}
            for n,(before,after,mode,kinds,logical) in enumerate(pairs):
                rid='request-'+str(n);oid='output-'+str(n);si='request-stage-'+str(n);sj='output-stage-'+str(n)
                inputs=['src-'+str(n)+'-'+str(k) for k in range(len(kinds))]
                _,_,ro=DG.declaration(MR.KIND,si,dict(output_id=rid,fps=rate,shot=shot,i=0,logical=logical));_,_,out=DG.declaration(mode,sj,dict(output_id=oid,fps=rate,shot=shot,i=0,logical=logical))
                a=dict(id=si,run=['{py}',MR.WORKER,MR.KIND],inputs=inputs,makes=ro);b=dict(id=sj,run=['{py}',M.WORKER,mode],inputs=inputs+[rid],makes=out)
                self.assertEqual(RUN.coordinator_mode(a),MR.KIND);self.assertEqual(RUN.coordinator_mode(b),mode);self.assertFalse(RUN.media_stage(a));self.assertTrue(RUN.media_stage(b))
                by[si]=a;by[sj]=b;bound[before]=[si];bound[after]=[sj]
                selected[si]={i:(i,dict(id=i,kind=k)) for i,k in zip(inputs,kinds)};selected[sj]={**selected[si],rid:(si,ro[0])}
            self.assertEqual(C.native_metric_request_links(by,selected,bound),[])
            bad=copy.deepcopy(by);bad['output-stage-0']['makes'][0]['logical']='foreign'
            self.assertTrue(any(x['code']=='NATIVE_METRIC_REQUEST_SCOPE' for x in C.native_metric_request_links(bad,selected,bound)))
            bad=copy.deepcopy(selected);bad['output-stage-1'].pop('request-1')
            self.assertTrue(any(x['code']=='NATIVE_METRIC_REQUEST_CONSUMER' for x in C.native_metric_request_links(by,bad,bound)))
            bad=copy.deepcopy(selected);r=bad['output-stage-2'];r[next(iter(r))]=('foreign',dict(id='foreign',kind='renderrequest'));# same key must still point to actual source declaration
            # actual static comparison checks selected ID order; change actual ID.
            first=next(iter(r));r['foreign']=r.pop(first)
            self.assertTrue(any(x['code']=='NATIVE_METRIC_REQUEST_SCOPE' for x in C.native_metric_request_links(by,bad,bound)))
        self.assertEqual(PL.POLICY['gates'][MR.KIND],OPT.GATES[MR.KIND]);self.assertEqual(PL.POLICY['human'][MR.OWNER],'owner');self.assertEqual(PL.POLICY['human'][MR.REVIEW],'reviewer')
        self.assertEqual(GS.ROUTES[MR.KIND]['metric-request'][0],MR.gate)
        for rule in MR.REGISTRY:self.assertFalse(REG.checker_problem(rule))
        legacy=C.requirements('typed-text','wordless',['actor'],[24,48,60],character_mode='supplied',render_mode='optical')
        for before,after,_,_,_ in pairs:self.assertEqual(legacy[before].mode,'supplied');self.assertEqual(dict(legacy[before].kinds),{M.INTENT:1})
    def test_native_optical_frame_attestation_exact_aggregate_scope(self):
        import copy
        from studio import optical_profile as OPT,department_graph as DG,run as RUN,policy as PL,gateset as GS,registry as REG
        FR=OPT.FR;OP=OPT.OP
        for src,mode in [('typed-text','native-generated'),('chapter-package','native-generated'),('chapter-package','native-reuse')]:
            roles=C.requirements(src,'wordless',['actor'],[24,48,60],character_mode=mode,render_mode='optical')
            r=roles['optical-frame-attestation'];self.assertEqual(dict(r.kinds),{FR.KIND:1});self.assertEqual(r.mode,'production');self.assertFalse(r.optional);self.assertIn('world-directive-evidence',r.direct);self.assertEqual(dict(r.exact_parent_kinds),dict.fromkeys(FR.ROLES,1))
            anc=C.closure(roles,{i:set(v.direct+v.guard_direct+v.ancestors+v.any_direct+v.any_ancestors) for i,v in roles.items()})
            self.assertIn('optical-frame-attestation',anc['optical-source-proof']);self.assertNotIn('optical-source-proof',anc['optical-frame-attestation'])
            self.assertIn('optical-source-frame',anc['optical-frame-attestation']);self.assertIn('optical-physical-light-proof',anc['optical-frame-attestation'])
            self.assertEqual(C.expected_coordinator('optical-frame-attestation',character_mode=mode,source_mode=src,render_mode='optical'),FR.KIND)
            self.assertTrue(OPT.exact_roles('optical-frame-attestation',FR.ROLES,native=True))
            self.assertTrue(OPT.exact_roles('optical-source-proof',FR.ROLES+[FR.KIND],native=True));self.assertFalse(OPT.exact_roles('optical-source-proof',FR.ROLES+[OP.INTENT],native=True))
            self.assertTrue(OPT.exact_roles('optical-source-proof',FR.ROLES+[OP.INTENT],native=False));self.assertFalse(OPT.exact_roles('optical-source-proof',FR.ROLES+[FR.KIND],native=False))
            self.assertIn(FR.KIND,OPT.SCOPED)
        old=C.requirements('typed-text','wordless',['actor'],[24,48,60],character_mode='supplied',render_mode='optical')['optical-frame-attestation'];self.assertEqual(old.mode,'supplied');self.assertEqual(dict(old.kinds),{OP.INTENT:1})
        for mode in ('bloodshot','ordinary-prop'):
            self.assertIn(FR.KIND,OPT.forbidden(mode))
        by={};selected={};bound={'optical-frame-attestation':[],'optical-source-proof':['proof-stage']}
        pre={f'source-{n}':(f'source-{n}',dict(id=f'source-{n}',kind=k)) for n,k in enumerate(FR.ROLES[:5])};columns=[[],[],[],[]]
        for j,(rate,shot) in enumerate(((24,'corridor'),(60,'station'))):
            local={}
            for n,k in enumerate(FR.ROLES[5:]):
                i=f'local-{j}-{n}';o=dict(id=i,kind=k,fps=rate,shot=shot,frames=[0,0]);by[i]={'makes':[o]};p=(i,o);local[i]=p;columns[n].append((i,p))
            si=f'attestation-stage-{j}';aid=f'attestation-{j}';w,d,a=DG.declaration(FR.KIND,si,dict(output_id=aid,fps=rate,shot=shot,i=0))
            selected[si]={**pre,**local};by[si]=dict(id=si,run=['{py}',w,FR.KIND],inputs=list(selected[si]),makes=a);bound['optical-frame-attestation'].append(si)
            self.assertEqual(RUN.coordinator_mode(by[si]),FR.KIND);self.assertFalse(RUN.media_stage(by[si]));columns[3].append((aid,(si,a[0])))
        selected['proof-stage']={**pre,**dict(columns[0]+columns[1]+columns[2]+columns[3])}
        self.assertEqual(C.native_frame_attestation_links(by,selected,bound),[])
        bad=copy.deepcopy(selected);bad['attestation-stage-1']['local-0-2']=bad['attestation-stage-1'].pop('local-1-2')
        self.assertTrue(C.native_frame_attestation_links(by,bad,bound))
        bad=copy.deepcopy(by);bad['attestation-stage-1']['makes'][0]['fps']=48
        self.assertTrue(C.native_frame_attestation_links(bad,selected,bound))
        bad=copy.deepcopy(selected);a=bad['proof-stage'];a.pop('attestation-1');self.assertTrue(C.native_frame_attestation_links(by,bad,bound))
        self.assertEqual(PL.POLICY['gates'][FR.KIND],OPT.GATES[FR.KIND]);self.assertEqual(PL.POLICY['human'][FR.OWNER],'owner');self.assertEqual(PL.POLICY['human'][FR.REVIEW],'reviewer')
        self.assertEqual(GS.ROUTES[FR.KIND]['frame-attestation-request'][0],FR.gate)
        for rule in FR.REGISTRY:self.assertFalse(REG.checker_problem(rule))
    def test_native_calibrated_camera_request_exact_job_and_shared_profiles(self):
        import copy
        from studio import optical_profile as OPT,department_graph as DG,run as RUN,policy as PL,gateset as GS,registry as REG
        CR=OPT.CR;CA=OPT.CA
        for src,mode in [('typed-text','native-generated'),('chapter-package','native-generated'),('chapter-package','native-reuse')]:
            for profile in ('bloodshot','optical','ordinary-prop'):
                roles=C.requirements(src,'wordless',['actor','other'],[24,48,60],character_mode=mode,render_mode=profile)
                r=roles['optical-camera-intent'];self.assertEqual(dict(r.kinds),{CR.KIND:1});self.assertEqual(r.mode,'production');self.assertTrue(r.optional);self.assertIn('asset-pack@actor',r.ancestors);self.assertIn('asset-pack@other',r.ancestors);self.assertNotIn('asset-pack@other',r.any_direct)
                j=roles['optical-calibrated-view-job'];self.assertIn('asset-pack@actor',j.ancestors);self.assertIn('asset-pack@other',j.ancestors);self.assertNotIn('asset-pack@other',j.any_direct)
                anc=C.closure(roles,{i:set(v.direct+v.guard_direct+v.ancestors+v.any_direct+v.any_ancestors) for i,v in roles.items()})
                self.assertIn('optical-camera-intent',anc['optical-calibrated-view-job']);self.assertNotIn('optical-calibrated-view-job',anc['optical-camera-intent'])
                self.assertIn('actor-raster',anc['optical-camera-intent']);self.assertIn('cel-painted',anc['optical-camera-intent'])
                self.assertEqual(C.expected_coordinator('optical-camera-intent',character_mode=mode,source_mode=src,render_mode=profile),CR.KIND)
                self.assertIn(CR.KIND,OPT.SCOPED);self.assertNotIn(CR.KIND,OPT.forbidden(profile))
                for pack in ('asset-pack','approved-multiview-asset-pack'):
                    kinds=CA.BASE+[pack,'background-layout']
                    self.assertTrue(OPT.exact_roles('optical-camera-intent',kinds,native=True))
                    self.assertTrue(OPT.exact_roles('optical-calibrated-view-job',kinds+[CR.KIND],native=True));self.assertFalse(OPT.exact_roles('optical-calibrated-view-job',kinds+[CA.CAMERA_INTENT],native=True))
                    self.assertTrue(OPT.exact_roles('optical-calibrated-view-job',kinds+[CA.CAMERA_INTENT],native=False));self.assertFalse(OPT.exact_roles('optical-calibrated-view-job',kinds+[CR.KIND],native=False))
        old=C.requirements('typed-text','wordless',['actor'],[24,48,60],character_mode='supplied',render_mode='optical')['optical-camera-intent'];self.assertEqual(old.mode,'supplied');self.assertEqual(dict(old.kinds),{CA.CAMERA_INTENT:1})
        for rate,shot in ((24,'corridor'),(60,'station')):
            kinds=CA.BASE+['asset-pack','background-layout'];parents={f'source-{n}':(f'source-{n}',dict(id=f'source-{n}',kind=k)) for n,k in enumerate(kinds)}
            w,_,a=DG.declaration(CR.KIND,'request-stage',dict(output_id='request',fps=rate,shot=shot,i=0,logical='actor.head',view='oblique'))
            v,_,b=DG.declaration(CA.JOB,'job-stage',dict(output_id='job',fps=rate,shot=shot,i=0,logical='actor.head',view='oblique'))
            by={'request-stage':dict(id='request-stage',run=['{py}',w,CR.KIND],inputs=list(parents),makes=a),'job-stage':dict(id='job-stage',run=['{py}',v,CA.JOB],inputs=[*parents,'request'],makes=b)}
            selected={'request-stage':parents,'job-stage':{**parents,'request':('request-stage',a[0])}};bound={'optical-camera-intent':['request-stage'],'optical-calibrated-view-job':['job-stage'],'asset-pack@actor':['source-6'],'asset-pack@other':['some-other-pack-stage']}
            self.assertEqual(RUN.coordinator_mode(by['request-stage']),CR.KIND);self.assertFalse(RUN.media_stage(by['request-stage']));self.assertTrue(RUN.media_stage(by['job-stage']))
            self.assertEqual(C.native_camera_request_links(by,selected,bound),[])
            bad=copy.deepcopy(by);bad['job-stage']['makes'][0]['view']='foreign';self.assertTrue(C.native_camera_request_links(bad,selected,bound))
            bad=copy.deepcopy(selected);bad['job-stage']['foreign']=bad['job-stage'].pop('source-6');self.assertTrue(C.native_camera_request_links(by,bad,bound))
            bad=copy.deepcopy(selected);bad['job-stage'].pop('request');self.assertTrue(C.native_camera_request_links(by,bad,bound))
            bad=copy.deepcopy(bound);bad['asset-pack@actor']=['foreign'];self.assertTrue(C.native_camera_request_links(by,selected,bad))
        self.assertEqual(PL.POLICY['gates'][CR.KIND],OPT.GATES[CR.KIND]);self.assertEqual(PL.POLICY['human'][CR.OWNER],'owner');self.assertEqual(PL.POLICY['human'][CR.REVIEW],'reviewer');self.assertEqual(GS.ROUTES[CR.KIND]['calibrated-camera-request'][0],CR.gate)
        for rule in CR.REGISTRY:self.assertFalse(REG.checker_problem(rule))
    def test_native_calibrated_view_request_exact_delivery_and_shared_profiles(self):
        import copy
        from studio import optical_profile as OPT,department_graph as DG,run as RUN,policy as PL,gateset as GS,registry as REG
        VR=OPT.VR;CA=OPT.CA
        for src,mode in [('typed-text','native-generated'),('chapter-package','native-generated'),('chapter-package','native-reuse')]:
            for profile in ('bloodshot','optical','ordinary-prop'):
                roles=C.requirements(src,'wordless',['actor','other'],[24,48,60],character_mode=mode,render_mode=profile)
                r=roles['optical-calibrated-view-intent'];self.assertEqual(dict(r.kinds),{VR.KIND:1});self.assertEqual(r.mode,'production');self.assertTrue(r.optional);self.assertEqual(dict(r.exact_parent_kinds),{CA.JOB:1,CA.DELIVERY:1})
                v=roles['optical-calibrated-pose-view'];self.assertEqual(dict(v.exact_parent_kinds),{CA.JOB:1,CA.DELIVERY:1,VR.KIND:1})
                anc=C.closure(roles,{i:set(v.direct+v.guard_direct+v.ancestors+v.any_direct+v.any_ancestors) for i,v in roles.items()})
                self.assertIn('optical-calibrated-view-intent',anc['optical-calibrated-pose-view']);self.assertNotIn('optical-calibrated-pose-view',anc['optical-calibrated-view-intent'])
                self.assertIn('optical-calibrated-view-job',anc['optical-calibrated-view-intent']);self.assertIn('optical-calibrated-view-delivery',anc['optical-calibrated-view-intent'])
                self.assertEqual(C.expected_coordinator('optical-calibrated-view-intent',character_mode=mode,source_mode=src,render_mode=profile),VR.KIND)
                self.assertIn(VR.KIND,OPT.SCOPED);self.assertNotIn(VR.KIND,OPT.forbidden(profile))
                kinds=[CA.JOB,CA.DELIVERY]
                self.assertTrue(OPT.exact_roles('optical-calibrated-view-intent',kinds,native=True))
                self.assertTrue(OPT.exact_roles('optical-calibrated-pose-view',kinds+[VR.KIND],native=True));self.assertFalse(OPT.exact_roles('optical-calibrated-pose-view',kinds+[CA.VIEW_INTENT],native=True))
                self.assertTrue(OPT.exact_roles('optical-calibrated-pose-view',kinds+[CA.VIEW_INTENT],native=False));self.assertFalse(OPT.exact_roles('optical-calibrated-pose-view',kinds+[VR.KIND],native=False))
        old=C.requirements('typed-text','wordless',['actor'],[24,48,60],character_mode='supplied',render_mode='optical')['optical-calibrated-view-intent'];self.assertEqual(old.mode,'supplied');self.assertEqual(dict(old.kinds),{CA.VIEW_INTENT:1})
        for rate,shot in ((24,'corridor'),(60,'station')):
            scope=dict(fps=rate,shot=shot,i=0,logical='actor.head',view='oblique')
            w,_,a=DG.declaration(VR.KIND,'request-stage',dict(output_id='request',**scope));v,_,b=DG.declaration(CA.VIEW,'view-stage',dict(output_id='view',**scope));_,_,jo=DG.declaration(CA.JOB,'job-stage',dict(output_id='job',**scope))
            by={'request-stage':dict(id='request-stage',run=['{py}',w,VR.KIND],inputs=['job','delivery'],makes=a),'view-stage':dict(id='view-stage',run=['{py}',v,CA.VIEW],inputs=['job','delivery','request'],makes=b),'job-stage':dict(makes=jo),'delivery-stage':dict(files=['original-source.png'],kind=CA.DELIVERY)}
            parents={'job':('job-stage',jo[0]),'delivery':('delivery-stage',dict(id='delivery',kind=CA.DELIVERY))}
            selected={'request-stage':parents,'view-stage':{**parents,'request':('request-stage',a[0])},'delivery-stage':{},'job-stage':{}}
            bound={'optical-calibrated-view-intent':['request-stage'],'optical-calibrated-pose-view':['view-stage'],'optical-calibrated-view-job':['job-stage'],'optical-calibrated-view-delivery':['delivery-stage']}
            self.assertEqual(RUN.coordinator_mode(by['request-stage']),VR.KIND);self.assertFalse(RUN.media_stage(by['request-stage']));self.assertTrue(RUN.media_stage(by['view-stage']))
            self.assertEqual(C.native_view_request_links(by,selected,bound),[])
            bad=copy.deepcopy(by);bad['view-stage']['makes'][0]['view']='foreign';self.assertTrue(C.native_view_request_links(bad,selected,bound))
            bad=copy.deepcopy(selected);bad['view-stage']['foreign']=bad['view-stage'].pop('delivery');self.assertTrue(C.native_view_request_links(by,bad,bound))
            bad=copy.deepcopy(by);bad['delivery-stage']={'run':['{py}','foreign.py'],'makes':[dict(id='delivery',kind=CA.DELIVERY)]};self.assertTrue(C.native_view_request_links(bad,selected,bound))
            bad=copy.deepcopy(selected);bad['view-stage'].pop('request');self.assertTrue(C.native_view_request_links(by,bad,bound))
        self.assertEqual(PL.POLICY['gates'][VR.KIND],OPT.GATES[VR.KIND]);self.assertEqual(PL.POLICY['human'][VR.OWNER],'owner');self.assertEqual(PL.POLICY['human'][VR.REVIEW],'reviewer');self.assertEqual(GS.ROUTES[VR.KIND]['calibrated-view-request'][0],VR.gate)
        for rule in VR.REGISTRY:self.assertFalse(REG.checker_problem(rule))
    def test_native_calibrated_reference_request_exact_view_roster_and_shared_profiles(self):
        import copy
        from studio import optical_profile as OPT,department_graph as DG,run as RUN,policy as PL,gateset as GS,registry as REG
        RR=OPT.RR;CA=OPT.CA
        for src,mode in [('typed-text','native-generated'),('chapter-package','native-generated'),('chapter-package','native-reuse')]:
            for profile in ('bloodshot','optical','ordinary-prop'):
                roles=C.requirements(src,'wordless',['actor','other'],[24,48,60],character_mode=mode,render_mode=profile)
                r=roles['optical-calibrated-reference-intent'];self.assertEqual(dict(r.kinds),{RR.KIND:1});self.assertEqual(r.mode,'production');self.assertTrue(r.optional)
                anc=C.closure(roles,{i:set(v.direct+v.guard_direct+v.ancestors+v.any_direct+v.any_ancestors) for i,v in roles.items()})
                self.assertIn('optical-calibrated-reference-intent',anc['optical-actor-reference']);self.assertNotIn('optical-actor-reference',anc['optical-calibrated-reference-intent'])
                self.assertIn('optical-calibrated-pose-view',anc['optical-calibrated-reference-intent']);self.assertIn('cel-painted',anc['optical-calibrated-reference-intent'])
                self.assertEqual(C.expected_coordinator('optical-calibrated-reference-intent',character_mode=mode,source_mode=src,render_mode=profile),RR.KIND)
                self.assertIn(RR.KIND,OPT.SCOPED);self.assertNotIn(RR.KIND,OPT.forbidden(profile))
                for n in (2,16):
                    kinds=CA.BASE+[CA.VIEW]*n
                    self.assertTrue(OPT.exact_roles('optical-calibrated-reference-intent',kinds,native=True))
                    self.assertTrue(OPT.exact_roles('optical-actor-reference',kinds+[RR.KIND],native=True));self.assertFalse(OPT.exact_roles('optical-actor-reference',kinds+[CA.REF_INTENT],native=True))
                    self.assertTrue(OPT.exact_roles('optical-actor-reference',kinds+[CA.REF_INTENT],native=False));self.assertFalse(OPT.exact_roles('optical-actor-reference',kinds+[RR.KIND],native=False))
        old=C.requirements('typed-text','wordless',['actor'],[24,48,60],character_mode='supplied',render_mode='optical')['optical-calibrated-reference-intent'];self.assertEqual(old.mode,'supplied');self.assertEqual(dict(old.kinds),{CA.REF_INTENT:1})
        for rate,shot,n in ((24,'corridor',2),(60,'station',3)):
            scope=dict(fps=rate,shot=shot,i=0,logical='actor.head')
            w,_,a=DG.declaration(RR.KIND,'request-stage',dict(output_id='request',**scope));v,_,b=DG.declaration(CA.REF,'ref-stage',dict(output_id='ref',**scope))
            parents={f'source-{n}':(f'source-{n}',dict(id=f'source-{n}',kind=k)) for n,k in enumerate(CA.BASE)}
            by={};viewstages=[]
            for z in range(n):
                vid=f'view-{z}';sid=vid+'-stage';_,_,d=DG.declaration(CA.VIEW,sid,dict(output_id=vid,view=f'persp-{z}',**scope));parents[vid]=(sid,d[0]);by[sid]={'makes':d};viewstages.append(sid)
            by.update({'request-stage':dict(id='request-stage',run=['{py}',w,RR.KIND],inputs=list(parents),makes=a),'ref-stage':dict(id='ref-stage',run=['{py}',v,CA.REF],inputs=[*parents,'request'],makes=b)})
            selected={'request-stage':parents,'ref-stage':{**parents,'request':('request-stage',a[0])}};bound={'optical-calibrated-reference-intent':['request-stage'],'optical-actor-reference':['ref-stage'],'optical-calibrated-pose-view':viewstages}
            self.assertEqual(RUN.coordinator_mode(by['request-stage']),RR.KIND);self.assertFalse(RUN.media_stage(by['request-stage']));self.assertTrue(RUN.media_stage(by['ref-stage']))
            self.assertEqual(C.native_reference_request_links(by,selected,bound),[])
            bad=copy.deepcopy(by);bad['ref-stage']['makes'][0]['logical']='foreign';self.assertTrue(C.native_reference_request_links(bad,selected,bound))
            bad=copy.deepcopy(by);bad['view-1-stage']['makes'][0]['view']='persp-0';self.assertTrue(C.native_reference_request_links(bad,selected,bound))
            bad=copy.deepcopy(selected);bad['ref-stage']['foreign']=bad['ref-stage'].pop('view-0');self.assertTrue(C.native_reference_request_links(by,bad,bound))
            bad=copy.deepcopy(selected);bad['ref-stage'].pop('request');self.assertTrue(C.native_reference_request_links(by,bad,bound))
        self.assertEqual(PL.POLICY['gates'][RR.KIND],OPT.GATES[RR.KIND]);self.assertEqual(PL.POLICY['human'][RR.OWNER],'owner');self.assertEqual(PL.POLICY['human'][RR.REVIEW],'reviewer');self.assertEqual(GS.ROUTES[RR.KIND]['calibrated-reference-request'][0],RR.gate)
        for rule in RR.REGISTRY:self.assertFalse(REG.checker_problem(rule))
    def test_reuse_requires_real_chapter_profile(self):
        with self.assertRaises(ValueError):C.requirements('typed-text','spoken',['guard'],[24,48,60],character_mode='native-reuse')
if __name__=='__main__':unittest.main(verbosity=2)
