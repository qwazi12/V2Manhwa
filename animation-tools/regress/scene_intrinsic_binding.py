"""Actual compared source identities; synthetic pure contract rows only.
No current approved C2/C3/pose art, media read, real keys or authority.
"""
import copy,sys,unittest
from pathlib import Path
from types import SimpleNamespace as NS
from unittest.mock import patch
ROOT=Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT),str(ROOT/'studio'),str(ROOT/'regress')]
from plan import scene_intrinsic_binding as I
from assets import scene_actor_intrinsic as A
from world import scene_prop_intrinsic as P
from series import scene_asset_source as S
from regress.typed_story_scene_assembly import pair,A as TEXT_A,B as TEXT_B,exit_pair
from motion import worker as W
from studio.native_character_contract import pose_slots

def pin(i,k,h='a'*64):return dict(id=i,kind=k,version=1,fp='b'*64,sha256=h)
def fixture(text,source,reading):
    sp=pin('raw','data',W.sha(text.encode()));sa=pin('source-authority',S.SOURCE);wp=pin('source-work',S.WORK);ap=pin('actor-intrinsic',A.KIND);pp=pin('prop-intrinsic',P.BIND)
    scope=S.source_scope(source,reading,sp['sha256']);work=dict(format=S.WORK_RULE,source=sp,source_authority=sa,source_event='fixture-source-event',jobs=S.design_jobs(scope),art_approved=False,provider_authorized=False,metric_calibrated=False)
    rows=[];fields=[]
    for n,j in enumerate(work['jobs']):
        q=j['subject'];i=q['source_entity']
        if q['kind']=='character':
            rows.append(dict(source_entity=i,canonical_entity=q['canonical_entity'],asset_actor=q['asset_actor'],source_work_job=j['job_id'],state='fixture-state',height_m=1.4+n*.1,source_geometry_sha256='%064x'%(n+21),pose_count=len(pose_slots()),**{r:pin(i+'-'+r,k,'%064x'%(n+100)) for r,k in A.ROLES.items()}))
        elif q['kind']=='prop':fields.append(dict(entity=i,canonical_entity=q['canonical_entity'],source_work_job=j['job_id'],intrinsic_sha256='%064x'%(n+40)))
    actor=dict(format=A.RULES,source_work=wp,source_authority=sa,source=sp,source_event=work['source_event'],owner_intent=pin('intent','original-design-intent'),actors=rows,authority='APPROVED_CURRENT_SOURCE_ACTOR_INTRINSIC_IDENTITY_AND_RIG_ONLY_NO_PLACEMENT_OR_PHYSICAL_STATE',metric_placement=False,physical_state_verified=False,provider_authorized=False,production_release=False)
    prop=dict(format=P.BIND_RULE,work=wp,source=sp,source_event=work['source_event'],fields=fields,authority='CURRENT_SIGNED_DOCUMENTARY_INTRINSIC_PROP_SCOPE_ONLY',documentary_metric_approved=True,art_approved=False,physical_support_verified=False,production_release=False) if fields else None
    return work,wp,actor,ap,prop,pp if fields else None

class Tests(unittest.TestCase):
    def test_exact_two_source_contracts(self):
        for text in (TEXT_A,TEXT_B):
            S0,R,*_=pair(text);d=fixture(text,S0,R);out=I.combine(*d)
            self.assertEqual(len(out['actors']),sum(e['kind']=='character' for e in R['entities']))
            self.assertEqual(len(out['props']),sum(e['kind']=='prop' for e in R['entities']))
            self.assertFalse(out['metric_placement']);self.assertFalse(out['physical_state_verified']);self.assertFalse(out['physical_support_verified']);self.assertFalse(out['production_release'])
            for mode in ('actor-source','actor-work','actor-event','actor-canonical','actor-missing','actor-rig','actor-pose','prop-source','prop-work','prop-event','prop-canonical','prop-missing','prop-unapproved'):
                z=copy.deepcopy(d)
                if mode=='actor-source':z[2]['source']={**z[2]['source'],'sha256':'e'*64}
                elif mode=='actor-work':z[2]['source_work']={**z[2]['source_work'],'id':'foreign-work'}
                elif mode=='actor-event':z[2]['source_event']='foreign-event'
                elif mode=='actor-canonical':z[2]['actors'][0]['canonical_entity']='foreign'
                elif mode=='actor-missing':z[2]['actors'].pop()
                elif mode=='actor-rig':z[2]['actors'][0]['rig']['kind']='data'
                elif mode=='actor-pose':z[2]['actors'][0]['pose_count']-=1
                elif mode=='prop-source':z[4]['source']={**z[4]['source'],'sha256':'e'*64}
                elif mode=='prop-work':z[4]['work']={**z[4]['work'],'id':'foreign'}
                elif mode=='prop-event':z[4]['source_event']='foreign-event'
                elif mode=='prop-canonical':z[4]['fields'][0]['canonical_entity']='foreign'
                elif mode=='prop-missing':z[4]['fields'].pop()
                elif mode=='prop-unapproved':z[4]['documentary_metric_approved']=False
                with self.subTest(mode=mode):self.assertRaises(ValueError,I.combine,*z)
            # Exact input roster, no fixture AB or raw hash-packet substitute.
            self.assertFalse(I.roles([S.WORK,A.KIND,'data']));self.assertFalse(I.roles([S.WORK,'typed-story-scene-asset-binding',P.BIND]))
        text='In a hall, Nia waits. Nia leaves the hall. In a kitchen, Nia waits. In the kitchen, Sol waits.'
        S0,R,*_=exit_pair('Nia','hall','kitchen','Sol',explicit=True);d=fixture(text,S0,R);self.assertFalse(I.combine(*d)['source_prop_documentary_scope'])
    def test_refuse_private_hash_without_scope(self):
        with patch.object(I.MA,'active',side_effect=I.MA.Refused('no current owner private read scope')),patch.object(I.PC,'exact') as read,patch.object(I.TREE,'selected_tree') as tree:
            c=NS(m=NS(d={'artifacts':{'x':dict(kind=I.KIND,draft=False,version=1,sha256='a'*64,fp='b'*64)}}),id='x')
            self.assertEqual(I.gate(c)[0]['verdict'],'NEEDS REVIEW')
            with self.assertRaises(ValueError):I.stage(None,None,None,[],[],None,{},approved_media=True)
            read.assert_not_called();tree.assert_not_called()
        from studio import run as RUN
        st=dict(run=['{py}',I.WORKER,I.MODE],inputs=['work','actor'],guard_inputs=[],makes=[I.declaration('binding')])
        self.assertEqual(RUN.coordinator_mode(st),I.MODE);self.assertTrue(RUN.media_stage(st));self.assertIn(I.MODE,RUN.PRIVATE_GATE_READ_MODES)
if __name__=='__main__':unittest.main(verbosity=2)
