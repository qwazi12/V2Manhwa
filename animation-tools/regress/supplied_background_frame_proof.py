"""Metadata shape controls only; inert records, no actual observation or PASS."""
import tempfile,copy,unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch
from world import supplied_background_frame_proof as A
from regress import supplied_background_adoption as F
class Tests(unittest.TestCase):
    def fixture(self,root,k):
        m,put,_,_=F.Tests().fixture(root,k)
        work=A.W.exact_json(m.file('work').read_bytes(),'native work')
        jobs=[j for j in work['jobs'] if j['scope']['role']=='background'];rates=work['rates'];size=jobs[0]['scope']['canvas']
        q=dict(id='request',inputs={},size=size,layers=['bg','actor'],rates={r:dict(fps=[int(r),1],frames_n=0,frames=[]) for r in rates})
        for j in jobs:
            for u in j['uses']:q['rates'][u['rate']]['frames'].append(dict(n=u['frame'],i=u['i'],shot=u['shot']))
        for v in q['rates'].values():v['frames'].sort(key=lambda x:x['n']);v['frames_n']=len(v['frames'])
        qr=put('rq','renderrequest',q,['work'])
        # Inert target source/observation records with structural pins only.
        # There are deliberately no actual pixels, signatures, source rights,
        # renderer, or observer machine witnesses.
        rows=[];obsframes=[];plates=[];pkgrows=[];ledger=dict(request=q['id'],inputs=q['inputs'],rates={r:[] for r in rates})
        for j in jobs:
            op=put('observed-'+j['id'][:8],A.SBA.OBS,{'inert':True},['work'])
            for tick in sorted({(u['shot'],u['i']) for u in j['uses']}):
                shot,i=tick;us=[u for u in j['uses'] if (u['shot'],u['i'])==tick]
                p=put('plate-'+str(i),'plate',{'not':'actual plate'},[op['id'],'work'])
                bg=A.BG.pin(m.d['artifacts'][p['id']]);sha=A.W.sha(j['id'].encode())
                plates.append(dict(id=p['id'],asset=bg,approval={'format':A.SBA.PLATE_OWNER if k==0 else A.SBP.PLATE_OWNER},guide_shot=shot,guide_i=i))
                pkgrows.append(dict(asset=p,rgba_sha256=sha))
                rows.append(dict(shot=shot,i=i,plate=p,observation=op,job=j['id'],uses=us))
                for u in us:obsframes.append(dict(use=u,plate=p,observation=op,known=size[0]*size[1],unknown=0,rgba_sha256=sha))
        cat=dict(plates=plates);cr=put('cat','background-plate-catalog',cat,[p['id'] for p in plates])
        plan=dict(format=A.NBC.PLAN+'-1',inputs={'background-plate-catalog':cr},rows=rows,rates=rates);pr=put('plan','background-requests',plan,['cat'])
        obs=dict(format=A.NBC.OBS+'-2',plan=pr,inputs=plan['inputs'],rates=rates,frames=obsframes,authority='EXACT_BACKGROUND_SOURCE_ART_PIXELS_ONLY_NOT_FINAL_COMPOSITE',production_release=False)
        pkg=dict(inputs={'renderrequest':qr,'background-plate-catalog':cr},observations=pkgrows);pk=put('pkg',A.ER.KIND,pkg,['rq','cat'])
        noc={}
        for f in obsframes:
            u=f['use'];i=u['i'];rate=u['rate'];n=u['frame'];id=rate+'-'+str(n)
            b=put('bg-'+id,'bloodshot-raster',{'inert':True},['rq',f['plate']['id'],'cat'])
            actor=put('actor-'+id,'bloodshot-raster',{'inert':True},['rq'])
            ev=put('env-'+id,A.EV.KIND,{'inert':True},['rq','pkg'])
            nd=dict(format=A.N.FORMAT,request=qr,package=pk,rate=rate,shot=u['shot'],i=i,authority='INDEPENDENT_OCCLUSION_MEASUREMENT_ONLY',environment_observation=ev,actors=[dict(layer='actor',raster=actor)])
            # Record scoped inert NOC metadata only.
            p=root/('noc-'+id+'.json');p.write_bytes(A.W.canon(nd));m.register('noc-'+id,A.N.KIND,p.name,parents=['rq','pkg',ev['id'],actor['id']],shot=u['shot'],frames=[i,i]);noc['noc-'+id]=nd
            ledger['rates'][rate].append(dict(n=n,i=i,shot=u['shot'],layers=[dict(id='bg',raster={k:b[k] for k in ('id','sha256')}),dict(id='actor',raster={k:actor[k] for k in ('id','sha256')})]))
        for rows in ledger['rates'].values():rows.sort(key=lambda x:x['n'])
        return m,q,qr,plan,pr,obs,cat,cr,pkg,pk,ledger,noc
    def test_two_exact_rosters_and_stale_missing_source(self):
        for k in (0,1):
            with self.subTest(scene=k),tempfile.TemporaryDirectory() as t:
                m,q,qr,p,pr,o,c,cr,pkg,pk,l,noc=self.fixture(Path(t),k);args=[q,qr,p,pr,o,c,cr,pkg,l,m.d['artifacts'],'bg']
                with patch.object(Path,'read_bytes',side_effect=AssertionError('metadata-only no media access')):
                    rows=A.source_rows(*args);self.assertEqual(set(rows),set(A.exact_frames(q)))
                    self.assertEqual(set(A.noc_rows(rows,qr,pk,m.d['artifacts'],noc,['actor'])),set(rows))
                    for i,key in ((4,'frames'),(5,'plates'),(7,'observations')):
                        bad=copy.deepcopy(args);bad[i][key].pop()
                        with self.assertRaises(ValueError):A.source_rows(*bad)
                    bad=copy.deepcopy(args);bad[5]['plates'][0]['guide_i']=999
                    with self.assertRaises(ValueError):A.source_rows(*bad)
                    bad=copy.deepcopy(args);rate=next(iter(q['rates']));bad[8]['rates'][rate][0]['layers'].reverse()
                    with self.assertRaises(ValueError):A.source_rows(*bad)
                    badnoc=copy.deepcopy(noc);badnoc.pop(next(iter(badnoc)))
                    with self.assertRaises(ValueError):A.noc_rows(rows,qr,pk,m.d['artifacts'],badnoc,['actor'])
                    badnoc=copy.deepcopy(noc);next(iter(badnoc.values()))['actors']=[]
                    with self.assertRaises(ValueError):A.noc_rows(rows,qr,pk,m.d['artifacts'],badnoc,['actor'])
    def test_refuses_before_access(self):
        from studio import run as RUN,department_graph as DG,studio_app as APP,policy as PL,gateset as GS,registry as REG,lineage as LIN
        for mode in (A.BS,A.OPT):
            worker,dep,outs=DG.declaration(A.KIND,'stage',{'output_id':'out'});st=dict(id='stage',run=['{py}',worker,A.KIND],inputs=[str(i) for i in range(len(A.BASE)+len(mode)+1)],makes=outs)
            self.assertEqual(RUN.coordinator_mode(st),A.KIND);self.assertTrue(RUN.media_stage(st));self.assertIn(A.KIND,RUN.PRIVATE_GATE_READ_MODES);self.assertTrue(A.roles(A.BASE+mode+[A.N.KIND]))
            with self.assertRaises(APP.Held):APP.verify_data_graph({'stages':[st]})
            with self.assertRaises(ValueError):A.roles(A.BASE+mode)
            with patch.object(Path,'read_bytes',side_effect=AssertionError('before source access')),patch.object(A.PC,'exact',side_effect=AssertionError('before source closure')):
                with self.assertRaises(ValueError):RUN.coordinator_call(A.KIND,None,{},st['inputs'],[],None,declared=outs[0])
                with self.assertRaises(ValueError):A.stage(None,None,{},st['inputs'],[],None,outs[0],approved_media=True)
            self.assertFalse(LIN.supplied_frame_proof_matches(st,{}, {},[],[]))
            with tempfile.TemporaryDirectory() as tmp:
                m,put,*_=F.Tests().fixture(Path(tmp),0);put('out',A.KIND,{'not':'actual proof'},['work'])
                c=SimpleNamespace(m=m,id='out',file=m.file('out'),project={'stages':[st]},root=Path.cwd())
                with patch.object(Path,'read_bytes',side_effect=AssertionError('no source access')),patch.object(A.PC,'exact',side_effect=AssertionError('no actual closure')):
                    self.assertEqual(GS.ROUTES[A.KIND][A.KIND][0](c)[0]['verdict'],'NEEDS REVIEW')
        self.assertEqual(PL.POLICY['gates']['background-projection-preflight']['actual-raster'],'not-built')
        self.assertFalse(REG.checker_problem(A.REGISTRY[0]))
if __name__=='__main__':unittest.main()
