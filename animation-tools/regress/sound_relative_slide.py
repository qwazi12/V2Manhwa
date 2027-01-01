"""Independent numeric slide geometry, actual source solve negatives and actual
native contact control; no media, acoustic claims or source adoption."""
import copy,json,sys,tempfile,unittest
from pathlib import Path
import numpy as np
R=Path(__file__).resolve().parents[1];sys.path[:0]=[str(R/'regress'),str(R/'studio'),str(R)]
from finish import sound_world_events as W,sound_editorial as E
from character import skeleton as SK
from f6_motion import numeric_skeleton,S
from f6_loaded_catch import scene
from sound_source_slide_probe import fixture as source_fixture
from world import source_state_effects as SSE
class Tests(unittest.TestCase):
    def numeric(self,k,h):
        name='tall' if k==0 else 'small';actor='miner' if k==0 else 'gardener';rig=Path(numeric_skeleton(h,name));data=json.loads(rig.read_bytes());sk=SK.Skeleton(data);side='L' if k==0 else 'R';patch=side+'sole'
        P,F=sk.fk(frames=True);foot=sk.patch(patch,P,F);y=-float(foot['center'][1]);n=121;rows=[];trans=[]
        for i in range(n):
            t=i/(n-1);platform=np.array([.5*t,0,0]) if k else np.zeros(3);rel=np.array([.08*(2*t-t*t),0,0]) if k else np.array([0,0,.12*(2*t-t*t)])
            root=dict(p=(platform+rel+np.array([0,y,0])).tolist(),q=[1.,0.,0.,0]);j=sk.fk_local(root,{})
            rows.append(dict(i=i,actors={actor:dict(root=root,local={},joints={a:b.tolist() for a,b in j.items()})}));trans.append(dict(p=platform.tolist(),q=[1.,0.,0.,0.]))
        sf=dict(id='receiver',object='moving' if k else 'stone-floor',material='wood' if k else 'stone',friction=dict(value=.7,source='numeric control only'),local=[[-2.,0.,-2.],[-2.,0.,2.],[2.,0.,2.],[2.,0.,-2.]])
        c=dict(id='exact-slide',mode='slide',a=dict(actor=actor,part=side+'foot',patch=patch),b=dict(object=sf['object'],surface=sf['id'],patch=None),i=dict(approach=None,acquire=0,hold=[0,n-1],release=None),load=dict(claim=.5,unit='BW'))
        m=dict(format='motion-3',hz=[240,1],basis='rh-yup-m',samples_n=n,skeletons={actor:dict(path=rig.name,sha256=E.W.sha(rig.read_bytes()),species='human')},samples=rows,surfaces=[sf],objects=[dict(id=sf['object'],static=not k,transforms=trans if k else trans[:1])],contacts=[c],events=[],presence={actor:[dict(i=[0,n-1],state='present',reason='numeric test fixture')]})
        return m,c,data
    def test_two_unrelated_relative_geometry_controls(self):
        with tempfile.TemporaryDirectory() as t:
            for k in (0,1):
                m,c,sk=self.numeric(k,Path(t));d=W.relative_slide(m,c,sk)
                self.assertAlmostEqual(d['receiver_relative_path_m'],.08 if k else .12,places=7)
                self.assertEqual(d['sample_scope'],[0,24000]);self.assertIsNone(d['actual_acoustic_force']);self.assertIsNone(d['actual_timbre'])
                for fault in ('stationary','off_plane','wrong_object','short'):
                    M=copy.deepcopy(m);C=copy.deepcopy(c)
                    if fault=='stationary':
                        for i,r in enumerate(M['samples']):
                            b=r['actors'][C['a']['actor']];base=m['samples'][0]['actors'][C['a']['actor']];tr=M['objects'][0]['transforms'];delta=np.asarray(tr[i if k else 0]['p'])
                            b['root']['p']=(np.asarray(base['root']['p'])+delta).tolist();b['joints']={j:(np.asarray(v)+delta).tolist() for j,v in base['joints'].items()}
                    elif fault=='off_plane':
                        for r in M['samples']:
                            b=r['actors'][C['a']['actor']];b['root']['p'][1]+=.03
                            for q in b['joints'].values():q[1]+=.03
                    elif fault=='wrong_object':C['b']['object']='foreign'
                    else:C['i']=dict(approach=None,acquire=1,hold=[1,1],release=1)
                    with self.subTest(k=k,fault=fault),self.assertRaises(ValueError):W.relative_slide(M,C,sk)
    def test_actual_two_source_native_refusals(self):
        with tempfile.TemporaryDirectory() as t:
            for k in (0,1):
                h=Path(t).resolve()/str(k);h.mkdir();p,st,rig=source_fixture(h,k);m,why=S.solve(st,rig)
                self.assertIsNone(m,'unsupported native solve must not become source sound');self.assertTrue(why)
                print('source refusal',k,why[0]['why'])
    def test_source_phase_binding_with_inert_numeric_contact_proxy(self):
        # These two source full-body stages genuinely refuse native solving.
        # This separate exact contact geometry fixture tests ONLY the local
        # causal contract, not a claimed whole-body source-native solution.
        with tempfile.TemporaryDirectory() as t:
            for k in (0,1):
                h=Path(t).resolve()/str(k);h.mkdir();p,st,rig=source_fixture(h,k);q=next(q for q in st['requests'] if q['verb']=='slip')
                actor=q['actor'];side=q['part'];lo,hi=q['phases']['slide'];sf=st['surfaces'][0];o=st['objects'][0];r=Path(next(iter(rig.values())));sk=json.loads(r.read_bytes());K=SK.Skeleton(sk);P,F=K.fk(frames=True);patch=K.patch(side+'sole',P,F)
                distance=.06 if k==0 else .05;q['params']['distance']=distance;direction=W.MotionActions.heading(q['params']['direction']);rows=[]
                y=o['p'][1]-float(patch['center'][1])
                for i in range(st['samples_n']):
                    u=min(1.,max(0.,(i-lo)/(hi-lo)));root=dict(p=(np.array([0.,y,0.])+direction*distance*(2*u-u*u)).tolist(),q=[1.,0.,0.,0.]);j=K.fk_local(root,{})
                    rows.append(dict(i=i,actors={actor:dict(root=root,local={},joints={j0:v.tolist() for j0,v in j.items()})}))
                c=dict(id='source-bound-test-sole',mode='slide',a=dict(actor=actor,part=side+'foot',patch=side+'sole'),b=dict(object=sf['object'],surface=sf['id'],patch=None),i=dict(approach=None,acquire=lo,hold=[lo,hi],release=hi),load=dict(claim=None,unit='BW'))
                m=dict(format='motion-3',basis='rh-yup-m',hz=st['hz'],samples_n=st['samples_n'],skeletons={actor:dict(path=r.name,sha256=E.W.sha(r.read_bytes()),species='human')},samples=rows,surfaces=copy.deepcopy(st['surfaces']),objects=[dict(id=o['id'],static=True,transforms=[dict(p=o['p'],q=o['q'])])],contacts=[c],events=[],presence={actor:[dict(i=[0,st['samples_n']-1],state='present',reason='test geometry only')]},state={actor:[dict(i=q['i'],action='slip',request=q['id'])]},diagnostic_only=True)
                _,ev,ac,_=SSE.event_map(p['source'],p,None);x=W.sliding_occurrences(p,st,m,ev,ac,{actor:sk})[0]
                self.assertIsNotNone(x['source_event']);self.assertEqual(x['source_action'],q['id']);self.assertEqual(x['native_geometry']['sample_scope'],[lo*200,hi*200]);self.assertFalse(x['actual_sound_scheduled'])
                self.assertEqual(x['status'],'HOLD_EXACT_NATIVE_SLIDE_ACOUSTIC_REVIEW_REQUIRED')
                for fault in ('distance','direction','material','clock'):
                    s=copy.deepcopy(st);z=next(r for r in s['requests'] if r['id']==q['id'])
                    if fault=='distance':z['params']['distance']+=.02
                    elif fault=='direction':z['params']['direction']+=90
                    elif fault=='material':s['surfaces'][0]['material']='foreign'
                    else:z['phases']['slide'][0]+=1
                    with self.subTest(fault=fault),self.assertRaises(ValueError):W.sliding_occurrences(p,s,m,ev,ac,{actor:sk})
    def test_actual_loaded_native_relative_contact_unbound(self):
        with tempfile.TemporaryDirectory() as t:
            root=Path(t).resolve();rig=Path(numeric_skeleton(root,'tall'));st=scene();
            # Old hand-authored native fixture retimed/relabels cast; its stale
            # synthetic plan-living hint cannot be represented as current source.
            for person in st['people']:person.pop('source_living',None)
            m,why=S.solve(st,{'tall':str(rig)});self.assertIsNotNone(m,why)
            sk={a:json.loads(rig.read_bytes()) for a in m['skeletons']};primary=next(c for c in m['contacts'] if c['mode']=='slide' and c['a']['patch'].endswith('sole'))
            d=W.relative_slide(m,primary,sk[primary['a']['actor']]);self.assertGreater(d['receiver_relative_path_m'],.03);self.assertIsNone(d['actual_acoustic_force'])
            # Existing actual native fixture has no source mapping and may
            # not inherit a source review from another plan.
            p=dict(timing=dict(hz=[24,1]));rows=W.sliding_occurrences(p,st,m,{}, {},sk);x=next(x for x in rows if primary['id'] in x['related_contact_ids']);self.assertIsNone(x['source_event']);self.assertEqual(x['status'],'HOLD_NO_EXACT_SOURCE_SLIDE_OR_STAGE_RECEIVER');self.assertFalse(x['actual_sound_scheduled'])
            n=copy.deepcopy(m);next(q for q in n['surfaces'] if q['id']==primary['b']['surface'])['material']='foreign'
            with self.assertRaisesRegex(ValueError,'slide receiver/material'):W.sliding_occurrences(p,st,n,{}, {},sk)
            print('actual native slide',d['actor'],d['sample_scope'],d['receiver_relative_path_m'],d['receiver_relative_net_m'],d['receiver']['material'],len(x['related_contact_ids']))
if __name__=='__main__':unittest.main()
