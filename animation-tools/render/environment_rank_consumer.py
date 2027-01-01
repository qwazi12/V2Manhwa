"""Distinct future environment-rank raster and ledger. No production alias.

Every registered read of actual raster ancestry and every write needs the
exact independently authorized diagnostic media stage. No execution occurs
on import. Existing ERL/NOC/DRC authority and unresolved source holds survive.
"""
import sys,re
from pathlib import Path
import numpy as np
ROOT=Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT),str(ROOT/'studio')]
from render import environment_rank_layers as E,depth_rank_consumer as D,native_raster_worker as W,raster_provenance as RPV,proof_on_record as P,bloodshot_layers as BL
from finish import production_cels as PC,production_cel_worker as CW,background_observation as V
from world import background_plan as B,background_gate as G
from motion import worker as MW
from studio import media_authority as MA
RULES='environment-rank-consumer-1'
RASTER='environment-depth-ranked-raster'
LEDGER='environment-depth-ranked-ledger'
RASTER_MODE='environment-rank-raster'
LEDGER_MODE='environment-rank-ledger'
PATH='environment-rank-rasters/'
LEDGER_PATH='environment-ranked-ledger.json'
RULE='ERC-01';HOLD='ERC-02';RASTER_RULE='ERC-RASTER-01';RASTER_HOLD='ERC-RASTER-02'
need=PC.need
pin=PC.pin

def declaration(mode,o):
    need(isinstance(o,dict),'exact environment rank output required')
    if mode==LEDGER_MODE:
        need(set(o)=={'id','kind','path'} and isinstance(o['id'],str) and o['id'] and o['kind']==LEDGER and o['path']==LEDGER_PATH,'invalid environment rank ledger declaration')
    else:
        need(mode==RASTER_MODE and set(o)=={'id','kind','path','shot','frames','draws'} and o['kind']==RASTER and isinstance(o['id'],str) and re.fullmatch(r'environment-rank-[a-f0-9]{64}',o['id']) and o['path']==PATH+o['id']+'.png','invalid environment rank raster declaration')
        d=o['draws'];need(isinstance(d,dict) and set(d)=={'rate','n','i','rank'} and d['rate'] in ('24','48','60') and all(type(d[k]) is int and d[k]>=0 for k in ('n','i','rank')) and isinstance(o['shot'],str) and o['shot'] and o['frames']==[d['i'],d['i']],'wrong exact native environment rank scope')
    return o

def spec(qref,eref,key,doc,pass_row):
    PC.keys(key,'rate n i shot','environment rank native key')
    need(doc['request']==qref and doc['rate']==key['rate'] and doc['i']==key['i'] and doc['shot']==key['shot'] and doc['production_eligible'] is False and doc['authority']=='DISTINCT_ENVIRONMENT_RANK_CANDIDATE_ONLY','foreign environment rank source/time/authority')
    expected=doc['environment']['depth_rank_candidate']
    need(pass_row in expected['passes'] and doc['environment']['production_eligible'] is False and PC.hx(doc['environment']['hidden_clean_underpaint_unknown_sha256']) and type(doc['environment']['hidden_clean_underpaint_unknown_pixels']) is int and doc['environment']['hidden_clean_underpaint_unknown_pixels']>=0,'missing hidden source/rank evidence')
    need(isinstance(doc['holds'],list) and doc['holds'] and all(isinstance(x,str) for x in doc['holds']),'missing source/receiver unresolved holds')
    body=dict(request=qref,environment_plan=eref,**key,**pass_row,recipe_sha256=B.digest(doc))
    return dict(id='environment-rank-'+B.digest(body),kind=RASTER,**body)

def validate_raster(a,s):
    need(a['id']==s['id'] and a['kind']==RASTER and a.get('draft') is True and a.get('shot')==s['shot'] and a.get('frames')==[s['i'],s['i']] and a.get('draws')=={k:s[k] for k in ('rate','n','i','rank')} and PC.selected(a)==[s['request']['id'],s['environment_plan']['id']],'wrong exact environment rank raster identity/source/tick')

def frame_recipe(qref,eref,key,doc,pixels,owners):
    expected=doc['environment']['depth_rank_candidate']
    out,known=D.compose_passes(pixels,owners,expected)
    specs=[spec(qref,eref,key,doc,r) for r in expected['passes']]
    # The separately retained hidden-clean mask is not the same as visible
    # display unknown: a visible opaque set can hide unpainted background.
    return dict(**key,environment_plan=eref,specs=specs,recipe_sha256=B.digest(doc),rgba_sha256=V.digest(out),known_sha256=V.digest(known),
        display_unknown_pixels=int((~known).sum()),hidden_clean_underpaint_unknown_pixels=doc['environment']['hidden_clean_underpaint_unknown_pixels'],
        hidden_clean_underpaint_unknown_sha256=doc['environment']['hidden_clean_underpaint_unknown_sha256'],unresolved_native_layers=doc['unresolved_native_layers'],holds=doc['holds'])

def authorize(m,project,mode,declared):
    MA.active(mode);MA.require(m,project,mode,declared)

def select(m,root,project,selected,guards,mode,declared):
    authorize(m,project,mode,declared) # precedes PC.exact, which hashes bytes
    live,c,rec=CW.selected_tree(m,root,project,selected,guards)
    need(all(rec[i][1]['kind']=='code' for i in guards),'implementation guards only')
    by={k:[i for i in selected if rec[i][1]['kind']==k] for k in ('renderrequest',E.KIND,RASTER)}
    need(len(by['renderrequest'])==1 and len(selected)==sum(map(len,by.values())),'exact selected environment rank roles required')
    qid=by['renderrequest'][0]
    if mode==RASTER_MODE:need(len(by[E.KIND])==1 and not by[RASTER] and list(selected)==[qid,by[E.KIND][0]],'exact request and environment plan required')
    else:need(by[E.KIND] and by[RASTER] and list(selected)==[qid,*by[E.KIND],*by[RASTER]],'exact request, all environment plans then all ranks required')
    q,F=D.verified_request(live,c,rec,qid)
    return live,c,rec,q,F,by

def replay(live,c,rec,qid,eid,want,mode,declared):
    authorize(live,c.project,mode,declared)
    a=rec[eid][1];d=RPV.jd(rec,eid)
    need(a['kind']==E.KIND and a.get('draft') is True and d['request']==pin(rec[qid][1]),'foreign environment plan')
    v=live.verdict(eid,'environment-rank-layers',E.RULES)
    need(v is None or v['verdict']!='FAIL','independent environment source FAIL')
    d2,pixels,owners=E.derive(live,c.root,c.project,PC.selected(a),PC.guarded(a),a.get('shot'),a.get('frames'))
    need(PC.same(d,d2),'registered environment plan differs from current independent source')
    keys=[k for k,v in want.items() if (k[0],v['shot'],v['i'])==(d['rate'],d['shot'],d['i'])]
    need(len(keys)==1,'missing/ambiguous environment native frame')
    key=want[keys[0]]
    return frame_recipe(pin(rec[qid][1]),pin(a),key,d,pixels,owners),pixels,owners

def current(live,c,rec,selected,guards,mode,declared):
    authorize(live,c.project,mode,declared)
    now,_,again=CW.selected_tree(live,c.root,c.project,selected,guards)
    need(again==rec,'environment rank source changed')
    authorize(now,c.project,mode,declared)
    return now

def encode(live,project,declared,q,s,rgba):
    authorize(live,project,RASTER_MODE,declared)
    import cv2
    w,h=q['size'];need(rgba.shape==(h,w,4) and rgba.dtype==np.uint8 and V.digest(rgba)==s['rgba_sha256'],'environment rank buffer changed')
    bgra=rgba[:,:,[2,1,0,3]].copy();ok,b=cv2.imencode('.png',bgra,[cv2.IMWRITE_PNG_COMPRESSION,3]);need(ok,'environment rank encoding refused')
    raw=b.tobytes();need(len(raw)<=P.MAX_PNG,'environment rank PNG cap')
    got=RPV.decode_image(raw,q['size'],'raster');measure=BL.raster_pixels(raw,q)
    need(np.array_equal(got,bgra) and measure['decoded_bgra_sha256']==P.sha(bgra.tobytes()),'environment rank lossless readback differs')
    return raw,measure

def stage_raster(m,root,project,selected,guards,output,declared,*,approved_media=False):
    need(approved_media is True,'code-only: no environment rank raster')
    declaration(RASTER_MODE,declared);authorize(m,project,RASTER_MODE,declared)
    p=CW.attempt_folder(m,output);live,c,rec,q,F,by=select(m,root,project,selected,guards,RASTER_MODE,declared)
    qid,eid=by['renderrequest'][0],by[E.KIND][0];want=D.expected_frames(q,F)
    row,pixels,owners=replay(live,c,rec,qid,eid,want,RASTER_MODE,declared)
    matches=[s for s in row['specs'] if s['id']==declared['id']]
    need(len(matches)==1,'foreign expected environment rank id');s=matches[0]
    need(declared['shot']==s['shot'] and declared['draws']=={k:s[k] for k in ('rate','n','i','rank')},'wrong declared environment rank frame')
    live=current(live,c,rec,selected,guards,RASTER_MODE,declared)
    raw,measure=encode(live,project,declared,q,s,pixels[s['rank']])
    again,_,_=replay(live,c,rec,qid,eid,want,RASTER_MODE,declared);need(again==row,'environment rank replay changed before write')
    live=current(live,c,rec,selected,guards,RASTER_MODE,declared)
    f=W.atomic_stage(live,p,declared['path'],raw)
    try:
        current(live,c,rec,selected,guards,RASTER_MODE,declared)
        need(f.resolve()==f and f.is_file() and not f.is_symlink() and P.sha(f.read_bytes())==P.sha(raw),'staged environment rank bytes changed')
    except Exception:
        # No read after authority expires. A failed stage is never registered.
        raise
    return dict(format=RULES,mode=RASTER_MODE,output=dict(id=s['id'],kind=RASTER,path=declared['path'],sha256=P.sha(raw)),spec=s,measurement=measure,selected=[pin(rec[i][1]) for i in selected],guards=[pin(rec[i][1]) for i in guards],holds=row['holds'],must_register_draft=True,production_eligible=False,authority='PRIVATE_ENVIRONMENT_RANK_BYTES_ONLY')

def ledger_document(qref,want,rows):
    need(set(rows)==set(want),'missing/foreign environment rank native frame')
    rates={};used=set()
    for key in sorted(want,key=lambda k:(int(k[0]),k[1])):
        r=rows[key];need(all(r[k]==v for k,v in want[key].items()),'environment rank frame scope differs')
        need(r['passes'] and [p['rank'] for p in r['passes']]==list(range(len(r['passes']))),'missing/disordered environment rank pass')
        ids={p['raster']['id'] for p in r['passes']};need(len(ids)==len(r['passes']) and not ids&used,'duplicate environment rank artifact');used|=ids
        need(r['holds'] and PC.hx(r['hidden_clean_underpaint_unknown_sha256']),'missing source holds/unknown mask')
        rates.setdefault(key[0],[]).append(r)
    return dict(format=RULES,request=qref,rates=rates,production_eligible=False,authority='PRIVATE_ENVIRONMENT_RANK_LEDGER_ONLY')

def prepare_ledger(m,root,project,selected,guards,declared):
    declaration(LEDGER_MODE,declared)
    live,c,rec,q,F,by=select(m,root,project,selected,guards,LEDGER_MODE,declared)
    qid=by['renderrequest'][0];want=D.expected_frames(q,F);rows={};used=set();ranks=set(by[RASTER])
    for eid in by[E.KIND]:
        row,pixels,owners=replay(live,c,rec,qid,eid,want,LEDGER_MODE,declared)
        key=(row['rate'],row['n']);need(key not in rows,'duplicate environment rank frame')
        rr=[]
        for s,a in zip(row.pop('specs'),pixels):
            rid=s['id'];need(rid in ranks and rid not in used,'required environment rank absent/duplicated')
            validate_raster(rec[rid][1],s);authorize(live,project,LEDGER_MODE,declared)
            dec,measure=D.decoded_rank(rec,rid,q)
            need(np.array_equal(dec,a),'actual environment rank differs from independent replay')
            rr.append(dict(rank=s['rank'],raster=pin(rec[rid][1]),measurement_sha256=B.digest(measure)));used.add(rid)
        rows[key]=dict(row,passes=rr)
    need(used==ranks,'unused/foreign environment rank source')
    doc=ledger_document(pin(rec[qid][1]),want,rows);current(live,c,rec,selected,guards,LEDGER_MODE,declared)
    return live,c,rec,doc

def stage_ledger(m,root,project,selected,guards,output,declared,*,approved_media=False):
    need(approved_media is True,'code-only: environment rank ledger reads actual raster ancestry')
    authorize(m,project,LEDGER_MODE,declared);p=CW.attempt_folder(m,output)
    live,c,rec,doc=prepare_ledger(m,root,project,selected,guards,declared)
    raw=MW.canon(doc)+b'\n';current(live,c,rec,selected,guards,LEDGER_MODE,declared)
    f=W.atomic_stage(live,p,LEDGER_PATH,raw)
    try:
        current(live,c,rec,selected,guards,LEDGER_MODE,declared)
        need(f.resolve()==f and f.is_file() and not f.is_symlink() and P.sha(f.read_bytes())==P.sha(raw),'staged environment rank ledger changed')
    except Exception:
        raise
    return dict(format=RULES,mode=LEDGER_MODE,output=dict(id=declared['id'],kind=LEDGER,path=LEDGER_PATH,sha256=P.sha(raw)),selected=[pin(rec[i][1]) for i in selected],guards=[pin(rec[i][1]) for i in guards],must_register_draft=True,production_eligible=False,authority='PRIVATE_ENVIRONMENT_RANK_LEDGER_ONLY')

def registered(c,mode):
    """Find exact original stage declaration without accessing raster bytes."""
    hits=[o for s in c.project['stages'] if s.get('diagnostic') is True for o in s.get('makes',[]) if o['id']==c.id]
    need(len(hits)==1,'missing exact diagnostic environment rank declaration')
    declared=declaration(mode,hits[0]);authorize(c.m,c.project,mode,declared)
    m=G.Manifest(c.m.path,project=c.m.project,trust=c.m.trust);rec=G.closure(m,c.id,G.declared_paths(c));p,a=rec[c.id]
    need(a.get('draft') is True and a['kind']==declared['kind'] and p==Path(c.file).resolve() and all(c.m.d['artifacts'].get(i)==b for i,(_,b) in rec.items()),'stale or non-diagnostic environment rank artifact')
    return m,rec,a,declared

def finding(c,rule,verdict,msg):
    a=c.m.d['artifacts'][c.id]
    return dict(rule=rule,verdict=verdict,entity=c.id,unit='environment-frame',shot=a.get('shot') or 'all',frames=a.get('frames'),units=[c.id] if verdict=='PASS' else [],missing=[] if verdict=='PASS' else [c.id],observed=msg,expected='exact independently replayed environment-ranked diagnostic source; no production visual approval',evidence=dict(kind='measured' if verdict!='NEEDS REVIEW' else 'declared',source='registered environment rank source and DRC integer composite',artifact=c.id,version=a['version'],fingerprint=a['fp'],sha256=a['sha256'],checker='render/environment_rank_consumer.py',checker_version=RULES))

def raster_gate(c):
    try:
        m,full,a,d=registered(c,RASTER_MODE)
        live,ctx,rec,q,F,by=select(m,c.root,c.project,PC.selected(a),PC.guarded(a),RASTER_MODE,d)
        row,pixels,owners=replay(live,ctx,rec,by['renderrequest'][0],by[E.KIND][0],D.expected_frames(q,F),RASTER_MODE,d)
        matches=[s for s in row['specs'] if s['id']==c.id];need(len(matches)==1,'foreign environment rank output');s=matches[0];validate_raster(a,s)
        authorize(live,c.project,RASTER_MODE,d);got,_=D.decoded_rank(full,c.id,q)
        need(np.array_equal(got,pixels[s['rank']]),'environment rank decoded pixels differ')
        current(live,ctx,rec,PC.selected(a),PC.guarded(a),RASTER_MODE,d)
        need(G.closure(G.Manifest(m.path,project=m.project,trust=m.trust),c.id,G.declared_paths(c))==full,'environment rank artifact changed')
        return [finding(c,RASTER_RULE,'PASS','exact registered environment rank and actual decoded source replay'),finding(c,RASTER_HOLD,'NEEDS REVIEW','; '.join(row['holds'])[:500])]
    except (PC.Hold,MA.Refused) as e:return [finding(c,RASTER_HOLD,'NEEDS REVIEW',str(e))]
    except (Exception,SystemExit) as e:return [finding(c,RASTER_RULE,'FAIL',str(e)[:300])]

def gate(c):
    try:
        m,full,a,d=registered(c,LEDGER_MODE)
        need(a.get('frames') is None and a.get('shot') in (None,'all'),'environment rank ledger is whole native scope')
        live,ctx,rec,expected=prepare_ledger(m,c.root,c.project,PC.selected(a),PC.guarded(a),d)
        authorize(live,c.project,LEDGER_MODE,d);need(PC.same(expected,RPV.jd(full,c.id)),'environment rank ledger differs from independent complete replay')
        need(G.closure(G.Manifest(m.path,project=m.project,trust=m.trust),c.id,G.declared_paths(c))==full,'environment rank ledger changed')
        return [finding(c,RULE,'PASS','exact all-rate native environment rank source and actual decoded recomposition'),finding(c,HOLD,'NEEDS REVIEW','hidden clean underpaint, actor shadows/effects, source/receiver and actual backend approval remain unresolved')]
    except (PC.Hold,MA.Refused) as e:return [finding(c,HOLD,'NEEDS REVIEW',str(e))]
    except (Exception,SystemExit) as e:return [finding(c,RULE,'FAIL',str(e)[:300])]

REGISTRY=[
 dict(id=RULE,token='RULE',family='world',department='compositing',purpose='complete distinct environment rank raster ledger independent replay',applies_to=['environment','frame'],checker='render/environment_rank_consumer.py:gate',inputs=[LEDGER,RASTER,E.KIND,'renderrequest'],unit='environment-frame',tolerance='exact native source/tick, all frames, rank pixels and ownership',tolerance_source='registered environment rank layers and DRC integer core',severity='blocking',controls=['environment_rank_consumer:test_two_layouts'],faults=['environment_rank_consumer:test_ledger_scope']),
 dict(id=HOLD,token='HOLD',family='world',department='compositing',purpose='no unsupported source or renderer authority',applies_to=['environment','frame'],checker='render/environment_rank_consumer.py:gate',inputs=[LEDGER],unit='environment-frame',tolerance='unknown and explicit holds retained',tolerance_source='independent source and native layer obligations',severity='blocking',controls=['environment_rank_consumer:test_two_layouts'],faults=['environment_rank_consumer:test_hidden_evidence']),
 dict(id=RASTER_RULE,token='RASTER_RULE',family='world',department='compositing',purpose='distinct native environment rank raster source replay',applies_to=['environment','frame'],checker='render/environment_rank_consumer.py:raster_gate',inputs=[RASTER,E.KIND,'renderrequest'],unit='environment-frame',tolerance='exact RGBA, ownership, source and native frame',tolerance_source='independent environment rank source and DRC integer compositor',severity='blocking',controls=['environment_rank_consumer:test_two_layouts'],faults=['environment_rank_consumer:test_foreign_native_source']),
 dict(id=RASTER_HOLD,token='RASTER_HOLD',family='world',department='compositing',purpose='no actual raster read without independently authorized stage; candidate only',applies_to=['environment','frame'],checker='render/environment_rank_consumer.py:raster_gate',inputs=[RASTER],unit='environment-frame',tolerance='exact future owner scope; source holds retained',tolerance_source='signed media run and source obligations',severity='blocking',controls=['environment_rank_consumer:test_two_layouts'],faults=['environment_rank_consumer:test_no_media_without_scope'])]
