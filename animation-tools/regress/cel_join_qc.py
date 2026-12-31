"""Independent numeric native join controls; no raster files generated."""
import copy,sys,tempfile,unittest
from pathlib import Path
import numpy as np
R=Path(__file__).resolve().parents[1];sys.path[:0]=[str(R),str(R/'regress')]
from finish import cel_join_qc as Q
def fixture(which):
    a='guard' if which==0 else 'clerk'
    if which==0:
        # Real canonical shoe/foot pattern: ankle is the part frame, heel
        # and ball are its capsule endpoints, not ankle.
        J=[('Lknee',None,[0,-1.5,0]),('Lankle','Lknee',[0,1.5,0]),('Lheel','Lankle',[-.28,.08,0]),('Lball','Lankle',[.5,.08,0])]
        parts={'Lshin':dict(frame='Lknee',a=[0,0,0],b=[0,1.5,0],radius=.3),
               'Lfoot':dict(frame='Lankle',a=[-.28,.08,0],b=[.5,.08,0],radius=.28)}
        important='Lankle'
    elif which==1:
        J=[('neck',None,[0,0,0]),('head','neck',[.0,1.0,0]),('head_top','head',[.0,.9,0])]
        parts={'neck':dict(frame='neck',a=[0,0,0],b=[0,1.,0],radius=.22),
               'head':dict(frame='head',a=[0,0,0],b=[0,.9,0],radius=.35)}
        important='head'
    else:
        J=[('Lelbow',None,[-1.5,0,0]),('Lwrist','Lelbow',[1.5,0,0]),('Lhand','Lwrist',[1.,0,0])]
        parts={'Lforearm':dict(frame='Lelbow',a=[0,0,0],b=[1.5,0,0],radius=.26),
               'Lhand':dict(frame='Lwrist',a=[0,0,0],b=[1.,0,0],radius=.27)}
        important='Lwrist'
    skel=dict(format='skeleton-1',character=a,joints=[dict(name=n,parent=p,offset=o) for n,p,o in J],parts=parts)
    r=Q.canon(skel);rest={}
    for n,p,o in J:rest[n]=np.array(o)+(rest[p] if p else [0,0,0])
    joints={n:(v+[0.,0.,4.]).tolist() for n,v in rest.items()}
    M=dict(format='motion-3',hz=[240,1],samples_n=2,samples=[dict(i=i,actors={a:dict(joints=joints)}) for i in range(2)],skeletons={a:{'sha256':Q.sha(r)}})
    mat=[[100.,0.,90.,0.],[0.,100.,80.,0.],[0.,0.,1.,0.]]
    C=dict(format='camera-1',samples={'s':[dict(i=0,matrix=mat)]})
    lp=Q.LP.parts_of(a,skel)
    expected=[dict(id=p['id'],actor=a,name=p['name'],side=p['side'],layer=p['id'],state='visible',drawn_i=0,depth=[4.,4.],inside=1.,covered=0.,occluded_by=[],order=i) for i,p in enumerate(lp)]
    plan=dict(format='picture-plan-2',size=[180,160],actors={a:{'parts':lp}},shots=[dict(id='s',i=[0,1])],set=[],effects=[],skeletons={a:{'sha256':Q.sha(r)}},expected={'24':[dict(i=0,n=0,shot='s',parts=expected)]})
    proj=Q.RD.Plan(plan,M,C);design=dict(id=a,sha256='2'*64)
    jobs=[]
    for p,e in zip(lp,expected):
        g=proj.geometry(p['id'],np.array(mat),joints);g={k:np.asarray(v).tolist() if k in ('p','z','poly') else v for k,v in g.items()}
        jobs.append(dict(id=p['id'],actor=a,side=p['side'],part=p['name'],layer=p['id'],design=design,canvas=plan['size'],camera=mat,shot='s',i=0,drawn_i=0,drawing=a+'d',state='visible',disposition='PAINT_CANDIDATE',expected=e,geometry=g,uses=[dict(rate='24',shot='s',i=0,frame=0)]))
    raws=tuple(Q.canon(x) for x in (M,C,plan));jobset=dict(format='native-cel-jobs-1',inputs={k:dict(sha256=Q.sha(raw)) for k,raw in zip(('motion','camera','plan'),raws)},packs={a:design},jobs=jobs)
    return jobset,raws,{a:r},important
def arr(j):
    H,W=j['canvas'][1],j['canvas'][0];y,x=np.mgrid[:H,:W]+.5;return Q.capsule(j['geometry'],np.stack([x,y],axis=-1)).astype(np.uint8)*255
class Tests(unittest.TestCase):
    def test_distinct_ankle_neck_controls(self):
        for k in (0,1,2):
            j,raws,rig,important=fixture(k);p=Q.prepare(j,*raws,rig)
            a=next(iter(rig));self.assertEqual(len(p['adjacency'][a]),1);self.assertEqual(p['adjacency'][a][0]['joint'],important)
            alpha={x['id']:arr(x) for x in j['jobs']}
            got=Q.audit_frame(p,'s',0,alpha.get);self.assertFalse(any(f['verdict']=='FAIL' for f in got['findings']),got)
            self.assertTrue(got['findings'][0]['metrics']['eligible_geometric_failure'])
            self.assertGreater(got['findings'][0]['metrics']['actual_overlap_px'],0)
    def test_detached_ankle_and_neck(self):
        for k in (0,1,2):
            j,raws,rig,important=fixture(k);p=Q.prepare(j,*raws,rig);a=next(iter(rig));e=p['adjacency'][a][0];alphas={x['id']:arr(x) for x in j['jobs']}
            # Remove both local bridge areas, but retain detached distal paint.
            f=Q.audit_frame(p,'s',0,alphas.get)['findings'][0];q=np.array(f['exact']['joint_pixel'])
            yy,xx=np.mgrid[:160,:180]+.5;zone=np.linalg.norm(np.stack([xx,yy],axis=-1)-q,axis=-1)<10
            for x in alphas:alphas[x][zone]=0
            got=Q.audit_frame(p,'s',0,alphas.get);self.assertTrue(any(f['verdict']=='FAIL' and 'gross empty gap' in f['observed'] for f in got['findings']),got)
    def test_missing_and_wrong_identity(self):
        j,raws,rig,_=fixture(0);p=Q.prepare(j,*raws,rig);alpha={x['id']:arr(x) for x in j['jobs'][1:]}
        self.assertTrue(any(f['verdict']=='FAIL' and 'missing' in f['observed'] for f in Q.audit_frame(p,'s',0,alpha.get)['findings']))
        bad=copy.deepcopy(j);bad['jobs'][0]['side']='R'
        with self.assertRaises(ValueError):Q.prepare(bad,*raws,rig)
        bad=copy.deepcopy(j);bad['jobs'][0]['actor']='other'
        with self.assertRaises((ValueError,KeyError)):Q.prepare(bad,*raws,rig)
        bad=copy.deepcopy(j);bad['jobs'][0]['geometry']['p'][0][0]+=1
        b=Q.prepare(bad,*raws,rig)
        with self.assertRaises(ValueError):Q.audit_frame(b,'s',0,alpha.get)
    def test_no_coincident_joint_relabel(self):
        j,raws,rig,_=fixture(0);a=next(iter(rig));s=Q.read(rig[a],'skeleton-1')
        s['joints'].append(dict(name='other_joint',parent='Lankle',offset=[0,0,0]))
        # Add coincident rest endpoint with exact source hash resealing; not
        # allowed to silently choose nearest canonical joint by name.
        r=Q.canon(s);m=Q.read(raws[0],'motion-3');m['skeletons'][a]['sha256']=Q.sha(r)
        # Ambiguous duplicate is at frame but not endpoint, so use heel.
        s['joints'][-1]['parent']='Lheel';r=Q.canon(s)
        m['skeletons'][a]['sha256']=Q.sha(r)
        p=Q.read(raws[2],'picture-plan-2');p['skeletons'][a]['sha256']=Q.sha(r)
        mr,pr=Q.canon(m),Q.canon(p);j['inputs']['motion']['sha256']=Q.sha(mr);j['inputs']['plan']['sha256']=Q.sha(pr)
        with self.assertRaisesRegex(ValueError,'ambiguous/missing canonical'):Q.prepare(j,mr,raws[1],pr,{a:r})
    def test_occluded_uncertain_no_gap_failure(self):
        j,raws,rig,_=fixture(0);p=Q.read(raws[2],'picture-plan-2')
        q=p['expected']['24'][0]['parts'][0];q.update(state='partial',covered=.5,occluded_by=[{'id':'wall','share':.5}])
        j['jobs'][0].update(state='partial',expected=q);r=Q.canon(p);j['inputs']['plan']['sha256']=Q.sha(r);prep=Q.prepare(j,*raws[:2],r,rig)
        alpha={x['id']:arr(x) for x in j['jobs']};f=Q.audit_frame(prep,'s',0,alpha.get)['findings'][0];point=np.array(f['exact']['joint_pixel'])
        y,x=np.mgrid[:160,:180]+.5;zone=np.linalg.norm(np.stack([x,y],axis=-1)-point,axis=-1)<10
        for k in alpha:alpha[k][zone]=0
        got=Q.audit_frame(prep,'s',0,alpha.get);self.assertFalse(any(f['verdict']=='FAIL' for f in got['findings']),got)
    def test_real_two_canonical_rig_topologies(self):
        from f6_motion import numeric_skeleton
        with tempfile.TemporaryDirectory() as t:
            for name in ('tall','small'):
                raw=Path(numeric_skeleton(Path(t),name)).read_bytes();s=Q.read(raw,'skeleton-1');a=s['character'];ed=Q.adjacency(a,s,Q.LP.parts_of(a,s));pairs={(e['child'],e['parent'],e['joint']) for e in ed}
                for side in 'LR':
                    self.assertIn((side+'foot',side+'shin',side+'ankle'),pairs)
                    self.assertIn((side+'hand',side+'forearm',side+'wrist'),pairs)
                    self.assertIn((side+'index1',side+'hand',side+'index1'),pairs)
                self.assertIn(('head','neck','head'),pairs)
                print(name,'actual canonical adjacency',len(ed), 'unresolved',sum(e['parent'] is None for e in ed))
if __name__=='__main__':unittest.main(verbosity=2)
