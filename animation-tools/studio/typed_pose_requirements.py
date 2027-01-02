"""Private requirements for a held native pose plan. Never a producer or approval."""
from collections import defaultdict

import numpy as np

from assets import component_jobs as CJ
from studio import character_pose_requests as P, scene_pipeline_requests as SP

PR, PC, need = P.PR, P.PC, P.need
MISSING = 'MISSING_EXACT_DIRECTIONAL_SOURCE'
AMBIGUOUS = 'AMBIGUOUS_EXACT_DIRECTIONAL_SOURCE'
INVALID = 'INVALID_PROJECTION_OR_CALIBRATION'
UNSUPPORTED = 'UNSUPPORTED_METRIC_SURFACE'
UNCALIBRATED = 'MISSING_INDEPENDENT_CALIBRATION'


class PendingSources(ValueError):
    """Only the fixed message and counts may enter a public continuation."""
    def __init__(self,orders,pending_amodal):
        super().__init__('Exact directional artwork and independent pose calibration remain unresolved.')
        self.orders = orders
        self.pending_amodal = pending_amodal


def _assessment(rig,item,name,sources,calibrations):
    """Use the native numerical fit, including its mirror and stretch refusals.
    The target direction is a requirement, never an observed source direction.
    """
    geometry = rig['parts'][name]
    need(len(sources)==len(CJ.VIEWS) and {s['view'] for s in sources}==set(CJ.VIEWS)
         and all(s['role']=='component-body:'+name+':'+s['view']
                 and s['side']==CJ.P.side_of(name)
                 and PC.canon(s['geometry'])==PC.canon(geometry) for s in sources),
         'incomplete, foreign or changed directional body source')
    errors = (ValueError,TypeError,KeyError,IndexError,ArithmeticError,np.linalg.LinAlgError)
    rows = []
    try:
        view = PR.projection_basis(rig,item,geometry)[-1]
        target = PR.vec(view,3).tolist()
    except errors:
        return dict(status=INVALID,requested_view_local=None,candidates=[])
    for src in sources:
        component = src['art']
        c = calibrations.get(component['id'])
        result = dict(role=src['role'],component=component,calibration=None)
        if c is None:
            result['outcome'] = UNCALIBRATED
        else:
            result['calibration'] = c['pin']
            try:
                PR.projection(rig,item,src,c['doc'])
                result['outcome'] = 'EXACT_FIT'
            except PR.Hold:
                result['outcome'] = 'NO_EXACT_FIT'
            except errors:
                result['outcome'] = INVALID
        rows.append(result)
    outcomes = [r['outcome'] for r in rows]
    count = outcomes.count('EXACT_FIT')
    if INVALID in outcomes:
        status = INVALID
    elif UNCALIBRATED in outcomes:
        status = UNCALIBRATED
    elif count==1:
        return None
    else:
        status = AMBIGUOUS if count else MISSING
    return dict(status=status,requested_view_local=target,candidates=rows)


def _requirements(rig,item,calibrations,subject):
    need(not item['numeric_faults'] and not item['solver_problem'],
         'invalid pose cannot be repaired by ordering source art')
    rows = []
    for group in item['layers']:
        by_part = defaultdict(list)
        unsupported = []
        for src in group['source_components']:
            role = src['role']
            need(P.AP.group(role,None)==(group['side'],group['part']),
                 'source belongs to another pose unit')
            if role.startswith('component-body:'):
                by_part[role.split(':')[1]].append(src)
            elif not role.startswith('component-foot:'):
                unsupported.append(dict(role=role,component=src['art']))
        issues = []
        if unsupported or not by_part:
            issues.append((None,dict(status=UNSUPPORTED,requested_view_local=None,
                                     candidates=unsupported)))
        for name,sources in sorted(by_part.items()):
            issue = _assessment(rig,item,name,sources,calibrations)
            if issue:
                issues.append((name,issue))
        for part,issue in issues:
            request = dict(format='typed-pose-source-requirement-1',subject=subject,
                           job=item['job'],group=group['job'],unit=P._unit(group),part=part,
                           angle_deg=PR.ANGLE_DEG,similarity_tol_px=PR.SIMILARITY_TOL_PX,
                           independent_calibration_required=True,mirror_allowed=False,
                           nearest_view_allowed=False,execution_authorized=False,
                           media_authorized=False,provider_authorized=False,
                           production_release=False,**issue)
            rows.append(dict(request,scope_sha256=PC.digest(request)))
    return rows


def pending(live,ordered,blocked):
    """After _propose on an already authenticated actor, before the fresh check.
    Unavailable dependencies and unrelated declaration errors keep their holds.
    """
    eligible = []
    for rule in ordered:
        key = rule['id']
        row = blocked.get(key)
        if rule['coordinator']!=PR.PLAN or not row or row['status']!='EXACT_DECLARATION_HELD':
            continue
        need(isinstance(live,P._Actor) and key not in live.rows
             and live.rules[key]==rule and rule['actor']==live.actor
             and row==P._row(rule,'EXACT_DECLARATION_HELD',row['question'],[key]),
             'wrong held native pose or actor')
        item,_ = live.suite[rule['pose']]
        need(item['item']==rule['pose'] and item==P.AP.item(live.jobs,item['job']),
             'different held assembly job')
        if not item['numeric_faults'] and not item['solver_problem']:
            eligible.append(item)
    if not eligible:
        return []
    assembly = SP.pin_shape(live.pin(live.ji),P.AP.JOBS)
    rig = SP.pin_shape(live.pin(live.one('skeleton')),'skeleton')
    need(PC.sha(PC.canon(live.jobs)+b'\n')==assembly['sha256']
         and PC.sha(PC.canon(live.rig)+b'\n')==rig['sha256']
         and PC.canon(live.jobs['roles']['skeleton'])==PC.canon(rig)
         and live.rig['character']==live.jobs['actor']==live.order['subject']['asset_actor'],
         'wrong assembly or skeleton for directional requirements')
    grant = live.live.d['source']
    subject = dict(assembly=assembly,skeleton=rig,source_event=grant['event'],
                   source_scope_sha256=PC.digest(grant['scope']))
    seen = set()
    for i,c in live.calibrations.items():
        pin = SP.pin_shape(c['pin'],PR.CAL)
        need(pin['id'] not in seen and PC.canon(pin)==PC.canon(live.pin(pin['id']))
             and PC.sha(PC.canon(c['doc'])+b'\n')==pin['sha256']
             and PC.canon(live.measured[i])==PC.canon(c['doc'])
             and PC.canon(c['doc']['component'])==PC.canon(live.pin(i)),
             'stale or repeated current component calibration')
        seen.add(pin['id'])
    orders = []
    for item in eligible:
        ids = set()
        for group in item['layers']:
            need(group['actor']==live.jobs['actor'],'foreign pose group')
            for src in group['source_components']:
                pin = SP.pin_shape(src['art'],'component-materialized')
                need(pin['id'] not in ids and PC.canon(live.pin(pin['id']))==PC.canon(pin),
                     'stale or repeated pose source')
                ids.add(pin['id'])
        need(live.calibrations.keys()<=ids,'foreign pose calibration')
        orders.extend(_requirements(live.rig,item,live.calibrations,subject))
    need(len({q['scope_sha256'] for q in orders})==len(orders),'repeated directional requirement')
    return orders
