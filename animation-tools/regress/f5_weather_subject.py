"""Exact compared weather source subjects; no location or physical inference."""
import copy,sys,unittest
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT),str(ROOT/'regress')]
from plan import planner as P,story,readings as R,schema as X,weather_subject as W,story_scene_assembly as SA
from f5_source_plan_effects import entity,event,ref,reading

def source(actor,place,subject,cessation,residual,*,located):
    first=f'A {actor} waits in a {place}.'
    clauses=[subject,cessation,residual]
    suffix=f' in the {place}' if located else ''
    text=first+' '+'. '.join(x+suffix for x in clauses)+'.'
    records=[entity(actor,1,'A '+actor,'person',actor),entity('place',1,'a '+place,'place',place),event('wait',1,'waits','wait',actor,places=[['in','place']])]
    for n,(q,v) in enumerate(zip(clauses,('rain','rain_stop','runoff')),2):
        if located:records.append(ref('place'+str(n),n,'the '+place,'place'))
        records.append(event('e'+str(n),n,q+suffix if located else q,v,'world',places=[['in','place']] if located else []))
    return text,records
class Tests(unittest.TestCase):
    def test_exact_world_subjects_and_readable_locative_source(self):
        for a in [('mason','terrace','Rain falls','Rain ceases','Water drips'),('guard','courtyard','Rain falls','The downpour stops','Runoff drains')]:
            for located in (False,True):
                text,records=source(*a,located=located);r=reading(text,records);S=story.text_source(text,'typed story')
                self.assertFalse(r['unresolved'],r['unresolved']);self.assertFalse(story.check_reading(r,S))
                account=[z for z in r['account'] if z['how']=='actor' and z['entity']=='world'];self.assertEqual(len(account),3)
                self.assertEqual({S['units'][int(z['unit'][-3:])-1]['text'][slice(*z['span'])].casefold() for z in account},{'rain',a[3].split()[-2].casefold(),a[4].split()[0].casefold()})
                p=P.make(S,reading=r,delivery_rates=(24,48,60));self.assertEqual(p['status'],'BLOCKED')
                self.assertEqual({z['verb'] for z in p['reader']['source_effects'] if z.get('physical_status')=='HOLD'},{'rain','rain_stop','runoff'})
                self.assertFalse(P.validate_source_effects(p,r));self.assertEqual([x['verdict'] for x in X.check(p) if x['rule']=='PLN-21'],['PASS'])
                if located:
                    groups,_,_=SA.partition(S,r);self.assertEqual(len(groups),1);self.assertEqual(len(groups[0]['events']),4);self.assertRaisesRegex(ValueError,'scene source/action/camera plan unresolved',SA.compile,S,r)
                else:self.assertRaisesRegex(ValueError,'unlocated new actor/world event',SA.partition,S,r)
    def test_negation_foreign_subject_and_unquoted_clause_refusal(self):
        for line,q,verb in [('Rain does not stop.','Rain does not stop','rain_stop'),('Rain stops not.','Rain stops','rain_stop'),('The guard stops the rain.','stops','rain_stop'),('Water drips.','drips','runoff'),('A woman watches water drip.','water drip','runoff'),('A cloud stops.','cloud stops','rain_stop'),('Rain stops but water drips.','Rain stops but water drips','rain_stop'),('A basket drains.','basket drains','runoff')]:
            i=line.index(q);e=dict(actor='world',id='world-event',verb=verb,span=[i,i+len(q)],quote=q);self.assertIsNone(W.exact(line,e),(line,q))
        text,records=source('guard','terrace','Rain falls','Rain stops','Water drips',located=False)
        bad=copy.deepcopy(records);next(x for x in bad if x.get('verb')=='runoff')['quote']='drips'
        r=reading(text,bad);self.assertTrue(r['unresolved']);self.assertNotIn('e4',{a['event'] for a in r['account'] if a['how']=='actor' and a['entity']=='world'})
if __name__=='__main__':unittest.main(verbosity=2)
