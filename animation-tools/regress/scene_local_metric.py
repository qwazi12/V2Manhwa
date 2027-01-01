import copy,sys,tempfile,unittest
from pathlib import Path
from types import SimpleNamespace as NS
from unittest.mock import patch
ROOT=Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT),str(ROOT/'studio'),str(ROOT/'regress')]
from motion import scene_local_metric as L,worker as W
from plan import scene_metric_work as M,scene_intrinsic_binding as I,story_scene_assembly as SA
from regress.scene_intrinsic_binding import fixture,pin
from regress.typed_story_scene_assembly import pair,A,B
from regress.layout_requirements import fixture as metric_fixture
from character import skeleton as SK

def case(text,home,scene_index=0,source_pair=None):
    S,R=source_pair if source_pair is not None else pair(text)[:2];wk,wp,act,ap,prop,pp=fixture(text,S,R)
    sp=pin('story-source','story-source');rp=pin('story-reading','story-reading');wk.update(normalized=sp,reading=rp)
    a=SA.compile(S,R);s=a['scenes'][scene_index];K,B0,Pr,ss=metric_fixture(s['plan'],home)
    for row in act['actors']:
        i=row['source_entity']
        if i in B0['bindings']:
            r=ss[B0['bindings'][i]];row['rig']['sha256']=W.sha(r);row['source_geometry_sha256']=W.sha(r);row['height_m']=SK.Skeleton(W.exact_json(r,'fixture')).height
    if prop:
        for row in prop['fields']:
            if row['entity'] in Pr['props']:row['intrinsic_sha256']=L.sha(Pr['props'][row['entity']])
    z=I.combine(wk,wp,act,ap,prop,pp);work=M.compile(S,R,sp,rp,wk,wp,z,pin('intrinsic',I.KIND));j=work['scenes'][scene_index]
    intent=L.intent(work,j);packet=dict(format=L.PACKET,intent=intent,kit='kit',binding='binding',claims='claims',calibrations=['cal'])
    fields=[];values={};u=s['source']['units'][0]
    for role,obj in [('kit',K),('bindings',B0),('props',Pr)]:
        for i,v in L.LA.leaves(obj):
            m=role+i;values[m]=v;fields.append(dict(role=role,path=i,calibration='cal',measurement=m))
    cal=dict(format=L.LA.CAL,origin='disposable synthetic numerical control only',basis='rh-yup-m',units=W.UNITS,source_unit=u['id'],quote=u['text'],span=[0,len(u['text'])],method='surveyed-metric',values=values,scene_intent=intent)
    return [S,R,work,packet,K,B0,Pr,ss,dict(format=L.LA.CLAIMS,fields=fields),{'cal':cal}]
class Tests(unittest.TestCase):
    def test_two_actual_numeric_source_scopes(self):
        with tempfile.TemporaryDirectory() as t:
            for n,text in enumerate((A,B)):
                h=Path(t)/str(n);h.mkdir();args=case(text,h);d=L.numeric(*args)
                self.assertFalse(d['physical_state_verified']);self.assertFalse(d['production_release']);self.assertFalse(L.ST.problems(d['stage']))
                self.assertTrue(d['fields']);self.assertIsNotNone(d['layout'])
                for f in ('scene','rig','prop','cal','claim','geometry'):
                    q=copy.deepcopy(args)
                    if f=='scene':q[3]['intent']={**q[3]['intent'],'location':'foreign'}
                    elif f=='rig':
                        k=next(iter(q[7]));q[7][k]=q[7][k]+b' '
                    elif f=='prop':q[6]['props'][next(iter(q[6]['props']))]['mass']['value']+=1
                    elif f=='cal':q[9]['cal']['scene_intent']={**q[9]['cal']['scene_intent'],'location':'foreign'}
                    elif f=='claim':q[8]['fields'].pop()
                    elif f=='geometry':q[4]['clearance_m']+=1
                    with self.subTest(f=f):self.assertRaises(ValueError,L.numeric,*q)
                # Stable intended source semantics survives current grant
                # re-registration, actual fresh stage separately checks pins.
                q=copy.deepcopy(args[2]);q['source_event']='new-grant';q['work_sha256']='f'*64
                self.assertEqual(L.intent(q,q['scenes'][0]),args[3]['intent'])
    def test_private_read_refused(self):
        for mode in L.MODES:
            with patch.object(L.MA,'active',side_effect=L.MA.Refused('no signed source scope')),patch.object(L.PC,'exact') as read,patch.object(L.TREE,'selected_tree') as tree:
                c=NS(m=NS(d={'artifacts':{'x':dict(kind=mode,draft=False,version=1,sha256='a'*64,fp='b'*64)}}),id='x')
                self.assertEqual(L.gate(c)[0]['verdict'],'NEEDS REVIEW')
                with self.assertRaises(ValueError):L.stage_metadata(None,None,None,[],[],None,{},mode=mode,approved_media=True)
                read.assert_not_called();tree.assert_not_called()
    def test_exact_review_scope_and_roles(self):
        # Test-only signature adapter mock; actual registered gate calls
        # enrolled signed verifier, never this fixture.
        from studio import run as RUN,department_graph as DG
        for mode,n in [(L.REVIEW,8),(L.RETURN,1)]:
            st=dict(run=['{py}',L.WORKER,mode],inputs=['x'+str(i) for i in range(n)],makes=[L.declaration(mode,'o')])
            self.assertEqual(RUN.coordinator_mode(st),mode);self.assertTrue(RUN.media_stage(st));self.assertIn(mode,RUN.PRIVATE_GATE_READ_MODES)
            self.assertEqual(DG.declaration(mode,'stage',{'output_id':'o'})[2],st['makes'])
            for bad in (dict(st,diagnostic=True),dict(st,guard_inputs=['extra']),dict(st,inputs=[])):
                self.assertRaises(ValueError,RUN.coordinator_mode,bad)
        self.assertTrue(L.roles(L.REVIEW,['data']*5+['skeleton','articulation',M.KIND]))
        self.assertFalse(L.roles(L.REVIEW,['data']*5+['skeleton',M.KIND]))
        self.assertFalse(L.roles(L.RETURN,[M.KIND]))
        d={'format':L.RR,'source_event':'fixture','proof':{'scene':'A'}}
        o=dict(by='Owner',key_id='fixture-o',event='o',evidence=L.decision(L.OWNER,d))
        r=dict(by='Reviewer',key_id='fixture-r',event='r',evidence=L.decision(L.REVIEWER,d))
        m=NS(d={'source':{'by':'Owner','key_id':'fixture-o'}})
        with patch.object(L,'signed',side_effect=[o,r]):self.assertEqual(L.verify_reviews(m,{},d),{'owner_event':'o','review_event':'r'})
        for ro,rr in ((o,{**r,'by':' owner '}),(o,{**r,'key_id':'fixture-o'}),({**o,'by':'other'},r),(o,{**r,'evidence':L.decision(L.REVIEWER,{**d,'proof':{'scene':'B'}})})):
            with patch.object(L,'signed',side_effect=[ro,rr]):self.assertRaises(ValueError,L.verify_reviews,m,{},d)
if __name__=='__main__':unittest.main(verbosity=2)
