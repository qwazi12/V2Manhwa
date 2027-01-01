"""Data-only exact canonical source scene partitions and editorial merge."""
import copy,tempfile,unittest,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT/'regress'),str(ROOT),str(ROOT/'studio')]
from f5_chapter_intent import fixture,envelopes
from plan import chapter_scene_assembly as CS, chapter_intent as CI, readings as RD, planner, story, schema as X
class Tests(unittest.TestCase):
    def setUp(self):
        t=tempfile.TemporaryDirectory();self.addCleanup(t.cleanup);self.home=Path(t.name).resolve()
    def make(self,series,who,verb,places,props):
        q=fixture(self.home,series,who,verb,places,props);f,r=envelopes(q,who,verb,places,props);c=RD.compare(q['text'],f,r,chapter_request=q)
        self.assertFalse(c['reading']['unresolved'] or c['ungrounded'] or c['disagreements'],c)
        p=planner.make(story.text_source(q['text'],'typed story'),reading=c['reading'],delivery_rates=(24,48,60));return p,q
    def test_two_multi_location_chapters_actual_plan_and_exact_merge(self):
        for args in [('copper','Mira','walks',['workshop','yard','workshop'],['cup','crate','lamp']),('cedar','Niko','runs',['orchard','station'],['basket','bench'])]:
            p,q=self.make(*args);a=CS.compile(p,q);self.assertEqual(a,CS.merge(p,q,a['scenes']));self.assertTrue(a['production_blocking']);N=p['timing']['frames'];self.assertEqual(a['clock']['native_range'],[0,10*N]);self.assertEqual(a['clock']['exports'],{'24':N,'48':2*N,'60':5*N//2})
            self.assertEqual([s['location'] for s in a['scenes']],[args[0]+':'+x for x in args[3]])
            self.assertEqual(len({s['id'] for s in a['scenes']}),len(args[3]))
            seen=[];prev=0
            for s in a['scenes']:
                lo,hi=s['window']['plan_frames'];self.assertEqual(lo,prev);prev=hi;self.assertIsNone(s['native_layout']);self.assertEqual(s['shots'][0]['purpose'],'establish')
                seen+= [z['source_action']['id'] for z in s['actions']]
                for z in s['actions']:self.assertEqual(z['global_timing'],p['timing']['actions'][z['source_action']['id']]);self.assertEqual(z['local_timing']['f'],[v-lo for v in z['global_timing']['f']])
                self.assertEqual(s['shots'][0]['window']['plan_frames'][0],lo);self.assertEqual(s['shots'][-1]['window']['plan_frames'][1],hi)
                self.assertTrue(all('position' not in r for r in s['roster']))
            self.assertEqual(seen,[x['id'] for x in p['actions']]);self.assertEqual(prev,N)
            for link in a['edits']:self.assertIsNone(link['diegetic_elapsed']);self.assertIsNone(link['physical_transfer']);self.assertEqual(link['shared_identity'],[args[0]+':'+args[1].lower()])
    def test_authorized_entry_outputs_assembly_but_no_single_scene_plan(self):
        from studio import chapter_project_entry as E, signer as SG
        from series import catalog as CAT, reader_bridge as RB
        import keys,uuid,json
        T='2026-12-31T00:00:00Z';name='alder';who='Mira';verb='walks';places=['hall','yard'];props=['cup','crate']
        q,m,r,scope=fixture(self.home,name,who,verb,places,props,raw_source=True)
        trust,people=keys.make(self.home/'keys',{'owner':'owner','reviewer':'reviewer'})
        doc=b'isolated synthetic source grant';cat=CAT.new(name);CAT.permit(cat,'grant','owner',T,RB.sha(doc));loc=CAT.from_manifest(cat,m,'fixture',T,'grant',b'isolated fixture scope')
        sig=CAT.permission_facts(cat,cat['permissions'][0]);owner=people['owner'];sig.update(signer=owner.principal,key_id=owner.id,event=uuid.uuid4().hex,time=T);sig=dict(sig,sig=owner.sign(SG.canon(sig)))
        def ref(n,v):
            p=self.home/n;raw=v if type(v) is bytes else RB.canon(v);p.write_bytes(raw);return dict(path=str(p),sha256=RB.sha(raw))
        src=dict(catalog=ref('catalog.json',cat),manifest=ref('manifest.json',m),registry=ref('registry.json',r),scope=ref('scope.json',scope),locator_map=ref('locators.json',loc),permission_records={'grant':dict(document=ref('permission.txt',doc),signature=ref('sig.json',sig))},at=T)
        package,_,_=E.chapter(src,RB.Files([self.home]),trust,T);q=package['request'];f,reg=envelopes(q,who,verb,places,props)
        spec=dict(format=E.FORMAT,name=name,mode='chapter',source=src,seconds='natural',factory=dict(fps=[24,48,60]),reader_pair=dict(first=ref('first.json',f[0]),second=ref('second.json',f[1]),register=ref('register.json',reg)))
        raw=RB.canon(spec);report=E.entry(raw,RB.sha(raw),self.home,trust=trust,checked_at=T)
        self.assertIsNone(report['candidate_plan']);self.assertTrue(report['production_blocking']);self.assertEqual(report['status'],'BLOCKED')
        a=json.loads(Path(report['outputs']['chapter-scene-assembly.json']['path']).read_bytes());self.assertEqual(len(a['scenes']),2);self.assertEqual(a['status'],'NEEDS REVIEW')
        self.assertIn('scene-assembly',{x['stage'] for x in report['holds']})
    def test_stale_reordered_malformed_fragment_no_merge(self):
        p,q=self.make('ash','Tari','walks',['room','garden'],['box','pail']);a=CS.compile(p,q)
        for S in [a['scenes'][::-1],a['scenes'][:1],copy.deepcopy(a['scenes'])]:
            if S==a['scenes']:S[0]['shots'][0]['window']['native_range'][1]+=1
            with self.assertRaises(CS.Refused):CS.merge(p,q,S)
        bad=copy.deepcopy(p);bad['timing']['frames']+=2
        with self.assertRaisesRegex(CS.Refused,'stale'):CS.compile(bad,q)
    def test_ambiguous_source_identity_and_timing_are_held(self):
        p,q=self.make('flint','Rina','walks',['shop','dock'],['bag','crate'])
        # Direct partition predicate rejects noncommon cuts and physical action
        # crossing even where a producer invents fresh hashes for fragments.
        from fractions import Fraction
        from grey3d.motion3_clock import MotionClock
        with self.assertRaisesRegex(CS.Refused,'non-common'):CS.bound(0,23,MotionClock(Fraction(240),1001),CS.RATES)
        ctx=CI.context(q,q['text']);bad=copy.deepcopy(ctx);bad['registry_context']['flint:other']=dict(bad['registry_context']['flint:rina'])
        with self.assertRaisesRegex(CS.Refused,'ambiguous'):CS.names(p,bad)
        a=CS.compile(p,q);bad=copy.deepcopy(a['scenes']);bad[1]['actions'][0]['local_timing']['effect']=-1
        with self.assertRaises(CS.Refused):CS.merge(p,q,bad)
if __name__=='__main__':unittest.main(verbosity=2)
