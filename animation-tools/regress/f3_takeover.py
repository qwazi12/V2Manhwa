"""Independent adversarial F3 regression. Synthetic motion and tiny FFmpeg
timestamp fixtures only. No production renders or assets; single process.
Run python3 regress/f3_takeover.py."""
import copy,json,subprocess,tempfile,unittest,sys
from pathlib import Path
from fractions import Fraction
sys.path.insert(0,str(Path(__file__).resolve().parent))
import f3_checkers as F
T,S,G,V=F.temporal,F.support,F.grasp,F.timeline

def fails(findings,rule):return [f for f in findings if f['rule']==rule and f['verdict']=='FAIL']
def review(findings,rule,entity=None):
    return [f for f in findings if f['rule']==rule and f['verdict']=='NEEDS REVIEW' and (entity is None or f['entity']==entity)]

class Tests(unittest.TestCase):
    def setUp(self):
        F.at_rate(120)
        self.clean=copy.deepcopy(F.built('still',120))
    def test_recursive_fk_accumulated_error(self):
        d=copy.deepcopy(self.clean);depth={'pelvis':0}
        for j in T.JOINTS[1:]:depth[j]=depth[T.PARENT[j]]+1
        for row in d['samples']:
            for j,p in row['actors']['p']['joints'].items():p[0]+=depth[j]*.0007
        self.assertFalse(fails(T.check(self.clean,F.FOLDER),'TMP-08'))
        bad=fails(T.check(d,F.FOLDER),'TMP-08')
        self.assertTrue(any('head_top' in f['observed'] for f in bad),bad)
    def test_skeleton_only_actor_not_silently_erased(self):
        d=copy.deepcopy(self.clean);d['skeletons']['ghost']=copy.deepcopy(d['skeletons']['p'])
        fs=T.check(d,F.FOLDER);self.assertTrue(review(fs,'TMP-01','ghost'))
        self.assertFalse(any(f['entity']=='ghost' and f['verdict']=='PASS' and f['rule']=='TMP-01' for f in fs))
        d['presence']['ghost']=[dict(i=[0,d['samples_n']-1],state='absent',reason='not yet in this scene')]
        self.assertFalse(fails(T.check(d,F.FOLDER),'TMP-01'))
    def test_duplicate_surface_and_object_ids(self):
        for key in ('surfaces','objects'):
            d=copy.deepcopy(self.clean);d[key].append(copy.deepcopy(d[key][0]))
            self.assertTrue(fails(S.check(d,F.FOLDER),'SUP-01'))
    def test_duplicate_contact_id_in_different_claim(self):
        d=copy.deepcopy(self.clean);d['contacts'][1]['id']=d['contacts'][0]['id']
        self.assertTrue(fails(S.check(d,F.FOLDER),'SUP-03'))
    def test_unsupported_object_object_contact_requires_review(self):
        d=copy.deepcopy(self.clean);d['contacts'].append(dict(id='object-touch',a=dict(object='ground'),b=dict(object='ground'),mode='touch',i=dict(hold=[0,1]),reason='synthetic unsupported contact'))
        self.assertTrue(review(T.check(d,F.FOLDER),'TMP-01'))
    def test_wrong_real_skeleton_identity(self):
        d=copy.deepcopy(self.clean);ref=d['skeletons']['p']
        sk=json.loads((F.FOLDER/ref['path']).read_text());sk.update(fixture=False,character='someone-else')
        d['skeletons']['p']=F.save_skeleton('wrong-actor',sk)
        self.assertTrue(any('not the declared actor' in f['observed'] for f in fails(T.check(d,F.FOLDER),'TMP-03')))
        sk['character']='p';d['skeletons']['p']=F.save_skeleton('right-actor',sk)
        self.assertFalse(fails(T.check(d,F.FOLDER),'TMP-03'))
    def test_actual_file_hash_and_strict_json(self):
        with tempfile.TemporaryDirectory() as t:
            p=Path(t)/'motion.json';d=copy.deepcopy(self.clean);raw=json.dumps(d)
            p.write_text(raw)
            fs=T.check(p,F.FOLDER);self.assertFalse(fails(fs,'TMP-01'))
            self.assertTrue(any(f['evidence']['artifact']=='motion.json' and f['evidence']['sha256']==T.hashlib.sha256(p.read_bytes()).hexdigest() for f in fs))
            p.write_text('{"basis":"bad",'+raw[1:])
            self.assertTrue(fails(T.check(p,F.FOLDER),'TMP-01'))
        ref=self.clean['skeletons']['p'];path=F.FOLDER/ref['path'];old=path.read_bytes()
        try:
            path.write_bytes(old+b' ')
            self.assertTrue(any('movement names' in f['observed'] for f in fails(T.check(self.clean,F.FOLDER),'TMP-03')))
        finally:path.write_bytes(old)
    def test_skeleton_path_escapes_or_alias(self):
        d=copy.deepcopy(self.clean);r=d['skeletons']['p'];src=F.FOLDER/r['path']
        d['skeletons']['p']['path']=str(src)
        self.assertTrue(fails(T.check(d,F.FOLDER),'TMP-03'))
        symlink=F.FOLDER/'TEST-source-alias.json';symlink.symlink_to(src)
        d['skeletons']['p']['path']=symlink.name
        try:self.assertTrue(fails(T.check(d,F.FOLDER),'TMP-03'))
        finally:symlink.unlink()
    def test_coplanar_contiguous_tile_claims_no_anchor_reset(self):
        d=F.body_of('still',F.creep,120)
        surf=d['surfaces'][0];d['surfaces']=[dict(copy.deepcopy(surf),id=f'tile{i}') for i in range(12)]
        old=d['contacts'];d['contacts']=[]
        for n,c in enumerate(old):
            for i in range(12):
                a=i*10;b=(i+1)*10-1 if i<11 else d['samples_n']-1
                q=copy.deepcopy(c);q['id']=f'c{n}-{i}';q['b']['surface']=f'tile{i}'
                q['i'].update(approach=None,acquire=a,hold=[a,b],release=b);d['contacts'].append(q)
        self.assertFalse(fails(S.check(self.clean,F.FOLDER),'SUP-05'))
        bad=fails(S.check(d,F.FOLDER),'SUP-05')
        self.assertTrue(any('0.1' in f['observed'] for f in bad),bad)
    def test_reversed_support_patch_normal(self):
        d=copy.deepcopy(self.clean);ref=d['skeletons']['p'];sk=json.loads((F.FOLDER/ref['path']).read_text())
        sk['patches']['Rsole']['normal']=[0,1,0]
        d['skeletons']['p']=F.save_skeleton('wrong-normal',sk)
        self.assertFalse(fails(S.check(self.clean,F.FOLDER),'SUP-03'))
        self.assertTrue(any('outward normal' in f['observed'] for f in fails(S.check(d,F.FOLDER),'SUP-03')))
    def test_surface_static_requires_boolean(self):
        d=copy.deepcopy(self.clean);d['objects'][0]['static']='false'
        self.assertTrue(fails(S.check(d,F.FOLDER),'SUP-01'))
    def test_exact_rate_types_and_native_export(self):
        for bad in (True,240.,'240',[240,False],[240,0],10**400):
            d=copy.deepcopy(self.clean);d['hz']=bad
            self.assertTrue(fails(T.check(d,F.FOLDER),'TMP-01'))
        self.assertEqual(T.Motion(self.clean,F.FOLDER).exact_hz,Fraction(120))
        self.assertIsNone(V.export_samples(241,240,30))
        self.assertIsNone(V.export_samples(241,240,True))
        self.assertEqual(V.export_samples(241,[480,2],60),list(range(0,240,4)))
    def test_exact_decoded_ticks_reject_missing_reordered_offset(self):
        base=Fraction(1,48000)
        for fps in (24,48,60):
            ticks=[n*(48000//fps) for n in range(24)]
            self.assertFalse(fails(V.check_decoded_ticks(ticks,base,24,fps),'TL-04'))
            for bad in (ticks[:7]+ticks[8:],ticks[:7]+[ticks[6]]+ticks[8:],ticks[:7]+[ticks[8],ticks[7]]+ticks[9:],[v+1 for v in ticks]):
                fs=V.check_decoded_ticks(bad,base,24,fps);self.assertTrue(fails(fs,'TL-04') and fails(fs,'TL-07'))
            self.assertFalse(fails(V.check_decoded_ticks([v+10 for v in ticks],base,24,fps,origin=10*base),'TL-07'))
    def test_cumulative_prefix_drift_not_excused_by_correct_total(self):
        authored=[1.6]*10
        correct=[dict(id=str(i),sec=k/24,sec_authored=authored[i]) for i,k in enumerate(V.allocate(authored))]
        bad=[dict(id=str(i),sec=(39 if i<4 else 38)/24,sec_authored=authored[i]) for i in range(10)]
        self.assertEqual(sum(round(x['sec']*24) for x in bad),384)
        self.assertFalse(fails(V.check_rows(correct),'TL-06'))
        self.assertTrue(fails(V.check_rows(bad),'TL-06'))
        partial=copy.deepcopy(correct);partial[2].pop('sec_authored')
        self.assertTrue(review(V.check_rows(partial),'TL-06'))
    def test_actual_encoded_single_tick_fault_and_b_frame_control(self):
        # 1/48000s is far inside the old tolerant ±0.6ms check at 60fps,
        # but violates the exact native presentation clock. FFprobe decodes
        # actual display frames rather than sorting coded packet timestamps.
        with tempfile.TemporaryDirectory() as t:
            for fps in (24,48,60):
                for tick in (0,1):
                    p=Path(t)/f'test-{fps}-{tick}.mp4'
                    subprocess.run(['ffmpeg','-v','error','-y','-f','lavfi','-i',f'color=s=32x32:r={fps}','-frames:v','24','-vf',f"settb=1/48000,setpts='N*{48000//fps}+eq(N,12)*{tick}'",'-fps_mode','passthrough','-enc_time_base','1/48000','-video_track_timescale','48000',str(p)],check=True)
                    frames,base=V.decoded_clock(p)
                    self.assertEqual(base,Fraction(1,48000));self.assertEqual(frames[12],12*(48000//fps)+tick)
                    r=V.check_delivered(p,24,fps)
                    self.assertEqual(bool(fails(r,'TL-04')),bool(tick));self.assertEqual(bool(fails(r,'TL-07')),bool(tick))
                    self.assertTrue(all(x.get('source_sha256')==T.hashlib.sha256(p.read_bytes()).hexdigest() for x in r))
if __name__=='__main__':unittest.main(verbosity=2)
