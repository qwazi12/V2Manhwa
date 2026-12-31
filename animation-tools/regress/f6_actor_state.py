"""Synthetic actor/prop state regression; no rendering, generation or source art."""
import copy,json,math,sys,unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from world import actor_state as A


def fixture(hz=120,sec=4):
    n=round(hz*sec)+1; end=n-1
    motion=dict(format='motion-3',basis='rh-yup-m',hz=hz,samples_n=n,samples=[],presence={w:[dict(i=[0,end],state='present',reason='initial cast')] for w in ('hero','back')},objects=[dict(id='floor',static=True,transforms=[dict(p=[0,0,0],q=[1,0,0,0])]),dict(id='staff',static=True,transforms=[dict(p=[.4,1.,0],q=[1,0,0,0])])])
    offsets=dict(pelvis=[0,0,0],spine1=[0,.1,0],spine2=[0,.2,0],chest=[0,.3,0],neck=[0,.4,0],head=[0,.5,0],Lshoulder=[.15,.3,0],Rshoulder=[-.15,.3,0],Lelbow=[.25,.15,0],Relbow=[-.25,.15,0],Lwrist=[.4,0,0],Rwrist=[.4,0,0],Lhip=[.1,0,0],Rhip=[-.1,0,0],Lknee=[.1,-.4,0],Rknee=[-.1,-.4,0],Lankle=[.1,-.8,0],Rankle=[-.1,-.8,0])
    for k in range(n):
        actors={}
        for w,x,phase in (('hero',0,0),('back',1,1.5)):
            root=[x,1.,0];j={name:list(A.add(root,d)) for name,d in offsets.items()};j['chest'][1]+=.006*math.sin(2*math.pi*k/hz/3+phase)
            # Both can be at the staff origin for the authored transfer fixture.
            j['Rwrist']=[.4,1.,0]
            actors[w]=dict(root=dict(p=root,q=[1,0,0,0]),local={key:[1,0,0,0] for key in ('spine1','spine2','chest','neck','head')},joints=j)
        motion['samples'].append(dict(i=k,actors=actors))
    def state(w):return dict(i=[0,end],id=w+'-s0',state='stands watching',condition='healthy',conscious=True,intent='keeping watch',attention=dict(kind='point',point_m=[0 if w=='hero' else 1,1.5,4]),posture='standing',action='watch',source='synthetic authored plan',still_reason='watching the courtyard',breathing=True,responds_to=[])
    cast=[dict(id=w,role='background' if w=='back' else 'foreground',lifecycle=[dict(i=[0,end],present=True,reason='initial cast')],states=[state(w)]) for w in ('hero','back')]
    prop=dict(id='staff',max_speed_mps=15.,states=[dict(i=[0,end],owner='hero',mode='attached',attachment=dict(actor='hero',joint='Rwrist',offset_world_m=[0,0,0]),source='synthetic')])
    return motion,dict(format=A.INPUT,cast=cast,events=[],props=[prop],world_object_ids=['floor'],cuts=[0,end//2])


def run(m,p,v=None):return A.check(m,p,A.compile_state(m,p,v),v)
def mark_event(m,p,behavior='move',action='walk'):
    hz=m['hz']; end=m['samples_n']-1; a=hz; e=dict(id='wind-event',kind='wind',i=[a,a+hz//2],subjects=['hero'],source='synthetic',reason='gust',responses=[dict(actor='hero',window=[a,end],action=action,behavior=behavior)])
    p['events']=[e];r=p['cast'][0]['states'][0];r['i'][1]=a-1;new=copy.deepcopy(r);new.update(i=[a,end],id='hero-response',action=action,responds_to=['wind-event'],state='reacts to gust',intent='moves away');p['cast'][0]['states'].append(new)
    if behavior=='move':
        for k,row in enumerate(m['samples']):
            x=.4*max(0,(k-a)/hz);h=row['actors']['hero'];h['root']['p'][0]+=x
            for j in h['joints'].values():j[0]+=x
        m['objects'][1].update(static=False,transforms=[dict(p=r['actors']['hero']['joints']['Rwrist'].copy(),q=[1,0,0,0]) for r in m['samples']])


class ActorTests(unittest.TestCase):
    def assert_invalid(self,m,p,message,v=None):
        with self.assertRaisesRegex(A.StateError,message):A.compile_state(m,p,v)
        rows=A.check(m,p,visibility=v)
        self.assertEqual(A.verdict(rows),'FAIL',rows)
        self.assertIn(message,rows[0]['observed'])

    def test_visible_state_evidence_and_exact_digest(self):
        m,p=fixture();r=p['cast'][1]['states'][0]
        r.update(source='장면 ٣',intent='경비 중',still_reason='e\u0301coute la porte')
        out=A.compile_state(m,p)
        self.assertEqual(A.verdict(A.check(m,p,out)),'PASS')
        self.assertEqual(out['tracks'][1]['samples'][0]['state']['source'],r['source'])
        r['source']+='\u200b'
        self.assertEqual(A.verdict(A.check(m,p,out)),'FAIL') # no source normalization
        self.assertEqual(A.verdict(run(m,p)),'PASS')
        for field in ('id','state','source','intent','still_reason'):
            for value in ('\u200b'*8,'\u115f\u1160\u3164\uffa0','\u2800','\ufe0f\u034f\u2060','---',True,42,['x'],{}):
                with self.subTest(field=field,value=value):
                    old=r[field];r[field]=value
                    self.assert_invalid(m,p,'visible letter or number')
                    r[field]=old

    def test_sources_reasons_response_and_visibility(self):
        m,p=fixture();mark_event(m,p)
        self.assertEqual(A.verdict(run(m,p)),'PASS')
        event=p['events'][0];response=event['responses'][0]
        response['reason']='escaping gust'
        for row,key in ((event,'source'),(event,'reason'),(response,'reason'),
                        (p['props'][0]['states'][0],'source'),(p['cast'][0]['lifecycle'][0],'reason'),
                        (m['presence']['back'][0],'reason')):
            with self.subTest(field=key):
                old=row[key];row[key]='\u3164'
                self.assert_invalid(m,p,'visible letter or number')
                row[key]=old
        v=dict(format=A.VIS,source='camera A',motion_sha256=A.digest(m),
               actors={w:[dict(i=k,state='visible') for k in range(m['samples_n'])] for w in m['presence']})
        self.assertEqual(A.verdict(run(m,p,v)),'NEEDS REVIEW')
        v['source']='\u200d';self.assert_invalid(m,p,'visibility witness source',v)

    def test_no_fictitious_transitions_or_empty_subjects(self):
        m,p=fixture();back=p['cast'][1]
        self.assertEqual(A.verdict(run(m,p)),'PASS')
        for row,key in ((back['lifecycle'][0],'event'),(back['states'][0],'transition_event'),
                        (p['props'][0]['states'][0],'transition_event')):
            row[key]='ghost'
            self.assert_invalid(m,p,'event without')
            del row[key]
        for kind in ('enter','leave','death','recover'):
            p['events']=[dict(kind=kind,i=[1,1],id='change',subjects=[],source='scene',reason='script',responses=[])]
            self.assert_invalid(m,p,'transition needs an affected actor')

    def test_absence_reason_and_unique_event_per_edge(self):
        m,p=fixture();back=p['cast'][1];base=back['states'][0]
        back['states']=[];back['lifecycle']=[];m['presence']['back']=[]
        for a,b,ev in ((0,119,None),(120,239,'exit'),(240,359,'return'),(360,480,'depart')):
            present=ev in (None,'return')
            row=dict(i=[a,b],present=present,reason='script cue')
            if ev:
                row['event']=ev
                p['events'].append(dict(id=ev,i=[a,b],kind='enter' if present else 'leave',
                                        subjects=['back'],source='scene',reason='script cue',responses=[]))
            back['lifecycle'].append(row)
            m['presence']['back'].append(dict(i=[a,b],state='present' if present else 'absent',reason='scene cue'))
            if present:back['states'].append(dict(base,i=[a,b],id='watch-'+str(a)))
            else:
                for r in m['samples'][a:b+1]:del r['actors']['back']
        self.assertEqual(A.verdict(run(m,p)),'NEEDS REVIEW')
        gap=m['presence']['back'][1];del gap['reason']
        self.assert_invalid(m,p,'motion presence reason')
        gap['reason']='\u2060';self.assert_invalid(m,p,'motion presence reason')
        gap['reason']='away';p['events'][0]['i'][1]=480
        back['lifecycle'][-1]['event']='exit';p['events'].pop()
        self.assert_invalid(m,p,'lifecycle event reused')

    def test_inert_motion_requires_coverage_past_first_tick(self):
        m,p=fixture(sec=1);r=p['cast'][1]['states'][0]
        r.update(condition='unconscious',conscious=False,action='rest',posture='lying',
                 attention=dict(kind='none',reason='unconscious'),moved_by=dict(event='move',reason='carried away'))
        p['events']=[dict(id='move',kind='carry',i=[1,120],subjects=['back'],source='scene',reason='rescue',responses=[])]
        for row in m['samples']:
            body=row['actors']['back'];dx=.2*row['i']/120
            body['root']['p'][0]+=dx
            for point in body['joints'].values():point[0]+=dx
        self.assertEqual(A.verdict(run(m,p)),'NEEDS REVIEW')
        r['moved_by']['reason']='\u200b';self.assert_invalid(m,p,'movement reason')
        r['moved_by']['reason']='carried'
        event=p['events'][0]
        for key,value in (('subjects',['hero']),('kind','sound')):
            old=event[key];event[key]=value
            self.assert_invalid(m,p,'movement event inconsistent')
            event[key]=old
        event['i'][1]=60
        self.assertTrue(any(f['rule']=='ACT-05' and f['verdict']=='FAIL' and f['i']==[60,61] for f in run(m,p)))

    def test_native_coverage_and_calm_distinct(self):
        for hz in (120,240,480):
            with self.subTest(hz=hz):
                m,p=fixture(hz);o=A.compile_state(m,p);F=A.check(m,p,o)
                self.assertEqual(A.verdict(F),'PASS',F[:4]);self.assertEqual(len(o['tracks'][1]['samples']),m['samples_n']);self.assertEqual(o['tracks'][1]['samples'][-1]['i'],m['samples_n']-1)
                self.assertEqual(o['tracks'][1]['samples'][0]['visibility'],'unknown');self.assertTrue(o['diagnostic_only']);self.assertEqual(A.digest(o),A.digest(A.compile_state(m,p)))
    def test_background_missing_state_and_frozen(self):
        for fault in ('missing','reason','breathing','frozen'):
            m,p=fixture();r=p['cast'][1]['states'][0]
            if fault=='missing':r['i'][1]-=1
            elif fault=='reason':r.pop('still_reason')
            elif fault=='breathing':r.pop('breathing')
            else:
                for row in m['samples']:row['actors']['back']['joints']['chest'][1]=1.3
            if fault=='missing':F=A.check(m,p)
            else:F=run(m,p)
            self.assertEqual(A.verdict(F),'FAIL',fault)
    def test_cloned_motion_rejected(self):
        m,p=fixture();
        for row in m['samples']:
            a=row['actors']['hero'];b=row['actors']['back'];b['joints']={j:list(A.add(v,[1,0,0])) for j,v in a['joints'].items()}
        F=run(m,p);self.assertTrue(any(f['rule']=='ACT-06' and f['verdict']=='FAIL' for f in F),F)
    def test_event_response_and_omission(self):
        m,p=fixture();mark_event(m,p);F=run(m,p);self.assertEqual(A.verdict(F),'PASS');self.assertTrue(any(f['rule']=='ACT-03' and f['verdict']=='PASS' for f in F))
        p['events'][0]['subjects'].append('back');F=run(m,p);self.assertTrue(any(f['rule']=='ACT-03' and f['entity']=='back' and f['verdict']=='FAIL' for f in F))
    def test_event_unwitnessed_semantics_and_no_artifact(self):
        m,p=fixture();mark_event(m,p,'expression','speak');F=run(m,p);self.assertTrue(any(f['rule']=='ACT-03' and f['verdict']=='NEEDS REVIEW' for f in F));self.assertNotEqual(A.verdict(F),'PASS');self.assertEqual(A.verdict(A.check(*fixture())),'NEEDS REVIEW')
    def test_event_claim_without_motion(self):
        m,p=fixture();mark_event(m,p,'expression','walk');p['events'][0]['responses'][0]['behavior']='move';F=run(m,p);self.assertTrue(any(f['rule']=='ACT-03' and f['verdict']=='FAIL' for f in F))
    def test_appearance_disappearance_and_offscreen(self):
        m,p=fixture();o=A.compile_state(m,p);del m['samples'][70]['actors']['back'];self.assertEqual(A.verdict(A.check(m,p,o)),'FAIL')
        m,p=fixture();v=dict(format=A.VIS,source='synthetic observer',motion_sha256=A.digest(m),actors={w:[dict(i=k,state='out' if w=='back' else 'visible') for k in range(m['samples_n'])] for w in ('hero','back')})
        o=A.compile_state(m,p,v);self.assertTrue(all(r['present'] and r['location_m'] is not None for r in o['tracks'][1]['samples']));self.assertEqual(A.verdict(A.check(m,p,o,v)),'NEEDS REVIEW')
        p['cast'][1]['states'][0]['i'][1]-=1;self.assertEqual(A.verdict(A.check(m,p,o,v)),'FAIL')
    def test_explicit_leave_event_and_no_witness_review(self):
        m,p=fixture();k=240;c=p['cast'][1];end=m['samples_n']-1;c['lifecycle'][0]['i'][1]=k-1;c['lifecycle'].append(dict(i=[k,end],present=False,reason='leaves courtyard',event='exit'));c['states'][0]['i'][1]=k-1
        m['presence']['back']=[dict(i=[0,k-1],state='present',reason='cast'),dict(i=[k,end],state='absent',reason='exit')]
        for r in m['samples'][k:]:del r['actors']['back']
        p['events']=[dict(id='exit',kind='leave',i=[k,k],subjects=['back'],source='synthetic',reason='exit courtyard',responses=[])]
        F=run(m,p);self.assertEqual(A.verdict(F),'NEEDS REVIEW',F)
        c['lifecycle'][1].pop('event');self.assertEqual(A.verdict(A.check(m,p)),'FAIL')
    def test_death_injury_condition_causality(self):
        for condition,event in (('injured','injury'),('dead','death')):
            m,p=fixture();k=240;old=p['cast'][1]['states'][0];old['i'][1]=k-1;r=copy.deepcopy(old);r.update(i=[k,m['samples_n']-1],id='injured',condition=condition,conscious=condition!='dead',transition_event='incident');p['cast'][1]['states'].append(r)
            p['events']=[dict(id='incident',kind=event,i=[k,k],subjects=['back'],source='synthetic',reason='incident',responses=[])]
            F=run(m,p);self.assertEqual(A.verdict(F),'NEEDS REVIEW',F)
            r.pop('transition_event');self.assertEqual(A.verdict(A.check(m,p)),'FAIL')
    def test_root_cut_and_body_relative_jump(self):
        for kind in ('root','relative'):
            m,p=fixture();k=p['cuts'][1];a=m['samples'][k]['actors']['back']
            if kind=='root':
                a['root']['p'][0]+=1
                for j in a['joints'].values():j[0]+=1
            else:a['joints']['Lwrist'][0]+=1
            F=run(m,p);self.assertTrue(any(f['rule']=='ACT-04' and f['verdict']=='FAIL' for f in F),F)
    def test_prop_owner_attachment_and_transfer_event(self):
        m,p=fixture();r=p['props'][0]['states'][0];r['owner']='back';self.assertEqual(A.verdict(A.check(m,p)),'FAIL')
        m,p=fixture();k=240;old=p['props'][0]['states'][0];old['i'][1]=k-1;r=copy.deepcopy(old);r.update(i=[k,m['samples_n']-1],owner='back',attachment=dict(actor='back',joint='Rwrist',offset_world_m=[0,0,0]),transition_event='handoff');p['props'][0]['states'].append(r)
        p['events']=[dict(id='handoff',kind='transfer',i=[k,k],subjects=['hero','back'],source='synthetic',reason='handoff',responses=[],prop='staff',from_owner='hero',to_owner='back')]
        self.assertNotEqual(A.verdict(run(m,p)),'FAIL');p['events'][0]['to_owner']='hero';self.assertEqual(A.verdict(A.check(m,p)),'FAIL')
    def test_prop_stale_position_and_inventory(self):
        m,p=fixture();m['objects'][1]['transforms'][0]['p']=[1,1,0];F=run(m,p);self.assertTrue(any(f['rule']=='ACT-PROP' and f['verdict']=='FAIL' for f in F));m,p=fixture();p['props']=[];self.assertEqual(A.verdict(A.check(m,p)),'FAIL')
    def test_duplicate_tick_ids_stale_and_tampered_output(self):
        for fault in ('tick','cast','prop','missing_output','changed_owner','duplicate_output','stale'):
            m,p=fixture();o=A.compile_state(m,p)
            if fault=='tick':m['samples'][1]['i']=True
            elif fault=='cast':p['cast'].append(copy.deepcopy(p['cast'][0]))
            elif fault=='prop':p['props'].append(copy.deepcopy(p['props'][0]))
            elif fault=='missing_output':o['tracks'][1]['samples'].pop()
            elif fault=='changed_owner':o['props'][0]['samples'][1]['state']['owner']='back'
            elif fault=='duplicate_output':o['tracks'].append(copy.deepcopy(o['tracks'][0]))
            else:o['inputs']['motion_sha256']='0'*64
            with self.subTest(fault=fault):self.assertEqual(A.verdict(A.check(m,p,o)),'FAIL')
    def test_global_and_radius_obligations(self):
        for scope in (dict(kind='global'),dict(kind='radius',point_m=[0,1,0],radius_m=2)):
            m,p=fixture();mark_event(m,p);p['events'][0]['scope']=scope
            self.assertTrue(any(f['rule']=='ACT-03' and f['entity']=='back' and f['verdict']=='FAIL' for f in run(m,p)))
    def test_world_object_ticks_and_prop_rotation(self):
        m,p=fixture();o=A.compile_state(m,p);self.assertEqual(o['world_objects'][0]['id'],'floor');self.assertEqual(len(o['world_objects'][0]['samples']),m['samples_n']);self.assertEqual(o['props'][0]['samples'][0]['rotation_wxyz'],[1.,0.,0.,0.])
        m['objects'][0]['transforms']=[];self.assertEqual(A.verdict(A.check(m,p,o)),'FAIL')
    def test_inert_background_not_required_to_breathe_or_mimic(self):
        m,p=fixture();b=p['cast'][1]['states'][0];b.update(condition='unconscious',conscious=False,attention=dict(kind='none',reason='unconscious'),action='rest',posture='lying');b.pop('still_reason');b.pop('breathing')
        for row in m['samples']:row['actors']['back']['joints']['chest'][1]=1.3
        self.assertEqual(A.verdict(run(m,p)),'NEEDS REVIEW') # semantic condition, no frozen-body failure
        for row in m['samples'][60:]:
            a=row['actors']['back'];i=row['i'];dx=.2*(i-59)/m['hz'];a['root']['p'][0]+=dx
            for j in a['joints'].values():j[0]+=dx
        self.assertTrue(any(f['rule']=='ACT-05' and f['verdict']=='FAIL' for f in run(m,p)))
    def test_short_calm_without_witness_not_pass(self):
        m,p=fixture(sec=.25)
        for row in m['samples']:row['actors']['back']['joints']['chest'][1]=1.3
        self.assertEqual(A.verdict(run(m,p)),'NEEDS REVIEW')
    def test_response_claim_cannot_start_before_event(self):
        m,p=fixture();mark_event(m,p);a,b=p['cast'][0]['states'];a['i'][1]-=1;b['i'][0]-=1
        self.assertEqual(A.verdict(A.check(m,p)),'FAIL')
    def test_json_roundtrip(self):
        m,p=fixture();o=A.compile_state(m,p);self.assertEqual(A.verdict(A.check(m,p,json.loads(json.dumps(o)))),'PASS')

if __name__=='__main__':unittest.main(verbosity=2)
