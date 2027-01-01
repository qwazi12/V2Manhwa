"""Data-only common mux coordinator/preflight over two native source stories.
All real media/authority/readback boundaries are explicit mocks; no encoding,
decoding, actual sound or real signatures.
"""
import copy,sys,unittest,runpy
from pathlib import Path
from fractions import Fraction
from contextlib import ExitStack
from types import SimpleNamespace
from unittest.mock import patch,MagicMock
import numpy as np
R=Path(__file__).resolve().parents[1];sys.path[:0]=[str(R/'studio'),str(R/'film'),str(R)]
from film import mux_coordinator as MC
import mux_worker as MW
from regress.f_semantic_on_record import case
from regress import local_sound_mux as Local
from grey3d.motion3_clock import MotionClock
from studio import policy as PL

class T(unittest.TestCase):
    def test_two_source_native_preflight(self):
        for k,rate,local in ((0,24,False),(1,48,True)):
            with self.subTest(k=k,rate=rate,local=local):
                A=Local.Tests.fixture() if local else list(runpy.run_path(str(R/'regress'/'mux_worker.py'))['fixture']())
                I,_,_,Q,C,V,P,D,B,_=A
                source,S,_,M,_=case(k,rate);M['samples']=[dict(i=i) for i in range(M['samples_n'])];clk=MotionClock.from_motion(M)
                N=int(clk.duration*48000);seconds=[clk.duration.numerator,clk.duration.denominator];I['rate']=[rate,1]
                image=np.zeros((180,320,3),dtype=np.uint8);image[:,:,0]=k;rgb=MW.sha(image.tobytes());pixels=b'inert pixel bytes; not png';pixsha=MW.sha(pixels)
                mock_data=b'inert arbitrary sample proof, not audio';pcm=MW.sha(mock_data);mix_bytes=b'inert non-WAV bytes';mix_sha=MW.sha(mix_bytes)
                kinds=dict(MW.ROLES,**(MW.LS.KINDS if local else {}))
                refs={i:dict(id=i,version=1,fingerprint='f'*64,sha256=MW.sha(MW.enc([source['plan_sha256'],i]))) for i in kinds}
                refs['mix']['sha256']=mix_sha;I['roles']=refs
                Q['rates']={r:case(k,int(r))[2]['rates'][r] for r in ('24','48','60')};Q['inputs']={'movement':refs['motion']}
                C['rates']={};V['rates']={}
                for r,z in Q['rates'].items():
                    hz=int(r);F=z['frames'];C['rates'][r]=[dict(f,time=[Fraction(f['n'],hz).numerator,Fraction(f['n'],hz).denominator],t_ns=f['n']*10**9//hz,width=320,height=180,path=f'{r}/f{f["n"]}.png',image_sha256=pixsha,decoded_bgr_sha256=rgb) for f in F]
                    V['rates'][r]=dict(video={'path':'inert-not-media','sha256':'e'*64},frames=[dict(format='parts-2',frame=f['n'],i=f['i'],shot=f['shot'],fps=[hz,1],image=dict(path='reviewed-'+str(f['n'])+'.png',sha256=pixsha,width=320,height=180)) for f in F])
                source_grant={'fixture':source['plan_sha256']};C['request']=dict(request_id='render_request',request_sha256=refs['render_request']['sha256'],request_fp=refs['render_request']['fingerprint'],source_sha256=MW.sha(MW.enc(source_grant)))
                P.update(seconds_exact=seconds,motion={'sha256':refs['motion']['sha256']})
                if local:
                    D['source_lineage']['roles']={i:refs[i] for i in ('motion','shots','sound_plan')};D['clock']['samples_per_channel']=N;D['evidence']['samples_per_channel']=N;D['evidence']['pcm_sha256']['mix']=pcm
                    D['stems']['mix'].update(sha256=mix_sha,pcm_sha256=pcm);D['common_mix']={str(r):mix_sha for r in (24,48,60)}
                    B.update(source_lineage=D['source_lineage'],clock=D['clock'],pcm=D['evidence'],common_mix=D['common_mix'],report_sha256=refs['sound_report']['sha256'])
                    B['roles'].update(report=refs['sound_report'],mix=refs['mix'])
                else:
                    D.update(samples_per_channel=N,plan_sha256=MW.sha(MW.enc(P)),motion_sha256=refs['motion']['sha256'],input_sha256={i:refs[i]['sha256'] for i in ('sound_plan','shots')})
                    D['stems']['mix'].update(sha256=mix_sha,pcm_sha256=pcm)
                    B['clock'].update(samples_per_channel=N,seconds_exact=seconds);B['pcm']['samples_per_channel']=N;B['pcm']['pcm_sha256']['mix']=pcm
                    for rr,i in [('motion','motion'),('shots','shots'),('sound_plan','sound_plan'),('report','sound_report'),('mix','mix')]:B['roles'][rr]=refs[i]
                    B['soundtrack']['mix']['sha256']=mix_sha
                    for x in B['soundtrack']['files']:x['sha256']=mix_sha
                docs=dict(motion=M,shots=S,render_request=Q,render_candidate=C,rendered=V,sound_plan=P,sound_report=D,sound_master=B,intent=I)
                records={i:dict(id=i,kind=kind,version=1,fp=refs[i]['fingerprint'],sha256=refs[i]['sha256'],parents=[],draft=False) for i,kind in kinds.items()}
                for v in B['roles'].values():
                    if v['id'] not in records:records[v['id']]=dict(id=v['id'],kind='inert-ancestor',version=v['version'],fp=v['fingerprint'],sha256=v['sha256'],parents=[],draft=False)
                records['intent']=dict(id='intent',kind='final-mux-intent',version=1,fp='7'*64,sha256='8'*64,parents=[dict(id=i,version=1,fp=refs[i]['fingerprint'],sha256=refs[i]['sha256']) for i in kinds])
                code=['src:'+p for p in (MC.COMMAND,'film/mux_worker.py','film/final_on_record.py')]
                rec={i:(Path('/inert')/i/'metadata.json',a) for i,a in records.items()}
                for i in code:rec[i]=(R/i[4:],dict(kind='code'))
                live=SimpleNamespace(d={'artifacts':records,'source':source_grant},root=Path('/inert'),source_ok=lambda:True,problems=lambda ids,policy:[],_upstream=lambda i:{'render_candidate','render_request','motion','shots','sound_plan','sound_report','mix','sound_master'}-{i},file=lambda i:rec[i][0])
                o=dict(id='intent',kind='final-mux-intent',path=MC.path_for('intent',rate),fps=rate)
                Pj={'fps':[24,48,60],'stages':[dict(run=['{py}',MC.COMMAND,'intent'],inputs=list(kinds),makes=[o])]}
                wav=MagicMock();wav.__enter__.return_value=wav
                for f,value in [('getframerate',48000),('getnchannels',2),('getsampwidth',2),('getnframes',N),('readframes',mock_data)]:getattr(wav,f).return_value=value
                def read(m,i):return mix_bytes if i=='mix' else MW.enc(docs[i])
                with ExitStack() as st:
                    for mod,fn,kwargs in ((MC.CW,'selected_tree',{'return_value':(live,SimpleNamespace(),rec)}),(MC.PC,'approved',{}),(MW,'security',{'return_value':['inert']}),(MW,'read',{'side_effect':read}),(MW,'live_master',{}),(Path,'iterdir',{'return_value':[Path(f'f{n}.png') for n in range(len(C['rates'][str(rate)]))]}),(MW,'safe_path',{'side_effect':lambda base,p:base/p}),(MW,'steady',{'return_value':pixels}),(MW.cv2,'imdecode',{'return_value':image}),(MW.AL,'wav_duration',{'return_value':clk.duration}),(MW.wave,'open',{'return_value':wav})):
                        st.enter_context(patch.object(mod,fn,**kwargs))
                    _,_,_,roles,r=MC.prepare(live,R,Pj,list(kinds),code,o,'intent');self.assertEqual((roles,r),({i:i for i in kinds},rate))
                    intent,rows,result=MW.preflight(live,PL.POLICY,'intent',owner=False)
                    self.assertEqual((len(rows),result['samples_per_channel'],intent['rate']),(len(clk.full_export(rate)),N,[rate,1]))
                    D['clock' if local else 'input_sha256']['samples_per_channel' if local else 'shots']=N-1 if local else 'wrong'
                    with self.assertRaises(ValueError):MW.preflight(live,PL.POLICY,'intent',owner=False)
if __name__=='__main__':unittest.main()
