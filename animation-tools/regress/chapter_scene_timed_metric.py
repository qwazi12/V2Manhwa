"""Exact timed source/geometry procurement; inert expected record shapes only."""
import copy,tempfile,unittest,sys
from pathlib import Path
from fractions import Fraction
from unittest.mock import patch
ROOT=Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT/'regress'),str(ROOT/'studio'),str(ROOT)]
from regress import chapter_scene_intrinsic_metric_work as FX
from regress.chapter_scene_timing import aligned
from regress.scene_intrinsic_binding import pin
from narration import chapter_scene_narration_record as N,chapter_scene_timing as T
from plan import chapter_scene_intrinsic_metric_work as M
from world import chapter_environment_intrinsic as E
from motion import chapter_scene_local_metric as L,worker as W

def expected_reviewed(q,S,R,work,wp):
    text,a=aligned(q,S,R);natural,_=T.request(q,S,R);md=dict(format=N.R.SOURCE+'-1',text=text,alignment=a)
    req=N.source_scope(q,S,R,work,wp,dict(format='audio-intent-1',narration='spoken',effects=True),md,pin('intent','audio-intent'),pin('metadata',N.R.SOURCE),work['source_event'],'d'*64,dict(source_plan_sha256=natural['source_plan_sha256']))
    Q=req['review_scope'];n=Q['total_samples'];dt=Fraction(n,48000)
    pcm=dict(raw_sha256=a['input_sha256']['audio'],pcm_sha256='e'*64,channels=1,rate=48000,width=2,samples_per_channel=n,duration=T.rat(dt))
    v=dict(word_observations=[dict(scope=x,decision='WORDS_AND_TIME_CONFIRMED',observed='Inert expected metadata template') for x in Q['words']],gap_observations=[dict(scope=x,decision='NO_UNTRANSCRIBED_SPEECH',observed='Inert expected metadata template') for x in Q['gaps']],claims=[],source_dispositions=[])
    for i,w in enumerate(Q['words']):v['claims'].append(dict(word_range=[i,i+1],text=w['word']['text'],decision='NONASSERTIVE_CONNECTIVE',task_ids=[],observed='Inert connective template'))
    for task in Q['source_tasks']:
        sh=next(x for x in Q['shots'] if task['unit'] in x['source_ids']);v['source_dispositions'].append(dict(task_id=task['id'],decision='VISUAL_CARRY_REQUIRED',word_range=None,shot_id=sh['id'],observed='Inert source visual obligation'))
    speaker=dict(decision='INDEPENDENTLY_CONFIRMED_NON_DIEGETIC_NARRATOR_ONLY',observed='Inert source reviewer template')
    rp=pin('request',N.REQUEST);ap=dict(pin('audio',N.AUDIO),sha256=pcm['raw_sha256']);row=N.reviewer_row(req,rp,ap,text,pcm,v,speaker)
    return N.proof(req,rp,ap,text,pcm,v,speaker,dict(event='inert',by='inert',key_id='inert',evidence_sha256=W.sha(W.canon(row))))

class Tests(unittest.TestCase):
    def test_two_source_contexts_timed_documentary_reapproval(self):
        with tempfile.TemporaryDirectory() as d:
            for args in [('oak','Mira','waits',['shop','yard'],['cup','crate']),('ash','Niko','waits',['hall'],['clock'])]:
                f=FX.Tests();data=f.fixture(Path(d).resolve(),*args)
                q,S,R,work,wp,actors,ap,props,pp,geometry,env,ep=data
                record=expected_reviewed(q,S,R,work,wp);tp=dict(pin('timing',N.NARRATOR),sha256=W.sha(W.canon(record)+b'\n'))
                # Existing untimed signatures/docs cannot be relabelled to new clock.
                with self.assertRaises(ValueError):M.compile_scope(*data,narration_record=record,narrationpin=tp)
                roster=E.source_roster(q,S,R,work['scene_scope'],work['jobs'],narration_record=record)
                docs={};natural=E.source_roster(q,S,R,work['scene_scope'],work['jobs'])
                for n,row in enumerate(env['scenes']):
                    sid=row['anchor']['scene'];a=roster[sid]['anchor']
                    self.assertNotEqual(a,natural[sid]['anchor'])
                    common=dict(anchor=a,basis='rh-yup-m',units=W.UNITS,method='calibrated-reference',origin='inert expected new review document template')
                    geom=row['set_geometry'];app={k:copy.deepcopy(row[k]) for k in ('surface_materials','palette','panel_states')}
                    for x in app['panel_states']:
                        for k in ('unknown_fields','actual_state_verified','physical_field_verified'):x.pop(k,None)
                    for k,v in ((E.GEOMETRY,geom),(E.APPEARANCE,app)):docs[sid+k]=W.canon(dict(format=k,measurements=v,**common))
                env2=dict(env,scenes=E.scope(q,S,R,work['scene_scope'],work['jobs'],docs,narration_record=record),narration_timing=tp)
                with self.assertRaises(ValueError):E.scope(q,S,R,work['scene_scope'],work['jobs'],docs) # cannot import into natural source
                new=M.compile_scope(*data[:-2],env2,ep,narration_record=record,narrationpin=tp)
                self.assertEqual(new['clock']['authority'],T.MEASURED);self.assertEqual(new['clock']['new_plan_frames']*2000,record['original_pcm']['samples_per_channel'])
                for j in new['scenes']:
                    row,local=L.local_scope(q,S,R,new,j['scene']);self.assertEqual(row['local_plan_sha256'],local['plan']['plan_sha256']);self.assertFalse(row['physical_verified'])
                with self.assertRaises(ValueError):M.compile_scope(*data[:-2],env2,ep)
                bad=copy.deepcopy(record);bad['actual_pcm_identity_replayed']=False
                with self.assertRaises(ValueError):M.compile_scope(*data[:-2],env2,ep,narration_record=bad,narrationpin=tp)
    def test_static_roles_only_exact_optional_narrator(self):
        from studio import run as RUN
        self.assertTrue(M.roles([M.C.WORK,M.A.BIND,M.E.BIND,N.NARRATOR]))
        self.assertFalse(M.roles([M.C.WORK,M.A.BIND,M.E.BIND,N.REQUEST]))
        self.assertFalse(M.roles([M.C.WORK,M.A.BIND,M.E.BIND,N.NARRATOR,N.NARRATOR]))
        self.assertTrue(E.roles(E.REVIEW,[M.C.WORK,N.NARRATOR,'data','data']))
        self.assertFalse(E.roles(E.REVIEW,[M.C.WORK,N.REQUEST,'data','data']))
        for mode,maker,worker,ids in ((M.KIND,M.declaration,M.WORKER,5),(E.REVIEW,lambda i:E.declaration(E.REVIEW,i),E.WORKER,4)):
            o=maker('result');st=dict(run=['{py}',worker,mode],makes=[o],inputs=['p'+str(i) for i in range(ids)])
            self.assertEqual(RUN.coordinator_mode(st),mode)
            with self.assertRaises(ValueError):RUN.coordinator_mode(dict(st,diagnostic=True))
    def test_exact_timed_private_graph_predecessors(self):
        from studio import run as RUN
        with tempfile.TemporaryDirectory() as d:
            h=Path(d).resolve();root=dict(id='documents',kind='data',files=[])
            for i in range(2):
                p=h/f'doc{i}.json';p.write_text('{}');root['files'].append(str(p))
            source=dict(id='work',run=['{py}',M.C.WORKER,M.C.WORK],inputs=['source'],makes=[M.C.declaration(M.C.WORK,'work')])
            timing=dict(id='timing',run=['{py}',N.WORKER,N.NARRATOR],inputs=['request','audio'],makes=[N.declaration(N.NARRATOR,'timing')])
            actor=dict(id='actor',run=['{py}',M.A.WORKER,M.A.BIND],inputs=['review'],makes=[M.A.declaration(M.A.BIND,'actor')])
            review=dict(id='env-review',run=['{py}',E.WORKER,E.REVIEW],needs=['work','timing','documents'],inputs=['work','timing']+RUN.stage_artifact_ids(root,h),makes=[E.declaration(E.REVIEW,'env-review')])
            bind=dict(id='env',run=['{py}',E.WORKER,E.BIND],inputs=['env-review'],makes=[E.declaration(E.BIND,'env')])
            metric=dict(id='metric',run=['{py}',M.WORKER,M.MODE],needs=['work','timing','actor','env'],inputs=['work','timing','actor','env'],makes=[M.declaration('metric')])
            self.assertTrue(RUN.chapter_environment_intrinsic_inputs(review,[source,timing,root],review['inputs'],h))
            self.assertTrue(RUN.chapter_intrinsic_metric_inputs(metric,[source,timing,actor,bind],metric['inputs']))
            for bad in (dict(timing,diagnostic=True),dict(timing,run=['{py}',N.WORKER,N.REQUEST],makes=[N.declaration(N.REQUEST,'timing')])):
                with self.assertRaises(ValueError):RUN.chapter_environment_intrinsic_inputs(review,[source,bad,root],review['inputs'],h)
                with self.assertRaises(ValueError):RUN.chapter_intrinsic_metric_inputs(metric,[source,bad,actor,bind],metric['inputs'])
            p=h/'p.json';p.write_bytes(W.canon(dict(name='inert-timing',stages=[review,metric])))
            with patch.object(RUN,'load',side_effect=AssertionError('private source read before signed scope')) as read:
                out,code=RUN.run(p,h/'out',approved_media=True);self.assertEqual(code,3);self.assertEqual(out['release']['problems'][0]['code'],'MEDIA_AUTHORITY_BLOCKED');read.assert_not_called()
if __name__=='__main__':unittest.main()
