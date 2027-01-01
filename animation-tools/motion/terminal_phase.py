"""Independently authored stop-footfall phase alternatives, not source retiming.

All restored/remapped native stance intervals are exact author inputs. No
producer-generated phase schedule or post-effect stepping is inferred.
"""
import copy
from motion import terminal_balance as TB
need=TB.need
FORMAT='terminal-contact-phase-author-1'

def validate(I,author):
    need(type(author) is dict and set(author)=={'format','inspection_sha256','pins','source_actions','actor','stop_effect_i','stance_intervals','evidence'} and author['format']==FORMAT and author['inspection_sha256']==TB.sha(I) and author['pins']==I['pins'] and all(author[k]==I[k] for k in ('actor','source_actions','stop_effect_i')),'foreign/stale independently authored contact phase record')
    a,b=I['terminal']['ticks'][0],I['stop_effect_i'];h=I['held_through_i'];need(type(author['stance_intervals']) is list,'exact independently supplied stance intervals required')
    original={g['id']:g for g in I['groups']};changes={}
    for ch in author['stance_intervals']:
        need(type(ch) is dict and set(ch)=={'id','original','selected','source_sha256'} and ch['id'] in original and ch['id'] not in changes and TB.seal(ch['source_sha256']),'invalid/duplicate phase candidate')
        g=original[ch['id']];need(type(ch['original']) is list and all(type(x) is int for x in ch['original']) and ch['original']==g['stance'],'original native stance window differs')
        selected=ch['selected']
        if selected is None:need(g['future'],'cannot delete already planted support')
        else:
            need(type(selected) is list and len(selected)==2 and all(type(x) is int for x in selected) and 0<=selected[0]<=selected[1]<=h,'invalid native phase interval')
            lo,hi=selected
            need(lo==g['stance'][0] if not g['future'] else a<lo<=b,'cannot alter fixed prior planting or land outside source stop')
            need(hi==h or a<=hi<=b,'cannot change prior support or introduce post-stop swing')
        changes[g['id']]=selected
    need(set(changes)==set(original),'exact all relevant stance intervals required')
    ev=author['evidence'];need(type(ev) is dict and set(ev)=={'kind','sha256','description'} and ev['kind'] in ('synthetic-fixture','independent-calibration') and TB.seal(ev['sha256']) and type(ev['description']) is str and ev['description'].strip(),'phase author evidence absent')
    for s in 'LR':
        kept=sorted([v for k,v in changes.items() if original[k]['foot']==s and v is not None])
        need(kept and kept[-1][1]==h and kept[-1][0]<=b,'both material feet must settle by exact source effect and remain planted')
        need(all(x[1]+2<=y[0]<=b for x,y in zip(kept,kept[1:])),'same foot stance overlap, missing swing, or post-stop motion')
    need(all(any(v is not None and v[0]<=k<=v[1] for v in changes.values()) for k in range(a,h+1)),'author creates unsupported grounded interval')
    return changes

def apply(solver,I,author):
    changes=validate(I,author);B=solver.people[I['actor']].B
    need(not any(x>=I['terminal']['ticks'][0] for x,y in B.flights),'cannot remap authored flight contact phases')
    for side in 'LR':
        result=[]
        for st in B.stances[side]:
            k=f"{side}:{st['a']}"
            if k not in changes:result.append(st);continue
            g=next(x for x in I['groups'] if x['id']==k);need([st['a'],st['b']]==g['stance'] and st['surface']==g['surface'] and st['mode']=='plant' and st.get('path') is None and not st.get('heel_roll'),'actual phase source differs or unsupported moving/rolling contact')
            v=changes[k]
            if v is not None:
                q=copy.deepcopy(st);q['a'],q['b']=v;result.append(q)
        result.sort(key=lambda x:x['a'])
        need(result and result[0]['a']==0 and all(x['b']+2<=y['a'] for x,y in zip(result,result[1:])),'phase alternative conflicts with earlier immutable stance chronology')
        B.stances[side]=result
