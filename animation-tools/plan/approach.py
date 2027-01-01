"""Conservative semantic eligibility for a connecting ground approach.

The semantic reader may support a continuation of a told approach, never metric
path feasibility. Actual finite support, distance, reach, collision and timing
remain independent later layout/motion obligations. An empty Sim ground or
a missing 'near' field is not evidence that walking is appropriate.
"""
import re
try:from . import schema as X
except ImportError:import schema as X

# Medium and support classes, not scene or character names.
AQUATIC={'water','lake','sea','ocean','canal','pond','stream','river','swamp','harbour','harbor','pool','marsh','deep','underwater','surf'}
VEHICLE={'ship','train','boat','canoe','kayak','raft','ferry','car','bus','truck','airplane','aircraft','helicopter','vehicle','submarine','wagon','sled'}
UNCERTAIN={'ice','mud','snow','sand','wet','slippery','moving','floating','flooded','flood','broken'}
TRAVEL={'walk','run','step'}
STATIC_PLACES=set(X.LEX['places']['indoors'])|set(X.LEX['places']['raised'])|set(X.LEX['places']['outdoors'])
STATIC_PLACES-=AQUATIC|VEHICLE|{'cave','tent','cliff','cliffside','ledge','roof','rooftop','wall','tower','scaffold','mountain','hill','beach','shore','riverbank','jungle','forest','desert','valley','island'}
SOLID_SURFACES={'floor','ground','stone','tile','plank','pavement','cobble','cobblestone','paving','grass','deck','rock'}
def words(x):
    return set(re.findall(r"[a-z]+",str(x or '').lower()))
def identity(e):
    return words(e.get('name'))|words(e.get('prov',{}).get('quote'))|{w for t in e.get('traits',[]) for w in words(t)}

def evidence(reading,actions,actor,target,unit):
    if any(x.get('kind')=='unread' for x in reading.get('unresolved',[])):
        return None,'source understanding is incomplete; no inferred locomotion'
    entities={e['id']:e for e in reading['entities']}
    # Never borrow an inferred/default support or a dry location elsewhere.
    contexts=[e for e in entities.values() if e.get('kind') in ('place','surface') and e.get('prov',{}).get('kind')=='source']
    # Water, unstable support, or vehicle contexts need explicit different
    # movement primitives and source-to-metric support bindings.
    hazard=AQUATIC|VEHICLE|UNCERTAIN
    if any(identity(e)&hazard for e in contexts):
        return None,'aquatic, vehicle, unstable or uncertain support medium needs an explicit route and appropriate movement capability'
    if any(identity(e)&(AQUATIC|VEHICLE) for e in entities.values() if e.get('kind')=='prop'):
        return None,'vehicle or aquatic object context makes inferred ground route ambiguous'
    venues=[e for e in contexts if e['kind']=='place' and identity(e)&STATIC_PLACES]
    if len(venues)>1:return None,'multiple source locations; shared support and route are not established'
    direct=[a for a in actions if a.get('actor')==actor and a.get('role')=='told' and a.get('verb') in TRAVEL and a.get('target')==target and a.get('prov',{}).get('kind')=='source']
    if not direct:return None,'source does not establish a distinct approach toward this exact target; being outside reach is not proof of a walk'
    prior=direct[-1]
    # The target or approach may have changed since that evidence. No automatic
    # continuation after intervening movement, transfers, drops or exit.
    for a in actions[actions.index(prior)+1:]:
        if a.get('actor')==actor and a.get('verb') in TRAVEL|{'stop','turn','leave','fall','slip','enter'} or a.get('actor')==target and a.get('verb') in TRAVEL|{'leave','fall','enter'} or a.get('target')==target and a.get('verb') in {'carry','give','drop','throw','put_down','pull','lift','release','take','grip'}:
            return None,'source approach or target location changed; no current distinct route'
    # The prior told approach itself must be grounded in one stable source
    # location, or on an explicitly named solid surface under this actor.
    solid=[e for e in contexts if e['kind']=='surface' and identity(e)&SOLID_SURFACES]
    on=[e for e in solid if any(a.get('actor')==actor and a.get('role')=='told' and 'on '+e['id'] in a.get('manner',[]) for a in actions)]
    if len(venues)!=1 and len(on)!=1:return None,'no single source-confirmed dry common support; explicit route needed'
    medium=(venues or on)[0]
    # Target is the exact independently named entity. A moving or offscreen
    # destination cannot be silently substituted with a convenient floor.
    if target not in entities or entities[target].get('prov',{}).get('kind')!='source':
        return None,'approach target not independently grounded'
    return dict(source_action=prior['id'],support=medium['id']),None
