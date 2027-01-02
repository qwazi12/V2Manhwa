"""Actual future isolated blind prop observation, not renderer mask evidence.
The existing observer protocol cannot attest hidden amodal surface or actual
support/grip; OPL-02 explicitly remains held even if visible capture succeeds."""
import time
from collections import Counter
from finish import production_cels as PC,production_cel_worker as CW
from render import ordinary_prop_proof as PP,ordinary_prop_runtime as RT,ordinary_prop_ledger as LED,prop_raster_requests as PR,raster_provenance as RPV,native_render_acquisition as NRA,proof_on_record as RP
from motion import worker as W,preview_visual as PV
from studio import media_authority as MA,semantic_witness as SW
MODE=PP.PROOF;WORKER=PP.WORKER
need=PC.need;wait=PC.wait;same=PC.same
AUTHORITY='ACTUAL_BLIND_VISIBLE_PROP_ONLY_NO_AMODAL_CONTACT_OR_RELEASE'
HOLDS=('independent-amodal-and-rest-contact-scope-not-in-observer-protocol',
       'whole-final-body-scene-semantic-review-required')
REQUIRED={'visible-region','part-class','side','palette-sample','nonactor-class','nonactor-source-colour','nonactor-occlusion','nonactor-material'}

def associate(rows,units,answer,canvas,px):
    """Independent anonymous visible region and actual color samples. Never
    accepts a renderer layer alpha as an observer output."""
    NRA.answer_scope(answer,canvas);NRA.actual_samples(answer,px)
    wait(not answer['unknown'],'blind observer unresolved region(s)')
    used=set();out=[]
    for row,u in zip(rows,units):
        need(row['logical']==u['logical'] and row['scope_sha256']==u['scope_sha256'],'wrong exact observed prop scope')
        expected=row['expected_visible_runs'];need((row['visible_pixels']>0)==bool(expected),'foreign expected current visible scope')
        obj=u['scope']['prop'];owner=u['scope']['owner'];mat=owner.get('material') if isinstance(owner,dict) else None
        wait(type(mat) is str and bool(mat),'source material absent')
        vals=[]
        for r in answer['regions']:
            if r['part']!='prop:'+obj or r['side']!='C' or r['material'].casefold()!=mat.casefold() or not r['samples']:continue
            score=PV.iou(expected,r['runs']);vals.append((score,r['id'],r))
        if not expected:
            wait(not vals,'independently reported prop visible where technical scope expects hidden')
            out.append(dict(logical=row['logical'],scope_sha256=row['scope_sha256'],anonymous_region=None,visible_iou=None,runs=[],samples=[],material=mat,visibility='NO_VISIBLE_ASSOCIATION_AMODAL_REQUIRED'))
            continue
        vals.sort(key=lambda x:x[:2],reverse=True)
        wait(vals and vals[0][0]>=.95 and (len(vals)==1 or vals[0][0]-vals[1][0]>=.15),'independent prop identity/material/visible association unknown')
        score,id,r=vals[0];need(id not in used,'duplicate blind prop region association')
        wait(all(PV.contains(expected,s['pixel'][1]*canvas[0]+s['pixel'][0]) for s in r['samples']),'sample outside expected visible prop region')
        used.add(id);out.append(dict(logical=row['logical'],scope_sha256=row['scope_sha256'],anonymous_region=id,visible_iou=score,runs=r['runs'],samples=r['samples'],material=r['material']))
    # Unknown observed prop regions cannot be ignored.
    need({r['id'] for r in answer['regions'] if r['part'].startswith('prop:')}==used,'extra independent prop region in frame')
    return out

def _clocks(requests):
    """Every request frame is owed, including frames with no prop layers."""
    frames=requests['frames']
    need(requests['format']==PR.RULES and requests['profile']=='bloodshot' and requests['production_release'] is False
         and requests['provider_authorized'] is False and type(frames) is list and frames,
         'exact ordinary prop request metadata required')
    wait(len(frames)<=1200,'bounded prop observation roster; partition large production before actual observation')
    counts={};ordered=[]
    for frame in frames:
        clock=frame['clock'];rate=clock['rate'];n=counts.get(rate,0)
        need(rate in ('24','48','60') and type(clock['shot']) is str and clock['shot']
             and same(clock,dict(rate=rate,n=n,i=n*(240//int(rate)),shot=clock['shot']))
             and type(frame['props']) is list,'foreign, repeated or missing prop request frame')
        counts[rate]=n+1
        ordered.append((rate,n))
    need(ordered==sorted(ordered),'reordered prop request frames')
    return ordered


def frame_groups(requests,candidate,rows):
    """Cross-check the native clock against the actual independently checked candidate."""
    clocks=_clocks(requests)
    need(clocks==[(r,n) for r in sorted(candidate['rates']) for n in range(len(candidate['rates'][r]))],
         'request does not cover the complete measured candidate')
    groups={k:[] for k in clocks}
    for row in rows:
        clock=row['clock'];key=clock['rate'],clock['n']
        need(key in groups,'foreign technical prop frame')
        groups[key].append(row)
    for (rate,n),frame in zip(clocks,requests['frames']):
        z=candidate['rates'][rate][n]
        need(same(frame['clock'],dict(rate=rate,n=z['n'],i=z['i'],shot=z['shot'])),
             'measured candidate and prop request clocks differ')
        units={u['logical']:u for u in frame['props']}
        group=groups[rate,n]
        need(len(group)==len(units)==len(frame['props']) and set(units)=={r['logical'] for r in group},
             'missing or repeated measured prop use')
        for r in group:
            need(same(r['clock'],dict(rate=rate,**{k:z[k] for k in ('n','i','shot','time','t_ns')}))
                 and r['image_sha256']==z['image_sha256'] and r['decoded_bgr_sha256']==z['decoded_bgr_sha256']
                 and r['scope_sha256']==units[r['logical']]['scope_sha256'],
                 'foreign technical prop measurement')
    return groups


def absence(answer,canvas):
    """Require positive non-overlapping independent classifications over the full canvas.
    No region list, unclassified pixels or conflicting observations can prove absence.
    Pixel values and current observer receipts are separately checked in derive.
    """
    NRA.answer_scope(answer,canvas)
    wait(answer['regions'] and not answer['unknown']
         and not any(x['state'] in ('unknown','mixed') for x in answer['relations']),
         'unresolved independent visible prop absence')
    for r in answer['regions']:
        label=r['part'].casefold()
        need(label!='prop' and not label.startswith('prop:'),'unexpected independent prop region')
        wait(label!='unknown' and r['side']!='unknown' and NRA.NNO.meaningful_material(r['material'])
             and r['samples'] and all(v['state']!='unknown' for v in r['landmarks'].values()),
             'unclassified or unsampled independent region')
        for sample in r['samples']:
            x,y=sample['pixel']
            need(PV.contains(r['runs'],y*canvas[0]+x),'foreign independent region sample')
    end=0
    for start,size in sorted(run for r in answer['regions'] for run in r['runs']):
        wait(start==end,'gap or overlap in independent visible prop absence')
        end+=size
    wait(end==canvas[0]*canvas[1],'incomplete independent canvas coverage')
    return dict(format='visible-prop-absence-1',covered_pixels=end,answer_sha256=NRA.digest(answer))


def _visible_classes(plan,clock):
    """The observer receives no labels. Compare its answer to current native roles locally."""
    frame=plan['expected'][clock['rate']][clock['n']]
    need(same(clock,dict(rate=clock['rate'],**{k:frame[k] for k in ('shot','n','i')})),
         'foreign native picture frame')
    visible=[(p['name'],p['side']) for p in frame['parts'] if p['state'] in ('visible','partial')]
    names={'set':'set','background':'background','shadow':'shadow','effects':'dust'}
    optional={(names[p['kind']],'C') for p in plan['layers'] if p['kind'] in names}
    return dict(required=sorted(map(list,visible)),allowed=sorted(map(list,set(visible)|optional)))


def _checked_absence(obs,bound):
    answer=obs['parts'][0]['answer']
    evidence=absence(answer,bound['canvas'])
    seen=Counter((r['part'],r['side']) for r in answer['regions'])
    classes=bound['visible_classes']
    wait(not (Counter(map(tuple,classes['required']))-seen) and set(seen)<=set(map(tuple,classes['allowed'])),
         'visible classification does not match current native scene')
    return evidence


def empty_readback(requests,readback,candidate_pin):
    """Data consistency only. Call replay for current trust, pixels and selected parents."""
    clocks=_clocks(requests)
    need({r for r,_ in clocks}=={'24','48','60'} and requests['declarations']==[]
         and all(f['props']==[] for f in requests['frames'])
         and candidate_pin['kind']==PP.CANDIDATE and readback['kind']==MODE
         and readback['format']==PP.RULES and same(readback['candidate'],candidate_pin)
         and readback['capability']['kind']==NRA.CAP and readback['production_release'] is False
         and readback.get('authority')==AUTHORITY and readback.get('holds')==list(HOLDS)
         and requests['inputs']['request']['kind']=='renderrequest'
         and len(readback['frames'])==len(clocks),'incomplete or foreign empty prop readback')
    packet_hash=W.sha(W.canon(requests)+b'\n')
    runs=set();first=None;observer=None
    for f,v in zip(requests['frames'],readback['frames']):
        e=f['clock'];clock=dict(shot=e['shot'],frame=e['n'],i=e['i'],fps=[int(e['rate']),1])
        b=v['bound_to'];obs=v['observed'];receipt=obs['receipt']
        if first is None:first=b;observer=obs['observer']
        need(same(v['clock'],clock) and v['owed']==v['associated']==[]
             and same(b['candidate'],candidate_pin) and same(b['request'],requests['inputs']['request'])
             and b['ledger']['kind']==LED.KIND and b['scene']['kind']==PP.SCENE
             and b['prop_requests']['kind']==PR.KIND and b['prop_requests']['sha256']==packet_hash
             and b['expected_technical_sha256']==PC.digest([])
             and all(same(b[k],first[k]) for k in ('ledger','scene','prop_requests','canvas')),
             'foreign scene, clock or request in empty prop readback')
        need(obs['source']=='observer' and obs['observer']==observer and len(obs['parts'])==1
             and obs['parts'][0]['id']=='blind-native-render-answer'
             and receipt['format']=='observation-2' and receipt['run'] and receipt['run'] not in runs
             and receipt['observer']==observer['name'] and receipt['version']==observer['version']
             and receipt['units']==[] and same(receipt['clock'],NRA.OB._clock(clock))
             and receipt['artifact']==NRA.OB.digest(b) and receipt['outputs']==NRA.OB.digest(obs['parts'])
             and PC.hx(receipt['picture']) and receipt['picture']==v['image']['sha256']
             and PC.hx(receipt['pixels']) and receipt['pixels']==v['pixels_sha256']
             and same(v.get('absence'),_checked_absence(obs,b)),
             'missing, duplicated or substituted independent visible absence')
        runs.add(receipt['run'])


def derive(c,m,rec,selected,guards,*,record=None):
    by=RT.exact_roles(rec,selected,('renderrequest',LED.KIND,PR.KIND,PP.SCENE,PP.CANDIDATE,NRA.CAP));PC.approved(c,m,[*selected,*guards])
    ci=by[PP.CANDIDATE];d,rows=RT.read_current(c,m,rec,ci);req=RPV.jd(rec,by[PR.KIND])
    need(all(d[k]==PC.pin(rec[by[t]][1]) for k,t in [('request','renderrequest'),('ledger',LED.KIND),('prop_requests',PR.KIND),('scene',PP.SCENE)]),'foreign actual current prop candidate')
    cap=NRA.cap_scope(m,rec,by[NRA.CAP]);wait(REQUIRED<=set(cap['capabilities']),'independent actual prop region capability incomplete')
    need(c.project.get('render_mode')=='ordinary-prop' and req['profile']==PR.request_profile(c.project)
         and same(req['inputs']['request'],d['request']),'foreign actual prop request profile or source')
    group=frame_groups(req,d,rows)
    plan=None
    if any(not g for g in group.values()):
        q=RPV.jd(rec,by['renderrequest'])
        ref=q['inputs']['layerplan'];i=ref['id']
        need(i in PC.selected(rec[by['renderrequest']][1]) and ref['kind']=='picture-plan'
             and same(ref,PR.RQ._name(m,i)),
             'foreign picture plan behind empty observation')
        plan=RPV.jd(rec,i)
        need(plan['size']==q['size']==d['size'],'foreign empty prop canvas')
    if record is not None:
        need(len(record['frames'])==len(group),'missing or extra independent readback frames')
    out=[];start=time.monotonic()
    for (rate,n),f in zip(group,req['frames']):
        rr=group[rate,n]
        wait(time.monotonic()-start<1800,'bounded total independent prop observation deadline')
        units={u['logical']:u for u in f['props']};need(set(units)=={r['logical'] for r in rr},'exact current prop proof roster')
        rr.sort(key=lambda x:x['logical']);z=d['rates'][rate][n];p=rec[ci][0].parent/z['path']
        need(p.resolve()==p and p.is_file() and not p.is_symlink() and p.stat().st_nlink==1,'actual current decoded candidate frame alias')
        raw=RP.safe_bytes(p,RP.MAX_PNG);px=RP.decode_png(raw,d['size'],'frame');need(W.sha(raw)==z['image_sha256'] and W.sha(px.tobytes())==z['decoded_bgr_sha256'],'actual decoded candidate frame differs')
        clock=dict(shot=z['shot'],frame=n,i=z['i'],fps=[int(rate),1])
        bound=dict(candidate=PC.pin(rec[ci][1]),request=d['request'],ledger=d['ledger'],prop_requests=d['prop_requests'],scene=d['scene'],expected_technical_sha256=PC.digest(rr))
        if not rr:
            bound.update(canvas=d['size'],visible_classes=_visible_classes(plan,f['clock']))
        j=dict(canvas=d['size'],image=dict(sha256=W.sha(raw)),pixels_sha256=z['decoded_bgr_sha256'],clock=clock,bound_to=bound,owed=sorted(units))
        if record is None:
            obs=NRA.acquire(cap,j,p,media_mode=MODE)
        else:
            past=record['frames'][len(out)]
            need(same(past['clock'],clock),'missing or reordered independent actual frame capture')
            obs=past['observed']
        wait(NRA.digest(obs) in NRA.LIVE,'actual independent isolated prop observer execution not witnessed')
        need(obs['observer']==dict(name=cap['name'],version=cap['version']) and len(obs['parts'])==1
             and obs['parts'][0]['id']=='blind-native-render-answer','foreign prop observer capability or answer')
        ok,why=SW.current_trust(obs,dict(picture_sha256=j['image']['sha256'],pixels_sha256=j['pixels_sha256']),clock,bound,j['owed'])
        wait(ok,why)
        a=associate(rr,[units[r['logical']] for r in rr],obs['parts'][0]['answer'],d['size'],px)
        frame=dict(clock=clock,image=j['image'],pixels_sha256=j['pixels_sha256'],bound_to=bound,owed=j['owed'],observed=obs,associated=a)
        if not rr:frame['absence']=_checked_absence(obs,bound)
        out.append(frame)
    need(len(out)==len(group),'incomplete/reordered actual independent prop frame capture')
    want=dict(format=PP.RULES,kind=MODE,candidate=PC.pin(rec[ci][1]),capability=PC.pin(rec[by[NRA.CAP]][1]),frames=out,holds=list(HOLDS),authority=AUTHORITY,production_release=False)
    if not rows:empty_readback(req,want,PC.pin(rec[ci][1]))
    if record is not None:need(same(want,record),'edited/stale actual independent prop readback')
    return want

def stage(m,root,project,selected,guards,output,declared,*,approved_media=False):
    need(approved_media is True,'signed exact current prop observer scope required');MA.active(MODE);MA.require(m,project,MODE,declared)
    need(declared==PP.declaration(MODE,declared['id']),'foreign prop observer output')
    p=CW.attempt_folder(m,output);live,c,rec=CW.selected_tree(m,root,project,selected,guards);d=derive(c,live,rec,selected,guards);CW.snapshot_same(live,c,rec,selected,guards)
    raw=W.canon(d)+b'\n';W.atomic_output(p,{declared['path']:raw})
    try:CW.snapshot_same(live,c,rec,selected,guards);need((p/declared['path']).read_bytes()==raw,'actual prop observer evidence changed')
    except Exception:
        f=p/declared['path']
        if f.is_file() and not f.is_symlink() and f.read_bytes()==raw:f.unlink()
        raise
    return dict(format=PP.RULES,mode=MODE,output={**declared,'sha256':W.sha(raw)},production_release=False)
def replay(c):
    from assets import historical_character_archive as HA
    MA.active(MODE,'ordinary-prop-amodal-job','ordinary-prop-amodal-acquisition','ordinary-prop-amodal-proof','ordinary-prop-amodal-complete');HA.require_read_scope(c.m,c.project,c.id,WORKER,MODE);a=c.m.d['artifacts'][c.id]
    rec=PC.exact(c.m,c,c.id);d=RPV.jd(rec,c.id);derive(c,c.m,rec,PC.selected(a),PC.guarded(a),record=d);need(PC.exact(c.m,c,c.id)==rec,'actual independent prop readback source changed')
    return d
