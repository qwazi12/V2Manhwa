"""Pure metadata work orders, no historical asset or media access."""
import sys,copy,unittest
from pathlib import Path
R=Path(__file__).resolve().parents[1];sys.path[:0]=[str(R/'studio'),str(R)]
from assets import historical_character_readoption as A,historical_character_archive as H
from motion import worker as W
class Tests(unittest.TestCase):
    def pin(self,k,i):return dict(id=i,kind=k,version=1,fp='a'*64,sha256='b'*64)
    def fixture(self):
        s=self.pin('chapter-source-record','current');d=self.pin('design-job-set','jobs');a=self.pin(H.ARCHIVE,'archive');r=[]
        for i,role in enumerate([dict(kind='design-view-materialized',role='turnaround:front',side=None,view=None),dict(kind='design-view-materialized',role='expression:neutral',side=None,view=None),dict(kind='component-materialized',role='component-body:Lforearm:front',side='L',view='front')]):
            x=dict(source=self.pin(role['kind'],f'old-{i}'),path=f'{i}.png',role=role,draws=None,authority='CANDIDATE_BYTES_ONLY_NO_CURRENT_ROLE_OR_VISUAL_APPROVAL');x['item']=W.sha(W.canon(x));r.append(x)
        archive=dict(format=H.RULES,approval_transferred=False,production_release=False,current_source=s,series='s',chapter=2,entity='e',state='coat',transfer=r)
        from assets import character_state_compatibility as CS
        scope=CS.source_state('e',[dict(field='state',value='coat')],{});archive['current_state_compatibility']=scope
        source=dict(status='SOURCE_REPLAY_MATCH',series_id='s',chapter=2)
        j=dict(scope=dict(kind='character',canonical_entity='e',series_id='s',chapter=2),source_spans=[{'unit':'u'}],requirements=dict(independent_views=True,unresolved_expression_roles=[],views=['front'],expressions=['neutral'],hand_views=[],foot_views=[],source_state_facts=[],current_state_compatibility=scope),holds=['NO_UNIQUE_CURRENT_APPROVED_PACK'],dispatch_authorized=False)
        j['job_id']='design:'+W.sha(W.canon(j));design=dict(source_authorized=True,plan_reviewed=True,source_mode='chapter-package',roles={'source_record':'current'},jobs=[j]);cs={x['item']:self.pin(H.CANDIDATE,f'new-{i}') for i,x in enumerate(r)}
        return archive,a,source,s,design,d,cs
    def test_roster(self):
        args=self.fixture();D=A.jobs(*args);self.assertEqual(len(D['jobs']),3);self.assertFalse(D['art_approved']);self.assertEqual(D['status'],'CURRENT_INDEPENDENT_OBSERVATION_REQUIRED');self.assertTrue(all(not j['prior_measurements_accepted'] and not j['owner_approval_transferred'] for j in D['jobs']))
        args=self.fixture();j=args[4]['jobs'][0];j['requirements']['expressions'].append('anger');j.pop('job_id');j['job_id']='design:'+W.sha(W.canon(j));D=A.jobs(*args);self.assertEqual(D['missing_current_roles'],['expression:anger'])
    def test_rejects(self):
        for mode in ('foreign','duplicate','holds','stale','state-compat'):
            args=self.fixture()
            if mode=='foreign':args[-1].pop(next(iter(args[-1])))
            if mode=='duplicate':keys=list(args[-1]);args[-1][keys[0]]=args[-1][keys[1]]
            if mode=='holds':
                j=args[4]['jobs'][0];j['holds'].append('CANON_CONFLICT');j.pop('job_id');j['job_id']='design:'+W.sha(W.canon(j))
            if mode=='stale':args[2]['chapter']=3
            if mode=='state-compat':
                j=args[4]['jobs'][0];j['requirements']['current_state_compatibility']=dict(j['requirements']['current_state_compatibility'],state='other');j.pop('job_id');j['job_id']='design:'+W.sha(W.canon(j))
            with self.assertRaises(ValueError):A.jobs(*args)
        with self.assertRaises(ValueError):A.stage(None,None,None,[],[],None,{},approved_media=True)
if __name__=='__main__':unittest.main()
