"""Source-bound *diagnostic* standing physiology eligibility, never source approval."""
from plan import continuity_obligations as CO
FORMAT='source-living-1'
# An actor explicitly performing one of these acts establishes conscious living
# activity within that continuous source-plan presence span. No implied
# attention, intent, respiration or old/absent character is fabricated.
LIVING=frozenset(('wait','breathe','look','notice','nod','walk','run','turn','speak','shout','reach','grab','carry','give','release','listen','rise','stand','gesture','react'))
def source(p):
    return isinstance(p,dict) and p.get('kind')=='source' and isinstance(p.get('quote'),str) and bool(p['quote'].strip()) and isinstance(p.get('unit'),str) and bool(p['unit']) and isinstance(p.get('span'),list) and len(p['span'])==2 and all(type(x) is int for x in p['span']) and 0<=p['span'][0]<p['span'][1]
def derive(plan,per):
    if type(per) is not int or per<=0:raise ValueError('invalid source/native clock scale')
    L=CO.derive(plan);n=plan['timing']['frames'];tim=plan['timing']['actions'];out={}
    actors={q['id']:q for q in plan['characters']}
    for who,rows in L['actors'].items():
        identity=actors[who]['prov']
        acts=[a for a in plan['actions'] if a['actor']==who and a['role']=='told' and a['verb'] in LIVING and source(a.get('prov'))]
        ranges=[]
        for row in rows:
            p=row['state'];f=row['f']
            if not (row['present'] and p['conscious'] is True and p['posture']=='standing'):continue
            if ranges and ranges[-1][1]==f[0]:ranges[-1][1]=f[1]
            else:ranges.append(list(f))
        spans=[]
        if source(identity):
            for lo,hi in ranges:
                acts_here=[dict(id=a['id'],verb=a['verb'],source=a['prov']) for a in acts if min(hi,tim[a['id']]['f'][1])>max(lo,tim[a['id']]['f'][0])]
                if acts_here:
                    spans.append(dict(i=[lo*per,hi*per if hi==n else hi*per-1],evidence=acts_here))
        out[who]=dict(format=FORMAT,plan_sha256=L['plan_sha256'],ledger_sha256=CO.digest(CO.canon(L)),identity=identity,spans=spans,
                      authority='SOURCE_PLAN_CONTINUITY_DIAGNOSTIC_ONLY')
    return out

def valid(p,stage,last):
    d=p['source_living'];need=set(d)=={'format','plan_sha256','ledger_sha256','identity','spans','authority'} and d['format']==FORMAT and d['authority']=='SOURCE_PLAN_CONTINUITY_DIAGNOSTIC_ONLY'
    need=need and d['plan_sha256']==stage.get('source',{}).get('plan_sha256') and isinstance(d['ledger_sha256'],str) and len(d['ledger_sha256'])==64 and all(c in '0123456789abcdef' for c in d['ledger_sha256'])
    if not need or not isinstance(d['spans'],list):return False
    if d['spans'] and not source(d['identity']):return False
    prior=-1
    for s in d['spans']:
        if not isinstance(s,dict) or set(s)!={'i','evidence'}:return False
        i=s['i']
        if not isinstance(i,list) or len(i)!=2 or not all(type(x) is int for x in i) or not prior<i[0]<=i[1]<=last:return False
        prior=i[1];e=s['evidence']
        if not isinstance(e,list) or not e:return False
        seen=set()
        for a in e:
            if not isinstance(a,dict) or set(a)!={'id','verb','source'} or not isinstance(a['id'],str) or a['id'] in seen or a['verb'] not in LIVING or not source(a['source']):return False
            seen.add(a['id'])
            requests=[r for r in stage['requests'] if r['id']==a['id'] and r['actor']==p['id']]
            if len(requests)!=1 or min(i[1],requests[0]['i'][1])<max(i[0],requests[0]['i'][0]):return False
    return True
