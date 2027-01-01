"""Map grouped model response to existing editorial environment work orders.

No novel cue ID, assignment, sound or per-particle onset is produced. All
actual source/physical/rights/music/listening unknowns remain blocking.
"""
from world import source_ambient_response as SAR,motion3_air as AIR
from finish import sound_loose_material as L
from finish.sound_world_events import need

def selected_ambient(entries,ids):
    # Exact existing source-ambient contract; same selected native roles.
    # A prior registered diagnostic is never an input. Partial roles refuse.
    from world import record_worker as REC
    from motion import worker as W
    air_ids=[i for i,r in entries.items() if r['kind'] in ('air-spec','air-tracks')]
    ari,ard=REC.pick(entries,('data',),(SAR.REQUEST,),optional=True)
    if not air_ids and not ari:return None,set()
    need(len(air_ids)==2 and ari and {'reading','wind_source','wind_pin','wind_contract','wind_field'}<=set(ids),'partial exact source ambient role set or unbound wind')
    sar_ids=[ids[k] for k in ('source','reading','plan','motion','wind_source','wind_pin','wind_contract')]+air_ids+[ari]
    need(len(set(sar_ids))==len(sar_ids),'duplicate selected ambient role')
    receipt=SAR.build({i:entries[i] for i in sar_ids},diagnostic=True)
    d={}
    for role in ('spec','tracks'):
        i=receipt['parents'][role]['id'];d[role]=W.read_json(entries,i,{entries[i]['kind']})[0]
    expected={k:v for k,v in receipt.items() if k!='parents'}
    return (d['spec'],d['tracks'],ard['proposal'],expected),set(air_ids+[ari])

def holds(source,plan,reading,motion,wind,slides,landings,slots,ambient=None):
    out=[]
    def add(id,field,source_event,evidence,**extras):
        out.append(dict(id=id,field=field,event=source_event,status='HOLD',
                 native_group=evidence,cues=[],automatic_sound=False,
                 reason='exact physical/source group needs separate acoustic disposition; no automatic sound or repetition',**extras))
    for group in [*slides,*landings]:
        kind='grounded_landing_group' if 'landing_i' in group else 'relative_slide_group'
        add('cause:'+group['id'],kind,group['source_event'],group)
    wanted=SAR.obligations(source,plan,reading)
    rows={}
    if ambient is not None:
        spec,tracks,proposal,receipt=ambient
        args=(source,plan,reading,motion,spec,tracks,wind['raw'],wind['pin'],wind['contract'],proposal,AIR.digest(proposal),receipt)
        result=L.derive(*args,slots=slots)
        rows={(r['event'],r['subject']):r for r in result['groups']}
        need(len(rows)==len(result['groups']),'duplicate loose-material source group')
        need(set(rows)=={(o['event'],o['subject']) for o in wanted},'incomplete loose-material source roster')
        # Unmapped sampled arrivals retain independent work orders. This is
        # one roster task, never one SFX per representative parcel or tick.
        if result['unattributed']:
            add('cause:unattributed-model-arrivals','loose_material_unattributed',None,
                dict(ambient_sha256=result['ambient_sha256'],arrivals=result['unattributed']))
    for o in wanted:
        eid,subject=o['event'],o['subject'];r=rows.get((eid,subject))
        add('cause:loose:'+eid+':'+subject,'loose_material_group',eid,
            dict(obligation=o,model_response=r,diagnostic_missing=r is None),
            source=o['source'],entity=subject)
    need(len({r['id'] for r in out})==len(out),'duplicate grouped cause work order')
    return out
