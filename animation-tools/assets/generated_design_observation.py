"""Current generated C2/C3 candidate measurement intake.

An independently supplied data root annotates actual returned candidate bytes,
never renderer labels or a model-produced approval. Exact current signed
private read scope precedes any lookup, hash or decode. Output is the existing
reviewable observation, not an owner or reviewer verdict. No provider or
observer execution is available here.
"""
from pathlib import Path
from assets import design_adoption as DA,component_catalog as CC,design_dispatch as DD,design_returns as DR,historical_character_archive as HA,historical_character_observation as HO
from finish import production_cels as PC,production_cel_worker as CW
from motion import worker as W
from studio import media_authority as MA,role_output as RO
from manifest import Manifest
WORKER='assets/generated_design_observation.py'
C2='generated-character-design-observation';C3='generated-component-art-observation'
GATE="design-measurement-intake";RULES="design-measurement-intake-1"
MODES=(C2,C3);INPUT='generated-design-observation-input-1'
class Hold(ValueError):pass
def need(ok,msg):
    if not ok:raise ValueError(msg)
def declaration(mode,id):
    need(mode in MODES and DA.plain(id),'wrong generated observation declaration')
    kind,name=(DA.OBS_KIND,'character-design-observation.json') if mode==C2 else (CC.OBS_KIND,'component-art-observation.json')
    return dict(id=id,kind=kind,path=RO.scoped(id,name))
def require_scope(m,project,i,mode):
    try:return HA.require_read_scope(m,project,i,WORKER,mode)
    except HA.Hold as e:raise Hold('exact current generated observation private read authorization missing') from e
def submission_shape(packet,pins,mode):
    need(type(packet) is dict and set(packet)=={'format','mode','inputs','observation','supplemental_landmarks'} and packet['format']==INPUT and packet['mode']==mode,'exact independent generated measurement packet')
    need(packet['inputs']==sorted(pins,key=lambda p:p['id']) and len({p['id'] for p in pins})==len(pins),'stale/foreign/duplicate direct measurement role')
    obs=packet['observation'];extra=packet['supplemental_landmarks'];need(type(obs) is dict and type(extra) is dict,'exact observation and supplemental measurement')
    if mode==C2:
        need(obs.get('format')==DA.OBS and type(obs.get('roles')) is list,'wrong C2 observation')
        wanted={}
        for z in obs['roles']:
            r=z['role']
            if r.startswith('foot:'):wanted[r]={'ankle','heel','toe'}
            elif r.startswith('expression:'):wanted[r]={'left_eye','right_eye','mouth_center'}
        need(set(extra)==set(wanted),'complete exact foot/expression supplemental observation required')
        for role,fields in wanted.items():
            t=extra[role];need(type(t) is dict and set(t)==fields and all(type(p) is list and len(p)==2 for p in t.values()) and len({tuple(p) for p in t.values()})==len(t),'duplicate or missing independently measured foot/expression point')
    else:need(obs.get('format')==CC.OBS and not extra,'wrong C3 observation/foreign supplemental landmarks')
    return obs
def evidence(packet):
    """Reviewer signing template only. No signature creation."""
    need(len(W.canon(packet))<=4*1024*1024,'measurement packet exceeds bounded metadata')
    return [dict(rule=GATE,verdict='PASS',observed='Independent reviewer supplied exact candidate-role measurements; not art approval',packet=packet)]
def signed_packet(m,rec,selected,mode,*,output_id=None,review=None):
    from studio.art_terminal_verifier import signed
    s=[i for i in selected if rec[i][1]['kind']!='code']
    ci=DA._role(rec,s,DR.PACK_KIND);a=rec[ci][1]
    v=signed(m,a,GATE,RULES,'reviewer')
    from assets.design_review_identity import independent_generated
    ji=DA._role(rec,s,DD.JOB_KIND);si=DA._role(rec,s,'character-sheet') if mode==C3 else None
    independent_generated(m,v,rec,s,ji,sheet_id=si)
    e=v['evidence'];need(type(e) is list and len(e)==1 and type(e[0]) is dict and 'packet' in e[0] and e==evidence(e[0]['packet']),'exact independent signed measurement packet required')
    packet=e[0]['packet']
    from studio import typed_actor_requests as TA
    if TA.shared(s,mode):
        packet=TA.packet(m,rec,s,packet,output_id,review=review)
    obs=submission_shape(packet,[PC.pin(rec[j][1]) for j in s],mode)
    bind=dict(pack=PC.pin(a),event=v['event'],packet_sha256=W.sha(W.canon(packet)))
    return obs,packet,bind,s

def calibration_units(jobs,pack):
    """Recover the review work order's units from the current C3 job set and pack."""
    from assets import component_jobs as CJ
    need(jobs['format']==DD.FORMAT and jobs['authority']==CJ.AUTHORITY
         and jobs['jobs_sha256']==CJ.AD.digest({k:v for k,v in jobs.items() if k!='jobs_sha256'})
         and pack['format']==DR.PACK_FORMAT and pack['job_set']['kind']==DD.JOB_KIND
         and pack['art_approved'] is pack['production_release'] is False,
         'current generated C3 jobs and candidate pack required')
    by = {j['id']:j for j in jobs['jobs']}
    returned = {x['job']:x for x in pack['items']}
    need(by and by.keys()==returned.keys() and len(by)==len(jobs['jobs'])==len(pack['items']),
         'missing, repeated or foreign component return')
    units = []
    for i,j in sorted(by.items()):
        x = returned[i]
        measured = x['measurement']
        need(j['independent_component_art'] is True
             and i==CJ.AD.digest({k:v for k,v in j.items() if k!='id'})
             and all(W.canon(x[k])==W.canon(j[k]) for k in ('role','subject','state'))
             and measured['sha256']==x['raw']['sha256'] and W.canon(measured['canvas'])==W.canon(j['canvas']),
             'wrong component job, role, return bytes or canvas')
        units.append(dict(job=i,role=j['role'],subject=j['subject'],state=j['state'],raw=x['raw'],
                          canvas=j['canvas'],source_spans=j['source_spans'],component=j['component']))
    return units


def _calibrated(observation,units,rows):
    """Only the signed body measurements consumed by the native pose planner."""
    from assets import articulation_raster as PR, component_jobs as CJ
    need(observation.get('format')==CC.OBS and type(units) is list and units
         and type(rows) is list and rows and type(observation.get('items')) is list
         and set(observation)=={'format','pack','job_set','items','measurement_intake'}
         and W.ishex(observation['measurement_intake']['packet_sha256'])
         and W.canon(observation['measurement_intake']['pack'])==W.canon(observation['pack'])
         and observation['pack']['kind']==DR.PACK_KIND and observation['job_set']['kind']==DD.JOB_KIND,
         'complete current generated component review required')
    items = {o['job']:o for o in observation['items']}
    need(len(items)==len(observation['items'])==len(units)
         and [u['job'] for u in units]==sorted(items)
         and len({u['raw']['id'] for u in units})==len(units),
         'wrong observed job order, missing component or aliased raw')
    body = {}
    for u in units:
        job,raw,role = u['job'],u['raw'],u['role']
        o = items[job]
        need(W.ishex(job) and type(role) is str and role==o['role']
             and W.canon(raw)==W.canon(o['raw']) and raw==PC.pin(raw)
             and raw['kind']==DD.RAW_KIND and DA.plain(raw['id'])
             and type(raw['version']) is int and raw['version']>0 and W.ishex(raw['fp']) and W.ishex(raw['sha256']),
             'wrong observed component, role or current raw identity')
        if not role.startswith('component-body:'):
            continue
        component = u['component']
        part,view = component['part'],o['view']
        need(view in CJ.VIEWS and role=='component-body:'+part+':'+view
             and o['side']==CJ.P.side_of(part) and component['socket']==component['geometry']['frame']
             and W.canon(component['source_roles'])==W.canon(o['source_roles']),
             'foreign body part, direction, source role or geometry')
        body[job] = u
    fields = {'job','raw','role','geometry','view_local','source_xy','canvas','independent_method'}
    need(all(type(r) is dict and set(r)==fields and type(r['role']) is str
             and type(r['canvas']) is list and len(r['canvas'])==2
             and type(r['view_local']) is list for r in rows)
         and [r['job'] for r in rows]==list(body) and len({r['role'] for r in rows})==len(rows),
         'one calibration per current body job in review order required')
    for r in rows:
        u = body[r['job']]
        anchor = items[r['job']]['anchor_xy']
        geometry = u['component']['geometry']
        need(all(W.canon(r[k])==W.canon(u[k]) for k in ('raw','role','canvas'))
             and W.canon(r['geometry'])==W.canon(geometry) and DA.point(anchor,*u['canvas']),
             'calibration differs from returned component or measured canvas')
        # No materialized artwork exists yet. Check the measured source shape
        # on the actual raw pin. PR.reviewer_calibration later binds its own
        # materialized pin, review digest and observation independently.
        source = dict(art=u['raw'],role=u['role'],geometry=geometry,anchor_xy=anchor)
        doc = {k:v for k,v in r.items() if k not in ('raw','job')}
        PR.calibration_shape(dict(doc,format=PR.CAL_RULE,component=r['raw']),source)
        a,b,c = r['source_xy']
        need(abs((b[0]-a[0])*(c[1]-a[1])-(b[1]-a[1])*(c[0]-a[0]))>1e-3,
             'degenerate measured source anchors')
    return rows


def observation_review_evidence(observation,note,*,pose_calibrations=None,units=None):
    """Explicit independent review of the exact already measured output."""
    need(type(note) is str and 8<=len(note.strip())<=2400,'explicit independent reviewer observation required')
    bind=observation.get('measurement_intake')
    need(type(bind) is dict and set(bind)=={'pack','event','packet_sha256'},'exact signed generated measurement intake binding required')
    row = dict(rule='independent-generated-observation-review',verdict='PASS',observed=note,
               scope=dict(observation_sha256=W.sha(W.canon(observation)),measurement_intake=bind))
    if pose_calibrations is not None:
        try:
            row['pose_calibrations'] = _calibrated(observation,units,pose_calibrations)
        except (KeyError,TypeError,IndexError,OverflowError) as e:
            raise ValueError('malformed generated C3 calibration evidence') from e
    return [row]

def reviewed_observation(observation,verdict,*,units=None):
    E=verdict.get('evidence')
    need(type(E) is list and len(E)==1 and type(E[0]) is dict,'one independent observation review required')
    expected = observation_review_evidence(observation,E[0].get('observed'),
                                           pose_calibrations=E[0].get('pose_calibrations'),units=units)
    need(W.canon(E)==W.canon(expected),'generic reviewer verdict does not bind actual current generated observation and signed packet')
    return verdict

def selected_submission(m,c,rec,selected,guards,mode,*,output_id=None):
    PC.approved(c,m,[*selected,*guards])
    obs,packet,bind,s=signed_packet(m,rec,selected,mode,output_id=output_id)
    if mode==C2:DA.derive_observation(m,c,rec,s,obs,supplemental=packet['supplemental_landmarks'])
    else:CC.current_recipe(m,c,rec,s,obs)
    return {**obs,'measurement_intake':bind},bind
def replay(c,m,mode):
    require_scope(m,c.project,c.id,mode)
    full=PC.exact(m,c,c.id);a=full[c.id][1];rec={i:r for i,r in full.items() if i!=c.id}
    d,_=selected_submission(m,c,rec,PC.selected(a),PC.guarded(a),mode,output_id=c.id)
    need(d==W.exact_json(c.file.read_bytes(),'current generated observation'),'published observation differs from exact independent submission')
    again=Manifest(m.path,project=m.project,trust=m.trust)
    need(full==PC.exact(again,c,c.id) and signed_packet(again,rec,PC.selected(a),mode,output_id=c.id)[2]==d['measurement_intake'],'generated observation source or signed reviewer packet changed during replay')
    return d
def stage(m,root,project,selected,guards,output,declared,*,mode,approved_media=False):
    need(approved_media is True,'generated observation requires exact signed private read scope')
    need(mode in MODES and RO.matches(declared,declaration(mode,declared['id'])),'exact generated observation declaration')
    MA.active(mode)
    p=CW.attempt_folder(m,output);live,c,rec=CW.selected_tree(m,root,project,selected,guards)
    d,_=selected_submission(live,c,rec,selected,guards,mode,output_id=declared['id'])
    CW.snapshot_same(live,c,rec,selected,guards);raw=W.canon(d)+b'\n';W.atomic_output(p,{declared['path']:raw});f=p/declared['path']
    try:
        CW.snapshot_same(live,c,rec,selected,guards);again=Manifest(live.path,project=live.project,trust=live.trust);need(signed_packet(again,rec,selected,mode,output_id=declared['id'])[2]==d['measurement_intake'] and W.sha(f.read_bytes())==W.sha(raw),'staged observation or signed measurement changed')
    except Exception:
        if f.is_file() and not f.is_symlink() and W.sha(f.read_bytes())==W.sha(raw):f.unlink()
        raise
    return dict(format=INPUT,mode=mode,output={**declared,'sha256':W.sha(raw)},provider_authorized=False,art_approved=False,production_release=False,authority='INDEPENDENT_SUBMITTED_MEASUREMENT_ONLY_REVIEW_REQUIRED')
def generated_ancestry(m,i):
    a=m.d['artifacts'];return any(a[j]['kind']==DD.JOB_KIND for j in {i}|m._all_upstream(i))
def prehash(c,m,mode,*,recipe=False):
    if not generated_ancestry(m,c.id):return False
    if recipe:
        # Both the exact current observation and recipe scope are required;
        # replay the independent submitted root, not simply a typed JSON.
        a=m.d['artifacts'][c.id];kind=DA.OBS_KIND if mode==C2 else CC.OBS_KIND
        obs=[p['id'] for p in a['parents'] if m.d['artifacts'][p['id']]['kind']==kind]
        if len(obs)!=1:raise Hold('exact current generated observation parent missing')
        require_scope(m,c.project,obs[0],mode)
        worker,rm=('assets/design_adoption.py','character-sheet-recipe') if mode==C2 else ('assets/component_catalog.py','component-catalog-recipe')
        try:HA.require_read_scope(m,c.project,c.id,worker,rm)
        except HA.Hold as e:raise Hold('current signed generated recipe source replay missing') from e
    else:require_scope(m,c.project,c.id,mode)
    return True
