"""Synthetic native air tests; no artist, provider, renderer or file media used."""
import copy,json,math,sys,unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from world import motion3_air as A


def fixture(hz=120,sec=4,wind=True,moving=True):
    n=round(hz*sec)+1
    M=dict(format='motion-3',basis='rh-yup-m',hz=hz,samples_n=n,samples=[dict(i=i,actors={'hero':{'joints':{'head':[.2*i/hz if moving else 0,1.55,0], 'chest':[.2*i/hz if moving else 0,1.1,0]}}}) for i in range(n)],objects=[dict(id='deck',static=True,transforms=[dict(p=[0,0,0],q=[1,0,0,0])])],surfaces=[dict(id='deck-top',object='deck',local=[[-20,0,-20],[-20,0,20],[20,0,20],[20,0,-20]])])
    # A continuous triangular gust, independently sampled at each rate.
    def u(t): return 0 if not wind else 6*max(0,min(t*2,1.,(1.5-t)*2))
    W=dict(source='synthetic field',samples=[dict(i=i,velocity_mps=[u(i/hz),0,0]) for i in range(n)])
    E=lambda factor:dict(source='synthetic exposure',samples=[dict(i=i,factor=factor) for i in range(n)])
    def tether(id,kind,j,m,ex=1):
        return dict(id=id,kind=kind,mode='tether',material_source='synthetic SI',mass_kg=m,drag_kg_s=.08,exposure=E(ex),anchor=dict(actor='hero',joint=j),length_m=.25,rest_world=[0,-1,0],stiffness_N_m=.4,damping_kg_s=.12,initial_tip_offset_m=[0,-.25,0],initial_tip_velocity_mps=[.2 if moving else 0,0,0])
    ents=[tether('hair-a','hair','head',.02),tether('robe-a','cloth','chest',.06),tether('leaf-a','leaf','head',.02,0),dict(id='dust-001',kind='dust',mode='free',material_source='synthetic SI',mass_kg=.001,drag_kg_s=.005,exposure=E(1),initial_position_m=[0,.35,0],initial_velocity_mps=[0,0,0],settle_surface='deck-top',settle_contact=dict(model='inelastic_stop',source='synthetic authored constraint')),dict(id='dust-002',kind='dust',mode='free',material_source='synthetic SI',mass_kg=.001,drag_kg_s=.005,exposure=E(1),initial_position_m=[.3,.65,0],initial_velocity_mps=[0,0,0],settle_surface='deck-top',settle_contact=dict(model='inelastic_stop',source='synthetic authored constraint')),dict(id='wall',kind='rigid',mode='rigid',position_m=[2,0,0],material_source='synthetic rigid fixture')]
    return M,dict(format=A.INPUT,gravity_mps2=[0,-9.81,0],field=W,entities=ents)


def tr(o,id): return next(t for t in o['tracks'] if t['id']==id)['samples']
def verdict(f): return 'FAIL' if any(x['verdict']=='FAIL' for x in f) else 'NEEDS REVIEW' if any(x['verdict']=='NEEDS REVIEW' for x in f) else 'PASS'
def offset(r):return A.sub(r['points_m'][1],r['points_m'][0])


class AirTests(unittest.TestCase):
    def test_native_rates_and_deterministic_json(self):
        vals=[]
        for hz in (120,240,480):
            m,s=fixture(hz,2); o=A.simulate(m,s)
            self.assertEqual(o['samples_n'],2*hz+1)
            self.assertEqual([r['i'] for r in tr(o,'hair-a')],list(range(2*hz+1)))
            self.assertEqual(verdict(A.check(m,s,o)),'PASS')
            self.assertEqual(A.digest(o),A.digest(A.simulate(m,s)))
            vals.append(tr(o,'hair-a')[hz]['points_m'][1][0])
        self.assertLess(max(vals)-min(vals),.002)

    def test_moving_anchor_and_length(self):
        m,s=fixture(); o=A.simulate(m,s)
        for t in ('hair-a','robe-a','leaf-a'):
            joint='chest' if t=='robe-a' else 'head'
            for k,r in enumerate(tr(o,t)):
                self.assertEqual(r['points_m'][0],m['samples'][k]['actors']['hero']['joints'][joint])
                self.assertAlmostEqual(A.norm(offset(r)),.25,places=10)

    def test_gust_direction_mass_shelter_settle(self):
        m,s=fixture(moving=False); o=A.simulate(m,s)
        h,r,l=[tr(o,x) for x in ('hair-a','robe-a','leaf-a')]
        self.assertGreater(offset(h[90])[0],0)
        self.assertGreater(offset(h[90])[0],offset(r[90])[0])
        self.assertAlmostEqual(offset(l[90])[0],0,places=8)
        peak=max(offset(x)[0] for x in h)
        self.assertLess(abs(offset(h[-1])[0]),peak*.05)
        self.assertEqual(o['wind_events'],[dict(i=[1,179],kind='wind')])

    def test_calm_not_same_as_no_physics(self):
        m,s=fixture(wind=False,moving=False); o=A.simulate(m,s)
        self.assertEqual(o['wind_events'],[])
        for e in ('hair-a','robe-a','leaf-a','wall'):
            rows=tr(o,e); self.assertEqual(rows[0]['points_m'],rows[-1]['points_m'])
        # A free airborne grain still falls in calm air, so AIR-07 blanket
        # no-motion assumption is not used by this adapter.
        d=tr(o,'dust-001'); self.assertEqual(d[0]['state'],'airborne'); self.assertEqual(d[-1]['state'],'settled')
        self.assertGreater(d[0]['points_m'][0][1],d[-1]['points_m'][0][1])

    def test_dust_persists_lands_and_rigid_fixed(self):
        m,s=fixture(); o=A.simulate(m,s)
        for eid in ('dust-001','dust-002'):
            rows=tr(o,eid); land=next(i for i,r in enumerate(rows) if r['state']=='settled'); self.assertGreater(land,0)
            self.assertTrue(all(r['points_m']==rows[land]['points_m'] for r in rows[land:]))
            self.assertEqual(rows[-1]['points_m'][0][1],0)
        self.assertNotEqual(tr(o,'dust-001')[-1]['points_m'],tr(o,'dust-002')[-1]['points_m'])
        self.assertTrue(all(r['points_m']==[[2.,0.,0.]] for r in tr(o,'wall')))

    def test_finite_support_no_infinite_floor(self):
        m,s=fixture(sec=2,wind=False); e=s['entities'][3]; e['initial_position_m']=[21,.35,0]
        o=A.simulate(m,s); rows=tr(o,'dust-001'); self.assertEqual(rows[-1]['state'],'airborne'); self.assertLess(rows[-1]['points_m'][0][1],0)

    def test_upward_flow_relifts_same_grain(self):
        m,s=fixture(sec=4,wind=False,moving=False); e=s['entities'][3]; e['initial_position_m']=[0,0,0]
        for r in s['field']['samples']:
            if 12<=r['i']<=120:r['velocity_mps']=[0,6,0]
        o=A.simulate(m,s); rows=tr(o,'dust-001'); self.assertEqual(rows[0]['state'],'settled'); self.assertTrue(any(r['state']=='airborne' for r in rows[12:180])); self.assertEqual(rows[-1]['state'],'settled'); self.assertEqual(len(rows),m['samples_n'])

    def test_explicit_zero_drag_ballistic(self):
        m,s=fixture(sec=1); e=s['entities'][3]; e.update(drag_kg_s=0,initial_position_m=[0,20,0],settle_surface=None,no_surface_reason='high altitude diagnostic')
        o=A.simulate(m,s); self.assertAlmostEqual(tr(o,'dust-001')[-1]['points_m'][0][1],20-9.81/2,places=8); self.assertEqual(tr(o,'dust-001')[-1]['points_m'][0][0],0)

    def test_invalid_inputs_and_missing_material_review(self):
        m,s=fixture(sec=1)
        for key in ('mass_kg','drag_kg_s','length_m','stiffness_N_m','damping_kg_s','rest_world','material_source','exposure'):
            d=copy.deepcopy(s); del d['entities'][0][key]
            with self.subTest(key=key): self.assertEqual(verdict(A.check(m,d)), 'NEEDS REVIEW')
        for key,value in (('mass_kg',0),('mass_kg',True),('drag_kg_s',-1),('damping_kg_s',-2),('rest_world',[0,2,0]),('length_m',0)):
            d=copy.deepcopy(s); d['entities'][0][key]=value
            with self.subTest(key=key,value=value): self.assertEqual(verdict(A.check(m,d)), 'FAIL')
        d=copy.deepcopy(s); d['entities'][0]['exposure']['samples'][0]['factor']=1.1
        self.assertEqual(verdict(A.check(m,d)),'FAIL')

    def test_missing_duplicate_ticks_and_ids_input(self):
        m,s=fixture(sec=1)
        for key in ('missing_wind','missing_exposure','duplicate_tick','bool_tick','duplicate_id','missing_anchor','missing_motion_terminal'):
            M=copy.deepcopy(m); S=copy.deepcopy(s)
            if key=='missing_wind': S['field']['samples'].pop()
            elif key=='missing_exposure': S['entities'][0]['exposure']['samples'].pop(5)
            elif key=='duplicate_tick': S['field']['samples'][5]['i']=4
            elif key=='bool_tick': S['field']['samples'][1]['i']=True
            elif key=='duplicate_id': S['entities'][1]['id']=S['entities'][0]['id']
            elif key=='missing_anchor': del M['samples'][7]['actors']['hero']['joints']['head']
            else: M['samples'].pop()
            with self.subTest(key=key): self.assertEqual(verdict(A.check(M,S)),'FAIL')

    def test_bad_output_coverage_and_stale(self):
        m,s=fixture(sec=1); o=A.simulate(m,s)
        for tag in ('missing_id','duplicate_grain','missing_tick','duplicate_tick','bool_tick','stale','missing_terminal','changed_event','bool_rate','bool_flag','extra_field'):
            d=copy.deepcopy(o)
            if tag=='missing_id':d['tracks'].pop()
            elif tag=='duplicate_grain':d['tracks'].append(copy.deepcopy(d['tracks'][3]))
            elif tag=='missing_tick':d['tracks'][0]['samples'].pop(5)
            elif tag=='duplicate_tick':d['tracks'][0]['samples'][5]['i']=4
            elif tag=='bool_tick':d['tracks'][0]['samples'][1]['i']=True
            elif tag=='stale':d['inputs']['spec_sha256']='0'*64
            elif tag=='missing_terminal':d['tracks'][0]['samples'].pop()
            elif tag=='changed_event':d['wind_events']=[]
            elif tag=='bool_rate':d['hz'][1]=True
            elif tag=='bool_flag':d['diagnostic_only']=1
            else:d['release']=True
            with self.subTest(tag=tag):self.assertEqual(verdict(A.check(m,s,d)),'FAIL')

    def test_wrong_anchor_and_direction_and_instant_settle(self):
        m,s=fixture(); o=A.simulate(m,s)
        for tag in ('failed_anchor','wrong_direction','instant_settle','rigid_moved','grain_swapped'):
            d=copy.deepcopy(o)
            if tag=='failed_anchor':tr(d,'hair-a')[4]['points_m'][0][0]+=.03
            elif tag=='wrong_direction':
                r=tr(d,'hair-a')[60]; a,p=r['points_m']; p[0]=2*a[0]-p[0]
            elif tag=='instant_settle':
                r=tr(d,'dust-001')[1]; r['state']='settled'; r['points_m'][0][1]=0; r['velocities_mps'][0]=[0,0,0]
            elif tag=='rigid_moved':tr(d,'wall')[11]['points_m'][0][0]+=1
            else:tr(d,'dust-002')[11]['points_m']=tr(d,'dust-001')[11]['points_m']
            with self.subTest(tag=tag): self.assertEqual(verdict(A.check(m,s,d)),'FAIL')

    def test_calm_invented_motion_and_unjudged(self):
        m,s=fixture(sec=1,wind=False,moving=False); o=A.simulate(m,s)
        tr(o,'hair-a')[30]['points_m'][1][0]+=.01
        self.assertEqual(verdict(A.check(m,s,o)),'FAIL')
        self.assertEqual(verdict(A.check(m,s)),'NEEDS REVIEW')

    def test_missing_surface_contact_and_wrong_basis(self):
        m,s=fixture(sec=1); del s['entities'][3]['settle_contact']
        self.assertEqual(verdict(A.check(m,s)),'NEEDS REVIEW')
        m,s=fixture(sec=1); m['basis']='unknown'
        self.assertEqual(verdict(A.check(m,s)),'FAIL')

    def test_weak_drag_stable(self):
        p,v=A.free_step((0.,2.,0.),(0.,0.,0.),(0.,-9.81,0.),(4.,0.,0.),1.,1e-15,1.)
        self.assertAlmostEqual(p[1],2-9.81/2,places=10)
        self.assertAlmostEqual(v[1],-9.81,places=10)
        self.assertAlmostEqual(p[0],0,places=10)

    def dust_fixture(self,hz,sec):
        m,s=fixture(hz,sec,wind=False,moving=False); e=s['entities'][3]; s['entities']=[e]
        return m,s,e

    def test_true_ballistic_near_edge_paired_rates(self):
        # Independent ballistic root t=sqrt(2h/g), not the solver's bracket.
        h=9.81/(2*960**2); hit=math.sqrt(2*h/9.81)
        for hz in (120,240,480,2400,4800):
            for x,v in ((19.99,4),(19.997,4),(20.003,-4),(20.01,-4)):
                with self.subTest(hz=hz,x=x,v=v):
                    m,s,e=self.dust_fixture(hz,1/120)
                    e.update(initial_position_m=[x,h,0],initial_velocity_mps=[v,0,0],drag_kg_s=0)
                    o=A.simulate(m,s); r=tr(o,'dust-001')[-1]; exact=x+v*hit
                    if exact<20:
                        self.assertEqual(r['state'],'settled'); self.assertAlmostEqual(r['points_m'][0][0],exact,places=9); self.assertEqual(r['points_m'][0][1],0)
                    else:
                        self.assertEqual(r['state'],'airborne'); self.assertAlmostEqual(r['points_m'][0][0],x+v/120,places=9)
                        self.assertAlmostEqual(r['points_m'][0][1],h-9.81/(2*120**2),places=9)
                    self.assertEqual(verdict(A.check(m,s,o)),'PASS')

    def test_true_ballistic_long_edge_pair(self):
        t=32.5/480; h=9.81*t*t/2
        for x,v in ((19.18755,12),(20.81245,-12)):
            m,s,e=self.dust_fixture(240,1); e.update(initial_position_m=[x,h,0],initial_velocity_mps=[v,0,0],drag_kg_s=0)
            r=tr(A.simulate(m,s),'dust-001')[-1]; exact=x+v*t
            self.assertEqual(r['state'],'settled' if exact<20 else 'airborne')
            self.assertAlmostEqual(r['points_m'][0][0],exact if exact<20 else x+v,places=8)

    def test_drag_interior_turn_contact_and_remaining_lift(self):
        # Independent closed-form drag, bracket root on known descending part.
        rate=1000.; term=4-9.81/rate; vy=-2.; vx=4.; total=1/120
        tmin=math.log((2+term)/term)/rate
        def y(t,y0):return y0+term*t+(vy-term)*(1-math.exp(-rate*t))/rate
        for y0 in (.00025,.0005):
            if y(tmin,y0)<0:
                lo,hi=0.,tmin
                for _ in range(80):
                    mid=(lo+hi)/2
                    if y(mid,y0)>0:lo=mid
                    else:hi=mid
                hit=(lo+hi)/2; xx=vx*(1-math.exp(-rate*hit))/rate
                yy=term*((total-hit)-(1-math.exp(-rate*(total-hit)))/rate)
            else:
                xx=vx*(1-math.exp(-rate*total))/rate; yy=y(total,y0)
            for hz in (120,240,480,2400,4800):
                for floor in (False,True):
                    with self.subTest(y=y0,hz=hz,floor=floor):
                        m,s,e=self.dust_fixture(hz,total)
                        e.update(mass_kg=1e-6,drag_kg_s=.001,initial_position_m=[0,y0,0],initial_velocity_mps=[vx,vy,0])
                        if not floor:e.update(settle_surface=None,no_surface_reason='independent free control');e.pop('settle_contact')
                        for row in s['field']['samples']:row['velocity_mps']=[0,4,0]
                        o=A.simulate(m,s); r=tr(o,'dust-001')[-1]; p=r['points_m'][0]
                        ex,ey=(xx,yy) if floor else (vx*(1-math.exp(-rate*total))/rate,y(total,y0))
                        self.assertEqual(r['state'],'airborne'); self.assertAlmostEqual(p[0],ex,places=9); self.assertAlmostEqual(p[1],ey,places=9)
                        self.assertEqual(verdict(A.check(m,s,o)),'PASS')

    def test_edge_uncertainty_requires_review(self):
        m,s,e=self.dust_fixture(480,1/120); t=1/960
        e.update(initial_position_m=[20-4*t,9.81*t*t/2,0],initial_velocity_mps=[4,0,0],drag_kg_s=0)
        self.assertEqual(verdict(A.check(m,s)), 'NEEDS REVIEW')
        with self.assertRaises(A.ReviewRequired): A.simulate(m,s)

    def test_simple_convex_polygon_not_pentagram_or_repeat(self):
        verts=[[math.cos(2*math.pi*k/5),0,-math.sin(2*math.pi*k/5)] for k in range(5)]
        for order,expected in (([0,1,2,3,4],'PASS'),([0,2,4,1,3],'FAIL'),([0,1,1,3,4],'FAIL'),([0,1,3,2,4],'FAIL')):
            m,s,e=self.dust_fixture(120,1); m['surfaces'][0]['local']=[verts[k] for k in order]
            if expected=='PASS': self.assertEqual(verdict(A.check(m,s,A.simulate(m,s))),'PASS')
            else:self.assertEqual(verdict(A.check(m,s)),expected)

    def test_tether_tolerance_consistent(self):
        for delta in (0,5e-10,5e-7,2e-6):
            m,s=fixture(120,1/120);s['entities']=s['entities'][:1];s['entities'][0]['initial_tip_offset_m'][1]-=delta
            if delta<=A.LENGTH_TOL:self.assertEqual(verdict(A.check(m,s,A.simulate(m,s))),'PASS')
            else:self.assertEqual(verdict(A.check(m,s)),'FAIL')

    def test_extreme_time_scale_structured_verdict(self):
        for mass,expected in ((1e-3,'NEEDS REVIEW'),(1e-320,'NEEDS REVIEW')):
            m,s,e=self.dust_fixture(120,1/120); e.update(mass_kg=mass,drag_kg_s=1e5)
            self.assertEqual(verdict(A.check(m,s)),expected)
        self.assertEqual(verdict(A.check(m,s,{})),'NEEDS REVIEW')
        with self.assertRaises(A.ReviewRequired): A.simulate(m,s)

    def test_renderer_json_roundtrip(self):
        m,s=fixture(sec=1); o=A.simulate(m,s)
        self.assertEqual(verdict(A.check(m,s,json.loads(json.dumps(o)))),'PASS')
        self.assertEqual(o['tracks'][0]['provenance']['material_source'],'synthetic SI')
        self.assertEqual(o['tracks'][0]['provenance']['anchor'],dict(actor='hero',joint='head'))
        o['tracks'][0]['provenance']['material_source']='unbound guess'
        self.assertEqual(verdict(A.check(m,s,o)),'FAIL')

    def test_invisible_labels_never_produce_tracks_or_replay_pass(self):
        for label in ('\u200b'*8,'\u115f\u1160\u3164\uffa0','\u2800\ufe0f\u034f\U000e0100','...'):
            for target in ('material','field','exposure','contact','no_floor','entity'):
                m,s,e=self.dust_fixture(120,1/120)
                if target=='material':e['material_source']=label
                elif target=='field':s['field']['source']=label
                elif target=='exposure':e['exposure']['source']=label
                elif target=='contact':e['settle_contact']['source']=label
                elif target=='no_floor':
                    e.update(settle_surface=None,no_surface_reason=label);e.pop('settle_contact')
                else:e['id']=label
                with self.subTest(label=repr(label),target=target):
                    with self.assertRaisesRegex(A.AirError,'visible'):A.simulate(m,s)
                    self.assertEqual(verdict(A.check(m,s,{})),'FAIL')

    def test_multilingual_provenance_preserves_exact_input(self):
        m,s,e=self.dust_fixture(120,1/120)
        label='한지 \u200d e\u0301';e['material_source']=label
        before=A.digest(s);out=A.simulate(m,s)
        self.assertEqual(out['tracks'][0]['provenance']['material_source'],label)
        self.assertEqual(out['inputs']['spec_sha256'],before)
        self.assertTrue(out['diagnostic_only'])
        self.assertEqual(verdict(A.check(m,s,out)),'PASS')

if __name__=='__main__': unittest.main(verbosity=2)
