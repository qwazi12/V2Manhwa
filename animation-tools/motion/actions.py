"""ACTIONS: what a body is asked to do, as named phases with constraints. No positions of any scene are here.

A Body is one person's plan over the whole time: where each foot is planted and when, how low the body sits, where it faces, what each hand is
after, where the eyes go, and when its balance is its own, lost, or given back. An action only edits that plan; solve.py turns it into joints.
Every length is a share of the body (leg, arm, hip width) or comes from the request; every time comes from the request or from sqrt(leg / g).
What cannot be done is refused with a record (Refused): a bone is never stretched and a number is never bent to fit.

  idle  look  turn  walk  run  stop  plant  brace  slip  fall  stand_up  reach  grab  carry  give  support  pull  release  recover
PHASES names the parts of each; a request may give their sample ranges, else the shares written here are used."""
import math
import numpy as np
try:from . import performance as PERF
except ImportError:import performance as PERF

G = 9.81
AMAX = 7.0                    # m/s2 a body may ask of the ground whatever the surface says: blocking.py AMAX, as gates/support.py uses it
TURN_RATE = 720.              # degrees/s: gates/temporal.py TURN plain, review level. A faster turn is refused
REACTION = .2                 # s before anyone answers something seen: plan/actions.json limits.reaction_s (a rounded textbook value)
BREATH = 4.                   # s for one breath at rest                                                         [engineering choice]
STEP_MAX, STANCE_RUN = .4, .4 # share of the leg a flat-footed step, and the hip's travel over a planted running foot, may cover: more needs the heel to lift, which is not built
PHASES = dict(point=('prepare','extend','hold','return'),bow=('prepare','bend','hold','return'),wave=('prepare','raise','swing_out','swing_back','lower'),grounded_jump=('prepare','takeoff','flight','absorb','settle'),prop_route_leg=('action',), prop_carry=('start','cycle','settle'), prop_lift=('take_load','raise'), prop_place=('lower','unload'), nod=('down','up'), idle=('breathe',), look=('turn_to', 'hold'), turn=('pivot',), walk=('start', 'cycle', 'settle'), run=('start', 'cycle', 'settle'), stop=('brake', 'settle'),
              elevated_step=('anticipate','swing','hold'), crouch=('anticipate','lower','hold'), plant=('lift', 'swing', 'set'), brace=('set', 'lower', 'hold'), slip=('unweight', 'slide', 'lost'), fall=('lean', 'tip', 'flight'), stand_up=('rise', 'settle'),
              reach=('extend', 'hover'), grab=('approach', 'close', 'hold'), carry=('lift', 'hold'), give=('offer', 'hold'), support=('take_load', 'hold'), pull=('load', 'draw', 'settle'),
              release=('open', 'withdraw'), hold_prop=('hold',), recover=('step', 'settle'))
SHARES = dict(look=(.4, .6), brace=(.45, .35, .2), slip=(.2, .5, .3), fall=(.35, .25, .4), stand_up=(.8, .2), reach=(.8, .2), grab=(.45, .25, .3), carry=(.5, .5), give=(.6, .4),
              support=(.4, .6), pull=(.2, .6, .2), release=(.4, .6), plant=(.15, .6, .25), recover=(.7, .3), stop=(.8, .2))


class Refused(Exception):
    """a request that cannot be carried out, with what was asked, what is possible and where"""
    def __init__(self, request, why, **facts): super().__init__(why); self.record = dict(request=request, why=why, **facts)


def ease(x): x = np.clip(x, 0., 1.); return x**3 * (10 - 15 * x + 6 * x * x)          # position, speed and acceleration all start and end at rest
def ease_area(x): x = np.clip(x, 0., 1.); return x**4 * (2.5 - 3 * x + x * x)          # its integral
def bump(x): x = np.clip(x, 0., 1.); return 64 * x**3 * (1 - x)**3
def heading(deg): a = math.radians(deg); return np.array([math.sin(a), 0., math.cos(a)])   # facing: degrees from +z, + to the body's own left
def left_of(deg): a = math.radians(deg); return np.array([math.cos(a), 0., -math.sin(a)])  # up x facing
def bearing(v): return math.degrees(math.atan2(v[0], v[2]))
def wrap(d): return (d + 180.) % 360. - 180.


def ramp(arr, a, b, delta):
    """add `delta` to a track, eased in over samples a to b and kept afterwards"""
    b = max(b, a + 1); k = np.arange(a, min(b, len(arr) - 1) + 1); arr[k] += np.multiply.outer(ease((k - a) / (b - a)), delta); arr[b + 1:] += delta


def phases(rq):
    """sample ranges of the request's phases: its own where given, else the action's shares of its length"""
    names = PHASES[rq['verb']]; a, b = rq['i']; given = rq.get('phases') or {}
    if rq['verb']=='release' and 'hold_before_open' in given:names=('hold_before_open',*names)
    if given:
        if set(given)!=set(names):raise Refused(rq['id'],'explicit phases must provide each named phase exactly once')
        cursor=a
        for n in names:
            v=given[n]
            if not isinstance(v,(list,tuple)) or len(v)!=2 or any(type(x) is not int for x in v) or v[0]!=cursor or v[1]<=cursor:raise Refused(rq['id'],f'phase {n}: phases must be ordered, nonempty and contiguous')
            cursor=v[1]
        if cursor!=b:raise Refused(rq['id'],'phases must cover the complete request exactly')
        return {n:list(given[n]) for n in names}
    shares = SHARES.get(rq['verb'], (1,) * len(names)); cuts = [a + round((b - a) * sum(shares[:k]) / sum(shares)) for k in range(len(names) + 1)]
    if any(b<=a for a,b in zip(cuts,cuts[1:])):raise Refused(rq['id'],'request too short to allocate each action phase')
    return {n: [cuts[k], cuts[k + 1]] for k, n in enumerate(names)}


class Body:
    def __init__(self, W, id, measures, hz, n, at, facing, surface, ground_y, posture='standing'):
        self.W, self.id, self.M, self.hz, self.n = W, id, measures, hz, n; z = np.zeros(n); M = measures
        self.stances = {s: [dict(a=0, b=n - 1, p=np.array([at[0], ground_y, at[1]]) + left_of(facing) * M['hip_half'] * (1 if s == 'L' else -1) - heading(facing) * M['sole_fwd'], yaw=float(facing), surface=surface, mode='plant', reason='stands')] for s in 'LR'}
        self.crouch = np.full(n, M['crouch'] if posture == 'crouching' else 0.); self.yaw = np.full(n, float(facing)); self.lean = z.copy(); self.ext = np.zeros((n, 3)); self.push = np.ones(n)
        self.flights, self.spans, self.gaze, self.events, self.states, self.loose_from = [], [], [], [], [], None
        self.head_gestures=[];self.elevated_steps=[];self.hand_waves=[];self.hand_points=[]
        self.arm = {s: dict(flex=z.copy(), elbow=np.full(n, M['elbow_rest']), goals=[]) for s in 'LR'}; self.close = {s: z.copy() for s in 'LR'}; self.grips = []; self.travel = None; self.holds_me = []

    # ---- where things stand at a sample
    def stance(self, s, k): return next((st for st in self.stances[s] if st['a'] <= k <= st['b']), None)
    def last(self, s): return self.stances[s][-1]
    def ground(self, s, k=None): st = self.last(s) if k is None else (self.stance(s, k) or self.last(s)); return st['p'] if st.get('path') is None else st['path'][-1]
    def centre(self):
        """the point between the feet as last planted, on the ground, under where the body will stand"""
        return sum(self.ground(s) + heading(self.last(s)['yaw']) * self.M['sole_fwd'] for s in 'LR') / 2
    def facing(self, k): return float(self.yaw[min(k, self.n - 1)])

    def step(self, rq, s, lift, land, p, yaw, mode='plant', path=None, reason='',surface=None):
        cur = self.last(s)
        if not cur['a'] < lift < land < self.n - 1: raise Refused(rq['id'], f'{self.id}: no time for the {s} foot to step: lift {lift}, land {land}, planted since {cur["a"]}', actor=self.id)
        p = np.array(p, float); sid = self.W.footing(self, rq, s, p if path is None else path[-1], yaw,required=surface); p[1] = self.W.surfaces[sid]['y']
        if path is not None:
            path[:,1]=p[1]
            if any(self.W.footing(self,rq,s,q,yaw)!=sid for q in path):
                raise Refused(rq['id'],'sliding path changes support surface; boundary transition not solved',actor=self.id)
        cur['b'] = lift; self.stances[s].append(dict(a=land, b=self.n - 1, p=p, yaw=float(yaw), surface=sid, mode=mode, path=path, reason=reason or rq['verb']))
        return self.last(s)

    def state(self, rq, purpose, attention=None): self.states.append(dict(i=list(rq['i']), action=rq['verb'], request=rq['id'], purpose=purpose, attention=attention))
    def goal(self, s, k): return next((g for g in reversed(self.arm[s]['goals']) if g['a'] <= k and (g['c'] is None or k <= g['d'])), None)


def side_of(B, W, rq, toward=None, what='hand'):
    """the side a request names. When it names none the choice is declared, never silent: the side nearer the target, else the right."""
    if rq.get('part') in ('L', 'R'): return rq['part']
    s = 'R'
    if toward is not None: s = 'L' if (np.asarray(toward, float) - B.centre()) @ left_of(B.facing(rq['i'][0])) > 0 else 'R'
    W.declare(f"requests.{rq['id']}.part", s, f'the request names no {what}; the one on the side of the target is used' if toward is not None else f'the request names no {what}; the right one is used')
    return s


# ---- standing -------------------------------------------------------------------------------------------------------------------
def idle(B, W, rq):
    """breathe: the trunk sways a little; nothing else is asked"""
    a, b = rq['i']; k = np.arange(a, b + 1); t = (k - a) / B.hz; env = ease((k - a) / (.5 * B.hz)) * ease((b - k) / (.5 * B.hz))
    B.lean[k] += .4 * env * np.sin(2 * math.pi * t / BREATH); B.state(rq, 'waits', rq.get('target') and 'target')


def narrator_recount(B,W,rq):
    """Retain source speech as nonkinematic metadata; no invented idle,
    actor lip/voice or movement substitute. Body requests execute separately."""
    from motion import narrator_disposition as ND
    p=rq.get('params') or {}
    if set(p)!={'disposition_sha256','source_event','mouth_policy','audio_policy'} or not ND.hexsha(p['disposition_sha256']) or p['mouth_policy']!=ND.MOUTH or p['audio_policy']!=ND.AUDIO or not ND.text(p['source_event']):
        raise Refused(rq['id'],'exact reviewed source narrator treatment required',actor=B.id)
    B.state(rq,'source words conveyed by narrator; no actor lip or voice',rq.get('target'))
    W.declare('requests.'+rq['id']+'.source_narrator_recount',dict(**p,i=list(rq['i'])),
              'source speech event retained as nonkinematic performance metadata; separate actual body and expression/attention/audio checks remain owed')


def look(B, W, rq):
    """turn_to: the head goes to the target no faster than it may; hold: it stays on it. The eyes are the head's front."""
    ph = phases(rq)
    if rq.get('target') is None: raise Refused(rq['id'], f'{B.id}: nothing to look at is named', actor=B.id)
    B.gaze.append(dict(a=ph['turn_to'][0], b=max(ph['turn_to'][1], ph['turn_to'][0] + round(.15 * B.hz)), c=rq['i'][1], d=min(B.n - 1, rq['i'][1] + round(.4 * B.hz)), target=rq['target'], request=rq['id'])); B.state(rq, 'looks', rq['target'])


def nod(B,W,rq):
    """Source nod is a bounded down/up head gesture, not a still pose."""
    ph=phases(rq);a,mid=ph['down'];_,b=ph['up'];params=rq.get('params') or {}
    deg=params.get('nod_deg',12.)
    if type(deg) not in (int,float) or not math.isfinite(deg) or not 5<=deg<=25:
        raise Refused(rq['id'],'nod must request a bounded 5–25 degree diagnostic head gesture',actor=B.id)
    if 'nod_deg' in params and not (isinstance(params.get('nod_source'),str) and params['nod_source'].strip()):
        raise Refused(rq['id'],'explicit nod amplitude requires authoring evidence',actor=B.id)
    if min(mid-a,b-mid)/B.hz<.15:
        raise Refused(rq['id'],'nod down and return phases each need at least .15 seconds',actor=B.id)
    if any(max(a,g['a'])<min(b,g['b']) for g in B.head_gestures):
        raise Refused(rq['id'],'overlapping head gestures must be choreographed',actor=B.id)
    B.head_gestures.append(dict(a=a,mid=mid,b=b,deg=float(deg),request=rq['id']))
    t=rq.get('target')
    if t is not None:
        if set(t)-{'person','part','patch'} or t.get('part') or t.get('patch') or t.get('person') not in W.bodies or t['person']==B.id:
            raise Refused(rq['id'],'directed nod needs an exact other person',actor=B.id)
        # Turn toward the person and back inside the authored nod window.
        q=max(1,round((b-a)/3));B.gaze.append(dict(a=a,b=a+q,c=b-q,d=b,target={'person':t['person']},request=rq['id']))
    W.declare('requests.'+rq['id']+'.head_gesture',dict(amplitude_deg=float(deg),i=[a,mid,b]),params.get('nod_source','diagnostic engineering nod amplitude, not source-measured articulation'))
    B.state(rq,'nods',t)

def turn(B, W, rq):
    """pivot: the body turns on the spot at a steady rate, eased in and out; the feet are put down again one at a time, each no more than a twelfth of a turn on"""
    a, b = rq['i']; t = rq.get('target') or {}; M = B.M; c = B.centre(); hz = B.hz;surface=None
    if 'grounded_target_turn' in (rq.get('params') or {}):
        from motion import grounded_turn as GT
        try:a,b,to,surface=GT.prepare(B,W,rq)
        except (ValueError,KeyError,TypeError,StopIteration) as e:raise Refused(rq['id'],str(e),actor=B.id)
        now=B.facing(a)
    elif 'facing' in t: to = float(t['facing'])
    elif 'point' in t or 'place' in t: p = t.get('point') or [t['place'][0], 0, t['place'][1]]; to = bearing(np.array([p[0], 0, p[2]]) - c * [1, 0, 1])
    elif 'person' in t: to = bearing((W.bodies[t['person']].centre() - c) * [1, 0, 1])
    else: raise Refused(rq['id'], f'{B.id}: a turn needs an angle, a place or a person to face', actor=B.id)
    now=B.facing(a);d = wrap(to - now); T = (b - a) / hz; n = max(2, math.ceil(abs(d) / 30) + 1); Ta = T / n; peak = abs(d) / (T - Ta)
    if peak > TURN_RATE: raise Refused(rq['id'], f'{B.id}: a turn of {abs(d):.0f} degrees in {T:.2f} s goes at {peak:.0f} degrees a second; {TURN_RATE:g} is the most (it needs {abs(d) / TURN_RATE / (1 - 1 / n):.2f} s)', actor=B.id, limit=TURN_RATE, asked=peak)
    if abs(d) < .5: B.state(rq, 'turns'); return
    if Ta < .8 * M['t_swing']: raise Refused(rq['id'], f'{B.id}: {n} steps do not fit in {T:.2f} s; they need {.8 * M["t_swing"] * n:.2f} s', actor=B.id)
    def at(k): x = (np.asarray(k, float) - a) / hz; return d / (T - Ta) * (Ta * ease_area(x / Ta) + np.clip(x - Ta, 0, T - 2 * Ta) + np.clip(x - (T - Ta), 0, Ta) - Ta * ease_area((x - (T - Ta)) / Ta))
    first = 'L' if d > 0 else 'R'; cuts = np.linspace(a + 1, b - 1, n + 1).round().astype(int); over = max(1, round(.06 * (cuts[1] - cuts[0])))
    for j in range(n):
        s = first if j % 2 == 0 else 'LR'[first == 'L']; lift, land = int(cuts[j]) + over, int(cuts[j + 1]) - over; again = int(cuts[j + 2]) + over if j + 2 < n else None
        yaw = now + (float(at((land + again) / 2)) if again else d); B.step(rq, s, lift, land, c + left_of(yaw) * M['hip_half'] * (1 if s == 'L' else -1) - heading(yaw) * M['sole_fwd'], yaw,surface=surface)
    k = np.arange(a, b + 1); B.yaw[k] += at(k); B.yaw[b + 1:] += d; B.state(rq, 'turns', rq['target'])


# ---- going somewhere --------------------------------------------------------------------------------------------------------------
def _goal_of(B, W, rq):
    t = rq.get('target') or {}; c = B.centre()
    if 'place' in t: v = np.array([t['place'][0], 0, t['place'][1]]) - c * [1, 0, 1]
    elif 'point' in t: v = np.array([t['point'][0], 0, t['point'][2]]) - c * [1, 0, 1]
    elif 'distance' in t: v = heading(B.facing(rq['i'][0])) * float(t['distance'])
    else: raise Refused(rq['id'], f"{B.id}: a {rq['verb']} needs a place or a distance", actor=B.id)
    return float(np.linalg.norm(v)), bearing(v) if np.linalg.norm(v) > 1e-6 else B.facing(rq['i'][0])


def walk(B, W, rq, stop=None):
    """start: the weight goes to one foot and the other lifts. cycle: feet land under where the body will be, flat, never sliding, each on a surface.
    settle: the feet come together. With a `stop` request after it the slowing down is the stop's; else the walk slows down by itself."""
    a = rq['i'][0]; b = (stop or rq)['i'][1]; M = B.M; hz = B.hz; L = M['leg']; D, psi = _goal_of(B, W, rq); T = (b - a) / hz; run_ = rq['verb'] == 'run'; root = math.sqrt(L / G)
    if D < .02: raise Refused(rq['id'], f'{B.id}: the place is {D:.3f} m away: that is not a {rq["verb"]}', actor=B.id)
    off = wrap(psi - B.facing(a))
    if abs(off) > 30: raise Refused(rq['id'], f'{B.id}: the way lies {off:.0f} degrees off the way the body faces; it turns first (a turn request)', actor=B.id)
    Ta = min(1., .35 * T) if not run_ else min(4*root,.4*T); Td = (stop['i'][1] - stop['i'][0]) / hz if stop else Ta; vc = D / (T - Ta / 2 - Td / 2)
    Tw, Tmin, Tr, S = (1.25 if run_ else 1.67) * root, (1.0 if run_ else 1.2) * root, .98 * root, .60 * root; v_walk = STEP_MAX * L / (1.2 * root); v_run = STANCE_RUN * L / S; mu = W.friction(B.last('L')['surface']); a_max = min(AMAX, mu * G) if mu is not None else AMAX
    if not run_ and vc > v_walk: raise Refused(rq['id'], f'{B.id}: {D:.2f} m in {T:.2f} s needs {vc:.2f} m/s; a flat-footed walk on a {L:.2f} m leg reaches {v_walk:.2f} (heel-and-toe walking is not built): run, or take longer', actor=B.id, asked=vc, limit=v_walk)
    if vc > v_run: raise Refused(rq['id'], f'{B.id}: {vc:.2f} m/s is asked; this run reaches {v_run:.2f} on a {L:.2f} m leg', actor=B.id, asked=vc, limit=v_run)
    for name, v, t in (('start', vc, Ta), ('stop', vc, Td)):
        if 1.875 * v / t > a_max: raise Refused((stop or rq)['id'] if name == 'stop' else rq['id'], f"{B.id}: the {name} from {v:.2f} m/s in {t:.2f} s needs {1.875 * v / t:.1f} m/s2 of the ground; it gives {a_max:.1f}" + ('' if mu is not None else ' (friction not stated)') + f': {1.875 * v / a_max:.2f} s or more', actor=B.id, asked=1.875 * v / t, limit=a_max)
    t0 = a / hz
    def dist(t): t = np.asarray(t, float) - t0; return vc * (Ta * ease_area(t / Ta) + np.clip(t - Ta, 0, T - Ta - Td) + np.clip(t - (T - Td), 0, Td) - Td * ease_area((t - (T - Td)) / Td))
    def speed(t): t = np.asarray(t, float) - t0; return vc * ease(t / Ta) * (1 - ease((t - (T - Td)) / Td))
    def accel(t): return (speed(t + 1e-3) - speed(t - 1e-3)) / 2e-3
    fast = lambda t: run_ and speed(t) > v_walk * .98
    period = lambda t: Tr if fast(t) else float(np.clip(STEP_MAX * L / max(float(speed(t)), 1e-6), Tmin, Tw))
    end = b/hz-(root/3 if run_ else .1); tau = [t0 + (.2 if run_ else .5) * Tw]
    while tau[-1] < end: tau.append(tau[-1] + period(tau[-1] + .5 * period(tau[-1])))
    tau = tau[:-1]; K = len(tau) - 1
    if K < 2: raise Refused(rq['id'], f'{B.id}: {T:.2f} s is too short for two steps ({2 * Tw + .6:.2f} s or more)', actor=B.id)
    half = lambda k: (-(Tr - S) / 2 if fast(tau[k]) and 1 < k < K - 1 else (.08 if run_ else .15) * (tau[min(k + 1, K)] - tau[max(k - 1, 0)]) / (2 if 0 < k < K else 1))
    o = [half(k) for k in range(K + 1)]; fit = (end + o[K] - tau[0]) / (tau[K] - tau[0]); tau = [tau[0] + (x - tau[0]) * fit for x in tau]
    first = rq.get('part') if rq.get('part') in ('L', 'R') else None
    if first is None: first = 'R'; W.declare(f"requests.{rq['id']}.part", first, 'the request names no foot to step first; the right one is used')
    c0 = B.centre(); fwd, lft = heading(psi), left_of(psi); h = M['com_h']; at = lambda t: round(t * hz)
    ramp(B.yaw, a, at(tau[1] - o[1]), off)
    for k in range(1, K + 1):
        s = first if k % 2 == 1 else 'LR'[first == 'L']; closing = k >= K - 1; mid = (tau[k] + tau[min(k + 1, K)]) / 2; run_step = o[k] < 0 or (k < K and o[k + 1] < 0)
        along = D if closing else float(dist(mid) - (.25 if run_ else 1.)*h*accel(mid)/G); wide = M['hip_half'] * (1. if closing else .35 if run_step else .65)
        p = c0 * [1, 0, 1] + [0, B.ground(s)[1], 0] + fwd * (along - M['sole_fwd']) + lft * wide * (1 if s == 'L' else -1)
        st=B.step(rq, s, at(tau[k - 1] + o[k - 1]), at(tau[k] - o[k]), p, psi)
        if run_ and (o[k-1]<0 or o[k]<0):st['run_swing']=True
        if o[k] < 0: B.flights.append((at(tau[k] + o[k]), at(tau[k] - o[k])))
    kk = np.arange(a, b + 1); t = kk / hz; ph = np.interp(t, tau, np.arange(K + 1)) * math.pi; amp = np.minimum(1., speed(t) / v_walk) * (14 + 10 * np.clip((speed(t) - v_walk) / max(1e-6, v_run - v_walk), 0, 1)); lead = 1 if first == 'L' else -1
    if run_:
        W.declare(f"requests.{rq['id']}.gait_policy",dict(native='ballistic-supported-jog',flight_duration='leg-dependent',max_peak_ground_BW=3.5,lean_deg=12.),'bounded engineering gait with actual measured native airborne witnesses; actor-specific athletic calibration still needed')
        B.lean[kk]+=12.*np.clip(speed(t)/v_walk,0.,1.)
    for s, g in (('L', 1), ('R', -1)): B.arm[s]['flex'][kk] += g * lead * amp * np.sin(ph); B.arm[s]['elbow'][kk] += 50 * np.clip((speed(t) - v_walk) / max(1e-6, v_run - v_walk), 0, 1) * (1 if run_ else 0)
    flights=sum(1 for x in o if x<0)
    if run_ and flights==0:raise Refused(rq['id'],'a run without an actual flight phase is a walk; revise distance/duration or use walk',actor=B.id)
    B.travel = dict(a=a, b=b, speed=float(vc), steps=K, flights=flights); B.state(rq, 'goes', rq.get('target'))
    if stop: B.state(stop, 'stops')
run = walk


def stop(B, W, rq):
    """brake: only together with the walk or run before it (the solver joins them). Alone there is nothing to stop."""
    raise Refused(rq['id'], f'{B.id}: a stop needs the walk or run it ends, right before it; the body is not moving at sample {rq["i"][0]}', actor=B.id)


def plant(B, W, rq):
    """lift, swing, set: one foot goes to a named place and stays there"""
    ph = phases(rq); t = rq.get('target') or {}; M = B.M
    if 'place' not in t and 'point' not in t: raise Refused(rq['id'], f'{B.id}: a place for the foot is needed', actor=B.id)
    q = np.array([t['place'][0], 0, t['place'][1]] if 'place' in t else [t['point'][0], 0, t['point'][2]], float); s = side_of(B, W, rq, q, 'foot'); o = 'LR'[s == 'L']; yaw = B.facing(rq['i'][0])
    p = q + [0, B.ground(s)[1], 0] - heading(yaw) * M['sole_fwd']; far = float(np.linalg.norm((p - B.ground(o)) * [1, 0, 1]))
    if far > .5 * M['leg']: raise Refused(rq['id'], f'{B.id}: the place is {far:.2f} m from the other foot; a flat-footed step covers {.5 * M["leg"]:.2f} m', actor=B.id, asked=far, limit=.5 * M['leg'])
    B.step(rq, s, ph['lift'][1], ph['swing'][1], p, yaw); B.state(rq, 'plants a foot', t)


def elevated_step(B,W,rq):
    from motion import elevated_step as ES
    try:r,p,yaw,delta=ES.native(B,W,rq)
    except (ValueError,TypeError,KeyError,ArithmeticError) as e:raise Refused(rq['id'],str(e),actor=B.id)
    lift,land=rq['phases']['swing'];old=B.last(r['foot']);
    if r['format'] in ES.ROLLED:old['heel_roll']=dict(r['heel_roll'],end_i=lift,**({'bearing_exact':True} if r['format']==ES.FORMAT4 else {}))
    if r['format']==ES.FORMAT4 and r['terminal_roll'] is not None:
        other=B.last('L' if r['foot']=='R' else 'R');other['heel_roll']=dict(r['terminal_roll'],end_i=B.n-1,bearing_exact=True)
    st=B.step(rq,r['foot'],lift,land,p,yaw,surface=r['destination_surface']);st['elevated_swing']=True;B.elevated_steps.append(dict(a=rq['i'][0],b=rq['i'][1],old_y=W.surfaces[r['source_surface']]['y'],new_y=W.surfaces[r['destination_surface']]['y'],other_y=W.surfaces[r.get('other_surface',r['source_surface'])]['y'],sequence=r['format'] in ES.SEQUENCED,**({'descent':True} if r['format']==ES.FORMAT4 else {}),lift=lift,land=land))
    B.state(rq,'steps onto lower support' if r['format']==ES.FORMAT4 else 'steps onto elevated support',dict(surface=r['destination_surface'],foot=r['foot']))
    W.declare(f"requests.{rq['id']}.elevated_step",dict(foot=r['foot'],upper_height_m=delta,surface=r['destination_surface']),'exact one-foot metric transfer and finite solid; no second step or approved source skill')

def brace(B, W, rq):
    """set: one foot goes back against the load. lower: the body sinks on bent knees. hold: it stays low until a recover."""
    ph=phases(rq);M=B.M;a=rq['i'][0];yaw=B.facing(a);P=rq.get('params') or {};against=float(P.get('against',yaw));s=side_of(B,W,rq,None,'foot')
    values={'step_m':.18*M['leg'],'lower_m':.03*M['leg'],'lean_deg':3.}
    for name,default in values.items():
        if name not in P:W.declare(f"requests.{rq['id']}.{name}",default,'bounded generic supported brace; no measured value was supplied')
    step,lower,lean=[float(P.get(x,v)) for x,v in values.items()]
    if not (0<step<=.5*M['leg'] and 0<=lower<=.1*M['leg'] and -10<=lean<=10 and math.isfinite(against)):
        raise Refused(rq['id'],'unsupported brace reach/lowering/lean; supply feasible geometry and timing',actor=B.id)
    p=B.ground(s)-heading(against)*step;k0,k1=ph['set'];B.step(rq,s,k0+max(2,round(.15*(k1-k0))),k1,p,yaw)
    ramp(B.crouch,*ph['lower'],lower);ramp(B.lean,*ph['lower'],lean);B.state(rq,'braces')


def crouch(B,W,rq):
    """Lower the actual articulated pelvis over two stationary feet."""
    from motion import grounded_crouch as GC
    ph=phases(rq);a,b=rq['i'];M=B.M
    try:d,surface=GC.native(rq,M['leg'],B.hz)
    except (ValueError,TypeError,KeyError,ArithmeticError) as e:raise Refused(rq['id'],str(e),actor=B.id)
    if abs(float(B.crouch[a]))>.01 or B.loose_from is not None or B.grips or B.holds_me or B.spans or np.any(B.push[a:b+1]!=1):
        raise Refused(rq['id'],'only unloaded standing two-foot crouch is supported',actor=B.id)
    for side in 'LR':
        st=B.stance(side,a)
        if st is None or st['b']<b or st['surface']!=surface or st['mode']!='plant' or st.get('path') is not None:
            raise Refused(rq['id'],'crouch requires actual unchanged both-foot finite support',actor=B.id)
    ramp(B.crouch,*ph['lower'],d);B.state(rq,'crouches down')
    W.declare(f"requests.{rq['id']}.grounded_crouch",dict(lower_m=d,surface=surface),'explicit independent diagnostic metric depth; real source body/contact calibration not approved')


def stand_up(B, W, rq):
    """rise: the body comes up from a crouch over its feet. settle: it stands."""
    ph = phases(rq); low = float(B.crouch[rq['i'][0]])
    if low < .01: raise Refused(rq['id'], f'{B.id}: the body already stands (a rise from sitting or lying is not built)', actor=B.id)
    ramp(B.crouch, *ph['rise'], -low); B.state(rq, 'stands up')


def recover(B, W, rq):
    """step: the feet come back under the body, one at a time, and the body rises. settle: balance is its own again.
    After balance was lost the first foot lands where it catches the body (the solver finds the place from how the body is moving), the other beside it."""
    ph = phases(rq); M = B.M; a, b = ph['step']; yaw = B.facing(b); open_ = B.spans[-1]['kind'] if B.spans else None
    if open_ == 'caught': raise Refused(rq['id'], f'{B.id}: is held up by someone: a pull brings the body back over its feet; it cannot do that alone', actor=B.id)
    if open_ == 'lost':
        if (b - a) / B.hz < 2.6 * M['t_swing']: raise Refused(rq['id'], f'{B.id}: catching a lost balance takes two steps, {2.6 * M["t_swing"]:.2f} s or more; {(b - a) / B.hz:.2f} s is given', actor=B.id)
        B.spans.append(dict(kind='capture', a=a, b=b, mid=a + max(round(1.2 * M['t_swing'] * B.hz), round(.4 * (b - a))), yaw=yaw, request=rq['id']))
    else:
        c = B.centre(); want = {s: c + left_of(yaw) * M['hip_half'] * (1 if s == 'L' else -1) - heading(yaw) * M['sole_fwd'] for s in 'LR'}
        move = [s for s in 'LR' if np.linalg.norm(want[s] - B.ground(s)) > .02 or abs(wrap(B.last(s)['yaw'] - yaw)) > 2]; move.sort(key=lambda s: -np.linalg.norm(want[s] - B.ground(s))); cuts = np.linspace(a + 1, b - 1, len(move) + 1).round().astype(int)
        for j, s in enumerate(move):
            if (cuts[j + 1] - cuts[j]) / B.hz < .8 * M['t_swing']: raise Refused(rq['id'], f'{B.id}: no time to bring {len(move)} feet back: each step needs {M["t_swing"]:.2f} s', actor=B.id)
            B.step(rq, s, int(cuts[j]) + 2, int(cuts[j + 1]) - 2, want[s], yaw)
    ramp(B.crouch, a, b, -float(B.crouch[b])); ramp(B.lean, a, b, -float(B.lean[b]))
    for s in 'LR':
        for g in B.arm[s]['goals']:
            if g['c'] is None and not g.get('grip'): g['c'], g['d'] = a, b
    B.state(rq, 'finds its balance')


def slip(B, W, rq):
    """unweight: a foot leaves the ground for a short step. slide: it lands moving and the surface slows it, no harder than its friction.
    lost: the body is no longer over its feet. Its balance is not its own from the slide on, until a recover, a support or a pull."""
    ph = phases(rq); M = B.M; s = side_of(B, W, rq, None, 'foot'); a = rq['i'][0]; yaw = B.facing(a); P = rq.get('params') or {}; way = heading(float(P.get('direction', yaw))); mu = W.friction(B.last(s)['surface'])
    k0, k1 = ph['slide']; T = (k1 - k0) / B.hz
    if mu is None:raise Refused(rq['id'],'slip requires measured surface friction',actor=B.id)
    if T<=0:raise Refused(rq['id'],'slip slide phase has no duration',actor=B.id)
    if 'distance' in P: d = float(P['distance']); dec = 2 * d / T**2; W.declare(f"requests.{rq['id']}.friction", round(dec / G, 4), f'the slide of {d:g} m in {T:.2f} s was asked for; it means this friction, which nobody measured')
    elif mu is not None: dec = mu * G; d = dec * T * T / 2
    else: raise Refused(rq['id'], f"{B.id}: a slip needs the friction of the surface, or the distance slid; {B.last(s)['surface']} states neither", actor=B.id)
    if not math.isfinite(d) or d<=0 or not math.isfinite(dec):raise Refused(rq['id'],'slip must move a finite positive distance',actor=B.id)
    if mu is not None and dec > mu * G + 1e-9: raise Refused(rq['id'], f'{B.id}: stopping a slide of {d:.2f} m in {T:.2f} s needs friction {dec / G:.2f}; the surface has {mu:.2f}', actor=B.id, asked=dec / G, limit=mu)
    t = np.arange(k1 - k0 + 1) / B.hz; land = B.ground(s) + way * .12 * M['leg']; path = land + np.outer(dec * T * t - dec * t * t / 2, way)          # lands at dec * T m/s, stands still at the end
    st = B.step(rq, s, ph['unweight'][0] + 2, k0, land, yaw, mode='slide', path=path, reason=f"slips on {W.surfaces[B.last(s)['surface']]['material']}"); st['b'] = k1
    B.stances[s].append(dict(a=k1 + 1, b=B.n - 1, p=path[-1], yaw=yaw, surface=st['surface'], mode='plant', reason='after the slip'))
    B.spans.append(dict(kind='lost', a=k0, b=rq['i'][1], request=rq['id'])); B.events.append(dict(kind='slip', i=[k0, k1], request=rq['id'])); B.state(rq, 'slips')


def fall(B, W, rq):
    """lean: the body goes out past its feet. tip: nothing can bring it back and the ground's push fades. flight: nothing holds it.
    Only a fall that stays in the air to the end of the movement is built: landing on the ground is not."""
    ph = phases(rq); M = B.M; P = rq.get('params') or {}; way = heading(float(P.get('direction', B.facing(rq['i'][0]))))
    if 'speed' in P: v = float(P['speed'])
    else: v = .1 * math.sqrt(G * M['com_h']); W.declare(f"requests.{rq['id']}.speed", round(v, 4), 'the request gives no speed for going over; a tenth of sqrt(g x height) is used')
    B.spans.append(dict(kind='lean', a=ph['lean'][0], b=ph['lean'][1], way=way, speed=v, request=rq['id'])); B.spans.append(dict(kind='lost', a=ph['lean'][1], b=B.n - 1, request=rq['id']))
    k0 = ph['flight'][0]; soft = max(4, round(.08 * B.hz)); k = np.arange(k0 - soft, B.n); B.push[k] = 1 - ease((k - (k0 - soft)) / soft)
    for s in 'LR': B.last(s)['b'] = k0 - round(.2 * soft)
    B.loose_from = k0 - round(.2 * soft); B.events.append(dict(kind='fall', i=[k0, B.n - 1], request=rq['id'])); B.state(dict(rq, i=[rq['i'][0], B.n - 1]), 'falls')


# ---- hands ------------------------------------------------------------------------------------------------------------------------
def _hand_goal(B, W, rq, s, a, b, target, away):
    g = dict(a=a, b=max(b, a + 2), c=None, d=None, target=target, away0=away, away=np.full(B.n, float(away)), request=rq['id'], side=s, grip=None, choice=None); B.arm[s]['goals'].append(g); return g


def _held_thing(B, W, k, rq):
    # The request's actual prop and hand are authoritative. A legacy request
    # with no target is usable only when exactly one eligible grip exists.
    target=rq.get('target') or {}; side=rq.get('part')
    if target and (set(target)!={'thing'} or target['thing'] not in W.things):
        raise Refused(rq['id'], 'carry/give needs the exact held prop, not a person or a location', actor=B.id)
    if side not in (None,'L','R'):
        raise Refused(rq['id'], 'carry/give hand must be L or R', actor=B.id)
    hits=[g for g in B.grips if g['thing'] and g['hold'][0]<=k and (g['hold'][1] is None or k<=g['hold'][1]) and (not target or target['thing']==g['thing']) and side in (None,g['side'])]
    if len(hits)>1:
        raise Refused(rq['id'], 'carry/give has ambiguous or multiple held grips; exact one-hand prop selection required',actor=B.id,contacts=[g['id'] for g in hits])
    return hits[0] if hits else None


def reach(B, W, rq):
    """extend: the open hand travels to a hand's breadth off the target, palm toward it. hover: it waits there. Out of reach is refused."""
    ph = phases(rq); t = rq.get('target') or {}
    if not ('point' in t or 'thing' in t or 'person' in t and t.get('part') and t.get('patch')): raise Refused(rq['id'], f'{B.id}: a reach needs a point, a thing, or a part and patch of a person', actor=B.id)
    space=(rq.get('params') or {}).get('point_space','world')
    if space not in ('world','shoulder') or space=='shoulder' and ('point' not in t or rq.get('part') not in ('L','R')):
        raise Refused(rq['id'],'actor-relative reach requires explicit hand, shoulder-local RH metre point',actor=B.id)
    s=side_of(B,W,rq,W.where(t));g=_hand_goal(B,W,rq,s,*ph['extend'],t,0. if 'point' in t else B.M['standoff']);g['point_space']=space
    g['c'],g['d']=rq['i'][1],min(B.n-1,rq['i'][1]+round(.5*B.hz));B.state(rq,'reaches',dict(t,point_space=space))


def grab(B, W, rq):
    """approach: as a reach, when none came before. close: the palm lands while the fingers close round it. hold: it stays, fixed to what it holds,
    until a release. The hold begins when the palm is down and the fingers are closed, not before."""
    ph = phases(rq); t = rq.get('target') or {}; hz = B.hz
    if not ('thing' in t or 'person' in t and t.get('part') and t.get('patch')): raise Refused(rq['id'], f'{B.id}: a grip needs a thing, or a part and patch of a person', actor=B.id)
    same = lambda g: g['c'] is not None and g['d'] >= rq['i'][0] - 1 and g['target'] == t and not g['grip'] and (rq.get('part') in (None, g['side']))
    g = next((g for s in 'LR' for g in B.arm[s]['goals'] if same(g)), None); k0, k1 = ph['close']
    if g is None: s = side_of(B, W, rq, W.where(t)); g = _hand_goal(B, W, rq, s, *ph['approach'], t, B.M['standoff'])
    if (k1 - k0) / hz < .1: raise Refused(rq['id'], f'{B.id}: closing the hand in {(k1 - k0) / hz:.3f} s; it takes .1 s or more', actor=B.id)
    s = g['side']
    if any(x['side']==s and (x['hold'][1] is None or x['hold'][1]>=rq['i'][0]) for x in B.grips):
        raise Refused(rq['id'],f'{B.id}: {s} hand already holds a target',actor=B.id)
    g['c'] = g['d'] = None; ramp(g['away'], k0, k1, -g['away0']); ramp(B.close[s], k0, k1, 1.)
    grip = dict(id=f"grip_{rq['id']}", actor=B.id, side=s, target=t, thing=t.get('thing'), person=t.get('person'), approach=g['a'], hold=[k1, None], release=None, request=rq['id'], goal=g, load=None); g['grip'] = grip; B.grips.append(grip)
    if t.get('thing') and (rq.get('params') or {}).get('supported_contact') is not None:
        m=rq['params']['supported_contact'];T=W.things[t['thing']]
        if not isinstance(m,dict) or set(m) not in ({'surface','face','source','reason'},{'surface','face','source','reason','source_relation'}) or m['surface']!=T.raw.get('at',{}).get('surface') or T.start is None or type(m['face']) is not int or not 0<=m['face']<T.m or any(not isinstance(m[k],str) or not m[k].strip() for k in ('source','reason')):
            raise Refused(rq['id'],'stationary supported grip requires exact initial finite support surface, material face and authored evidence',actor=B.id)
        if any(x is not grip and x.get('thing')==T.id for x in W.grips):raise Refused(rq['id'],'supported acquisition cannot share or transfer an object',actor=B.id)
        grip['supported_contact']=dict(m);grip['close_i']=[k0,k1]
    if t.get('person'): W.bodies[t['person']].holds_me.append(grip)
    W.grips.append(grip); B.events.append(dict(kind='grab', i=[k0, k1], request=rq['id'])); B.state(rq, 'takes hold', t)


def release(B, W, rq):
    """open: the fingers open while the palm is still down. withdraw: the hand leaves, slowly at first, and the arm goes back."""
    ph = phases(rq); t = rq.get('target') or {}; a = rq['i'][0]
    grip = next((g for g in B.grips if g['hold'][1] is None and g['hold'][0] <= a and (not t or g['target'] == t or t.get('thing') == g['thing'] and g['thing']) and rq.get('part') in (None, g['side'])), None)
    if grip is None: raise Refused(rq['id'], f'{B.id}: there is nothing in that hand to let go at sample {a}', actor=B.id)
    if grip.get('carries'):
        O=W.bodies[grip['person']]
        if not O.spans or O.spans[-1]['kind']!='regain' or O.spans[-1]['b']>a:
            raise Refused(rq['id'],'cannot release a loaded person before recovery completes',actor=B.id)
    k0, k1 = ph['open']
    if 'hold_before_open' in ph:
        relation=grip.get('supported_contact',{}).get('source_relation',{})
        aligned_turn=relation.get('format')=='supported-loaded-turn-source-1' and (rq.get('params') or {}).get('native_turn_source_effect')==k0+1
        if not (relation.get('format')=='supported-lift-source-1' or aligned_turn) or relation.get('release')!=rq['id'] or not grip.get('transport'):
            raise Refused(rq['id'],'pre-opening closed hold requires exact source-aligned supported transport release',actor=B.id)
    if grip.get('supported_contact'):
        if grip.get('transport') and ('place' not in grip['transport'] or grip['transport']['place']['unload'][1]>k0):raise Refused(rq['id'],'prop release before verified placement/unload',actor=B.id)
        if (k1-k0)/B.hz<.1:raise Refused(rq['id'],'supported grip release requires at least 0.1 s actual opening',actor=B.id)
        grip['open_i']=[k0,k1]
    else:k1 = min(k1, k0 + round(.2 * B.hz))
    s = grip['side']; g = grip['goal']; grip['hold'][1] = k0; grip['release'] = k0 + 1
    ramp(B.close[s], k0, k1, -1.); ramp(g['away'], k0, k1, B.M['standoff']); g['c'], g['d'] = ph['withdraw'][0], rq['i'][1]
    B.events.append(dict(kind='release', i=[k0, k1], request=rq['id'])); B.state(rq, 'lets go', grip['target'])


def prop_lift(B,W,rq):
    ph=phases(rq);g=_held_thing(B,W,rq['i'][0],rq);p=rq.get('params') or {}
    if g is None or not g.get('supported_contact') or g.get('transport') or rq.get('part') not in ('L','R'):
        raise Refused(rq['id'],'lift requires one exact stationary supported acquired prop grip',actor=B.id)
    if set(p)!={'lift_height_m','load_calibration'} or not isinstance(p['load_calibration'],dict) or type(p['lift_height_m']) not in (float,int) or not 0<p['lift_height_m']<=1:
        raise Refused(rq['id'],'lift requires explicit metric displacement and exact load calibration; no assumed pressure',actor=B.id)
    g['transport']=dict(lift=ph,height_m=p['lift_height_m'],calibration=p['load_calibration'],lift_request=rq['id'])
    # A conscious supported straight pickup may remain on two feet with a
    # stationary acquired hand while load transfers. Author a bounded C2
    # torso settling excursion using the existing native lean track; retain
    # the exact planted feet and fixed material goal. Real IK, balance,
    # motion, grasp and actor-state gates independently judge the result.
    relation=g['supported_contact'].get('source_relation') or {}
    if relation.get('format')=='supported-lift-source-1' and relation.get('lift')==rq['id']:
        a,b=g['hold'][0],ph['raise'][0]
        if (b-a)/B.hz>=.5:
            k=np.arange(a,b+1)
            B.lean[k]+=.4*bump((k-a)/(b-a))
            W.declare(f"requests.{rq['id']}.supported_pickup_torso_settle",dict(i=[a,b],peak_lean_deg=.4,profile='C2-bump'), 'author-inferred subtle conscious torso settling while planted and hand contact fixed; not source-measured breathing, pressure or force')
    B.state(rq,'lifts',dict(thing=g['thing']))

def prop_carry(B,W,rq):
    """Bounded upright single-hand level walk with exact source route.
    Hand identity is not a foot choice. Object load is coupled later."""
    ph=phases(rq);g=_held_thing(B,W,rq['i'][0],rq);p=rq.get('params') or {}
    if g is None or not g.get('transport') or 'carry' in g['transport'] or 'place' in g['transport'] or rq.get('part') not in ('L','R'):
        raise Refused(rq['id'],'carry requires exact previously lifted prop and physical hand',actor=B.id)
    route=p.get('carry_route')
    if set(p)!={'carry_route'} or not isinstance(route,dict) or set(route)!={'origin_xz','goal_xz','ground_surface','first_foot','source'}:
        raise Refused(rq['id'],'loaded locomotion requires explicit authored ground route and foot order',actor=B.id)
    for k in ('origin_xz','goal_xz'):
        if not isinstance(route[k],list) or len(route[k])!=2 or any(type(x) not in (int,float) or not math.isfinite(x) for x in route[k]):raise Refused(rq['id'],'invalid metric carry route point',actor=B.id)
    if route['first_foot'] not in ('L','R') or not isinstance(route['source'],str) or not route['source'].strip() or route['ground_surface'] not in W.surfaces or any(B.last(s)['surface']!=route['ground_surface'] for s in 'LR'):
        raise Refused(rq['id'],'carry needs exact level finite ground and authored foot sequence',actor=B.id)
    if np.linalg.norm(B.centre()[[0,2]]-route['origin_xz'])>1e-6:raise Refused(rq['id'],'actual holder origin differs from authored carry route',actor=B.id)
    v=np.asarray(route['goal_xz'])-np.asarray(route['origin_xz']);psi=bearing([v[0],0.,v[1]])
    if abs(wrap(psi-B.facing(rq['i'][0])))>1e-6:raise Refused(rq['id'],'loaded turn/rotation not solved; route must follow current facing',actor=B.id)
    walk(B,W,dict(rq,verb='walk',target=dict(place=route['goal_xz']),part=route['first_foot']))
    if any(st['surface']!=route['ground_surface'] or st['mode']!='plant' for s in 'LR' for st in B.stances[s] if st['a']<=rq['i'][1] and st['b']>=rq['i'][0]) or B.flights:
        raise Refused(rq['id'],'loaded carry must stay on one exact finite level ground; flight/slip/edge transfer unsupported',actor=B.id)
    B.states[-1]=dict(i=list(rq['i']),action='prop_carry',request=rq['id'],purpose='carries along authored route',attention=dict(thing=g['thing']))
    g['transport'].update(carry=list(rq['i']),route=dict(route,request=rq['id']),carry_request=rq['id'])

def prop_route_leg(B,W,rq):
    """Actual gait/pivot using existing articulated steps; exact angular
    material trace and force are coupled after all sublegs are built."""
    g=_held_thing(B,W,rq['i'][0],rq);p=rq.get('params') or {}
    if g is None or not g.get('transport') or 'place' in g['transport'] or rq.get('part') not in ('L','R'):
        raise Refused(rq['id'],'loaded route leg requires exact active lifted material grip',actor=B.id)
    if set(p)!={'leg','ground_surface','first_foot'}:raise Refused(rq['id'],'loaded route leg lacks exact geometry')
    leg=p['leg'];a,b=rq['i'];S=p['ground_surface'];foot=p['first_foot']
    if set(leg)!={'id','kind','source_action','i','from_m','to_m','yaw_from_rad','yaw_to_rad'} or leg['source_action']!=rq['id'] or S not in W.surfaces or any(B.last(s)['surface']!=S for s in 'LR'):
        raise Refused(rq['id'],'foreign exact loaded route subleg/support')
    origin=np.asarray(leg['from_m'])[[0,2]];goal=np.asarray(leg['to_m'])[[0,2]];y0=math.degrees(leg['yaw_from_rad']);y1=math.degrees(leg['yaw_to_rad'])
    if np.linalg.norm(B.centre()[[0,2]]-origin)>1e-6 or abs(wrap(B.facing(a)-y0))>1e-6:raise Refused(rq['id'],'actual planted holder origin/facing differs from authored loaded route',actor=B.id)
    if leg['kind']=='translate':
        if foot not in ('L','R'):raise Refused(rq['id'],'exact metric walking first foot required')
        walk(B,W,dict(rq,verb='walk',part=foot,target=dict(place=goal.tolist())))
        kind='prop_carry'
    elif leg['kind']=='turn':
        if foot is not None:raise Refused(rq['id'],'pivot step order derives from authored direction, not arbitrary foot')
        turn(B,W,dict(rq,verb='turn',target=dict(facing=y1)))
        kind='prop_turn'
    else:raise Refused(rq['id'],'unsupported loaded route leg')
    if any(st['surface']!=S or st['mode']!='plant' for s in 'LR' for st in B.stances[s] if st['a']<=b and st['b']>=a) or B.flights:
        raise Refused(rq['id'],'loaded turn/travel requires finite planted support',actor=B.id)
    B.states[-1]=dict(i=list(rq['i']),action=kind,request=rq['id'],purpose='turns' if kind=='prop_turn' else 'carries along authored route',attention=dict(thing=g['thing']))
    g['transport'].setdefault('angular_legs',[]).append(dict(leg,absolute_i=list(rq['i']),ground_surface=S))

def prop_place(B,W,rq):
    ph=phases(rq);g=_held_thing(B,W,rq['i'][0],rq);p=rq.get('params') or {}
    if g is None or not g.get('transport') or 'place' in g['transport'] or rq.get('part') not in ('L','R'):
        raise Refused(rq['id'],'placement requires exact previously lifted prop held by the named hand',actor=B.id)
    if set(p)!={'destination_surface','destination_xz'} or p['destination_surface'] not in W.surfaces or not isinstance(p['destination_xz'],list) or len(p['destination_xz'])!=2 or not all(type(x) in (int,float) and math.isfinite(x) for x in p['destination_xz']):
        raise Refused(rq['id'],'placement needs exact finite destination support and metric xz',actor=B.id)
    g['transport'].update(place=ph,destination_surface=p['destination_surface'],destination_xz=p['destination_xz'],place_request=rq['id'])
    B.state(rq,'places',dict(thing=g['thing']))

def carry(B, W, rq, pose='carry'):
    """lift: the hand that holds the thing brings it to the carrying place in front of the body. hold: it stays there, with the body, until asked otherwise."""
    ph = phases(rq); a = rq['i'][0]; grip = _held_thing(B, W, a, rq)
    if grip is None: raise Refused(rq['id'], f'{B.id}: nothing is in a hand to {rq["verb"]} at sample {a}', actor=B.id)
    if grip.get('supported_contact'):raise Refused(rq['id'],'moving a supported gripped prop requires independently solved lift/load transition',actor=B.id)
    if W.things[grip['thing']].mass is None: W.unknown(f"things.{grip['thing']}.mass", f"{B.id} carries {grip['thing']}, whose mass is not known: its weight on the body is left out, and the load of the hold is not stated")
    first = ph['lift' if pose == 'carry' else 'offer']; to = None
    if pose == 'offer':
        if rq.get('recipient') not in W.bodies: raise Refused(rq['id'], f'{B.id}: giving needs someone to give to', actor=B.id)
        to = rq['recipient']
    grip['goal'].setdefault('moves', []).append(dict(a=first[0], b=first[1], pose=pose, to=to, request=rq['id'])); B.state(rq, 'carries' if pose == 'carry' else 'offers', dict(thing=grip['thing']))


def hold_prop(B,W,rq):
    """Maintain an actual already-established prop grip over the whole request."""
    phases(rq);g=_held_thing(B,W,rq['i'][0],rq)
    if g is None or g['hold'][1] is not None and g['hold'][1]<rq['i'][1]:
        raise Refused(rq['id'],'prop hold requires an existing exact grip throughout the interval',actor=B.id)
    if not rq.get('target',{}).get('thing') or rq.get('part') not in ('L','R'):
        raise Refused(rq['id'],'prop hold requires explicit prop and physical hand',actor=B.id)
    B.state(rq,'holds',dict(thing=g['thing']))

def give(B, W, rq):
    """offer: the hand brings the thing toward the other person, inside both their reaches. hold: it waits for them to take it."""
    carry(B, W, rq, pose='offer')


def support(B, W, rq):
    """take_load: the weight of the other comes onto the hold; the one who holds sinks and sets against it, the one held stops going over.
    hold: both stay so. The force is what the held body's balance lacks; it is known only when both masses are."""
    ph = phases(rq); who = (rq.get('target') or {}).get('person') or rq.get('recipient'); a = rq['i'][0]
    candidates=[g for g in B.grips if g['person']==who and g['hold'][0]<=ph['take_load'][1] and g['hold'][1] is None]
    if len(candidates)>1:raise Refused(rq['id'],'multiple grips need a coupled load-sharing/contact-compliance solver',actor=B.id,contacts=[g['id'] for g in candidates])
    grip=candidates[0] if candidates else None
    if grip is None: raise Refused(rq['id'], f'{B.id}: holding {who!r} up needs a grip on them first', actor=B.id)
    O = W.bodies[who]; k0=max(ph['take_load'][0],grip['hold'][0]); k1=ph['take_load'][1]
    if k1-k0<round(.2*B.hz):raise Refused(rq['id'],'load transfer requires at least .2 s inside its declared phase',actor=B.id)
    if not O.spans or O.spans[-1]['kind']!='lost' or O.spans[-1]['a']>k0:
        raise Refused(rq['id'],f'{who}: no earlier unbalanced state to catch/support; loaded hold cannot be invented',actor=B.id)
    contract=(rq.get('params') or {}).get('vertical_arrest')
    if O.loose_from is not None:
        required=['exact native freefall and acquisition state','source-bound masses and calibrated grip force/rise/compliance limits','actual material grip and finite holder support geometry','opposing 3-D grip/ground torque and horizontal/rotational impulse solve','obstruction clearance and suspended/recovered terminal state']
        if contract is not None:
            from vertical_arrest import read
            try:read(contract)
            except (ValueError,TypeError,KeyError,ArithmeticError) as e:
                raise Refused(rq['id'],f'vertical arrest authoring contract refused: {e}',actor=B.id,required=required)
        raise Refused(rq['id'],'vertical fall arrest/load transfer is not solved in coupled 3-D motion; only supported horizontal imbalance is implemented',actor=B.id,required=required,numerical_kernel='vertical-arrest-1 diagnostic only')
    if contract is not None:
        raise Refused(rq['id'],'a vertical arrest contract cannot be silently interpreted as a horizontal support',actor=B.id)
    if B.M['mass'] is None or O.M['mass'] is None:
        raise Refused(rq['id'],'both measured body masses required for load transfer',actor=B.id)
    params=rq.get('params') or {};lower=float(params.get('lower_m',.04*B.M['leg']));lean=float(params.get('lean_deg',0.))
    if not (0<lower<=.1*B.M['leg'] and -10<=lean<=10):
        raise Refused(rq['id'],'unsupported load response posture, supply bounded lowering and lean',actor=B.id)
    if 'lower_m' not in params:W.declare(f"requests.{rq['id']}.lower_m",lower,'generic load-response crouch; visible weight transfer and contact forces independently checked')
    O.spans.append(dict(kind='caught',a=k0,b=k1,request=rq['id'],by=B.id));ramp(B.crouch,k0,k1,lower);ramp(B.lean,k0,k1,lean);grip['carries']=True
    B.state(rq, 'holds up', dict(person=who)); O.states.append(dict(i=[k0, rq['i'][1]], action='held', request=rq['id'], purpose='is held up', attention=dict(person=B.id)))


def pull(B, W, rq):
    """load: the one who pulls sets back. draw: the one held is brought back over their own feet. settle: both are still."""
    ph = phases(rq); who = (rq.get('target') or {}).get('person') or rq.get('recipient')
    grip = next((g for g in B.grips if g['person'] == who and g['hold'][0] <= rq['i'][0] and g['hold'][1] is None), None)
    if grip is None: raise Refused(rq['id'], f'{B.id}: pulling {who!r} needs a grip on them first', actor=B.id)
    O=W.bodies[who]
    if not O.spans or O.spans[-1]['kind']!='caught' or not grip.get('carries'):
        raise Refused(rq['id'],f'{who}: no loaded catch to pull back',actor=B.id)
    O.spans.append(dict(kind='regain', a=ph['draw'][0], b=ph['draw'][1], request=rq['id'], by=B.id)); grip['carries'] = True
    ramp(B.lean, *ph['load'], -4.); ramp(B.lean, *ph['settle'], 4.); B.state(rq, 'pulls', dict(person=who)); O.states.append(dict(i=list(rq['i']), action='pulled', request=rq['id'], purpose='is pulled back', attention=dict(person=B.id)))


def sit_down(B,W,rq):
    raise Refused(rq['id'],'seat acquisition requires independently calibrated supported posture solver',actor=B.id)

def grounded_jump(B,W,rq):
    from motion import grounded_jump as GJ
    try:GJ.native(B,W,rq)
    except (ValueError,TypeError,KeyError,ArithmeticError) as e:raise Refused(rq['id'],str(e),actor=B.id)

def wave(B,W,rq):
    from motion import hand_wave as HW
    try:HW.apply(B,W,rq)
    except (ValueError,TypeError,KeyError,ArithmeticError,StopIteration) as e:raise Refused(rq['id'],str(e),actor=B.id)

def bow(B,W,rq):
    from motion import standing_bow as SB
    try:SB.native(B,W,rq)
    except (ValueError,TypeError,KeyError,ArithmeticError,StopIteration) as e:raise Refused(rq['id'],str(e),actor=B.id)

def point(B,W,rq):
    from motion import hand_point as HP
    try:HP.native(B,W,rq)
    except (ValueError,TypeError,KeyError,ArithmeticError,StopIteration) as e:raise Refused(rq['id'],str(e),actor=B.id)

VERBS = dict(point=point,bow=bow,wave=wave,grounded_jump=grounded_jump,prop_route_leg=prop_route_leg,narrator_recount=narrator_recount, prop_carry=prop_carry,prop_lift=prop_lift,prop_place=prop_place,idle=idle, look=look, nod=nod, turn=turn, walk=walk, run=run, stop=stop, plant=plant, elevated_step=elevated_step, brace=brace, crouch=crouch, sit_down=sit_down, slip=slip, fall=fall, stand_up=stand_up, reach=reach, grab=grab, carry=carry, give=give,
             support=support, pull=pull, release=release, recover=recover, hold_prop=hold_prop)
