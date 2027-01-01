"""Independent optical source observations; metadata only, no image access.

External signed intent has structure but never self-certifies measurement.
No optical observer/metric receiver capability currently enrolled. The
current stage can retain a held work proof; independent real evidence is
mandatory before the future optical raster consumer.
"""
import sys,re
from pathlib import Path
from types import MappingProxyType
ROOT=Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT),str(ROOT/'studio')]
import signer as SG,observer as OB
from finish import production_cels as PC,production_cel_worker as CW
from render import native_optical_consumer as C,native_optical_recipe as R,raster_provenance as RPV
from world import background_plan as B,background_gate as G
from studio import media_authority as MA
RULES='native-optical-proof-1';INTENT='native-optical-observation-intent'
STYLE=C.STYLE_PROOF;RECEIVER=C.RECEIVER_PROOF
MODES=(STYLE,RECEIVER)
STYLE_RULE='NOP-STYLE-01';RECEIVER_RULE='NOP-RECEIVER-01';INTENT_RULE='NOP-INTENT-01'
# Independent shipped capability enrollment is deliberately absent. An
# ordinary RGB observer alone cannot supply calibrated metric depth or
# unseen receiver reconstruction. No caller/test fixture override.
CAPABILITIES=MappingProxyType({})
need=PC.need

def ref(x):
    return isinstance(x,dict) and set(x)=={'id','kind','version','fp','sha256'} and isinstance(x['id'],str) and x['id'] and type(x['version']) is int and x['version']>0 and PC.hx(x['fp']) and PC.hx(x['sha256'])

def intent_shape(d):
    PC.keys(d,'format mode recipe observations owner reviewer authority','optical external observation intent')
    need(d['format']==INTENT+'-1' and d['mode'] in MODES and ref(d['recipe']) and d['recipe']['kind']==R.KIND and d['authority']=='EXTERNAL_OPTICAL_SOURCE_OBSERVATION_CANDIDATE','foreign optical external intent')
    need(isinstance(d['observations'],list) and len(d['observations'])<=200000,'invalid observation roster')
    seen=set()
    for r in d['observations']:
        PC.keys(r,'unit picture expected_sha256 measured capability observer status','independent optical observation')
        need(isinstance(r['unit'],str) and r['unit'] and r['unit'] not in seen and ref(r['picture']) and r['picture']['kind'] in ('panel','plate','production-cel','bloodshot-raster','environment-prop-rgba','depth-ranked-raster','environment-depth-ranked-raster') and PC.hx(r['expected_sha256']) and isinstance(r['capability'],str) and r['capability'] and r['status'] in ('OBSERVED_MATCH','UNKNOWN','MISMATCH'),'invalid or duplicate observed unit/picture')
        seen.add(r['unit'])
    for role in ('owner','reviewer'):
        s=d[role];PC.wait(s is not None,'independent external '+role+' signature missing')
        need(isinstance(s,dict) and set(s)==set(SG.FORM)|{'sig'},'invalid external signature structure')
    return d

def facts(project,d,a,role):
    return SG.facts(action='review-independent-optical-source',project=project,artifact=a['id'],version=a['version'],fingerprint=a['fp'],sha256=a['sha256'],gate=d['mode']+'-'+role,rule=STYLE_RULE if d['mode']==STYLE else RECEIVER_RULE,rule_version=RULES,entity=a['id'],unit='optical-source-observation',units=[r['unit'] for r in d['observations']],decision='PASS',evidence=B.digest({k:v for k,v in d.items() if k not in ('owner','reviewer')}))

def signatures(m,d,a):
    ids=[]
    for role in ('owner','reviewer'):
        s=d[role];want=facts(m.project,d,a,role)
        need(all(s.get(k)==v for k,v in want.items() if k not in ('signer','key_id','event','time')) and not SG.counts({k:s[k] for k in SG.FORM},s['sig'],m.trust,role,m.ledger()),'untrusted/stale external optical '+role+' review')
        ids.append(s['key_id'])
    need(ids[0]!=ids[1],'independent owner and reviewer required')

def obligations(mode,recipe,gd,style,ed,package,actors,source_pins,receiver_picture=None):
    """Exact numeric observation work list. Expected fields are not measured
    facts. Source images are independently registered prior art, not renderer
    candidate output or arbitrary selected caller paths."""
    need(mode in MODES and recipe['geometry_sha256']==B.digest(gd) ,'foreign geometry metadata')
    units=[];holds=[]
    def add(unit,picture,cap,expected):
        known=picture is not None and picture in source_pins and picture['kind'] in ('panel','plate','production-cel','bloodshot-raster','environment-prop-rgba','depth-ranked-raster','environment-depth-ranked-raster')
        units.append(dict(unit=unit,picture=picture if known else None,capability=cap,expected=expected,expected_sha256=B.digest(expected)))
        if not known:holds.append(unit+': actual independently registered source picture missing')
    if mode==STYLE:
        for row in style['styles']:
            add('style:'+row['target'],row['visual_source'],'source-optical-style-and-material',dict(style=row,style_sha256=B.digest(row),material_source=row['material_source'],authority='AUTHOR_CREATED_OPTICAL_DESIGN_ONLY'))
        if not units:holds.append('no independently supplied source style observations')
        for r in recipe['rows']:
            if r['status'].startswith('HOLD_'):holds.append(r['id']+': unresolved finite source geometry or style')
    else:
        # Each actual source plate/prop requires independent coverage/material/
        # alpha/depth provenance at its own captured source view, and the
        # native target reconstruction must stand independently.
        for z in package['observations']:
            add('receiver-source:'+z['asset']['id'],z['asset'],'source-receiver-coverage-material',dict(surface_ids=z['surface_ids'],source_rate=z['rate'],source_shot=z['shot'],source_i=z['i'],source_runs_sha256=B.digest(z['runs']),rgba_sha256=z['rgba_sha256'],material_refs=z['material_refs'],source_refs=z['source_refs'],scope=z['scope']))
        for sid,x in sorted(actors.items()):
            add('actor-occlusion:'+sid,x['raster'],'metric-actor-coverage-depth-occlusion',dict(layer=sid,raster=x['raster'],coverage=x['coverage'],depth=x['depth'],source_recipe=x['recipe'],native_layer=ed['environment']['layers'].get(sid)))
        if actors or recipe['actor_coverage_unknown']:holds.append('native actor expected support and metric optical depth not independently enrolled; whole frame remains held')
        # Native receiver target projection and unseen underpaint cannot be
        # certified from a single source picture. Require independent complete
        # receiver observation, currently no corresponding actual picture.
        # A sole registered complete DRC rank can be observed independently
        # against the expected full base digest. Multi-rank composition needs
        # a separately registered full receiver witness (not yet built).
        add('receiver-target-complete',receiver_picture,'metric-native-receiver-reconstruction',dict(scope=recipe['source']['scope'],receiver_commitment_sha256=recipe['receiver_commitment_sha256'],base_rgba_sha256=ed['environment']['depth_rank_candidate']['rgba_sha256'],hidden_unknown_sha256=recipe['hidden_clean_underpaint_unknown_sha256'],hidden_unknown_pixels=recipe['hidden_clean_underpaint_unknown_pixels'],actor_layers=sorted(actors)))
        if not actors:add('native-actor-absence',receiver_picture,'independent-native-actor-presence',dict(scope=recipe['source']['scope'],required_actor_parts=[],request=recipe['request']))
        if recipe['hidden_clean_underpaint_unknown_pixels']:holds.append('hidden receiver reconstruction missing; new clean source and environment rank required, no signed waiver')
        if recipe['effect_overlap_unknown_pixels']:holds.append('inter-effect metric ordering unresolved')
    need(len({r['unit'] for r in units})==len(units),'duplicate source observation obligation')
    return units,holds

def assess(d,units,clock,recipe_ref,available_sources):
    """Compare external numeric observations with exact expectations and
    independent current observer receipts. Missing capability always HOLD.
    Tests cannot enroll an optical capability via a caller dictionary."""
    want={r['unit']:r for r in units};seen=set();holds=[]
    for z in d['observations']:
        id=z['unit'];need(id in want and id not in seen,'foreign/duplicate optical observation unit');seen.add(id);w=want[id]
        need(w['picture'] is not None and z['picture']==w['picture'] and z['picture'] in available_sources and z['expected_sha256']==w['expected_sha256'] and z['capability']==w['capability'],'foreign optical source picture/material/native scope')
        if z['status']=='MISMATCH':raise PC.Invalid('external optical observation reports mismatch '+id)
        if z['status']=='UNKNOWN':holds.append(id+': external observation unresolved');continue
        need(PC.same(z['measured'],w['expected']),'external measured content differs from expected '+id)
        entry=CAPABILITIES.get(z['capability'])
        if entry is None:
            holds.append(id+': independently calibrated optical observation capability not enrolled');continue
        # An enrolled observer must bind exact current source picture, scope
        # and independently produced numeric outputs. No raw model label.
        record=z['observer'];need(isinstance(record,dict) and record.get('receipt',{}).get('observer')==entry,'wrong independent optical observer identity')
        need(record.get('parts')==[dict(id=id,measurement=z['measured'])],'numeric measurement not the independent raw observer output')
        ok,why=OB.trusted(record,z['picture']['sha256'],clock,dict(recipe=recipe_ref,expected=w['expected_sha256'],picture=z['picture']),[id])
        if not ok:holds.append(id+': '+why)
    holds.extend(id+': independent external observation missing' for id in sorted(set(want)-seen))
    return holds

def declaration(mode,o):
    need(mode in MODES and isinstance(o,dict) and set(o)=={'id','kind','path','shot','frames','fps'} and o['kind']==mode and isinstance(o['id'],str) and re.fullmatch('[A-Za-z0-9][A-Za-z0-9._-]{0,63}',o['id']) and type(o['fps']) is int and o['fps'] in (24,48,60) and isinstance(o['frames'],list) and len(o['frames'])==2 and type(o['frames'][0]) is int and o['frames'][0]>=0 and o['frames'][0]==o['frames'][1] and isinstance(o['shot'],str) and o['shot'] and o['shot']!='all','exact scoped optical proof metadata declaration required')
    need(o['path']==f"{mode}/{o['id']}-{o['fps']}-{o['frames'][0]}.json",'wrong optical proof path');return o

def auth(m,project,mode,o):
    MA.active(mode);MA.require(m,project,mode,o);declaration(mode,o)

def derive(m,root,project,selected,guards,mode,o):
    """Future owner-authorized immutable source read. It reads only existing
    metadata documents; no decoder/image/renderer access in this module."""
    auth(m,project,mode,o)
    hits=[s for s in project['stages'] if s.get('makes')==[o] and s.get('run')==['{py}','render/native_optical_proof.py',mode] and s.get('diagnostic') is True]
    need(len(hits)==1 and hits[0]['inputs']==list(selected),'owner proof source scope differs')
    live,c,rec=CW.selected_tree(m,root,project,selected,guards)
    need(all(rec[i][1]['kind']=='code' for i in guards) and len(selected)>=2 and [rec[i][1]['kind'] for i in selected[:2]]==[R.KIND,INTENT],'exact optical recipe, external intent, observed source refs required')
    ri,ii=selected[:2];ra=rec[ri][1];ia=rec[ii][1];need(ra.get('draft') is True and not ia.get('draft'),'wrong draft recipe/external intent')
    r=RPV.jd(rec,ri);d=intent_shape(RPV.jd(rec,ii));need(d['mode']==mode and d['recipe']==PC.pin(ra),'external intent from different recipe')
    src=selected[2:];need(src==sorted(src) and set(src)<=set(live._upstream(ri)) and {x['picture']['id'] for x in d['observations']}==set(src),'foreign/later/unused independent source picture')
    pictures=[PC.pin(rec[x][1]) for x in src];need(all(x['picture'] in pictures for x in d['observations']),'stale independent source picture version')
    signatures(live,d,ra)
    gi,ni,ei=(r[x]['id'] for x in ('geometry','receiver','environment_rank'));need(PC.selected(ra)==[r['request']['id'],gi,ni,ei] and all(r[x]==PC.pin(rec[j][1]) for x,j in [('geometry',gi),('receiver',ni),('environment_rank',ei)]),'stale recipe source ancestry')
    gd=RPV.jd(rec,gi);need((gd['rate'],gd['shot'],gd['i'])==(str(o['fps']),o['shot'],o['frames'][0]),'foreign optical proof native clock')
    st=gd['style']['id'];need(gd['style']==PC.pin(rec[st][1]),'stale style ref');style=RPV.jd(rec,st)
    ed=RPV.jd(rec,ei);pic=r['source']['package'];need(pic==PC.pin(rec[pic['id']][1]),'stale source package');pkg=RPV.jd(rec,pic['id'])
    actors=r['source']['actor_sources'];allowed=[PC.pin(rec[x][1]) for x in live._upstream(ri) if x in rec]
    receiver_picture=None
    did=ed['drc']['id'];need(ed['drc']==PC.pin(rec[did][1]),'stale receiver rank ledger');ledger=RPV.jd(rec,did)
    rank_rows=[x for x in ledger['rates'][gd['rate']] if x['i']==gd['i'] and x['shot']==gd['shot']]
    need(len(rank_rows)==1 and rank_rows[0]['observation']==r['receiver'],'foreign source rank tick')
    passes=rank_rows[0]['passes'];
    if len(passes)==1 and passes[0]['rank']==0 and len(ed['environment']['depth_rank_candidate']['passes'])==1:
        p=passes[0]['raster'];need(p==PC.pin(rec[p['id']][1]) and p['kind']=='depth-ranked-raster','stale sole receiver rank picture');receiver_picture=p
    units,holds=obligations(mode,r,gd,style,ed,pkg,actors,allowed,receiver_picture);clock=dict(shot=gd['shot'],frame=gd['frame'],i=gd['i'],fps=int(gd['rate']))
    holds+=assess(d,units,clock,PC.pin(ra),pictures)
    from studio import gateset as GS
    witness=GS.witness_rows(live,ri,ra['version'],ra['fp'],'native-optical-recipe',R.RULES)
    if not witness or not any(x['rule']==R.RULE and x['verdict']=='PASS' for x in witness):holds.append('current independent numerical optical recipe replay witness absent')
    # Current registered recipe is itself held; never promote it. Future
    # independent external capability would establish only source proof.
    claim=(dict(format=STYLE+'-1',recipe=PC.pin(ra),geometry=r['geometry'],style=gd['style'],source_recipe_sha256=B.digest(r),blend_mode='STRAIGHT_SRGB8_CEL_OVER_ONLY',authority='INDEPENDENT_OPTICAL_SOURCE_STYLE_APPROVAL') if mode==STYLE else dict(format=RECEIVER+'-1',recipe=PC.pin(ra),receiver=r['receiver'],environment_rank=r['environment_rank'],source_sha256=B.digest(r['source']),receiver_commitment_sha256=r['receiver_commitment_sha256'],hidden_clean_underpaint_unknown_sha256=r['hidden_clean_underpaint_unknown_sha256'],actor_coverage_unknown=False,base_rgba_sha256=ed['environment']['depth_rank_candidate']['rgba_sha256'],authority='INDEPENDENT_RECEIVER_AND_ACTOR_DEPTH_APPROVAL'))
    auth(live,project,mode,o);_,_,now=CW.selected_tree(live,root,project,selected,guards);need(now==rec,'optical proof source changed')
    return dict(format=RULES,mode=mode,recipe=PC.pin(ra),intent=PC.pin(ia),source_pictures=pictures,scope=clock,obligations=units,holds=holds,claim=None if holds else claim,status='HELD' if holds else 'INDEPENDENT_SOURCE_PROOF_ONLY',production_eligible=False,authority='PRIVATE_INDEPENDENT_SOURCE_PROOF_OR_HOLD')

def stage(m,root,project,selected,guards,output,declared,*,mode,approved_media=False):
    from motion import worker as MW
    from render import native_raster_worker as W,proof_on_record as P
    need(approved_media is True,'code-only: optical proof source ancestry access disabled')
    auth(m,project,mode,declared);folder=CW.attempt_folder(m,output);d=derive(m,root,project,selected,guards,mode,declared)
    raw=MW.canon(d)+b'\n';auth(m,project,mode,declared);f=W.atomic_stage(m,folder,declared['path'],raw)
    again=derive(m,root,project,selected,guards,mode,declared);auth(m,project,mode,declared)
    need(PC.same(d,again) and f.resolve()==f and f.is_file() and not f.is_symlink() and P.sha(f.read_bytes())==P.sha(raw),'optical evidence metadata changed')
    return dict(format=RULES,mode=mode,output=dict(id=declared['id'],kind=mode,path=declared['path'],sha256=P.sha(raw)),scope=dict(rate=str(declared['fps']),shot=declared['shot'],frames=declared['frames']),selected=[PC.pin(m.d['artifacts'][i]) for i in selected],guards=[PC.pin(m.d['artifacts'][i]) for i in guards],must_register_draft=True,production_eligible=False,authority='PRIVATE_INDEPENDENT_OPTICAL_PROOF_METADATA_ONLY',status=d['status'])

def finding(c,rule,v,msg):
    a=c.m.d['artifacts'][c.id]
    return dict(rule=rule,verdict=v,entity=c.id,unit='environment-frame',shot=a.get('shot') or 'all',frames=a.get('frames'),units=[c.id] if v=='PASS' else [],missing=[] if v=='PASS' else [c.id],observed=msg,expected='exact independent source observation and calibrated receiver/actor proof; no final optical visual approval',evidence=dict(kind='measured' if v!='NEEDS REVIEW' else 'declared',source='external source observation, independently signed current recipe and enrolled observer',artifact=c.id,version=a['version'],fingerprint=a['fp'],sha256=a['sha256'],checker='render/native_optical_proof.py',checker_version=RULES))

def intent_gate(c):
    try:
        m=G.Manifest(c.m.path,project=c.m.project,trust=c.m.trust);rec=G.closure(m,c.id,G.declared_paths(c));p,a=rec[c.id]
        need(a['kind']==INTENT and p==Path(c.file).resolve(),'wrong optical external intent')
        intent_shape(RPV.jd(rec,c.id));return [finding(c,INTENT_RULE,'PASS','external typed signature and source pin structure only')]
    except PC.Hold as e:return [finding(c,INTENT_RULE,'NEEDS REVIEW',str(e))]
    except (Exception,SystemExit) as e:return [finding(c,INTENT_RULE,'FAIL',str(e)[:300])]

def gate_for(c,mode,rule):
    try:
        MA.active(mode);hits=[o for s in c.project['stages'] if s.get('diagnostic') is True for o in s.get('makes',[]) if o['id']==c.id];need(len(hits)==1,'missing original optical proof stage');o=hits[0];auth(c.m,c.project,mode,o)
        m=G.Manifest(c.m.path,project=c.m.project,trust=c.m.trust);rec=G.closure(m,c.id,G.declared_paths(c));p,a=rec[c.id]
        need(a['kind']==mode and a.get('draft') is True and p==Path(c.file).resolve() and a.get('shot')==o['shot'] and a.get('frames')==o['frames'] and all(c.m.d['artifacts'].get(i)==v for i,(_,v) in rec.items()),'wrong/stale scoped source proof')
        d=derive(m,c.root,c.project,PC.selected(a),PC.guarded(a),mode,o);auth(m,c.project,mode,o)
        need(PC.same(d,RPV.jd(rec,c.id)) and G.closure(G.Manifest(m.path,project=m.project,trust=m.trust),c.id,G.declared_paths(c))==rec,'optical proof differs from independent source replay')
        if d['status']=='HELD':return [finding(c,rule,'NEEDS REVIEW','; '.join(d['holds'])[:500])]
        need(d['claim'] is not None and not d['holds'],'source proof falsely lacks required evidence')
        return [finding(c,rule,'PASS','independent current source proof only; future optical raster still draft')]
    except (PC.Hold,MA.Refused) as e:return [finding(c,rule,'NEEDS REVIEW',str(e))]
    except (Exception,SystemExit) as e:return [finding(c,rule,'FAIL',str(e)[:300])]

def style_gate(c):return gate_for(c,STYLE,STYLE_RULE)
def receiver_gate(c):return gate_for(c,RECEIVER,RECEIVER_RULE)
REGISTRY=[
 dict(id=INTENT_RULE,token='INTENT_RULE',family='world',department='effects',purpose='external optical observation source and signature structure only',applies_to=['environment','material'],checker='render/native_optical_proof.py:intent_gate',inputs=[INTENT],unit='environment-frame',tolerance='exact typed structured claims; no signature/actual observation credit',tolerance_source='external optical evidence format',severity='blocking',controls=['native_optical_proof:test_signature_content'],faults=['native_optical_proof:test_wrong_source_or_measurement']),
 dict(id=STYLE_RULE,token='STYLE_RULE',family='world',department='effects',purpose='independent source optical style/material evidence; missing observer held',applies_to=['environment','material'],checker='render/native_optical_proof.py:style_gate',inputs=[STYLE,INTENT,R.KIND],unit='environment-frame',tolerance='exact source style observation, actual enrolled outcome and independent signatures',tolerance_source='source-bound external calibrated observation',severity='blocking',controls=['native_optical_proof:test_style_units'],faults=['native_optical_proof:test_wrong_source_or_measurement','native_optical_proof:test_registered_scope_hold']),
 dict(id=RECEIVER_RULE,token='RECEIVER_RULE',family='world',department='effects',purpose='independent complete receiver reconstruction and metric actor occlusion evidence',applies_to=['environment','frame','character'],checker='render/native_optical_proof.py:receiver_gate',inputs=[RECEIVER,INTENT,R.KIND],unit='environment-frame',tolerance='exact source art, metric whole receiver and actor coverage; no hidden underpaint waiver',tolerance_source='source-bound independent optical receiver observation',severity='blocking',controls=['native_optical_proof:test_receiver_obligations'],faults=['native_optical_proof:test_wrong_source_or_measurement','native_optical_proof:test_registered_scope_hold'])]
