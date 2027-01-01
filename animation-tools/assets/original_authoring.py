"""Explicit owner-authored original text design intent, not canon artwork.
No guessed scale/palette or provider authority. Every creative choice is
versioned, independently scope-checked and separately signed by owner.
"""
import math,sys,re
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT),str(ROOT/'studio')]
from motion import worker as W
from finish import production_cels as PC
FORMAT='original-design-intent-1';KIND='original-design-intent';RULES='original-design-intent-1';OWNER_GATE='original-design-authority';OWNER_RULE='owner-original-design-intent-1'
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
def gate(c):
    from assets import design_jobs as DJ
    from manifest import Manifest
    a=c.m.d['artifacts'][c.id]
    def row(v,why):return [dict(rule='ODI-01',verdict=v,entity=c.id,shot='all',unit='item',units=[c.id] if v=='PASS' else [],missing_units=[] if v=='PASS' else [c.id],observed=why,expected='exact owner-authored creative scope for every original story subject; not source artwork',evidence=dict(kind='measured',source='current registered original story and explicitly authored intent',checker='assets/original_authoring.py',checker_version=RULES,artifact=c.id,sha256=a['sha256'],version=a['version'],fingerprint=a['fp']))]
    try:
        m=Manifest(c.m.path,project=c.m.project,trust=c.m.trust);rec=PC.exact(m,c,c.id);d=W.exact_json(c.file.read_bytes(),'original design intent')
        r=d['source_record']['id'];s=d['source']['id'];p=d['plan']['id'];need(rec[c.id][1]['kind']==KIND and not rec[c.id][1]['draft'],'wrong source intent kind')
        need({x['id'] for x in rec[c.id][1]['parents'] if rec[x['id']][1]['kind']!='code'}=={r,s,p} and DJ.pin(m,r)[0]==d['source_record'] and DJ.pin(m,s)[0]==d['source'] and DJ.pin(m,p)[0]==d['plan'],'wrong selected original design source pins')
        osr=W.exact_json(rec[r][0].read_bytes(),'original source authority')
        need(rec[r][1]['kind']=='original-story-source-record' and osr['source']==d['source'] and osr['plan']==d['plan'] and osr['source_artwork'] is False and DJ.live(m,r,'source-context'),'current original text rights absent')
        validate(d,W.exact_json(rec[p][0].read_bytes(),'native plan'),d['source'],d['source_record'])
        return row('PASS','exact explicit owner creative authoring metadata; owner signature still required')
    except (Exception,SystemExit):return row('FAIL','original design intent source/scope incomplete')
def authorized(m,i):
    from assets import design_jobs as DJ
    from studio.art_terminal_verifier import signed
    try:return DJ.live(m,i,'original-intent-data') and bool(signed(m,m.d['artifacts'][i],OWNER_GATE,OWNER_RULE,'owner'))
    except Exception:return False
REGISTRY=[dict(id='ODI-01',family='original-design-intent',purpose='exact owner-authored original creative design scope without fabricated source art',applies_to=['studio'],inputs=['original-story-source-record',FORMAT],unit='item',tolerance='exact role and explicit authored values',tolerance_source='original text rights and independent owner-authoring intent',department='assets',severity='blocking',checker='assets/original_authoring.py:gate',controls=['f_original_design:test_explicit_authoring'],faults=['f_original_design:test_missing_metric_or_subject'])]
