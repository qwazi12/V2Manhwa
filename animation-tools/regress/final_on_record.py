"""Data-only final master gate regression. No FFmpeg invocation, no encoded
media or PNG generation. Synthetic arrays and mocked decoder metadata only.
Actual lossless MOV/PCM decoder interoperability must be verified after the
entire studio is built and owner allows media tests.
"""
import copy,json,sys,unittest
from fractions import Fraction
from pathlib import Path
from unittest.mock import patch
from types import SimpleNamespace
import numpy as np
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT/'film'))
import final_on_record as G
from studio.manifest import reviewable

class Tests(unittest.TestCase):
    def fixture(self,r):
        self.r=r;self.n=24000;self.base=Path('/nonexistent/fixture');self.movie=self.base/'movie.mov'
        self.pcm=np.arange(self.n*2,dtype=np.int32).reshape(self.n,2).astype('<i2')%8191
        self.pcm=self.pcm.astype('<i2')
        self.motion={'format':'motion-3','hz':[240,1],'samples_n':121,'samples':[{'i':n} for n in range(121)]}
        self.shots={'format':'shots-1','shots':[{'id':'one','i':[0,60]},{'id':'two','i':[60,120]}]}
        Q=[];C=[];O=[];self.images={}
        for k,i in enumerate(range(0,120,240//r)):
            s='one' if i<60 else 'two';name=f'frame{k}.png'
            a=np.full((16,16,3),k*3,np.uint8);a[:3,4:9]=[13,4,k]
            self.images[name]=a;h=G.digest(a.tobytes());ref={'path':name,'sha256':h,'width':16,'height':16}
            Q.append(dict(n=k,i=i,shot=s));C.append(dict(n=k,i=i,shot=s,time=[i,240],path=name,image_sha256=h,decoded_bgr_sha256=h,width=16,height=16));O.append(dict(format='parts-2',fps=[r,1],frame=k,i=i,shot=s,image=ref))
        self.request={'format':'render-1','size':[16,16],'rates':{str(r):dict(fps=[r,1],frames_n=len(Q),frames=Q)}}
        self.candidate={'format':'bloodshot-render-candidate-1','size':[16,16],'rates':{str(r):C}}
        self.observed={'format':'rendered-2','rates':{str(r):{'frames':O}}}
        self.sp={'format':'sound-plan-2','seconds_exact':[1,2],'sample_rate':48000}
        self.sr={'format':'sound-worker-report-1','samples_per_channel':self.n,'stems':{'mix':{'sha256':G.digest(b'fixture-not-a-file'),'pcm_sha256':G.digest(self.pcm.tobytes())}}}
        self.streams=[dict(codec_type='video',codec_name='h264',pix_fmt='gbrp',width=16,height=16),dict(codec_type='audio',codec_name='pcm_s16le',sample_rate='48000',channels=2)]
        self.ticks=list(range(len(Q)));self.tb=Fraction(1,r);self.decoded=list(self.images.values());self.audio=self.pcm.copy()
    def read_png(self,base,ref,w,h):
        im=self.images[ref['path']]
        if G.digest(im.tobytes())!=ref['sha256']:raise G.Bad('mock source identity mismatch')
        return im
    def judge(self,registered=False):
        # Mock every I/O seam. Accidental executable invocation is a test failure.
        with patch.object(G.subprocess,'run',side_effect=AssertionError('forbidden external media command')),patch.object(G.subprocess,'Popen',side_effect=AssertionError('forbidden external media command')),patch.object(G,'probe',return_value=self.streams),patch.object(G.TL,'file_sha',return_value='a'*64),patch.object(G.TL,'decoded_clock',return_value=(self.ticks,self.tb)),patch.object(G,'movie_images',return_value=iter(self.decoded)),patch.object(G,'read_png',side_effect=self.read_png),patch.object(G,'pcm_wav',return_value=(self.pcm,G.digest(self.pcm.tobytes()))),patch.object(G,'raw',return_value=b'fixture-not-a-file'),patch.object(G,'audio_compare',side_effect=lambda src,m,ns,k:G.pcm_identity(src,self.audio,ns)):
            return G.check(self.movie,self.r,self.motion,self.shots,self.request,self.candidate,self.observed,self.sp,self.sr,self.base/'mix.wav',candidate_base=self.base,observed_base=self.base,registered=registered)
    def good(self):
        F=self.judge();self.assertFalse(any(x['verdict']=='FAIL' for x in F),F);self.assertTrue(any(x['rule']=='FIN-04' and x['verdict']=='PASS' for x in F))
        r=next(x for x in F if x['rule']=='FIN-05');self.assertFalse(reviewable(r));self.assertTrue(r['missing_units'])
    def bad(self,rule=None):
        F=self.judge();self.assertTrue(any(x['verdict']=='FAIL' and (rule is None or x['rule']==rule) for x in F),F)
    def test_controls(self):
        for r in (24,48,60):
            self.fixture(r);self.good()
    def test_faults(self):
        for kind in ('missing','extra','repeat','reorder','float','wrong_rate','nonzero'):
            self.fixture(24)
            if kind=='missing':self.ticks.pop()
            elif kind=='extra':self.ticks.append(12)
            elif kind=='repeat':self.ticks[6]=5
            elif kind=='reorder':self.ticks[6],self.ticks[7]=self.ticks[7],self.ticks[6]
            elif kind=='float':self.ticks[6]=6.
            elif kind=='wrong_rate':self.tb=Fraction(1,48)
            else:self.ticks=[n+1 for n in self.ticks]
            self.bad()
    def test_pixel_errors(self):
        for kind in ('repeat','reorder','single_pixel','wrong_rgb'):
            self.fixture(24)
            if kind=='repeat':self.decoded[5]=self.decoded[4]
            elif kind=='reorder':self.decoded[5],self.decoded[6]=self.decoded[6],self.decoded[5]
            elif kind=='single_pixel':
                self.decoded[5]=self.decoded[5].copy();self.decoded[5][7,8,2]^=1
            else:self.decoded[4]=self.decoded[4][:,:,::-1]
            self.bad('FIN-03')
    def test_sound_errors(self):
        for kind in ('silent','late','swapped','clipped','dropped','short','long','one_sample'):
            self.fixture(24)
            if kind=='silent':self.audio[:]=0
            elif kind=='late':self.audio=np.roll(self.audio,2400,axis=0)
            elif kind=='swapped':self.audio=self.audio[:,::-1]
            elif kind=='clipped':self.audio[100:110]=32767
            elif kind=='dropped':self.audio[2000:4000,0]=0
            elif kind=='short':self.audio=self.audio[:-100]
            elif kind=='long':self.audio=np.concatenate([self.audio,self.audio[:1]])
            else:self.audio[100,1]^=1
            self.bad()
    def test_source_hash_and_native_identity(self):
        for what in ('shot','tick','digest','hash','plan','rational_time','float_tick'):
            self.fixture(24)
            if what=='shot':self.observed['rates']['24']['frames'][3]['shot']='wrong'
            elif what=='tick':self.candidate['rates']['24'][3]['i']=31
            elif what=='digest':self.candidate['rates']['24'][3]['decoded_bgr_sha256']='0'*64
            elif what=='rational_time':self.candidate['rates']['24'][3]['time']=[31,240]
            elif what=='float_tick':self.observed['rates']['24']['frames'][3]['i']=30.0
            elif what=='hash':self.observed['rates']['24']['frames'][3]['image']['sha256']='0'*64
            else:self.shots['shots'][1]['i'][0]=59
            self.bad()
    def test_stream_policy(self):
        for what in ('missing','extra','aac','yuv','mp4','rate','channels','rotation','aspect'):
            self.fixture(24)
            if what=='missing':self.streams.pop()
            elif what=='extra':self.streams.append(self.streams[1])
            elif what=='aac':self.streams[1]['codec_name']='aac'
            elif what=='yuv':self.streams[0]['pix_fmt']='yuv420p'
            elif what=='mp4':self.movie=self.movie.with_suffix('.mp4')
            elif what=='rotation':self.streams[0]['side_data_list']=[{'side_data_type':'Display Matrix','rotation':180}]
            elif what=='aspect':self.streams[0]['sample_aspect_ratio']='4:3'
            elif what=='rate':self.streams[1]['sample_rate']='44100'
            else:self.streams[1]['channels']=1
            self.bad()
    def test_audio_pts(self):
        for what in ('valid','late','gap','dup','float','short','long'):
            N=24000;rows=[{'pts':j,'best_effort_timestamp':j,'nb_samples':1000} for j in range(0,N,1000)]
            if what=='late':
                for row in rows:row['pts']+=1;row['best_effort_timestamp']+=1
            elif what=='gap':rows[5]['pts']+=1;rows[5]['best_effort_timestamp']+=1
            elif what=='dup':rows[5]['pts']=rows[4]['pts'];rows[5]['best_effort_timestamp']=rows[4]['pts']
            elif what=='float':rows[5]['pts']=float(rows[5]['pts'])
            elif what=='short':rows.pop()
            elif what=='long':rows.append({'pts':N,'best_effort_timestamp':N,'nb_samples':1000})
            out=json.dumps({'streams':[{'time_base':'1/48000'}],'frames':rows}).encode()
            with patch.object(G.subprocess,'run',return_value=SimpleNamespace(stdout=out)):
                if what=='valid':self.assertEqual(G.audio_ticks('/no/media',N),N)
                else:
                    with self.assertRaises(G.Bad,msg=what):G.audio_ticks('/no/media',N)
    def test_manifest_route_source_lineage(self):
        from studio.manifest import fingerprint
        from unittest.mock import Mock
        self.fixture(24);base=self.base;records={};data={};paths={}
        def add(i,kind,d,parents=(),suffix='.json',guards=()):
            blob=json.dumps(d,sort_keys=True,separators=(',',':')).encode() if isinstance(d,dict) else d
            p=base/(i+suffix);paths[i]=p;data[p]=blob
            refs=[dict(id=x,version=records[x]['version'],fp=records[x]['fp'],sha256=records[x]['sha256']) for x in parents]
            gr=[dict(id=x,version=records[x]['version'],fp=records[x]['fp'],sha256=records[x]['sha256']) for x in guards]
            sha=G.digest(blob);v=dict(id=i,kind=kind,sha256=sha,parents=refs,version=1,draft=False,shot=None,frames=None,draws=None)
            if gr:v['guard_parents']=gr
            v['fp']=fingerprint(kind,sha,refs,None,None,False,None,gr);records[i]=v
        def ref(i):
            a=records[i];return dict(id=i,version=a['version'],fingerprint=a['fp'],sha256=a['sha256'])
        add('motion','motion',self.motion);add('shots','shot-plan',self.shots,['motion'])
        self.request['inputs']={'movement':ref('motion')};add('render_request','renderrequest',self.request,['motion','shots'])
        self.candidate['request']=dict(request_id='render_request',request_sha256=ref('render_request')['sha256'],request_fp=ref('render_request')['fingerprint'])
        add('render_candidate','bloodshot-render-candidate',self.candidate,['render_request'])
        add('rendered','rendered',self.observed,['render_candidate','motion'])
        self.sp['motion']={'sha256':ref('motion')['sha256']};add('sound_plan','sound-plan',self.sp,['motion'])
        self.sr.update(motion_sha256=ref('motion')['sha256'],plan_sha256=ref('sound_plan')['sha256'])
        add('mix','sound-worker-pcm',b'not a wav; decoder mocked',['sound_plan'],'.wav')
        self.sr['stems']['mix']['sha256']=ref('mix')['sha256'];add('sound_report','sound-worker-report',self.sr,['mix','sound_plan'])
        import mux_worker as MUX
        add('sound_master','sound-master',{'format':'sound-master-1'},['sound_report','mix','motion','sound_plan','shots'])
        roles={k:ref(k) for k in G.ROLES};intent={'format':MUX.FORMAT,'master':MUX.MASTER,'roles':roles,'size':[16,16],'rate':[24,1]}
        add('intent','final-mux-intent',intent,list(roles));add('code','code',b'not JSON, static code closure',[],'.json')
        code_old=paths['code'];code_root=Path('/tools/fixture');paths['code']=code_root/'code.json';data[paths['code']]=data.pop(code_old)
        add('guard-only','data',b'omitted sibling, metadata only');add('film','film',b'not a movie; decoder mocked',['intent',*roles,'code'],'.mov',guards=['guard-only'])
        m=SimpleNamespace(root=base,d={'artifacts':records},file=lambda i:paths[i],_upstream=lambda i:{'rendered':{'render_candidate','motion'},'sound_report':{'mix','sound_plan'},'mix':{'sound_plan'}}.get(i,set()),problems=Mock(return_value=[]))
        c=SimpleNamespace(id='film',file=paths['film'],m=m,root=code_root)
        def check_mock(*a,**k):return []
        def route():
            with patch.object(Path,'is_file',return_value=True),patch.object(Path,'is_symlink',return_value=False),patch.object(G.TL,'file_sha',side_effect=lambda p:G.digest(data[p])),patch.object(G,'raw',side_effect=lambda p:data[p]),patch.object(G,'check',side_effect=check_mock),patch.object(MUX,'master_binding',return_value=True) as mb,patch.object(MUX,'live_master',return_value=([],[])) as lm:
                result=G.gate(c)
                if any(f['rule']=='FIN-06' for f in result):
                    mb.assert_called_once();lm.assert_called_once();self.assertEqual(lm.call_args.args[-2:],('sound_master','sound_report'))
                return result
        F=route();self.assertTrue(any(f['rule']=='FIN-06' and f['verdict']=='PASS' for f in F),F)
        self.assertIn('guard-only',m.problems.call_args.args[0])
        # Guard-only input is not a tenth typed media role. Version or bytes
        # changed under it cannot survive an old final result.
        records['guard-only']['version']=2;self.assertTrue(any(f['verdict']=='FAIL' for f in route()))
        records['guard-only']['version']=1
        data[paths['guard-only']]+=b'x';self.assertTrue(any(f['verdict']=='FAIL' for f in route()))
        data[paths['guard-only']]=data[paths['guard-only']][:-1]
        old=copy.deepcopy(records['film'])
        records['film']['parents']=[p for p in old['parents'] if p['id']!='mix']
        records['film']['guard_parents']=old['guard_parents']+[next(p for p in old['parents'] if p['id']=='mix')]
        v=records['film'];v['fp']=fingerprint(v['kind'],v['sha256'],v['parents'],None,None,False,None,v['guard_parents'])
        self.assertTrue(any(f['verdict']=='FAIL' for f in route()));records['film']=old
        m.problems.return_value=[dict(code='DRAFT')];F=route()
        z=next(f for f in F if f['rule']=='FIN-06');self.assertFalse(reviewable(z));self.assertTrue(z['missing_units'])
        # Exact role bytes/version and missing ancestry should refuse before
        # decoder mock. Independent evidence cannot come from another candidate.
        data[paths['render_candidate']]+=b' ';self.assertTrue(any(f['verdict']=='FAIL' for f in route()))
        data[paths['render_candidate']]=data[paths['render_candidate']][:-1]
        c.root=Path('/unrelated/tools');self.assertTrue(any(f['verdict']=='FAIL' for f in route()));c.root=code_root
        m._upstream=lambda i:set()
        self.assertTrue(any(f['verdict']=='FAIL' for f in route()))
    def test_registered_vs_standalone(self):
        self.fixture(24)
        for v in (False,True):
            f=next(x for x in self.judge(registered=v) if x['rule']=='FIN-01')
            self.assertEqual(f['verdict'],'PASS' if v else 'NEEDS REVIEW')
            if not v:self.assertFalse(reviewable(f))
            r=next(x for x in self.judge(registered=v) if x['rule']=='FIN-05');self.assertEqual(reviewable(r),v)
if __name__=='__main__':unittest.main(verbosity=2)
