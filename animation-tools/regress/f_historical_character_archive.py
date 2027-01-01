"""Data-only archive contract and nonapproval tests; no historical media access."""
import copy,sys,tempfile,unittest
from pathlib import Path
from unittest.mock import patch
R=Path(__file__).resolve().parents[1];sys.path[:0]=[str(R/'studio'),str(R)]
from assets import historical_character_archive as A
from manifest import Manifest
class Tests(unittest.TestCase):
    def pin(self,k,i=None):
        return dict(id=i or k,kind=k,version=1,fp='a'*64,sha256='b'*64)
    def intent(self):
        return dict(format=A.INTENT,prior_manifest=self.pin('data','manifest'),prior_project=self.pin('data','project'),prior_roles={k:self.pin(v) for k,v in A.ROLES.items()},current_source=self.pin('chapter-source-record','current'),series='series',chapter=5,entity='id',state='coat')
    def test_intent(self):
        d=self.intent();self.assertEqual(A.validate_intent(d),d)
        for bad in (dict(d,chapter=True),dict(d,prior_roles={}),dict(d,current_source=self.pin('data')),dict(d,prior_project=dict(d['prior_project'],version=0))):
            with self.assertRaises(ValueError):A.validate_intent(bad)
    def test_scope(self):
        d=self.intent();ctx={'chapter':5,'world_reference':{'catalog_as_of':{'facts':[dict(kind='fact',subject='id',field='costume',value='coat')],'assets':[dict(entity='id',kind='asset-pack',state='coat',sha256='b'*64)]}}}
        self.assertTrue(A.W.ishex(A.current_catalog(ctx,d,d['prior_roles']['pack'])))
        for change in ('state','asset','future','duplicate'):
            x=copy.deepcopy(ctx);a=x['world_reference']['catalog_as_of']
            if change=='state':a['facts'].append(dict(kind='fact',subject='id',field='state',value='other'))
            if change=='asset':a['assets'][0]['sha256']='c'*64
            if change=='future':x['chapter']=6
            if change=='duplicate':a['assets']*=2
            with self.assertRaises(ValueError):A.current_catalog(x,d,d['prior_roles']['pack'])
    def test_transfer_candidate_no_approval(self):
        r=dict(source=self.pin('component-materialized'),path='art.png',role=dict(kind='component-materialized',role='component-body',view='front',side='L'),draws=None,authority='CANDIDATE_BYTES_ONLY_NO_CURRENT_ROLE_OR_VISUAL_APPROVAL');r['item']=A.W.sha(A.W.canon(r))
        D=dict(format=A.RULES,approval_transferred=False,production_release=False,transfer=[r]);self.assertEqual(A.candidate_item(D,r['item']),r)
        for bad in (dict(D,approval_transferred=True),dict(D,transfer=[r,r]),dict(D,transfer=[dict(r,path='other.png')]),dict(D,transfer=[dict(r,source=self.pin('articulation-pose-picture'))])):
            with self.assertRaises(ValueError):A.candidate_item(bad,r['item'])
    def test_no_media_or_prior_access_on_preview(self):
        with patch.object(A.CW,'selected_tree') as read:
            self.assertFalse(A.stage(None,None,None,[],[],None,{},mode=A.ARCHIVE)['approval_transferred'])
            for media in (False,True):
                with self.assertRaises(ValueError):A.stage(None,None,None,[],[],None,{},mode=A.CANDIDATE,approved_media=media,code_only=False)
            read.assert_not_called()
    def test_distinct_manifest_fixture_cannot_transfer(self):
        with tempfile.TemporaryDirectory() as t:
            p=Path(t);(p/'a').mkdir();(p/'b').mkdir();a=Manifest(p/'a'/'manifest.json',project='a',trust=p/'fixture');b=Manifest(p/'b'/'manifest.json',project='b',trust=p/'fixture')
            with self.assertRaises(ValueError):A.trust_pair(a,b)
            with self.assertRaises(ValueError):A.trust_pair(a,a)
if __name__=='__main__':unittest.main()
