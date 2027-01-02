"""THE BODIES OF A FILM ON RECORD: character sheet, skeleton, articulation, movement and pictures, as files of a project.

The checks themselves are character/*.py and gates/temporal.py, support.py, grasp.py, rendered.py. This file gives them the files ON RECORD, never a path a file names
by itself, and answers what only the record can tell:

  BND-01  a skeleton is made from the character sheet on record as its input
  BND-02  every actor of a movement stands on a skeleton on record as an input of that movement
  BND-03  the character of every actor may be animated: the articulation of that skeleton passed in this run (character/articulation.py readiness)
  BND-04  a movement is motion-3 in the right-handed world. The older bake is left-handed; studio/handed.py is the one way across
  BND-05  every actor the movement has at a drawn frame has a drawing judged there, with a camera, a skeleton and a sheet that are on record
  BND-06  every drawn part comes from the layer on record for exactly that actor, side and part, in the version now in force

The clock is judged first: while TMP-01 does not pass, support and grasp are not asked, because their answers would rest on times nobody can trust.

FILES  articulation-1  {format, size:[w,h], sources:{item: {evidence: parts-2, base: folder beside this file, layers}}, reviews:[signed]}      reviews may also lie beside the manifest, in reviews/ID.json
       drawings-1      {format, frames:[parts-2], base: folder beside this file, reviews:[signed]}
       a layer         any file of kind "cel"; its stage says what it shows: "draws": {"actor", "side", "part"}"""
import sys, json, hashlib, tempfile
from fractions import Fraction
from pathlib import Path
import numpy as np
R = Path(__file__).resolve().parent.parent
for d in ('studio', 'gates', 'character'):
    if str(R / d) not in sys.path: sys.path.append(str(R / d))
import temporal, support, grasp, timeline, observe, rendered as RD
from manifest import sha

VERSION = RULES = 'bnd-7'
WANT = {'BND-01': 'made from the character sheet on record', 'BND-02': 'stands on a skeleton on record as an input of this movement', 'BND-03': 'the articulation of this skeleton passed in this run',
        'BND-04': 'motion-3, right-handed, y up, metres', 'BND-05': 'every actor of the movement is drawn, or shown to be hidden, on every drawn frame',
        'BND-06': 'the layer on record for this actor, side and part, in the version now in force'}
WORST = ('FAIL', 'NEEDS REVIEW', 'PASS', 'NOT APPLICABLE')
whole = lambda v: type(v) is int                            # True and False are not frame numbers


def finding(rule, verdict, entity, observed, units=(), missing=(), unit='item', kind='measured', **more):
    return dict(dict(rule=rule, verdict=verdict, entity=entity, unit=unit, units=list(units), missing=list(missing), expected=WANT.get(rule, ''), observed=observed, shot='all', frames=None,
                     evidence=dict(kind=kind, source='the record of this project', checker='gates/bodies.py', checker_version=VERSION)), **more)
def item(rule, ok, who, yes, no, other='FAIL'): return finding(rule, 'PASS' if ok else other, who, yes if ok else no, [who] if ok else [], [] if ok else [who])
def inside(folder, name):
    """a folder beside the judged file, and nowhere else"""
    p = (Path(folder) / str(name or '.')).resolve(); root = Path(folder).resolve()
    if p != root and root not in p.parents: raise ValueError(f'{name} is outside the folder of the file that names it')
    return p
def by_sha(c, kind):
    # One exact selected artifact per hash. Equal content under another id
    # is not permission to choose its owner or approval lineage by accident.
    A=c.m.d['artifacts'];direct={r['id']:r for r in A.get(c.id,{}).get('parents',[])}
    rows={};ambiguous=set()
    for i,p in c.parents(kind):
        a=A.get(i,{});r=direct.get(i);p=Path(p);h=a.get('sha256')
        if not r or any(r.get(k)!=a.get(k) for k in ('version','fp','sha256')) or not p.is_file() or p.is_symlink() or sha(p)!=h:continue
        if h in rows:ambiguous.add(h)
        rows[h]=(i,p)
    return {h:v for h,v in rows.items() if h not in ambiguous}

def canonical(c, item=None, *, shot=None, frame=None, actors=None):
    """Independent current manifest cel roster, optionally scoped to an exact frame.
    No producer layer claims are used to choose actors, parts, or versions.
    Frame ranges are half-open. Multiple current cels for the same exact part
    will be rejected by assembly.observation_artifact, never picked arbitrarily.
    """
    out=[]
    for i,a in sorted(upstream(c).items()):
        if a['kind']!='cel' or not a.get('draws') or a['draws'].get('item') not in (None,item):continue
        if actors is not None and a['draws'].get('actor') not in actors:continue
        if shot is not None and a.get('shot') not in (None,shot):continue
        fr=a.get('frames')
        if frame is not None and fr is not None:
            if not isinstance(fr,(list,tuple)) or len(fr)!=2 or not all(whole(n) for n in fr) or fr[0]>=fr[1]:
                raise ValueError('registered cel has malformed half-open frame scope')
            if not fr[0]<=frame<fr[1]:continue
        out.append(dict(id=i,version=a['version'],fingerprint=a['fp'],sha256=a['sha256'],**{k:a['draws'][k] for k in ('actor','side','part')}))
    return out


def observed_mapping(c, evidence, base, skel, sheet, actor, bound, when):
    """Build map only after enrolled observer is rerun with independent exact scope.
    No map on producer labels, invalid canonical parents, or unverified receipt;
    raw observed block is immutable and remains available to the gates.
    """
    import assembly as AS
    try:
        artifact=AS.observation_artifact(bound)
        units=AS.observation_units(skel,sheet,actor,bound)
        raw, witnessed=observe.settle(c.m,evidence,base,c.id,bound=artifact,units=units,clock=when)
        return AS.observation_mapping(raw,bound,when,units) if witnessed else None
    except (ValueError,TypeError,KeyError,OSError):
        return None
def upstream(c): A = c.m.d['artifacts']; return {i: A[i] for i in c.m._upstream(c.id) if i in A}


# ---------------------------------------------------------------- the character
def panels(p): q = Path(p).parent / 'panels'; return q if q.is_dir() else None
def character_sheet(c):
    import sheet as SH
    from assets import original_provenance as OP, c2_package as C2P
    try:
        authored=OP.current_context(c,c.id)
        return SH.state(c.file, C2P.panel_paths(c,c.id), c.m.trust, RD.reviews_of(c),authored=authored,asset_root=c.m.root)[0]
    except (Exception,SystemExit) as e:
        return [finding('SHT-02','FAIL',c.id,'current original/legacy sheet source scope refused: '+str(e)[:200],missing=[c.id])]


def skeleton(c):
    import skeleton as SK
    d = json.loads(c.file.read_text()); want = (d.get('sheet') or {}).get('sha256'); who = str(d.get('character') or c.id); up = by_sha(c, 'character-sheet')
    return SK.stamp_build(d, sha(c.file), *((json.loads(up[want][1].read_text()), want) if want in up else ())) + [item('BND-01', want in up, who, f'made from {up[want][0] if want in up else ""}', f'it names the sheet {str(want)[:12]}, which is not an input on record')]


def articulation(c):
    import articulation as AR
    sk, sh = c.parents('skeleton'), c.parents('character-sheet'); d = json.loads(c.file.read_text())
    if len(sk) != 1 or len(sh) != 1: return [item('BND-03', False, c.id, '', f'it needs one skeleton and one character sheet as inputs on record; there are {len(sk)} and {len(sh)}')]
    if d.get('format')=='articulation-2':
        from assets import articulation_pipeline as AP
        return AP.readiness_gate(c)
    if d.get('format') != 'articulation-1': return [item('BND-03', False, c.id, '', 'it is not articulation-1')]
    import skeleton as SK
    skel=SK.load(sk[0][1]); sheet=json.loads(sh[0][1].read_text()); size=tuple(d.get('size') or (720,900))
    suite={i['key']:i for i in AR.items(skel,size)}
    sources={}
    for k,v in (d.get('sources') or {}).items():
        base=inside(c.file.parent,v.get('base'));layers=canonical(c,k)
        # Ignore a producer-supplied association; independently derive it.
        source=dict(v,base=base,layers=layers,observation_mapping=None)
        if k in suite:
            binding=AR.binding(suite[k],sha(sk[0][1]),sha(sh[0][1]),layers)
            source['observation_mapping']=observed_mapping(c,v.get('evidence'),base,skel,sheet,sheet['character'],binding,AR.when(suite[k]))
        sources[k]=source
    from assets import original_provenance as OP, c2_package as C2P
    try:
        authored=OP.current_context(c,sh[0][0])
        return AR.readiness(sk[0][1], sh[0][1], sources, C2P.panel_paths(c,sh[0][0]), [*(d.get('reviews') or ()), *RD.reviews_of(c)], c.m.trust, size,authored=authored,asset_root=c.m.root)['findings']
    except (Exception,SystemExit) as e:
        return [finding('ART-05','FAIL',c.id,'current original/legacy articulation source scope refused: '+str(e)[:200],missing=[c.id])]


PRE_ARTICULATION={'historical-current-component-geometry':'historical-current-component-geometry','historical-character-asset-observation':'historical-character-asset-observation','historical-character-c2-observation':'character-design-observation','historical-character-c3-observation':'component-art-observation','historical-character-c2-recipe':'character-sheet-recipe','historical-character-c3-recipe':'component-catalog-recipe','historical-character-readoption-jobs':'historical-character-readoption-jobs','historical-character-archive':'historical-character-archive','historical-character-asset-candidate':'historical-character-asset-candidate','articulation-independent-amodal-source':'articulation-independent-amodal-source','articulation-pose-amodal-mask':'articulation-pose-amodal-mask','articulation-observer-acquisition':'articulation-observer-acquisition','articulation-pose-visible-mask':'articulation-pose-visible-mask','articulation-observer-response-source':'articulation-observer-response-source','design-art-jobs':'design-art-job-set','component-catalog-recipe':'component-catalog-recipe','component-materialized':'component-materialized','multiview-component-catalog':'multiview-component-catalog','approved-multiview-asset-pack':'approved-multiview-asset-pack','canonical-asset-catalog':'asset-catalog','canonical-asset-pack':'asset-pack','articulation-work-orders':'articulation-work-orders','articulation-assembly-jobs':'articulation-assembly-jobs','articulation-pose-evidence':'articulation-pose-evidence','articulation-component-calibration':'articulation-component-calibration','articulation-pose-raster-plan':'articulation-pose-raster-plan','articulation-pose-layer':'articulation-pose-layer','articulation-pose-picture':'articulation-pose-picture','articulation-renderer-mask':'articulation-renderer-mask','articulation-observer-job':'articulation-observer-job','articulation-observer-return':'articulation-observer-return','articulation-amodal-proof':'articulation-amodal-proof','articulation-pose-observation':'articulation-pose-observation'}
# Only the runner's exact project and actor replay can issue these keys.
PRE_ARTICULATION.update({
    ('typed-component','provider-request'):'provider-request',
    ('typed-component','generated-component-art-observation'):'component-art-observation',
    ('typed-component','candidate-design-adoption'):'candidate-design-adoption',
})
# Guard-only articulation is permitted solely for closed downstream rig
# consumers that do not create motion, character art or a release. The runner
# validates the exact worker command and output roster independently.
GUARDED_RIG_OUTPUTS={
    'metric-source-candidate':{'metric-source-candidate'},
    'approved-native-camera':{'camera'},
    'approved-scene-ordinary-camera':{'camera'},
    'grounded-turn-force-work-order':{'grounded-turn-force-work-order'},'grounded-jump-force-work-order':{'grounded-jump-force-work-order'},'grounded-jump-calibration-review':{'grounded-jump-calibration-review'},'grounded-jump-source-authority':{'grounded-jump-source-authority'},'adaptive-geometry-review':{'adaptive-geometry-review'},'approved-adaptive-constraints':{'approved-adaptive-constraints'},'approved-adaptive-layout':{'metric-layout'},
    'layout':{'metric-layout','report'},'camera':{'camera','report'},
    'visibility':{'actor-visibility'},'picture':{'picture-plan'},
    'guides':{'native-guides'},'guides-numerical':{'native-guide-numerical-record'},'sound-plan':{'sound-plan'},
    'sound-stems':{'sound-worker-pcm','sound-worker-report','soundtrack'},
}
def guarded_articulation(m,rig,guards,found):
    """Exact current non-draft art2 guard, never an aliased rig or stored PASS."""
    from manifest import dependency_refs,record_fingerprint
    import policy as PL
    A=m.d['artifacts'];r=A.get(rig) or {}; candidates=[]
    try:
        if r.get('kind')!='skeleton' or r.get('draft'):return False
        rp=m.file(rig)
        if rp.is_symlink() or not rp.is_file() or sha(rp)!=r['sha256'] or record_fingerprint(r)!=r['fp']:return False
        for j in guards:
            a=A.get(j) or {}
            if a.get('kind')!='articulation':continue
            dependency_refs(a)
            direct=[p for p in a['parents'] if p['id']==rig]
            if not direct:continue
            # Reject two guards purporting to approve the same rig, even if
            # their bytes agree. The current exact identity must be unique.
            candidates.append((j,a,direct))
        if len(candidates)!=1:return False
        j,a,p=candidates[0];ref=p[0]
        if len(p)!=1 or any(ref[k]!=r[k] for k in ('sha256','version','fp')) or a.get('draft'):return False
        path=m.file(j)
        if path.is_symlink() or not path.is_file() or sha(path)!=a['sha256'] or record_fingerprint(a)!=a['fp']:return False
        d=json.loads(path.read_bytes());want={k:r[k] for k in ('id','kind','version','fp','sha256')}
        if d.get('format')!='articulation-2' or d.get('skeleton')!=want:return False
        if m.own(j,PL.POLICY):return False
        return found(j,'articulation')=='PASS' and sha(path)==a['sha256'] and sha(rp)==r['sha256']
    except (ValueError,TypeError,KeyError,AttributeError,OSError):return False

def not_ready(m, ins, makes, found, *, trusted_construction=None, guards=(), guarded_worker=None):
    """for studio/run.py, before a stage runs: a stage that takes a skeleton to animate or draw it also takes that skeleton's articulation, and it has passed.
    found(artifact, gate) is what this process found itself. -> problems in the form of Manifest.problems"""
    A = m.d['artifacts']; out = []
    if trusted_construction in PRE_ARTICULATION and list(makes)==[PRE_ARTICULATION[trusted_construction]]:return out
    if all(k in ('skeleton', 'articulation', 'character-sheet') for k in makes): return out
    for i in [i for i in ins if A[i]['kind'] == 'skeleton']:
        mine = [j for j in ins if A[j]['kind'] == 'articulation' and any(p['id'] == i for p in A[j]['parents'])]; say = lambda text: out.append(dict(code='NOT READY', artifact=i, gate='articulation', detail=text))
        allowed=GUARDED_RIG_OUTPUTS.get(guarded_worker)
        if not mine and allowed and set(makes)==allowed and guarded_articulation(m,i,guards,found):continue
        if not mine: say('this stage uses the skeleton and is not given its articulation: no character is animated or drawn before its poses and views have been put together and approved')
        elif not any(found(j, 'articulation') == 'PASS' for j in mine): say(f'the articulation {mine[0]} did not pass')
    return out


# ---------------------------------------------------------------- the movement
def movement_of(c, path):
    """Current motion bytes plus a deterministic normalized relative rig map.
    Producer paths are never followed. Return data, private rig bytes, lost actors.
    """
    path=Path(path)
    raw=path.read_bytes();d=json.loads(raw); have=by_sha(c,'skeleton');lost=[];blobs={}
    c._c.pop('verified_motion_sha',None)
    if not isinstance(d,dict): raise ValueError('it is not a movement')
    source=c.m.d['artifacts'].get(c.id) or {}
    if path.resolve()!=Path(c.file).resolve() or hashlib.sha256(raw).hexdigest()!=source.get('sha256'):
        raise ValueError('movement bytes are not the exact registered artifact')
    direct={r['id']:r for r in source.get('parents',[])}
    for w,s in (d.get('skeletons') or {}).items():
        h=(s or {}).get('sha256') if isinstance(s,dict) else None;hit=have.get(h)
        if hit:
            i,p=hit;p=Path(p);a=c.m.d['artifacts'][i];parent=direct.get(i)
            if parent and not p.is_symlink() and p.is_file() and (parent.get('sha256'),parent.get('version'),parent.get('fp'))==(a.get('sha256'),a.get('version'),a.get('fp')):
                rig=p.read_bytes();actual=hashlib.sha256(rig).hexdigest()
                if actual==h:
                    name='skeleton-'+actual+'.json'
                    d['skeletons'][w]=dict(s,path=name);blobs[name]=rig
                    continue
        lost.append(w)
        if isinstance(s,dict): d['skeletons'][w]={k:v for k,v in s.items() if k!='path'}
    if not lost:
        # Stable relative names include the exact byte hash; the folder is
        # temporary and not embedded in the witnessed normalized digest.
        c._c['verified_motion_sha']=hashlib.sha256(json.dumps(d,sort_keys=True).encode()).hexdigest()
    return d,blobs,lost

def checked_motion(c,check):
    """Run strict relative-path kernels only on copied verified input bytes.
    Recheck originals after inspection; a changed parent invalidates evidence.
    """
    d,blobs,lost=movement_of(c,c.file)
    with tempfile.TemporaryDirectory(prefix='studio-motion-gate-') as folder:
        base=Path(folder)
        for name,raw in blobs.items():
            p=base/name;p.write_bytes(raw);p.chmod(0o400)
        F=check(d,base)
        if any(hashlib.sha256((base/name).read_bytes()).digest()!=hashlib.sha256(raw).digest() for name,raw in blobs.items()):
            raise ValueError('private verified rig copy changed during check')
    again,b2,lost2=movement_of(c,c.file)
    if (again,b2,lost2)!=(d,blobs,lost):
        c._c.pop('verified_motion_sha',None);raise ValueError('registered movement or skeleton changed during check')
    return F

def g_temporal(c):
    if 'temporal' not in c._c: c._c['temporal']=checked_motion(c,temporal.check)
    return c._c['temporal']

def after_the_clock(check, registry):
    def gate(c):
        clock = [f for f in g_temporal(c) if f['rule'] == 'TMP-01']; bad = [f for f in clock if f['verdict'] != 'PASS']
        if clock and not bad: return checked_motion(c,check)
        why = bad[0]['observed'] if bad else 'the clock was not judged'
        return [finding(r['id'], 'FAIL', c.id, f'not judged: the clock of this movement does not pass TMP-01 ({why})'[:240], [], ['every sample'], 'sample', expected=r['purpose']) for r in registry]
    return gate
g_grasp = after_the_clock(grasp.check, grasp.REGISTRY)
_plain_support = after_the_clock(support.check, support.REGISTRY)
def g_support(c):
    rows=_plain_support(c)
    if any(f['verdict']=='FAIL' for f in rows):return rows
    # Optional explicit exact pre-motion guard-only source calibration. No
    # raw bool/producer claim or copied signature can authorize a replacement.
    a=c.m.d['artifacts'].get(c.id,{}) if c.m is not None else {}
    if not a.get('guard_parents'):return rows
    from world import prop_calibration as PCAL
    try:
        authority=PCAL.live_review(c)
        if authority is None:return rows
        return checked_motion(c,lambda d,base:PCAL.adjudicate(c,d,base,rows,authority))
    except PCAL.Hold as e:
        return rows+[dict(finding('SUP-11','NEEDS REVIEW',c.id,str(e)[:200],[],['independent calibrated force scope'],'item'),evidence=dict(kind='declared',source='independent calibrated source work order'))]
    except (Exception,SystemExit) as e:
        return rows+[finding('SUP-11','FAIL',c.id,'invalid independent calibrated force proof: '+str(e)[:160],[],['independent calibrated force scope'],'item')]



def bound(c):
    d, _, lost = movement_of(c, c.file); have = by_sha(c, 'skeleton'); A = c.m.d['artifacts']; people = sorted({w for s in d.get('samples') or [] for w in s.get('actors') or {}} | set(d.get('presence') or {}) | set(d.get('skeletons') or {}))
    F = [item('BND-04', d.get('format') == 'motion-3' and d.get('basis') == 'rh-yup-m', c.id, 'motion-3, rh-yup-m', f"{d.get('format')}, {d.get('basis')}")]
    ready=set()
    # The approved articulation must descend from the same selected rig
    # identity/version/hash, not an identical-byte alias or guard-only rig.
    for i,_ in by_sha(c,'articulation').values():
        if c.found(i,'articulation')!='PASS':continue
        refs=[p for p in A[i]['parents'] if A.get(p['id'],{}).get('kind')=='skeleton']
        if len(refs)!=1:continue
        r=refs[0];a=A[r['id']];hit=have.get(r.get('sha256'))
        if hit and hit[0]==r['id'] and all(r.get(k)==a.get(k) for k in ('version','fp','sha256')):ready.add(r['id'])

    all_ = [[0, d['samples_n'] - 1]] if whole(d.get('samples_n')) and d['samples_n'] > 0 else ['every sample']      # a person stands on one skeleton for the whole movement
    for w in people:
        h = ((d.get('skeletons') or {}).get(w) or {}).get('sha256')
        F += [item('BND-02', h in have and w not in lost, w, f'on {have[h][0] if h in have else ""}', 'its skeleton is not an input on record'), item('BND-03', h in have and have[h][0] in ready, w, 'approved to be animated', 'no articulation of this skeleton passed in this run', 'NEEDS REVIEW')]
        for f in F[-2:]:
            done = f['verdict'] == 'PASS'; f.update(unit='sample', units=all_ if done else [], missing=[] if done else all_)
            if not done and f['rule']=='BND-03':f['evidence']['kind']='declared'
    from motion import approved_native as AN
    if AN.is_adaptive(c):
        r=AN.motion_bound(c)
        if r['rule']!='ANM-01':raise ValueError('wrong approved source motion proof rule')
        F.append(r)
        if r['verdict']=='PASS':
            extra=AN.moving_respiration_bound(c)
            if any(q['rule']!='MR-01' for q in extra):raise ValueError('wrong calibrated moving physiology proof rule')
            F.extend(extra)
            from motion import grounded_jump_motion as GJP
            jump=GJP.bound(c)
            if any(q['rule'] not in ('GJP-01','GJP-02') for q in jump):raise ValueError('wrong grounded jump native scope proof rule')
            F.extend(jump)
    return F


# ---------------------------------------------------------------- the exports
def rates(project):
    """the rates a project delivers: "fps" in the project file, one number or a list; 24 when it says nothing"""
    v = project.get('fps', 24); return [int(x) for x in (v if isinstance(v, list) else [v])]
def cut_name(c, rate):
    """the name the project itself gives this export in its coverage file; another rate of the same film has a name of its own"""
    f = c.project.get('coverage'); e = json.loads((R / f).read_text()).get('export') if f else None
    return str(e['id']) if isinstance(e, dict) and e.get('id') and e.get('fps') in (rate, [rate, 1]) else f'export-{rate}'
def timed(c, r, rate, frames, source):
    """a finding of gates/timeline.py with what it judged: every frame of one export"""
    span = [[0, frames]] if frames else ['every frame']; ok = r['verdict'] == 'PASS'
    return dict(r, entity=cut_name(c, rate), unit='frame', units=span if ok else [], missing=[] if ok else span, rate=str(rate), evidence=dict(kind='measured', source=source, checker='gates/timeline.py', checker_version=timeline.RULES))


def export(c):
    """TL-08 at every rate the project delivers"""
    d = json.loads(c.file.read_text()); out = []
    for fps in rates(c.project): r = timeline.check_export(d.get('samples_n'), d.get('hz'), fps)[0]; out.append(timed(c, r, fps, r['frames'][1], 'samples and rate of the movement'))
    return out


def delivered(c):
    """a delivered video: every frame of the movement at its rate, in time"""
    up = [i for i, a in upstream(c).items() if a['kind'] == 'motion']; rate = next((o.get('fps') for s in c.project.get('stages', []) for o in s.get('makes', []) if o['id'] == c.id), None) or rates(c.project)[0]
    if len(up) != 1: return [timed(c, timeline.rec('TL-04', 'FAIL', 'all', None, 'the video is made from one movement on record', f'{len(up)} movements are behind it'), rate, 0, 'the record of this project')]
    d = json.loads(c.m.file(up[0]).read_text()); frames = timeline.export_samples(d.get('samples_n'), d.get('hz'), rate)
    if not frames: return [timed(c, timeline.check_export(d.get('samples_n'), d.get('hz'), rate)[0], rate, 0, 'samples and rate of the movement')]
    return [timed(c, r, rate, len(frames), 'the decoded file') for r in timeline.check_delivered(c.file, len(frames), rate)]


# ---------------------------------------------------------------- the pictures
def layer_lines(c, frames):
    """BND-06 for a list of parts-2 records. What a layer shows, its version, fingerprint and hash come from the manifest; the record only says which layer it used."""
    A = upstream(c); rows = {}
    for n, ev in enumerate(frames):
        at = (ev.get('shot'), ev.get('frame') if whole(ev.get('frame')) else n); said = {x['id']: x for x in (ev.get('bound_to') or {}).get('layers') or [] if isinstance(x, dict) and x.get('id')}
        who = {p.get('id'): p for p in (ev.get('expected') or {}).get('parts') or [] if isinstance(p, dict)}
        for o in (ev.get('observed') or {}).get('parts') or []:
            p = who.get(o.get('id')) or {}; a = A.get(o.get('layer')); show = (a or {}).get('draws'); b = said.get(o.get('layer')) or {}; name = str(o.get('id'))
            why = 'it names no layer that is on record above this picture' if a is None or a['kind'] != 'cel' else 'nothing on record says what its layer shows' if not show else \
                  f"its layer shows {show['actor']} {show['side']} {show['part']}" if (show['actor'], show['side'], show['part']) != (p.get('actor'), p.get('side'), p.get('name')) else \
                  'the picture was made from another version of the layer' if (b.get('version'), b.get('fingerprint'), b.get('sha256')) != (a['version'], a['fp'], a['sha256']) else ''
            rows.setdefault(name, []).append((at, 'FAIL' if why else 'PASS', why or f"{o.get('layer')} version {a['version']}", 'measured'))
    return [f for who, L in rows.items() for f in folded('BND-06', who, L)] or [finding('BND-06', 'FAIL', c.id, 'the pictures have no drawn part', [], ['every frame'], 'frame')]


def native_layer_lines(c,bundle,native):
    # Per-rate units must never collide with an equal frame number at another rate.
    from render.native_layer_provenance import binding
    rows={};seen=set()
    for rate,data in (bundle.get('rates') or {}).items():
        for ev in data.get('frames') or []:
            n=ev.get('frame');key=(str(rate),n);scope=native.get(key)
            if scope is None:
                rows.setdefault((str(rate),'foreign-frame'),[]).append(((ev.get('shot'),n if whole(n) else -1),'FAIL','no exact native raster scope','measured'));continue
            at=(scope['shot'],scope['n'])
            duplicate=key in seen;seen.add(key)
            try:binding(scope,ev);why='duplicate observed frame' if duplicate else ''
            except (ValueError,TypeError,KeyError) as e:why=str(e)
            for lid,info in scope['logical'].items():
                if info['kind']!='part':continue
                rows.setdefault((str(rate),lid),[]).append((at,'FAIL' if why else 'PASS',why or 'exact native raster and typed returned art provenance', 'measured'))
    for key,scope in native.items():
        if key in seen:continue
        for lid,info in scope['logical'].items():
            if info['kind']=='part':rows.setdefault((key[0],lid),[]).append(((scope['shot'],scope['n']),'FAIL','required native frame absent','measured'))
    out=[]
    for (rate,lid),L in rows.items():
        for f in folded('BND-06',lid,L):f['rate']=rate;out.append(f)
    return out or [finding('BND-06','FAIL',c.id,'no native frame provenance rows',[],['every frame'],'frame')]


def pictures(c):
    """the rendered-2 file: gates/rendered.py with the plan, movement, camera and layers on record, and with observers only as far as studio/observer.py trusts them"""
    me = RD.on_record(c.m, c.id, c.file); d = json.loads(c.file.read_text())
    try: P, M, C = (RD.parent(c, x) for x in ('picture-plan-2', 'motion-3', 'camera-1'))
    except RD.Bad as x: return [RD.finding('RND-13', 'FAIL', str(x), 'plan, movement and camera are inputs on record', entity='film', unit='film', artifact=me, fault='input')]
    native=None;native_assets=None
    # Native LP format has an exact exposure parent and per-rate expected
    # geometry. It may not fall back to legacy static layer IDs.
    if 'xsheet' in P[1] or 'expected' in P[1]:
        from render import native_layer_provenance as NL,native_render_assets as NA
        try:
            native=NL.live(c,P[0],M[0],C[0]);native_assets=NA.live(c,d,native)
        except NL.Hold as x:
            return [RD.finding('RND-13','NEEDS REVIEW',str(x),'exact approved native raster provenance',entity='film',unit='film',artifact=me,kind='declared',fault='unbound'),finding('BND-06','NEEDS REVIEW',c.id,str(x),[],['every frame'],'frame','declared')]
        except (ValueError,TypeError,KeyError,OSError,RuntimeError) as x:
            return [RD.finding('RND-13','FAIL',str(x),'exact native raster provenance',entity='film',unit='film',artifact=me,fault='binding'),finding('BND-06','FAIL',c.id,str(x),[],['every frame'],'frame')]
    every = []
    for r in (d.get('rates') or {}).values():
        every += r.get('frames') or []
    # Re-run only for exact frame clocks and plan-derived owed parts and layer
    # references. The record's binding is usable only after exact comparison
    # with this independent manifest/plan reconstruction.
    try:
        plan=RD.Plan(P[1],M[1],C[1]); A=upstream(c)
        for rate,record in (d.get('rates') or {}).items():
            fps=Fraction(str(rate)); step=plan.hz/fps
            if step.denominator!=1:continue
            for f in record.get('frames') or []:
                n,i=f.get('frame'),f.get('i')
                if not whole(n) or not whole(i) or n<0 or i!=n*step or not 0<=i<plan.last:continue
                shot=plan.shot(i)['id']
                if f.get('shot')!=shot:continue
                owed=[j for j in plan.parts if plan.actor[j]=='set' or not plan.absent(plan.actor[j],i)]
                if native is not None:
                    row=native.get((str(rate),n))
                    if row is None:continue
                    try:NL.binding(row,f)
                    except (ValueError,TypeError,KeyError):continue
                    ids={x['id'] for x in row['layers']}
                else:ids={plan.parts[j].get('layer') for j in owed}
                if None in ids or any(j not in A for j in ids):continue
                bound={'motion':sha(M[0]),'camera':sha(C[0]),'plan':sha(P[0]),
                       'skeleton':{a:x['sha256'] for a,x in M[1].get('skeletons',{}).items()}}
                actual=f.get('bound_to') or {}; declared=actual.get('layers') or []
                if not isinstance(declared,list) or any(not isinstance(x,dict) or set(x)!={'id','version','fingerprint','sha256'} for x in declared):continue
                if len(declared)!=len(ids) or {x['id'] for x in declared}!=ids:continue
                if any((x['version'],x['fingerprint'],x['sha256'])!=(A[x['id']]['version'],A[x['id']]['fp'],A[x['id']]['sha256']) for x in declared):continue
                bound['layers']=row['layers'] if native is not None else declared
                if actual!=bound:continue
                extra={'registered_masks':native_assets['visible'][(str(rate),n)]} if native is not None else {}
                if native is None:observe.settle(c.m,f,c.file.parent,c.id,bound=bound,units=owed,clock=dict(shot=shot,frame=n,i=i,fps=[fps.numerator,fps.denominator]),**extra)
    except (RD.Bad,ValueError,TypeError,KeyError,AttributeError):
        pass  # no witness; RD.check keeps independent findings blocked/review
    return RD.check(d, P[1], M[1], C[1], Path(c.file).resolve().parent, hashes=dict(plan=sha(P[0]), motion=sha(M[0]), camera=sha(C[0])), layers={i: dict(version=a['version'], fingerprint=a['fp'], sha256=a['sha256']) for i, a in upstream(c).items()}, artifact=me, reviews=RD.reviews_of(c), trust=c.m.trust, project=c.m.project,native_layers=native,native_assets=native_assets) + (native_layer_lines(c,d,native) if native is not None else layer_lines(c, every))


def drawings(c):
    """character/assembly.py judge() for every actor on every drawn frame, folded to one line for each rule, entity and verdict with the frames it covers"""
    import assembly as AS, skeleton as SK
    d = json.loads(c.file.read_text()); up = [c.parents(k) for k in ('motion', 'camera', 'picture-plan')]; no = lambda text: [finding('BND-05', 'FAIL', c.id, text, [], ['every frame'], 'frame')]
    if d.get('format') != 'drawings-1' or not d.get('frames'): return no('it is not drawings-1 with at least one frame')
    if [len(x) for x in up] != [1, 1, 1]: return no(f'it needs one movement, one camera and one picture plan as inputs on record; there are {", ".join(str(len(x)) for x in up)}')
    base = inside(c.file.parent, d.get('base')); mo, ca, pl = (x[0][1] for x in up); M, C = json.loads(mo.read_text()), json.loads(ca.read_text()); A = upstream(c); files = {a['sha256']: c.m.file(i) for i, a in A.items()}; rows = {}; read = []
    from motion3_clock import MotionClock, ClockError
    try: native=MotionClock.from_motion(M)
    except ClockError as exc: return no(str(exc))
    seen=set()
    for ev in d['frames']:
        read.append(ev); s, i, n, fps = (ev.get(k) for k in ('shot', 'i', 'frame', 'fps')); at = (s, n if whole(n) else -1); img = ev.get('image') or {}
        try:
            step=native.export_step(fps)
            clock=whole(i) and whole(n) and n>=0 and i==n*step and i<native.terminal_i
        except ClockError: clock=False
        if clock:
            key=(s,Fraction(*fps) if isinstance(fps,list) else Fraction(fps),n)
            if key in seen:return no('duplicate drawing frame record at the same shot/rate/frame')
            seen.add(key)
        row = next((x for x in M['samples'] if x['i'] == i), None) if clock else None; view = next((x for x in C.get('samples', {}).get(s, []) if x['i'] == i), None)
        for w in sorted(row['actors']) if row else ['every actor']:
            body = files.get(((M.get('skeletons') or {}).get(w) or {}).get('sha256')); skel = SK.load(body) if body and row else None; sheet = files.get(skel.data['sheet']['sha256']) if skel else None
            why = 'the frame is not one of the native samples of this movement' if not row else 'the camera on record has no view of this sample' if view is None else 'its skeleton is not on record' if skel is None else 'its character sheet is not on record' if sheet is None else \
                  'the drawing does not mention this actor' if not any(p.get('actor') == w for p in (ev.get('expected') or {}).get('parts') or []) else ''
            rows.setdefault(('BND-05', w), []).append((at, 'FAIL' if why else 'PASS', why or 'judged, with what is on record', 'measured'))
            if why: continue
            here = row['actors'][w]
            sheet_data=json.loads(Path(sheet).read_text())
            when=dict(shot=s,frame=n,i=i,fps=fps)
            now = dict(motion=sha(mo), skeleton=sha(body), camera=sha(ca), plan=sha(pl), sheet=sha(sheet), layers=canonical(c,shot=s,frame=n,actors=set(row['actors'])))
            mapping=observed_mapping(c,ev,base,skel,sheet_data,w,now,when)
            for x in AS.judge(ev, base, skel, {k: np.array(v, float) for k, v in here['joints'].items()}, dict(matrix=view['matrix'], width=img.get('width'), height=img.get('height')), sheet_data, w,
                              SK.facing_of(here['root']), now, [*(d.get('reviews') or ()), *RD.reviews_of(c)], c.m.trust, when, observation_mapping=mapping):
                rows.setdefault((x['rule'], x['entity']), []).append((at, x['verdict'], x['observed'], x['evidence']['kind'], x))
    return [f for (rule, who), L in rows.items() for f in folded(rule, who, L)] + layer_lines(c, read)


def folded(rule, who, rows):
    """rows: [((shot, frame), verdict, observed, evidence kind, the finding it comes from)] -> one line for each verdict and shot. A frame has the worst verdict anything
    said about it there, so a pass beside a failure of the same frame covers nothing."""
    worst = {}
    for r in rows:
        if r[0] not in worst or WORST.index(r[1]) < WORST.index(worst[r[0]][1]): worst[r[0]] = r
    groups, out = {}, []
    for (shot, n), r in worst.items(): groups.setdefault((r[1], shot), []).append((n, r))
    for (v, shot), L in sorted(groups.items(), key=lambda g: (WORST.index(g[0][0]), str(g[0][1]))):
        L.sort(key=lambda x: x[0]); units = [[n, n+1] for n, _ in L]; r = L[0][1]; src = r[4] if len(r) > 4 else None; done = v in ('PASS', 'NOT APPLICABLE')
        f = finding(rule, v, who, r[2] + (f' (and {len(L) - 1} more frames)' if len(L) > 1 else ''), units if done else [], [] if done else units, 'frame', 'measured' if all(x[1][3] in ('measured', 'reviewed') for x in L) else 'proxy', shot=shot, frames=[L[0][0], L[-1][0]+1])
        if src: f['expected'] = src['expected']; f['evidence'].update({k: src['evidence'][k] for k in ('source', 'checker', 'checker_version')})
        if src and src.get('reason'): f['reason'] = src['reason']
        out.append(f)
    return out


def _r(id, applies, unit, department, controls, faults): return dict(id=id, family='record', purpose=WANT[id], applies_to=applies, inputs=['manifest.json'] + (['parts-2'] if unit == 'frame' else []), unit=unit, tolerance='exact', tolerance_source='exact comparison', department=department, severity='blocking',
                                                                    controls=['bnd_binding:' + x for x in controls], faults=['bnd_binding:' + x for x in faults], checker='gates/bodies.py')
REGISTRY = [_r('BND-01', ['character'], 'item', 'character', ['test_sheet_exact_registered'], ['test_sheet_foreign_or_guard_only','test_duplicate_sheet_alias_refused']),
            _r('BND-02', ['character'], 'sample', 'animation', ['test_native_motion_exact_rig_and_basis'], ['test_foreign_guard_rig_and_left_handed','test_duplicate_rig_alias_refused']),
            _r('BND-03', ['character'], 'sample', 'character', ['test_exact_selected_articulation_conditional_binding'], ['test_native_motion_exact_rig_and_basis','test_alias_articulation_does_not_authorize_rig','test_exact_selected_articulation_conditional_binding']),
            _r('BND-04', ['studio'], 'item', 'animation', ['test_native_motion_exact_rig_and_basis'], ['test_foreign_guard_rig_and_left_handed']),
            _r('BND-05', ['character'], 'frame', 'drawing', [], ['test_missing_actual_drawings_unwaivable']),
            _r('BND-06', ['layer'], 'frame', 'compositing', ['test_exact_layer_metadata_and_foreign_layer_scope'], ['test_exact_layer_metadata_and_foreign_layer_scope'])]
for _r in REGISTRY:
    if _r['id']=='BND-03':_r['control_scope']='conditional selected-rig/articulation lineage only; upstream art witness simulated in two numeric controls, actual independent 45-pose art still owed'
    if _r['id']=='BND-06':
        _r['controls']+=['native_layer_provenance:test_exact_native_held_exposure_and_rate','native_render_assets:test_exact_root_paths_and_blind_observer_no_layer_label']
        _r['faults']+=['native_layer_provenance:test_foreign_native_use_wrong_side_and_stale_raster','native_layer_provenance:test_observed_raster_and_roster_exact_not_logical_alias','native_layer_provenance:test_native_actual_gate_missing_ledger_never_falls_back','native_render_assets:test_wrong_path_hash_role_scope_guard_and_alias_rejected','native_render_assets:test_actual_manifest_unbuilt_mask_gate_holds']
