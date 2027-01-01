"""Actual two original native loaded-gait fixtures, metadata only; no audio."""
import copy,json,sys,tempfile,unittest
from pathlib import Path
R=Path(__file__).resolve().parents[1];sys.path[:0]=[str(R/'regress'),str(R/'studio'),str(R)]
from f6_prop_carry import source
import f6_motion as F
from finish import sound_world_events as W,sound_editorial as E,reviewed_sound as Q,sound_assets as A
from world import source_state_effects as SSE,wind_adapter as WA

class Tests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp=tempfile.TemporaryDirectory();cls.h=Path(cls.tmp.name);cls.data=[]
        for k in (0,1):
            st,rig,p,l,w=source(k,cls.h)
            m,why=F.S.solve(st,{st['people'][0]['skeleton']:rig});assert m is not None,why
            _,es,ac,_=SSE.event_map(p['source'],p,None)
            cls.data.append((p,st,m,es,ac,json.loads(Path(rig).read_bytes())))
    @classmethod
    def tearDownClass(cls):cls.tmp.cleanup()
    def ledger(self,rec,spoken=False):
        p,st,m,es,ac,sk=rec
        I=dict(format='audio-intent-1',narration='spoken' if spoken else 'wordless',effects=True,reason='original diagnostic')
        S=E.SH.derive(p,st,m,I)
        if spoken:S['narration']=[dict(id='original',text='source fixture words',i=[0,m['samples_n']-1])]
        raw=E.W.canon(dict(format='wind-1',spans=[dict(id='calm',i=[0,m['samples_n']-1],speed=0.,direction=[1,0,0])]))
        pin=dict(id='fixture',version='1',commit='a'*40,sha256=E.W.sha(raw))
        contract=dict(format=WA.CONTRACT,source=pin,motion_sha256=WA.digest(m),units='m/s',basis='rh-yup-m',hz=m['hz'],samples_n=m['samples_n'],span_convention='inclusive-native-partition',between_samples='linear-native-explicit',events=[],gusts=[],ramps=[])
        wind=dict(raw=raw,pin=dict(source=pin,contract_sha256=WA.digest(contract)),contract=contract)
        skels={next(iter(m['skeletons'])):sk};ms=E.W.sha(E.W.canon(m));sp=E.SP.build(m,S,wind,skels,ms)
        return E.build_ledger(p['source'],p,None,st,m,S,I,sp,ms,wind,skels)
    def test_two_actual_loaded_carries(self):
        for rec in self.data:
            ed=self.ledger(rec);x=next(q for q in ed['source_events'] if q['verb']=='carry');r=x['carry'];pc=ed['controlled_placements'][0]
            self.assertEqual(len(pc['source_events']),6);self.assertEqual(len(pc['native_object_events']),8)
            self.assertEqual(len(x['candidate_cues']),len(r['steps']));self.assertGreater(len(r['steps']),0)
            self.assertEqual(ed['samples_per_channel'],480000);self.assertFalse(ed['production_eligible'])
            cs={c['id']:c for c in ed['cues']};self.assertTrue(all(cs[i]['kind']=='footstep' for i in x['candidate_cues']))
            self.assertTrue(all(cs[i]['cause']['id'] not in pc['nonbearing_contact_ids'] for i in x['candidate_cues']))
            tasks=Q.obligations(ed,{},A.bind(ed,{},[]));self.assertEqual(next(t['allowed'] for t in tasks if t['id']=='source:'+x['id']),[])
            print(x['actor'],r['scope'],r['steps'],r['ground_material'],[(i,cs[i]['status']) for i in x['candidate_cues']])
    def test_source_route_material_and_contact_mutations(self):
        for p,st,m,es,ac,sk in self.data:
            for fault in ('route','ground_material','contact_missing','carry_event','carry_state'):
                q=copy.deepcopy(m);g=next(iter(q['supported_grips'].values()));tr=g['transport'];a,b=tr['phases']['carry']
                if fault=='route':tr['route']['goal_xz'][1]+=.1
                elif fault=='ground_material':next(x for x in q['surfaces'] if x['id']==tr['route']['ground_surface'])['material']='foreign'
                elif fault=='contact_missing':q['contacts']=[x for x in q['contacts'] if not(x['a']['actor']==g['actor'] and x['a']['patch'] in ('Lsole','Rsole') and a<=x['i']['acquire']<b)]
                elif fault=='carry_event':next(x for x in q['things'][g['object']]['events'] if x['kind']=='prop_carry_started')['i']+=1
                else:next(x for x in q['state'][g['actor']] if x.get('request')==tr['carry_request'])['action']='wait'
                with self.subTest(fault=fault),self.assertRaises(ValueError):W.controlled_placements(p,st,q,es,ac)
class MetadataControl(unittest.TestCase):
    def test_exact_binding_required(self):
        # Independently authored inert records only: not an asserted real
        # surface, original sound file, source-rights or actual listening.
        carry=dict(source_event='src',request='req',scope=[100,300],sample_scope=[20000,60000],ground_material='stone',steps=[dict(contact='left',native_i=120,sample=24000),dict(contact='right',native_i=200,sample=40000)])
        cp=dict(id='cp',carry=carry,status='NO_IMPULSE_IN_SUPPORTED_NUMERIC_MODEL',explicit_sound_lexical_guard=False,source_events=['src'],native_object_events=[],nonbearing_contact_ids=[])
        x=dict(id='src',action='req',actor='test',family='controlled_carry',native_window=carry['scope'],sample_window=carry['sample_scope'],candidate_cues=['leftcue','rightcue'],controlled_placement='cp',carry=carry,status='HOLD')
        cues=[dict(id=z['contact']+'cue',kind='footstep',cause=dict(type='contact',id=z['contact']),actor='test',material='stone',native_i=z['native_i'],samples=[z['sample'],z['sample']+4800],status='CANDIDATE_EXACT_CAUSE',voice_overlap=[],reasons=[]) for z in carry['steps']]
        ed=dict(format='sound-editorial-1',authority='SOURCE_AND_NATIVE_EDITORIAL_WORK_ORDERS_ONLY',sample_rate=48000,rates=[24,48,60],samples_per_channel=96000,cues=cues,source_events=[x],controlled_placements=[cp],unheard=[],environment=[],object_events=[],voice_slots=[])
        ref=lambda i:dict(id=i,version=1,fp='a'*64,sha256='b'*64)
        asset=dict(id='inert',blob=ref('blob'),rights=ref('rights'),rights_record=dict(format='local-sfx-rights-1',asset_sha256='b'*64,proof=ref('proof'),attribution=None),**{'class':'footstep'},material='stone',onset_sample=100,duration_samples=9600,measured_pcm=dict(samples_per_channel=9600),issues=[])
        asset['attribution_requirement']=A.attribution_record(asset)
        assets={'inert':asset};assign=[dict(cue=c['id'],asset='inert',asset_offset_samples=100) for c in cues]
        def allowed(e,ass):return next(t['allowed'] for t in Q.obligations(e,assets,A.bind(e,assets,ass)) if t['id']=='source:src')
        self.assertEqual(allowed(ed,assign),['SOURCE_CONTROLLED_CARRY_WITH_EXACT_FOOTSTEP_BINDINGS'])
        self.assertEqual(allowed(ed,assign[:-1]),[])
        for fault in ('scope','missing','duplicate','material','voice','onset','lexical'):
            q=copy.deepcopy(ed);aa=copy.deepcopy(assign);z=q['source_events'][0]
            if fault=='scope':z['sample_window']=[0,60000]
            elif fault=='missing':z['candidate_cues'].pop()
            elif fault=='duplicate':z['candidate_cues'][1]=z['candidate_cues'][0]
            elif fault=='material':q['cues'][0]['material']='wood'
            elif fault=='voice':q['cues'][0]['voice_overlap']=['narrator']
            elif fault=='onset':aa[0]['asset_offset_samples']+=1
            else:z['source_acoustic_holds']=['source-acoustics:u']
            if fault=='scope':
                with self.assertRaises(ValueError):allowed(q,aa)
            else:self.assertEqual(allowed(q,aa),[],fault)
if __name__=='__main__':unittest.main()
