"""Exact chapter-origin private source-work graph request, no grant/approval."""
import json,sys,unittest
from pathlib import Path
from unittest.mock import patch
ROOT=Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT/'regress'),str(ROOT/'studio'),str(ROOT)]
import f5_scene_assembly_routes as F
from regress.chapter_actor_global_boundary import header_only
from studio import project_factory as PF,run as RUN,reader_attestation as RA
from series import chapter_scene_asset_source as C,chapter_coverage_record as CC
from plan import chapter_scene_metric_scope as B,chapter_native_record as NR,story,planner as PP,readings as RD
from motion import worker as W
class Tests(unittest.TestCase):
    def test_explicit_authority_requests_correct_draft_boundary(self):
        for args in [('maple','Mira','waits',['gallery'],['clock']),('birch','Niko','walks',['room','garden'],['cup','pail'])]:
            f=F.Tests();f.setUp();self.addCleanup(f.doCleanups)
            with patch.object(sys.modules[F.fixture.__module__],'png',side_effect=header_only):h,r=f.entry(*args,chapter_pipeline=True)
            fs=json.loads(Path(r['outputs']['factory-spec.json']['path']).read_bytes());q=json.loads(Path(fs['source']['ref']['path']).read_bytes())['request'];fs['chapter_scene_source_authority']=True
            def project():
                b=PF.canon(fs);return PF.create(b,W.sha(b),h)
            self.assertRaises(ValueError,project)
            # Inert graph-only accountability shape is deliberately not a real
            # attestation or approval. Actual independent signed gates remain owed.
            reg=RD.new_register(q['text'],q);responses=[]
            def save(name,b):
                p=h/name;p.write_bytes(b);return dict(path=str(p),sha256=W.sha(b))
            for k in ('first','second'):
                d=json.loads(Path(fs['reader_pair'][k]['path']).read_bytes());d['recorded_as']='live';raw=W.canon(d,ascii=False);RD.register(reg,raw,q['text'],F.T,chapter_request=q);responses.append(raw);fs['reader_pair'][k]=save('approved-'+k+'.json',raw)
            fs['reader_pair']['register']=save('approved-register.json',W.canon(reg));comp=RD.compare(q['text'],responses,reg,chapter_request=q);p=PP.make(story.text_source(q['text'],'typed story'),reading=comp['reading'],delivery_rates=(24,48,60));fs['reading_review']=save('review.json',W.canon(RD.review(p,f.people['reviewer'],'disposable source graph review')))
            fs['reader_attestations']=save('accountability-shape-only.json',W.canon({'format':RA.FORMAT}))
            r=project();self.assertTrue(r['production_blocking']);st={s['id']:s for s in r['project']['stages']}
            for k in ('chapter-source','series-research','source-normalization','reading-normalization',C.SOURCE,C.WORK):self.assertFalse(st[k].get('diagnostic'))
            for k in (NR.SCHEDULE,CC.KIND,B.KIND):self.assertTrue(st[k]['diagnostic'])
            self.assertEqual(st[B.KIND]['inputs'],[C.WORK,NR.SCHEDULE,CC.KIND])
            p=h/'private-source-work-project.json';p.write_bytes(PF.canon(r['project']));RUN.load(p,h/'out')
            with patch.object(RUN,'load',side_effect=AssertionError('source read without signed private scope')) as read:
                z,status=RUN.run(p,h/'out',approved_media=True);self.assertEqual(status,3);self.assertEqual(z['release']['problems'][0]['code'],'MEDIA_AUTHORITY_BLOCKED');read.assert_not_called()
if __name__=='__main__':unittest.main(verbosity=2)
