"""Code-only front-door tests: no source bytes or media invoked."""
import copy,json,sys,tempfile,unittest
from pathlib import Path
from unittest.mock import patch
ROOT=Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT),str(ROOT/'studio'),str(ROOT/'regress')]
from studio import chapter_advance as A,run as R
from series import chapter_scene_asset_source as C
from motion import worker as W

class Tests(unittest.TestCase):
    def setUp(self):
        self.t=tempfile.TemporaryDirectory();self.addCleanup(self.t.cleanup);self.home=Path(self.t.name).resolve()
        self.path=self.home/'chapter.json';self.out=self.home/'out';self.out.mkdir()
        self.o=C.declaration(C.WORK,'source-work')
        self.P=dict(name='chapter-test',fps=[24,48,60],stages=[dict(id='source',run=['{py}',C.WORKER,C.WORK],makes=[self.o])])
        self.raw=W.canon(self.P);self.path.write_text(self.raw.decode());self.sha=A.digest(self.raw)
    def test_review_front_door_is_exclusive_and_pinned(self):
        import io
        from contextlib import redirect_stderr,redirect_stdout
        from studio import studio_app as APP
        auth=self.home/'auth.json';auth.write_text('{}')
        request=self.home/'review.json'
        request.write_text(json.dumps(dict(proof={},reply=None)))
        args=['advance-chapter','--project',str(self.path),'--project-sha256',self.sha,
              '--authorization',str(auth),'--authorization-sha256',A.digest(auth.read_bytes()),
              '--out',str(self.out),'--review-request',str(request)]
        from studio import typed_story_advance as T
        with self.assertRaisesRegex(ValueError,'pin mismatch'):
            T._review(request,'0'*64,self.home)
        request_pin=A.digest(request.read_bytes())
        request.unlink()
        with patch.object(R,'_run',side_effect=AssertionError('no production execution')), \
             patch.object(R,'load',side_effect=AssertionError('no private source read')), \
             redirect_stdout(io.StringIO()) as stdout,redirect_stderr(io.StringIO()):
            self.assertEqual(APP.main(args),3)
            self.assertEqual(APP.main(args+['--review-request-sha256','0'*64]),3)
            blocked=json.loads(stdout.getvalue())
            self.assertIsNone(blocked['continuation'])
            self.assertEqual(blocked['release']['problems'][0]['code'],'MEDIA_AUTHORITY_BLOCKED')
            stdout.seek(0)
            stdout.truncate()
            self.assertEqual(APP.main(args+['--review-request-sha256',request_pin]),3)
            row=json.loads(stdout.getvalue())
            self.assertIsNone(row['continuation'])
            self.assertFalse(row['release_authorized'])
            self.assertEqual(row['release']['problems'][0]['code'],'MEDIA_AUTHORITY_BLOCKED')
            for req in ({},dict(proof={},reply=None)):
                _,code=R.run(self.path,self.out,review_request=req)
                self.assertEqual(code,3)

    def test_long_resume_chain_keeps_every_pinned_predecessor(self):
        path=self.home/('a'*220+'.json')
        path.write_text(self.raw.decode())
        project=copy.deepcopy(self.P)
        sha=self.sha
        history={}
        for index in range(32):
            history[path]=sha
            project['stages'].append(dict(id='resume-'+str(index)))
            v=A.store_next(path,project,sha)
            self.assertEqual(v,A.store_next(path,project,sha))
            self.assertTrue(v['requires_fresh_exact_scope'])
            path,sha=Path(v['path']),v['sha256']
            self.assertEqual(path.parent,self.home)
            self.assertLess(len(path.name.encode()),100)
            self.assertEqual(A.digest(path.read_bytes()),sha)
            self.assertNotIn(path,history)
        self.assertEqual(len(history),32)
        for prior,pin in history.items():
            self.assertEqual(A.digest(prior.read_bytes()),pin)
        path.write_text('collision')
        previous=next(reversed(history))
        with self.assertRaises(ValueError):
            A.store_next(previous,project,history[previous])
        self.assertEqual(path.read_text(),'collision')

if __name__=='__main__':unittest.main(verbosity=2)
