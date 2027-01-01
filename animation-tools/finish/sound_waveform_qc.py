"""Independent PCM-array QA metadata, no media IO or synthesis.

Digital nonzero timing is not measured acoustic onset, audibility, or silence.
Source authority is separate from PCM geometry: existing registered exact
rights/listening and actual bytes must be verified by the consuming gate.
No gain, fades, normalization, pan, source trimming or camera model adoption.
"""
import hashlib
import numpy as np
from finish import sound_assets as A
VERSION='local-sfx-waveform-work-1'
RATE=48000

def need(ok,msg):
    if not ok:raise ValueError(msg)
def sha(x):
    h=hashlib.sha256()
    for i in range(0,len(x),RATE*5):h.update(x[i:i+RATE*5].astype('<i2',copy=False).tobytes())
    return h.hexdigest()
def metrics(x):
    need(type(x) is np.ndarray and x.dtype==np.dtype('<i2') and x.ndim==2 and x.shape[1] in (1,2) and 0<len(x)<=RATE*900,'exact bounded PCM16 sample geometry required')
    first=None;last=None;count=0;peak=[0]*x.shape[1];sums=[0]*x.shape[1];clipped=[0]*x.shape[1]
    for i in range(0,len(x),RATE*5):
        z=x[i:i+RATE*5].astype(np.int64);p=np.abs(z);active=np.flatnonzero(np.any(z!=0,axis=1))
        if active.size:
            if first is None:first=i+int(active[0])
            last=i+int(active[-1]);count+=len(active)
        for c in range(x.shape[1]):
            peak[c]=max(peak[c],int(p[:,c].max()));sums[c]+=int(z[:,c].sum());clipped[c]+=int(np.count_nonzero(p[:,c]>=32767))
    return dict(pcm_sha256=sha(x),channels=x.shape[1],samples_per_channel=len(x),first_nonzero=first,last_nonzero=last,nonzero_frames=count,leading_zero_frames=first if first is not None else len(x),trailing_zero_frames=len(x)-last-1 if last is not None else len(x),peak_abs_pcm16=peak,sum_pcm16=sums,clipped_or_fullscale_samples=clipped,entry_pcm16=[int(v) for v in x[0]],exit_pcm16=[int(v) for v in x[-1]])

def witness(a,raw_pin,pcm_sha256,array):
    """Exact caller-trusted registered source ref + decoded PCM witness.
    This pure numerical helper does not establish raw byte identity itself.
    """
    need(raw_pin==a['blob'] and a.get('measured_pcm') and not a.get('issues'),'foreign or unresolved exact source declaration')
    for ref in (raw_pin,a['rights'],a['rights_record']['proof']):
        A.exact(ref,'id version fp sha256','waveform exact source/rights ref')
        need(A.text(ref['id']) and type(ref['version']) is int and ref['version']>0 and all(isinstance(ref[k],str) and len(ref[k])==64 and all(c in '0123456789abcdef' for c in ref[k]) for k in ('fp','sha256')),'invalid exact documentary identity/version')
    meta=a['measured_pcm'];need(meta['rate']==RATE and meta['encoding']=='PCM16LE_RIFF_WAVE' and meta['channels'] in (1,2) and meta['samples_per_channel']==a['duration_samples'],'source PCM declaration unsupported')
    M=metrics(array);need(M['channels']==meta['channels'] and M['samples_per_channel']==meta['samples_per_channel'] and M['pcm_sha256']==pcm_sha256,'missing/changed exact source PCM witness')
    credit=A.attribution_record(a);need(credit==a['attribution_requirement'],'wrong exact documentary credit record')
    need(type(a['onset_sample']) is int and 0<=a['onset_sample']<len(array),'invalid exact declared event onset')
    return dict(source=raw_pin,rights=a['rights'],attribution=credit,declared_onset=a['onset_sample'],source_class=a['class'],source_material=a['material'],metrics=M,source_authority='CURRENT_RAW_BYTES_AND_OWNER_RIGHTS_INDEPENDENT_LISTENING_NOT_VERIFIED_BY_NUMERIC_HELPER')

def contribution_activity(clip,film_start):
    z=metrics(clip);need(type(film_start) is int and film_start>=0,'invalid exact film event onset')
    issues=[]
    if z['first_nonzero'] is None:issues.append('FAIL_SELECTED_SLICE_DIGITALLY_ZERO')
    if any(z['clipped_or_fullscale_samples']):issues.append('FAIL_SELECTED_SLICE_FULLSCALE_CLIPPING')
    if z['first_nonzero'] not in (None,0):issues.append('REVIEW_DECLARED_ONSET_PRECEDES_FIRST_DIGITAL_ACTIVITY')
    if any(z['entry_pcm16']) or any(z['exit_pcm16']):issues.append('REVIEW_NONZERO_CONTRIBUTION_BOUNDARY_NO_AUDIBLE_CLICK_CLAIM')
    return dict(metrics=z,first_nonzero_film_sample=None if z['first_nonzero'] is None else film_start+z['first_nonzero'],last_nonzero_film_sample=None if z['last_nonzero'] is None else film_start+z['last_nonzero'],issues=issues,authority='DIGITAL_ACTIVITY_NOT_MEASURED_ACOUSTIC_ONSET_OR_AUDIBILITY')

def cue_work(editorial,asset,binding,source_witness,array):
    """Exact selected source contribution, not a gain or timing adjustment.
    A leading digital zero is an onset discrepancy to review, not an
    automatically audible delay; a zero-crossing can be legitimate.
    """
    need(editorial['format']=='sound-editorial-1' and editorial['sample_rate']==RATE and editorial['rates']==[24,48,60],'foreign editorial frame/sample clock')
    need(not ({'gain','pan','acoustic_model','camera_gain'}&set(binding)),'unapproved waveform assignment gain/pan/model')
    cs={c['id']:c for c in editorial['cues']};need(len(cs)==len(editorial['cues']) and binding['cue'] in cs,'missing or duplicate exact cue')
    c=cs[binding['cue']];a,b=c['samples'];x,y=binding['asset_samples']
    need(c['status']=='CANDIDATE_EXACT_CAUSE' and not c['reasons'] and not c['voice_overlap'] and binding['status']=='CANDIDATE_LOCAL_BINDING' and not binding['reasons'],'source or assignment remains unresolved')
    need(binding['cause']==c['cause'] and binding['film_samples']==[a,b] and binding['asset']==asset['id'] and binding['asset_source']==asset['blob'] and binding['rights_source']==asset['rights'],'foreign cue/source/rights assignment')
    need(asset['class']==c['kind'] and asset['material']==c['material'] and source_witness==witness(asset,asset['blob'],source_witness['metrics']['pcm_sha256'],array),'stale source waveform witness')
    need(all(type(i) is int for i in (a,b,x,y)) and 0<=a<b<=editorial['samples_per_channel'] and 0<=x<y<=len(array) and b-a==y-x and x==asset['onset_sample'],'wrong exact event/source onset or duration')
    need(not any(max(a,s['samples'][0])<min(b,s['samples'][1]) for s in editorial['voice_slots']),'protected narration overlap')
    activity=contribution_activity(array[x:y],a);z=activity['metrics'];issues=activity['issues']
    if source_witness['attribution']['text'] is not None:issues.append('HOLD_REQUIRED_DELIVERY_ATTRIBUTION')
    return dict(format=VERSION,editorial_sha256=A.W.sha(A.W.canon(editorial)),cue=c['id'],cause=c['cause'],source=asset['blob'],rights=asset['rights'],film_samples=[a,b],asset_samples=[x,y],source_pcm_sha256=source_witness['metrics']['pcm_sha256'],selected_pcm=z,first_nonzero_film_sample=None if z['first_nonzero'] is None else a+z['first_nonzero'],last_nonzero_film_sample=None if z['last_nonzero'] is None else a+z['last_nonzero'],issues=issues,source_authority=source_witness['source_authority'],actual_acoustic_onset=None,actual_audibility=None,approved_gain=None,approved_pan=None,status='FAIL' if any(i.startswith('FAIL') for i in issues) else 'NEEDS REVIEW',production_eligible=False)
