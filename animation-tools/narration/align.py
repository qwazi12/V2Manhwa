"""A4 deterministic narration-to-shot timing boundary (no TTS/ASR/render).

Inputs must be independently pinned exact bytes: narration UTF-8 text, PCM
WAV audio, measured word alignment JSON, source-obligation inventory JSON,
and authored semantic beat/shot/silence plan JSON. We validate their mutual
bindings and exact spans; we cannot establish that the waveform actually
contains the words, that the alignment measurement is accurate, that the
source inventory was exhaustive, or that the visuals tell the story. Those
remain independently reviewed upstream obligations. Legacy MP3 beat archives
need an authorized lossless PCM timeline and fresh measured alignment first;
we do not decode, transcode, synthesize, pad audio, or guess missing durations.

Schema v1 (unknown/missing fields fail):
  alignment {format:"narration-words-1", version:1, text_sha256,audio_sha256,
    audio_duration: rational seconds, words:[{i,chars:[a,b],text,
      time:[rational start,end]}]}
  scope {format:"narration-source-scope-1",version:1,source_ids:[ordered IDs]}
  plan {format:"narration-semantic-plan-1",version:1,text_sha256,audio_sha256,
    words_sha256,scope_sha256, beats:[
      {id,source_ids,word_range:[a,b],shots:[
        {id,source_ids,word_range:[a,b],fixed_silence:null|[start,end]}]}],
    silences:[{id,time:[start,end],kind:"hold"|"ambient"|"connective-action",
      intent,source_ids}]}
  Word ranges and character offsets are half-open; offsets are Unicode code
  points, not bytes. The lexical contract accepts Unicode letter/digit words
  with inner apostrophes/hyphens and combining marks; punctuation and whitespace
  are nonspoken separators, not discarded words. Unsupported script markup or
  token splits need an explicitly compatible upstream text/alignment, not guesses.
  Measured times are exact nonnegative rationals (JSON integer or [num,den]).
  Every lexical word and every complementary measured silence gap must appear.
  Spoken shots have null fixed_silence. Wordless shots must explicitly own a
  fixed positive interval inside a measured silence; no fabricated padding.
  Source IDs may repeat across consecutive shots/beats but may not rewind;
  every independently declared source ID must be covered in order. Silence
  references must lie in the union of source IDs of shots intersecting that
  measured gap (not necessarily every individual fragment). Cross-gap
  external references are unsupported, not silently authorized.

One common frame boundary grid supports 24/48/60 on the SAME native clock
(imported MotionClock). Native duration includes terminal tick; exported shot
and frame ranges are half-open. Audio duration must already fit all three
rates. Each movable cut is the nearest common frame boundary to the midpoint
of its allowed silence window (ties earlier). If none exists, block rather
than cutting a word or changing the audio. Word times between native ticks
remain exact rational native coordinates, not rounded. Exposure requests give
exact frame coverage, NOT a promise of new drawings or chosen drawing cadence.
A shot above COV-07's 3 words/s is NEEDS REVIEW and blocks automatic acceptance.
The result's verdict/blocking are clock/coverage/pace only. Independent timing
witness and verified transcription are always REQUIRED before production;
production_blocking is always true here. A forged but internally consistent
word boundary cannot be detected from metadata and hashes alone.
"""
import argparse
import hashlib
import hmac
import io
import json
import math
import re
import struct
import sys
import unicodedata
import wave
from fractions import Fraction
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT/'grey3d'))
from motion3_clock import ClockError, MotionClock, ShotClock, rational, exact_index, validate_partition

VERSION='f5-narration-align-3'
# Format controls and variation selectors are C/M categories. Hangul
# fillers are letters (Lo), and the braille blank is a symbol (So).
_BLANK_GLYPHS = '\u115f\u1160\u3164\uffa0\u2800'
RATES=(24,48,60)
WPS_LIMIT=Fraction(3)
SHA=re.compile(r'[0-9a-f]{64}\Z')
ID=re.compile(r'[A-Za-z0-9][A-Za-z0-9_.:/-]{0,127}\Z')
KINDS={'hold','ambient','connective-action'}


class AlignmentError(ValueError):
    """Invalid or incomplete timing evidence. No timing output should be used."""


def need(ok,msg):
    if not ok:
        raise AlignmentError(msg)


def sha(raw):
    need(isinstance(raw,bytes),'exact bytes required')
    return hashlib.sha256(raw).hexdigest()


def canonical(obj):
    return json.dumps(obj,sort_keys=True,separators=(',',':'),ensure_ascii=True,allow_nan=False).encode('utf-8')


def _pin(raw,digest,label):
    need(isinstance(digest,str) and SHA.fullmatch(digest),f'{label}: independently trusted SHA-256 required')
    need(hmac.compare_digest(sha(raw),digest),f'{label}: stale or wrong bytes')
    return digest


def _pairs(rows):
    d={}
    for k,v in rows:
        need(k not in d,f'duplicate JSON field {k}')
        d[k]=v
    return d


def _bad_constant(value):
    raise AlignmentError(f'nonfinite JSON constant {value}')


def _json(raw,label):
    try:
        return json.loads(raw.decode('utf-8'),object_pairs_hook=_pairs,parse_constant=_bad_constant)
    except (UnicodeError,ValueError,RecursionError,OverflowError) as exc:
        raise AlignmentError(f'{label}: {exc}') from exc


def shape(obj,keys,label):
    need(type(obj) is dict and set(obj)==set(keys.split()),f'{label}: exact fields required ({keys})')


def header(obj,fmt):
    need(obj.get('format')==fmt and type(obj.get('version')) is int and obj['version']==1,f'expected {fmt} version 1')


def ident(s,label):
    need(isinstance(s,str) and ID.fullmatch(s),f'{label}: invalid stable ID')
    return s


def index(v,label):
    need(type(v) is int and v>=0,f'{label}: nonnegative integer required')
    return v


def irange(value,label):
    need(type(value) is list and len(value)==2,f'{label}: half-open integer pair required')
    a,b=(index(v,label) for v in value)
    need(a<=b,f'{label}: reversed range')
    return a,b


def timepair(value,label):
    need(type(value) is list and len(value)==2,f'{label}: rational time pair required')
    a,b=(rational(v,label) for v in value)
    need(a<b,f'{label}: positive time duration required')
    return a,b


def rat(q):
    q=Fraction(q)
    return [q.numerator,q.denominator]


def span(a,b):
    return [rat(a),rat(b)]


def lexical(text):
    """Unicode word spans, deterministic without normalization or guessing."""
    def core(c):
        return unicodedata.category(c)[0] in 'LN'
    def mark(c):
        return unicodedata.category(c)[0]=='M'
    out=[]; i=0
    while i<len(text):
        if not core(text[i]):
            # Punctuation and whitespace are not spoken words; standalone
            # symbols/marks are ambiguous rather than silently discarded.
            c=text[i]
            need(c.isspace() or unicodedata.category(c)[0]=='P',
                 f'unsupported/ambiguous standalone symbol at character {i}')
            i+=1;continue
        a=i;i+=1
        while i<len(text):
            if core(text[i]) or mark(text[i]):
                i+=1;continue
            if text[i] in "'’-‐‑" and i+1<len(text) and core(text[i+1]):
                i+=1;continue
            break
        out.append((a,i,text[a:i]))
    need(bool(out),'narration has no lexical words')
    return out


def _riff_chunks(raw,start,end):
    """Yield exact chunk payload intervals; enforce complete zero-byte padding."""
    cursor=start
    while cursor<end:
        need(end-cursor>=8,'incomplete RIFF chunk header')
        name,size=struct.unpack_from('<4sI',raw,cursor)
        a=cursor+8;b=a+size
        need(b<=end,'RIFF chunk payload exceeds declared extent')
        padded=b+(size&1)
        need(padded<=end,'missing RIFF odd-chunk padding byte')
        if size&1:
            need(raw[b]==0,'nonzero RIFF odd-chunk padding byte')
        yield name,a,b
        cursor=padded
    need(cursor==end,'RIFF chunk partition mismatch')


# WAV waveform-list/sample-extension formats are intentionally not accepted:
# they may describe another data sequence or silence requiring additional
# decoding semantics. Metadata LIST chunks still get structural validation.
_AUDIO_NESTED={b'fmt ',b'data',b'fact',b'slnt',b'cue ',b'ds64',b'RIFF',b'RIFX',b'RF64'}


def _metadata_list(raw,a,b,depth=0):
    need(depth<=16,'excessively nested RIFF metadata LIST')
    need(b-a>=4,'missing RIFF LIST type')
    need(raw[a:a+4]!=b'wavl','ambiguous waveform LIST is unsupported')
    for name,c,d in _riff_chunks(raw,a+4,b):
        need(name not in _AUDIO_NESTED,'ambiguous nested waveform/audio chunk')
        if name==b'LIST':
            _metadata_list(raw,c,d,depth+1)


def _pcm_format(raw,a,b):
    need(b-a>=16,'incomplete PCM fmt chunk')
    tag,ch,hz,byte_rate,align,bits=struct.unpack_from('<HHIIHH',raw,a)
    need(ch>0 and hz>0 and bits in (8,16,24,32),'unsupported PCM channels, rate or bit width')
    width=bits//8
    need(align==ch*width,'PCM block alignment contradicts channels/sample width')
    need(byte_rate==hz*align,'PCM byte rate contradicts sample rate/block alignment')
    if tag==1:  # classic PCM WAVEFORMAT or WAVEFORMATEX with no extension
        need(b-a==16 or (b-a==18 and struct.unpack_from('<H',raw,a+16)[0]==0),
             'ambiguous PCM fmt extension')
    elif tag==0xfffe:  # WAVE_FORMAT_EXTENSIBLE, exact PCM subtype only
        need(b-a==40,'invalid extensible PCM fmt extent')
        extension,valid_bits,mask=struct.unpack_from('<HHI',raw,a+16)
        pcm_guid=bytes.fromhex('0100000000001000800000aa00389b71')
        need(extension==22 and raw[a+24:b]==pcm_guid and 0<valid_bits<=bits,
             'unsupported extensible PCM subtype or valid bits')
        need(mask==0 or mask.bit_count()==ch,'extensible PCM channel mask contradicts channel count')
    else:
        raise AlignmentError('audio must be uncompressed PCM WAV')
    return ch,hz,width,align


def wav_duration(audio):
    """Independent duration from a complete, unambiguous PCM RIFF/WAVE file.

    wave alone truncates partial sample frames and ignores contradictory byte
    rate/block alignment or a declared RIFF extent beyond EOF. Parse the raw
    structure first, then independently compare actual wave reader parameters
    and bytes. No speech inference, resampling, stripping or padding.
    """
    try:
        need(isinstance(audio,bytes) and len(audio)>=12,'incomplete exact RIFF/WAVE bytes')
        riff,size,wave_id=struct.unpack_from('<4sI4s',audio,0)
        need(riff==b'RIFF' and wave_id==b'WAVE','expected little-endian RIFF/WAVE container')
        need(size>=4 and size+8==len(audio),'RIFF extent differs from exact file length')
        fmt=None;data=None;fact=None
        for name,a,b in _riff_chunks(audio,12,len(audio)):
            if name==b'fmt ':
                need(fmt is None and data is None,'duplicate or late PCM fmt chunk')
                fmt=_pcm_format(audio,a,b)
            elif name==b'data':
                need(fmt is not None and data is None,'missing fmt or duplicate PCM data chunk')
                data=(a,b)
            elif name==b'fact':
                need(fact is None and b-a==4,'duplicate or invalid PCM fact chunk')
                fact=struct.unpack_from('<I',audio,a)[0]
            elif name==b'LIST':
                _metadata_list(audio,a,b)
            elif name in (b'slnt',b'ds64',b'RIFF',b'RIFX',b'RF64'):
                raise AlignmentError('ambiguous alternate waveform/audio container')
        need(fmt is not None and data is not None,'missing PCM fmt or data chunk')
        ch,hz,width,align=fmt;a,b=data
        need(b>a and (b-a)%align==0,'PCM data contains an incomplete/partial sample frame')
        n=(b-a)//align
        need(fact is None or fact==n,'PCM fact frame count contradicts data length')
        with wave.open(io.BytesIO(audio),'rb') as w:
            need(w.getcomptype()=='NONE','audio must be uncompressed PCM WAV')
            need((w.getnframes(),w.getframerate(),w.getnchannels(),w.getsampwidth())==(n,hz,ch,width),
                 'wave reader disagrees with independently parsed PCM format or frame count')
            frames=w.readframes(n)
            need(len(frames)==n*align and memoryview(frames)==memoryview(audio)[a:b],
                 'wave reader returned incomplete or different PCM sample bytes')
            need(not w.readframes(1),'wave reader reports extra PCM sample frames')
        return Fraction(n,hz)
    except (wave.Error,EOFError,ValueError,struct.error,OverflowError) as exc:
        raise AlignmentError(f'authorized PCM WAV duration unavailable: {exc}') from exc

def _source_order(ids,allowed,label):
    need(type(ids) is list and bool(ids),f'{label}: nonempty source IDs required')
    for x in ids:
        ident(x,label)
        need(x in allowed,f'{label}: unknown source ID {x}')
    order={s:i for i,s in enumerate(allowed)}
    nums=[order[x] for x in ids]
    need(len(set(ids))==len(ids) and nums==sorted(nums),f'{label}: duplicate/reordered source IDs')
    return ids


def _coverage(seen,expected,label):
    pos={x:i for i,x in enumerate(expected)}
    numbers=[pos[x] for x in seen]
    need(numbers==sorted(numbers) and set(seen)==set(expected),f'{label}: omitted or reordered source IDs')


def _words(obj,text,hashes,duration):
    shape(obj,'format version text_sha256 audio_sha256 audio_duration words','word alignment')
    header(obj,'narration-words-1')
    need(obj['text_sha256']==hashes['text'] and obj['audio_sha256']==hashes['audio'],'word alignment binds stale text/audio')
    need(rational(obj['audio_duration'],'measured duration')==duration,'measured duration differs from actual PCM duration')
    tokens=lexical(text)
    need(type(obj['words']) is list and len(obj['words'])==len(tokens),'missing/extra measured words')
    rows=[]; cursor=Fraction(0)
    for i,(row,(a,b,token)) in enumerate(zip(obj['words'],tokens)):
        shape(row,'i chars text time',f'word {i}')
        need(index(row['i'],'word ID')==i and irange(row['chars'],'word chars')==(a,b) and row['text']==token,
             f'word {i}: omitted, reordered, duplicated or invented narration token')
        t,u=timepair(row['time'],f'word {i} time')
        need(cursor<=t and u<=duration,f'word {i}: overlapping, unordered or out-of-audio speech spans')
        rows.append(dict(i=i,chars=[a,b],text=token,t=t,u=u));cursor=u
    return rows


def _gaps(words,duration):
    out=[];a=Fraction(0)
    for i,w in enumerate(words):
        if a<w['t']:
            out.append((f'gap:{i}',a,w['t']))
        a=w['u']
    if a<duration:
        out.append((f'gap:{len(words)}',a,duration))
    return out


def _silences(rows,gaps,source_ids):
    need(type(rows) is list and len(rows)==len(gaps),'every measured silence gap needs an explicit visual obligation')
    out=[]
    for row,(gid,a,b) in zip(rows,gaps):
        shape(row,'id time kind intent source_ids',f'silence {gid}')
        need(row['id']==gid and timepair(row['time'],gid)==(a,b),'missing, duplicate, reordered or changed silence interval')
        need(row['kind'] in KINDS if isinstance(row['kind'],str) else False,f'{gid}: unsupported silence action')
        intent=row['intent']
        need(isinstance(intent,str),f'{gid}: explicit visual intent required')
        # Count content only. Do not alter signed text, offsets or the input pins.
        visible=[c for c in intent if c not in _BLANK_GLYPHS and unicodedata.category(c)[0] in 'LNPS']
        need(len(visible)>=8 and any(unicodedata.category(c)[0] in 'LN' for c in visible),
             f'{gid}: explicit visible visual intent required (not formatting characters)')
        refs=_source_order(row['source_ids'],source_ids,gid)
        out.append(dict(id=gid,t=a,u=b,kind=row['kind'],intent=row['intent'],source_ids=refs))
    return out


def _plan(plan,scope,words,duration,hashes,*,canonical_chapter_shots=None):
    shape(scope,'format version source_ids','source scope')
    header(scope,'narration-source-scope-1')
    ids=scope['source_ids']
    need(type(ids) is list and bool(ids),'nonempty independent source inventory required')
    for i in ids:ident(i,'source scope')
    need(len(set(ids))==len(ids),'duplicate independent source ID')
    shape(plan,'format version text_sha256 audio_sha256 words_sha256 scope_sha256 beats silences','semantic plan')
    header(plan,'narration-semantic-plan-1')
    for k in ('text','audio','words','scope'):
        need(plan[k+'_sha256']==hashes[k],f'plan has stale {k} hash')
    need(type(plan['beats']) is list and bool(plan['beats']),'ordered semantic beats required')
    if canonical_chapter_shots is not None:
        # The chapter caller independently derives this exact roster from
        # canonical source. A continuing physical beat may be visible in
        # multiple shots. Only that exact source overlap is accepted here.
        expected=[(s['id'],s['beat_id'],s['source_ids']) for s in canonical_chapter_shots]
        actual=[(s['id'],b['id'],s['source_ids']) for b in plan['beats'] for s in b['shots']]
        need(actual==expected and ids==list(dict.fromkeys(u for _,_,refs in expected for u in refs)),'foreign canonical repeated chapter shot/source scope')
    shots=[];beats=[];beat_ids=set();shot_ids=set();source_seen=[];cursor=0
    for beat in plan['beats']:
        shape(beat,'id source_ids word_range shots','beat')
        bid=ident(beat['id'],'beat ID'); need(bid not in beat_ids,'duplicate beat ID');beat_ids.add(bid)
        refs=_source_order(beat['source_ids'],ids,bid);source_seen.extend(refs)
        a,b=irange(beat['word_range'],bid)
        need(a==cursor and b<=len(words),f'{bid}: omitted/repeated/reordered words')
        need(type(beat['shots']) is list and bool(beat['shots']),f'{bid}: explicit shots required')
        start_count=len(shots); seen=[]; scursor=a
        for shot in beat['shots']:
            shape(shot,'id source_ids word_range fixed_silence','shot')
            sid=ident(shot['id'],'shot ID');need(sid not in shot_ids,'duplicate shot ID');shot_ids.add(sid)
            srefs=_source_order(shot['source_ids'],refs,sid);seen.extend(srefs)
            x,y=irange(shot['word_range'],sid)
            need(x==scursor and y<=b,f'{sid}: omitted/repeated/reordered beat words')
            fixed=shot['fixed_silence']
            if x==y:
                need(fixed is not None,f'{sid}: speechless shot needs explicit fixed silence interval')
                t,u=timepair(fixed,sid)
                prev=words[x-1]['u'] if x else Fraction(0)
                nxt=words[x]['t'] if x<len(words) else duration
                need(prev<=t and u<=nxt,f'{sid}: fixed silence crosses speech or audio boundary')
                fixed=(t,u)
            else:
                need(fixed is None,f'{sid}: fixed silence declared for speaking shot')
            shots.append(dict(id=sid,beat_id=bid,source_ids=srefs,word_range=(x,y),fixed=fixed));scursor=y
        need(scursor==b,f'{bid}: shot coverage does not cover beat words')
        if canonical_chapter_shots is None:_coverage(seen,refs,bid+' shot coverage')
        else:need(list(dict.fromkeys(seen))==refs,bid+' exact canonical continuation source coverage')
        beats.append(dict(id=bid,source_ids=refs,word_range=[a,b],shot_range=[start_count,len(shots)]));cursor=b
    need(cursor==len(words),'semantic beats omit narration words')
    if canonical_chapter_shots is None:_coverage(source_seen,ids,'beat coverage')
    else:need(list(dict.fromkeys(source_seen))==ids,'missing or reordered exact canonical chapter source cohorts')
    return beats,shots,_silences(plan['silences'],_gaps(words,duration),ids)


def _ceil(x):
    return -((-x.numerator)//x.denominator)


def _floor(x):
    return x.numerator//x.denominator


def _cuts(shots,words,clock):
    grid=math.lcm(*(clock.export_step(fps) for fps in RATES))
    hz=clock.hz
    cuts=[0]
    first,last=shots[0],shots[-1]
    if first['fixed'] is not None:
        need(first['fixed'][0]==0,'initial fixed silence shot must start at audio origin')
    if last['fixed'] is not None:
        need(last['fixed'][1]==clock.duration,'terminal fixed silence shot must end at audio end')
    for prev,nxt in zip(shots,shots[1:]):
        boundary=prev['word_range'][1]
        need(boundary==nxt['word_range'][0],'internal shot word partition mismatch')
        low=words[boundary-1]['u'] if boundary else Fraction(0)
        high=words[boundary]['t'] if boundary<len(words) else clock.duration
        exact=[]
        if prev['fixed'] is not None:exact.append(prev['fixed'][1])
        if nxt['fixed'] is not None:exact.append(nxt['fixed'][0])
        if exact:
            need(all(x==exact[0] for x in exact),'adjacent explicit silence shots have a gap or overlap')
            low=max(low,exact[0]);high=min(high,exact[0])
        a=max(_ceil(low*hz/grid),cuts[-1]//grid+1)
        b=_floor(high*hz/grid)
        need(a<=b,f'CUT-01 {prev["id"]}->{nxt["id"]}: no common frame boundary inside measured silence without cutting speech')
        mid=(low+high)*hz/(2*grid)
        k=_floor(mid)
        # nearest to midpoint; exact half ties earlier
        if mid-k>Fraction(1,2):k+=1
        cuts.append(min(max(k,a),b)*grid)
    cuts.append(clock.terminal_i)
    slices=[]
    for sh,a,b in zip(shots,cuts,cuts[1:]):
        need(a<b,f'{sh["id"]}: zero or overlapping shot timing')
        if sh['fixed'] is not None:
            need((clock.time(a),clock.time(b))==sh['fixed'],f'{sh["id"]}: fixed silence does not match exact frame boundaries')
        else:
            x,y=sh['word_range']
            need(clock.time(a)<=words[x]['t'] and words[y-1]['u']<=clock.time(b),f'{sh["id"]}: cut crosses speech')
        slices.append(ShotClock(clock,clock,a,b,a))
    for fps in RATES:validate_partition(clock,slices,fps)
    return slices,grid


def _native_span(t,u,hz):
    return span(t*hz,u*hz)


def _align(text_bytes,audio_bytes,words_bytes,scope_bytes,plan_bytes,expected_hashes,hz,*,canonical_chapter_shots=None):
    need(type(expected_hashes) is dict and set(expected_hashes)=={'text','audio','words','scope','plan'},'exact trusted input hash ledger required')
    sources=dict(text=text_bytes,audio=audio_bytes,words=words_bytes,scope=scope_bytes,plan=plan_bytes)
    hashes={k:_pin(v,expected_hashes[k],k) for k,v in sources.items()}
    try:text=text_bytes.decode('utf-8')
    except UnicodeError as exc:raise AlignmentError('narration must be UTF-8') from exc
    duration=wav_duration(audio_bytes)
    rate=rational(hz,'native Hz',positive=True)
    terminal=exact_index(duration*rate,'audio duration in native samples')
    clock=MotionClock(rate,terminal+1)
    # No terminal rounding or rate choice.
    for fps in RATES:clock.export_step(fps)
    words=_words(_json(words_bytes,'word alignment'),text,hashes,duration)
    beats,shots,silences=_plan(_json(plan_bytes,'plan'),_json(scope_bytes,'scope'),words,duration,hashes,canonical_chapter_shots=canonical_chapter_shots)
    slices,grid=_cuts(shots,words,clock)
    # A gap can straddle a cut: its source references may be used by either
    # intersecting shot. Do not silently accept globally valid but disjoint
    # forward/backward sources or invent a cross-reference permission.
    for silence in silences:
        scope=set()
        for shot,sl in zip(shots,slices):
            if max(silence['t'],clock.time(sl.start_i))<min(silence['u'],clock.time(sl.end_i)):
                scope.update(shot['source_ids'])
        need(set(silence['source_ids'])<=scope,
             f"{silence['id']}: source reference outside union of intersecting shots")
    result_shots=[]; mapped_words=[]; findings=[]; silence_portions=[]
    for sh,sl in zip(shots,slices):
        a,b=sl.start_i,sl.end_i;t,u=clock.time(a),clock.time(b);x,y=sh['word_range']
        fps_ranges={}
        for fps in RATES:
            r=sl.frame_range(fps)
            fps_ranges[str(fps)]=dict(frame_range=[r.start,r.stop],frames=len(r),drawing_cadence=None,authority='timing-request-only')
        if Fraction(y-x)>WPS_LIMIT*(u-t):
            findings.append(dict(rule='COV-07',verdict='NEEDS REVIEW',shot=sh['id'],native_range=[a,b],words=y-x,
                                 words_per_second=rat(Fraction(y-x)/(u-t)),limit=rat(WPS_LIMIT),
                                 reason='spoken words exceed inherited 3 words/second shot guideline; do not automatically approve'))
        result_shots.append(dict(id=sh['id'],beat_id=sh['beat_id'],source_ids=sh['source_ids'],word_range=[x,y],
                                 time=span(t,u),native_range=[a,b],duration=rat(u-t),exposure_requests=fps_ranges))
        for w in words[x:y]:
            mapped_words.append(dict(i=w['i'],chars=w['chars'],text=w['text'],shot_id=sh['id'],beat_id=sh['beat_id'],
                                     time=span(w['t'],w['u']),native_exact=_native_span(w['t'],w['u'],rate)))
        for s in silences:
            low=max(s['t'],t);high=min(s['u'],u)
            if low<high:
                silence_portions.append(dict(id=s['id'],shot_id=sh['id'],beat_id=sh['beat_id'],time=span(low,high),
                                             native_exact=_native_span(low,high,rate),kind=s['kind'],intent=s['intent'],source_ids=s['source_ids']))
    need([x['i'] for x in mapped_words]==list(range(len(words))),'internal word coverage mismatch')
    # Independent exact partition across speech and silence fragments.
    intervals=[]
    for row in mapped_words+silence_portions:intervals.append(tuple(rational(v) for v in row['time']))
    cursor=Fraction(0)
    for t,u in sorted(intervals):
        need(t==cursor and u>t,'internal speech/silence timeline gap or overlap');cursor=u
    need(cursor==duration,'internal final timeline mismatch')
    for beat in beats:
        first,last=beat.pop('shot_range')
        beat['shot_ids']=[s['id'] for s in result_shots[first:last]]
        beat['native_range']=[result_shots[first]['native_range'][0],result_shots[last-1]['native_range'][1]]
    payload=dict(format='narration-aligned-timing-1',version=1,rule_version=VERSION,
                 authority='timing-only-no-semantic-or-audio-reading-proof',input_sha256=hashes,
                 duration=rat(duration),hz=rat(rate),samples_n=clock.samples_n,common_cut_step_native=grid,
                 export_frames={str(f):len(clock.full_export(f)) for f in RATES},
                 beats=beats,shots=result_shots,words=mapped_words,silence_obligations=silence_portions,
                 verdict='NEEDS REVIEW' if findings else 'PASS',blocking=bool(findings),findings=findings,
                 timing_witness=dict(status='NEEDS REVIEW',provided_alignment_sha256=hashes['words'],
                     independent_verified_transcription_required=True,
                     independent_word_time_witness_required=True,
                     reason='Exact audio/text hashes and valid timestamp metadata do not prove spoken words or timestamp accuracy'),
                 production_blocking=True)
    return payload


def align(text_bytes,audio_bytes,words_bytes,scope_bytes,plan_bytes,expected_hashes,hz=240):
    """Pinned bytes -> deterministic timing result; invalid evidence raises AlignmentError."""
    try:return _align(text_bytes,audio_bytes,words_bytes,scope_bytes,plan_bytes,expected_hashes,hz)
    except ClockError as exc:raise AlignmentError(str(exc)) from exc


def main(argv=None):
    p=argparse.ArgumentParser(description=__doc__)
    for k in ('text','audio','words','scope','plan'):
        p.add_argument('--'+k,required=True,type=Path)
        p.add_argument('--'+k+'-sha256',required=True)
    p.add_argument('--hz',type=int,default=240)
    args=p.parse_args(argv)
    try:
        kinds=('text','audio','words','scope','plan')
        out=align(*(getattr(args,k).read_bytes() for k in kinds),{k:getattr(args,k+'_sha256') for k in kinds},hz=args.hz)
        sys.stdout.buffer.write(canonical(out)+b'\n')
        return 2 if out['blocking'] else 0
    except (AlignmentError,OSError) as exc:
        sys.stderr.write('BLOCKED: '+str(exc)+'\n')
        return 1


if __name__=='__main__':
    raise SystemExit(main())
