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
            obs=dict(format=A.OBS+'-1',raw=raw,appearance=face['appearance'],appearance_sha256=face['appearance_sha256'],measurement=p,canvas=[128,128],reviewer_event='inert-structural-review',art_approved=False,production_release=False)
            ap=A.approval_record(obs,pin('obs',A.OBS),raw,owner_event='inert-structural-owner');self.assertFalse(ap['base_asset_replacement'])
            # Numeric structure only: deliberately distinct work instance for
            # an unchanged role, not an actual registered source/approval.
            later=copy.deepcopy(w);later['scene']='later-synthetic-same-appearance';mapping={}
            for a in later['actors']:
                for q in a['jobs']:
                    q['scene_scope']['scene']=later['scene'];old=q.pop('job');q['needs']=[mapping[x] for x in q['needs']];q['job']=A.digest(q);mapping[old]=q['job']
            joined=A.group([(wp,w),(pin('later',P.KIND),later)],assets,w['source_event']);same=next(x for x in joined if x['appearance_sha256']==face['appearance_sha256']);self.assertEqual(len(same['uses']),2);self.assertEqual(A.reuse(ap,same)['current_uses'],same['uses'])
            bad=copy.deepcopy(same);bad['appearance']['state']='foreign'
            with self.assertRaises(ValueError):A.reuse(ap,bad)
            for row in mouth:
                mp=A.request_packet(req,rp,[row['appearance_sha256']],[128,128]);ref=next(x for x in rows if x['reuse_role']==row['appearance']['face_reuse_role'])
                if ref['appearance']['existing_reference'] is None:
                    with self.assertRaises((ValueError,A.PC.Hold)):A.dispatch_recipe(req,rp,mp,[])
                    approved=[dict(ap,pin=pin('approved',A.APPROVED))]
                else:approved=[]
                jobs=A.dispatch_recipe(req,rp,mp,approved);self.assertEqual(jobs['jobs'][0]['role'],row['appearance']['role']);self.assertFalse(jobs['art_approved'])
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
