"""Independent source semantic effects vs published native ownership/support.

Source plan is replayed from its opening and exact ordered effect frames.
Native material lifecycle comes from the actual validated motion graph, not
the author's intended contact timing. No retiming, tolerance or signed waiver.
"""
from grey3d.motion3_clock import MotionClock, rational, exact_index
def need(x,msg):
    if not x:raise ValueError(msg)
def compare(P,L,w,M):
    from plan import schema as X
    clock=MotionClock(M['hz'],M['samples_n']);scale=exact_index(clock.hz/rational(P['timing']['hz']),'source native sample ratio')
    need(P['timing']['frames']*scale==clock.terminal_i,'source/native lifecycle clock differs')
    who,obj,hand=w['actor'],w['target'],w['hand'];side=hand[0];need(hand in ('Lhand','Rhand'),'unknown source physical hand')
    source=w['source_support'];dest=w['destination_support'];S=L['supported_surfaces'];supports={k:S[k]['id'] for k in (source,dest)}
    V=X.View(P);order=V.order;pos=0;current=P['opening'];expected=[]
    def state(d):
        q=d['things'][obj];holder=q['held_by'];h=side if holder==who else None
        need(holder in (None,who) and (d['people'][who]['hands'][hand]==obj)==(holder==who),'source actor/hand ownership inconsistent')
        at=q['at'];need(at in supports or at==who and holder==who,'source support not an exact named source/held state')
        return holder,h,supports.get(at)
    for i in range(clock.samples_n):
        while pos<len(order) and P['timing']['actions'][order[pos]]['effect']*scale<=i:
            current=V.after[order[pos]];pos+=1
        expected.append(state(current))
    rows=M['things'][obj]['grip_state'];need(type(rows) is list and rows,'actual material grip/support state absent')
    actual=[];cursor=0
    for r in rows:
        a,b=r['i'];need(type(a) is type(b) is int and a==cursor and a<=b<clock.samples_n,'actual material state has gap/overlap or invalid clock')
        need(set(r)=={'i','holder','hand','support'},'unsupported actual material ownership/support state')
        actual.extend([(r['holder'],r['hand'],r['support'])]*(b-a+1));cursor=b+1
    need(cursor==clock.samples_n,'actual material state incomplete')
    def compress(seq):
        out=[];start=0
        for j in range(1,len(seq)+1):
            if j==len(seq) or seq[j]!=seq[start]:
                h,s,p=seq[start];out.append(dict(i=[start,j-1],holder=h,hand=s,support=p));start=j
        return out
    conflicts=[];start=0
    while start<len(actual):
        if expected[start]==actual[start]:start+=1;continue
        z=start+1
        while z<len(actual) and expected[z]==expected[start] and actual[z]==actual[start]:z+=1
        def row(q):return dict(holder=q[0],hand=q[1],support=q[2])
        conflicts.append(dict(i=[start,z-1],expected=row(expected[start]),actual=row(actual[start])));start=z
    events=M['things'][obj]['events'];want={'grasp_acquired':w['grip'],'prop_lifted':w['lift'],'prop_placed':w['put_down'],'grasp_released':w['release']}
    effects=[]
    for name,action in want.items():
        v=[e for e in events if e.get('kind')==name and e.get('actor')==who and e.get('hand')==side]
        want_i=P['timing']['actions'][action]['effect']*scale
        got=v[0]['i'] if len(v)==1 else None
        effects.append(dict(event=name,action=action,source_i=want_i,native_i=got,verdict='MATCH' if type(got) is int and got==want_i else 'MISMATCH'))
    return dict(status='MATCH' if not conflicts and all(e['verdict']=='MATCH' for e in effects) else 'MISMATCH',source_intervals=compress(expected),actual_intervals=compress(actual),conflicts=conflicts,event_effects=effects)
