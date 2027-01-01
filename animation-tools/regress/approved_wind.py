"""Actual finite AIR numerical replay and source field scope; no keys/media."""
import copy,sys,unittest
from pathlib import Path
from unittest.mock import Mock,patch
R=Path(__file__).resolve().parents[1];sys.path[:0]=[str(R),str(R/'regress'),str(R/'studio')]
from world import approved_wind as A,wind_worker as WW,wind_adapter as W,motion3_air as AIR,source_proof as SP
from finish import production_cels as PC
from f6_wind_adapter import gust_fixture,pin,span
from f6_air import fixture
from motion import worker as MW
class Tests(unittest.TestCase):
    def fixture(self,k):
        if not k:
            m,s,r,p,c=gust_fixture(120)
        else:
            # Distinct native clock, duration, direction and steady field.
            m,s=fixture(240,1,wind=False,moving=False)
            for q in m['samples']:q['actors']['porter']=q['actors'].pop('hero')
            m['objects'][0]['id']='court';m['surfaces'][0].update(id='court-floor',object='court')
            s['entities']=[s['entities'][1],s['entities'][3],s['entities'][5]]
            s['entities'][0].update(id='coat',mass_kg=.09,anchor={'actor':'porter','joint':'chest'})
            s['entities'][1].update(id='grit',mass_kg=.003,settle_surface='court-floor')
            s['entities'][2].update(id='bollard',position_m=[1.4,0,-.5])
            w=dict(format='wind-1',spans=[span('steady',0,m['samples_n']-1,2,[0,0,-1])]);r,p,c=pin(m,w,metadata=dict(events=[dict(id='steady',kind='wind',i=[0,m['samples_n']-1],source='original numerical fixture',reason='wind already present')]))
        adapted=W.adapt(m,r,p,c);s['field']=dict(source='explicit numerical field',samples=[dict(i=x['i'],velocity_mps=x['velocity_mps']) for x in adapted['samples']])
        a=dict(format=WW.AUTHOR,source='mock independently reviewed source field',commit=p['source']['commit'],motion_sha256=W.digest(m),field_sha256=W.digest(s['field']),**{k:c[k] for k in ('events','gusts','ramps')})
        def rec(i,k,d):return dict(id=i,kind=k,version=1,fp=MW.sha(i.encode()),sha256=MW.sha(MW.canon(d)),draft=False)
        raw=rec('author','data',a);e=rec('evidence','data',{'independent':'fixture only'})
        records={'evidence':(None,e),'author':(None,raw)}
        slots,_=SP.slots(a,m['samples_n']-1,{})
        proof=dict(raw=raw,expected=slots,claims={k:dict(v,relation='engineering-assumption',evidence={'artifact':PC.pin(e),'unit':'numeric fixture'}) for k,v in slots.items()},missing=[])
        return m,s,a,proof,PC.pin(raw),records
    def chain(self,m,s,a):
        def pin(i,k,b):return (dict(id=i,version=1,kind=k,fp=MW.sha(i.encode()),sha256=MW.sha(b)),b)
        sr=pin('wind','wind-source',A.numeric(m,s,a,'wind-source'))
        cr=pin('contract','wind-contract',A.numeric(m,s,a,'wind-contract',source=sr))
        pr=pin('pin','wind-pin',A.numeric(m,s,a,'wind-pin',source=sr,contract=cr))
        return sr,cr,pr
    def test_two_actual_numeric_fields(self):
        for k in (0,1):
            m,s,a,proof,p,records=self.fixture(k)
            self.assertEqual(A.authorized_source_fields(m,s,a,proof,p,records),WW.raw_wind(m,s,a))
            sr,cr,pr=self.chain(m,s,a);t=AIR.simulate(m,s)
            f=MW.exact_json(A.numeric(m,s,a,'wind-field',source=sr,contract=cr,pin=pr,tracks=t),'wind field')
            self.assertEqual(len(f['samples']),m['samples_n']);self.assertTrue(f['diagnostic_only'])
            WW.same_field(WW.field_rows(m,s,a)[1],f['samples'])
    def test_missing_or_foreign_transition_evidence(self):
        m,s,a,proof,p,records=self.fixture(0);path='/events/0/source'
        proof['missing']=[(path,'not approved')]
        with self.assertRaises(PC.Hold):A.authorized_source_fields(m,s,a,proof,p,records)
        proof['missing']=[];proof['claims'].pop(path)
        with self.assertRaisesRegex(ValueError,'missing or foreign'):A.authorized_source_fields(m,s,a,proof,p,records)
        m,s,a,proof,p,records=self.fixture(0);records['evidence'][1]['sha256']='0'*64
        with self.assertRaisesRegex(ValueError,'foreign/stale'):A.authorized_source_fields(m,s,a,proof,p,records)
    def test_exact_gust_scope_not_whole_scene(self):
        m,s,a,proof,p,records=self.fixture(0);k=a['gusts'][0]['at_i'];path='/gusts/0/source'
        self.assertEqual(proof['claims'][path]['scope'],[k-1,k])
        proof['claims'][path]['scope']=[0,m['samples_n']-1]
        with self.assertRaisesRegex(ValueError,'scope'):A.authorized_source_fields(m,s,a,proof,p,records)
    def test_stale_predecessor_or_wrong_field(self):
        m,s,a,proof,p,records=self.fixture(0);sr,cr,pr=self.chain(m,s,a)
        with self.assertRaisesRegex(ValueError,'raw wind source'):A.numeric(m,s,a,'wind-contract',source=(sr[0],sr[1]+b' '))
        t=AIR.simulate(m,s);t['tracks'][0]['samples'][2]['points_m'][0][0]+=1.
        with self.assertRaisesRegex(ValueError,'numeric replay'):A.numeric(m,s,a,'wind-field',source=sr,contract=cr,pin=pr,tracks=t)
        other=copy.deepcopy(s);other['field']['samples'][-1]['velocity_mps']=[3.,0.,0.]
        with self.assertRaisesRegex(ValueError,'another movement/field'):A.authorized_source_fields(m,other,a,proof,p,records)
    def test_no_guard_substitute(self):
        m=Mock();rec={i:(None,dict(id=i,kind=k,draft=False)) for i,k in [('m','motion'),('s','air-spec'),('a','data'),('w',SP.KIND)]}
        with patch.object(PC,'approved') as approval:
            with self.assertRaisesRegex(ValueError,'selected source'):A.derive(m,None,rec,['m','s','a'],['w'],'wind-source')
            with self.assertRaisesRegex(ValueError,'guard'):A.derive(m,None,rec,['m','s','a','w'],['a'],'wind-source')
            approval.assert_not_called()
if __name__=='__main__':unittest.main()
