"""Actual unrelated original source/native metadata, recut and library tests.
Inert local source refs only. No audio reads, media, keys or signatures.
"""
import copy,json,sys,tempfile,unittest
from pathlib import Path
from unittest.mock import patch
R=Path(__file__).resolve().parents[1];sys.path[:0]=[str(R),str(R/'regress'),str(R/'studio')]
from finish import sound_event_reuse as U,sound_editorial as E,sound_assets as A
from f6_motion import fixture,numeric_skeleton,S,ST
from plan import planner,story
from world import wind_adapter as WA
from manifest import Manifest

def actual(root,text,seconds):
    root.mkdir();p,l,stage=fixture(0,text)
    if seconds!=3:
        p=planner.make(story.text_source(text),seconds=seconds);stage=ST.from_plan(p,l)
    path=numeric_skeleton(root,'tall');motion,why=S.solve(stage,{'tall':path});assert motion is not None,why
    intent=dict(format='audio-intent-1',narration='wordless',effects=True,reason='original numeric diagnostic')
    shots=E.SH.derive(p,stage,motion,intent);raw=E.W.canon(dict(format='wind-1',spans=[dict(id='calm',i=[0,motion['samples_n']-1],speed=0.,direction=[1,0,0])]))
    m=Manifest(root/'manifest.json',project='original metadata work')
    def put(i,k,d,parents=(),raw=None):
        f=root/(i+'.json');f.write_bytes(raw if raw is not None else E.W.canon(d));return m.register(i,k,f.name,parents=parents)
    put('source','story-source',p['source']);put('reading','story-reading',story.OfflineReader().read(p['source']),['source']);put('plan','plan-2',p,['source','reading']);put('stage','stage',stage,['plan']);put('skeleton','skeleton',None,raw=Path(path).read_bytes());ms=put('motion','motion',motion,['stage','skeleton'])['sha256'];put('intent','audio-intent',intent);put('shots','shot-plan',shots,['plan','stage','motion','intent'])
    w=put('wind-source','wind-source',None,['motion'],raw=raw);src=dict(id='wind-source',version=str(w['version']),commit='a'*40,sha256=w['sha256'])
    contract=dict(format=WA.CONTRACT,source=src,motion_sha256=WA.digest(motion),units='m/s',basis='rh-yup-m',hz=motion['hz'],samples_n=motion['samples_n'],span_convention='inclusive-native-partition',between_samples='linear-native-explicit',events=[],gusts=[],ramps=[])
    wp=dict(source=src,contract_sha256=WA.digest(contract));wind=dict(raw=raw,pin=wp,contract=contract)
    put('wind-contract','wind-contract',contract,['motion','wind-source']);put('wind-pin','wind-pin',dict(format='wind-adapter-pin-1',pin=wp),['wind-source','wind-contract']);put('wind-field','wind-field',E.SP.wind_field(motion,wind),['wind-source','wind-contract','wind-pin','motion'])
    sk={p['characters'][0]['id']:json.loads(Path(path).read_bytes())};sound=E.SP.build(motion,shots,wind,sk,ms);put('sound','sound-plan',sound,['motion','shots','wind-source','wind-contract','wind-pin','wind-field','skeleton'])
    refs={i:dict(id=i,kind=a['kind'],version=a['version'],fp=a['fp'],sha256=a['sha256']) for i,a in m.d['artifacts'].items()};snap=U.native_snapshot(m,refs);idx,ed=U.index(snap)
    return m,snap,idx,ed

def pin(m,i):return {k:m.d['artifacts'][i][k] for k in ('id','version','fp','sha256')}

class Cases(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp=tempfile.TemporaryDirectory();root=Path(cls.tmp.name).resolve()
        cls.old=actual(root/'old','A guard walks along a stone corridor.',3)
        cls.cut=actual(root/'cut','A guard walks along a stone corridor.',4)
        cls.moved=actual(root/'moved','A guard walks along a stone corridor.',3.08333333333333)
        cls.other=actual(root/'other','A clerk walks along a stone corridor.',3)
        cls.m,_,idx,ed=cls.old
        # Inert non-audio files only, with registered metadata refs. No
        # representation of these bytes as valid PCM/rights/approval.
        m=cls.m
        for i,k in (('blob','local-sfx-source'),('rights','data'),('proof','data')):
            f=m.path.parent/(i+'.txt');f.write_text('inert '+i+' metadata negative');m.register(i,k,f.name)
        asset=dict(id='LibraryStone',blob=pin(m,'blob'),rights=pin(m,'rights'),rights_record=dict(format='local-sfx-rights-1',asset_sha256=pin(m,'blob')['sha256'],attribution=None,proof=pin(m,'proof')),class_='footstep',material=ed['cues'][0]['material'],duration_samples=9600,onset_sample=100,measured_pcm=dict(samples_per_channel=9600,channels=1),issues=[],supplied_by='inert original metadata fixture',original_locator='fixture only',acquired_on='2026-12-31')
        asset['class']=asset.pop('class_');asset['attribution_requirement']=A.attribution_record(asset);self_assets={asset['id']:asset}
        rows=A.bind(ed,self_assets,[dict(cue=q['id'],asset=asset['id'],asset_offset_samples=100) for q in ed['cues']])
        cls.arc=U.archive_data(idx,ed,[asset],rows,dict(prior_metadata_approval_not_claimed=True))
        cls.cat=asset;cls.asset_ids=['blob','rights','proof']
    @classmethod
    def tearDownClass(cls):cls.tmp.cleanup()

    def test_actual_unrelated_sources_and_real_recut(self):
        _,_,old,_=self.old;_,_,cut,_=self.cut;_,_,other,_=self.other;_,_,moved,_=self.moved
        self.assertEqual(old['samples_per_channel'],144000);self.assertEqual(cut['samples_per_channel'],192000);self.assertEqual(other['samples_per_channel'],144000)
        self.assertEqual(old['source_edition'],cut['source_edition']);self.assertEqual(old['source_edition'],moved['source_edition']);self.assertNotEqual(old['source_edition'],other['source_edition'])
        self.assertTrue(old['rows'] and other['rows']);self.assertTrue(all(x['status']=='EXACT_SOURCE_NATIVE_CONTACT_CANDIDATE' for x in old['rows']+other['rows']))
        # Actual old/current asset *metadata refs* only, never source bytes.
        with patch.object(U.SM,'read',side_effect=AssertionError('no asset bytes read')):
            roster=U.candidate_roster(self.m,self.asset_ids)
        unchanged=U.reuse_work(old,self.arc,roster);self.assertTrue(all(x['status']=='UNCHANGED_SAMPLE_SCOPE' for x in unchanged['rows']))
        move=U.reuse_work(cut,self.arc,roster)
        self.assertTrue(all(x['status'] in ('MOVED_NATIVE_EVENT_REQUIRES_CURRENT_ASSIGNMENT','UNCHANGED_SAMPLE_SCOPE','HOLD_CHANGED_OR_AMBIGUOUS_CONTACT_SEQUENCE','NEW_SOURCE_EVENT_NO_OLD_TIMING') for x in move['rows']))
        self.assertTrue(any(x['status'] in ('MOVED_NATIVE_EVENT_REQUIRES_CURRENT_ASSIGNMENT','HOLD_CHANGED_OR_AMBIGUOUS_CONTACT_SEQUENCE') for x in move['rows']))
        real_move=U.reuse_work(moved,self.arc,roster)
        self.assertEqual(len(real_move['rows']),len(old['rows']))
        self.assertTrue(all(x['status']=='MOVED_NATIVE_EVENT_REQUIRES_CURRENT_ASSIGNMENT' and x['prior_cue'] and x['current_samples']!=next(z['samples'] for z in old['rows'] if z['cue']==x['prior_cue']) for x in real_move['rows']))
        cross=U.reuse_work(other,self.arc,roster);self.assertTrue(all(x['prior_cue'] is None and x['status']=='NEW_SOURCE_EVENT_NO_OLD_TIMING' for x in cross['rows']))
        self.assertTrue(cross['rows'][0]['options']);opt=cross['rows'][0]['options'][0];self.assertFalse(opt['current_approval']);self.assertFalse(opt['assignment_authorized'])
        self.assertEqual(opt['candidate_asset_samples'][0],self.cat['onset_sample']);self.assertEqual(opt['candidate_asset_samples'][1]-opt['candidate_asset_samples'][0],cross['rows'][0]['current_samples'][1]-cross['rows'][0]['current_samples'][0])
        self.assertEqual(opt['candidate_film_samples'],cross['rows'][0]['current_samples'])
        for d in (unchanged,move,real_move,cross):
            self.assertTrue(all(x['scheduled_asset'] is None and x['prior_timing_adopted'] is False for x in d['rows']));self.assertFalse(d['production_eligible'])
        print('actual old/recut/other cue counts',len(old['rows']),len(cut['rows']),len(other['rows']),'recut',[x['status'] for x in move['rows']],'actual moved',[x['status'] for x in real_move['rows']])
    def test_adversarial_contact_archive_alias_and_stale_metadata(self):
        _,snap,old,_=self.old;roster=U.candidate_roster(self.m,self.asset_ids)
        for fault in ('removed','changed role','voice','ambiguous'):
            curr=copy.deepcopy(old)
            if fault=='removed':curr['rows'].pop()
            elif fault=='changed role':curr['rows'][0]['contact_role']['patch']='foreign'
            elif fault=='voice':curr['rows'][0]['status']='HOLD_UNBOUND_OR_UNSUPPORTED_SOURCE_CONTACT';curr['rows'][0]['voice_overlap']=['narrator']
            else:curr['rows'][0]['status']='HOLD_AMBIGUOUS_SOURCE_CONTACT_SEQUENCE'
            out=U.reuse_work(curr,self.arc,roster);self.assertTrue(all(x['status'].startswith('HOLD') and not x['options'] and x['prior_cue'] is None for x in out['rows']))
        for fault in ('old timing','rights hash','prior approval'):
            arc=copy.deepcopy(self.arc)
            if fault=='old timing':arc['previous_uses'][0]['prior_film_samples'][0]+=1
            elif fault=='rights hash':arc['library'][0]['prior_rights']['sha256']='a'*64
            else:arc['prior_approval_transferred']=True
            with self.assertRaises(ValueError):U.reuse_work(old,arc,roster)
        alias=copy.deepcopy(roster[0]);alias['ref']['id']='same-byte-other-name';q=U.reuse_work(old,self.arc,roster+[alias]);self.assertTrue(all(x['options'][0]['status']=='HOLD_AMBIGUOUS_CURRENT_METADATA_ALIAS' for x in q['rows']))
        missing=U.reuse_work(old,self.arc,roster[:-1]);self.assertEqual(missing['rows'][0]['options'][0]['status'],'HOLD_MISSING_EXACT_CURRENT_REGISTERED_BYTE_REFS')
        rebinding=copy.deepcopy(roster);rebinding[-1]['ref']['id']='same-proof-other-project-id'
        self.assertEqual(U.reuse_work(old,self.arc,rebinding)['rows'][0]['options'][0]['status'],'HOLD_CURRENT_DOCUMENTARY_PROOF_PIN_REBIND_REQUIRED')
        stale=copy.deepcopy(snap);stale['source']['version']+=1
        with self.assertRaises(ValueError):U.index(stale)
        # Strict code-only index excludes audio roles even if a caller passes
        # an apparent existing source file.
        stale=copy.deepcopy(snap);stale['blob']={'kind':'local-sfx-source','path':'inert.txt'}
        with self.assertRaisesRegex(ValueError,'audio reads prohibited'):U.index(stale)
    def test_exact_live_metadata_archive_read_without_asset_bytes(self):
        prior,snapshot,_,_=self.old;f=prior.path.parent/'same-archive.json';f.write_bytes(E.W.canon(self.arc));prior.register('same-arc','data',f.name)
        forbidden={prior.file(i).resolve() for i in self.asset_ids};original=Path.open
        def checked(p,*a,**k):
            if p.resolve() in forbidden:raise AssertionError('no read of original sound/rights/proof roots during metadata matching')
            return original(p,*a,**k)
        with patch.object(Path,'open',checked):
            work=U.reuse_live(prior,list(snapshot),'same-arc',self.asset_ids)
        self.assertTrue(all(r['options'][0]['status']=='EXACT_REGISTERED_BYTE_REF_CANDIDATE_REQUIRES_CURRENT_SOURCE_GATES' for r in work['rows']))
        self.assertFalse(work['audio_bytes_verified']);self.assertFalse(work['production_eligible'])
        # Explicit draft artifact cannot be accepted as a historical reviewed
        # source. No signing or source byte reads even for this negative.
        f=prior.path.parent/'draft-binding.json';f.write_text('{}');prior.register('draft-binding',U.RS.KIND,f.name,parents=list(snapshot),draft=True)
        with patch.object(U.RS,'doc',side_effect=AssertionError('draft historical data must not be accepted')):
            with self.assertRaisesRegex(ValueError,'historical reviewed binding'):U.archive_from_reviewed(prior,'draft-binding')
        m,_,idx,_=self.other;path=m.path.parent/'archive.json';path.write_bytes(E.W.canon(self.arc));m.register('arc','data',path.name)
        native=[i for i in m.d['artifacts'] if i!='arc']
        # Actual current unrelated source tree + explicitly registered
        # archive metadata. No prior or current source audio files selected.
        q=U.reuse_live(m,native,'arc',[]);self.assertFalse(q['audio_bytes_verified']);self.assertEqual(q['archive_ref'],pin(m,'arc'));self.assertFalse(q['same_exact_source_edition'])
        self.assertTrue(all(x['scheduled_asset'] is None for x in q['rows']))
        path.write_text('changed unregistered archive')
        with self.assertRaises(ValueError):U.reuse_live(m,native,'arc',[])
if __name__=='__main__':unittest.main()
