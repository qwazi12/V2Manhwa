"""Two independent source fixture work orders; inert metadata only."""
import copy,sys,unittest
from pathlib import Path
from types import SimpleNamespace as NS
from unittest.mock import patch
ROOT=Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT),str(ROOT/'studio'),str(ROOT/'regress')]
from assets import performance_reference_assets as A,scene_performance_work as P
from regress.scene_performance_work import control
from regress.scene_intrinsic_binding import pin
from motion import worker as W
class Tests(unittest.TestCase):
    def test_two_source_groups(self):
        for case in [('Nia','Oren','greenhouse','workshop','Hello','EH','tall'),('Ivo','Sol','library','station','Stop','S','small')]:
            d=control(case,'diegetic_dialogue');w=P.prepare(*d);wp=pin('work',P.KIND);assets={}
            for a in w['actors']:
                j=a['actor'];pk=d[-1][j['source_entity']]['pack'];pk['body']=[dict(actor=pk['actor'],part='head',side='C',geometry=j['head_geometry'],material='head')];pk['materials']={'head':dict(palette_key='head',rgb_by_light={'neutral':[20,30,40]})}
                refs={}
                for r in [*pk['source_views']['turnarounds'].values(),*pk['source_views']['expressions'].values()]:
                    refs[r['id']]=dict(source=dict(r,size=[128,128]),artifact=pin('ref-'+W.sha(r['id'].encode())[:16],'design-view-materialized',r['sha256']))
                assets[j['base_pack']['id']]=dict(pin=j['base_pack'],pack=pk,references=refs)
            rows=A.group([(wp,w)],assets,w['source_event']);req=dict(format=A.REQUEST+'-1',rows=rows,model=dict(provider='fixture',model='fixture'),source_event=w['source_event']);rp=pin('request',A.REQUEST)
            face=next(x for x in rows if x['appearance']['role']=='expression:smile');mouth=[x for x in rows if x['appearance']['role'].startswith('mouth:')]
            self.assertEqual(len(mouth),3);self.assertFalse(face['appearance']['existing_reference'])
            packet=A.request_packet(req,rp,[face['appearance_sha256']],[128,128]);facejobs=A.dispatch_recipe(req,rp,packet,[]);j=facejobs['jobs'][0]
            self.assertEqual(j['role'],'expression:smile');self.assertTrue(j['performance_reference']);self.assertFalse(facejobs['provider_authorized'])
            raw=pin('actual-raw-fixture',A.DD.RAW_KIND);measurement=dict(decoded_pixel_sha256='9'*64,channels=4)
            p=dict(job=j['id'],appearance_sha256=j['work_job'],raw=raw,decoded_pixel_sha256='9'*64,source_roles=j['component']['source_roles'],source_material=j['component']['appearance']['source_material'],identity_observed='Inert fixture; independent measurement shape only.',role_observed='Inert fixture; expression declared for shape tests.',palette_observed='Inert fixture; no actual source palette measured.',landmarks={'left_eye':[10,10],'right_eye':[30,10],'mouth_center':[20,25]},mouth_plane=None)
            self.assertEqual(A.review_shape(j,raw,measurement,p),p)
            jp=pin('candidate-jobs',A.DD.JOB_KIND);cp=pin('candidate-pack',A.DR.PACK_KIND);candidate=dict(format=A.DR.PACK_FORMAT,job_set=jp,items=[dict(job=j['id'],role=j['role'],subject=j['subject'],state=j['state'],raw=raw,measurement=dict(measurement,sha256=raw['sha256'],canvas=j['canvas']))],art_approved=False,production_release=False)
            actual=A.intake_evidence(facejobs,candidate,jp,cp);self.assertEqual(actual[0]['scope']['rows'][0]['raw'],raw)
            bad=copy.deepcopy(candidate);bad['items'][0]['role']='expression:foreign'
            with self.assertRaises(ValueError):A.intake_evidence(facejobs,bad,jp,cp)
            obs=dict(format=A.OBS+'-1',raw=raw,appearance=face['appearance'],appearance_sha256=face['appearance_sha256'],measurement=p,canvas=[128,128],reviewer_event='inert-structural-review',art_approved=False,production_release=False)
            ap=A.approval_record(obs,pin('obs',A.OBS),raw,owner_event='inert-structural-owner');self.assertFalse(ap['base_asset_replacement'])
            # Numeric structure only: deliberately distinct work instance for
            # an unchanged role, not an actual registered source/approval.
            later=copy.deepcopy(w);later['scene']='later-synthetic-same-appearance';mapping={}
            for a in later['actors']:
                a['actor']['scene_scope']['scene']=later['scene']
                for q in a['jobs']:
                    q['scene_scope']['scene']=later['scene'];old=q.pop('job');q['needs']=[mapping[x] for x in q['needs']];q['job']=A.digest(q);mapping[old]=q['job']
            joined=A.group([(wp,w),(pin('later',P.KIND),later)],assets,w['source_event']);same=next(x for x in joined if x['appearance_sha256']==face['appearance_sha256']);self.assertEqual(len(same['uses']),2);self.assertEqual(A.reuse(ap,same)['current_uses'],same['uses'])
            # Re-seal later same-identity jobs with valid bytes belonging to
            # the wrong directional or expression role; original implementation
            # only compared job-declared IDs against supplied selected refs.
            for fault in ('wrong-view','wrong-expression','wrong-actor-row','wrong-state','wrong-existing-reference'):
                z=copy.deepcopy(later);actor=next(a for a in z['actors'] if any(q['role'].startswith('mouth:') for q in a['jobs']));pk=assets[actor['actor']['base_pack']['id']]['pack'];sv=pk['source_views']
                if fault=='wrong-view':
                    q=next(q for q in actor['jobs'] if q['role'].startswith('mouth:') and q['view']=='front')
                    q['references'][0]=P.role_ref(sv['turnarounds']['side'],'design')
                elif fault=='wrong-expression':
                    q=next(q for q in actor['jobs'] if q['role']=='expression:neutral')
                    q['references']=[P.role_ref(sv['expressions']['eyes-open'],'design')];q['existing_reference']=q['references'][0]
                elif fault=='wrong-actor-row':
                    q=next(q for q in actor['jobs'] if q['role'].startswith('mouth:'));other=next(a for a in z['actors'] if a is not actor);actor['jobs'].remove(q);other['jobs'].append(q)
                elif fault=='wrong-state':
                    q=next(q for q in actor['jobs'] if q['role'].startswith('mouth:'));q['state']='other-current-wardrobe'
                else:
                    q=next(q for q in actor['jobs'] if q['role']=='expression:smile');q['existing_reference']=P.role_ref(sv['expressions']['neutral'],'design');q['disposition']='REUSE_APPROVED_BASE_EXPRESSION_REFERENCE_ONLY'
                old=q.pop('job');q['job']=A.digest(q)
                for a in z['actors']:
                    for t in a['jobs']:
                        if old in t['needs']:
                            t['needs']=[q['job'] if n==old else n for n in t['needs']];t.pop('job');t['job']=A.digest(t)
                with self.subTest(fault=fault):
                    self.assertRaises(ValueError,A.group,[(pin('later',P.KIND),z)],assets,w['source_event'])
            bad=copy.deepcopy(same);bad['appearance']['state']='foreign'
            with self.assertRaises(ValueError):A.reuse(ap,bad)
            for row in mouth:
                mouth_rp=pin('mouth-request',A.REQUEST);mp=A.request_packet(req,mouth_rp,[row['appearance_sha256']],[128,128]);ref=next(x for x in rows if x['reuse_role']==row['appearance']['face_reuse_role'])
                if ref['appearance']['existing_reference'] is None:
                    with self.assertRaises((ValueError,A.PC.Hold)):A.dispatch_recipe(req,mouth_rp,mp,[])
                    approved=[dict(ap,pin=pin('approved',A.APPROVED))]
                else:approved=[]
                jobs=A.dispatch_recipe(req,mouth_rp,mp,approved);self.assertEqual(jobs['jobs'][0]['role'],row['appearance']['role']);self.assertFalse(jobs['art_approved'])
            for fault in ('actor','material','job','source'):
                b=copy.deepcopy(assets);v=b[face['appearance']['base_pack']['id']]
                if fault=='actor':v['pack']['actor']='foreign'
                elif fault=='material':v['pack']['materials']['head']['rgb_by_light'].pop('neutral')
                elif fault=='source':next(iter(v['references'].values()))['artifact']['sha256']='f'*64
                z=copy.deepcopy(w)
                if fault=='job':next(q for x in z['actors'] for q in x['jobs'] if q['job']==face['uses'][0]['job'])['expression']='foreign'
                with self.subTest(fault=fault):self.assertRaises(ValueError,A.group,[(wp,z)],b,w['source_event'])
            for key in ('job','appearance_sha256','decoded_pixel_sha256','source_roles','source_material','landmarks'):
                q=copy.deepcopy(p);q[key]='foreign'
                with self.assertRaises((ValueError,TypeError)):A.review_shape(j,raw,measurement,q)
    def test_actual_route_and_optional_intent_never_bypasses(self):
        from studio import run as RUN,department_graph as DG,studio_app as APP,policy as POL,gateset as GS,lineage as LN
        self.assertEqual(tuple(RUN.PERFORMANCE_REFERENCE_MODES),A.MODES)
        self.assertEqual(POL.POLICY['gates'][A.REQUEST],{'reference-request':A.RULES})
        self.assertEqual(POL.POLICY['human'][A.INTENT_GATE],'owner')
        self.assertEqual(POL.POLICY['gates'][A.OBS][A.OWNER_GATE],A.OWNER_RULE)
        by={A.REQUEST:[P.KIND,*A.TOOL],A.JOBS:[A.REQUEST,'design-view-materialized'],A.OBS:[A.DD.JOB_KIND,A.DR.PACK_KIND,A.DD.RAW_KIND],A.APPROVED:[A.OBS],A.REUSE:[A.REQUEST,A.APPROVED]}
        gates={A.REQUEST:'reference-request',A.OBS:'reference-observation',A.APPROVED:'approved-reference',A.REUSE:'reference-reuse'}
        for mode,kinds in by.items():
            for name in ('one','two'):
                params=dict(output_id=name+'-'+mode,**({} if mode in (A.REQUEST,A.JOBS) else {'job':'a'*64}));worker,dept,outs=DG.declaration(mode,'stage',params);o=outs[0];ids=['input-'+str(n) for n in range(len(kinds))]
                st=dict(id='stage',run=['{py}',worker,mode],inputs=ids,makes=outs)
                self.assertEqual(RUN.coordinator_mode(st),mode);self.assertEqual(RUN.coordinator_execution(mode),'in-process-metadata')
                self.assertTrue(RUN.media_stage(st));self.assertIn(mode,RUN.PRIVATE_GATE_READ_MODES);self.assertIn(mode,RUN.CODE_GUARD_MODES)
                self.assertEqual(A.MA.roster({'stages':[st]},['stage'],RUN.coordinator_mode,RUN.MEDIA_MODES)[0]['mode'],mode)
                if mode in gates:
                    fn,code=GS.routed(mode,gates[mode]);self.assertIs(fn,A.gate);self.assertIn(A.WORKER,code);self.assertTrue(all((ROOT/f).is_file() for f in code))
                else:self.assertEqual(o['kind'],A.DD.JOB_KIND);self.assertIn(A.WORKER,GS.routed(A.DD.JOB_KIND,A.DD.GATE)[1])
                with patch.object(A.CW,'selected_tree',side_effect=AssertionError('unexpected private data read')) as read:
                    with self.assertRaisesRegex(ValueError,'code-only'):RUN.coordinator_call(mode,None,{'stages':[st]},ids,[],None,declared=o)
                    with self.assertRaises(ValueError):RUN.coordinator_call(mode,None,{'stages':[st]},ids,[],None,declared=o,approved_media=True)
                    with self.assertRaisesRegex(ValueError,'actual performance reference'):APP.verify_data_graph({'stages':[st]})
                    read.assert_not_called()
                rows=[pin(i,k) for i,k in zip(ids,kinds)];fs={o['path']:dict(sha256='b'*64,bytes=20)};proof=dict(format=A.RULES,mode=mode,output=dict(o,sha256='b'*64),selected=rows,guards=[],provider_authorized=False,production_release=False)
                self.assertTrue(LN.performance_reference_matches(st,proof,fs,rows,[]))
                q=copy.deepcopy(proof);q['provider_authorized']=True;self.assertFalse(LN.performance_reference_matches(st,q,fs,rows,[]))
                q=copy.deepcopy(proof);q['selected'][0]['sha256']='e'*64;self.assertFalse(LN.performance_reference_matches(st,q,fs,rows,[]))
                if mode==A.JOBS:
                    q=copy.deepcopy(proof);old=pin('prior-jobset',A.DD.JOB_KIND);q['guards']=[old];b=dict(st,guard_inputs=['prior-jobset']);self.assertEqual(RUN.coordinator_mode(b),mode);self.assertTrue(LN.performance_reference_matches(b,q,fs,rows,[old]));self.assertFalse(LN.performance_reference_matches(st,q,fs,rows,[old]))
                    q['guards'][0]['kind']='data';self.assertFalse(LN.performance_reference_matches(b,q,fs,rows,q['guards']))
                else:
                    with self.assertRaises(ValueError):RUN.coordinator_mode(dict(st,guard_inputs=['foreign']))
        # The policy no longer demands a paint-intent for a reusable source
        # request. The real JOBS and OWNER gates still independently require
        # the exact current source owner's actual signature. Mock only the
        # unrelated upstream technical witnesses/private-read scope.
        rows={i:(Path('/tmp')/i,dict(pin(i,k),draft=False)) for i,k in [('req',A.REQUEST),('ref','design-view-materialized'),('obs',A.OBS)]}
        m=NS(d={'source':{'event':'source-event'},'artifacts':{i:a for i,(_,a) in rows.items()}},verdict=lambda *args:None)
        with patch.object(A.MA,'active'),patch.object(A.PC,'approved'),patch.object(A.DA,'approved_live',return_value=True),patch.object(A,'read',side_effect=lambda r,i:dict(source_event='source-event') if i=='req' else dict(job='a'*64,appearance=dict(source_event='source-event'))),patch.object(A,'dispatch_recipe') as issue,patch.object(A,'approval_record') as approve:
            with self.assertRaisesRegex(ValueError,'missing current independent owner'):A.dispatch(m,None,rows,['req','ref'],[])
            with self.assertRaisesRegex(ValueError,'missing current independent owner'):A.approve(m,None,rows,['obs'],[],'a'*64)
            issue.assert_not_called();approve.assert_not_called()
        r={i:(Path('/tmp')/i,dict(pin(i,k),draft=False)) for i,k in [('jobs',A.DD.JOB_KIND),('pack',A.DR.PACK_KIND),('raw',A.DD.RAW_KIND),('sheet','character-sheet')]}
        m2=NS(verdict=lambda *args:None)
        obs=dict(job_set=pin('jobs',A.DD.JOB_KIND),candidate_pack=pin('pack',A.DR.PACK_KIND),raw=pin('raw',A.DD.RAW_KIND),appearance={'sheet':pin('sheet','character-sheet')})
        with patch.object(A,'read',return_value={}):
            with self.assertRaisesRegex(ValueError,'missing current independent reviewer'):A.verify_review_current(m2,r,obs)
        # The common DD gate's own actual entry path must reject an absent
        # signed supplemental mode before even attempting closure hash reads.
        o=A.declaration(A.JOBS,'jobset');st=dict(id='stage',run=['{py}',A.WORKER,A.JOBS],inputs=['request','ref'],makes=[o]);m3=NS(path=Path('/tmp/inert-manifest'),project='p',trust=Path('/tmp/inert-trust'),d={'artifacts':{'jobset':dict(kind=A.DD.JOB_KIND,id='jobset',draft=False,path=o['path'],parents=[{'id':'request'}]),'request':dict(kind=A.REQUEST)}})
        with patch.object(A.DD,'Manifest',return_value=m3),patch.object(A.PC,'exact',side_effect=AssertionError('private closure read before authorization')) as read:
            with self.assertRaises(ValueError):A.DD.make(NS(m=m3,id='jobset',project={'stages':[st]}))
            read.assert_not_called()
    def test_no_private_scope(self):
        for mode in (A.REQUEST,A.OBS,A.APPROVED,A.REUSE):
            with patch.object(A.MA,'active',side_effect=A.MA.Refused('no current owner scope')),patch.object(A.PC,'exact') as read,patch.object(A.TREE,'selected_tree') as tree:
                c=NS(m=NS(d={'artifacts':{'x':dict(kind=mode,draft=False,version=1,sha256='a'*64,fp='b'*64)}}),id='x');self.assertEqual(A.gate(c)[0]['verdict'],'NEEDS REVIEW')
                with self.assertRaises(ValueError):A.stage(None,None,None,[],[],None,{},mode=mode,approved_media=True)
                read.assert_not_called();tree.assert_not_called()
        m=NS(d={'artifacts':{'r':dict(kind=A.REQUEST)}})
        with patch.object(A.CW,'selected_tree') as read:
            with self.assertRaises(ValueError):A.DD.stage_jobs(m,None,None,['r'],output=None,declared={},code_only=False)
            read.assert_not_called()
if __name__=='__main__':unittest.main(verbosity=2)
