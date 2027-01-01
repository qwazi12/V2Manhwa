"""Source-side hand and ownership evidence (not physical grip verification)."""
import re
HAND=re.compile(r'\b(?:in|with)\s+(?:(?:his|her|their|the|one[\'’]s)\s+)?(left|right|both)\s+(hands?)\b',re.I)
def hand_evidence(source,reading,e):
    """Exact owned-hand phrase, bound to one event and its source account."""
    hand=e.get('own_hand')
    if hand not in ('left','right','both') or not source:return None
    unit=e.get('unit');u=next((q for q in source['units'] if q['id']==unit),None)
    if not u:return None
    text=u['text'];begin=e['prov']['span'][0];finish=len(text)
    # No crossing into another independently recorded action or sentence.
    for other in reading['events']:
        if other['id']!=e['id'] and other['unit']==unit and other['prov']['span'][0]>begin:
            finish=min(finish,other['prov']['span'][0])
    punct=re.search(r'[.!?;]|\b(?:and|but|then)\b',text[begin:finish],re.I)
    if punct:finish=begin+punct.start()
    for m in HAND.finditer(text,begin,finish):
        if m[1].lower()!=hand or (m[2].lower()=='hands')!=(hand=='both'):continue
        rows=[r for r in reading.get('account',[]) if r['unit']==unit and r.get('event')==e['id'] and r.get('how')=='own_hand']
        if all(any(r['span'][0]<=a and b<=r['span'][1] for r in rows) for a,b in (m.span(1),m.span(2))):
            return dict(unit=unit,span=list(m.span()),quote=m[0],event=e['id'],hand=hand)
    return None
