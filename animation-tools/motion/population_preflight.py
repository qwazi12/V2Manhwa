"""Independent exact source population preflight for native metric stages.

A resealed COMPLETE plan must not erase source crowd cardinality/action holds.
Distinct individual source slots are not physical/casting permission.
"""
from plan import source_population as POP,schema as X

def verify(P):
    population,holds=POP.roster(P['source'],P['characters'],X.stem,known_people=X.LEX['people']+X.LEX['relations'])
    _,group_holds=POP.group_actions(P['source'],population,P['actions'],X.VERB_FORMS)
    if any(type(a.get('count')) is not int or a['count']!=1 for a in P['characters']):
        raise ValueError('SOURCE_POPULATION_HOLD: every physical actor must represent exactly one distinct source individual')
    bad=holds+group_holds
    if bad:
        raise ValueError('SOURCE_POPULATION_HOLD: '+ '; '.join(q['words']+': '+q['why'] for q in bad))
    return population
