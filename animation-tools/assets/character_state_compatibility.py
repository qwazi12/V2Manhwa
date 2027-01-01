"""Current canon character state reuse compatibility, metadata only.

An unchanged wardrobe/state *name* is not proof that current appearance,
hair, garment geometry or condition is unchanged. Accept only exact source
facts this pack schema can express. Unmodeled structured costume, condition,
appearance or hairstyle is an independent current review/design obligation,
not inferred from older artwork. Palette constraints remain separately
checked by the actual design source gate.
"""
from motion import worker as W
RULES='character-state-compatibility-1'
FIELDS={'state','costume','hair','appearance','condition'}
class Hold(ValueError):pass
def wait(ok,msg):
    if not ok:raise Hold(msg)

def source_state(entity,facts,asof):
    wait(isinstance(entity,str) and entity and isinstance(facts,list),'unknown current canonical character state')
    wait(not any(x.get('subject')==entity and x.get('field') in FIELDS for x in asof.get('conflicts',[])),'CURRENT_SOURCE_CHARACTER_STATE_CONFLICT')
    states=set();hair=set();evidence=[]
    for f in facts:
        k=f.get('field')
        if k not in FIELDS:continue
        wait(f.get('subject',entity)==entity,'CURRENT_SOURCE_CHARACTER_FACT_FOREIGN')
        v=f.get('value')
        if k in ('state','costume'):
            # Current archive/reuse contract represents one creative state
            # ID, NOT garment appearance metadata. Never discard a second
            # structured costume simply because it is not hashable/string.
            wait(isinstance(v,str) and bool(v.strip()),'CURRENT_SOURCE_STRUCTURED_STATE_REQUIRES_REVIEW')
            states.add(v)
        elif k=='hair':
            # Only exact source presence/absence has an equivalent field in
            # the approved C3 pack. Length/style/color etc. not the same.
            if isinstance(v,dict):
                wait(set(v)=={'state','status'} and isinstance(v['state'],str),'CURRENT_SOURCE_HAIRSTYLE_REQUIRES_REVIEW')
                hair.add((v['state'],v['status']) if isinstance(v['status'],str) else ('',''))
            else:
                wait(isinstance(v,str),'CURRENT_SOURCE_HAIRSTYLE_REQUIRES_REVIEW')
                hair.add((None,v))
            wait(bool(f.get('spans')),'CURRENT_SOURCE_HAIR_EVIDENCE_MISSING')
        else:
            raise Hold('CURRENT_SOURCE_'+k.upper()+'_REQUIRES_INDEPENDENT_REVIEW')
        evidence.append(dict(id=f.get('id'),field=k,value_sha256=W.sha(W.canon(v)),spans=f.get('spans',[])))
    wait(len(states)==1,'STATE_OR_AUTHORIZED_PACK_UNKNOWN')
    state=next(iter(states))
    wait(all(owner in (None,state) and status in ('present','absent') for owner,status in hair),'CURRENT_SOURCE_HAIRSTYLE_REQUIRES_REVIEW')
    statuses={v for _,v in hair};wait(len(statuses)<=1,'CURRENT_SOURCE_CHARACTER_STATE_CONFLICT')
    scope=dict(format=RULES,entity=entity,state=state,hair=next(iter(statuses)) if statuses else None,facts=sorted(evidence,key=lambda x:W.canon(x)))
    scope['sha256']=W.sha(W.canon(scope));return scope

def compatible(scope,pack):
    wait(isinstance(pack,dict) and pack.get('active_state')==scope['state'],'CURRENT_SOURCE_CHARACTER_STATE_MISMATCH')
    if scope['hair'] is None:return True
    # Exact active approved state only; similar state or empty/missing hair
    # cannot establish absence. Owner/observer approval of the asset itself
    # is a separate caller requirement.
    rows=[x for x in pack.get('states',[]) if x.get('id')==scope['state']]
    wait(len(rows)==1 and isinstance(rows[0].get('hair'),dict),'CURRENT_SOURCE_HAIR_STATE_UNPROVEN')
    h=rows[0]['hair'];wait(h.get('anchor')=='head' and h.get('status')==scope['hair'],'CURRENT_SOURCE_HAIR_STATE_CHANGED')
    wait((h.get('art') is None and h.get('material') is None) if scope['hair']=='absent' else (isinstance(h.get('art'),dict) and isinstance(h.get('material'),str) and bool(h['material'])),'CURRENT_SOURCE_HAIR_STATE_UNPROVEN')
    return True
