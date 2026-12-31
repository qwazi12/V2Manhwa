"""Data-only visual review contract; pixel readback is mocked, no media created."""
import copy, json, sys, tempfile, unittest
import numpy as np
from pathlib import Path
from unittest.mock import patch
R=Path(__file__).resolve().parents[1];sys.path[:0]=[str(R),str(R/'studio'),str(R/'finish')]
from finish import cel_visual_review as V
from finish import cel_on_record as C
from manifest import Manifest,reviewable
import gateset as GS,policy as P
def job(part='Lthumb1',side='L',state='visible',i=0):
    return dict(id='a'*63+'1',actor='fixture-actor',part=part,side=side,shot='shot-a',
                i=i,drawn_i=i,drawing='drawing-0',state=state,geometry={'p':[[5,8],[18,8]],'w':4,'z':[2,2]},canvas=[24,16],
                camera=[[1,0,0,0],[0,1,0,0],[0,0,1,1]],expected={'state':state,'inside':1.,'covered':0.,'depth':[2,2]},
                design={'sha256':'b'*64},part_art={'sha256':'c'*64},material='skin',
                source_views_sha256='d'*64,uses=[{'rate':'24','frame':0,'i':i,'shot':'shot-a'}],
                painter_model={'id':'model'},disposition='TRANSPARENT_ONLY' if state in ('absent','out') else 'PAINT_CANDIDATE')
def art(j):
    return dict(id='cel',kind='cel-candidate',version=1,fp='e'*64,sha256='f'*64,
                shot=j['shot'],frames=[j['i'],j['i']+1],
                draws={k:j[k] for k in ('actor','side','part')})
def meas(n=22):
    return dict(decoded_bgra_sha256='9'*64,visible_pixels=n,bbox=[1,1,3,3] if n else None)
class Tests(unittest.TestCase):
    def test_native_scope(self):
        for j in (job(),job('Rfoot','R',i=10)):
            s={'format':C.JOBS,'jobs':[j]};a=art(j)
            self.assertEqual(V.job_for(a,s),j)
            a['draws']['item']=j['id'];self.assertEqual(V.job_for(a,s),j)
    def test_wrong_scope(self):
        j=job();s={'format':C.JOBS,'jobs':[j]}
        for k in ('actor','side','part','item','shot','frames','duplicate'):
            a=art(j);q=copy.deepcopy(s)
            if k in ('actor','side','part'):a['draws'][k]='bad'
            elif k=='item':a['draws']['item']='bad'
            elif k=='shot':a['shot']='other'
            elif k=='frames':a['frames']=[0,2]
            else:q['jobs'].append(copy.deepcopy(j))
            with self.assertRaises(ValueError):V.job_for(a,q)
    def test_scope_per_part(self):
        j=job();a=art(j);s=V.unit_scope(j,a,meas())
        self.assertEqual(len(s),10);self.assertEqual(len({x['unit'] for x in s}),10)
        self.assertTrue(any(x['check']=='thumb-opposition' for x in s))
        for k in ('candidate','pixels','material','pose','rate'):
            jj=copy.deepcopy(j);aa=copy.deepcopy(a);mm=meas()
            if k=='candidate':aa['sha256']='1'*64
            elif k=='pixels':mm['decoded_bgra_sha256']='2'*64
            elif k=='material':jj['material']='other'
            elif k=='pose':jj['geometry']['p'][0]=[5,4]
            else:jj['uses'][0]['rate']='60'
            self.assertTrue({x['scope_sha256'] for x in s}.isdisjoint({x['scope_sha256'] for x in V.unit_scope(jj,aa,mm)}),k)
        for part,clause in [('Rfoot','foot-contact-and-attachment'),('head','face-expression-and-head-neck-attachment')]:
            jj=job(part,'R' if part=='Rfoot' else 'C')
            self.assertIn(clause,[x['check'] for x in V.unit_scope(jj,art(jj),meas())])
    def test_missing_or_unexpected_paint(self):
        j=job()
        with self.assertRaises(ValueError):V.unit_scope(j,art(j),meas(0))
        j=job(state='out')
        with self.assertRaises(ValueError):V.unit_scope(j,art(j),meas())
        self.assertEqual(V.unit_scope(j,art(j),meas(0)),[])
    def test_actual_registry_with_mocked_pixels(self):
        j=job()
        with tempfile.TemporaryDirectory() as tmp:
            d=Path(tmp);M=Manifest(d/'manifest.json',project='typed cel data control')
            (d/'model.json').write_text('{}');M.register('model','data','model.json')
            j['painter_model']=C.pin(M.d['artifacts']['model'])
            S={'format':C.JOBS,'jobs':[j]}
            (d/'jobs.json').write_text(json.dumps(S));M.register('jobs','cel-job-set','jobs.json',parents=['model'],draft=True)
            # Not an image/PNG: decode is explicitly mocked and no media created.
            (d/'candidate.txt').write_text('metadata sentinel; no raster')
            M.register('cel','cel-candidate','candidate.txt',parents=['jobs','model'],
                       draft=True,shot=j['shot'],frames=[0,1],draws={'actor':j['actor'],'side':j['side'],'part':j['part'],'item':j['id']})
            c=GS.Ctx(d,{},d/'candidate.txt',m=M,id='cel')
            alpha=np.zeros((16,24),dtype=np.uint8);alpha[7:10,5:19]=255
            with patch.object(C,'make_jobs',return_value=S),patch.object(C,'measure_cel',return_value=meas()),patch.object(V,'alpha_current',return_value=alpha):
                F=V.candidate(c)
                self.assertEqual(F[0]['verdict'],'PASS',F)
                self.assertGreater(len(F),11)
                self.assertTrue(all(reviewable(x) for x in F[1:]))
                self.assertTrue(any(x['rule']=='CELV-04' for x in F))
            with patch.object(C,'make_jobs',return_value=S),patch.object(C,'measure_cel',side_effect=ValueError('decoded raster unavailable')):
                self.assertEqual(V.candidate(c)[0]['verdict'],'FAIL')
            with patch.object(C,'make_jobs',return_value=S),patch.object(C,'measure_cel',return_value=meas()):
                (d/'candidate.txt').write_text('changed')
                self.assertEqual(V.candidate(c)[0]['verdict'],'FAIL')
    def test_join_wrapper_current_registered_sources(self):
        import runpy
        T=runpy.run_path(str(R/'regress'/'cel_join_qc.py'))
        J,raws,rig,_=T['fixture'](0);who=next(iter(rig))
        with tempfile.TemporaryDirectory() as tmp:
            d=Path(tmp);M=Manifest(d/'manifest.json',project='join metadata control')
            def add(i,kind,raw,parents=()):
                path=d/(i+'.json');path.write_bytes(raw)
                M.register(i,kind,path.name,parents=list(parents),draft=True)
                return C.pin(M.d['artifacts'][i])
            for key,kind,raw in zip(('motion','camera','plan'),('motion','camera','picture-plan'),raws):
                J['inputs'][key]=add(key,kind,raw)
            add('rig','skeleton',rig[who]);J['packs'][who]=add('pack','asset-pack',b'{}',['rig'])
            for j in J['jobs']:j['design']=J['packs'][who]
            add('jobs','cel-job-set',C.canonical(J),['motion','camera','plan','pack'])
            rows=[];alphas={}
            for n,j in enumerate(J['jobs']):
                ref=add('cel'+str(n),'cel-candidate',b'metadata only',['jobs'])
                rows.append(dict(job=j['id'],cel=ref,measurements=meas()))
                alphas[j['id']]=T['arr'](j)
            add('returns','cel-return-set',b'{}',['jobs']+[r['cel']['id'] for r in rows])
            c=GS.Ctx(d,{},d/'returns.json',m=M,id='returns')
            with patch.object(V,'alpha_current',side_effect=lambda _,j,m:alphas[j['id']]):
                F=V.joins_from_current(c,rows)
            self.assertTrue(any(f['rule']=='CELV-05' and f['verdict']=='NEEDS REVIEW' and reviewable(f) for f in F),F)
            self.assertTrue(any(f['rule']=='CELV-06' and f['verdict']=='PASS' for f in F),F)
            p=d/'motion.json';p.write_bytes(p.read_bytes()+b' ')
            with patch.object(V,'alpha_current',side_effect=lambda _,j,m:alphas[j['id']]):
                with self.assertRaises(ValueError):V.joins_from_current(c,rows)
    def test_return_set_missing_unwaivable(self):
        with tempfile.TemporaryDirectory() as tmp:
            d=Path(tmp);M=Manifest(d/'manifest.json',project='return metadata');(d/'ret.json').write_text('{}')
            M.register('ret','cel-return-set','ret.json',draft=True)
            c=GS.Ctx(d,{},d/'ret.json',m=M,id='ret')
            with patch.object(C,'inspect_returns',return_value=([],['one','two'])):
                F=V.return_set(c)
                self.assertEqual(len(F),2);self.assertTrue(all(x['verdict']=='NEEDS REVIEW' and not reviewable(x) for x in F))
if __name__=='__main__':unittest.main(verbosity=2)
