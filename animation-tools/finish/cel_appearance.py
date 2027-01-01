"""Exact active approved character appearance source for native paint jobs.

This metadata supplies artist/reviewer references, not painted layer masks or
proof of garment coverage. A costume join is an attachment obligation, not
an inferred pixel boundary. Independent review still owes appearance fidelity.
"""
import copy,math
from assets import pack as PK
from character import parts as PT
from finish import cel_on_record as CEL

FORMAT='native-cel-appearance-1'
MAX_COSTUME=128

def hold(ok,msg):
    if not ok:
        from finish.production_cels import Hold
        raise Hold(msg)

def art(a,label):
    hold(isinstance(a,dict) and set(a)==PK.ASSET_KEYS and isinstance(a['file'],str) and a['file'] and isinstance(a['sha256'],str) and PK.HEX.fullmatch(a['sha256']) and isinstance(a['sources'],list) and a['sources'],label+' exact artwork/source missing')
    return copy.deepcopy(a)

def material(pack,k):
    m=pack.get('materials',{}).get(k)
    hold(isinstance(m,dict) and set(m)=={'palette_key','rgb_by_light'} and m['palette_key']==k and isinstance(m['rgb_by_light'],dict) and 'neutral' in m['rgb_by_light'],'exact active source palette missing '+str(k))
    hold(all(isinstance(rgb,list) and len(rgb)==3 and all(type(x) in (int,float) and math.isfinite(x) and 0<=x<=255 for x in rgb) for rgb in m['rgb_by_light'].values()),'invalid source palette '+str(k))
    return copy.deepcopy(m)

def actor_packet(actor,identity,pack,pin,rig):
    """Only used after actual current C2/C3 pack and rig verification."""
    r=identity.get(actor,{});state=r.get('state');stable=r.get('asset_actor')
    hold(bool(state and stable and r.get('canonical_entity')) and pack.get('actor')==stable==rig.get('character') and pack.get('active_state')==state,'foreign/missing native approved actor appearance state')
    states=pack.get('states');hold(isinstance(states,list) and states and all(isinstance(s,dict) and set(s)==PK.STATE_KEYS for s in states),'missing complete approved appearance states')
    matches=[s for s in states if s['id']==state];hold(len(matches)==1 and len({s['id'] for s in states})==len(states),'ambiguous active character appearance state');s=matches[0]
    hold(isinstance(s['costume'],list) and len(s['costume'])<=MAX_COSTUME,'missing/unbounded costume attachments')
    joins=set();costume=[]
    for x in s['costume']:
        hold(isinstance(x,dict) and set(x)==PK.COSTUME_KEYS and x['side'] in ('C','L','R'),'invalid approved costume attachment')
        key=(x['name'],x['side']);hold(key not in joins,'duplicate costume identity');joins.add(key)
        hold(x['anchor'] in {j['name'] for j in rig['joints']} and (x['side']=='C' or PK.side_of(x['anchor']) in ('C',x['side'])),'foreign costume anchor/side')
        hold(isinstance(x['joins'],list) and x['joins'] and len(set(x['joins']))==len(x['joins']) and all(j in PT.CENTRE or (x['side']!='C' and j in PT.SIDED) for j in x['joins']),'missing/foreign costume join')
        hold(x['material']==x['name'],'foreign costume material')
        costume.append(dict(name=x['name'],side=x['side'],anchor=x['anchor'],joins=list(x['joins']),art=art(x['art'],'costume'),material=material(pack,x['material'])))
    h=s['hair'];hold(isinstance(h,dict) and set(h)==PK.HAIR_KEYS and h['status'] in ('present','absent') and h['anchor']=='head' and h['sources'] and h['reason'],'unknown current hair state/source')
    if h['status']=='present':hair=dict(h,art=art(h['art'],'hair'),material=material(pack,h['material']))
    else:
        hold(h['art'] is None and h['material'] is None,'absent hair declares art/material');hair=copy.deepcopy(h)
    return dict(format=FORMAT,actor=actor,asset_actor=stable,canonical_entity=r['canonical_entity'],state=state,pack=copy.deepcopy(pin),
                skeleton_sha256=pack['skeleton']['sha256'],costume=sorted(costume,key=lambda x:(x['side'],x['name'])),hair=hair,
                authority='APPROVED_SOURCE_REFERENCES_ONLY_NOT_VISIBLE_COVERAGE_OR_ART_APPROVAL')

def part_packet(actor_scope,pack,rig,body):
    p=body['part'];hold(body['actor']==actor_scope['asset_actor'] and body['side']==PK.side_of(p) and p in rig['parts'] and CEL.same(body.get('geometry'),rig['parts'][p]) and body.get('socket')==rig['parts'][p]['frame'],'foreign body art geometry/socket/side')
    hold(body['material']==PK.palette_name(p),'foreign approved body material')
    # No guessed overlay ownership. Include every current wardrobe/hair source
    # as context. Explicit joins permit exact independent seam review; they do
    # not prove that a garment does/does not cover another body part.
    base=dict(actor_scope,part=dict(id=p,side=body['side'],socket=body['socket'],geometry=copy.deepcopy(body['geometry']),material=material(pack,body['material']),art=art(body['art'],'body part')))
    return base
