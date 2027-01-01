"""Exact registered source-presence controls; entirely synthetic native numerics."""
import copy,sys,tempfile,unittest
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT),str(ROOT/'studio'),str(ROOT/'regress')]
from actor_condition_continuity import CASES,source_fixture
from f6_actor_state import fixture
from plan import continuity_obligations as CO
from world import state_gate as G,actor_state as ACT,continuity_record as CR
from manifest import Manifest
from gateset import Ctx,run_gates
from studio import policy as POL

def context(home,case,*,forge=False,shift=False,ledger=True,foreign=False,stale=False,missing=False,terminal=False,wrong_parent=False,approved=False):
    P,M,AP,back=source_fixture(case,'healthy','healthy')
    if forge or shift:
        cast=next(c for c in AP['cast'] if c['id']==back)
        pure,_=fixture(hz=M['hz'],sec=(M['samples_n']-1)/M['hz'])
        if forge:
            # Matching rehashed AP/M/AT with a removed source exit+entry.
            AP['events']=[x for x in AP['events'] if back not in x['subjects']]
            cast['lifecycle']=[dict(i=[0,M['samples_n']-1],present=True,reason='fabricated continuous presence')]
            cast['states']=[dict(cast['states'][0],i=[0,M['samples_n']-1])]
            M['presence'][back]=[dict(i=[0,M['samples_n']-1],state='present',reason='fabricated continuous presence')]
            for q,r in zip(M['samples'],pure['samples']):q['actors'][back]=r['actors']['back']
        else:
            # Shift leave by exactly one native tick; all producer records
            # and declared lifecycle event remain mutually consistent.
            k=cast['lifecycle'][1]['i'][0];eid=cast['lifecycle'][1]['event']
            for lifecycle in (cast['lifecycle'],M['presence'][back]):lifecycle[0]['i']=[lifecycle[0]['i'][0],k];lifecycle[1]['i']=[k+1,lifecycle[1]['i'][1]]
            cast['states'][0]['i'][1]+=1
            e=next(x for x in AP['events'] if x['id']==eid);e['i']=[k+1,k+1]
            M['samples'][k]['actors'][back]=pure['samples'][k]['actors']['back']
    if missing or terminal:
        # Invented disappearance of an actor still present in the source.
        # No movement or camera-plan alteration, only a mutually matching
        # forged lifecycle in AP/M/AT. Terminal is independently sampled.
        lead=case[1];c=next(x for x in AP['cast'] if x['id']==lead)
        end=M['samples_n']-1;k=end if terminal else AP['cuts'][1];stop=end if terminal else k+5
        old=c['states'][0]
        c['states']=[dict(old,i=[0,k-1])]
        c['lifecycle']=[dict(i=[0,k-1],present=True,reason='initial'),dict(i=[k,stop],present=False,event='fake-exit',reason='fabricated actor disappearance')]
        AP['events'].append(dict(id='fake-exit',kind='leave',i=[k,k],subjects=[lead],source='fabricated source',reason='fabricated absence',responses=[]))
        if not terminal:
            c['lifecycle'].append(dict(i=[stop+1,end],present=True,event='fake-enter',reason='fabricated actor return'))
            c['states'].append(dict(old,i=[stop+1,end],id=old['id']+'-returned'))
            AP['events'].append(dict(id='fake-enter',kind='enter',i=[stop+1,stop+1],subjects=[lead],source='fabricated source',reason='fabricated return',responses=[]))
        M['presence'][lead]=[dict(i=r['i'],state='present' if r['present'] else 'absent',reason=r['reason']) for r in c['lifecycle']]
        for r in M['samples'][k:stop+1]:r['actors'].pop(lead)
    stage=dict(format='stage-1',hz=M['hz'],samples_n=M['samples_n'],source=dict(plan_sha256=P['plan_sha256']),people=[dict(id=x['id']) for x in AP['cast']],things=[],objects=[dict(id=i) for i in AP['world_object_ids']],shots=[dict(id=s['id'],i=[q*5 for q in s['f']]) for s in P['shots']])
    M['parents']=dict(stage=ACT.digest(stage))
    T=ACT.compile_state(M,AP)
    assert not any(f['verdict']=='FAIL' for f in ACT.check(M,AP,T))
    m=Manifest(home/'manifest.json',project='source-presence-original-fixture')
    def put(i,kind,data,parents=(),draft=False,guards=()):
        path=home/(i+'.json');path.write_text(G.canonical(data));m.register(i,kind,path.name,parents=parents,draft=draft,guard_parents=guards);return path
    put('story','plan-2',P)
    parent=['story','stage']
    if ledger:
        L=CO.derive(P)
        if foreign:L['actors'][back][-1]['present']=False
        pi='story'
        if wrong_parent:pi='other-story';put(pi,'plan-2',P)
        if approved:
            from finish import production_cels as PC
            put('requirements',CR.SOURCE_REQUIREMENTS,dict(format=CR.SOURCE_RULES,plan=PC.pin(m.d['artifacts'][pi]),obligations=CO.derive(P),authority='SOURCE_WORLD_OBLIGATIONS_ONLY',production_release=False),[pi])
            put('ledger',CR.APPROVED_LEDGER,L,[pi,'requirements'])
            # This is only synthetic registered data shape, not actual
            # approvals. The presence gate evaluates semantic replay only.
        else:put('ledger',CR.LEDGER,L,[pi],draft=True)
        parent.append('ledger')
    put('stage','stage',stage,['story'])
    put('motion','motion',M,['stage'])
    put('ap','actor-state-plan',AP,parent)
    path=put('tracks','actor-state-tracks',T,['story','stage','motion','ap'],draft=True)
    if stale:put('ledger',CR.LEDGER,dict(CO.derive(P),world_verified=True),['story'],draft=True)
    return Ctx(ROOT,{},path,m=m,id='tracks'),back

class Tests(unittest.TestCase):
    def test_source_presence_actual_gate(self):
        for case in CASES:
            for kwargs in ({},{'ledger':False},{'approved':True}):
                with tempfile.TemporaryDirectory() as t:
                    c,back=context(Path(t),case,**kwargs);f=G.actors(c)
                    self.assertFalse(any(x['verdict']=='FAIL' for x in f),f)
                    self.assertTrue(any(x['rule']=='WREC-ACT' and x['entity']==back and x['verdict']=='PASS' for x in f),f)
                    r=run_gates(c.m,'tracks',POL.POLICY,c);self.assertTrue(r['actors'].startswith('NEEDS REVIEW'),r)
    def test_source_presence_mutual_forgery(self):
        for case in CASES:
            for kwargs in ({'forge':True},{'shift':True},{'missing':True},{'terminal':True},{'foreign':True},{'stale':True},{'wrong_parent':True},{'approved':True,'foreign':True}):
                with tempfile.TemporaryDirectory() as t:
                    c,back=context(Path(t),case,**kwargs);f=G.actors(c)
                    self.assertTrue(any(x['rule']=='WREC-ACT' and x['verdict']=='FAIL' for x in f),(kwargs,f))
if __name__=='__main__':unittest.main(verbosity=2)
