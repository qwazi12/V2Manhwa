"""Independently compare source-established actor state at every native tick.

Camera intent and actual camera visibility never exempt a known source state.
Only compare source-known action/consciousness/named actor attention; unknown
attention and unsupported overlapping choreography are separate requirements.
No inferred medical condition, force, subjective gaze or artistic approval.
"""
from world import actor_state as ACT,plan_world as PW
from plan import schema as X
from grey3d.motion3_clock import exact_index,rational

def verify(story,ledger,stage,motion,actor_plan,clock):
    need=ACT.need
    # Historical roster-only fixtures may lack stage requests or native state.
    # Their caller can retain the legacy presence scope, but never claim the
    # current semantic source-state verification from this function.
    if 'requests' not in stage or 'state' not in motion:return False
    from motion import source_transition as TRANSITION
    TRANSITION.scope(story,stage,motion)
    per=exact_index(clock.hz/rational(story['timing']['hz']),'native source actor ratio')
    cast=ACT.ids(actor_plan['cast'],'source actor-state plan cast');requests=ACT.ids(stage['requests'],'source stage requests')
    V=X.View(story);terminal=V.state_at(ledger['frames'])['people']
    actions=ACT.ids(story['actions'],'source actions')
    for who,intervals in ledger['actors'].items():
        life=ACT.partition(clock,cast[who]['lifecycle'],who+' source actor-state lifecycle')
        q=ACT.partition(clock,cast[who]['states'],who+' source actor-state',covered=[r['present'] for r in life])
        # ACT.partition with an exact lifecycle mask permits absent ticks, but source life
        # independently requires a state at each present tick.
        def check(k,source,active):
            if not source['present']:return
            r=q[k];need(r is not None,who+' missing known source actor state at '+str(k))
            need(r.get('conscious') is source['conscious'],who+' source consciousness contradicts native actor-state at '+str(k))
            target=source.get('attention')
            if target in cast:
                need(r.get('attention')=={'kind':'actor','actor':target},who+' source named actor attention differs at '+str(k))
            # Same selection policy as explicit independent world compile:
            # an overlapping authored rest never deletes a kinetic action.
            nonrest=[a for a in active if a['verb'] not in ('wait','breathe')];chosen=nonrest or active
            if len(chosen)!=1 or chosen[0]['role']!='told':return
            a=chosen[0];expected=PW.VERB.get(a['verb']);native=requests.get(a['id'])
            if native is not None and native['verb']=='elevated_step':expected='elevated_step'
            if expected is None or native is None:return  # unsupported source proof remains separate
            need(r.get('action')==expected,who+' source action '+a['id']+' differs from native actor-state at '+str(k))
        for row in intervals:
            lo,hi=[f*per for f in row['f']]
            active=[actions[a['id']] for a in row['activity']]
            for k in range(lo,hi):check(k,row['state'],active)
        active=[a for a in actions.values() if a['actor']==who and story['timing']['actions'][a['id']]['f'][1]==ledger['frames']]
        check(clock.terminal_i,terminal[who],active)
    return True
