"""Synthetic strict wind-1 interoperability checks; no rendering/spending."""
import copy,json,sys,unittest
from hashlib import sha256
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]));sys.path.insert(0,str(Path(__file__).resolve().parent))
from world import wind_adapter as W, motion3_air as A
from f6_air import fixture,tr

COMMIT='ea47eda87ca4e9171c4290fe626e4ad17f6f150a'
def pin(m,w,*,metadata=None):
    raw=w if isinstance(w,bytes) else json.dumps(w,separators=(',',':')).encode();source=dict(id='wind-fixture',version='1',commit=COMMIT,sha256=sha256(raw).hexdigest())
    contract=dict(format=W.CONTRACT,source=source.copy(),motion_sha256=W.digest(m),units='m/s',basis='rh-yup-m',hz=m['hz'],samples_n=m['samples_n'],span_convention='inclusive-native-partition',between_samples='linear-native-explicit',events=[],gusts=[],ramps=[])
    if metadata:contract.update(metadata)
    return raw,dict(source=source,contract_sha256=W.digest(contract)),contract

def span(id,a,b,speed,direction=None):return dict(id=id,i=[a,b],speed=speed,direction=[1,0,0] if direction is None else direction)
def gust_fixture(hz):
    m,s=fixture(hz,2,wind=False,moving=False);a,b=hz//4,hz//2;end=m['samples_n']-1
    wind=dict(format='wind-1',spans=[span('calm-before',0,a-1,0),span('gust',a,b,4),span('calm-after',b+1,end,0)])
    metadata=dict(events=[dict(id='gust-event',kind='gust',i=[a-1,b+1],source='synthetic event',reason='authored gust start and end')],gusts=[dict(at_i=a,event_id='gust-event',source='authored one-native transition'),dict(at_i=b+1,event_id='gust-event',source='authored gust stop')])
    return m,s,*pin(m,wind,metadata=metadata)

def verdict(rows):return rows[0]['verdict']

class WindTests(unittest.TestCase):
    def test_native_rates_and_air_consumption(self):
        for hz in (120,240,480):
            with self.subTest(hz=hz):
                m,s,raw,p,c=gust_fixture(hz);f=W.adapt(m,raw,p,c);self.assertEqual(verdict(W.check(m,raw,p,c,f)),'PASS')
                self.assertEqual([r['i'] for r in f['samples']],list(range(2*hz+1)))
                self.assertEqual(f['samples'][hz//4]['velocity_mps'],[4.,0.,0.]);self.assertEqual(f['samples'][hz//4-1]['velocity_mps'],[0.,0.,0.]);self.assertEqual(f['samples'][-1]['velocity_mps'],[0.,0.,0.]);self.assertEqual(f['samples'][-1]['source_span'],'calm-after')
                s.pop('field');s2=W.attach_to_spec(s,f);self.assertEqual(s2['entities'],s['entities']);self.assertEqual(s2['gravity_mps2'],s['gravity_mps2']);self.assertNotIn('field',s)
                o=A.simulate(m,s2);results=A.check(m,s2,o);self.assertTrue(all(x['verdict']=='PASS' for x in results),results)
                self.assertEqual(o['wind_events'],[dict(i=[hz//4,hz//2],kind='wind')]);self.assertEqual(len(tr(o,'dust-001')),m['samples_n']);self.assertEqual(len({t['id'] for t in o['tracks']}),len(o['tracks']))
                self.assertGreater(tr(o,'hair-a')[hz//2]['points_m'][1][0],0)
    def test_complete_calm_and_initial_constant(self):
        m,_=fixture(120,1);end=m['samples_n']-1
        for speed in (0,4):
            raw,p,c=pin(m,dict(format='wind-1',spans=[span('whole',0,end,speed,[0,0,-1])]))
            f=W.adapt(m,raw,p,c);self.assertEqual(len(f['samples']),end+1)
            self.assertTrue(all(r['velocity_mps']==[0.,0.,-float(speed)] for r in f['samples']))
            self.assertEqual(verdict(W.check(m,raw,p,c,f)),'PASS')
    def test_steady_event_and_fractional_native_clock(self):
        m,_=fixture(120,1);m['hz']=[240,2];end=m['samples_n']-1
        md=dict(events=[dict(id='steady',kind='wind',i=[0,end],source='synthetic',reason='wind before scene begins')])
        raw,p,c=pin(m,dict(format='wind-1',spans=[span('whole',0,end,2)]),metadata=md)
        f=W.adapt(m,raw,p,c);self.assertEqual(f['provenance']['hz'],[120,1]);self.assertEqual(verdict(W.check(m,raw,p,c,f)),'PASS')
        raw,p,c=pin(m,dict(format='wind-1',spans=[span('whole',0,end,0)]),metadata=md)
        self.assertEqual(verdict(W.check(m,raw,p,c)),'FAIL')
    def test_declared_ramp_only_validates_existing_ticks(self):
        for hz in (120,240,480):
            m,_=fixture(hz,1);end=m['samples_n']-1
            w=dict(format='wind-1',spans=[span(f'tick-{i}',i,i,6*i/end) for i in range(end+1)])
            md=dict(events=[dict(id='wind-ramp',kind='wind',i=[0,end],source='synthetic',reason='increasing')],ramps=[dict(id='ramp',i=[0,end],event_id='wind-ramp',source='explicit samples',start_velocity_mps=[0,0,0],end_velocity_mps=[6,0,0])])
            raw,p,c=pin(m,w,metadata=md);f=W.adapt(m,raw,p,c);self.assertEqual(len(f['samples']),end+1);self.assertEqual(f['samples'][end//2]['velocity_mps'],[3.,0.,0.]);self.assertEqual(verdict(W.check(m,raw,p,c,f)),'PASS')
            for op in ('missing','wrong','unapproved'):
                x=copy.deepcopy(w);meta=copy.deepcopy(md)
                if op=='missing':x['spans'].pop(end//2)
                elif op=='wrong':x['spans'][end//2]['speed']=4.
                else:meta['ramps']=[];meta['events']=[]
                R,P,C=pin(m,x,metadata=meta);self.assertEqual(verdict(W.check(m,R,P,C)),'FAIL')
    def test_sparse_actual_sound_fixture_not_implied_calm(self):
        m,_=fixture(240,2);w=dict(format='wind-1',spans=[span('gust',240,480,6)])
        raw,p,c=pin(m,w);self.assertEqual(verdict(W.check(m,raw,p,c)),'FAIL')
        self.assertIn('no implied calm',W.check(m,raw,p,c)[0]['observed'])
    def test_missing_overlap_order_duplicate_and_invalid_numeric(self):
        m,_=fixture(120,1);n=m['samples_n']-1
        bad=[[span('one',0,n-1,0)],[span('one',0,50,0),span('two',50,n,0)],[span('one',0,50,0),span('two',52,n,0)],[span('two',51,n,0),span('one',0,50,0)],[span('same',0,50,0),span('same',51,n,0)],[span('bool',False,n,0)],[span('fraction',0,120.,0)],[span('negative',0,n,-1)],[span('bool-speed',0,n,True)],[span('wrong-dir',0,n,4,[2,0,0])],[span('zero-dir',0,n,0,[0,0,0])],[span('bool-dir',0,n,4,[True,0,0])],[]]
        for spans in bad:
            raw,p,c=pin(m,dict(format='wind-1',spans=spans))
            with self.subTest(spans=spans):self.assertEqual(verdict(W.check(m,raw,p,c)),'FAIL')
    def test_pins_units_and_unsupported_schema(self):
        m,s,raw,p,c=gust_fixture(120)
        self.assertEqual(verdict(W.check(m,raw+b' ',p,c)),'FAIL')
        self.assertEqual(verdict(W.check(m,raw,None,c)),'NEEDS REVIEW')
        self.assertEqual(verdict(W.check(m,raw,p,None)),'NEEDS REVIEW')
        for key,value,expected in [('units','km/h','NEEDS REVIEW'),('basis','lh-zup','NEEDS REVIEW'),('between_samples','step','NEEDS REVIEW'),('span_convention','half-open','NEEDS REVIEW'),('hz',240,'FAIL'),('samples_n',True,'FAIL'),('motion_sha256','0'*64,'FAIL')]:
            C=copy.deepcopy(c);C[key]=value;P=copy.deepcopy(p);P['contract_sha256']=W.digest(C)
            with self.subTest(key=key):self.assertEqual(verdict(W.check(m,raw,P,C)),expected)
        for key in ('id','version','commit'):
            C=copy.deepcopy(c);C['source'][key]='different' if key!='commit' else 'a'*40;P=copy.deepcopy(p);P['contract_sha256']=W.digest(C);self.assertEqual(verdict(W.check(m,raw,P,C)),'FAIL')
        w=dict(format='wind-2',spans=[]);R,P,C=pin(m,w);self.assertEqual(verdict(W.check(m,R,P,C)),'NEEDS REVIEW')
    def test_no_undeclared_or_unpinned_transitions(self):
        m,s,raw,p,c=gust_fixture(120)
        for op in ('missing','wrong_event','late_event','duplicate','unchanged'):
            C=copy.deepcopy(c)
            if op=='missing':C['gusts'].pop()
            elif op=='wrong_event':C['gusts'][0]['event_id']='unknown'
            elif op=='late_event':C['events'][0]['i'][0]+=1
            elif op=='duplicate':C['gusts'].append(copy.deepcopy(C['gusts'][0]))
            else:C['gusts'][0]['at_i']+=1
            P=copy.deepcopy(p);P['contract_sha256']=W.digest(C)
            self.assertEqual(verdict(W.check(m,raw,P,C)),'FAIL',op)
    def test_tampered_output_and_no_overwrite(self):
        m,s,raw,p,c=gust_fixture(120);f=W.adapt(m,raw,p,c)
        self.assertEqual(verdict(W.check(m,raw,p,c)),'NEEDS REVIEW')
        for op in ('missing_tick','duplicate_tick','source_span','changed_velocity','changed_event','bool_tick'):
            F=copy.deepcopy(f)
            if op=='missing_tick':F['samples'].pop()
            elif op=='duplicate_tick':F['samples'][3]['i']=2
            elif op=='source_span':F['samples'][4]['source_span']='wrong'
            elif op=='changed_velocity':F['samples'][4]['velocity_mps'][0]=1
            elif op=='changed_event':F['provenance']['transitions']['events']=[]
            else:F['samples'][1]['i']=True
            with self.subTest(op=op):self.assertEqual(verdict(W.check(m,raw,p,c,F)),'FAIL')
        with self.assertRaises(W.WindError):W.attach_to_spec(s,f)
        with self.assertRaises(W.ReviewRequired):W.attach_to_spec(dict(format=A.INPUT),f)
    def test_duplicate_json_key_and_nonfinite(self):
        m,_=fixture(120,1)
        for raw in (b'{"format":"wind-1","format":"wind-1","spans":[]}',b'{"format":"wind-1","spans":[{"id":"a","i":[0,120],"speed":NaN,"direction":[1,0,0]}]}'):
            R,P,C=pin(m,raw);self.assertEqual(verdict(W.check(m,R,P,C)),'FAIL')
    def test_exact_source_bytes_clock_and_lineage(self):
        m,s,raw,p,c=gust_fixture(120);f=W.adapt(m,raw,p,c)
        self.assertEqual(f['provenance']['source'],p['source']);self.assertEqual(f['provenance']['contract_sha256'],p['contract_sha256']);self.assertEqual(f['provenance']['motion_sha256'],W.digest(m))
        self.assertEqual(W.digest(f),W.digest(W.adapt(m,raw,p,c)))
        m['samples'][0]['actors']['hero']['joints']['head'][0]+=.001
        self.assertEqual(verdict(W.check(m,raw,p,c,f)),'FAIL')

if __name__=='__main__':unittest.main(verbosity=2)
