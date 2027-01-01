"""Actual future isolated blind prop observation, not renderer mask evidence.
The existing observer protocol cannot attest hidden amodal surface or actual
support/grip; OPL-02 explicitly remains held even if visible capture succeeds."""
import time
from pathlib import Path
from finish import production_cels as PC,production_cel_worker as CW
from render import ordinary_prop_proof as PP,ordinary_prop_runtime as RT,ordinary_prop_ledger as LED,prop_raster_requests as PR,raster_provenance as RPV,native_render_acquisition as NRA,proof_on_record as RP
from motion import worker as W,preview_visual as PV
from studio import media_authority as MA,semantic_witness as SW
MODE=PP.PROOF;WORKER=PP.WORKER
need=PC.need;wait=PC.wait;same=PC.same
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

def derive(c,m,rec,selected,guards,*,record=None):
    by=RT.exact_roles(rec,selected,('renderrequest',LED.KIND,PR.KIND,PP.SCENE,PP.CANDIDATE,NRA.CAP));PC.approved(c,m,[*selected,*guards])
    ci=by[PP.CANDIDATE];d,rows=RT.read_current(c,m,rec,ci);req=RPV.jd(rec,by[PR.KIND])
    need(all(d[k]==PC.pin(rec[by[t]][1]) for k,t in [('request','renderrequest'),('ledger',LED.KIND),('prop_requests',PR.KIND),('scene',PP.SCENE)]),'foreign actual current prop candidate')
    cap=NRA.cap_scope(m,rec,by[NRA.CAP]);wait(REQUIRED<=set(cap['capabilities']),'independent actual prop region capability incomplete')
    frames={(x['clock']['rate'],x['clock']['n']):x for x in req['frames']};need(len(frames)==len(req['frames']),'duplicate prop scope')
    group={}
    for r in rows:group.setdefault((r['clock']['rate'],r['clock']['n']),[]).append(r)
    wait(len(group)<=1200,'bounded prop observation roster; partition large production before actual observation')
    obs_by={} if record is None else {(v['clock']['fps'][0],v['clock']['frame']):v for v in record['frames']}
    out=[];start=time.monotonic()
    for (rate,n),rr in sorted(group.items(),key=lambda x:(int(x[0][0]),x[0][1])):
        wait(time.monotonic()-start<1800,'bounded total independent prop observation deadline')
        f=frames[rate,n];units={u['logical']:u for u in f['props']};need(set(units)=={r['logical'] for r in rr},'exact current prop proof roster')
        rr.sort(key=lambda x:x['logical']);z=d['rates'][rate][n];p=rec[ci][0].parent/z['path']
        need(p.resolve()==p and p.is_file() and not p.is_symlink() and p.stat().st_nlink==1,'actual current decoded candidate frame alias')
        raw=RP.safe_bytes(p,RP.MAX_PNG);px=RP.decode_png(raw,d['size'],'frame');need(W.sha(raw)==z['image_sha256'] and W.sha(px.tobytes())==z['decoded_bgr_sha256'],'actual decoded candidate frame differs')
        clock=dict(shot=z['shot'],frame=n,i=z['i'],fps=[int(rate),1])
        bound=dict(candidate=PC.pin(rec[ci][1]),request=d['request'],ledger=d['ledger'],prop_requests=d['prop_requests'],scene=d['scene'],expected_technical_sha256=PC.digest(rr))
        j=dict(canvas=d['size'],image=dict(sha256=W.sha(raw)),pixels_sha256=z['decoded_bgr_sha256'],clock=clock,bound_to=bound,owed=sorted(units))
        if record is None:obs=NRA.acquire(cap,j,p,media_mode=MODE)
        else:
            past=obs_by.pop((int(rate),n),None);need(past is not None,'missing independent actual frame capture');obs=past['observed']
            wait(NRA.digest(obs) in NRA.LIVE,'actual independent isolated prop observer execution not witnessed')
            need(obs['observer']==dict(name=cap['name'],version=cap['version']),'foreign prop observer capability')
            ok,why=SW.current_trust(obs,dict(picture_sha256=j['image']['sha256'],pixels_sha256=j['pixels_sha256']),clock,bound,j['owed']);wait(ok,why)
        a=associate(rr,[units[r['logical']] for r in rr],obs['parts'][0]['answer'],d['size'],px)
        out.append(dict(clock=clock,image=j['image'],pixels_sha256=j['pixels_sha256'],bound_to=bound,owed=j['owed'],observed=obs,associated=a))
    need(not obs_by and len(out)==len(group),'incomplete/reordered actual independent prop frame capture')
    want=dict(format=PP.RULES,kind=MODE,candidate=PC.pin(rec[ci][1]),capability=PC.pin(rec[by[NRA.CAP]][1]),frames=out,holds=['independent-amodal-and-rest-contact-scope-not-in-observer-protocol','whole-final-body-scene-semantic-review-required'],authority='ACTUAL_BLIND_VISIBLE_PROP_ONLY_NO_AMODAL_CONTACT_OR_RELEASE',production_release=False)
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
