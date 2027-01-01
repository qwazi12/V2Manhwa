"""Numeric/metadata controls; no drawing, image decode or observer invocation."""
import copy,sys,unittest
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT),str(ROOT/'studio'),str(ROOT/'character'),str(ROOT/'regress')]
from assets import articulation_pipeline as A,rig_successors as R,pack as P
from character import parts as PT
from f_rig_successors import Tests as RigFixture
class Tests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        S,K,sp,kp=RigFixture().args();O=R.work_orders(S,K,sp,kp);M=dict(actor=S['character'],sheet=sp,skeleton=kp,state='coat',entries=[]);C={};n=0
        for part,g in K['parts'].items():
            for v in ('front','side','back','threequarter'):
                n+=1;id='component-'+str(n);h='%064x'%n;e=dict(job=id,role='component-body:'+part+':'+v,view=v,side=P.side_of(part),art=dict(sha256=h),component=dict(geometry=g),anchor_xy=[4,4]);M['entries'].append(e);C[id]=dict(id=id,kind='component-materialized',sha256=h,version=1,fp='6'*64)
        for side in 'LR':
            for v in ('sole','profile'):
                n+=1;id='component-'+str(n);h='%064x'%n;e=dict(job=id,role='component-foot:'+side+':'+v,view=v,side=side,art=dict(sha256=h),component=dict(geometry=K['parts'][side+'foot']),anchor_xy=[4,4]);M['entries'].append(e);C[id]=dict(id=id,kind='component-materialized',sha256=h,version=1,fp='6'*64)
        pack=dict(actor=S['character'],active_state='coat',states=[dict(id='coat',hair={'status':'absent'})],props=[]);pins=dict(sheet=sp,skeleton=kp,orders={'id':'orders'},pack={'id':'pack'},multiview={'id':'multi'},link={'id':'link'});cls.args=(S,K,O,M,pack,pins,C)
    def test_job_groups(self):
        J=A.jobs(*self.args);self.assertEqual(len(J['items']),45);self.assertFalse(J['articulation_ready']);self.assertFalse(J['provider_authorized']);self.assertEqual(len({x['job'] for x in J['items']}),45)
        for p in J['items']:
            self.assertEqual({(x['side'],x['part']) for x in p['layers']},set(PT.BODY));self.assertEqual(len(p['layers']),len(PT.BODY));L=next(x for x in p['layers'] if x['side']=='L' and x['part']=='hand');self.assertTrue(any('Lindex' in x['role'] for x in L['source_components']));self.assertFalse(any('Rindex' in x['role'] for x in L['source_components']))
    def test_wrong_layer_group(self):
        J=A.jobs(*self.args);p=J['items'][0];rows=[dict(id='layer-'+str(n),kind=A.LAYER,draft=False,version=1,fp='4'*64,sha256='%064x'%(n+50),draws=dict(actor=x['actor'],side=x['side'],part=x['part'],item=x['job']),shot=None,frames=None) for n,x in enumerate(p['layers'])];self.assertEqual(len(A.layer_roster(p,rows)),len(PT.BODY))
        for mutate in (lambda a:a.pop(),lambda a:a[0]['draws'].update(side='R'),lambda a:a[0].update(kind='cel'),lambda a:a[0]['draws'].update(item=J['items'][1]['layers'][0]['job'])):
            a=copy.deepcopy(rows);mutate(a)
            with self.assertRaises(ValueError):A.layer_roster(p,a)
    def test_exact_evidence_metadata_refuses_wrong_clock_or_mask(self):
        from unittest.mock import patch
        from finish import production_cels as PC
        J=A.jobs(*self.args);q=J['items'][0];S,K=self.args[:2];root=Path('/tmp').resolve();rec={};docs={};up={}
        def record(i,k,doc=None,parents=(),draws=None,h=None):
            a=dict(id=i,kind=k,version=1,fp='8'*64,sha256=h or '%064x'%(len(rec)+100),draft=False,parents=[{'id':x} for x in parents],draws=draws,shot=None,frames=None);rec[i]=(root/(i+'.bin'),a);docs[i]=doc;up[i]=set(parents);return a
        ji=record('jobs',A.JOBS,J);record(J['roles']['sheet']['id'],'character-sheet',S);record(J['roles']['skeleton']['id'],'skeleton',K)
        rows=[]
        for n,l in enumerate(q['layers']):
            refs=[x['art']['id'] for x in l['source_components']];a=record('layer-'+str(n),A.LAYER,parents=['jobs',*refs],draws=dict(actor=l['actor'],side=l['side'],part=l['part'],item=l['job']));rows.append(a)
        from assets import articulation_observer as AO
        pp=record('picture',A.PICTURE,parents=['jobs',*[x['id'] for x in rows]]);mask=record('visible-mask',AO.VISIBLE,parents=['picture']);bound=dict(q['pose_binding'],layers=A.layer_roster(q,rows));amodal={};ams=[]
        for n,l in enumerate(q['layers']):
            x=record('amodal-'+str(n),AO.AMODAL,parents=['picture']);ams.append(x['id']);amodal['.'.join(l[k] for k in ('actor','side','part'))]=dict(path=x['id']+'.bin',sha256=x['sha256'])
        ev=dict(format='parts-2',bound_to=bound,projection=q['camera'],expected={'source':'plan+projection'},observed={'source':'observer','parts':[dict(id=next(iter(amodal)),visible={'path':'visible-mask.bin','sha256':mask['sha256']},amodal=None)]},amodal_witnesses=amodal,image={'path':'picture.bin','sha256':pp['sha256']},**q['clock']);ob=record('observer',A.OBS,dict(format=AO.OBS_RULE,job=q['job'],evidence=ev),parents=['picture','visible-mask',*ams]);selected=['jobs','picture','observer',*[x['id'] for x in rows],'visible-mask',*ams];d=dict(format=A.EV_RULES,job_set=PC.pin(ji),job=q['job'],picture=PC.pin(pp),layers=[PC.pin(rec[i][1]) for i in sorted(x['id'] for x in rows)],masks=[PC.pin(rec[i][1]) for i in sorted(['visible-mask',*ams])],observation=PC.pin(ob),evidence=ev)
        class M:
            def _upstream(self,i):return up[i]
        m=M();m.root=root
        with patch.object(A.DA,'_read',side_effect=lambda r,i:docs[i]),patch.object(A.DA,'approved_live',return_value=True),patch.object(A.PC,'approved'):
            self.assertEqual(A.evidence_scope(m,None,rec,selected,[],d)[1]['job'],q['job'])
            for mutate in (lambda e:e.update(frame=99),lambda e:e['observed']['parts'][0]['visible'].update(path='../wrong'),lambda e:e['bound_to'].update(camera='9'*64),lambda e:e['amodal_witnesses'].pop(next(iter(e['amodal_witnesses']))),lambda e:e['observed']['parts'][0].update(amodal={'path':'amodal-0.bin','sha256':'0'*64})):
                qd=copy.deepcopy(d);mutate(qd['evidence']);docs['observer']=dict(format=AO.OBS_RULE,job=q['job'],evidence=qd['evidence'])
                with self.assertRaises(ValueError):A.evidence_scope(m,None,rec,selected,[],qd)

    def test_missing_source_direction(self):
        a=copy.deepcopy(self.args);q=a[3]['entries'].pop();a[6].pop(q['job']);
        with self.assertRaises(ValueError):A.jobs(*a)
if __name__=='__main__':unittest.main()
