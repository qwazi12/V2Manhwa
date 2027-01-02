"""Metadata checks for a present actor's ordinary directional shadow.

Source calibration, the posed physical sample, full visibility and the
artist's illustrative style are distinct. None measures the transfer from
the approved background to encoded shadow pixels. No paint authority here.
"""
import numpy as np
from render import source_shadow_proof as S, environment_light_calibration as ELC

L,PC,need,wait = S.L,S.PC,S.PC.need,S.PC.wait


def _photometry(state,g,parts,sources,design,measurement):
    """Compare the current signed layout sample to this exact posed frame.

    Reuse both physical models. Source samples exclude actor casters so a
    receiver reading can change. The geometry, incident illumination and
    world materials must still admit the same physical interpretation.
    """
    packet = design.get('physical')
    wait(isinstance(packet,dict),'Missing independent source lighting calibration.')
    key = (state['location'],state['state'],ELC.geometry_pin(g))
    rows = [x for x in ELC.packet_shape(packet)['samples']
            if (x['location'],x['state'],x['geometry_sha256'])==key]
    wait(rows,'No source lighting measurement for this exact state and geometry.')
    need(len(rows)==1,'Repeated source lighting measurement.')
    source, = rows
    need(set(state['casters'])==set(g) and set(sources)==set(g)|set(parts)
         and not set(g).intersection(parts),'Different world or posed material roster.')
    original = {}
    for k in g:
        world = sources[k]
        need(world['layout']==design['layout'] and world['material']==state['casters'][k]['material'],
             'Foreign receiver layout or source material.')
        wait(state['casters'][k]['opacity']=='opaque','Nonopaque static caster unsupported.')
        original[k] = dict(material=world['material'],surface=k,layout=world['layout'],
                           geometry_sha256=key[2])
    baseline,first = L.assess_shared_field(source,g,{},state,original)
    posed,second = L.assess_shared_field(measurement,g,parts,state,sources)
    for k in g:
        before = L.material(source['materials'][k],original[k])
        after = L.material(measurement['materials'][k],sources[k])
        need(all(L.overlaps(x,y) for x,y in zip(before,after,strict=True)),
             'Different calibrated world material at shadow frame.')
    a,b = source['light'],measurement['light']
    need(np.linalg.norm(L.unit(a['direction'])-L.unit(b['direction']))
         <=a['direction_error']+b['direction_error']+L.EPS,
         'Conflicting incident directions.')
    need(all(L.overlaps(first[k],second[k]) for k in ('ambient','direct')),
         'Disjoint calibrated ambient or direct illumination.')
    def opposed(light):
        return {tuple(p['normal']):L.interval(p['irradiance'],p['error']) for p in light['probes']}
    old,new = opposed(a),opposed(b)
    need(old.keys()==new.keys() and all(L.overlaps(old[k],new[k]) for k in old),
         'Disjoint source and posed incident probes.')
    # This is only necessary consistency. Neither interval intersection nor
    # a receiver centroid determines palette, a transfer curve or opacity.
    return dict(geometry_sha256=key[2],source_sha256=PC.digest(source),
                posed_sha256=PC.digest(measurement),baseline=baseline,posed=posed,
                source_field=first,posed_field=second,authority='NECESSARY_CONSISTENCY_ONLY')


def qualify(m,c,rec,ids,o):
    """Inside the authorized SSV producer or its registered ordinary consumer."""
    from render import ordinary_auxiliary as OA
    from gateset import witness_rows
    S.MA.active(S.KIND,*OA.READ_MODES)
    S.roles([rec[i][1]['kind'] for i in ids])
    qi,ni,li,ii = ids
    need(len(set(ids))==4 and S.declared(c,o['id'])==S.declaration(o)
         and all(m.d['artifacts'][j]==a for j,(_,a) in rec.items()),
         'Stale or aliased shadow selection.')
    stage, = [st for st in c.project['stages'] if st.get('makes')==[o]]
    need(stage['inputs']==list(ids),'Different ordered shadow inputs.')
    S.Q.no_drafts(rec)
    PC.approved(c,m,ids)
    pin = lambda i:PC.pin(rec[i][1])
    pins = [pin(i) for i in ids[:-1]]
    d = S.response_for(m,c,rec,ids,o)
    wait(S.CAPABILITIES.get(d['capability']) is not None and d['observer'],
         'Independent shadow instrument and visibility observation required.')
    clock = dict(rate=str(o['fps']),shot=o['shot'],i=o['frames'][0])
    L.require_frame(m,c,rec,li,pins[0],pins[1],clock)
    parents = PC.selected(rec[li][1])
    L.roles([rec[j][1]['kind'] for j in parents])
    need((parents[0],parents[3])==(qi,ni),'Different physical request or actor depth.')
    light = pin(parents[5])
    PC.approved(c,m,[light['id']])
    rows = witness_rows(m,light['id'],light['version'],light['fp'],'physical-light',ELC.RULES)
    wait(rows and len(rows)==1 and rows[0]['rule']==ELC.RULE and rows[0]['verdict']=='PASS'
         and rows[0]['evidence']['kind']=='measured','Current source light measurement required.')
    lo, = [v for st in c.project['stages'] for v in st.get('makes',[]) if v['id']==li]
    response = L.response_for(m,c,rec,parents,L.declaration(lo))
    g,parts,state,src = L.exact_frame_sources(m,c,rec,parents,lo)
    design = S.RPV.jd(rec,light['id'])
    need(sum(PC.same(state,x) for x in design['states'])==1,'Foreign signed light state.')
    field = _photometry(state,g,parts,src,design,response['measurement'])
    geometry = S.registered_geometry(m,c,rec,ids,o)
    masks = S.compare(geometry,d['observation'])
    return dict(inputs=[*pins,pin(ii)],output=o,light=light,authored_state=state,
                measured_field=field,visibility=masks,observer_sha256=PC.digest(d['observer']),
                authority='SOURCE_SHADOW_INPUT_CONSISTENCY_ONLY',paint_authorized=False,
                production_release=False)


def _style(design,layer,frame):
    """Match the design to signed authoring. Never derive color from probes."""
    from render import ordinary_auxiliary as OA
    style = OA.design_shape(design)['style']
    state = frame['authored_state']
    o = frame['output']
    need(layer['kind']=='shadow' and layer['id']==design['layer']
         and (design['shot'],design['i'])==(o['shot'],o['frames'][0])
         and style['mode']=='hard-directional-shadow','Foreign actor layer or shadow clock.')
    need(layer['actor'] in frame['visibility']['visible'],'Missing calibrated actor shadow.')
    wait(state['receivers']==[style['receiver']],'One exact measured shadow receiver required.')
    need(style['static_casters']=={k:v['opacity'] for k,v in state['casters'].items()}
         and PC.same(style['toward_world'],state['toward_world'])
         and style['rgba_u8'][3]==state['opacity_u8'],
         'Shadow design differs from the signed illustrative lighting style.')
    return PC.digest([frame['light'],state,frame['measured_field']['geometry_sha256'],
                      frame['visibility']])


def require_style(c,m,rec,by,uses):
    """One complete evidence chain per owed native use, with no default alpha."""
    from render import ordinary_auxiliary as OA
    want = {u['rate']:u for u in uses}
    depths,proofs = by.get(S.N.KIND,[]),by.get(S.KIND,[])
    OA.wait(uses and len(depths)==len(proofs)==len(want)==len(uses),
            'Present actor shadow needs one NOC and visibility proof per native rate.')
    S.MA.active(*OA.READ_MODES)
    qi,di = by['renderrequest'],by[OA.DESIGN]
    PC.approved(c,m,[qi,di,*depths,*proofs])
    rq = PC.pin(rec[qi][1])
    q,F = S.Q.D.verified_request(m,c,rec,qi)
    design = OA.design_shape(S.RPV.jd(rec,di))
    layer,expected = OA.use_scope(q,F,design)
    need(PC.same(expected,uses),'Changed or partial shadow use roster.')
    no = {}
    for j in depths:
        d = S.RPV.jd(rec,j)
        rate = d['rate']
        need(rate in want and rate not in no and d['request']==rq
             and (d['shot'],d['i'])==(want[rate]['shot'],want[rate]['i']),
             'Foreign independent actor/receiver shadow depth.')
        no[rate] = PC.pin(rec[j][1])
    seen = {}
    for j in proofs:
        o = S.declared(c,j)
        rate = str(o['fps'])
        need(rate in no and rate not in seen,'Foreign or repeated visibility proof rate.')
        u = want[rate]
        S.require_frame(m,c,rec,j,rq,no[rate],dict(rate=rate,shot=u['shot'],i=u['i']))
        frame = qualify(m,c,rec,PC.selected(rec[j][1]),o)
        seen[rate] = _style(design,layer,frame)
    _transfer(want,seen)


def _transfer(want,seen):
    from render import ordinary_auxiliary as OA
    need(set(seen)==set(want) and len(set(seen.values()))==1,
         'Different shadow visibility, light state or geometry at the same native tick.')
    raise OA.Hold('Independent background baseline, source palette and encoded shadow '
                  'transfer evidence unavailable. Illustrative opacity cannot authorize paint.')
