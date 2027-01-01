"""Same-name source occurrence controls: actual plans, inert metadata only."""
import copy,sys,tempfile,unittest
from pathlib import Path
from unittest.mock import patch
ROOT=Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT),str(ROOT/'studio')]
from assets import design_jobs as D
from plan import planner,story
from studio import manifest as M,project_factory as PF
from motion import worker as W
H='a'*64

def figure(i,ent=None,label='Mira',candidates=None):
    return dict(index=i,label=label,entity=ent,candidates=candidates if candidates is not None else [ent])
def panel(n,u,figs,field='characters[0].who + action_now'):
    return dict(panel='p'+str(n),crop_sha256='%064x'%n,figures=figs,elements=[],location=dict(label='room',entity='room',candidates=['room']),spans=[dict(at=u['at'],field=field,record_sha256=H)])
def data(second='mira-a'):
    P=planner.make(story.text_source('Mira waits in a room. Mira walks in the room.','typed story'),delivery_rates=(24,48,60));U=P['source']['units']
    entries={i:dict(name='Mira' if i.startswith('mira') else 'room',aliases=[],kind='character' if i.startswith('mira') else 'location') for i in ('mira-a','mira-b','room')}
    ctx=dict(series_id='series',chapter=2,registry_context=entries,panels=[panel(1,U[0],[figure(0,'mira-a'),figure(1,'mira-b')]),panel(2,U[1],[figure(0,second)])],reader_unit_map=[dict(unit=u['id'],panel='p'+str(i)) for i,u in enumerate(U,1)])
    return P,ctx,P['characters'][0]

class Tests(unittest.TestCase):
    def cover(self,P,ctx,r):return D.identity_coverage(r,'character',P,ctx,D._source_spans(r,P,ctx))
    def test_same_name_indexed_control_and_later_conflict(self):
        P,ctx,r=data();c=self.cover(P,ctx,r);self.assertEqual(c['entity'],'mira-a');self.assertFalse(c['holds']);self.assertEqual(len(c['records']),3)
        self.assertEqual({x['panel'] for x in c['source_spans']},{'p1','p2'})
        P,ctx,r=data('mira-b');c=self.cover(P,ctx,r);self.assertIsNone(c['entity']);self.assertIn('SOURCE_ACTION_CANONICAL_IDENTITY_CHANGED',c['holds']);self.assertEqual(c['candidates'],['mira-a','mira-b'])
        self.assertEqual({x['panel'] for x in c['source_spans']},{'p1'})
    def test_generic_same_name_unresolved_and_missing_index(self):
        P,ctx,r=data();p=ctx['panels'][0];p['figures'][1]=figure(1,None,candidates=['mira-a','mira-b']);p['spans'][0]['field']='visual_description'
        c=self.cover(P,ctx,r);self.assertIsNone(c['entity']);self.assertIn('INTRODUCTION_IDENTITY_UNRESOLVED',c['holds']);self.assertEqual(c['candidates'],['mira-a','mira-b'])
        p['spans'][0]['field']='characters[0].who + action_now';self.assertEqual(self.cover(P,ctx,r)['entity'],'mira-a')
        p['spans'][0]['field']='characters[9].who + action_now';self.assertIsNone(self.cover(P,ctx,r)['entity'])
        P,ctx,r=data();p=ctx['panels'][1];p['figures']=[figure(0,None,candidates=['mira-a'])];self.assertIn('SOURCE_ACTION_IDENTITY_UNRESOLVED',self.cover(P,ctx,r)['holds'])
    def test_target_role_uses_own_source_not_acting_index(self):
        P,ctx,r=data();p=ctx['panels'][0]
        p['figures']=[figure(0,'mira-b'),figure(1,'mira-a')];span=D._source_spans(r,P,ctx)
        self.assertEqual(D.source_occurrence(r,'character',ctx,span,indexed=True)['entity'],'mira-b')
        self.assertIsNone(D.source_occurrence(r,'character',ctx,span,indexed=False)['entity'])
        p['figures'][0]['candidates']=['mira-a','mira-b'];ctx['registry_context']['mira-a']['aliases']=['Unique A']
        self.assertIsNone(D.source_occurrence(dict(r,name='Unique A'),'character',ctx,span,indexed=True)['entity'])
        # Prop target belongs to its own exact element, not the speaker figure.
        p['elements']=[dict(index=0,label='cup',entity='cup-1',kind='prop',candidates=['cup-1'])];ctx['registry_context']['cup-1']=dict(name='cup',aliases=[],kind='prop')
        self.assertEqual(D.source_occurrence({'name':'cup'},'prop',ctx,span,indexed=False)['entity'],'cup-1')
        p['elements'].append(dict(index=1,label='cup',entity=None,kind='prop',candidates=['cup-1']))
        self.assertIsNone(D.source_occurrence({'name':'cup'},'prop',ctx,span,indexed=False)['entity'])
    def test_group_and_foreign_panel_pin(self):
        P,ctx,r=data();r['count']=2;self.assertIn('GROUP_IDENTITY_REQUIRES_DISTINCT_CANONICAL_ACTORS',self.cover(P,ctx,r)['holds'])
        P,ctx,r=data();span=D._source_spans(r,P,ctx);span[0]['crop_sha256']='f'*64
        self.assertIsNone(D.source_occurrence(r,'character',ctx,span)['entity'])
    def test_registered_design_workorder_blocks_reuse_on_conflict(self):
        # Explicit mocked source authority only; actual metadata work-order and
        # manifest snapshots execute, no owner signatures or production PASS.
        for later,expected in [('mira-a','mira-a'),('mira-b',None)]:
            P,ctx,r=data(later);ctx['world_reference']=dict(catalog_as_of=dict(answer_sha256=H,facts=[dict(id='coat',kind='fact',subject='mira-a',field='costume',value='coat',spans=[dict(chapter=2,item='p1',sha256=H,at=None)])]))
            q=dict(chapter_context=ctx,request_sha256=H)
            with tempfile.TemporaryDirectory() as t:
                root=Path(t).resolve();m=M.Manifest(root/'manifest.json',project='identity')
                def given(i,k,d):
                    path=root/(i+'.json');path.write_bytes(W.canon(d));m.register(i,k,path.name)
                given('plan','plan-2',P);given('package','data',dict(request=q));sp=D.pin(m,'package')[0]
                given('source','chapter-source-record',dict(format='chapter-source-record-1',package={k:sp[k] for k in ('id','version','fingerprint','sha256')},request_sha256=H,as_of_sha256=H))
                with patch.object(PF,'validate_plan',return_value=P),patch.object(PF,'source_text',return_value=('',q)),patch.object(D,'live',return_value=True),patch.object(D,'_reusable',return_value=(dict(id='review-only-test'),None)) as reuse:
                    d=D.build(m,'plan','package',source_mode='chapter-package',source_record_id='source');j=next(j for j in d['jobs'] if j['scope']['kind']=='character')
                    self.assertEqual(j['scope']['canonical_entity'],expected);self.assertFalse(j['dispatch_authorized'])
                    if expected:
                        reuse.assert_called_once();self.assertEqual(j['status'],'REUSE_APPROVED_EXACT_PACK')
                    else:
                        reuse.assert_not_called();self.assertEqual(j['status'],'SOURCE_OR_DESIGN_REVIEW');self.assertIsNone(j['reusable_pack'])
                        self.assertIn('SOURCE_ACTION_CANONICAL_IDENTITY_CHANGED',j['holds'])
if __name__=='__main__':unittest.main()
