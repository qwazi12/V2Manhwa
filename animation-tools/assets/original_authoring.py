"""Explicit owner-authored original text design intent, not canon artwork.
No guessed scale/palette or provider authority. Every creative choice is
versioned, independently scope-checked and separately signed by owner.
"""
import math,sys,re
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT),str(ROOT/'studio')]
from motion import worker as W
from finish import production_cels as PC
FORMAT='original-design-intent-1';KIND='original-design-intent';RULES='original-design-intent-3';OWNER_GATE='original-design-authority';OWNER_RULE='owner-original-design-intent-1'
SCENE_FORMAT='original-scene-design-intent-1';SCENE_SOURCE='typed-scene-asset-source-authority';SCENE_WORK='typed-scene-design-work-orders'
ORIGINAL_KINDS=('original-story-source-record',SCENE_SOURCE)
class Refused(ValueError):pass
def need(ok,msg):
    if not ok:raise Refused(msg)
def entity(source_sha,plan_id):return 'original:'+source_sha[:32]+':'+plan_id
def validate(d,plan,source,record):
    need(type(d) is dict and set(d)=={'format','source','plan','source_record','subjects'} and d['format']==FORMAT and d['source']==source and d['source_record']==record,'foreign original authoring source intent')
    expected={x['id']:kind for kind,k in [('character','characters'),('prop','props'),('location','places')] for x in plan[k]}
    need(type(d['subjects']) is list,'original design subject roster required');by={}
    for x in d['subjects']:
        need(type(x) is dict and set(x)=={'plan_subject','canonical_entity','kind','style','metric','palette','state','costume','hair'} and x['plan_subject'] in expected and x['kind']==expected[x['plan_subject']] and x['canonical_entity']==entity(source['sha256'],x['plan_subject']) and x['plan_subject'] not in by,'unknown/duplicate original creative subject')
        need(type(x['style']) is str and len(x['style'].strip())>=8 and type(x['palette']) is dict and x['palette'] and all(type(k) is str and k and type(v) is list and len(v)==3 and all(type(n) is int and 0<=n<=255 for n in v) for k,v in x['palette'].items()),'explicit authored style and palette required')
        metric=x['metric'];k=x['kind'];fields={'height_m'} if k=='character' else {'width_m','height_m','depth_m'}
        need(type(metric) is dict and set(metric)==fields and all(type(v) in (int,float) and math.isfinite(v) and v>0 for v in metric.values()),'explicit positive authored metric dimensions required')
        if k=='character':need(type(x['state']) is str and re.fullmatch(r'[A-Za-z0-9][A-Za-z0-9._-]{0,63}',x['state']) and type(x['costume']) is str and x['costume'].strip() and type(x['hair']) is dict and set(x['hair'])=={'status','description'} and x['hair']['status'] in ('present','absent') and type(x['hair']['description']) is str and x['hair']['description'].strip(),'explicit original character state/costume/hair required')
        else:need(x['state'] is None and x['costume'] is None and x['hair'] is None,'non-character design cannot claim costume')
        by[x['plan_subject']]=x
    need(set(by)==set(expected),'missing original creative design subject')
    return by
def scene_validate(d,work,source,record,workpin):
    need(type(d) is dict and set(d)=={'format','source','source_record','work_order','choices','subjects'} and d['format']==SCENE_FORMAT and d['source']==source and d['source_record']==record and d['work_order']==workpin,'foreign exact source-first creative intent')
    need(work['format']==SCENE_WORK+'-1' and work['source']=={('fp' if k=='fingerprint' else k):v for k,v in source.items()} and work['source_authority']=={('fp' if k=='fingerprint' else k):v for k,v in record.items()} and work['source_artwork'] is False and work['art_approved'] is False and work['metric_calibrated'] is False and work['provider_authorized'] is False,'foreign source-only work or invented source/metric authority')
    subjects=[j['subject'] for j in work['jobs']];need(len(subjects)==len({j['source_entity'] for j in subjects}),'duplicate source-first subject')
    roster={k:[dict(id=j['source_entity']) for j in subjects if j['kind']==v] for k,v in [('characters','character'),('props','prop'),('places','location')]}
    # Shared exact field validation uses only the source identity roster; this
    # is not a plan, does not assert any metric layout, and emits no fake plan.
    old=dict(format=FORMAT,source=source,source_record=record,plan=None,subjects=d['subjects']);by=validate(old,roster,source,record)
    need(all(by[j['source_entity']]['canonical_entity']==j['canonical_entity'] for j in subjects),'source-first canonical identity differs from actual source read')
    return by

def original_context(m,c,rec,si,ai):
    from assets import design_jobs as DJ,design_adoption as DA
    q=W.exact_json(rec[si][0].read_bytes(),'current original source rights');owner=W.exact_json(rec[ai][0].read_bytes(),'current owner design intent');pi=q['source']['id']
    need(rec[si][1]['kind'] in ORIGINAL_KINDS and rec[ai][1]['kind']==KIND and q['source_artwork'] is False and owner['source']==DJ.pin(m,pi)[0] and owner['source_record']==DJ.pin(m,si)[0] and authorized(m,ai) and DA.approved_live(m,si,'source-context'),'current exact original source/owner intent unavailable')
    if rec[si][1]['kind']==SCENE_SOURCE:
        need(owner['format']==SCENE_FORMAT and q['source']==PC.pin(rec[pi][1]),'foreign source-first intent/source binding')
    else:need(owner['format']==FORMAT and owner['source']==q['source'] and owner['plan']==q['plan'],'foreign single-plan original intent')
    return pi,dict(source_record=DJ.pin(m,si)[0],source=owner['source'],intent=DJ.pin(m,ai)[0],subjects=owner['subjects'])

def gate(c):
    from assets import design_jobs as DJ
    from manifest import Manifest
    a=c.m.d['artifacts'][c.id]
    def row(v,why):return [dict(rule='ODI-01',verdict=v,entity=c.id,shot='all',unit='item',units=[c.id] if v=='PASS' else [],missing_units=[] if v=='PASS' else [c.id],observed=why,expected='exact owner-authored creative scope for every original story subject; not source artwork',evidence=dict(kind='measured',source='current registered original story and explicitly authored intent',checker='assets/original_authoring.py',checker_version=RULES,artifact=c.id,sha256=a['sha256'],version=a['version'],fingerprint=a['fp']))]
    try:
        m=Manifest(c.m.path,project=c.m.project,trust=c.m.trust);rec=PC.exact(m,c,c.id);d=W.exact_json(c.file.read_bytes(),'original design intent')
        r=d['source_record']['id'];s=d['source']['id'];need(rec[c.id][1]['kind']==KIND and not rec[c.id][1]['draft'],'wrong source intent kind')
        ids={x['id'] for x in rec[c.id][1]['parents'] if rec[x['id']][1]['kind']!='code'}
        need(DJ.pin(m,r)[0]==d['source_record'] and DJ.pin(m,s)[0]==d['source'],'wrong selected original design source pins')
        osr=W.exact_json(rec[r][0].read_bytes(),'original source authority')
        if d['format']==SCENE_FORMAT:
            wi=d['work_order']['id'];ch=d['choices']['id'];need(ids=={r,s,wi,ch} and rec[r][1]['kind']==SCENE_SOURCE and rec[wi][1]['kind']==SCENE_WORK and DJ.pin(m,wi)[0]==d['work_order'] and osr['source']==PC.pin(rec[s][1]) and osr['source_event']==m.d['source']['event'] and DJ.live(m,r,'source-context') and DJ.live(m,wi,'source-design-work'),'current exact multi-scene source work authority absent')
            work=W.exact_json(rec[wi][0].read_bytes(),'current source design work');need(work['source_authority']==PC.pin(rec[r][1]) and work['source']==PC.pin(rec[s][1]) and work['source_event']==m.d['source']['event'],'foreign current source-first work ancestry');from assets import scene_design_intent_worker as SI
            o=SI.declaration(c.id);st=SI.declared_scope(c.project,o,rec,PC.selected(rec[c.id][1]),PC.guarded(rec[c.id][1]));rel=Path(rec[c.id][1]['path']);want=Path(o['path']);scoped=rel.parts==want.parts or (len(rel.parts)==len(want.parts)+3 and rel.parts[:2]==('.store',st['id']) and rel.parts[3:]==want.parts);need(not rel.is_absolute() and '..' not in rel.parts and scoped and rec[c.id][0]==m.root.resolve()/rel and rec[c.id][0]==Path(c.file).resolve(),'wrong exact source-first owner choices output path');need(d==SI.derive(m,c,rec,[r,s,wi,ch],PC.guarded(rec[c.id][1])),'exact current source-first owner choices derivation differs')
        else:
            from assets import original_design_intent_worker as OI
            p=d['plan']['id']
            need(len(ids)==4 and {r,s,p}<ids and DJ.pin(m,p)[0]==d['plan'] and OI.verify(c,m,rec,d),
                 'wrong native plan, creative choices, source or producer for original authoring')
            need(rec[r][1]['kind']=='original-story-source-record' and osr['source']==d['source'] and osr['plan']==d['plan'] and osr['source_artwork'] is False and DJ.live(m,r,'source-context'),'current original text rights absent')
            validate(d,W.exact_json(rec[p][0].read_bytes(),'native plan'),d['source'],d['source_record'])
        return row('PASS','exact explicit owner creative authoring metadata; owner signature still required')
    except (Exception,SystemExit):return row('FAIL','original design intent source/scope incomplete')
def authorized(m,i):
    from assets import design_jobs as DJ
    from assets.design_review_identity import source_owner
    try:return DJ.live(m,i,'original-intent-data') and bool(source_owner(m,m.d['artifacts'][i],OWNER_GATE,OWNER_RULE))
    except Exception:return False
REGISTRY=[dict(id='ODI-01',family='original-design-intent',purpose='exact owner-authored original creative design scope without fabricated source art',applies_to=['studio'],inputs=['original-story-source-record',FORMAT],unit='item',tolerance='exact role and explicit authored values',tolerance_source='original text rights and independent owner-authoring intent',department='assets',severity='blocking',checker='assets/original_authoring.py:gate',controls=['f_original_design:test_explicit_authoring'],faults=['f_original_design:test_missing_metric_or_subject','f_scene_design_adoption:test_two_source_only_design_authoring_and_exact_candidate_work','scene_design_intent_live:test_two_registered_source_first_designs_owner_gate'])]
