"""Explicit original editorial mix targets, never auto sound, gain or silence.

Source audio-intent carries named native half-open intervals and exact 48k
clock. A requested quiet interval is not measured quiet and may not erase a
planned effect or protected full-shot original narrator slot.
"""
import copy,math,re
from fractions import Fraction
from grey3d.motion3_clock import MotionClock,exact_index
FORMAT='native-mix-requirements-1'
RATE=48000
def need(ok,msg):
    if not ok:raise ValueError(msg)
def at(t):return exact_index(Fraction(t)*RATE,'exact authored mix 48k sample')
def overlap(a,b):return max(a[0],b[0])<min(a[1],b[1])
def num(x):return type(x) in (int,float) and math.isfinite(x)
def reason(x):return isinstance(x,str) and len(x.strip())>=8
def unique_names(x):return type(x) is list and bool(x) and all(isinstance(i,str) and i for i in x) and len(x)==len(set(x))
def declared(v,clock=None,shots=None,plan_shots=None):
    if v is None:return None
    need(type(v) is dict and set(v)=={'format','clock','loudness','silences'} and v['format']==FORMAT,'wrong exact authored mix requirements format')
    k=v['clock'];need(type(k) is dict and set(k)=={'hz','samples_n','sample_rate','samples_per_channel'} and k['sample_rate']==RATE and type(k['sample_rate']) is int,'wrong exact authored mix clock')
    need(type(k['hz']) is list and len(k['hz'])==2 and all(type(i) is int and i>0 for i in k['hz']) and type(k['samples_n']) is int,'invalid exact authored native clock')
    C=MotionClock(k['hz'],k['samples_n'])
    need(k['hz']==[C.hz.numerator,C.hz.denominator] and type(k['samples_per_channel']) is int and k['samples_per_channel']==at(C.duration),'authored mix sample clock differs')
    if clock is not None:need((C.hz,C.samples_n)==(clock.hz,clock.samples_n),'authored mix requirements belong to another native clock')
    loud=v['loudness']
    if loud is not None:
        need(type(loud) is dict and set(loud)=={'lufs','tolerance','reason'} and num(loud['lufs']) and -60<=loud['lufs']<=0 and num(loud['tolerance']) and 0<loud['tolerance']<=3 and reason(loud['reason']),'invalid explicit bounded loudness target/tolerance/reason')
    rows=v['silences'];need(type(rows) is list,'explicit silence roster required')
    seen=set();end=0
    for r in rows:
        need(type(r) is dict and set(r)=={'id','native_range','shot_ids','source_ids','reason'} and isinstance(r['id'],str) and re.fullmatch(r'[A-Za-z0-9_.:-]{1,96}',r['id']) and r['id'] not in seen and reason(r['reason']),'invalid/duplicate authored silence identity or reason')
        seen.add(r['id']);z=r['native_range']
        need(type(z) is list and len(z)==2 and all(type(i) is int for i in z) and end<=z[0]<z[1]<=C.terminal_i,'overlapping/reordered/out-of-bounds authored silence')
        end=z[1];[at(C.time(i)) for i in z]
        need(unique_names(r['shot_ids']) and unique_names(r['source_ids']),'exact source shot/unit roster required for authored silence')
        if shots is not None:
            q=[s for s in shots if overlap(s['i'],z)]
            need(r['shot_ids']==[s['id'] for s in q],'authored silence belongs to another shot scope')
            if plan_shots is not None:
                by={s['id']:s for s in plan_shots}
                want=list(dict.fromkeys(u for s in q for u in by[s['id']]['units']))
                need(r['source_ids']==want,'authored silence belongs to another source unit scope')
    return copy.deepcopy(v)

def plan_fields(requirements,clock,shots,cues,slots):
    d=declared(requirements,clock,shots)
    if d is None:return None,[]
    rows=[]
    for r in d['silences']:
        a,b=r['native_range'];window=[at(clock.time(a)),at(clock.time(b))]
        for s in slots:
            z=[at(clock.time(i)) for i in s['i']]
            need(not overlap(window,z),'authored silence overlaps protected source narration/dialogue slot')
        for c in cues:
            start=at(clock.time(c['i']))
            end=at(clock.time(c['bed_i'][1])) if c.get('bed_i') else start+math.ceil(Fraction(str(c['source']['seconds_min']))*RATE)
            need(not overlap(window,[start,end]),'authored silence overlaps exact native source cue/tail')
        rows.append(dict(r,samples=window,t=[float(clock.time(a)),float(clock.time(b))]))
    if rows and rows[0]['native_range'][0]==0 and rows[-1]['native_range'][1]==clock.terminal_i and all(a['native_range'][1]==b['native_range'][0] for a,b in zip(rows,rows[1:])):
        need(d['loudness'] is None,'full authored silence conflicts with a non-silent loudness target')
    return d['loudness'],rows

def whole_authored_silence(P):
    """Legacy list of time windows is legitimate only when it covers full film.
    Narration-only with a partial planned quiet interval is not a silent film.
    """
    if P.get('cues') or P.get('slots') or not P.get('silences'):return False
    try:
        d=Fraction(str(P['seconds']));cursor=Fraction(0)
        for r in P['silences']:
            a,b=map(lambda x:Fraction(str(x)),r['t'])
            if not str(r.get('reason','')).strip() or a!=cursor or not a<b<=d:return False
            cursor=b
        return cursor==d
    except (ValueError,TypeError,KeyError,ArithmeticError):return False
