"""Exact source locative idle scope, not a gaze or movement target."""
from plan import schema as X
def idle_in_place(plan,action,actual_surface):
    """False for actions not targeting a named place; otherwise exact known
    locative wait or explicit refusal. Both semantic and physical support are
    necessary, no arbitrary anchor/facing target is constructed."""
    places=[p for p in plan['places'] if p['id']==action.get('target')]
    if not places or action.get('verb')!='wait':return False
    def need(ok,why):
        if not ok:raise ValueError('source idle location scope: '+why)
    need(len(places)==1 and action['role']=='told' and action.get('event'),'no exact told named-place wait')
    p=places[0];prov=p.get('prov',{});units={u['id']:u for u in plan['source']['units']}
    s=prov.get('span')
    need(prov.get('kind')=='source' and prov.get('unit') in units and isinstance(s,list) and len(s)==2 and all(type(i) is int for i in s) and 0<=s[0]<s[1]<=len(units[prov['unit']]['text']) and units[prov['unit']]['text'][slice(*s)]==prov.get('quote'),'named place lacks exact source evidence')
    rows=[e for e in plan['reader']['events'] if e['id']==action['event']];need(len(rows)==1,'missing exact source event');e=rows[0]
    need(e['actor']==action['actor'] and e['target']==p['id'] and e['verb']=='wait' and action.get('unit')==e['unit'] and e['unit'] in units,'foreign or contradictory source event/actor/place')
    relation=[x for x in ('in '+p['id'],'at '+p['id']) if x in e['manner'] and x in action['manner']];need(len(relation)==1,'no unambiguous independently read in/at relation')
    cue=relation[0].split()[0];marks=[a for a in plan['reader']['account'] if a['unit']==e['unit'] and a['event']==e['id'] and a['how']=='manner' and a.get('entity')==p['id'] and units[e['unit']]['text'][slice(*a['span'])].lower()==cue]
    need(len(marks)==1,'source locative preposition not exactly accounted')
    known={s['id'] for s in p['surfaces']};opening=plan['opening']['people'][action['actor']];before=X.View(plan).before[action['id']]['people'][action['actor']]
    need(actual_surface in known and opening['support']==before['support']==actual_surface,'actor actual finite support is not the exact current named place')
    need(opening['present'] is True and before['present'] is True,'actor not present at named place')
    return True
